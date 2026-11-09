"""Postcode lottery rerun (31 October 2026): look wider than "mouth and jaw has the biggest gap".

Run from the project folder, after compute.py and analyse.py:
    .venv/bin/python -W ignore out/postcode-lottery/rerun.py
Uses the same measures, exclusions and small-number rules as analyse.py (imported, not copied), and writes rerun.json:
  - every department ranked on all three measures, and whether the ranking changes by measure
  - the most striking neighbouring pair across all departments, on each measure
  - persistence for every department on all three measures, September 2024 to August 2026: held or new
  - repeat worst and best areas across departments
  - gynaecology in detail, including Leicestershire August 2025 against August 2026
  - whether each department's gap on a) has narrowed or widened in a year
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import analyse as A  # noqa: E402

PROJECT = A.PROJECT
MONTHS = [str(p) for p in pd.period_range("2024-09", A.NOW, freq="M")]
MEASURES = {"a_share_under_18": True, "b_admitted_median_weeks": False, "c_share_over_52": False}  # True: higher is better


def main():
    hist = pd.read_csv(PROJECT / "data/processed/rtt/area_history.csv")
    hist = hist[(hist.icb != "Unknown") & hist.treatment_function_code.isin(A.DEPT)]
    hist["share_over_52"] = hist.over_52_weeks / hist.total_patients * 100
    flag = hist.set_index(["month", "icb", "treatment_function_code"]).pct_waits_missing.fillna(0)

    def usable(month, icb, dept):
        if icb in A.FRIMLEY and month < "2026-04":
            return False
        return flag.get((month, icb, dept), 0) <= A.AREA_GAP_LIMIT

    def waiting(month, col):
        vals = defaultdict(dict)
        for r in hist[hist.month == month].itertuples():
            if r.total_patients >= A.MIN_WAITS and usable(month, r.icb, r.treatment_function_code):
                vals[r.treatment_function_code][r.icb] = getattr(r, col)
        return vals

    adm = pd.read_csv(A.D / "admitted_area.csv")
    adm = adm[(adm.area != "Unknown") & adm["Treatment Function Code"].isin(A.DEPT)]
    upper = A.band_upper_weeks(adm.columns)
    bands = list(upper)

    def admitted(months):
        g = adm[adm.month.isin(months)].groupby(["area", "Treatment Function Code"])[bands].sum()
        vals, counts = defaultdict(dict), {}
        for (icb, d), row in g.iterrows():
            n = int(row.sum())
            if n >= A.MIN_TREATED and all(usable(m, icb, d) for m in months):
                vals[d][icb] = A.median_week(row, upper)
                counts[(icb, d)] = n
        return vals, counts

    now = {"a_share_under_18": waiting(A.NOW, "pct_within_18_weeks"), "c_share_over_52": waiting(A.NOW, "share_over_52")}
    now["b_admitted_median_weeks"], b_counts = admitted(A.THREE)
    a_then = waiting(A.YEAR_AGO, "pct_within_18_weeks")
    gaps = {m: A.gap_table(now[m], "share_under_18" if hi else "x") for m, hi in MEASURES.items()}

    # 1. Rank of every department on each measure (1 = biggest gap)
    rank = {m: {d: i + 1 for i, (d, _) in enumerate(sorted(g.items(), key=lambda kv: -kv[1]["gap"]))} for m, g in gaps.items()}
    rank_table = {A.DEPT[d][0]: {m: rank[m].get(d) for m in MEASURES} for d in A.DEPT}

    # 2. Neighbouring pairs, every department, every measure; top ten each
    pairs = A.neighbours()
    pair_rows = {m: [] for m in MEASURES}
    for m, hi in MEASURES.items():
        for d, by in now[m].items():
            if len(by) < 10:
                continue
            for a, b in pairs:
                if a in by and b in by:
                    good, bad = (a, b) if (by[a] >= by[b]) == hi else (b, a)
                    row = {"dept": A.DEPT[d][0], "better": A.name(good), "better_value": round(by[good], 1),
                           "worse": A.name(bad), "worse_value": round(by[bad], 1), "gap": round(abs(by[a] - by[b]), 1)}
                    if m == "b_admitted_median_weeks":
                        row["treated_better"], row["treated_worse"] = b_counts[(good, d)], b_counts[(bad, d)]
                    pair_rows[m].append(row)
        pair_rows[m] = sorted(pair_rows[m], key=lambda r: -r["gap"])[:10]

    # 3. Persistence: every department, every measure, every month
    series = {m: {} for m in MEASURES}
    for mo in MONTHS:
        g_a = A.gap_table(waiting(mo, "pct_within_18_weeks"), "share_under_18")
        g_c = A.gap_table(waiting(mo, "share_over_52"), "x")
        p3 = [str(pd.Period(mo) - k) for k in (2, 1, 0)]
        g_b = A.gap_table(admitted(p3)[0], "x")
        for m, g in (("a_share_under_18", g_a), ("b_admitted_median_weeks", g_b), ("c_share_over_52", g_c)):
            for d in A.DEPT:
                series[m].setdefault(d, {})[mo] = g.get(d, {}).get("gap")
    persistence = {}
    for m in MEASURES:
        df = pd.DataFrame(series[m]).T
        ranks = df.rank(ascending=False, axis=0)
        first, last = MONTHS[:12], MONTHS[12:]
        persistence[m] = {}
        for d in df.index:
            row = df.loc[d].dropna()
            if len(row) < 12:
                continue
            top5_first, top5_last = int((ranks.loc[d, first] <= 5).sum()), int((ranks.loc[d, last] <= 5).sum())
            status = ("held" if top5_first >= 9 and top5_last >= 9 else
                      "new" if top5_first <= 3 and top5_last >= 6 else
                      "fading" if top5_first >= 6 and top5_last <= 3 else "in and out" if top5_first + top5_last else "never top five")
            persistence[m][A.DEPT[d][0]] = {"min": round(row.min(), 1), "median": round(row.median(), 1), "max": round(row.max(), 1),
                                            "sep_2024": df.loc[d, MONTHS[0]], "aug_2026": df.loc[d, MONTHS[-1]],
                                            "top5_first_12": top5_first, "top5_last_12": top5_last, "status": status}

    # 4. Repeat worst and best: appearances in the worst three and best three, each measure, plus all measures together
    repeat = {}
    together_w, together_b = defaultdict(int), defaultdict(int)
    for m, hi in MEASURES.items():
        worst, best = defaultdict(list), defaultdict(list)
        n = 0
        for d, by in now[m].items():
            if len(by) < 10:
                continue
            n += 1
            s = pd.Series(by).sort_values(ascending=not hi)
            for i in s.index[:3]:
                best[A.name(i)].append(A.DEPT[d][0])
            for i in s.index[-3:]:
                worst[A.name(i)].append(A.DEPT[d][0])
        for k, v in worst.items():
            together_w[k] += len(v)
        for k, v in best.items():
            together_b[k] += len(v)
        repeat[m] = {"departments": n,
                     "worst": [(k, len(v), v) for k, v in sorted(worst.items(), key=lambda kv: -len(kv[1]))[:6]],
                     "best": [(k, len(v), v) for k, v in sorted(best.items(), key=lambda kv: -len(kv[1]))[:6]]}
    repeat["all_measures"] = {"slots": sum(repeat[m]["departments"] * 3 for m in MEASURES),
                              "worst": sorted(together_w.items(), key=lambda kv: -kv[1])[:6],
                              "best": sorted(together_b.items(), key=lambda kv: -kv[1])[:6]}

    # 5. Gynaecology in detail
    G = "C_502"
    leics = "NHS LEICESTER, LEICESTERSHIRE AND RUTLAND INTEGRATED CARE BOARD"
    bsol = "NHS BIRMINGHAM AND SOLIHULL INTEGRATED CARE BOARD"
    def area_row(month, icb, dept):
        r = hist[(hist.month == month) & (hist.icb == icb) & (hist.treatment_function_code == dept)].iloc[0]
        return {"waits": int(r.total_patients), "share_under_18": round(r.pct_within_18_weeks, 1),
                "over_52": int(r.over_52_weeks), "share_over_52": round(r.share_over_52, 1),
                "pct_waits_missing": round(float(r.pct_waits_missing or 0), 2)}
    b_series = {mo: {} for mo in MONTHS}
    for mo in MONTHS:
        p3 = [str(pd.Period(mo) - k) for k in (2, 1, 0)]
        v = admitted(p3)[0][G]
        b_series[mo] = {"leics": v.get(leics), "bsol": v.get(bsol)}
    gyn = {"b": gaps["b_admitted_median_weeks"][G], "rank": {m: (rank[m][G], len(gaps[m])) for m in MEASURES},
           "a": gaps["a_share_under_18"][G], "c": gaps["c_share_over_52"][G],
           "treated": {"Birmingham and Solihull": b_counts[(bsol, G)], "Leicestershire": b_counts[(leics, G)]},
           "leicestershire": {"aug_2025": area_row(A.YEAR_AGO, leics, G), "aug_2026": area_row(A.NOW, leics, G)},
           "birmingham": {"aug_2025": area_row(A.YEAR_AGO, bsol, G), "aug_2026": area_row(A.NOW, bsol, G)},
           "leics_rank_a_now": int(pd.Series(now["a_share_under_18"][G]).rank(ascending=False)[leics]),
           "leics_rank_c_now": int(pd.Series(now["c_share_over_52"][G]).rank(ascending=False)[leics]),
           "areas_a": len(now["a_share_under_18"][G]),
           "b_by_month": b_series}

    # 6. Has each department's gap on a) narrowed in a year? And the England-wide spread
    then_g = A.gap_table(a_then, "share_under_18")
    narrowing = {A.DEPT[d][0]: {"aug_2025": then_g[d]["gap"], "aug_2026": g["gap"]} for d, g in gaps["a_share_under_18"].items() if d in then_g}

    out = {"rank_table": rank_table, "pairs": pair_rows, "persistence": persistence, "repeat": repeat, "gynaecology": gyn,
           "gap_a_year_on_year": narrowing}
    (HERE / "rerun.json").write_text(json.dumps(out, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))

    print("== rank of each department's gap (1 = biggest): a / b / c")
    for d, r in rank_table.items():
        print(f"  {d:<24} {r['a_share_under_18']} / {r['b_admitted_median_weeks']} / {r['c_share_over_52']}")
    for m in MEASURES:
        print(f"\n== top neighbouring pairs, {m}")
        for r in pair_rows[m][:6]:
            print("  ", r)
    for m in MEASURES:
        print(f"\n== persistence, {m}")
        for d, p in sorted(persistence[m].items(), key=lambda kv: -(kv[1]["top5_first_12"] + kv[1]["top5_last_12"])):
            if p["status"] != "never top five":
                print(f"  {d:<24} {p['status']:<12} top5 {p['top5_first_12']}+{p['top5_last_12']}/24  sep24 {p['sep_2024']} aug26 {p['aug_2026']}  min {p['min']} med {p['median']} max {p['max']}")
    print("\n== repeat worst / best")
    for m, r in repeat.items():
        print(f"  {m}: worst {[(k, n) for k, n, *_ in r['worst']]}\n  {' ' * len(m)}  best  {[(k, n) for k, n, *_ in r['best']]}")
    print("\n== gynaecology")
    print(json.dumps({k: v for k, v in gyn.items() if k != "b_by_month"}, indent=1, default=str))
    print("  b by month (Leics, BSol):", {mo: (v["leics"], v["bsol"]) for mo, v in b_series.items()})
    print("\n== gap on a) year on year:", narrowing)


if __name__ == "__main__":
    main()
