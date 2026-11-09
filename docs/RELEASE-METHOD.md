# The monthly release pages: how they're made

Each month NHS England publishes how long people are waiting for hospital treatment and for tests. The Waiting Times publishes one page per release at `/releases/<yyyy-mm>/`. `/latest/` always points to the newest one.

## One file per release

`kitchen/release.py` writes `data/releases/<yyyy-mm>.json`. The page reads only this file. Every figure in it comes from NHS England's own files, read by code that anyone can re-run.

| Block | What it holds |
|---|---|
| `meta` | The data month, NHS England's publication date, each raw file used (name, path, source address, size, SHA-256 checksum), the kitchen commit, the thresholds and where each comes from |
| `measures` | What each measure counts, its unit, how it's ranked and when it counts as small |
| `england` | Six measures for England, each for this month, last month and a year earlier, with the counts behind them |
| `areas` | The same six measures for each of the 36 NHS areas (integrated care boards, April 2026 boundaries), with the counts behind them and a status: `ok`, `small` or `no data: <why>` |
| `changes` | For each measure, the areas that moved most since last month, both ways, with the counts behind each figure, and the areas left out with why |
| `missing` | Hospitals that sent no waiting-list figures this month, by name, the month NHS England based its estimate on, and the areas where they held waits |
| `reconciliation` | England's figures against NHS England's published series, check by check, with pass or fail |
| `headlines` | Which measures the three sentences use, chosen by rule (below), with the figures behind them |
| `series` | 25 months (this month and the 24 before) of England's four card measures, and each area's figures, for the trend lines and later area pages |
| `gap` | The widest gap in typical wait (still waiting) between two neighbouring areas for one treatment, the next four, and the rule |
| `areas[].treatments` | Each area's typical wait (still waiting) and number of waits for every treatment, by NHS England's treatment function name |

## The six measures

- **Waiting list size.** Referral to treatment pathways still open at the end of the month. These are waits, not people: someone can be waiting for more than one treatment.
- **Waits under 18 weeks.** The share of those waits that had lasted 18 weeks or less. The standard is 92%.
- **Waits over a year.** Waits that had lasted more than 52 weeks.
- **Typical wait, still waiting.** The median wait so far of waits still open, interpolated within the weekly bands (NHS England's method).
- **Typical wait, treated.** The median total wait of pathways that ended in treatment that month, with or without a hospital admission, pooled.
- **Tests waiting over six weeks.** Waits for one of 15 key diagnostic tests (DM01) that had passed six weeks. The standard is under 1%.

## Sources and basis

- NHS England, Referral to Treatment waiting times, Full CSV data file: this month, last month and a year earlier. All departments together.
- NHS England, Diagnostic waiting times and activity (DM01), full extract: the same three months, all tests together.
- NHS England, Referral to Treatment waiting times, Missing data adjustments.
- Office for National Statistics, Integrated Care Boards (April 2026) Boundaries EN BSC.

England is NHS England's own figure: every row of the file, less patients whose care is paid for outside England (commissioner code NONC, mostly people from Wales treated at English hospitals near the border). Areas are by where patients live (the commissioner on each row), put under today's 36 areas with the kitchen's mapping, with NONC left out. The standing rule is in `kitchen/DEFINITIONS.md`.

NHS England's headline figure adds its own estimates for hospitals that sent no figures. The release file holds it beside ours, and the page names it, but never uses it in place of ours.

## Rules

- **Same method as the postcode lottery.** The typical waits use the postcode lottery's own function (`out/the-whole-wait/analyse.py`). When both are on the same month, `release.py` stops if any shared area figure differs.
- **Missing hospitals.** An area has no hospital figure in a month where hospitals that sent nothing held more than 2% of its waits (`AREA_GAP_LIMIT` in `kitchen/sources/rtt.py`).
- **Boundary changes.** The three areas that took in Frimley have no figure in months before April 2026, when Frimley's old local codes can't be placed. Any other commissioner the mapping can't place stops the run.
- **Small numbers.** A figure is marked `small` and never ranked when it rests on fewer than 1,000 waits, fewer than 150 waits that ended in treatment (the postcode lottery's thresholds, `out/the-whole-wait/method.md`), or a count under 150 (the data check: "under 150, don't rank").
- **Changes.** Counts are ranked by percentage change, shares by percentage-point change and typical waits by change in weeks. Only areas with an `ok` figure in both months are ranked. Changes are facts, never judgements: a figure going up or down says nothing about why.

## The three sentences

1. The largest year-on-year change of the four card measures (waiting list, waits under 18 weeks, waits over a year, tests over six weeks), by relative size.
2. The next largest, preferring one that moved the other way.
3. Month on month: the card measure whose change since last month is largest against England's usual monthly wobble. If none is bigger than its usual wobble: "Little changed between [last month] and [month]."

The waiting list card leads with NHS England's headline figure, which includes its estimates for hospitals that sent no figures, and the page gives the kitchen's own total beside it. `tests/test_release_sentences.py` tests every case with made-up figures, and August 2026's real ones.

## Proposed rules (to be agreed)

These aren't in the data definitions yet. They're written into the release file under `meta.thresholds.proposed`.

- **A normal month's wobble.** A change is "bigger than usual" when it's bigger than 3 in 4 of the month-on-month changes in the 12 months before. For areas, that's every area with an ok figure in both months (so about 300 changes per measure); for England, England's own 12. It decides which areas are ranked in "Where it moved most", the postcode box's "About the same" verdict, and sentence 3.
- **Neighbours.** Two areas are neighbours when their ONS April 2026 boundaries (BSC) come within 100 metres of each other: 83 pairs (`web/lottery/neighbours.py`, the postcode lottery's rule). The generalised boundaries don't share exact points, so "touching" needs a small tolerance.
- **The gap.** Neighbouring areas only. For the treatment, each area needs at least 1,000 waits, and under 0.5% of its waits at hospitals that sent no figures (the kitchen's own line for naming a missing hospital against an area). "No waits at all" at a missing hospital would leave out every area, because the missing hospitals have a few patients from almost everywhere. NHS England's "Total" and "Other - ..." groups are left out, as they aren't one type of treatment.

## Publication time and next release

NHS England's release time comes from the GOV.UK statistics release calendar. GOV.UK drops an announcement once the statistics are out, so the kitchen keeps each one in `data/releases/_announcements.json` when it first sees it. A month whose announcement had gone before the kitchen first looked shows the date only (August 2026). The next release date is the next month's announcement; if it isn't announced yet, the page says so.

## Reconciliation

For each of the three months, England's figures are checked against NHS England's RTT Overview Timeseries and Monthly Diagnostics Timeseries (the same files `kitchen/reconcile.py`, the gate, reads): waits, waits within 18 weeks, the share under 18 weeks, waits over 52 weeks, the typical wait still waiting, the typical waits for treated waits with and without an admission, tests waiting and tests waiting over six weeks. Counts must match exactly, typical waits to two decimal places and shares to one. NHS England doesn't publish the pooled typical wait for treated waits; it comes from the same weekly counts as the two treated medians that are checked. The script refuses to run if the gate failed for the month, and a page is never generated from a file that doesn't pass.

## A new month

```
python3 kitchen/run_all.py         # the monthly kitchen, including the gate
python3 kitchen/release.py         # data/releases/<newest month>.json
python3 web/build.py               # generates /releases/<newest month>/ and points /latest/ at it
```

Published pages don't change. Each page is generated once, into `web/releases/<yyyy-mm>/` with a copy of its release file beside it, and committed. Later builds copy that folder as it is.

These are typical waits for groups of patients. They are not a prediction of any one person's wait.
