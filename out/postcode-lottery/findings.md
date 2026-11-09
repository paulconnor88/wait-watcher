# Findings: the postcode lottery by hospital department, August 2026

Made with leo-analyst. Figures: `facts.json` (`compute.py`, `analyse.py`); method and sources: `method.md`. No post or article yet.

## What we've got

- The 36 local NHS areas (where patients live: the local commissioner mapped to today's area, NONC left out) × 18 named hospital departments. The NHS's five "other" groups are left out because they mix many treatments.
- Three measures:
  - **a)** the share of waits under 18 weeks, August 2026 and August 2025;
  - **b)** the typical total wait for people treated with an operation or procedure (the middle wait of completed admitted pathways, June to August 2026 combined);
  - **c)** the share of waits over 52 weeks, August 2026.
- **Checks:**
  - `reconcile.py` passed today: 2,864 checks, all exact.
  - The 36 areas plus the 161,221 waits with no area add up to the file's 7,189,213. Departments add up to their area totals.
  - The commissioner basis (7,158,164) is the file total minus NONC, 31,049.
  - Our recount of every area × department in August 2026 matches the kitchen's `area_history.csv` (827 of 827).
  - Two figures were recounted by hand straight from the raw files and match: Essex mouth and jaw (10,146 waits, 39.9% under 18 weeks) and West Yorkshire mouth and jaw (2,242 treated, typical wait 11 weeks).

## What's odd (and what we did about it)

- **Small numbers: excluded.** In August 2026, 270 area × department pairs had fewer than 1,000 waits. For the treated measure, 406 had fewer than 150 people treated in June to August.
- **Missing hospitals: excluded, per department.** Hospitals that sent no figures can hold most of one department's waits in an area: 55% in one West Yorkshire department, 97% in Devon. 126 pairs are no data in August 2026, and 114 for the treated measure.
- **Frimley: excluded before April 2026.** The three areas that took it in (Thames Valley, Surrey and Sussex, Hampshire and Isle of Wight) are left out of every month before then, so the 24-month series compare the same places.
- **Leicester mouth and jaw: story, with a caveat.** It's the single longest typical wait for people treated (57 weeks); the next worst areas are on 42. Its share under 18 weeks also rose from 28.9% to 45.3% in a year. That looks like an area treating its longest waiters, which pushes up the typical wait of the people it treats. It's real, but it's the worst point partly because it's improving.
- **Coventry and Warwickshire, joints and muscles: story, with a caveat.** 95.7% under 18 weeks, the best figure in any department. It was 83.8% a year ago, and the next best area is 90.3%.

## Findings, ranked

**1. Mouth and jaw has the biggest postcode lottery. A typical treated patient waited 11 weeks in West Yorkshire and 57 weeks in Leicester, Leicestershire and Rutland.**
- **The numbers:**
  - Typical total wait for people treated (oral surgery), June to August 2026: West Yorkshire 11 weeks (2,242 treated); Leicester, Leicestershire and Rutland 57 weeks (391 treated).
  - That's a gap of 46 weeks, about 10½ months. Without Leicester, it's 11 against 42 weeks (Kent and Medway, Essex, and Herefordshire and Worcestershire), about 7 months.
- **It's the most consistent lottery.** Mouth and jaw is first on the treated measure, second on the share under 18 weeks (Cornwall 74.7% against Essex 39.9%), and second on waits over a year (Bristol, North Somerset and South Gloucestershire 0.0% against Essex 10.5%).
- **It persists.** It's been in the top five departments by gap in all 24 months (the gap ranged from 37 to 57 weeks, median 43.5). It's not a blip.
- **It holds at hospital level.** Mouth and jaw has the biggest gap between providers too: 7 weeks at Frimley Health against 72 weeks at Mid and South Essex.
- The picture: departments ranked by gap (chart 1), a dot strip (chart 2), a map (chart 3).
- Strength: strong.
- **Watch out:**
  - Leicester's 57 is partly long-waiter clearing (see above); lead with the range "11 to 42 weeks, and 57 in one area", or explain it.
  - The typical wait is in weekly bands, so it's to the nearest week.
  - Oral surgery covers very different work, from wisdom teeth to cancer; case mix may differ between areas.

