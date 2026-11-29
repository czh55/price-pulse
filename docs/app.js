const state = { summary: null, cat: null, cache: {}, detail: null, range: 1826, denom: "raw" };
const $ = (s) => document.querySelector(s);

async function getJSON(url) {
  const r = await fetch(url, { cache: "no-cache" });
  if (!r.ok) throw new Error(`${url}: ${r.status}`);
  return r.json();
}

function loadSeries(key) {
  if (!state.cache[key]) state.cache[key] = getJSON(`data/series/${key}.json`);
  return state.cache[key];
}

const fmtNum = (v) => {
  if (v == null) return "—";
  const a = Math.abs(v);
  return v.toLocaleString("zh-CN", { maximumFractionDigits: a >= 1000 ? 0 : a >= 10 ? 2 : 3 });
};
const fmtChg = (v, kind) => {
  if (v == null) return `<span>—</span>`;
  const cls = v > 0 ? "up" : v < 0 ? "down" : "";
  return `<span class="${cls}">${v > 0 ? "+" : ""}${v.toFixed(kind === "rate" ? 2 : 1)}${kind === "rate" ? "pp" : "%"}</span>`;
};
const FREQ = { D: "日", W: "周", M: "月", Q: "季" };

async function init() {
  state.summary = await getJSON("data/summary.json");
  const s = state.summary;
  $("#updated").textContent = `数据更新于 ${new Date(s.updated_at).toLocaleString("zh-CN", { hour12: false })} · 共 ${s.series.length} 条序列`;
  renderTabs();
  renderOverview("1y");
  renderStatus();
  loadAnalysis();
  $("#overview-range").onclick = (e) => {
    const r = e.target.dataset.r;
    if (!r) return;
    setOn("#overview-range", e.target);
    renderOverview(r);
  };
  $("#m-close").onclick = () => ($("#modal").hidden = true);
  $("#a-close").onclick = () => ($("#archive").hidden = true);
  $("#archive-btn").onclick = openArchive;
  for (const id of ["#modal", "#archive"]) {
    $(id).onclick = (e) => { if (e.target.id === id.slice(1)) $(id).hidden = true; };
  }
  $("#m-range").onclick = (e) => {
    if (!e.target.dataset.r) return;
    setOn("#m-range", e.target);
    state.range = +e.target.dataset.r;
    drawDetail();
  };
  $("#m-denom").onclick = (e) => {
    if (!e.target.dataset.d || e.target.disabled) return;
    setOn("#m-denom", e.target);
    state.denom = e.target.dataset.d;
    drawDetail();
  };
  window.addEventListener("resize", () => document.querySelectorAll("[_echarts_instance_]").forEach((el) => echarts.getInstanceByDom(el)?.resize()));
}

function setOn(group, btn) {
  document.querySelectorAll(`${group} button`).forEach((b) => b.classList.toggle("on", b === btn));
}

function renderTabs() {
  const tabs = $("#tabs");
  tabs.innerHTML = "";
  for (const c of state.summary.categories) {
    const n = state.summary.series.filter((s) => s.category === c.key).length;
    if (!n) continue;
    const b = document.createElement("button");
    b.textContent = `${c.name} ${n}`;
    b.onclick = () => { setOn("#tabs", b); renderCategory(c); };
    tabs.appendChild(b);
  }
  tabs.firstChild.click();
}

