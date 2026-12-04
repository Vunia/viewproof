"""Build the small, fast tables the app reads (app/data/app.duckdb).
Run once:  python app/prep.py   (needs data/panel.duckdb with views `viewing`, `demographics` and table `hh`,
built by start.py; path can be set with PANEL_DB=/path/to/panel.duckdb)."""
import os, time, duckdb, numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
# Inputs: built by start.py into data/
_default_db = os.path.join(ROOT, "data", "panel.duckdb")
SRC = os.environ.get("PANEL_DB", _default_db if os.path.exists(_default_db) else os.path.join(ROOT, "..", "panel.duckdb"))
OUT = os.path.join(HERE, "data", "app.duckdb")
_default_an = os.path.join(ROOT, "data", "analysis")
ANALYSIS = os.path.abspath(os.environ.get("ANALYSIS_DIR", _default_an if os.path.isdir(_default_an) else os.path.join(ROOT, "..", "analysis")))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
if os.path.exists(OUT):
    os.remove(OUT)

SRC = os.path.abspath(SRC)
os.chdir(os.path.dirname(SRC))  # the views in panel.duckdb use paths relative to its folder
src = duckdb.connect(SRC, read_only=True)
src.execute("SET TimeZone='UTC'")
out = duckdb.connect(OUT)
t0 = time.time()
def save(name, df):
    out.register("tmp_df", df); out.execute(f"CREATE TABLE {name} AS SELECT * FROM tmp_df"); out.unregister("tmp_df")
    print(f"{name:22s} {len(df):>7,} rows  ({time.time()-t0:.0f}s)")

PRE = "interval_start_ts < epoch('2025-06-11 01:00'::timestamptz)"
EP = {1: ("cnt_900101", "cnt_900102"), 2: ("cnt_900201", "cnt_900202"), 3: ("cnt_900301", "cnt_900302")}

# ---------------------------------------------------------------- per-household episode minutes
ep_sql = " union all ".join(
    f"select household_id, {e} ep, sum(duration_s)/60.0 m from viewing where viewership_type='content' and content_id in {ids} group by 1"
    for e, ids in EP.items())
eps = src.sql(ep_sql).df()
save("episodes", eps.groupby("ep").agg(any_homes=("m", "size"), real_homes=("m", lambda s: int((s >= 5).sum()))).reset_index())
ep1_real = set(eps[(eps.ep == 1) & (eps.m >= 5)].household_id)
ep2_real = set(eps[(eps.ep == 2) & (eps.m >= 5)].household_id)
ep2_any = set(eps[eps.ep == 2].household_id)

# ---------------------------------------------------------------- funnel (everyone / homes that saw the ad)
hh = src.sql("select * from hh").df()
viewing_homes = int(src.sql("select count(distinct household_id) from viewing where viewership_type='content'").fetchall()[0][0])
rows = []
all_ep1 = int(hh.tuned_in.sum()); all_real = int(hh.tuned_in_5min.sum())
rows += [("Everyone", 1, "Homes with any TV viewing", viewing_homes),
         ("Everyone", 2, "Tuned in to Night Harbor ep 1 (any time)", all_ep1),
         ("Everyone", 3, "Really watched (5+ min)", all_real),
         ("Everyone", 4, "Came back for ep 2", len(ep1_real & ep2_any))]
ex = hh[hh.harbor_ads_pre > 0]
ex_real = set(ex[ex.tuned_in_5min].household_id)
rows += [("Saw the ad", 1, "Saw a Night Harbor ad before the premiere", len(ex)),
         ("Saw the ad", 2, "Tuned in to ep 1 (any time)", int(ex.tuned_in.sum())),
         ("Saw the ad", 3, "Really watched (5+ min)", len(ex_real)),
         ("Saw the ad", 4, "Came back for ep 2", len(ex_real & ep2_any))]
save("funnel", pd.DataFrame(rows, columns=["view", "step", "label", "homes"]))

