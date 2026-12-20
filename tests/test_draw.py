import random
from collections import Counter

from app.data import Restaurant
from app.draw import draw_one, filter_restaurants


def make(id, category, price=1, walk=5, chain=False):
    return Restaurant(id, f"店{id}", category, price, walk, "", "", "", chain)


SAMPLE = [make("a", "日式"), make("b", "麵食", walk=12), make("c", "韓式", price=3, chain=True)]


def test_filter_combines_conditions():
    assert [r.id for r in filter_restaurants(SAMPLE, max_walk=10)] == ["a", "c"]
    assert [r.id for r in filter_restaurants(SAMPLE, max_price=2)] == ["a", "b"]
    assert [r.id for r in filter_restaurants(SAMPLE, categories=["麵食", "韓式"])] == ["b", "c"]
    assert [r.id for r in filter_restaurants(SAMPLE, exclude_ids=["a"])] == ["b", "c"]
    assert [r.id for r in filter_restaurants(SAMPLE, exclude_chain=True)] == ["a", "b"]


def test_draw_empty_returns_none():
    assert draw_one([]) is None


def test_recent_category_is_less_likely():
    rng = random.Random(42)
    candidates = [make("a", "日式"), make("b", "麵食")]
    counts = Counter(draw_one(candidates, recent_categories=["日式"], rng=rng).id for _ in range(2000))
    # 日式權重 0.3、麵食 1.0，日式大約佔 23%
    assert counts["a"] < counts["b"]
    assert 300 < counts["a"] < 650
