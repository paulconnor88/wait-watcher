"""Postcode lottery v2 (5 November 2026): sections 0, 1, 2, 3 and 5 of the investigative redo.

Run from the project folder, after kitchen/reconcile.py passes, out/postcode-lottery/compute.py and compute_v2.py:
    PYTHONPATH=.venv/lib/python3.9/site-packages /usr/bin/python3 -W ignore out/postcode-lottery-v2/analyse_v2.py
Writes out/postcode-lottery-v2/facts_core.json (merged into facts.json by correlate_v2.py) and prints every table.

Basis, fixed: by where patients live (today's 36 ICBs, commissioner basis, NONC left out). Trusts only where stated.
Rules are the v1 method doc's, imported from out/postcode-lottery/analyse.py rather than copied:
  small numbers   share measures need 1,000+ waits; the typical treated wait needs 150+ treated in three months;
                  a department needs 10+ eligible areas to be ranked
  missing data    an area x department is left out of a month when hospitals that sent no figures held over 2% of
                  its waits (kitchen AREA_GAP_LIMIT); for the treated wait, all three months must pass
  Frimley         the three areas that took in Frimley are left out of every month before April 2026
Every figure carries the code that made it ("code": "<script>:<function>") and area (E54) and department (C_) codes.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "postcode-lottery"))
import analyse as A  # noqa: E402  (v1 rules, names, neighbours, band median)

PROJECT = A.PROJECT
NOW, YEAR_AGO = A.NOW, A.YEAR_AGO
THREE_NOW = A.THREE
THREE_THEN = ["2025-06", "2025-07", "2025-08"]
MONTHS24 = [str(p) for p in pd.period_range("2024-09", NOW, freq="M")]
ALL = "C_999"
GYN, MOUTH = "C_502", "C_140"
SCRIPT = "analyse_v2.py"


def code(fn):
    return f"{SCRIPT}:{fn}"


# ----------------------------------------------------------------------------------------------- helpers

def r1(x):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), 1)


def spearman(x, y, perms=20000, seed=1):
    """Spearman's rho (average ranks for ties) and a two-sided permutation p-value. Pure numpy."""
    x, y = pd.Series(x, dtype=float), pd.Series(y, dtype=float)
    ok = x.notna() & y.notna()
    rx, ry = x[ok].rank().values, y[ok].rank().values
    n = len(rx)
    if n < 5:
        return {"rho": None, "n": n, "p": None}
    rho = np.corrcoef(rx, ry)[0, 1]
    rng = np.random.default_rng(seed)
    null = np.array([np.corrcoef(rx, rng.permutation(ry))[0, 1] for _ in range(perms)])
    p = (np.sum(np.abs(null) >= abs(rho) - 1e-12) + 1) / (perms + 1)
    return {"rho": round(float(rho), 2), "n": n, "p": round(float(p), 4)}


def interpolated_median(counts, upper_list):
    """The kitchen's make_findings.interpolated_median, with the band uppers passed in."""
    counts = np.asarray(counts, dtype=float)
    total = counts.sum()
    if total == 0:
        return None
    cum = counts.cumsum()
    i = int(np.searchsorted(cum, total / 2))
    before = cum[i - 1] if i > 0 else 0.0
    lower = upper_list[i - 1] if i > 0 else 0
    return lower + (total / 2 - before) / counts[i] * (upper_list[i] - lower)


# ----------------------------------------------------------------------------------------------- data

def load():
    hist = pd.read_csv(PROJECT / "data/processed/rtt/area_history.csv")
    hist = hist[(hist.icb != "Unknown") & (hist.treatment_function_code.isin(list(A.DEPT) + [ALL]))].copy()
    hist["share_over_52"] = hist.over_52_weeks / hist.total_patients * 100
    flag = hist.set_index(["month", "icb", "treatment_function_code"]).pct_waits_missing.fillna(0)
    adm = pd.read_csv(A.D / "admitted_area.csv")
    adm = adm[adm.area != "Unknown"]
    upper = A.band_upper_weeks(adm.columns)
    geo = json.loads((PROJECT / "data/raw/icb_boundaries/icb_2026_bsc.geojson").read_text())["features"]
    e54 = {f["properties"]["ICB26NM"].upper(): f["properties"]["ICB26CD"] for f in geo}
    return hist, flag, adm, upper, e54


