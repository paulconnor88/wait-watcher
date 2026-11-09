"""The five questions about the list's shape, April 2024 to August 2026. Reads out/list-shape-2026/data (compute.py).

Run from the project folder:
    .venv/bin/python -W ignore out/list-shape-2026/analyse.py
Writes out/list-shape-2026/facts.json and prints the numbers behind findings.md.
"""
import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
sys.path.insert(0, str(PROJECT / "kitchen"))
from make_findings import AREA_GAP_LIMIT, short_icb  # noqa: E402

D = HERE / "data"
THEN, NOW = "2025-08", "2026-08"
# Trusts that sent no waiting-list figures in some months of the window (NHS England's Missing data adjustments):
# Sheffield from July 2025, Torbay from March 2026, Plymouth from June 2026, Northampton General from July 2026.
MISSING = {"RHQ": "Sheffield Teaching Hospitals", "RA9": "Torbay and South Devon", "RK9": "University Hospitals Plymouth",
           "RNS": "Northampton General"}
SHARP = 0.10          # a one-month fall of 10% or more in a trust's waits over 18 weeks...
SHARP_MIN = 1000      # ...and at least 1,000 waits, is flagged as a possible list clean-up


def pct(a, b):
    return round(a / b * 100, 2)


def main():
    eng = pd.read_csv(D / "england.csv")
    prov = pd.read_csv(D / "provider.csv")
    dept = pd.read_csv(D / "treatment.csv")
    area = pd.read_csv(D / "area.csv")
    for df in (eng, prov, dept, area):
        df["over_18"] = df["w18_52"] + df["over_52"]
    facts = {"window": [eng.month.min(), eng.month.max()], "months": len(eng)}

    # ---------- 1. Bands over time ----------
    e = eng.set_index("month")
    facts["1_england"] = e[["waits", "up_to_18", "w18_52", "over_52", "new_waits", "completed"]].to_dict("index")
    t, n = e.loc[THEN], e.loc[NOW]
    facts["1_change_year"] = {k: int(n[k] - t[k]) for k in ("waits", "up_to_18", "w18_52", "over_52", "over_18")}
    facts["1_share_up_to_18"] = {THEN: pct(t.up_to_18, t.waits), NOW: pct(n.up_to_18, n.waits)}
    monthly = e[["up_to_18", "w18_52", "over_52"]].diff()
    facts["1_biggest_monthly_moves"] = {c: {"month": monthly[c].abs().idxmax(), "change": int(monthly.loc[monthly[c].abs().idxmax(), c])}
                                        for c in ("up_to_18", "w18_52", "over_52")}

    # Like for like: the same trusts in both Augusts (without the four with gaps), all rows
    keep = ~prov.provider.isin(MISSING)
    p_then = prov[(prov.month == THEN) & keep]; p_now = prov[(prov.month == NOW) & keep]
    lfl = {m: {"waits": int(d.waits.sum()), "up_to_18": int(d.up_to_18.sum()), "over_18": int(d.over_18.sum()),
               "over_52": int(d.over_52.sum()), "share_up_to_18": pct(d.up_to_18.sum(), d.waits.sum())}
           for m, d in ((THEN, p_then), (NOW, p_now))}
    gone = prov[(prov.month == THEN) & prov.provider.isin(MISSING)]
    facts["1_like_for_like"] = {**lfl, "note": "all rows, excluding the four trusts with missing months in both Augusts",
                                "missing_trusts_aug25": {r.provider: {"waits": int(r.waits), "over_18": int(r.over_18), "over_52": int(r.over_52)}
                                                         for r in gone.itertuples()}}

    # ---------- 2. Where the fall in long waits happened ----------
    def change_by(df, key, label):
        a = df[df.month == THEN].groupby(key)[["waits", "over_18", "over_52", "up_to_18"]].sum()
        b = df[df.month == NOW].groupby(key)[["waits", "over_18", "over_52", "up_to_18"]].sum()
        j = a.join(b, lsuffix="_then", rsuffix="_now", how="outer").fillna(0)
        j["over_18_change"] = j.over_18_now - j.over_18_then
        j["over_52_change"] = j.over_52_now - j.over_52_then
        j["share_then"] = j.up_to_18_then / j.waits_then * 100
        j["share_now"] = j.up_to_18_now / j.waits_now * 100
        return j

    pc = change_by(prov[keep], ["provider", "name"], "trust")
    pc = pc[(pc.waits_then > 0) & (pc.waits_now > 0)]             # in both Augusts (merged trusts drop out)
    total_fall_18 = -pc.over_18_change.sum(); total_fall_52 = -pc.over_52_change.sum()
    top = pc.sort_values("over_18_change").head(10)
    rank = pc.sort_values("over_18_change")
    cum = (-rank.over_18_change).cumsum()
    facts["2_trusts"] = {
        "trusts_in_both": len(pc), "over_18_fall": int(total_fall_18), "over_52_fall": int(total_fall_52),
        "top10_over_18": [{"trust": n_, "code": c, "fall": int(-r.over_18_change), "share_of_fall": pct(-r.over_18_change, total_fall_18)}
                          for (c, n_), r in top.iterrows()],
        "top10_share_of_fall": pct(-top.over_18_change.sum(), total_fall_18),
        "trusts_for_half_of_fall": int((cum < total_fall_18 / 2).sum() + 1),
        "trusts_over_18_down": int((pc.over_18_change < 0).sum()), "trusts_over_18_up": int((pc.over_18_change > 0).sum()),
        "trusts_over_52_down": int((pc.over_52_change < 0).sum()), "trusts_over_52_up": int((pc.over_52_change > 0).sum()),
    }
    dc = change_by(dept, ["code", "name"], "dept")
    dc = dc[~dc.index.get_level_values(0).isin(["X02", "X03", "X04", "X05", "X06"])]     # the "other" groups
    facts["2_departments"] = [{"dept": n_, "over_18_change": int(r.over_18_change), "over_52_change": int(r.over_52_change),
                               "share_then": round(r.share_then, 1), "share_now": round(r.share_now, 1)}
                              for (c, n_), r in dc.sort_values("over_18_change").iterrows()]
    # Areas: comparable ones only (no missing hospitals in either August, not Frimley-affected, not "Unknown")
    hist = pd.read_csv(PROJECT / "data/processed/rtt/area_history.csv")
    hist = hist[hist.treatment_function_code == "C_999"].set_index(["month", "icb"])
    frimley = {"NHS THAMES VALLEY INTEGRATED CARE BOARD", "NHS SURREY AND SUSSEX INTEGRATED CARE BOARD",
               "NHS HAMPSHIRE AND ISLE OF WIGHT INTEGRATED CARE BOARD"}
    ac = change_by(area, "area", "area")
    ok = [a for a in ac.index if a != "Unknown" and a in hist.loc[NOW].index and a in hist.loc[THEN].index
          and hist.loc[(NOW, a), "pct_waits_missing"] <= AREA_GAP_LIMIT and hist.loc[(THEN, a), "pct_waits_missing"] <= AREA_GAP_LIMIT
          and a not in frimley]
    acc = ac.loc[ok]
    facts["2_areas"] = [{"area": short_icb(a), "over_18_change": int(r.over_18_change), "over_52_change": int(r.over_52_change),
                         "share_then": round(r.share_then, 1), "share_now": round(r.share_now, 1)}
                        for a, r in acc.sort_values("over_18_change").iterrows()]

    # ---------- 3. Inflow ----------
    # Like for like: all trusts except the four with missing months, all 29 months
    lf = prov[keep].groupby("month")[["new_waits", "completed", "waits", "up_to_18", "over_18"]].sum()
    yr = lambda s, a, b: int(s.loc[a:b].sum())
    facts["3_inflow"] = {
        "new_waits_sep24_aug25": yr(lf.new_waits, "2024-09", "2025-08"), "new_waits_sep25_aug26": yr(lf.new_waits, "2025-09", "2026-08"),
        "completed_sep24_aug25": yr(lf.completed, "2024-09", "2025-08"), "completed_sep25_aug26": yr(lf.completed, "2025-09", "2026-08"),
        "new_waits_may_aug25": yr(lf.new_waits, "2025-05", "2025-08"), "new_waits_may_aug26": yr(lf.new_waits, "2026-05", "2026-08"),
        "note": "all rows, excluding the four trusts with missing months; new waits = new RTT periods",
    }
    # Flow arithmetic: list change = new waits - completed - everything else that leaves (removals, validation, data).
    flow = lf.copy()
    flow["other_outflow"] = flow.waits.shift(1) + flow.new_waits - flow.completed - flow.waits
    facts["3_other_outflow_by_month"] = {m: int(v) for m, v in flow.other_outflow.dropna().items()}
    facts["3_other_outflow_year"] = {"sep24_aug25": yr(flow.other_outflow, "2024-09", "2025-08"),
                                     "sep25_aug26": yr(flow.other_outflow, "2025-09", "2026-08")}
    ers = pd.read_csv(PROJECT / "data/processed/ers/asi_specialty.csv")
    em = ers.groupby("month")[["total_asis", "dbs_bookings"]].sum()
    facts["3_ers"] = {"bookings_sep24_aug25": yr(em.dbs_bookings, "2024-09", "2025-08"), "bookings_sep25_aug26": yr(em.dbs_bookings, "2025-09", "2026-08"),
                      "slot_issues_sep24_aug25": yr(em.total_asis, "2024-09", "2025-08"), "slot_issues_sep25_aug26": yr(em.total_asis, "2025-09", "2026-08"),
                      "last_month": em.index.max()}

    # ---------- 4. Sharp one-month drops at trust level ----------
    p = prov[keep].sort_values(["provider", "month"]).copy()
    p["prev_over_18"] = p.groupby("provider").over_18.shift(1)
    p["prev_month"] = p.groupby("provider").month.shift(1)
    p["expected_prev"] = (pd.PeriodIndex(p.month, freq="M") - 1).astype(str)
    p = p[p.prev_month == p.expected_prev]
    p["drop"] = p.prev_over_18 - p.over_18
    sharp = p[(p["drop"] >= SHARP_MIN) & (p["drop"] >= SHARP * p.prev_over_18)]
    yr_sharp = sharp[(sharp.month >= "2025-09") & (sharp.month <= NOW)]
    lfl_fall = lfl[THEN]["over_18"] - lfl[NOW]["over_18"]
    facts["4_sharp_drops"] = {
        "rule": f"a trust's waits over 18 weeks fell by at least {SHARP:.0%} and at least {SHARP_MIN:,} in one month (trusts with missing months excluded)",
        "count_29_months": len(sharp), "waits_29_months": int(sharp["drop"].sum()),
        "count_year": len(yr_sharp), "waits_year": int(yr_sharp["drop"].sum()),
        "like_for_like_over_18_fall_year": int(lfl_fall),
        "share_of_year_fall": pct(yr_sharp["drop"].sum(), lfl_fall),
        "by_month": {m: {"trusts": int(g.provider.nunique()), "waits": int(g["drop"].sum())} for m, g in sharp.groupby("month")},
        "largest": [{"trust": r.name, "month": r.month, "drop": int(r.drop), "from": int(r.prev_over_18)}
                    for r in sharp.sort_values("drop", ascending=False).head(10).itertuples()],
    }
    # March 2026 on its own
    mar = p[p.month == "2026-03"]
    facts["4_march_2026"] = {"over_18_fall_all_trusts": int(mar["drop"].sum()), "trusts_falling": int((mar["drop"] > 0).sum()),
                             "trusts_rising": int((mar["drop"] < 0).sum()),
                             "sharp_share_of_march_fall": pct(sharp[sharp.month == "2026-03"]["drop"].sum(), mar["drop"].sum())}

    # ---------- 5. Spread ----------
    facts["5_spread"] = {
        "areas_compared": len(acc), "areas_share_up": int((acc.share_now > acc.share_then).sum()),
        "areas_over_52_down": int((acc.over_52_change < 0).sum()),
        "depts_compared": len(dc), "depts_share_up": int((dc.share_now > dc.share_then).sum()),
        "depts_over_52_down": int((dc.over_52_change < 0).sum()),
        "trusts_compared": len(pc), "trusts_share_up": int((pc.share_now > pc.share_then).sum()),
        "trusts_share_down": int((pc.share_now < pc.share_then).sum()),
    }
    (HERE / "facts.json").write_text(json.dumps(facts, indent=1, default=str))
    show = {k: v for k, v in facts.items() if k not in ("1_england", "2_departments", "2_areas", "3_other_outflow_by_month")}
    print(json.dumps(show, indent=1, default=str))
    print("departments:"); [print("  ", d) for d in facts["2_departments"]]
    print("areas (first 5, last 5):"); [print("  ", a) for a in facts["2_areas"][:5] + facts["2_areas"][-5:]]
    print("other outflow by month:", facts["3_other_outflow_by_month"])


if __name__ == "__main__":
    main()
