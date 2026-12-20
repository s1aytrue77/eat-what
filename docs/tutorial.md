# 初學者逐步教學（Windows）

照順序做，每一章做完都有「確認」的方法，確認成功再往下。
卡住時把錯誤訊息整段複製下來問組員、老師或 AI，不要只說「壞了」。

| 章 | 內容 | 誰做 | 大約時間 |
| --- | --- | --- | --- |
| 1 | 安裝軟體 | A、B 各自 | 30 分鐘 |
| 2 | 在自己電腦跑起來 | A、B 各自 | 20 分鐘 |
| 3 | 放上 GitHub | B 建立，A 加入 | 30 分鐘 |
| 4 | 設定 GCP | B | 40 分鐘 |
| 5 | 設定 GitHub 自動部署 | B | 30 分鐘 |
| 6 | 日常開發流程 | A、B | 每次改東西都照做 |
| 7 | 監控與告警 | B | 40 分鐘 |
| 8 | 壓力測試 | A | 1 小時 |
| 9 | 省錢與收尾 | B | 10 分鐘 |

---

## 1. 安裝軟體

| 軟體 | 用來做什麼 |
| --- | --- |
| VS Code | 寫程式的編輯器 |
| Git | 版本控制，把程式碼推上 GitHub |
| Python 3.12 | 後端程式語言 |
| k6 | 壓力測試工具（第 8 章才用到，可以晚點裝） |

GCP 的指令用瀏覽器裡的 **Cloud Shell** 執行，不用在自己電腦裝 gcloud。
Docker 映像檔交給 GitHub Actions 建置，自己電腦也不用裝 Docker。

**安裝方式**：在開始選單搜尋「PowerShell」打開，一行一行貼上執行：

```powershell
winget install -e --id Microsoft.VisualStudioCode
winget install -e --id Git.Git
winget install -e --id Python.Python.3.12
winget install k6 --source winget
```

裝完**關掉 PowerShell 重新開一個**，新安裝的指令才會生效。

**確認**：

```powershell
git --version
python --version
```

各自印出版本號就成功。`python` 打開了 Microsoft Store 的話，到「設定 → 應用程式 → 進階應用程式設定 → 應用程式執行別名」，把兩個 python 相關的開關關掉。

第一次用 Git，要設定名字和 Email（會出現在 commit 紀錄上）：

```powershell
git config --global user.name "你的名字"
git config --global user.email "你的GitHub信箱"
```

---

## 2. 在自己電腦跑起來

1. 把這個專案資料夾解壓縮到好找的地方，例如 `C:\projects\eat-what`
2. 用 VS Code 打開這個資料夾（檔案 → 開啟資料夾）
3. 上方選單「終端機 → 新增終端機」，在下方的終端機輸入：

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
```

`python -m venv .venv` 會建立一個專案專用的 Python 環境，套件裝在裡面，不會弄亂電腦。
啟用後，終端機的開頭會出現 `(.venv)`。

> 出現「因為這個系統上已停用指令碼執行」的錯誤？先執行
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`，按 Y，再重新啟用一次。

4. 啟動服務：

```powershell
python main.py
```

**確認**：瀏覽器打開 http://localhost:8080 ，看到轉盤、按「轉！」能抽出一家店。
再打開 http://localhost:8080/healthz ，看到 `"status": "ok"`。

5. 按 `Ctrl + C` 停止服務，然後跑測試：

```powershell
python -m pytest
```

**確認**：最後一行是綠色的 `15 passed`。

以後每次打開 VS Code 要寫程式，都要先執行 `.venv\Scripts\activate`。

---

## 3. 放上 GitHub

**B 做：**

1. 登入 GitHub → 右上角「+」→「New repository」
2. 名稱填 `eat-what`，選 **Public**（公開）
   - 要留給下一屆使用，公開比較方便
   - 第 5 章的「部署前要核准」功能，免費帳號只有公開 repo 能用
   - 程式碼裡沒有密碼，金鑰會放在 GitHub Secrets，公開也安全
3. **不要**勾選「Add a README」，按「Create repository」
4. 在 VS Code 終端機（專案資料夾）執行，`你的帳號` 換成你的 GitHub 帳號：

```powershell
git init
git add .
git commit -m "第一版：今天吃什麼"
git branch -M main
git remote add origin https://github.com/你的帳號/eat-what.git
git push -u origin main
```

第一次 push 會跳出視窗要你登入 GitHub。

5. Repo 頁面 → Settings → Collaborators → 「Add people」，邀請 A

**A 做：**接受邀請信，然後把專案抓下來：

```powershell
cd C:\projects
git clone https://github.com/B的帳號/eat-what.git
cd eat-what
```

再照第 2 章建立 `.venv`、安裝套件、確認能跑。

**B 再做：保護 main 分支**（讓所有改動都要經過 Pull Request 和測試）

Settings → Branches →「Add branch ruleset」（或「Add rule」）：

