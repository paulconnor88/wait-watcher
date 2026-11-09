"""Derived unreported removals (validation) by provider: start list + new periods - completed - end list.
Also England % within 18 weeks by month from the published series (to see the Feb->Mar 2026 step)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import recompute as rc
import pandas as pd

files = {"2025-08": "20250831-RTT-August-2025-full-extract-revised.csv",
         "2025-09": "20250930-RTT-September-2025-full-extract-revised.csv",
         "2025-10": "20251031-RTT-October-2025-full-extract.csv",
         "2025-11": "20251130-RTT-November-2025-full-extract.csv",
         "2025-12": "20251231-RTT-December-2025-full-extract-revised.csv",
         "2026-01": "20260131-RTT-January-2026-full-extract.csv",
         "2026-02": "20260228-RTT-February-2026-full-extract.csv",
         "2026-03": "20260331-RTT-March-2026-full-extract-revised.csv",
         "2026-04": "20260430-RTT-April-2026-full-extract.csv",
         "2026-05": "20260531-RTT-May-2026-full-extract.csv",
         "2026-06": "20260630-RTT-June-2026-full-extract.csv",
         "2026-07": "20260731-RTT-July-2026-full-extract.csv",
         "2026-08": "20260831-RTT-August-2026-full-extract.csv"}
PROV = ["RXW", "RL1", "RRK", "RM1", "RX1", "RWA"]
rows = {}
for m, f in files.items():
    d = pd.read_csv(rc.RAW / f, usecols=["Provider Org Code", "RTT Part Description", "Treatment Function Code", "Total All"], low_memory=False)
    d = d[d["Treatment Function Code"] == "C_999"]
    d["Total All"] = pd.to_numeric(d["Total All"], errors="coerce").fillna(0)
    g = d.groupby(["Provider Org Code", "RTT Part Description"])["Total All"].sum().unstack(fill_value=0)
    eng = d.groupby("RTT Part Description")["Total All"].sum()
    g.loc["ENGLAND"] = eng
    rows[m] = g
ms = list(files)
res = {}
for p in PROV + ["ENGLAND"]:
    rem = 0; start = rows[ms[0]].loc[p, "Incomplete Pathways"]; per = []
    for m0, m1 in zip(ms, ms[1:]):
        a, b = rows[m0], rows[m1]
        r = (a.loc[p, "Incomplete Pathways"] + b.loc[p, "New RTT Periods - All Patients"]
             - b.loc[p, "Completed Pathways For Admitted Patients"] - b.loc[p, "Completed Pathways For Non-Admitted Patients"]
             - b.loc[p, "Incomplete Pathways"])
        per.append(int(r)); rem += r
    res[p] = {"start_list": int(start), "derived_removals_12m": int(rem), "as_pct_of_start_list": round(100 * rem / start, 1), "by_month": dict(zip(ms[1:], per))}
for p, v in res.items():
    print(p, v)

pub = rc.published()
print({m: round(100 * float(v["pct_18"]), 2) for m, v in pub.items() if "2025-06" <= m <= "2026-08"})
