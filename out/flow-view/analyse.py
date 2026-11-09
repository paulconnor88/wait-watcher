"""Flow view (level one): the five analysis questions. Writes out/flow-view/facts.json and prints the working.

Run from the project folder, after compute.py:
    .venv/bin/python -W ignore out/flow-view/analyse.py

Derived measures (per unit and month):
  treated         = treated_adm + treated_non (completed pathways: admitted plus non-admitted)
  net_flow        = referrals_in - treated (positive: more joined than left through treatment; the list is filling)
  list_change     = waiting(t) - waiting(t-1)
  other_removals  = net_flow - list_change = waiting(t-1) + referrals_in - treated - waiting(t)
                    (NHS England's "derived unreported removals"; people who left for reasons other than a recorded
                    clock stop: validation, moving, declining, dying, going private; and any reporting noise)
  months_to_clear = waiting / mean(treated over the latest three months), "at today's rate of treatment"
Exclusions as the postcode lottery method: areas use today's 36 ICBs, NONC and "Unknown" left out, Frimley areas left
out before April 2026, area x month left out where hospitals that sent no figures held over 2% of its waits; providers
leave out the kitchen's "check before using" list and the four trusts with missing months. Small numbers: under 1,000
waiting or under 150 treated in three months -> "too few to report".
"""
import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
sys.path.insert(0, str(PROJECT / "kitchen"))
sys.path.insert(0, str(PROJECT / "out" / "postcode-lottery"))
from make_findings import AREA_GAP_LIMIT, short_icb  # noqa: E402
from analyse import DEPT, FRIMLEY, MISSING_TRUSTS  # noqa: E402  (postcode lottery's department names and rules)

D = HERE / "data"
NOW, YEAR_AGO = "2026-08", "2025-08"
LAST12 = [str(p) for p in pd.period_range("2025-09", NOW, freq="M")]
PREV12 = [str(p) for p in pd.period_range("2024-09", "2025-08", freq="M")]
MIN_WAITS, MIN_TREATED3 = 1000, 150


def derive(df, keys):
    """Add list_change, other_removals and months_to_clear along the month axis within each unit."""
    df = df.sort_values(keys + ["month"]).copy()
    g = df.groupby(keys, sort=False)
    df["waiting_prev"] = g.waiting.shift(1)
    df["net_flow"] = df.referrals_in - df.treated
    df["list_change"] = df.waiting - df.waiting_prev
    df["other_removals"] = df.net_flow - df.list_change
    df["treated_3m"] = g.treated.transform(lambda s: s.rolling(3).mean())
    df["months_to_clear"] = df.waiting / df.treated_3m
    df["share_u18"] = df.waiting_u18 / df.waiting * 100
    return df[df.month >= "2024-04"]


def r1(x):
    return None if pd.isna(x) else round(float(x), 1)


