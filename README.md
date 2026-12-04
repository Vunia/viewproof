# Viewproof: TV data you can trust

**A trust layer for TV audience data.** Viewproof catches the traps in viewing data before they turn into wrong decisions, puts a confidence label on every answer, cleans the messy files marketers actually have, and shows where a new show's next viewers will come from.

Built at the **Samba TV hackathon (December 2026)** and reworked as a public demo.

### ▶ [Open the live demo](https://vunia.github.io/viewproof/)
Runs in your browser, nothing to install. Everything in it is **synthetic**: the homes, networks, shows and the "Night Harbor" campaign are invented (see [Data and privacy](#data-and-privacy)).

**Two versions are kept:**

| Version | What it is | Web demo | Code |
|---|---|---|---|
| **v2 (current)** | The redesign: one story in four steps, takeaway chart titles, plain-word trust labels | [Open v2](https://vunia.github.io/viewproof/) | [`v2.0`](https://github.com/Vunia/viewproof/tree/v2.0) |
| **v1** | The first public version, with the hackathon app's original layout: 8 pages (Dashboard, Insights, Explore, Planner, Ask…) | [Open v1](https://vunia.github.io/viewproof/v1/) | [`v1.0`](https://github.com/Vunia/viewproof/tree/v1.0) |

![Viewproof dashboard](docs/images/dashboard.png)

---

## The problem

TV viewing data looks precise, but the easy reading of it is usually wrong. In a typical campaign dataset:

- most "viewers" of a premiere only **flipped past it for a few seconds**;
- the homes that saw the promo were **already heavy TV watchers**, so a simple "saw the ad vs didn't" comparison makes the ads look several times stronger than they are;
- key fields are missing or mislabelled: no episode numbers, an "Unknown" streaming app, timestamps in UTC, households listing 10+ people.

Data teams know these traps. The people who make the ad decisions (marketers, planners, sales) often don't. **Viewproof is built for them.**

## What I found (on the demo data)

| Question | The easy answer | The honest answer |
|---|---|---|
| How many homes watched the premiere? | 5,409 tuned in | **1,300** watched 5+ minutes; 60% of "viewers" left within a minute |
| Did the promo work? | Ad viewers were **3.9×** more likely to watch | **1.7×**, comparing homes with the same viewing habits (checked with placebo shows that were never advertised, which come out at 1.0–1.4×) |
| How do we find the next fans? | Target by age and income | Target by **shows watched**: finds 54% of future fans in the top 10% of homes, vs 11% with demographics |
| Where do the fans come from? | (not asked) | The **lead-in show**: fans were 7.7× more likely than average to have watched it |

![Honest vs easy answer](docs/images/honest-vs-easy.png)

## What Viewproof does

The app tells one story in four steps, with a one-screen overview in front of it:

| Step | What you see |
|---|---|
| **Overview** | The headline, three numbers, the audience web and three actions, straight from the data |
| **1. What's wrong with the data** | The 3 traps that change the answer, 5 smaller ones, and a toggle that shows how the "who counts as a viewer" rule changes the count 4× |
| **2. The honest answer** | Switch between the easy and the honest ad effect; the viewer funnel, episodes and where the ad worked. The proof (placebo check, one home's story) sits one click away |
| **3. Where the next fans are** | Shows vs demographics at finding fans, the audience web for any show, and a planner that estimates real viewers from what each show really delivered |
| **4. Try your own file** | Drop in a messy media plan, ad schedule or customer list: it's cleaned, linked to the panel and only added after you approve |

Design rules: every chart title is its takeaway, **blue = the answer, grey = context, red = a warning**, and every chart carries a visible **trust label** ("Reliable", "Rough estimate" or "Misleading", how many homes it's based on and what the data misses). The full app adds an **Ask** page where Claude answers typed questions from a short summary of the numbers (never raw household data) and ends every answer with a confidence line.

![Step 1: the traps](docs/images/data-health.png)

### Cleaning messy files: rules, not guesswork
The demo files are deliberately messy: title lines above the table, typos in show names, five date formats, `$22.5k` and `"15,500 USD"`, `TBD` and `n/a`, TOTAL rows, duplicates, household ids written five different ways. Viewproof fixes each one with plain, checkable rules and shows exactly what it changed.

![Add data](docs/images/add-data.png)

## How it works

```
demo_data/generate.py   synthetic panel: 30,000 homes, ~1.7M viewing records, a promo campaign (Parquet)
        │
analysis/               DuckDB + pandas: household table, matched comparison with placebo checks,
        │               ad-context vs demographics, held-out prediction test (scikit-learn)
        │
app/prep.py             turns ~1.7M rows into ~30 small tables, so every page answers instantly
        │
        ├── app/        full app: Streamlit + Plotly, the 4 steps + Ask, upload of CSV/Excel/Parquet, Claude Q&A
        └── site/       web demo: the same 4 steps in plain JavaScript + Plotly, hosted on GitHub Pages
```

- **Honest ad effect:** coarsened exact matching on pre-campaign viewing habits (hours of TV, hours of the promoting network, app share), with bootstrap intervals, then the same test on three unpromoted premieres as a placebo check.
- **Find the next fans:** logistic regression on 70% of homes and scored on the 30% it never saw. Shows watched reach an AUC of about 0.84; demographics about 0.59.
- **Audience web:** lift = share of a show's audience who watched another show ÷ share of all homes who did.
- **Unknown app guess:** each "Unknown" streaming record gets the home's most-used app that carries the show, with a confidence level. The guess is tested by hiding app names that are known. The original value is never overwritten.
- **AI where it helps, code where it must be right:** cleaning, matching and the maths are deterministic code. Claude is used only to explain the numbers in plain words.

**Stack:** Python, DuckDB, pandas, scikit-learn, Streamlit, Plotly, Claude API, vanilla JavaScript, GitHub Pages.

## My role

This was a team hackathon project. I came up with the TV-specific part of the idea: the traps, the trust labels and the audience web showing where a show's viewers come from. I ran the analysis that backs the claims, and I built the app end to end with Claude Code as my pair programmer. For this public version I wrote the synthetic-data generator, removed everything that came from the hackathon's private materials, and rebuilt the app as a static web demo.

How we got from a zip of data to the product, step by step: **[docs/THINKING.md](docs/THINKING.md)**.

## Run the full app

You need Python 3.10+. Setup takes about a minute; the data is generated on your machine.

```bash
git clone https://github.com/Vunia/viewproof.git
cd viewproof
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python start.py                  # generates the demo data, builds the tables, opens http://localhost:8501
```

- `python start.py --rebuild` regenerates everything; `--homes 60000` makes a bigger panel.
- **Typed questions on the Ask page:** set `ANTHROPIC_API_KEY` before starting, or have [Claude Code](https://claude.com/claude-code) installed and logged in. Without either, the ready-made questions still work.
- **Rebuild the web demo:** `python site/export_data.py`, then open it with any static server (`python -m http.server -d site`). `site/publish.sh` pushes it to GitHub Pages.

## Data and privacy

The hackathon's dataset and materials are not in this repository and were not used to make it. Everything here runs on a panel generated by [`demo_data/generate.py`](demo_data/generate.py): invented households, networks (NSTV, Meridian, Atlas…), streaming apps and shows. It reproduces the *kinds* of traps found in real viewing data, so the method can be shown in public. All numbers in this README come from that synthetic panel.

## What I'd do next

- Let it write and check SQL itself, so new data sources can be joined without a data engineer.
- Make the audience web and the planner work for any campaign in one click.
- Test the trust labels with real marketers: do they change the decisions people make?