# ---------------------------------------------------------------- honest vs easy numbers
cr = pd.read_csv(os.path.join(ANALYSIS, "causal_results_win.csv")).set_index("outcome")
k = {
    "homes_total": int(len(hh)), "homes_viewing": viewing_homes, "homes_no_viewing": int(len(hh) - viewing_homes),
    "ep1_any": all_ep1, "ep1_real": all_real,
    "ep1_under_1min_pct": float((hh[hh.tuned_in].harbor_ep1_min < 1).mean() * 100),
    "exposed": int(len(ex)),
    "raw_any_exposed": float(cr.loc["Night Harbor ep1 (any)", "raw_exposed"]), "raw_any_unexposed": float(cr.loc["Night Harbor ep1 (any)", "raw_unexposed"]),
    "raw_real_exposed": float(cr.loc["Night Harbor ep1 (5+ min)", "raw_exposed"]), "raw_real_unexposed": float(cr.loc["Night Harbor ep1 (5+ min)", "raw_unexposed"]),
    "raw_ratio_real": float(cr.loc["Night Harbor ep1 (5+ min)", "raw_ratio"]),
    "matched_exposed": float(cr.loc["Night Harbor ep1 (5+ min)", "exposed_rate"]), "matched_control": float(cr.loc["Night Harbor ep1 (5+ min)", "matched_control_rate"]),
    "matched_ratio_real": float(cr.loc["Night Harbor ep1 (5+ min)", "ratio"]), "matched_n": int(cr.loc["Night Harbor ep1 (5+ min)", "matched_exposed"]),
    "ex_pre_hours_ratio": float(ex.pre_hours.mean() / hh[hh.harbor_ads_pre == 0].pre_hours.mean()),
    "ex_pre_nstv_ratio": float(ex.pre_nstv_hours.mean() / max(hh[hh.harbor_ads_pre == 0].pre_nstv_hours.mean(), 1e-9)),
    "returned_pct": 100 * len(ep1_real & ep2_any) / max(len(ep1_real), 1),
}
save("kpis", pd.DataFrame([k]))
save("placebos", cr.reset_index()[["outcome", "raw_ratio", "exposed_rate", "matched_control_rate", "ratio"]])

# ---------------------------------------------------------------- spider: where the fans come from (lift)
# Same definitions as analysis/harbor_source_shows.csv (shows fans watched before the premiere, popular among fans),
# plus the lead-in Quiz Night Live episode 1 (aired right before Night Harbor).
sp = pd.read_csv(os.path.join(ANALYSIS, "harbor_source_shows.csv"))
fan_hh = hh[hh.tuned_in_5min]; viewers = hh[hh.total_hours > 0]
quiz = pd.DataFrame([{"title": "Quiz Night Live (lead-in, ep 1)", "network": "NSTV", "fans": int((fan_hh.quiz_ep1_min > 0).sum()),
                      "pct_of_fans": 100 * (fan_hh.quiz_ep1_min > 0).mean(), "pct_of_all": 100 * (viewers.quiz_ep1_min > 0).mean()}])
quiz["lift"] = quiz.pct_of_fans / quiz.pct_of_all
save("spider", pd.concat([quiz, sp], ignore_index=True).sort_values("lift", ascending=False))

# ---------------------------------------------------------------- ad placement, demographics (from analysis)
save("ad_context", pd.read_csv(os.path.join(ANALYSIS, "ad_context_tunein.csv")))
save("demo_tunein", pd.read_csv(os.path.join(ANALYSIS, "demo_tunein_exposed.csv")))

# ---------------------------------------------------------------- basics (Understand page)
d = hh.copy()
d["size"] = d.n_male + d.n_female
age_cols = {"0-9": "n_0_to_9_years", "10-19": "n_10_to_19_years", "20-24": "n_20_to_24_years", "25-34": "n_25_to_34_years",
            "35-44": "n_35_to_44_years", "45-54": "n_45_to_54_years", "55-64": "n_55_to_64_years", "65-74": "n_65_to_74_years", "75+": "n_75_to_100_years"}
