"""Flow view (level one): referrals in, people treated and people waiting, every month, by department, area and provider.

Run from the project folder, after kitchen/reconcile.py passes:
    .venv/bin/python -W ignore out/flow-view/compute.py
Reads the RTT Full CSV extracts (data/raw/rtt), March 2024 to August 2026 (March 2024 only as the starting list for
April 2024), and writes to out/flow-view/data/:
  flow_long.csv   month x provider x today's local area x department x measure: the building block
  england.csv     month x department (C_999 = all departments), commissioner basis (NONC left out)
  area.csv        month x today's area x department, commissioner basis
  provider.csv    month x provider x department, all rows (providers report everyone they treat)
  reconcile.csv   England, every month, against NHS England's RTT Overview Timeseries (unadjusted columns)
It stops unless every England total matches the published figure exactly.

Measures (RTT Part):
  referrals_in   Part_3, New RTT Periods - All Patients (clock starts in the month)
  treated_adm    Part_1A, Completed Pathways For Admitted Patients
  treated_non    Part_1B, Completed Pathways For Non-Admitted Patients
  waiting        Part_2, Incomplete Pathways at month end; with waiting_u18 (18 weeks or less) and waiting_o52
"""
import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
sys.path.insert(0, str(PROJECT / "kitchen" / "sources"))
sys.path.insert(0, str(PROJECT / "kitchen"))
from rtt import band_upper_weeks, raw_csv_for, today_icb  # noqa: E402

OUT = HERE / "data"
FIRST, LAST = "2024-03", "2026-08"
PART = {"Part_3": "referrals_in", "Part_1A": "treated_adm", "Part_1B": "treated_non", "Part_2": "waiting"}
TIMESERIES = PROJECT / "data/raw/rtt_overview/RTT-Overview-Timeseries-Aug26.xlsx"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    mapping = json.loads((PROJECT / "data/processed/rtt/icb_mapping.json").read_text())
    frames = []
    for month in [str(p) for p in pd.period_range(FIRST, LAST, freq="M")]:
        path = raw_csv_for(month)
        print("  reading", path.name)
        t = pd.read_csv(path, low_memory=False)
        t = t[t["RTT Part Type"].isin(PART)]
        upper = band_upper_weeks(t.columns)
        bands = list(upper)
        t[bands] = t[bands].fillna(0)
        t["value"] = t["Total All"].fillna(0)
        t["u18"] = t[[b for b in bands if upper[b] <= 18]].sum(axis=1)
        t["o52"] = t[[b for b in bands if upper[b] > 52]].sum(axis=1)
        t["area"] = today_icb(t, mapping)
        t["nonc"] = t["Commissioner Org Code"] == "NONC"
        g = t.groupby(["Provider Org Code", "Provider Org Name", "area", "nonc", "Treatment Function Code", "RTT Part Type"],
                      as_index=False)[["value", "u18", "o52"]].sum()
        frames.append(g.assign(month=month))
    long = pd.concat(frames)
    long["measure"] = long["RTT Part Type"].map(PART)
    long = long.rename(columns={"Provider Org Code": "provider", "Provider Org Name": "provider_name", "Treatment Function Code": "dept"})
    long.drop(columns="RTT Part Type").to_csv(OUT / "flow_long.csv", index=False)

    def wide(df, keys):
        v = df.pivot_table(index=keys, columns="measure", values="value", aggfunc="sum", fill_value=0)
        w = df[df.measure == "waiting"].groupby(keys)[["u18", "o52"]].sum().rename(columns={"u18": "waiting_u18", "o52": "waiting_o52"})
        out = v.join(w, how="left").fillna(0).reset_index()
        out["treated"] = out.treated_adm + out.treated_non
        return out

    comm = long[~long.nonc]
    wide(comm, ["month", "dept"]).to_csv(OUT / "england.csv", index=False)
    wide(comm, ["month", "area", "dept"]).to_csv(OUT / "area.csv", index=False)
    wide(long, ["month", "provider", "provider_name", "dept"]).to_csv(OUT / "provider.csv", index=False)

    # Reconcile England (all departments, commissioner basis) against the published timeseries, unadjusted columns
    import reconcile as R
    rows = R.read_xlsx_rows(TIMESERIES, "Full Time Series")
    h = rows[11]
    col = {"waiting_within": h.index("No. within 18 weeks"), "waiting_over": h.index("No. > 18 weeks"),
           "treated_adm": 29, "treated_non": 35, "referrals_in": 37}
    assert str(rows[10][25]).startswith("Completed admitted") and str(rows[10][31]).startswith("Completed non-admitted") \
        and str(rows[10][37]).startswith("New RTT periods") and str(h[29]).startswith("No. of pathways (all)") \
        and str(h[37]).startswith("No. of new RTT periods")
    pub = {}
    for r in rows[12:]:
        m = R.timeseries_month(r[2]) if len(r) > 37 else None
        if m and isinstance(r[col["referrals_in"]], (int, float)):
            pub[m] = {"waiting": r[col["waiting_within"]] + r[col["waiting_over"]], "waiting_u18": r[col["waiting_within"]],
                      "treated_adm": r[col["treated_adm"]], "treated_non": r[col["treated_non"]], "referrals_in": r[col["referrals_in"]]}
    eng = pd.read_csv(OUT / "england.csv")
    eng = eng[eng.dept == "C_999"].set_index("month")
    rec = []
    for m, r in eng.iterrows():
        for k in ("referrals_in", "treated_adm", "treated_non", "waiting", "waiting_u18"):
            p = pub.get(m, {}).get(k)
            rec.append({"month": m, "measure": k, "ours": int(r[k]), "published": None if p is None else int(p),
                        "match": p is not None and int(r[k]) == int(p)})
    rec = pd.DataFrame(rec)
    rec.to_csv(OUT / "reconcile.csv", index=False)
    print(f"England reconciliation: {int(rec.match.sum())} of {len(rec)} exact")
    if not rec.match.all():
        print(rec[~rec.match].to_string())
        raise SystemExit("England totals do not match NHS England's published figures")


if __name__ == "__main__":
    main()
