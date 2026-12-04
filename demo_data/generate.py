"""Generate a fully synthetic TV-viewing panel for the Viewproof demo.

Everything here is invented: the households, the networks, the apps, the shows and the "Night Harbor" promo campaign.
The data has the same shape as a typical TV-measurement panel (one row per viewing record or ad exposure) and it
deliberately contains the traps Viewproof is built to catch:

  * flippers: most "viewers" of the premiere watched for under a minute
  * the ads mostly reached heavy viewers of the promoting network, so a raw exposed-vs-unexposed comparison overstates the effect
  * what a home watches predicts who becomes a fan much better than demographics do
  * episodes 2-3 have no episode number, a big share of app viewing has the app name "Unknown",
    some households list 10+ people, some households have no viewing at all, timestamps are UTC

Run:  python demo_data/generate.py [--homes 30000] [--out data]
Writes  <out>/viewership/parquet/part-*.parquet  and  <out>/demographics/parquet/demographics.parquet
"""
import argparse, os, time, zlib
import numpy as np, pandas as pd, pyarrow as pa, pyarrow.parquet as pq

ap = argparse.ArgumentParser()
ap.add_argument("--homes", type=int, default=30000)
ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data"))
ap.add_argument("--seed", type=int, default=7)
A = ap.parse_args()
rng = np.random.default_rng(A.seed)
t0 = time.time()

ET = 4 * 3600                                   # Eastern (summer) = UTC-4
START = int(pd.Timestamp("2025-04-01", tz="UTC").timestamp())
DAYS = 91
def et(ts):                                     # "2025-06-10 21:00" Eastern -> unix seconds (UTC)
    return int(pd.Timestamp(ts, tz="UTC").timestamp()) + ET

PREMIERE = et("2025-06-10 21:00")
ADS_FROM, ADS_TO = et("2025-05-20 00:00"), PREMIERE

# ------------------------------------------------------------------------------------------- the fictional TV world
CL = ["gameshow", "reality", "crime", "drama", "comedy", "cooking", "news", "sports", "kids", "docs", "talk", "music"]
GENRES = {"gameshow": ["Game Show", "Competition"], "reality": ["Reality"], "crime": ["Crime", "Thriller & Suspense"],
          "drama": ["Drama"], "comedy": ["Comedy"], "cooking": ["Food", "Competition", "Reality"], "news": ["News"],
          "sports": ["Sports"], "kids": ["Kids", "Animation"], "docs": ["Documentary"], "talk": ["Talk Show"], "music": ["Music"]}
