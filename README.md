# 今天吃什麼

> **正式網站**：https://s1aytrue77.github.io/eat-what/ （GitHub Pages，免費）
> 店家資料來自 Google 表單連結的試算表，每天早上 5 點由 `.github/workflows/pages.yml` 自動同步。
> 維護方式見交接文件；GCP 版本（`deploy.yml`）保留給想練習雲端部署的人，只會手動觸發。

緯育周邊的美食地圖＋抽籤轉盤。每天中午不用再花時間討論吃什麼，打開網頁轉一下就決定。

這個專案是緯育日間班的 DevOps 團隊專題，目標是做一個每一屆同學都能繼續使用、繼續維護的服務：

- 程式碼和餐廳資料都在 GitHub，有版本紀錄
- 合併到 main 就自動測試、部署到 GCP Cloud Run
- 有監控、有告警、有壓力測試報告
- 新同學照著 `docs/` 的文件就能接手

## 功能

| 功能 | 說明 |
| --- | --- |
| 篩選 | 料理分類、走路幾分鐘內、預算、排除連鎖店 |
| 轉盤抽籤 | 最近 7 天吃過的分類機率降低，3 天內吃過的店可以排除 |
| 美食清單 | 依分類列出所有店家，點店名開 Google 地圖 |
| 熱門排行 | 大家最常抽到哪幾家 |

「最近吃過」存在每個人自己的瀏覽器裡，不用註冊登入。

## 專案結構

```
app/                Flask 後端與網頁
  __init__.py       API 路由
  data.py           讀取、檢查餐廳清單
  draw.py           篩選與抽籤邏輯
  metrics.py        監控指標（/metrics）
  static/           轉盤網頁（HTML、CSS、JavaScript）
data/restaurants.csv  餐廳清單（改這個檔就能新增店家）
scripts/import_form.py  把 Google 表單回覆匯入餐廳清單
tests/              自動測試
loadtest/           k6 壓力測試劇本
.github/workflows/  CI/CD 設定
Dockerfile          容器映像檔設定
docs/               教學與文件
```

## 快速開始（Windows）

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
python main.py
```

打開 http://localhost:8080 就能看到轉盤。跑測試：`python -m pytest`

完整步驟（從安裝軟體到部署上 GCP）請看 [docs/tutorial.md](docs/tutorial.md)。

## 文件

- [docs/tutorial.md](docs/tutorial.md)：初學者逐步教學（Windows）
- [docs/google-form.md](docs/google-form.md)：美食清單怎麼收集、Google 表單題目
- [docs/team-decisions.md](docs/team-decisions.md)：組內要討論決定的事
- [docs/next-steps.md](docs/next-steps.md)：之後可以加的功能與加分項

## API

| 方法 | 路徑 | 說明 |
| --- | --- | --- |
| GET | `/api/categories` | 料理分類與每類幾家 |
| GET | `/api/restaurants?category=日式&max_walk=10&max_price=2` | 餐廳清單 |
| POST | `/api/draw` | 抽一家，body 範例：`{"categories": ["麵食"], "max_walk": 10}` |
| GET | `/api/stats` | 被抽中次數排行 |
| GET | `/healthz` | 健康檢查，回傳版本與環境 |
| GET | `/metrics` | Prometheus 格式的監控指標 |
