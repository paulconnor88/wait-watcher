"""Figures for the Wait Watcher introductory post (three slides).

Run from the project folder (after kitchen/reconcile.py passes):
    .venv/bin/python out/intro-2026/compute.py
Writes out/intro-2026/facts.json.

Sources:
- England, latest month: data/processed/rtt/england_basis.csv (commissioner basis, checked to the unit by
  reconcile.py), re-checked here against NHS England's RTT Overview Timeseries.
- Long run: the RTT Overview Timeseries itself, "% within 18 weeks" (reported, no estimates for missing
  trusts): the same basis as our England figures, every month from January 2015. The "with estimates"
  column is kept alongside to show how much missing trusts move it.
- People waiting: NHS England's estimate in its statistical press notice for the month (unique patients).
- Population: ONS mid-year estimate for England (data/processed/population/local_authority.csv).
"""
import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
sys.path.insert(0, str(PROJECT / "kitchen"))
from common import read_xlsx_rows  # noqa: E402
from reconcile import timeseries_month  # noqa: E402

TIMESERIES = PROJECT / "data/raw/published/RTT-Overview-Timeseries-Including-Estimates-for-Missing-Trusts-Aug26-XLS-139K-vjgRdG.xlsx"
PRESS_NOTICE = {
    "title": "Statistical Press Notice: NHS referral to treatment (RTT) waiting times data, August 2026",
    "published": "8 October 2026",
    "url": "https://www.england.nhs.uk/statistics/wp-content/uploads/sites/2/2026/10/Aug26-RTT-statistical-press-notice-PDF-389K-vjgRdG.pdf",
    "quote": "The number of unique patients is estimated to be around 6.2 million",
    "footnote": "based on the Waiting List Minimum Data Set ratio of unique NHS numbers to pathways on 30 August 2026, 85:100",
}
STANDARD = 92.0


