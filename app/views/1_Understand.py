import plotly.express as px, plotly.graph_objects as go, streamlit as st
from common.ui import setup, dash_header, kpi_row, stats, section, card, headline, trust_label, style, kpis, q, BLUE, CORAL, SKY, NAVY

setup()
k = kpis()
flags = q("select * from household_flags").iloc[0]
tx = q("select * from traps_extra").iloc[0]
_apps = q("select * from basics_apps")
unknown_pct = 100 * _apps[_apps.app == "Unknown"].hours.sum() / _apps.hours.sum()

dash_header("Data health", "8 traps found. Check them before you trust a number.")
kpi_row([
    ("Homes in the panel", f"{k['homes_total']:,}", "April–June 2025", ""),
    ("Homes with viewing", f"{k['homes_viewing']:,}", f"{k['homes_no_viewing']:,} with none", "bad"),
    ("Flippers", f"{k['ep1_under_1min_pct']:.0f}%", "of Night Harbor viewers, under 1 min", "bad"),
    ("Odd households", f"{int(flags.size_10_plus):,}", "10+ people listed", "bad"),
    ("Traps found", "8", "4 fixed, 4 flagged", "good"),
])

# ------------------------------------------------------------------ traps
section("01", "Traps in this data", "What a normal dashboard would repeat without warning you.")
traps = [
    ("High impact", "Flippers counted as viewers", f"{k['ep1_under_1min_pct']:.0f}% of Night Harbor \"viewers\" watched under 1 minute. Half of all records are {int(tx.median_record_s)} seconds or less."),
    ("High impact", "Heavy viewers see more ads", f"Homes that saw the ad already watched {k['ex_pre_hours_ratio']:.0f}× more TV before any ad aired, so ads look stronger than they are."),
    ("Fixed", "Missing episode labels", "Episodes 2 and 3 of Night Harbor had no episode number. Matched by title and air date."),
    ("Fixed", "\"Unknown\" app", f"{unknown_pct:.0f}% of app viewing has no app name. Kept as unknown, with a guessed likely app and confidence (see section below)."),
    ("Caution", "Too little viewing", "The typical home shows minutes of TV a day; real US homes watch hours. Treat totals as a sample."),
    ("Caution", "Homes with no viewing", f"{k['homes_no_viewing']:,} homes have no viewing at all, but look like everyone else."),
    ("Flagged", "Odd household sizes", f"{int(flags.size_10_plus):,} homes list 10 or more people. Flagged, not changed."),
    ("Fixed", "Times stored in UTC", "Every timestamp is in UTC, so prime time looks like 1am. Converted to Eastern time before any chart."),
]
for row in range(2):
    cols = st.columns(4)
    for col, (tag, t, why) in zip(cols, traps[row * 4:(row + 1) * 4]):
        col.markdown(card(tag, t, why), unsafe_allow_html=True)
    st.write("")

# ------------------------------------------------------------------ viewer rule
section("02", "What counts as a viewer?", f"One rule changes the answer by {k['ep1_any'] / k['ep1_real']:.0f}×. Viewproof always shows which rule it used.")
with st.container(border=True):
    c1, c2 = st.columns([1, 2])
    rule = c1.segmented_control("Rule", ["Any viewing", "5+ minutes"], default="5+ minutes", label_visibility="collapsed")
    n = k["ep1_any"] if rule == "Any viewing" else k["ep1_real"]
    c1.markdown(f'<div class="stat" style="border:none;padding:6px 0"><div class="v" style="font-size:3rem">{n:,}</div>'
                f'<div class="l">homes watched Night Harbor ep 1</div><div class="c">rule: {rule or "5+ minutes"}</div></div>', unsafe_allow_html=True)
    fig = go.Figure(go.Bar(x=[k["ep1_any"], k["ep1_real"]], y=["Any viewing", "5+ minutes"], orientation="h",
                           marker_color=[SKY if rule == "5+ minutes" else BLUE, BLUE if rule != "Any viewing" else SKY],
                           text=[f"{k['ep1_any']:,}", f"{k['ep1_real']:,}"], textposition="outside"))
    fig.update_xaxes(visible=False); fig.update_yaxes(autorange="reversed")
    c2.plotly_chart(style(fig, 200), width="stretch", config={"displayModeBar": False})
trust_label("High", int(k["homes_viewing"]), "the panel is a sample of US homes; viewing outside panel TVs isn't counted.")

# ------------------------------------------------------------------ who
section("03", "Who the homes are", "Demographics stay in the analysis: we use them to compare groups.")
demo = q("select * from basics_demo")
dims = list(dict.fromkeys(demo.dimension))
for i in range(0, len(dims), 2):
    cols = st.columns(2)
    for col, dim in zip(cols, dims[i:i + 2]):
        dd = demo[demo.dimension == dim]
        fig = px.bar(dd, x="group", y="homes", color_discrete_sequence=[NAVY if i % 4 == 0 else BLUE], text_auto=",.0f")
        fig.update_traces(textposition="outside", cliponaxis=False)
        fig.update_xaxes(title=None, type="category"); fig.update_yaxes(title=None, showticklabels=False, showgrid=False)
        with col.container(border=True):
            st.markdown(f"**{dim}**")
            st.plotly_chart(style(fig, 250), width="stretch", config={"displayModeBar": False})
trust_label("Medium", int(k["homes_total"]), f"some household sizes look unrealistic ({int(flags.size_10_plus):,} homes with 10+ people).")

