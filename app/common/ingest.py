"""Read, clean, profile and link any uploaded table (CSV / Excel) to the data already in the app. Rules only, no AI."""
import io, re, difflib, numpy as np, pandas as pd
from common.ui import q

# Fields we know how to link to, the column names that usually mean them, and how to check the values.
KNOWN = {
    "household_id": ["household id", "household", "hh id", "hh", "home id", "household_id", "customer household", "hh no", "household no"],
    "show": ["show", "program", "programme", "programme name", "title", "series", "show name", "placement"],
    "network": ["network", "net", "channel", "chnl", "station", "broadcaster"],
    "date": ["date", "air date", "flight date", "day", "signed up", "joined", "start date", "timestamp"],
    "cost": ["cost", "spend", "budget", "price", "monthly spend"],
    "impressions": ["impressions", "imps", "est imps", "reach", "audience"],
}
NETWORKS = {"nstv", "meridian", "atlas", "crescent", "summit", "arena", "news24", "kidzone", "vidora", "flixhub", "streambox", "playnow"}


def norm(s):
    return re.sub(r"[^a-z0-9 ]", "", str(s).lower().replace("'", "")).strip()


def _find_header(raw: pd.DataFrame) -> int:
    """Row index of the real header: the first row where most cells are filled with text (not numbers),
    so title lines, notes and blank lines above a table are skipped."""
    width = raw.shape[1]
    for i in range(min(len(raw), 30)):
        row = raw.iloc[i].dropna().astype(str).str.strip()
        row = row[row != ""]
        texty = row[~row.str.fullmatch(r"[\d.,$%/\-: ]+")]
        if len(row) >= max(2, 0.6 * width) and len(texty) >= 0.6 * len(row):
            return i
    return 0


def read_table(name: str, data: bytes) -> pd.DataFrame:
    """Reads CSV/TSV/Excel, finds the real header row and remembers how many junk lines were above it (df.attrs)."""
    low = name.lower()
    if low.endswith((".xlsx", ".xls")):
        raw = pd.read_excel(io.BytesIO(data), dtype=str, header=None)
    else:
        text = data.decode("utf-8", errors="replace")
        sep = "\t" if low.endswith(".tsv") or text.count("\t") > text.count(",") else ","
        width = max(len(l.split(sep)) for l in text.splitlines()[:200] if l.strip()) if text.strip() else 1
        raw = pd.read_csv(io.StringIO(text), dtype=str, sep=sep, header=None, names=range(width), skip_blank_lines=False, engine="python")
    h = _find_header(raw)
    df = raw.iloc[h + 1:].copy()
    df.columns = [str(c) if pd.notna(c) and str(c).strip() else f"column_{i + 1}" for i, c in enumerate(raw.iloc[h])]
    df = df.loc[:, ~(df.isna().all() & df.columns.str.startswith("column_"))]
    df.attrs["skipped_lines"] = int(raw.iloc[:h].notna().any(axis=1).sum())
    return df.reset_index(drop=True)


def clean(df: pd.DataFrame):
    """Returns cleaned table + list of (what, how many) fixes."""
    fixes = []
    skipped = df.attrs.get("skipped_lines", 0)
    df = df.copy()
    if skipped:
        fixes.append(("Title and note lines above the table skipped", skipped))
    new_cols = [re.sub(r"\s+", " ", str(c)).strip() for c in df.columns]
    if new_cols != list(df.columns):
        fixes.append(("Column names tidied (extra spaces)", sum(a != b for a, b in zip(df.columns, new_cols))))
    df.columns = new_cols
    for c in df.columns:
        s = df[c].astype("string").str.strip()
        changed = int(((s != df[c].astype("string")) & s.notna()).sum())
        df[c] = s.replace({"": pd.NA})
        if changed:
            fixes.append((f"Extra spaces removed in \"{c}\"", changed))
    for c in df.columns:  # same word written with different capitals ("gold", "Gold", "GOLD")
        s = df[c].dropna()
        if 0 < s.str.lower().nunique() < s.nunique() and s.nunique() <= 20:
            fixed = df[c].str.title()
            fixes.append((f"Capitals made consistent in \"{c}\"", int((fixed != df[c]).sum())))
            df[c] = fixed
    placeholders = {"tbd", "tba", "n/a", "na", "-", "—", "?", "none", "null", "unknown", "#n/a", "pending"}
    ph = 0
    for c in df.columns:
        m = df[c].str.lower().isin(placeholders).fillna(False)
        ph += int(m.sum())
        df.loc[m, c] = pd.NA
    if ph:
        fixes.append(("Placeholder values (TBD, n/a, -) marked as missing", ph))
    total = df.apply(lambda r: r.astype("string").str.lower().str.strip().isin(["total", "grand total", "subtotal", "sum"]).any(), axis=1)
    if total.any():
        fixes.append(("Total / summary rows removed", int(total.sum())))
        df = df[~total]
    empty = df.isna().all(axis=1)
    if empty.any():
        fixes.append(("Empty rows removed", int(empty.sum())))
    df = df[~empty]
    dup = df.duplicated()
    if dup.any():
        fixes.append(("Duplicate rows removed", int(dup.sum())))
    return df[~dup].reset_index(drop=True), fixes