def main():
    eng = derive(pd.read_csv(D / "england.csv"), ["dept"])
    area = derive(pd.read_csv(D / "area.csv"), ["area", "dept"])
    prov = derive(pd.read_csv(D / "provider.csv"), ["provider", "provider_name", "dept"])
    facts = {"period": ["2024-04", NOW], "last12": [LAST12[0], LAST12[-1]], "prev12": [PREV12[0], PREV12[-1]]}

    # ---- Q1 England, all departments
    e = eng[eng.dept == "C_999"].set_index("month")
    cols = ["referrals_in", "treated_adm", "treated_non", "treated", "waiting", "net_flow", "list_change", "other_removals",
            "months_to_clear", "share_u18"]
    facts["england_by_month"] = {m: {c: r1(v) for c, v in r[cols].items()} for m, r in e.iterrows()}
    def window(ms):
        w = e.loc[ms]
        return {"referrals_in": int(w.referrals_in.sum()), "treated": int(w.treated.sum()), "net_flow": int(w.net_flow.sum()),
                "list_change": int(w.list_change.sum()), "other_removals": int(w.other_removals.sum()),
                "filling_months": int((w.net_flow > 0).sum()), "months": len(w),
                "other_removals_pct_of_leavers": round(w.other_removals.sum() / (w.treated.sum() + w.other_removals.sum()) * 100, 1)}
    facts["england_last12"], facts["england_prev12"] = window(LAST12), window(PREV12)
    facts["england_now"] = {"waiting": int(e.loc[NOW, "waiting"]), "months_to_clear": r1(e.loc[NOW, "months_to_clear"]),
                            "months_to_clear_year_ago": r1(e.loc[YEAR_AGO, "months_to_clear"]),
                            "share_u18": r1(e.loc[NOW, "share_u18"]), "share_u18_year_ago": r1(e.loc[YEAR_AGO, "share_u18"]),
                            "waiting_start": int(e.loc["2024-04", "waiting_prev"])}
    print("== Q1 England: last 12 months", facts["england_last12"], "\n   previous 12", facts["england_prev12"])
    print("   now", facts["england_now"])
    print(e[["referrals_in", "treated", "waiting", "net_flow", "list_change", "other_removals", "months_to_clear"]].round(1).to_string())

    # ---- Q2 departments (England, named departments)
    d = eng[eng.dept.isin(DEPT)]
    rows = []
    for code, g in d.groupby("dept"):
        g = g.set_index("month")
        l12, p12 = g.loc[LAST12], g.loc[PREV12]
        rows.append({"dept": code, "plain": DEPT[code][0], "waiting": int(g.loc[NOW, "waiting"]),
                     "net_flow_12m": int(l12.net_flow.sum()), "net_flow_pct_of_list": round(l12.net_flow.sum() / g.loc[YEAR_AGO, "waiting"] * 100, 1),
                     "list_change_12m": int(l12.list_change.sum()), "list_change_pct": round(l12.list_change.sum() / g.loc[YEAR_AGO, "waiting"] * 100, 1),
                     "other_removals_12m": int(l12.other_removals.sum()), "filling_months": int((l12.net_flow > 0).sum()),
                     "referrals_change_pct": round((l12.referrals_in.sum() / p12.referrals_in.sum() - 1) * 100, 1),
                     "treated_change_pct": round((l12.treated.sum() / p12.treated.sum() - 1) * 100, 1),
                     "months_to_clear": r1(g.loc[NOW, "months_to_clear"]), "months_to_clear_year_ago": r1(g.loc[YEAR_AGO, "months_to_clear"]),
                     "share_u18": r1(g.loc[NOW, "share_u18"]), "share_u18_year_ago": r1(g.loc[YEAR_AGO, "share_u18"])})
    depts = pd.DataFrame(rows)
    depts["mtc_change"] = depts.months_to_clear - depts.months_to_clear_year_ago
    facts["departments"] = depts.sort_values("net_flow_pct_of_list", ascending=False).to_dict("records")
    print("\n== Q2 departments, by net flow over 12 months as % of the list a year ago")
    print(depts.sort_values("net_flow_pct_of_list", ascending=False).to_string(index=False))

    # ---- Q3 areas and providers, all departments (C_999), last 12 months against the list a year ago
    hist = pd.read_csv(PROJECT / "data/processed/rtt/area_history.csv")
    flag = hist[hist.treatment_function_code == "C_999"].set_index(["month", "icb"]).pct_waits_missing.fillna(0)
    a = area[(area.dept == "C_999") & (area.area != "Unknown")]
    arows, excluded = [], []
    for nm, g in a.groupby("area"):
        g = g.set_index("month")
        bad = [m for m in LAST12 + [YEAR_AGO] if flag.get((m, nm), 0) > AREA_GAP_LIMIT]
        if nm == "NHS FRIMLEY INTEGRATED CARE BOARD":
            continue                        # abolished April 2026; its patients are in the three areas below from then
        if nm in FRIMLEY:
            excluded.append((short_icb(nm), "Frimley areas: boundary changed April 2026"))
            continue
        if bad:
            excluded.append((short_icb(nm), f"hospitals with no figures held over {AREA_GAP_LIMIT}% of waits in {len(bad)} months"))
            continue
        l12 = g.loc[LAST12]
        base = g.loc[YEAR_AGO, "waiting"]
        arows.append({"area": short_icb(nm), "waiting": int(g.loc[NOW, "waiting"]), "referrals_12m": int(l12.referrals_in.sum()),
                      "treated_12m": int(l12.treated.sum()), "net_flow_12m": int(l12.net_flow.sum()),
                      "net_flow_pct_of_list": round(l12.net_flow.sum() / base * 100, 1),
                      "list_change_pct": round((g.loc[NOW, "waiting"] / base - 1) * 100, 1),
                      "other_removals_pct_of_list": round(l12.other_removals.sum() / base * 100, 1),
                      "months_to_clear": r1(g.loc[NOW, "months_to_clear"]), "share_u18": r1(g.loc[NOW, "share_u18"])})
    areas = pd.DataFrame(arows).sort_values("net_flow_pct_of_list", ascending=False)
    facts["areas"], facts["areas_excluded"] = areas.to_dict("records"), excluded
    print("\n== Q3 areas (all departments), net flow over 12 months as % of the list a year ago")
    print(areas.to_string(index=False)); print("   excluded:", excluded)

    fb = json.loads((PROJECT / "data/processed/findings-2026-08.json").read_text())
    flagged = {f["code"] for f in fb["check_before_using"]} | MISSING_TRUSTS
    p = prov[(prov.dept == "C_999") & ~prov.provider.isin(flagged)]
    prows = []
    for (code, pname), g in p.groupby(["provider", "provider_name"]):
        g = g.set_index("month")
        if not set(LAST12 + [YEAR_AGO]) <= set(g.index):
            continue
        base = g.loc[YEAR_AGO, "waiting"]
        if base < MIN_WAITS or g.loc[NOW, "waiting"] < MIN_WAITS or g.loc[LAST12[-3:], "treated"].sum() < MIN_TREATED3:
            continue
        l12 = g.loc[LAST12]
        prows.append({"provider": f"{pname.title()} ({code})", "code": code, "waiting": int(g.loc[NOW, "waiting"]),
                      "net_flow_12m": int(l12.net_flow.sum()), "net_flow_pct_of_list": round(l12.net_flow.sum() / base * 100, 1),
                      "list_change_pct": round((g.loc[NOW, "waiting"] / base - 1) * 100, 1),
                      "other_removals_pct_of_list": round(l12.other_removals.sum() / base * 100, 1),
                      "months_to_clear": r1(g.loc[NOW, "months_to_clear"])})
    provs = pd.DataFrame(prows).sort_values("net_flow_pct_of_list", ascending=False)
    facts["providers_compared"] = len(provs)
    facts["providers_top10_filling"] = provs.head(10).to_dict("records")
    facts["providers_top10_draining"] = provs.tail(10).iloc[::-1].to_dict("records")
    print(f"\n== Q3 providers ({len(provs)} compared): filling fastest"); print(provs.head(10).to_string(index=False))
    print("   draining fastest"); print(provs.tail(10).iloc[::-1].to_string(index=False))

    # ---- Q4 March 2026, England and the ten biggest movers
    q4m = ["2026-01", "2026-02", "2026-03", "2026-04", "2026-05"]
    facts["march_2026_england"] = {m: facts["england_by_month"][m] for m in q4m}
    facts["march_2025_england"] = {m: facts["england_by_month"][m] for m in ["2025-01", "2025-02", "2025-03", "2025-04", "2025-05"]}
    pm = prov[(prov.dept == "C_999") & (prov.month == "2026-03")].copy()
    movers = pm.reindex(pm.list_change.abs().sort_values(ascending=False).index).head(10)
    facts["march_2026_movers"] = [{"provider": f"{r.provider_name.title()} ({r.provider})", "list_change": int(r.list_change),
                                   "referrals_in": int(r.referrals_in), "treated": int(r.treated), "other_removals": int(r.other_removals),
                                   "flagged": r.provider in flagged} for r in movers.itertuples()]
    print("\n== Q4 England Jan to May 2026 and 2025")
    print(e.loc[q4m + ["2025-01", "2025-02", "2025-03", "2025-04", "2025-05"], ["referrals_in", "treated", "waiting", "list_change", "other_removals"]].to_string())
    print("   ten biggest movers, March 2026"); print(pd.DataFrame(facts["march_2026_movers"]).to_string(index=False))

    # ---- Q5 surprises: departments where referrals and the list moved in opposite directions; months to clear changes
    depts["opposite"] = ((depts.referrals_change_pct < 0) & (depts.list_change_pct > 0)) | ((depts.referrals_change_pct > 0) & (depts.list_change_pct < 0))
    facts["surprises_opposite"] = depts[depts.opposite][["plain", "referrals_change_pct", "treated_change_pct", "list_change_pct"]].to_dict("records")
    facts["surprises_mtc"] = depts.reindex(depts.mtc_change.abs().sort_values(ascending=False).index)[
        ["plain", "months_to_clear_year_ago", "months_to_clear", "mtc_change"]].head(6).to_dict("records")
    print("\n== Q5 opposite directions:", facts["surprises_opposite"])
    print("   months to clear, biggest changes:", facts["surprises_mtc"])

    (HERE / "facts.json").write_text(json.dumps(facts, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))


if __name__ == "__main__":
    main()
