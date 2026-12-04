"""Overview: one headline, three numbers, the audience web and three actions. Everything else is one click away."""
import streamlit as st
from common.ui import setup, tiles, chart_card, kpis, q
from common import charts as C, store, effects

setup()
try:
    k = kpis()
except Exception:
    st.error("The app data isn't built yet. Run `python start.py` first.")
    st.stop()

s = q("select * from race_scores").set_index("model")
ac = q("select * from ad_context where \"show\" not like '(unknown%' order by tune5 desc")
lead = q("select * from spider where title like '%(lead-in%'").iloc[0]
rv = q("select * from river")
lead_share = 100 * rv[rv.source.str.contains("first")].homes.sum() / rv[rv.target == "Episode 1"].homes.sum()
x_fans = s.loc["Shows watched", "top10_capture"] / s.loc["Demographics", "top10_capture"]

st.markdown(f'<div class="hd"><div class="stepno">Night Harbor · premiere campaign on NSTV <span class="badge">Demo data</span></div>'
            f'<div class="tb-title" style="font-size:34px!important;max-width:900px">{k["ep1_any"]:,} homes “watched” the premiere. Only {k["ep1_real"]:,} really did, '
            f'and the ads worked less than it looks.</div><div class="tb-sub">Viewproof checks TV data for traps before anyone makes a decision on it, '
            f'then shows the honest answer and where to find the next viewers.</div></div>', unsafe_allow_html=True)
st.page_link("views/1_Understand.py", label="Start here: see what's wrong with the data", icon=":material/arrow_forward:")

tiles([(f"{k['ep1_under_1min_pct']:.0f}%", "of “viewers” left within a minute", "bad"),
       (f"{k['matched_ratio_real']:.1f}×", f"real effect of the ads, not the {k['raw_ratio_real']:.1f}× it seems", "good"),
       (f"{x_fans:.0f}×", "more future fans found by targeting shows, not demographics", "good")])

c1, c2 = st.columns([1.4, 1])
with c1:
    chart_card("The 6 shows its audience watches most, compared with an average home. Bigger dot = stronger link.", C.web("Night Harbor", 6), 420, key="d_web")
with c2:
    with st.container(border=True):
        st.markdown('<div class="take">What to do next</div>', unsafe_allow_html=True)
        todo = [
            ("Advertise in the lead-in show", f"{lead_share:.0f}% of real viewers came straight from Quiz Night Live, and fans were {lead.lift:.1f}× more likely than average to watch it."),
            (f"Move budget to {ac.show.iloc[0]}", f"Ads there turned {C.pct(ac.tune5.iloc[0])} of viewers into real viewers, vs {C.pct(ac.tune5.iloc[-1])} in {ac.show.iloc[-1]}."),
            ("Target by shows, not demographics", f"It finds {x_fans:.0f}× more future fans in the same number of homes."),
        ]
        st.markdown("".join(f'<div class="todo"><div class="n">{i}</div><div><div class="t">{t}</div><div class="d">{d}</div></div></div>'
                            for i, (t, d) in enumerate(todo, 1)), unsafe_allow_html=True)
        st.page_link("views/7_Web.py", label="Plan the next ads", icon=":material/arrow_forward:")

items = store.list_datasets()
if items:
    st.markdown('<div class="take" style="font-size:19px;margin-top:.6rem">Your data</div>', unsafe_allow_html=True)
    cols = st.columns(min(len(items), 2))
    for i, it in enumerate(items[-2:]):
        with cols[i].container(border=True):
            st.markdown(f'<div class="take">{it["name"]}</div><div class="cinsight">{it["kind"]} · {it["rows"]:,} rows · added {it["added_at"]}</div>', unsafe_allow_html=True)
            effects.render(it, key=f"dash{i}", compact=True)
