# Method: LinkedIn carousel, August 2026

Every figure comes from `out/linkedin-2026-08/compute.py`, run over NHS England's raw files. Its output is `facts.json`. Re-run it from the project folder with:

```
.venv/bin/python out/linkedin-2026-08/compute.py
```

The reconciliation gate (`kitchen/reconcile.py`) passed first: 2,739 checks, all exact, on 22 October 2026.

## Sources

**NHS England, Referral to Treatment (RTT) Waiting Times, Full CSV data files.** One per month, August 2025 to August 2026, published on the second Thursday about six weeks after each month ends.
- August 2026: https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2026/10/Full-CSV-data-file-Aug26-ZIP-3M-vjgRdG.zip (published 8 October 2026)
- August 2025: https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2026/02/Full-CSV-data-file-Aug25-ZIP-4M-revised-2.zip (revised file)
- March to July 2026: the matching Full CSV files listed in `data/raw/rtt/_sources.json`

**NHS England, RTT Overview Timeseries Including Estimates for Missing Trusts, August 2026.**
- https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2026/10/RTT-Overview-Timeseries-Including-Estimates-for-Missing-Trusts-Aug26-XLS-139K-vjgRdG.xlsx
- Used for two checks: the exact check of our England figures, and the robustness check below.

Licence: Open Government Licence v3.0 (`kitchen/registry.json`).

## Definitions (kitchen/DEFINITIONS.md)

- **People waiting.** RTT "incomplete pathways": people still waiting at the end of the month for consultant-led hospital treatment. These are counts of waits, not people; one person can be on more than one list.
- **Within 18 weeks.** Of everyone waiting at the end of the month, the share who have waited 18 weeks or less *so far*. It is not the share treated within 18 weeks. The NHS aim is 92 in 100. The interim aim was 65 in 100 by March 2026.
- **Over a year.** Waited more than 52 weeks so far.
- **England figures: commissioner basis.** Every row of the file except commissioner code NONC (patients at English hospitals not commissioned by an English ICB, mostly from Wales). This is NHS England's own "reported only" England figure.
- **Areas.** Today's 36 integrated care boards (ICBs), by where patients live (their local commissioner), not where the hospital is. Both years are put under today's ICBs using `data/processed/rtt/icb_mapping.json`, so merged ICBs compare like with like.
- **Treatment types.** NHS England's treatment functions, all rows, as for every department figure. The five "Other" groups mix unrelated specialties and aren't ranked.
  - Plain names: Respiratory = Lung conditions; Cardiology = Heart conditions; ENT = Ear, nose and throat; Neurology = Brain and nerves; Gastroenterology = Gut; Urology = Bladder, kidneys and prostate; Dermatology = Skin; Gynaecology = Women's health; Rheumatology = Joints and immune conditions; Oral surgery = Mouth and jaw; Neurosurgery = Brain and spine surgery; Ophthalmology = Eyes; Trauma and orthopaedics = Bones and joints; Elderly medicine = Care of older people; Cardiothoracic surgery = Heart and lung surgery.
- **Change.** "Up 10 in 100" means the share within 18 weeks rose by 10 percentage points. For example, Shropshire, Telford and Wrekin went from 59.2% to 69.4%.

## How each figure is made

1. **The year.** Weekly band counts are added up for England, Total treatment function, incomplete pathways, every row except commissioner code NONC, for August 2025 and August 2026.
2. **Recent months.** The same, for each month from March to August 2026.
3. **Areas.**
   - Rows (Total treatment function) are put under today's ICB by local commissioner code.
   - % within 18 weeks is compared between August 2025 and August 2026.
   - Areas are ranked after the "check before using" exclusions below.
4. **Treatment types.** England, all rows, each treatment function: % within 18 weeks, August 2025 against August 2026.

## Checks

**Exact match to NHS England.** For every month from August 2025 to August 2026 (13 months), our England figures equal NHS England's reported-only figures to the unit:
- people waiting
- number within 18 weeks
- number over 52 weeks

