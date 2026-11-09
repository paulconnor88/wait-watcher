# Method: the whole wait, from GP to treatment, by where you live

Written 5 November 2026. Draft for the findings stage. Nothing here is published yet.

**The label that goes with every journey figure:** *Illustrative: if you waited the typical time at every stage. Not any patient's actual wait.* No dataset follows one person from GP to treatment. Each stage is a different group of people, counted in a different month, from a different starting point.

## Months used

| Stage | Source | Latest month | Year earlier |
|---|---|---|---|
| 1 Seeing a GP | NHS England, Appointments in General Practice, practice-level crosstab | August 2026 | August 2025 |
| 2 Getting referred | NHS England, e-Referral Service appointment slot issue (ASI) report, Table 1 | September 2026 | September 2025 |
| 3 The hospital wait | NHS England, Referral to Treatment (RTT) Full CSV | August 2026 | August 2025 |
| 4 Tests and scans | NHS England, Diagnostic Waiting Times and Activity (DM01) full extract | August 2026 | August 2025 |

These were the latest months in the kitchen on 5 November 2026. RTT and DM01 for September 2026 are due on 12 November 2026.

## Sources (raw files, unmodified)

| What | File | Publisher, licence |
|---|---|---|
| RTT, every provider × commissioner × department, weekly bands | `data/raw/rtt/20260831-RTT-August-2026-full-extract.csv`. Also June, July and March 2026, and June to August 2025 (revised), for the robustness checks and base-month splits. | NHS England, OGL v3.0 |
| RTT England medians to check against | `data/raw/rtt_overview/RTT-Overview-Timeseries-Aug26.xlsx` | NHS England, OGL v3.0 |
| Hospitals that sent no RTT figures | `data/processed/rtt/missing_trusts.json` and `area_history.csv`, from `Missing-data-adjustments-to-Aug26` | NHS England, OGL v3.0 |
| DM01, every provider × commissioner × test, weekly bands | `data/raw/dm01/DM01-AUGUST-2026-full-extract_FT0CD.zip`, `DM01-AUGUST-2025-full-extract_M0N7G.zip`, `DM01-JULY-2026-full-extract_5WSGC.zip` | NHS England, OGL v3.0 |
| GP appointments, every practice × staff type × category × booking time | `data/raw/gpad/Practice_Level_Crosstab_Aug_26.zip` (August 2026), `Practice_Level_Crosstab_Oct_25.zip` (August 2025, in its revised form) | NHS England, OGL v3.0 |
| GP England total to check against | `data/raw/published/gpad-national-overview-2026-08.csv` | NHS England, OGL v3.0 |
| e-RS slot issues and direct bookings by provider | `data/raw/ers/asisep26_v1_ebsx02.xlsx` and `asisep25_v1_ebsx02.xlsx`, via `data/processed/ers/asi_provider.csv` | NHS England, OGL v3.0. Management information, not official statistics. |
| Area boundaries (neighbours, maps) | `data/raw/icb_boundaries/icb_2026_bsc.geojson` (ONS, ICB April 2026, BSC) | ONS, OGL v3.0 |
| Practice → area | `data/processed/gpad/practice_month.csv` (the practice's ICB in August 2026) | built by `kitchen/sources/gpad.py` |
| Commissioner → today's area | `data/processed/rtt/icb_mapping.json` | built by `kitchen/sources/rtt.py` |

## Code

- `kitchen/reconcile.py`, the gate. Run on 5 November 2026: 2,864 checks, 2,864 exact, 0 failed. It covers RTT, DM01 (including the `xlrd` read of NHS England's `.xls` series, added 22 October), e-RS, GP appointments and the rest. Output is in `data/processed/reconciliation.md`.
- `out/the-whole-wait/compute.py` reads the raw files and writes band counts by area and by provider to `data/`.
- `out/the-whole-wait/analyse.py` works out the measures, rules, totals, ranks, correlations, neighbours and trend. Writes `facts.json` (every figure with area codes, month, measure code and source file) and `data/areas.csv`.
- `out/the-whole-wait/checks.py` runs the extra checks (GP-only England, DM01 non-submitters, Lincolnshire, GP flags, slowest-third counts). Writes `checks.json`.
- `out/the-whole-wait/spot_check.py` recounts two figures from the raw files with Python's `csv` module only. Writes `spot_check.json`.
- Interpreter: the project `.venv` links to an Xcode Python that is no longer installed, so the scripts were run with `/usr/bin/python3` (3.9.6). Each script adds the `.venv`'s site-packages to its path (pandas 2.3.3, xlrd 2.0.1). Same libraries, same versions.

## Areas

- **Where the patient lives**, in today's 36 ICBs.
- **RTT and DM01:** the commissioner on each row, mapped to today's ICB by `icb_mapping.json`. NONC rows (patients not commissioned in England) are left out. Rows commissioned by NHS England itself sit under no area: 130,172 RTT waits, 29,478 treated (commissioner codes such as 27T, 85J, 14G, 14F, 13Q and Y62) and 10,316 DM01 waits (X24) in August 2026. They count in England but in no area.
- **GP:** the practice's ICB in August 2026. A practice is not a home address, but in practice it is close.
- **England is on the commissioner basis** for RTT and DM01 (all rows minus NONC). For GP and e-RS it is all rows.

## The stages

### 1. Seeing a GP

- **Headline group:** appointments with a GP (`HCP_TYPE = GP`).
- **Also computed:**
  - every appointment with any member of practice staff, the kitchen's default;
  - GP general consultations only (national category General Consultation Routine or Acute).
- **Shares** are of appointments with a known booking time. "Unknown / Data Issue" is left out: 9,486 GP appointments in England, August 2026.
- **Measures:** share on the same day as booking; share within 7 days (same day, 1 day, 2 to 7 days); share more than 14 days (15 to 21, 22 to 28, over 28).
- **Typical days:** the day by which half of appointments had happened, interpolated within the bands. The bands are treated as [0,1) for same day, [1,2), [2,8), [8,15), [15,22), [22,29) and 29+. Wherever more than half are same day, the typical figure lands between 0 and 1. In words that is "the same day".
- **Every appointment status counts** (attended, did not attend, unknown), because the booking-to-appointment time applies to all of them. On attended appointments only, areas rank the same way (r = 0.95).
- **Limits:**
  - It is measured from booking, not from first trying to get through. Time spent on the phone or on a waiting list for a slot is not in the data.
  - Pre-booked appointments (reviews, injections, follow-ups) count. An area that books more ahead looks slower without being harder to get into.
  - The appointment is with the practice, not where the patient lives.

### 2. Getting referred: slot issues

- **What it is:** an appointment slot issue (ASI) happens when the e-Referral Service can't find a slot to book a first hospital appointment. It is a rate, not a time, and it is never added to the total.
- **Brief's measure:** slot issues per 100 directly bookable bookings, which is NHS England's own rate.
- **Also computed:** slot issues per 100 new RTT clock starts (people starting a hospital wait) at the providers in the report.
- **Mapping:** e-RS publishes by provider only. The open data by referring area stopped in September 2025. Each provider's slot issues and bookings are shared out to areas in proportion to where its new RTT clock starts came from in August 2026 (August 2025 for the year-earlier figure).
  - The four trusts that sent no RTT figures take their split from the month NHS England based its estimate on: RHQ June 2025, RA9 March 2026, RK9 June 2026, RNS July 2026. Sheffield's (RHQ) split is 15 months old, which affects South Yorkshire and Derbyshire.
  - The mapping is saved in `data/mapping_ers_2026-09.csv`.
- **Only providers with direct bookings count**, in both the top and the bottom of the rate. A provider with slot issues but no bookings has no rate of its own, and leaving its slot issues in would inflate its areas' rates (a fix from the independent review).
- **Coverage:** 88.8% of England's slot issues sit at providers with an RTT split and direct bookings. The rest are ICB-run services, practices, independent providers with no RTT rows, and providers with no direct bookings.
- **The England yardstick for areas is 42.0 per 100, not 36.6.** That is the rate of the providers that can be mapped (77% of England's bookings). The unmapped rest run much lower, so comparing an area with 36.6 would make most areas look worse than England.
- **Area rule:** an area needs at least 80% of its new clock starts at providers in the e-RS report, and at least 1,000 bookings shared to it.
- **No data:**
  - Cornwall and Devon: their main trusts REF, RH8 and RK9 record slot issues but no direct bookings, and RA9 has no row at all in September 2026 (it had 3,435 slot issues and 3,284 bookings in September 2025).
  - Thames Valley: Frimley Health (RDU) is not in the e-RS report at all.
- **Limits.** This is the weakest stage. The per-booking rate depends heavily on how each trust has set up e-RS:
  - University Hospitals Birmingham (RRK): 12,079 slot issues against 457 direct bookings in September 2026, so 2,643 per 100. That puts Birmingham and Solihull at 949 per 100.
  - Liverpool Heart and Chest (RBQ): 4,780 per 100.
  - Birmingham and Solihull's 949 per 100 rests on 1,228 shared bookings, just over the 1,000 floor.
  - Providers with a "check before using" flag (a 50+ point jump in the same period's month or the key month) were tested and change nothing (rank correlation 0.98).
  - The two e-RS measures rank areas with r = 0.80 (n = 33).

### 3. The hospital wait (RTT, all departments)

- **Rows used:** the "all departments" rows (`C_999`).
- **Still waiting:** the typical wait so far, the share under 18 weeks and the share over 52 weeks.
- **Treated:** the typical total wait of people whose clock stopped in the month, with an operation or procedure (admitted) and in clinic (non-admitted), reported separately and pooled.
- **Typical** means the interpolated median within the weekly band (lower edge + share of the band × 1 week). This is NHS England's method. England reconciles to the published figure (table below).
- **Limits:** these are pathways, not people. One person can be on more than one list. The treated and still-waiting groups are different people.

### 4. Tests and scans (DM01)

- **Rows used:** all 15 tests (the TOTAL rows). Per-test rows are not added on top, because that would double-count.
- **Measures:** the share waiting 6 weeks or more, and the typical wait so far (interpolated within the weekly bands).
- **Primary basis, where the patient lives:** DM01's full extract carries a commissioner code on every row, like RTT, so tests are put under the patient's area directly. That is a better match to the brief's "by where people live" than a mapping.
- **As the brief asked, also the provider-mix mapping:** each provider's DM01 bands are shared out to areas in proportion to where its RTT waiting list comes from (same month; missing trusts from their base month).
  - The mapping is in `data/mapping_dm01_2026-08.csv`.
  - 96.4% of England's DM01 waits are at providers with an RTT split. The unmatched ones are mostly independent diagnostic providers (NXV, NUC, NYN, NTPAA, NEM, NXX, ALC, NEF) and one trust (RDY).
  - The two bases agree closely: r = 0.95, n = 36. They differ most in Greater Manchester (14.4% where patients live, 19.5% by provider mix) and in Norfolk and Suffolk (30.0% against 21.7%).
  - The provider-mix version is a check only.
- **Not in the journey total:** tests happen inside the hospital clock, after referral and before treatment, so adding them would count the same weeks twice.
- **Limits:**
  - A snapshot of people still waiting for a test, not how long tests took.
  - The test mix differs by area. Audiology and echocardiography run longer than CT.

## The journey total

- **Headline (treated view):** GP typical days ÷ 7 + RTT typical total wait of people treated (admitted and non-admitted pooled), in weeks.
- **Queue view:** GP typical days ÷ 7 + RTT typical wait of people still waiting.
- **Variants:** admitted only, and non-admitted only, are in `areas.csv`.
- Tests and slot issues sit beside the total and are never added to it.
- The footer text for every chart: *Illustrative: if you waited the typical time at every stage. Not any patient's actual wait. Tests happen inside the hospital wait, so they are not added. Slot issues are a rate, shown beside the total.*

## Rules (same as the postcode lottery method, extended to the new stages)

- **Small numbers:**
  - RTT still waiting and DM01: at least 1,000 waiting.
  - RTT treated: at least 150 treated.
  - GP: at least 1,000 appointments with a known booking time.
  - e-RS: at least 1,000 bookings shared to the area.
  - Every area clears these easily. The rule never bites at all-department, whole-area level.
- **Missing data:** an area has no RTT figure in any month where hospitals that sent no figures held more than 2% of its waits (`AREA_GAP_LIMIT`). In August 2026 that rules out:
  - Devon: 46.1% (RK9, RA9)
  - South Yorkshire: 42.0% (RHQ)
  - Northamptonshire: 40.9% (RNS)
  - Cornwall and the Isles of Scilly: 18.4% (RK9)
  - Derby and Derbyshire: 4.8% (RHQ)

  So the journey total ranks 31 areas. These five are shown as "no data" for the hospital stage and the total, with the reason. Their GP and tests figures stand: all four trusts sent DM01 figures, and no DM01 provider with 1,000+ waiting in July 2026 was missing in August 2026.
- **Frimley:** Thames Valley, Surrey and Sussex, and Hampshire and Isle of Wight are left out of every August 2025 RTT, DM01 and e-RS figure. Frimley's old local codes can't be mapped. GP is unaffected, because practices keep their codes.
- **GP flags:** removing the 36 practices with a same-day jump in July or August 2026 moves no area's same-day share by more than 0.8 points (rank correlation 0.999). Kept in.

## Profiles, correlations, neighbours, trend

- **Stage measures for ranks:**
  - GP: typical days
  - Referral: slot issues per 100 bookings
  - Hospital: treated typical
  - Tests: share 6+ weeks
- **Rank:** 1 = fastest.
- **Percentile rank:** (rank − 1) ÷ (areas ranked − 1).
  - "Slowest third" is a percentile of 2/3 or more; "fastest third" is 1/3 or less.
  - "Spread" is the highest percentile minus the lowest.
- **Spearman correlations:** across areas with both measures (n stated each time). The p-value comes from 20,000 random shuffles (seed 1), with no distribution assumed. We tested 21 pairs, so a p-value near 0.05 on its own is not a finding.
- **"If stages were unrelated":** expected counts of areas in the slowest third on 0 to 4 stages, using each stage's actual share in its slowest third (a Poisson-binomial), among the 30 areas with all four stages.
- **The journey total ranks areas exactly as the hospital treated wait does** (all 31). The GP part adds 0.11 to 0.20 weeks.
- **Neighbours:** areas where any ONS boundary point of one lies within 100 m of the other's (83 pairs). The postcode lottery's rule (two exact shared points, 82 pairs) missed one real border: Central East and Leicester, Leicestershire and Rutland, where Rutland meets Peterborough. The generalised map reduces it to a single near-touch 19 m apart. The 100 m rule adds only that pair. Ties in neighbour gaps are ordered by the exact gap, then name, so reruns give identical files.
- **Trend:** same month a year earlier. The England series for every month from January 2023 is from NHS England's RTT Overview, to check the season.

## Checks

| Check | Ours | Published | Result |
|---|---|---|---|
| RTT England still waiting, Aug 2026 | 7,158,164 | 7,158,164 | exact |
| RTT England typical still waiting, Aug 2026 | 12.21 weeks | 12.2105 | match |
| RTT England typical treated with an operation, Aug 2026 | 12.97 weeks | 12.9693 | match |
| RTT England typical treated in clinic, Aug 2026 | 8.79 weeks | 8.7864 | match |
| RTT England, Aug 2025: still waiting / operation / clinic | 13.45 / 10.90 / 8.16 | 13.4515 / 10.9021 / 8.1631 | match |
| RTT England share under 18 weeks, Aug 2026 | 65.21% | 65.206% | match |
| DM01 England waiting, Aug 2026 (commissioner basis) | 1,827,219 | 1,827,219 | exact |
| GP all appointments, England, Aug 2026 | 28,848,524 | 28,848,524 | exact |
| GP appointments with a GP, England, Aug 2026 | 12,827,134 | 12,827,134 (National Overview, HCP_TYPE GP) | exact |
| e-RS England, Sep 2026 | 366,174 slot issues, 1,000,214 bookings (36.6 per 100) | same | exact |
| Hand recount A: Coventry and Warwickshire, GP same day, Aug 2026 | 65.97% of 256,642 | pipeline 65.97% | match |
| Hand recount B: Leicester, Leicestershire and Rutland, treated, Aug 2026 | 26,056; 12.93 weeks (band 12 to 13: 12,611 before it, 449 in it) | pipeline 26,056; 12.93 | match |
| Treated typical, one month vs June to August combined | | | r = 0.99, n = 31 |
| Independent review (second model, fresh context, code not conclusions) | recounted DM01 and RTT for all 36 areas and GP typical days for all 36 from raw; all 1,258 facts against areas.csv | | all match; 13 points raised, fixes listed in `data-check.md` |
| Reruns | `facts.json` hash identical across three runs | | pass |

## What this can't say

- Nobody's actual wait from GP to treatment. The data doesn't follow people.
- How long it takes to get through to the practice.
- Whether a slot issue led to a longer wait.
- Anything about urgent or cancer pathways. These are planned-care waits only. Emergency care is a separate piece.
