"use strict";
const R = JSON.parse(document.getElementById("results-data").textContent);
const X = JSON.parse(document.getElementById("examples-data").textContent);
const $ = s => document.querySelector(s);
const el = (tag, props = {}, ...kids) => {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) k === "style" ? n.style.cssText = v : k in n && k !== "list" ? n[k] = v : n.setAttribute(k, v);
  n.append(...kids.filter(k => k != null));
  return n;
};
const svg = (tag, attrs = {}, ...kids) => {
  const n = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
  n.append(...kids);
  return n;
};
const f1 = v => v.toFixed(1);
const short = m => m.replace("-Instruct", "");

/* theme */
$("#theme").onclick = () => {
  const root = document.documentElement;
  const dark = root.dataset.theme ? root.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
  root.dataset.theme = dark ? "light" : "dark";
  try { localStorage.theme = root.dataset.theme; } catch {}
  drawAll();
};

/* tooltip: the same text on hover and on keyboard focus */
const tip = $("#tip");
function hint(node, title, ...lines) {
  node.classList.add("hit");
  node.setAttribute("tabindex", "0");
  node.setAttribute("role", "img");
  node.setAttribute("aria-label", [title, ...lines].join(". "));
  const show = (x, y) => {
    tip.replaceChildren(el("b", {}, title), ...lines.map(l => el("span", { style: "display:block" }, l)));
    tip.style.opacity = 1;
    const b = tip.getBoundingClientRect();
    tip.style.left = Math.min(innerWidth - b.width - 8, Math.max(8, x + 14)) + "px";
    tip.style.top = (y - b.height - 12 < 8 ? y + 18 : y - b.height - 12) + "px";
    node.ownerSVGElement?.classList.add("dim");
    node.classList.add("on");
  };
  const hide = () => { tip.style.opacity = 0; node.ownerSVGElement?.classList.remove("dim"); node.classList.remove("on"); };
  node.addEventListener("pointermove", e => show(e.clientX, e.clientY));
  node.addEventListener("pointerleave", hide);
  node.addEventListener("focus", () => { if (node.matches(":focus-visible")) { const b = node.getBoundingClientRect(); show(b.right, b.top); } });
  node.addEventListener("blur", hide);
  return node;
}

/* leaderboard */
const view = { part: "ledger", weights: "all", key: "score", dir: -1 };
function board() {
  const ledger = view.part === "ledger", color = `var(--${view.part})`;
  const cols = [["model", "Model"], ["org", "Developer"], ["weights", "Weights"], ["score", "Accuracy, %"]];
  if (ledger) cols.push(["react", "With ReAct, %"]);
  const head = el("tr", {}, el("th", {}, "#"));
  for (const [key, label] of cols) {
    const th = el("th", { className: key === "react" ? "num" : ["org", "weights"].includes(key) ? "extra" : "", scope: "col" });
    if (view.key === key) th.setAttribute("aria-sort", view.dir < 0 ? "descending" : "ascending");
    th.append(el("button", { type: "button", onclick: () => { view.dir = view.key === key ? -view.dir : ["score", "react"].includes(key) ? -1 : 1; view.key = key; board(); } }, label));
    head.append(th);
  }
  const body = el("tbody");
  for (const g of ledger ? [{ rows: R.ledger, ranked: true }] : R.filings) {
    const byScore = [...g.rows].sort((a, b) => b.score - a.score);
    const rows = g.rows.filter(r => view.weights === "all" || r.weights === view.weights)
      .sort((a, b) => { const p = a[view.key] ?? -1, q = b[view.key] ?? -1; return (typeof p === "string" ? p.localeCompare(q) : p - q) * view.dir; });
    if (!rows.length) continue;
    if (g.title) body.append(el("tr", { className: "group" }, el("td", { colSpan: cols.length + 1 }, el("b", {}, g.title), g.tasks ? ` · ${g.tasks.toLocaleString("en")} tasks` : "")));
    for (const r of rows) body.append(el("tr", {},
      el("td", { className: "rank" }, g.ranked ? String(byScore.indexOf(r) + 1) : "–"),
      el("td", { className: "model" }, r.model),
      el("td", { className: "extra" }, r.org),
      el("td", { className: "extra" }, el("span", { className: "tag" }, el("i", { style: `--t:var(--${r.weights})` }), r.weights === "open" ? "Open" : "Closed")),
      el("td", {}, el("div", { className: "score" }, el("b", {}, f1(r.score)), el("span", { className: "track" }, el("span", { className: "fill", style: `width:${r.score}%` })), r.tasks ? el("small", {}, `${r.tasks.toLocaleString("en")} tasks`) : null)),
      ledger ? el("td", { className: "num" }, r.react == null ? "–" : f1(r.react)) : null));
  }
  $("#board").style.setProperty("--c", color);
  $("#board").replaceChildren(el("thead", {}, head), body);
  $("#note-ledger").hidden = !ledger;
  $("#note-filings").hidden = ledger;
  document.querySelectorAll("[data-part]").forEach(b => b.setAttribute("aria-pressed", b.dataset.part === view.part));
  document.querySelectorAll("[data-weights]").forEach(b => b.setAttribute("aria-pressed", b.dataset.weights === view.weights));
}
document.querySelectorAll("[data-part]").forEach(b => b.onclick = () => { view.part = b.dataset.part; if (view.key === "react") view.key = "score"; board(); });
document.querySelectorAll("[data-weights]").forEach(b => b.onclick = () => { view.weights = b.dataset.weights; board(); });