async function renderCategory(cat) {
  state.cat = cat.key;
  $("#cat-desc").textContent = cat.desc;
  const box = $("#cards");
  box.innerHTML = "";
  const list = state.summary.series.filter((s) => s.category === cat.key);
  for (const s of list) {
    const el = document.createElement("div");
    el.className = "card";
    const pct = s.pct10y == null ? "" : `<div class="pct"><i style="left:${s.pct10y}%"></i></div><div class="pct-label">十年分位 ${s.pct10y}%（区间 ${fmtNum(s.low10y)} – ${fmtNum(s.high10y)}）</div>`;
    el.innerHTML = `
      <div class="name"><span>${s.name}</span><span class="tag ${s.stale ? "stale" : ""}">${s.stale ? "数据滞后" : FREQ[s.freq] + "度"}</span></div>
      <div class="val">${fmtNum(s.last)}<span class="unit">${s.unit}</span></div>
      <div class="chg"><span>${s.last_date}</span>1月 ${fmtChg(s.changes["1m"], s.kind)} 1年 ${fmtChg(s.changes["1y"], s.kind)}</div>
      <div class="spark"></div>${pct}`;
    el.onclick = () => openDetail(s);
    box.appendChild(el);
    loadSeries(s.key).then((d) => {
      if (state.cat !== cat.key) return;
      const cutoff = shiftDate(s.last_date, -1096);
      const pts = d.points.filter((p) => p[0] >= cutoff);
      const up = pts.length > 1 && pts[pts.length - 1][1] >= pts[0][1];
      const color = s.kind === "rate" ? "#b7791f" : up ? "#c0392b" : "#1e8449";
      echarts.init(el.querySelector(".spark")).setOption({
        animation: false, grid: { left: 0, right: 0, top: 4, bottom: 0 },
        xAxis: { type: "time", show: false }, yAxis: { type: "value", show: false, scale: true },
        series: [{ type: "line", data: pts, showSymbol: false, lineStyle: { width: 1.4, color }, areaStyle: { color, opacity: 0.08 } }],
      });
    });
  }
}

function renderOverview(range) {
  const rows = state.summary.series
    .filter((s) => s.kind === "price" && s.changes[range] != null)
    .sort((a, b) => a.changes[range] - b.changes[range]);
  const chart = echarts.getInstanceByDom($("#overview")) || echarts.init($("#overview"));
  const catName = Object.fromEntries(state.summary.categories.map((c) => [c.key, c.name]));
  chart.setOption({
    grid: { left: 150, right: 50, top: 6, bottom: 20 },
    tooltip: { trigger: "axis", axisPointer: { type: "shadow" }, formatter: (p) => {
      const s = rows[p[0].dataIndex];
      return `${s.name}（${catName[s.category]}）<br>${p[0].value > 0 ? "+" : ""}${p[0].value}%<br>最新 ${fmtNum(s.last)} ${s.unit}`;
    } },
    xAxis: { type: "value", axisLabel: { formatter: "{value}%" }, splitLine: { lineStyle: { color: "#eee" } } },
    yAxis: { type: "category", data: rows.map((s) => s.name), axisLabel: { fontSize: 11, interval: 0 } },
    series: [{
      type: "bar", data: rows.map((s) => ({ value: s.changes[range], itemStyle: { color: s.changes[range] >= 0 ? "#c0392b" : "#1e8449" } })),
      label: { show: true, position: "right", fontSize: 10, formatter: (p) => `${p.value > 0 ? "+" : ""}${p.value.toFixed(1)}%` },
    }],
  }, true);
  $("#overview").style.height = `${Math.max(400, rows.length * 15 + 40)}px`;
  chart.resize();
  chart.off("click");
  chart.on("click", (p) => openDetail(rows[p.dataIndex]));
}

function renderStatus() {
  const st = state.summary.status || [];
  if (!st.length) return;
  $("#status-panel").hidden = false;
  $("#status-list").innerHTML = st.map((s) => `<li>${s.name}：${s.error}</li>`).join("");
}

async function loadAnalysis() {
  try {
    const a = await getJSON("data/analysis/latest.json");
    $("#analysis-body").innerHTML = `<h3>${a.date} · ${a.headline}</h3>${marked.parse(a.markdown)}`;
  } catch {
    $("#analysis-body").textContent = "首份每日分析将在自动任务第一次运行后出现。";
  }
}

