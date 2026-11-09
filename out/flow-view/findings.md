# Findings: the flow view (level one), April 2024 to August 2026

Drafts only. Nothing here is for publication. Written 1 November 2026 with leo-analyst. The numbers are in `facts.json`, and the method is in `method.md`.

## What we've got

- **Coverage:** 29 months (April 2024 to August 2026), 18 named hospital departments, 36 areas and 565 providers.
- **Four measures from NHS England's monthly files:**
  - referrals in (new waits starting)
  - people treated with an operation or procedure (admitted)
  - people seen and discharged or treated without admission (non-admitted)
  - people waiting
- **Checks:**
  - England matches NHS England's published totals exactly, every month, on all four measures plus waits under 18 weeks: 150 of 150 checks.
  - Two hand recounts from the raw file match: Essex mouth and jaw, and Gloucestershire Hospitals.
- **Headline:** in the last 12 months (September 2025 to August 2026), 21.4 million waits started and 18.3 million ended in treatment. The list still fell by 154,000, to 7,158,164.

## What's odd (and what we did about it)

- **Story: the bath has a second plughole.**
  - Referrals in exceeded people treated in **every one of the 29 months**: by 3.0 million over the last year.
  - On the spec's definition, the list was "filling" every month for two and a half years. Yet it fell by 380,000 over the period.
  - The difference is waits that left without a recorded treatment ("other removals"): 3.2 million in the last 12 months, about 1 in 7 (14.9%) of everything that left the list. Both years are the same (14.9%).
  - NHS England's own estimate of these "unreported removals" is about 14% (April 2026).
  - **Consequence for the spec:** "net flow positive means the list is filling" is wrong in practice. We'd show the list's actual change, with other removals as a named second plughole, not a footnote.
- **Story: locally, the sums only roughly add up.** Other removals range from minus 50% of the list a year (Shropshire, Telford and Wrekin) to plus 123% (Gloucestershire).
  - It's mostly one hospital each:
    - Gloucestershire Hospitals records 85,000 more starts than treatments a year.
    - Shrewsbury and Telford, and the Robert Jones and Agnes Hunt orthopaedic hospital, record about 29,000 *more* treatments than starts. That looks like patients arriving mid-wait from other hospitals.
  - At hospital level the extremes are all specialist or private providers:
    - Cancer centres treat more than they start: the Royal Marsden and the Christie.
    - Private hospitals start far more than they finish.
  - These are recording and transfer effects, not the bath. **Excluded** from any local "filling or draining" ranking until we understand them; the local tables below are for Macarena and the radiologist, not readers.
- **Watch out: "people treated" is generous.** The non-admitted count (four in five of the "treated" figure) includes clock stops without treatment: first seen and discharged, a decision not to treat, starting active monitoring. Suggested label: "seen or treated". These are also waits, not people: one person can be on more than one list.
- **Excluded: Frimley.** The three areas that took it in (April 2026) are left out of 12-month area comparisons; Frimley itself stops in March 2026.
- **Excluded: missing data.** Eight areas where hospitals that sent no figures held over 2% of waits in at least one of the months are left out of the area table: Cornwall, Derbyshire, Devon, North East London, Northamptonshire, Nottinghamshire, South Yorkshire and West Yorkshire.

## Findings, ranked

**1. More people join the waiting list than are treated every single month. The list only falls because about 1 in 7 leave some other way.**
- The numbers, last 12 months:
  - 21,392,321 referrals in
  - 18,346,765 seen or treated
  - 3,199,748 other removals
  - list down 154,192
- Every one of the 29 months had more referrals in than people treated.
- The picture: the bath. The tap (21.4m), the plughole (18.3m), the second plughole (3.2m), the water level (7.16m).
- Strength: **strong.** It reconciles exactly to NHS England, and NHS England's own analysis puts the hidden plughole at about 14%.
- Watch out: other removals aren't all validation. They include people who moved, went private, declined or died, plus recording noise. Never call it "fudging". NHS England says these are "not the same thing as" validation removals.

**2. Since March, the list has been growing again.**
- The numbers, April to August:

  | | 2026 | 2025 |
  |---|---|---|
  | Change in the list | up 143,329 | down 106,242 |
  | Referrals in | up 1.8% on a year earlier | |
  | People seen or treated | down 0.9% on a year earlier | |

  From September 2025 to March 2026, the list fell by 297,521.
- The picture: the list month by month since April 2024, with the March dip and the climb after.
- Strength: **strong** on the arithmetic, **medium** on meaning. Five months is a short run. Some of it may be seasonal: the list fell in April to August 2025, so the seasonality is mixed. The 24-month view should go alongside.
- Watch out: don't call it a trend yet. Check again with September's figures (out 12 November).

**3. March 2026: more people were treated, but most of the list's fall came from the second plughole.**
- The numbers, March 2026:
  - Seen or treated: 1,689,985, the highest month in the period. That's up 10.0% on March 2025, or about 5% per working day (22 working days against 21).
  - Other removals: 345,955, about 91,000 more than a typical month (median 255,257).
  - The list fell by 110,117, although more people joined than were treated (net +235,838).
  - April and May then added 138,820 back.
