# Data check: postcode lottery v2 feed set (28 October 2026)

Same `facts.json` as v1. No new analysis, except one lookup for the newsletter chart: Leicestershire mouth and jaw in August 2025 and August 2026, read from `area_history.csv` and asserted against `facts.json`. It's now saved there as `leicestershire_mouth_and_jaw`. Drawn by `draw_v2.py`. Alt text: `alt-text.md`.

| Step | Result | Note |
|---|---|---|
| 1 to 4 Sources, code, reconcile, two ways | pass | Unchanged from v1 (`../data-check.md`). Every number on the slides is read from `facts.json`. |
| 5 Definitions | pass | "Typical total wait" is the median of completed admitted waits, defined in every footer. Mouth and jaw surgery = oral surgery. Short names are expanded in the footers (Leicestershire, Staffordshire, Bristol). |
| 6 Kitchen's flags | pass | No-data areas are grey on the map, and the small-number rules are unchanged. |
| 7 Claims | **pass with changes** | Paul's slide 1 "Same operation." was dropped: mouth and jaw is a department of many procedures, not one operation. "About 10 months apart" became "more than 10 months apart" (46 weeks = 10.6 months). Slide 2's "Where you live decides…" became "Waits for mouth and jaw surgery vary hugely by area.", because "decides" is causal and "jaw surgery" undersells the department. Slides 3 and 4 are as briefed. The Leicestershire caveat is on every slide where Leicestershire appears (1 to 4, and the three newsletter charts that name it). |
| 8 Licence | pass | The map carries the ONS attribution word for word. |
| 9 Human eyes | to do | Macarena, Leo. |
| 10 Show your working | pass | Footers give the measure, period, basis and source. `alt-text.md` covers all nine images. |

**Phone rules:**
- Feed labels are at least 21 pt (29 px); numbers at least 30 pt (42 px); at most five rows; footers 16 pt (22 px).
- The layout check found 0 problems.
- At thumbnail width (216 px), every headline and big number reads.

**Verdict: FIX FIRST.** Not publication-ready until Paul approves the two changed headlines and Macarena and Leo have reviewed.

**Revision (28 October 2026, Paul):**
- Slide 2 now lists the shortest three (West Yorkshire 11, Lincolnshire 14, North East and North Cumbria 19) and the longest. The longest "three" is four areas: Leicestershire 57, then Kent and Medway, Essex, and Herefordshire and Worcestershire all on 42 weeks. All four are shown, and the footer says so.
- Slide 3 has a locator map with the two neighbouring areas in their colours.
- The ONS attribution is now in slide 3's footer, as it has a map. Both slides' layout checks found 0 problems, and the alt text is updated.