/* charts */
const chart = (id, draw) => { const box = $(id); return () => { const w = Math.max(280, box.clientWidth); box.replaceChildren(draw(w)); }; };
const table = (id, head, rows) => $(id).replaceChildren(el("div", { className: "scroll" }, el("table", {}, el("thead", {}, el("tr", {}, ...head.map(h => el("th", {}, h)))),
  el("tbody", {}, ...rows.map(r => el("tr", {}, ...r.map(c => el("td", {}, String(c)))))))));
const main = R.ledger.map(r => ({ ...r, filings: R.filings[1].rows.find(x => x.model === r.model).score }));

const scatter = w => {
  const h = 360, l = 44, b = 40, t = 10, r = 16, lo = 10, hi = 80;
  const x = v => l + (v - lo) / (hi - lo) * (w - l - r), y = v => h - b - (v - lo) / (hi - lo) * (h - b - t);
  const s = svg("svg", { viewBox: `0 0 ${w} ${h}` });
  for (const v of [20, 40, 60, 80]) s.append(
    svg("line", { x1: l, x2: w - r, y1: y(v), y2: y(v), stroke: "var(--line-2)" }), svg("text", { x: l - 8, y: y(v) + 4, "text-anchor": "end" }, v),
    svg("text", { x: x(v), y: h - b + 18, "text-anchor": v === 80 ? "end" : "middle" }, v));
  s.append(svg("line", { x1: x(lo), y1: y(lo), x2: x(hi), y2: y(hi), stroke: "var(--ink-3)", "stroke-dasharray": "4 4" }),
    svg("text", { x: x(33), y: y(37), "text-anchor": "end" }, "Equal scores"), svg("text", { x: w - r, y: h - 4, "text-anchor": "end" }, "Ledger, %"), svg("text", { x: l + 6, y: t + 10 }, "Filings, %"));
  const place = { "GPT-5": [0, -13, "middle"], "GPT-5-mini": [-12, -4, "end"], "o4-mini": [12, 5, "start"], "GPT-4.1": [12, 4, "start"], "GPT-4.1-mini": [12, 8, "start"], "Qwen3-30B-A3B": [-12, -2, "end"], "Qwen3-8B": [12, 8, "start"], "Llama-3.1-8B-Instruct": [12, 4, "start"] };
  for (const m of main) {
    const [dx, dy, a] = place[m.model], g = svg("g", { class: "mark" });
    g.append(svg("circle", { cx: x(m.score), cy: y(m.filings), r: 14, fill: "transparent" }),
      svg("circle", { cx: x(m.score), cy: y(m.filings), r: 6.5, fill: `var(--${m.weights})`, stroke: "var(--surface)", "stroke-width": 2 }),
      svg("text", { class: "n", x: x(m.score) + dx, y: y(m.filings) + dy, "text-anchor": a }, short(m.model)));
    s.append(hint(g, m.model, `Ledger ${f1(m.score)}%`, `Filings ${f1(m.filings)}%`));
  }
  return s;
};

