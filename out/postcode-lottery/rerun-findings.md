# Findings: postcode lottery area rerun, August 2026

Rerun 31 October 2026. Measured by where patients live, with the same exclusions as the method doc. Code: `compute.py`, `analyse.py`, `rerun.py`; output `facts.json`, `rerun.json`. Drafts only: nothing here is publication-ready.

## Step 1 checks

- **`kitchen/reconcile.py`:** 2,864 checks, 2,864 exact, 0 failed. For RTT, August 2026: all rows 7,189,213 against NHS England's 7,158,164. The +31,049 gap is the patients not commissioned in England (NONC, mostly Welsh-border patients), fully explained. The residual is 0.
- **England gynaecology, August 2026 (commissioner basis):** 585,378 waits. 59.6% of them under 18 weeks (348,917). 2.2% over 52 weeks (12,849). This matches the expected ~585,000 and ~60%. It was recounted from the raw file with the csv module, and it agrees with the area table (586,582 including NONC, minus 1,204 NONC).
- **The rerun reproduces the 28 October figures exactly.** The one difference is in tied neighbouring pairs: on plastic surgery, Thames Valley and Central East both sit at 8 weeks next to West and North London. That doesn't change anything we've said.

## What we've got

- 36 areas and 15 rankable departments, on three measures:
  - (a) share of waits under 18 weeks, August 2026 against August 2025
  - (b) typical wait for people treated with an operation or procedure, June to August 2026
  - (c) share of waits over a year, August 2026
- Persistence is measured every month from September 2024 to August 2026.

## What's odd (and what we did about it)

- **Story: at both ends of the gynaecology gap, very few people are being treated.** Birmingham and Solihull (best, 8 weeks) and Leicestershire (worst, 42 weeks) have the lowest operation rates in England for gynaecology:
  - Birmingham and Solihull: 3.2 treated per 100 waits over the three months
  - Leicestershire: 3.6
  - England's middle area: 8.6

  When so few are treated, the typical treated wait mostly shows *who was picked*, not how the list is doing. Birmingham's list shows this: only 52.4% of its gynaecology waits are under 18 weeks, 29th of 31 areas.
