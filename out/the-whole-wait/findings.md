# Findings: the whole wait, from GP to treatment, by where you live

Made with leo-analyst, 5 November 2026. Figures are in `facts.json` (1,258 rows, each with area codes, month, measure code and source file), from `compute.py` and `analyse.py`. Method and every mapping are in `method.md`. No post, chart or article yet.

**On every journey figure:** *Illustrative: if you waited the typical time at every stage. Not any patient's actual wait.*

## What we've got

**Four stages**, for the 36 local NHS areas where patients live:

| Stage | What it measures | Month |
|---|---|---|
| 1 GP | Appointments with a GP: time from booking to appointment | August 2026 |
| 2 Referral | Slot issues when booking a first hospital appointment, per 100 bookings | September 2026 |
| 3 Hospital | Still waiting, and treated, all departments | August 2026 |
| 4 Tests | DM01, where the patient lives | August 2026 |

The year-earlier months are August 2025, and September 2025 for the referral stage.

**The journey total** = GP typical + typical total wait of people treated, in weeks. The queue view swaps in the typical wait of people still waiting.

**Coverage:**
- The total ranks **31 of 36 areas**.
- Five have no hospital figure, because hospitals that sent no figures hold more than 2% of their waits:
  - Devon: 46%
  - South Yorkshire: 42%
  - Northamptonshire: 41%
  - Cornwall and the Isles of Scilly: 18%
  - Derby and Derbyshire: 4.8%
- GP covers all 36 areas, tests 36, referral 33.

**Checks:**
- `reconcile.py` passed today: 2,864 checks, all exact. DM01 is in the gate with the `xlrd` step.
- Every England figure here matches NHS England's own to the unit or to two decimals: still waiting 7,158,164 and 12.21 weeks; treated with an operation 12.97 weeks; in clinic 8.79; tests 1,827,219; GP appointments 28,848,524 (12,827,134 with a GP); slot issues 366,174 against 1,000,214 bookings.
- Two area figures were recounted by hand from the raw files, and both match:
  - Coventry and Warwickshire: 65.97% of GP appointments on the same day as booking.
  - Leicester, Leicestershire and Rutland: 26,056 treated, typical 12.93 weeks.

## What's odd (and what we did about it)

- **Four hospitals sent no waiting-list figures in August 2026 (Sheffield, Plymouth, Torbay, Northampton).**
  - Five areas are excluded from the hospital stage and the total, shown as "no data" with the reason.
  - They are not excluded from GP or tests: all four trusts sent DM01, and no DM01 provider dropped out.
- **Slot issues per 100 bookings: kept, marked thin.** The rate mostly reflects how each hospital set up the booking system, not how hard it is to get a slot.
  - University Hospitals Birmingham logged 12,079 slot issues against 457 direct bookings. That puts Birmingham and Solihull at 949 per 100, on just 1,228 shared bookings.
  - **England's 36.6 per 100 is not the yardstick for areas.** Area rates are built only from providers with an RTT split and direct bookings, and those run at 42.0 per 100. The rest, 23% of bookings, run much lower. Compared with 42.0, 13 of 33 areas are higher (21 were above 36.6). Any area-against-England line uses 42.0 and says why, or isn't made.
  - Providers with slot issues but no direct bookings are now left out of both the top and bottom of each area's rate (fix from the review). This moved South Yorkshire from 49.5 to 39.6 and Shropshire, Telford and Wrekin from 8.5 to 6.9; the rank correlation with the earlier figures is 0.998.
  - Sheffield (RHQ) sent no RTT figures, so its split comes from June 2025, 15 months old. That affects South Yorkshire's and Derbyshire's referral figures.
  - Devon's and Cornwall's main hospitals record no direct bookings at all, so they have no rate.
  - Frimley Health isn't in the report, so Thames Valley has no rate.
  - Slot issues per 100 people referred ranks areas differently (r = 0.80). It puts Leicester, Leicestershire and Rutland, 23rd of 33 on the per-booking rate (57 per 100), second-best (4.2 per 100 referred).
  - It sits beside the total, as the brief says, but shouldn't carry a headline.
