# Wait Watcher definitions

One place for what each figure means and which published series it matches. Every analysis reads from this, so terms don't drift between posts (data-check step 5). `kitchen/reconcile.py` checks every figure here against the publisher's own each run, and the run fails if one doesn't match.

Last updated 22 October 2026.

## RTT: people waiting for hospital treatment

**What's counted.** RTT "incomplete pathways": people still waiting at the end of the month since a referral for consultant-led treatment, in weekly bands. These are pathways, not people; someone can be on more than one list.

**Two bases, both exact:**

| Basis | What it includes | August 2026 | August 2025 |
|---|---|---|---|
| **All rows of the Full CSV extract** | Every patient on an English provider's list | 7,189,213 waiting; 112,958 over 52 weeks | 7,345,544; 192,024 |
| **Commissioner basis** (NHS England's England figure, "reported only") | All of the above, less patients whose commissioner code is **NONC** | 7,158,164; 109,936 | 7,312,356; 188,702 |
| NONC (the difference) | Patients at English providers not commissioned by an English ICB, mostly people from Wales at border hospitals | 31,049; 3,022 | 33,188; 3,322 |

**Proof.** In August 2026 and August 2025, ours minus NONC equals NHS England's "RTT Overview Timeseries Including Estimates for Missing Trusts" (reported-only columns: "No. within 18 weeks" plus "No. > 18 weeks"; "No. > 52 weeks") to the unit. That file was published 8 October 2026. The gate re-checks this for every month from April 2024, all 29 months exact.

**Ruled out on the way** (21–22 October 2026): unknown clock starts (zero), double counting of Total and department rows, duplicate rows, band boundaries, independent providers, late data for non-submitting trusts, and an out-of-date file. Our August 2025 file is byte-identical to the current "revised-2" file.

**Where NONC patients are.** 109 providers. The biggest are Robert Jones and Agnes Hunt (Oswestry) with 9,475 waiting, 2,151 of them over a year; Wye Valley (Hereford) 4,902; the Walton Centre 3,076; and Countess of Chester 2,899. They're long-wait heavy: 9.7% over a year, against 1.6% for England.

**NHS England's headline** (7.37 million in August 2026) is a third figure: reported-only plus an estimate for trusts that didn't submit data (four in August 2026). It's in the same timeseries, "with estimates for missing data".

**Standing rule: which figure Wait Watcher quotes** (decided by Paul, 22 October 2026):
- **Every England total is on the commissioner basis:** NHS England's reported-only figure, all rows minus NONC (7,158,164 waiting and 109,936 over a year in August 2026). Any reader can find the same number in NHS England's own timeseries.
- **The headline with estimates** (7,370,100 and 113,339 in August 2026) is named only when the press is using it, and always labelled as including NHS England's estimates for trusts that didn't submit.
- **Trusts, departments and areas stay on all rows of the file.** A trust's list includes its NONC patients, as they really are waiting there.
- **Shares of England** (a trust's or department's share of everyone over a year, say) are worked out on all rows, so they add up to 100%.
- **The same rule applies to DM01** (below): England totals on NHS England's basis, trusts on all rows.

`kitchen/make_findings.py` takes England totals from the commissioner basis and checks them against `data/processed/rtt/england_basis.csv`, which holds all three columns (all, NONC, commissioner basis) for every month; the run stops if they differ. `report-facts` and the Lab read the same findings.

## DM01: waits for a diagnostic test

**What's counted.** Waits at the end of the month for one of 15 key tests, from the DM01 Full CSV extract (provider × commissioner × test). These are waits, not people: the TOTAL rows are the sum of the 15 tests (1,833,070 in August 2026 both ways), so someone waiting for two tests counts twice. Say "waits for a test" (checked 9 November 2026).

**Same NONC exclusion as RTT.** NHS England's England series ("Monthly Diagnostics Time series", sheets "Total Waiting List" and "6+ Week Waits") leaves out NONC patients, although the file says "Basis: Provider".

| Basis | August 2026 waiting | 6+ weeks |
|---|---|---|
| All rows of the Full CSV | 1,833,070 | 452,306 |
| NONC | 5,851 | 1,298 |
| **NHS England's England figure** (all rows minus NONC) | **1,827,219** | **451,008** |

The gate checks every test and the total, every month since April 2024 (464 checks for each measure), all exact. `data/processed/dm01/england_basis.csv` holds the columns. The timeseries is a legacy `.xls` file, read with `xlrd` (approved by Paul, 22 October 2026).

### Scan waits by provider (`/scan-waits/`, `kitchen/scan_waits.py`)

Three tests, the newest month, every provider: MRI, CT and non-obstetric ultrasound (NHS England's names: Magnetic Resonance Imaging, Computed Tomography, Non-obstetric Ultrasound; the step stops if the timeseries names them differently). Written to `data/scan-waits/mri.json`, `ct.json` and `ultrasound.json`. Ultrasound does not include pregnancy scans, and the page says so.

- **In 100** (the page, version 3: the answer and the list). The share as shown, to one decimal place, rounded to the nearest whole number. Under 1.0%: "fewer than 1 in 100". 99.0% or more: "almost all". The exact percentage is always shown beside it, and the list is ordered on the exact share (six weeks or more over all waits), never the rounded figure.
- **In 10** (the page's England card only). The share as shown, divided by 10 and rounded to the nearest whole number. Under 5%: "fewer than 1 in 10". 95% or more: "almost all".
- **The lead place** (the page, version 3). For a postcode: the provider holding more of the visitor's sub-ICB area's waits for that scan than any other, if it has a figure and is not level with the second. Otherwise the nearest provider with a figure. For a search by name: the one searched for. The page data holds only the order of an area's providers, so the page says "more than anywhere else" and, on the row, "Where people from your area most often wait". Both mean more than at any other single provider, which the order supports. Neither says "most people": in September 2026 the first provider held half or less of its area's waits in 23 of 106 areas for MRI, 17 for CT and 28 for ultrasound. Row label chosen by Paul, 1 December 2026.
- **Fewer, more, about the same** (the page, version 3). AWAITING PAUL'S DECISION, both Claude's guesses: another place "had fewer" when its share as shown is lower than the lead place's by at least 1.0 (`FEWER_GAP`); the lead place is "about the same as across England" when the two shares as shown are less than 2.0 apart (`SAME_GAP`). The count of other places covers those within 50 miles with 150 or more waits and one address. "People" is the page's plain word for waits, and "Someone waiting for two scans is counted twice" stays wherever it is used for a figure.
- **Ratings** (the page, version 4, `docs/SCAN-WAITS-V2-BRIEF.md`). AWAITING PAUL'S DECISION, Claude's guesses. Each place's share as shown is set against England's for that scan: under 2.0 apart (`SAME_GAP`) is "About the same"; from 2.0 up to 10.0 (`MUCH_GAP`) is "Slightly better" or "Slightly worse"; 10.0 or more is "Much better" or "Much worse". Lower is better. Sums are done in whole tenths of a percent, the same in Python and in the page's script. A place with fewer than 150 waits (`RANK_MIN`) or no single address is listed with its figure and not rated. A better place nearby is named only when its share is lower than the local trust's by at least 1.0 (`FEWER_GAP`); otherwise the page says "Nowhere near you is clearly better."
- **"N in 100"** (the page, version 4). Display only: the share as shown, rounded to the nearest whole number, halves up (0.9% reads "1 in 100", under 0.5% reads "0 in 100"), always with the exact percentage beside it or in "What is this based on?". Replaces "Fewer than 1 in 100". England's card before a search still uses "in 10".
- **Specialist trusts** (the page, version 4). AWAITING PAUL'S APPROVAL. The data has no flag, so `SPECIALISTS` in `web/scan_pages.py` is a hand-kept list of provider codes, each with words its name must contain (the build stops if a code's name no longer matches, or if a specialist is an area's first provider). They are left out of the list of places and are never named as the better place; they are listed separately with their figures. A visitor who searches for one by name still sees it rated.

- **What the figures are.** How long waits still open at the end of the month had lasted so far. Not how long a new patient will wait, and never worded that way. Waits, not people, as above.
- **Share that had lasted six weeks or more.** Waits in the bands from "06 < 07 Weeks" to "13+ Weeks", over all waits. NHS England's own provider-level measure. All rows of the file, like every provider figure.
- **Median.** NHS England publishes the median for England only (the timeseries' "Median" sheet). A provider's median is our calculation from the same one-week bands: the band the middle wait falls in, with a straight line across it. The step stops unless our England median (all rows less NONC) matches the published one to 6 decimal places, so the method is tested every month. If the middle wait is in "13+ Weeks" the page says "more than 13 weeks".
- **Against NHS England's provider table.** NHS England's own provider workbook ("Monthly Diagnostics Provider") leaves out NONC waits; our provider figures count all rows. For September 2026 that changes the share shown, at one decimal place, for 18 of 183 MRI providers, 12 of 137 CT and 9 of 193 ultrasound (the largest: The Robert Jones and Agnes Hunt Orthopaedic Hospital, MRI, 15.3% against 13.4%). Every other shown figure equals NHS England's. The step counts these each month (`figure_differs_from_nhs_england_provider_table`) and the page's notes say so. Checked against the workbook by hand on 18 November 2026.
- **Small numbers.** Under 50 waits: no share or median, the page says "not available". 50 to 149: the figure is shown, marked "small numbers", and not put in order. 150 or more: listed lowest share first.
- **Provider.** An NHS trust, or one site of an independent provider. Not a hospital: a trust's figure covers all its hospitals. Independent providers' figures count NHS-funded waits only and are not like for like with a general hospital's.
- **Where most of an area's waits are.** For each sub-ICB commissioner code, the provider holding the most of its waits for the test. NONC and X24 (NHS England's own commissioning) are not places and are left out.
- **Who is listed** (version 2). Up to 8 of the nearest providers with a figure: those within 50 miles, and always the nearest 3. Plus every provider holding 5% or more of the sub-area's waits. "Fewest long waits" is the lowest exact share among those with 150 or more waits and an address, within 50 miles where any are; providers level on exactly that share are all labelled. "Your nearest" is the nearest listed place with a figure. Version 2 shows no median.
- **Not an NHS trust.** `kind` is "nhs" when the name contains "NHS Trust" or "NHS Foundation Trust", otherwise "independent". That second group is mostly independent companies but includes a few GP practices and community services, so the page says "not an NHS trust", not "independent".
- **Near.** Straight-line distance from the postcode's location, rounded to two decimal places of latitude and longitude, to the provider's main address (ODS, `data/processed/ods/locations.json`). Worked out in the visitor's browser. The postcode is never stored.
- **Checks in the step itself** (it writes nothing unless all pass): providers add up to every row, waits and six weeks or more; every provider matches `data/processed/dm01/dm01.csv`; England's waits, six weeks or more and median match the Monthly Diagnostics Timeseries.

## The other sources the gate checks

| Source | Our England figure | Checked against | Gap allowed |
|---|---|---|---|
| Cancer waiting times | Sum of trusts, all cancers, each standard (FDS, 31D, 62D) | National "Monthly Time Series with Revisions", provider basis, newest publication containing the month | None. The provisional series differs for 2025-26; the revised one matches. |
| A&E | Sum of organisations: attendances, over 4 hours, 12+ hours from decision to admit | The TOTAL row in each monthly CSV | None |
| e-RS slot issues | Sum of providers: slot issues and bookings | The ENGLAND row in each report | None |
| Ambulance | Sum of the 11 trusts: category 1 and 2 incidents | The England row in AmbSYS | None |
| WLMDS | Sum of each monthly provider snapshot | The national weekly figure for the same week **in the same file** | None. Later files revise earlier weeks (by up to about 4%); the gate reports this but doesn't fail. |
| Community services | Sum of providers, all services | The National row in each monthly file | Three services published for England only (adult safeguarding, children's safeguarding, looked after children teams) |
| GP appointments | Sum of practices | NHS England's National Overview **from the publication the month was read from** | None. NHS England later revises national totals (April and May 2024 by about 1%) but never republishes practice-level data; the gate reports this. |
| Population | Sum of council areas | ONS's ENGLAND row | None |
| DM01 | Sum of all rows, each test and the total: waiting and 6+ weeks | NHS England's Monthly Diagnostics Time series | NONC (see above) |
| Winter sitreps: beds | Sum of acute trusts: G&A beds open and occupied, each day | The file's own "ENGLAND (All Acute Trusts)" row | None |
| Winter sitreps: ambulance handovers | Sum of trusts: handovers, over 30 minutes, over 60 minutes, each day | The file's own "ENGLAND (All Trusts)" row | Handovers on the file's "Unknown" row, which belong to no trust |

**How each figure is taken:**
- **Revised files:** every raw file records the address it came from (`_sources.json` in each raw folder). When a publisher posts a revision at a new address, it's downloaded again.
- **GP appointments:** each month is read from the last publication that includes it, two months after the month itself.

## Not yet checked, and why

- **Talking therapies and workforce:** England figures are taken from the publisher's England rows as published; nothing is re-added.
- **Mental health, Friends and Family Test:** no England figure is quoted.
- **Dental:** no monthly England headline is published (NHSBSA's official statistics are annual).
- **Clinical trials:** no published England total exists.

## Research data

- **Recruiting:** ClinicalTrials.gov RECRUITING or ENROLLING_BY_INVITATION; on ISRCTN, today falls between the recruitment start and end dates.
- **A study in an area or at a trust:** it has at least one UK site there. A study counts in every area where it has a site.
- **Matching:** about 63% of English study-sites are matched to a trust, so trust-level counts are minimums.
- **Attribution:** ClinicalTrials.gov with its processing date and our changes stated. "Contains information from the ISRCTN registry, licensed CC BY."

## Areas with missing trusts (added 23 October 2026)

**Missing trusts.** Some trusts send no waiting-list figures for a month. For example, Sheffield Teaching Hospitals has sent none since July 2025, after an electronic patient record go-live. NHS England estimates those trusts for its England headline and lists them in its "Missing data adjustments" file. Its reported figures, and ours, simply don't have their waits.

**England.** Our commissioner-basis totals match NHS England's reported figures, which have the same gap, so they're unaffected. The headline "with estimates" fills the gap.

**Areas (ICBs).** An area with a missing trust has part of its waits missing, so its figures can't be compared fairly.
- `kitchen/sources/rtt.py` downloads NHS England's newest "Missing data adjustments" file every run.
- For every area, treatment and month, it adds two columns to `area_history.csv`:
  - `missing_trusts`: the trusts NHS England estimated
  - `pct_waits_missing`: their share of the area's waits, counted in the month NHS England based its estimate on
- **The rule:** over 2% (`AREA_GAP_LIMIT`), the area has no fair figure that month.
  - The findings leave it out of the area ranking and list it as "no data" with the trust and share.
  - The Lab leaves it out (no value for that month) and says why under the chart.
- Merged trusts aren't counted as missing, because NHS England doesn't estimate them; their waits carry on under the new trust. For example, North Bristol is now part of Bristol NHS Foundation Trust.
- `missing_trusts.json` keeps NHS England's full list for every month.

August 2026: Sheffield, Torbay and South Devon, University Hospitals Plymouth, and Northampton General.