The script stops if any one differs. August 2026: 7,158,164 waiting, 4,667,554 within 18 weeks (65.2%), 109,936 over a year.

**Robustness: trusts that sent no data.** NHS England's reported figures leave out trusts that didn't submit. Three trusts submitted in August 2025 but not in August 2026:
- Torbay and South Devon (no data from April 2026)
- University Hospitals Plymouth (no data from July 2026)
- Northampton General (no data in August 2026)

So the August 2026 England figure is missing them, and each finding was checked on the headline series, which adds NHS England's estimates for missing trusts:

| Finding | Reported only (what we quote) | With estimates | Holds? |
|---|---|---|---|
| Over a year, Aug 2025 to Aug 2026 | 188,702 to 109,936 (42% fewer) | 190,499 to 113,339 (41% fewer) | Yes |
| Within 18 weeks, Aug 2025 to Aug 2026 | 61.0% to 65.2% | 61.0% to 65.2% | Yes |
| Over a year, March to August 2026 | 92,607 to 109,936, up every month | 94,404 to 113,339, up every month | Yes |
| Within 18 weeks, March to August 2026 | 65.3, 65.0, 65.6, 65.8, 65.3, 65.2 | 65.3, 65.0, 65.6, 65.8, 65.4, 65.2 | Yes |
| **People waiting, Aug 2025 to Aug 2026** | 7,312,356 to 7,158,164 (154,192 fewer) | 7,403,612 to 7,370,100 (33,512 fewer) | **No.** Most of the reported fall is the missing trusts. Don't say the list fell by about 150,000. |

**Treatment types, like for like.** The top 3 and bottom 3 are the same:
- on the commissioner basis (NONC left out)
- with the trusts missing from either August left out of both years

## Areas left out ("check before using")

| Area | Reason |
|---|---|
| Thames Valley | Took in former Frimley ICB patients in April 2026 (its list rose by 42,316 that month); they aren't in its August 2025 figure |
| Hampshire and Isle of Wight | The same (rose by 21,002) |
| Surrey and Sussex | The same (rose by 18,530) |
| Devon | No data from Torbay and South Devon (20% of its patients) or Plymouth (28%) in August 2026 |
| Cornwall and the Isles of Scilly | No data from Plymouth (5% of its patients) in August 2026 |

(`facts.json` gives each of these reasons as "in one of the two Augusts". All three trusts were missing in August 2026 only.)
| Northamptonshire | No data from Northampton General (47% of its patients) in August 2026 |

**Frimley ICB** was abolished at the end of March 2026. Its 75,579 patients in August 2025 can't be placed under today's ICBs, so the three ICBs that took them in are left out. The kitchen's own rule (more than 15 points' move in % within 18 weeks in a month) excluded no area. **North Bristol** stopped appearing in July 2026, but its patients carry on under the merged Bristol NHS Foundation Trust (code RA7), so Bristol's area figures are complete and it stays in.

30 areas are ranked.

## Results

**1. The year (England, commissioner basis)**

| | August 2025 | August 2026 | Change |
|---|---|---|---|
| People waiting | 7,312,356 | 7,158,164 | 154,192 fewer (see robustness: about 34,000 with estimates) |
| Within 18 weeks | 61.0% | 65.2% | up 4.2 points |
| **Over a year** | **188,702** | **109,936** | **78,766 fewer (42%)** |

Strongest for slide 1 is waits over a year. It's the biggest change, it's human-sized, and it holds on both bases.

**2. Recent months (England)**

| Month 2026 | Within 18 weeks | Over a year |
|---|---|---|
| March | 65.3% | 92,607 |
| April | 65.0% | 97,388 |
| May | 65.6% | 102,341 |
| June | 65.8% | 103,318 |
| July | 65.3% | 108,263 |
| August | 65.2% | 109,936 |