NETS = ["NSTV", "MERIDIAN", "ATLAS", "CRESCENT", "SUMMIT", "ARENA", "NEWS24", "KIDZONE"]
APPS = ["Vidora", "FlixHub", "StreamBox", "PlayNow", "Orbit+", "LiveLine", "Tubewave", "NSTV Now", "Meridian+", "KidzPlay"]
WORDS = {
    "gameshow": (["Big", "Final", "Lucky", "Million", "Speed", "Double", "Golden", "Snap"], ["Answer", "Spin", "Round", "Jackpot", "Buzzer", "Quiz", "Wheel", "Showdown"]),
    "reality": (["Island", "Wedding", "Ranch", "House", "Love", "City", "Desert", "Summer"], ["Rules", "Swap", "Stories", "Season", "Life", "Rescue", "Escape", "Diaries"]),
    "crime": (["Cold", "Blue", "Silent", "Dark", "Hidden", "Iron", "Last", "Night"], ["Evidence", "Precinct", "Witness", "Verdict", "Files", "Badge", "Line", "Trail"]),
    "drama": (["Saint", "River", "Willow", "Grand", "Second", "Harper", "North", "Open"], ["Hospital", "Heights", "Street", "Family", "Hearts", "Valley", "Road", "Lane"]),
    "comedy": (["Office", "Roommate", "Neighbor", "Weekend", "Uncle", "Family", "Late", "Small"], ["Problems", "Rules", "Plans", "Club", "Hours", "Talk", "Troubles", "Life"]),
    "cooking": (["Kitchen", "Grill", "Bake", "Street Food", "Pasta", "Spice", "Dinner", "Dessert"], ["Battle", "Masters", "Rush", "Kings", "Challenge", "Wars", "Duel", "Academy"]),
    "news": (["Morning", "Evening", "Weekend", "Midday", "Nightly", "World", "Metro", "Capitol"], ["Report", "Briefing", "Update", "Edition", "Desk", "Today", "Live", "Wire"]),
    "sports": (["Game", "Field", "Court", "Fight", "Golf", "Race", "Pro", "College"], ["Night", "Center", "Live", "Weekly", "Zone", "Pass", "Recap", "Countdown"]),
    "kids": (["Robo", "Bunny", "Space", "Tiny", "Dino", "Ocean", "Magic", "Puppy"], ["Pals", "Squad", "Friends", "Adventures", "Crew", "School", "Patrol", "Town"]),
    "docs": (["Planet", "Wild", "Ancient", "Deep", "Hidden", "Mega", "Lost", "Frozen"], ["Earth", "Secrets", "Machines", "Worlds", "Empires", "Oceans", "Cities", "Wonders"]),
    "talk": (["Late", "Daily", "Sunday", "Real", "Open", "Prime", "Coffee", "After"], ["Show", "Talk", "Couch", "Hour", "Table", "Lounge", "Chat", "Panel"]),
    "music": (["Voice", "Stage", "Star", "Pop", "Country", "Dance", "Rock", "Live"], ["Search", "Awards", "Nights", "Battle", "Idols", "Factor", "Sessions", "Tour"]),
}
# shows that matter for the story (all fictional): (title, cluster, network, popularity boost, carries the promo?)
NAMED = [
    ("Quiz Night Live", "gameshow", "NSTV", 3.0, True),        # the lead-in, right before the premiere
    ("Kitchen Clash", "cooking", "NSTV", 3.0, True),
    ("Brick Builders", "reality", "NSTV", 2.2, True),
    ("Chef's Secret Shift", "cooking", "NSTV", 1.8, True),
    ("Masked Voices", "music", "NSTV", 2.5, True),
    ("The Cleanup Crew", "drama", "NSTV", 2.0, True),
    ("Most Wanted Files", "crime", "NSTV", 1.8, True),
    ("Farm Hearts", "reality", "NSTV", 1.6, True),
    ("Alert Unit", "crime", "NSTV", 1.8, True),
    ("NSTV Evening News", "news", "NSTV", 2.0, False),
    ("Arena Awards Night", "music", "ARENA", 1.5, True),        # one-off special that carried promos (worked worst)
    ("Second Chances", "drama", "MERIDIAN", 1.4, False),       # placebo premieres: never promoted
    ("Tidewater", "drama", None, 1.4, False),                  # (app original on Vidora)
    ("First Timers", "reality", "CRESCENT", 1.4, False),
    ("Night Harbor", "crime", "NSTV", 0.0, False),             # the new show being promoted (only from its premiere on)
]
PLACEBO = {"Second Chances": et("2025-06-12 21:00"), "Tidewater": et("2025-06-13 12:00"), "First Timers": et("2025-06-15 20:00")}
ONE_NIGHT = {"Arena Awards Night": et("2025-06-08 20:00")}

shows, used = [], set()
for t, c, n, boost, promo in NAMED:
    shows.append(dict(title=t, cl=c, network=n, app="Vidora" if n is None else None, pop=boost, promo=promo))
    used.add(t)
for c in CL:
    a, b = WORDS[c]
    combos = [f"{x} {y}" for x in a for y in b]
    rng.shuffle(combos)
    for t in combos[:40]:
        if t in used:
            continue
        used.add(t)
        streaming_only = rng.random() < 0.15
        net = None if streaming_only else ("KIDZONE" if c == "kids" else "NEWS24" if c == "news" and rng.random() < .5 else
                                           "ARENA" if c == "sports" else rng.choice(NETS[:5], p=[.16, .24, .22, .2, .18]))
        shows.append(dict(title=t, cl=c, network=net, app=rng.choice(APPS[:7]) if streaming_only else None, pop=None, promo=False))
