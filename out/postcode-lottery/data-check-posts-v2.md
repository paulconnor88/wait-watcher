# Data check: postcode lottery LinkedIn v2 and Substack v2 (28 October 2026)

Run with wait-watcher-data-check over `linkedin-v2.md`, `substack-v2.md`, `facts.json`, `findings.md`, `method.md` and the `charts-v2` images they use. An independent reviewer (a fresh model with no shared context) tried to break both texts and recomputed the lead figures from `data/admitted_area.csv`.

| Step | Result | Note |
|---|---|---|
| 1 Sources | pass | NHS England RTT Full CSV extracts, July 2024 to August 2026 (`data/raw/rtt/_sources.json`); ONS ICB boundaries April 2026 (`kitchen/registry.json`, `icb_boundaries`). Unchanged since `data-check.md`. |
| 2 Code produces the numbers | pass, one fix | `analyse.py` re-run to a scratch copy today: every block of `facts.json` matches except one tie. Plastic surgery's best neighbour on the treated measure came out as Central East this time and Thames Valley in the published file (both on 8 weeks). The output isn't fully deterministic. That figure isn't used in either draft, but the tie-break should be fixed. The `lead`, `sanity` and `leicestershire_mouth_and_jaw` blocks are added afterwards by hand-run steps, as documented. |
| 3 Reconcile | pass | `data/processed/reconciliation.md` (28 October 2026, 10:00): 2,864 checks, all exact. Commissioner basis 7,158,164 = all rows minus NONC. |
| 4 Two ways | pass | **Independent recompute from the CSV:** West Yorkshire 11 weeks (2,242 treated), Leicester, Leicestershire and Rutland 57 (391), Essex, Kent and Medway, and Herefordshire and Worcestershire 42, Lincolnshire 14 (270). Cornwall 74.7%, Essex 39.9%, Essex over a year 10.5% and North East London 70.3% were also recomputed. All match `facts.json`. |
| 5 Definitions | **fix** | (a) The treated measure counts **admitted** pathways only, meaning day cases and inpatients. Oral surgery done in outpatient clinics isn't in it, and LinkedIn doesn't say so. (b) The two posts call it "mouth and jaw" and describe the work as "jaw operations" and "cancer operations". But maxillofacial surgery (treatment function 144) sits in NHS England's "other surgical" group, which we exclude. Oral surgery (C_140) may not cover what "jaw" suggests. Macarena should decide. (c) "Same hospital department" (Substack) reads as one hospital. It's the same specialty. (d) "People treated" is really completed pathways. `data-check.md` accepted this, and it's not re-opened here. |
| 6 Kitchen's flags | pass | No providers are named. Every area clears the small-number rules. Lincolnshire's 270 treated is the smallest figure quoted (implicitly), above the 150 minimum. |
| 7 Claims | **fix** | See the six claim fixes below. The biggest problem is the Lincolnshire against Leicestershire neighbour pair. |
| 8 Licence | fix | The Substack sources paraphrase the ONS attribution. Use the registry wording exactly: "Source: Office for National Statistics licensed under the Open Government Licence v.3.0. Contains OS data © Crown copyright and database right 2026". LinkedIn is fine: the attribution is in the map slide's footer. |
| 9 Human eyes | to do | Macarena: the plain name, what oral surgery covers, the admitted-only point and the Leicestershire reading. Leo: the method. |
| 10 Show your working | pass | The Substack has a method paragraph, sources and a corrections line. LinkedIn has sources and defines "typical". It needs the admitted-only point (5a). |

## Claim fixes

1. **The Lincolnshire against Leicestershire neighbour pair is misleading.** It's in LinkedIn, the Substack, and carousel slide 3.
   - On the treated measure they're 14 against 57 weeks.
   - On the waiting list itself they're almost the same. In August 2026, Lincolnshire had 48.9% of mouth and jaw waits under 18 weeks and Leicestershire 45.3% (`values.a_now.C_140`). Over a year, the reviewer's recount from `waiting_area_check.csv` gives 4.0% and 4.4%.
   - Lincolnshire's short treated wait reflects who it treats. Only 9 to 11% of the people it treated in the latest three windows had waited over a year. It doesn't mean a shorter list.
   - **Fix:** use the North East London against Essex pair (70.3% against 39.9%, `lead.neighbour_pair_a`). `data-check.md` already called that pair the cleaner one. Slide 3 needs redrawing.
