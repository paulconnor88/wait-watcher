"""Figures for the August 2026 LinkedIn carousel, version 2: trends, seasons and distance from the aim.

Run from the project folder (after kitchen/sources/rtt.py and kitchen/reconcile.py):
    .venv/bin/python out/linkedin-2026-08-v2/compute.py
Writes out/linkedin-2026-08-v2/facts.json.

Sources:
- England, every month: data/processed/rtt/england_basis.csv (commissioner basis, built by rtt.py from
  NHS England's Full CSV files and checked to the unit by reconcile.py against the RTT Overview
  Timeseries). Re-checked here against the published series for every month used.
- Areas and departments, August 2025 and August 2026: out/linkedin-2026-08/facts.json, built by
  out/linkedin-2026-08/compute.py from the raw files and independently recomputed (review/).
"""
import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
sys.path.insert(0, str(PROJECT / "kitchen"))
from common import read_xlsx_rows  # noqa: E402
from reconcile import timeseries_month  # noqa: E402  (reads "* Feb-24" as well as Excel dates)
sys.path.insert(0, str(PROJECT / "kitchen" / "sources"))
from rtt import today_icb  # noqa: E402
from make_findings import raw_file_for, short_icb  # noqa: E402

MISSING_SHARE = 2.0     # % of an area's waits at trusts that sent nothing this month: the area shows "no data"


ADJUSTMENTS = PROJECT / "data/raw/published/Missing-data-adjustments-to-Aug26-XLSX-109K-vjgRdG.xlsx"


def missing_now(areas_now):
    """Trusts NHS England had to estimate for this month because they sent no waiting-list data (its
    "Missing data adjustments" file), and each area's share of waits at them, counted in the month NHS
    England based its estimate on. Catches trusts missing in both Augusts, such as Sheffield Teaching
    Hospitals (nothing since July 2025), which an August-to-August check can't see, and ignores trusts that
    merged and carry on under another code.
    areas_now: {short area name: waits now}. Returns {short area name: [(trust code, base month, share %)]}."""
    rows = read_xlsx_rows(ADJUSTMENTS, "Adjustments")
    head = rows[0]
    i_code, i_est, i_base, i_type = (head.index(k) for k in ("Prov Code", "Estimated month", "Base month", "RTT Type"))
    month = lambda v: timeseries_month(v)
    base = {r[i_code]: month(r[i_base]) for r in rows[1:]
            if len(r) > i_type and r[i_type] == "Incomplete" and month(r[i_est]) == NOW}
    mapping = json.loads((PROJECT / "data/processed/rtt/icb_mapping.json").read_text())
    out = {}
    for base_month in sorted(set(base.values())):
        codes = [c for c, m in base.items() if m == base_month]
        t = pd.read_csv(raw_file_for(base_month), usecols=["Provider Org Code", "Commissioner Org Code", "Commissioner Parent Name",
                                                           "RTT Part Description", "Treatment Function Code", "Total All"], low_memory=False)
        t = t[(t["Provider Org Code"].isin(codes)) & (t["RTT Part Description"] == "Incomplete Pathways")
              & (t["Treatment Function Code"] == "C_999")].copy()
        t["area"] = today_icb(t, mapping).map(short_icb).str.replace("Stoke-On-Trent", "Stoke-on-Trent")
        for (code, area), n in t.groupby(["Provider Org Code", "area"])["Total All"].sum().items():
            if area in areas_now and n > 0:
                out.setdefault(area, []).append((code, base_month, round(n / (areas_now[area] + n) * 100, 1)))
    return out, base

NOW = "2026-08"
AIM = 92.0
PUBLISHED = PROJECT / "data/raw/published/RTT-Overview-Timeseries-Including-Estimates-for-Missing-Trusts-Aug26-XLS-139K-vjgRdG.xlsx"
V1 = json.loads((PROJECT / "out/linkedin-2026-08/facts.json").read_text())


