"""Postcode lottery: for the same department, how much does the wait differ by where you live?

Run from the project folder, after compute.py:
    .venv/bin/python -W ignore out/postcode-lottery/analyse.py
Reads data/processed/rtt/area_history.csv (waiting list, every area x department x month), out/postcode-lottery/data
(admitted band counts, provider tables) and the ONS boundaries; writes out/postcode-lottery/facts.json.

Measures, per area x department:
  a) share of waits under 18 weeks, August 2026 and August 2025
  b) typical total wait for people treated with an operation or procedure: the median week of completed admitted
     pathways, June to August 2026 combined (the week band where half had been treated; NHS England's band method)
  c) share of waits over 52 weeks, August 2026
Small numbers: a) and c) need at least 1,000 waits; b) needs at least 150 treated in the three months.
No data: an area x department is left out in any month where hospitals that sent no figures held over 2% of its waits
(kitchen AREA_GAP_LIMIT, applied per department). Frimley: the three areas that took it in (April 2026) are left out
of every month before April 2026, so the geography is the same throughout.
"""
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
sys.path.insert(0, str(PROJECT / "kitchen"))
sys.path.insert(0, str(PROJECT / "kitchen" / "sources"))
from make_findings import AREA_GAP_LIMIT, short_icb  # noqa: E402
from rtt import band_upper_weeks  # noqa: E402

D = HERE / "data"
NOW, YEAR_AGO = "2026-08", "2025-08"
THREE = ["2026-06", "2026-07", "2026-08"]
MIN_WAITS, MIN_TREATED = 1000, 150
FRIMLEY = {"NHS THAMES VALLEY INTEGRATED CARE BOARD", "NHS SURREY AND SUSSEX INTEGRATED CARE BOARD",
           "NHS HAMPSHIRE AND ISLE OF WIGHT INTEGRATED CARE BOARD"}
MISSING_TRUSTS = {"RHQ", "RA9", "RK9", "RNS"}
DEPT = {  # plain name, NHS name
    "C_100": ("General surgery", "General Surgery"), "C_101": ("Urology", "Urology"),
    "C_110": ("Bones and joints", "Trauma and Orthopaedic"), "C_120": ("Ear, nose and throat", "Ear Nose and Throat"),
    "C_130": ("Eyes", "Ophthalmology"), "C_140": ("Mouth and jaw", "Oral Surgery"), "C_150": ("Brain and spine surgery", "Neurosurgical"),
    "C_160": ("Plastic surgery", "Plastic Surgery"), "C_170": ("Heart and lung surgery", "Cardiothoracic Surgery"),
    "C_300": ("General medicine", "General Internal Medicine"), "C_301": ("Stomach and bowel", "Gastroenterology"),
    "C_320": ("Heart", "Cardiology"), "C_330": ("Skin", "Dermatology"), "C_340": ("Lungs", "Respiratory Medicine"),
    "C_400": ("Brain and nerves", "Neurology"), "C_410": ("Joints and muscles", "Rheumatology"),
    "C_430": ("Care of older people", "Elderly Medicine (geriatric medicine)"), "C_502": ("Gynaecology", "Gynaecology")}
WEEKS_PER_MONTH = 52 / 12


def name(icb):
    return short_icb(icb).replace("Stoke-On-Trent", "Stoke-on-Trent")


def median_week(row, upper):
    """The first week band by which half had been treated (the kitchen's method)."""
    total, cum = row.sum(), 0
    for col in upper:
        cum += row[col]
        if total and cum * 2 >= total:
            return upper[col]
    return None


