# Data check: ambulance slides, category 2, version 2 (finished slides)

Run with the wait-watcher-data-check checklist on 23 October 2026. It covers the eight slides in `slides/` (1A to 4B), drawn by `draw.py` from `facts.json` and the approved `wording.md`.

| Step | Result | Note |
|---|---|---|
| 1 Sources | pass | NHS England AmbSYS, to September 2026 (re-fetched today; still the latest), and ONS council boundaries (May 2026) for the maps. Official, unmodified, download addresses recorded. |
| 2 Code produces the numbers | pass | `compute.py` makes `facts.json`. The drawing code takes every word from `wording.md` and every number from `facts.json`. **No image model anywhere in the pipeline:** every import is the standard library, pandas, numpy, requests, BeautifulSoup, xlrd or matplotlib; neither Python environment has an image or AI library; and no code, workflow or page calls one. |
| 3 Reconcile to published totals | pass | `reconcile.py`: 2,864 checks, all exact. England's category 2 mean matches NHS England's to the second in all 30 months. The 8 October 2026 Statistical Note's September figure (31:18) is the same 1,878 seconds. |
| 4 Two ways | to do | Paul: recompute one service's July to September mean by hand (sum of A30 over sum of A10). |
| 5 Definitions | pass | Category 2 mean, from call to arrival. Multi-month means are total seconds over incidents. "Now" is July to September 2026. "This year" is April to September 2026 against the same months of 2025. |
| 6 Kitchen's flags | pass | All 11 services report every month. The Isle of Wight is small (3,578 incidents in three months) but over 150. |
| 7 Claims | pass, with one flag | Every headline is a finding and checks out against `facts.json`. Five services got worse, so slide 4 can say "rose". Slide 2 says none meet 18 minutes. One decimal place explains every highlighted ranking except one tie: on slide 4, London and the Isle of Wight both show +1.9, and London is third by 2 seconds. No causes, no blame, no em dashes. Deltas are used only for minutes. |
| 8 Licence and attribution | pass | Both sources are Open Government Licence. The ONS boundary statement goes on the map footers. |
| 9 Human eyes | to do | Macarena and Leo. |
| 10 Show your working | pass | `method.md`, including the standards' sources and a correction to version 1's note on the NHS Constitution handbook. |

**Targets, as cited on every slide:**
- **18 minutes, the standard:** NHS England, Ambulance Quality Indicators Statistical Note, 8 October 2026. It names the NHS Constitution Handbook as the source.
- **25 minutes, the 2026/27 target:** NHS England, Medium Term Planning Framework 2026/27 to 2028/29.

**Decision made:** on slide 4, London only is highlighted (third by 2 seconds). The bars version notes that the Isle of Wight also rose by 1.9 minutes.

**Layout and rendering:**
- `draw.py` checked every slide for text past the margins, text on text, and text on bars or shapes, and found nothing.
- Every map pointer is placed at a point inside its own service's boundary, and the code verifies it lands there.
- Nation names are placed clear of pointer lines.
- Values on the bars carry a paper-coloured halo, so the dashed 18 and 25 minute lines never hide a number.
- Every slide was also checked by eye.
- Code rendered everything; no image model was used.

**House style:** the same header block on all eight slides (headline, subtitle, period, standard), the same small colour key, and the same footer and wordmark. Only the picture differs: ranked bars (A) or map (B).

**Verdict: FIX FIRST.** The slides and numbers are right. Before posting:
1. Human review by Macarena and Leo.
2. One hand recompute.