let catSort = null;
const heat = w => {
  const c = R.categories, small = w < 620, l = small ? 92 : 170, row = 38, top = small ? 66 : 46, cw = (w - l) / 5;
  const names = Object.keys(c.rows);
  if (catSort != null) names.sort((a, b) => c.rows[b][catSort] - c.rows[a][catSort]);
  const s = svg("svg", { viewBox: `0 0 ${w} ${top + names.length * row}` });
  c.names.forEach((n, j) => {
    const word = { "Accounts payable": "Payables", "Revenue recognition": "Revenue", "Variance analysis": "Variance", "Data integrity": "Integrity", "Financial reporting": "Reporting" }[n];
    const g = svg("g", { style: "cursor:pointer" }, svg("rect", { x: l + j * cw, y: 0, width: cw, height: top - 6, fill: "transparent" }));
    const x = l + (j + .5) * cw;
    g.append(small ? svg("text", { transform: `translate(${x - 8},${top - 8}) rotate(-45)`, class: catSort === j ? "v" : "", style: "font-size:12px" }, word)
      : svg("text", { x, y: 28, "text-anchor": "middle", class: catSort === j ? "v" : "" }, n));
    hint(g, n, `${c.sizes[j]} test tasks`, "Click to sort");
    g.setAttribute("role", "button");
    const sort = () => { catSort = catSort === j ? null : j; draws.heat(); };
    g.onclick = sort; g.onkeydown = e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); sort(); } };
    s.append(g);
  });
  const dark = getComputedStyle(document.documentElement).colorScheme === "dark";
  names.forEach((m, i) => {
    s.append(svg("text", { class: "n", x: l - 10, y: top + i * row + 23, "text-anchor": "end", style: small ? "font-size:11px" : "" }, small ? short(m).replace("-A3B", "") : short(m)));
    c.rows[m].forEach((v, j) => {
      const p = Math.round(6 + (v - 10) / 70 * 94), g = svg("g", { class: "mark" },
        svg("rect", { x: l + j * cw + 1, y: top + i * row + 1, width: cw - 2, height: row - 2, rx: 4, fill: `color-mix(in oklab, var(--ledger) ${p}%, var(--surface))` }),
        svg("text", { class: "v", x: l + (j + .5) * cw, y: top + i * row + 24, "text-anchor": "middle", style: `fill:${dark ? (p > 68 ? "#0a0f16" : "#fff") : p > 88 ? "#fff" : "#0d1a2b"}` }, f1(v)));
      s.append(hint(g, `${m}: ${f1(v)}%`, c.names[j], `${c.sizes[j]} test tasks`));
    });
  });
  return s;
};

/* two values per model joined by a line */
const pairs = (rows, a, b) => w => {
  const l = w < 460 ? 104 : 132, r = 14, row = 38, top = 6, h = top + rows.length * row + 24, x = v => l + v / 80 * (w - l - r);
  const s = svg("svg", { viewBox: `0 0 ${w} ${h}` });
  for (const v of [0, 20, 40, 60, 80]) s.append(svg("line", { x1: x(v), x2: x(v), y1: top, y2: h - 22, stroke: "var(--line-2)" }), svg("text", { x: x(v), y: h - 4, "text-anchor": v === 80 ? "end" : "middle" }, v));
  rows.forEach((m, i) => {
    const y = top + i * row + row / 2, p = m[a.key], q = m[b.key], left = Math.min(p, q), right = Math.max(p, q), d = q - p;
    const g = svg("g", { class: "mark" }, svg("rect", { x: 0, y: y - row / 2, width: w, height: row, fill: "transparent" }),
      svg("text", { class: "n", x: l - 12, y: y + 4, "text-anchor": "end" }, short(m.model)),
      svg("line", { x1: x(p), x2: x(q), y1: y, y2: y, stroke: "var(--ink-3)", "stroke-width": 2 }),
      svg("circle", { cx: x(p), cy: y, r: 6, fill: a.color, stroke: "var(--surface)", "stroke-width": 2 }),
      svg("circle", { cx: x(q), cy: y, r: 6, fill: b.color, stroke: "var(--surface)", "stroke-width": 2 }),
      svg("text", { x: x(left) - 11, y: y + 4, "text-anchor": "end" }, f1(left)), svg("text", { x: x(right) + 11, y: y + 4 }, f1(right)));
    s.append(hint(g, m.model, `${a.name}: ${f1(p)}%`, `${b.name}: ${f1(q)}%`, `Difference: ${d > 0 ? "+" : "−"}${f1(Math.abs(d))} points`));
  });
  return s;
};

