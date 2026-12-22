"""API 測試。CI 每次 push 都會跑，全部通過才能部署。

本機執行：python -m pytest
"""

from pathlib import Path

import pytest

from app import create_app
from app.data import DataError, load_restaurants

# 測試用固定的範例資料，真正的清單改來改去也不會讓測試壞掉
SAMPLE_CSV = Path(__file__).parent / "fixtures" / "sample_restaurants.csv"


@pytest.fixture
def client():
    return create_app(SAMPLE_CSV).test_client()


def test_healthz(client):
    res = client.get("/healthz")
    assert res.status_code == 200
    assert res.json["status"] == "ok"
    assert res.json["restaurants"] > 0


def test_homepage(client):
    res = client.get("/")
    assert res.status_code == 200
    assert "今天吃什麼" in res.get_data(as_text=True)


def test_categories_have_counts(client):
    data = client.get("/api/categories").json
    names = [c["name"] for c in data["categories"]]
    assert "日式" in names
    assert all(c["count"] >= 0 for c in data["categories"])


def test_inactive_restaurants_are_hidden(client):
    names = [r["name"] for r in client.get("/api/restaurants").json["restaurants"]]
    assert "範例已收掉的店" not in names


def test_filter_by_category_and_walk(client):
    data = client.get("/api/restaurants?category=麵食&max_walk=5").json
    assert data["count"] >= 1
    for r in data["restaurants"]:
        assert r["category"] == "麵食"
        assert r["walk_minutes"] <= 5


def test_draw_returns_a_matching_restaurant(client):
    res = client.post("/api/draw", json={"categories": ["日式"], "max_price": 2})
    assert res.status_code == 200
    picked = res.json["restaurant"]
    assert picked["category"] == "日式"
    assert picked["price_level"] <= 2


def test_draw_respects_exclude_ids(client):
    all_japanese = client.get("/api/restaurants?category=日式").json["restaurants"]
    keep = all_japanese[0]["id"]
    exclude = [r["id"] for r in all_japanese[1:]]
    for _ in range(10):
        res = client.post("/api/draw", json={"categories": ["日式"], "exclude_ids": exclude})
        assert res.json["restaurant"]["id"] == keep


def test_exclude_chain(client):
    all_items = client.get("/api/restaurants").json["restaurants"]
    assert any(r["chain"] for r in all_items)
    local = client.get("/api/restaurants?exclude_chain=1").json["restaurants"]
    assert local and not any(r["chain"] for r in local)
    for _ in range(10):
        res = client.post("/api/draw", json={"exclude_chain": True})
        assert res.json["restaurant"]["chain"] is False


def test_draw_with_no_candidates(client):
    res = client.post("/api/draw", json={"categories": ["火鍋"], "max_price": 1})
    assert res.status_code == 404
    assert "error" in res.json


def test_stats_counts_draws(client):
    client.post("/api/draw", json={})
    top = client.get("/api/stats").json["top"]
    assert sum(t["draws"] for t in top) == 1


def test_metrics_endpoint(client):
    client.get("/healthz")
    text = client.get("/metrics").get_data(as_text=True)
    assert "eatwhat_http_requests_total" in text


def test_bad_csv_gives_clear_error(tmp_path):
    bad = tmp_path / "bad.csv"
    bad.write_text(
        "id,name,category,price_level,walk_minutes,chain,address,map_url,note,active\n"
        "x1,某店,不存在的分類,1,5,false,,,,true\n",
        encoding="utf-8",
    )
    with pytest.raises(DataError, match="第 2 行"):
        load_restaurants(bad)


def test_real_data_file_is_valid():
    # 有人改壞 data/restaurants.csv 時，這個測試會失敗，擋住部署
    assert len(load_restaurants()) > 0