- 目標分支：`main`
- 勾選「Require a pull request before merging」，Required approvals 設 1
- 勾選「Require status checks to pass」，加入 `test`（要先跑過一次 CI 才選得到，第 6 章發第一個 PR 後再回來補）

**確認**：GitHub 網頁上看得到所有檔案；點「Actions」分頁看得到 CI 和 Deploy 兩個 workflow。
Deploy 這時會失敗（還沒設定 GCP），正常，第 5 章會修好。

---

## 4. 設定 GCP

全部在瀏覽器完成。打開 https://console.cloud.google.com ，用你有試用額度的帳號登入。

### 4-1 建立專案

上方專案選單 →「新增專案」→ 名稱填 `eat-what` → 建立。
建立後記下**專案 ID**（可能是 `eat-what-123456` 這種，不一定等於名稱）。

### 4-2 打開 Cloud Shell

右上角的「>_」圖示，下方會開一個終端機。以下指令都在 Cloud Shell 裡執行。
先把專案 ID 和區域存成變數（`你的專案ID` 要換掉）：

```bash
export PROJECT_ID=你的專案ID
export REGION=asia-east1
gcloud config set project $PROJECT_ID
```

`asia-east1` 是彰化的機房，離緯育最近，網頁開起來比較快。

### 4-3 啟用服務、建立映像檔倉庫

```bash
gcloud services enable run.googleapis.com artifactregistry.googleapis.com

gcloud artifacts repositories create eat-what \
  --repository-format=docker \
  --location=$REGION \
  --description="今天吃什麼的映像檔"
```

### 4-4 建立給 GitHub 用的服務帳戶

GitHub Actions 要有權限才能幫你部署。我們建一個專用的「機器人帳號」，只給它需要的權限：

```bash
gcloud iam service-accounts create github-deployer --display-name="GitHub Actions 部署用"

SA=github-deployer@$PROJECT_ID.iam.gserviceaccount.com

for ROLE in roles/run.admin roles/artifactregistry.writer roles/iam.serviceAccountUser; do
  gcloud projects add-iam-policy-binding $PROJECT_ID \
    --member="serviceAccount:$SA" --role="$ROLE" --condition=None
done

gcloud iam service-accounts keys create key.json --iam-account=$SA
cat key.json
```

把 `cat key.json` 印出來的**整段內容**（從 `{` 到 `}`）複製起來，第 5 章要用。
複製完**馬上刪掉**這個檔案：

```bash
rm key.json
```

> 這把金鑰等於部署權限，**絕對不要**貼到聊天群組、寫進程式碼或 commit 到 Git。
> 建立金鑰時出現 `iam.disableServiceAccountKeyCreation` 錯誤，代表帳號有限制，改用
> Workload Identity Federation（見 `docs/next-steps.md`）。

### 4-5 設定預算通知

左上選單 →「帳單」→「預算與快訊」→「建立預算」：

- 金額填 NT$300（或你能接受的上限）
- 快訊門檻 50%、90%、100%
- **取消勾選**「在計算中納入抵免額」，才看得到實際燒了多少

**確認**：Cloud Shell 執行 `gcloud artifacts repositories list`，看得到 `eat-what`。

---

## 5. 設定 GitHub 自動部署

到 GitHub repo → Settings。

### 5-1 Secrets（機密）

左側「Secrets and variables → Actions」→「Secrets」分頁 →「New repository secret」：

| Name | Secret |
| --- | --- |
| `GCP_SA_KEY` | 第 4-4 步複製的整段 key.json 內容 |

### 5-2 Variables（一般設定）

同一頁切到「Variables」分頁 →「New repository variable」，新增兩個：

| Name | Value |
| --- | --- |
| `GCP_PROJECT_ID` | 你的專案 ID |
| `GCP_REGION` | `asia-east1` |

### 5-3 Environments（環境）

左側「Environments」→「New environment」，建立兩個：

- `staging`：直接建立，不用設定
- `production`：勾選「Required reviewers」，加入你們兩個人，再勾「Prevent self-review」

這樣部署到正式環境前，一定要**另一個人**按核准，符合老師要的「測試環境驗過才上線」。

### 5-4 第一次部署

Actions 分頁 → 左側點「Deploy」→ 右邊「Run workflow」→ 選 main → Run。

依序會看到 test → build → deploy-staging → deploy-production（停下來等核准）。
點進 deploy-staging 的「冒煙測試」步驟，log 裡有 **staging 網址**，打開看看。
沒問題就請另一個人到這次執行的頁面按「Review deployments」→ 勾 production →「Approve and deploy」。

**確認**：deploy-production 的 log 印出**正式網址**，打開能用。把正式網址分享到班上群組。
staging 網頁左上角會有黃色的「staging」標籤，正式網址則沒有，不會搞混。

---

## 6. 日常開發流程

每次要改任何東西（程式、餐廳資料、文件），都照這個流程：

```powershell
git checkout main
git pull                              # 先拿到最新版
git checkout -b feature/排行顯示類別   # 開新分支，名字描述要做的事

# ……改程式……
python -m pytest                      # 本機先測

git add .
git commit -m "排行榜顯示料理分類"
git push -u origin feature/排行顯示類別
```

