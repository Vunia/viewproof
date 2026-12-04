/* Viewproof web demo. One story in four steps: the traps -> the honest answer -> where the next fans are -> try your own file.
   Runs entirely in the browser on precomputed synthetic data (data.js). Design rules: blue = the answer, grey = context,
   red = a warning; every chart title is its takeaway; the proof sits one click away under "How we know this". */
"use strict";
const D = window.VP;
const C = { z50: "#FAFAFA", z100: "#F4F4F5", z200: "#E4E4E7", z300: "#D4D4D8", z400: "#A1A1AA", z500: "#71717A", z700: "#3F3F46", z900: "#18181B",
  blue: "#4F46E5", soft: "#C7D2FE", mid: "#A5B4FC", red: "#E5484D", green: "#10B981", amber: "#F59E0B" };
const K = D.kpis;
const S = { rule: "5+ minutes", uploads: [], easy: true };

// ------------------------------------------------------------------ helpers
const $ = (s, el = document) => el.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const n0 = v => Math.round(v).toLocaleString("en-US");
const f1 = v => (+v).toFixed(1), f0 = v => (+v).toFixed(0);
const pct = v => (v < 10 ? (+v).toFixed(1) : (+v).toFixed(0)) + "%";   // 4.3% but 54%
const x1 = v => (+v).toFixed(1) + "×";
const by = (k, desc) => (a, b) => desc ? b[k] - a[k] : a[k] - b[k];
const sum = (a, k) => a.reduce((s, r) => s + (k ? r[k] : r), 0);
let uid = 0;
const LAYOUT = {
  font: { family: "Inter, -apple-system, Segoe UI, sans-serif", size: 12, color: C.z700 }, paper_bgcolor: "rgba(0,0,0,0)", plot_bgcolor: "rgba(0,0,0,0)",
  margin: { l: 4, r: 4, t: 8, b: 4 }, showlegend: false, legend: { orientation: "h", y: -0.18, x: 0, font: { color: C.z500, size: 12 } },
  hoverlabel: { bgcolor: "white", bordercolor: C.z200, font: { color: C.z900, family: "Inter", size: 12 } },
  xaxis: { gridcolor: C.z100, zeroline: false, automargin: true, tickfont: { color: C.z500, size: 12 }, title: { font: { color: C.z500, size: 12 } } },
  yaxis: { gridcolor: C.z100, zeroline: false, automargin: true, tickfont: { color: C.z500, size: 12 }, title: { font: { color: C.z500, size: 12 } } },
};
function merge(a, b) {
  const o = { ...a };
  for (const k in b) o[k] = b[k] && typeof b[k] === "object" && !Array.isArray(b[k]) && a[k] && typeof a[k] === "object" ? merge(a[k], b[k]) : b[k];
  return o;
}
const PENDING = [];
function plot(traces, layout = {}, height = 300) {
  const id = "p" + (++uid);
  // say explicitly when an axis holds text labels (the shared style otherwise trips Plotly's axis-type guess)
  if (traces.some(t => t.type === "bar" && t.orientation !== "h" && typeof (t.x || [])[0] === "string")) layout = merge({ xaxis: { type: "category" } }, layout);
  if (traces.some(t => t.type === "bar" && t.orientation === "h" && typeof (t.y || [])[0] === "string")) layout = merge({ yaxis: { type: "category" } }, layout);
  PENDING.push(() => { if (document.getElementById(id)) Plotly.newPlot(id, traces, merge(structuredClone(LAYOUT), { height, ...structuredClone(layout) }), { displayModeBar: false, responsive: true }); });
  return `<div id="${id}" style="height:${height}px"></div>`;
}
// trust label: visible, in plain words (no hover needed)
function trust(level, n, caveat) {
  const [word, col] = { High: ["Reliable", C.green], Medium: ["Rough estimate", C.amber], Low: ["Misleading", C.red] }[level];
  return `<div class="trust"><span class="tl" style="--c:${col}"><i></i>${word}</span>${n ? `<span>based on ${n0(n)} homes</span>` : ""}<span class="cav">${caveat}</span></div>`;
}
// a card: the title IS the takeaway; one short grey line says what the chart shows
const card = (title, what, chart, tr, extra = "") => `<div class="card"><h3 class="take">${title}</h3>${what ? `<div class="what">${what}</div>` : ""}${chart}${extra}${tr ? trust(...tr) : ""}</div>`;
const proof = (label, html) => `<details class="proof"><summary>${label}</summary><div class="proof-body">${html}</div></details>`;
const tiles = items => `<div class="tiles" style="--n:${items.length}">` + items.map(([v, l, k]) => `<div class="tile ${k || ""}"><div class="v">${v}</div><div class="l">${l}</div></div>`).join("") + "</div>";
const table = (rows, cols) => `<div class="tablewrap"><table><tr>${cols.map(c => `<th>${c[0]}</th>`).join("")}</tr>` +
  rows.map(r => "<tr>" + cols.map(c => `<td>${c[2] ? c[2](r[c[1]], r) : esc(r[c[1]])}</td>`).join("") + "</tr>").join("") + "</table></div>";