HIST, FLAG, ADM, UPPER, E54 = load()
BANDS = list(UPPER)
UPPER_LIST = [UPPER[b] for b in BANDS]
DROPPED = defaultdict(list)


def usable(month, icb, dept):
    if icb not in E54:          # Frimley's own rows before April 2026: not one of today's 36 areas
        return False
    if icb in A.FRIMLEY and month < "2026-04":
        return False
    return FLAG.get((month, icb, dept), 0) <= A.AREA_GAP_LIMIT


def waiting(month, col, depts=None, min_waits=A.MIN_WAITS, log=False):
    """{dept: {icb: value}} for a waiting-list measure, rules applied."""
    vals = defaultdict(dict)
    h = HIST[HIST.month == month]
    if depts:
        h = h[h.treatment_function_code.isin(depts)]
    for r in h.itertuples():
        if r.total_patients < min_waits:
            if log:
                DROPPED[f"{col} {month}: under {min_waits:,} waits"].append((A.name(r.icb), r.treatment_function_code))
        elif not usable(month, r.icb, r.treatment_function_code):
            if log:
                DROPPED[f"{col} {month}: missing data / Frimley"].append((A.name(r.icb), r.treatment_function_code))
        else:
            vals[r.treatment_function_code][r.icb] = getattr(r, col)
    return vals


def treated(months, how="band", log=False, all_depts=False):
    """{dept: {icb: typical treated wait}} and {(icb, dept): n treated}. all_depts adds C_999 (every code summed,
    the 'other' X groups included, as in NHS England's total)."""
    a = ADM[ADM.month.isin(months)]
    g = a[a["Treatment Function Code"].isin(A.DEPT)].groupby(["area", "Treatment Function Code"])[BANDS].sum()
    if all_depts:
        tot = a.groupby("area")[BANDS].sum()
        tot.index = pd.MultiIndex.from_tuples([(i, ALL) for i in tot.index], names=g.index.names)
        g = pd.concat([g, tot])
    vals, counts = defaultdict(dict), {}
    for (icb, d), row in g.iterrows():
        n = int(row.sum())
        if n < A.MIN_TREATED:
            if log:
                DROPPED[f"treated {months[0]}..{months[-1]}: under {A.MIN_TREATED} treated"].append((A.name(icb), d))
        elif not all(usable(m, icb, d) for m in months):
            if log:
                DROPPED[f"treated {months[0]}..{months[-1]}: missing data / Frimley"].append((A.name(icb), d))
        else:
            vals[d][icb] = A.median_week(row, UPPER) if how == "band" else interpolated_median(row.values, UPPER_LIST)
            counts[(icb, d)] = n
    return vals, counts


def gap(by_area, higher_better):
    if len(by_area) < 10:
        return None
    s = pd.Series(by_area, dtype=float)
    best, worst = (s.idxmax(), s.idxmin()) if higher_better else (s.idxmin(), s.idxmax())
    return {"areas": len(s), "best": A.name(best), "best_code": E54[best], "best_value": r1(s[best]),
            "worst": A.name(worst), "worst_code": E54[worst], "worst_value": r1(s[worst]),
            "gap": r1(abs(s[best] - s[worst]))}


def gaps(vals, higher_better):
    out = {d: gap(v, higher_better) for d, v in vals.items() if d in A.DEPT}
    return {d: g for d, g in out.items() if g}


def ranked(g):
    order = sorted(g, key=lambda d: -g[d]["gap"])
    return {d: i + 1 for i, d in enumerate(order)}


# ----------------------------------------------------------------------------------------------- section 0

