import streamlit as st
from common.ui import setup, dash_header, chart_card, kpis, q
from common import charts as C, ai

setup()
k = kpis()
dash_header("Ask a question", "Type any question about the campaign, or pick a ready-made one with a chart.")

# ------------------------------------------------------------------ AI question box
with st.container(border=True):
    st.markdown('<div class="ctitle">Ask Claude</div><div class="cinsight">Claude answers from the campaign numbers only (a short summary, never the raw household data). Every question is logged.</div>', unsafe_allow_html=True)
    who_ready = {"api": "Connected: Claude API key", "claude-code": "Connected: Claude Code on this laptop", "none": "Not connected"}[ai.backend()]
    st.markdown(f"<span class='pill'>● {who_ready}</span>", unsafe_allow_html=True)
    with st.form("askform", border=False):
        question = st.text_input("Your question", placeholder="e.g. Which age group watched the most? Where should we put the next ad?", label_visibility="collapsed")
        go_ = st.form_submit_button("Ask Claude", type="primary", icon=":material/auto_awesome:")
    if go_ and question.strip():
        with st.spinner("Claude is reading the numbers…"):
            try:
                st.session_state["ai_answer"] = (question, *ai.ask(question))
            except Exception as e:
                st.error(f"Couldn't reach Claude: {e}")
    if st.session_state.get("ai_answer"):
        qq, ans, who = st.session_state["ai_answer"]
        st.markdown(f"**Q: {qq}**")
        st.markdown(ans)
        st.caption(f"Answered by {who}. AI answer based on the campaign numbers; check the charts before acting on it.")
        with st.expander("The numbers Claude was given"):
            st.json(ai.facts(), expanded=False)

st.markdown('<div class="ctitle" style="margin-top:.6rem">Ready-made questions</div>', unsafe_allow_html=True)

_ac = q("select * from ad_context where \"show\" not like '(unknown%' order by tune5 desc")
_sp = q("select * from spider order by lift desc")
_rs = q("select * from race_scores").set_index("model")
_ep = q("select * from episodes order by ep")
_ep_ch = 100 * (_ep.real_homes.iloc[-1] / _ep.real_homes.iloc[0] - 1)
_hm = q("select * from heatmap").sort_values("total_h", ascending=False).iloc[0]
_days = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
_others = [t for t in _sp.title if "(lead-in" not in t][:2]
QUESTIONS = {
    "How many people really watched Night Harbor?": (C.funnel, f"**{k['ep1_real']:,} homes** watched 5+ minutes of episode 1. Another {k['ep1_any'] - k['ep1_real']:,} only flipped past."),
    "Did the ads actually work?": (lambda: C.honest(False), f"**Yes, but modestly: about {k['matched_ratio_real']:.1f}×**, once you compare homes with the same viewing habits. The easy comparison says {k['raw_ratio_real']:.0f}×."),
    "Which shows should we advertise on next?": (C.placement, f"**{', '.join(_ac.show.head(2))} and {_ac.show.iloc[2]}** turned the most ad viewers into real viewers. {_ac.show.iloc[-1]} turned the fewest."),
    "Where did the audience come from?": (C.spider, f"**Quiz Night Live**, the show right before it on NSTV, is the strongest link ({_sp.lift.iloc[0]:.0f}× more likely), followed by crime shows like {_others[0]} and {_others[1]}."),
    "Do demographics or shows predict viewers better?": (C.race, f"**Shows watched**: they find about {_rs.loc['Shows watched', 'top10_capture']:.0f}% of future fans in the top 10% of homes. Demographics find about {_rs.loc['Demographics', 'top10_capture']:.0f}%."),
    "Is the show holding its audience?": (C.episodes, f"**{'Yes' if _ep_ch > -10 else 'Partly'}.** Real viewers went from {_ep.real_homes.iloc[0]:,} in episode 1 to {_ep.real_homes.iloc[-1]:,} in episode 3, while the flippers dropped away."),
    "Who did the ads miss?": (C.missed, "**App-only homes.** They rarely saw an ad but still make up a real share of the audience."),
    "When should we reach people?": (C.heatmap, f"**Prime time.** The single busiest hour is {_days[int(_hm.dow)]} at {int(_hm.hour_et)}:00 ET."),
}
q_sel = st.selectbox("Pick a question", list(QUESTIONS), index=0)
builder, answer = QUESTIONS[q_sel]
st.markdown(f"### {answer}")
chart_card(q_sel, builder(), 380, key="ask_chart")
st.caption("Ready-made answers come from tested queries, no AI involved.")
