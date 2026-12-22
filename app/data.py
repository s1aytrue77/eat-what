"""讀取與檢查餐廳清單（data/restaurants.csv）。

餐廳資料放在 CSV 檔，跟程式碼一起進 Git。
好處：每次有人新增或修改餐廳，都會經過 Pull Request 和 CI/CD，
有紀錄、可以回滾，下一屆同學接手也看得懂。
"""

import csv
from dataclasses import asdict, dataclass
from pathlib import Path

# 允許的料理分類。要新增分類，改這裡再同步改 Google 表單的選項。
CATEGORIES = [
    "便當自助餐",
    "飯類",
    "麵食",
    "小吃",
    "日式",
    "韓式",
    "美式速食",
    "早午餐",
    "火鍋",
    "其他",
]

# 價位：1 = 100 元以下，2 = 100–200 元，3 = 200 元以上
PRICE_LABELS = {1: "100 元以下", 2: "100–200 元", 3: "200 元以上"}

REQUIRED_COLUMNS = [
    "id",
    "name",
    "category",
    "price_level",
    "walk_minutes",
    "chain",
    "address",
    "map_url",
    "note",
    "active",
]

DEFAULT_CSV = Path(__file__).resolve().parent.parent / "data" / "restaurants.csv"


@dataclass(frozen=True)
class Restaurant:
    id: str
    name: str
    category: str
    price_level: int
    walk_minutes: int
    address: str
    map_url: str
    note: str
    chain: bool = False  # 是不是連鎖店

    def to_dict(self):
        data = asdict(self)
        data["price_label"] = PRICE_LABELS[self.price_level]
        return data


class DataError(ValueError):
    """CSV 內容有錯時丟出，訊息會指出第幾行、哪個欄位。"""


def _parse_row(row, line_no):
    def fail(message):
        raise DataError(f"restaurants.csv 第 {line_no} 行：{message}")

    name = (row.get("name") or "").strip()
    if not name:
        fail("name（店名）不能空白")

    category = (row.get("category") or "").strip()
    if category not in CATEGORIES:
        fail(f"category「{category}」不在允許的分類裡：{'、'.join(CATEGORIES)}")

    try:
        price_level = int(row.get("price_level", ""))
    except ValueError:
        fail("price_level 要填 1、2 或 3")
    if price_level not in PRICE_LABELS:
        fail("price_level 要填 1、2 或 3")

    try:
        walk_minutes = int(row.get("walk_minutes", ""))
    except ValueError:
        fail("walk_minutes（走路幾分鐘）要填整數")
    if not 0 <= walk_minutes <= 60:
        fail("walk_minutes 要在 0 到 60 之間")

    chain = (row.get("chain") or "").strip().lower()
    if chain not in ("true", "false"):
        fail("chain（是不是連鎖店）要填 true 或 false")

    return Restaurant(
        id=(row.get("id") or "").strip(),
        name=name,
        category=category,
        price_level=price_level,
        walk_minutes=walk_minutes,
        address=(row.get("address") or "").strip(),
        map_url=(row.get("map_url") or "").strip(),
        note=(row.get("note") or "").strip(),
        chain=chain == "true",
    )


def load_restaurants(path=DEFAULT_CSV):
    """讀取 CSV，回傳營業中（active=true）的餐廳清單。"""
    path = Path(path)
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        missing = [c for c in REQUIRED_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise DataError(f"restaurants.csv 少了欄位：{', '.join(missing)}")

        restaurants = []
        seen_ids = set()
        for line_no, row in enumerate(reader, start=2):
            active = (row.get("active") or "").strip().lower()
            if active not in ("true", "false"):
                raise DataError(f"restaurants.csv 第 {line_no} 行：active 要填 true 或 false")
            restaurant = _parse_row(row, line_no)
            if not restaurant.id:
                raise DataError(f"restaurants.csv 第 {line_no} 行：id 不能空白")
            if restaurant.id in seen_ids:
                raise DataError(f"restaurants.csv 第 {line_no} 行：id「{restaurant.id}」重複了")
            seen_ids.add(restaurant.id)
            if active == "true":
                restaurants.append(restaurant)
    return restaurants


def site_payload(restaurants, updated_at=None):
    """網頁需要的全部資料（restaurants.json）。

    網站是純靜態的：篩選和抽籤都在瀏覽器裡做，
    所以把分類、價位和所有營業中的店一次給前端。
    """
    counts = {c: 0 for c in CATEGORIES}
    for r in restaurants:
        counts[r.category] += 1
    return {
        "updated_at": updated_at,
        "categories": [{"name": c, "count": counts[c]} for c in CATEGORIES],
        "price_levels": [{"level": k, "label": v} for k, v in PRICE_LABELS.items()],
        "restaurants": [
            r.to_dict()
            for r in sorted(restaurants, key=lambda r: (CATEGORIES.index(r.category), r.walk_minutes))
        ],
    }