def section0():
    fb = json.loads((PROJECT / "data/processed/findings-2026-08.json").read_text())
    k = next(t for t in fb["7_postcode_lottery"] if t["code"] == GYN)
    v1 = json.loads((HERE.parent / "postcode-lottery/facts.json").read_text())["robustness"]
    b_band, b_n = treated(THREE_NOW)
    b_int, _ = treated(THREE_NOW, how="interpolated")
    a = waiting(NOW, "pct_within_18_weeks", [GYN])
    c = waiting(NOW, "share_over_52", [GYN])
    rows = [
        {"basis": "trust", "measure": "typical treated wait, weeks (interpolated within the band)",
         "period": "June to August 2026", **{x: k[x] for x in ("fastest", "fastest_weeks", "slowest", "slowest_weeks",
                                                                "gap_weeks", "trusts_compared")},
         "rules": "NHS trusts only (R codes), all rows (NONC included), 150+ operations; trusts with a typical wait "
                  "under 5 weeks or flagged 'check before using' left out of fastest and slowest",
         "code": "kitchen/make_findings.py:main (section 7_postcode_lottery), read from data/processed/findings-2026-08.json"},
        {"basis": "trust", "measure": "typical treated wait, weeks (whole-week band)", "period": "June to August 2026",
         **v1["b_admitted_median_weeks"][GYN],
         "rules": "every provider incl. independent, 150+ treated, 66 'check before using' + 4 missing-month trusts out",
         "code": "out/postcode-lottery/analyse.py:main (robustness), read from out/postcode-lottery/facts.json"},
        {"basis": "trust", "measure": "share of waits under 18 weeks, %", "period": "August 2026",
         **v1["a_share_under_18"][GYN], "rules": "every provider, 1,000+ waits, same exclusions",
         "code": "out/postcode-lottery/analyse.py:main (robustness)"},
        {"basis": "area", "measure": "typical treated wait, weeks (whole-week band)", "period": "June to August 2026",
         **gap(b_band[GYN], False), "treated_best": b_n[(next(i for i in b_band[GYN] if A.name(i) == gap(b_band[GYN], False)["best"]), GYN)],
         "treated_worst": b_n[(next(i for i in b_band[GYN] if A.name(i) == gap(b_band[GYN], False)["worst"]), GYN)],
         "code": code("section0 / treated(how='band')")},
        {"basis": "area", "measure": "typical treated wait, weeks (interpolated within the band)", "period": "June to August 2026",
         **gap(b_int[GYN], False), "code": code("section0 / treated(how='interpolated')")},
        {"basis": "area", "measure": "share of waits under 18 weeks, %", "period": "August 2026",
         **gap(a[GYN], True), "code": code("section0 / waiting('pct_within_18_weeks')")},
        {"basis": "area", "measure": "share of waits over 52 weeks, %", "period": "August 2026",
         **gap(c[GYN], False), "code": code("section0 / waiting('share_over_52')")},
    ]
    # treated per 100 waits at the two ends of the area treated-wait gap (why that measure misleads)
    waits = HIST[(HIST.month == NOW) & (HIST.treatment_function_code == GYN)].set_index("icb").total_patients
    rate = {}
    for icb in b_band[GYN]:
        rate[icb] = b_n[(icb, GYN)] / waits[icb] * 100
    rs = pd.Series(rate)
    g = gap(b_band[GYN], False)
    ends = {A.name(i): r1(rs[i]) for i in rs.index if A.name(i) in (g["best"], g["worst"])}
    return {"rows": rows, "treated_per_100_waits": {"ends": ends, "england_middle_area": r1(rs.median()),
                                                     "lowest_two": [A.name(i) for i in rs.nsmallest(2).index]},
            "chosen": "area basis, share of waits under 18 weeks"}


# ----------------------------------------------------------------------------------------------- section 1