S = pd.DataFrame(shows)
rank = rng.permutation(len(S)) + 1
S["pop"] = (S["pop"] * .45).fillna(pd.Series(1.6 / rank ** 0.6, index=S.index)).astype(float)
S["ci"] = S.cl.map({c: i for i, c in enumerate(CL)})
S["linear"] = S.network.notna()
S["season"] = rng.integers(1, 9, len(S)).astype(str)
S["cid"] = [f"cnt_{i:06d}" for i in rng.choice(np.arange(1000, 99000), len(S), replace=False)]
gid = {g: str(100 + zlib.crc32(g.encode()) % 800) for c in GENRES for g in GENRES[c]}
S["genres"] = [[{"genre_id": gid[g], "name": g} for g in GENRES[c]] for c in S.cl]
for name in list(PLACEBO) + ["Night Harbor"]:   # new shows: season 1, only from their premiere on
    S.loc[S.title == name, "season"] = "1"
S.loc[S.title == "Night Harbor", "genres"] = pd.Series([[{"genre_id": gid[g], "name": g} for g in ["Crime", "Thriller & Suspense", "Drama"]]],
                                                     index=S.index[S.title == "Night Harbor"])
regular = ~S.title.isin(list(PLACEBO) + list(ONE_NIGHT) + ["Night Harbor"])
print(f"{len(S)} shows")

# ------------------------------------------------------------------------------------------- households
N = A.homes
hid = np.array([f"hh_{i:07d}" for i in rng.choice(np.arange(1, 9_999_999), N, replace=False)])
size = rng.choice([1, 2, 3, 4, 5, 6, 7, 8, 11, 12, 14], N, p=[.27, .33, .15, .12, .05, .025, .01, .005, .02, .012, .008])
kids = (size >= 3) & (rng.random(N) < .6)
older = rng.random(N) < np.where(kids, .05, .35)          # someone 65+
age_cols = ["n_0_to_9_years", "n_10_to_19_years", "n_20_to_24_years", "n_25_to_34_years", "n_35_to_44_years",
            "n_45_to_54_years", "n_55_to_64_years", "n_65_to_74_years", "n_75_to_100_years"]
ages = np.zeros((N, 9), int)
for i in range(N):
    n_adult = size[i] - (rng.integers(1, size[i]) if kids[i] and size[i] > 1 else 0)
    n_kid = size[i] - n_adult
    if n_kid:
        np.add.at(ages[i], rng.integers(0, 2, n_kid), 1)
    p = np.array([0, 0, .08, .2, .2, .18, .16, .1, .08]) if not older[i] else np.array([0, 0, 0, .02, .03, .05, .2, .45, .25])
    np.add.at(ages[i], rng.choice(9, n_adult, p=p / p.sum()), 1)
male = rng.binomial(size, .49)
eth = rng.choice(5, N, p=[.6, .13, .16, .06, .05])
inc_cols = ["n_household_income_0000_to_20000", "n_household_income_20000_to_30000", "n_household_income_30000_to_40000",
            "n_household_income_40000_to_50000", "n_household_income_50000_to_75000", "n_household_income_75000_to_100000",
            "n_household_income_100000_to_125000", "n_household_income_125000_to_150000", "n_household_income_150000_to_200000",
            "n_household_income_200000_to_1000000000"]
inc = rng.choice(10, N, p=[.09, .08, .08, .08, .17, .13, .11, .08, .09, .09])
demo = pd.DataFrame({"household_id": hid, "n_male": male, "n_female": size - male})
for j, c in enumerate(age_cols):
    demo[c] = ages[:, j]
for j, c in enumerate(["n_white", "n_black", "n_hispanic", "n_asian", "n_other_ethnicity"]):
    demo[c] = np.where(eth == j, size, 0)
for j, c in enumerate(inc_cols):
    demo[c] = (inc == j).astype(int)
demo = demo.astype({c: "int32" for c in demo.columns if c != "household_id"})

