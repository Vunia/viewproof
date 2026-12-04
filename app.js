/* Viewproof web demo. Same pages and charts as the Streamlit app, running entirely in the browser on precomputed
   synthetic data (data.js). The file-cleaning on "Add data" runs here too, on files up to a few MB. */
"use strict";
const D = window.VP;
const C = { z50: "#FAFAFA", z100: "#F4F4F5", z200: "#E4E4E7", z300: "#D4D4D8", z400: "#A1A1AA", z500: "#71717A", z700: "#3F3F46", z900: "#18181B",
  accent: "#4F46E5", soft: "#C7D2FE", mid: "#A5B4FC", coral: "#F06A55", teal: "#10B981", amber: "#F59E0B", red: "#E5484D" };
const K = D.kpis;
const S = { rule: "5+ minutes", uploads: [] };

// ------------------------------------------------------------------ helpers
const $ = (s, el = document) => el.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const n0 = v => Math.round(v).toLocaleString("en-US");
const f1 = v => (+v).toFixed(1), f0 = v => (+v).toFixed(0), f2 = v => (+v).toFixed(2);
const by = (k, desc) => (a, b) => desc ? b[k] - a[k] : a[k] - b[k];
const sum = (a, k) => a.reduce((s, r) => s + (k ? r[k] : r), 0);
let uid = 0;
const LAYOUT = {
  font: { family: "Inter, -apple-system, Segoe UI, sans-serif", size: 12, color: C.z700 }, paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "rgba(0,0,0,0)",
  margin: { l: 4, r: 4, t: 8, b: 4 }, showlegend: false, legend: { orientation: "h", y: -0.16, x: 0, font: { color: C.z500, size: 11 } },
  hoverlabel: { bgcolor: "white", bordercolor: C.z200, font: { color: C.z900, family: "Inter", size: 12 } },
  xaxis: { gridcolor: C.z100, zeroline: false, automargin: true, tickfont: { color: C.z400, size: 11 }, title: { font: { color: C.z500, size: 12 } } },
  yaxis: { gridcolor: C.z100, zeroline: false, automargin: true, tickfont: { color: C.z500, size: 11 }, title: { font: { color: C.z500, size: 12 } } },
};
function merge(a, b) {
  const o = { ...a };
  for (const k in b) o[k] = b[k] && typeof b[k] === "object" && !Array.isArray(b[k]) && a[k] && typeof a[k] === "object" ? merge(a[k], b[k]) : b[k];
  return o;
}
const PENDING = [];
function plot(traces, layout = {}, height = 320) {
  const id = "p" + (++uid);
  // bars with text labels: say so explicitly (the shared style otherwise trips Plotly's axis-type guess)
  const cat = traces.some(t => t.type === "bar" && t.orientation !== "h" && typeof (t.x || [])[0] === "string");
  if (cat) layout = merge({ xaxis: { type: "category" } }, layout);
  const hcat = traces.some(t => t.type === "bar" && t.orientation === "h" && typeof (t.y || [])[0] === "string");
  if (hcat) layout = merge({ yaxis: { type: "category" } }, layout);
  PENDING.push(() => Plotly.newPlot(id, traces, merge(LAYOUT, { height, ...layout }), { displayModeBar: false, responsive: true }));
  return `<div id="${id}" style="height:${height}px"></div>`;
}
function trust(conf, n, cav) {
  const col = { High: C.teal, Medium: C.amber, Low: C.red }[conf];
  return `<div class="trust"><span class="pill" style="--c:${col}"><span class="dot"></span>${conf} confidence${n ? " · " + n0(n) + " homes" : ""} ⓘ
    <span class="tiptext"><b>What the data misses</b><br>${cav}</span></span></div>`;
}
const card = (title, [chart, msg, tr], extra = "") => `<div class="card"><div class="ctitle">${title}</div><div class="cinsight">${msg}</div>${chart}${extra}${trust(...tr)}</div>`;
const kpis = items => `<div class="kpis" style="--n:${items.length}">` + items.map(([l, v, d, k]) =>
  `<div class="kpi"><div class="l">${l}</div><div class="v">${v}</div>${d ? `<div class="d ${k || ""}">${d}</div>` : ""}</div>`).join("") + "</div>";
const section = (num, title, sub) => `<div class="sec"><h2><span>${num}</span>${title}</h2><p>${sub}</p></div>`;
const table = (rows, cols) => `<div class="tablewrap"><table><tr>${cols.map(c => `<th>${c[0]}</th>`).join("")}</tr>` +
  rows.map(r => "<tr>" + cols.map(c => `<td>${c[2] ? c[2](r[c[1]], r) : esc(r[c[1]])}</td>`).join("") + "</tr>").join("") + "</table></div>";
function header(title, sub, controls = true) {
  return `<div class="tb"><div><h1>${title}</h1><div class="sub">${sub}</div></div>` + (controls ? `<div class="right">
    <span class="chip"><b>Campaign</b>Night Harbor · NSTV</span><span class="chip"><b>Period</b>Apr–Jun 2025</span>
    <span class="seg" data-rule>${["Any viewing", "5+ minutes"].map(r => `<button class="${S.rule === r ? "on" : ""}">${r}</button>`).join("")}</span></div>` : "") + "</div>";
}
const q = {
  ac: () => D.ad_context.filter(r => !r.show.startsWith("(unknown")).sort(by("tune5", true)),
  rs: m => D.race_scores.find(r => r.model === m),
  lead: () => D.spider.find(r => r.title.includes("(lead-in")),
};

