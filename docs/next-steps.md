# 之後可以加的功能與加分項

第一版刻意做得很簡單，先把整條 CI/CD、監控、壓測跑通。
下面依「建議順序」排，做之前先開 Issue 討論。

## 1. 排行改存 Firestore（建議第一個做）

**現在的問題**：「大家最常抽到」的次數存在記憶體裡。Cloud Run 重新部署、或縮到 0 台再啟動，排行就歸零；
流量大開多台時，每台也各記各的。

**做法**：用 Firestore（GCP 的 NoSQL 資料庫，有免費額度）存每家店被抽中的次數。

- 啟用 Firestore：Cloud Shell 執行 `gcloud firestore databases create --location=asia-east1`
- `requirements.txt` 加 `google-cloud-firestore`
- 在 `app/metrics.py` 的 `record_draw` 和 `top_restaurants` 改成讀寫 Firestore
- 服務帳戶要加 `roles/datastore.user` 權限
- 改完之後 Dockerfile 的 gunicorn 就能放心開多個 worker

## 2. 改用 Workload Identity Federation（資安加分）

現在 GitHub 用一把服務帳戶金鑰登入 GCP，金鑰外洩就有風險。
Workload Identity Federation 讓 GitHub Actions 不用金鑰就能登入，是官方推薦做法。
搜尋「google-github-actions auth workload identity federation」照官方步驟設定，
再把 `deploy.yml` 的 `credentials_json` 換成 `workload_identity_provider` 和 `service_account`。

## 3. Prometheus + Grafana（監控加分）

如果老師要求用 Prometheus + Grafana：

- 服務已經有 `/metrics`，格式就是 Prometheus 的
- 最簡單的展示方式：在一台 e2-micro VM（免費額度只限 us-west1、us-central1、us-east1）用 Docker Compose 跑 Prometheus + Grafana，
  Prometheus 定時抓 `正式網址/metrics`
- 注意：Cloud Run 開多台時，每次抓到的是其中一台的數字。正式做法是用 Google Cloud Managed Service for Prometheus

## 4. AIOps（加分項）

告警發生時，自動抓最近的錯誤 log 給 AI 摘要，寄到群組：

- Cloud Monitoring 告警 → Pub/Sub → Cloud Run Functions
- Function 用 Cloud Logging API 抓最近 15 分鐘的錯誤
- 丟給 AI API 產生「發生什麼事、可能原因、建議處理」的摘要
- 發到 Discord webhook

## 5. 揪團模式

一群人一起決定：產生一個房間代碼，每個人加入後各自否決不想吃的分類，最後一起轉。
需要先做完第 1 項（要有資料庫）。

## 6. 給下一屆的交接清單

- [ ] README 和 docs 是最新的
- [ ] GitHub 加入下一屆同學為 Collaborator
- [ ] GCP 專案 IAM 加入下一屆同學，或交接帳單帳戶
- [ ] 寫一份「目前已知問題」放在 GitHub Issues