# hidden habits (these drive viewing; demographics only nudge them a little)
active = rng.random(N) > .11                                   # ~11% of homes show no viewing at all
intensity = rng.lognormal(0, .9, N)                            # how much TV a home watches
stream = rng.beta(.9, .9, N)                                   # share of viewing through apps
taste = rng.dirichlet(np.full(len(CL), .25), N)                # what a home likes
taste[:, CL.index("kids")] += kids * .25
taste[:, CL.index("news")] += older * .15
taste[:, CL.index("talk")] += older * .06
taste /= taste.sum(1, keepdims=True)
nstv_love = rng.lognormal(0, .8, N) * (1 + 2.5 * (taste[:, CL.index("gameshow")] + taste[:, CL.index("cooking")] + taste[:, CL.index("reality")]))
app_alpha = rng.choice([.01, .2, 3], N, p=[.55, .27, .18])     # loyal to one app ... spread across many
app_pref = np.array([rng.dirichlet(np.full(len(APPS), app_alpha[i])) + 1e-6 for i in range(N)])
app_pref[kids, -1] += .3                                       # KidzPlay (last app) for homes with kids
APP_ARR = np.array(APPS, object)
zips = np.array([f"{z:05d}" for z in rng.integers(1001, 99950, N)])
dev = np.array([f"dev_{i:07d}" for i in rng.choice(np.arange(1, 9_999_999), N, replace=False)])
adv = np.array([f"adv_{i:07d}" for i in rng.choice(np.arange(1, 9_999_999), N, replace=False)])

# ------------------------------------------------------------------------------------------- everyday viewing
rows = {k: [] for k in ["h", "show", "start", "dur", "streaming", "app"]}
hour_p = np.array([1, .6, .4, .3, .3, .4, 1.2, 2, 2.2, 2, 1.8, 1.8, 2, 2, 2, 2.2, 2.6, 3.2, 4, 5.5, 7.5, 8, 6.5, 3.5])
hour_p /= hour_p.sum()
day_off = np.arange(DAYS) * 86400
lin_idx = np.where(S.linear & regular)[0]
all_idx = np.where(regular)[0]
pop = S["pop"].values; ci = S.ci.values; is_nstv = (S.network == "NSTV").values; orig = S.app.notna().values
show_app = S.app.values
for i in np.where(active)[0]:
    n = rng.poisson(40 * intensity[i]) + 3
    w_base = pop * (.012 + taste[i, ci]) * np.where(is_nstv, nstv_love[i], 1)
    is_str = rng.random(n) < stream[i]
    k_lin, k_str = (~is_str).sum(), is_str.sum()
    w = w_base[lin_idx]; pick_lin = lin_idx[np.searchsorted(np.cumsum(w) / w.sum(), rng.random(k_lin))]
    w = w_base[all_idx] * np.where(orig[all_idx], 1.2, 1); pick_str = all_idx[np.searchsorted(np.cumsum(w) / w.sum(), rng.random(k_str))]
    picks = np.concatenate([pick_lin, pick_str])
    st_ = np.concatenate([np.zeros(k_lin, bool), np.ones(k_str, bool)])
    t = START + rng.choice(day_off, n) + rng.choice(24, n, p=hour_p) * 3600 + ET + rng.integers(0, 3600, n)
    flip = rng.random(n) < .55
    d = np.where(flip, rng.lognormal(2.6, .9, n), rng.lognormal(7.0, .8, n)).clip(2, 4 * 3600).astype(int)
    cdf = np.cumsum(app_pref[i]) / app_pref[i].sum()
    hh_app = APP_ARR[np.minimum(np.searchsorted(cdf, rng.random(n)), len(APPS) - 1)]
    own = show_app[picks]
    a = np.where(st_, np.where(pd.notna(own), own, hh_app), None)
    rows["h"].append(np.full(n, i)); rows["show"].append(picks); rows["start"].append(t); rows["dur"].append(d)
    rows["streaming"].append(st_); rows["app"].append(a)
