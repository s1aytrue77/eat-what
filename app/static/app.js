// 「今天吃什麼」前端：篩選、轉盤、紀錄。
// 「最近吃過」存在使用者自己的瀏覽器（localStorage），不用登入、也不用資料庫。

const HISTORY_KEY = "eatwhat-history";
const RECENT_EXCLUDE_DAYS = 3; // 幾天內吃過的店不抽
const RECENT_CATEGORY_DAYS = 7; // 幾天內吃過的分類機率降低
const WHEEL_MAX_SLICES = 16; // 轉盤最多畫幾格，太多字會擠在一起
const COLORS = ["#f6c7b0", "#fbe2b8", "#cfe5c4", "#c8dff0", "#e7d3ef", "#f7d0d9", "#d8e8e0", "#f3dcc4"];

const state = {
  categories: [],
  selected: new Set(),
  wheelItems: [],
  rotation: 0,
  spinning: false,
  lastPick: null,
};

const $ = (id) => document.getElementById(id);

// ---------- 使用者紀錄（存在瀏覽器） ----------
function loadHistory() {
  try {
    return JSON.parse(localStorage.getItem(HISTORY_KEY)) || [];
  } catch {
    return [];
  }
}

function saveHistory(list) {
  try {
    localStorage.setItem(HISTORY_KEY, JSON.stringify(list.slice(0, 30)));
  } catch {
    // 無痕模式等情況存不了，忽略即可
  }
}

function daysAgo(iso) {
  return (Date.now() - new Date(iso).getTime()) / 86400000;
}

function recentIds() {
  return loadHistory().filter((h) => daysAgo(h.at) <= RECENT_EXCLUDE_DAYS).map((h) => h.id);
}

function recentCategories() {
  return [...new Set(loadHistory().filter((h) => daysAgo(h.at) <= RECENT_CATEGORY_DAYS).map((h) => h.category))];
}

// ---------- 篩選條件 ----------
function currentFilters() {
  return {
    categories: [...state.selected],
    max_walk: $("max-walk").value || null,
    max_price: $("max-price").value || null,
    exclude_ids: $("skip-recent").checked ? recentIds() : [],
    exclude_chain: $("skip-chain").checked,
    recent_categories: recentCategories(),
  };
}

function queryString(filters) {
  const params = new URLSearchParams();
  filters.categories.forEach((c) => params.append("category", c));
  if (filters.max_walk) params.set("max_walk", filters.max_walk);
  if (filters.max_price) params.set("max_price", filters.max_price);
  if (filters.exclude_chain) params.set("exclude_chain", "1");
  return params.toString();
}

async function api(path, options) {
  const res = await fetch(path, options);
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || "伺服器出了點問題，稍後再試");
  return data;
}

// ---------- 畫面：分類按鈕 ----------
function renderChips() {
  const box = $("category-chips");
  box.innerHTML = "";
  const all = document.createElement("button");
  all.className = "chip";
  all.textContent = "都可以";
  all.setAttribute("aria-pressed", String(state.selected.size === 0));
  all.onclick = () => {
    state.selected.clear();
    renderChips();
    refreshCandidates();
  };
  box.appendChild(all);

  state.categories.forEach((c) => {
    const chip = document.createElement("button");
    chip.className = "chip";
    chip.textContent = `${c.name} ${c.count}`;
    chip.disabled = c.count === 0;
    chip.setAttribute("aria-pressed", String(state.selected.has(c.name)));
    chip.onclick = () => {
      state.selected.has(c.name) ? state.selected.delete(c.name) : state.selected.add(c.name);
      renderChips();
      refreshCandidates();
    };
    box.appendChild(chip);
  });
}

