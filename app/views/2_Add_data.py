import os, pandas as pd, plotly.graph_objects as go, streamlit as st
from common.ui import setup, step_header, next_step, kpi_row, section, card, trust_label, style, q, NAVY, BLUE, CORAL, SKY
from common import ingest as I, store, effects

setup()
step_header(4, "Drop in a messy file. Viewproof cleans it and links it.", "Media plans, ad schedules or customer lists, the way people really write them. Rules only, no guesswork, and nothing is added until you approve.")

HERE = os.path.dirname(__file__)
SAMPLES = {
    "Media plan": "media_plan_messy.csv",
    "Households": "client_households_messy.csv",
    "Ad schedule": "ad_schedule_messy.txt",
}
BADGE = {"Confirmed": "🟢 Confirmed", "Probable": "🟡 Probable", "Unknown: check": "🟠 Check", "Not linked": "⚪ Not linked",
         "Incompatible: no match": "🔴 No match"}

# ------------------------------------------------------------------ 1. choose files
section("01", "Choose files", "CSV, CSV.GZ, Parquet, Excel or text. Pick several parts of the same data at once (e.g. all files in a folder).")
with st.container(border=True):
    c1, c2 = st.columns([1.3, 1])
    ups = c1.file_uploader("Upload your files", type=["csv", "gz", "parquet", "xlsx", "xls", "txt", "log", "tsv"],
                           accept_multiple_files=True, label_visibility="collapsed")
    with c2:
        st.markdown("<div class='ctitle'>Or use a demo file</div>", unsafe_allow_html=True)
        b = st.columns(3)
        for col, (label, fname) in zip(b, SAMPLES.items()):
            if col.button(label, width="stretch"):
                st.session_state["files"] = [(fname, open(os.path.join(HERE, "..", "..", "sample_messy", fname), "rb").read())]
    if ups:
        st.session_state["files"] = [(u.name, u.getvalue()) for u in ups]

files = st.session_state.get("files")
if not files:
    st.info("Upload files or pick a demo file to start. Tip: inside a folder, press Ctrl+A to select every file.")
