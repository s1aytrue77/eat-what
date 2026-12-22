"""從 Google 試算表（表單回覆）重建 data/restaurants.csv。

GitHub Actions 每天自動跑一次，也可以在本機手動跑：
    python scripts/sync_sheet.py 網址或檔案

網址是試算表「發布到網路」的 CSV 連結。沒給參數時讀環境變數 SHEET_CSV_URL。

規則（交接文件也有寫）：
  - 試算表是唯一的資料來源：在試算表刪掉一列，那家店就會從網站消失
  - 同一家店（店名相同）有好幾列時，後面的蓋過前面的；空白格保留前面的資料
  - 「這家店還有在營業嗎」填「已經收掉了」，那家店就不會出現在轉盤
  - 格式錯的列會跳過，並印出是第幾列、哪裡錯
  - 已經存在的店沿用原本的 id，使用者瀏覽器裡的「最近吃過」才不會亂掉
"""

import csv
import io
import os
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from import_form import TARGET, convert, find_similar_names, next_id, normalize_name  # noqa: E402

from app.data import REQUIRED_COLUMNS  # noqa: E402

# 新的清單如果比原本少了超過這個比例，就不更新。
# 防止試算表被誤刪、或發布連結壞掉時，網站整個變空。
MAX_SHRINK = 0.3


def read_source(source):
    if source.startswith("http"):
        with urllib.request.urlopen(source, timeout=30) as res:
            text = res.read().decode("utf-8-sig")
    else:
        text = Path(source).read_text(encoding="utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(text)))
    # 題目前後多打的空白不影響對應
    return [{(k or "").strip(): v for k, v in row.items()} for row in rows]


def build(responses, current):
    """回傳 (新的店家清單, 跳過的列)。current 是現在的 restaurants.csv，用來沿用 id。"""
    old_ids = {normalize_name(r["name"]): r["id"] for r in current}
    used_ids = list(old_ids.values())
    by_name, skipped = {}, []
    for line_no, row in enumerate(responses, start=2):
        try:
            new = convert(row)
        except ValueError as e:
            skipped.append(f"第 {line_no} 列（{row.get('店名', '')}）：{e}")
            continue
        if not new["map_url"].startswith("http"):
            new["map_url"] = ""  # 填錯格（例如貼成地址）就不要，網頁會改用店名搜尋
        key = normalize_name(new["name"])
        if key in by_name:
            by_name[key].update({k: v for k, v in new.items() if v})
            continue
        if key in old_ids:
            new["id"] = old_ids[key]
        else:
            new["id"] = next_id(used_ids)
            used_ids.append(new["id"])
        new["chain"] = new["chain"] or "false"
        by_name[key] = new
    return list(by_name.values()), skipped


def main(source):
    with TARGET.open(encoding="utf-8-sig", newline="") as f:
        current = list(csv.DictReader(f))

    restaurants, skipped = build(read_source(source), current)

    if current and len(restaurants) < len(current) * (1 - MAX_SHRINK):
        print(f"新清單只有 {len(restaurants)} 家，原本有 {len(current)} 家，一次少太多，這次不更新。")
        print("請檢查試算表是不是被誤刪，或「發布到網路」的連結是不是壞了。")
        sys.exit(1)

    with TARGET.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=REQUIRED_COLUMNS)
        writer.writeheader()
        for r in restaurants:
            writer.writerow({c: r.get(c, "") for c in REQUIRED_COLUMNS})

    active = sum(r["active"] == "true" for r in restaurants)
    print(f"同步完成：共 {len(restaurants)} 家，營業中 {active} 家（原本 {len(current)} 家）")
    if skipped:
        print("以下列格式有問題，沒有放上網站，請到試算表修正：")
        for s in skipped:
            print("  -", s)
    similar = find_similar_names(r["name"] for r in restaurants)
    if similar:
        print("以下店名很像，可能是同一家（確認後到試算表刪掉錯的那列）：")
        for a, b in similar:
            print(f"  - {a} ／ {b}")


if __name__ == "__main__":
    source = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("SHEET_CSV_URL", "")
    if not source:
        print("用法：python scripts/sync_sheet.py 網址或檔案（或設定環境變數 SHEET_CSV_URL）")
        sys.exit(1)
    main(source)
