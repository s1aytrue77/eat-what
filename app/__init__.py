"""「今天吃什麼」的 Flask 網頁服務。

API 一覽：
  GET  /                    轉盤網頁
  GET  /api/categories      料理分類與每類幾家
  GET  /api/restaurants     餐廳清單（可篩選，exclude_chain=1 排除連鎖店）
  POST /api/draw            抽一家
  GET  /api/stats           被抽中次數排行
  GET  /healthz             健康檢查（CI/CD 部署後的冒煙測試會打這支）
  GET  /metrics             監控指標（Prometheus 格式）
"""

import os
import time

from flask import Flask, Response, g, jsonify, request, send_from_directory

from .data import CATEGORIES, PRICE_LABELS, load_restaurants, site_payload
from .draw import draw_one, filter_restaurants
from .metrics import Metrics


def _int_or_none(value):
    if value in (None, ""):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def create_app(csv_path=None):
    app = Flask(__name__, static_folder="static", static_url_path="")
    app.json.ensure_ascii = False  # 讓 JSON 直接顯示中文

    restaurants = load_restaurants(csv_path) if csv_path else load_restaurants()
    by_id = {r.id: r for r in restaurants}
    metrics = Metrics()

    app.config["RESTAURANTS"] = restaurants
    app.config["METRICS"] = metrics

    # ---------- 每個請求都記錄處理時間 ----------
    @app.before_request
    def _start_timer():
        g.start = time.perf_counter()

    @app.after_request
    def _record(response):
        if request.path != "/metrics":
            # 用路由樣板當標籤（例如 /static/<path:filename>），避免標籤數量爆炸
            path = request.url_rule.rule if request.url_rule else "unmatched"
            metrics.record_request(path, response.status_code, time.perf_counter() - g.start)
        return response

    # ---------- 網頁 ----------
    @app.get("/")
    def index():
        return send_from_directory(app.static_folder, "index.html")

    @app.get("/restaurants.json")
    def restaurants_json():
        # 跟 GitHub Pages 上的 restaurants.json 同一個格式（scripts/build_site.py 產生）
        return jsonify(site_payload(restaurants, updated_at="本機測試"))

    # ---------- API ----------
    @app.get("/api/categories")
    def categories():
        counts = {c: 0 for c in CATEGORIES}
        for r in restaurants:
            counts[r.category] += 1
        return jsonify(
            categories=[{"name": c, "count": counts[c]} for c in CATEGORIES],
            price_levels=[{"level": k, "label": v} for k, v in PRICE_LABELS.items()],
            environment=os.environ.get("APP_ENV", "local"),
        )

    @app.get("/api/restaurants")
    def list_restaurants():
        result = filter_restaurants(
            restaurants,
            categories=request.args.getlist("category"),
            max_walk=_int_or_none(request.args.get("max_walk")),
            max_price=_int_or_none(request.args.get("max_price")),
            exclude_chain=request.args.get("exclude_chain") in ("1", "true"),
        )
        result = sorted(result, key=lambda r: (CATEGORIES.index(r.category), r.walk_minutes))
        return jsonify(restaurants=[r.to_dict() for r in result], count=len(result))

    @app.post("/api/draw")
    def draw():
        body = request.get_json(silent=True) or {}
        candidates = filter_restaurants(
            restaurants,
            categories=body.get("categories") or [],
            max_walk=_int_or_none(body.get("max_walk")),
            max_price=_int_or_none(body.get("max_price")),
            exclude_ids=body.get("exclude_ids") or [],
            exclude_chain=bool(body.get("exclude_chain")),
        )
        picked = draw_one(candidates, recent_categories=body.get("recent_categories") or [])
        if picked is None:
            return jsonify(error="沒有符合條件的餐廳，放寬一下條件再抽一次"), 404
        metrics.record_draw(picked)
        return jsonify(
            restaurant=picked.to_dict(),
            candidates=[{"id": r.id, "name": r.name, "category": r.category} for r in candidates],
        )

    @app.get("/api/stats")
    def stats():
        top = [
            {"id": rid, "name": by_id[rid].name, "category": by_id[rid].category, "draws": n}
            for rid, n in metrics.top_restaurants(10)
            if rid in by_id
        ]
        return jsonify(top=top)

    # ---------- 維運用 ----------
    @app.get("/healthz")
    def healthz():
        return jsonify(
            status="ok",
            restaurants=len(restaurants),
            version=os.environ.get("APP_VERSION", "dev"),
            environment=os.environ.get("APP_ENV", "local"),
        )

    @app.get("/metrics")
    def prometheus_metrics():
        return Response(metrics.render(), mimetype="text/plain; version=0.0.4")

    return app