def months_back(month, n):
    y, m = map(int, month.split("-"))
    i = y * 12 + m - 1 - n
    return f"{i // 12}-{i % 12 + 1:02d}"


def published_series():
    rows = read_xlsx_rows(PUBLISHED, "Full Time Series")
    h = rows[11]
    col = {k: h.index(k) for k in ["No. within 18 weeks", "No. > 18 weeks", "No. > 52 weeks",
                                   "No. > 52 weeks with estimates for missing data",
                                   "% within 18 weeks with estimates for missing data"]}
    out = {}
    for r in rows[12:]:
        m = timeseries_month(r[2]) if len(r) > max(col.values()) else None
        if m and isinstance(r[col["No. within 18 weeks"]], (int, float)):
            out[m] = {"waiting": int(r[col["No. within 18 weeks"]] + r[col["No. > 18 weeks"]]),
                      "within_18": int(r[col["No. within 18 weeks"]]), "over_52": int(r[col["No. > 52 weeks"]]),
                      "over_52_est": int(r[col["No. > 52 weeks with estimates for missing data"]]),
                      "pct_18_est": round(r[col["% within 18 weeks with estimates for missing data"]] * 100, 2)}
    return out


def main():
    eng = pd.read_csv(PROJECT / "data/processed/rtt/england_basis.csv").set_index("month")
    pub = published_series()

    def england(m):
        r = eng.loc[m]
        ours = {"waiting": int(r.waiting_commissioner_basis), "within_18": int(r.within_18_commissioner_basis),
                "over_52": int(r.over_52_commissioner_basis)}
        p = pub[m]
        if any(ours[k] != p[k] for k in ours):
            raise SystemExit(f"England {m} doesn't match NHS England: ours {ours}, published {p}")
        return {**ours, "pct_18": round(ours["within_18"] / ours["waiting"] * 100, 2),
                "pct_18_with_estimates": p["pct_18_est"], "over_52_with_estimates": p["over_52_est"]}

    # 2. England over time: the last 24 months
    last24 = [months_back(NOW, k) for k in range(23, -1, -1)]
    trend = [{"month": m, **england(m)} for m in last24]
    first, last = trend[0], trend[-1]
    best = max(trend, key=lambda t: t["pct_18"])
    longer = {"from": first["month"], "pct_from": first["pct_18"], "to": last["month"], "pct_to": last["pct_18"],
              "highest": {"month": best["month"], "pct": best["pct_18"]},
              "aim": AIM, "gap_to_aim_now": round(AIM - last["pct_18"], 2)}

    # 3. Seasonality: waits over 52 weeks, January to August, three years
    season = {}
    for year in (2024, 2025, 2026):
        season[str(year)] = [{"month": f"{year}-{mm:02d}", **{k: england(f"{year}-{mm:02d}")[k] for k in ("over_52", "over_52_with_estimates")}}
                             for mm in range(1, 9)]
    def change(year, a, b, key="over_52"):
        s = {x["month"][5:]: x[key] for x in season[str(year)]}
        return {"from": s[a], "to": s[b], "change": s[b] - s[a], "change_pct": round((s[b] / s[a] - 1) * 100, 1)}
    season_summary = {str(y): {"jan_to_mar": change(y, "01", "03"), "mar_to_aug": change(y, "03", "08"),
                               "mar_to_aug_with_estimates": change(y, "03", "08", "over_52_with_estimates"),
                               "rose_every_month_mar_to_aug": all(season[str(y)][i + 1]["over_52"] > season[str(y)][i]["over_52"] for i in range(2, 7))}
                      for y in (2024, 2025, 2026)}

    # 4. Areas: all 36, now and a year ago, ranked by closeness to the aim now
    areas = []
    for a in V1["3_areas"]["all_ranked"]:
        areas.append({"name": a["name"].replace("Stoke-On-Trent", "Stoke-on-Trent"), "pct_now": a["pct_now"],
                      "pct_year_ago": a["pct_then"], "gap_to_aim": round(AIM - a["pct_now"], 2), "status": "ranked"})
    for a in V1["3_areas"]["excluded"]:
        if "Frimley" in a["reason"]:
            # Complete now; only the year-ago figure is missing the former Frimley patients (Paul, 22 Oct 2026:
            # shade these on the map with a footnote).
            areas.append({"name": a["name"], "pct_now": a["pct_now"], "pct_year_ago": None,
                          "gap_to_aim": round(AIM - a["pct_now"], 2), "status": "now only",
                          "reason": "took in part of the former Frimley area in April 2026, so a year ago isn't comparable"})
        else:
            areas.append({"name": a["name"], "pct_now": None, "pct_year_ago": None, "status": "no data",
                          "reason": a["reason"]})
    # Trusts sending nothing this month (even if they also sent nothing a year ago): areas where they hold
    # more than 2% of waits can't be shown fairly now.
    waits_now = {a["name"].replace("Stoke-On-Trent", "Stoke-on-Trent"): a["waiting_now"]
                 for a in V1["3_areas"]["all_ranked"] + V1["3_areas"]["excluded"]}
    gaps, estimated = missing_now(waits_now)
    for a in areas:
        big = [g for g in gaps.get(a["name"], []) if g[2] > MISSING_SHARE]
        if big and a["status"] != "no data":
            a.update({"pct_now": None, "pct_year_ago": None, "status": "no data",
                      "reason": "no data this month from " + ", ".join(f"{c} ({s}% of its waits; NHS England estimated it from {m})" for c, m, s in big)})
    ranked = sorted([a for a in areas if a["status"] in ("ranked", "now only")], key=lambda a: -a["pct_now"])
    for i, a in enumerate(ranked, 1):
        a["rank_now"] = i

    # 5. Departments: ranked by closeness to the aim now, change alongside
    depts = sorted(({"name": t["name"], "pct_now": t["pct_now"], "pct_year_ago": t["pct_then"],
                     "gap_to_aim": round(AIM - t["pct_now"], 2), "waiting_now": t["waiting_now"]}
                    for t in V1["4_treatments"]["all"]), key=lambda t: -t["pct_now"])
    for i, t in enumerate(depts, 1):
        t["rank_now"] = i

    facts = {
        "month": NOW, "aim": AIM,
        "england_basis": "commissioner basis: NHS England's reported-only figure (all rows except commissioner code NONC)",
        "checked_against": PUBLISHED.name,
        "2_england_24_months": trend, "2_longer_trend": longer,
        "3_season_over_52": season, "3_season_summary": season_summary,
        "4_areas_ranked_by_now": ranked, "4_areas_count": {"shaded": len(ranked), "no_data": sum(a["status"] == "no data" for a in areas)}, "4_areas_no_data": [a for a in areas if a["status"] == "no data"],
        "5_departments_ranked_by_now": depts,
        "4_missing_trusts_by_area": {k: v for k, v in sorted(gaps.items())},
        "4_trusts_estimated_by_nhs_england": estimated,
    }
    (HERE / "facts.json").write_text(json.dumps(facts, indent=2))

    print("24 months, % under 18 weeks:")
    print("  " + "  ".join(f"{t['month'][2:]}:{t['pct_18']:.1f}" for t in trend))
    print("longer:", longer)
    for y in ("2024", "2025", "2026"):
        print(y, [x["over_52"] for x in season[y]], season_summary[y])
    print("areas best:", [(a["name"], a["pct_now"], a["pct_year_ago"]) for a in ranked[:3]])
    print("areas worst:", [(a["name"], a["pct_now"], a["pct_year_ago"]) for a in ranked[-3:]])
    print("no data:", [(a["name"], a["reason"][:60]) for a in facts["4_areas_no_data"]])
    print("depts:", [(t["name"], t["pct_now"], t["pct_year_ago"]) for t in depts])


if __name__ == "__main__":
    main()
