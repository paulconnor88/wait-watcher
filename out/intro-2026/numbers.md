# Numbers on the intro graphics

| Graphic | On the graphic | facts.json field | Value | Reference | Source | Check |
|---|---|---|---|---|---|---|
| 1 | 65% | 1_now.pct_under_18 (and _with_estimates) | 65.21 | 65.2 | NHS England, RTT statistical press notice, August 2026 (8 October 2026): 65.2% of waits up to 18 weeks | match |
| 1 | 35% | 100 - round(1_now.pct_under_18) | 35 | 65.2 | NHS England, RTT statistical press notice, August 2026 (8 October 2026): 65.2% of waits up to 18 weeks | match |
| 1 | 70% in 2026/27 | 2_targets[0].pct | 70 | 70 | NHS England, Medium Term Planning Framework 2026/27 to 2028/29 | match |
| 1 | 92% by March 2029 | 2_targets[1].pct | 92 | 92 | NHS England, Reforming elective care for patients: by March 2029 | match |
| 2 | Last met: February 2016 | 2_standard.last_met | 2016-02 | 2016-02 | NHS England press notice, February 2016 (92.1%); RTT Annual Report 2018-19, 1.1.2 | match |
| 2 | 65 in Aug 2026 | 2_long_run[-1].pct_18 | 65.206 | 65.2 | NHS England, RTT statistical press notice, August 2026 (8 October 2026): 65.2% of waits up to 18 weeks | match |
| 2 | NHS standard: 92 | 2_standard.pct | 92.0 | 92 | NHS England RTT user guidance: at least 92% (NHS Constitution) | match |
| 2 | Target 2026/27: 70 in 100 | 2_targets[0].pct | 70 | 70 | NHS England, Medium Term Planning Framework 2026/27 to 2028/29 | match |
| 2 | Target by March 2029: 92 in 100 | 2_targets[1].pct | 92 | 92 | NHS England, Reforming elective care for patients: by March 2029 | match |
| 3 | About 6.2 million people | 3_population.people_waiting_published | 6.2 | 6.2 | NHS England, RTT statistical press notice, August 2026 (8 October 2026): unique patients around 6.2 million | match |
| 3 | 7.4 million waits | 1_now.waiting_with_estimates_million | 7.4 | 7.4 | NHS England, RTT statistical press notice, August 2026 (8 October 2026): 7.4 million pathways, including estimates for missing trusts | match |
| 3 | About 1 in 10 | 3_population.people_waiting_published / england_mid_2025 = 6.2m / 58.8m = 10.5% (1 in 9.5) | 10.5 | 58834800 | ONS mid-2025 bulletin, Table 1: England 58,834,800 (rounded to 100) | match |
