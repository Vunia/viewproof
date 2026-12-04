"""Chart builders shared by the pages. Each returns (figure, takeaway title, trust tuple).
Colour rule: blue = the answer, grey = context, red = a warning."""
import numpy as np, plotly.express as px, plotly.graph_objects as go
from common.ui import q, kpis, NAVY, BLUE, SKY, CORAL, TEAL, AMBER, MUTED, LINE, RED, INK as INK_

CFG = {"displayModeBar": False}


def pct(v):
    return f"{v:.1f}%" if v < 10 else f"{v:.0f}%"


def placebo_range():
    pl = q("select ratio from placebos where outcome like 'PLACEBO%5+%'").ratio
    return pl.min(), pl.max()


def honest(easy: bool):
    k = kpis()
    if easy:
        a, b, lab = k["raw_real_exposed"], k["raw_real_unexposed"], "Didn't see the ad"
        msg = f"The easy answer: ads made people {k['raw_ratio_real']:.1f}× more likely to watch"
        trust = ("Low", None, "compares heavy TV watchers with light ones, so most of the gap is habit, not the ad.")
    else:
        a, b, lab = k["matched_exposed"], k["matched_control"], "Didn't see it, same TV habits"
        msg = f"The honest answer: ads made people {k['matched_ratio_real']:.1f}× more likely to watch"
        lo, hi = placebo_range()
        trust = ("Medium", int(k["matched_n"]), f"shows that were never advertised come out at {lo:.1f}×–{hi:.1f}× with the same test, so a little habit is still in there.")
    fig = go.Figure(go.Bar(x=["Saw the ad", lab], y=[a, b], marker_color=[BLUE, "#D4D4D8"], text=[pct(a), pct(b)],
                           textposition="outside", cliponaxis=False, width=0.45))
    fig.update_yaxes(visible=False, range=[0, 1.25 * max(k["raw_real_exposed"], k["matched_exposed"])])
    fig.update_xaxes(type="category")
    return fig, msg, trust


def funnel(view="Everyone"):
    f = q("select * from funnel order by step"); f = f[f.view == view]
    base = f.iloc[0]
    f = f.iloc[1:] if view == "Everyone" else f
    fig = go.Figure(go.Funnel(y=["Tuned in", "Stayed 5+ minutes", "Came back for ep 2"][-len(f):] if len(f) <= 3 else f.label, x=f.homes, textinfo="value",
                              marker=dict(color=["#D4D4D8", BLUE, "#A5B4FC", "#C7D2FE"][:len(f)]), connector=dict(fillcolor="#F4F4F5")))
    tuned, real = f.homes.iloc[-3], f.homes.iloc[-2]
    return fig, f"Of {tuned:,} homes that tuned in, only {real:,} stayed 5+ minutes", ("High", int(base.homes), "only TVs in the panel are counted.")


def spider(n=9):
    return web("Night Harbor", min(n, 8))


def race():
    r = q("select * from race"); s = q("select * from race_scores").set_index("model")
    fig = go.Figure()
    for m, col, name in [("Shows watched", BLUE, "By shows watched"), ("Demographics", "#A1A1AA", "By demographics")]:
        d = r[r.model == m]
        fig.add_scatter(x=d.pct_homes, y=d.pct_fans, mode="lines", name=name, line=dict(color=col, width=3))
    fig.add_scatter(x=[0, 100], y=[0, 100], mode="lines", name="Random", line=dict(color="#D4D4D8", dash="dot"))
    fig.add_vline(x=10, line_dash="dash", line_color="#E4E4E7")
    fig.update_xaxes(title="% of homes targeted", ticksuffix="%"); fig.update_yaxes(title="% of future fans reached", ticksuffix="%")
    sh, dm = s.loc["Shows watched", "top10_capture"], s.loc["Demographics", "top10_capture"]
    return fig, f"Targeting by shows watched finds {sh / dm:.0f}× more fans than demographics", ("High", int(kpis()["homes_total"] * 0.3), "tested on 30% of homes the model never saw.")


def placement():
    ac = q("select * from ad_context where \"show\" not like '(unknown%' order by tune5 desc")
    n = len(ac)
    fig = go.Figure(go.Bar(x=ac.tune5, y=ac.show, orientation="h", marker_color=[BLUE if i < 2 else RED if i == n - 1 else "#D4D4D8" for i in range(n)],
                           text=[pct(v) for v in ac.tune5], textposition="outside", cliponaxis=False,
                           customdata=ac.hh, hovertemplate="%{y}: %{x:.0f}% of %{customdata} homes<extra></extra>"))
    fig.update_yaxes(autorange="reversed", title=None, type="category"); fig.update_xaxes(visible=False)
    top, low = ac.iloc[0], ac.iloc[-1]
    return fig, f"Ads in {top['show']} worked {top.tune5 / low.tune5:.0f}× better than in {low['show']}", \
        ("Medium", int(ac.hh.sum()), f"each show is based on {ac.hh.min():,}–{ac.hh.max():,} homes; part of the gap is who watches each show.")


