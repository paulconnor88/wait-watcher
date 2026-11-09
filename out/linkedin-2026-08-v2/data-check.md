# Data check: LinkedIn carousel, August 2026 version 2 (finished slides)

Run with the wait-watcher-data-check checklist on 22 October 2026. It covers the four slides in `slides/` (drawn by `draw.py` from `facts.json`) and `caption.md`.

| Step | Result | Note |
|---|---|---|
| 1 Sources | pass | NHS England RTT Full CSV files, April 2023 to August 2026 (41 months), and the RTT Overview Timeseries (August 2026). ONS ICB boundaries, April 2026, generalised (`kitchen/sources/icb_boundaries.py`). All official, raw files unmodified, download addresses recorded. |
| 2 Code produces the numbers | pass | `compute.py` makes `facts.json`. `draw.py` reads every number from it, and every headline and footer from the approved `wording.md`. Nothing was typed by hand. |
| 3 Reconcile to published totals | pass | `reconcile.py`: 2,804 checks, all exact. That includes waiting, within 18 weeks and over 52 weeks for all 41 RTT months. `compute.py` re-checks every England figure it uses and stops on a difference. |
| 4 Two ways | pass, one to do | Area and department figures were independently recomputed for v1, and the England series matches NHS England's own figures to the unit. Still to do: Paul's hand recompute of one figure. |
| 5 Definitions | pass | Waits, not people; "under 18 weeks so far"; areas by where patients live (map footer). The February 2024 break (community services) is marked: a dotted segment and an open circle for January 2024, explained in the footer. |
| 6 Kitchen's flags | pass | **No data, shown grey:** Devon, Cornwall and Northamptonshire (hospital figures missing). **Shaded, with a footer note:** Thames Valley, Hampshire and Isle of Wight, and Surrey and Sussex. Their August 2026 figures are complete; only the year-ago comparison is affected, and the map shows now only. The six labelled areas come from the 33 shaded ones and are the same with or without those three. |
| 7 Claims | pass | Trend: 24 months. Season: three years of January to August; "rose after March last year too, but less" holds with and without NHS England's estimates. Ranked by closeness to the aim now, with a year ago alongside. No "+10" numbers, no causes, no em dashes, no "median", "pathway" or "RTT". One correction since approval: "Most of that rise came in one jump in March" became "The biggest single jump came in March". Over two years, March is 2.75 of the 6.7 points, the biggest single month but not most of the rise. |
| 8 Licence and attribution | pass | NHS data: Open Government Licence. ONS boundaries: licence page fetched and printed (Open Government Licence v3.0), recorded in `kitchen/registry.json`. The map footer carries both required statements word for word. No personal data. |
| 9 Human eyes | to do | Macarena: clinical meaning and plain names. Leo: method, especially the seasonality reading. |
| 10 Show your working | pass | `method.md`. Every footer names the figure, period and source. |

**Layout:** checked by `draw.py` on every slide, and by eye.
- No text past the margins, no labels overlapping each other, no labels on dots or bars, and nothing running into the footer. The first draft had 15 problems, all fixed.
- Slide 4 uses clay four times (three bars and the aim line), as the brief asked; the house rule is two.

**Verdict: FIX FIRST.** The slides and numbers are right. Before posting:
1. Human review by Macarena and Leo, plus one hand recompute.

Human review: Macarena to do, Leo to do.


**Correction, 23 October 2026: Sheffield's missing figures**

Sheffield Teaching Hospitals has sent no waiting-list figures since July 2025; its July and August 2025 figures were withdrawn after an electronic patient record go-live (NHS England, RTT statistical press notice, August 2026, note 2). Our first check only looked for trusts that sent figures in one August but not the other, and Sheffield was missing from both, so it wasn't caught.

**What changed:**
- `compute.py` now reads NHS England's own list of trusts it estimated for August 2026 (the "Missing data adjustments" file): Sheffield, Torbay, Plymouth and Northampton General.
- For each area, it works out the share of waits at those trusts, using the month NHS England based its estimate on. Above 2%, the area shows as no data.
- This adds South Yorkshire (Sheffield held 42% of its waits) and Derby and Derbyshire (4.8%), so five areas are now "no data".
- The closest and furthest three areas are unchanged.
- Merged trusts aren't flagged. For example, North Bristol's waits carry on under Bristol NHS Foundation Trust.

England figures were never affected. They match NHS England's own reported figures, which have the same gap.