def section1():
    a_now = waiting(NOW, "pct_within_18_weeks", log=True)
    a_then = waiting(YEAR_AGO, "pct_within_18_weeks", log=True)
    c_now = waiting(NOW, "share_over_52", log=True)
    b_now, b_n = treated(THREE_NOW, log=True)
    ga, gc, gb = gaps(a_now, True), gaps(c_now, False), gaps(b_now, False)
    ra, rc, rb = ranked(ga), ranked(gc), ranked(gb)
    waits_now = HIST[HIST.month == NOW].set_index(["icb", "treatment_function_code"]).total_patients

    # persistence: the gap on a) and c) every month, and b) on a rolling three months, 24 months
    pa, pc, pb = {}, {}, {}
    for mo in MONTHS24:
        pa[mo] = {d: g["gap"] for d, g in gaps(waiting(mo, "pct_within_18_weeks"), True).items()}
        pc[mo] = {d: g["gap"] for d, g in gaps(waiting(mo, "share_over_52"), False).items()}
        p3 = [str(pd.Period(mo) - k) for k in (2, 1, 0)]
        pb[mo] = {d: g["gap"] for d, g in gaps(treated(p3)[0], False).items()}

    def persistence(table, d):
        df = pd.DataFrame(table)                              # dept x month
        rk = df.rank(ascending=False, axis=0)
        row = df.loc[d].dropna() if d in df.index else pd.Series(dtype=float)
        if row.empty:
            return None
        return {"by_month": {m: r1(v) for m, v in df.loc[d].items()}, "min": r1(row.min()), "median": r1(row.median()),
                "max": r1(row.max()), "months": len(row), "months_in_top5": int((rk.loc[d] <= 5).sum()),
                "latest_vs_median": r1(row.iloc[-1] / row.median()) if row.median() else None,
                "blip": bool(row.iloc[-1] > 1.5 * row.median() or (rk.loc[d] <= 5).sum() < 12)}

    full = []
    for d in sorted(ga, key=lambda d: ra[d]):
        e = {"dept": d, "plain": A.DEPT[d][0], "nhs": A.DEPT[d][1], "rank_a": ra[d], "a": ga[d],
             "a_year_ago": gap(a_then.get(d, {}), True),
             "rank_c": rc.get(d), "c": gc.get(d), "rank_b": rb.get(d), "b": gb.get(d),
             "persistence_a": persistence(pa, d), "persistence_c": persistence(pc, d), "persistence_b": persistence(pb, d)}
        for side in ("best", "worst"):
            icb = next(i for i in a_now[d] if A.name(i) == ga[d][side])
            e["a"][f"{side}_waits"] = int(waits_now[(icb, d)])
        if gb.get(d):
            for side in ("best", "worst"):
                icb = next(i for i in b_now[d] if A.name(i) == gb[d][side])
                e["b"][f"{side}_treated"] = b_n[(icb, d)]
                e["b"][f"{side}_treated_per_100_waits"] = r1(b_n[(icb, d)] / waits_now[(icb, d)] * 100)
        # do the measures agree? Flag when the department sits outside the top seven on c) or b), or when the
        # worst area on a) isn't among the worst three on c)
        why = []
        if rc.get(d) and rc[d] > 7:
            why.append(f"rank {rc[d]} of {len(gc)} on share over 52 weeks")
        if rb.get(d) and rb[d] > 7:
            why.append(f"rank {rb[d]} of {len(gb)} on typical treated wait")
        if not gb.get(d):
            why.append("no typical treated wait (too few areas with 150+ treated: mostly clinic work)")
        worst3_c = pd.Series(c_now[d]).nlargest(3).index.map(A.name).tolist() if d in c_now else []
        if ga[d]["worst"] not in worst3_c:
            why.append(f"worst area on under-18 ({ga[d]['worst']}) is not in the worst three on over-52 "
                       f"({', '.join(worst3_c)})")
        e["worst3_c"] = worst3_c
        e["disagree"] = why
        full.append(e)
    rate = {}
    for (icb, d), n in b_n.items():
        if (icb, d) in waits_now.index:
            rate.setdefault(d, {})[A.name(icb)] = r1(n / waits_now[(icb, d)] * 100)
    return {"departments_ranked_on_a": len(ga), "departments_ranked_on_c": len(gc), "departments_ranked_on_b": len(gb),
            "top5": full[:5], "all": full, "treated_per_100_waits": rate,
            "values": {"a_now": {d: {A.name(i): r1(v) for i, v in x.items()} for d, x in a_now.items()},
                       "a_then": {d: {A.name(i): r1(v) for i, v in x.items()} for d, x in a_then.items()},
                       "c_now": {d: {A.name(i): round(v, 2) for i, v in x.items()} for d, x in c_now.items()},
                       "b_now": {d: {A.name(i): v for i, v in x.items()} for d, x in b_now.items()}},
            "code": code("section1")}


# ----------------------------------------------------------------------------------------------- section 2

