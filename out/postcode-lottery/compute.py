"""Postcode lottery: the band counts behind the three measures, by area and department (and by provider for the check).

Run from the project folder, after kitchen/reconcile.py passes:
    .venv/bin/python -W ignore out/postcode-lottery/compute.py
Reads the RTT Full CSV extracts (data/raw/rtt), July 2024 to August 2026, and writes to out/postcode-lottery/data/:
  admitted_area.csv     each month x today's local NHS area x department: weekly-band counts of completed admitted
                        pathways (people treated with an operation or procedure), commissioner basis (NONC left out)
  admitted_provider.csv the same by provider, June to August 2026 only (the robustness check)
  waiting_provider.csv  waits by provider x department, August 2026 and August 2025: total, up to 18 weeks, over 52
  waiting_area_check.csv waits by area x department, August 2026, recounted here from the raw file (to check
                        against the kitchen's area_history.csv)
Waiting-list measures by area come from the kitchen's data/processed/rtt/area_history.csv (same raw files, same
mapping to today's areas); this script recounts the latest month and stops if they differ.
"""
import json
import re
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
sys.path.insert(0, str(PROJECT / "kitchen" / "sources"))
from rtt import band_upper_weeks, raw_csv_for, today_icb  # noqa: E402

OUT = HERE / "data"
ADMITTED, WAITING = "Completed Pathways For Admitted Patients", "Incomplete Pathways"
FIRST, LAST = "2024-07", "2026-08"
PROVIDER_MONTHS = {"2026-06", "2026-07", "2026-08"}
WAITING_MONTHS = {"2025-08", "2026-08"}


def band_cols(columns):
    upper = band_upper_weeks(columns)
    return list(upper), upper


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    mapping = json.loads((PROJECT / "data/processed/rtt/icb_mapping.json").read_text())
    adm_area, adm_prov, wait_prov, wait_area = [], [], [], []
    for month in [str(p) for p in pd.period_range(FIRST, LAST, freq="M")]:
        path = raw_csv_for(month)
        print("  reading", path.name)
        t = pd.read_csv(path, low_memory=False)
        bands, upper = band_cols(t.columns)
        t[bands] = t[bands].fillna(0)
        dept = t["Treatment Function Code"] != "C_999"          # department rows only (C_999 is their total)
        a = t[(t["RTT Part Description"] == ADMITTED) & dept].copy()
        a["area"] = today_icb(a, mapping)
        a = a[a["Commissioner Org Code"] != "NONC"]
        g = a.groupby(["area", "Treatment Function Code"], as_index=False)[bands].sum()
        adm_area.append(g.assign(month=month))
        if month in PROVIDER_MONTHS:
            gp = a.groupby(["Provider Org Code", "Provider Org Name", "Treatment Function Code"], as_index=False)[bands].sum()
            adm_prov.append(gp.assign(month=month))
        if month in WAITING_MONTHS:
            w = t[(t["RTT Part Description"] == WAITING) & dept].copy()
            w["waits"] = w[bands].sum(axis=1)
            w["up_to_18"] = w[[b for b in bands if upper[b] <= 18]].sum(axis=1)
            w["over_52"] = w[[b for b in bands if upper[b] > 52]].sum(axis=1)
            wait_prov.append(w.groupby(["Provider Org Code", "Provider Org Name", "Treatment Function Code"], as_index=False)
                             [["waits", "up_to_18", "over_52"]].sum().assign(month=month))
            if month == LAST:
                w["area"] = today_icb(w, mapping)
                wait_area.append(w[w["Commissioner Org Code"] != "NONC"].groupby(["area", "Treatment Function Code"], as_index=False)
                                 [["waits", "up_to_18", "over_52"]].sum())
    pd.concat(adm_area).to_csv(OUT / "admitted_area.csv", index=False)
    pd.concat(adm_prov).to_csv(OUT / "admitted_provider.csv", index=False)
    pd.concat(wait_prov).to_csv(OUT / "waiting_provider.csv", index=False)
    wa = pd.concat(wait_area)
    wa.to_csv(OUT / "waiting_area_check.csv", index=False)

    # Our recount of August 2026 waits by area x department must equal the kitchen's area history (all rows of each
    # area; the kitchen's "Unknown" holds NONC and unmapped rows, which are left out of the area analysis anyway).
    hist = pd.read_csv(PROJECT / "data/processed/rtt/area_history.csv")
    hist = hist[(hist.month == LAST) & (hist.treatment_function_code != "C_999") & (hist.icb != "Unknown")]
    h = hist.set_index(["icb", "treatment_function_code"])
    bad = []
    for r in wa[wa.area != "Unknown"].itertuples():
        k = (r.area, r._2)
        if k in h.index:
            pct = round(r.up_to_18 / r.waits * 100, 1) if r.waits else None
            if r.waits != h.loc[k, "total_patients"] or (pct is not None and pct != h.loc[k, "pct_within_18_weeks"]) \
                    or r.over_52 != h.loc[k, "over_52_weeks"]:
                bad.append((k, r.waits, h.loc[k, "total_patients"]))
    if bad:
        raise SystemExit(f"{len(bad)} area x department figures differ from area_history.csv, e.g. {bad[:3]}")
    print("August 2026 waits by area x department match area_history.csv:", len(wa[wa.area != "Unknown"]), "rows")


if __name__ == "__main__":
    main()