**2. Next door can be a different world. In North East London, 70% of mouth and jaw waits are under 18 weeks. Across the border in Essex, 40%.**
- The numbers: share under 18 weeks, oral surgery, August 2026: North East London 70.3%, Essex 39.9% (they share a border).
- On the treated measure, the starkest neighbours are Lincolnshire (14 weeks) and Leicester, Leicestershire and Rutland (57 weeks). That pair carries the Leicester caveat, so the Essex pair is the cleaner one.
- The picture: neighbours side by side (chart 4 uses the treated measure; one could use the Essex pair instead; Paul to choose).
- Strength: strong.
- **Watch out:** "neighbours" means areas that share a border, from the ONS boundaries (82 pairs).

**3. Essex is among the three furthest from the target in 9 of 15 departments.**
- The numbers: share under 18 weeks, August 2026. Essex is in the worst three of 9 departments, then Coventry and Warwickshire (5) and Humber and North Yorkshire (5). On waits over a year, Essex is again worst three in 9.
- **On the treated measure it's different places:** South East London (6), Norfolk and Suffolk (5), and Leicester, Leicestershire and Rutland (5).
- Best three most often: North East and North Cumbria (6 departments, share under 18 weeks) and Birmingham and Solihull (7, treated measure).
- Strength: strong.
- **Watch out:** Coventry and Warwickshire is in the best three of 4 departments and the worst three of 5. Places aren't simply good or bad.

**4. Joints and muscles has the biggest gap in the share under 18 weeks: 96% in Coventry and Warwickshire, 43% in Kent and Medway.**
- The numbers: rheumatology, August 2026: 95.7% against 42.6%, a gap of 53. The neighbours are Coventry and Warwickshire 95.7% against Leicester, Leicestershire and Rutland 53.8%.
- It's been in the top five all 24 months (gap 40 to 56). It widened from late 2025.
- At hospital level it's fourth, not first.
- Strength: medium. Coventry is an outlier: without it, Dorset 90.3% against Kent 42.6%.

## Ranked tables (gap between the best and worst area)

- **Typical wait for people treated (weeks):**

  | Department | Gap |
  |---|---|
  | Mouth and jaw | 46 (10.6 months) |
  | Gynaecology | 34 (7.8 months) |
  | Plastic surgery | 30 (6.9 months) |
  | General surgery | 28 (6.5 months) |
  | Ear, nose and throat | 28 (6.5 months) |
  | Urology | 20 |
  | Brain and spine surgery | 16 |
  | Bones and joints | 15 |
  | Stomach and bowel | 15 |
  | Heart | 14 |
  | Lungs | 13 |
  | Eyes | 10 |
  | Skin | 7 |

- **Share under 18 weeks (X in 100):** joints and muscles 53; mouth and jaw 35; lungs 32; plastic surgery 31; brain and nerves 31; bones and joints 30; heart 29; stomach and bowel 28; skin 28; ear, nose and throat 26; urology 24; eyes 24; general surgery 20; gynaecology 18; brain and spine surgery 15.
- **Waits over a year (X in 100):** plastic surgery 12; mouth and jaw 11; ear, nose and throat 9; bones and joints 9; skin 7; and the rest 6 or less.
- **Persistence (24 months, top five on each measure):**
  - Plastic surgery on the share under 18 weeks is the only **blip**: it was in the top five in just 5 of 24 months.
  - Every other top-five department was there in at least 13 of 24 months; most in 19 to 24.

## What didn't make the cut

- **Provider-level gaps as the headline.** At hospital level, the biggest gaps in the share under 18 weeks are driven by small independent providers near 100% (for example, a dermatology provider at 100%). That's a different story: case selection.
- **Departments with few comparable areas** (brain and spine surgery: 10 areas; lungs on the treated measure: 14): reported, not led on.
- **Ranking by change in the gap since a year ago:** the year-ago gaps are in `facts.json`; it's too much homework for one post.

## Questions for next time

- Leicester mouth and jaw: confirm the long-waiter clearing reading (the share of its treated patients who had waited over a year, month by month).
- Do the mouth-and-jaw gaps follow where the oral surgery is done (dental hospitals, max-fax units, independent providers)?
- Is the joints-and-muscles gap at Kent and Medway in one hospital or spread across the area?