const seg = (attr, options, current) => `<span class="seg" ${attr}>${options.map(o => `<button class="${o === current ? "on" : ""}">${o}</button>`).join("")}</span>`;
const STEPS = [["traps", "What's wrong with the data"], ["honest", "The honest answer"], ["fans", "Where the next fans are"], ["your-data", "Try your own file"]];
function header(step, title, sub) {
  const i = STEPS.findIndex(s => s[0] === step);
  return `<div class="hd">${i >= 0 ? `<div class="stepno">Step ${i + 1} of 4</div>` : ""}<h1>${title}</h1>${sub ? `<p class="sub">${sub}</p>` : ""}</div>`;
}
function next(step) {
  const i = STEPS.findIndex(s => s[0] === step), n = STEPS[i + 1];
  return n ? `<a class="next" href="#/${n[0]}">Next: ${n[1]} →</a>` : `<a class="next" href="#/">Back to the overview</a>`;
}
const q = {
  ac: () => D.ad_context.filter(r => !r.show.startsWith("(unknown")).sort(by("tune5", true)),
  rs: m => D.race_scores.find(r => r.model === m),
  lead: () => D.spider.find(r => r.title.includes("(lead-in")),
  leadShare: () => { const rv = D.river; return 100 * rv.find(x => x.source.includes("first")).homes / sum(rv.filter(x => x.target === "Episode 1"), "homes"); },
};
const placeboRange = () => { const p = D.placebos.filter(r => r.outcome.startsWith("PLACEBO") && r.outcome.includes("5+")).map(r => r.ratio); return [Math.min(...p), Math.max(...p)]; };

