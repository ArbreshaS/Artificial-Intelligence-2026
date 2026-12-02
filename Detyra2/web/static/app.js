/* Detyra 2 – ndërfaqja web. E gjithë llogaritja bëhet në Python (web/api.py);
   ky skedar vetëm i dërgon kërkesat dhe i vizaton rezultatet. */
"use strict";

const STATIC = typeof window.STATIC_RESULTS !== "undefined";
let R = STATIC ? window.STATIC_RESULTS : null;
const COLORS = ["#2f5bea", "#e0742b", "#1f8a4c", "#8e44ad", "#c8372d", "#13a3a3", "#7f8c8d"];

// ------------------------------------------------------------------ ndihmës
const $ = (id) => document.getElementById(id);
function el(tag, attrs = {}, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (k === "class") e.className = v;
    else if (k === "style") e.style.cssText = v;
    else if (k === "html") e.innerHTML = v;
    else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else e.setAttribute(k, v);
  }
  for (const c of kids.flat()) if (c !== null && c !== undefined) e.append(c.nodeType ? c : document.createTextNode(String(c)));
  return e;
}
const fmt = (x, d = 0) => (x === null || x === undefined || Number.isNaN(x)) ? "–" :
  Number(x).toLocaleString("sq-AL", { minimumFractionDigits: d, maximumFractionDigits: d });