eth_cols = {"White": "n_white", "Black": "n_black", "Hispanic": "n_hispanic", "Asian": "n_asian", "Other": "n_other_ethnicity"}
inc = {"<$40k": ["n_household_income_0000_to_20000", "n_household_income_20000_to_30000", "n_household_income_30000_to_40000"],
       "$40-100k": ["n_household_income_40000_to_50000", "n_household_income_50000_to_75000", "n_household_income_75000_to_100000"],
       "$100-150k": ["n_household_income_100000_to_125000", "n_household_income_125000_to_150000"],
       "$150k+": ["n_household_income_150000_to_200000", "n_household_income_200000_to_1000000000"]}
b = []
b += [("Age (homes with someone aged)", g, int((d[c] > 0).sum())) for g, c in age_cols.items()]
b += [("Ethnicity (homes with someone)", g, int((d[c] > 0).sum())) for g, c in eth_cols.items()]
b += [("Household income", g, int((d[cs].sum(axis=1) > 0).sum())) for g, cs in inc.items()]
b += [("Kids in the home", g, int(v)) for g, v in [("Kids under 20", ((d.n_0_to_9_years + d.n_10_to_19_years) > 0).sum()),
                                                    ("No kids", ((d.n_0_to_9_years + d.n_10_to_19_years) == 0).sum())]]
sizes = pd.cut(d["size"], [0, 1, 2, 3, 4, 6, 9, 1000], labels=["1", "2", "3", "4", "5-6", "7-9", "10+"])
b += [("Household size (people)", str(g), int(v)) for g, v in sizes.value_counts(sort=False).items()]
save("basics_demo", pd.DataFrame(b, columns=["dimension", "group", "homes"]))
mpd = d[d.total_hours > 0].total_hours * 60 / 91
bins = pd.cut(mpd, [0, 1, 5, 15, 30, 60, 120, 1e9], labels=["<1", "1-5", "5-15", "15-30", "30-60", "60-120", "120+"], include_lowest=True)
save("basics_minutes", bins.value_counts(sort=False).rename_axis("minutes_per_day").reset_index(name="homes").astype({"minutes_per_day": str}))
save("basics_hours", src.sql("""
select ((cast(right(yyyymmdd_hh, 2) as int) - 4 + 24) % 24) hour_et,
       sum(duration_s) filter (where content_type='Linear TV')/3600.0 linear_hours,
       sum(duration_s) filter (where content_type='Streaming')/3600.0 streaming_hours
from viewing where viewership_type='content' group by 1 order by 1""").df())
save("basics_apps", src.sql("""
select coalesce(nullif(application,''),'(none)') app, sum(duration_s)/3600.0 as "hours", count(distinct household_id) as homes
from viewing where viewership_type='content' and content_type='Streaming' group by 1 order by 2 desc limit 12""").df())
save("traps_extra", src.sql("""
select median(duration_s) median_record_s, count(*) filter (where viewership_type='content') content_rows,
       count(*) filter (where viewership_type='ad') ad_rows from viewing""").df())
save("household_flags", pd.DataFrame([{"size_10_plus": int((d["size"] >= 10).sum()),
                                       "stream_only_pct": float((d[d.total_hours > 0].stream_share >= 0.9).mean() * 100),
                                       "linear_only_pct": float((d[d.total_hours > 0].stream_share <= 0.1).mean() * 100),
                                       "exposed_streaming_pct": float((d[(d.total_hours > 0) & (d.stream_share >= 0.5)].harbor_ads_pre > 0).mean() * 100),
                                       "exposed_linear_pct": float((d[(d.total_hours > 0) & (d.stream_share < 0.5)].harbor_ads_pre > 0).mean() * 100)}]))

