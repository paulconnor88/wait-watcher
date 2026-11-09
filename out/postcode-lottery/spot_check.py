"""Hand spot-check: two area x department figures recounted straight from the raw files with the csv module,
sharing no code with compute.py or the kitchen (only the published commissioner-to-area list in icb_mapping.json)."""
import csv, json, re
from pathlib import Path

P = Path(__file__).resolve().parents[2]
mapping = json.loads((P / "data/processed/rtt/icb_mapping.json").read_text())["by_commissioner_code"]
def codes_for(area):
    return {c for c, a in mapping.items() if a == area}
def raw(month_label):
    return sorted((P / "data/raw/rtt").glob(f"*RTT-{month_label}*.csv"))[-1]
def weeks(col):
    m = re.match(r"Gt (\d+) To (\d+) Weeks", col) or re.match(r"Gt (\d+) Weeks", col)
    return None if not m else (int(m.group(2)) if m.lastindex == 2 else int(m.group(1)) + 1)

# 1. Essex, mouth and jaw (C_140): waits and share under 18 weeks, August 2026
essex = codes_for("NHS ESSEX INTEGRATED CARE BOARD")
waits = under = 0
with open(raw("August-2026"), newline="") as f:
    for row in csv.DictReader(f):
        if row["RTT Part Description"] == "Incomplete Pathways" and row["Treatment Function Code"] == "C_140" \
                and row["Commissioner Org Code"] in essex:
            for col, v in row.items():
                w = weeks(col)
                if w and v:
                    waits += float(v); under += float(v) if w <= 18 else 0
print(f"Essex mouth and jaw, Aug 2026: {int(waits):,} waits, {under / waits * 100:.1f}% under 18 weeks")

# 2. West Yorkshire, mouth and jaw: people treated (admitted), June to August 2026, and the median week band
wy = codes_for("NHS WEST YORKSHIRE INTEGRATED CARE BOARD")
counts = {}
for label in ("June-2026", "July-2026", "August-2026"):
    with open(raw(label), newline="") as f:
        for row in csv.DictReader(f):
            if row["RTT Part Description"] == "Completed Pathways For Admitted Patients" and row["Treatment Function Code"] == "C_140" \
                    and row["Commissioner Org Code"] in wy:
                for col, v in row.items():
                    w = weeks(col)
                    if w and v:
                        counts[w] = counts.get(w, 0) + float(v)
total = sum(counts.values()); cum = 0
for w in sorted(counts):
    cum += counts[w]
    if cum * 2 >= total:
        print(f"West Yorkshire mouth and jaw, Jun-Aug 2026: {int(total):,} treated, median week band {w}")
        break