def _parse_dates(s):
    return pd.to_datetime(s.str.replace(r"(\d)(st|nd|rd|th)", r"\1", regex=True), errors="coerce", format="mixed")


def _parse_money(s):
    x = s.str.lower().str.replace(r"usd|\$|,|\s", "", regex=True)
    mult = np.where(x.str.endswith("k").fillna(False), 1000, 1)
    return pd.to_numeric(x.str.rstrip("k"), errors="coerce") * mult


def _fix_hh(s):
    """Any way of writing a household id (HH-0047316, Household #47316, hh 47316, 0047316) -> hh_0047316."""
    d = s.astype("string").str.extract(r"(\d{3,8})", expand=False)
    return ("hh_" + d.str.zfill(7)).where(d.notna(), s.astype("string").str.lower())


def profile_and_link(df: pd.DataFrame):
    """For each column: what it looks like, which known field it links to, and how sure we are.
    A link needs a matching name AND matching values; strongest name matches are assigned first."""
    titles = q("select title from titles")
    title_keys = {norm(t): t for t in titles.title}
    hh_ids = set(q("select household_id from households").household_id)
    data_networks = set(q("select distinct lower(network) as n from titles where network is not null").n)
    cand = []
    for c in df.columns:
        s = df[c].dropna()
        name_score, best = 0.0, None
        for field, words in KNOWN.items():
            sc = max(difflib.SequenceMatcher(None, norm(c), w).ratio() for w in words)
            if any(w == norm(c) or (len(w) >= 4 and w in norm(c)) for w in words):
                sc = max(sc, 0.95)
            if sc > name_score:
                name_score, best = sc, field
        vc = s.value_counts().head(300)
        w = vc / vc.sum() if len(vc) else vc
        u = pd.Series(vc.index.astype(str), index=vc.index)

        def share(mask):
            return float((w * pd.Series(list(mask), index=vc.index).astype(float)).sum()) if len(vc) else 0.0

        def check(field):
            if field == "household_id":
                return share([x in hh_ids for x in _fix_hh(u).astype(object)])
            if field == "show":
                return share([norm(v) in title_keys or bool(difflib.get_close_matches(norm(v), title_keys, n=1, cutoff=0.85)) for v in u.head(60)]
                             + [norm(v) in title_keys for v in u.iloc[60:]])
            if field == "network":
                nets = NETWORKS | data_networks
                return share([str(x).lower() in nets for x in u])
            if field == "date":
                return share(_parse_dates(u.head(60)).notna().tolist() + [False] * max(0, len(u) - 60)) if not u.str.fullmatch(r"\d+(\.\d+)?").all() else 0.0
            if field == "cost":
                return share(_parse_money(u).notna())
            if field == "impressions":
                return share(_parse_money(u).notna())
            return 0.0
        if name_score >= 0.75:
            field, value_ok = best, check(best)
        else:  # no name hint: only trust ids, show titles and networks if the values clearly match
            field, value_ok = None, 0.0
            for f in ("household_id", "show", "network"):
                v = check(f) if f != "show" else share([norm(x) in title_keys for x in u])
                if v >= 0.8 and v > value_ok:
                    field, value_ok = f, v
        cand.append(dict(col=c, s=s, field=field, value_ok=value_ok, name_score=name_score if name_score >= 0.75 else 0.5))
    used, rows = set(), {}
    for cd in sorted(cand, key=lambda x: (-x["name_score"], -x["value_ok"])):
        f, v = cd["field"], cd["value_ok"]
        if f is None:
            conf = "Not linked"
        elif v >= 0.8 and cd["name_score"] >= 0.75:
            conf = "Confirmed"
        elif v >= 0.5:
            conf = "Probable"
        elif cd["name_score"] >= 0.9 and v >= 0.2:
            conf = "Unknown: check"
        else:
            conf, f = "Not linked", None
        if f in used and conf != "Not linked":
            conf = "Unknown: check" if v >= 0.5 else "Not linked"
            f = f if conf != "Not linked" else None
        if conf in ("Confirmed", "Probable"):
            used.add(f)
        s = cd["s"]
        rows[cd["col"]] = {"Column": cd["col"], "Example": str(s.iloc[0])[:40] if len(s) else "", "Missing": f"{100 * df[cd['col']].isna().mean():.0f}%",
                           "Links to": f or "—", "Values that match": f"{100 * v:.0f}%" if f else "—", "Confidence": conf}
    return pd.DataFrame([rows[c] for c in df.columns])


