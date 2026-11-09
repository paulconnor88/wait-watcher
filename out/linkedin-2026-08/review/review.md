# Independent review: LinkedIn carousel, August 2026

Recomputed from raw CSVs by `recompute.py`, with no kitchen/out imports. The probes are `area_probe.py` and `removals_probe.py`. Over 52 weeks is counted from the "Gt 52 To 53" band onwards.

## Figures

| Figure | Ours | Mine | Match |
|---|---|---|---|
| England Aug 25: waiting / %≤18 / >52 | 7,312,356 / 60.97 / 188,702 | same | Yes, and = published |
| England Aug 26 | 7,158,164 / 65.21 / 109,936 | same | Yes, and = published |
| Mar–Jul 26 %≤18 | 65.29, 64.95, 65.56, 65.83, 65.30 | same | Yes |
| Mar–Jul 26 >52 | 92,607 … 108,263 | same | Yes (all = published) |
| C_340 / C_320 / C_120 change | +8.43 / +6.75 / +6.58 | same | Yes |
| C_160 / C_100 / C_430 change | +1.54 / +2.09 / +0.76 | same | Yes |
| Top/bottom 3 of 18 C_ codes | as claimed | holds on 3 bases | Yes |
| Shropshire, T&W | 59.24 → 69.40 | 59.24 → 69.40 | Yes |
| Humber and N Yorks | 60.59 → 60.47 | 60.59 → 60.47 | Yes |

No arithmetic errors found. Frimley (D4U1Y) is the only unmapped commissioner code. The six areas have stable codes.

## Challenges (most severe first)

**1. Most of the year's gain is one month, March 2026, the deadline for the 65% target.** England went from 62.54% in February to 65.29% in March: 2.75 of the 4.24-point annual rise. NHS England's published "unreported removals" peak that month at 345,955, against 204,064 in August 2025. The same step shows in every featured area: Shropshire +4.7 (of +10.2), Birmingham +5.3 (of +8.8), Nottingham +5.2, Staffordshire +3.2. Expect "year-end validation, not faster care". The 15-point monthly rule cannot catch this. Fix: say "the share rose" and mention March.

**2. The rankings are within noise.**
- Norfolk & Suffolk is 3rd by 0.06 points (7.66 against Cheshire & Merseyside 7.60, W&N London 7.55).
- Nottingham beats Coventry for bottom 3 by 0.23 points, and swung 3.6 points from June to July on its own.
- ENT is 0.25 above Neurology. General surgery is 0.17 below Orthopaedics; like for like, Plastic surgery leads Orthopaedics by only 0.04.

Fix: say "among the most/least improved".

**3. "Norfolk & Suffolk's list got shorter, not just faster" puts a positive spin on what may be validation.** Norfolk & Norwich (RM1) fell from 81,424 to 65,055. The area's list dropped by about 10k in each of November 2025 and January 2026. In those months RM1's derived removals were about 7–8k, against roughly 1k normally. Noisy, but drop the line.

**4. Shropshire is one trust.** Shrewsbury & Telford (RXW) accounts for about 8.4 of the 10.2 points. RJAH (RL1) shrank 25% while its share rose from 50.5% to 66.5%. Say so.

**5. Humber's −0.1 is partly a provider exit.** HCRG dermatology (S5E5Y, 2,162 waits, 81.7% within 18 weeks) vanished from April 2026, which is worth −0.8 points. Like for like, Humber is +0.1. Against June 2025 (62.25%) it fell 1.8 points. It is still bottom; "no real change" holds.

**6. Revised against provisional.** August 2025 is a revised file; August 2026 is not.

**7. Regression to the mean.** The top 3 started lower (56.6–59.2%) than the bottom 3 (60.6–63.2%).

**8. Housekeeping.**
- method.md lists the least-improved treatments out of order.
- facts.json says "August 2025 or August 2026" in the exclusion reasons; the trusts are missing only in 2026.

The missing trusts, North Bristol and Frimley do not materially affect the six featured areas.
