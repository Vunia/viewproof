import streamlit as st
from common.ui import setup, dash_header, chart_card
from common import charts as C

setup()
dash_header("Audience web", "Pick a show to see which other shows its audience comes from. The closer and thicker the line, the stronger the link.")
c1, c2 = st.columns([2, 1])
show = c1.selectbox("Show", C.web_options(), index=0)
n = c2.slider("Shows in the web", 6, 14, 10)
chart_card(f"Where {show}'s audience comes from", C.web(show, n), 640, key="web_main")
d, base, desc = C.web_data(show)
d = d[d.pct_of_fans >= 10].sort_values("lift", ascending=False).head(n)
with st.expander("The numbers behind the web"):
    t = d[["other", "other_network", "pct_of_fans", "pct_of_all", "lift"]].rename(columns={
        "other": "Show", "other_network": "Network", "pct_of_fans": "% of the audience watched it", "pct_of_all": "% of all homes", "lift": "× more likely"})
    st.dataframe(t.round(1), hide_index=True, width="stretch")
st.caption("How to use it: buy ads on the shows in the web. Their viewers are the most likely to watch your show. For Night Harbor, only viewing before the premiere counts.")