- **Tests: put by where the patient lives, not by provider mix.** DM01's full extract has the patient's commissioner on every row, like RTT. The provider-mix mapping the brief asked for was built as well. It agrees closely (r = 0.95, n = 36) and is kept as a check.
- **Lincolnshire's tests (53% waiting over 6 weeks, double England): story.** It's real and steady: United Lincolnshire's share rose month by month, from 29% in August 2025 to 57.5% in August 2026.
- **Leicester, Leicestershire and Rutland, slowest on the total: story, with the same caveat as the postcode lottery.**
  - The typical treated wait rose from 11.3 to 12.9 weeks in a year, while its queue fell from 16.5 to 13.6 weeks.
  - Its share under 18 weeks went from 54.0% to 61.1%.
  - That looks like an area working through its longest waiters. That pushes up the wait of the people it treats.
- **The "typical GP appointment" barely moves.** In 34 of 36 areas more than half of GP appointments are on the day they're booked. So the GP rung reads "same day" almost everywhere, and the area differences live in the shares.

## The answer to the brief's question: one bottleneck, or the whole pipe?

**Mostly one long stage, and the slow stage is in a different place in different areas. It isn't the whole pipe.**

- **In time, the hospital wait is the journey.**
  - England's illustrative total is 9.7 weeks. The GP part is 0.13 of a week, under 1 day.
  - Nowhere is the GP part more than 2.4% of the total.
  - Tests happen inside the hospital wait, so they aren't added.
  - **So the journey total ranks the 31 areas exactly as the hospital treated wait does.** The GP part adds 0.11 to 0.20 weeks; the hospital part ranges from 7.1 to 12.9. The total is a way of telling the story, not a separate ranking. Words and charts must not present it as one.
- **Across areas, the stages barely move together.** Spearman correlations between the four stage measures, across areas:

  | Pair | r | n | p |
  |---|---|---|---|
  | GP and referral | −0.33 | 33 | 0.06 |
  | Referral and tests | 0.32 | 33 | 0.07 |
  | Hospital and tests | 0.21 | 31 | 0.27 |
  | Referral and hospital | 0.18 | 30 | 0.34 |
  | GP and hospital | −0.17 | 31 | 0.36 |
  | GP and tests | −0.17 | 36 | 0.32 |

  None is strong, and none of the six is under p = 0.05. We tested 21 pairs in all (the six above plus alternative measures), so one or two small p-values would turn up by chance. The one link worth naming is tests and the hospital queue: areas where more people wait 6+ weeks for a test have longer typical waits on the list (r = 0.45, n = 31, p = 0.01) and fewer under 18 weeks (r = −0.43). That fits tests sitting inside the hospital wait. It's correlation, not cause.
- **Being slow at one stage doesn't predict being slow at the next.** Of the 30 areas with all four stages:

  | Stages in the slowest third | Areas observed | If stages were unrelated |
  |---|---|---|
  | None | 4 | 6.8 |
  | 1 | 18 | 12.3 |
  | 2 | 5 | 8.2 |
  | 3 | 3 | 2.4 |
  | 4 | 0 | 0.3 |

  The "unrelated" column uses each stage's actual share of these 30 areas in its slowest third (0.27, 0.33, 0.37 and 0.27), not a flat third.

  - No area is in the slowest third on all four. Derby and Derbyshire is slowest third on all three of the stages it has.
  - The three on three stages: Lincolnshire and Essex (referral, hospital, tests) and Leicester, Leicestershire and Rutland (GP, referral, hospital).
  - Slowness is, if anything, more scattered than chance.

## Findings, ranked

**1. GP to treatment, typical time at every stage: about 7 weeks in West Yorkshire and the North East, 13 in Leicestershire.**
- **The numbers (illustrative total, August 2026):**
  - West Yorkshire 7.2 weeks; North East and North Cumbria 7.2 weeks (0.002 apart, so joint fastest).
  - Leicester, Leicestershire and Rutland 13.1 weeks.
  - England 9.7 weeks.
  - The gap is 5.8 weeks, about 1⅓ months. Nearly twice as long.
