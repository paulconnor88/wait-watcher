# Method: LinkedIn carousel, August 2026 (version 2)

Figures come from `compute.py` and are written to `facts.json`. To re-run, from the project folder:

```
.venv/bin/python kitchen/sources/rtt.py
.venv/bin/python kitchen/reconcile.py
.venv/bin/python out/linkedin-2026-08-v2/compute.py
```

## What changed from version 1

The first carousel compared one month with the same month a year earlier. Following the leo-analyst lessons, this version:
- shows 24 months of England figures
- compares the same months of three years before calling anything a rise
- ranks areas and departments by how close they are now to the NHS aim of 92 in 100, with a year ago alongside
- shows excluded areas as "no data" rather than leaving them out
- uses no "+10"-style numbers anywhere

## Sources

**NHS England, Referral to Treatment (RTT) Waiting Times, Full CSV data files.** April 2023 to August 2026: 41 months, up from 29. The kitchen now starts in April 2023 (`FIRST_FINANCIAL_YEAR = 2023` in `kitchen/sources/rtt.py`). Download addresses are in `data/raw/rtt/_sources.json`.

**NHS England, RTT Overview Timeseries Including Estimates for Missing Trusts, August 2026.** Used for the exact check of every England figure, and for the robustness check with estimates.

Licence: Open Government Licence v3.0.

## Reconciliation

`kitchen/reconcile.py` passed: 2,804 checks, all exact. For RTT it now checks three figures in all 41 months:
- people waiting
- waits over 52 weeks
- waits within 18 weeks (new)

Two fixes to the gate along the way:
- `england_basis.csv` gains the 18-week columns, so the 18-week figure itself is checked, not just the totals.
- NHS England labels February 2024 as text ("* Feb-24") rather than a date, so the gate had skipped it. It now reads both.

`compute.py` checks each England figure it uses against the published series again, and stops on any difference.

**The February 2024 break.** NHS England's footnote 11: "From Feb-24 data onwards, community service pathways should no longer be reported in RTT datasets." So January 2024 includes some waits that later months don't. It isn't directly comparable with February 2024 onwards, and the seasonality picture marks it.

## Definitions

- **Waits.** RTT "incomplete pathways": waits still open at the end of the month. One person can have more than one wait.
- **Under 18 weeks.** The share of those waits that have lasted less than 18 weeks *so far*. The NHS aim is 92 in 100.
- **England.** The commissioner basis: NHS England's own reported England figure, leaving out NONC (patients commissioned outside England).
- **Areas.** Today's 36 local NHS areas (integrated care boards), by where patients live, not where the hospital is.
- **Departments.** NHS England's treatment functions, all rows, with plain names. The five mixed "Other" groups aren't ranked.

## Results

### England over time (share of waits under 18 weeks)

September 2024 to August 2026:

| 2024 | | 2025 | | | | | | | | | | | | 2026 | | | | | | | |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Sep 58.5 | Oct 58.9 | Nov 59.1 | Dec 58.9 | Jan 58.9 | Feb 59.2 | Mar 59.8 | Apr 59.7 | May 60.9 | Jun 61.5 | Jul 61.2 | Aug 61.0 | Sep 61.8 | Oct 61.7 | Nov 61.6 | Dec 61.5 | Jan 61.4 | Feb 62.5 | Mar 65.3 | Apr 65.0 | May 65.6 | Jun 65.8 | Jul 65.3 | Aug 65.2 |

**The longer trend:** from about 59 in 100 two years ago to about 65 now. It rose slowly, jumped in March 2026 (2.75 of the 6.7 points, the biggest single month), and has stayed at about 65 since. The aim is 92, so the gap is about 27.

### Seasonality (waits over 52 weeks, England)

| | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | March to August |
|---|---|---|---|---|---|---|---|---|---|
| 2024 | 321,394* | 304,919 | 309,299 | 302,589 | 307,500 | 302,693 | 290,326 | 282,664 | fell 26,635 (9%) |
| 2025 | 198,828 | 193,525 | 180,243 | 190,023 | 196,839 | 191,755 | 189,416 | 188,702 | rose 8,459 (5%), not every month |
| 2026 | 133,860 | 120,871 | 92,607 | 97,388 | 102,341 | 103,318 | 108,263 | 109,936 | rose 17,329 (19%), every month |

\* Before the February 2024 change: includes community service waits.

**Is the rise normal?** Partly.
- In 2025, year-long waits also dipped to a low in March and rose afterwards, by about 8,000.
- In 2026 the March dip was much deeper (down 41,253 from January) and the rise afterwards about twice as big (about 17,000).
- In 2024 they fell after March.

