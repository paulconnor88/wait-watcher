"""What changed inside the waiting list, April 2024 to August 2026: the counts behind the findings.

Run from the project folder, after kitchen/reconcile.py passes:
    .venv/bin/python -W ignore out/list-shape-2026/compute.py
Reads the RTT Full CSV extracts (data/raw/rtt) and writes, to out/list-shape-2026/data/:
  england.csv   each month, England, commissioner basis (all rows minus NONC): waits in three bands
                (up to 18 weeks, over 18 to 52, over 52), new waits started (new RTT periods) and
                waits completed (admitted and non-admitted). Stops unless waits, waits up to 18 weeks
                and waits over 52 weeks equal data/processed/rtt/england_basis.csv (reconciled to NHS England).
  provider.csv  each month and hospital trust, all rows: the same bands, new waits and completed waits
  treatment.csv each month and department (treatment function), all rows: the bands
  area.csv      each month and today's local NHS area, all rows: the bands
Only the "C_999" total rows are used for trust, area and England totals, so departments aren't counted twice.
"""
import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
sys.path.insert(0, str(PROJECT / "kitchen" / "sources"))
from rtt import band_upper_weeks, period_to_month, raw_csv_for, today_icb  # noqa: E402

FIRST, LAST = "2024-04", "2026-08"
OUT = HERE / "data"
WAITING, NEW = "Incomplete Pathways", "New RTT Periods - All Patients"
DONE = ["Completed Pathways For Admitted Patients", "Completed Pathways For Non-Admitted Patients"]


def months():
    return [str(p) for p in pd.period_range(FIRST, LAST, freq="M")]


def bands_of(table, upper):
    up_to_18 = [c for c, w in upper.items() if w <= 18]
    to_52 = [c for c, w in upper.items() if 18 < w <= 52]
    over_52 = [c for c, w in upper.items() if w > 52]
    return pd.DataFrame({"waits": table["Total All"], "up_to_18": table[up_to_18].sum(axis=1),
                         "w18_52": table[to_52].sum(axis=1), "over_52": table[over_52].sum(axis=1)})


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    mapping = json.loads((PROJECT / "data/processed/rtt/icb_mapping.json").read_text())
    england, provider, treatment, area = [], [], [], []
    for month in months():
        path = raw_csv_for(month)
        print("  reading", path.name)
        t = pd.read_csv(path, low_memory=False)
        assert set(t["Period"].map(period_to_month)) == {month}, path
        upper = band_upper_weeks(t.columns)
        t[list(upper) + ["Total All"]] = t[list(upper) + ["Total All"]].fillna(0)
        nonc = t["Commissioner Org Code"].eq("NONC")
        total = t["Treatment Function Code"].eq("C_999")
        waiting = t[(t["RTT Part Description"] == WAITING)]

        # England, commissioner basis
        w = waiting[total.loc[waiting.index] & ~nonc.loc[waiting.index]]
        b = bands_of(w, upper).sum()
        new = t[(t["RTT Part Description"] == NEW) & total & ~nonc]["Total All"].sum()
        done = t[t["RTT Part Description"].isin(DONE) & total & ~nonc]["Total All"].sum()
        # Some files carry the band counts but leave "Total All" blank for waits; the bands are the measure.
        b["waits"] = b["up_to_18"] + b["w18_52"] + b["over_52"]
        england.append({"month": month, **b.astype(int).to_dict(), "new_waits": int(new), "completed": int(done)})

        # Trusts (all rows)
        wt = waiting[total.loc[waiting.index]]
        pb = bands_of(wt, upper).assign(provider=wt["Provider Org Code"], name=wt["Provider Org Name"])
        pb = pb.groupby(["provider", "name"], as_index=False)[["up_to_18", "w18_52", "over_52"]].sum()
        nw = t[(t["RTT Part Description"] == NEW) & total].groupby("Provider Org Code")["Total All"].sum()
        dn = t[t["RTT Part Description"].isin(DONE) & total].groupby("Provider Org Code")["Total All"].sum()
        pb["new_waits"] = pb["provider"].map(nw).fillna(0).astype(int)
        pb["completed"] = pb["provider"].map(dn).fillna(0).astype(int)
        provider.append(pb.assign(month=month))

        # Departments (all rows)
        wd = waiting[~total.loc[waiting.index]]
        db = bands_of(wd, upper).assign(code=wd["Treatment Function Code"], name=wd["Treatment Function Name"])
        treatment.append(db.groupby(["code", "name"], as_index=False)[["up_to_18", "w18_52", "over_52"]].sum().assign(month=month))

        # Areas (all rows, today's areas)
        wa = wt.copy()
        wa["area"] = today_icb(wa, mapping)
        ab = bands_of(wa, upper).assign(area=wa["area"])
        area.append(ab.groupby("area", as_index=False)[["up_to_18", "w18_52", "over_52"]].sum().assign(month=month))

    eng = pd.DataFrame(england)
    # Check against the reconciled England figures before writing anything.
    basis = pd.read_csv(PROJECT / "data/processed/rtt/england_basis.csv").set_index("month")
    for _, r in eng.iterrows():
        ref = basis.loc[r["month"]]
        ours = (r["waits"], r["up_to_18"], r["over_52"])
        theirs = (ref["waiting_commissioner_basis"], ref["within_18_commissioner_basis"], ref["over_52_commissioner_basis"])
        if tuple(int(x) for x in ours) != tuple(int(x) for x in theirs):
            raise SystemExit(f"{r['month']}: ours {ours} vs reconciled {theirs}")
    eng.to_csv(OUT / "england.csv", index=False)
    for name, frames in (("provider", provider), ("treatment", treatment), ("area", area)):
        df = pd.concat(frames, ignore_index=True)
        df["waits"] = df["up_to_18"] + df["w18_52"] + df["over_52"]
        df.to_csv(OUT / f"{name}.csv", index=False)
    print(eng.to_string(index=False))
    print("All 29 months match the reconciled England figures (waits, up to 18 weeks, over 52 weeks).")


if __name__ == "__main__":
    main()
