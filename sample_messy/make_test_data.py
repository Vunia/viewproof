"""Makes the deliberately messy, synthetic test files for the Add data page. Run: python sample_messy/make_test_data.py
(start.py runs it after the app data is built, because the household files use ids from the demo panel.)

1. media_plan_messy.csv / test_media_plan_unstructured.csv - promo plans typed by hand: title lines, odd column names,
   typos, mixed dates and money formats, TBD values, a TOTAL row, blank rows, a duplicate, a show that doesn't exist.
2. ad_schedule_messy.txt - a free-text ad schedule, one spot per line, written five different ways.
3. client_households_messy.csv / test_customers_unstructured.csv - a client's customer export: notes above the table,
   household ids written five different ways, inconsistent capitals, junk ids, duplicates. About a third are real
   Night Harbor viewers, so adding it visibly changes the "Your data" numbers.
Every name, number and id here is invented."""
import os, random, duckdb

random.seed(42)
HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "..", "app", "data", "app.duckdb")


def write(name, text):
    open(os.path.join(HERE, name), "w", encoding="utf-8").write(text)


# ---------------------------------------------------------------- 1. media plans
write("media_plan_messy.csv", '''Programme,Chnl,Air date,Cost ($),Imps (000)
Masked Voicess,Nstv,06/12/2025,"$45,000","1,200"
Kitchen Clash,NSTV,2025-06-13,38000,950
brick builders ,nstv,June 14 2025,$30k,800
Arena Awards Night,ARENA,06/15/25,"$52,000","1,500"
Most Wanted Files,NSTV,2025-06-16,"$61,000",
Alert Unit,nstv,6/17/2025,"$70,000","2,100"
Kitchen Clash,NSTV,2025-06-13,38000,950
,,,,
Midnight Darts Live,ARENA,2025-06-18,"$5,000",90
Chefs Secret Shift,NSTV,06/19/2025,"$41,500","1,050"
''')
write("test_media_plan_unstructured.csv", '''NSTV Promo Plan - NIGHT HARBOR (season 1, wk 3-4)   *** DRAFT v3 ***
prepared by: media team   |   figures NOT final, pls check w/ finance

PROGRAMME NAME ,Net.,Flight Date,Budget,Est. Imps,notes
quiz night live ,nstv,7/1/2025,$22.5k,610,
The Cleanup crew,NSTV,2025-07-02, 18000 ,480,
Farm hearts,Nstv,July 3rd 2025,"$19,000",520,good fit?
Most Wanted Flies,NSTV,07/04/25,TBD,450,
ALERT UNIT,nstv,2025/07/05,"15,500 USD",430,
KITCHEN clash,NSTV,7/6/2025,$31k,"1,100",top performer last flight
Brick Builders ,Nstv,2025-07-07,$27000,870,
Masked Voices,NSTV,7/8/2025,"$24,000",n/a,
quiz night live ,nstv,7/1/2025,$22.5k,610,
Local News at 6,KXYZ,7/9/2025,$4k,95,regional test
Desert Escape,ATLAS,7-10-2025,$12k,300,
,,,,,
TOTAL,,,"$193,500",,
''')

# ---------------------------------------------------------------- 2. free-text ad schedule
write("ad_schedule_messy.txt", '''NSTV promo schedule - Night Harbor (draft from media team, pls check!!)
06/03/2025 8:12pm  Kitchen Clash   NSTV   30s
2025-06-04 21:05 | brick builders | nstv | :30
June 5 2025, 9.40 PM - Chefs Secret Shift (NSTV) 30 sec
6/5/25 20:15  The Cleanup Crew  NSTV 30s
06/03/2025 8:12pm  Kitchen Clash   NSTV   30s
2025-06-07 19:30 | farm hearts | Nstv | 15s
June 8th 2025 10pm  Most Wanted Files  NSTV  30
06/09/2025 20:45  Alert Unit  NSTV  30s
2025-06-09 21:30 | Masked Voicess | NSTV | 30s
June 10 2025 8:00 PM  Quiz Night Live  NSTV  30s
06/08/2025 8pm  Arena Awards Night  ARENA  30s
2025-06-08 18:00 | Midnight Darts Live | ARENA | 30s
call the planner re: budget before friday
''')

# ---------------------------------------------------------------- 3. customer lists (ids from the demo panel)
con = duckdb.connect(DB, read_only=True)
fans = [r[0] for r in con.sql("select household_id from households where tuned_in_5min order by household_id").fetchall()]
saw = [r[0] for r in con.sql("select household_id from households where saw_ad and not tuned_in_5min order by household_id").fetchall()]
rest = [r[0] for r in con.sql("select household_id from households where not saw_ad and not tuned_in_5min order by household_id").fetchall()]


def messy_id(h, i):
    n = h.split("_")[1]
    return [h, h.upper().replace("_", "-"), f"Household #{int(n)}", f"hh {n}", n][i % 5]


tiers = ["Gold", "gold", "GOLD ", "Silver", "silver", "Bronze", " bronze", "PLATINUM", "platinum"]
dates = ["2024-03-01", "03/15/2024", "April 2 2024", "2024/05/20", "1st June 2024", "12-01-2023", "", "TBD"]
spend = ["$12.99", "14.5", "", "$9", "19.99 USD", "$7.50", "n/a", "21"]

# simple list: clean header, ids in two styles
ids = random.sample(fans, 14) + random.sample(saw, 14) + random.sample(rest, 14)
random.shuffle(ids)
lines = [" HH ID,Loyalty tier,Signed up ,Monthly spend ($),Notes"]
for i, h in enumerate(ids):
    hid = h.upper().replace("_", "-") if i % 5 == 0 else h
    lines.append(f"{hid},{random.choice(['SILVER', ' gold ', 'silver', 'Bronze', 'Gold', ''])},{random.choice(dates[:6] + [''])},{random.choice(spend[:5])},{random.choice(['', '', 'call back', 'vip'])}")
write("client_households_messy.csv", "\n".join(lines) + "\n")

# unstructured export: notes above the table, ids five ways, duplicates, junk ids
ids = random.sample(fans, 20) + random.sample(saw, 20) + random.sample(rest, 20)
random.shuffle(ids)
lines = ["Customer export - Loyalty programme", "exported 2025-07-01 by CRM bot; do not edit", "",
         "Cust #,HOUSEHOLD,Joined,Plan,Spend/mo,Comments"]
for i, h in enumerate(ids):
    lines.append(f"C{1000 + i},{messy_id(h, i)},{random.choice(dates)},{random.choice(tiers)},{random.choice(spend)},{random.choice(['', '', 'vip', 'call back', 'moved?'])}")
lines.insert(10, lines[8])            # a duplicate customer
lines += ["C9998,unknown,2024-02-02,Gold,$12.99,", "C9999,HH-9999999,2024-02-03,Silver,14.5,test record", ",,,,,"]
write("test_customers_unstructured.csv", "\n".join(lines) + "\n")
print("written: 5 messy sample files in sample_messy/")
