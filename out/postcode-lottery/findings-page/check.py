"""Data check for the findings page: every figure shown, two ways.
1. Every area value in the page equals facts.json (the build asserts this; repeated here from the built HTML).
2. The England row, recounted from the raw August 2025 and 2026 files with the csv module (no shared code).
Run from the project folder: .venv/bin/python -I out/postcode-lottery/findings-page/check.py
"""
import csv, json, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
P = HERE.parents[2]
html = (HERE / "index.html").read_text()
D = json.loads(re.search(r"const D = (\{.*?\});\n", html, re.S).group(1))
F = json.loads((HERE.parent / "facts.json").read_text())
n = 0
for m in ("a_now", "a_then", "b_now", "c_now"):
    assert D["values"][m] == F["values"][m], m
    n += sum(len(v) for v in F["values"][m].values())
print(f"1. area values in the page = facts.json: {n} values, all equal")

def weeks(col):
    m = re.match(r"Gt (\d+) To (\d+) Weeks", col) or re.match(r"Gt (\d+) Weeks", col)
    return None if not m else (int(m.group(2)) if m.lastindex == 2 else int(m.group(1)) + 1)

def england(label):
    f = sorted((P / "data/raw/rtt").glob(f"*RTT-{label}*.csv"))[-1]
    tot, u18, o52 = {}, {}, {}
    with open(f, newline="") as fh:
        for row in csv.DictReader(fh):
            if row["RTT Part Description"] != "Incomplete Pathways" or row["Commissioner Org Code"] == "NONC":
                continue
            d = row["Treatment Function Code"]
            tot[d] = tot.get(d, 0) + float(row["Total All"] or 0)
            for c, v in row.items():
                w = weeks(c)
                if w and v:
                    if w <= 18: u18[d] = u18.get(d, 0) + float(v)
                    if w > 52: o52[d] = o52.get(d, 0) + float(v)
    return tot, u18, o52

t26, u26, o26 = england("August-2026")
t25, u25, _ = england("August-2025")
bad = []
for d, e in D["england"].items():
    a_now, a_then, c_now = round(u26[d] / t26[d] * 100, 1), round(u25[d] / t25[d] * 100, 1), round(o26[d] / t26[d] * 100, 2)
    if (a_now, a_then, c_now) != (e["a_now"], e["a_then"], e["c_now"]):
        bad.append((d, (a_now, a_then, c_now), (e["a_now"], e["a_then"], e["c_now"])))
print(f"2. England row recounted from the raw files: {len(D['england'])} departments x 3 measures, {len(bad)} differences", bad[:3])

# 3. England typical wait for people treated (June to August 2026), recounted the same way: the first weekly band by
#    which half of completed admitted pathways (NONC left out) had been treated
counts = {}
for label in ("June-2026", "July-2026", "August-2026"):
    f = sorted((P / "data/raw/rtt").glob(f"*RTT-{label}*.csv"))[-1]
    with open(f, newline="") as fh:
        for row in csv.DictReader(fh):
            if row["RTT Part Description"] != "Completed Pathways For Admitted Patients" or row["Commissioner Org Code"] == "NONC":
                continue
            c = counts.setdefault(row["Treatment Function Code"], {})
            for col, v in row.items():
                w = weeks(col)
                if w and v:
                    c[w] = c.get(w, 0) + float(v)
bad = []
for d, e in D["england"].items():
    c = counts[d]; total = sum(c.values()); cum = 0
    for w in sorted(c):
        cum += c[w]
        if cum * 2 >= total:
            break
    if w != e["b_now"]:
        bad.append((d, w, e["b_now"]))
print(f"3. England typical treated wait recounted: {len(D['england'])} departments, {len(bad)} differences", bad)
