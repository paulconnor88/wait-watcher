"""Figures for Wait Watcher post two: how does your area compare? (August 2026)

Run from the project folder, after kitchen/reconcile.py passes:
    .venv/bin/python out/post-2-areas/compute.py
Writes out/post-2-areas/facts.json.

- Areas: the 36 local NHS areas (ICBs), by the patient's local commissioner mapped to today's ICB
  (kitchen/sources/rtt.py today_icb), on all rows of the RTT Full CSV extract (the standing rule for areas).
  Shares come from exact counts in the raw file, and must equal area_history.csv to one decimal place.
- Missing data: an area is "no data" when hospitals that sent no figures held more than AREA_GAP_LIMIT
  (2%) of its waits (NHS England's Missing data adjustments file, via area_history.csv).
- England: the commissioner basis (NHS England's reported figure), from england_basis.csv.
- Year ago: August 2025 mapped to today's areas; areas that took in part of a split ICB, or had missing
  hospitals then, are marked not comparable.
"""
import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
sys.path.insert(0, str(PROJECT / "kitchen"))
sys.path.insert(0, str(PROJECT / "kitchen" / "sources"))
from make_findings import AREA_GAP_LIMIT, short_icb  # noqa: E402
from rtt import WAITING, band_upper_weeks, raw_csv_for, today_icb  # noqa: E402

NOW, YEAR_AGO = "2026-08", "2025-08"
RTT = PROJECT / "data/processed/rtt"
# Frimley ICB was abolished in March 2026 and its commissioner codes don't map to today's areas
# (kitchen/CHANGELOG-2026-10-phases-3-4.md). Its patients moved to these three, so their August 2025
# figures are missing them (Paul's decision for the August carousel, 22 October 2026).
TOOK_IN_FRIMLEY = ["NHS THAMES VALLEY INTEGRATED CARE BOARD", "NHS SURREY AND SUSSEX INTEGRATED CARE BOARD",
                   "NHS HAMPSHIRE AND ISLE OF WIGHT INTEGRATED CARE BOARD"]


def counts(month, mapping):
    """Waits and waits within 18 weeks for each of today's areas, from the raw file."""
    table = pd.read_csv(raw_csv_for(month), low_memory=False)
    table = table[(table["RTT Part Description"] == WAITING) & (table["Treatment Function Code"] == "C_999")].copy()  # total rows only
    bands = band_upper_weeks(table.columns)
    table[list(bands)] = table[list(bands)].fillna(0)
    table["waits"] = table[list(bands)].sum(axis=1)
    table["within_18"] = table[[c for c, w in bands.items() if w <= 18]].sum(axis=1)
    table["icb"] = today_icb(table, mapping)
    out = table.groupby("icb")[["waits", "within_18"]].sum().astype(int)
    out["pct"] = out.within_18 / out.waits * 100
    return out


