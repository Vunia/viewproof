"""Did the Night Harbor promos make households watch? Compare exposed vs unexposed households that had the same viewing habits
(coarsened exact matching), then repeat on shows NSTV did not advertise (placebo) to check the method."""
import duckdb, numpy as np, pandas as pd
con = duckdb.connect('panel.duckdb'); con.sql("SET TimeZone='UTC'")
con.sql("""create or replace table hh_extra as
with c as (select household_id,
  sum(duration_s) filter (where interval_start_ts between epoch('2025-05-01'::timestamptz) and epoch('2025-06-11 01:00'::timestamptz))/3600.0 mj_hours,
  coalesce(sum(duration_s) filter (where network='NSTV' and interval_start_ts between epoch('2025-05-01'::timestamptz) and epoch('2025-06-11 01:00'::timestamptz)),0)/3600.0 mj_nstv_hours,
  coalesce(sum(duration_s) filter (where content_type='Linear TV' and interval_start_ts between epoch('2025-06-08'::timestamptz) and epoch('2025-06-22'::timestamptz)),0)/3600.0 win_linear_hours,
  coalesce(sum(duration_s) filter (where interval_start_ts between epoch('2025-06-08'::timestamptz) and epoch('2025-06-22'::timestamptz)),0)/3600.0 win_hours,
  coalesce(sum(duration_s) filter (where program_title__curr='Second Chances' and season='1' and episode='1'),0)/60.0 chances_min,
  coalesce(sum(duration_s) filter (where program_title__curr='Tidewater' and season='1' and episode='1'),0)/60.0 tidewater_min,
  coalesce(sum(duration_s) filter (where program_title__curr='First Timers' and season='1' and episode='1'),0)/60.0 firsttimers_min
 from viewing where viewership_type='content' group by 1)
select * from c""")
df = con.sql("select h.*, coalesce(mj_hours,0) mj_hours, coalesce(mj_nstv_hours,0) mj_nstv_hours, coalesce(win_linear_hours,0) win_linear_hours, coalesce(win_hours,0) win_hours, coalesce(chances_min,0) chances_min, coalesce(tidewater_min,0) tidewater_min, coalesce(firsttimers_min,0) firsttimers_min from hh h left join hh_extra using(household_id)").df()
df['exposed'] = df.harbor_ads_pre > 0
for p in ['chances','tidewater','firsttimers']:
    df[f'placebo_{p}'] = df[f'{p}_min']>0; df[f'placebo_{p}_5'] = df[f'{p}_min']>=5
def b(x, edges): return np.digitize(x, edges)
df['s_nstv_apr'] = b(df.pre_nstv_hours, [1e-9, .25, 1, 3, 8])
df['s_nstv_mj']  = b(df.mj_nstv_hours,  [1e-9, .25, 1, 3, 8])
df['s_tv_apr']  = b(df.pre_hours,     [1e-9, 2, 10, 30, 80])
df['s_tv_mj']   = b(df.mj_hours,      [1e-9, 2, 10, 30, 80])
df['s_stream']  = b(df.stream_share.fillna(0), [.2, .5, .8])
df['s_win_lin'] = b(df.win_linear_hours, [1e-9, 1, 4, 10, 25])
df['s_win']     = b(df.win_hours,        [1e-9, 2, 8, 20])
import sys
strata = ['s_nstv_apr','s_nstv_mj','s_tv_apr','s_tv_mj','s_stream'] + (['s_win_lin','s_win'] if 'win' in sys.argv else [])
outcomes = {'Night Harbor ep1 (any)':'tuned_in','Night Harbor ep1 (5+ min)':'tuned_in_5min',
            'PLACEBO Second Chances (MERIDIAN)':'placebo_chances','PLACEBO Second Chances 5+':'placebo_chances_5','PLACEBO Tidewater (Vidora app)':'placebo_tidewater','PLACEBO Tidewater 5+':'placebo_tidewater_5','PLACEBO First Timers (CRESCENT)':'placebo_firsttimers','PLACEBO First Timers 5+':'placebo_firsttimers_5'}
def effect(d, y, B=100, seed=0):
    g = d.groupby(strata)
    cell = g.agg(n_e=('exposed','sum'), n=('exposed','size'))
    ok = cell[(cell.n_e>0)&(cell.n_e<cell.n)].index
    m = d.set_index(strata).loc[ok].reset_index()
    def est(m):
        r = m.groupby(strata+['exposed'])[y].mean().unstack()
        w = m[m.exposed].groupby(strata).size()
        r = r.loc[w.index]
        return (r[True]*w).sum()/w.sum(), (r[False]*w).sum()/w.sum()
    te, tc = est(m)
    rng = np.random.default_rng(seed); lifts=[]
    for _ in range(B):  # bootstrap households for a confidence interval
        s = m.sample(len(m), replace=True, random_state=rng.integers(1e9))
        try: a,c = est(s); lifts.append(a-c)
        except Exception: pass
    lo, hi = np.percentile(lifts, [2.5, 97.5])
    return dict(matched_exposed=int(m.exposed.sum()), exposed_rate=100*te, matched_control_rate=100*tc,
                lift_pts=100*(te-tc), ci=f"[{100*lo:.2f}, {100*hi:.2f}]", ratio=te/tc if tc else np.nan)
rows=[]
for name,y in outcomes.items():
    raw_e, raw_c = df[df.exposed][y].mean(), df[~df.exposed][y].mean()
    r = effect(df, y); r = {'outcome':name, 'raw_exposed':100*raw_e, 'raw_unexposed':100*raw_c, 'raw_ratio':raw_e/raw_c, **r}
    rows.append(r)
out = pd.DataFrame(rows)
pd.set_option('display.width',250); print(out.round(2).to_string(index=False))
out.to_csv('analysis/causal_results%s.csv' % ('_win' if 'win' in sys.argv else ''), index=False)
