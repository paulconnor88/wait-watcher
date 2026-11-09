# Data check: the data tool's cuts (data to August 2026)

Made by `web/tool/check_cuts.py` over `web/tool/out/` (551 cut files:
19 specialties, 29 months, April 2024 to August 2026). Re-run it after every
`web/tool/cuts.py`; the site build refuses cuts whose check isn't PASS or whose files changed since.

| Step | Result | Note |
|---|---|---|
| 1 Sources | pass | NHS England RTT full CSV extracts in `data/raw/rtt/` (URLs in `_sources.json`), unmodified. Published comparators: `data/processed/reconciliation.json` and `RTT-Overview-Timeseries-Including-Estimates-for-Missing-Trusts-Aug26-XLS-139K-vjgRdG.xlsx`. |
| 2 Code | pass | `web/tool/cuts.py` (standard library), deterministic: same raw files, same output. No figure typed by hand; the browser only displays values from the cut files. |
| 3 Reconcile | pass | England, all treatments: 58 of 58 figures (people waiting, waiting over a year) exact against NHS England's commissioner basis; typical wait 29 of 29 months equal to the published median to 1 dp. |
| 4 Two ways | pass | Recounted against the kitchen's pandas outputs: 19,836 ICB rows and 59,387 trust rows (waiting and over a year, exact); 77,307 typical waits inside the kitchen's weekly band; 401 August 2026 figures equal the postcode lottery's checked findings-page data. |
| 4b Explorer files | pass | 79,223 explorer rows equal to the checked cuts, every gap to England the difference of the figures shown; 82,273 series values equal to their month's file; 551 months in the explorer's index, each with a file and a publication date. |
| 5 Definitions | pass | Waits (incomplete pathways), not people. England on the commissioner basis; ICBs are where patients live, under today's 36 ICBs; trusts are NHS providers only. Typical wait: interpolated median. Over a year: more than 52 weeks. |
| 6 Kitchen's flags | pass | Fewer than 5: suppressed, never a number or a zero (158,997 rows checked). Areas with more than 2% of waits at trusts that sent no figures: no figures. Under 150 waits: not ranked. |
| 7 Claims and voice | to do | The tool's sentences are templates (`web/assets/tool-view.js`); they state values and ranks only, never "worst", "best" or "improving". Review the templates once. |
| 8 Licence | pass | RTT: Open Government Licence v3.0. Every view names the source and month. |
| 9 Human eyes | to do | Paul, Leo. |
| 10 Show your working | pass | Every view states its month and source and links the cut file. |

Verdict: PUBLISH (subject to 7 and 9).