- **Story: Leicestershire mouth and jaw has the same pattern.** It treats 4.9 per 100 waits, the lowest of any area (England's middle area: 12.6). And 60% of the people it treated had waited over a year (51% a year earlier). That strengthens the caveat we already carry.
- **Excluded: the reporting tally of dropped rows.** `analyse.py` double-counts its dropped-rows tally for (a) in August 2026, because the persistence loop counts August again. The measures themselves are unaffected. It's a print-out bug, to fix later.

## Findings, ranked

**1. In Essex, 1 in 10 people waiting for mouth and jaw surgery have waited over a year. In Bristol, almost nobody has.**
- The numbers, August 2026:
  - Essex: 1,069 of 10,146 waits (10.5%)
  - Bristol, North Somerset and South Gloucestershire: 2 of 5,581
  - West Yorkshire: 30 of 9,804 (0.3%)
  - Next door to Essex, North East London: 97 of 9,157 (1.1%)
- Essex holds 14% of England's year-long mouth and jaw waits (1,069 of 7,535). It was 11.2% a year ago, so this isn't a blip. Mouth and jaw is the only department in the top two on all three measures (ranks 2, 1 and 2), and it has been in the top five on (b) and (c) every month for two years.
- The picture: 100 people, Essex against Bristol. Or two bars with the neighbour, North East London.
- Strength: **strong.** These are waits on the list, so they don't depend on the operation rate, and they need no Leicestershire footnote.
- Watch out: Bristol's 2 is real, but it fell from 112 a year ago, so "almost nobody" is new. Say "now".

**2. The biggest mouth and jaw gap still holds: 11 weeks in West Yorkshire, 57 in Leicestershire.**
- The numbers: unchanged. Gap 46 weeks; never under 37 weeks in 24 months.
- Strength: **strong, with a footnote that has got heavier.** Leicestershire treats the fewest people per waiting list in England, and 6 in 10 of those it treats have waited over a year. The 57 shows who it's treating, more than how fast it is. Without Leicestershire, the gap is 11 against 42.
- Watch out: this is the locked carousel. It's still accurate, but finding 1 says the same thing with no footnote.

**3. Essex is in the worst three for 9 of the 15 departments, on both waits under 18 weeks and year-long waits.**
- The numbers, with each of the three measures giving every department a worst three:

  | Area | Times in the worst three | Out of |
  |---|---|---|
  | Essex | 19 | 43 |
  | Coventry and Warwickshire | 10 | 43 |
  | Leicestershire | 10 | 43 |
  | Humber and North Yorkshire | 10 | 43 |

  At the other end, Bristol, North Somerset and South Gloucestershire and Birmingham and Solihull are in the best three 15 times each.
- The picture: a ladder of areas by how often they're in the worst three.
- Strength: **medium to strong.** It's consistent, but "worst three across departments" takes a sentence to explain.
- Watch out: don't let it read as blame. It's the system in an area, not a hospital. And it may be one trust (Mid and South Essex) behind much of it.

**4. Most postcode gaps have narrowed in a year.**
- The numbers: on waits under 18 weeks, the gap between best and worst area narrowed in 8 of 15 departments, held in 2 and widened in 5. Some of the narrowing:
  - Ear, nose and throat: 37.5 → 25.8 points
  - Stomach and bowel: 41.1 → 28.3
  - General surgery: 31.2 → 20.0
  - Mouth and jaw: 42.4 → 34.8
- The picture: before and after bars.
- Strength: **medium.** It's good news, which nobody else reports. Caveat: the three Frimley areas are left out in 2025 and included in 2026. More areas in 2026 would tend to widen gaps, so the narrowing is, if anything, understated.

**5. Joints and muscles (rheumatology) has the biggest gap on waits under 18 weeks, and it's getting worse in Kent.**
- The numbers:
  - Coventry and Warwickshire: 95.7% (1,338 waits)
  - Kent and Medway: 42.6% (6,737 waits)
  - Its neighbour pair, Coventry against Leicestershire: 95.7% and 53.8%
  - Kent's year-long waits went from 92 to 387 (1.3% → 5.7%)
- It has been in the top five every month for 24 months.
- Strength: **medium.** Coventry's list is small-ish, and rheumatology is mostly clinic work, so there's no measure (b).

**6. Plastic surgery is the new gap on year-long waits.**
- The numbers:
  - Humber and North Yorkshire: 12.2%
  - Black Country: 0.3%
  - It was in the top five for 6 of the first 12 months, and all of the last 12.
- Strength: **medium.** It fits a Thursday "zoom in" better than Tuesday.

### Gynaecology, specifically

- **Birmingham and Solihull ~8 against Leicestershire ~42 on (b)?** Yes: 8 and 42 weeks, a gap of 34. That's second of 13 departments, and it has held (in the top five 23 of 24 months). But it's misleading: these are the two areas treating the fewest people per waiting list (519 and 383 treated in three months). Birmingham's list is third-worst on (a).
- **Rank on (a):** 14th of 15. Gynaecology is among the *most even* departments: West and North London 69.8% against Lincolnshire 51.7%.
- **Rank on (c):** 7th of 15. Nottingham and Nottinghamshire 5.9% against Gloucestershire 0.1%.
- **Is Leicestershire clearing its longest gynaecology waits? No.**
  - It's *treating* more of them: a third of people treated had waited over a year (33%, up from 16%).
  - But the number still waiting over a year hasn't fallen: 185 → 190.
  - Its share under 18 weeks rose from 49.5% to 59.1%, while the list grew 24% (8,592 → 10,681). Much of that rise is new referrals joining the list.
  - Its typical treated wait went from 17 weeks (September 2024) to 49 (May 2026), then to 42.
- **What this means for Friday:** gynaecology isn't a postcode story. It's an England story: 585,378 waits, 4 in 10 over 18 weeks, and similar in most places. That suits Macarena's piece better than an area comparison would.

## Should mouth and jaw still lead on Thursday?

**Yes, mouth and jaw should lead. But the stronger version is finding 1 (Essex year-long waits), not finding 2 (Leicestershire 57 weeks).**

- It says the same thing with a human unit ("1 in 10 against almost nobody"), a neighbour, and no footnote.
- It doesn't depend on how many people an area treats.
- The cost: slides 1 and 3 of the locked carousel would need redrawing.

**Gynaecology shouldn't be second.** Its area gap is real on one measure but contradicted on another. A better second is the good news (finding 4, gaps narrowing) or Essex as a repeat (finding 3). Then hand gynaecology to Macarena on Friday as the national story.

## What didn't make the cut

- **Gynaecology Birmingham against Leicestershire as a headline:** contradicted by the waiting-list measure.
- **Brain and spine surgery:** only 10 areas to rank, and its gap on (c) is fading.
- **Provider-level gaps** (e.g. 7 against 72 weeks): they name hospitals, and they mix in small independent providers.
- **Heart and lung surgery, general medicine, care of older people:** too few areas pass the small-number and missing-data rules.

## Questions for next time

- **Why so few are treated in Leicestershire and Birmingham:** it could be lack of theatre time, work recorded under another department, or work moved to outpatient procedures. The RTT files can't say. Theatre or activity data (HES) would.
- **Is Essex one trust or the whole area?** Split Essex's commissioner rows by provider.
- **Bristol's year-long mouth and jaw waits fell from 112 to 2:** is that a validation sweep or real treatment? Check the clock-stop counts month by month.