def standardise(df: pd.DataFrame, links: pd.DataFrame) -> pd.DataFrame:
    """Rename linked columns to our names and convert values (dates, money, ids, show titles)."""
    titles = q("select title from titles")
    title_keys = {norm(t): t for t in titles.title}
    out = df.copy()
    for _, r in links[links.Confidence.isin(["Confirmed", "Probable"])].iterrows():
        c, f = r.Column, r["Links to"]
        s = out[c]
        if f == "date":
            s = _parse_dates(s).dt.date
        elif f == "cost":
            s = _parse_money(s)
        elif f == "impressions":
            s = _parse_money(s)
        elif f == "household_id":
            s = _fix_hh(s)
        elif f == "network":
            s = s.str.upper()
        elif f == "show":
            s = s.map(lambda v: title_keys.get(norm(v)) or next(iter(title_keys[k] for k in difflib.get_close_matches(norm(v), title_keys, n=1, cutoff=0.85)), None) if pd.notna(v) else None)
        out = out.drop(columns=[c]).assign(**{f: s})
    return out


# ---------------------------------------------------------------- free-text ad schedules
TEXT_NETWORKS = ["NSTV", "MERIDIAN", "ATLAS", "CRESCENT", "SUMMIT", "ARENA", "NEWS24", "KIDZONE"]
MONTHS = "jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec"
DATE_RE = re.compile(rf"(\d{{4}}-\d{{1,2}}-\d{{1,2}})|(\d{{1,2}}/\d{{1,2}}/\d{{2,4}})|((?:{MONTHS})[a-z]*\.?\s+\d{{1,2}}(?:st|nd|rd|th)?,?\s+\d{{4}})", re.I)
TIME_RE = re.compile(r"\b(\d{1,2})(?:[:.](\d{2}))?\s*(am|pm)?\b", re.I)
DUR_RE = re.compile(r"(?::(\d{2})|\b(\d{2})\s*(?:s|sec|secs)?)\s*$", re.I)


def titles():
    t = q("select title, network, homes from titles")
    t["key"] = t.title.map(norm)
    return t


def parse(text):
    rows, unread = [], []
    for i, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        m = DATE_RE.search(line)
        if not m:
            unread.append({"line": i, "text": line, "why": "no date found"})
            continue
        date = pd.to_datetime(m.group(0).replace("th", "").replace("st ", " ").replace("nd ", " ").replace("rd ", " "), errors="coerce")
        rest = (line[:m.start()] + " " + line[m.end():]).strip()
        dur = DUR_RE.search(rest)
        seconds = int(dur.group(1) or dur.group(2)) if dur else None
        if dur:
            rest = rest[:dur.start()]
        tm = TIME_RE.search(rest)
        time = None
        if tm:
            h, mi, ap = int(tm.group(1)), int(tm.group(2) or 0), (tm.group(3) or "").lower()
            h = h + 12 if ap == "pm" and h < 12 else (0 if ap == "am" and h == 12 else h)
            time = f"{h:02d}:{mi:02d}"
            rest = rest[:tm.start()] + " " + rest[tm.end():]
        hits = [mm for n in TEXT_NETWORKS for mm in re.finditer(rf"\(?\b{n}\b\)?", rest, re.I)]
        net = None
        if hits:  # the network is the LAST network word on the line ("Arena Awards Night  ARENA" -> show "Arena Awards Night")
            last = max(hits, key=lambda mm: mm.start())
            net = last.group(0).strip("()").upper()
            rest = rest[:last.start()] + " " + rest[last.end():]
        show = re.sub(r"\s+", " ", re.sub(r"[|,\-()]", " ", rest)).strip(" .:")
        rows.append({"line": i, "raw": line, "date": date.date() if pd.notna(date) else None, "time_et": time,
                     "show_as_written": show, "network": net, "seconds": seconds})
    return pd.DataFrame(rows), pd.DataFrame(unread)


