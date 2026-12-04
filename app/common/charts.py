"""Chart builders shared by the dashboard and the detail pages. Each returns (figure, insight sentence, trust tuple)."""
import numpy as np, plotly.express as px, plotly.graph_objects as go
from common.ui import q, kpis, NAVY, BLUE, SKY, CORAL, TEAL, AMBER, MUTED, LINE, INK as INK_

CFG = {"displayModeBar": False}


def honest(easy: bool):
    k = kpis()
    if easy:
        a, b, lab = k["raw_real_exposed"], k["raw_real_unexposed"], "Didn't see the ad"
        msg = f"The easy story: ads made homes {k['raw_ratio_real']:.0f}× more likely to watch. Misleading."
        trust = ("Low", None, "compares heavy TV watchers with light ones.")
    else:
        a, b, lab = k["matched_exposed"], k["matched_control"], "Didn't see it, same habits"
        msg = f"The honest story: ads helped about {k['matched_ratio_real']:.1f}×, not {k['raw_ratio_real']:.0f}×."
        pl = q("select ratio from placebos where outcome like 'PLACEBO%5+%'").ratio
        trust = ("Medium", int(k["matched_n"]), f"placebo shows give {pl.min():.2f}–{pl.max():.2f}×, so part of the effect is still habit.")
    fig = go.Figure(go.Bar(x=["Saw the ad", lab], y=[a, b], marker_color=[BLUE, "#D4D4D8"], text=[f"{a:.2f}%", f"{b:.2f}%"],
                           textposition="outside", cliponaxis=False, width=0.5))
    fig.update_yaxes(title="% really watched (5+ min)", range=[0, 1.25 * max(k["raw_real_exposed"], k["matched_exposed"])])
    return fig, msg, trust


def funnel(view="Everyone"):
    f = q("select * from funnel order by step"); f = f[f.view == view]
    base = f.iloc[0]
    f = f.iloc[1:] if view == "Everyone" else f
    fig = go.Figure(go.Funnel(y=f.label, x=f.homes, textinfo="value+percent previous", marker=dict(color=["#E0E7FF", "#A5B4FC", BLUE, "#312E81"][-len(f):]),
                              connector=dict(fillcolor="#F4F4F5")))
    tuned, real, back = f.homes.iloc[-3], f.homes.iloc[-2], f.homes.iloc[-1]
    msg = f"Of {tuned:,} homes that tuned in, only {real:,} stayed 5+ minutes and {back:,} came back for episode 2."
    return fig, msg, ("High", int(base.homes), "only panel TVs are counted.")


def spider(n=9):
    sp = q("select * from spider order by lift desc").head(n)
    th = [(t.replace(" (lead-in, ep 1)", "*") if len(t.replace(" (lead-in, ep 1)", "*")) <= 18 else t[:16].rstrip() + "…") for t in sp.title]
    fig = go.Figure(go.Scatterpolar(r=list(sp.lift) + [sp.lift.iloc[0]], theta=th + [th[0]], fill="toself", fillcolor="rgba(51,85,255,.15)",
                                    line=dict(color=BLUE, width=2), marker=dict(size=6),
                                    hovertemplate="%{theta}: %{r:.1f}× more likely<extra></extra>"))
    fig.update_layout(polar=dict(radialaxis=dict(ticksuffix="×", angle=90, tickfont=dict(size=10)), domain=dict(x=[0.2, 0.8])), showlegend=False)
    b = sp.iloc[0]
    name = b.title.replace(" (lead-in, ep 1)", ", the show right before the premiere")
    msg = f"Fans were {b.lift:.0f}× more likely than average to watch {name}."
    return fig, msg, ("High", int(kpis()["ep1_real"]), "a link, not a cause. *lead-in episode.")


def race():
    r = q("select * from race"); s = q("select * from race_scores").set_index("model")
    fig = px.line(r, x="pct_homes", y="pct_fans", color="model", color_discrete_map={"Shows watched": BLUE, "Demographics": "#A1A1AA"})
    fig.add_scatter(x=[0, 100], y=[0, 100], mode="lines", name="Random", line=dict(color="#D4D4D8", dash="dot"))
    fig.add_vline(x=10, line_dash="dash", line_color="#E4E4E7")
    fig.update_traces(line_width=3, selector=dict(mode="lines"))
    fig.update_xaxes(title="% of homes targeted"); fig.update_yaxes(title="% of fans found")
    msg = f"Targeting by shows finds {s.loc['Shows watched','top10_capture']:.0f}% of fans in the top 10% of homes. Demographics: {s.loc['Demographics','top10_capture']:.0f}%."
    return fig, msg, ("High", int(kpis()["homes_total"] * 0.3), "tested on homes the model never saw.")


