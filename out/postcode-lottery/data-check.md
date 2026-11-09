# Data check: postcode lottery findings and v1 charts (28 October 2026)

Run with wait-watcher-data-check over `findings.md`, `facts.json`, `method.md` and `charts/`. No post or article yet.

| Step | Result | Note |
|---|---|---|
| 1 Sources | pass | NHS England RTT Full CSV extracts, July 2024 to August 2026 (addresses in `data/raw/rtt/_sources.json`), NHS England Missing data adjustments, ONS ICB boundaries (April 2026). Raw files unmodified. |
| 2 Code produces the numbers | pass | `compute.py` → `analyse.py` → `facts.json` → `draw.py`. No figure typed by hand. The only hand-set items are definitions (thresholds, plain names) and `facts.json`'s "lead" block, which copies values `analyse.py` produced; the copy is asserted against them. |
| 3 Reconcile to published totals | pass | `reconcile.py` re-run: 2,864 checks, all exact. 36 areas + no-area waits = all rows (7,189,213); commissioner basis = all rows − NONC. Every area × department in August 2026 matches the kitchen's `area_history.csv` (827 of 827). |
| 4 Two ways | pass | Two figures recounted by hand from the raw files with separate code (`spot_check.py`): Essex mouth and jaw 39.9% under 18 weeks (10,146 waits) and West Yorkshire mouth and jaw 11 weeks (2,242 treated). Both match. An independent recompute by Paul or Leo is still recommended before publishing. |
| 5 Definitions | pass, with notes | Waits, not people, for a) and c); "people treated" for b), which is right for completed pathways. Areas are by where patients live (local commissioner). Departments use plain names with NHS names. b) is in weekly bands and covers only those treated. |
| 6 Kitchen's flags | pass | Small numbers dropped and counted (270 pairs under 1,000 waits; 406 under 150 treated). Missing-hospital pairs dropped per department (126; 114 for b). Frimley areas left out before April 2026. The provider check leaves out 66 "check before using" providers and the four trusts with missing months. |
| 7 Claims | **fix before writing** | The lead (mouth and jaw) is robust: top two on all three measures, top five for 24 of 24 months, and top at provider level. **But the single worst point, Leicester at 57 weeks, is partly long-waiter clearing.** Its share under 18 weeks rose from 28.9% to 45.3% in a year. Say "11 to 42 weeks, and 57 in one area that's clearing its longest waits", or explain it. The v1 charts show 57 without that note. Plastic surgery on the share measure is a blip (top five in 5 of 24 months), so don't lead on it. No causes are claimed. |
| 8 Licence and attribution | pass | Open Government Licence. The map footer has the ONS attribution word for word. |
| 9 Human eyes | to do | Macarena: the oral surgery case mix and the Leicester reading. Leo: the method (the median from bands; persistence on a rolling three months). |
| 10 Show your working | pass | `method.md` lists every source file, definition, threshold and check. Alt text is in `charts/alt-text.md`. |

**Charts:**
- **Layout:** 0 problems (margins, text on text, text on dots and bars, nothing under 22 px). Checked by eye at full size and at 400 px wide.
- **Chart 1 is dense.** Eleven departments are readable on a phone at the 22 px minimum. Brain and spine surgery and lungs are left off it (fewer than 20 comparable areas), and the footer says so.
- **No headlines,** as asked: each chart has a unit line, labels, values and a source footer only.

**Verdict: FIX FIRST.** The findings and numbers pass. Before any post:
1. Decide how to present Leicester's 57 weeks (caveat on chart 2, 3 and 4, or lead with the 11-to-42 range).
2. Choose the neighbour pair: Lincolnshire against Leicester (treated measure, carries the Leicester caveat) or North East London against Essex (share under 18 weeks, cleaner).
3. Human review (Macarena, Leo) and an independent hand recompute.