// ------------------------------------------------------------------ charts (same logic as app/common/charts.py)
const CH = {
  honest(easy) {
    const [a, b, lab] = easy ? [K.raw_real_exposed, K.raw_real_unexposed, "Didn't see the ad"] : [K.matched_exposed, K.matched_control, "Didn't see it, same habits"];
    const pl = D.placebos.filter(r => r.outcome.startsWith("PLACEBO") && r.outcome.includes("5+")).map(r => r.ratio);
    const msg = easy ? `The easy story: ads made homes ${f0(K.raw_ratio_real)}× more likely to watch. Misleading.`
      : `The honest story: ads helped about ${f1(K.matched_ratio_real)}×, not ${f0(K.raw_ratio_real)}×.`;
    const tr = easy ? ["Low", null, "compares heavy TV watchers with light ones."]
      : ["Medium", K.matched_n, `placebo shows give ${f2(Math.min(...pl))}–${f2(Math.max(...pl))}×, so part of the effect is still habit.`];
    return [plot([{ type: "bar", x: ["Saw the ad", lab], y: [a, b], marker: { color: [C.accent, C.z300] }, text: [f2(a) + "%", f2(b) + "%"], textposition: "outside", cliponaxis: false, width: 0.5 }],
      { yaxis: { title: { text: "% really watched (5+ min)" }, range: [0, 1.25 * Math.max(K.raw_real_exposed, K.matched_exposed)] } }, 300), msg, tr];
  },
  funnel(view = "Everyone") {
    let f = D.funnel.filter(r => r.view === view).sort(by("step"));
    const base = f[0];
    if (view === "Everyone") f = f.slice(1);
    const [tuned, real, back] = f.slice(-3).map(r => r.homes);
    return [plot([{ type: "funnel", y: f.map(r => r.label), x: f.map(r => r.homes), textinfo: "value+percent previous",
      marker: { color: ["#E0E7FF", C.mid, C.accent, "#312E81"].slice(-f.length) }, connector: { fillcolor: C.z100 } }], { margin: { l: 4, r: 4, t: 8, b: 4 }, yaxis: { automargin: true } }, 330),
      `Of ${n0(tuned)} homes that tuned in, only ${n0(real)} stayed 5+ minutes and ${n0(back)} came back for episode 2.`, ["High", base.homes, "only panel TVs are counted."]];
  },
  spider(n = 9) {
    const sp = [...D.spider].sort(by("lift", true)).slice(0, n);
    const th = sp.map(r => { const t = r.title.replace(" (lead-in, ep 1)", "*"); return t.length <= 18 ? t : t.slice(0, 16).trim() + "…"; });
    const name = sp[0].title.replace(" (lead-in, ep 1)", ", the show right before the premiere");
    return [plot([{ type: "scatterpolar", r: [...sp.map(r => r.lift), sp[0].lift], theta: [...th, th[0]], fill: "toself", fillcolor: "rgba(79,70,229,.15)",
      line: { color: C.accent, width: 2 }, marker: { size: 6 }, hovertemplate: "%{theta}: %{r:.1f}× more likely<extra></extra>" }],
      { polar: { bgcolor: "rgba(0,0,0,0)", radialaxis: { ticksuffix: "×", angle: 90, tickfont: { size: 10, color: C.z400 }, gridcolor: C.z100 }, angularaxis: { gridcolor: C.z100, tickfont: { size: 11 } } } }, 460),
      `Fans were ${f0(sp[0].lift)}× more likely than average to watch ${name}.`, ["High", K.ep1_real, "a link, not a cause. *lead-in episode."]];
  },
  race() {
    const sh = q.rs("Shows watched"), dm = q.rs("Demographics");
    const line = (m, col) => { const r = D.race.filter(x => x.model === m); return { type: "scatter", mode: "lines", name: m, x: r.map(x => x.pct_homes), y: r.map(x => x.pct_fans), line: { color: col, width: 3 } }; };
    return [plot([line("Shows watched", C.accent), line("Demographics", C.z400), { type: "scatter", mode: "lines", name: "Random", x: [0, 100], y: [0, 100], line: { color: C.z300, dash: "dot" } }],
      { showlegend: true, xaxis: { title: { text: "% of homes targeted" } }, yaxis: { title: { text: "% of fans found" } },
        shapes: [{ type: "line", x0: 10, x1: 10, y0: 0, y1: 100, line: { dash: "dash", color: C.z200 } }] }, 420),
      `Targeting by shows finds <b>${f0(sh.top10_capture)}%</b> of fans in the top 10% of homes. Demographics: ${f0(dm.top10_capture)}%.`,
      ["High", Math.round(K.homes_total * 0.3), "tested on homes the model never saw."]];
  },
  placement() {
    const ac = q.ac(), dm = D.demo_tunein.filter(r => r.hh >= 60), lo = Math.min(...dm.map(r => r.tune5)), hi = Math.max(...dm.map(r => r.tune5));
    const cols = ac.map((_, i) => i < 3 ? C.accent : i === ac.length - 1 ? C.coral : C.z300);
    return [plot([{ type: "bar", orientation: "h", x: ac.map(r => r.tune5), y: ac.map(r => r.show), marker: { color: cols }, text: ac.map(r => f1(r.tune5) + "%"),
      textposition: "outside", cliponaxis: false, customdata: ac.map(r => r.hh), hovertemplate: "%{y}: %{x:.1f}% (%{customdata} homes)<extra></extra>" }],
      { yaxis: { autorange: "reversed" }, xaxis: { title: { text: "% who saw the ad there and really watched" } },
        shapes: [{ type: "rect", x0: lo, x1: hi, y0: 0, y1: 1, yref: "paper", fillcolor: C.z400, opacity: 0.14, line: { width: 0 }, layer: "below" }] }, 380),
      `Where the ad ran mattered: ${f1(ac[0].tune5)}% after ${ac[0].show}, ${f1(ac.at(-1).tune5)}% after ${ac.at(-1).show}. Shaded band = every demographic group (${f1(lo)}–${f1(hi)}%).`,
      ["Medium", sum(ac, "hh"), `groups of ${n0(Math.min(...ac.map(r => r.hh)))}–${n0(Math.max(...ac.map(r => r.hh)))} homes per show.`]];
  },
  episodes() {
    const e = [...D.episodes].sort(by("ep")), x = e.map(r => "Ep " + r.ep);
    const ch = 100 * (e.at(-1).real_homes / e[0].real_homes - 1);
    const trend = ch >= 5 ? `grew ${f0(ch)}%` : ch <= -5 ? `fell ${f0(-ch)}%` : "held steady";
    return [plot([{ type: "bar", x, y: e.map(r => r.any_homes), name: "Any viewing", marker: { color: C.z200 } },
      { type: "bar", x, y: e.map(r => r.real_homes), name: "Real viewers", marker: { color: C.accent }, text: e.map(r => n0(r.real_homes)), textposition: "outside", cliponaxis: false }],
      { barmode: "overlay", bargap: 0.45, showlegend: true }, 380),
      `Any-viewing fell ${f0(100 * (1 - e.at(-1).any_homes / e[0].any_homes))}% (the flippers left), but real viewers ${trend} by episode 3; ${f0(K.returned_pct)}% of ep 1 viewers came back.`,
      ["High", sum(e, "any_homes"), "episodes 2–3 matched by title and date."]];
  },
  missed() {
    const m = D.missed, ao = m.find(r => r.band === "Apps only");
    return [plot([{ type: "bar", x: m.map(r => r.band), y: m.map(r => r.saw_ad), name: "% of homes that saw an ad", marker: { color: C.z300 }, text: m.map(r => f0(r.saw_ad) + "%"), textposition: "outside", cliponaxis: false },
      { type: "bar", x: m.map(r => r.band), y: m.map(r => r.share_of_fans), name: "% of all real viewers", marker: { color: C.accent }, text: m.map(r => f0(r.share_of_fans) + "%"), textposition: "outside", cliponaxis: false }],
      { barmode: "group", showlegend: true, yaxis: { showticklabels: false } }, 380),
      `App-only homes: only ${f0(ao.saw_ad)}% saw an ad, yet they're ${f0(ao.share_of_fans)}% of real viewers.`, ["Medium", sum(m, "homes"), "app ads may be under-recorded in the panel."]];
  },
  heatmap() {
    const days = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"], hrs = [...Array(24).keys()];
    const z = days.map((_, d) => hrs.map(h => (D.heatmap.find(r => r.dow === d && r.hour_et === h) || {}).total_h ?? null));
    const sh = days.map((_, d) => hrs.map(h => { const r = D.heatmap.find(r => r.dow === d && r.hour_et === h); return r ? 100 * (r.stream_h || 0) / r.total_h : null; }));
    const best = [...D.heatmap].sort(by("total_h", true))[0];
    return [plot([{ type: "heatmap", z, x: hrs.map(h => h + ":00"), y: days, customdata: sh, colorscale: [[0, C.z50], [0.5, C.mid], [1, "#312E81"]],
      hovertemplate: "%{y} %{x}: %{z:,.0f} h · %{customdata:.0f}% apps<extra></extra>", colorbar: { title: { text: "Hours" } } }], { xaxis: { type: "category" }, yaxis: { type: "category" } }, 300),
      `Peak: ${days[best.dow]} at ${best.hour_et}:00 ET (premiere night). Hover a cell to see how much of it is apps.`, ["Medium", null, "UTC converted to Eastern; other time zones shift slightly."]];
  },
  galaxy() {
    const g = D.galaxy, grp = r => r.fan_lift >= 2.5 ? "Night Harbor fans love it" : r.fan_lift != null ? "Some Night Harbor fans" : "Other shows";
    const top = new Set([...g].sort(by("homes", true)).slice(0, 6).map(r => r.title).concat(g.filter(r => r.fan_lift >= 2.5).map(r => r.title)));
    const mx = Math.max(...g.map(r => r.homes));
    const tr = [["Night Harbor fans love it", C.accent], ["Some Night Harbor fans", C.mid], ["Other shows", C.z200]].map(([name, col]) => {
      const r = g.filter(x => grp(x) === name);
      return { type: "scatter", mode: "markers+text", name, x: r.map(x => x.x), y: r.map(x => x.y), text: r.map(x => top.has(x.title) ? x.title : ""), textposition: "top center",
        textfont: { size: 11, color: C.z900 }, marker: { size: r.map(x => 8 + 26 * Math.sqrt(x.homes / mx)), color: col, opacity: 0.85 },
        customdata: r.map(x => [x.title, x.network || "app", n0(x.homes), x.fan_lift == null ? "–" : f1(x.fan_lift) + "×"]),
        hovertemplate: "<b>%{customdata[0]}</b> (%{customdata[1]})<br>%{customdata[2]} homes · fan lift %{customdata[3]}<extra></extra>" };
    });
    return [plot(tr, { showlegend: true, xaxis: { visible: false }, yaxis: { visible: false } }, 440),
      "Each dot is a show; shows that share viewers sit close together. Dark blue = where Night Harbor fans come from.", ["Medium", mx, "a 2D map of overlap, distances are approximate."]];
  },
  river() {
    const r = D.river, nodes = [...new Set([...r.map(x => x.source), ...r.map(x => x.target)])];
    const col = n => n.includes("Quiz Night") ? C.accent : n.startsWith("Episode") ? C.z900 : n.includes("Dropped") ? C.z200 : C.mid;
    const lead = r.find(x => x.source.includes("first")).homes, ep1 = sum(r.filter(x => x.target === "Episode 1"), "homes");
    return [plot([{ type: "sankey", node: { label: nodes, color: nodes.map(col), pad: 18, thickness: 16, line: { width: 0 } },
      link: { source: r.map(x => nodes.indexOf(x.source)), target: r.map(x => nodes.indexOf(x.target)), value: r.map(x => x.homes), color: "rgba(165,180,252,.35)" } }], {}, 440),
      `${f0(100 * lead / ep1)}% of episode 1's real viewers came straight from the lead-in. Many episode 2–3 viewers were new.`, ["High", ep1, "real viewers only (5+ minutes)."]];
  },
  patterns() {
    const p = [...D.patterns].sort(by("rate", true));
    return [plot([{ type: "bar", x: p.map(r => r.taste), y: p.map(r => r.rate), marker: { color: [C.accent, C.mid, C.z300, C.z200] }, text: p.map(r => f2(r.rate) + "%"), textposition: "outside", cliponaxis: false }],
      { yaxis: { title: { text: "% really watched Night Harbor" } } }, 300),
      `Homes that watched both game shows and reality in April were ${f0(p[0].rate / p.at(-1).rate)}× more likely to really watch than homes that watched neither.`,
      ["High", sum(p, "homes"), "April viewing only, before any ad aired."]];
  },
  webData(show) {
    if (show === "Night Harbor") return [D.spider.map(r => ({ other: r.title.replace(" (lead-in, ep 1)", ""), other_network: r.network, pct_of_fans: r.pct_of_fans, pct_of_all: r.pct_of_all, lift: r.lift })),
      K.ep1_real, "real viewers of episode 1 (5+ min), shows they watched before the premiere"];
    const d = D.web.filter(r => r.shw === show);
    return [d, d.length ? d[0].show_homes : 0, "homes that watched it 5+ minutes, and the other shows they watched"];
  },
  web(show = "Night Harbor", n = 10) {
    const NET = { NSTV: C.accent, MERIDIAN: C.mid, ATLAS: C.z400, CRESCENT: C.z300, SUMMIT: "#C4B5FD" };
    let [d, base, desc] = CH.webData(show);
    d = d.filter(r => r.pct_of_fans >= 10).sort(by("lift", true)).slice(0, n);
    if (!d.length) return [plot([], {}, 200), "Not enough data for this show.", ["Low", null, "too few viewers"]];
    const lmin = Math.min(...d.map(r => r.lift)), lmax = Math.max(...d.map(r => r.lift)), fmax = Math.max(...d.map(r => r.pct_of_fans));
    const st = l => lmax === lmin ? 0 : (l - lmin) / (lmax - lmin), tr = [], pts = [];
    d.forEach((r, i) => {
      const ang = Math.PI / 2 - 2 * Math.PI * i / d.length, rad = 1 - 0.45 * st(r.lift), x = rad * Math.cos(ang), y = rad * Math.sin(ang);
      pts.push([x, y]);
      tr.push({ type: "scatter", mode: "lines", x: [0, x], y: [0, y], hoverinfo: "skip", line: { color: `rgba(79,70,229,${(0.15 + 0.55 * st(r.lift)).toFixed(2)})`, width: 1.5 + 9 * r.pct_of_fans / fmax } });
    });
    for (const ring of [0.55, 1]) {
      const th = [...Array(121).keys()].map(k => 2 * Math.PI * k / 120);
      tr.push({ type: "scatter", mode: "lines", x: th.map(t => ring * Math.cos(t)), y: th.map(t => ring * Math.sin(t)), line: { color: C.z200, width: 1, dash: "dot" }, hoverinfo: "skip" });
    }
    tr.push({ type: "scatter", mode: "markers+text", x: pts.map(p => p[0]), y: pts.map(p => p[1]), textposition: pts.map(p => p[1] >= 0 ? "top center" : "bottom center"),
      text: d.map(r => `<b>${r.other.length <= 22 ? r.other : r.other.slice(0, 20) + "…"}</b><br>${f1(r.lift)}×`), textfont: { size: 11, color: C.z900 },
      marker: { size: d.map(r => 22 + 26 * st(r.lift)), color: d.map(r => NET[String(r.other_network || "").toUpperCase()] || C.soft), line: { color: "white", width: 2 } },
      customdata: d.map(r => [r.other, r.other_network || "app", r.pct_of_fans, r.pct_of_all, r.lift]),
      hovertemplate: "<b>%{customdata[0]}</b> (%{customdata[1]})<br>%{customdata[2]:.0f}% of the audience watched it<br>vs %{customdata[3]:.0f}% of all homes<br><b>%{customdata[4]:.1f}× more likely</b><extra></extra>" });
    tr.push({ type: "scatter", mode: "markers+text", x: [0], y: [0], text: [`<b>${esc(show)}</b>`], textposition: "middle center", textfont: { color: "white", size: 12 },
      marker: { size: 96, color: C.z900, line: { color: "white", width: 4 } }, hovertemplate: `<b>${esc(show)}</b><br>${n0(base)} ${desc.split(",")[0]}<extra></extra>` });
    return [plot(tr, { xaxis: { visible: false, range: [-1.45, 1.45] }, yaxis: { visible: false, range: [-1.3, 1.3], scaleanchor: "x" } }, 560),
      `${esc(show)}'s audience is <b>${f1(d[0].lift)}× more likely</b> than an average home to watch <b>${esc(d[0].other)}</b>. Closer and thicker = stronger link. Size = how much more likely.`,
      [base >= 500 ? "High" : "Medium", base, desc + ". Shows a link, not a cause."], d];
  },
};