2. **The Leicestershire reading is stated as fact.**
   - LinkedIn: "It has been working through its longest waits."
   - Substack: "is partly good news" and "is the worst point partly because it's improving".
   - The data backs the direction, but the wording has to be labelled as a reading. Our recount from `admitted_area.csv` (not yet in `facts.json`) shows Leicestershire's treated typical wait has been 53 to 58 weeks in every three-month window since April 2025. Since then, 51 to 64% of the people it treated had waited over a year.
   - That supports "treating its longest waiters". But it has gone on for about 18 months, so "for a while" undersells it.
   - Leicestershire is also among the three longest on the treated measure in 5 departments, gynaecology included (`same_places.b_admitted_median_weeks`). A fair critic could say the 57 isn't only mouth and jaw catch-up.
   - **Fix:** "Its figures look like an area treating its longest waiters." Add "about 6 in 10 of the people it treated had waited over a year", once that figure is computed into `facts.json` by `analyse.py`. Drop "for a while".
3. **"It's also the most consistent gap." (Substack)** Not supported as written. Mouth and jaw is second on the share under 18 weeks (joints and muscles is 53.1 against 34.8) and second on waits over a year (plastic surgery is 11.9 against 10.5). **Fix:** "It's near the top on the waiting-list measures too."
4. **Subtitle and LinkedIn "biggest gap"** is only true for people treated. **Fix:** name the measure. For example: "the biggest gap between areas, for people treated, of any department we looked at".
5. **13 against 11 departments.** The text says 13 but the gaps chart shows 11. **Fix:** add "(two with too few areas to compare aren't shown)" to the Substack chart caption.
6. **Smaller wording fixes:**
   - "recounted two numbers by hand … with separate code" becomes "recounted two numbers from the raw files with separate code".
   - "It's where you live, not where you're treated." is near the banned "X, not Y" pattern. Reword it to "Areas are where people live. Someone may be treated in a hospital outside their own area."
   - LinkedIn "between June and August" should say "between June and August 2026".
   - "full monthly waiting-list files" should be "full monthly referral-to-treatment files", because they include completed waits.

## Fairness

- **"Leicestershire" as shorthand.** The area is Leicester, Leicestershire and Rutland. Use the full name in the Substack title and at first mention, and say in a line that "Leicestershire" is short for the area.
- **Essex is named four times with no best case.** There is a fair one in `facts.json`: on general surgery, Essex's typical treated wait is 13 weeks, the better side of the starkest neighbouring pair (`top5.b_admitted_median_weeks` general surgery, against West and North London's 35). Add one line, in the Coventry and Warwickshire spirit.

## Verdict: FIX FIRST

The numbers are right. Every figure traces to `facts.json`, reconciles, and survived an independent recompute. The claims need work before either piece goes out.

**Fixes needed:**
1. Swap the neighbour pair to North East London against Essex in both texts, and redraw carousel slide 3.
2. Relabel the Leicestershire reading as a reading. Compute the share of treated patients waiting over a year into `facts.json` if it's going to be quoted.
3. Say the treated measure is day cases and inpatients only, and name the measure wherever "biggest gap" appears.
4. Replace "most consistent gap".
5. Use the full ONS attribution wording in the Substack sources.
6. Make the six wording fixes, the Leicester, Leicestershire and Rutland naming fix, and add the Essex general surgery line.
7. Make `analyse.py`'s neighbour tie-break deterministic (sort by name after value).
8. **Decision for Paul:** whether to keep 11 against 57 as the lead. With fixes 1 and 2, the cleanest lead may be the waiting-list measure: in August 2026, 75% of mouth and jaw waits in Cornwall were under 18 weeks, against 40% in Essex. Or the treated range of 11 to 42 weeks, with Leicestershire as the second paragraph. Carousel slide 1 shows 11 against 57.

**Human review:** Macarena to do; Leo to do.
