"""程式進入點。

本機開發：python main.py，然後打開 http://localhost:8080
雲端（Docker / Cloud Run）：由 gunicorn 執行 main:app
"""

import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="127.0.0.1", port=port, debug=True)