So a rise after March isn't unusual, but this year's is the biggest of the three. With NHS England's estimates for missing trusts, the 2026 rise is 18,935 (20%) and the 2025 rise 10,256 (6%). The picture is the same.

### Areas (share of waits under 18 weeks, August 2026, with August 2025)

30 ranked areas, closest to the aim first:

| # | Area | Now | A year ago |
|---|---|---|---|
| 1 | North East and North Cumbria | 71.7 | 70.2 |
| 2 | Bristol, North Somerset and South Gloucestershire | 71.2 | 68.0 |
| 3 | West Yorkshire | 70.5 | 67.2 |
| 4 | Gloucestershire | 70.3 | 67.3 |
| … | (full list in `facts.json`) | | |
| 28 | Leicester, Leicestershire and Rutland | 61.1 | 54.0 |
| 29 | Humber and North Yorkshire | 60.5 | 60.6 |
| 30 | Essex | 55.9 | 53.6 |

Close calls: West Yorkshire is third by 0.23 over Gloucestershire. No area is within 20 of the aim; the closest is 20.3 away.

**No data (6 areas):**

| Area | Why |
|---|---|
| Devon | Two of its hospital trusts sent no figures for August 2026: Torbay and South Devon (from April 2026; 20% of Devon's waits) and University Hospitals Plymouth (from July 2026; 28%). Its August 2026 figure is missing about half its waits. |
| Cornwall and the Isles of Scilly | University Hospitals Plymouth sent no figures for August 2026 (5% of Cornwall's waits). Its partial figure would rank it first (73.4), so it can't be ranked fairly. |
| Northamptonshire | Northampton General sent no figures for August 2026 (47% of its waits). |
| Thames Valley | Took in part of the former Frimley area in April 2026. Its August 2025 figure doesn't include those patients, so a year ago isn't comparable. Its August 2026 figure is complete (65.9). |
| Hampshire and Isle of Wight | The same (63.1 now). |
| Surrey and Sussex | The same (63.1 now). |

### Departments (share of waits under 18 weeks, England, August 2026, with August 2025)

| # | Department | Now | A year ago |
|---|---|---|---|
| 1 | Care of older people | 84.3 | 83.6 |
| 2 | Lung conditions | 74.1 | 65.6 |
| 3 | Heart and lung surgery | 73.6 | 69.2 |
| 4 | General medicine | 72.3 | 67.5 |
| 5 | Eyes | 72.2 | 69.8 |
| 6 | Joints and immune conditions | 70.4 | 67.1 |
| 7 | Gut | 69.7 | 64.0 |
| 8 | Skin | 69.0 | 64.2 |
| 9 | Heart conditions | 67.9 | 61.1 |
| 10 | Bladder, kidneys and prostate | 64.9 | 59.9 |
| 11 | General surgery | 63.2 | 61.1 |
| 12 | Brain and nerves | 62.3 | 56.0 |
| 13 | Brain and spine surgery | 62.0 | 59.5 |
| 14 | Bones and joints | 60.9 | 58.6 |
| 15 | Women's health | 59.6 | 56.3 |
| 16 | Plastic surgery | 59.4 | 57.9 |
| 17 | Ear, nose and throat | 56.8 | 50.2 |
| 18 | Mouth and jaw | 53.8 | 50.5 |

Every department is closer to the aim than a year ago. Close call: plastic surgery is third from bottom by 0.19 over women's health. Heart and lung surgery is small (8,798 waits) but well over the 150 minimum.

## Things the reader might misread

- **Under 18 weeks** means waits still open that have lasted less than 18 weeks so far. It isn't the share treated within 18 weeks.
- **The March 2026 jump** is in the data. We don't say why.
- **Year-long waits are rising since March,** but they're still about 80,000 lower than a year ago.


## Correction, 23 October 2026: Sheffield's missing figures

Sheffield Teaching Hospitals has sent no waiting-list figures since July 2025; its July and August 2025 figures were withdrawn after an electronic patient record go-live (NHS England, RTT statistical press notice, August 2026, note 2). Our first check only looked for trusts that sent figures in one August but not the other, and Sheffield was missing from both, so it wasn't caught.

**What changed:**
- `compute.py` now reads NHS England's own list of trusts it estimated for August 2026 (the "Missing data adjustments" file): Sheffield, Torbay, Plymouth and Northampton General.
- For each area, it works out the share of waits at those trusts, using the month NHS England based its estimate on. Above 2%, the area shows as no data.
- This adds South Yorkshire (Sheffield held 42% of its waits) and Derby and Derbyshire (4.8%), so five areas are now "no data".
- The closest and furthest three areas are unchanged.
- Merged trusts aren't flagged. For example, North Bristol's waits carry on under Bristol NHS Foundation Trust.

England figures were never affected. They match NHS England's own reported figures, which have the same gap.