const failures = w => {
  const F = R.failures, narrow = w < 620, l = narrow ? 0 : 200, row = narrow ? 62 : 46, h = F.rows.length * row;
  const s = svg("svg", { viewBox: `0 0 ${w} ${h}` });
  F.rows.forEach((m, i) => {
    const y = i * row + (narrow ? 24 : 8), bar = 28;
    s.append(svg("text", { class: "n", x: narrow ? 0 : l - 12, y: narrow ? y - 7 : y + 19, "text-anchor": narrow ? "start" : "end" }, `${m.model} · ${m.part}`));
    let x = l;
    m.values.forEach((v, j) => {
      const width = v / 100 * (w - l);
      if (!v) return;
      const g = svg("g", { class: "mark" }, svg("rect", { x: x + 1, y, width: Math.max(1, width - 2), height: bar, rx: 3, fill: `var(--s${j + 1})` }));
      if (width > 30) g.append(svg("text", { class: "v", x: x + width / 2, y: y + 19, "text-anchor": "middle", style: "fill:" + (j === 0 ? "#fff" : j === 5 ? "var(--ink)" : "#172b44") }, v));
      s.append(hint(g, `${F.names[j]}: ${v}%`, `${m.model}, ${m.part}`));
      x += width;
    });
  });
  return s;
};

/* horizontal or vertical single-series bars */
const depth = w => {
  const h = 230, b = 26, t = 24, bw = Math.min(84, w / R.depth.length - 26), step = w / R.depth.length;
  const s = svg("svg", { viewBox: `0 0 ${w} ${h}` }, svg("line", { x1: 0, x2: w, y1: h - b, y2: h - b, stroke: "var(--line)" }));
  R.depth.forEach(([name, v], i) => {
    const x = step * (i + .5) - bw / 2, y = h - b - v / 70 * (h - b - t), z = h - b;
    const g = svg("g", { class: "mark" }, svg("rect", { x: step * i, y: 0, width: step, height: h, fill: "transparent" }),
      svg("path", { d: `M${x},${z}V${y + 4}q0,-4 4,-4h${bw - 8}q4,0 4,4V${z}Z`, fill: "var(--filings)" }),
      svg("text", { class: "v", x: x + bw / 2, y: y - 8, "text-anchor": "middle" }, f1(v)), svg("text", { x: x + bw / 2, y: h - 7, "text-anchor": "middle" }, name));
    s.append(hint(g, `${f1(v)}%`, `${name} calls in the reference plan`));
  });
  return s;
};
const funnel = w => {
  const narrow = w < 620, l = narrow ? 0 : 230, row = narrow ? 54 : 42, s = svg("svg", { viewBox: `0 0 ${w} ${R.funnel.length * row}` });
  R.funnel.forEach(([name, v], i) => {
    const y = i * row + (narrow ? 20 : 6), width = v / 10000 * (w - l - 58), prev = i ? R.funnel[i - 1][1] : v;
    const g = svg("g", { class: "mark" }, svg("rect", { x: 0, y: i * row, width: w, height: row, fill: "transparent" }),
      svg("text", { class: "n", x: narrow ? 0 : l - 12, y: narrow ? y - 6 : y + 19, "text-anchor": narrow ? "start" : "end" }, name),
      svg("path", { d: `M${l},${y}h${width - 4}q4,0 4,4v20q0,4 -4,4h${4 - width}Z`, fill: "var(--ledger)" }),
      svg("text", { class: "v", x: l + width + 9, y: y + 19 }, v.toLocaleString("en")));
    s.append(hint(g, `${v.toLocaleString("en")} tasks`, name, prev > v ? `${(prev - v).toLocaleString("en")} removed at this stage` : "Nothing removed"));
  });
  return s;
};

