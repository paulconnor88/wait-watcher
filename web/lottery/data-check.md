# Data check: the postcode lottery pages (data to 2026-08)

Made by `web/lottery/check_pages.py` over the built pages in `web/dist/postcode-lottery/`.

| Step | Result | Note |
|---|---|---|
| 1 Sources | pass | `out/the-whole-wait/facts.json` and `data/areas.csv` (their own data check: `out/the-whole-wait/data-check.md`). |
| 2 Code | pass | 37 pages; 1,028 numbers on them, every one tracing to `facts.json` (the area's, England's, the named lowest and highest, the compare figures) or a fixed word (the 1% standard, the 2% rule, "of every 100", dates). The build stops if any figure differs between `facts.json` and `areas.csv`. |
| 6 Kitchen's flags | pass | The five areas with no hospital figure show "No data" and the reason, never an estimate. 67 ranks and lowest/highest names recounted. |
| 7 Claims and voice | pass | No "average", no causes, no "worst" or "best"; waits still on the list and waits that ended in treatment labelled apart (waits, not people); the month beside every stage. |
| 9 Human eyes | to do | Paul, Macarena. The analysis's own check is still FIX FIRST for publication (`out/the-whole-wait/data-check.md`). |

Verdict: pages PASS.
