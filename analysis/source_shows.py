"""Shows Night Harbor's real viewers (5+ min) watched before the premiere, vs all TV homes (lift). Feeds the spider web.
Run from the data folder (start.py does this): writes analysis/harbor_source_shows.csv"""
import duckdb
con = duckdb.connect('panel.duckdb'); con.sql("SET TimeZone='UTC'")
df = con.sql("""
with fans as (select household_id from hh where tuned_in_5min),
tv as (select household_id from hh where pre_hours>0 or total_hours>0),
w as (select distinct household_id, program_title__curr p from viewing where viewership_type='content'
      and interval_start_ts < epoch('2025-06-11 01:00'::timestamptz) and program_title__curr not in ('Night Harbor'))
select p as title, any_value(net) network,
  count(*) filter (where household_id in (select * from fans)) fans,
  round(100.0*count(*) filter (where household_id in (select * from fans))/(select count(*) from fans),1) pct_of_fans,
  round(100.0*count(*)/(select count(*) from tv),1) pct_of_all
from w left join (select program_title__curr p, mode(network) net from viewing where network is not null group by 1) n using(p)
group by 1 having fans>=40 order by pct_of_fans desc limit 40""").df()
df['lift'] = (df.pct_of_fans / df.pct_of_all).round(1)
df.to_csv('analysis/harbor_source_shows.csv', index=False)
print(f"harbor_source_shows.csv: {len(df)} shows")
