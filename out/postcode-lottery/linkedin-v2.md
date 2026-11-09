# LinkedIn post: the postcode lottery, v2 (Tuesday finding; draft, not for publication)

Written with newsdesk from `findings.md` and `facts.json`. Replaces nothing: `linkedin.md` (v1) is kept for comparison.

Carousel, unchanged from v1: `charts-v2/feed/1-pair.png`, `2-map.png`, `3-neighbours.png`, `4-top-five.png`, `5-follow.png`. Alt text as in `linkedin.md`.

## Post

Among people from West Yorkshire treated for mouth and jaw surgery between June and August, the typical wait was 11 weeks. From Leicester, Leicestershire and Rutland, 57.

That's more than 10 months apart. Of the 13 hospital departments we could compare across England, mouth and jaw surgery has the biggest gap between areas. "Typical" is the middle: half waited less, half waited longer.

Leicestershire deserves a fair hearing. It has been working through its longest waits. A year ago, 29% of its mouth and jaw waits were under 18 weeks. Now it's 45%, and waits of over a year have halved. Treating the people who have waited longest can push the typical wait up for a while.

Take it out and the gap is still wide: 11 weeks against 42 in Essex, Kent and Medway, and Herefordshire and Worcestershire. Next door to Leicestershire, Lincolnshire is on 14.

The gap has been at least 37 weeks in every month for two years.

What the figures can't tell us is why. The mix of simple and complex work may differ from area to area.

Next month, we'll check whether it's closing.

Follow for more.

Sources: NHS England, Referral to Treatment waiting times, July 2024 to August 2026; Office for National Statistics, Integrated Care Boards (April 2026) Boundaries EN BSC.

## First comment

Sources:
NHS England, Referral to Treatment waiting times, 2024-25: https://www.england.nhs.uk/statistics/statistical-work-areas/rtt-waiting-times/rtt-data-2024-25/
NHS England, Referral to Treatment waiting times, 2025-26: https://www.england.nhs.uk/statistics/statistical-work-areas/rtt-waiting-times/rtt-data-2025-26/
NHS England, Referral to Treatment waiting times, 2026-27: https://www.england.nhs.uk/statistics/statistical-work-areas/rtt-waiting-times/rtt-data-2026-27/
Office for National Statistics, Integrated Care Boards (April 2026) Boundaries EN BSC: https://geoportal.statistics.gov.uk/datasets/f056a39bd34e4313a090138a7877fad6

## What changed from v1

- Cut to the Tuesday length (under 200 words; v1 was about 230).
- The 13-department comparison moved up, so the reader knows early that this is the biggest gap, not a cherry-pick.
- "Pushes the typical wait up" softened to "can push": `findings.md` says it "looks like" clearing, and Macarena hasn't confirmed it.
- "It isn't a blip" removed (too close to the "this isn't X" pattern). The 37-week line now stands on its own.
- Sources line says July 2024, not September 2024: the 24-month series starts in September 2024 but uses a rolling three months, so it reads the July and August 2024 files (`method.md`).

## For the data check

| Figure | Where in `facts.json` |
|---|---|
| West Yorkshire 11 weeks; Leicester, Leicestershire and Rutland 57 | `lead.best_weeks`, `lead.worst_weeks` |
| More than 10 months apart (46 weeks = 10.6 months) | `gaps.b_admitted_median_weeks.C_140.gap_months` |
| 13 departments compared; mouth and jaw has the biggest gap | `gaps.b_admitted_median_weeks` (13 keys), `top5.b_admitted_median_weeks[0]` |
| 29% to 45% under 18 weeks | `leicestershire_mouth_and_jaw` 2025-08 28.9, 2026-08 45.3 |
| Waits over a year halved | `leicestershire_mouth_and_jaw` over_52 688 to 348 |
| 42 weeks in Essex, Kent and Medway, Herefordshire and Worcestershire | `values.b_now.C_140`; `lead.next_worst_weeks` |
| Lincolnshire 14, next door | `lead.neighbour_pair_b` |
| At least 37 weeks every month for two years | `persistence.b_admitted_median_weeks.C_140.min` 37, 24 of 24 months |

- **Places named:** West Yorkshire; Leicester, Leicestershire and Rutland; Essex; Kent and Medway; Herefordshire and Worcestershire; Lincolnshire. Areas only, no hospitals.
- **Caveats included:** Leicestershire's long-waiter clearing (with the range without it); "typical" defined; no causes; case mix.
- **Most likely to be challenged:** "Treating the people who have waited longest can push the typical wait up for a while." It's a reading of the data, not a figure. It needs Macarena's clinical sense check, and ideally the month-by-month check in `findings.md` "Questions for next time".

Not for publication until wait-watcher-data-check passes and Macarena has read it.
