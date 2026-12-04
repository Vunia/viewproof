-- One row per household: April (pre-campaign) habits, ad exposure before the premiere, and Night Harbor/Quiz Night Live viewing.
SET TimeZone='UTC';
create or replace table hh as
with pre as (
  select household_id,
    sum(duration_s)/3600.0 pre_hours,
    coalesce(sum(duration_s) filter(where network='NSTV'),0)/3600.0 pre_nstv_hours,
    coalesce(sum(duration_s) filter(where content_type='Streaming'),0)/3600.0 pre_stream_hours,
    coalesce(sum(duration_s) filter(where list_contains(list_transform(genres, lambda g: g.name),'Game Show')),0)/3600.0 pre_gameshow_hours,
    coalesce(sum(duration_s) filter(where list_contains(list_transform(genres, lambda g: g.name),'Reality')),0)/3600.0 pre_reality_hours,
    count(distinct yyyymmdd_hh[1:8]) pre_active_days
  from viewing where viewership_type='content' and interval_start_ts < epoch('2025-05-01'::timestamptz) group by 1),
allv as (select household_id, sum(duration_s)/3600.0 total_hours, count(distinct yyyymmdd_hh[1:8]) active_days,
    coalesce(sum(duration_s) filter(where content_type='Streaming'),0)/nullif(sum(duration_s),0) stream_share
  from viewing where viewership_type='content' group by 1),
ads as (select household_id,
    count(*) filter (where brand_name='Night Harbor' and interval_start_ts < epoch('2025-06-11 01:00'::timestamptz)) harbor_ads_pre,
    count(*) filter (where brand_name='Quiz Night Live' and interval_start_ts < epoch('2025-06-11 01:00'::timestamptz)) quiz_ads_pre,
    count(*) total_ads
  from viewing where viewership_type='ad' group by 1),
harbor as (select household_id, sum(duration_s)/60.0 harbor_ep1_min from viewing where content_id in ('cnt_900101','cnt_900102') group by 1),
harbor_any as (select household_id, sum(duration_s)/60.0 harbor_all_min from viewing where program_title__curr='Night Harbor' group by 1),
quiz as (select household_id, sum(duration_s)/60.0 quiz_ep1_min from viewing where content_id in ('cnt_900001','cnt_900002') group by 1)
select d.*,
  coalesce(pre_hours,0) pre_hours, coalesce(pre_nstv_hours,0) pre_nstv_hours, coalesce(pre_stream_hours,0) pre_stream_hours,
  coalesce(pre_gameshow_hours,0) pre_gameshow_hours, coalesce(pre_reality_hours,0) pre_reality_hours, coalesce(pre_active_days,0) pre_active_days,
  coalesce(total_hours,0) total_hours, coalesce(active_days,0) active_days, stream_share,
  coalesce(harbor_ads_pre,0) harbor_ads_pre, coalesce(quiz_ads_pre,0) quiz_ads_pre, coalesce(total_ads,0) total_ads,
  coalesce(harbor_ep1_min,0) harbor_ep1_min, coalesce(harbor_all_min,0) harbor_all_min, coalesce(quiz_ep1_min,0) quiz_ep1_min,
  harbor_ep1_min is not null tuned_in, coalesce(harbor_ep1_min,0)>=5 tuned_in_5min
from demographics d left join pre using(household_id) left join allv using(household_id) left join ads using(household_id)
left join harbor using(household_id) left join harbor_any using(household_id) left join quiz using(household_id);
