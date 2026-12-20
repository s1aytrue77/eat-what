// 壓力測試劇本：午餐尖峰
// 模擬 11:50–12:10 大家同時打開網頁抽籤。
//
// 執行（只打 staging，不要打 production）：
//   k6 run -e BASE_URL=https://你的-staging-網址 loadtest/lunch_peak.js
//
// 想只跑基準測試：加上 -e SCENARIO=baseline

import http from "k6/http";
import { check, sleep } from "k6";

const BASE_URL = __ENV.BASE_URL || "http://localhost:8080";
const CATEGORIES = ["便當自助餐", "飯類", "麵食", "小吃", "日式", "韓式", "美式速食", "早午餐", "火鍋"];

const scenarios = {
  // 1. 基準：少量固定流量，看平常狀態
  baseline: {
    executor: "constant-vus",
    vus: 5,
    duration: "2m",
  },
  // 2. 午餐尖峰：幾分鐘內爬到高峰，維持一段時間，再退去
  lunch_peak: {
    executor: "ramping-vus",
    startVUs: 0,
    stages: [
      { duration: "1m", target: 20 }, // 11:50 開始有人在問
      { duration: "2m", target: 200 }, // 11:55 大家一起打開
      { duration: "3m", target: 200 }, // 12:00 尖峰
      { duration: "1m", target: 0 }, // 12:10 都去吃飯了
    ],
    startTime: "2m", // 基準跑完才開始
  },
};

const selected = __ENV.SCENARIO ? { [__ENV.SCENARIO]: scenarios[__ENV.SCENARIO] } : scenarios;
if (__ENV.SCENARIO) selected[__ENV.SCENARIO].startTime = "0s";

export const options = {
  scenarios: selected,
  // 門檻（初稿）：沒達到 k6 會回報失敗，跑完再依實測調整
  thresholds: {
    http_req_duration: ["p(95)<500"], // 95% 的請求在 0.5 秒內
    http_req_failed: ["rate<0.01"], // 錯誤率低於 1%
  },
};

// 「沒有符合條件的餐廳」會回 404，這是正常結果，不算錯誤
http.setResponseCallback(http.expectedStatuses(200, 404));

export default function () {
  // 一個人打開網頁：讀分類、讀清單、轉一次
  const home = http.get(`${BASE_URL}/api/categories`);
  check(home, { "分類讀取成功": (r) => r.status === 200 });

  const pick = CATEGORIES[Math.floor(Math.random() * CATEGORIES.length)];
  const list = http.get(`${BASE_URL}/api/restaurants?category=${encodeURIComponent(pick)}&max_walk=10`);
  check(list, { "清單讀取成功": (r) => r.status === 200 });

  sleep(Math.random() * 3 + 1); // 看一下選項

  const draw = http.post(
    `${BASE_URL}/api/draw`,
    JSON.stringify({ categories: Math.random() < 0.5 ? [pick] : [], max_walk: 10 }),
    { headers: { "Content-Type": "application/json" } },
  );
  check(draw, { "抽籤成功": (r) => r.status === 200 || r.status === 404 });

  sleep(Math.random() * 5 + 3); // 討論結果，可能再抽一次
}