def placement():
    ac = q("select * from ad_context where \"show\" not like '(unknown%' order by tune5 desc")
    dm = q("select * from demo_tunein where hh >= 60"); lo, hi = dm.tune5.min(), dm.tune5.max()
    fig = go.Figure(go.Bar(x=ac.tune5, y=ac.show, orientation="h", marker_color=[BLUE] * 3 + ["#D4D4D8"] * (len(ac) - 4) + [CORAL],
                           text=[f"{v:.1f}%" for v in ac.tune5], textposition="outside", cliponaxis=False,
                           customdata=ac.hh, hovertemplate="%{y}: %{x:.1f}% (%{customdata} homes)<extra></extra>"))
    fig.add_vrect(x0=lo, x1=hi, fillcolor="#A1A1AA", opacity=0.14, line_width=0, layer="below")
    fig.update_yaxes(autorange="reversed", title=None); fig.update_xaxes(title="% who saw the ad there and really watched")
    msg = f"Where the ad ran mattered more than who saw it: {ac.tune5.max():.1f}% after {ac.show.iloc[0]}, {ac.tune5.min():.1f}% after {ac.show.iloc[-1]}. Shaded band = every demographic group ({lo:.1f}–{hi:.1f}%)."
    return fig, msg, ("Medium", int(ac.hh.sum()), f"groups of {ac.hh.min():,}–{ac.hh.max():,} homes per show.")


def episodes():
    e = q("select * from episodes order by ep"); k = kpis()
    x = [f"Ep {i}" for i in e.ep]
    fig = go.Figure()
    fig.add_bar(x=x, y=e.any_homes, name="Any viewing", marker_color="#E4E4E7")
    fig.add_bar(x=x, y=e.real_homes, name="Real viewers", marker_color=BLUE, text=e.real_homes, textposition="outside", cliponaxis=False)
    fig.update_layout(barmode="overlay", bargap=0.45)
    ch = 100 * (e.real_homes.iloc[-1] / e.real_homes.iloc[0] - 1)
    trend = f"grew {ch:.0f}%" if ch >= 5 else f"fell {-ch:.0f}%" if ch <= -5 else "held steady"
    msg = (f"Any-viewing fell {100 * (1 - e.any_homes.iloc[-1] / e.any_homes.iloc[0]):.0f}% (the flippers left), but real viewers {trend} by episode 3; "
           f"{k['returned_pct']:.0f}% of ep 1 viewers came back.")
    return fig, msg, ("High", int(e.any_homes.sum()), "episodes 2–3 matched by title and date.")


def missed():
    m = q("select * from missed")
    fig = go.Figure()
    fig.add_bar(x=m.band, y=m.saw_ad, name="% of homes that saw an ad", marker_color="#D4D4D8", text=[f"{v:.0f}%" for v in m.saw_ad], textposition="outside", cliponaxis=False)
    fig.add_bar(x=m.band, y=m.share_of_fans, name="% of all real viewers", marker_color=BLUE, text=[f"{v:.0f}%" for v in m.share_of_fans], textposition="outside", cliponaxis=False)
    fig.update_layout(barmode="group"); fig.update_yaxes(title=None, showticklabels=False)
    app_only = m[m.band == "Apps only"].iloc[0]
    msg = f"App-only homes: only {app_only.saw_ad:.0f}% saw an ad, yet they're {app_only.share_of_fans:.0f}% of real viewers."
    return fig, msg, ("Medium", int(m.homes.sum()), "app ads may be under-recorded in the panel.")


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


# ---------------------------------------------------------------- audience web (the "spider web")
NET_COLORS = {"NSTV": BLUE, "MERIDIAN": "#A5B4FC", "ATLAS": "#A1A1AA", "CRESCENT": "#D4D4D8", "SUMMIT": "#C4B5FD"}


def web_options():
    shows = q("select title, network, homes from web_shows order by homes desc")
    return ["Night Harbor"] + list(shows.title)