// ------------------------------------------------------------------ charts
const CH = {
  honest(easy) {
    const [a, b, lab] = easy ? [K.raw_real_exposed, K.raw_real_unexposed, "Didn't see the ad"] : [K.matched_exposed, K.matched_control, "Didn't see it, same TV habits"];
    const [lo, hi] = placeboRange();
    return card(easy ? `The easy answer: ads made people ${x1(K.raw_ratio_real)} more likely to watch` : `The honest answer: ads made people ${x1(K.matched_ratio_real)} more likely to watch`,
      "Share of homes that watched the premiere for 5+ minutes",
      plot([{ type: "bar", x: ["Saw the ad", lab], y: [a, b], marker: { color: [C.blue, C.z300] }, text: [pct(a), pct(b)], textposition: "outside", cliponaxis: false, width: 0.45 }],
        { yaxis: { visible: false, range: [0, 1.25 * Math.max(K.raw_real_exposed, K.matched_exposed)] } }, 280),
      easy ? ["Low", null, "compares heavy TV watchers with light ones, so most of the gap is habit, not the ad."]
        : ["Medium", K.matched_n, `shows that were never advertised come out at ${x1(lo)}–${x1(hi)} with the same test, so a little habit is still in there.`]);
  },
  funnel() {
    const f = D.funnel.filter(r => r.view === "Everyone").sort(by("step")).slice(1);
    const [tuned, real, back] = f.map(r => r.homes);
    return card(`Of ${n0(tuned)} homes that tuned in, only ${n0(real)} stayed 5+ minutes`, `${n0(back)} of them came back for episode 2`,
      plot([{ type: "funnel", y: ["Tuned in", "Stayed 5+ minutes", "Came back for ep 2"], x: f.map(r => r.homes), textinfo: "value", marker: { color: [C.z300, C.blue, C.mid] }, connector: { fillcolor: C.z100 } }], {}, 230),
      ["High", D.funnel.find(r => r.step === 1 && r.view === "Everyone").homes, "only TVs in the panel are counted."]);
  },
  episodes() {
    const e = [...D.episodes].sort(by("ep")), x = e.map(r => "Episode " + r.ep);
    const ch = 100 * (e.at(-1).real_homes / e[0].real_homes - 1);
    const trend = ch >= 5 ? `grew ${f0(ch)}%` : ch <= -5 ? `fell ${f0(-ch)}%` : `held steady at about ${n0(e[0].real_homes)}`;
    return card(`Real viewers ${trend}; the flippers left`, "Homes per episode: blue = watched 5+ minutes, grey = anyone who tuned in",
      plot([{ type: "bar", x, y: e.map(r => r.any_homes), marker: { color: C.z200 }, hovertemplate: "%{y:,} tuned in<extra></extra>" },
        { type: "bar", x, y: e.map(r => r.real_homes), marker: { color: C.blue }, text: e.map(r => n0(r.real_homes)), textposition: "outside", cliponaxis: false, hovertemplate: "%{y:,} real viewers<extra></extra>" }],
        { barmode: "overlay", bargap: 0.45, yaxis: { visible: false } }, 250),
      ["High", sum(e, "any_homes"), "episodes 2–3 had no episode number; matched by title and air date."]);
  },
  placement() {
    const ac = q.ac(), top = ac[0], low = ac.at(-1);
    return card(`Ads in ${top.show} worked ${f0(top.tune5 / low.tune5)}× better than in ${low.show}`, "Of homes that saw the ad in each show, the share that then really watched",
      plot([{ type: "bar", orientation: "h", x: ac.map(r => r.tune5), y: ac.map(r => r.show), marker: { color: ac.map((_, i) => i < 2 ? C.blue : i === ac.length - 1 ? C.red : C.z300) },
        text: ac.map(r => pct(r.tune5)), textposition: "outside", cliponaxis: false, customdata: ac.map(r => r.hh), hovertemplate: "%{y}: %{x:.0f}% of %{customdata} homes<extra></extra>" }],
        { yaxis: { autorange: "reversed" }, xaxis: { visible: false } }, 330),
      ["Medium", sum(ac, "hh"), `each show is based on ${n0(Math.min(...ac.map(r => r.hh)))}–${n0(Math.max(...ac.map(r => r.hh)))} homes; part of the gap is who watches each show.`]);
  },
  race() {
    const sh = q.rs("Shows watched"), dm = q.rs("Demographics");
    const line = (m, col, name) => { const r = D.race.filter(x => x.model === m); return { type: "scatter", mode: "lines", name, x: r.map(x => x.pct_homes), y: r.map(x => x.pct_fans), line: { color: col, width: 3 } }; };
    return card(`Targeting by shows watched finds ${f0(sh.top10_capture / dm.top10_capture)}× more fans than demographics`,
      `If you target the 10% of homes the model likes most, you reach ${f0(sh.top10_capture)}% of future fans using shows watched, ${f0(dm.top10_capture)}% using age, income and family`,
      plot([line("Shows watched", C.blue, "By shows watched"), line("Demographics", C.z400, "By demographics"), { type: "scatter", mode: "lines", name: "Random", x: [0, 100], y: [0, 100], line: { color: C.z300, dash: "dot" } }],
        { showlegend: true, xaxis: { title: { text: "% of homes targeted" }, ticksuffix: "%" }, yaxis: { title: { text: "% of future fans reached" }, ticksuffix: "%" },
          shapes: [{ type: "line", x0: 10, x1: 10, y0: 0, y1: 100, line: { dash: "dash", color: C.z300 } }] }, 330),
      ["High", Math.round(K.homes_total * 0.3), "tested on 30% of homes the model never saw."]);
  },
  missed() {
    const m = D.missed, ao = m.find(r => r.band === "Apps only");
    return card(`App-only homes: ${pct(ao.saw_ad)} saw an ad, yet they're ${pct(ao.share_of_fans)} of real viewers`, "Grey = share of homes that saw an ad · Blue = share of all real viewers",
      plot([{ type: "bar", x: m.map(r => r.band), y: m.map(r => r.saw_ad), marker: { color: C.z300 }, text: m.map(r => pct(r.saw_ad)), textposition: "outside", cliponaxis: false },
        { type: "bar", x: m.map(r => r.band), y: m.map(r => r.share_of_fans), marker: { color: C.blue }, text: m.map(r => pct(r.share_of_fans)), textposition: "outside", cliponaxis: false }],
        { barmode: "group", yaxis: { visible: false } }, 250),
      ["Medium", sum(m, "homes"), "ads inside apps may be under-recorded."]);
  },
  webData(show) {
    if (show === "Night Harbor") return [D.spider.map(r => ({ other: r.title.replace(" (lead-in, ep 1)", ""), pct_of_fans: r.pct_of_fans, pct_of_all: r.pct_of_all, lift: r.lift })),
      K.ep1_real, "real viewers of episode 1 and what they watched before the premiere"];
    const d = D.web.filter(r => r.shw === show);
    return [d, d.length ? d[0].show_homes : 0, "homes that watched it 5+ minutes and what else they watched"];
  },
  // audience web: one colour, size = how much more likely; a ranked list next to it says the same thing plainly
  web(show = "Night Harbor", n = 6, withList = true) {
    let [d, base, desc] = CH.webData(show);
    d = d.filter(r => r.pct_of_fans >= 10).sort(by("lift", true)).slice(0, n);
    if (!d.length) return card("Not enough viewers for this show", "", "", null);
    const lmin = Math.min(...d.map(r => r.lift)), lmax = Math.max(...d.map(r => r.lift)), st = l => lmax === lmin ? 0.5 : (l - lmin) / (lmax - lmin);
    const pts = d.map((r, i) => { const a = Math.PI / 2 - 2 * Math.PI * i / d.length; return [Math.cos(a), Math.sin(a)]; });
    const tr = pts.map(([x, y]) => ({ type: "scatter", mode: "lines", x: [0, x], y: [0, y], hoverinfo: "skip", line: { color: C.z200, width: 2 } }));
    tr.push({ type: "scatter", mode: "markers+text", x: pts.map(p => p[0]), y: pts.map(p => p[1]), textposition: pts.map(p => p[1] >= -0.1 ? "top center" : "bottom center"),
      text: d.map(r => `<b>${esc(r.other.length <= 20 ? r.other : r.other.slice(0, 18) + "…")}</b><br>${x1(r.lift)}`), textfont: { size: 12, color: C.z900 },
      marker: { size: d.map(r => 20 + 30 * st(r.lift)), color: C.blue, opacity: 0.85, line: { color: "white", width: 2 } },
      customdata: d.map(r => [r.other, r.pct_of_fans, r.pct_of_all, r.lift]),
      hovertemplate: "<b>%{customdata[0]}</b><br>%{customdata[1]:.0f}% of this audience watched it<br>vs %{customdata[2]:.0f}% of all homes<extra></extra>" });
    tr.push({ type: "scatter", mode: "markers+text", x: [0], y: [0], text: [`<b>${esc(show.length <= 14 ? show : show.slice(0, 13) + "…")}</b>`], textposition: "middle center", textfont: { color: "white", size: 12 },
      marker: { size: 92, color: C.z900, line: { color: "white", width: 4 } }, hoverinfo: "skip" });
    const chart = plot(tr, { xaxis: { visible: false, range: [-1.5, 1.5] }, yaxis: { visible: false, range: [-1.45, 1.55], scaleanchor: "x" } }, 420);
    const list = `<div class="rank">${d.map(r => `<div class="row"><span class="nm">${esc(r.other)}</span><span class="bar"><i style="width:${(100 * r.lift / lmax).toFixed(0)}%"></i></span><b>${x1(r.lift)}</b></div>`).join("")}
      <div class="what" style="margin-top:8px">× = how much more likely than an average home</div></div>`;
    return card(`${esc(show)}'s audience is ${x1(d[0].lift)} more likely than average to watch ${esc(d[0].other)}`, `The ${d.length} shows its audience watches most, compared with an average home. Bigger dot = stronger link.`,
      withList ? `<div class="webgrid">${chart}${list}</div>` : chart, [base >= 500 ? "High" : "Medium", base, desc + "; a link, not a cause."]);
  },
};

