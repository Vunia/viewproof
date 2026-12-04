"""Claim: the show a household watches (and where it saw the promo) predicts tune-in far better than demographics.
Tests: (1) tune-in by the show the ad aired in vs by demographic group; (2) held-out prediction (AUC), demographics-only vs shows-only."""
import duckdb, numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score
con = duckdb.connect('panel.duckdb'); con.sql("SET TimeZone='UTC'")
P = "interval_start_ts < epoch('2025-06-11 01:00'::timestamptz)"
pd.set_option('display.width', 250)
# (1) context show for each pre-premiere ad exposure: content watched by that household in the same hour (largest duration)
ctx = con.sql(f"""
with a as (select household_id, yyyymmdd_hh from viewing where viewership_type='ad' and brand_name='Night Harbor' and {P}),
c as (select household_id, yyyymmdd_hh, program_title__curr as show, sum(duration_s) s from viewing where viewership_type='content' group by 1,2,3 qualify row_number() over (partition by household_id, yyyymmdd_hh order by s desc)=1)
select a.household_id, coalesce(c.show,'(unknown - no content that hour)') as show from a left join c using(household_id, yyyymmdd_hh)""").df()
hh = con.sql("select household_id, tuned_in_5min::int y, tuned_in::int y_any from hh").df()
first = ctx.groupby('household_id').show.agg(lambda s: s.value_counts().index[0]).reset_index()   # main ad context per household
m = first.merge(hh, on='household_id')
by_show = m.groupby('show').agg(hh=('y','size'), tune5=('y','mean'), tune_any=('y_any','mean')).query('hh>=60').sort_values('tune5', ascending=False)
by_show[['tune5','tune_any']] *= 100
print("AD CONTEXT (exposed households, main show the Night Harbor ad aired in), shows with 60+ households"); print(by_show.round(2).to_string()); print()
by_show.round(2).to_csv('analysis/ad_context_tunein.csv')
# demographics among the same exposed households
d = con.sql("""select household_id, tuned_in_5min::int y,
 case when n_household_income_0000_to_20000+n_household_income_20000_to_30000+n_household_income_30000_to_40000=1 then 'income <40k'
      when n_household_income_40000_to_50000+n_household_income_50000_to_75000+n_household_income_75000_to_100000=1 then 'income 40-100k' else 'income 100k+' end income,
 case when n_65_to_74_years+n_75_to_100_years>0 then 'has 65+' when n_45_to_54_years+n_55_to_64_years>0 then 'oldest 45-64' when n_25_to_34_years+n_35_to_44_years>0 then 'oldest 25-44' else 'under 25 only' end age,
 case when n_hispanic>0 then 'Hispanic' when n_black>0 then 'Black' when n_asian>0 then 'Asian' when n_white>0 then 'White' else 'Other' end eth,
 case when n_0_to_9_years+n_10_to_19_years>0 then 'kids' else 'no kids' end kids
 from hh where harbor_ads_pre>0""").df()
print("DEMOGRAPHICS (same exposed households)")
dem_rows=[]
for col in ['income','age','eth','kids']:
    g = d.groupby(col).y.agg(['size','mean']); g['mean']*=100; print(g.round(2).to_string()); print()
    dem_rows += [(col, k, int(r['size']), r['mean']) for k, r in g.iterrows()]
pd.DataFrame(dem_rows, columns=['dimension','group','hh','tune5']).round(2).to_csv('analysis/demo_tunein_exposed.csv', index=False)
print(f"SPREAD tune5: shows {by_show.tune5.min():.2f}-{by_show.tune5.max():.2f}%  |  demographic groups {min(r[3] for r in dem_rows if r[2]>=60):.2f}-{max(r[3] for r in dem_rows if r[2]>=60):.2f}%\n")

# (2) prediction test on ALL households: April-to-June-10 viewing of top shows vs demographics
top = con.sql(f"""select program_title__curr as show from viewing where viewership_type='content' and {P} and program_title__curr not in ('Night Harbor')
  group by 1 order by count(distinct household_id) desc limit 300""").df().show.tolist()
con.register('top', pd.DataFrame({'show': top}))
X_show = con.sql(f"""select household_id, program_title__curr as show, sum(duration_s)/3600.0 h from viewing join top on program_title__curr=top.show
  where viewership_type='content' and {P} group by all""").df().pivot_table(index='household_id', columns='show', values='h', fill_value=0)
X_show = np.log1p(X_show); X_show.index = X_show.index.astype(object); X_show.columns = X_show.columns.astype(object)
demo_cols = [c for c in con.sql("select * from demographics limit 0").columns if c!='household_id']
base = con.sql("select household_id, tuned_in_5min::int y, tuned_in::int y_any, " + ",".join(demo_cols) + " from hh").df(); base['household_id']=base.household_id.astype(object); base=base.set_index('household_id')
X_show = X_show.reindex(base.index, fill_value=0)
X_dem = base[demo_cols].astype(float)
res=[]
for target in ['y','y_any']:
    y = base[target]
    idx_tr, idx_te = train_test_split(list(base.index), test_size=0.3, random_state=42, stratify=y)
    for name, X in [('Demographics only', X_dem), ('Shows watched only', X_show), ('Both', pd.concat([X_dem, X_show], axis=1))]:
        mdl = LogisticRegression(max_iter=3000, C=0.5).fit(X.loc[idx_tr], y.loc[idx_tr])
        p = mdl.predict_proba(X.loc[idx_te])[:,1]
        # top-10% targeting: share of real viewers captured
        te = pd.DataFrame({'p':p,'y':y.loc[idx_te].values}).sort_values('p', ascending=False)
        top10 = te.head(len(te)//10)
        res.append(dict(target='5+ min' if target=='y' else 'any', features=name, AUC=roc_auc_score(y.loc[idx_te], p),
                        top10pct_capture=100*top10.y.sum()/te.y.sum(), top10pct_rate=100*top10.y.mean(), base_rate=100*te.y.mean()))
r = pd.DataFrame(res); print("HELD-OUT PREDICTION (30% of homes the model never saw)"); print(r.round(3).to_string(index=False))
r.round(3).to_csv('analysis/prediction_test.csv', index=False)
