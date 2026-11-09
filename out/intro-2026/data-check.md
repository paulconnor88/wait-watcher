# Data check: Wait Watcher introductory post (finished slides)

Run with the wait-watcher-data-check checklist on 23 October 2026. It covers the three slides in `slides/`, drawn by `draw.py` from `facts.json` and the approved `wording.md`.

| Step | Result | Note |
|---|---|---|
| 1 Sources | pass | NHS England: RTT Full CSV files, RTT Overview Timeseries (August 2026 edition), Statistical Press Notice (8 October 2026), RTT user guidance, *Reforming elective care for patients* (6 January 2025) and *Medium Term Planning Framework 2026/27 to 2028/29* (27 October 2025). ONS mid-year estimates (mid-2025). All official. |
| 2 Code produces the numbers | pass | `compute.py` makes `facts.json`. The press notice's "around 6.2 million" is quoted, not computed. |
| 3 Reconcile to published totals | pass | `reconcile.py`: 2,864 checks, all exact. August 2026 waits (7,158,164) and waits under 18 weeks (4,667,554) equal the timeseries and the press notice's Table 1. |
| 4 Two ways | pass, one to do | 65.2% appears three ways: ours, the timeseries, and the press notice. Still to do: one hand recompute. |
| 5 Definitions | pass, with one flag | The measure is worded as "waiting less than 18 weeks", never "seen within". Flag: the slide 1 subtitle says "people on the waiting list", but the count is waits. Slide 3 uses people (NHS England's estimate) and explains the difference in its footer. |
| 6 Kitchen's flags | pass, with one finding | Four trusts sent no data for August 2026, including Sheffield Teaching Hospitals, absent since July 2025. **England figures are unaffected** (NHS England's reported figures have the same gap, and the estimates basis fills it). **Finding:** the area checks in the August carousel missed Sheffield, because it was absent in both Augusts, so South Yorkshire's area figure on that map is missing its biggest trust. |
| 7 Claims | pass, with decisions | Targets were confirmed from source rather than taken from the brief; there's an extra 2026/27 milestone of 70%. "Last met" depends on basis (September 2015 with estimates, February 2016 reported). "1 in N" sits at 9.5. No causes, no em dashes. |
| 8 Licence and attribution | pass | Open Government Licence. Slide 3 also credits ONS. |
| 9 Human eyes | to do | Macarena and Leo. |
| 10 Show your working | pass | `method.md` |

**Decisions (approved by Paul, 23 October 2026):**
- Slide 2 uses the "with estimates" basis, labelled "last met September 2015".
- Slide 2 marks both milestones: 70 in 2026/27 and 92 by March 2029.
- Slide 3 says "about 1 in 10".

**Layout:**
- `draw.py` checked every slide for text past the margins, text on text, and text on shapes or dots, and found nothing.
- The first draft had three problems, all fixed: a label and one footer line past the margin, and two milestone labels colliding.
- All three slides were also checked by eye.
- Code drew everything; no image model was used.

