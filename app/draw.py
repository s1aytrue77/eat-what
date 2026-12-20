"""篩選與抽籤的邏輯，不碰網頁，方便寫測試。"""

import random

# 最近吃過的料理分類，抽中機率乘上這個數字（0.3 = 剩三成機率）
RECENT_CATEGORY_WEIGHT = 0.3


def filter_restaurants(
    restaurants, categories=None, max_walk=None, max_price=None, exclude_ids=None, exclude_chain=False
):
    """依條件篩選餐廳。條件沒給就不篩。"""
    categories = set(categories or [])
    exclude_ids = set(exclude_ids or [])
    result = []
    for r in restaurants:
        if categories and r.category not in categories:
            continue
        if max_walk is not None and r.walk_minutes > max_walk:
            continue
        if max_price is not None and r.price_level > max_price:
            continue
        if r.id in exclude_ids:
            continue
        if exclude_chain and r.chain:
            continue
        result.append(r)
    return result


def draw_one(candidates, recent_categories=None, rng=None):
    """從候選名單抽一家。

    最近吃過的料理分類機率降低，但不會完全排除，
    避免一直抽到同一類（同類 App 最常被抱怨的問題）。
    """
    if not candidates:
        return None
    rng = rng or random.SystemRandom()
    recent = set(recent_categories or [])
    weights = [RECENT_CATEGORY_WEIGHT if r.category in recent else 1.0 for r in candidates]
    return rng.choices(candidates, weights=weights, k=1)[0]