Slipping. The share within 18 weeks has stayed at about 65 in 100, and waits over a year have gone up every month since March.

**3. Areas, change in % within 18 weeks, August 2025 to August 2026**

| | Area | Aug 2025 | Aug 2026 | Change |
|---|---|---|---|---|
| Most improved | Shropshire, Telford and Wrekin | 59.2% | 69.4% | +10.2 |
| | Birmingham and Solihull | 58.5% | 67.3% | +8.8 |
| | Norfolk and Suffolk | 56.6% | 64.3% | +7.7 |
| Least improved | Nottingham and Nottinghamshire | 62.7% | 64.0% | +1.3 |
| | Staffordshire and Stoke-on-Trent | 63.2% | 63.6% | +0.4 |
| | Humber and North Yorkshire | 60.6% | 60.5% | −0.1 |

**4. Treatment types (England), change in % within 18 weeks, August 2025 to August 2026**

| | Treatment | Aug 2025 | Aug 2026 | Change |
|---|---|---|---|---|
| Most improved | Lung conditions | 65.6% | 74.1% | +8.4 |
| | Heart conditions | 61.1% | 67.9% | +6.8 |
| | Ear, nose and throat | 50.2% | 56.8% | +6.6 |
| Least improved | General surgery | 61.1% | 63.2% | +2.1 |
| | Plastic surgery | 57.9% | 59.4% | +1.5 |
| | Care of older people | 83.6% | 84.3% | +0.8 |

Every one of the 18 ranked treatment types improved. Care of older people improved least, but it was already the highest, at 84 in 100.

## Independent review

A separate reviewer, with no shared context, rebuilt the figures from the raw files with its own code (`review/recompute.py`). Everything matched to the unit, or to 0.01 points. Its challenges, and what we did:

1. **Most of the year's rise came in one month.**
   - From February to March 2026, England went from 62.5% to 65.3% within 18 weeks. That's 2.75 of the year's 4.2 points.
   - Waits over a year fell from 120,871 to 92,607 in the same month.
   - March 2026 was the deadline for the 65% interim aim. NHS England's own count of "unreported completed pathways and removals" was 345,955 that month, against 256,175 in February. That count was as high in July 2025 (356,221), so it doesn't prove anything.
   - The same March step shows in every featured area.
   - **What we did:** the carousel says plainly that most of the rise came in March, the month the interim aim fell due. It claims no cause either way.
2. **Close rankings.**
   - Norfolk and Suffolk is third by 0.06 points over Cheshire and Merseyside.
   - Nottingham is third from bottom by 0.23 points over Coventry.
   - Ear, nose and throat is third by 0.25 points over brain and nerves.
   - **What we did:** the headlines and caption name only the first and last, which are clear: Shropshire leads by 1.4 points, lung conditions by 1.7, and care of older people trails by 0.8. The third places are flagged for Paul.
3. **Norfolk and Suffolk's shorter list** (238,564 to 212,871) came in steps in November 2025 and January 2026, alongside high removals at Norfolk and Norwich. **What we did:** we don't present the shorter list as good news.

Other notes:
- Shropshire's rise is mostly one trust: Shrewsbury and Telford accounts for about 8.4 of the 10.2 points.
- Humber's −0.1 is partly one community dermatology provider (HCRG, 2,162 waits) leaving the data in April 2026. Like for like, it's +0.1, still bottom.
- The August 2026 file is provisional. NHS England may revise it.
- Areas and treatments that started low have more room to rise. Points gained favours a low start.

## Things the reader might misread

- **"Within 18 weeks"** is about people still waiting, not people treated.
- **Waits over a year fell over the year but have risen since March.** Both are true, and the carousel says both.
- **Most of the year's rise came in March 2026.** The carousel says so.
- **Humber and North Yorkshire** went down by 0.1 points. That's no real change, not a fall.
- **No causes are claimed.** The figures show what changed, not why.