def section2():
    out = {}
    for label, mo, three in (("2026-08", NOW, THREE_NOW), ("2025-08", YEAR_AGO, THREE_THEN)):
        a = waiting(mo, "pct_within_18_weeks", [ALL], min_waits=0).get(ALL, {})
        c = waiting(mo, "share_over_52", [ALL], min_waits=0).get(ALL, {})
        b, bn = treated(three, all_depts=True)
        b = b.get(ALL, {})
        h = HIST[(HIST.month == mo) & (HIST.treatment_function_code == ALL)].set_index("icb")
        rows = {}
        for icb in sorted(E54):
            if icb not in h.index:
                continue
            rows[icb] = {"area": A.name(icb), "code": E54[icb], "waits": int(h.loc[icb, "total_patients"]),
                         "over_52": int(h.loc[icb, "over_52_weeks"]), "pct_waits_missing": r1(h.loc[icb, "pct_waits_missing"] or 0),
                         "a": r1(a.get(icb)), "c": round(c[icb], 2) if icb in c else None, "b": b.get(icb),
                         "treated_3m": bn.get((icb, ALL))}
        df = pd.DataFrame(rows).T
        for m, asc in (("a", False), ("c", True), ("b", True)):
            df[f"rank_{m}"] = pd.to_numeric(df[m]).rank(ascending=asc, method="min")
        out[label] = df
    now, then = out["2026-08"], out["2025-08"]
    # "worst / best on all three": ranked again within the areas that have all three, so the ranks share one set
    complete = now[["a", "c", "b"]].apply(pd.to_numeric).dropna()
    full = pd.DataFrame({"rank_a": complete.a.rank(ascending=False, method="min"),
                         "rank_c": complete.c.rank(method="min"), "rank_b": complete.b.rank(method="min")})
    n = len(full)
    q = int(np.ceil(n / 4))
    worst_all = full[(full >= n - q + 1).all(axis=1)].index.tolist()
    best_all = full[(full <= q).all(axis=1)].index.tolist()
    worst5_all = full[(full >= n - 4).all(axis=1)].index.tolist()
    best5_all = full[(full <= 5).all(axis=1)].index.tolist()
    table = []
    for icb, r in now.sort_values("rank_a").iterrows():
        t = then.loc[icb] if icb in then.index else None
        table.append({**{k: (None if pd.isna(v) else (int(v) if k.startswith("rank") else v)) for k, v in r.items()},
                      "a_2025": None if t is None or pd.isna(t["a"]) else t["a"],
                      "c_2025": None if t is None or pd.isna(t["c"]) else t["c"],
                      "b_2025": None if t is None or pd.isna(t["b"]) else t["b"],
                      "rank_a_2025": None if t is None or pd.isna(t["rank_a"]) else int(t["rank_a"])})
    agree = spearman(pd.to_numeric(now.a), pd.to_numeric(now.c))
    agree_b = spearman(pd.to_numeric(now.a), pd.to_numeric(now.b))
    return {"table": table, "areas_ranked_all_three": int(n), "quarter": q,
            "worst_on_all_three_bottom_quarter": [A.name(i) for i in worst_all],
            "best_on_all_three_top_quarter": [A.name(i) for i in best_all],
            "worst_on_all_three_bottom_five": [A.name(i) for i in worst5_all],
            "best_on_all_three_top_five": [A.name(i) for i in best5_all],
            "excluded_2026": [A.name(i) for i, r in now.iterrows() if pd.isna(r.a)],
            "excluded_2025": [A.name(i) for i, r in then.iterrows() if pd.isna(r.a)],
            "spearman_a_vs_c": agree, "spearman_a_vs_b": agree_b,
            "england_commissioner_basis_check": int(HIST[(HIST.month == NOW) & (HIST.treatment_function_code == ALL)].total_patients.sum()),
            "code": code("section2")}


# ----------------------------------------------------------------------------------------------- section 3

