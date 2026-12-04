import pandas as pd, plotly.graph_objects as go, streamlit as st
from common.ui import setup, dash_header, chart_card, trust_label, style, q, NAVY, BLUE, CORAL, MUTED
from common import charts as C

setup()
dash_header("Explore", "Patterns a person would miss: audience maps, flows, timing and one real home's story.")

c1, c2 = st.columns([1.3, 1])
with c1:
    chart_card("Show galaxy", C.galaxy(), 460, key="x_gal")
with c2:
    chart_card("Audience river: how viewers moved", C.river(), 460, key="x_river")

c1, c2 = st.columns([1.3, 1])
with c1:
    chart_card("When to reach people", C.heatmap(), 330, key="x_heat")
with c2:
    chart_card("Hidden pattern: viewing taste", C.patterns(), 330, key="x_pat")

# ------------------------------------------------------------------ one home's story
st.markdown("")
with st.container(border=True):
    s = q("select * from story")
    s["t_et"] = pd.to_datetime(s.t_et.str.slice(0, 19))
    s["day"] = s.t_et.dt.normalize()
    ads = s[s.kind == "ad"]
    harbor = s[(s.kind == "content") & (s.what == "Night Harbor")]
    other = s[(s.kind == "content") & (s.what != "Night Harbor")]
    first_ad, first_watch = ads.t_et.min(), harbor.t_et.min()
    st.markdown(f'<div class="ctitle">One home\'s story</div><div class="cinsight">An anonymous home saw {len(ads)} Night Harbor ads from '
                f'{first_ad:%b %d}, then watched the premiere on {first_watch:%b %d} at {first_watch:%H:%M} ET and kept watching. '
                f'Each dot is a viewing moment; hover for details.</div>', unsafe_allow_html=True)
    fig = go.Figure()
    fig.add_scatter(x=other.t_et, y=["Other TV"] * len(other), mode="markers", name="Other TV", marker=dict(color="#C5CCDB", size=7),
                    text=other.what, hovertemplate="%{x|%b %d %H:%M} · %{text}<extra></extra>")
    fig.add_scatter(x=ads.t_et, y=["Saw a Night Harbor ad"] * len(ads), mode="markers", name="Saw a Night Harbor ad", marker=dict(color=CORAL, size=11, symbol="diamond"),
                    text=ads.network, hovertemplate="%{x|%b %d %H:%M} · ad on %{text}<extra></extra>")
    fig.add_scatter(x=harbor.t_et, y=["Watched Night Harbor"] * len(harbor), mode="markers", name="Watched Night Harbor", marker=dict(color=NAVY, size=12),
                    hovertemplate="%{x|%b %d %H:%M} · Night Harbor<extra></extra>")
    fig.add_vline(x=pd.Timestamp("2025-06-10 21:00").timestamp() * 1000, line_dash="dash", line_color=BLUE)
    fig.add_annotation(x=pd.Timestamp("2025-06-10 21:00"), y=1.08, yref="paper", text="Premiere", showarrow=False, font=dict(color=BLUE, size=11))
    fig.update_yaxes(title=None, categoryorder="array", categoryarray=["Other TV", "Saw a Night Harbor ad", "Watched Night Harbor"])
    st.plotly_chart(style(fig, 260), width="stretch", config={"displayModeBar": False}, key="x_story")
    trust_label("High", 1, "one synthetic household from the demo panel.")
