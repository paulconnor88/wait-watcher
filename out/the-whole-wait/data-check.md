# Data check: the whole wait, findings stage (5 November 2026)

Scope: `findings.md`, `facts.json`, `data/areas.csv` and `method.md`. There are no visuals or words yet, by design; they get their own check once drawn and written.

| Step | Result | Note |
|---|---|---|
| 1 Sources | pass | Every file is NHS England's or ONS's own, unmodified in `data/raw/`, with URLs in each `_sources.json` and publish dates in `kitchen/registry.json` and `month_sources.json`. RTT and DM01 Full CSVs (Aug 2026, Aug 2025 revised), GP practice-level crosstab (Aug 2026 zip published Sep 2026; Aug 2025 from the Oct 2025 zip, its last revision), e-RS ASI reports (Sep 2026, Sep 2025), ONS ICB 2026 boundaries. No third-party processed data. |
| 2 Code produces the numbers | pass | `compute.py` → `analyse.py` → `facts.json`, all re-runnable. Reran from scratch: the band CSVs were byte-identical, but `facts.json` wasn't. Neighbour pairs tied on a rounded gap came out in set order. Fixed (sorted on the exact gap, then name); three reruns now give the same hash. No figure changed. Every figure in `facts.json` carries a measure code, ONS and ODS area codes, month and source file (1,258 rows). Interpreter note: the `.venv` link to Xcode Python is broken; we ran on `/usr/bin/python3` 3.9.6 with the `.venv`'s own packages (see method). |
| 3 Reconcile | pass | `reconcile.py`, 5 Nov: 2,864 checks, 2,864 exact, 0 failed, DM01 included via `xlrd`. Our own England figures match the publisher's: RTT 7,158,164 waiting (commissioner basis), medians 12.21 / 12.97 / 8.79 weeks to two decimals (and Aug 2025's 13.45 / 10.90 / 8.16); DM01 1,827,219; GP 28,848,524 all and 12,827,134 with a GP (National Overview, exact); e-RS 366,174 / 1,000,214. |
| 4 Two ways | pass, after fixes | Hand recounts match (`spot_check.py`, csv module only): Coventry and Warwickshire GP same day 65.97% (256,642 appointments); Leicester, Leicestershire and Rutland treated 26,056, typical 12.93 weeks. Independent second-model review (fresh context, given the code, not the conclusions) recounted DM01 and RTT for all 36 areas and GP for all 36 from raw: all match, and all 1,258 facts match `areas.csv`. It raised 13 points; what we did is below. |
| 5 Definitions | pass, with one to add | Uses `kitchen/DEFINITIONS.md` (commissioner basis, NONC) and the postcode lottery rules. New for this piece, written in `method.md`: GP booking bands, e-RS per-booking and per-referral rates, DM01 by commissioner. **Add to DEFINITIONS.md before publishing:** the GP and e-RS definitions, and "tests sit inside the hospital wait, never added". |
| 6 Kitchen flags | pass | Missing-hospital rule applied: 5 areas no data for the hospital stage and total (Devon 46.1%, South Yorkshire 42.0%, Northamptonshire 40.9%, Cornwall 18.4%, Derby and Derbyshire 4.8%), shown as "no data" not dropped. Frimley rule on Aug 2025 for three areas. e-RS flagged providers: tested, no effect (r = 0.98). GP flagged practices: tested, ≤0.8 points (r = 0.999). Small-number rules met everywhere (whole-area figures). |
| 7 Claims | pass for the brief; watch-outs carried forward | Every journey figure carries the illustrative label. Trends name both months and are same-month-a-year-earlier, checked against four Augusts (2023 to 2026) for season. "Clearing long waiters" is labelled interpretation, not finding. Correlations stated with r, n and p, and as correlation, not cause. No staff named; Lincolnshire named as a place and a hospital system. Slot-issue rate marked thin and not used for a headline. Denominators stated: GP shares of appointments with a known booking time; tests of people waiting; e-RS per 100 direct bookings or per 100 new clock starts. **Pathways, not people**: RTT figures are waits; words must say "waits", not "people", where it matters. |
| 8 Licence | pass | RTT, DM01, GPAD, e-RS, ODS and ONS boundaries are all Open Government Licence v3.0 in `kitchen/registry.json`. e-RS is management information, not official statistics: say so in the method. No personal data. |
| 9 Human eyes | to do | Macarena: clinical sense of "tests inside the hospital wait", Lincolnshire tests, and the GP "measured from booking" wording. Leo (human) or Paul: method. |
| 10 Show working | ready | `method.md` holds sources, months, every mapping and its limits, the total's definition and the label. Corrections policy is on the site. |


