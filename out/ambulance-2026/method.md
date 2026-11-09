# Method: ambulance map slides (category 2), 2026

Figures come from `compute.py` and are written to `facts.json`. To re-run, from the project folder:

```
.venv/bin/python kitchen/sources/ambulance.py
.venv/bin/python kitchen/sources/ambulance_areas.py
.venv/bin/python kitchen/reconcile.py
.venv/bin/python out/ambulance-2026/compute.py
```

## Sources

**NHS England, Ambulance Quality Indicators: Ambulance Systems Indicators (AmbSYS).** One CSV holds the series to September 2026 (`AmbSYS-to-Sep-2026`), at https://www.england.nhs.uk/statistics/statistical-work-areas/ambulance-quality-indicators/. Licence: Open Government Licence v3.0.

**ONS Open Geography Portal:**
- Local Authority Districts (May 2026) Boundaries UK BUC
- The LAD25 to region lookup

Licence: Open Government Licence v3.0. The licence page was fetched and printed, and the source is recorded in `kitchen/registry.json`.

## Measure

**Category 2:** emergencies such as heart attacks and strokes. The mean response time is the average minutes from the 999 call to an ambulance arriving.

NHS England works out each month's mean as total response seconds (AmbSYS A30) divided by incidents (A10). Our means over several months do the same: total seconds over total incidents, never an average of monthly averages. So a busy month counts for more than a quiet one, as it does in NHS England's own figures.

- **Now:** July, August and September 2026, the last three published months.
- **This year:** April to September 2026, against April to September 2025. Same months, same season.

## Reconciliation

`kitchen/reconcile.py` passed: 2,864 checks, all exact. For ambulance, it now checks every month from April 2024, for England from the 11 services:
- category 1 incidents
- category 2 incidents
- category 2 total response seconds
- category 2 mean, to the second

September 2026: 1,878 seconds (31.3 minutes), equal to NHS England's published England figure.

## Standards, from NHS England's own documents

- **18 minutes: the standard.** NHS England's *Medium term planning framework: delivering change together 2026/27 to 2028/29* refers to "the 18-minute response to Category 2 ambulance calls standard" and aims for the average to be "18 minutes, with 90% of calls responded to within 40 minutes" by the end of 2028/29. (The NHS Constitution handbook, updated January 2025, doesn't state ambulance response standards, so the slides say "NHS standard", not "NHS Constitution".)
- **25 minutes: the 2026/27 target.** The same framework: "Improve upon 2025/26 standard to reach an average response time of 25 minutes" in 2026/27.
- **30 minutes: an earlier interim aim.** NHS England's *Delivery plan for recovering urgent and emergency care services* (January 2023): "improved ambulance response times for Category 2 incidents to 30 minutes on average over 2023/24". It's not the current target.

## Map

England's 11 ambulance services don't have an official boundary file. Areas are built in `kitchen/sources/ambulance_areas.py` and saved to `kitchen/ambulance_areas.json`. Each of England's 296 council areas goes to the service for its region, with three exceptions:
- **North and North East Lincolnshire** go to East Midlands Ambulance Service. They're in the Yorkshire and the Humber region.
- **The South East region is split three ways:**
  - South East Coast: Kent, Medway, Surrey, East and West Sussex, Brighton and Hove (37 council areas)
  - Isle of Wight (its own service)
  - South Central: Berkshire, Buckinghamshire, Milton Keynes, Oxfordshire, Hampshire, Southampton, Portsmouth

**Approximation:** council boundaries don't follow ambulance service boundaries exactly, so a few border places are shown under a neighbouring service. Scotland, Wales and Northern Ireland have their own ambulance services, which measure response times differently. They're drawn in light grey and not compared.

## Results

| Service | Now (Jul to Sep 2026) | Apr to Sep 2025 | Apr to Sep 2026 | Change |
|---|---|---|---|---|
| South West | 38.0 | 34.9 | 38.4 | slower by 3.5 |
| East of England | 36.8 | 33.4 | 34.2 | slower by 0.8 |
| London | 33.3 | 29.9 | 31.8 | slower by 1.9 |
| East Midlands | 33.2 | 34.1 | 34.0 | faster by 0.2 |
| South East Coast | 30.9 | 28.6 | 28.3 | faster by 0.3 |
| South Central | 30.6 | 28.0 | 32.1 | slower by 4.0 |
| Isle of Wight | 27.6 | 25.8 | 27.7 | slower by 1.8 |
| Yorkshire | 25.6 | 25.8 | 24.8 | faster by 1.0 |
| North West | 23.6 | 24.5 | 24.4 | faster by 0.2 |
| West Midlands | 21.7 | 22.0 | 21.3 | faster by 0.7 |
| North East | 20.5 | 20.7 | 19.5 | faster by 1.1 |
| **England** | **30.0** | **28.5** | **29.4** | **slower by 0.9** |

- None of the 11 services meets the 18-minute standard.
- Three meet this year's 25-minute target now: North East, West Midlands and North West.
- Six services are faster this year and five are slower.

**Close calls:**
- London is third slowest now by 8 seconds over East Midlands (33.32 against 33.18 minutes). Both round to 33.
- London is third most worsened by about 2 seconds over the Isle of Wight (1.88 against 1.84 minutes).

**Small numbers:** the Isle of Wight had 3,578 category 2 incidents in July to September 2026. That's small but well over the 150 minimum.