def episodes():
    e = q("select * from episodes order by ep")
    x = [f"Episode {i}" for i in e.ep]
    fig = go.Figure()
    fig.add_bar(x=x, y=e.any_homes, name="Tuned in", marker_color="#E4E4E7", hovertemplate="%{y:,} tuned in<extra></extra>")
    fig.add_bar(x=x, y=e.real_homes, name="Real viewers", marker_color=BLUE, text=[f"{v:,}" for v in e.real_homes], textposition="outside", cliponaxis=False,
                hovertemplate="%{y:,} real viewers<extra></extra>")
    fig.update_layout(barmode="overlay", bargap=0.45, showlegend=False); fig.update_yaxes(visible=False); fig.update_xaxes(type="category")
    ch = 100 * (e.real_homes.iloc[-1] / e.real_homes.iloc[0] - 1)
    trend = f"grew {ch:.0f}%" if ch >= 5 else f"fell {-ch:.0f}%" if ch <= -5 else f"held steady at about {e.real_homes.iloc[0]:,}"
    return fig, f"Real viewers {trend}; the flippers left", ("High", int(e.any_homes.sum()), "episodes 2–3 had no episode number; matched by title and air date.")


def missed():
    m = q("select * from missed")
    fig = go.Figure()
    fig.add_bar(x=m.band, y=m.saw_ad, name="% of homes that saw an ad", marker_color="#D4D4D8", text=[pct(v) for v in m.saw_ad], textposition="outside", cliponaxis=False)
    fig.add_bar(x=m.band, y=m.share_of_fans, name="% of all real viewers", marker_color=BLUE, text=[pct(v) for v in m.share_of_fans], textposition="outside", cliponaxis=False)
    fig.update_layout(barmode="group", showlegend=False); fig.update_yaxes(visible=False); fig.update_xaxes(type="category")
    ao = m[m.band == "Apps only"].iloc[0]
    return fig, f"App-only homes: {pct(ao.saw_ad)} saw an ad, yet they're {pct(ao.share_of_fans)} of real viewers", \
        ("Medium", int(m.homes.sum()), "ads inside apps may be under-recorded.")


def heatmap():
    h = q("select * from heatmap")
    days = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
    piv = h.pivot_table(index="dow", columns="hour_et", values="total_h").reindex(range(7))
    share = h.pivot_table(index="dow", columns="hour_et", values="stream_h").reindex(range(7)) / piv * 100
    fig = go.Figure(go.Heatmap(z=piv.values, x=[f"{c}:00" for c in piv.columns], y=days, colorscale=[[0, "#FAFAFA"], [0.5, "#A5B4FC"], [1, "#312E81"]],
                               customdata=share.values, hovertemplate="%{y} %{x}: %{z:,.0f} h · %{customdata:.0f}% apps<extra></extra>", colorbar=dict(title="Hours")))
    best = h.sort_values("total_h", ascending=False).iloc[0]
    msg = f"Peak: {days[int(best.dow)]} at {int(best.hour_et)}:00 ET. Hover a cell to see how much of it is apps."
    return fig, msg, ("Medium", None, "UTC converted to Eastern; other time zones shift slightly.")


def galaxy():
    g = q("select * from galaxy")
    g["group"] = np.where(g.fan_lift >= 2.5, "Night Harbor fans love it", np.where(g.fan_lift.notna(), "Some Night Harbor fans", "Other shows"))
    top = set(g.nlargest(6, "homes").title) | set(g[g.fan_lift >= 2.5].title)
    g["label"] = [t if t in top else "" for t in g.title]
    fig = px.scatter(g, x="x", y="y", size="homes", color="group", text="label", size_max=34, opacity=0.85,
                     color_discrete_map={"Night Harbor fans love it": BLUE, "Some Night Harbor fans": "#A5B4FC", "Other shows": "#E4E4E7"},
                     hover_name="title", hover_data={"x": False, "y": False, "label": False, "homes": ":,", "network": True, "fan_lift": ":.1f"})
    fig.update_traces(textposition="top center", textfont=dict(size=11, color=NAVY))
    fig.update_layout(legend_title_text="")
    fig.update_xaxes(visible=False); fig.update_yaxes(visible=False)
    msg = "Each dot is a show; shows that share viewers sit close together. Dark blue = where Night Harbor fans come from."
    return fig, msg, ("Medium", int(g.homes.max()), "a 2D map of overlap, distances are approximate.")


def river():
    r = q("select * from river")
    nodes = list(dict.fromkeys(list(r.source) + list(r.target)))
    col = {n: (BLUE if "Quiz Night Live" in n else "#18181B" if n.startswith("Episode") else "#E4E4E7" if "Dropped" in n else "#A5B4FC") for n in nodes}
    fig = go.Figure(go.Sankey(node=dict(label=nodes, color=[col[n] for n in nodes], pad=18, thickness=16, line=dict(width=0)),
                              link=dict(source=[nodes.index(s) for s in r.source], target=[nodes.index(t) for t in r.target], value=r.homes,
                                        color="rgba(165,180,252,.35)")))
    lead = r[r.source.str.contains("Quiz Night Live")].homes.iloc[0]; ep1 = r[r.target == "Episode 1"].homes.sum()
    msg = f"{100 * lead / ep1:.0f}% of episode 1's real viewers came straight from the lead-in. Most episode 2–3 viewers were new."
    return fig, msg, ("High", int(ep1), "real viewers only (5+ minutes).")


