"""Step 3: where the next fans are. Shows vs demographics, the audience web for any show, and the ad planner."""
import plotly.graph_objects as go, streamlit as st
from common.ui import setup, step_header, next_step, chart_card, trust_label, style, q, BLUE
from common import charts as C, store

setup()
step_header(3, "Find the next viewers by what people watch, not who they are",
            "A show's audience leaves a trail in what else it watches. Follow it to plan the next ads.")
s = q("select * from race_scores").set_index("model")
chart_card(f"If you target the 10% of homes the model likes most, you reach {s.loc['Shows watched', 'top10_capture']:.0f}% of future fans using shows watched, "
           f"{s.loc['Demographics', 'top10_capture']:.0f}% using age, income and family", C.race(), 340, key="f_race")

st.markdown('<div class="take" style="font-size:19px;margin-top:1rem">Where an audience comes from</div>', unsafe_allow_html=True)
show = st.columns([1, 2])[0].selectbox("Pick any show", C.web_options(), index=0)
fig, takeaway, (conf, n, cav) = C.web(show, 6)
with st.container(border=True):
    st.markdown(f'<div class="take">{takeaway}</div><div class="cinsight">The 6 shows its audience watches most, compared with an average home. Bigger dot = stronger link.</div>',
                unsafe_allow_html=True)
    c1, c2 = st.columns([1.2, 1], vertical_alignment="center")
    c1.plotly_chart(style(fig, 420), width="stretch", config={"displayModeBar": False}, key="f_web")
    c2.markdown(C.web_rank_html(show, 6), unsafe_allow_html=True)
    trust_label(conf, n, cav)

# ------------------------------------------------------------------ planner
st.markdown('<div class="take" style="font-size:19px;margin-top:1rem">Plan the next ads</div>', unsafe_allow_html=True)
ac = q("select * from ad_context where \"show\" not like '(unknown%' order by tune5 desc")
avg = (ac.tune5 * ac.hh).sum() / ac.hh.sum()
up = [d for d in store.list_datasets() if "show" in (d.get("columns") or [])]
if up and not st.session_state.get("schedule_shows"):
    st.session_state["schedule_shows"] = list(dict.fromkeys(store.load(up[-1])["show"].dropna()))
default = [x for x in (st.session_state.get("schedule_shows") or []) if x in set(ac.show)] or list(ac.show.head(3))
with st.container(border=True):
    if st.session_state.get("schedule_shows"):
        st.caption("Starting with the shows from the file you added in step 4.")
    shows = st.pills("Shows to advertise on", list(ac.show), default=default, selection_mode="multi")
    reach = st.slider("Homes reached per show", 500, 20000, 5000, step=500)
    if shows:
        sel = ac[ac.show.isin(shows)].copy()
        sel["est"] = sel.tune5 / 100 * reach
        total, same = sel.est.sum(), avg / 100 * reach * len(sel)
        st.markdown(f'<div class="take">About {total:,.0f} new real viewers, {total / same:.1f}× an average show</div>'
                    '<div class="cinsight">Estimates use what each show really delivered for Night Harbor.</div>', unsafe_allow_html=True)
        fig = go.Figure(go.Bar(x=sel.show, y=sel.est, marker_color=BLUE, text=[f"{v:,.0f}" for v in sel.est], textposition="outside", cliponaxis=False))
        fig.add_hline(y=avg / 100 * reach, line_dash="dot", line_color="#A1A1AA", annotation_text="average show")
        fig.update_yaxes(visible=False); fig.update_xaxes(type="category")
        st.plotly_chart(style(fig, 300), width="stretch", config={"displayModeBar": False})
        trust_label("Medium", int(sel.hh.sum()), "past results for one campaign; part of each show's result is who watches it.")
    else:
        st.markdown('<div class="take">Pick at least one show</div>', unsafe_allow_html=True)

chart_card("Grey = share of homes that saw an ad · Blue = share of all real viewers", C.missed(), 260, key="f_missed")
next_step(3)
