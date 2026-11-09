# Data check: post two, "How does your area compare?" (before drawing)

Run with wait-watcher-data-check on 23 October 2026, over `facts.json`, `findings.md` and the draft caption.

| Step | Result | Note |
|---|---|---|
| 1 Sources | pass | NHS England RTT Full CSV extract, August 2026 (and August 2025, revised). NHS England Missing data adjustments file. NHS England RTT Overview Timeseries for England. ONS "Integrated Care Boards (April 2026) Boundaries EN BSC". All official, raw files unmodified, addresses recorded. |
| 2 Code produces the numbers | pass | `compute.py` → `facts.json`; nothing typed by hand. |
| 3 Reconcile to published totals | pass | `reconcile.py` re-run: 2,864 checks, all exact. England is on the commissioner basis (65.2%, matching NHS England to the unit). Areas are on all rows (the standing rule); they add up to the file's 7,189,213 total, including 161,221 waits with no area. |
| 4 Two ways | pass, one to do | Every area was counted twice, from the raw file in `compute.py` and in the kitchen's `area_history.csv`, and they match. Still to do: one hand recompute (suggest Essex). |
| 5 Definitions | **fix (caption)** | Areas by where patients live (local commissioner), stated in the footer and caption. Waits, not people: the draft says "most people are being treated well within 18 weeks". The figure is waits still on the list that have lasted under 18 weeks, not people treated (fix A). |
| 6 Kitchen's flags | pass | Five areas no data (over 2% of waits at hospitals with no figures): grey and labelled. Three areas not comparable a year ago (Frimley): left out of year-ago claims. |
| 7 Claims | **fix (caption)** | Best and worst are by where areas are now, named with their figures. "In others, it's a very different picture": the range is 56% to 72%, so every area has most waits under 18 weeks. Fine if fix A is taken. Third place is a near tie (70.5% and 70.3%); say so on the ranking. Voice: no banned words in the draft. |
| 8 Licence and attribution | **fix (footer)** | ONS boundaries need their attribution word for word: "Source: Office for National Statistics licensed under the Open Government Licence v.3.0. Contains OS data © Crown copyright and database right 2026." The brief's footer shortens it to "Boundaries: ONS, Open Government Licence" (fix B). |
| 9 Human eyes | to do | Macarena, Leo. |
| 10 Show your working | **fix (caption)** | The draft's sources line doesn't follow docs/VOICE.md (publisher, exact title, semicolons) (fix C). Links list drafted for the first comment. |

**Verdict: FIX FIRST.** The numbers are right. Before drawing: fixes A to C (wording, Paul's call). Before posting: human review and one hand recompute.

**After Paul's approval (23 October 2026): slides drawn and caption filled.**
- Every number on the slides comes from `facts.json`: the headline (72%, 56%), the six map labels, all 31 bars and England (65.2%), and the no-data list. The caption's 72, 56, 65 and 36 were checked against `facts.json` by script. All match.
- The ranking shows one decimal place, so close ranks are visible (West Yorkshire 70.5%, Gloucestershire 70.3%).
- Layout: `draw.py` checks margins, overlapping text, text on bars, and text under 16 pt (22 px): 0 problems. On the map, labels are placed only in clear space (off every area and every pointer line), and no pointer lines cross. Checked by eye at full size and at 400 px wide.
- Fixes A to C applied. Footer B uses the ONS attribution word for word. Voice re-scan of the caption and alt text: no banned words.
- Names: the ranking uses three approved short names. The map's grey labels use "Cornwall" and "Derbyshire" for Cornwall and the Isles of Scilly and Derby and Derbyshire; the full names are on the ranking's no-data line. "Central East" is kept as NHS England names it.

**Verdict: FIX FIRST** until human review (Macarena, Leo) and one hand recompute (Essex) are done. Nothing else is outstanding.