- **Fastest five:**

  | Area | Weeks | GP same day | Slot issues per 100 | Treated | Tests 6+ weeks |
  |---|---|---|---|---|---|
  | North East and North Cumbria | 7.2 | 56% | 24 | 7.1 | 17% |
  | West Yorkshire | 7.2 | 60% | 38 | 7.1 | 12% |
  | Hampshire and Isle of Wight | 7.8 | 56% | 22 | 7.7 | 30% |
  | Bristol, North Somerset and South Gloucestershire | 8.5 | 49% | 39 | 8.3 | 9% |
  | Dorset | 8.5 | 47% | 33 | 8.3 | 18% |

- **Slowest five:**

  | Area | Weeks | GP same day | Slot issues per 100 | Treated | Tests 6+ weeks |
  |---|---|---|---|---|---|
  | Leicester, Leicestershire and Rutland | 13.1 | 53% | 57 | 12.9 | 17% |
  | Norfolk and Suffolk | 12.8 | 54% | 52 | 12.7 | 30% |
  | Shropshire, Telford and Wrekin | 12.3 | 59% | 7 | 12.2 | 25% |
  | Essex | 12.2 | 58% | 97 | 12.1 | 32% |
  | Nottingham and Nottinghamshire | 12.0 | 57% | 39 | 11.9 | 32% |

  The order of both tables is the order of the hospital treated wait (see above).

- **The queue view changes the order a lot.** The two totals rank areas with r = 0.42 (n = 31).
  - Fastest on the queue view: West Yorkshire 10.6, Bristol 10.7, North East 10.8.
  - Slowest on the queue view: Essex 15.4, Humber and North Yorkshire 13.8, Leicester, Leicestershire and Rutland 13.8.
  - **Places that hold on both views:**
    - Fast on both: West Yorkshire (1st and 1st), North East and North Cumbria (1st and 3rd), Bristol (4th and 2nd).
    - Slow on both: Leicester, Leicestershire and Rutland (31st and 29th), Essex (28th and 31st).
  - Places that swap: Shropshire, Telford and Wrekin (29th and 11th), Hampshire and Isle of Wight (3rd and 21st), Humber and North Yorkshire (8th and 30th).
- **The picture:** two ladders (West Yorkshire and Leicester, Leicestershire and Rutland, with England between).
- **Strength:** strong for "West Yorkshire fastest", because it holds on both views. Medium for "Leicester, Leicestershire and Rutland slowest", given the caveat below.
- **Watch out:**
  - Illustrative label every time.
  - Leicester, Leicestershire and Rutland's treated wait is up partly because it's clearing long waiters. On the queue view Essex is slowest. Paul to pick, or lead with "fast on both, slow on both".
  - Different people at each stage. Different months by source.

**2. The queue got shorter, but people treated waited longer.**
- **England, August 2025 against August 2026:**
  - Typical wait of people still waiting: 13.5 down to 12.2 weeks.
  - Share under 18 weeks: 61.0% up to 65.2%.
  - Typical total wait of people treated with an operation or procedure: 10.9 up to 13.0 weeks.
  - People treated in clinic: 8.2 up to 8.8 weeks.
- **So the illustrative journey went up** (8.9 to 9.7 weeks) while the queue view went down (13.6 to 12.3). By area, the total rose in 25 of 28 areas and the queue view fell in 27 of 28.
- **Not seasonal.** The August typical wait for an operation was 11.2 (2023), 11.7 (2024), 10.9 (2025) and 13.0 (2026). It has been 13 or more in 7 of the 8 months since January 2026 (peak 14.7 in March). From January 2023 to December 2025 it was between 10.6 and 13.0 every month.
- **The picture:** before and after, two bars each for the queue and for people treated.
- **Strength:** strong.
- **Watch out:**
  - The likely reason is hospitals treating more of their longest waiters, which lifts the wait of those treated. That's interpretation, not something the data proves.
  - The queue is a snapshot of different people from the treated.

**3. Lincolnshire: more than half of people waiting for a test have waited over 6 weeks. Next door in Leicestershire it's 1 in 6.**
- **The numbers (DM01, all tests, August 2026, where patients live):**
  - Lincolnshire 53.2% (31.9% a year earlier).
  - Leicester, Leicestershire and Rutland 16.6%.
  - England 24.7%. The standard is under 1%.
  - Lincolnshire is the worst in England by 13 points; Northamptonshire is next at 40.0%.