// ------------------------------------------------------------------ pages
const PAGES = {};
PAGES[""] = () => {
  const viewers = S.rule === "5+ minutes" ? K.ep1_real : K.ep1_any, sh = q.rs("Shows watched"), dm = q.rs("Demographics"), ac = q.ac(), lead = q.lead();
  const rv = D.river, leadShare = 100 * rv.find(x => x.source.includes("first")).homes / sum(rv.filter(x => x.target === "Episode 1"), "homes");
  const todo = [["Advertise in the lead-in", `${f0(leadShare)}% of real viewers came straight from Quiz Night Live. Fans were ${f0(lead.lift)}× more likely than average to watch it.`],
    [`Move budget to ${ac[0].show}`, `Ads there turned ${f1(ac[0].tune5)}% of viewers into real viewers, vs ${f1(ac.at(-1).tune5)}% on ${ac.at(-1).show}.`],
    ["Target by shows, not demographics", `Show-based targeting finds ${f0(sh.top10_capture)}% of future fans in the top 10% of homes.`]];
  return header("Night Harbor · campaign overview", `${n0(K.ep1_any)} homes tuned in. Only ${n0(K.ep1_real)} really watched. Here's what to do about it.`) +
    `<div class="note"><b>Live demo on synthetic data.</b> Night Harbor, NSTV and every other show, network and household here are invented. The traps and the method are real: this is the trust layer we built at a TV-data hackathon.</div>` +
    kpis([["Viewers of episode 1", n0(viewers), "counting " + S.rule, S.rule === "5+ minutes" ? "" : "bad"],
      ["Flippers", f0(K.ep1_under_1min_pct) + "%", "watched under 1 minute", "bad"],
      ["Honest ad effect", f1(K.matched_ratio_real) + "×", `not the ${f0(K.raw_ratio_real)}× it seems`, "good"],
      ["Fans found in top 10%", f0(sh.top10_capture) + "%", `by shows · ${f0(dm.top10_capture)}% by demographics`, "good"]]) +
    `<div class="grid g21">${card("Audience web: where Night Harbor's viewers come from", CH.web("Night Harbor", 10))}
      <div class="card"><div class="ctitle">What to do next</div><div class="cinsight">Three actions, straight from the data.</div>
      ${todo.map(([t, d], i) => `<div class="todo"><div class="n">${i + 1}</div><div><div class="t">${t}</div><div class="d">${d}</div></div></div>`).join("")}
      <a class="link" href="#/planner">Plan the next ads</a><a class="link" href="#/audience-web">Explore the web for any show</a><a class="link" href="#/data-health">See the 8 traps in this data</a></div></div>
    <div class="grid g2">${card("Viewer funnel", CH.funnel())}${card("Where the ad worked best", CH.placement())}</div>` + uploadsBlock();
};
PAGES["audience-web"] = () => {
  const opts = ["Night Harbor", ...[...D.web_shows].sort(by("homes", true)).map(r => r.title)];
  const show = S.webShow || "Night Harbor", n = S.webN || 10;
  const res = CH.web(show, n), d = res[3] || [];
  return header("Audience web", "Pick a show to see which other shows its audience comes from. The closer and thicker the line, the stronger the link.") +
    `<div class="controls"><div><label class="lab">Show</label><select id="webShow">${opts.map(o => `<option ${o === show ? "selected" : ""}>${esc(o)}</option>`).join("")}</select></div>
     <div><label class="lab">Shows in the web: <b id="webNv">${n}</b></label><input id="webN" type="range" min="6" max="14" value="${n}"></div></div>` +
    card(`Where ${esc(show)}'s audience comes from`, res) +
    `<div class="card" style="margin-top:16px"><div class="ctitle">The numbers behind the web</div>${table(d, [["Show", "other"], ["Network", "other_network", v => esc(v || "app")],
      ["% of the audience watched it", "pct_of_fans", f1], ["% of all homes", "pct_of_all", f1], ["× more likely", "lift", f1]])}</div>
    <p class="cinsight">How to use it: buy ads on the shows in the web. Their viewers are the most likely to watch your show. For Night Harbor, only viewing before the premiere counts.</p>`;
};
const INSIGHT_TABS = ["Honest vs easy", "Funnel", "Where fans come from", "Find the next fans", "Where the ad worked", "Episodes", "Who the ads missed"];
PAGES.insights = () => {
  const t = S.tab || 0;
  let body = "";
  if (t === 0) {
    const easy = S.easy !== false;
    body = `<div class="controls"><div><label class="lab">Slide to see the honest answer</label><span class="seg" data-easy>${["Easy answer", "Honest answer"].map((l, i) => `<button class="${(i === 0) === easy ? "on" : ""}">${l}</button>`).join("")}</span></div></div>
      <div class="grid g12"><div class="card">${kpis([["Homes that watched episode 1", n0(easy ? K.ep1_any : K.ep1_real), easy ? "anyone, even 1 second" : `−${n0(K.ep1_any - K.ep1_real)} flippers removed`, easy ? "" : "good"],
        ["How much the ads boosted viewing", easy ? f0(K.raw_ratio_real) + "×" : f1(K.matched_ratio_real) + "×", easy ? "vs homes that didn't see it" : "vs homes with the same viewing habits", easy ? "bad" : "good"]])}
      <div class="cinsight">${easy ? "Heavy TV watchers see more ads <i>and</i> watch more new shows anyway. Comparing them with light viewers makes the ads look far stronger than they are."
        : "We compare homes that saw the ad with homes that had the <b>same viewing habits</b> but didn't (matched on hours of TV and hours of NSTV, before the campaign), then run the same test on shows that were never advertised. A perfect method would give 1.0× there."}</div>
      ${easy ? "" : table(D.placebos.filter(r => r.outcome.includes("5+")).map(r => ({ ...r, outcome: r.outcome.replace("PLACEBO ", "Placebo: ") })), [["Show (5+ min)", "outcome"], ["Easy answer", "raw_ratio", v => f2(v) + "×"], ["Honest answer", "ratio", v => f2(v) + "×"]])}</div>
      ${card("Did the ads work?", CH.honest(easy))}</div>`;
  } else if (t === 1) {
    const v = S.funnelView || "Everyone";
    body = `<div class="controls"><div><label class="lab">Funnel for</label><span class="seg" data-funnel>${["Everyone", "Saw the ad"].map(l => `<button class="${l === v ? "on" : ""}">${l}</button>`).join("")}</span></div></div>` + card("Viewer funnel", CH.funnel(v));
  } else if (t === 2) {
    const sp = [...D.spider].sort(by("lift", true)).slice(0, 15);
    body = `<div class="grid g12">${card("Where the fans come from", CH.spider(10))}<div class="card">${table(sp, [["Show", "title"], ["Network", "network", v => esc(v || "app")], ["% of fans", "pct_of_fans", f1], ["% of all homes", "pct_of_all", f1], ["× more likely", "lift", f1]])}</div></div>`;
  } else if (t === 3) {
    body = card("Find the next fans: shows vs demographics", CH.race()) + `<p class="cinsight">Where TV advertising is heading: audiences defined by what people actually watch, not by age or income. This chart tests that idea on the data: a simple model trained on 70% of homes, scored on the 30% it never saw (AUC ${f2(q.rs("Shows watched").auc)} vs ${f2(q.rs("Demographics").auc)}).</p>`;
  } else if (t === 4) {
    body = card("Where the ad worked best", CH.placement()) + `<div class="card" style="margin-top:16px"><div class="ctitle">Demographic groups (same homes)</div>${table(D.demo_tunein, [["Dimension", "dimension"], ["Group", "group"], ["Homes", "hh", n0], ["% really watched", "tune5", f1]])}</div>`;
  } else if (t === 5) body = card("Episodes", CH.episodes());
  else body = card("Who the ads missed", CH.missed());
  return header("Insights", "The honest answers, with the proof behind each one.") + `<div class="tabs" data-tabs>${INSIGHT_TABS.map((l, i) => `<button class="${i === t ? "on" : ""}">${l}</button>`).join("")}</div>` + body;
};
PAGES.explore = () => {
  const s = D.story.map(r => ({ ...r, t: r.t_et.slice(0, 19).replace(" ", "T") }));
  const ads = s.filter(r => r.kind === "ad"), nh = s.filter(r => r.kind === "content" && r.what === "Night Harbor"), other = s.filter(r => r.kind === "content" && r.what !== "Night Harbor");
  const md = t => new Date(t).toLocaleDateString("en-US", { month: "short", day: "numeric" }), hm = t => t.slice(11, 16);
  const story = plot([
    { type: "scatter", mode: "markers", name: "Other TV", x: other.map(r => r.t), y: other.map(() => "Other TV"), marker: { color: "#C5CCDB", size: 7 }, text: other.map(r => r.what), hovertemplate: "%{x|%b %d %H:%M} · %{text}<extra></extra>" },
    { type: "scatter", mode: "markers", name: "Saw a Night Harbor ad", x: ads.map(r => r.t), y: ads.map(() => "Saw a Night Harbor ad"), marker: { color: C.coral, size: 11, symbol: "diamond" }, text: ads.map(r => r.network), hovertemplate: "%{x|%b %d %H:%M} · ad on %{text}<extra></extra>" },
    { type: "scatter", mode: "markers", name: "Watched Night Harbor", x: nh.map(r => r.t), y: nh.map(() => "Watched Night Harbor"), marker: { color: C.z900, size: 12 }, hovertemplate: "%{x|%b %d %H:%M} · Night Harbor<extra></extra>" }],
    { showlegend: true, xaxis: { type: "date" }, yaxis: { type: "category", categoryorder: "array", categoryarray: ["Other TV", "Saw a Night Harbor ad", "Watched Night Harbor"] },
      shapes: [{ type: "line", x0: "2025-06-10T21:00", x1: "2025-06-10T21:00", y0: 0, y1: 1, yref: "paper", line: { dash: "dash", color: C.accent } }],
      annotations: [{ x: "2025-06-10T21:00", y: 1.08, yref: "paper", text: "Premiere", showarrow: false, font: { color: C.accent, size: 11 } }] }, 260);
  return header("Explore", "Patterns a person would miss: audience maps, flows, timing and one home's story.") +
    `<div class="grid g12">${card("Show galaxy", CH.galaxy())}${card("Audience river: how viewers moved", CH.river())}</div>
     <div class="grid g12">${card("When to reach people", CH.heatmap())}${card("Hidden pattern: viewing taste", CH.patterns())}</div>
     <div class="card"><div class="ctitle">One home's story</div><div class="cinsight">An anonymous home saw ${ads.length} Night Harbor ads from ${md(ads[0].t)}, then watched the premiere on ${md(nh[0].t)} at ${hm(nh[0].t)} ET and kept watching. Each dot is a viewing moment; hover for details.</div>${story}${trust("High", 1, "one synthetic household from the demo panel.")}</div>`;
};
PAGES.planner = () => {
  const ac = q.ac(), avg = sum(ac.map(r => r.tune5 * r.hh)) / sum(ac, "hh");
  const planShows = S.uploads.filter(u => u.kind === "Media plan").flatMap(u => u.rows.map(r => r.show)).filter(Boolean);
  const valid = new Set(ac.map(r => r.show));
  if (!S.plan) S.plan = [...new Set(planShows)].filter(s => valid.has(s));
  if (!S.plan.length) S.plan = ac.slice(0, 3).map(r => r.show);
  const reach = S.reach || 5000, sel = ac.filter(r => S.plan.includes(r.show)).map(r => ({ ...r, est: r.tune5 / 100 * reach }));
  const total = sum(sel, "est"), same = avg / 100 * reach * sel.length;
  return header("Planner", "Where should the next ad run? Pick shows and reach; estimates use what each show really delivered.") +
    (planShows.length ? `<div class="note">Using the shows from the file you added on the <b>Add data</b> page.</div>` : "") +
    `<div class="card"><label class="lab">Shows to advertise on (click to add or remove)</label><div style="display:flex;flex-wrap:wrap;gap:6px;margin-bottom:14px" data-plan>
      ${ac.map(r => `<button class="btn ${S.plan.includes(r.show) ? "primary" : ""}" data-show="${esc(r.show)}">${esc(r.show)}</button>`).join("")}</div>
      <label class="lab">Homes reached per show: <b id="reachV">${n0(reach)}</b></label><input id="reach" type="range" min="500" max="20000" step="500" value="${reach}" style="width:min(520px,100%)">
      ${sel.length ? `<div class="big">Estimated <b>${n0(total)}</b> new real viewers, vs ${n0(same)} if the same ads ran on an average show (${f1(total / same)}×).</div>` +
      plot([{ type: "bar", x: sel.map(r => r.show), y: sel.map(r => r.est), marker: { color: C.accent }, text: sel.map(r => n0(r.est)), textposition: "outside", cliponaxis: false }],
        { yaxis: { title: { text: "Estimated real viewers (5+ min)" } }, shapes: [{ type: "line", x0: 0, x1: 1, xref: "paper", y0: avg / 100 * reach, y1: avg / 100 * reach, line: { dash: "dot", color: C.z300 } }],
          annotations: [{ x: 1, xref: "paper", y: avg / 100 * reach, text: "average show", showarrow: false, yshift: 10, xanchor: "right", font: { color: C.z500, size: 11 } }] }, 380) +
      trust("Medium", sum(sel, "hh"), "an estimate from past results for Night Harbor. Part of each show's result comes from who watches it, and small groups (under 300 homes) are less reliable.") : "<p class='cinsight'>Pick at least one show.</p>"}</div>`;
};
PAGES.ask = () => {
  const ac = q.ac(), sp = [...D.spider].sort(by("lift", true)), others = sp.filter(r => !r.title.includes("(lead-in")).slice(0, 2).map(r => r.title);
  const ep = [...D.episodes].sort(by("ep")), hm = [...D.heatmap].sort(by("total_h", true))[0];
  const days = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
  const QS = {
    "How many people really watched Night Harbor?": [() => CH.funnel(), `<b>${n0(K.ep1_real)} homes</b> watched 5+ minutes of episode 1. Another ${n0(K.ep1_any - K.ep1_real)} only flipped past.`],
    "Did the ads actually work?": [() => CH.honest(false), `<b>Yes, but modestly: about ${f1(K.matched_ratio_real)}×</b>, once you compare homes with the same viewing habits. The easy comparison says ${f0(K.raw_ratio_real)}×.`],
    "Which shows should we advertise on next?": [CH.placement, `<b>${ac[0].show}, ${ac[1].show} and ${ac[2].show}</b> turned the most ad viewers into real viewers. ${ac.at(-1).show} turned the fewest.`],
    "Where did the audience come from?": [() => CH.spider(), `<b>Quiz Night Live</b>, the show right before it on NSTV, is the strongest link (${f0(sp[0].lift)}× more likely), followed by crime shows like ${others[0]} and ${others[1]}.`],
    "Do demographics or shows predict viewers better?": [CH.race, `<b>Shows watched</b>: they find about ${f0(q.rs("Shows watched").top10_capture)}% of future fans in the top 10% of homes. Demographics find about ${f0(q.rs("Demographics").top10_capture)}%.`],
    "Is the show holding its audience?": [CH.episodes, `Real viewers went from <b>${n0(ep[0].real_homes)}</b> in episode 1 to <b>${n0(ep.at(-1).real_homes)}</b> in episode 3, while the flippers dropped away.`],
    "Who did the ads miss?": [CH.missed, "<b>App-only homes.</b> They rarely saw an ad but still make up a real share of the audience."],
    "When should we reach people?": [CH.heatmap, `<b>Prime time.</b> The single busiest hour is ${days[hm.dow]} at ${hm.hour_et}:00 ET.`],
  };
  const sel = S.q && QS[S.q] ? S.q : Object.keys(QS)[0], [b, ans] = QS[sel];
  return header("Ask Viewproof", "Pick a question: each answer comes with the chart and the confidence behind it.") +
    `<div class="card"><div class="ctitle">Ask Claude</div><div class="cinsight">In the full app you can type any question. Claude answers from a short summary of the campaign numbers (never raw household data), in plain language, and ends every answer with a confidence line. Every question is logged.</div>
     <div class="qa"><input disabled placeholder="Typing questions needs the full app with an API key: see the GitHub repo"><button class="btn" disabled>Ask Claude</button></div></div>
     <div class="sec"><h2>Ready-made questions</h2><p>Answers come from tested queries, no AI involved.</p></div>
     <select id="qsel" style="min-width:min(520px,100%)">${Object.keys(QS).map(k => `<option ${k === sel ? "selected" : ""}>${esc(k)}</option>`).join("")}</select>
     <div class="big">${ans}</div>${card(sel, b())}`;
};
PAGES["data-health"] = () => {
  const fl = D.household_flags, tx = D.traps_extra, apps = D.basics_apps, unk = 100 * sum(apps.filter(r => r.app === "Unknown"), "hours") / sum(apps, "hours");
  const traps = [["hi", "High impact", "Flippers counted as viewers", `${f0(K.ep1_under_1min_pct)}% of Night Harbor "viewers" watched under 1 minute. Half of all records are ${f0(tx.median_record_s)} seconds or less.`],
    ["hi", "High impact", "Heavy viewers see more ads", `Homes that saw the ad already watched ${f0(K.ex_pre_hours_ratio)}× more TV (and ${f0(K.ex_pre_nstv_ratio)}× more NSTV) before any ad aired, so ads look stronger than they are.`],
    ["fx", "Fixed", "Missing episode labels", "Episodes 2 and 3 of Night Harbor had no episode number. Matched by title and air date."],
    ["fx", "Fixed", "\"Unknown\" app", `${f0(unk)}% of app viewing has no app name. Kept as unknown, with a guessed likely app and confidence (see below).`],
    ["", "Caution", "Too little viewing", "The typical home shows minutes of TV a day; real homes watch hours. Treat totals as a sample."],
    ["", "Caution", "Homes with no viewing", `${n0(K.homes_no_viewing)} homes have no viewing at all, but look like everyone else.`],
    ["", "Flagged", "Odd household sizes", `${n0(fl.size_10_plus)} homes list 10 or more people. Flagged, not changed.`],
    ["fx", "Fixed", "Times stored in UTC", "Every timestamp is in UTC, so prime time looks like 1am. Converted to Eastern time before any chart."]];
  const ruleN = S.rule === "Any viewing" ? K.ep1_any : K.ep1_real;
  const dims = [...new Set(D.basics_demo.map(r => r.dimension))];
  const demo = dims.map((dim, i) => { const d = D.basics_demo.filter(r => r.dimension === dim);
    return `<div class="card"><div class="ctitle">${dim}</div>${plot([{ type: "bar", x: d.map(r => r.group), y: d.map(r => r.homes), marker: { color: i % 2 ? C.accent : C.z900 }, text: d.map(r => n0(r.homes)), textposition: "outside", cliponaxis: false }],
      { xaxis: { type: "category" }, yaxis: { showticklabels: false, showgrid: false } }, 230)}</div>`; });
  const hrs = D.basics_hours, lin = sum(hrs, "linear_hours"), str = sum(hrs, "streaming_hours");
  const ap = [...apps].sort(by("hours")).map(r => ({ ...r, app: r.app === "Unknown" ? "No app name (Unknown)" : r.app }));
  const order = ["High", "Medium", "Low", "No guess"], ug = Object.fromEntries(D.unknown_guess.map(r => [r.conf, r])), tot = sum(D.unknown_guess, "hrs");
  const ut = Object.fromEntries(D.unknown_guess_test.map(r => [r.conf, r])), ucol = { High: C.accent, Medium: C.mid, Low: C.z200, "No guess": C.z100 };
  const topApps = D.unknown_guess_apps.filter(r => r.conf === "High").sort(by("hrs", true)).slice(0, 8).sort(by("hrs"));
  return header("Data health", "8 traps found. Check them before you trust a number.") +
    kpis([["Homes in the panel", n0(K.homes_total), "April–June 2025"], ["Homes with viewing", n0(K.homes_viewing), n0(K.homes_no_viewing) + " with none", "bad"],
      ["Flippers", f0(K.ep1_under_1min_pct) + "%", "of Night Harbor viewers, under 1 min", "bad"], ["Odd households", n0(fl.size_10_plus), "10+ people listed", "bad"], ["Traps found", "8", "4 fixed, 4 flagged", "good"]]) +
    section("01", "Traps in this data", "What a normal dashboard would repeat without warning you.") +
    `<div class="grid g4">${traps.map(([c, tag, t, w]) => `<div class="card trap"><div class="tag ${c}">${tag}</div><h3>${t}</h3><p>${w}</p></div>`).join("")}</div>` +
    section("02", "What counts as a viewer?", `One rule changes the answer by ${f0(K.ep1_any / K.ep1_real)}×. Viewproof always shows which rule it used.`) +
    `<div class="card"><div class="grid g12" style="margin:0;align-items:center"><div><span class="seg" data-rule>${["Any viewing", "5+ minutes"].map(r => `<button class="${S.rule === r ? "on" : ""}">${r}</button>`).join("")}</span>
      <div style="font-size:46px;font-weight:700;letter-spacing:-1.5px;margin-top:14px">${n0(ruleN)}</div><div class="cinsight">homes watched Night Harbor ep 1 · rule: ${S.rule}</div></div>
      ${plot([{ type: "bar", orientation: "h", x: [K.ep1_any, K.ep1_real], y: ["Any viewing", "5+ minutes"], marker: { color: S.rule === "Any viewing" ? [C.accent, C.soft] : [C.soft, C.accent] }, text: [n0(K.ep1_any), n0(K.ep1_real)], textposition: "outside", cliponaxis: false }],
        { xaxis: { visible: false, range: [0, 1.18 * K.ep1_any] }, yaxis: { autorange: "reversed" } }, 180)}</div>${trust("High", K.homes_viewing, "the panel is a sample of homes; viewing outside panel TVs isn't counted.")}</div>` +
    section("03", "Who the homes are", "Demographics stay in the analysis: we use them to compare groups.") + `<div class="grid g2">${demo.join("")}</div>` +
    trust("Medium", K.homes_total, `some household sizes look unrealistic (${n0(fl.size_10_plus)} homes with 10+ people).`) +
    section("04", "How they watch", `${f0(100 * lin / (lin + str))}% of viewing is regular TV, ${f0(100 * str / (lin + str))}% is apps. Prime time is the peak.`) +
    `<div class="card">${plot([{ type: "bar", x: hrs.map(r => r.hour_et), y: hrs.map(r => r.linear_hours), name: "Regular TV", marker: { color: C.z900 } }, { type: "bar", x: hrs.map(r => r.hour_et), y: hrs.map(r => r.streaming_hours), name: "Apps", marker: { color: C.coral } }],
      { barmode: "stack", showlegend: true, xaxis: { dtick: 2, title: { text: "Hour of day (Eastern time)" } } }, 320)}</div>
     <div class="grid g2" style="margin-top:16px"><div class="card"><div class="ctitle">Minutes of TV per day, per home</div>${plot([{ type: "bar", x: D.basics_minutes.map(r => r.minutes_per_day), y: D.basics_minutes.map(r => r.homes), marker: { color: C.accent }, text: D.basics_minutes.map(r => n0(r.homes)), textposition: "outside", cliponaxis: false }],
       { xaxis: { type: "category", title: { text: "Minutes of TV per day" } }, yaxis: { showticklabels: false, showgrid: false } }, 280)}</div>
      <div class="card"><div class="ctitle">Top streaming apps</div><div class="cinsight">Grey = records with no app name. See the guess below.</div>${plot([{ type: "bar", orientation: "h", x: ap.map(r => r.hours), y: ap.map(r => r.app), marker: { color: ap.map(r => r.app.startsWith("No app") ? C.z300 : C.accent) } }], { xaxis: { title: { text: "Hours" } } }, 280)}</div></div>` +
    trust("Medium", K.homes_viewing, `times converted from UTC to Eastern; ${f0(fl.stream_only_pct)}% of homes are almost app-only, ${f0(fl.linear_only_pct)}% almost regular-TV-only.`) +
    section("05", "Guessing the \"Unknown\" app", "For each unknown record we guess the home's most-used app that carries that show. The original stays \"Unknown\"; the guess is shown next to it with a confidence label.") +
    `<div class="grid g12"><div class="card"><div class="ctitle">How much of the unknown viewing we can guess</div><div class="cinsight"><b>${f0(100 * ((ug.High || {}).hrs || 0) / tot)}%</b> of unknown app hours can be guessed with high confidence (right ${f0(ut.High.pct_correct)}% of the time in our test); medium-confidence guesses are right ${f0(ut.Medium.pct_correct)}% of the time. Low-confidence guesses are close to a coin flip, so treat them as unknown.</div>
      ${plot(order.map(c => ({ type: "bar", orientation: "h", y: ["Unknown app hours"], x: [100 * ((ug[c] || {}).hrs || 0) / tot], name: c + (ut[c] ? ` · right ${f0(ut[c].pct_correct)}% in test` : ""), marker: { color: ucol[c] }, text: [f0(100 * ((ug[c] || {}).hrs || 0) / tot) + "%"], textposition: "inside" })),
        { barmode: "stack", showlegend: true, legend: { orientation: "h", y: -0.5 }, xaxis: { visible: false }, yaxis: { visible: false } }, 150)}
      ${table(["High", "Medium", "Low"].map((c, i) => ({ c, w: ["Home uses one app 90%+ of the time", "60–90% one app", "Home spreads across many apps"][i], p: ut[c].pct_correct, n: ut[c].records })), [["Confidence", "c"], ["When", "w"], ["Guess right in test", "p", v => f1(v) + "%"], ["Records tested", "n", n0]])}</div>
      <div class="card"><div class="ctitle">Most likely apps (high confidence)</div><div class="cinsight">Where the confident guesses point.</div>${plot([{ type: "bar", orientation: "h", x: topApps.map(r => r.hrs), y: topApps.map(r => r.app), marker: { color: C.accent } }], { xaxis: { title: { text: "Hours" } } }, 300)}</div></div>` +
    trust("Medium", sum(D.unknown_guess, "homes"), "a guess, not a fact: tested by hiding the app on records where we know it. Main findings don't use app names, so they don't change.");
};

