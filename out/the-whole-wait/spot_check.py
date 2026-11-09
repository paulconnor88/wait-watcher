"""The whole wait: two figures recounted by hand from the raw files, with Python's csv and zipfile modules only.
Shares no code with compute.py or analyse.py (no pandas, no kitchen helpers, no mapping file).

A. GP: Coventry and Warwickshire, August 2026, appointments with a GP: share on the same day as booking.
   Area = rows whose SUB_ICB_LOCATION_NAME starts "NHS Coventry and Warwickshire ICB".
B. RTT: Leicester, Leicestershire and Rutland, August 2026, all departments (C_999): people treated (admitted plus
   non-admitted completed pathways), and the typical total wait, interpolated within the weekly band by hand.
   Area = rows whose Commissioner Parent Name is the LLR ICB (it did not change in April 2026).
"""
import csv
import io
import json
import zipfile
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
out = {}

# A
z = zipfile.ZipFile(PROJECT / "data/raw/gpad/Practice_Level_Crosstab_Aug_26.zip")
same = known = 0
with z.open("Practice_Level_Crosstab_Aug_26.csv") as f:
    for row in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig")):
        if row["HCP_TYPE"] != "GP" or not row["SUB_ICB_LOCATION_NAME"].startswith("NHS Coventry and Warwickshire ICB"):
            continue
        n = int(row["COUNT_OF_APPOINTMENTS"])
        if row["TIME_BETWEEN_BOOK_AND_APPT"] == "Unknown / Data Issue":
            continue
        known += n
        if row["TIME_BETWEEN_BOOK_AND_APPT"] == "Same Day":
            same += n
out["A_gp_coventry_warwickshire_aug26"] = {"gp_appointments_known_time": known, "same_day": same,
                                          "pct_same_day": round(same / known * 100, 2)}

# B
path = PROJECT / "data/raw/rtt/20260831-RTT-August-2026-full-extract.csv"
LLR = "NHS LEICESTER, LEICESTERSHIRE AND RUTLAND INTEGRATED CARE BOARD"
PARTS = {"Completed Pathways For Admitted Patients", "Completed Pathways For Non-Admitted Patients"}
bands = None
counts = None
with open(path, newline="", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)
    bands = [c for c in reader.fieldnames if c.startswith("Gt ")]
    counts = [0.0] * len(bands)
    for row in reader:
        if row["Commissioner Parent Name"] != LLR or row["Treatment Function Code"] != "C_999" \
                or row["RTT Part Description"] not in PARTS:
            continue
        for i, b in enumerate(bands):
            counts[i] += float(row[b] or 0)
total = sum(counts)
half, cum = total / 2, 0.0
for i, b in enumerate(bands):
    if cum + counts[i] >= half:
        lo = int(b.split()[1])          # "Gt 12 To 13 Weeks SUM 1" -> 12
        median = lo + (half - cum) / counts[i] * 1
        out["B_rtt_llr_treated_aug26"] = {"treated": int(total), "band": b, "people_before_band": int(cum),
                                          "people_in_band": int(counts[i]), "typical_weeks": round(median, 2)}
        break
    cum += counts[i]

(Path(__file__).resolve().parent / "spot_check.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