def section3():
    pairs = sorted(A.neighbours())
    a = waiting(NOW, "pct_within_18_weeks", min_waits=A.MIN_WAITS)
    waits = HIST[HIST.month == NOW].set_index(["icb", "treatment_function_code"]).total_patients
    overall, by_dept, excluded = [], [], []
    for x, y in pairs:
        for d in [ALL] + list(A.DEPT):
            vx, vy = a.get(d, {}).get(x), a.get(d, {}).get(y)
            if vx is None or vy is None:
                if d == ALL:
                    excluded.append((A.name(x), A.name(y)))
                continue
            hi, lo = (x, y) if vx >= vy else (y, x)
            e = {"better": A.name(hi), "better_code": E54[hi], "better_value": r1(a[d][hi]), "better_waits": int(waits[(hi, d)]),
                 "worse": A.name(lo), "worse_code": E54[lo], "worse_value": r1(a[d][lo]), "worse_waits": int(waits[(lo, d)]),
                 "diff": r1(abs(vx - vy)), "dept": d, "plain": "All departments" if d == ALL else A.DEPT[d][0]}
            (overall if d == ALL else by_dept).append(e)
    overall.sort(key=lambda e: -e["diff"])
    by_dept.sort(key=lambda e: -e["diff"])
    distinct, seen = [], set()
    for e in by_dept:
        k = tuple(sorted((e["better"], e["worse"])))
        if k not in seen:
            seen.add(k)
            distinct.append(e)
    c = waiting(NOW, "share_over_52")
    for e in overall[:10] + by_dept[:20]:
        rev = {A.name(i): i for i in E54}
        d = e["dept"]
        e["better_over52"] = round(c.get(d, {}).get(rev[e["better"]], np.nan), 1) if rev[e["better"]] in c.get(d, {}) else None
        e["worse_over52"] = round(c.get(d, {}).get(rev[e["worse"]], np.nan), 1) if rev[e["worse"]] in c.get(d, {}) else None
    return {"pairs": len(pairs), "excluded_pairs_all_departments": excluded, "top10_all_departments": overall[:10],
            "all_departments": overall, "top10_by_department": by_dept[:10], "top10_by_department_distinct_pairs": distinct[:10],
            "pair_department_combinations_compared": len(by_dept), "code": code("section3")}


# ----------------------------------------------------------------------------------------------- section 5

def section5():
    out = {}
    for m, col in (("c", "share_over_52"), ("a", "pct_within_18_weeks")):
        v = waiting(NOW, col, [GYN, MOUTH])
        g, o = v.get(GYN, {}), v.get(MOUTH, {})
        both = sorted(set(g) & set(o))
        out[m] = {"gynaecology": {A.name(i): r1(x) if m == "a" else round(x, 2) for i, x in g.items()},
                  "mouth_and_jaw": {A.name(i): r1(x) if m == "a" else round(x, 2) for i, x in o.items()},
                  "codes": {A.name(i): E54[i] for i in set(g) | set(o)},
                  "spearman": spearman([g[i] for i in both], [o[i] for i in both]),
                  "areas_both": len(both), "areas_gyn": len(g), "areas_mouth": len(o),
                  "range_gyn": [r1(min(g.values())), r1(max(g.values()))],
                  "range_mouth": [r1(min(o.values())), r1(max(o.values()))]}
        gs, os_ = pd.Series({i: g[i] for i in both}), pd.Series({i: o[i] for i in both})
        worst = (lambda s: s.nlargest(5)) if m == "c" else (lambda s: s.nsmallest(5))
        out[m]["worst5_gyn"] = [A.name(i) for i in worst(gs).index]
        out[m]["worst5_mouth"] = [A.name(i) for i in worst(os_).index]
        out[m]["overlap_worst5"] = sorted(set(out[m]["worst5_gyn"]) & set(out[m]["worst5_mouth"]))
    out["code"] = code("section5")
    return out


