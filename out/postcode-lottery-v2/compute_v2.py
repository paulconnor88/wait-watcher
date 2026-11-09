"""Postcode lottery v2: the provider x area split of the waiting list (who holds each area's waits).

Run from the project folder, after kitchen/reconcile.py passes and out/postcode-lottery/compute.py has run:
    PYTHONPATH=.venv/lib/python3.9/site-packages /usr/bin/python3 -W ignore out/postcode-lottery-v2/compute_v2.py
Reads the RTT Full CSV extracts for August 2026 and August 2025 (data/raw/rtt) and writes
out/postcode-lottery-v2/data/provider_area_waits.csv: month x provider x today's area x department (C_999 included,
which is all departments combined) with waits, up to 18 weeks and over 52 weeks. Commissioner basis: NONC left out.

Used for: the number of trusts serving each area, the independent providers' share of each area's waits, the
apportioning of each trust's doctors to areas (by the trust's commissioner mix), and the "is it one trust?" checks.
Stops unless every area's August 2026 all-department total equals the kitchen's area_history.csv.
"""
import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
sys.path.insert(0, str(PROJECT / "kitchen" / "sources"))
from rtt import band_upper_weeks, raw_csv_for, today_icb  # noqa: E402

WAITING = "Incomplete Pathways"
MONTHS = ["2025-08", "2026-08"]


def main():
    mapping = json.loads((PROJECT / "data/processed/rtt/icb_mapping.json").read_text())
    out = []
    for month in MONTHS:
        path = raw_csv_for(month)
        print("  reading", path.name)
        t = pd.read_csv(path, low_memory=False)
        upper = band_upper_weeks(t.columns)
        bands = list(upper)
        t[bands] = t[bands].fillna(0)
        w = t[(t["RTT Part Description"] == WAITING) & (t["Commissioner Org Code"] != "NONC")].copy()
        w["area"] = today_icb(w, mapping)
        w["waits"] = w[bands].sum(axis=1)
        w["up_to_18"] = w[[b for b in bands if upper[b] <= 18]].sum(axis=1)
        w["over_52"] = w[[b for b in bands if upper[b] > 52]].sum(axis=1)
        g = w.groupby(["Provider Org Code", "Provider Org Name", "area", "Treatment Function Code"], as_index=False)[
            ["waits", "up_to_18", "over_52"]].sum()
        out.append(g.assign(month=month))
    df = pd.concat(out)
    df.to_csv(HERE / "data" / "provider_area_waits.csv", index=False)

    hist = pd.read_csv(PROJECT / "data/processed/rtt/area_history.csv")
    h = hist[(hist.month == "2026-08") & (hist.treatment_function_code == "C_999") & (hist.icb != "Unknown")] \
        .set_index("icb").total_patients
    ours = df[(df.month == "2026-08") & (df["Treatment Function Code"] == "C_999")].groupby("area").waits.sum()
    bad = [(a, ours.get(a), v) for a, v in h.items() if ours.get(a) != v]
    if bad:
        raise SystemExit(f"area totals differ from area_history.csv: {bad[:5]}")
    print(f"August 2026 all-department waits by area match area_history.csv: {len(h)} areas, "
          f"{int(ours[h.index].sum()):,} waits")


if __name__ == "__main__":
    main()