def match(df):
    t = titles()
    out = []
    for s in df.show_as_written:
        k = norm(s)
        exact = t[t.key == k]
        if len(exact):
            out.append((exact.title.iloc[0], 1.0, "Confirmed"))
            continue
        best = difflib.get_close_matches(k, list(t.key), n=1, cutoff=0.0)
        score = difflib.SequenceMatcher(None, k, best[0]).ratio() if best else 0
        title = t[t.key == best[0]].title.iloc[0] if best else None
        label = "Probable" if score >= 0.85 else ("Unknown: check" if score >= 0.7 else "Incompatible: no match")
        out.append((title if score >= 0.7 else None, score, label))
    df = df.copy()
    df["matched_show"], df["match_score"], df["confidence"] = zip(*out)
    return df


# ---------------------------------------------------------------- big files (parquet, csv.gz, many parts)
import os as _os, tempfile as _tf, duckdb as _duckdb

BIG_ROWS = 200_000


def load_files(files):
    """files: list of (name, bytes). Saves them to a temp folder and opens them together with DuckDB.
    Returns (con, source_sql, total_rows, sample_df)."""
    tmp = _tf.mkdtemp(prefix="viewproof_")
    parquet, csv, other = [], [], []
    for name, data in files:
        path = _os.path.join(tmp, _os.path.basename(name))
        with open(path, "wb") as f:
            f.write(data)
        low = name.lower()
        (parquet if low.endswith(".parquet") else csv if low.endswith((".csv", ".csv.gz", ".gz", ".tsv")) else other).append(path)
    con = _duckdb.connect()
    parts = []
    if parquet:
        parts.append(f"select * from read_parquet({parquet!r}, union_by_name=true)")
    small = [p for p in csv if not p.lower().endswith(".gz") and _os.path.getsize(p) < 20_000_000] + other
    big_csv = [p for p in csv if p not in small]
    if big_csv:
        parts.append(f"select * from read_csv({big_csv!r}, union_by_name=true, all_varchar=true)")
    skipped = 0
    for p in small:  # small CSV / Excel: pandas, with header detection
        df = read_table(p, open(p, "rb").read())
        skipped += df.attrs.get("skipped_lines", 0)
        nm = f"x{len(parts)}"
        con.register(nm, df)
        parts.append(f"select * from {nm}")
    con.execute(f"create table _notes as select {skipped} as skipped_lines")
    src = " union all by name ".join(f"({p})" for p in parts)
    n = con.sql(f"select count(*) from ({src})").fetchall()[0][0]
    sample = con.sql(f"select * from ({src}) using sample {min(n, 20000)} rows").df()
    sample = sample.astype("string")
    return con, src, int(n), sample


def viewing_summary(con, src):
    """Health check for raw TV viewing data (needs viewership_type / duration_s / household_id columns)."""
    cols = {c.lower() for c in con.sql(f"select * from ({src}) limit 0").columns}
    if not {"household_id", "duration_s"} <= cols:
        return None
    has_type = "viewership_type" in cols
    has_app = "application" in cols
    has_ts = "interval_start_ts" in cols
    r = con.sql(f"""select count(*) n, count(distinct household_id) homes,
        {"count(*) filter (where viewership_type='ad')" if has_type else "0"} ad_rows,
        median(try_cast(duration_s as double)) med_s,
        avg((try_cast(duration_s as double) < 60)::int) * 100 under_1min,
        {"avg((application='Unknown')::int) filter (where application is not null and application<>'') * 100" if has_app else "null"} unknown_app,
        {"min(to_timestamp(try_cast(interval_start_ts as double)))::date" if has_ts else "null"} d0,
        {"max(to_timestamp(try_cast(interval_start_ts as double)))::date" if has_ts else "null"} d1
        from ({src})""").df().iloc[0].to_dict()
    r["has_dma"] = "dma" in cols
    return r