// ---------- 畫面：轉盤 ----------
function drawWheel() {
  const canvas = $("wheel");
  const ctx = canvas.getContext("2d");
  const size = canvas.width;
  const r = size / 2 - 8;
  ctx.clearRect(0, 0, size, size);
  ctx.save();
  ctx.translate(size / 2, size / 2);
  ctx.rotate(state.rotation);

  const items = state.wheelItems;
  if (items.length === 0) {
    ctx.beginPath();
    ctx.arc(0, 0, r, 0, Math.PI * 2);
    ctx.fillStyle = "#eee";
    ctx.fill();
    ctx.restore();
    ctx.fillStyle = "#7a6f66";
    ctx.font = "28px system-ui, sans-serif";
    ctx.textAlign = "center";
    ctx.fillText("沒有符合的店", size / 2, size / 2 + 10);
    return;
  }

  const seg = (Math.PI * 2) / items.length;
  items.forEach((item, i) => {
    ctx.beginPath();
    ctx.moveTo(0, 0);
    ctx.arc(0, 0, r, i * seg, (i + 1) * seg);
    ctx.closePath();
    ctx.fillStyle = COLORS[i % COLORS.length];
    ctx.fill();
    ctx.strokeStyle = "#fff";
    ctx.lineWidth = 3;
    ctx.stroke();

    ctx.save();
    ctx.rotate(i * seg + seg / 2);
    ctx.fillStyle = "#2b2520";
    ctx.font = `${items.length > 10 ? 22 : 28}px system-ui, sans-serif`;
    ctx.textAlign = "right";
    ctx.textBaseline = "middle";
    const label = item.name.length > 7 ? item.name.slice(0, 7) + "…" : item.name;
    ctx.fillText(label, r - 20, 0);
    ctx.restore();
  });

  ctx.beginPath();
  ctx.arc(0, 0, 34, 0, Math.PI * 2);
  ctx.fillStyle = "#fff";
  ctx.fill();
  ctx.restore();
}

function pickWheelItems(candidates, mustInclude) {
  if (candidates.length <= WHEEL_MAX_SLICES) return candidates;
  // 候選太多時只畫一部分，但一定包含抽中的那家
  const others = candidates.filter((c) => !mustInclude || c.id !== mustInclude.id);
  const shuffled = others.sort(() => Math.random() - 0.5).slice(0, WHEEL_MAX_SLICES - (mustInclude ? 1 : 0));
  if (mustInclude) shuffled.splice(Math.floor(Math.random() * shuffled.length), 0, mustInclude);
  return shuffled;
}

function spinTo(index) {
  return new Promise((resolve) => {
    const n = state.wheelItems.length;
    const seg = (Math.PI * 2) / n;
    // 指針在正上方（-90 度），讓抽中那格的中心停在指針下
    const center = index * seg + seg / 2;
    const base = -Math.PI / 2 - center;
    const start = state.rotation;
    const turns = 5 * Math.PI * 2;
    let target = base;
    while (target < start + turns) target += Math.PI * 2;

    const duration = 3200;
    const t0 = performance.now();
    function frame(now) {
      const t = Math.min((now - t0) / duration, 1);
      const eased = 1 - Math.pow(1 - t, 3);
      state.rotation = start + (target - start) * eased;
      drawWheel();
      if (t < 1) requestAnimationFrame(frame);
      else resolve();
    }
    requestAnimationFrame(frame);
  });
}

// ---------- 畫面：結果、紀錄、排行、清單 ----------
function mapLink(r) {
  if (r.map_url) return r.map_url;
  const q = encodeURIComponent(`${r.name} ${r.address}`.trim());
  return `https://www.google.com/maps/search/?api=1&query=${q}`;
}

function showResult(r) {
  state.lastPick = r;
  $("result").hidden = false;
  $("result-name").textContent = r.name;
  $("result-meta").textContent = `${r.category}${r.chain ? "（連鎖）" : ""} · ${r.price_label} · 走路約 ${r.walk_minutes} 分鐘`;
  $("result-note").textContent = r.note || "";
  $("result-map").href = mapLink(r);
  $("accept").disabled = false;
  $("accept").textContent = "就吃這家";
}

function renderHistory() {
  const list = $("history");
  const items = loadHistory().slice(0, 7);
  list.innerHTML = items.length ? "" : "<li class='muted'>還沒有紀錄，按「就吃這家」就會記下來</li>";
  items.forEach((h) => {
    const li = document.createElement("li");
    const d = new Date(h.at);
    li.textContent = `${d.getMonth() + 1}/${d.getDate()} ${h.name}（${h.category}）`;
    list.appendChild(li);
  });
}

