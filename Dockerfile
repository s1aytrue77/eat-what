# 把程式包成容器映像檔，Cloud Run 就是跑這個映像檔
FROM python:3.12-slim

# 不產生 .pyc、輸出不緩衝（log 才會即時出現在 Cloud Logging）
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080

WORKDIR /app

# 先裝套件再複製程式碼：程式碼改了但套件沒改時，這層可以重用，建置比較快
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY data ./data
COPY main.py .

# 不用 root 身分執行，比較安全
RUN useradd --create-home appuser
USER appuser

# Cloud Run 會給 PORT 環境變數。
# 只開 1 個 worker（8 條執行緒）：抽籤排行目前存在記憶體裡，
# 多個 worker 會各記各的。要多開，請先把排行改存到 Firestore（見 docs/next-steps.md）。
CMD exec gunicorn --bind :$PORT --workers 1 --threads 8 --timeout 30 main:app