def patterns():
    p = q("select * from patterns order by rate desc")
    fig = go.Figure(go.Bar(x=p.taste, y=p.rate, marker_color=[BLUE, "#A5B4FC", "#D4D4D8", "#E4E4E7"], text=[f"{v:.2f}%" for v in p.rate],
                           textposition="outside", cliponaxis=False))
    fig.update_yaxes(title="% really watched Night Harbor")
    top, low = p.iloc[0], p.iloc[-1]
    msg = f"Homes that watched both game shows and reality in April were {top.rate / low.rate:.0f}× more likely to really watch than homes that watched neither."
    return fig, msg, ("High", int(p.homes.sum()), "April viewing only, before any ad aired.")


# ---------------------------------------------------------------- audience web
def web_options():
    shows = q("select title, network, homes from web_shows order by homes desc")
    return ["Night Harbor"] + list(shows.title)


def web_data(show):
    if show == "Night Harbor":
        d = q("select title as other, network as other_network, pct_of_fans, pct_of_all, lift from spider")
        d["other"] = d.other.str.replace(" (lead-in, ep 1)", "", regex=False)
        return d, int(kpis()["ep1_real"]), "real viewers of episode 1 and what they watched before the premiere"
    d = q(f"select other, other_network, pct_of_fans, pct_of_all, lift, show_homes from web where shw = '{show.replace(chr(39), chr(39) * 2)}'")
    return d, int(d.show_homes.iloc[0]) if len(d) else 0, "homes that watched it 5+ minutes and what else they watched"


def web_top(show, n=6):
    d, base_n, desc = web_data(show)
    return d[d.pct_of_fans >= 10].sort_values("lift", ascending=False).head(n).reset_index(drop=True), base_n, desc


def web(show="Night Harbor", n=6):
    """One colour; dot size alone carries the meaning (how much more likely than an average home)."""
    import math
    d, base_n, desc = web_top(show, n)
    if d.empty:
        return go.Figure(), "Not enough viewers for this show", ("Low", None, "too few viewers.")
    lmin, lmax = d.lift.min(), d.lift.max()
    st_ = lambda l: 0.5 if lmax == lmin else (l - lmin) / (lmax - lmin)
    pts = [(math.cos(math.pi / 2 - 2 * math.pi * i / len(d)), math.sin(math.pi / 2 - 2 * math.pi * i / len(d))) for i in range(len(d))]
    fig = go.Figure()
    for x, y in pts:
        fig.add_trace(go.Scatter(x=[0, x], y=[0, y], mode="lines", hoverinfo="skip", showlegend=False, line=dict(color="#E4E4E7", width=2)))
    fig.add_trace(go.Scatter(x=[p[0] for p in pts], y=[p[1] for p in pts], mode="markers+text",
                             text=[f"<b>{(o if len(o) <= 20 else o[:18] + '…')}</b><br>{l:.1f}×" for o, l in zip(d.other, d.lift)],
                             textposition=["top center" if y >= -0.1 else "bottom center" for _, y in pts], textfont=dict(size=12, color=INK_),
                             marker=dict(size=[20 + 30 * st_(l) for l in d.lift], color=BLUE, opacity=0.85, line=dict(color="white", width=2)),
                             customdata=list(zip(d.other, d.pct_of_fans, d.pct_of_all)),
                             hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]:.0f}% of this audience watched it<br>vs %{customdata[2]:.0f}% of all homes<extra></extra>",
                             showlegend=False))
    fig.add_trace(go.Scatter(x=[0], y=[0], mode="markers+text", text=[f"<b>{show if len(show) <= 14 else show[:13] + '…'}</b>"], textposition="middle center",
                             textfont=dict(color="white", size=12), marker=dict(size=92, color="#18181B", line=dict(color="white", width=4)),
                             hoverinfo="skip", showlegend=False))
    fig.update_xaxes(visible=False, range=[-1.5, 1.5]); fig.update_yaxes(visible=False, range=[-1.45, 1.55], scaleanchor="x")
    top = d.iloc[0]
    return fig, f"{show}'s audience is {top.lift:.1f}× more likely than average to watch {top.other}", \
        ("High" if base_n >= 500 else "Medium", base_n, desc + "; a link, not a cause.")


def web_rank_html(show, n=6):
    """The same links as a ranked list, for people who'd rather read than decode a chart."""
    d, _, _ = web_top(show, n)
    if d.empty:
        return ""
    lmax = d.lift.max()
    return '<div class="rank">' + "".join(f'<div class="row"><span>{o}</span><span class="bar"><i style="width:{100 * l / lmax:.0f}%"></i></span><b>{l:.1f}×</b></div>'
                                          for o, l in zip(d.other, d.lift)) + '<div class="cinsight" style="margin-top:8px">× = how much more likely than an average home</div></div>'
