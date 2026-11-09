"""Probe the six claimed top/bottom areas for missing-data, provider and boundary artefacts.
Independent: imports only recompute.py from this review folder."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import recompute as rc
import pandas as pd

extra = {"2025-09": "20250930-RTT-September-2025-full-extract-revised.csv",
         "2025-10": "20251031-RTT-October-2025-full-extract.csv",
         "2025-11": "20251130-RTT-November-2025-full-extract.csv",
         "2025-12": "20251231-RTT-December-2025-full-extract-revised.csv",
         "2026-01": "20260131-RTT-January-2026-full-extract.csv",
         "2026-02": "20260228-RTT-February-2026-full-extract.csv"}
rc.FILES.update(extra)
months = sorted(rc.FILES)
data = {m: rc.load(m) for m in months}
mp = json.loads(rc.MAP.read_text())["by_commissioner_code"]
out = {}

# unmapped commissioner codes per month
out["unmapped"] = {}
for m in months:
    d = data[m]; d = d[(d["Treatment Function Code"] == "C_999") & (d["Commissioner Org Code"] != "NONC")]
    g = d[~d["Commissioner Org Code"].isin(mp)].groupby(["Commissioner Org Code", "Commissioner Parent Name"])["Total"].sum()
    out["unmapped"][m] = {f"{a}|{b}": int(v) for (a, b), v in g.items()}

six = ["SHROPSHIRE, TELFORD", "BIRMINGHAM AND SOLIHULL", "NORFOLK AND SUFFOLK",
       "NOTTINGHAM AND NOTTINGHAMSHIRE", "STAFFORDSHIRE", "HUMBER AND NORTH"]
out["areas"] = {}
for key in six:
    t = [v for v in set(mp.values()) if key in v][0]
    cc = [k for k, v in mp.items() if v == t]
    r = {"series": {}, "provider_moves": {}}
    prov = {}
    for m in months:
        d = data[m]; x = d[(d["Treatment Function Code"] == "C_999") & d["Commissioner Org Code"].isin(cc)]
        r["series"][m] = (int(x["Total"].sum()), round(100 * x["_le18"].sum() / x["Total"].sum(), 2))
        g = x.groupby("Provider Org Code")[["Total", "_le18"]].sum()
        for p, row in g.iterrows():
            prov.setdefault(p, {})[m] = (int(row["Total"]), round(100 * row["_le18"] / row["Total"], 1))
    # contribution of each provider to the pct change (Aug25->Aug26)
    a, b = "2025-08", "2026-08"
    Ta = sum(v[a][0] for v in prov.values() if a in v); Tb = sum(v[b][0] for v in prov.values() if b in v)
    contrib = {}
    for p, v in prov.items():
        wa, pa = v.get(a, (0, 0)); wb, pb = v.get(b, (0, 0))
        contrib[p] = round((wb * pb / 100) / Tb * 100 - (wa * pa / 100) / Ta * 100, 2)
    top = sorted(contrib, key=lambda p: -abs(contrib[p]))[:6]
    r["top_contributors_pts"] = {p: [contrib[p], prov[p].get(a), prov[p].get(b)] for p in top}
    # providers with big list moves (>30% and >1000) between consecutive months -> possible partial data / validation
    flags = []
    for p, v in prov.items():
        ms = [m for m in months if m in v]
        for m0, m1 in zip(months, months[1:]):
            w0 = v.get(m0, (0, 0))[0]; w1 = v.get(m1, (0, 0))[0]
            if max(w0, w1) > 1000 and abs(w1 - w0) / max(w0, w1) > 0.25:
                flags.append([p, m0, w0, m1, w1])
    r["provider_jumps"] = flags
    out["areas"][t] = r

Path(rc.OUT.parent / "area_probe.json").write_text(json.dumps(out, indent=1, default=str))
for t, r in out["areas"].items():
    print("\n==", t)
    print(" series:", r["series"])
    print(" top contributors (pts, then, now):", r["top_contributors_pts"])
    print(" jumps:", r["provider_jumps"])
print("\nunmapped:", {m: v for m, v in out["unmapped"].items() if v})