async function renderRanking() {
  const list = $("ranking");
  try {
    const { top } = await api("/api/stats");
    list.innerHTML = top.length ? "" : "<li class='muted'>還沒有人抽過</li>";
    top.forEach((t) => {
      const li = document.createElement("li");
      li.textContent = `${t.name}（${t.category}）抽中 ${t.draws} 次`;
      list.appendChild(li);
    });
  } catch {
    list.innerHTML = "<li class='muted'>暫時讀不到排行</li>";
  }
}

async function renderAllList() {
  const box = $("all-list");
  const { restaurants } = await api("/api/restaurants");
  box.innerHTML = "";
  const groups = {};
  restaurants.forEach((r) => (groups[r.category] ||= []).push(r));
  Object.entries(groups).forEach(([cat, items]) => {
    const div = document.createElement("div");
    div.className = "group";
    const h = document.createElement("h3");
    h.textContent = `${cat}（${items.length}）`;
    const ul = document.createElement("ul");
    ul.className = "list";
    items.forEach((r) => {
      const li = document.createElement("li");
      const a = document.createElement("a");
      a.href = mapLink(r);
      a.target = "_blank";
      a.rel = "noopener";
      a.textContent = r.name;
      li.appendChild(a);
      li.append(`${r.chain ? "（連鎖）" : ""} · ${r.price_label} · ${r.walk_minutes} 分鐘`);
      ul.appendChild(li);
    });
    div.append(h, ul);
    box.appendChild(div);
  });
}

// ---------- 流程 ----------
async function refreshCandidates() {
  const filters = currentFilters();
  $("error").textContent = "";
  try {
    const { restaurants } = await api(`/api/restaurants?${queryString(filters)}`);
    const excluded = new Set(filters.exclude_ids);
    const candidates = restaurants.filter((r) => !excluded.has(r.id));
    state.wheelItems = pickWheelItems(candidates, null);
    $("candidate-count").textContent = `符合條件的有 ${candidates.length} 家`;
    drawWheel();
  } catch (e) {
    $("error").textContent = e.message;
  }
}

async function spin() {
  if (state.spinning) return;
  state.spinning = true;
  $("spin").disabled = true;
  $("error").textContent = "";
  try {
    const { restaurant, candidates } = await api("/api/draw", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(currentFilters()),
    });
    state.wheelItems = pickWheelItems(candidates, restaurant);
    const index = state.wheelItems.findIndex((c) => c.id === restaurant.id);
    await spinTo(index);
    showResult(restaurant);
    renderRanking();
  } catch (e) {
    $("error").textContent = e.message;
  } finally {
    state.spinning = false;
    $("spin").disabled = false;
  }
}

function accept() {
  const r = state.lastPick;
  if (!r) return;
  const history = loadHistory();
  history.unshift({ id: r.id, name: r.name, category: r.category, at: new Date().toISOString() });
  saveHistory(history);
  $("accept").disabled = true;
  $("accept").textContent = "已記錄";
  renderHistory();
  refreshCandidates();
}

async function init() {
  try {
    const data = await api("/api/categories");
    state.categories = data.categories;
    const price = $("max-price");
    price.innerHTML = "<option value=''>不限</option>";
    data.price_levels.forEach((p) => {
      const opt = document.createElement("option");
      opt.value = p.level;
      opt.textContent = p.label;
      price.appendChild(opt);
    });
    if (data.environment !== "production") {
      const badge = $("env-badge");
      badge.hidden = false;
      badge.textContent = data.environment;
    }
  } catch (e) {
    $("error").textContent = e.message;
  }
  renderChips();
  renderHistory();
  renderRanking();
  renderAllList();
  refreshCandidates();

  $("max-walk").onchange = refreshCandidates;
  $("max-price").onchange = refreshCandidates;
  $("skip-recent").onchange = refreshCandidates;
  $("skip-chain").onchange = refreshCandidates;
  $("spin").onclick = spin;
  $("accept").onclick = accept;
}

init();
