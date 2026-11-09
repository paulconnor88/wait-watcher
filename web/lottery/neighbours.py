"""The postcode lottery page's neighbours: the 83 pairs of NHS areas that share a border, saved for the site build.

Run from the project folder (standard library only), after the boundaries are in data/raw/icb_boundaries/:
    python3 web/lottery/neighbours.py

The rule is out/the-whole-wait/analyse.py's neighbours(): two areas are neighbours if any point of one's boundary
lies within 100 metres of a point of the other's (ONS ICB April 2026 boundaries, generalised, in metres). Each area
also gets its centroid, so the page can start "Compare areas" with the two nearest neighbours. Writes
web/lottery/neighbours.json, and stops if the count isn't the 83 the analysis found.
"""
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
P = HERE.parent.parent
GEO = P / "data/raw/icb_boundaries/icb_2026_bsc.geojson"
TOL = 100            # metres
EXPECTED = 83        # out/the-whole-wait/data-check.md


def main():
    feats = json.loads(GEO.read_text())["features"]
    pts, cent, names = {}, {}, {}
    for f in feats:
        code, g = f["properties"]["ICB26CD"], f["geometry"]
        names[code] = f["properties"]["ICB26NM"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        pts[code] = [(x, y) for p in polys for ring in p for x, y in ring]
        a = cx = cy = 0.0                       # area-weighted centroid of the outer rings
        for p in polys:
            r = p[0]
            for (x1, y1), (x2, y2) in zip(r, r[1:]):
                c = x1 * y2 - x2 * y1
                a += c; cx += (x1 + x2) * c; cy += (y1 + y2) * c
        cent[code] = (cx / (3 * a), cy / (3 * a))
    grid = {}
    for code, ps in pts.items():
        cells = {}
        for x, y in ps:
            cells.setdefault((int(x // TOL), int(y // TOL)), []).append((x, y))
        grid[code] = cells
    codes = sorted(pts)
    pairs = []
    for i, a in enumerate(codes):
        for b in codes[i + 1:]:
            if any(any((x - qx) ** 2 + (y - qy) ** 2 <= TOL * TOL for x, y in ps for qx, qy in
                       [q for dx in (-1, 0, 1) for dy in (-1, 0, 1) for q in grid[b].get((cx + dx, cy + dy), [])])
                   for (cx, cy), ps in grid[a].items()):
                pairs.append([a, b])
    if len(pairs) != EXPECTED:
        raise SystemExit(f"{len(pairs)} neighbour pairs, not the {EXPECTED} the analysis found: check the boundary file.")
    out = {"_about": "NHS areas (ONS ICB April 2026 codes) that share a border, by out/the-whole-wait/analyse.py's rule: "
                     f"any boundary point within {TOL} m. centroid_km: area-weighted centroid in British National Grid km, "
                     "for ordering neighbours by distance. Made by web/lottery/neighbours.py.",
           "pairs": pairs,
           "centroid_km": {c: [round(x / 1000, 3), round(y / 1000, 3)] for c, (x, y) in sorted(cent.items())},
           "names": dict(sorted(names.items()))}
    (HERE / "neighbours.json").write_text(json.dumps(out, indent=1) + "\n")
    print(f"{len(pairs)} pairs among {len(codes)} areas")


if __name__ == "__main__":
    main()
