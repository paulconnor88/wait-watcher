"""Flow view: the Lab prototype's data (lab/data/flow/). Run from the project folder, after compute.py:
    .venv/bin/python -W ignore out/flow-view/lab_data.py

Writes
  lab/data/flow/index.json    months, departments, areas and providers that can be picked, and the notes
  lab/data/flow/<dept>.json   per department (C_999 = all departments): England, each area, each provider, a row per
                              month [referrals_in, seen_or_treated, other_removals, waiting, waiting_u18], null where
                              a month can't be reported (Frimley areas before April 2026; an area month where hospitals
                              that sent no figures held over 2% of its waits)
Units with too few to report (latest month under 1,000 waiting, or under 150 seen or treated in the last three months)
are listed by name with no figures. Providers on the kitchen's "check before using" list and the four trusts with
missing months are left out, as in the method.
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
from analyse import DEPT, FRIMLEY, MISSING_TRUSTS  # noqa: E402

D, OUT = HERE / "data", PROJECT / "lab" / "data" / "flow"
FIRST, LAST = "2024-04", "2026-08"
MONTHS = [str(p) for p in pd.period_range(FIRST, LAST, freq="M")]
MIN_WAITS, MIN_TREATED3 = 1000, 150
DEPTS = {"C_999": "All departments", **{k: v[0] for k, v in DEPT.items()}}


def series(df, keys):
    """Per unit: rows per month from April 2024, with other removals from the previous month's list."""
    df = df.sort_values(keys + ["month"]).copy()
    df["treated"] = df.treated_adm + df.treated_non
    df["prev"] = df.groupby(keys).waiting.shift(1)
    df["other"] = df.prev + df.referrals_in - df.treated - df.waiting
    return df[df.month >= FIRST]


def rows(g, blank=lambda m: False):
    g = g.set_index("month").reindex(MONTHS)
    out = []
    for m, r in g.iterrows():
        if pd.isna(r.waiting) or blank(m):
            out.append(None)
        else:
            out.append([int(r.referrals_in), int(r.treated), None if pd.isna(r.other) or blank_prev(m, blank) else int(r.other),
                        int(r.waiting), int(r.waiting_u18)])
    return out


def blank_prev(m, blank):
    prev = str(pd.Period(m) - 1)
    return blank(prev)


def enough(rs):
    last = [r for r in rs[-3:] if r]
    return len(last) == 3 and last[-1][3] >= MIN_WAITS and sum(r[1] for r in last) >= MIN_TREATED3


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    eng = series(pd.read_csv(D / "england.csv"), ["dept"])
    area = series(pd.read_csv(D / "area.csv"), ["area", "dept"])
    prov = series(pd.read_csv(D / "provider.csv"), ["provider", "provider_name", "dept"])
    hist = pd.read_csv(PROJECT / "data/processed/rtt/area_history.csv")
    gap = hist.set_index(["month", "icb", "treatment_function_code"]).pct_waits_missing.fillna(0)
    fb = json.loads((PROJECT / "data/processed/findings-2026-08.json").read_text())
    flagged = {f["code"] for f in fb["check_before_using"]} | MISSING_TRUSTS
    names = prov.groupby("provider").provider_name.last().str.title().to_dict()

    index = {"months": MONTHS, "latest": LAST, "departments": DEPTS, "areas": {}, "providers": {}, "too_few": {}}
    for code in DEPTS:
        out = {"dept": code, "name": DEPTS[code], "england": rows(eng[eng.dept == code]), "areas": {}, "providers": {},
               "too_few": {"areas": [], "providers": []}}
        for icb, g in area[(area.dept == code) & (area.area != "Unknown") & (area.area != "NHS FRIMLEY INTEGRATED CARE BOARD")].groupby("area"):
            def blank(m, icb=icb):
                return (icb in FRIMLEY and m < "2026-04") or gap.get((m, icb, code), 0) > AREA_GAP_LIMIT
            rs = rows(g, blank)
            nm = short_icb(icb)
            index["areas"][nm] = nm
            if enough(rs):
                out["areas"][nm] = rs
            else:
                out["too_few"]["areas"].append(nm)
        for pc, g in prov[(prov.dept == code) & ~prov.provider.isin(flagged)].groupby("provider"):
            rs = rows(g)
            index["providers"][pc] = names[pc]
            if enough(rs):
                out["providers"][pc] = rs
            else:
                out["too_few"]["providers"].append(pc)
        (OUT / f"{code}.json").write_text(json.dumps(out, separators=(",", ":")))
        print(f"  {code} {DEPTS[code]}: {len(out['areas'])} areas, {len(out['providers'])} providers "
              f"(too few: {len(out['too_few']['areas'])} areas, {len(out['too_few']['providers'])} providers)")
    index["areas"] = dict(sorted(index["areas"].items()))
    index["providers"] = dict(sorted(index["providers"].items(), key=lambda kv: kv[1]))
    (OUT / "index.json").write_text(json.dumps(index, separators=(",", ":")))


if __name__ == "__main__":
    main()