- Ten biggest movers, all hospital trusts with other removals well above their usual level. The four largest falls: Nottingham University Hospitals (down 8,536), Barts Health (down 6,821), Royal Free London (down 6,597), Manchester University (down 5,863).
- The picture: January to May 2026, four bars a month (referrals in, seen or treated, other removals, change in the list).
- Strength: **strong.** It matches Post 3's finding that 73% of the year's fall happened in March.
- Watch out: naming trusts. Fine for clinicians; for readers, use areas or none.

**4. At today's rate of treatment, England's list would take 4.7 months to clear. It was 4.8 a year ago.**
- The numbers, by department (months to clear, now against a year ago):

  | Department | Months to clear now | A year ago |
  |---|---|---|
  | Brain and nerves | 6.3 | 7.0 |
  | Ear, nose and throat | 6.0 | 6.3 |
  | Mouth and jaw | 6.0 | 6.1 |
  | Gynaecology | 5.7 | 5.6 |
  | Bones and joints | 5.5 | 5.8 |
  | Eyes | 3.8 | 3.5 |
  | Skin | 3.8 | 3.8 |
  | General medicine | 3.2 | 3.8 |
  | Care of older people | 3.1 | 2.9 |

- Over the same year, England's share of waits under 18 weeks rose from 61.0% to 65.2%, a much bigger change than months to clear.
- The picture: a ranked bar per department, with a year-ago tick.
- Strength: **medium.** It's easy to grasp, but it's a ratio, not a wait. It ignores the second plughole and the order people are seen in. The spec's label "at today's rate of treatment" is essential.
- Watch out: it mixes outpatient-heavy and surgical departments. Eyes clears fast because most of its clock stops are clinic visits.

**5. The second plughole is much bigger in medical departments than in surgical ones.**
- The numbers: other removals as a share of everything leaving the list, last 12 months:

  | Department | Other removals |
  |---|---|
  | Stomach and bowel | 29% |
  | General medicine | 26% |
  | Heart | 23% |
  | Brain and nerves | 21% |
  | Urology | 21% |
  | Lungs | 21% |
  | Mouth and jaw | 6% |
  | Heart and lung surgery | 5% |
  | Plastic surgery | 1% |

- Strength: **medium.** It's consistent, but we can't say why. Possible reasons include pathways moving to diagnostics, cancer pathways or validation; that's a question for the radiologist and Macarena.
- Watch out: no causes.

**6. Departments where referrals and the list moved in opposite directions.**
- **Eyes:**
  - Referrals in down 0.7% in a year
  - Seen or treated down 4.2%
  - List up 6.0%
  - The one big department growing because treatment fell.
- **Ear, nose and throat, heart, lungs, skin and mouth and jaw:**
  - Referrals in up 3% to 4%
  - Lists down 2% to 7%
- Strength: **medium.** Eyes is a clean comparison; the others rely partly on other removals.

## Answers to the spec's five questions

1. **England, filling or draining:** on referrals in minus treated, filling every month. In reality the list drained from September 2024 to March 2026 and has filled since April 2026. Other removals were 14.9% of leavers in both years.
2. **Departments:**
   - Growing fastest: plastic surgery (up 6.2%), eyes (up 6.0%), care of older people (up 5.8%).
   - Shrinking fastest: general medicine (down 11.2%, small list), lungs (down 7.3%), heart (down 6.7%), brain and nerves (down 6.3%).
   - Months to clear: as finding 4.
3. **Areas and trusts:** the gap between referrals in and treated is widest in Gloucestershire (+133% of its list a year) and narrowest in Shropshire (−44%). Both are recording effects at one hospital (see "What's odd"). The provider top and bottom ten are all specialist or private providers with transfer patterns. **Not fit to rank yet.**
4. **March 2026:** both. Treatment rose (the highest month), but the list fell mainly because other removals jumped, and April and May took it back.
5. **Surprises:**
   - Eyes, where the list grew while referrals fell.
   - The medical departments' second plughole.
   - Months to clear changed by less than a month everywhere, most for brain and nerves (7.0 to 6.3).

## What this means for the build

- Show **four** numbers, not three: referrals in, seen or treated, other removals, people waiting. Other removals is the honest second plughole, and the radiologist will spot its absence first.
- Replace "net flow" with **the list's actual change**. Keep referrals minus treated only inside the other-removals sum.
- Label "people treated" as **"seen or treated"**, and "people" as **"waits"**.
- Show local flows (areas, trusts) only with a warning that transfers between hospitals and recording practice move the numbers, or start with England and departments only.

## What didn't make the cut

- **Area and trust rankings of filling or draining:** recording effects dominate (see "What's odd").
- **Months to clear for trusts:** private providers range from 1 to 30 months, depending on what they record.
- **Heart and lung surgery and general medicine trends:** small lists.

## Questions for next time

- **What makes up other removals?** NHS England's waiting list minimum data set (WLMDS) records removal reasons; we hold it in the kitchen. It could split the second plughole into validation, patient choice and the rest, by department.
- **Transfers between hospitals:** do they create starts without stops, and the reverse? Ask NHS England or a trust analyst.
- **Capacity:** the missing letter. One department sharing sessions, scanner hours and staff would give the plughole a size.