- **At the hospital, United Lincolnshire:**
  - The share over 6 weeks rose from 29% to 57.5%.
  - By test: ultrasound 61% (17,153 waiting), heart scans (echocardiography) 73%, hearing tests 83%, MRI 50%. CT is 0.7%.
- **The picture:** two bars (Lincolnshire and Leicestershire), or a map with Lincolnshire the darkest.
- **Strength:** strong.
- **Watch out:**
  - A snapshot of people still waiting, not how long tests took.
  - Test mix differs by area.
  - Name the place and the system, not the staff.

**4. Being slow at one stage doesn't make an area slow at the next.**
- **The numbers:** as in the answer above. Of 30 areas, none is slow at everything, and the stages barely move together.
- **Bristol, North Somerset and South Gloucestershire:**
  - The fastest tests in England: 8.7% over 6 weeks.
  - Fourth-fastest journey.
  - But one of the two areas where fewer than half of GP appointments are same day: 48.6%, 35th of 36.
- **Birmingham and Solihull:**
  - Second-best GP access: 63% same day, 86% within a week.
  - Sixth-fastest hospital stage: 8.5 weeks.
  - But 34th for tests: 38% over 6 weeks.
- **The picture:** the four small maps; the dark patches move.
- **Strength:** strong on the pattern. Medium on any single area.
- **Watch out:** the GP differences are small in human terms (49% against 57% same day). Bristol's "slow GP" is a slow rung only by rank.

**5. Next door, a 4-week difference. Leicestershire 13.1 weeks; Staffordshire and Stoke-on-Trent 8.9.**
- **The numbers (illustrative total, neighbours):**
  - Leicester, Leicestershire and Rutland 13.1 against Staffordshire and Stoke-on-Trent 8.9 (4.1 weeks).
  - Leicester, Leicestershire and Rutland 13.1 against Central East 9.4 (3.7). Rutland meets Peterborough.
  - Lancashire and South Cumbria 10.6 against North East and North Cumbria 7.2 (3.4), and against West Yorkshire 7.2 (3.4).
  - Shropshire, Telford and Wrekin 12.3 against Staffordshire 8.9 (3.4).
- **On the queue view:** Essex 15.4 against North East London 11.6 (3.9 weeks).
- **By stage:**
  - GP within a week: Coventry and Warwickshire 87% against Gloucestershire 69%.
  - Tests over 6 weeks: Lincolnshire 53% against Leicestershire 17%.
- **The picture:** the map, with one pair called out.
- **Strength:** medium. The Leicestershire–Staffordshire border is short, and the Leicester caveat applies.
- **Watch out:**
  - "Neighbours" means areas that share a border on the ONS map: 83 pairs.
  - The postcode lottery's rule (two exact shared points) gave 82. It missed Central East and Leicester, Leicestershire and Rutland, whose short real border the generalised map reduces to one near-touch (19 m). The rule here is any boundary point within 100 m, which adds only that pair.
  - The postcode lottery's neighbour findings should be rechecked with this pair added.

**6. A GP appointment is the shortest part of the wait. Same day for more than half, in nearly every area.**
- **The numbers (appointments with a GP, England, August 2026):**
  - 57.1% the same day as booking, 79.1% within a week, 11.5% more than two weeks later.
  - A year earlier: 57.0%, 78.6% and 11.8%.
- **Across all practice staff:** 45.1% same day, 18.3% more than two weeks.
- **By area:**
  - Fastest: Coventry and Warwickshire, 66% same day and 87% within a week.
  - Slowest: Dorset, 47% same day and 22% more than two weeks; and Gloucestershire, 69% within a week and 22% more than two weeks.
- **The picture:** the bottom rung of the ladder; the GP small map.
- **Strength:** medium.
- **Watch out:**
  - It's measured from booking, not from first trying to get through. Phone queues and "call back tomorrow" aren't in it.
  - Pre-booked reviews and jabs count, so an area that books ahead looks slower.
  - It's the practice's area, not the patient's.

## Trend: the areas that changed most (illustrative total, August 2025 to August 2026, 28 areas)

