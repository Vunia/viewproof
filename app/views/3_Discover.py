import streamlit as st
from common.ui import setup, dash_header, chart_card, kpis, q
from common import charts as C

setup()
k = kpis()
dash_header("Insights", "The honest answers, with the proof behind each one.")

t = st.tabs(["Honest vs easy", "Funnel", "Where fans come from", "Find the next fans", "Where the ad worked", "Episodes", "Who the ads missed"])
with t[0]:
    mode = st.select_slider("Slide to see the honest answer", ["Easy answer", "Honest answer"], value="Easy answer")
    easy = mode == "Easy answer"
    c1, c2 = st.columns([1, 1.4])
    with c1:
        st.metric("Homes that watched episode 1", f"{k['ep1_any'] if easy else k['ep1_real']:,}",
                  "anyone, even 1 second" if easy else f"-{k['ep1_any'] - k['ep1_real']:,} flippers removed", delta_color="off" if easy else "inverse")
        st.metric("How much the ads boosted viewing", f"{k['raw_ratio_real']:.0f}×" if easy else f"{k['matched_ratio_real']:.1f}×",
                  "vs homes that didn't see it" if easy else "vs homes with the same viewing habits", delta_color="off")
    with c2:
        chart_card("Did the ads work?", C.honest(easy), 300, key="i_honest")
    if not easy:
        with st.expander("How we checked: placebo test"):
            st.write("The same method applied to shows the ads never promoted. A perfect method would give 1.0×.")
            st.dataframe(q("select outcome as \"Show\", round(ratio,2) as \"Result\" from placebos where outcome like '%5+%'"), hide_index=True, width="stretch")
with t[1]:
    view = st.segmented_control("Funnel for", ["Everyone", "Saw the ad"], default="Everyone")
    chart_card("Viewer funnel", C.funnel(view or "Everyone"), 420, key="i_funnel")
with t[2]:
    c1, c2 = st.columns([1.2, 1])
    with c1:
        chart_card("Where the fans come from", C.spider(10), 480, key="i_spider")
    with c2:
        sp = q("select title as \"Show\", network as \"Network\", round(pct_of_fans,1) as \"% of fans\", round(pct_of_all,1) as \"% of all homes\", round(lift,1) as \"× more likely\" from spider order by lift desc limit 15")
        st.dataframe(sp, hide_index=True, width="stretch", height=520)
with t[3]:
    chart_card("Find the next fans: shows vs demographics", C.race(), 440, key="i_race")
    st.caption("Where TV advertising is heading: audiences defined by what people actually watch, not by age or income. This chart tests that idea on the data.")
with t[4]:
    chart_card("Where the ad worked best", C.placement(), 460, key="i_place")
    with st.expander("Demographic groups (same homes)"):
        st.dataframe(q("select dimension as \"Dimension\", \"group\" as \"Group\", hh as \"Homes\", tune5 as \"% really watched\" from demo_tunein"), hide_index=True, width="stretch")
with t[5]:
    chart_card("Episodes", C.episodes(), 400, key="i_eps")
with t[6]:
    chart_card("Who the ads missed", C.missed(), 400, key="i_missed")
