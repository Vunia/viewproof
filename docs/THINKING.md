# How we got here: the thought process

How a zip file of TV data became **Viewproof**: what we found, what we decided at each step, and why.

> Numbers in this document come from the synthetic demo panel in this repository, not from the hackathon's dataset. The steps and the reasoning are the ones we actually followed.

**The short version:** the data was full of traps that make easy answers wrong. So instead of one more dashboard, we built a layer that cleans data, warns you about the traps, puts a trust label on every answer and shows marketers where their next viewers are.

---

## 1. Starting point

**The challenge (Samba TV hackathon, December 2026):** use a few months of TV viewing data to help someone in the TV business make a better decision. Then pitch it in 5 minutes with a live demo, and back every claim with evidence.

**The data:** about three months of viewing from a panel of US homes: every viewing record (regular TV and streaming apps), household demographics, and the ad exposures of a promo campaign for a new show.

**First decision:** look at what the data actually says before deciding what to build.

## 2. What the data told us

| What we checked | What we found | Why it matters |
| --- | --- | --- |
| How many watched the premiere? | 5,409 homes "watched", but **60% of them for under a minute**. Only **1,300** watched 5+ minutes | The easy number is 4× too big |
| Did the ads work? | A simple comparison: ad viewers were **3.9×** more likely to watch. Comparing homes with the same viewing habits: **1.7×** | Homes that saw ads already watched 2× more TV, and 4× more of the promoting network |
| Is the 1.7× real? | The same test on premieres that were never advertised gives 1.0–1.4× | Part of the effect is still habit. Honest answer: the ads helped, modestly |
| Where did viewers come from? | Fans were **7.7×** more likely than average to have watched the lead-in show; a quarter came straight from it | The lead-in is the strongest source |
| Does ad placement matter? | After an ad in one crime show, 19.5% really watched; after another show, 5.1% | Where the ad runs changes the result by about 4× |
| Shows vs demographics at finding fans | What people watch finds **54%** of fans in the top 10% of homes; demographics find **11%**, close to random | Target the viewing, not the demographic |

**Traps in the data:** episodes 2 and 3 had no episode number. The biggest streaming "app" is called "Unknown". Thousands of homes have no viewing at all, and over a thousand list 10 or more people. Timestamps are in UTC, so a 9pm premiere shows up the next day.

**The takeaway:** the data isn't the problem; *trusting it blindly* is. Anyone who reads these numbers without help gets the wrong answer.

## 3. The idea

- **Starting idea:** a TV-only tool for people who don't read data. It structures messy data, answers the basic questions, finds patterns, draws the charts itself, and has an **audience web** that shows which shows a promoted show's viewers come from.
- **Merged with a teammate's idea** of a general data platform (upload → understand → connect → discover, with confidence labels on every match).
- **Result:** that four-step structure as the base, the TV features on top, and TV as the first use case.

## 4. Positioning

We looked at what audience-measurement companies already offer, to avoid pitching something that already exists. Tune-in measurement, reports, AI-written insights and behaviour-based targeting are common. What we didn't see is a layer that:

- **warns you about traps**,
- puts a **trust label** on every answer,
- works on the **client's own messy files**,
- speaks plain language to people outside the data team.

**Positioning:** *a layer on top of a measurement provider's data that makes it safe and readable for people outside the data team.* It doesn't compete with the data; it makes it usable by more people. Where the industry is heading backs this up: audiences defined by viewing behaviour, not demographics. Our data supports that claim, so we say "viewing beats demographics", never "demographics are useless".

## 5. Choosing what to build

We listed about 30 features, grouped them (data in, understand, analyse, charts) and picked the ones that make the point fastest in a demo:

- the honest-vs-easy comparison,
- the viewer funnel,
- the audience web,
- the find-the-fans race,
- the ad Planner,
- adding messy data,
- trust labels.

## 6. How it was built

- **Plan A** was four people building pages in parallel. **What actually happened:** we had about an hour, and setting up four laptops would have taken all of it. So the app was built on one laptop with Claude Code, while the rest of the team worked on the demo script, the test data and testing.
- **Speed:** a prep step turns millions of rows into small tables, so every page answers instantly.
- **Reversible:** every change went through a pull request, with a tagged version for each demo-ready state.

## 7. Making it look like a product

Five design rounds, each driven by feedback:

1. **First version:** worked, but looked like a 2008 website.
2. **Dashboard layout:** sidebar, KPI tiles, chart cards. Still too busy.
3. **Calmer:** fewer cards, the audience web as the centrepiece, a "What to do next" list.
4. **Polish:** grey and white with one accent colour, thin lines, no shadows, even spacing. Data first, decoration last.
5. **One story, four steps** (after the hackathon): eight pages became *what's wrong with the data → the honest answer → where the next fans are → try your own file*. Chart titles became the takeaways, trust labels became plain words ("Reliable", "Rough estimate"), and the proof moved behind a click. Fewer things on screen, same evidence.

## 8. Making "Add data" trustworthy

- **You can upload what people really have:** CSV, CSV.GZ, Parquet, Excel or text, several files at once, millions of rows.
- **You can see that the upload did something:** uploads are saved and logged, approval shows "what changed", and the sidebar and dashboard list your data.
- **The cleaning is tested:** on deliberately messy files with title lines, typos, five date formats, `$22.5k`, TBD and n/a, TOTAL rows, duplicates and household ids written five ways. After the test customer list is linked, a third of those customers turn out to be real viewers, against about 4% of the panel. That proves the link works.

## 9. The AI

- Claude answers typed questions in plain words.
- It sees only a short summary of the campaign numbers, never raw household data.
- Every answer ends with a confidence line, and every question is logged.
- **No AI where it isn't needed:** matching, cleaning and the maths are plain code, so they're predictable and checkable.

## 10. The public version

To show the project without sharing anything private, I:

- wrote a generator that creates a fictional panel with the same kinds of traps;
- renamed every network, show and campaign;
- removed all hackathon materials;
- rebuilt the app as a static web demo, so anyone can try it in a browser.

## 11. What's next

- Let it write and check SQL itself, so new data sources join automatically.
- Make the audience web and the Planner work for any campaign.
- Test with real marketers whether trust labels change their decisions.