- **Rose most:**
  - Nottingham and Nottinghamshire 8.5 to 12.0 weeks.
  - Gloucestershire 7.4 to 10.1.
  - Essex 9.5 to 12.2.
- **Fell most:**
  - Shropshire, Telford and Wrekin 15.9 to 12.3. It was the slowest area a year ago. Its queue view also fell, from 14.6 to 12.0, and its share under 18 weeks rose from 59% to 69%.
- **Tests got worse most:** Lincolnshire 32% to 53% and Kent and Medway 18% to 32%.
- **Tests got better most:** South East London 33% to 24%.
- **GP:** flat in England. No area moved more than 6 points on same day (Bristol, 54% to 49%).

## Leo's pass: things the brief didn't ask

- **The GP is a rounding error in the total.** That's the honest answer to "is the GP the bottleneck?". In weeks it isn't, anywhere. What the data can't see (getting through on the phone) may be the real GP wait.
- **The one link between stages is tests and the hospital queue.** It's worth a line in the "how we did it" section, and maybe a future piece.
- **Coventry and Warwickshire has the quickest GP access in England and the third-best tests (13% over 6 weeks), but is 26th of 31 on the journey.** Its typical treated wait is 11.8 weeks.
- **Slot issues are a booking-system story,** not a capacity story, at least at area level. Birmingham and Solihull has 949 per 100 and the sixth-fastest hospital wait. Worth a separate, careful piece with the hospitals named only as systems.
- **Areas with quicker GP appointments may have more slot issues** (r = −0.33, n = 33, p = 0.06; r = −0.42 on the share of GP appointments over 14 days). Probably partly regional: Birmingham and Solihull, the Black Country, Coventry and Warwickshire, and Staffordshire are all in the top eight for same-day GP appointments and the bottom ten for slot issues. It's thin, so not for publication.

## What didn't make the cut

- **A single "slowest area" headline on the slot-issue rate:** the rate is a booking-setup artefact, not fair between areas.
- **GP "typical days" as a number (0.8 to 1.4 days):** it needs homework. Use "same day for more than half" and the shares instead.
- **Tests added into the total:** they'd be double-counted, because they sit inside the hospital wait.
- **Ranking the five areas with missing hospitals on the total:** they're shown as "no data", not estimated.
- **Admitted-only or clinic-only totals as the headline:** both are in `areas.csv`. The pooled treated figure tracks clinic closely (r = 0.93) but operations less closely (r = 0.65).
- **"The queue view is the real wait":** it's a snapshot of people part-way through, not a journey time.

## Questions for next time

- **September 2026 RTT and DM01 land on 12 November.** Rerun before publishing, so the months line up with e-RS (September).
- **Getting through to the GP:** the GP Patient Survey covers it, but its licence is still unconfirmed (OUTSTANDING-ACTIONS 3.1).
- **Slot issues by referring area:** e-RS open data by referring area stopped in September 2025. If it restarts, the mapping goes.
- **Do tests and the hospital queue move together over time within an area, not just across areas?**

## Decisions for Paul

1. **Headline total: DECIDED by Paul, 5 November 2026.** Use the treated view, and only call a place "fastest" or "slowest" where the treated and queue views agree.
   - Fastest: West Yorkshire, 7.2 weeks (1st on both views).
   - Slowest: Leicester, Leicestershire and Rutland, 13.1 weeks (31st treated, 29th queue).
   - North East and North Cumbria (1st and 3rd) can be "joint fastest" on the treated view only.
   - Essex (28th and 31st) is "slow on both", not "slowest".
   - The Leicester caveat (clearing long waiters) travels with it.
2. **GP stage: appointments with a GP (used here) or every appointment (the kitchen's default)?** They rank areas with r = 0.76.
3. **Referral stage: per 100 bookings (the brief, NHS England's own rate) or per 100 people referred?** Either way it's marked thin.
4. **The surprise area for visual 4:** Bristol (slow GP rung, fastest tests), Birmingham and Solihull (fast GP and hospital, slow tests) or Lincolnshire (slowest tests).
5. **Rerun on September 2026 data after 12 November, or publish on August?**