async function openArchive() {
  $("#archive").hidden = false;
  $("#archive-body").innerHTML = "";
  try {
    const idx = await getJSON("data/analysis/index.json");
    const ul = $("#archive-list");
    ul.innerHTML = "";
    for (const e of idx) {
      const li = document.createElement("li");
      li.innerHTML = `<b>${e.date}</b>${e.headline}`;
      li.onclick = async () => {
        const r = await fetch(`data/analysis/${e.date}.md`, { cache: "no-cache" });
        $("#archive-body").innerHTML = marked.parse(await r.text());
      };
      ul.appendChild(li);
    }
  } catch {
    $("#archive-list").innerHTML = "<li>暂无往期。</li>";
  }
}

function shiftDate(iso, days) {
  const d = new Date(iso);
  d.setDate(d.getDate() + days);
  return d.toISOString().slice(0, 10);
}

function valueAt(points, date) {
  let lo = 0, hi = points.length - 1, ans = null;
  while (lo <= hi) {
    const mid = (lo + hi) >> 1;
    if (points[mid][0] <= date) { ans = points[mid][1]; lo = mid + 1; } else hi = mid - 1;
  }
  return ans;
}

function openDetail(s) {
  state.detail = s;
  $("#modal").hidden = false;
  $("#m-title").textContent = s.name;
  $("#m-sub").innerHTML = `${s.unit} · ${FREQ[s.freq]}度 · 来源 <a href="${s.source_url}" target="_blank" rel="noopener">${s.source}</a> · 最新 ${s.last_date}`;
  const usd = /美元|美分/.test(s.unit) && s.key !== "gold";
  document.querySelectorAll("#m-denom button").forEach((b) => (b.disabled = b.dataset.d !== "raw" && !usd));
  if (!usd && state.denom !== "raw") {
    state.denom = "raw";
    setOn("#m-denom", $('#m-denom [data-d="raw"]'));
  }
  drawDetail();
}

async function drawDetail() {
  const s = state.detail;
  const d = await loadSeries(s.key);
  let pts = d.points;
  if (state.range) pts = pts.filter((p) => p[0] >= shiftDate(s.last_date, -state.range));
  let unit = s.unit, note = "";
  if (state.denom === "gold") {
    const g = (await loadSeries("gold")).points;
    pts = pts.map(([t, v]) => {
      const gv = valueAt(g, t);
      return [t, gv ? +(v / gv).toPrecision(4) : null];
    });
    unit = `${s.unit} ÷ 黄金(美元/盎司)`;
    note = "以黄金计价：剔除美元自身的购买力变化，看这种商品相对“硬通货”是贵了还是便宜了。";
  } else if (state.denom === "cny") {
    const fx = (await loadSeries("usd_cny")).points;
    pts = pts.map(([t, v]) => {
      const r = valueAt(fx, t);
      return [t, r ? +(v * r).toPrecision(5) : null];
    });
    unit = s.unit.replace("美元", "人民币").replace("美分", "人民币分");
    note = "以人民币计价：按当日（或最近一日）欧洲央行参考汇率换算，2010 年之前无汇率数据。";
  }
  $("#m-note").textContent = note;
  const chart = echarts.getInstanceByDom($("#m-chart")) || echarts.init($("#m-chart"));
  chart.setOption({
    grid: { left: 60, right: 20, top: 30, bottom: 60 },
    tooltip: { trigger: "axis", valueFormatter: (v) => (v == null ? "—" : fmtNum(v)) },
    xAxis: { type: "time" },
    yAxis: { type: "value", scale: true, name: unit, nameTextStyle: { align: "left" } },
    dataZoom: [{ type: "inside" }, { type: "slider", height: 18, bottom: 10 }],
    series: [{ type: "line", data: pts.filter((p) => p[1] != null), showSymbol: false, lineStyle: { width: 1.6, color: "#b7791f" }, areaStyle: { color: "#b7791f", opacity: 0.08 } }],
  }, true);
  setTimeout(() => chart.resize(), 0);
}

init().catch((e) => ($("#updated").textContent = `加载失败：${e.message}`));
