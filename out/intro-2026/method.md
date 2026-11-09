# Method: Wait Watcher introductory post (three slides)

Figures come from `compute.py` and are written to `facts.json`. The reconciliation gate (`kitchen/reconcile.py`) passed first: 2,864 checks, all exact, latest RTT month August 2026.

## The measure (wording rule)

The 18-week measure is the share of people still on the waiting list who have been waiting less than 18 weeks *so far*. It is never "people seen within 18 weeks". Strictly, these are waits (pathways), not people; the slide 3 footer explains this.

## 1. Latest month: August 2026 (commissioner basis, NHS England's reported figures)

| Figure | Value | Source |
|---|---|---|
| Waits on the list | 7,158,164 | Our reconciled England figure; equals NHS England's RTT Overview Timeseries and press notice Table 1 |
| Waiting under 18 weeks | 4,667,554 (65.2%, about **65 in every 100**) | Same |
| Waiting longer than 18 weeks | 2,490,610 (34.8%, about **35 in every 100**) | Same |
| Waits, including NHS England's estimates for the four trusts that didn't report | 7,370,100 (65.2% under 18 weeks) | RTT Overview Timeseries |
| **People waiting (NHS England's estimate)** | **"around 6.2 million"** | Statistical Press Notice, RTT waiting times data, August 2026, published 8 October 2026: "The number of unique patients is estimated to be around 6.2 million". Based on the Waiting List Minimum Data Set ratio of 85 people to 100 waits. |

Four acute trusts sent no RTT data for August 2026 (press notice, note 2):
- Sheffield Teaching Hospitals (none since June 2025)
- Torbay and South Devon (since March 2026)
- University Hospitals Plymouth (since June 2026)
- Northampton General (since July 2026)

## 2. The target

| What | Wording and source |
|---|---|
| 18-week right | "The NHS Constitution states that patients have the right to start non-emergency consultant-led treatment within 18 weeks of referral". NHS England, RTT statistics user guidance. |
| 92% operational standard | "The NHS Constitution standard sets out that at least 92% of patients on incomplete pathways should have been waiting no more than 18 weeks from referral". Same page. |
| 65% by March 2026 | "By March 2026 the percentage of patients waiting less than 18 weeks for elective treatment will be 65% nationally". NHS England, *Reforming elective care for patients*, 6 January 2025. **Met:** 65.3% in March 2026. |
| 70% in 2026/27 (not in the brief) | "Every trust delivering a minimum 7% improvement in 18-week performance or a minimum of 65%, whichever is greater (to deliver national performance target of 70%)". NHS England, *Medium Term Planning Framework 2026/27 to 2028/29*, 27 October 2025. |
| 92% by March 2029 | "We will meet the 18-week standard by March 2029". *Reforming elective care for patients*. The framework says "92% 18-week referral to treatment by the end of 2028/29". |
| Last met nationally | From NHS England's RTT Overview Timeseries. The planning documents don't name the month. **On figures with NHS England's estimates for missing trusts: September 2015 (92.3%).** On reported figures alone: February 2016 (92.1%), but that month is flattered by missing trusts. With estimates it was 91.7%. |

## 3. The long run

The share waiting under 18 weeks, every month from January 2015 to August 2026 (140 months), from NHS England's RTT Overview Timeseries (August 2026 edition).
- **Recommended basis:** "with estimates for missing data". This is NHS England's headline basis, used in its own press-notice chart.
- **Reported basis** (what we use for single-month England figures): within 0.7 points of the estimates basis in every month, and the same 65.2% in August 2026.
- **Breaks:** community service waits left the data from February 2024 (footnote 11).

## 4. How many of us

- England's population: 58,834,812 (ONS mid-year estimates, mid-2025).
- People waiting: about 6.2 million (NHS England's estimate, above).
- 6.2 million ÷ 58.8 million = 1 in 9.5, or 10.5 in every 100.
  - As a share, 10.5 in 100 is closer to 1 in 10 (10 in 100) than to 1 in 9 (11.1 in 100).
  - **"About 1 in 10" is the fairer rounding.**
  - "More than 1 in 10" is also true.
- Using waits instead of people (7.16 million) would give 1 in 8. That would overstate, because some people wait for more than one thing.

## Second pass (23 October 2026)

- **Slide 2 basis changed to reported figures** (no estimates for missing trusts), the same basis as every other England figure we quote. Last met: February 2016 (92.1), as NHS England stated at the time. The with-estimates column stays in `facts.json` for comparison.
- **Series break:** February 2024, community services no longer counted (`facts.json` 2_series_breaks, from the timeseries' footnote 11). The line is drawn in two parts.
- **1 in 10:** 6.2 million ÷ 58,834,812 = 10.5%, or 1 in 9.5. ONS publishes the population rounded: 58,834,800.
- **Drawing:** `draw2.py`. The number-to-source table it prints is `numbers.md`.
