"""Step 1: the traps. Three that change the answer, five smaller ones, and the one rule that changes the count 4×."""
import plotly.graph_objects as go, streamlit as st
from common.ui import setup, step_header, next_step, trust_label, style, kpis, q, BLUE, NAVY, Z300
from common import charts as C

setup()
k = kpis()
flags = q("select * from household_flags").iloc[0]
tx = q("select * from traps_extra").iloc[0]
apps = q("select * from basics_apps")
unknown_pct = 100 * apps[apps.app == "Unknown"].hours.sum() / apps.hours.sum()

step_header(1, "8 traps in this data. 3 of them change the answer.", "What a normal dashboard would repeat without warning you.")

big = [("Most “viewers” were flippers", f"{k['ep1_under_1min_pct']:.0f}% of homes that tuned in left within a minute. Half of all records are {int(tx.median_record_s)} seconds or less.",
        "Viewproof counts only 5+ minutes as watching."),
       ("Ads mostly reached heavy viewers", f"Homes that saw the ad already watched {k['ex_pre_hours_ratio']:.0f}× more TV ({k['ex_pre_nstv_ratio']:.0f}× more NSTV) before any ad aired.",
        "Viewproof compares homes with the same habits."),
       ("Episodes 2 and 3 had no episode number", "A simple count would say nobody watched them.", "Viewproof matches them by title and air date.")]
for col, (t, w, fix) in zip(st.columns(3), big):
    col.markdown(f'<div class="card trap"><div class="tag">Changes the answer</div><h4>{t}</h4><p>{w}</p><p class="fix">✓ {fix}</p></div>', unsafe_allow_html=True)

small = [("Fixed", "Times are stored in UTC", "so 9pm looks like 1am. Converted to Eastern time."),
         ("Fixed", f"{C.pct(unknown_pct)} of app viewing says “Unknown” app", "kept as unknown, with a guessed app and a confidence level."),
         ("Flagged", f"{k['homes_no_viewing']:,} homes have no viewing at all", "kept out of viewing totals."),
         ("Flagged", f"{int(flags.size_10_plus):,} homes list 10 or more people", "flagged, not changed."),
         ("Caution", "The typical home shows minutes of TV a day", "real homes watch hours, so treat totals as a sample.")]
with st.container(border=True):
    st.markdown('<div class="take">5 smaller traps</div>' + "".join(
        f'<div class="li"><span class="st {"ok" if s == "Fixed" else ""}">{s}</span><span><b>{t}</b>, {d}</span></div>' for s, t, d in small), unsafe_allow_html=True)

c1, c2 = st.columns([1, 1.3])
with c1.container(border=True):
    st.markdown(f'<div class="take">One rule changes the answer {k["ep1_any"] / k["ep1_real"]:.0f}×</div><div class="cinsight">Who counts as a viewer of episode 1? Try both rules.</div>',
                unsafe_allow_html=True)
    rule = st.segmented_control("Rule", ["Any viewing", "5+ minutes"], default="5+ minutes", label_visibility="collapsed") or "5+ minutes"
    n = k["ep1_any"] if rule == "Any viewing" else k["ep1_real"]
    st.markdown(f'<div style="font-size:52px;font-weight:700;letter-spacing:-2px;line-height:1.1;margin-top:8px">{n:,}</div>'
                f'<div class="cinsight">homes {"tuned in, even for a second" if rule == "Any viewing" else "watched 5+ minutes"}</div>', unsafe_allow_html=True)
with c2.container(border=True):
    fig = go.Figure(go.Bar(x=[k["ep1_any"], k["ep1_real"]], y=["Any viewing", "5+ minutes"], orientation="h",
                           marker_color=[BLUE, Z300] if rule == "Any viewing" else [Z300, BLUE],
                           text=[f"{k['ep1_any']:,}", f"{k['ep1_real']:,}"], textposition="outside", cliponaxis=False))
    fig.update_xaxes(visible=False, range=[0, 1.2 * k["ep1_any"]]); fig.update_yaxes(autorange="reversed", type="category")
    st.plotly_chart(style(fig, 200), width="stretch", config={"displayModeBar": False})
    trust_label("High", int(k["homes_viewing"]), "Viewproof always says which rule it used.")

with st.expander("How people watch in this panel"):
    hrs = q("select * from basics_hours")
    lin, stv = hrs.linear_hours.sum(), hrs.streaming_hours.sum()
    st.markdown(f'<div class="take">{100 * lin / (lin + stv):.0f}% regular TV, {100 * stv / (lin + stv):.0f}% apps; prime time is the peak</div>'
                '<div class="cinsight">Hours watched by hour of day, Eastern time. Dark = regular TV, blue = apps</div>', unsafe_allow_html=True)
    fig = go.Figure()
    fig.add_bar(x=[f"{h}:00" for h in hrs.hour_et], y=hrs.linear_hours, name="Regular TV", marker_color="#3F3F46")
    fig.add_bar(x=[f"{h}:00" for h in hrs.hour_et], y=hrs.streaming_hours, name="Apps", marker_color="#A5B4FC")
    fig.update_layout(barmode="stack", showlegend=False); fig.update_yaxes(visible=False); fig.update_xaxes(type="category")
    st.plotly_chart(style(fig, 260), width="stretch", config={"displayModeBar": False})
    trust_label("Medium", int(k["homes_viewing"]), "times converted from UTC to Eastern.")

next_step(1)