const react = R.ledger.filter(r => r.react != null);
const draws = {
  scatter: chart("#c-scatter", scatter), heat: chart("#c-heat", heat),
  react: chart("#c-react", pairs(react, { key: "score", name: "Native tool calls", color: "var(--s1)" }, { key: "react", name: "ReAct", color: "var(--s2)" })),
  closed: chart("#c-closed", pairs(R.closed_book, { key: "without", name: "Without tools", color: "var(--ink-3)" }, { key: "with", name: "With tools", color: "var(--filings)" })),
  depth: chart("#c-depth", depth), failures: chart("#c-failures", failures), funnel: chart("#c-funnel", funnel),
};
const drawAll = () => Object.values(draws).forEach(d => d());
$("#l-failures").replaceChildren(...R.failures.names.map((n, j) => el("span", {}, el("i", { style: `--t:var(--s${j + 1})` }), n)));
table("#t-scatter", ["Model", "Ledger, %", "Filings, %"], main.map(m => [m.model, f1(m.score), f1(m.filings)]));
table("#t-heat", ["Model", ...R.categories.names], Object.entries(R.categories.rows).map(([m, v]) => [m, ...v.map(f1)]));
table("#t-react", ["Model", "Native, %", "ReAct, %"], react.map(m => [m.model, f1(m.score), f1(m.react)]));
table("#t-closed", ["Model", "Without tools, %", "With tools, %"], R.closed_book.map(m => [m.model, f1(m.without), f1(m.with)]));
table("#t-depth", ["Calls", "Accuracy, %"], R.depth.map(d => [d[0], f1(d[1])]));
table("#t-failures", ["Model", "Part", ...R.failures.names], R.failures.rows.map(m => [m.model, m.part, ...m.values]));
table("#t-funnel", ["Stage", "Tasks"], R.funnel.map(([n, v]) => [n, v.toLocaleString("en")]));

/* step-by-step runs */
const play = { task: 0, run: 0, step: 0 };
const pretty = t => { try { const d = JSON.parse(t); return d.columns ? d.columns.join(" | ") + "\n" + d.rows.map(r => r.join(" | ")).join("\n") : t; } catch { return t; } };
function example() {
  const x = X[play.task], run = x.runs[play.run], done = play.step >= run.steps.length, part = x.part.toLowerCase();
  $("#play").style.cssText = `--c:var(--${part});--soft:var(--${part}-soft)`;
  $("#tasks").replaceChildren(...X.map((t, i) => el("button", { type: "button", "aria-pressed": i === play.task, style: `--c:var(--${t.part.toLowerCase()})`, onclick: () => { Object.assign(play, { task: i, run: 0, step: 0 }); example(); } }, el("small", {}, t.part), t.question)));
  $("#runs").replaceChildren(...x.runs.map((r, i) => el("button", { type: "button", "aria-pressed": i === play.run, onclick: () => { play.run = i; play.step = 0; example(); } }, short(r.model))));
  const items = run.steps.slice(0, play.step + 1).map(s => el("li", {}, el("div", { className: "t" }, s.tool || "No tool"), el("pre", {}, s.call || "(no arguments)"), el("pre", { className: "res" }, pretty(s.result))));
  if (done) items.push(el("li", {}, el("div", { className: "t" }, "Answer"), el("pre", {}, run.answer),
    el("p", { className: "verdict " + (run.correct ? "ok" : "no"), style: "margin:10px 0 0" }, run.correct ? "✓ Correct" : `✗ Wrong. Reference: ${x.reference}`)));
  $("#steps").replaceChildren(...items);
  [...$("#steps").children].slice(0, -1).forEach(n => n.style.animation = "none");
  $("#next").hidden = $("#all").hidden = done;
  $("#again").hidden = !done;
  $("#next").textContent = play.step + 1 < run.steps.length ? "Next step" : "Show the answer";
}
$("#next").onclick = () => { play.step++; example(); };
$("#again").onclick = () => { play.step = 0; example(); };
$("#all").onclick = () => { play.step = X[play.task].runs[play.run].steps.length; example(); };

document.querySelectorAll(".copy").forEach(b => b.onclick = async () => {
  try { await navigator.clipboard.writeText(b.parentElement.querySelector("pre").textContent); b.textContent = "Copied"; } catch { b.textContent = "Press Ctrl+C"; }
  setTimeout(() => b.textContent = "Copy", 1500);
});
board(); example(); drawAll();
let width = innerWidth;
addEventListener("resize", () => { if (innerWidth !== width) { width = innerWidth; drawAll(); } });
matchMedia("(prefers-color-scheme: dark)").addEventListener("change", drawAll);
