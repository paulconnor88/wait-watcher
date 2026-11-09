# Data check: LinkedIn carousel, August 2026 (finished slides)

Run with the wait-watcher-data-check checklist on 22 October 2026. It covers the eight slides in `slides/` (1A to 4B), drawn by `draw.py` from `facts.json`, and the caption in `caption.md`.

| Step | Result | Note |
|---|---|---|
| 1 Sources | pass | NHS England RTT Full CSV files, August 2025 (revised-2) to August 2026 (published 8 October 2026), plus the RTT Overview Timeseries for August 2026. URLs in `method.md`; raw files unmodified. |
| 2 Code produces the numbers | pass | `compute.py` makes `facts.json`, and `draw.py` reads every number on the slides from it. Nothing was typed by hand. No figure has changed since the wording was approved. |
| 3 Reconcile to published totals | pass | `reconcile.py`: 2,739 checks, all exact. England figures are on the commissioner basis and match NHS England's reported-only series to the unit for all 13 months. |
| 4 Two ways | pass, one to do | An independent reviewer rebuilt every figure with its own code (`review/`), and all of them match. Still to do: Paul's hand recompute of one figure in a spreadsheet. |
| 5 Definitions | pass | "Waits", not people, on every slide and in the caption, which now explains this. "Under 18 weeks" means waits still open that have lasted less than 18 weeks so far. There's no "median", "pathway" or "RTT" on the slides; footers say "referral to treatment". |
| 6 Kitchen's flags | pass | Six areas left out, as the slide 3 footer says: three took in Frimley's patients, and three are missing a trust's data. Every list is far over 150 waits. |
| 7 Claims | pass, with two caption notes | Every finding holds with NHS England's estimates for missing trusts. Every department improved (all 18 named ones and the five "Other" groups). No causes claimed. Caption notes (wording is Paul's, unchanged): (a) "One thing most people don't know" has no evidence behind "most"; the October review softened the same phrase to "many". (b) The caption no longer says that most of the year's 18-week rise came in March 2026, which the independent reviewer flagged; the slides make no claim about it either way. |
| 8 Licence and attribution | pass | Open Government Licence v3.0. "Source: NHS England referral to treatment statistics" is on every slide. No personal data. |
| 9 Human eyes | to do | Macarena: clinical meaning and plain names (lung conditions; care of older people as geriatric medicine). Leo: method. |
| 10 Show your working | pass | Every footer names the figure, the period and the source. `method.md` is ready to link. |

**Layout:** checked by `draw.py` on every slide, and by eye.
- No text past the margins, no labels overlapping each other, and no labels on dots or bars.
- Paul's brief departs from house style in two ways. 3A and 4A use clay three times (the house rule is twice) and have six rows (the house rule is five).

**Verdict: FIX FIRST.** The slides and numbers are right. Before posting:
1. Human review by Macarena and Leo, plus one hand recompute.
2. Optional caption tweak: "One thing many people don't know".

Human review: Macarena to do, Leo to do.
