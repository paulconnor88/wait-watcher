# Method: flow view (level one)

## Sources

| What | File | Licence |
|---|---|---|
| Referrals in (New RTT Periods, Part_3), completed admitted (Part_1A), completed non-admitted (Part_1B), incomplete (Part_2), by provider × commissioner × department × month | RTT Full CSV extracts, March 2024 to August 2026, revised versions where NHS England republished (`data/raw/rtt`) | Open Government Licence v3.0 |
| England totals to reconcile against | NHS England, RTT Overview Timeseries (August 2026 edition), unadjusted columns | Open Government Licence v3.0 |
| Commissioner → today's area | `data/processed/rtt/icb_mapping.json` | built from the RTT files |
| Missing-data share by area | `data/processed/rtt/area_history.csv` | kitchen |
| Providers to check before using | `data/processed/findings-2026-08.json` | kitchen |

New RTT Periods come from the same files the kitchen already ingests. The registry has a new entry, `rtt_new_periods`; the coverage summary is in `coverage.txt`.

## Code

- `compute.py`: reads 30 raw files, writes `data/flow_long.csv`, `england.csv`, `area.csv` and `provider.csv`. It stops unless England matches NHS England every month: 150 of 150 checks (`data/reconcile.csv`).
- `analyse.py`: the five questions; writes `facts.json`.
- `spot_check.py`: Essex mouth and jaw, and Gloucestershire Hospitals all departments, August 2026, recounted with the csv module. Both match.

## Definitions

| Measure | Definition |
|---|---|
| Referrals in | New RTT periods (clock starts) in the month. |
| Seen or treated (spec: "people treated") | Completed admitted plus completed non-admitted pathways. Non-admitted includes clock stops without treatment. |
| People waiting | Incomplete pathways at month end (waits, not people). |
| Change in the list | People waiting this month minus last month. |
| Other removals | Last month's list + referrals in − seen or treated − this month's list. This is NHS England's "derived unreported removals". |
| Months to clear | People waiting ÷ the average seen or treated over the latest three months, "at today's rate of treatment". It's a ratio, not a forecast or a wait. |
| Share under 18 weeks | Incomplete pathways of 18 weeks or less ÷ all incomplete. |

## Bases and exclusions

- **England:** commissioner basis (NONC left out), as NHS England publishes.
- **Areas:**
  - Today's 36 areas, by where patients live. NONC and "Unknown" are left out.
  - Frimley stops in March 2026, and the three areas that took it in are left out of 12-month comparisons.
  - An area is left out of 12-month comparisons if hospitals that sent no figures held over 2% of its waits in any month in the window.
- **Providers:**
  - All rows.
  - The kitchen's "check before using" providers and the four trusts with missing months are left out.
  - Fewer than 1,000 waiting, or fewer than 150 seen or treated in three months: "too few to report".

## Known limits

- **Other removals mix several things:** validation, patient choice, moves, deaths, transfers and recording practice. The RTT files can't separate them; the WLMDS can, partly.
- **Transfers:** at provider and area level, transfers between hospitals can add starts without stops, or stops without starts.
- **Capacity isn't published.** Nothing here says why a list changed.
