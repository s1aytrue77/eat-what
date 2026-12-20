"""簡易監控指標，輸出成 Prometheus 看得懂的文字格式（/metrics）。

Cloud Run 本身就會在 Cloud Monitoring 記錄請求數、延遲、錯誤率；
這裡另外記「業務指標」：抽籤次數、各分類被抽中的次數。
"""

import threading
from collections import defaultdict

# 延遲的分組（秒），用來畫延遲分布
LATENCY_BUCKETS = [0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5]


class Metrics:
    def __init__(self):
        self._lock = threading.Lock()
        self.requests = defaultdict(int)  # (path, status) -> 次數
        self.latency_counts = defaultdict(lambda: [0] * (len(LATENCY_BUCKETS) + 1))
        self.latency_sum = defaultdict(float)
        self.draws = defaultdict(int)  # category -> 次數
        self.draws_by_restaurant = defaultdict(int)  # restaurant id -> 次數

    def record_request(self, path, status, seconds):
        with self._lock:
            self.requests[(path, status)] += 1
            counts = self.latency_counts[path]
            for i, bound in enumerate(LATENCY_BUCKETS):
                if seconds <= bound:
                    counts[i] += 1
                    break
            else:
                counts[-1] += 1
            self.latency_sum[path] += seconds

    def record_draw(self, restaurant):
        with self._lock:
            self.draws[restaurant.category] += 1
            self.draws_by_restaurant[restaurant.id] += 1

    def top_restaurants(self, limit=10):
        with self._lock:
            items = sorted(self.draws_by_restaurant.items(), key=lambda kv: kv[1], reverse=True)
        return items[:limit]

    def render(self):
        lines = [
            "# HELP eatwhat_http_requests_total HTTP 請求數",
            "# TYPE eatwhat_http_requests_total counter",
        ]
        with self._lock:
            for (path, status), count in sorted(self.requests.items()):
                lines.append(f'eatwhat_http_requests_total{{path="{path}",status="{status}"}} {count}')

            lines += [
                "# HELP eatwhat_http_request_seconds 請求處理時間",
                "# TYPE eatwhat_http_request_seconds histogram",
            ]
            for path, counts in sorted(self.latency_counts.items()):
                running = 0
                for bound, c in zip(LATENCY_BUCKETS, counts):
                    running += c
                    lines.append(f'eatwhat_http_request_seconds_bucket{{path="{path}",le="{bound}"}} {running}')
                running += counts[-1]
                lines.append(f'eatwhat_http_request_seconds_bucket{{path="{path}",le="+Inf"}} {running}')
                lines.append(f'eatwhat_http_request_seconds_sum{{path="{path}"}} {self.latency_sum[path]:.6f}')
                lines.append(f'eatwhat_http_request_seconds_count{{path="{path}"}} {running}')

            lines += [
                "# HELP eatwhat_draws_total 抽籤次數（依料理分類）",
                "# TYPE eatwhat_draws_total counter",
            ]
            for category, count in sorted(self.draws.items()):
                lines.append(f'eatwhat_draws_total{{category="{category}"}} {count}')
        return "\n".join(lines) + "\n"