// ------------------------------------------------------------------ pages
const PAGES = {};
PAGES[""] = () => {
  const sh = q.rs("Shows watched"), dm = q.rs("Demographics"), ac = q.ac(), lead = q.lead();
  const todo = [["Advertise in the lead-in show", `${f0(q.leadShare())}% of real viewers came straight from Quiz Night Live, and fans were ${x1(lead.lift)} more likely than average to watch it.`, "fans"],
    [`Move budget to ${ac[0].show}`, `Ads there turned ${pct(ac[0].tune5)} of viewers into real viewers, vs ${pct(ac.at(-1).tune5)} in ${ac.at(-1).show}.`, "honest"],
    ["Target by shows, not demographics", `It finds ${f0(sh.top10_capture / dm.top10_capture)}× more future fans in the same number of homes.`, "fans"]];
  return `<div class="hd"><div class="stepno">Night Harbor · premiere campaign on NSTV <span class="badge">Demo data</span></div>
    <h1 class="hero">${n0(K.ep1_any)} homes “watched” the premiere. Only ${n0(K.ep1_real)} really did, and the ads worked less than it looks.</h1>
    <p class="sub">Viewproof checks TV data for traps before anyone makes a decision on it, then shows the honest answer and where to find the next viewers.</p>
    <a class="start" href="#/traps">Start here: see what's wrong with the data →</a></div>` +
    tiles([[pct(K.ep1_under_1min_pct), "of “viewers” left within a minute", "bad"], [x1(K.matched_ratio_real), `real effect of the ads, not the ${x1(K.raw_ratio_real)} it seems`, "good"],
      [f0(sh.top10_capture / dm.top10_capture) + "×", "more future fans found by targeting shows, not demographics", "good"]]) +
    `<div class="grid g21">${CH.web("Night Harbor", 6, false)}
      <div class="card"><h3 class="take">What to do next</h3>
      ${todo.map(([t, d, l], i) => `<a class="todo" href="#/${l}"><div class="n">${i + 1}</div><div><div class="t">${t}</div><div class="d">${d}</div></div></a>`).join("")}</div></div>` +
    `<h2 class="h2">The four steps</h2><div class="grid g4">${STEPS.map(([r, t], i) => `<a class="stepcard" href="#/${r}"><span>${i + 1}</span>${t}</a>`).join("")}</div>` + uploadsBlock();
};
PAGES.traps = () => {
  const fl = D.household_flags, tx = D.traps_extra, apps = D.basics_apps, unk = 100 * sum(apps.filter(r => r.app === "Unknown"), "hours") / sum(apps, "hours");
  const big = [["Most “viewers” were flippers", `${pct(K.ep1_under_1min_pct)} of homes that tuned in left within a minute. Half of all records are ${f0(tx.median_record_s)} seconds or less.`, "Viewproof counts only 5+ minutes as watching."],
    ["Ads mostly reached heavy viewers", `Homes that saw the ad already watched ${f0(K.ex_pre_hours_ratio)}× more TV (${f0(K.ex_pre_nstv_ratio)}× more NSTV) before any ad aired.`, "Viewproof compares homes with the same habits."],
    ["Episodes 2 and 3 had no episode number", "A simple count would say nobody watched them.", "Viewproof matches them by title and air date."]];
  const small = [["Fixed", "Times are stored in UTC", "so 9pm looks like 1am. Converted to Eastern time."], ["Fixed", `${pct(unk)} of app viewing says “Unknown” app`, "kept as unknown, with a guessed app and a confidence level."],
    ["Flagged", `${n0(K.homes_no_viewing)} homes have no viewing at all`, "kept out of viewing totals."], ["Flagged", `${n0(fl.size_10_plus)} homes list 10 or more people`, "flagged, not changed."],
    ["Caution", "The typical home shows minutes of TV a day", "real homes watch hours, so treat totals as a sample."]];
  const ruleN = S.rule === "Any viewing" ? K.ep1_any : K.ep1_real, hrs = D.basics_hours, lin = sum(hrs, "linear_hours"), str = sum(hrs, "streaming_hours");
  return header("traps", "8 traps in this data. 3 of them change the answer.", "What a normal dashboard would repeat without warning you.") +
    `<div class="grid g3">${big.map(([t, w, fix]) => `<div class="card trap"><div class="tag">Changes the answer</div><h3>${t}</h3><p>${w}</p><p class="fix">✓ ${fix}</p></div>`).join("")}</div>
    <div class="card"><h3 class="take" style="margin-bottom:8px">5 smaller traps</h3>${small.map(([s, t, d]) => `<div class="li"><span class="st ${s === "Fixed" ? "ok" : ""}">${s}</span><span><b>${t}</b>, ${d}</span></div>`).join("")}</div>
    <div class="grid g12" style="margin-top:16px"><div class="card"><h3 class="take">One rule changes the answer ${f0(K.ep1_any / K.ep1_real)}×</h3><div class="what">Who counts as a viewer of episode 1? Try both rules.</div>
      ${seg("data-rule", ["Any viewing", "5+ minutes"], S.rule)}<div class="bignum">${n0(ruleN)}</div><div class="what">homes ${S.rule === "Any viewing" ? "tuned in, even for a second" : "watched 5+ minutes"}</div></div>
      <div class="card">${plot([{ type: "bar", orientation: "h", x: [K.ep1_any, K.ep1_real], y: ["Any viewing", "5+ minutes"], marker: { color: S.rule === "Any viewing" ? [C.blue, C.z300] : [C.z300, C.blue] }, text: [n0(K.ep1_any), n0(K.ep1_real)], textposition: "outside", cliponaxis: false }],
        { xaxis: { visible: false, range: [0, 1.2 * K.ep1_any] }, yaxis: { autorange: "reversed" } }, 200)}${trust("High", K.homes_viewing, "Viewproof always says which rule it used.")}</div></div>` +
    proof("How people watch in this panel", card(`${f0(100 * lin / (lin + str))}% regular TV, ${f0(100 * str / (lin + str))}% apps; prime time is the peak`, "Hours watched by hour of day, Eastern time. Dark = regular TV, blue = apps",
      plot([{ type: "bar", x: hrs.map(r => r.hour_et + ":00"), y: hrs.map(r => r.linear_hours), marker: { color: C.z700 } }, { type: "bar", x: hrs.map(r => r.hour_et + ":00"), y: hrs.map(r => r.streaming_hours), marker: { color: C.mid } }],
        { barmode: "stack", yaxis: { visible: false } }, 240), ["Medium", K.homes_viewing, "times converted from UTC to Eastern."])) + next("traps");
};
PAGES.honest = () => {
  const [lo, hi] = placeboRange();
  const s = D.story.map(r => ({ ...r, t: r.t_et.slice(0, 19).replace(" ", "T") }));
  const ads = s.filter(r => r.kind === "ad"), nh = s.filter(r => r.kind === "content" && r.what === "Night Harbor"), other = s.filter(r => r.kind === "content" && r.what !== "Night Harbor");
  const md = t => new Date(t).toLocaleDateString("en-US", { month: "short", day: "numeric" });
  const story = plot([
    { type: "scatter", mode: "markers", x: other.map(r => r.t), y: other.map(() => "Other TV"), marker: { color: C.z300, size: 7 }, text: other.map(r => r.what), hovertemplate: "%{x|%b %d %H:%M} · %{text}<extra></extra>" },
    { type: "scatter", mode: "markers", x: ads.map(r => r.t), y: ads.map(() => "Saw an ad"), marker: { color: C.mid, size: 11, symbol: "diamond" }, hovertemplate: "%{x|%b %d %H:%M} · Night Harbor ad<extra></extra>" },
    { type: "scatter", mode: "markers", x: nh.map(r => r.t), y: nh.map(() => "Watched"), marker: { color: C.blue, size: 12 }, hovertemplate: "%{x|%b %d %H:%M} · Night Harbor<extra></extra>" }],
    { xaxis: { type: "date" }, yaxis: { type: "category", categoryorder: "array", categoryarray: ["Other TV", "Saw an ad", "Watched"] },
      shapes: [{ type: "line", x0: "2025-06-10T21:00", x1: "2025-06-10T21:00", y0: 0, y1: 1, yref: "paper", line: { dash: "dash", color: C.z400 } }] }, 220);
  return header("honest", `The ads worked, but ${x1(K.matched_ratio_real)}, not ${x1(K.raw_ratio_real)}`, "Homes that saw the ad were heavy TV watchers to begin with. Compare like with like and most of the effect disappears.") +
    `<div class="grid g12"><div class="card"><h3 class="take">Switch between the two answers</h3><div class="what">Same data, two ways of comparing.</div>${seg("data-easy", ["Easy answer", "Honest answer"], S.easy ? "Easy answer" : "Honest answer")}
      <p class="explain">${S.easy ? "<b>Easy:</b> everyone who saw the ad vs everyone who didn't. But heavy TV watchers see more ads <i>and</i> try more new shows anyway, so the ad gets credit for their habits."
        : `<b>Honest:</b> each home that saw the ad is compared with homes that watched the same amount of TV and of NSTV before the campaign, but didn't see it. Checked on shows that were never advertised: they come out at ${x1(lo)}–${x1(hi)}, close to the 1.0× a perfect method would give.`}</p></div>
      ${CH.honest(S.easy)}</div>` +
    proof("How we know this: the placebo check", table(D.placebos.filter(r => r.outcome.includes("5+")).map(r => ({ ...r, outcome: r.outcome.replace("PLACEBO ", "Never advertised: ").replace(" 5+", "").replace(" (5+ min)", " (the promoted show)") })),
      [["Show", "outcome"], ["Easy answer", "raw_ratio", x1], ["Honest answer", "ratio", x1]])) +
    `<div class="grid g2">${CH.funnel()}${CH.episodes()}</div><div class="grid g1">${CH.placement()}</div>` +
    proof(`See one home's story: ${ads.length} ad${ads.length === 1 ? "" : "s"}, then it watched the premiere on ${nh.length ? md(nh[0].t) : "–"}`, story + trust("High", 1, "one synthetic household from the demo panel.")) + next("honest");
};
PAGES.fans = () => {
  const opts = ["Night Harbor", ...[...D.web_shows].sort(by("homes", true)).map(r => r.title)], show = S.webShow || "Night Harbor";
  const ac = q.ac(), avg = sum(ac.map(r => r.tune5 * r.hh)) / sum(ac, "hh");
  const planShows = S.uploads.filter(u => u.kind !== "Households").flatMap(u => u.rows.map(r => r.show)).filter(Boolean), valid = new Set(ac.map(r => r.show));
  if (!S.plan) S.plan = [...new Set(planShows)].filter(s => valid.has(s));
  if (!S.plan.length) S.plan = ac.slice(0, 3).map(r => r.show);
  const reach = S.reach || 5000, sel = ac.filter(r => S.plan.includes(r.show)).map(r => ({ ...r, est: r.tune5 / 100 * reach }));
  const total = sum(sel, "est"), same = avg / 100 * reach * sel.length;
  return header("fans", "Find the next viewers by what people watch, not who they are", "A show's audience leaves a trail in what else it watches. Follow it to plan the next ads.") +
    `<div class="grid g1">${CH.race()}</div>
     <h2 class="h2">Where an audience comes from</h2><div class="controls"><label class="lab">Pick any show</label><select id="webShow">${opts.map(o => `<option ${o === show ? "selected" : ""}>${esc(o)}</option>`).join("")}</select></div>
     <div class="grid g1">${CH.web(show, 6, true)}</div>
     <h2 class="h2">Plan the next ads</h2><div class="card"><h3 class="take">${sel.length ? `About ${n0(total)} new real viewers, ${f1(total / same)}× an average show` : "Pick at least one show"}</h3>
      <div class="what">Click shows to add or remove them. Estimates use what each show really delivered for Night Harbor.</div>
      <div class="chips" data-plan>${ac.map(r => `<button class="chip ${S.plan.includes(r.show) ? "on" : ""}" data-show="${esc(r.show)}">${esc(r.show)}</button>`).join("")}</div>
      <label class="lab">Homes reached per show: <b id="reachV">${n0(reach)}</b></label><input id="reach" type="range" min="500" max="20000" step="500" value="${reach}">
      ${sel.length ? plot([{ type: "bar", x: sel.map(r => r.show), y: sel.map(r => r.est), marker: { color: C.blue }, text: sel.map(r => n0(r.est)), textposition: "outside", cliponaxis: false }],
        { yaxis: { visible: false }, shapes: [{ type: "line", x0: 0, x1: 1, xref: "paper", y0: avg / 100 * reach, y1: avg / 100 * reach, line: { dash: "dot", color: C.z400 } }],
          annotations: [{ x: 1, xref: "paper", y: avg / 100 * reach, text: "average show", showarrow: false, yshift: 10, xanchor: "right", font: { color: C.z500, size: 11 } }] }, 280)
        + trust("Medium", sum(sel, "hh"), "past results for one campaign; part of each show's result is who watches it.") : ""}</div>
     <div class="grid g1" style="margin-top:16px">${CH.missed()}</div>` + next("fans");
};

