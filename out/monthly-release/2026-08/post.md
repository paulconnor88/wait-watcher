# LinkedIn post, August 2026 (rehearsal draft)

Status: draft for review. Not for publication. The August figures were published on 8 October 2026, so the post doesn't say "today".

## Post

The latest NHS waiting time figures cover August. Here's what's changed since July.

• The waiting list grew by about 42,000, to 7.37 million waits. That's about 6.24 million people, as some are waiting for more than one thing.

• Waits of more than a year went up for the fifth month in a row, to about 113,000. That's still around 40% fewer than a year ago.

• 25% of waits for key tests, like MRI scans, had passed six weeks, up from 23% in July. Fewer tests were waiting overall.

The first and last of these happen most Augusts. The rise in year-long waits didn't happen over the same months in either of the last two years.

We've also looked at which areas have changed most and which hospitals have improved or fallen behind.

The detail is in our monthly report at thewaitingtimes.co.uk/monthly-release

Follow The Waiting Times for the next update.

Figures from NHS England's Referral to Treatment waiting times and Diagnostic waiting times and activity, August 2026, including its estimates for four hospitals that sent no figures.

## First comment

Sources
NHS England, Referral to Treatment waiting times, August 2026 (RTT Overview Timeseries including estimates for missing trusts) https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2026/10/RTT-Overview-Timeseries-Including-Estimates-for-Missing-Trusts-Aug26-XLS-139K-vjgRdG.xlsx
NHS England, Diagnostic waiting times and activity, August 2026 (Monthly Diagnostics Timeseries) https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2026/10/Monthly-Diagnostics-Timeseries-August-2026_FT0CD.xls

## Images, in order

1. images/1-list.png
2. images/2-year-long.png
3. images/3-tests.png

Alt text: images/alt-text.md

## Every figure, where it comes from

All from `facts.json` (written by `../compute.py --month 2026-08`), which reads NHS England's published files and stops unless they match the reconciled release file `data/releases/2026-08.json`.

| In the post | Figure | Key in facts.json | Definition |
|---|---|---|---|
| about 42,000 | 41,848 | `list.change` | Change in waits still open at month end, July to August 2026, with NHS England's estimates for missing hospitals |
| 7.37 million waits | 7,370,100 | `list.now` | Same basis, August 2026 |
| about 6.24 million people | 6,242,271 | `list.people_est_now` | NHS England's estimate of unique patients |
| fifth month in a row | 5 | `over_52.rises_in_a_row` | Waits over 52 weeks rose every month from March to August 2026 (also 5 on submitted figures alone) |
| about 113,000 | 113,339 | `over_52.now` | Waits over 52 weeks, August 2026, with estimates |
| around 40% fewer than a year ago | -40.5% vs 190,499 | `over_52.change_vs_year_ago_pct` | August 2026 against August 2025, both with estimates |
| 25% / 23% | 24.68% / 23.14% | `tests.pct_now`, `tests.pct_last` | Waits for one of 15 key tests (DM01) at six weeks or more, of all test waits |
| fewer tests waiting | 1,827,219 vs 1,915,281 | `tests.waiting_now`, `tests.waiting_last` | Waits for a test at month end |
| first and last happen most Augusts | list rose Jul to Aug in 10 of 10 years since 2016; test share in 9 of 10 | `list.same_months_before`, `tests.same_months_before` | Same two months, each year |
| didn't happen in the last two years | 2024 and 2025, March to August | `over_52.run_same_months_previous_years` | 2024 fell from 309,299 to 282,664; 2025 rose then fell, 180,243 to 190,499 with falls in June, July and August |
| four hospitals | 4 | `missing_hospitals` | Torbay and South Devon, Sheffield Teaching Hospitals, University Hospitals Plymouth, Northampton General |