# ---------------------------------------------------------------- show titles (for matching uploaded files)
save("titles", src.sql("""select program_title__curr title, any_value(network) network, count(distinct household_id) homes
from viewing where viewership_type='content' and program_title__curr is not null group by 1 having homes >= 20 order by homes desc""").df())

# ---------------------------------------------------------------- find-the-fans race (gain curves)
top = src.sql(f"""select program_title__curr as show from viewing where viewership_type='content' and {PRE} and program_title__curr <> 'Night Harbor'
  group by 1 order by count(distinct household_id) desc limit 300""").df().show.tolist()
src.register("top", pd.DataFrame({"show": top}))
X_show = src.sql(f"""select household_id, program_title__curr as show, sum(duration_s)/3600.0 h from viewing join top on program_title__curr=top.show
  where viewership_type='content' and {PRE} group by all""").df().pivot_table(index="household_id", columns="show", values="h", fill_value=0)
X_show = np.log1p(X_show); X_show.index = X_show.index.astype(object); X_show.columns = X_show.columns.astype(object)
demo_cols = [c for c in src.sql("select * from demographics limit 0").columns if c != "household_id"]
base = hh[["household_id", "tuned_in_5min"] + demo_cols].copy(); base["household_id"] = base.household_id.astype(object); base = base.set_index("household_id")
X_show = X_show.reindex(base.index, fill_value=0); X_dem = base[demo_cols].astype(float); y = base.tuned_in_5min.astype(int)
tr, te = train_test_split(list(base.index), test_size=0.3, random_state=42, stratify=y)
curves, scores = [], []
for name, X in [("Demographics", X_dem), ("Shows watched", X_show)]:
    p = LogisticRegression(max_iter=3000, C=0.5).fit(X.loc[tr], y.loc[tr]).predict_proba(X.loc[te])[:, 1]
    r = pd.DataFrame({"p": p, "y": y.loc[te].values}).sort_values("p", ascending=False).reset_index(drop=True)
    cap = r.y.cumsum() / r.y.sum() * 100
    for pct in range(0, 101):
        n = int(len(r) * pct / 100)
        curves.append((name, pct, 0.0 if n == 0 else float(cap.iloc[n - 1])))
    scores.append((name, float(roc_auc_score(y.loc[te], p)), float(cap.iloc[len(r) // 10 - 1])))
save("race", pd.DataFrame(curves, columns=["model", "pct_homes", "pct_fans"]))
save("race_scores", pd.DataFrame(scores, columns=["model", "auc", "top10_capture"]))

# ---------------------------------------------------------------- EXPLORE extras
# heatmap: day of week x hour (Eastern), share of apps
save("heatmap", src.sql("""
with v as (select strptime(yyyymmdd_hh, '%Y%m%d_%H') - interval 4 hour as t_et, duration_s, content_type from viewing where viewership_type='content')
select dayofweek(t_et) dow, hour(t_et) hour_et, sum(duration_s)/3600.0 as total_h,
       sum(duration_s) filter (where content_type='Streaming')/3600.0 as stream_h from v group by 1,2""").df())

# missed audience: by how a home watches (share of apps)
d2 = hh[hh.total_hours > 0].copy()
d2["band"] = pd.cut(d2.stream_share, [-0.01, 0.1, 0.5, 0.9, 1.01], labels=["Regular TV only", "Mostly regular TV", "Mostly apps", "Apps only"])
ma = d2.groupby("band", observed=True).agg(homes=("household_id", "size"), saw_ad=("harbor_ads_pre", lambda s: (s > 0).mean() * 100),
                                            watched=("tuned_in_5min", "mean")).reset_index()
ma["watched"] *= 100; ma["band"] = ma.band.astype(str)
ma["share_of_fans"] = d2.groupby("band", observed=True).tuned_in_5min.sum().values / d2.tuned_in_5min.sum() * 100
ma["share_of_ads"] = d2.groupby("band", observed=True).harbor_ads_pre.apply(lambda s: (s > 0).sum()).values / (d2.harbor_ads_pre > 0).sum() * 100
save("missed", ma)

# patterns: taste groups (April viewing) vs real viewing of Night Harbor
g = hh.copy()
g["taste"] = np.select([(g.pre_gameshow_hours > 0) & (g.pre_reality_hours > 0), g.pre_gameshow_hours > 0, g.pre_reality_hours > 0],
                       ["Game shows + reality", "Game shows only", "Reality only"], "Neither")
pt = g[g.pre_hours > 0].groupby("taste").agg(homes=("household_id", "size"), rate=("tuned_in_5min", "mean")).reset_index()
pt["rate"] *= 100
save("patterns", pt)

# audience river: ep1 -> ep2 -> ep3 (real viewers = 5+ min)
real = {e: set(eps[(eps.ep == e) & (eps.m >= 5)].household_id) for e in (1, 2, 3)}
lead = set(hh[hh.quiz_ep1_min > 0].household_id)
links = []
for src_name, grp in [("Watched Quiz Night Live first", real[1] & lead), ("Other routes in", real[1] - lead)]:
    links.append((src_name, "Episode 1", len(grp)))
links += [("Episode 1", "Episode 2", len(real[1] & real[2])), ("Episode 1", "Dropped after ep 1", len(real[1] - real[2] - real[3])),
          ("New in ep 2", "Episode 2", len(real[2] - real[1])), ("Episode 2", "Episode 3", len(real[2] & real[3])),
          ("New in ep 3", "Episode 3", len(real[3] - real[2]))]
save("river", pd.DataFrame(links, columns=["source", "target", "homes"]))

# show galaxy: top shows placed by shared audience (2D map)
from sklearn.manifold import MDS
gal = src.sql(f"""select household_id, program_title__curr as title from viewing where viewership_type='content' and {PRE}
  and program_title__curr in (select program_title__curr from viewing where viewership_type='content' and {PRE} and program_title__curr is not null
  group by 1 order by count(distinct household_id) desc limit 45) group by 1,2""").df()
sets = gal.groupby("title").household_id.apply(set)
names = list(sets.index); n = len(names)
D = np.zeros((n, n))
for i in range(n):
    for j in range(i + 1, n):
        D[i, j] = D[j, i] = 1 - len(sets.iloc[i] & sets.iloc[j]) / len(sets.iloc[i] | sets.iloc[j])
xy = MDS(n_components=2, dissimilarity="precomputed", random_state=1, n_init=4).fit_transform(D)
sp_l = pd.read_csv(os.path.join(ANALYSIS, "harbor_source_shows.csv")).set_index("title").lift
net = src.sql("select program_title__curr as title, mode(network) network from viewing where viewership_type='content' group by 1").df().set_index("title").network
save("galaxy", pd.DataFrame({"title": names, "x": xy[:, 0], "y": xy[:, 1], "homes": [len(s) for s in sets],
                             "network": [net.get(t) for t in names], "fan_lift": [float(sp_l.get(t, np.nan)) for t in names]}))

# one home's story: a home that saw the ad, then really watched all 3 episodes
cand = hh[(hh.harbor_ads_pre >= 3) & hh.tuned_in_5min & hh.household_id.isin(real[2] & real[3])].sort_values("harbor_ads_pre").household_id
hid = cand.iloc[len(cand) // 2]
story = src.sql(f"""select to_timestamp(interval_start_ts) - interval 4 hour as t_et, viewership_type kind,
   coalesce(case when viewership_type='ad' then 'Ad: ' || brand_name end, program_title__curr) what, network, content_type, duration_s
   from viewing where household_id = '{hid}' and interval_start_ts between epoch('2025-06-01'::timestamptz) and epoch('2025-06-26'::timestamptz)
   order by 1""").df()
story["t_et"] = story.t_et.astype(str)
save("story", story)

# households (for linking uploaded files that contain household ids)
save("households", hh[["household_id", "tuned_in", "tuned_in_5min"]].assign(saw_ad=hh.harbor_ads_pre > 0))

# audience web: for the 80 biggest shows, how much more likely each show's viewers (5+ min in total) are to watch every other show
src.execute(f"""create or replace temp table hs as
  select household_id, program_title__curr as title from viewing where viewership_type='content' and program_title__curr is not null
  group by 1,2 having sum(duration_s) >= 300""")
top_titles = src.sql("select title, count(*) homes from hs group by 1 order by 2 desc limit 80").df()
src.register("tt", top_titles)
web = src.sql(f"""
with h as (select hs.* from hs join tt using (title)),
pairs as (select a.title as shw, b.title as other, count(*) both_homes from h a join h b on a.household_id=b.household_id and a.title<>b.title group by 1,2)
select p.shw, p.other, p.both_homes, ta.homes as show_homes, tb.homes as other_homes,
       100.0*p.both_homes/ta.homes as pct_of_fans, 100.0*tb.homes/{viewing_homes} as pct_of_all,
       (100.0*p.both_homes/ta.homes)/(100.0*tb.homes/{viewing_homes}) as lift
from pairs p join tt ta on ta.title=p.shw join tt tb on tb.title=p.other""").df()
nets = src.sql("select program_title__curr as title, mode(network) network from viewing where viewership_type='content' group by 1").df()
save("web", web.merge(nets.rename(columns={"title": "other", "network": "other_network"}), on="other", how="left"))
save("web_shows", top_titles.merge(nets, on="title", how="left"))

# ---------------------------------------------------------------- "Unknown" app: a likely app, never overwriting the data
# Guess = the home's most-used named app among the apps that carry that show (fallback: the home's most-used app).
# Confidence = how loyal the home is to one app: High 90%+ of its named-app viewing, Medium 60-90%, Low below.
src.execute("""create or replace temp table st as select household_id, application as app, program_title__curr as title, duration_s
  from viewing where viewership_type='content' and content_type='Streaming'""")
src.execute("create or replace temp table hk as select household_id, app, sum(duration_s) d from st where app not in ('Unknown','') group by 1,2")
src.execute("""create or replace temp table ht as select household_id, arg_max(app, d) top_app, max(d)/sum(d) top_share,
  case when max(d)/sum(d) >= 0.9 then 'High' when max(d)/sum(d) >= 0.6 then 'Medium' else 'Low' end conf from hk group by 1""")
src.execute("create or replace temp table sa as select distinct title, app from st where app not in ('Unknown','') and title is not null")
guess_sql = """
with u as (select row_number() over () id, household_id, title, duration_s, {real} as real from st where {where}),
cand as (select u.id, h.app, h.d from u join sa on sa.title = u.title join hk h on h.household_id = u.household_id and h.app = sa.app),
best as (select id, arg_max(app, d) app from cand group by 1)
select u.*, coalesce(b.app, t.top_app) as guess, coalesce(t.conf, 'No guess') as conf
from u left join best b using (id) left join ht t using (household_id)"""
unk = src.sql(f"""select conf, count(*) records, sum(duration_s)/3600.0 as hrs, count(distinct household_id) homes
  from ({guess_sql.format(real="null", where="app = 'Unknown'")}) group by 1""").df()
save("unknown_guess", unk)
save("unknown_guess_apps", src.sql(f"""select conf, guess as app, sum(duration_s)/3600.0 as hrs
  from ({guess_sql.format(real="null", where="app = 'Unknown'")}) where guess is not null group by 1,2""").df())
# accuracy test: pretend we don't know the app on records where we do, and check the guess
save("unknown_guess_test", src.sql(f"""select conf, round(100*avg((guess = real)::int),1) pct_correct, count(*) records
  from ({guess_sql.format(real="app", where="app not in ('Unknown','') and title is not null")}) group by 1""").df())

print(f"done in {time.time()-t0:.0f}s -> {OUT}")
