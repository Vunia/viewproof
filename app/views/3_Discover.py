"""Step 2: the honest answer. Easy vs honest ad effect, the funnel, episodes, where the ad worked; proof in expanders."""
import pandas as pd, plotly.graph_objects as go, streamlit as st
from common.ui import setup, step_header, next_step, chart_card, trust_label, style, kpis, q, BLUE, Z300
from common import charts as C

setup()
k = kpis()
lo, hi = C.placebo_range()
step_header(2, f"The ads worked, but {k['matched_ratio_real']:.1f}×, not {k['raw_ratio_real']:.1f}×",
            "Homes that saw the ad were heavy TV watchers to begin with. Compare like with like and most of the effect disappears.")

c1, c2 = st.columns([1, 1.3])
with c1.container(border=True):
    st.markdown('<div class="take">Switch between the two answers</div><div class="cinsight">Same data, two ways of comparing.</div>', unsafe_allow_html=True)
    mode = st.segmented_control("Answer", ["Easy answer", "Honest answer"], default="Easy answer", label_visibility="collapsed") or "Easy answer"
    easy = mode == "Easy answer"
    st.markdown("**Easy:** everyone who saw the ad vs everyone who didn't. But heavy TV watchers see more ads *and* try more new shows anyway, so the ad gets credit for their habits."
                if easy else
                f"**Honest:** each home that saw the ad is compared with homes that watched the same amount of TV and of NSTV before the campaign, but didn't see it. "
                f"Checked on shows that were never advertised: they come out at {lo:.1f}×–{hi:.1f}×, close to the 1.0× a perfect method would give.")
with c2:
    chart_card("Share of homes that watched the premiere for 5+ minutes", C.honest(easy), 280, key="h_honest")

with st.expander("How we know this: the placebo check"):
    pl = q("select outcome, round(raw_ratio, 1) raw, round(ratio, 1) honest from placebos where outcome like '%5+%'")
    pl["outcome"] = pl.outcome.str.replace("PLACEBO ", "Never advertised: ", regex=False).str.replace(" 5+", "", regex=False).str.replace(" (5+ min)", " (the promoted show)", regex=False)
    st.dataframe(pl.rename(columns={"outcome": "Show", "raw": "Easy answer (×)", "honest": "Honest answer (×)"}), hide_index=True, width="stretch")

f = q("select * from funnel where view = 'Everyone' order by step")
c1, c2 = st.columns(2)
with c1:
    chart_card(f"{f.homes.iloc[-1]:,} of them came back for episode 2", C.funnel(), 260, key="h_funnel")
with c2:
    chart_card("Homes per episode: blue = watched 5+ minutes, grey = anyone who tuned in", C.episodes(), 260, key="h_eps")
chart_card("Of homes that saw the ad in each show, the share that then really watched", C.placement(), 360, key="h_place")

s = q("select * from story")
s["t_et"] = pd.to_datetime(s.t_et.str.slice(0, 19))
ads, nh = s[s.kind == "ad"], s[(s.kind == "content") & (s.what == "Night Harbor")]
other = s[(s.kind == "content") & (s.what != "Night Harbor")]
with st.expander(f"See one home's story: {len(ads)} ad{'s' if len(ads) != 1 else ''}, then it watched the premiere on {nh.t_et.min():%b %d}"):
    fig = go.Figure()
    fig.add_scatter(x=other.t_et, y=["Other TV"] * len(other), mode="markers", marker=dict(color=Z300, size=7), text=other.what, hovertemplate="%{x|%b %d %H:%M} · %{text}<extra></extra>")
    fig.add_scatter(x=ads.t_et, y=["Saw an ad"] * len(ads), mode="markers", marker=dict(color="#A5B4FC", size=11, symbol="diamond"), hovertemplate="%{x|%b %d %H:%M} · Night Harbor ad<extra></extra>")
    fig.add_scatter(x=nh.t_et, y=["Watched"] * len(nh), mode="markers", marker=dict(color=BLUE, size=12), hovertemplate="%{x|%b %d %H:%M} · Night Harbor<extra></extra>")
    fig.add_vline(x=pd.Timestamp("2025-06-10 21:00").timestamp() * 1000, line_dash="dash", line_color="#A1A1AA")
    fig.update_layout(showlegend=False); fig.update_yaxes(title=None, categoryorder="array", categoryarray=["Other TV", "Saw an ad", "Watched"])
    st.plotly_chart(style(fig, 220), width="stretch", config={"displayModeBar": False})
    trust_label("High", 1, "one synthetic household from the demo panel.")

next_step(2)
