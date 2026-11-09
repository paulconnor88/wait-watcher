"""Independent recompute of the August 2026 LinkedIn figures.

Written from scratch: imports nothing from kitchen/ or out/. Reads only the raw
NHS England RTT Full CSV extracts, the published overview timeseries, and the
ICB mapping JSON. Run from the project folder:

    .venv/bin/python out/linkedin-2026-08/review/recompute.py
"""
import json
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / "data/raw/rtt"
PUB = ROOT / "data/raw/published/RTT-Overview-Timeseries-Including-Estimates-for-Missing-Trusts-Aug26-XLS-139K-vjgRdG.xlsx"
MAP = ROOT / "data/processed/rtt/icb_mapping.json"
OUT = Path(__file__).resolve().parent / "recompute_results.json"

FILES = {
    "2025-08": "20250831-RTT-August-2025-full-extract-revised.csv",
    "2026-03": "20260331-RTT-March-2026-full-extract-revised.csv",
    "2026-04": "20260430-RTT-April-2026-full-extract.csv",
    "2026-05": "20260531-RTT-May-2026-full-extract.csv",
    "2026-06": "20260630-RTT-June-2026-full-extract.csv",
    "2026-07": "20260731-RTT-July-2026-full-extract.csv",
    "2026-08": "20260831-RTT-August-2026-full-extract.csv",
}

BAND = re.compile(r"^Gt (\d+) (?:To (\d+) )?Weeks SUM 1$")


def band_sets(cols):
    """Return (all band cols, <=18 week cols, >52 week cols) from the header."""
    allb, le18, gt52 = [], [], []
    for c in cols:
        m = BAND.match(c)
        if not m:
            continue
        lo = int(m.group(1))
        hi = int(m.group(2)) if m.group(2) else None
        allb.append(c)
        if hi is not None and hi <= 18:
            le18.append(c)
        if lo >= 52:  # "Gt 52 To 53" = more than 52 weeks
            gt52.append(c)
    assert len(allb) == 105 and len(le18) == 18 and len(gt52) == 53, (len(allb), len(le18), len(gt52))
    return allb, le18, gt52


def load(month):
    df = pd.read_csv(RAW / FILES[month], low_memory=False)
    df = df[df["RTT Part Description"] == "Incomplete Pathways"].copy()
    allb, le18, gt52 = band_sets(df.columns)
    for c in allb + ["Total", "Patients with unknown clock start date", "Total All"]:
        df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0)
    extra = pd.DataFrame({"_le18": df[le18].sum(axis=1), "_gt52": df[gt52].sum(axis=1),
                          "_bands": df[allb].sum(axis=1)})
    df = pd.concat([df, extra], axis=1)
    # For incomplete pathways the "Total" column is blank; "Total All" = band sum
    # + unknown clock start. Use "Total All" as the waiting count / denominator.
    df["Total"] = df["Total All"]
    return df


def summarise(d):
    return {
        "waiting_total_all": int(d["Total All"].sum()),
        "waiting_total_known": int(d["Total"].sum()),
        "band_sum": int(d["_bands"].sum()),
        "unknown_start": int(d["Patients with unknown clock start date"].sum()),
        "within_18": int(d["_le18"].sum()),
        "over_52": int(d["_gt52"].sum()),
        "pct_within_18_of_total": round(100 * d["_le18"].sum() / d["Total"].sum(), 2),
        "pct_within_18_of_total_all": round(100 * d["_le18"].sum() / d["Total All"].sum(), 2),
    }


def published():
    raw = pd.read_excel(PUB, sheet_name="Full Time Series", header=None)
    hdr = raw.iloc[11].tolist()
    body = raw.iloc[12:].copy()
    body.columns = range(raw.shape[1])
    body = body[pd.to_datetime(body[2], errors="coerce").notna()]
    body["month"] = pd.to_datetime(body[2]).dt.strftime("%Y-%m")
    keep = {5: "within_18", 6: "within_18_est", 7: "pct_18", 8: "pct_18_est",
            11: "over_52", 12: "over_52_est", 21: "waiting_mil", 22: "waiting_mil_est"}
    for k, v in keep.items():
        assert str(hdr[k]).startswith(("No.", "%", "Total")), hdr[k]
    out = {}
    for _, r in body.iterrows():
        out[r["month"]] = {v: r[k] for k, v in keep.items()}
    return out