## What the independent review found, and what we did

| # | Point | Severity | Done |
|---|---|---|---|
| 1 | "Slow at every stage" listed Derby and Derbyshire, which has no hospital figure | serious | Fixed: needs all four stages; Derby listed separately as slow on all three it has. The brief already said this. |
| 2 | The journey total ranks areas exactly as the hospital treated wait (31 of 31) | serious, for claims | Stated in the brief and method. Words and charts must not present it as a separate ranking. |
| 3 | England's 36.6 slot issues per 100 isn't a fair yardstick: the mapped providers run at 42.0 | serious, for claims | Yardstick added to `facts.json` (42.0; 45.0 a year earlier). Any area-against-England line uses it or isn't made. |
| 4 | Slot issues from providers with no direct bookings were in the top of area rates but not the bottom | minor | Fixed: such providers are out of both. South Yorkshire 49.5 → 39.6, Shropshire 8.5 → 6.9; rank correlation 0.998. |
| 5 | Birmingham's 949 rests on 1,228 bookings | minor | Stated. The referral stage is marked thin, with no headline. |
| 6 | Neighbour rule misses Central East and Leicester, Leicestershire and Rutland (19 m apart) | minor | Fixed: any point within 100 m, 83 pairs, adds only that pair (gap 3.7 weeks, now second). **The postcode lottery uses the old rule: recheck its neighbour findings.** |
| 7 | method.md wrong about RA9; RHQ split 15 months old | minor | Corrected; caveat added. |
| 8 | GP counts every appointment status | note | Stated; attended only ranks the same (r = 0.95). |
| 9 | Revised vs first-release Aug 2025 GP file | note | No real difference (at most 0.0013 days). |
| 10 | 21 correlation pairs tested | note | Multiple-testing caveat added; the GP and referral pair (now p = 0.06) is not a finding. |
| 11 | The "if independent" baseline assumed a flat third | note | Recomputed with each stage's actual share: 6.8 / 12.3 / 8.2 / 2.4 / 0.3. The conclusion holds. |
| 12 | About 130,000 RTT waits and 29,000 treated have no area | note | Added to method. |
| 13 | Year-ago e-RS flag filter used August 2026 | note | Fixed; it affected only the sensitivity check. |

## Verdict

**Findings: cleared to draw and write from. Not yet cleared to publish (FIX FIRST).**

Every number in the brief is reproducible from raw files, reconciles where a published figure exists, and survived an independent attempt to break it. The fixes the review needed are made and rerun.

Before anything goes out:
1. **Rerun on September 2026 RTT and DM01 (out 12 November)**, or publish on August and state every month. Then rerun this check.
2. **Headline decided (Paul, 5 November):** treated view, with "fastest" and "slowest" only where both views agree. That gives West Yorkshire 7.2 weeks against Leicester, Leicestershire and Rutland 13.1, with the long-waiter caveat.
3. **Never present the journey total as a ranking separate from the hospital stage**, and never as any patient's wait. The illustrative label goes on every use.
4. **The referral stage carries no headline and no area-against-England comparison** except against 42.0, with the reason.
5. **Add to `kitchen/DEFINITIONS.md`:** the GP booking measure, the two e-RS rates and their yardstick, DM01 by commissioner, the 100 m neighbour rule, and "tests sit inside the hospital wait".
6. **Recheck the postcode lottery's neighbour findings** with the Central East–Leicestershire pair. Possibly a correction.
7. **Visuals and words get their own data check** when drawn and written.

Human review: Macarena to do (clinical sense of tests sitting inside the hospital wait; Lincolnshire; GP "from booking" wording). Leo or Paul to do (method). The independent model review is done.
