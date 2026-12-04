import streamlit as st
from common.ui import setup, dash_header, kpi_row, chart_card, kpis, q
from common import charts as C, store, effects

setup()
try:
    k = kpis()
except Exception:
    st.error("The app data isn't built yet. Run `python app/prep.py` first.")
    st.stop()

rule = st.session_state.get("rule") or "5+ minutes"
viewers = k["ep1_real"] if rule == "5+ minutes" else k["ep1_any"]
s = q("select * from race_scores").set_index("model")
ac = q("select * from ad_context where \"show\" not like '(unknown%' order by tune5 desc")
lead = q("select * from spider where title like '%(lead-in%'").iloc[0]
rv = q("select * from river")
lead_share = 100 * rv[rv.source.str.contains("first")].homes.sum() / rv[rv.target == "Episode 1"].homes.sum()

dash_header("Night Harbor · campaign overview", f"{k['ep1_any']:,} homes tuned in. Only {k['ep1_real']:,} really watched. Here's what to do about it.")
kpi_row([
    ("Viewers of episode 1", f"{viewers:,}", f"counting {rule}", "" if rule == "5+ minutes" else "bad"),
    ("Flippers", f"{k['ep1_under_1min_pct']:.0f}%", "watched under 1 minute", "bad"),
    ("Honest ad effect", f"{k['matched_ratio_real']:.1f}×", f"not the {k['raw_ratio_real']:.0f}× it seems", "good"),
    ("Fans found in top 10%", f"{s.loc['Shows watched', 'top10_capture']:.0f}%", f"by shows · {s.loc['Demographics', 'top10_capture']:.0f}% by demographics", "good"),
])

c1, c2 = st.columns([1.65, 1])
with c1:
    chart_card("Audience web: where Night Harbor's viewers come from", C.web("Night Harbor", 10), 520, key="d_web")
with c2:
    with st.container(border=True):
        st.markdown('<div class="ctitle">What to do next</div><div class="cinsight">Three actions, straight from the data.</div>', unsafe_allow_html=True)
        todo = [
            ("Advertise in the lead-in", f"{lead_share:.0f}% of real viewers came straight from Quiz Night Live. Fans were {lead.lift:.0f}× more likely than average to watch it."),
            (f"Move budget to {ac.show.iloc[0]}", f"Ads there turned {ac.tune5.iloc[0]:.1f}% of viewers into real viewers, vs {ac.tune5.iloc[-1]:.1f}% on {ac.show.iloc[-1]}."),
            ("Target by shows, not demographics", f"Show-based targeting finds {s.loc['Shows watched', 'top10_capture']:.0f}% of future fans in the top 10% of homes."),
        ]
        st.markdown("".join(f'<div class="todo"><div class="n">{i}</div><div><div class="t">{t}</div><div class="d">{d}</div></div></div>'
                            for i, (t, d) in enumerate(todo, 1)), unsafe_allow_html=True)
        st.page_link("views/4_Simulator.py", label="Plan the next ads", icon=":material/arrow_forward:")
        st.page_link("views/7_Web.py", label="Explore the web for any show", icon=":material/arrow_forward:")

c1, c2 = st.columns(2)
with c1:
    chart_card("Viewer funnel", C.funnel(), 330, key="d_funnel")
with c2:
    chart_card("Where the ad worked best", C.placement(), 330, key="d_place")

items = store.list_datasets()
if items:
    st.markdown('<div class="ctitle" style="font-size:1.2rem;margin-top:.6rem">Your data</div>', unsafe_allow_html=True)
    cols = st.columns(min(len(items), 2))
    for i, it in enumerate(items[-2:]):
        with cols[i].container(border=True):
            st.markdown(f'<div class="ctitle">{it["name"]}</div><div class="cinsight">{it["kind"]} · {it["rows"]:,} rows · added {it["added_at"]}</div>', unsafe_allow_html=True)
            effects.render(it, key=f"dash{i}", compact=True)
else:
    st.caption("No uploaded data yet. Add a media plan or a customer list on **Add data** and it will show up here.")
