# What changed inside the list: post draft, carousel brief, data check (before drawing)

## Post (revised 27 October 2026, second edit: not publication-ready)

The NHS waiting list is about the same size as a year ago: 7.2 million waits in August, against 7.3 million in August 2025. But the mix has changed.

A year ago, 61% of waits had lasted under 18 weeks. This August it was 65%. The mix shifts all the time: older waits leave, new ones join, and the rest get older.

The fall in waits over 18 weeks was concentrated in March. At providers that sent figures every month, those waits fell by a net 319,000 over the year, and by 231,000 in March alone. March 2026 was also the date for NHS England’s interim aim of 65%.

The figures show what changed, not why. More waits ended in treatment: 6.5% more per working day than in March 2025. More than usual left the list without being reported as completed, which NHS England calls unreported removals. In its 2025 analysis, where a reason was recorded, about half involved the patient starting treatment. New waits were up 3.5% on the year.

Between the end of March and the end of August, waits over 18 weeks rose by 98,000.

We’ll keep watching whether March’s improvement lasts.

Follow for more.

Sources: NHS England, Referral to Treatment waiting times, April 2024 to August 2026; NHS England, Reforming elective care for patients; NHS England, Derived unreported removals summary.

Words: 198 (body, before the sources line). Voice scan: no banned words.

**First comment:**

Sources:
NHS England, Referral to Treatment waiting times, 2024-25: https://www.england.nhs.uk/statistics/statistical-work-areas/rtt-waiting-times/rtt-data-2024-25/
NHS England, Referral to Treatment waiting times, 2025-26: https://www.england.nhs.uk/statistics/statistical-work-areas/rtt-waiting-times/rtt-data-2025-26/
NHS England, Referral to Treatment waiting times, 2026-27: https://www.england.nhs.uk/statistics/statistical-work-areas/rtt-waiting-times/rtt-data-2026-27/
NHS England, Reforming elective care for patients: https://www.england.nhs.uk/wp-content/uploads/2023/04/reforming-elective-care-for-patients.pdf
NHS England, Derived unreported removals summary: https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2026/04/20260414-Unreported-Removals-Summary.docx

**Alt text (one sentence per slide):**

1. Monthly stacked bars from April 2024 to August 2026 show waits on the list by how long they had lasted: about 7.22 million waits in August 2025 and 7.19 million in August 2026 at providers that sent figures every month, with the share under 18 weeks rising from 61% to 65%.
2. Bars of the monthly change in waits over 18 weeks from September 2025 to August 2026 show a fall of 231,000 in March 2026, far larger than any other month, a net fall of 319,000 over the year, and a rise of 98,000 between the end of March and the end of August.
3. Paired bars show the share of waits under 18 weeks rising between August 2025 and August 2026 in the six departments where waits over 18 weeks fell most, from 50.1% to 56.8% in ear, nose and throat, with all 18 named departments improving and none reaching the 92% standard.
4. The Waiting Times heartbeat logo above the words "Follow for more. NHS data, made clear for everyone.", with The Waiting Times on LinkedIn and substack.com/@thewaitingtimes on Substack.

## Carousel (revised; exports in `slides/`)

Footer on slides 1 to 3: "Waits for hospital treatment in England at the NHS trusts and independent providers that sent figures every month, April 2024 to August 2026 (four NHS trusts with missing months are left out). Source: NHS England referral to treatment statistics."

1. **"About the same number of waits. A different mix."** (`1-mix`) Monthly stacked bars by how long waits had lasted. August labels give both the count (7.22m and 7.19m) and the share under 18 weeks (61% and 65%).
2. **"Waits over 18 weeks fell most in March 2026."** (`2-march`) Monthly change, September 2025 to August 2026. "March: down 231,000". "End of March to end of August: up 98,000". Note: "This shows how the number changed, not why. Over the whole year, the net fall was 319,000."
3. **"All 18 departments improved. None has reached the 92% standard."** (`3-departments`) The six departments where the number of waits over 18 weeks fell most, chosen on the same basis. "Improved" is defined on the slide. The highest department (care of older people, 84.3%) is named, so readers can see none has reached 92%.
4. **Closing slide** (`4-follow`): present, unchanged (The Waiting Times).

## Data check

