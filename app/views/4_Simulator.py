import plotly.graph_objects as go, streamlit as st
from common.ui import setup, dash_header, headline, trust_label, style, q, BLUE, GREY

setup()
dash_header("Planner", "Where should the next ad run? Pick shows and reach; estimates use what each show really delivered.")

ac = q("select * from ad_context where \"show\" not like '(unknown%' order by tune5 desc")
avg = (ac.tune5 * ac.hh).sum() / ac.hh.sum()
from common import store
_up = [d for d in store.list_datasets() if "show" in (d.get("columns") or [])]
if _up and not st.session_state.get("schedule_shows"):
    st.session_state["schedule_shows"] = list(dict.fromkeys(store.load(_up[-1])["show"].dropna()))
default = st.session_state.get("schedule_shows") or list(ac.show.head(3))
default = [s for s in default if s in set(ac.show)] or list(ac.show.head(3))
if st.session_state.get("schedule_shows"):
    st.success("Using the shows from the file you added on the **Add data** page.")

shows = st.multiselect("Shows to advertise on", list(ac.show), default=default)
reach = st.slider("Homes reached per show", 500, 20000, 5000, step=500)
if not shows:
    st.stop()
sel = ac[ac.show.isin(shows)].copy()
sel["est"] = sel.tune5 / 100 * reach
total, same_avg = sel.est.sum(), avg / 100 * reach * len(sel)

headline(f"Estimated <b>{total:,.0f}</b> new real viewers, vs {same_avg:,.0f} if the same ads ran on an average show ({total / same_avg:.1f}×).")
fig = go.Figure(go.Bar(x=sel.show, y=sel.est, marker_color=BLUE, text=[f"{v:,.0f}" for v in sel.est], textposition="outside"))
fig.add_hline(y=avg / 100 * reach, line_dash="dot", line_color=GREY, annotation_text="average show")
fig.update_yaxes(title="Estimated real viewers (5+ min)"); fig.update_xaxes(title=None)
st.plotly_chart(style(fig, 420), width="stretch")
trust_label("Medium", int(sel.hh.sum()), "an estimate from past results for Night Harbor. Part of each show's result comes from who watches it, and small groups (under 300 homes) are less reliable.")