const fmtT = (s) => s < 0.01 ? `${(s * 1000).toFixed(1)} ms` : `${s.toFixed(2)} s`;
function table(headers, rows, numCols = []) {
  const t = el("table");
  t.append(el("tr", {}, headers.map((h, i) => el("th", { class: numCols.includes(i) ? "num" : "" }, h))));
  for (const r of rows) t.append(el("tr", {}, r.map((c, i) => el("td", { class: numCols.includes(i) ? "num" : "" }, c))));
  return el("div", { class: "scroll" }, t);
}
const pill = (txt, cls) => el("span", { class: `pill ${cls}` }, txt);
function setStatus(id, msg, cls = "") { const s = $(id); s.className = `status ${cls}`; s.textContent = msg; }
function download(name, text) {
  const a = el("a", { href: URL.createObjectURL(new Blob([text], { type: "application/json" })), download: name });
  document.body.append(a); a.click(); a.remove();
}
async function api(route, payload) {
  const r = await fetch(`/api/${route}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
  const j = await r.json();
  if (!r.ok) throw new Error(j.error || r.statusText);
  return j;
}
async function runBtn(btn, statusId, msg, fn) {
  btn.disabled = true; setStatus(statusId, msg + " (Python po llogarit…)", "warn");
  const t0 = performance.now();
  try { await fn(); setStatus(statusId, `Gati (${((performance.now() - t0) / 1000).toFixed(1)} s).`, "ok"); }
  catch (e) { setStatus(statusId, "Gabim: " + e.message, "bad"); }
  finally { btn.disabled = false; }
}

// ------------------------------------------------------------------ grafikë SVG
const NS = "http://www.w3.org/2000/svg";
function svgEl(tag, attrs = {}, text) {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (text !== undefined) e.textContent = text;
  return e;
}
function niceTicks(lo, hi, n = 5) {
  if (hi === lo) hi = lo + 1;
  const step0 = (hi - lo) / n, mag = Math.pow(10, Math.floor(Math.log10(step0)));
  const step = [1, 2, 5, 10].map((m) => m * mag).find((s) => s >= step0);
  const ticks = [];
  for (let v = Math.ceil(lo / step) * step; v <= hi + 1e-9; v += step) ticks.push(+v.toFixed(10));
  ticks.dec = Math.max(0, -Math.floor(Math.log10(step) + 1e-9));
  return ticks;
}
function lineChart({ series, xlabel = "", ylabel = "", logY = false, w = 560, h = 330, yMin, xMin }) {
  const m = { l: 62, r: 14, t: 12, b: 44 };
  const pts = series.flatMap((s) => s.pts);
  if (!pts.length) return el("div", { class: "muted" }, "Nuk ka të dhëna.");
  const tf = (y) => logY ? Math.log10(Math.max(y, 1)) : y;
  let x0 = xMin ?? Math.min(...pts.map((p) => p[0])), x1 = Math.max(...pts.map((p) => p[0]));
  let y0 = yMin ?? Math.min(...pts.map((p) => tf(p[1]))), y1 = Math.max(...pts.map((p) => tf(p[1])));
  if (x1 === x0) x1 = x0 + 1; if (y1 === y0) y1 = y0 + 1;
  const pad = (y1 - y0) * 0.05; y1 += pad; if (yMin === undefined) y0 -= pad;
  const X = (x) => m.l + (x - x0) / (x1 - x0) * (w - m.l - m.r);
  const Y = (y) => h - m.b - (tf(y) - y0) / (y1 - y0) * (h - m.t - m.b);
  const svg = svgEl("svg", { viewBox: `0 0 ${w} ${h}`, width: "100%", style: "max-width:" + w + "px" });
  const xt = niceTicks(x0, x1, 6);
  for (const t of xt) {
    svg.append(svgEl("line", { x1: X(t), x2: X(t), y1: m.t, y2: h - m.b, stroke: "#eceef2" }));
    svg.append(svgEl("text", { x: X(t), y: h - m.b + 15, "text-anchor": "middle", "font-size": 11, fill: "#5d6779" }, fmt(t, xt.dec)));
  }
  const yt = logY ? Array.from({ length: Math.floor(y1) - Math.ceil(y0) + 1 }, (_, i) => Math.ceil(y0) + i) : niceTicks(y0, y1, 5);
  for (const t of yt) {
    const yy = h - m.b - (t - y0) / (y1 - y0) * (h - m.t - m.b);
    svg.append(svgEl("line", { x1: m.l, x2: w - m.r, y1: yy, y2: yy, stroke: "#eceef2" }));
    svg.append(svgEl("text", { x: m.l - 6, y: yy + 4, "text-anchor": "end", "font-size": 11, fill: "#5d6779" },
      logY ? fmt(Math.pow(10, t)) : fmt(t, yt.dec || 0)));
  }
  svg.append(svgEl("line", { x1: m.l, x2: w - m.r, y1: h - m.b, y2: h - m.b, stroke: "#999" }));
  svg.append(svgEl("line", { x1: m.l, x2: m.l, y1: m.t, y2: h - m.b, stroke: "#999" }));
  svg.append(svgEl("text", { x: (m.l + w - m.r) / 2, y: h - 8, "text-anchor": "middle", "font-size": 12, fill: "#333" }, xlabel));
  svg.append(svgEl("text", { x: 14, y: (m.t + h - m.b) / 2, "text-anchor": "middle", "font-size": 12, fill: "#333", transform: `rotate(-90 14 ${(m.t + h - m.b) / 2})` }, ylabel));
  series.forEach((s, i) => {
    const c = s.color || COLORS[i % COLORS.length];
    if (s.scatter) {
      for (const p of s.pts) svg.append(svgEl("circle", { cx: X(p[0]), cy: Y(p[1]), r: s.r || 3.5, fill: c, stroke: "#fff", "stroke-width": 1 }));
    } else {
      let d = "";
      s.pts.forEach((p, j) => {
        if (j === 0) d += `M${X(p[0])},${Y(p[1])}`;
        else if (s.step) d += `H${X(p[0])}V${Y(p[1])}`;
        else d += `L${X(p[0])},${Y(p[1])}`;
      });
      svg.append(svgEl("path", { d, fill: "none", stroke: c, "stroke-width": s.width || 2, "stroke-dasharray": s.dash || "" }));
    }
  });
  const legend = el("div", { class: "legend" }, series.filter((s) => s.name).map((s, i) =>
    el("span", { style: `--c:${s.color || COLORS[series.indexOf(s) % COLORS.length]}` }, s.name)));
  return el("div", {}, svg, legend);
}
function barChart({ items, logY = false, ylabel = "", w = 520, h = 280 }) {
  const m = { l: 62, r: 10, t: 14, b: 70 };
  const tf = (v) => logY ? Math.log10(Math.max(v, 1)) : v;
  const ymax = Math.max(...items.map((it) => tf(it.value))) * 1.08 || 1;
  const svg = svgEl("svg", { viewBox: `0 0 ${w} ${h}`, width: "100%", style: "max-width:" + w + "px" });
  const bw = (w - m.l - m.r) / items.length;
  const yt = logY ? Array.from({ length: Math.floor(ymax) + 1 }, (_, i) => i) : niceTicks(0, ymax, 5);
  for (const t of yt) {
    const yy = h - m.b - t / ymax * (h - m.t - m.b);
    svg.append(svgEl("line", { x1: m.l, x2: w - m.r, y1: yy, y2: yy, stroke: "#eceef2" }));
    svg.append(svgEl("text", { x: m.l - 6, y: yy + 4, "text-anchor": "end", "font-size": 11, fill: "#5d6779" }, logY ? fmt(Math.pow(10, t)) : fmt(t, yt.dec || 0)));
  }
  items.forEach((it, i) => {
    const bh = tf(it.value) / ymax * (h - m.t - m.b);
    const x = m.l + i * bw + bw * 0.15;
    svg.append(svgEl("rect", { x, y: h - m.b - bh, width: bw * 0.7, height: Math.max(bh, 0), fill: it.color || COLORS[i % COLORS.length], rx: 3 }));
    svg.append(svgEl("text", { x: x + bw * 0.35, y: h - m.b - bh - 4, "text-anchor": "middle", "font-size": 10.5, fill: "#333" }, it.text ?? fmt(it.value)));
    const lbl = svgEl("text", { x: x + bw * 0.35, y: h - m.b + 14, "text-anchor": "middle", "font-size": 11, fill: "#333" });
    String(it.label).split("\n").forEach((ln, k) => lbl.append(svgEl("tspan", { x: x + bw * 0.35, dy: k ? 13 : 0 }, ln)));
    svg.append(lbl);
  });
  svg.append(svgEl("text", { x: 14, y: (m.t + h - m.b) / 2, "text-anchor": "middle", "font-size": 12, fill: "#333", transform: `rotate(-90 14 ${(m.t + h - m.b) / 2})` }, ylabel));
  return svg;
}

// ------------------------------------------------------------------ navigimi
document.querySelectorAll("#nav button").forEach((b) => b.addEventListener("click", () => {
  document.querySelectorAll("#nav button").forEach((x) => x.classList.toggle("active", x === b));
  document.querySelectorAll("section.tab").forEach((s) => s.classList.toggle("active", s.id === "tab-" + b.dataset.tab));
  history.replaceState(null, "", "#" + b.dataset.tab);
}));
if (location.hash) document.querySelector(`#nav button[data-tab="${location.hash.slice(1)}"]`)?.click();

// ================================================================== 1. N-QUEENS
function conflicts(cols) {
  const c = {}, d = {}, a = {};
  cols.forEach((col, r) => { c[col] = (c[col] || 0) + 1; d[r - col] = (d[r - col] || 0) + 1; a[r + col] = (a[r + col] || 0) + 1; });
  return cols.map((col, r) => c[col] > 1 || d[r - col] > 1 || a[r + col] > 1);
}
function boardEl(n, blocked, cols, movedRow = -1) {
  const size = Math.max(22, Math.min(44, Math.floor(380 / n)));
  const b = el("div", { class: "board", style: `grid-template-columns:repeat(${n},${size}px);grid-template-rows:repeat(${n},${size}px)` });
  const bl = new Set(blocked.map(([r, c]) => r * n + c));
  const conf = conflicts(cols);
  for (let r = 0; r < n; r++) for (let c = 0; c < n; c++) {
    const q = cols[r] === c;
    const cell = el("div", { class: `${(r + c) % 2 ? "d" : "l"} ${bl.has(r * n + c) ? "blk" : ""} ${q ? "q" : ""} ${q && conf[r] ? "conf" : ""} ${q && r === movedRow ? "moved" : ""}`,
      title: `(${r + 1},${c + 1})`, style: `font-size:${size * 0.6}px` }, q ? "♛" : "");
    b.append(cell);
  }
  return b;
}
function nqViewer(res) {
  const wrap = el("div");
  const states = [res.start.slice()];
  for (const [r, , cNew] of res.moves || []) { const s = states[states.length - 1].slice(); s[r] = cNew; states.push(s); }
  let k = 0;
  const boardBox = el("div"), info = el("div", { class: "small" }), range = el("input", { type: "range", min: 0, max: states.length - 1, value: 0 });
  const draw = () => {
    boardBox.replaceChildren(boardEl(res.n, res.blocked, states[k], k ? res.moves[k - 1][0] : -1));
    const nc = conflicts(states[k]).filter(Boolean).length;
    info.replaceChildren(k === 0 ? `Gjendja fillestare — ${nc} mbretëresha në konflikt (të kuqe)` :
      `Hapi ${k}/${states.length - 1}: rreshti ${res.moves[k - 1][0] + 1}, kolona ${res.moves[k - 1][1] + 1} → ${res.moves[k - 1][2] + 1} — ${nc} në konflikt`);
    range.value = k;
  };
  range.addEventListener("input", () => { k = +range.value; draw(); });
  const prev = el("button", { class: "btn secondary", onclick: () => { if (k > 0) { k--; draw(); } } }, "◀");
  const next = el("button", { class: "btn secondary", onclick: () => { if (k < states.length - 1) { k++; draw(); } } }, "▶");
  const stats = el("div", { class: "grid4", style: "margin-bottom:12px" },
    kpi(res.status === "ok" ? fmt(res.cost) : "–", "kosto (lëvizje)"),
    kpi(fmt(res.expanded), "nyje të zgjeruara"), kpi(fmt(res.generated), "nyje të gjeneruara"), kpi(fmtT(res.time), "koha"));
  wrap.append(el("div", { class: "small muted" }, `N=${res.n}, ${res.blocked.length} katrorë të bllokuar, heuristika: ${res.heuristic_name}${res.weight > 1 ? `, w=${res.weight}` : ""}. ` +
      "h(fillestare): " + Object.entries(res.h_start).map(([k2, v]) => `${k2}=${v}`).join(", ")), stats);
  if (res.status !== "ok") wrap.append(el("p", { class: "bad" }, `Pa zgjidhje (${res.status}).`));
  wrap.append(el("div", { class: "stepper" }, prev, range, next, info), boardBox);
  if (res.asp) wrap.append(el("p", { class: "small" }, "Dalja në formatin ASP: ", el("code", {}, res.asp)));
  draw();
  return wrap;
}
function kpi(v, label) { return el("div", { class: "card", style: "padding:10px 14px" }, el("div", { class: "kpi" }, v), el("div", { class: "kpi-label" }, label)); }
function verifyTable(v) {
  return el("div", {},
    el("p", { class: "small muted" }, `N=${v.n}, ${v.blocked.length} katrorë të bllokuar: ${fmt(v.states)} gjendje, ${v.goals} zgjidhje. h* llogaritet me BFS nga të gjitha qëllimet.`),
    table(["Heuristika", "Gjendje me h > h*", "%", "Mbivlerësimi max", "Mesatarja h/h*"],
      v.rows.map((r) => [r.name, r.violations ? fmt(r.violations) : pill("0", "ok"), fmt(r.pct, 2) + "%", r.max_over, fmt(r.mean_ratio, 3)]), [1, 2, 3, 4]));
}
function renderNQ() {
  const N = R.nqueens;
  $("nq-verify").replaceChildren(...N.verify.map(verifyTable));
  const keys = Object.keys(N.heuristics);
  const byInst = {};
  N.experiment.forEach((r) => { (byInst[`${r.n}-${r.seed}`] ??= {})[r.key] = r; });
  const agg = keys.map((k) => {
    const rows = N.experiment.filter((r) => r.key === k);
    const solved = rows.filter((r) => r.status === "ok");
    let optimal = 0, comparable = 0;
    for (const inst of Object.values(byInst)) {
      if (inst.adm.status === "ok" && inst[k].status === "ok") { comparable++; if (inst[k].cost === inst.adm.cost) optimal++; }
    }
    return { k, name: N.heuristics[k], solved: solved.length, total: rows.length, exp: rows.reduce((s, r) => s + r.expanded, 0),
      time: rows.reduce((s, r) => s + r.time, 0), optimal, comparable };
  });
  $("nq-exp-summary").replaceChildren(table(["Heuristika", "Të zgjidhura", "Zgjidhje optimale*", "Nyje të zgjeruara", "Koha"],
    agg.map((a) => [a.name, `${a.solved}/${a.total}`, `${a.optimal}/${a.comparable}`, fmt(a.exp), fmtT(a.time)]), [1, 2, 3, 4]),
    el("p", { class: "small muted" }, "* sa herë kostoja është e barabartë me optimumin (koston e A* me h_adm), në instancat ku të dyja përfunduan. " +
      "Heuristikat jo-admissible janë shumë më të shpejta, por jo gjithmonë optimale; h_adm garanton optimalitetin."));
  $("nq-exp-chart").replaceChildren(barChart({ items: agg.map((a) => ({ label: a.k, value: a.exp })), logY: true, ylabel: "nyje të zgjeruara (log)" }));
  const head = ["N", "seed", "h_adm(start)"].concat(keys.map((k) => `${k}: kosto / zgjeruar`));
  $("nq-exp-table").replaceChildren(table(head, Object.values(byInst).map((inst) => {
    const any = inst[keys[0]];
    return [any.n, any.seed, inst.adm.h_start].concat(keys.map((k) => inst[k].status === "ok" ? `${inst[k].cost} / ${fmt(inst[k].expanded)}` : `– / ${fmt(inst[k].expanded)} (limit)`));
  }), [0, 1, 2]));
  const sel = $("nq-example-sel");
  sel.replaceChildren(el("option", { value: "example" }, "4×4 – shembulli i faqes së garës ASP"), el("option", { value: "example8" }, "8×8 – instancat/n8.lp"));
  const show = () => $("nq-example").replaceChildren(nqViewer(N[sel.value]));
  sel.onchange = show; show();
}
function nqPayload() {
  return { n: +$("nq-n").value, density: +$("nq-density").value, seed: +$("nq-seed").value, start_seed: +$("nq-sseed").value,
    heuristic: $("nq-h").value, weight: +$("nq-w").value, instance: $("nq-asp").value };
}
$("nq-solve").onclick = (e) => runBtn(e.target, "nq-status", "A* po kërkon", async () => {
  const res = await api("nqueens/solve", nqPayload());
  $("nq-live").replaceChildren(nqViewer(res), el("details", {}, el("summary", { class: "small" }, "Instanca në formatin ASP"), el("pre", {}, res.instance_asp)));
});
$("nq-compare").onclick = (e) => runBtn(e.target, "nq-status", "Po ekzekutohet A* me 5 heuristika", async () => {
  const res = await api("nqueens/compare", nqPayload());
  const best = Math.min(...res.rows.filter((r) => r.status === "ok").map((r) => r.cost));
  $("nq-live").replaceChildren(el("div", { class: "grid2" },
    el("div", {}, boardEl(res.n, res.blocked, res.start), el("p", { class: "small muted" }, "Gjendja fillestare")),
    el("div", {}, table(["Heuristika", "h(start)", "Kosto", "Zgjeruar", "Koha"], res.rows.map((r) => [
      r.name, r.h_start, r.status === "ok" ? el("span", { class: r.cost === best ? "ok" : "warn" }, r.cost) : "limit", fmt(r.expanded), fmtT(r.time)]), [1, 2, 3, 4]),
      barChart({ items: res.rows.map((r) => ({ label: r.key, value: r.expanded })), logY: true, ylabel: "nyje (log)", h: 240 }))));
});
$("nq-verify-btn").onclick = (e) => runBtn(e.target, "nq-status", "Po llogaritet h* për çdo gjendje", async () => {
  const n = Math.min(7, +$("nq-n").value);
  $("nq-live").replaceChildren(verifyTable(await api("nqueens/verify", { n, seed: +$("nq-seed").value, density: +$("nq-density").value })));
});

// ================================================================== 2. SAT
function satView(r) {
  const box = el("div");
  box.append(el("div", { class: "grid4", style: "margin-bottom:12px" },
    kpi(r.status, "statusi"), kpi(fmt(r.num_vars), `variabla (${fmt(r.main_vars)} x(g,t))`), kpi(fmt(r.num_clauses), "klauzola"),
    kpi(fmtT(r.solve_time), `zgjidhja (${fmt(r.conflicts)} konflikte CDCL)`)));
  box.append(el("div", { class: "grid2" },
    table(["Grupi i kufizimeve", "Klauzola"], Object.entries(r.groups).map(([g, c]) => [g, fmt(c)]), [1]),
    barChart({ items: Object.entries(r.groups).map(([g, c]) => ({ label: g.split(" ")[0], value: c })), ylabel: "klauzola", h: 220 })));
  if (r.reason) box.append(el("p", { class: "bad" }, "UNSAT: " + r.reason));
  if (r.status === "SAT") {
    const tog = new Map();
    (r.together || []).forEach(([a, b]) => { tog.set(a, b); tog.set(b, a); });
    const grid = el("div", { class: "tables" });
    r.tables.forEach((tab, i) => {
      const m = tab.filter((g) => g.gender === "M").length;
      grid.append(el("div", { class: "tbl" }, el("h4", {}, el("span", {}, `Tavolina ${i + 1}`), el("span", { class: Math.abs(2 * m - tab.length) <= 3 ? "ok" : "bad" }, `${m}M / ${tab.length - m}F`)),
        tab.map((g) => el("span", { class: `guest ${g.gender} ${tog.has(g.id) ? "hl" : ""}`, title: tog.has(g.id) ? `duhet bashkë me ${tog.get(g.id)}` : g.id }, g.id))));
    });
    box.append(el("p", { class: "small" }, pill("✔ e verifikuar", "ok"), " Çdo kusht u kontrollua në Python pas dekodimit. ",
      el("span", { class: "guest M" }, "mashkull"), el("span", { class: "guest F" }, "femër"), el("span", { class: "guest M hl" }, "në një çift \"bashkë\"")), grid);
  }
  return box;
}
function renderSAT() {
  const S = R.sat;
  $("sat-table").replaceChildren(table(["Instanca", "Mysafirë (M/F)", "Konflikte", "Bashkë", "Variabla", "Klauzola", "Rezultati", "Koha e zgjidhjes"],
    S.map((r) => [r.name, `${r.guests} (${r.men}/${r.women})`, r.n_conflicts, r.n_together, fmt(r.num_vars), fmt(r.num_clauses),
      pill(r.status, r.status === "SAT" ? "ok" : "warn"), r.reason ? "numërim: " + r.reason : fmtT(r.solve_time)]), [2, 3, 4, 5]));
  const sel = $("sat-sel");
  sel.replaceChildren(...S.map((r, i) => el("option", { value: i }, `${r.name} – ${r.status}`)));
  const show = () => $("sat-view").replaceChildren(satView(S[+sel.value]));
  sel.onchange = show; show();
}
$("sat-solve").onclick = (e) => runBtn(e.target, "sat-status", "Po kodohet dhe zgjidhet formula", async () => {
  const p = { seed: +$("sat-seed").value, conflicts: +$("sat-conf").value, together: +$("sat-tog").value, with_dimacs: $("sat-dimacs").checked };
  if ($("sat-json").value.trim()) p.instance = $("sat-json").value;
  const r = await api("sat/solve", p);
  if (r.dimacs) download("seating.cnf", r.dimacs);
  $("sat-live").replaceChildren(satView(r));
});

// ================================================================== 3. KILLER SUDOKU
const PASTEL = ["#fde2e4", "#e2ece9", "#dfe7fd", "#fff1c1", "#e8dff5", "#d8f3dc", "#fbe0c3", "#cde7f0"];
function cageIndex(cages) { const idx = new Array(81).fill(-1); cages.forEach((cg, k) => cg.cells.forEach(([r, c]) => { idx[(r - 1) * 9 + c - 1] = k; })); return idx; }
function cageColors(cages, idx) {
  const col = new Array(cages.length).fill(-1);
  cages.forEach((cg, k) => {
    const used = new Set();
    cg.cells.forEach(([r, c]) => [[0, 1], [1, 0], [0, -1], [-1, 0]].forEach(([dr, dc]) => {
      const rr = r - 1 + dr, cc = c - 1 + dc;
      if (rr >= 0 && rr < 9 && cc >= 0 && cc < 9) { const o = idx[rr * 9 + cc]; if (o >= 0 && o !== k && col[o] >= 0) used.add(col[o]); }
    }));
    let c = 0; while (used.has(c)) c++; col[k] = c;
  });
  return col;
}
function ksBoard(cages, values, { selected = new Set(), onClick = null } = {}) {
  const idx = cageIndex(cages), colors = cageColors(cages, idx);
  const b = el("div", { class: "ks" });
  for (let i = 0; i < 81; i++) {
    const r = Math.floor(i / 9), c = i % 9, k = idx[i];
    const same = (rr, cc) => rr >= 0 && rr < 9 && cc >= 0 && cc < 9 && idx[rr * 9 + cc] === k && k >= 0;
    const cell = el("div", { class: `cell ${selected.has(i) ? "sel" : ""}`,
      style: `background:${k >= 0 ? PASTEL[colors[k] % PASTEL.length] : "#fff"};` +
        `border-right-width:${c % 3 === 2 && c < 8 ? 2 : 1}px;border-bottom-width:${r % 3 === 2 && r < 8 ? 2 : 1}px;` +
        `border-right-color:${c % 3 === 2 ? "#222" : "#c8cdd6"};border-bottom-color:${r % 3 === 2 ? "#222" : "#c8cdd6"}` });
    if (k >= 0) {
      cell.append(el("div", { class: "cage", style: `border-top-width:${same(r - 1, c) ? 0 : 1.5}px;border-bottom-width:${same(r + 1, c) ? 0 : 1.5}px;` +
        `border-left-width:${same(r, c - 1) ? 0 : 1.5}px;border-right-width:${same(r, c + 1) ? 0 : 1.5}px` }));
      const first = Math.min(...cages[k].cells.map(([rr, cc]) => (rr - 1) * 9 + cc - 1));
      if (first === i) cell.append(el("span", { class: "sum" }, cages[k].sum));
    }
    if (values && values[i]) cell.append(values[i]);
    if (onClick) cell.addEventListener("click", () => onClick(i));
    b.append(cell);
  }
  return b;
}
function ksCompareView(rows) {
  return el("div", {}, table(["Mënyra", "Nyje", "Backtracks", "Koha", "Statusi"],
    rows.map((r) => [r.mode, fmt(r.nodes), fmt(r.backtracks), fmtT(r.time), pill(r.status, r.status === "ok" ? "ok" : "bad")]), [1, 2, 3]),
    barChart({ items: rows.map((r) => ({ label: r.mode, value: r.nodes })), logY: true, ylabel: "nyje (log)", h: 240 }));
}
function renderSudoku() {
  const S = R.sudoku, sel = $("ks-sel");
  sel.replaceChildren(...S.map((p, i) => el("option", { value: i }, `${p.name} (${p.cages.length} kafaze)`)));
  const show = () => {
    const p = S[+sel.value];
    $("ks-board").replaceChildren(ksBoard(p.cages, $("ks-showsol").checked ? p.solution.grid : null));
    $("ks-info").textContent = `Zgjidhja (mënyra full): ${p.solution.unique ? "unike" : "jo unike"}, ${p.solution.nodes} nyje, ${fmtT(p.solution.time)}.`;
    $("ks-compare").replaceChildren(ksCompareView(p.compare));
  };
  sel.onchange = show; $("ks-showsol").onchange = show; show();
  if (!STATIC && S.length) setEditor(JSON.parse(JSON.stringify(S[0].cages)));
}
// --- redaktori
let ED = { cages: [], sel: new Set(), values: null };
function setEditor(cages) { ED = { cages, sel: new Set(), values: null }; drawEditor(); }
function drawEditor() {
  $("ks-editor").replaceChildren(ksBoard(ED.cages, ED.values, { selected: ED.sel, onClick: (i) => {
    ED.sel.has(i) ? ED.sel.delete(i) : ED.sel.add(i); ED.values = null; drawEditor(); } }));
  const covered = ED.cages.reduce((s, c) => s + c.cells.length, 0), total = ED.cages.reduce((s, c) => s + c.sum, 0);
  $("ks-editor").append(el("p", { class: "small" }, `Kafaze: ${ED.cages.length} · qeliza të mbuluara: ${covered}/81 · Σ shumave: ${total}/405 `,
    covered === 81 && total === 405 ? pill("gati për zgjidhje", "ok") : pill("e paplotë", "warn")));
  $("ks-json").value = JSON.stringify({ cages: ED.cages });
}
$("ks-add").onclick = () => {
  const cells = [...ED.sel], sum = +$("ks-sum").value;
  const idx = cageIndex(ED.cages);
  if (!cells.length) return setStatus("ks-status", "Zgjidhni qelizat e kafazit.", "bad");
  if (cells.some((i) => idx[i] >= 0)) return setStatus("ks-status", "Disa qeliza janë tashmë në një kafaz.", "bad");
  const set = new Set(cells), seen = new Set([cells[0]]), st = [cells[0]];
  while (st.length) { const i = st.pop(); for (const j of [i - 9, i + 9, i % 9 ? i - 1 : -1, i % 9 < 8 ? i + 1 : -1]) if (set.has(j) && !seen.has(j)) { seen.add(j); st.push(j); } }
  if (seen.size !== cells.length) return setStatus("ks-status", "Qelizat e kafazit duhet të jenë të lidhura.", "bad");
  const k = cells.length, lo = k * (k + 1) / 2, hi = k * (19 - k) / 2;
  if (!(sum >= lo && sum <= hi)) return setStatus("ks-status", `Për ${k} qeliza shuma duhet të jetë ${lo}..${hi}.`, "bad");
  ED.cages.push({ sum, cells: cells.sort((a, b) => a - b).map((i) => [Math.floor(i / 9) + 1, i % 9 + 1]) });
  ED.sel.clear(); $("ks-sum").value = ""; setStatus("ks-status", "Kafazi u shtua.", "ok"); drawEditor();
};
$("ks-del").onclick = () => {
  const idx = cageIndex(ED.cages), ks2 = new Set([...ED.sel].map((i) => idx[i]).filter((k) => k >= 0));
  ED.cages = ED.cages.filter((_, k) => !ks2.has(k)); ED.sel.clear(); ED.values = null; drawEditor();
};
$("ks-clear").onclick = () => setEditor([]);
$("ks-load").onclick = () => { try { setEditor(JSON.parse($("ks-json").value).cages || []); } catch (e) { setStatus("ks-status", "JSON i pavlefshëm", "bad"); } };
$("ks-gen").onclick = (e) => runBtn(e.target, "ks-status", "Po gjenerohet enigma me zgjidhje unike", async () => {
  const r = await api("sudoku/generate", { seed: +$("ks-gseed").value, hard: $("ks-ghard").checked });
  setEditor(r.cages); $("ks-live").replaceChildren();
});
$("ks-solve").onclick = (e) => runBtn(e.target, "ks-status", "CSP solver po punon", async () => {
  const r = await api("sudoku/solve", { cages: ED.cages, mode: $("ks-mode").value, lcv: $("ks-lcv").checked });
  if (r.status !== "OK") { $("ks-live").replaceChildren(el("p", { class: "bad" }, r.status === "TIMEOUT" ? "Kaloi koha (30 s)." : "Enigma nuk ka zgjidhje.")); return; }
  ED.values = r.grid; ED.sel.clear(); drawEditor();
  $("ks-live").replaceChildren(el("p", {}, pill(r.unique ? "zgjidhje unike" : "JO unike", r.unique ? "ok" : "warn"),
    ` ${fmt(r.nodes)} nyje, ${fmt(r.backtracks)} backtracks, ${fmtT(r.time)} (mënyra ${r.mode}${r.lcv ? "+lcv" : ""}).`));
});
$("ks-cmp").onclick = (e) => runBtn(e.target, "ks-status", "Po krahasohen 4 mënyrat (deri në 20 s secila)", async () => {
  $("ks-live").replaceChildren(ksCompareView((await api("sudoku/compare", { cages: ED.cages, time_limit: 20 })).rows));
});

// ================================================================== 4. TORSO
const frontPts = (front) => front.map((p) => [p.size, p.width]).sort((a, b) => a[0] - b[0]);
function frontChart(series, chosen) {
  const s = series.map((x) => ({ name: x.name, pts: frontPts(x.front), step: true, color: x.color }));
  if (chosen) s.push({ name: "20 të zgjedhurat", pts: frontPts(chosen), scatter: true, color: "#111", r: 3 });
  return lineChart({ series: s, xlabel: "madhësia e torsos (n − t)  →  më e madhe më mirë", ylabel: "gjerësia  (më e vogël më mirë)", yMin: 0, xMin: 0 });
}
function renderTorso() {
  const sel = $("to-sel");
  const show = () => {
    const T = R.torso[sel.value];
    if (!T) { $("to-summary").replaceChildren(el("p", { class: "bad" }, "Raporti mungon – ekzekutoni run.py")); return; }
    const maxhv = T.n * 501;
    const algos = Object.entries(T.algorithms);
    const initRows = Object.entries(T.initial).filter(([k]) => !k.startsWith("min-degree#") || k === "min-degree#0")
      .map(([k, v]) => [`greedy: ${k}`, v.width_full, fmt(v.hv / maxhv, 4), "–"]);
    $("to-summary").replaceChildren(
      el("p", { class: "small muted" }, `n = ${fmt(T.n)} nyje, m = ${fmt(T.m)} brinjë, buxheti = ${fmt(T.budget)} vlerësime për algoritëm, pika fillestare: ${T.start}.`),
      el("div", { class: "grid2" },
        table(["Metoda", "Gjerësia (t=0)", "HV (norm.)", "Koha"], initRows.concat(algos.map(([k, v]) => [
          el("b", {}, k), v.front && v.front.length ? Math.max(...v.front.map((p) => p.width)) : "–", fmt(v.hv_20_norm, 4), fmtT(v.time_s)]),
          [[el("b", {}, "Fronti final (20 vektorë)"), T.final.points[0].width, el("b", { class: "ok" }, fmt(T.final.hv_norm, 4)), "–"]]), [1, 2, 3]),
        barChart({ items: algos.map(([k, v]) => ({ label: k.replace("GRASP (Min-Degree i randomizuar)", "GRASP").replace("Simulated Annealing", "SA").replace("Iterated Local Search", "ILS").replace("Hill Climbing", "HC").replace(" + ", "+\n"), value: v.hv_20_norm, text: fmt(v.hv_20_norm, 4) })), ylabel: "HV e normalizuar (20 pika)", h: 260 })),
      el("p", { class: "small" }, "Skedari i dorëzimit për ESA: ",
        el("a", { href: STATIC ? `../4_torso_decompositions/results/submission_${sel.value}.json` : `/download/torso/${sel.value}`, download: `submission_${sel.value}.json` }, `submission_${sel.value}.json`)));
    $("to-front").replaceChildren(algos.some(([, v]) => v.front) ? frontChart(algos.filter(([, v]) => v.front).map(([k, v], i) => ({ name: k, front: v.front, color: COLORS[i] })), T.final.points)
      : el("p", { class: "muted" }, "(fronti per algoritëm nuk është në raport)"));
    $("to-conv").replaceChildren(lineChart({ series: algos.filter(([k, v]) => v.log && v.log.length && !k.startsWith("GRASP (")).map(([k, v]) => ({
      name: k, color: COLORS[algos.findIndex(([kk]) => kk === k)], pts: v.log.map((l) => [l.evals, l.hv_norm]) })), xlabel: "vlerësime", ylabel: "HV / (n·501)" }));
    $("to-final").replaceChildren(table(["#", "t", "Madhësia e torsos", "Gjerësia"], T.final.points.map((p, i) => [i + 1, p.t, p.size, p.width]), [0, 1, 2, 3]));
  };
  sel.onchange = show; show();
}
$("tl-run").onclick = (e) => runBtn(e.target, "tl-status", "Metaheuristika po ekzekutohet", async () => {
  const r = await api("torso/run", { graph: $("tl-graph").value, algorithm: $("tl-algo").value, budget: +$("tl-budget").value, seed: +$("tl-seed").value });
  $("tl-out").replaceChildren(
    el("div", { class: "grid4", style: "margin-bottom:12px" }, kpi(fmt(r.initial_hv_norm, 4), "HV fillestare (Min-Degree)"), kpi(fmt(r.hv20_norm, 4), "HV (20 vektorë)"),
      kpi(fmt(Math.max(...r.chosen.map((p) => p.width))), "gjerësia e plotë"), kpi(fmtT(r.time), `${fmt(r.budget)} vlerësime`)),
    el("div", { class: "grid2" }, frontChart([{ name: "arkivi", front: r.front, color: COLORS[0] }], r.chosen),
      lineChart({ series: [{ name: r.algorithm, pts: r.log.map((l) => [l.evals, l.hv_norm]) }], xlabel: "vlerësime", ylabel: "HV / (n·501)" })),
    el("button", { class: "btn secondary", onclick: () => download(`submission_${r.graph}_${r.algorithm}.json`, JSON.stringify(r.submission)) }, "Shkarko JSON-in e dorëzimit"));
});

// ================================================================== PËRMBLEDHJE
function renderOverview() {
  const N = R.nqueens, adm = N.verify.map((v) => v.rows.find((r) => r.key === "adm"));
  const satOk = R.sat.filter((r) => r.status === "SAT").length, unsat = R.sat.filter((r) => r.status === "UNSAT").length;
  const ks = R.sudoku.map((p) => p.compare), bt = ks.map((c) => c.find((r) => r.mode === "bt").nodes), full = ks.map((c) => c.find((r) => r.mode === "full").nodes);
  const torsoTxt = ["easy", "medium", "hard"].filter((g) => R.torso[g]).map((g) => `${g} ${fmt(R.torso[g].final.hv_norm, 3)}`).join(" · ");
  $("overview-kpis").replaceChildren(
    el("div", { class: "card" }, el("div", { class: "kpi-label" }, "1 · N-Queens (A*)"), el("div", { class: "kpi" }, adm.reduce((s, r) => s + r.violations, 0) === 0 ? "0 shkelje" : "shkelje!"),
      el("div", { class: "small" }, `h_adm nuk e mbivlerëson h* në asnjë nga ${fmt(N.verify.reduce((s, v) => s + v.states, 0))} gjendjet e kontrolluara`)),
    el("div", { class: "card" }, el("div", { class: "kpi-label" }, "2 · SAT"), el("div", { class: "kpi" }, `${satOk} SAT · ${unsat} UNSAT`),
      el("div", { class: "small" }, `${fmt(R.sat[0].num_clauses)} klauzola, ${fmt(R.sat[0].num_vars)} variabla (instanca bazë); çdo zgjidhje e verifikuar`)),
    el("div", { class: "card" }, el("div", { class: "kpi-label" }, "3 · Killer Sudoku (CSP)"), el("div", { class: "kpi" }, `${Math.min(...full)}–${Math.max(...full)} nyje`),
      el("div", { class: "small" }, `me propagim të plotë, kundrejt ${fmt(Math.min(...bt))}–${fmt(Math.max(...bt))}+ me backtracking të thjeshtë`)),
    el("div", { class: "card" }, el("div", { class: "kpi-label" }, "4 · Torso (HV e normalizuar)"), el("div", { class: "kpi", style: "font-size:19px" }, torsoTxt),
      el("div", { class: "small" }, "fronti final me ≤ 20 vektorë, i gatshëm për dorëzim te ESA")));
  const req = [
    ["1", "Aplikoni algoritmin A* për Blocked N-Queens", "blocked_nqueens.py → astar(); formati ASP i garës për hyrje/dalje", "tabi 1"],
    ["1", "Definoni të paktën tri heuristika", "h1 çiftet që sulmohen, h2 mbretëresha të sulmuara, h3 teprica në vija", "tabi 1 – tabela e heuristikave"],
    ["1", "Propozoni heuristikë admissible bazuar në #2", "h_adm = max(E_col, E_diag, E_anti), nga dekompozimi i h3; prova + verifikim empirik + eksperiment", "tabi 1"],
    ["2", "Definoni formulën SAT për uljen e 100 mysafirëve", "C1–C7 në CNF, AtMost-k me sequential counter, eksport DIMACS, zgjidhje me CDCL", "tabi 2"],
    ["3", "Zgjidhni Killer Sudoku me Constraint Programming", "modeli CSP ⟨X,D,C⟩ + backtracking/MRV/FC/GAC; redaktor për enigma nga sudoku.com", "tabi 3"],
    ["4", "Zgjidhni Torso Decompositions me metaheuristika", "HC, SA, ILS, GRASP, GRASP+SA mbi grafet zyrtare; JSON për dorëzim", "tabi 4"],
    ["–", "Rezultatet në web, logjika në Python", "web/server.py + web/api.py (Python) · faqja vetëm shfaq", "kjo faqe"],
  ];
  $("req-table").replaceChildren(el("tr", {}, ["#", "Kërkesa", "Si plotësohet", "Ku", "Statusi"].map((h) => el("th", {}, h))),
    ...req.map((r) => el("tr", {}, r.map((c) => el("td", {}, c)), el("td", {}, pill("✔ e plotësuar", "ok")))));
  $("gen-at").textContent = "rezultatet u gjeneruan më " + R.generated_at;
}

// ================================================================== nisja
async function init() {
  $("mode-badge").textContent = STATIC ? "statik – rezultate të gatshme" : "live – lidhur me Python";
  $("mode-badge").className = "badge " + (STATIC ? "static" : "live");
  if (STATIC) {
    $("static-notice").style.display = "block";
    document.querySelectorAll(".live-only").forEach((x) => x.style.display = "none");
  } else {
    try { const r = await fetch("/api/results"); if (!r.ok) throw new Error((await r.json()).error); R = await r.json(); }
    catch (e) {
      document.querySelector("main").prepend(el("div", { class: "notice" }, "Rezultatet e gatshme nuk u ngarkuan: " + e.message +
        ". Pjesët live funksionojnë gjithsesi."));
      return;
    }
  }
  for (const f of [renderOverview, renderNQ, renderSAT, renderSudoku, renderTorso]) {
    try { f(); } catch (e) { console.error(e); }
  }
}
init();