def neighbours():
    """Areas that share a border: boundary points in common (ONS generalised boundaries share vertices)."""
    geo = json.loads((PROJECT / "data/raw/icb_boundaries/icb_2026_bsc.geojson").read_text())["features"]
    pts = {}
    for f in geo:
        g = f["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        pts[f["properties"]["ICB26NM"].upper()] = {(round(x, 1), round(y, 1)) for p in polys for ring in p for x, y in ring}
    pairs = set()
    names = sorted(pts)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if len(pts[a] & pts[b]) >= 2:
                pairs.add((a, b))
    return pairs


def gap_table(values, units):
    """values: {dept: {area: value}} -> per dept best/worst/gap (higher is better for a; lower for b and c)."""
    out = {}
    for d, by_area in values.items():
        if len(by_area) < 10:
            continue
        s = pd.Series(by_area)
        better_high = units == "share_under_18"
        best, worst = (s.idxmax(), s.idxmin()) if better_high else (s.idxmin(), s.idxmax())
        out[d] = {"areas": len(s), "best": name(best), "best_value": round(s[best], 1), "worst": name(worst),
                  "worst_value": round(s[worst], 1), "gap": round(abs(s[best] - s[worst]), 1)}
    return out


def main():
    hist = pd.read_csv(PROJECT / "data/processed/rtt/area_history.csv")
    hist = hist[(hist.icb != "Unknown") & hist.treatment_function_code.isin(DEPT)]
    hist["share_over_52"] = hist.over_52_weeks / hist.total_patients * 100
    flag = hist.set_index(["month", "icb", "treatment_function_code"]).pct_waits_missing.fillna(0)

    def usable(month, icb, dept):
        if icb in FRIMLEY and month < "2026-04":
            return False
        return flag.get((month, icb, dept), 0) <= AREA_GAP_LIMIT

    dropped = defaultdict(list)

    def waiting_measure(month, col):
        vals = defaultdict(dict)
        for r in hist[hist.month == month].itertuples():
            if r.total_patients < MIN_WAITS:
                dropped[f"{col} {month}: under {MIN_WAITS:,} waits"].append((name(r.icb), r.treatment_function_code))
            elif not usable(month, r.icb, r.treatment_function_code):
                dropped[f"{col} {month}: no data / not comparable"].append((name(r.icb), r.treatment_function_code))
            else:
                vals[r.treatment_function_code][r.icb] = getattr(r, col)
        return vals

    a_now = waiting_measure(NOW, "pct_within_18_weeks")
    a_then = waiting_measure(YEAR_AGO, "pct_within_18_weeks")
    c_now = waiting_measure(NOW, "share_over_52")

    # b) admitted median, three months combined
    adm = pd.read_csv(D / "admitted_area.csv")
    adm = adm[(adm.area != "Unknown") & adm["Treatment Function Code"].isin(DEPT)]
    upper = band_upper_weeks(adm.columns)
    bands = list(upper)

    def admitted_measure(months):
        g = adm[adm.month.isin(months)].groupby(["area", "Treatment Function Code"])[bands].sum()
        vals, counts = defaultdict(dict), {}
        for (icb, d), row in g.iterrows():
            n = int(row.sum())
            ok = all(usable(m, icb, d) for m in months)
            if n < MIN_TREATED:
                if months == THREE:
                    dropped[f"admitted {months[0]}..{months[-1]}: under {MIN_TREATED} treated"].append((name(icb), d))
            elif not ok:
                if months == THREE:
                    dropped[f"admitted {months[0]}..{months[-1]}: no data / not comparable"].append((name(icb), d))
            else:
                vals[d][icb] = median_week(row, upper)
                counts[(icb, d)] = n
        return vals, counts

    b_now, b_counts = admitted_measure(THREE)

    gaps = {"a_share_under_18": gap_table(a_now, "share_under_18"), "b_admitted_median_weeks": gap_table(b_now, "weeks"),
            "c_share_over_52": gap_table(c_now, "share_over_52")}
    for g in gaps["b_admitted_median_weeks"].values():
        g["gap_months"] = round(g["gap"] / WEEKS_PER_MONTH, 1)
    ranked = {m: sorted(g.items(), key=lambda kv: -kv[1]["gap"]) for m, g in gaps.items()}

    # Neighbours, for each top-five department on each measure
    pairs = neighbours()
    def neighbour_gap(by_area, better_high):
        best = None
        for a, b in pairs:
            if a in by_area and b in by_area:
                diff = abs(by_area[a] - by_area[b])
                if best is None or diff > best["gap"]:
                    hi, lo = (a, b) if by_area[a] >= by_area[b] else (b, a)
                    good, bad = (hi, lo) if better_high else (lo, hi)
                    best = {"better": name(good), "better_value": round(by_area[good], 1), "worse": name(bad),
                            "worse_value": round(by_area[bad], 1), "gap": round(diff, 1)}
        return best
    measures = {"a_share_under_18": (a_now, True), "b_admitted_median_weeks": (b_now, False), "c_share_over_52": (c_now, False)}
    top5 = {}
    for m, (vals, high) in measures.items():
        top5[m] = []
        for d, g in ranked[m][:5]:
            entry = {"dept": d, "plain": DEPT[d][0], "nhs": DEPT[d][1], **g, "neighbours": neighbour_gap(vals[d], high)}
            if m == "b_admitted_median_weeks":
                best_icb = next(i for i in vals[d] if name(i) == g["best"])
                worst_icb = next(i for i in vals[d] if name(i) == g["worst"])
                entry["treated_best"], entry["treated_worst"] = b_counts[(best_icb, d)], b_counts[(worst_icb, d)]
            top5[m].append(entry)

    # Same places? Count appearances in the worst three and best three across all departments
    same = {}
    for m, (vals, high) in measures.items():
        worst, best = defaultdict(int), defaultdict(int)
        for d, by_area in vals.items():
            if len(by_area) < 10:
                continue
            s = pd.Series(by_area).sort_values(ascending=not high)       # best first
            for i in s.index[:3]:
                best[name(i)] += 1
            for i in s.index[-3:]:
                worst[name(i)] += 1
        same[m] = {"worst_three": sorted(worst.items(), key=lambda kv: -kv[1])[:8],
                   "best_three": sorted(best.items(), key=lambda kv: -kv[1])[:8], "departments": sum(1 for v in vals.values() if len(v) >= 10)}

    # Persistence: the gap every month for 24 months (September 2024 to August 2026), all departments, so each
    # month's ranking can be compared too
    months = [str(p) for p in pd.period_range("2024-09", NOW, freq="M")]
    persist = {"a_share_under_18": {}, "b_admitted_median_weeks": {}}
    for mo in months:
        ga = gap_table(waiting_measure(mo, "pct_within_18_weeks"), "share_under_18")
        p3 = [str(pd.Period(mo) - k) for k in (2, 1, 0)]
        gb = gap_table(admitted_measure(p3)[0], "weeks")
        for d in DEPT:
            persist["a_share_under_18"].setdefault(d, {})[mo] = ga.get(d, {}).get("gap")
            persist["b_admitted_median_weeks"].setdefault(d, {})[mo] = gb.get(d, {}).get("gap")
    persistence = {}
    for m in persist:
        df = pd.DataFrame(persist[m]).T                       # dept x month
        ranks = df.rank(ascending=False, axis=0)
        persistence[m] = {}
        for e in top5[m]:
            d = e["dept"]
            row = df.loc[d].dropna()
            persistence[m][d] = {"plain": DEPT[d][0], "by_month": {k: v for k, v in df.loc[d].items()},
                                 "min": round(row.min(), 1), "median": round(row.median(), 1), "max": round(row.max(), 1),
                                 "months_in_top5": int((ranks.loc[d] <= 5).sum()), "months": len(row),
                                 "blip": bool(row.iloc[-1] > 1.5 * row.median() or (ranks.loc[d] <= 5).sum() < 12)}

    # Robustness: the top finding at provider level
    fb = json.loads((PROJECT / "data/processed/findings-2026-08.json").read_text())
    flagged = {f["code"] for f in fb["check_before_using"]} | MISSING_TRUSTS
    ap = pd.read_csv(D / "admitted_provider.csv")
    ap = ap[~ap["Provider Org Code"].isin(flagged) & ap["Treatment Function Code"].isin(DEPT)]
    gp = ap.groupby(["Provider Org Code", "Provider Org Name", "Treatment Function Code"])[bands].sum()
    prov_b = defaultdict(dict)
    for (code, pname, d), row in gp.iterrows():
        if row.sum() >= MIN_TREATED:
            prov_b[d][f"{pname} ({code})"] = median_week(row, upper)
    wp = pd.read_csv(D / "waiting_provider.csv")
    wp = wp[(wp.month == NOW) & ~wp["Provider Org Code"].isin(flagged) & wp["Treatment Function Code"].isin(DEPT) & (wp.waits >= MIN_WAITS)]
    prov_a = defaultdict(dict)
    for r in wp.itertuples():
        prov_a[r._3][f"{r._2} ({r._1})"] = r.up_to_18 / r.waits * 100
    def prov_gaps(vals, high):
        out = {}
        for d, by in vals.items():
            if len(by) < 10:
                continue
            s = pd.Series(by)
            b_, w_ = (s.idxmax(), s.idxmin()) if high else (s.idxmin(), s.idxmax())
            out[d] = {"providers": len(s), "best": b_, "best_value": round(s[b_], 1), "worst": w_, "worst_value": round(s[w_], 1),
                      "gap": round(abs(s[b_] - s[w_]), 1)}
        return dict(sorted(out.items(), key=lambda kv: -kv[1]["gap"]))
    robust = {"excluded_providers": sorted(flagged), "a_share_under_18": prov_gaps(prov_a, True),
              "b_admitted_median_weeks": prov_gaps(prov_b, False)}

    facts = {"month": NOW, "year_ago": YEAR_AGO, "admitted_months": THREE, "min_waits": MIN_WAITS, "min_treated": MIN_TREATED,
             "gap_limit_pct": AREA_GAP_LIMIT, "departments": {d: {"plain": p, "nhs": n} for d, (p, n) in DEPT.items()},
             "neighbour_pairs": len(pairs), "gaps": gaps, "top5": top5, "same_places": same, "persistence": persistence,
             "robustness": robust,
             "year_ago_gaps_a": gap_table(a_then, "share_under_18"),
             "dropped": {k: {"count": len(v), "examples": v[:12]} for k, v in dropped.items()
                         if k.startswith(("pct_within_18_weeks 2026-08", "pct_within_18_weeks 2025-08", "share_over_52 2026-08", "admitted 2026-06"))},
             "values": {"a_now": {d: {name(i): v for i, v in x.items()} for d, x in a_now.items()},
                        "a_then": {d: {name(i): v for i, v in x.items()} for d, x in a_then.items()},
                        "b_now": {d: {name(i): v for i, v in x.items()} for d, x in b_now.items()},
                        "c_now": {d: {name(i): round(v, 2) for i, v in x.items()} for d, x in c_now.items()}}}
    (HERE / "facts.json").write_text(json.dumps(facts, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    for m in ranked:
        print(f"\n== {m}: departments ranked by gap")
        for d, g in ranked[m]:
            extra = f" ({g['gap_months']} months)" if "gap_months" in g else ""
            print(f"  {DEPT[d][0]:<24} gap {g['gap']}{extra}  best {g['best']} {g['best_value']}  worst {g['worst']} {g['worst_value']}  [{g['areas']} areas]")
    print("\nneighbour pairs:", len(pairs))
    for m in top5:
        print(f"\n== top five neighbours, {m}")
        for e in top5[m]:
            print("  ", e["plain"], e["neighbours"])
    print("\nsame places:", json.dumps(same, indent=0)[:1500])
    print("\npersistence:")
    for m in persistence:
        for d, p in persistence[m].items():
            print(f"  {m} {p['plain']}: min {p['min']} median {p['median']} max {p['max']} top5 {p['months_in_top5']}/{p['months']} blip {p['blip']}")
    print("\nrobustness (provider level), top 5 per measure:")
    for m in ("a_share_under_18", "b_admitted_median_weeks"):
        for d, g in list(robust[m].items())[:5]:
            print(f"  {m} {DEPT[d][0]}: gap {g['gap']} best {g['best']} {g['best_value']} worst {g['worst']} {g['worst_value']} [{g['providers']}]")
    print("\ndropped:", {k: v["count"] for k, v in facts["dropped"].items()})


if __name__ == "__main__":
    main()