def main():
    mapping = json.loads((RTT / "icb_mapping.json").read_text())
    hist = pd.read_csv(RTT / "area_history.csv")
    hist = hist[hist.treatment_function_code == "C_999"]
    now, then = counts(NOW, mapping), counts(YEAR_AGO, mapping)
    h_now = hist[hist.month == NOW].set_index("icb")
    h_then = hist[hist.month == YEAR_AGO].set_index("icb")

    # Our counts must equal the kitchen's area history (built the same way) before anything else.
    for label, ours, kitchen in (("now", now, h_now), ("year ago", then, h_then)):
        for icb, row in ours.iterrows():
            if row.waits != kitchen.loc[icb, "total_patients"] or round(row.pct, 1) != kitchen.loc[icb, "pct_within_18_weeks"]:
                raise SystemExit(f"{label} {icb}: ours {row.waits} {row.pct:.2f}, area_history {kitchen.loc[icb].to_dict()}")

    # The areas that changed shape: an old ICB in the year-ago file that isn't an area today.
    split = [icb for icb in then.index if icb not in now.index and icb != "Unknown"]
    took_in_split = {today for old in split for today in mapping["old_icb_to_today"].get(old, [])}
    if any("FRIMLEY" in old for old in split):
        took_in_split |= set(TOOK_IN_FRIMLEY)

    areas = []
    for icb, row in now.drop(index="Unknown").iterrows():
        gap_now = float(h_now.loc[icb, "pct_waits_missing"])
        gap_then = float(h_then.loc[icb, "pct_waits_missing"]) if icb in h_then.index else None
        missing = h_now.loc[icb, "missing_trusts"]
        year_ago_ok = icb in then.index and icb not in took_in_split and (gap_then or 0) <= AREA_GAP_LIMIT
        areas.append({
            "icb": icb, "name": short_icb(icb).replace("Stoke-On-Trent", "Stoke-on-Trent"),
            "waits": int(row.waits), "within_18": int(row.within_18), "pct": round(row.pct, 2),
            "pct_missing_now": gap_now, "missing_trusts_now": missing if isinstance(missing, str) else "",
            "status": "no data" if gap_now > AREA_GAP_LIMIT else "ok",
            "pct_year_ago": round(then.loc[icb, "pct"], 2) if icb in then.index else None,
            "year_ago_comparable": bool(year_ago_ok),
            "year_ago_note": ("took in part of " + ", ".join(short_icb(o) for o in split) if icb in took_in_split
                              else f"{gap_then}% of waits at hospitals with no figures a year ago" if not year_ago_ok else ""),
        })
    ok = sorted((a for a in areas if a["status"] == "ok"), key=lambda a: -a["pct"])
    no_data = sorted((a for a in areas if a["status"] == "no data"), key=lambda a: -a["pct_missing_now"])

    eng = pd.read_csv(RTT / "england_basis.csv").set_index("month")
    england = {m: {"waits": int(eng.loc[m, "waiting_commissioner_basis"]), "within_18": int(eng.loc[m, "within_18_commissioner_basis"])}
               for m in (NOW, YEAR_AGO)}
    for m in england:
        england[m]["pct"] = round(england[m]["within_18"] / england[m]["waits"] * 100, 2)

    adjust = json.loads((RTT / "missing_trusts.json").read_text())
    facts = {
        "month": NOW, "year_ago": YEAR_AGO, "gap_limit_pct": AREA_GAP_LIMIT,
        "england": england,
        "areas_count": len(areas), "areas_shaded": len(ok), "areas_no_data": len(no_data),
        "ranked": ok, "no_data": no_data,
        "best_three": [a["name"] for a in ok[:3]], "worst_three": [a["name"] for a in ok[-3:]],
        "unknown_area_waits": int(now.loc["Unknown", "waits"]),
        "all_rows_waits": int(now.waits.sum()),
        "split_icbs_year_ago": split, "areas_that_took_in_split": sorted(short_icb(t) for t in took_in_split),
        "missing_trusts_now": adjust.get(NOW, adjust) if isinstance(adjust, dict) else adjust,
    }
    (HERE / "facts.json").write_text(json.dumps(facts, indent=2, default=str))

    print(f"England {NOW}: {england[NOW]['pct']}% ({england[NOW]['within_18']:,} of {england[NOW]['waits']:,}); "
          f"{YEAR_AGO}: {england[YEAR_AGO]['pct']}%")
    print(f"{len(areas)} areas: {len(ok)} shaded, {len(no_data)} no data; unknown-area waits {facts['unknown_area_waits']:,}")
    for i, a in enumerate(ok, 1):
        then_txt = f"{a['pct_year_ago']:.2f}" if a["pct_year_ago"] is not None else "-"
        print(f"{i:2} {a['name']:<52} {a['pct']:6.2f}  year ago {then_txt:>6} {'' if a['year_ago_comparable'] else '(not comparable: ' + a['year_ago_note'] + ')'}")
    print("no data:")
    for a in no_data:
        print(f"   {a['name']:<52} {a['pct']:6.2f}  {a['pct_missing_now']}% of waits at {a['missing_trusts_now']}")


if __name__ == "__main__":
    main()
