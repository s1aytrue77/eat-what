"""把 Google 表單的回覆（CSV）轉成 data/restaurants.csv。

用法（在專案資料夾執行）：
    python scripts/import_form.py 表單回覆.csv

會做的事：
  1. 讀 Google 表單匯出的 CSV（欄位名稱要跟 docs/google-form.md 一樣）
  2. 檢查每一筆：分類、價位、走路時間有沒有填對
  3. 同名的店只留最新一筆（同學重複填、或回報更新時）
  4. 跟現有的 restaurants.csv 合併：已有的店更新資料，新的店給新 id
  5. 印出新增幾家、更新幾家、跳過哪些有問題的回覆

跑完後用 git diff 看看改了什麼，沒問題再 commit、發 Pull Request。
"""

import csv
import re
import sys
from difflib import SequenceMatcher
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.data import CATEGORIES, REQUIRED_COLUMNS

TARGET = Path(__file__).resolve().parent.parent / "data" / "restaurants.csv"

# Google 表單的題目 → restaurants.csv 的欄位
FORM_COLUMNS = {
    "店名": "name",
    "料理分類": "category",
    "價位": "price_level",
    "從緯育走路大約幾分鐘": "walk_minutes",
    "是不是連鎖店": "chain",
    "地址": "address",
    "Google 地圖連結": "map_url",
    "推薦餐點或備註": "note",
    "這家店還有在營業嗎": "active",
}

PRICE_MAP = {"100 元以下": "1", "100–200 元": "2", "100-200 元": "2", "200 元以上": "3"}
ACTIVE_MAP = {"有": "true", "已經收掉了": "false"}
CHAIN_MAP = {"是": "true", "不是": "false"}


def normalize_name(name):
    return re.sub(r"\s+", "", name).lower()


def convert(row):
    """把一筆表單回覆轉成 restaurants.csv 的一列；有問題就丟 ValueError。"""
    out = {}
    for form_col, col in FORM_COLUMNS.items():
        out[col] = (row.get(form_col) or "").strip()

    if not out["name"]:
        raise ValueError("沒填店名")
    if out["category"] not in CATEGORIES:
        raise ValueError(f"分類「{out['category']}」不在清單裡")
    out["price_level"] = PRICE_MAP.get(out["price_level"], "")
    if not out["price_level"]:
        raise ValueError("價位沒選")
    digits = re.findall(r"\d+", out["walk_minutes"])
    if not digits:
        raise ValueError("走路分鐘數不是數字")
    out["walk_minutes"] = digits[0]
    out["active"] = ACTIVE_MAP.get(out["active"], "true")
    out["chain"] = CHAIN_MAP.get(out["chain"], "")
    return out


# 兩個店名相似度超過這個值（0–1），就提醒可能是同一家打錯字
SIMILAR_THRESHOLD = 0.75


def find_similar_names(names):
    """找出很像但不完全一樣的店名，例如「八方雲集」和「八方雲吉」。"""
    pairs = []
    for a, b in combinations(sorted(set(names)), 2):
        if SequenceMatcher(None, normalize_name(a), normalize_name(b)).ratio() >= SIMILAR_THRESHOLD:
            pairs.append((a, b))
    return pairs


def next_id(existing_ids):
    numbers = [int(m.group(1)) for i in existing_ids if (m := re.fullmatch(r"r-(\d+)", i))]
    return f"r-{(max(numbers) if numbers else 0) + 1:03d}"


def main(form_csv):
    with TARGET.open(encoding="utf-8-sig", newline="") as f:
        current = list(csv.DictReader(f))
    by_name = {normalize_name(r["name"]): r for r in current}

    with open(form_csv, encoding="utf-8-sig", newline="") as f:
        # 題目前後多打的空白不影響對應
        responses = [{(k or "").strip(): v for k, v in row.items()} for row in csv.DictReader(f)]

    added, updated, skipped = 0, 0, []
    for line_no, row in enumerate(responses, start=2):  # 表單回覆依時間排序，後面的蓋過前面的
        try:
            new = convert(row)
        except ValueError as e:
            skipped.append(f"第 {line_no} 行（{row.get('店名', '')}）：{e}")
            continue
        key = normalize_name(new["name"])
        if key in by_name:
            # 回報更新時常常只填部分欄位，空白的欄位保留原本的資料
            by_name[key].update({k: v for k, v in new.items() if v})
            updated += 1
        else:
            new["id"] = next_id([r["id"] for r in by_name.values()])
            new["chain"] = new["chain"] or "false"
            by_name[key] = new
            added += 1

    with TARGET.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=REQUIRED_COLUMNS)
        writer.writeheader()
        for r in by_name.values():
            writer.writerow({c: r.get(c, "") for c in REQUIRED_COLUMNS})

    print(f"新增 {added} 家，更新 {updated} 家，共 {len(by_name)} 家")
    if skipped:
        print("以下回覆有問題，已跳過，請手動確認：")
        for s in skipped:
            print("  -", s)

    similar = find_similar_names(r["name"] for r in by_name.values())
    if similar:
        print("以下店名很像，可能是同一家打錯字（確認後在 data/restaurants.csv 刪掉錯的那筆）：")
        for a, b in similar:
            print(f"  - {a} ／ {b}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("用法：python scripts/import_form.py 表單回覆.csv")
        sys.exit(1)
    main(sys.argv[1])