def main():
    rows = read_xlsx_rows(TIMESERIES, "Full Time Series")
    h = rows[11]
    col = {k: h.index(k) for k in ("% within 18 weeks", "% within 18 weeks with estimates for missing data",
                                   "No. within 18 weeks", "No. > 18 weeks", "Total waiting (mil) with estimates for missing data",
                                   "Estimated number of unique patients (mil)")}
    series = {}
    for r in rows[12:]:
        m = timeseries_month(r[2]) if len(r) > max(col.values()) else None
        if m and isinstance(r[col["% within 18 weeks"]], (int, float)):
            series[m] = {"pct_18": round(r[col["% within 18 weeks"]] * 100, 3),
                         "pct_18_with_estimates": round(r[col["% within 18 weeks with estimates for missing data"]] * 100, 3)
                         if isinstance(r[col["% within 18 weeks with estimates for missing data"]], (int, float)) else None,
                         "waiting": int(r[col["No. within 18 weeks"]] + r[col["No. > 18 weeks"]]),
                         "within_18": int(r[col["No. within 18 weeks"]]),
                         "waiting_with_estimates": r[col["Total waiting (mil) with estimates for missing data"]],
                         "unique_patients_estimate": r[col["Estimated number of unique patients (mil)"]]}
    latest = max(series)

    # Latest month: our reconciled commissioner-basis figures must equal the published ones.
    eng = pd.read_csv(PROJECT / "data/processed/rtt/england_basis.csv").set_index("month").loc[latest]
    ours = {"waiting": int(eng.waiting_commissioner_basis), "within_18": int(eng.within_18_commissioner_basis)}
    if ours["waiting"] != series[latest]["waiting"] or ours["within_18"] != series[latest]["within_18"]:
        raise SystemExit(f"{latest}: ours {ours} differ from the published timeseries {series[latest]}")
    pct = ours["within_18"] / ours["waiting"] * 100

    # Long run, January 2015 to now, one basis (reported, no estimates)
    long_run = [{"month": m, **{k: series[m][k] for k in ("pct_18", "pct_18_with_estimates")}}
                for m in sorted(series) if m >= "2015-01"]
    met = [m for m in sorted(series) if series[m]["pct_18"] >= STANDARD]
    met_est = [m for m in sorted(series) if (series[m]["pct_18_with_estimates"] or 0) >= STANDARD]
    gaps = [abs(p["pct_18"] - p["pct_18_with_estimates"]) for p in long_run if p["pct_18_with_estimates"] is not None]

    # People, population
    pop = pd.read_csv(PROJECT / "data/processed/population/local_authority.csv")
    england_pop = int(pop.loc[pop["area_code"] == "E92000001", "population"].iloc[0])
    people_published = 6_200_000                       # "around 6.2 million" (press notice)
    people_timeseries = series[latest]["unique_patients_estimate"]

    facts = {
        "latest_month": latest,
        "basis": "commissioner basis: NHS England's reported figures, no estimates for missing trusts",
        "1_now": {"waiting": ours["waiting"], "within_18": ours["within_18"], "pct_under_18": round(pct, 2),
                  "pct_longer": round(100 - pct, 2),
                  "pct_under_18_with_estimates": series[latest]["pct_18_with_estimates"],
                  "waiting_with_estimates": int(round(series[latest]["waiting_with_estimates"])),
                  "people_estimate_press_notice": PRESS_NOTICE, "people_estimate_timeseries": people_timeseries},
        "2_standard": {"pct": STANDARD, "last_met_reported": met[-1] if met else None,
                       "last_met_with_estimates": met_est[-1] if met_est else None,
                       "pct_at_last_met": series[met[-1]]["pct_18"] if met else None,
                       "first_month_below_after": min(m for m in series if m > met[-1]) if met else None},
        "2_long_run": long_run,
        "2_long_run_note": f"Reported basis throughout; the 'with estimates' series differs by at most {max(gaps):.2f} points in these months.",
        "3_population": {"england_mid_2025": england_pop, "source": "ONS mid-year population estimates, mid-2025",
                         "people_waiting_published": people_published,
                         "one_in_published": round(england_pop / people_published, 2),
                         "one_in_timeseries_estimate": round(england_pop / people_timeseries, 2),
                         "one_in_waits": round(england_pop / ours["waiting"], 2)},
    }
    # Second pass (23 October 2026): the long chart uses the reported series, on which NHS England's own
    # statements say the standard was last met in February 2016 (press notice, February 2016: 92.1 per cent;
    # RTT Annual Report 2018-19, 1.1.2). Breaks in the series, from the timeseries' own footnotes.
    aug25 = series[f"{int(latest[:4]) - 1}{latest[4:]}"]
    facts["2_long_run_basis"] = "reported (no estimates for missing trusts), the same basis as our England figures"
    facts["2_series_breaks"] = [{"month": "2024-02", "note": "Community services no longer counted",
                                 "source": "RTT Overview Timeseries, footnote 11: from Feb-24 data onwards, community service "
                                           "pathways should no longer be reported in RTT datasets"}]
    facts["2_standard"]["last_met"] = facts["2_standard"]["last_met_reported"]
    facts["2_standard"]["last_met_sources"] = [
        "NHS England, Statistical Press Notice, RTT waiting times data, February 2016: 92.1 per cent up to 18 weeks",
        "NHS England, RTT Annual Report 2018-19, 1.1.2: 'with the exception of February 2016, the operational standard "
        "for incomplete pathways has not met been met since November 2015'"]
    facts["2_targets"] = [
        {"label": "Target 2026/27", "pct": 70, "source": "NHS England, Medium Term Planning Framework 2026/27 to 2028/29 "
         "(October 2025): '(to deliver national performance target of 70%)'"},
        {"label": "Target by March 2029", "pct": 92, "source": "NHS England, Reforming elective care for patients "
         "(January 2025): 'we will meet this standard by March 2029'"}]
    facts["1_now"]["change_points_vs_year_ago_with_estimates"] = round(series[latest]["pct_18_with_estimates"] - aug25["pct_18_with_estimates"], 1)
    facts["1_now"]["waiting_with_estimates_million"] = round(series[latest]["waiting_with_estimates"] / 1e6, 1)
    facts["3_population"]["ons_bulletin_rounded"] = 58834800
    (HERE / "facts.json").write_text(json.dumps(facts, indent=2))
    print(json.dumps({k: v for k, v in facts.items() if k not in ("2_long_run",)}, indent=1, default=str)[:3000])
    print("long run:", long_run[0], "...", long_run[-1], len(long_run), "months")
    print("months at or above 92 (reported), last five:", met[-5:])


if __name__ == "__main__":
    main()
