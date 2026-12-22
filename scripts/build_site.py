"""產生 GitHub Pages 要放的靜態網站到 _site/ 資料夾。

    python scripts/build_site.py

做的事：把 app/static 的網頁檔案複製過去，再把 data/restaurants.csv 轉成 restaurants.json。
CSV 格式有錯會直接失敗，壞掉的資料就不會上線。
"""

import json
import shutil
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.data import load_restaurants, site_payload  # noqa: E402

OUT = ROOT / "_site"
TAIPEI = timezone(timedelta(hours=8))


def main():
    restaurants = load_restaurants()
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(ROOT / "app" / "static", OUT)
    updated_at = datetime.now(TAIPEI).strftime("%Y-%m-%d")
    payload = site_payload(restaurants, updated_at=updated_at)
    (OUT / "restaurants.json").write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    print(f"網站產生在 {OUT}，共 {len(restaurants)} 家營業中的店")


if __name__ == "__main__":
    main()
