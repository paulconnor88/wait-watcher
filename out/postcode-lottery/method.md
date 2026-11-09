# Method: postcode lottery by hospital department (August 2026)

## Sources

| What | File | Where from |
|---|---|---|
| Waiting list and treatments by provider × commissioner × department, weekly bands | RTT Full CSV extracts, July 2024 to August 2026 (`data/raw/rtt/*-full-extract*.csv`; March 2026 and other revised months as NHS England republished them) | NHS England, Referral to Treatment waiting times; addresses in `data/raw/rtt/_sources.json` |
| Waiting list by today's area × department × month, with missing-hospital shares | `data/processed/rtt/area_history.csv` (kitchen, `kitchen/sources/rtt.py`) | built from the same files |
| Hospitals that sent no figures | NHS England, Missing data adjustments (via `area_history.csv`, `missing_trusts.json`) | NHS England |
| Commissioner → today's area | `data/processed/rtt/icb_mapping.json` | built from the RTT files |
| Area boundaries (for neighbours) | `data/raw/icb_boundaries/icb_2026_bsc.geojson` | ONS, Integrated Care Boards (April 2026) Boundaries EN BSC, Open Government Licence |
| Provider flags ("check before using") | `data/processed/findings-2026-08.json` | kitchen `make_findings.py` |

## Code

- `compute.py`: reads 26 raw files and writes `data/admitted_area.csv`, `data/admitted_provider.csv`, `data/waiting_provider.csv` and `data/waiting_area_check.csv`. It stops unless every area × department waiting figure for August 2026 matches `area_history.csv` (827 of 827 match).
- `analyse.py`: the three measures, gaps, top five, neighbours, same places, 24-month persistence and the provider-level check. Writes `facts.json`.
- `spot_check.py`: two figures recounted with Python's csv module from the raw files, sharing no code with the pipeline.
- `draw.py`: the v1 charts (`charts/`), with alt text in `charts/alt-text.md`.

## Definitions

- **Where you live:** the patient's local commissioner, mapped to today's 36 areas (ICBs). NONC (patients not commissioned in England) and waits with no area (161,221 in August 2026, mostly NHS England specialised commissioning) are left out.
- **Department:** NHS England's treatment function. The 18 named ones are used; the five "other" groups (X02 to X06) are left out because they mix many treatments. Plain names are shown with NHS names in `facts.json`.
- **a) Share under 18 weeks:** waits still on the list that had lasted 18 weeks or less, divided by all waits, at the end of the month (August 2026; August 2025).
- **b) Typical total wait for people treated with an operation or procedure:** completed admitted pathways, June to August 2026 combined. It's the first weekly band by which half had been treated (the kitchen's method). It's whole weeks, rounded up to the band, and covers only the people treated.
- **c) Share over 52 weeks:** waits still on the list that had lasted over 52 weeks, divided by all waits, August 2026.
- **Small numbers:** at least 1,000 waits for a) and c), and at least 150 treated over the three months for b). A department needs at least 10 eligible areas to be ranked.
- **No data:** an area × department is left out of any month in which hospitals that sent no figures held more than 2% of its waits (`AREA_GAP_LIMIT`). For b), all three months must pass.
- **Frimley:** the three areas that took in the former Frimley area are left out of every month before April 2026.
- **Gap:** the best area minus the worst area, in the measure's units. For b) it's also shown in months (weeks ÷ 52/12).
- **Neighbours:** areas whose ONS boundaries share at least two points (82 pairs).
- **Persistence:** each department's gap every month from September 2024 to August 2026 (b on a rolling three months). A "blip" is a latest gap more than 1.5 times its 24-month median, or fewer than 12 months in the top five.
- **Provider check:** the same measures by provider. Leaves out the 66 "check before using" providers and the four trusts with missing months. Same small-number rules.

## Checks

- `kitchen/reconcile.py`: 2,864 checks, all exact (28 October 2026).
- Area totals: 7,027,992 (36 areas) + 161,221 (no area) = 7,189,213 = all rows. The commissioner basis 7,158,164 = all rows − NONC 31,049.
- Hand spot-checks (`spot_check.py`): Essex mouth and jaw, August 2026: 10,146 waits, 39.9% under 18 weeks (pipeline 39.9, area_history 10,146). West Yorkshire mouth and jaw, June to August 2026: 2,242 treated, typical wait band 11 weeks (pipeline 11 and 2,242).
