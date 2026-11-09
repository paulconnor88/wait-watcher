"""Figures for the ambulance slides (version 2): category 2 mean response time by ambulance service.

Run from the project folder (after kitchen/sources/ambulance.py and kitchen/reconcile.py):
    .venv/bin/python out/ambulance-2026-v2/compute.py
Writes out/ambulance-2026-v2/facts.json.

Means over several months are worked out as NHS England does for one month: total response
seconds divided by incidents (AmbSYS A30 / A10), never an average of monthly averages.
"""
import json
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
STANDARD, TARGET_2026_27, AIM_2023_24 = 18, 25, 30

SHORT = {"R1F": "Isle of Wight", "RRU": "London", "RX6": "North East", "RX7": "North West", "RX8": "Yorkshire",
         "RX9": "East Midlands", "RYA": "West Midlands", "RYC": "East of England", "RYD": "South East Coast",
         "RYE": "South Central", "RYF": "South West"}


def months_between(first, last):
    out, (y, m) = [], map(int, first.split("-"))
    while f"{y}-{m:02d}" <= last:
        out.append(f"{y}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def one(x):
    """One decimal place, half up (shown on the slides)."""
    return float(Decimal(str(x)).quantize(Decimal("0.1"), ROUND_HALF_UP))


def mean_minutes(rows):
    """Total seconds over incidents, in minutes."""
    return rows["cat2_total_seconds"].sum() / rows["cat2_incidents"].sum() / 60


def main():
    t = pd.read_csv(PROJECT / "data/processed/ambulance/response_month.csv")
    latest = t["month"].max()
    y, m = map(int, latest.split("-"))
    now_months = months_between(f"{y}-{m - 2:02d}" if m > 2 else f"{y - 1}-{m + 10:02d}", latest)
    this_year = months_between(f"{y}-04", latest)
    last_year = [f"{int(x[:4]) - 1}{x[4:]}" for x in this_year]
    trusts = t[t["level"] == "Trust"]
    england = t[t["level"] == "England"]

    # Every month used must be complete: all 11 services, no blanks.
    for months in (now_months, this_year, last_year):
        sub = trusts[trusts["month"].isin(months)]
        if len(sub) != 11 * len(months) or sub[["cat2_total_seconds", "cat2_incidents"]].isna().any().any():
            raise SystemExit(f"incomplete months in {months}")

    services = []
    for code, g in trusts.groupby("org_code"):
        now = g[g["month"].isin(now_months)]
        ty, ly = g[g["month"].isin(this_year)], g[g["month"].isin(last_year)]
        services.append({"code": code, "name": SHORT[code], "full_name": g["org_name"].iloc[-1].title(),
                         "now_minutes": round(mean_minutes(now), 2),
                         "now_incidents": int(now["cat2_incidents"].sum()),
                         "this_year_minutes": round(mean_minutes(ty), 2),
                         "last_year_minutes": round(mean_minutes(ly), 2),
                         "change_minutes": round(mean_minutes(ty) - mean_minutes(ly), 2),
                         "monthly_now": {r.month: round(r.cat2_mean_seconds / 60, 1) for r in now.itertuples()}})
    for s_ in services:
        s_["now_shown"] = one(s_["now_minutes"])
        s_["last_year_shown"], s_["this_year_shown"] = one(s_["last_year_minutes"]), one(s_["this_year_minutes"])
        s_["change_shown"] = round(s_["this_year_shown"] - s_["last_year_shown"], 1)
    by_now = sorted(services, key=lambda s: -s["now_minutes"])
    by_change = sorted(services, key=lambda s: s["change_minutes"])        # most improved first
    worsened = [s for s in services if s["change_minutes"] > 0]

    # England, same method, from the 11 services (reconciled to the second each month by reconcile.py)
    eng_rows = trusts.groupby("month")[["cat2_total_seconds", "cat2_incidents"]].sum().reset_index()
    eng = {"now_minutes": round(mean_minutes(eng_rows[eng_rows["month"].isin(now_months)]), 2),
           "this_year_minutes": round(mean_minutes(eng_rows[eng_rows["month"].isin(this_year)]), 2),
           "last_year_minutes": round(mean_minutes(eng_rows[eng_rows["month"].isin(last_year)]), 2),
           "published_monthly_minutes": {r.month: round(r.cat2_mean_seconds / 60, 1)
                                         for r in england[england["month"].isin(now_months)].itertuples()}}

    facts = {
        "latest_month": latest, "now_months": now_months, "this_year_months": this_year, "last_year_months": last_year,
        "standard_minutes": STANDARD, "target_2026_27_minutes": TARGET_2026_27, "aim_2023_24_minutes": AIM_2023_24,
        "england": eng,
        "services": services,
        "1_longest_now": by_now[:3], "2_shortest_now": by_now[-3:][::-1],
        "3_most_improved": by_change[:3], "4_least_improved": by_change[-3:][::-1],
        "meeting_standard_now": [s["name"] for s in services if s["now_minutes"] <= STANDARD],
        "meeting_2026_27_target_now": [s["name"] for s in services if s["now_minutes"] <= TARGET_2026_27],
        "worsened": [s["name"] for s in worsened],
    }
    (HERE / "facts.json").write_text(json.dumps(facts, indent=2))

    print("now:", now_months, "| this year:", this_year[0], "-", this_year[-1], "vs", last_year[0], "-", last_year[-1])
    print("England now", eng["now_minutes"], "this year", eng["this_year_minutes"], "last year", eng["last_year_minutes"],
          "published monthly", eng["published_monthly_minutes"])
    for s in by_now:
        print(f"  {s['name']:17} now {s['now_minutes']:5.1f}  this yr {s['this_year_minutes']:5.1f}  last yr "
              f"{s['last_year_minutes']:5.1f}  change {s['change_minutes']:+5.1f}  incidents(3m) {s['now_incidents']:,}")
    print("meeting 18:", facts["meeting_standard_now"], "| meeting 25:", facts["meeting_2026_27_target_now"],
          "| worsened:", facts["worsened"])


if __name__ == "__main__":
    main()