V = pd.DataFrame({k: np.concatenate(v) for k, v in rows.items()})
print(f"everyday viewing: {len(V):,} records ({time.time() - t0:.0f}s)")

# placebo premieres and the one-off special: who watches depends on habits only, never on the promo
def event_rows(show_name, when, prob, linear=True):
    s = S.index[S.title == show_name][0]
    who = np.where(active & (rng.random(N) < prob))[0]
    flip = rng.random(len(who)) < .55
    d = np.where(flip, rng.lognormal(2.6, .9, len(who)), rng.lognormal(7.4, .5, len(who))).clip(2, 3600).astype(int)
    is_s = (~np.full(len(who), linear)) | (rng.random(len(who)) < stream[who] * .3)
    return pd.DataFrame({"h": who, "show": s, "start": when + rng.integers(0, 1800, len(who)) + np.where(is_s, rng.integers(0, 5 * 86400, len(who)), 0),
                         "dur": d, "streaming": is_s, "app": np.where(is_s, "Vidora" if not linear else "Meridian+", None)}), s

ci_ = lambda c: taste[:, CL.index(c)]
ev = []
for name, when in PLACEBO.items():
    cl = S.cl[S.title == name].iloc[0]
    p = (.02 + .5 * ci_(cl)) * np.clip(intensity, 0, 4) * .5 * (np.where(name == "Tidewater", stream, 1 - stream) + .2)
    ev.append(event_rows(name, when, p, linear=name != "Tidewater")[0])
p = (.03 + .4 * ci_("music") + .2 * ci_("sports")) * np.clip(intensity, 0, 4) * .6 * (1 - stream + .1)
arena_df, arena_s = event_rows("Arena Awards Night", ONE_NIGHT["Arena Awards Night"], p)
ev.append(arena_df)
V = pd.concat([V] + ev, ignore_index=True)

