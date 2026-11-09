# Findings: what changed inside the waiting list, April 2024 to August 2026

Made with leo-analyst. Counts: `compute.py` → `data/`; analysis: `analyse.py` → `facts.json`. Words: docs/VOICE.md.

## What we've got

- **Data:** 29 monthly RTT Full CSV extracts (April 2024 to August 2026), by trust × local commissioner × department, in weekly bands. Also new waits (new RTT periods) and completed waits.
- **England is on the commissioner basis.** Every month's waits, waits up to 18 weeks and waits over 52 weeks match the reconciled figures exactly (`reconcile.py`: 2,864 checks, all exact, re-run today).
- **The headline:**

  | | August 2025 | August 2026 | Change |
  |---|---|---|---|
  | All waits | 7,312,356 | 7,158,164 | down 154,192 |
  | Up to 18 weeks | 4,458,454 (61.0%) | 4,667,554 (65.2%) | up 209,100 |
  | 18 to 52 weeks | 2,665,200 | 2,380,674 | down 284,526 |
  | Over 52 weeks | 188,702 | 109,936 | down 78,766 |

- **Like for like.** Leaving out the four trusts with missing months (Sheffield, Torbay, Plymouth, Northampton General), all rows:
  - The list went from 7,219,832 to 7,189,213, down 0.4%. It hardly changed.
  - The share up to 18 weeks went from 60.9% to 65.2%, so the shape change is real and not caused by the missing trusts.
  - Most of the headline's 154,000 fall is those trusts dropping out: they held 125,712 waits in August 2025.

## What's odd (and what we did about it)

- **March 2026: story.** Waits of 18 to 52 weeks fell by 206,000 in one month (commissioner basis), the biggest move in the 29 months. Waits up to 18 weeks rose by 124,000.
- **Missing trusts: excluded** from every trust, flow and spread figure (like for like). England's headline figures carry NHS England's own gap.
- **Small providers: excluded from the trust spread.** More than 300 small independent providers swamp a simple count of "trusts that improved", so the spread uses the 129 providers with at least 10,000 waits.
- **e-RS doesn't match.** Bookings were flat (11.52m and 11.54m in the two years), while new RTT waits rose 3.5%. RTT new waits include referrals that don't go through e-RS. Noted, not resolved.

## Findings, ranked

**1. The list didn't get shorter. It got younger.**
- The numbers (like for like, August 2025 to August 2026): waits up to 18 weeks rose by 288,620 (4,395,969 → 4,684,589). Waits over 18 weeks fell by 319,239 (2,823,863 → 2,504,624). The list as a whole fell by 30,619 (0.4%).
- The picture: stacked bands over time, April 2024 to August 2026 (slide 1).
- Strength: strong. It's the same in the commissioner-basis series and in the like-for-like one.
- Watch out: it needs 29 months to show it isn't a one-month blip. The stack makes that visible.

**2. Nearly three-quarters of the year's fall in longer waits happened in one month: March 2026.**
- The numbers (like for like): waits over 18 weeks fell by 319,239 over the year. 231,480 of that fell in March 2026 (73%). From March to August, 98,183 came back. August 2025 to February 2026 saw a fall of 185,942.
- March 2026 was the month NHS England's plan said 65% would be reached (*Reforming elective care for patients*: "By March 2026 the percentage of patients waiting less than 18 weeks … will be 65% nationally").
- In March, 46 providers (45 of them NHS trusts) saw their over-18-week waits fall by 10% or more (and at least 1,000) in one month. In the other 28 months it was about 1 a month (34 in total).
- The picture: the over-18-week line by month, with March marked; or a bar of the year's fall split "March" and "the other 11 months" (slide 2).
- Strength: strong for "it happened in March"; it doesn't depend on any threshold.
- Watch out: timing next to a target is an observation, not proof of why. Say "the month the NHS aimed for 65%", not "because of the target".