else:
    key = tuple((n, len(b)) for n, b in files)
    name = files[0][0] if len(files) == 1 else f"{len(files)} files ({files[0][0]} …)"
    is_text = len(files) == 1 and files[0][0].lower().endswith((".txt", ".log"))
    raw = files[0][1]
    big = None
    if not is_text:
        if st.session_state.get("loaded_key") != key:
            with st.spinner(f"Reading {len(files)} file(s)…"):
                try:
                    st.session_state["loaded"] = I.load_files(files)
                    st.session_state["loaded_key"] = key
                except Exception as e:
                    st.error(f"Couldn't read these files: {e}")
                    st.stop()
        con, src, n_rows, sample = st.session_state["loaded"]
        big = n_rows > I.BIG_ROWS
    with st.expander(f"📄 {name}: what arrived"):
        if is_text:
            st.code(raw.decode("utf-8", errors="replace")[:4000], language=None)
        else:
            st.write(", ".join(f"{n} ({len(b) / 1e6:.1f} MB)" for n, b in files))
            st.dataframe(sample.head(50), hide_index=True, width="stretch")

    # ------------------------------------------------------------------ 2. clean + link
    if is_text:
        df, unread = I.parse(raw.decode("utf-8", errors="replace"))
        dups = df.duplicated(subset=["date", "time_et", "show_as_written"])
        df = I.match(df[~dups])
        lines = len(raw.decode("utf-8", errors="replace").strip().splitlines())
        section("02", "What Viewproof found", "This looks like an ad schedule written in different formats.")
        kpi_row([("Lines in the file", lines, "", ""), ("Ad slots found", len(df) + int(dups.sum()), "", ""),
                 ("Duplicates removed", int(dups.sum()), "fixed", "good"), ("Lines skipped", len(unread), "no date in them", "bad" if len(unread) else "")])
        section("03", "Cleaned and linked to your shows", "An exact name is Confirmed, a close spelling is Probable, no match is left out.")
        view = df[["date", "time_et", "show_as_written", "matched_show", "network", "confidence"]].copy()
        view["confidence"] = view.confidence.map(BADGE)
        with st.container(border=True):
            st.dataframe(view.rename(columns={"date": "Date", "time_et": "Time (ET)", "show_as_written": "Written as", "matched_show": "Linked to",
                                              "network": "Network", "confidence": "Confidence"}), hide_index=True, width="stretch")
            if len(unread):
                st.caption("Skipped: " + " · ".join(f"line {r.line} \"{r.text[:40]}\"" for r in unread.itertuples()))
        addable = df[df.confidence.isin(["Confirmed", "Probable"])].rename(columns={"matched_show": "show"})[["date", "time_et", "show", "network", "seconds"]]
        kind = "Ad schedule"
    elif big:
        summ = I.viewing_summary(con, src)
        df, fixes = I.clean(sample)
        links = I.profile_and_link(df)
        linked = links[links.Confidence.isin(["Confirmed", "Probable"])]
        section("02", "What Viewproof found", f"{n_rows:,} rows in {len(files)} file(s), read together. Checks below use the full data; cleaning and linking use a 20,000-row sample.")
        homes = con.sql(f"select count(distinct household_id) from ({src})").fetchall()[0][0] if "household_id" in sample.columns else None
        kpi_row([("Rows", f"{n_rows:,}", f"{len(files)} file(s) combined", ""),
                 ("Columns", len(sample.columns), "", ""),
                 ("Households", f"{homes:,}" if homes else "—", "distinct" if homes else "no household column", ""),
                 ("Linked to your data", f"{len(linked)}/{len(links)}", "columns", "good")])
        if summ:
            st.markdown("**Data health check (full data)**")
            traps = [("Very short records", f"{summ['under_1min']:.0f}% of records are under 1 minute (median {summ['med_s']:.0f} s). Count real viewers with a minimum time.", summ["under_1min"] > 20)]
            if summ["unknown_app"] is not None and summ["unknown_app"] == summ["unknown_app"]:
                traps.append(("\"Unknown\" app", f"{summ['unknown_app']:.0f}% of app records have no app name. Treated as missing.", summ["unknown_app"] > 5))
            if not summ["has_dma"]:
                traps.append(("No TV market column", "There's no dma column. Use ZIP codes for location instead.", True))
            if summ["ad_rows"]:
                traps.append(("Ads mixed with viewing", f"{summ['ad_rows']:,} rows are ad exposures, not viewing. Kept separate in analysis.", True))
            if summ["d0"] is not None and summ["d0"] == summ["d0"]:
                traps.append(("Time zone", f"Covers {summ['d0']} to {summ['d1']}. Timestamps are UTC, so 9pm ET appears as the next day.", True))
            cols = st.columns(min(len(traps), 4))
            for i, (t, why, bad) in enumerate(traps[:4]):
                cols[i].markdown(card("Check" if bad else "OK", t, why), unsafe_allow_html=True)
        c1, c2 = st.columns([1, 1.6])
        with c1.container(border=True):
            st.markdown("<div class='ctitle'>Fixed automatically (sample)</div>", unsafe_allow_html=True)
            st.markdown("".join(f"<div class='cinsight' style='margin:6px 0'><span style='color:#10B981'>✓</span>&nbsp; {what}</div>" for what, n in fixes), unsafe_allow_html=True)
            if not fixes:
                st.markdown("Nothing needed fixing in the sample.")
        with c2.container(border=True):
            st.markdown("<div class='ctitle'>How each column links to your data</div>", unsafe_allow_html=True)
            lv = links.copy(); lv["Confidence"] = lv.Confidence.map(BADGE)
            st.dataframe(lv, hide_index=True, width="stretch", height=320)
        addable = None
        kind = "Viewing data" if summ else "Large table"
    else:
        df0 = con.sql(src).df().astype("string")
        df0.attrs["skipped_lines"] = int(con.sql("select skipped_lines from _notes").fetchall()[0][0])
        df, fixes = I.clean(df0)
        links = I.profile_and_link(df)
        linked = links[links.Confidence.isin(["Confirmed", "Probable"])]
        section("02", "What Viewproof found", f"{len(df0):,} rows and {len(df0.columns)} columns. {sum(n for _, n in fixes)} problems fixed automatically.")
        kpi_row([("Rows", f"{len(df):,}", f"{len(df0) - len(df)} removed", "good" if len(df0) > len(df) else ""),
                 ("Columns", len(df.columns), "", ""),
                 ("Linked to your data", f"{len(linked)}/{len(links)}", "columns", "good"),
                 ("Fixes made", sum(n for _, n in fixes), "automatic", "good")])
        c1, c2 = st.columns([1, 1.6])
        with c1.container(border=True):
            st.markdown("<div class='ctitle'>Fixed automatically</div>", unsafe_allow_html=True)
            st.markdown("".join(f"<div class='cinsight' style='margin:6px 0'><span style='color:#10B981'>✓</span>&nbsp; {what} <span style='color:#A1A1AA'>· {n}</span></div>" for what, n in fixes), unsafe_allow_html=True)
            if not fixes:
                st.markdown("Nothing needed fixing.")
        with c2.container(border=True):
            st.markdown("<div class='ctitle'>How each column links to your data</div>", unsafe_allow_html=True)
            lv = links.copy(); lv["Confidence"] = lv.Confidence.map(BADGE)
            st.dataframe(lv, hide_index=True, width="stretch")
        st.caption("A link needs both a matching name and matching values. Similar names alone never count.")
        addable = I.standardise(df, links)
        section("03", "Before and after cleaning", "Compare the file as it arrived with the cleaned version that will be added.")
        with st.container(border=True):
            ta, tb = st.tabs(["After cleaning", "Before (as uploaded)"])
            with ta:
                st.dataframe(addable, hide_index=True, width="stretch", height=260)
            with tb:
                st.dataframe(df0, hide_index=True, width="stretch", height=260)
        kind = "Households" if "household_id" in addable.columns else ("Media plan" if "show" in addable.columns else "Table")

    # ------------------------------------------------------------------ 4. approve
    section("04", "Approve", "Nothing is added until you say so. You can remove it again at any time.")
    c1, c2, _ = st.columns([1, 1, 2])
    n_add = n_rows if addable is None else len(addable)
    if c1.button(f"Approve and add {n_add:,} rows", type="primary", width="stretch", icon=":material/check:"):
        summ_ = I.viewing_summary(con, src) if (not is_text and big) else None
        if summ_:
            summ_ = {k_: (v_ if isinstance(v_, (int, float, str, bool)) or v_ is None else str(v_)) for k_, v_ in summ_.items()}
        item = store.add(name, kind, addable if addable is not None else sample, rows=n_add, summary=summ_,
                         links=None if is_text else int(len(linked)))
        if addable is not None and "show" in addable.columns:
            st.session_state["schedule_shows"] = [s_ for s_ in dict.fromkeys(addable["show"].dropna())]
        st.session_state["just_added"] = item["name"]
        st.toast(f"Added {name}", icon="✅")
    if c2.button("Discard", width="stretch", icon=":material/close:"):
        for k_ in ["files", "loaded", "loaded_key"]:
            st.session_state.pop(k_, None)
        st.rerun()

    just = st.session_state.get("just_added")
    if just and just == name:
        item = next((d for d in store.list_datasets() if d["name"] == just), None)
        if item:
            with st.container(border=True):
                st.markdown(f"### ✅ Added: {item['name']}")
                st.markdown("**What changed:**\n" + "\n".join(f"- {t}" for t in effects.what_changed(item)))
                l1, l2, l3 = st.columns(3)
                l1.page_link("views/0_Dashboard.py", label="See it on the overview", icon=":material/home:")
                if "show" in (item.get("columns") or []):
                    l2.page_link("views/7_Web.py", label="Plan ads with these shows", icon=":material/arrow_forward:")

# ------------------------------------------------------------------ your data
items = store.list_datasets()
if items:
    section("05", "Your added data", "Saved and joined with the campaign data. Remove any upload to undo it.")
    for i, it in enumerate(items):
        with st.container(border=True):
            h1, h2 = st.columns([4, 1])
            h1.markdown(f"**{it['name']}** · {it['kind']} · {it['rows']:,} rows · added {it['added_at']}")
            if h2.button("Remove (undo)", key=f"rm{i}", width="stretch", icon=":material/undo:"):
                store.remove(it["name"])
                st.session_state.pop("just_added", None)
                st.rerun()
            effects.render(it, key=f"ad{i}")
    with st.expander("History: every add and remove"):
        st.dataframe(store.history(), hide_index=True, width="stretch")

next_step(4)
