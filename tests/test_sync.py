"""測試從試算表同步的規則（scripts/sync_sheet.py）。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from sync_sheet import build  # noqa: E402


def row(name, category="麵食", active="有", map_url="https://maps.example/x", note=""):
    return {
        "店名": name,
        "料理分類": category,
        "價位": "100 元以下",
        "從緯育走路大約幾分鐘": "5",
        "是不是連鎖店": "不是",
        "地址": "",
        "Google 地圖連結": map_url,
        "推薦餐點或備註": note,
        "這家店還有在營業嗎": active,
    }


CURRENT = [{"id": "r-001", "name": "甲店"}, {"id": "r-002", "name": "乙店"}]


def test_keeps_existing_ids_and_drops_deleted_rows():
    result, _ = build([row("乙店"), row("丙店")], CURRENT)
    ids = {r["name"]: r["id"] for r in result}
    assert ids["乙店"] == "r-002"  # 舊店沿用原本的 id
    assert ids["丙店"] == "r-003"  # 新店拿新的 id，不會撞到已刪掉的 r-001
    assert "甲店" not in ids  # 試算表刪掉的店就消失


def test_later_row_updates_and_can_close_a_shop():
    result, _ = build([row("乙店", note="好吃"), row("乙店", active="已經收掉了", note="")], CURRENT)
    assert len(result) == 1
    assert result[0]["active"] == "false"
    assert result[0]["note"] == "好吃"  # 空白格保留前面的資料


def test_bad_rows_are_skipped_and_reported():
    result, skipped = build([row("乙店"), row("怪店", category="不存在")], CURRENT)
    assert [r["name"] for r in result] == ["乙店"]
    assert "怪店" in skipped[0]


def test_non_url_map_link_is_dropped():
    result, _ = build([row("乙店", map_url="中壢區復興路10號")], CURRENT)
    assert result[0]["map_url"] == ""