**Caption numbers:**
- About 65 in every 100 on the list have waited less than 18 weeks; about 35 in every 100 longer (August 2026).
- 7.2 million waits reported (7,158,164); about 7.4 million including NHS England's estimates for four trusts that didn't report.
- About 6.2 million people (NHS England's estimate, statistical press notice, 8 October 2026).
- The NHS standard: at least 92 in 100 waiting no more than 18 weeks (NHS Constitution, NHS England RTT user guidance). Last met September 2015 (with estimates).
- Milestones: 65 by March 2026 (met: 65.3 in March 2026), 70 in 2026/27, 92 by March 2029.
- About 1 in 10 people in England (6.2 million of 58.8 million, ONS mid-2025).

**Verdict: FIX FIRST.** The slides and numbers are right. Before posting:
1. Human review by Macarena and Leo.
2. One hand recompute.


**Second pass, 23 October 2026: slides redrawn (`draw2.py`, `slides-v2/`), post rewritten (`post.md`)**

What changed, from Paul's second-pass brief:
- **Last met is now February 2016 everywhere.** Slide 2 plots NHS England's reported series, the same basis as our England figures. On it the last month at or above 92 is February 2016 (92.1), which matches NHS England's own statements at the time: the February 2016 press notice (92.1%) and the RTT Annual Report 2018-19, 1.1.2. This replaces the approved "September 2015" (with-estimates basis). Note for the record: NHS England's *current* with-estimates series shows February 2016 at 91.7, because estimates for trusts missing that month were added later. The post's first comment says "the last month NHS England reported the standard as met", which is true on either reading.
- **Waits, not people,** on slides 1 and 2. People appear only on slide 3, where the 6.2 million is NHS England's estimate of people.
- **February 2024 break:** the timeseries' footnote 11 says community services stopped being counted from February 2024 data. The line is broken there and labelled. The step itself is small (57.0 in January, 57.6 in February), so it's marked as a change of definition, not a jump.
- **Targets** sit in two callouts under the chart, not on it.

Every number on the graphics is read from `facts.json`, and `draw2.py` stops if any differs from the reference figure. The table is in `numbers.md`; all 11 match.

**Caption numbers (post, alt text and first comment):**
- 92 (standard), about 65 and 35 in every 100 waits, 7.4 million waits, about 6.2 million people, 1 in 10: as on the graphics.
- February 2016 (92.1): `facts.json` 2_standard.last_met; NHS England press notice, February 2016.
- 70 in 2026/27 and 92 by March 2029: `facts.json` 2_targets.
- About 47 in 2020 (alt text only): `facts.json` 2_long_run, July 2020, 46.8.
- 58.8 million: ONS mid-2025, 58,834,800.
- Four trusts with no figures: NHS England press notice, note 2, and its Missing data adjustments file.

**Process claims in the post:**
- "Checked against their published totals": **true.** Our August 2026 figures (7,158,164 waits, 65.2% under 18 weeks) equal NHS England's to the unit (`reconcile.py`, 2,864 checks), and the 7.4 million equals the timeseries' with-estimates total (7,370,100). The 6.2 million is NHS England's own estimate, quoted rather than recomputed.
- Clinician review: **left out.** Step 9 is still "to do", and no ongoing review is recorded as agreed.

**Layout:** `draw2.py` checks every slide for text past the margins, text on text, text on shapes, and any text under 16 pt (22 px). 0 problems. Also checked by eye at full size and at 400 px wide.

**Verdict: FIX FIRST.** Numbers and slides are right. Before posting:
1. Human review (step 9).
2. One hand recompute (step 4).

**Revisions from Paul, 23 October 2026 (afternoon):**
- Slide 1: new headline and subtitle, figures as percentages, the bar replaced by the two targets as text. Numbers re-checked by `draw2.py` (`numbers.md`): all match.
- Slide 2: the February 2024 label and line break removed (explained in the first comment instead; the step is 0.5 points). Targets drawn as open dots with a key. **Placement note:** the 70% target is for the financial year 2026/27, and NHS England doesn't name a month; the dot is at March 2027, the end of that year. The chart now runs to 2029, so it has future space, and nothing joins the dots to the data line.
- **Wording flag:** Paul asked for "The NHS aims to have people seen in under 18 weeks". The standing wording rule is never "seen within 18 weeks", because the 18 weeks runs to the start of treatment, not to being seen. Drawn as "The NHS aims to treat people within 18 weeks", pending Paul's choice.
- **Headline decided (Paul: "whichever is clinically correct"):** "The NHS aims to start hospital treatment within 18 weeks." The NHS Constitution gives the right to *start* consultant-led treatment within 18 weeks of referral, and the clock stops when treatment starts, not when someone is first seen. "Seen" was wrong, and "treat people within 18 weeks" slightly overstated it.

**Paul's new post text, 23 October 2026 (evening):** claim-by-claim check against the source documents in `post-check.md`. **Verdict: FIX FIRST.** Four fixes:
1. Label the 7.4 million as including NHS England's estimates, or use the commissioner basis (7.2 million).
2. The reason given for the 92% standard doesn't match NHS England's own (patient choice, missed appointments, clinical exceptions).
3. "65% of waits", not "of people".
4. 70% is the 2026/27 target; the plan names no month.

All four applied (Paul kept 7.4 million, labelled). Slide 3's subtitle now carries the same label. Still to do: human review and one hand recompute.

**27 October 2026:** at Paul's request, slide 3's subtitle no longer says the 7.4 million includes NHS England's estimates. The post itself still carries that label, which is where our rule needs it, so the claim stays covered. Wordmark and closing-slide details changed to The Waiting Times. No figures changed; layout check 0 problems.