def main():
    facts = {"basis": "where patients live: today's 36 ICBs, commissioner basis (NONC left out)", "month": NOW,
             "year_ago": YEAR_AGO, "treated_months": THREE_NOW, "rules": {
                 "min_waits": A.MIN_WAITS, "min_treated": A.MIN_TREATED, "min_areas_to_rank": 10,
                 "missing_data_limit_pct": A.AREA_GAP_LIMIT, "frimley_areas_left_out_before": "2026-04"},
             "area_codes": {A.name(i): c for i, c in E54.items()},
             "departments": {d: {"plain": p, "nhs": n} for d, (p, n) in A.DEPT.items()}}
    facts["s0_gynaecology_bases"] = section0()
    facts["s1_lotteries"] = section1()
    facts["s2_overall_by_area"] = section2()
    facts["s3_neighbours"] = section3()
    facts["s5_gyn_vs_mouth"] = section5()
    facts["dropped"] = {k: {"count": len(v), "examples": v[:15]} for k, v in DROPPED.items()}
    (HERE / "facts_core.json").write_text(json.dumps(facts, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    report(facts)


def report(f):
    print("\n== 0. Gynaecology's best-worst gap on every basis")
    for r in f["s0_gynaecology_bases"]["rows"]:
        b = r.get("fastest") or r.get("best")
        bv = r.get("fastest_weeks", r.get("best_value"))
        w = r.get("slowest") or r.get("worst")
        wv = r.get("slowest_weeks", r.get("worst_value"))
        print(f"  {r['basis']:<5} {r['measure']:<58} gap {r.get('gap_weeks', r.get('gap'))}: {b} {bv} vs {w} {wv}")
    print("  treated per 100 waits:", f["s0_gynaecology_bases"]["treated_per_100_waits"])
    s1 = f["s1_lotteries"]
    print(f"\n== 1. Departments ranked by gap on share under 18 weeks ({s1['departments_ranked_on_a']} departments)")
    for e in s1["all"]:
        a, c, b = e["a"], e["c"] or {}, e["b"] or {}
        pa = e["persistence_a"]
        print(f"  {e['rank_a']:>2} {e['plain']:<22} a {a['gap']:>5} ({a['best']} {a['best_value']} / {a['worst']} {a['worst_value']}) "
              f"| c #{e['rank_c']} {c.get('gap')} ({c.get('best')} {c.get('best_value')} / {c.get('worst')} {c.get('worst_value')}) "
              f"| b #{e['rank_b']} {b.get('gap')} | a top5 {pa['months_in_top5']}/{pa['months']} min {pa['min']} med {pa['median']} max {pa['max']}")
        if e["disagree"]:
            print("       disagree:", "; ".join(e["disagree"]))
    s2 = f["s2_overall_by_area"]
    print("\n== 2. All departments by area (rank 1 = best)")
    for r in s2["table"]:
        print(f"  {r['area']:<40} a {r['a']} (#{r['rank_a']}; 2025 {r['a_2025']}) c {r['c']} (#{r['rank_c']}; 2025 {r['c_2025']}) "
              f"b {r['b']} (#{r['rank_b']}; 2025 {r['b_2025']})  missing {r['pct_waits_missing']}%")
    for k in ("worst_on_all_three_bottom_quarter", "best_on_all_three_top_quarter", "worst_on_all_three_bottom_five",
              "best_on_all_three_top_five", "excluded_2026", "excluded_2025", "spearman_a_vs_c", "spearman_a_vs_b"):
        print(f"  {k}: {s2[k]}")
    s3 = f["s3_neighbours"]
    print(f"\n== 3. Neighbours ({s3['pairs']} pairs; excluded: {s3['excluded_pairs_all_departments']})")
    for e in s3["top10_all_departments"]:
        print(f"  all  {e['better']} {e['better_value']} vs {e['worse']} {e['worse_value']}: {e['diff']}")
    for e in s3["top10_by_department_distinct_pairs"]:
        print(f"  dept {e['plain']}: {e['better']} {e['better_value']} ({e['better_waits']:,}) vs {e['worse']} {e['worse_value']} ({e['worse_waits']:,}): {e['diff']}")
    s5 = f["s5_gyn_vs_mouth"]
    print("\n== 5. Gynaecology vs mouth and jaw")
    for m in ("c", "a"):
        x = s5[m]
        print(f"  {m}: spearman {x['spearman']}  gyn range {x['range_gyn']} mouth range {x['range_mouth']}  "
              f"worst5 gyn {x['worst5_gyn']} mouth {x['worst5_mouth']} overlap {x['overlap_worst5']}")
    print("\ndropped:", {k: v["count"] for k, v in f["dropped"].items()})


if __name__ == "__main__":
    main()