然後：

1. GitHub 上會出現「Compare & pull request」按鈕，按下去發 PR，寫清楚改了什麼
2. CI 自動跑測試，出現綠色勾勾
3. **另一個人** review：看程式碼、留言、按 Approve
4. 按「Merge」合併到 main
5. Deploy 自動跑：部署 staging →（打開 staging 確認）→ 核准 → 上 production

**回滾（上線後發現壞了）**：Cloud Shell 執行

```bash
gcloud run revisions list --service eat-what --region asia-east1
gcloud run services update-traffic eat-what --region asia-east1 --to-revisions=上一版的名稱=100
```

流量會立刻切回上一版。之後再用正常流程修好、重新部署。
期末報告可以示範一次回滾，這是很好的加分點。

---

## 7. 監控與告警

Cloud Run 本身就會記錄請求數、延遲、錯誤率、執行個體數，**不用額外架任何東西**。

### 7-1 看內建指標

GCP Console → Cloud Run → 點 `eat-what` →「指標」分頁。
重點看：要求數、要求延遲（p95）、容器執行個體數、5xx 錯誤。

### 7-2 自訂儀表板

左上選單 →「Monitoring」→「資訊主頁」→「建立資訊主頁」，加入以下圖表
（「新增小工具」→ 搜尋 Cloud Run Revision）：

| 圖表 | 指標 | 為什麼看它 |
| --- | --- | --- |
| 每秒請求數 | Request count | 看午餐時段的流量高峰 |
| 延遲 p95 | Request latencies，彙整選 95th percentile | 使用者等多久 |
| 錯誤率 | Request count，篩選 response_code_class = 5xx | 有沒有壞掉 |
| 執行個體數 | Instance count | 流量大時有沒有自動擴展 |

### 7-3 告警

「Monitoring → 快訊 → 建立政策」，建立兩條（門檻是初稿，壓測後再調整）：

- 5xx 錯誤每分鐘超過 5 次，持續 5 分鐘
- 延遲 p95 超過 1 秒，持續 5 分鐘

通知管道先選 Email（加你們兩個的信箱）。

### 7-4 網站存活檢查

「Monitoring → 運作時間檢查 → 建立」，網址填 `正式網址/healthz`，每 5 分鐘檢查一次，掛掉就寄信。

### 7-5 業務指標（加分）

打開 `正式網址/metrics`，裡面的 `eatwhat_draws_total` 是各分類被抽中的次數。
想用 Prometheus + Grafana 畫成圖，見 `docs/next-steps.md`。

---

## 8. 壓力測試

> **只打 staging，不要打 production**，免得影響真的在用的同學。

### 8-1 跑基準測試

```powershell
k6 run -e BASE_URL=https://你的staging網址 -e SCENARIO=baseline loadtest/lunch_peak.js
```

跑 2 分鐘，5 個虛擬使用者。看最後的報告：

- `http_req_duration` 的 `p(95)`：95% 的請求花多久
- `http_req_failed`：錯誤率
- `checks`：每個檢查的成功率

### 8-2 跑午餐尖峰

```powershell
k6 run -e BASE_URL=https://你的staging網址 -e SCENARIO=lunch_peak loadtest/lunch_peak.js
```

7 分鐘內從 0 爬到 200 人再退去。跑的同時打開 GCP 的 Cloud Run 指標頁，觀察執行個體數有沒有增加。

### 8-3 對照實驗：限制擴展

把 staging 的最大執行個體數改成 1，再跑一次尖峰：

```bash
gcloud run services update eat-what-staging --region asia-east1 --max-instances 1
```

比較兩次的延遲和錯誤率，就能用數據說明「自動擴展」的效果。測完改回 2。

### 8-4 整理成報告

| 情境 | 最多同時人數 | p95 延遲 | 錯誤率 | 最多執行個體 |
| --- | --- | --- | --- | --- |
| 基準 | 5 | | | |
| 午餐尖峰 | 200 | | | |
| 尖峰＋限制 1 台 | 200 | | | |

附上 k6 輸出和 GCP 指標截圖，寫結論：瓶頸在哪、門檻要怎麼調、如果全緯育一起用撐不撐得住。

---

## 9. 省錢與收尾

- Cloud Run 沒人用時會自動縮到 0 台，**不用特別關**
- Cloud Run 每月有免費額度（200 萬次請求，以及一定量的 CPU 和記憶體），這個專題的用量應該在額度內
- Artifact Registry 每次部署都會多一個映像檔，超過免費的 0.5 GB 才收費。偶爾到「Artifact Registry → eat-what」刪掉舊的映像檔
- 壓測時 `--max-instances` 有上限（staging 2 台、production 5 台），不會因為壓太大爆預算
- 課程結束要交接給下一屆：在 GitHub 把下一屆同學加為 Collaborator，GCP 專案的 IAM 加入他們的帳號
