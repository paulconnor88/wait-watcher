# Data check: ambulance map slides, category 2, 2026 (finished slides)

Run with the wait-watcher-data-check checklist on 22 October 2026. It covers the four slides in `slides/`, drawn by `draw.py` from `facts.json`, with words exactly as approved in `wording.md`.

| Step | Result | Note |
|---|---|---|
| 1 Sources | pass | NHS England AmbSYS, to September 2026, and ONS council boundaries (May 2026, UK) with the region lookup. Official, unmodified, download addresses recorded. |
| 2 Code produces the numbers | pass | `compute.py` makes `facts.json`. `draw.py` takes every value from it, rounded to the nearest minute (half up), and every headline, key, note, legend line and footer from `wording.md`. |
| 3 Reconcile to published totals | pass | `reconcile.py`: 2,864 checks, all exact. England's category 2 mean matches NHS England's to the second in every month from April 2024, rebuilt from the 11 services. |
| 4 Two ways | to do | Paul: recompute one service's July to September mean by hand (sum of A30 over sum of A10). |
| 5 Definitions | pass | Each slide says what's measured (category 2, from call to arrival, average minutes), when, where (England's 11 services) and what good looks like (18-minute standard, 25-minute target for 2026/27). |
| 6 Kitchen's flags | pass | All 11 services report every month used. Scotland, Wales and Northern Ireland are grey, named on the map, and explained in the legend. |
| 7 Claims | pass | Standards confirmed from NHS England documents (`method.md`). "None meet the 18-minute standard" is on slide 2. Slide 4 says "got worse", and all three highlighted services did (five of 11 in all). Slide 1 notes that East Midlands is close behind London. Slide 3 notes the improvements are about a minute at most. Then and now in minutes, no "+" changes, no causes, no blame, no em dashes. |
| 8 Licence and attribution | pass | Both sources are Open Government Licence. The footer carries the source and both ONS statements word for word, with the year. The brief's shorter wording ("Contains OS data © Crown copyright and database right" with no year) was replaced by ONS's required form. |
| 9 Human eyes | to do | Macarena and Leo. |
| 10 Show your working | pass | `method.md`. The footer says service areas are built from council boundaries, so a few border places show under a neighbouring service. |

**Layout:** checked by `draw.py` on every slide, and by eye.
- No text past the margins, no labels overlapping, and no labels on shapes. Nation names are placed where no leader line crosses them.
- First drafts had several overlaps (labels into the legend, names crossed by lines, map cut-off), all fixed.

**Verdict: FIX FIRST.** The slides and numbers are right. Before posting:
1. Human review by Macarena and Leo.
2. One hand recompute.