// ------------------------------------------------------------------ step 4: clean, link and use a messy file (rules only, no AI)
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
  let sp = 0; rows = rows.map(r => r.map(c => { if (c !== c.trim()) sp++; return c.trim(); })); if (sp) fixes.push(["Extra spaces trimmed", sp]);
  let ph = 0; rows = rows.map(r => r.map(c => { if (PLACEHOLDER.test(c)) { ph++; return ""; } return c; })); if (ph) fixes.push(["Placeholders like TBD or n/a turned into blanks", ph]);
  const seen = new Set(), before = rows.length; rows = rows.filter(r => { const k = r.join("|").toLowerCase(); if (seen.has(k)) return false; seen.add(k); return true; });
  if (before - rows.length) fixes.push(["Duplicate rows removed", before - rows.length]);
  const fields = {};
  cols.forEach((c, i) => { const k = norm(c).replace(/\s?\$|\s?000/g, "").trim(); for (const f in KNOWN) if (!(f in fields) && KNOWN[f].includes(k)) fields[f] = i; });
  cols.forEach((c, i) => {
    if (Object.values(fields).includes(i)) return;
    const v = rows.map(r => r[i]).filter(Boolean);
    if (!("household_id" in fields) && v.length && v.filter(x => /^(hh|household)?[\s#_-]*\d{3,7}$/i.test(x)).length / v.length > 0.6) fields.household_id = i;
  });
  const out = rows.map(r => { const o = {}; cols.forEach((c, i) => o[c] = r[i]); return o; });
  const links = [];
  const status = r => r >= 0.8 ? "Confirmed" : r >= 0.4 ? "Probable" : "Check";
  if ("household_id" in fields) {
    const c = cols[fields.household_id]; let changed = 0, found = 0;
    out.forEach(o => { const v = o[c], f = fixHH(v); if (f && f !== v) changed++; o.household_id = f; if (f && D.households[String(+f.slice(3))] !== undefined) found++; });
    if (changed) fixes.push(["Household ids written different ways made the same", changed]);
    links.push(["Household id", c, found, out.length, status(found / out.length)]);
  }
  if ("show" in fields) {
    const c = cols[fields.show]; let fixed = 0, found = 0;
    out.forEach(o => { const [t] = matchShow(o[c]); o.show = t; if (t) found++; if (t && t !== o[c]) fixed++; });
    if (fixed) fixes.push(["Show names matched despite typos and capitals", fixed]);
    links.push(["Show", c, found, out.length, status(found / out.length)]);
  }
  if ("network" in fields) { const c = cols[fields.network]; let up = 0; out.forEach(o => { const u = o[c].toUpperCase(); if (u !== o[c]) up++; o.network = u; }); if (up) fixes.push(["Network names written one way", up]); }
  if ("date" in fields) { const c = cols[fields.date]; let n = 0; out.forEach(o => { const d = toDate(o[c]); if (d && d !== o[c]) n++; o.date = d; }); if (n) fixes.push(["Dates in different formats made the same", n]); }
  for (const f of ["cost", "impressions"]) if (f in fields) { const c = cols[fields[f]]; let n = 0; out.forEach(o => { const m = money(o[c]); if (m !== null && String(m) !== o[c]) n++; o[f] = m; }); if (n) fixes.push([f === "cost" ? "Money like $22.5k or “15,500 USD” turned into numbers" : "Impressions turned into numbers", n]); }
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
  if (item.kind !== "Households") {
    const ac = Object.fromEntries(D.ad_context.map(r => [r.show, r]));
    const g = {}; item.rows.forEach(r => { if (!r.show || !ac[r.show]) return; g[r.show] = g[r.show] || { show: r.show, tune5: ac[r.show].tune5, cost: 0, imps: 0 }; g[r.show].cost += r.cost || 0; g[r.show].imps += r.impressions || 0; });
    const rows = Object.values(g).sort(by("tune5", true));
    if (!rows.length) return `<p class="what">None of the shows in this file have past results yet.</p>`;
    rows.forEach(r => { if (!r.cost) r.cost = null; if (!r.imps) r.imps = null; r.est = r.imps ? r.imps * 1000 * r.tune5 / 100 : null; r.cpv = r.est && r.cost ? r.cost / r.est : null; });
    const best = rows[0], worst = rows.at(-1);
    return `<h3 class="take">Your plan: ${esc(best.show)} should work best (${pct(best.tune5)}), ${esc(worst.show)} worst (${pct(worst.tune5)})</h3><div class="what">Share of ad viewers who then really watched, from past results</div>` +
      plot([{ type: "bar", orientation: "h", x: rows.map(r => r.tune5), y: rows.map(r => r.show), marker: { color: rows.map((_, i) => i === rows.length - 1 ? C.red : i === 0 ? C.blue : C.z300) }, text: rows.map(r => pct(r.tune5)), textposition: "outside", cliponaxis: false }],
        { yaxis: { autorange: "reversed" }, xaxis: { visible: false } }, 40 + 32 * rows.length) +
      (rows.some(r => r.cost && r.imps) ? proof("Cost per real viewer", table(rows, [["Show", "show"], ["% real viewers", "tune5", pct], ["Impressions (000)", "imps", v => v == null ? "–" : n0(v)], ["Est. real viewers", "est", v => v == null ? "–" : n0(v)], ["Cost ($)", "cost", v => v == null ? "– (TBD)" : n0(v)], ["Per real viewer ($)", "cpv", v => v == null ? "–" : (+v).toFixed(2)]])) : "");
  }
  const st = item.rows.map(r => r.household_id).filter(Boolean).map(h => D.households[String(+h.slice(3))]), found = st.filter(s => s !== undefined), vals = Object.values(D.households);
  const panelReal = 100 * vals.filter(s => s & 2).length / vals.length, real = 100 * found.filter(s => s & 2).length / Math.max(found.length, 1);
  return `<h3 class="take">Your customers were ${f0(real / panelReal)}× as likely as an average home to really watch Night Harbor</h3>` +
    tiles([[`${found.length} of ${item.rows.length}`, "matched to panel homes", "good"], [pct(100 * found.filter(s => s & 1).length / Math.max(found.length, 1)), `saw an ad (panel: ${pct(100 * vals.filter(s => s & 1).length / vals.length)})`],
      [pct(real), `really watched (panel: ${pct(panelReal)})`, "good"]]);
}
function uploadsBlock() {
  if (!S.uploads.length) return "";
  return `<h2 class="h2">Your data</h2><div class="grid g2">` + S.uploads.slice(-2).map(u => `<div class="card"><div class="what">${esc(u.name)} · ${u.rows.length} rows</div>${effectBlock(u)}</div>`).join("") + "</div>";
}
const SAMPLES = { "Media plan": "samples/media_plan_messy.csv", "Customer list": "samples/test_customers_unstructured.csv", "Ad schedule (text)": "samples/ad_schedule_messy.txt", "Draft promo plan": "samples/test_media_plan_unstructured.csv" };
const badge = v => `<span class="badge ${v === "Confirmed" ? "ok" : v === "Probable" ? "mid" : "no"}">${v}</span>`;
PAGES["your-data"] = () => {
  const f = S.file;
  let body = "";
  if (f) {
    if (/\.(txt|log)$/i.test(f.name)) {
      const p = parseSchedule(f.text), ok = p.rows.filter(r => r.show).length;
      S.pending = { name: f.name, kind: "Ad schedule", rows: p.rows };
      body = `<div class="card"><h3 class="take">Read ${p.rows.length} ad spots from free text; ${ok} matched to known shows</h3><div class="what">${p.dup} duplicate(s) removed · ${p.unread.length} line(s) couldn't be read</div>
        ${table(p.rows, [["Date", "date"], ["Time (ET)", "time_et"], ["As written", "written"], ["Show", "show", (v, r) => v ? `${esc(v)} ${badge(r.how === "exact" ? "Confirmed" : "Probable")}` : badge("No match")], ["Network", "network"], ["Seconds", "seconds"]])}
        ${p.unread.length ? `<div class="what" style="margin-top:10px">Not read: ${p.unread.map(u => `“${esc(u.text)}” (${u.why})`).join("; ")}</div>` : ""}</div>`;
    } else {
      const t = cleanTable(f.text), kind = "household_id" in t.fields ? "Households" : "show" in t.fields ? "Media plan" : "Table";
      S.pending = { name: f.name, kind, rows: t.rows };
      const l = t.links[0];
      body = `<div class="grid g2"><div class="card"><h3 class="take">${sum(t.fixes.map(x => x[1]))} problems fixed automatically</h3><div class="what">Recognised as a ${kind.toLowerCase()} · ${t.rows.length} rows</div>
          ${t.fixes.length ? `<ul class="fixes">${t.fixes.map(([w, n]) => `<li>${w} <b>${n}</b></li>`).join("")}</ul>` : ""}</div>
        <div class="card"><h3 class="take">${l ? `${l[2]} of ${l[3]} rows linked to the panel` : "No column to link on"}</h3><div class="what">${l ? `By ${l[0].toLowerCase()} (your column “${esc(l[1])}”)` : "Add a household id or show column to link this file."}</div>${l ? badge(l[4]) : ""}</div></div>` +
        proof("See the cleaned table", table(t.view.slice(0, 25), t.cols.map(c => [t.fieldOf[c] ? `${esc(c)} → <b>${t.fieldOf[c]}</b>` : esc(c), c,
          v => t.fieldOf[c] && (t.fieldOf[c] === "show" || t.fieldOf[c] === "household_id") && !v ? badge("No match") : esc(v ?? "")])));
    }
    body += `<div class="card approve"><button class="btn primary" id="approve">Approve and add “${esc(f.name)}”</button><span class="what">Nothing changes until you approve. Your file stays in your browser.</span>
      ${S.added ? `<div class="effect">${effectBlock(S.uploads.at(-1))}<a class="link" href="#/">See it on the overview →</a>${S.uploads.at(-1).kind !== "Households" ? `<a class="link" href="#/fans">Plan ads with these shows →</a>` : ""}</div>` : ""}</div>` +
      proof(`What arrived: ${esc(f.name)}`, `<pre class="raw">${esc(f.text.slice(0, 4000))}</pre>`);
  }
  return header("your-data", "Drop in a messy file. Viewproof cleans it and links it.", "Media plans, ad schedules or customer lists, the way people really write them. Rules only, no guesswork, and nothing is added until you approve.") +
    `<div class="grid g12"><label class="drop" id="drop"><input type="file" id="file" accept=".csv,.txt,.tsv,.log" hidden><b>Drop a CSV or text file here</b><span>or click to choose one (up to a few MB)</span></label>
     <div class="card"><h3 class="take">Or try a messy demo file</h3><div class="what">Title lines, typos, five date formats, $22.5k, TBD, TOTAL rows, duplicates, ids written five ways.</div>
     <div class="chips">${Object.keys(SAMPLES).map(k => `<button class="chip ${f && SAMPLES[k].endsWith(f.name) ? "on" : ""}" data-sample="${k}">${k}</button>`).join("")}</div></div></div>` + body + next("your-data");
};

// ------------------------------------------------------------------ router + events
const ICON = {
  "": '<path d="M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z"/>',
  traps: '<path d="M12 3 2 20h20L12 3z"/><path d="M12 10v4M12 17h.01"/>',
  honest: '<path d="M12 3v18M5 7h14M5 7l-3 7a3 3 0 0 0 6 0zM19 7l-3 7a3 3 0 0 0 6 0z"/>',
  fans: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/>',
  "your-data": '<path d="M12 16V4M7 9l5-5 5 5M4 16v3a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-3"/>',
};
const ALIAS = { insights: "honest", explore: "honest", "data-health": "traps", "audience-web": "fans", planner: "fans", "add-data": "your-data", ask: "" };
function render() {
  let route = location.hash.replace(/^#\/?/, "");
  if (route in ALIAS) route = ALIAS[route];
  const page = PAGES[route] ? route : "";
  const icon = r => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${ICON[r]}</svg>`;
  $("#nav").innerHTML = `<a href="#/" class="${page === "" ? "on" : ""}">${icon("")}Overview</a><div class="grp">The story</div>` +
    STEPS.map(([r, t], i) => `<a href="#/${r}" class="${r === page ? "on" : ""}">${icon(r)}<span><small>${i + 1}</small>${t}</span></a>`).join("");
  PENDING.length = 0;
  $("#main").innerHTML = PAGES[page]();
  PENDING.forEach(f => f());
}
function load(name, text) { S.file = { name, text }; S.added = false; render(); }
document.addEventListener("click", e => {
  const b = e.target.closest("button"); if (!b) return;
  if (b.closest("[data-rule]")) { S.rule = b.textContent; return render(); }
  if (b.closest("[data-easy]")) { S.easy = b.textContent === "Easy answer"; return render(); }
  if (b.dataset.show) { const s = b.dataset.show; S.plan = S.plan.includes(s) ? S.plan.filter(x => x !== s) : [...S.plan, s]; return render(); }
  if (b.dataset.sample) { const name = SAMPLES[b.dataset.sample]; return fetch(name).then(r => r.text()).then(t => load(name.split("/").pop(), t)); }
  if (b.id === "approve" && S.pending) { S.uploads = S.uploads.filter(u => u.name !== S.pending.name).concat([S.pending]); S.added = true; if (S.pending.kind !== "Households") S.plan = null; return render(); }
});
document.addEventListener("change", e => {
  if (e.target.id === "webShow") { S.webShow = e.target.value; render(); }
  if (e.target.id === "file" && e.target.files[0]) readFile(e.target.files[0]);
  if (e.target.id === "reach") { S.reach = +e.target.value; render(); }
});
document.addEventListener("input", e => { if (e.target.id === "reach") $("#reachV").textContent = n0(+e.target.value); });
function readFile(file) {
  if (file.size > 5e6) return alert("This web demo reads files up to 5 MB. The full app (see GitHub) handles large files, Parquet and Excel.");
  file.text().then(t => load(file.name, t));
}
document.addEventListener("dragover", e => { const d = e.target.closest && e.target.closest("#drop"); if (d) { e.preventDefault(); d.classList.add("over"); } });
document.addEventListener("dragleave", e => { const d = e.target.closest && e.target.closest("#drop"); if (d) d.classList.remove("over"); });
document.addEventListener("drop", e => { const d = e.target.closest && e.target.closest("#drop"); if (d) { e.preventDefault(); if (e.dataTransfer.files[0]) readFile(e.dataTransfer.files[0]); } });
window.addEventListener("hashchange", () => { render(); window.scrollTo(0, 0); });
render();
