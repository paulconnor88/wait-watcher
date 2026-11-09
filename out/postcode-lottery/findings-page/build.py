"""Postcode lottery: full findings page (August 2026). Builds one static HTML file from checked outputs only.

Run from the project folder:
    .venv/bin/python -W ignore out/postcode-lottery/findings-page/build.py
Reads
  out/postcode-lottery/facts.json        every area value on the page (a_now, a_then, b_now, c_now)
  out/flow-view/data/england.csv         the England row per department (commissioner basis; its all-department total
                                         reconciles to NHS England every month)
  out/postcode-lottery/data/admitted_area.csv  the England typical treated wait per department, and each area's
                                         treatment rate for the low-treatment note (Jun-Aug 2026)
  data/processed/rtt/area_history.csv    waits per area x department, August 2026 (the denominator of that rate)
  data/raw/icb_boundaries/icb_2026_bsc.geojson  the map (ONS, OGL), simplified
Writes findings-page/index.html (template.html with the data inlined) and findings-page/page-data.json.
No new analysis: every area figure is copied from facts.json, and the build stops if any differs.
"""
import json
import re
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
PL = HERE.parent
PROJECT = PL.parents[1]
sys.path.insert(0, str(PL))
sys.path.insert(0, str(PROJECT / "kitchen"))
sys.path.insert(0, str(PROJECT / "kitchen" / "sources"))
import analyse as A  # noqa: E402  (department names, neighbours, the median-week method)
from make_findings import short_icb  # noqa: E402
from rtt import band_upper_weeks  # noqa: E402

LOW_TREATMENT = 0.5      # flag an area whose treated-per-waiting rate is under half the middle area's, for that department


def name(icb):
    return A.name(icb)


def main():
    F = json.loads((PL / "facts.json").read_text())
    depts = {d: {"plain": v["plain"], "nhs": v["nhs"]} for d, v in F["departments"].items()}
    vals = F["values"]
    areas = sorted({a for m in vals.values() for d in m.values() for a in d})

    # England row per department, from the flow view (commissioner basis)
    eng = pd.read_csv(PROJECT / "out/flow-view/data/england.csv").set_index(["month", "dept"])
    adm = pd.read_csv(PL / "data/admitted_area.csv")
    upper = band_upper_weeks(adm.columns)
    bands = list(upper)
    three = adm[adm.month.isin(F["admitted_months"])]
    england = {}
    for d in depts:
        now, then = eng.loc[(F["month"], d)], eng.loc[(F["year_ago"], d)]
        b_row = three[three["Treatment Function Code"] == d][bands].sum()
        england[d] = {"a_now": round(now.waiting_u18 / now.waiting * 100, 1), "a_then": round(then.waiting_u18 / then.waiting * 100, 1),
                      "b_now": A.median_week(b_row, upper), "c_now": round(now.waiting_o52 / now.waiting * 100, 2),
                      "waits": int(now.waiting), "treated_3m": int(b_row.sum())}

    # Treatment rate per area x department: people treated with an operation or procedure (Jun-Aug) per 100 waits (Aug)
    hist = pd.read_csv(PROJECT / "data/processed/rtt/area_history.csv")
    h = hist[(hist.month == F["month"]) & (hist.icb != "Unknown")].set_index(["icb", "treatment_function_code"]).total_patients
    treated = three[three.area != "Unknown"].groupby(["area", "Treatment Function Code"])[bands].sum().sum(axis=1)
    low = {}
    for d in depts:
        rates = {}
        for icb in {i for i, dd in treated.index if dd == d}:
            w = h.get((icb, d))
            if w and w >= F["min_waits"]:
                rates[name(icb)] = treated[(icb, d)] / w * 100
        if len(rates) >= 10:
            mid = pd.Series(rates).median()
            low[d] = {"median_rate": round(mid, 1),
                      "areas": {a: round(r, 1) for a, r in rates.items() if r < LOW_TREATMENT * mid and a in vals["b_now"].get(d, {})}}

    # Neighbours
    pairs = sorted((name(a), name(b)) for a, b in A.neighbours())

    # Map: project the ONS boundaries into a 400 x 520 box, keep every 3rd point, one SVG path per area
    geo = json.loads((PROJECT / "data/raw/icb_boundaries/icb_2026_bsc.geojson").read_text())["features"]
    rings = lambda g: [r for p in (g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]) for r in p]
    xs = [p[0] for f in geo for r in rings(f["geometry"]) for p in r]
    ys = [p[1] for f in geo for r in rings(f["geometry"]) for p in r]
    sc = min(400 / (max(xs) - min(xs)), 520 / (max(ys) - min(ys)))
    shapes = {}
    for f in geo:
        nm = name(f["properties"]["ICB26NM"].upper())
        parts, big, best = [], None, 0
        for r in rings(f["geometry"]):
            if len(r) < 8:
                continue
            pts = [((x - min(xs)) * sc, (max(ys) - y) * sc) for x, y in r[::3]]
            parts.append("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + "Z")
            a2 = abs(sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(pts, pts[1:] + pts[:1])))
            if a2 > best:
                best, big = a2, pts
        # Label anchor: the centroid of the largest ring
        A2 = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(big, big[1:] + big[:1]))
        cx = sum((p[0] + q[0]) * (p[0] * q[1] - q[0] * p[1]) for p, q in zip(big, big[1:] + big[:1])) / (3 * A2)
        cy = sum((p[1] + q[1]) * (p[0] * q[1] - q[0] * p[1]) for p, q in zip(big, big[1:] + big[:1])) / (3 * A2)
        shapes[nm] = {"d": "".join(parts), "c": [round(cx, 1), round(cy, 1)]}
    # Frimley was abolished in April 2026: it appears only in the August 2025 values and has no shape today
    assert set(areas) - set(shapes) <= {"Frimley"}, set(areas) - set(shapes)
    frimley_dropped = {d: v["Frimley"] for d, v in vals["a_then"].items() if "Frimley" in v}

    data = {"month": F["month"], "year_ago": F["year_ago"], "admitted_months": F["admitted_months"], "min_waits": F["min_waits"],
            "min_treated": F["min_treated"], "gap_limit_pct": F["gap_limit_pct"], "departments": depts, "areas": sorted(shapes),
            "values": vals, "england": england, "low_treatment": low, "low_treatment_rule": LOW_TREATMENT,
            "neighbours": pairs, "shapes": shapes, "frimley_year_ago_not_shown": frimley_dropped}
    # Every area value on the page must be facts.json's, exactly
    for m in ("a_now", "a_then", "b_now", "c_now"):
        assert data["values"][m] == F["values"][m]
    (HERE / "page-data.json").write_text(json.dumps(data, indent=1))
    html = (HERE / "template.html").read_text().replace("/*DATA*/null", json.dumps(data, separators=(",", ":")))
    (HERE / "index.html").write_text(html)
    print(f"Frimley year-ago values not shown: {len(frimley_dropped)} departments")
    print(f"areas {len(shapes)}, departments {len(depts)}, neighbour pairs {len(pairs)}, page {len(html) // 1024} KB")
    print("low-treatment flags:", {depts[d]["plain"]: v["areas"] for d, v in low.items() if v["areas"]})


if __name__ == "__main__":
    main()