# ------------------------------------------------------------------ how
hrs = q("select * from basics_hours")
tot_lin, tot_str = hrs.linear_hours.sum(), hrs.streaming_hours.sum()
section("04", "How they watch", f"{100 * tot_lin / (tot_lin + tot_str):.0f}% of viewing is regular TV, {100 * tot_str / (tot_lin + tot_str):.0f}% is apps. Prime time is the peak.")
with st.container(border=True):
    fig = go.Figure()
    fig.add_bar(x=hrs.hour_et, y=hrs.linear_hours, name="Regular TV", marker_color=NAVY)
    fig.add_bar(x=hrs.hour_et, y=hrs.streaming_hours, name="Apps", marker_color=CORAL)
    fig.update_layout(barmode="stack", title="Hours watched by hour of day (Eastern time)")
    fig.update_xaxes(dtick=2, title=None); fig.update_yaxes(title=None)
    st.plotly_chart(style(fig, 360), width="stretch", config={"displayModeBar": False})
c1, c2 = st.columns(2)
mins = q("select * from basics_minutes")
fig = px.bar(mins, x="minutes_per_day", y="homes", color_discrete_sequence=[BLUE], text_auto=",.0f")
fig.update_traces(textposition="outside", cliponaxis=False)
fig.update_xaxes(title="Minutes of TV per day", type="category"); fig.update_yaxes(title=None, showticklabels=False, showgrid=False)
with c1.container(border=True):
    st.markdown("**Minutes of TV per day, per home**")
    st.plotly_chart(style(fig, 300), width="stretch", config={"displayModeBar": False})
apps = q("select * from basics_apps").sort_values("hours")
apps["app"] = apps.app.replace({"Unknown": "No app name (Unknown)"})
fig = px.bar(apps, x="hours", y="app", orientation="h")
fig.update_traces(marker_color=["#D4D4D8" if a.startswith("No app name") else BLUE for a in apps.app])
fig.update_yaxes(title=None); fig.update_xaxes(title="Hours")
with c2.container(border=True):
    st.markdown("<div class='ctitle'>Top streaming apps</div><div class='cinsight'>Grey = records with no app name. See the guess below.</div>", unsafe_allow_html=True)
    st.plotly_chart(style(fig, 300), width="stretch", config={"displayModeBar": False})
trust_label("Medium", int(k["homes_viewing"]), f"times converted from UTC to Eastern; {flags.stream_only_pct:.0f}% of homes are almost app-only, {flags.linear_only_pct:.0f}% almost regular-TV-only.")

# ------------------------------------------------------------------ guessing the "Unknown" app
ug = q("select * from unknown_guess")
ut = q("select * from unknown_guess_test").set_index("conf")
ua = q("select * from unknown_guess_apps")
order = ["High", "Medium", "Low", "No guess"]
ug = ug.set_index("conf").reindex(order).fillna(0)
tot = ug.hrs.sum()
section("05", "Guessing the \"Unknown\" app", "For each unknown record we guess the home's most-used app that carries that show. The original stays \"Unknown\"; the guess is shown next to it with a confidence label.")
c1, c2 = st.columns([1.3, 1])
with c1.container(border=True):
    hi = ug.loc["High", "hrs"] / tot * 100
    st.markdown(f"<div class='ctitle'>How much of the unknown viewing we can guess</div><div class='cinsight'>"
                f"<b>{hi:.0f}%</b> of unknown app hours can be guessed with high confidence (right {ut.loc['High','pct_correct']:.0f}% of the time in our test). "
                f"Low-confidence guesses are close to a coin flip, so treat them as unknown.</div>", unsafe_allow_html=True)
    colors = {"High": BLUE, "Medium": "#A5B4FC", "Low": "#E4E4E7", "No guess": "#F4F4F5"}
    fig = go.Figure()
    for c in order:
        acc = f" · right {ut.loc[c,'pct_correct']:.0f}% in test" if c in ut.index else ""
        fig.add_bar(y=["Unknown app hours"], x=[ug.loc[c, "hrs"] / tot * 100], name=f"{c}{acc}", orientation="h", marker_color=colors[c],
                    text=[f"{ug.loc[c, 'hrs'] / tot * 100:.0f}%"], textposition="inside")
    fig.update_layout(barmode="stack", legend=dict(orientation="h", y=-0.4))
    fig.update_xaxes(visible=False); fig.update_yaxes(visible=False)
    st.plotly_chart(style(fig, 150), width="stretch", config={"displayModeBar": False})
    t = ut.reindex(["High", "Medium", "Low"]).reset_index()
    t.columns = ["Confidence", "Guess right in test (%)", "Records tested"]
    t["When"] = ["Home uses one app 90%+ of the time", "60–90% one app", "Home spreads across many apps"]
    st.dataframe(t[["Confidence", "When", "Guess right in test (%)", "Records tested"]], hide_index=True, width="stretch")
with c2.container(border=True):
    top = ua[ua.conf == "High"].sort_values("hrs", ascending=False).head(8).sort_values("hrs")
    st.markdown("<div class='ctitle'>Most likely apps (high confidence)</div><div class='cinsight'>Where the confident guesses point.</div>", unsafe_allow_html=True)
    fig = px.bar(top, x="hrs", y="app", orientation="h", color_discrete_sequence=[BLUE])
    fig.update_yaxes(title=None); fig.update_xaxes(title="Hours")
    st.plotly_chart(style(fig, 300), width="stretch", config={"displayModeBar": False})
trust_label("Medium", int(ug.homes.sum()), "a guess, not a fact: tested by hiding the app on records where we know it. The test is slightly optimistic because the record itself counts toward the home's habits. Main findings don't use app names, so they don't change.")