// ------------------------------------------------------------------ Add data: clean, link and use a messy file (rules only, no AI)
const KNOWN = { household_id: ["household id", "household", "hh id", "hh", "home id", "household_id", "customer household", "hh no", "household no"],
  show: ["show", "program", "programme", "programme name", "title", "series", "show name", "placement"], network: ["network", "net", "channel", "chnl", "station", "broadcaster"],
  date: ["date", "air date", "flight date", "day", "signed up", "joined", "start date", "timestamp"], cost: ["cost", "spend", "budget", "price", "monthly spend", "spendmo"],
  impressions: ["impressions", "imps", "est imps", "reach", "audience", "imps 000"] };
const NETS = ["NSTV", "MERIDIAN", "ATLAS", "CRESCENT", "SUMMIT", "ARENA", "NEWS24", "KIDZONE"];
const PLACEHOLDER = /^(tbd|tba|n\/?a|na|none|null|-|—|\?|unknown)$/i;
const norm = s => String(s ?? "").toLowerCase().replace(/'/g, "").replace(/[^a-z0-9 ]/g, "").replace(/\s+/g, " ").trim();
const TITLE_KEYS = Object.fromEntries(D.titles.map(t => [norm(t.title), t.title]));
function ratio(a, b) {   // similarity 0..1 (Levenshtein), like difflib's cutoff in the Python app
  const m = a.length, n = b.length; if (!m || !n) return 0;
  let prev = [...Array(n + 1).keys()];
  for (let i = 1; i <= m; i++) { const cur = [i]; for (let j = 1; j <= n; j++) cur[j] = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1)); prev = cur; }
  return 1 - prev[n] / Math.max(m, n);
}
function matchShow(v) {
  const k = norm(v); if (!k) return [null, "none"];
  if (TITLE_KEYS[k]) return [TITLE_KEYS[k], "exact"];
  let best = null, bs = 0;
  for (const key in TITLE_KEYS) { if (Math.abs(key.length - k.length) > 6) continue; const r = ratio(k, key); if (r > bs) { bs = r; best = key; } }
  return bs >= 0.85 ? [TITLE_KEYS[best], "close"] : [null, "none"];
}
function parseCSV(text) {
  const rows = []; let row = [], cell = "", inQ = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (inQ) { if (ch === '"') { if (text[i + 1] === '"') { cell += '"'; i++; } else inQ = false; } else cell += ch; }
    else if (ch === '"') inQ = true; else if (ch === ",") { row.push(cell); cell = ""; }
    else if (ch === "\n" || ch === "\r") { if (ch === "\r" && text[i + 1] === "\n") i++; row.push(cell); rows.push(row); row = []; cell = ""; }
    else cell += ch;
  }
  if (cell || row.length) { row.push(cell); rows.push(row); }
  return rows;
}
function findHeader(raw) {
  const width = Math.max(...raw.slice(0, 200).map(r => r.length));
  for (let i = 0; i < Math.min(raw.length, 30); i++) {
    const cells = raw[i].map(c => c.trim()).filter(Boolean), texty = cells.filter(c => !/^[\d.,$%/\-: ]+$/.test(c));
    if (cells.length >= Math.max(2, 0.6 * width) && texty.length >= 0.6 * cells.length) return i;
  }
  return 0;
}
const money = v => { let s = String(v).toLowerCase().replace(/usd|\$|,|\s/g, ""); const k = s.endsWith("k"); s = s.replace(/k$/, ""); const x = parseFloat(s); return isNaN(x) ? null : k ? x * 1000 : x; };
function fixHH(v) { const d = String(v).replace(/\D/g, ""); return d && d.length <= 7 ? "hh_" + d.padStart(7, "0") : null; }
const DATE_RE = /(\d{4}[-/]\d{1,2}[-/]\d{1,2})|(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})|((?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+\d{1,2}(?:st|nd|rd|th)?,?\s+\d{4})|(\d{1,2}(?:st|nd|rd|th)?\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+\d{4})/i;
function toDate(s) {
  if (!s) return null; s = s.replace(/(\d)(st|nd|rd|th)/i, "$1").replace(",", "");
  let m = s.match(/^(\d{4})[-/](\d{1,2})[-/](\d{1,2})$/); if (m) return `${m[1]}-${m[2].padStart(2, "0")}-${m[3].padStart(2, "0")}`;
  m = s.match(/^(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})$/); if (m) return `${m[3].length === 2 ? "20" + m[3] : m[3]}-${m[1].padStart(2, "0")}-${m[2].padStart(2, "0")}`;
  const d = new Date(s + " 12:00"); return isNaN(d) ? null : d.toISOString().slice(0, 10);
}
function cleanTable(text) {
  const raw = parseCSV(text), h = findHeader(raw), fixes = [];
  const skipped = raw.slice(0, h).filter(r => r.some(c => c.trim())).length;
  if (skipped) fixes.push(["Title and note lines above the table skipped", skipped]);
  const cols = raw[h].map((c, i) => c.trim().replace(/\s+/g, " ") || `column_${i + 1}`);
  if (raw[h].some(c => c !== c.trim())) fixes.push(["Spaces around column names removed", raw[h].filter(c => c !== c.trim()).length]);
  let rows = raw.slice(h + 1).map(r => cols.map((_, i) => (r[i] ?? "")));
  const blank = rows.filter(r => r.every(c => !c.trim())).length; rows = rows.filter(r => r.some(c => c.trim()));
  if (blank) fixes.push(["Blank rows removed", blank]);
  const tot = rows.filter(r => /^(total|grand total|sum)\b/i.test(r[0].trim())).length; rows = rows.filter(r => !/^(total|grand total|sum)\b/i.test(r[0].trim()));
  if (tot) fixes.push(["Total rows removed (they would double-count)", tot]);
  let sp = 0; rows = rows.map(r => r.map(c => { if (c !== c.trim()) sp++; return c.trim(); })); if (sp) fixes.push(["Extra spaces trimmed in values", sp]);
  let ph = 0; rows = rows.map(r => r.map(c => { if (PLACEHOLDER.test(c)) { ph++; return ""; } return c; })); if (ph) fixes.push(["Placeholders like TBD / n/a turned into blanks", ph]);
  const seen = new Set(), before = rows.length; rows = rows.filter(r => { const k = r.join("|").toLowerCase(); if (seen.has(k)) return false; seen.add(k); return true; });
  if (before - rows.length) fixes.push(["Duplicate rows removed", before - rows.length]);
  // which column means what: by name first, then by looking at the values
  const fields = {};
  cols.forEach((c, i) => { const k = norm(c).replace(/\s?\$|\s?000/g, "").trim(); for (const f in KNOWN) if (!(f in fields) && KNOWN[f].includes(k)) fields[f] = i; });
  cols.forEach((c, i) => {
    if (Object.values(fields).includes(i)) return;
    const v = rows.map(r => r[i]).filter(Boolean);
    if (!("household_id" in fields) && v.length && v.filter(x => /^(hh|household)?[\s#_-]*\d{3,7}$/i.test(x)).length / v.length > 0.6) fields.household_id = i;
  });
  const out = rows.map(r => { const o = {}; cols.forEach((c, i) => o[c] = r[i]); return o; });
  const links = [];
  if ("household_id" in fields) {
    const c = cols[fields.household_id]; let changed = 0, found = 0, bad = 0;
    out.forEach(o => { const v = o[c], f = fixHH(v); if (f && f !== v) changed++; o.household_id = f; if (!f) bad++; else if (D.households[String(+f.slice(3))] !== undefined) found++; });
    if (changed) fixes.push(["Household ids written different ways made the same (hh_0047316)", changed]);
    links.push(["Household id", c, found, out.length, found / out.length >= 0.8 ? "Confirmed" : found / out.length >= 0.4 ? "Probable" : "Check"]);
  }
  if ("show" in fields) {
    const c = cols[fields.show]; let fixed = 0, found = 0;
    out.forEach(o => { const [t, how] = matchShow(o[c]); o.show = t; if (t) found++; if (t && t !== o[c]) fixed++; });
    if (fixed) fixes.push(["Show names matched to known titles (typos, capitals)", fixed]);
    links.push(["Show", c, found, out.length, found / out.length >= 0.8 ? "Confirmed" : found / out.length >= 0.4 ? "Probable" : "Check"]);
  }
  if ("network" in fields) { const c = cols[fields.network]; let up = 0; out.forEach(o => { const u = o[c].toUpperCase(); if (u !== o[c]) up++; o.network = u; }); if (up) fixes.push(["Network names in one style (NSTV)", up]); }
  if ("date" in fields) { const c = cols[fields.date]; let n = 0; out.forEach(o => { const d = toDate(o[c]); if (d && d !== o[c]) n++; o.date = d; }); if (n) fixes.push(["Dates in different formats made the same (YYYY-MM-DD)", n]); }
  for (const f of ["cost", "impressions"]) if (f in fields) { const c = cols[fields[f]]; let n = 0; out.forEach(o => { const m = money(o[c]); if (m !== null && String(m) !== o[c]) n++; o[f] = m; }); if (n) fixes.push([f === "cost" ? "Money like $22.5k, \"15,500 USD\" turned into numbers" : "Impressions turned into numbers", n]); }
  // the cleaned table shows the fixed value in every column we understood
  const fieldOf = Object.fromEntries(Object.entries(fields).map(([f, i]) => [cols[i], f]));
  const view = out.map(o => Object.fromEntries(cols.map(c => [c, fieldOf[c] ? o[fieldOf[c]] : o[c]])));
  return { cols, rows: out, view, fieldOf, fixes, links, fields };
}
function parseSchedule(text) {
  const rows = [], unread = [];
  text.split(/\r?\n/).forEach((raw, i) => {
    const line = raw.trim(); if (!line) return;
    const m = line.match(DATE_RE); if (!m) { unread.push({ line: i + 1, text: line, why: "no date found" }); return; }
    let rest = (line.slice(0, m.index) + " " + line.slice(m.index + m[0].length)).trim();
    const dur = rest.match(/(?::(\d{2})|\b(\d{2})\s*(?:s|sec|secs)?)\s*$/i); const secs = dur ? +(dur[1] || dur[2]) : null; if (dur) rest = rest.slice(0, dur.index);
    const tm = rest.match(/\b(\d{1,2})(?:[:.](\d{2}))?\s*(am|pm)?\b/i); let time = null;
    if (tm) { let h = +tm[1]; const mi = +(tm[2] || 0), ap = (tm[3] || "").toLowerCase(); if (ap === "pm" && h < 12) h += 12; if (ap === "am" && h === 12) h = 0; time = `${String(h).padStart(2, "0")}:${String(mi).padStart(2, "0")}`; rest = rest.slice(0, tm.index) + " " + rest.slice(tm.index + tm[0].length); }
    let net = null, last = null; for (const n of NETS) for (const mm of rest.matchAll(new RegExp(`\\(?\\b${n}\\b\\)?`, "gi"))) if (!last || mm.index > last.index) last = mm;
    if (last) { net = last[0].replace(/[()]/g, "").toUpperCase(); rest = rest.slice(0, last.index) + " " + rest.slice(last.index + last[0].length); }
    const written = rest.replace(/[|,\-()]/g, " ").replace(/\s+/g, " ").trim().replace(/^[ .:]+|[ .:]+$/g, "");
    const [show, how] = matchShow(written);
    rows.push({ line: i + 1, date: toDate(m[0]), time_et: time, written, show, how, network: net, seconds: secs });
  });
  const seen = new Set(); let dup = 0; const out = rows.filter(r => { const k = [r.date, r.time_et, r.show || r.written].join("|"); if (seen.has(k)) { dup++; return false; } seen.add(k); return true; });
  return { rows: out, unread, dup };
}
function effectBlock(item) {
  if (item.kind === "Media plan" || item.kind === "Ad schedule") {
    const ac = Object.fromEntries(D.ad_context.map(r => [r.show, r]));
    const g = {}; item.rows.forEach(r => { if (!r.show || !ac[r.show]) return; g[r.show] = g[r.show] || { show: r.show, tune5: ac[r.show].tune5, cost: 0, imps: 0 }; g[r.show].cost += r.cost || 0; g[r.show].imps += r.impressions || 0; });
    Object.values(g).forEach(r => { if (!r.cost) r.cost = null; if (!r.imps) r.imps = null; });
    const rows = Object.values(g).sort(by("tune5"));
    if (!rows.length) return `<p class="cinsight">None of the shows in this file have past results yet.</p>`;
    rows.forEach(r => { r.est = r.imps ? r.imps * 1000 * r.tune5 / 100 : null; r.cpv = r.est && r.cost ? r.cost / r.est : null; });
    const best = rows.at(-1), worst = rows[0];
    return `<div class="cinsight">Your plan vs what worked: <b>${esc(best.show)}</b> turned ${f1(best.tune5)}% of ad viewers into real viewers; <b>${esc(worst.show)}</b> only ${f1(worst.tune5)}%.</div>` +
      plot([{ type: "bar", orientation: "h", x: rows.map(r => r.tune5), y: rows.map(r => r.show), marker: { color: rows.map((_, i) => i === 0 ? C.coral : C.accent) }, text: rows.map(r => f1(r.tune5) + "%"), textposition: "outside", cliponaxis: false }],
        { xaxis: { title: { text: "% of ad viewers who really watched" }, showgrid: false } }, 60 + 34 * rows.length) +
      (rows.some(r => r.cost && r.imps) ? table([...rows].reverse(), [["Show", "show"], ["% real viewers", "tune5", f1], ["Impressions (000)", "imps", v => v == null ? "–" : n0(v)], ["Est. real viewers", "est", v => v == null ? "–" : n0(v)], ["Cost ($)", "cost", v => v == null ? "– (TBD)" : n0(v)], ["Cost per real viewer ($)", "cpv", v => v == null ? "–" : f2(v)]]) : "");
  }
  const ids = item.rows.map(r => r.household_id).filter(Boolean), st = ids.map(h => D.households[String(+h.slice(3))]);
  const found = st.filter(s => s !== undefined), vals = Object.values(D.households);
  const panelSaw = 100 * vals.filter(s => s & 1).length / vals.length, panelReal = 100 * vals.filter(s => s & 2).length / vals.length;
  return kpis([["Matched to panel homes", f0(100 * found.length / Math.max(item.rows.length, 1)) + "%", `${found.length} of ${item.rows.length}`, "good"],
    ["Saw a Night Harbor ad", f0(100 * found.filter(s => s & 1).length / Math.max(found.length, 1)) + "%", `panel ${f0(panelSaw)}%`],
    ["Really watched", f0(100 * found.filter(s => s & 2).length / Math.max(found.length, 1)) + "%", `panel ${f1(panelReal)}%`, "good"]]) +
    `<div class="cinsight">Your customers are <b>${f1((found.filter(s => s & 2).length / Math.max(found.length, 1) * 100) / panelReal)}×</b> as likely as an average home to have really watched Night Harbor.</div>`;
}
function uploadsBlock() {
  if (!S.uploads.length) return `<p class="cinsight">No uploaded data yet. Add a media plan or a customer list on <a href="#/add-data">Add data</a> and it will show up here.</p>`;
  return `<div class="sec"><h2>Your data</h2><p>Files you added on this visit (kept in your browser only).</p></div><div class="grid g2">` +
    S.uploads.slice(-2).map(u => `<div class="card"><div class="ctitle">${esc(u.name)}</div><div class="cinsight">${u.kind} · ${u.rows.length} rows</div>${effectBlock(u)}</div>`).join("") + "</div>";
}
const SAMPLES = { "Media plan": "samples/media_plan_messy.csv", "Customer list": "samples/test_customers_unstructured.csv", "Ad schedule": "samples/ad_schedule_messy.txt", "Promo plan draft": "samples/test_media_plan_unstructured.csv" };
PAGES["add-data"] = () => {
  const f = S.file;
  let body = "";
  if (f) {
    if (/\.(txt|log)$/i.test(f.name)) {
      const p = parseSchedule(f.text), ok = p.rows.filter(r => r.show).length;
      S.pending = { name: f.name, kind: "Ad schedule", rows: p.rows };
      body = section("02", "What Viewproof found", `${p.rows.length + p.dup} ad spots read from free text, ${p.unread.length} line(s) couldn't be read.`) +
        kpis([["Ad spots", p.rows.length, "after removing duplicates", ""], ["Shows matched", `${ok} of ${p.rows.length}`, "to known titles", ok === p.rows.length ? "good" : "bad"], ["Duplicates removed", p.dup, ""], ["Lines not read", p.unread.length, p.unread.length ? "shown below" : "", p.unread.length ? "bad" : ""]]) +
        `<div class="card">${table(p.rows, [["Line", "line"], ["Date", "date"], ["Time (ET)", "time_et"], ["As written", "written"], ["Matched show", "show", (v, r) => v ? `${esc(v)} <span class="badge ${r.how === "exact" ? "ok" : "mid"}">${r.how === "exact" ? "Confirmed" : "Probable"}</span>` : `<span class="badge no">No match</span>`], ["Network", "network"], ["Seconds", "seconds"]])}
         ${p.unread.length ? `<div class="cinsight" style="margin-top:10px">Not read: ${p.unread.map(u => `line ${u.line} “${esc(u.text)}” (${u.why})`).join("; ")}</div>` : ""}</div>`;
    } else {
      const t = cleanTable(f.text), kind = "household_id" in t.fields ? "Households" : "show" in t.fields ? "Media plan" : "Table";
      S.pending = { name: f.name, kind, rows: t.rows };
      body = section("02", "What Viewproof found", `${t.rows.length} rows and ${t.cols.length} columns after cleaning. Recognised as: <b>${kind}</b>.`) +
        `<div class="grid g2"><div class="card"><div class="ctitle">Fixed automatically</div>${t.fixes.length ? `<ul class="fixes">${t.fixes.map(([w, n]) => `<li>${w}: <b>${n}</b></li>`).join("")}</ul>` : "<p class='cinsight'>Nothing needed fixing.</p>"}</div>
         <div class="card"><div class="ctitle">How it links to the panel</div>${t.links.length ? table(t.links.map(([what, col, found, n, b]) => ({ what, col, m: `${found} of ${n}`, b })), [["Links by", "what"], ["Your column", "col"], ["Matched", "m"], ["Status", "b", v => `<span class="badge ${v === "Confirmed" ? "ok" : v === "Probable" ? "mid" : "no"}">${v}</span>`]]) : "<p class='cinsight'>No household id or show column found, so this file can't be linked.</p>"}</div></div>` +
        `<div class="card"><div class="ctitle">Cleaned table</div><div class="cinsight">Columns Viewproof understood are shown cleaned and renamed; the rest are kept as they were.</div>${table(t.view.slice(0, 25), t.cols.map(c => [t.fieldOf[c] ? `${esc(c)} → <b>${t.fieldOf[c]}</b>` : esc(c), c,
          v => t.fieldOf[c] && (t.fieldOf[c] === "show" || t.fieldOf[c] === "household_id") && !v ? `<span class="badge no">no match</span>` : esc(v ?? "")]))}</div>`;
    }
    body += section("03", "Add it to the analysis", "Nothing changes until you approve.") +
      `<div class="card"><button class="btn primary" id="approve">Approve and add “${esc(f.name)}”</button>
       ${S.added ? `<div style="margin-top:14px">${effectBlock(S.uploads.at(-1))}<a class="link" href="#/">See it on the Dashboard</a>${S.uploads.at(-1).kind !== "Households" ? `<a class="link" href="#/planner">Open the Planner with these shows</a>` : ""}</div>` : ""}</div>`;
  }
  return header("Add data", "Drop in a messy file. Viewproof cleans it, links it to the panel, and adds it only after you approve.", false) +
    section("01", "Choose a file", "CSV or a free-text ad schedule (.txt), up to a few MB in this web demo. Your file never leaves your browser.") +
    `<div class="grid g12"><label class="drop" id="drop"><input type="file" id="file" accept=".csv,.txt,.tsv,.log" hidden><b>Drop a file here</b> or click to choose one</label>
     <div class="card"><div class="ctitle">Or use a demo file</div><div class="cinsight">Deliberately messy: title lines, typos, mixed date and money formats, TOTAL rows, duplicates, ids written five ways.</div>
     <div style="display:flex;gap:8px;flex-wrap:wrap">${Object.keys(SAMPLES).map(k => `<button class="btn" data-sample="${k}">${k}</button>`).join("")}</div></div></div>` +
    (f ? `<details class="card" style="margin-top:16px"><summary><b>${esc(f.name)}</b>: what arrived</summary><pre class="raw">${esc(f.text.slice(0, 4000))}</pre></details>` + body : "");
};

// ------------------------------------------------------------------ router + events
const NAV = [["", [["", "Dashboard", "◧"]]], ["Analyse", [["audience-web", "Audience web", "✲"], ["insights", "Insights", "↗"], ["explore", "Explore", "◎"], ["planner", "Planner", "☰"], ["ask", "Ask", "❝"]]],
  ["Data", [["data-health", "Data health", "✚"], ["add-data", "Add data", "⇪"]]]];
function render() {
  const route = location.hash.replace(/^#\/?/, "");
  const page = PAGES[route] ? route : "";
  $("#nav").innerHTML = NAV.map(([g, items]) => (g ? `<div class="grp">${g}</div>` : "") + items.map(([r, l, i]) => `<a href="#/${r}" class="${r === page ? "on" : ""}"><span class="i">${i}</span>${l}</a>`).join("")).join("");
  $("#homes").textContent = n0(K.homes_total);
  $("#srcs").innerHTML = S.uploads.map(u => `<div class="src"><i></i><span><b>${esc(u.name.slice(0, 24))}</b> · ${u.rows.length} rows</span></div>`).join("");
  PENDING.length = 0;
  $("#main").innerHTML = PAGES[page]();
  PENDING.forEach(f => f());
}
function load(name, text) { S.file = { name, text }; S.added = false; render(); }
document.addEventListener("click", e => {
  const b = e.target.closest("button"); if (!b) return;
  const seg = b.closest("[data-rule]"); if (seg) { S.rule = b.textContent; return render(); }
  if (b.closest("[data-easy]")) { S.easy = b.textContent === "Easy answer"; return render(); }
  if (b.closest("[data-funnel]")) { S.funnelView = b.textContent; return render(); }
  if (b.closest("[data-tabs]")) { S.tab = [...b.parentNode.children].indexOf(b); return render(); }
  if (b.dataset.show) { const s = b.dataset.show; S.plan = S.plan.includes(s) ? S.plan.filter(x => x !== s) : [...S.plan, s]; return render(); }
  if (b.dataset.sample) { const name = SAMPLES[b.dataset.sample]; return fetch(name).then(r => r.text()).then(t => load(name.split("/").pop(), t)); }
  if (b.id === "approve" && S.pending) { S.uploads = S.uploads.filter(u => u.name !== S.pending.name).concat([S.pending]); S.added = true; if (S.pending.kind !== "Households") S.plan = null; return render(); }
});
document.addEventListener("change", e => {
  if (e.target.id === "webShow") { S.webShow = e.target.value; render(); }
  if (e.target.id === "qsel") { S.q = e.target.value; render(); }
  if (e.target.id === "file" && e.target.files[0]) readFile(e.target.files[0]);
  if (e.target.id === "webN") { S.webN = +e.target.value; render(); }
  if (e.target.id === "reach") { S.reach = +e.target.value; render(); }
});
document.addEventListener("input", e => {
  if (e.target.id === "webN") $("#webNv").textContent = e.target.value;
  if (e.target.id === "reach") $("#reachV").textContent = n0(+e.target.value);
});
function readFile(file) {
  if (file.size > 5e6) return alert("This web demo reads files up to 5 MB. The full app (see GitHub) handles large files, Parquet and Excel.");
  file.text().then(t => load(file.name, t));
}
document.addEventListener("dragover", e => { const d = e.target.closest && e.target.closest("#drop"); if (d) { e.preventDefault(); d.classList.add("over"); } });
document.addEventListener("dragleave", e => { const d = e.target.closest && e.target.closest("#drop"); if (d) d.classList.remove("over"); });
document.addEventListener("drop", e => { const d = e.target.closest && e.target.closest("#drop"); if (d) { e.preventDefault(); if (e.dataTransfer.files[0]) readFile(e.dataTransfer.files[0]); } });
window.addEventListener("hashchange", () => { render(); window.scrollTo(0, 0); });
render();