**3. March had more treatment than usual, and more waits than usual leaving the list without being reported as completed (unreported removals: counted as removals, not people).**
- The numbers: completed waits in March 2026 were 1,661,939, against 1,489,656 in March 2025. That's up 11.6%, or 6.5% per working day (22 working days against 21; corrected 27 October from 6.6%).
- Movement off the list not explained by new and completed waits (list last month + new − completed − list this month) was 341,597 in March 2026. The median month is 246,022, so March had about 96,000 more than usual.
- Where the falls were sharp, most of the March drop stayed. At the 45 sharp-drop trusts, over-18-week waits went 1,013,837 → 864,792 in March and stood at 893,399 in August, so about a fifth came back.
- At all other trusts, March's fall fully reversed by August (1,610,125 in February → 1,529,334 in March → 1,609,739 in August).
- Strength: medium. The "other movement" figure is an indirect measure: it includes validation (list checks), data corrections and transfers, and has a big baseline every month.
- Watch out: don't call it "validation" as a fact. The data can't separate a list check from a data correction. A sharp drop that stays down is consistent with list checks; the dataset doesn't record removals.

**4. Sharp one-month drops explain somewhere between a tenth and all of the fall, depending on the line you draw, so that number isn't used.**
- The numbers: the share of the year's fall made up of sharp trust drops is 115% at 5%/500, 61% at 10%/1,000, 25% at 15%/1,500 and 11% at 20%/2,000.
- Strength: thin as a single number. It's kept for the method note only; finding 2 says it without a threshold.

**5. Improvement was everywhere, but the volume came from a few places.**
- **Spread:**
  - Every one of the 18 named departments has a bigger share under 18 weeks than a year ago; 17 of 18 have fewer waits over a year.
  - 27 of 28 comparable areas have a bigger share, and 26 of 28 have fewer waits over a year.
  - 111 of the 129 large providers raised their share.
- **Concentration:** 14 trusts account for half the fall in over-18-week waits. The top 10 make up 42%. Manchester University (28,616), Norfolk and Norwich (15,655) and Barts Health (14,795) lead.
- **By department:** ear, nose and throat had the biggest fall in over-18-week waits (down 56,234; share up 50.2% → 56.8%), then heart (cardiology, down 34,569) and stomach and bowel (gastroenterology, down 27,517).
- **By area:** West and North London (down 42,514), Greater Manchester (down 36,325), and Cheshire and Merseyside (down 36,139).
- Strength: strong.
- Watch out: "everywhere better" is about the share. The volume is concentrated, and both are true at once.

**6. More people joined the list.**
- The numbers (like for like): 21,131,149 new waits in September 2025 to August 2026, against 20,411,513 a year earlier (up 3.5%). In the four months that feed the up-to-18-weeks band (May to August), they were up 3.6% (6,926,089 → 7,172,314). Completed waits were up 2.5%.
- What it means: a list with more recent joiners looks younger even if nothing else changes. A 3.6% rise in recent joiners alone would add roughly 160,000 waits under 18 weeks, about half the rise.
- Strength: medium. The "about half" is a rough scaling, not a model. e-RS bookings were flat, which doesn't fit neatly.

**7. Independent providers went the other way.**
- The numbers: providers without "NHS" in their name (317 of them) grew their lists from 413,258 to 455,914 (up 10%). Their waits over 18 weeks rose by 21,963, and their share up to 18 weeks fell from 77.8% to 75.0%.
- Strength: medium. The name test is crude; a proper split needs the ODS organisation type.
- Use: not this post. It's worth its own look.

**Long waits over a year:** 302,589 in April 2024; lowest at 92,607 in March 2026; 109,936 in August 2026, up 19% since March. The same months a year earlier rose 5% (180,243 → 188,702). This repeats the August carousel's finding; it's context, not the lead.

## What didn't make the cut

- "Six in ten of the fall was clean-ups": depends on the threshold (finding 4).
- The trust-level count of improvers and decliners across all 453 providers: dominated by tiny providers.
- A single "validation total": the data doesn't record removals.

## Questions for next time

- Did NHS England run or fund a list-checking push in early 2026? A published source would turn finding 3 from "consistent with" into a fact.
- Does September 2026 keep the March gains, or keep giving them back?
- Independent providers: split by ODS organisation type, and by department.