# ------------------------------------------------------------------------------------------- the promo campaign
# Ads air inside NSTV shows (and the awards special) in the three weeks before the premiere, mostly on regular TV.
promo_shows = set(S.index[S.promo])
in_window = (V.start >= ADS_FROM) & (V.start < ADS_TO) & V.show.isin(promo_shows) & (V.dur >= 60)
p_ad = np.where(V.streaming, .02, .3)
hit = in_window & (rng.random(len(V)) < p_ad)
host = V[hit]
brand = np.where(rng.random(len(host)) < .8, "Night Harbor", "Quiz Night Live")
ad_ct = np.where(host.streaming, "Streaming", np.where(rng.random(len(host)) < .12, "Unknown", "Linear TV"))
ads = pd.DataFrame({"h": host.h.values, "start": (host.start.values + np.minimum(host.dur.values // 2, 3000)),
                    "brand": brand, "content_type": ad_ct, "network": [S.network[s] or "NSTV" for s in host.show]})
ads_pre = np.bincount(ads.h[ads.brand == "Night Harbor"], minlength=N)
print(f"ads: {len(ads):,} exposures, {(ads_pre > 0).sum():,} homes saw a Night Harbor ad")

# ------------------------------------------------------------------------------------------- premiere night and episodes 2-3
lin_hours = np.zeros(N); np.add.at(lin_hours, V.h[~V.streaming], V.dur[~V.streaming] / 3600)
nstv_hours = np.zeros(N); nstv_mask = V.show.isin(set(S.index[S.network == "NSTV"])).values
np.add.at(nstv_hours, V.h[nstv_mask], V.dur[nstv_mask] / 3600)
appeal = 2.6 * ci_("crime") + 1.4 * ci_("gameshow") + 1.2 * ci_("reality") + 1.1 * ci_("cooking") - .8 * ci_("kids") - .6 * ci_("news")
sig = lambda z: 1 / (1 + np.exp(-z))
lead_p = active * sig(-5.2 + 6 * ci_("gameshow") + .55 * np.log1p(nstv_hours) + .2 * np.log(intensity))
lead = rng.random(N) < lead_p
ad_boost = .45 * np.minimum(ads_pre, 3) / 3 + .1 * (ads_pre > 0)       # the real (small) effect of the promo
real_p = active * sig(-6.9 + 3.2 * appeal + 2.4 * lead + .95 * np.log1p(nstv_hours) + ad_boost)
real1 = rng.random(N) < real_p
flip_p = active * ~real1 * sig(-3.3 + .45 * np.log1p(lin_hours) + .9 * np.log1p(nstv_hours) + 1.6 * lead) * (1 - .6 * stream)
flip1 = rng.random(N) < flip_p
real2 = active & ((real1 & (rng.random(N) < .62)) | (~real1 & (rng.random(N) < real_p * .55)))
real3 = active & ((real2 & (rng.random(N) < .7)) | (~real2 & (rng.random(N) < real_p * .45)))
flip23 = active & ~real2 & (rng.random(N) < flip_p * .5)

EP_IDS = {1: ("cnt_900101", "cnt_900102"), 2: ("cnt_900201", "cnt_900202"), 3: ("cnt_900301", "cnt_900302")}
LEAD_IDS = ("cnt_900001", "cnt_900002")
nh = S.index[S.title == "Night Harbor"][0]
lead_s = S.index[S.title == "Quiz Night Live"][0]
special = []
def watch(mask, show, when, minutes, ep, ids, real):
    who = np.where(mask)[0]
    late = rng.random(len(who)) < stream[who] * .7                      # app viewers often catch up later
    d = (np.where(real, rng.uniform(5, max(minutes, 6), len(who)) * 60, np.where(rng.random(len(who)) < .8, rng.integers(3, 59, len(who)), rng.integers(60, 299, len(who))))).astype(int)
    special.append(pd.DataFrame({"h": who, "show": show, "start": when + np.where(late, rng.integers(3600, 6 * 86400, len(who)), rng.integers(0, 300, len(who))),
                                 "dur": d, "streaming": late, "app": np.where(late, "NSTV Now", None), "ep": ep,
                                 "cid": np.where(late, ids[1], ids[0])}))
watch(lead, lead_s, PREMIERE - 3600, 58, "1", LEAD_IDS, True)
watch(real1, nh, PREMIERE, 60, "1", EP_IDS[1], True); watch(flip1, nh, PREMIERE, 1, "1", EP_IDS[1], False)
for e, (r, f) in {2: (real2, flip23), 3: (real3, flip23 & (rng.random(N) < .7))}.items():
    when = PREMIERE + 7 * 86400 * (e - 1)
    watch(r, nh, when, 60, "", EP_IDS[e], True); watch(f, nh, when, 1, "", EP_IDS[e], False)     # episode number missing (trap)
SP = pd.concat(special, ignore_index=True)
SP["season"] = np.where(SP.show == lead_s, "3", "1")
print(f"premiere: {real1.sum():,} real viewers, {flip1.sum():,} flippers, lead-in {lead.sum():,} ({time.time() - t0:.0f}s)")

# ------------------------------------------------------------------------------------------- write the panel
V["ep"] = None; V["cid"] = S.cid.values[V.show]; V["season"] = S.season.values[V.show]
V = pd.concat([V, SP], ignore_index=True)
V = V[(V.start >= START) & (V.start < START + DAYS * 86400)]
gen_ep = ((V.start - START) // (7 * 86400) + 1).astype(str)
V["ep"] = V.ep.where(V.ep.notna(), gen_ep)
for name, when in PLACEBO.items():           # placebo premieres are episode 1
    m = V.show == S.index[S.title == name][0]; V.loc[m, "ep"] = "1"
unknown = V.streaming & (V.app.notna()) & (V.app != "NSTV Now") & (rng.random(len(V)) < .31)
V.loc[unknown, "app"] = "Unknown"

def ts_hour(x):
    return pd.to_datetime(x, unit="s", utc=True).strftime("%Y%m%d_%H")

content = pd.DataFrame({
    "viewership_type": "content", "country": "USA", "yyyymmdd_hh": ts_hour(V.start.values), "sdid": dev[V.h], "sdadid": adv[V.h],
    "interval_start_ts": V.start.astype("int64").values, "interval_end_ts": (V.start + V.dur).astype("int64").values, "duration_s": V.dur.astype("int64").values,
    "ad_id": None, "ad_name": None, "ad_start_ts": pd.array([pd.NA] * len(V), "Int64"), "ad_dur_s": pd.array([pd.NA] * len(V), "Int64"),
    "brand_name": None, "advertiser_name": None, "content_id": V.cid.values, "program_title__curr": S.title.values[V.show],
    "season": V.season.values, "episode": V.ep.values,
    "release_date": [None] * len(V), "network": np.where(V.streaming, None, S.network.values[V.show]),
    "genres": S.genres.values[V.show], "application": np.where(V.streaming, V.app, None),
    "content_type": np.where(V.streaming, "Streaming", "Linear TV"), "timeshift_type": None, "postal_code": zips[V.h], "household_id": hid[V.h]})
content["release_date"] = pd.to_datetime(V.start.values - rng.integers(0, 20, len(V)) * 86400, unit="s").strftime("%Y-%m-%d")
ad_ids = {"Night Harbor": "ad_77001", "Quiz Night Live": "ad_77002"}
adrows = pd.DataFrame({
    "viewership_type": "ad", "country": "USA", "yyyymmdd_hh": ts_hour(ads.start.values), "sdid": dev[ads.h], "sdadid": adv[ads.h],
    "interval_start_ts": ads.start.astype("int64").values, "interval_end_ts": (ads.start + 30).astype("int64").values, "duration_s": np.full(len(ads), 30, "int64"),
    "ad_id": ads.brand.map(ad_ids).values, "ad_name": (ads.brand + " :30 promo").values,
    "ad_start_ts": pd.array(ads.start.values, "Int64"), "ad_dur_s": pd.array(np.full(len(ads), 30), "Int64"),
    "brand_name": ads.brand.values, "advertiser_name": "NSTV Network", "content_id": None, "program_title__curr": None, "season": None, "episode": None,
    "release_date": None, "network": np.where(ads.content_type == "Linear TV", ads.network, None), "genres": None, "application": None,
    "content_type": ads.content_type.values, "timeshift_type": None, "postal_code": zips[ads.h], "household_id": hid[ads.h]})
allrows = pd.concat([content, adrows], ignore_index=True).sort_values("interval_start_ts", kind="stable").reset_index(drop=True)

genre_t = pa.list_(pa.struct([("genre_id", pa.string()), ("name", pa.string())]))
schema = pa.schema([(c, pa.string()) for c in ["viewership_type", "country", "yyyymmdd_hh", "sdid", "sdadid"]] +
                   [(c, pa.int64()) for c in ["interval_start_ts", "interval_end_ts", "duration_s"]] +
                   [("ad_id", pa.string()), ("ad_name", pa.string()), ("ad_start_ts", pa.int64()), ("ad_dur_s", pa.int64())] +
                   [(c, pa.string()) for c in ["brand_name", "advertiser_name", "content_id", "program_title__curr", "season", "episode", "release_date", "network"]] +
                   [("genres", genre_t)] + [(c, pa.string()) for c in ["application", "content_type", "timeshift_type", "postal_code", "household_id"]])
vdir, ddir = os.path.join(A.out, "viewership", "parquet"), os.path.join(A.out, "demographics", "parquet")
os.makedirs(vdir, exist_ok=True); os.makedirs(ddir, exist_ok=True)
for f in os.listdir(vdir):
    os.remove(os.path.join(vdir, f))
parts = np.array_split(np.arange(len(allrows)), 4)
for j, idx in enumerate(parts):
    pq.write_table(pa.Table.from_pandas(allrows.iloc[idx], schema=schema, preserve_index=False), os.path.join(vdir, f"part-{j}.parquet"))
pq.write_table(pa.Table.from_pandas(demo, preserve_index=False), os.path.join(ddir, "demographics.parquet"))
print(f"wrote {len(allrows):,} rows for {N:,} households to {A.out}  ({time.time() - t0:.0f}s)")