| Step | Result | Note |
|---|---|---|
| 1 Sources | pass | 29 RTT Full CSV extracts (download addresses in `data/raw/rtt/_sources.json`). e-RS (`data/processed/ers`) and WLMDS (`data/processed/wlmds`), cleared in `registry.json`. *Reforming elective care for patients* for the March 2026 aim (quote checked in the PDF). |
| 2 Code produces the numbers | pass | `compute.py` and `analyse.py`; nothing typed by hand. |
| 3 Reconcile to published totals | pass | `reconcile.py` re-run: 2,864 checks, all exact. `compute.py` stops unless all 29 months of England waits, waits up to 18 weeks and waits over 52 weeks equal the reconciled figures. All match. |
| 4 Two ways | pass, one to do | The March shape shows in the monthly RTT files and, independently, in the weekly WLMDS (over-18-week waits fell every week of March, 2.82m → 2.59m). Still to do: one hand recompute. |
| 5 Definitions | pass, with flags | Waits, not people. "Like for like" leaves out the four trusts with missing months; the post says "at hospitals that sent figures all year". "46 hospitals" means 46 providers (45 NHS trusts and one independent hospital), and trusts can run several hospitals. |
| 6 Kitchen's flags | pass | Missing trusts excluded from like-for-like figures. Small providers excluded from the trust spread. |
| 7 Claims | **check with Paul** | "The month the NHS had aimed to reach 65%" sits next to the March fall. It's true and sourced, but readers may hear "because". The data doesn't say why. "People coming off the list without a recorded treatment" is an indirect measure. The post says the figures can't split it, which is honest. No percentage-point deltas. Voice: no banned words. |
| 8 Licence and attribution | pass | Open Government Licence. |
| 9 Human eyes | to do | Macarena (does the "list checks" wording match how clinicians see validation?), Leo (method, especially the flow arithmetic). |
| 10 Show your working | pass | Sources line and first-comment links drafted. Method in `findings.md`. |

**Verdict: FIX FIRST.** The numbers pass. Before drawing: Paul's OK on the framing (step 7) and the brand for slide 4. Before posting: human review and one hand recompute.

**Drawn, 27 October 2026 (`draw.py` → `slides/`), as The Waiting Times.**
- Every number on the slides is read from `data/` and `facts.json`. `draw.py` asserts the stacked bars equal the like-for-like figures and that March's bar (231,480) and "98,000 back" equal `facts.json`.
- Slide 3's department shares are recounted from the two August raw files without the four trusts with missing months. Ear, nose and throat goes from 50.1% to 56.8%, against 50.2% to 56.8% on all rows. All 18 named departments improved on this basis too, and the script stops if not.
- Wording changed for accuracy:
  - Slide 3 says "Every department improved", not "Shorter waits": what rose is the share under 18 weeks, not the average wait.
  - The post now quotes NHS England's own explanation of people leaving the list without a recorded treatment.
- Layout: 0 problems (margins, text on text, text on bars, nothing under 22 px). Checked by eye; the March label was moved off a gridline, and two notes were rebalanced to avoid orphan words.
- Step 7 resolved: the March target line stays (true and relevant), with NHS England's explanation beside it, so it can't be read as an accusation.

**Verdict: FIX FIRST** until human review (Macarena, Leo) and one hand recompute are done.

**Second edit, 27 October 2026 (Paul's brief).** What changed and what was checked:
- **Share vs count.** The post no longer jumps from the share to the count. In the consistent-reporting group, the share under 18 weeks rose 4.27 points over the year; 2.77 of those came in March (65%), then it held (65.3% in March, 65.2% in August). So "concentrated in March" is said of the fall in waits over 18 weeks only. Its net fall over the year was 319,239; March alone saw a fall of 231,480.
- **"Back" removed.** "98,000" is now described as the net rise in waits over 18 weeks from end of March to end of August (2,406,441 → 2,504,624). That is the same as the sum of the April to August monthly changes. It doesn't mean the same patients returned.
- **Working days rechecked.** March 2025 had 21 and March 2026 had 22 (no bank holidays in either March). Completed waits per working day: 70,936 → 75,543, up 6.5% (an earlier note said 6.6%).
- **Removals source rechecked.** NHS England's 49% figure is for unreported removals (records), not people. It comes from its 2025 analysis, where a reason was recorded. The same document says these "are not the same thing as" list-validation removals, so the post no longer links them to list checks or funding. In our consistent-reporting group, unreported removals were 14.4% of all removals over the year, in line with NHS England's "14% since 2021". In March 2026 they were 341,597, against a median month of 246,022 and 234,671 in March 2025.
- **Target wording.** "Interim aim of 65%" (*Reforming elective care for patients*: "By March 2026 the percentage of patients waiting less than 18 weeks … will be 65% nationally"), kept separate from the 92% standard. It's stated as a date, not a cause.
- **Two series kept apart.** The post's opening (7.3m → 7.2m, 61% → 65%) is NHS England's national series (commissioner basis). Every other count is the consistent-reporting group, and the post and footers say so.
- **Slide 3.** The six departments are ranked on the consistent-reporting group (same six; urology and skin swap places). The script stops unless all 18 named departments improved and none is at or above 92%. Area and provider claims are removed (saved for another post).
- **Layout:** 0 problems. Checked by eye at full size and at 400 px wide.

**Verdict: FIX FIRST.** Not publication-ready: human review (Macarena, Leo) and the independent hand recompute are still to do.
