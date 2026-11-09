# Findings: share of waits under 18 weeks by local NHS area, August 2026

Made with leo-analyst. Figures: `facts.json`, from `compute.py`. Words follow docs/VOICE.md.

## What we've got

- 36 local NHS areas (ICBs), by the patient's local commissioner, which stands in for where they live. They're counted on all rows of NHS England's RTT Full CSV extract for August 2026: 7,189,213 waits.
- 161,221 of those waits (2.2%) have no local area (mostly NHS England's specialised commissioning and patients from outside England), so they're in no area.
- **England, commissioner basis: 65.2%** (4,667,554 of 7,158,164), the same figure NHS England reports. A year ago it was 61.0%.
- `reconcile.py`: 2,864 checks, all exact, re-run today. `compute.py` recounts every area from the raw file and stops unless each matches the kitchen's `area_history.csv`. All 36 match.

## What's odd (and what we did about it)

- **Five areas are missing hospital figures** (NHS England's Missing data adjustments file; the rule is no data above 2% of an area's waits):

  | Area | Waits at hospitals with no figures | Which |
  |---|---|---|
  | Devon | 46.1% | University Hospitals Plymouth; Torbay and South Devon |
  | South Yorkshire | 42.0% | Sheffield Teaching Hospitals |
  | Northamptonshire | 40.9% | Northampton General |
  | Cornwall and the Isles of Scilly | 18.4% | University Hospitals Plymouth |
  | Derby and Derbyshire | 4.8% | Sheffield Teaching Hospitals |

  Excluded: they're grey on the map, labelled "no data", and listed at the foot of the ranking without a figure. **Cornwall would be top at 73.4%, but almost a fifth of its waits are missing**, so it can't be called best.
- Nottingham and Nottinghamshire (1.5%, Sheffield) and Lincolnshire (0.6%) are under the 2% line, so they're shaded as normal.
- **A year ago isn't comparable for three areas.** Thames Valley, Surrey and Sussex, and Hampshire and Isle of Wight took in parts of the former Frimley area in April 2026. Their August 2025 figures miss those patients, so they're left out of any year-ago comparison (same rule as the August carousel).

## Findings, ranked

**North East and North Cumbria is closest to the 92% target at 72%; Essex is furthest at 56%.**
- The numbers: 71.74% and 55.85% of waits under 18 weeks, August 2026. England 65.2%.
- Closest three: North East and North Cumbria 71.7%, Bristol, North Somerset and South Gloucestershire 71.2%, West Yorkshire 70.5%.
- Furthest three: Essex 55.9%, Humber and North Yorkshire 60.5%, Leicester, Leicestershire and Rutland 61.1%.
- The picture: map (slide 1) and the ranked list (slide 2).
- Strength: strong. The gap is 16 points, the same measure in the same month.
- Watch out: **third place is close.** West Yorkshire 70.49% and Gloucestershire 70.26% both round to 70%. The map labels West Yorkshire as third, and the ranked list will show both at 70%.

**27 of the 28 areas we can compare are closer to the target than a year ago. Humber and North Yorkshire is the one that isn't.**
- The numbers: Humber and North Yorkshire 60.6% → 60.5%. The biggest rises are Shropshire, Telford and Wrekin (59.2% → 69.4%), Birmingham and Solihull (58.5% → 67.3%) and Norfolk and Suffolk (56.6% → 64.3%).
- Strength: medium. It's one month against the same month last year, a snapshot rather than a trend.
- Use: caption only, if Paul wants it (the draft has no place for it).

**Essex and Leicester, Leicestershire and Rutland were also the furthest away a year ago (54% each), and both are closer now.**
- Strength: thin. It's interesting, but it's a third comparison. Left out.

## What didn't make the cut

- Ranking by change: it rewards areas that started furthest back, which is misleading (lesson from the first carousel).
- Cornwall as "best": too much data missing.

## Questions for next time

- Is Humber and North Yorkshire flat because of one department or across the board? `by_treatment` could answer it.