def main():
    data = {m: load(m) for m in FILES}
    pub = published()
    res = {"england": {}, "treatments": {}, "areas": {}, "diagnostics": {}}

    # 1. England, commissioner basis, Total, no NONC
    for m, d in data.items():
        e = d[(d["Treatment Function Code"] == "C_999") & (d["Commissioner Org Code"] != "NONC")]
        s = summarise(e)
        p = pub.get(m, {})
        s["published"] = {k: (float(v) if pd.notna(v) and v != "-" else None) for k, v in p.items()}
        # also: does the band sum across all treatment functions equal C_999? (double-count check)
        nonc = d[(d["Treatment Function Code"] == "C_999") & (d["Commissioner Org Code"] == "NONC")]
        s["nonc_waiting"] = int(nonc["Total All"].sum())
        s["providers_reporting"] = int(e["Provider Org Code"].nunique())
        res["england"][m] = s

    # 2. Treatment functions, all rows incl NONC
    a, b = data["2025-08"], data["2026-08"]
    codes = sorted(c for c in b["Treatment Function Code"].unique() if c.startswith("C_") and c != "C_999")
    for c in codes:
        r = {}
        for lab, d in (("then", a), ("now", b)):
            x = d[d["Treatment Function Code"] == c]
            r[f"pct_{lab}"] = round(100 * x["_le18"].sum() / x["Total"].sum(), 2)
            r[f"waiting_{lab}"] = int(x["Total"].sum())
            # commissioner basis variant
            y = x[x["Commissioner Org Code"] != "NONC"]
            r[f"pct_{lab}_comm"] = round(100 * y["_le18"].sum() / y["Total"].sum(), 2)
        r["change"] = round(r["pct_now"] - r["pct_then"], 2)
        r["change_comm"] = round(r["pct_now_comm"] - r["pct_then_comm"], 2)
        res["treatments"][c] = r
    # like for like: providers in both Augusts only
    both = set(a["Provider Org Code"]) & set(b["Provider Org Code"])
    for c in codes:
        r = res["treatments"][c]
        vals = []
        for d in (a, b):
            x = d[(d["Treatment Function Code"] == c) & d["Provider Org Code"].isin(both)]
            vals.append(100 * x["_le18"].sum() / x["Total"].sum())
        r["change_lfl"] = round(vals[1] - vals[0], 2)
    ranked = sorted(codes, key=lambda c: -res["treatments"][c]["change"])
    res["treatments_rank"] = ranked
    res["treatments_rank_comm"] = sorted(codes, key=lambda c: -res["treatments"][c]["change_comm"])
    res["treatments_rank_lfl"] = sorted(codes, key=lambda c: -res["treatments"][c]["change_lfl"])

    # 3. Areas
    mp = json.loads(MAP.read_text())["by_commissioner_code"]
    targets = ["NHS SHROPSHIRE, TELFORD AND WREKIN INTEGRATED CARE BOARD",
               "NHS HUMBER AND NORTH YORKSHIRE INTEGRATED CARE BOARD"]
    for t in targets:
        cc = [k for k, v in mp.items() if v == t]
        r = {"codes": cc, "by_month": {}}
        for m, d in data.items():
            x = d[(d["Treatment Function Code"] == "C_999") & d["Commissioner Org Code"].isin(cc)]
            r["by_month"][m] = {
                "waiting": int(x["Total"].sum()),
                "pct": round(100 * x["_le18"].sum() / x["Total"].sum(), 2),
                "over_52": int(x["_gt52"].sum()),
                "providers": int(x["Provider Org Code"].nunique()),
            }
        # provider mix and provider-level pct, both Augusts
        mix = {}
        for lab, m in (("then", "2025-08"), ("now", "2026-08")):
            x = data[m]
            x = x[(x["Treatment Function Code"] == "C_999") & x["Commissioner Org Code"].isin(cc)]
            g = x.groupby(["Provider Org Code", "Provider Org Name"])[["Total", "_le18"]].sum()
            for (pc, pn), row in g.iterrows():
                e = mix.setdefault(pc, {"name": pn})
                e[f"waiting_{lab}"] = int(row["Total"])
                e[f"pct_{lab}"] = round(100 * row["_le18"] / row["Total"], 1) if row["Total"] else None
        # like-for-like: providers present in both Augusts
        both_p = [p for p, e in mix.items() if "waiting_then" in e and "waiting_now" in e]
        lfl = {}
        for lab, m in (("then", "2025-08"), ("now", "2026-08")):
            x = data[m]
            x = x[(x["Treatment Function Code"] == "C_999") & x["Commissioner Org Code"].isin(cc)
                  & x["Provider Org Code"].isin(both_p)]
            lfl[lab] = round(100 * x["_le18"].sum() / x["Total"].sum(), 2)
        r["like_for_like_pct"] = lfl
        r["providers"] = dict(sorted(mix.items(), key=lambda kv: -kv[1].get("waiting_now", 0))[:12])
        r["providers_only_one_year"] = {p: e for p, e in mix.items() if p not in both_p and
                                        max(e.get("waiting_then", 0), e.get("waiting_now", 0)) > 200}
        res["areas"][t] = r

    # Diagnostics: providers present in Aug 2025 but not Aug 2026 (and vice versa), by size
    def prov_tot(d):
        x = d[d["Treatment Function Code"] == "C_999"]
        return x.groupby(["Provider Org Code", "Provider Org Name"])["Total"].sum()
    pa, pb = prov_tot(a), prov_tot(b)
    ka = {k[0]: (k[1], int(v)) for k, v in pa.items()}
    kb = {k[0]: (k[1], int(v)) for k, v in pb.items()}
    res["diagnostics"]["gone_since_aug25"] = {k: v for k, v in ka.items() if k not in kb and v[1] > 1000}
    res["diagnostics"]["new_since_aug25"] = {k: v for k, v in kb.items() if k not in ka and v[1] > 1000}

    OUT.write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res["england"], indent=1, default=str))


if __name__ == "__main__":
    main()
