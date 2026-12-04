"""What an approved upload adds to the analysis: shown on Add data and on the Dashboard."""
import pandas as pd, plotly.graph_objects as go, streamlit as st
from common.ui import q, kpi_row, style, BLUE, RED
from common import store


def what_changed(item):
    """Plain-language list of what this upload changed in the app."""
    cols, kind = set(item.get("columns") or []), item["kind"]
    out = [f"Saved as a data source ({item['rows']:,} rows), listed in the sidebar under **Data sources**."]
    if "show" in cols:
        out.append("**Step 3 (Plan the next ads)** now starts with the shows from this file.")
        out.append("The **overview** shows a new card: your plan vs what really worked.")
        if "cost" in cols and "impressions" in cols:
            out.append("Cost per real viewer is now calculated for every show in your plan.")
    if "household_id" in cols and kind not in ("Viewing data", "Large table"):
        out.append("The **overview** shows a new card: how many of your households saw the ad and really watched.")
    if kind == "Viewing data":
        out.append("The **overview** shows a health check of your viewing data next to the panel's.")
    return out


def render(item, key, compact=False):
    df = store.load(item)
    cols = set(df.columns)
    if "show" in cols:
        ac = q("select \"show\", tune5, hh from ad_context")
        j = df.merge(ac, on="show", how="left")
        agg = {"tune5": ("tune5", "first")}
        if "impressions" in j:
            agg["imps"] = ("impressions", "sum")
        if "cost" in j:
            agg["cost"] = ("cost", "sum")
        g = j.dropna(subset=["tune5"]).groupby("show").agg(**agg).reset_index().sort_values("tune5")
        if len(g):
            best, worst = g.iloc[-1], g.iloc[0]
            st.markdown(f"<div class='cinsight'>Your plan vs what worked: <b>{best['show']}</b> turned {best.tune5:.1f}% of ad viewers into real viewers; "
                        f"<b>{worst['show']}</b> only {worst.tune5:.1f}%.</div>", unsafe_allow_html=True)
            fig = go.Figure(go.Bar(x=g.tune5, y=g["show"], orientation="h", marker_color=[RED] + ["#D4D4D8"] * (len(g) - 2) + [BLUE] if len(g) > 1 else [BLUE],
                                   text=[f"{v:.1f}%" for v in g.tune5], textposition="outside", cliponaxis=False))
            fig.update_xaxes(title="% of ad viewers who really watched", showgrid=False)
            st.plotly_chart(style(fig, 60 + 34 * len(g)), width="stretch", config={"displayModeBar": False}, key=f"{key}_c")
            if not compact and "imps" in g and "cost" in g:
                g["est"] = g.imps.astype(float) * 1000 * g.tune5 / 100
                g["cpv"] = g.cost.astype(float) / g.est
                t = g[["show", "tune5", "imps", "est", "cost", "cpv"]].rename(columns={"show": "Show", "tune5": "% real viewers", "imps": "Impressions (000)",
                                                                                       "est": "Est. real viewers", "cost": "Cost ($)", "cpv": "Cost per real viewer ($)"})
                st.dataframe(t.round(2), hide_index=True, width="stretch")
        else:
            st.caption("None of the shows in this file have past results yet.")
    elif "household_id" in cols and item["kind"] not in ("Viewing data", "Large table"):
        hhs = q("select * from households")
        m = df.merge(hhs, on="household_id", how="left")
        found = m.tuned_in.notna().mean() * 100
        kpi_row([("Matched to panel homes", f"{found:.0f}%", f"{int(m.tuned_in.notna().sum())} of {len(m)}", "good"),
                 ("Saw a Night Harbor ad", f"{100 * m.saw_ad.fillna(False).astype(bool).mean():.0f}%", f"panel {100 * hhs.saw_ad.mean():.0f}%", ""),
                 ("Really watched", f"{100 * m.tuned_in_5min.fillna(False).astype(bool).mean():.0f}%", f"panel {100 * hhs.tuned_in_5min.mean():.1f}%", "good")])
    elif item.get("summary"):
        s = item["summary"]
        kpi_row([("Rows", f"{s['n']:,}", "uploaded", ""), ("Households", f"{s['homes']:,}", "", ""),
                 ("Records under 1 min", f"{s['under_1min']:.0f}%", "panel: same check", "bad"),
                 ("Ad rows", f"{s['ad_rows']:,}", "kept separate", "")])
    else:
        st.dataframe(df.head(20), hide_index=True, width="stretch")