def web_data(show):
    if show == "Night Harbor":
        d = q("select title as other, network as other_network, pct_of_fans, pct_of_all, lift from spider")
        d["other"] = d.other.str.replace(" (lead-in, ep 1)", "", regex=False)
        return d, int(kpis()["ep1_real"]), "real viewers of episode 1 (5+ min), shows they watched before the premiere"
    d = q(f"select other, other_network, pct_of_fans, pct_of_all, lift, show_homes from web where shw = '{show.replace(chr(39), chr(39) * 2)}'")
    return d, int(d.show_homes.iloc[0]) if len(d) else 0, "homes that watched it 5+ minutes, and the other shows they watched"


def web(show="Night Harbor", n=10):
    import math
    d, base_n, desc = web_data(show)
    d = d[d.pct_of_fans >= 10].sort_values("lift", ascending=False).head(n).reset_index(drop=True)
    if d.empty:
        return go.Figure(), "Not enough data for this show.", ("Low", None, "too few viewers")
    lmin, lmax = d.lift.min(), d.lift.max()
    fmax = d.pct_of_fans.max()
    fig = go.Figure()
    pts = []
    for i, r in d.iterrows():
        ang = math.pi / 2 - 2 * math.pi * i / len(d)
        strength = 0 if lmax == lmin else (r.lift - lmin) / (lmax - lmin)
        rad = 1.0 - 0.45 * strength
        x, y = rad * math.cos(ang), rad * math.sin(ang)
        pts.append((x, y))
        fig.add_trace(go.Scatter(x=[0, x], y=[0, y], mode="lines", hoverinfo="skip", showlegend=False,
                                 line=dict(color="rgba(79,70,229,%.2f)" % (0.15 + 0.55 * strength), width=1.5 + 9 * r.pct_of_fans / fmax)))
    for ring in (0.55, 1.0):
        th = [2 * math.pi * k / 120 for k in range(121)]
        fig.add_trace(go.Scatter(x=[ring * math.cos(t) for t in th], y=[ring * math.sin(t) for t in th], mode="lines",
                                 line=dict(color=LINE, width=1, dash="dot"), hoverinfo="skip", showlegend=False))
    col = [NET_COLORS.get(str(n_).upper(), SKY) for n_ in d.other_network]
    size = [22 + 26 * (0 if lmax == lmin else (l - lmin) / (lmax - lmin)) for l in d.lift]
    labels = [f"<b>{(o if len(o) <= 22 else o[:20] + '…')}</b><br>{l:.1f}×" for o, l in zip(d.other, d.lift)]
    pos = ["top center" if y >= 0 else "bottom center" for _, y in pts]
    fig.add_trace(go.Scatter(x=[p[0] for p in pts], y=[p[1] for p in pts], mode="markers+text", text=labels, textposition=pos,
                             textfont=dict(size=11, color=INK_), marker=dict(size=size, color=col, line=dict(color="white", width=2)),
                             customdata=list(zip(d.other, d.other_network.fillna("?"), d.pct_of_fans, d.pct_of_all, d.lift)),
                             hovertemplate="<b>%{customdata[0]}</b> (%{customdata[1]})<br>%{customdata[2]:.0f}% of the audience watched it"
                                           "<br>vs %{customdata[3]:.0f}% of all homes<br><b>%{customdata[4]:.1f}× more likely</b><extra></extra>",
                             showlegend=False))
    fig.add_trace(go.Scatter(x=[0], y=[0], mode="markers+text", text=[f"<b>{show}</b>"], textposition="middle center",
                             textfont=dict(color="white", size=12), marker=dict(size=96, color="#18181B", line=dict(color="white", width=4)),
                             hovertemplate=f"<b>{show}</b><br>{base_n:,} {desc.split(',')[0]}<extra></extra>", showlegend=False))
    fig.update_xaxes(visible=False, range=[-1.45, 1.45]); fig.update_yaxes(visible=False, range=[-1.3, 1.3], scaleanchor="x")
    top = d.iloc[0]
    msg = (f"{show}'s audience is <b>{top.lift:.1f}× more likely</b> than an average home to watch <b>{top.other}</b>. "
           f"Closer and thicker = stronger link. Size = how much more likely.")
    return fig, msg, ("High" if base_n >= 500 else "Medium", base_n, desc + ". Shows a link, not a cause.")
