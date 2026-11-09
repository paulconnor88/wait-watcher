"""Hand spot-check: two flow figures recounted straight from the raw August 2026 file with the csv module, sharing no
code with compute.py (only the published commissioner-to-area list in icb_mapping.json)."""
import csv, json
from pathlib import Path

P = Path(__file__).resolve().parents[2]
mapping = json.loads((P / "data/processed/rtt/icb_mapping.json").read_text())["by_commissioner_code"]
essex = {c for c, a in mapping.items() if a == "NHS ESSEX INTEGRATED CARE BOARD"}
raw = sorted((P / "data/raw/rtt").glob("*RTT-August-2026*.csv"))[-1]
parts = {"New RTT Periods - All Patients": "referrals_in", "Completed Pathways For Admitted Patients": "treated_adm",
         "Completed Pathways For Non-Admitted Patients": "treated_non", "Incomplete Pathways": "waiting"}
a, t = {}, {}
with open(raw, newline="") as f:
    for row in csv.DictReader(f):
        k = parts.get(row["RTT Part Description"])
        if not k:
            continue
        v = float(row["Total All"] or 0)
        if row["Treatment Function Code"] == "C_140" and row["Commissioner Org Code"] in essex:
            a[k] = a.get(k, 0) + v
        if row["Treatment Function Code"] == "C_999" and row["Provider Org Code"] == "RTE":
            t[k] = t.get(k, 0) + v
print("Essex, mouth and jaw, Aug 2026:", {k: int(v) for k, v in a.items()})
print("Gloucestershire Hospitals (RTE), all departments, Aug 2026:", {k: int(v) for k, v in t.items()})
