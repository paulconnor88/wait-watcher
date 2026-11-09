"""Figures for the August 2026 LinkedIn carousel, straight from NHS England's raw RTT files.

Run from the project folder:  .venv/bin/python out/linkedin-2026-08/compute.py
Writes out/linkedin-2026-08/facts.json. Stops if any England figure differs from NHS England's
published RTT Overview Timeseries (reported only, commissioner basis).

Definitions follow kitchen/DEFINITIONS.md:
- England totals: commissioner basis (every row except commissioner code NONC).
- Areas: today's ICBs, by where patients live (local commissioner code -> today's ICB).
- Treatment types: all rows, as for every department figure (the standing rule); the commissioner
  basis is worked out too, to show the ranking doesn't depend on it.
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / "kitchen"))
sys.path.insert(0, str(PROJECT / "kitchen" / "sources"))
from rtt import band_upper_weeks, today_icb  # noqa: E402
from make_findings import raw_file_for, add_months, short_icb, BIG_MONTHLY_MOVE  # noqa: E402
from common import read_xlsx_rows  # noqa: E402

OUT = Path(__file__).resolve().parent
NOW, THEN = "2026-08", "2025-08"
RECENT = [add_months(NOW, -k) for k in range(5, -1, -1)]        # March to August 2026
MONTHS = [add_months(THEN, k) for k in range(13)]               # August 2025 to August 2026
WAITING, TOTAL, NONC = "Incomplete Pathways", "C_999", "NONC"
PUBLISHED = PROJECT / "data/raw/published/RTT-Overview-Timeseries-Including-Estimates-for-Missing-Trusts-Aug26-XLS-139K-vjgRdG.xlsx"
MAPPING = json.loads((PROJECT / "data/processed/rtt/icb_mapping.json").read_text())

# Frimley ICB was abolished at the end of March 2026. Its 71,206 patients (March 2026) moved in April
# to these three of today's ICBs (their lists rose by 42,316, 21,002 and 18,530 that month), under
# commissioner codes that already existed, so their August 2025 figures are missing those people.
FRIMLEY_SUCCESSORS = {"NHS THAMES VALLEY INTEGRATED CARE BOARD", "NHS HAMPSHIRE AND ISLE OF WIGHT INTEGRATED CARE BOARD",
                      "NHS SURREY AND SUSSEX INTEGRATED CARE BOARD"}
# Trusts that stop appearing but whose patients carry on under another trust's code (checked by hand:
# North Bristol's ~42,000 joined University Hospitals Bristol and Weston as Bristol NHS FT in July 2026).
MERGED_INTO = {"RVJ": "RA7"}
MISSING_SHARE = 2.0   # % of an area's patients at a trust with no data in one of the two Augusts: check

# Plain names (leo-analyst reference). The five "Other" groups mix unrelated specialties, so they
# have no plain name and aren't ranked.
PLAIN = {
    "C_100": "General surgery", "C_101": "Bladder, kidneys and prostate", "C_110": "Bones and joints",
    "C_120": "Ear, nose and throat", "C_130": "Eyes", "C_140": "Mouth and jaw",
    "C_150": "Brain and spine surgery", "C_160": "Plastic surgery", "C_170": "Heart and lung surgery",
    "C_300": "General medicine", "C_301": "Gut", "C_320": "Heart conditions", "C_330": "Skin", "C_340": "Lung conditions",
    "C_400": "Brain and nerves", "C_410": "Joints and immune conditions", "C_430": "Care of older people",
    "C_502": "Women's health",
}


def counts(frame, bands):
    """waiting, within 18 weeks and over 52 weeks from summed band counts."""
    c = frame[bands].sum().to_numpy(dtype=np.int64)
    upper = np.array(list(band_upper_weeks(bands).values()))
    return {"waiting": int(c.sum()), "within_18": int(c[upper <= 18].sum()), "over_52": int(c[upper > 52].sum())}


def pct(c):
    return round(c["within_18"] / c["waiting"] * 100, 2)


def read(month):
    path = raw_file_for(month)
    header = pd.read_csv(path, nrows=0).columns
    bands = list(band_upper_weeks(header))
    keys = ["Provider Org Code", "Commissioner Org Code", "Commissioner Parent Name", "RTT Part Description", "Treatment Function Code"]
    t = pd.read_csv(path, usecols=keys + bands, low_memory=False)
    t = t[t["RTT Part Description"] == WAITING]
    t[bands] = t[bands].fillna(0).astype(np.int64)
    return path.name, t, bands


def published_series():
    rows = read_xlsx_rows(PUBLISHED, "Full Time Series")
    header = rows[11]
    w, o18, o52 = header.index("No. within 18 weeks"), header.index("No. > 18 weeks"), header.index("No. > 52 weeks")
    out = {}
    for r in rows[12:]:
        if len(r) > o52 and isinstance(r[2], (int, float)) and isinstance(r[w], (int, float)):
            month = (pd.Timestamp("1899-12-30") + pd.Timedelta(days=int(r[2]))).strftime("%Y-%m")
            out[month] = {"waiting": int(r[w] + r[o18]), "within_18": int(r[w]), "over_52": int(r[o52])}
    return out


def published_estimates():
    """NHS England's headline series (with estimates for trusts that didn't submit), for the
    robustness check: the findings must hold on this basis too."""
    rows = read_xlsx_rows(PUBLISHED, "Full Time Series")
    header = rows[11]
    c = {"pct_within_18": header.index("% within 18 weeks with estimates for missing data"),
         "over_52": header.index("No. > 52 weeks with estimates for missing data"),
         "waiting": header.index("Total waiting (mil) with estimates for missing data")}
    out = {}
    for r in rows[12:]:
        if len(r) > c["over_52"] and isinstance(r[2], (int, float)) and isinstance(r[c["over_52"]], (int, float)):
            month = (pd.Timestamp("1899-12-30") + pd.Timedelta(days=int(r[2]))).strftime("%Y-%m")
            out[month] = {"pct_within_18": round(r[c["pct_within_18"]] * 100, 2), "over_52": int(r[c["over_52"]]),
                          "waiting": int(r[c["waiting"]])}
    return out


def main():
    published = published_series()
    published_est = published_estimates()
    files, england, areas, treat_all, treat_cb, codes, by_provider, kept = {}, {}, {}, {}, {}, {}, {}, {}
    for month in MONTHS:
        name, t, bands = read(month)
        files[month] = name
        total = t[t["Treatment Function Code"] == TOTAL]
        england[month] = counts(total[total["Commissioner Org Code"] != NONC], bands)
        # Areas: today's ICB for each local commissioner. NONC and NHS England's own specialised
        # commissioning aren't ICBs and drop out.
        frame = total.copy()
        frame["icb"] = today_icb(frame, MAPPING)
        areas[month] = {icb: counts(g, bands) for icb, g in frame.groupby("icb")}
        codes[month] = frame.groupby(["Commissioner Org Code", "Commissioner Parent Name", "icb"])[bands].sum().sum(axis=1)
        by_provider[month] = frame.groupby(["icb", "Provider Org Code"])[bands].sum().sum(axis=1)
        if month in (THEN, NOW):
            treat_all[month] = {tf: counts(g, bands) for tf, g in t.groupby("Treatment Function Code")}
            treat_cb[month] = {tf: counts(g, bands) for tf, g in t[t["Commissioner Org Code"] != NONC].groupby("Treatment Function Code")}
            kept[month] = (t, bands)
        print(f"read {name}")

    # England must match NHS England's published reported-only figures exactly.
    checks = []
    for month in MONTHS:
        ours, pub = england[month], published.get(month)
        ok = pub is not None and all(ours[k] == pub[k] for k in ours)
        checks.append({"month": month, "ours": ours, "published": pub, "exact": ok})
        if not ok:
            raise SystemExit(f"England {month} doesn't match NHS England: ours {ours}, published {pub}")

    # 1. The year
    e_now, e_then = england[NOW], england[THEN]
    year = {
        "waiting": {"then": e_then["waiting"], "now": e_now["waiting"], "change": e_now["waiting"] - e_then["waiting"],
                    "change_pct": round((e_now["waiting"] / e_then["waiting"] - 1) * 100, 2)},
        "pct_within_18": {"then": pct(e_then), "now": pct(e_now), "change_points": round(pct(e_now) - pct(e_then), 2)},
        "over_52": {"then": e_then["over_52"], "now": e_now["over_52"], "change": e_now["over_52"] - e_then["over_52"],
                    "change_pct": round((e_now["over_52"] / e_then["over_52"] - 1) * 100, 2)},
    }

    # 2. Recent months
    recent = [{"month": m, "pct_within_18": pct(england[m]), "over_52": england[m]["over_52"],
               "waiting": england[m]["waiting"]} for m in RECENT]

    # 3. Areas. Check before using (left out of the ranking, listed with the reason):
    #  a) Frimley: took in former Frimley ICB patients in April 2026, so August 2025 misses them.
    #  b) Missing trusts: a trust holding more than 2% of the area's patients sent no data in August
    #     2025 or August 2026 (and wasn't merged into a trust that did).
    #  c) % within 18 weeks moving more than 15 points in a single month (the kitchen's rule).
    known = set(MAPPING["by_commissioner_code"].values())
    frimley_then = codes[THEN][codes[THEN].index.get_level_values(1).str.contains("FRIMLEY", na=False)]
    unmatched_then = codes[THEN][~codes[THEN].index.get_level_values(2).isin(known)]
    total_by_icb = {m: pd.Series({i: a["waiting"] for i, a in areas[m].items()}) for m in MONTHS}
    frimley = {
        "frimley_icb_waiting_aug_2025": int(frimley_then.sum()),
        "frimley_icb_waiting_mar_2026": int(codes["2026-03"][codes["2026-03"].index.get_level_values(1).str.contains("FRIMLEY", na=False)].sum()),
        "year_ago_people_not_under_a_todays_icb": {f"{p} ({c})": int(v) for (c, p, _), v in unmatched_then[unmatched_then > 0].items()},
        "april_2026_rise_in_successor_icbs": {short_icb(i): int(total_by_icb["2026-04"][i] - total_by_icb["2026-03"][i]) for i in sorted(FRIMLEY_SUCCESSORS)},
    }
    providers_then = by_provider[THEN].groupby(level=1).sum()
    providers_now = by_provider[NOW].groupby(level=1).sum()
    missing = sorted((set(providers_then[providers_then > 0].index) ^ set(providers_now[providers_now > 0].index)) - set(MERGED_INTO))
    rows, excluded = [], []
    for icb in sorted(known):
        if icb not in areas[NOW] or icb not in areas[THEN]:
            continue
        series = [pct(areas[m][icb]) for m in MONTHS if icb in areas[m]]
        moves = [round(b - a, 2) for a, b in zip(series, series[1:])]
        biggest = max(moves, key=abs)
        share = {}
        for m in (THEN, NOW):
            g = by_provider[m].xs(icb, level=0)
            share[m] = g[g.index.isin(missing)]
        missing_here = {code: round(max(float(share[THEN].get(code, 0)) / areas[THEN][icb]["waiting"],
                                        float(share[NOW].get(code, 0)) / areas[NOW][icb]["waiting"]) * 100, 1)
                        for code in set(share[THEN].index) | set(share[NOW].index)}
        missing_here = {c: v for c, v in missing_here.items() if v > MISSING_SHARE}
        row = {"name": short_icb(icb), "pct_then": pct(areas[THEN][icb]), "pct_now": pct(areas[NOW][icb]),
               "change_points": round(pct(areas[NOW][icb]) - pct(areas[THEN][icb]), 2),
               "waiting_then": areas[THEN][icb]["waiting"], "waiting_now": areas[NOW][icb]["waiting"],
               "biggest_monthly_move": biggest}
        if icb in FRIMLEY_SUCCESSORS:
            excluded.append({**row, "reason": "took in former Frimley ICB patients in April 2026, who aren't in its August 2025 figure"})
        elif missing_here:
            excluded.append({**row, "reason": "no data from " + ", ".join(f"{c} ({v}% of its patients)" for c, v in sorted(missing_here.items()))
                             + " in one of the two Augusts"})
        elif abs(biggest) > BIG_MONTHLY_MOVE:
            excluded.append({**row, "reason": f"% within 18 weeks moved {abs(biggest)} points in a month"})
        else:
            rows.append(row)
    frimley["trusts_with_no_data_in_one_august"] = missing
    rows.sort(key=lambda r: r["change_points"], reverse=True)

    # 4. Treatment types (England)
    treatments, cb_order = [], []
    for tf, name in PLAIN.items():
        a_then, a_now = treat_all[THEN][tf], treat_all[NOW][tf]
        c_then, c_now = treat_cb[THEN][tf], treat_cb[NOW][tf]
        treatments.append({"code": tf, "name": name, "pct_then": pct(a_then), "pct_now": pct(a_now),
                           "change_points": round(pct(a_now) - pct(a_then), 2), "waiting_now": a_now["waiting"],
                           "commissioner_basis_change_points": round(pct(c_now) - pct(c_then), 2)})
    treatments.sort(key=lambda r: r["change_points"], reverse=True)
    # Like for like: the same providers in both years (trusts with no data in either August left
    # out of both), so missing trusts can't move the ranking.
    lfl = {}
    for m in (THEN, NOW):
        t, bands = kept[m]
        t = t[~t["Provider Org Code"].map(lambda c: MERGED_INTO.get(c, c)).isin(missing)]
        lfl[m] = {tf: counts(g, bands) for tf, g in t.groupby("Treatment Function Code")}
    for row in treatments:
        row["like_for_like_change_points"] = round(pct(lfl[NOW][row["code"]]) - pct(lfl[THEN][row["code"]]), 2)
    lf = [t["code"] for t in sorted(treatments, key=lambda r: r["like_for_like_change_points"], reverse=True)]
    lfl_ends = lf[:3] == [t["code"] for t in treatments[:3]] and lf[-3:] == [t["code"] for t in treatments[-3:]]
    cb = [t["code"] for t in sorted(treatments, key=lambda r: r["commissioner_basis_change_points"], reverse=True)]
    same_ends = cb[:3] == [t["code"] for t in treatments[:3]] and cb[-3:] == [t["code"] for t in treatments[-3:]]

    facts = {
        "month": NOW, "year_ago": THEN,
        "sources": {"raw_files": files, "published_check": PUBLISHED.name,
                    "publisher": "NHS England, Referral to Treatment (RTT) Waiting Times, Full CSV data files"},
        "england_basis": "commissioner basis: NHS England's reported-only figure (all rows except commissioner code NONC)",
        "england_checks": checks,
        "1_year": year,
        "1_year_with_estimates": {k: {"then": published_est[THEN][k], "now": published_est[NOW][k]} for k in published_est[NOW]},
        "2_recent_months_with_estimates": {m: published_est[m] for m in RECENT},
        "2_recent_months": recent,
        "3_areas": {"count_ranked": len(rows), "top_3": rows[:3], "bottom_3": rows[-3:][::-1],
                    "all_ranked": rows, "excluded": excluded, "frimley": frimley},
        "4_treatments": {"basis": "all rows (department figures, kitchen/DEFINITIONS.md)", "top_3": treatments[:3],
                         "bottom_3": treatments[-3:][::-1], "all": treatments,
                         "top_and_bottom_3_same_on_commissioner_basis": same_ends,
                         "top_and_bottom_3_same_like_for_like": lfl_ends,
                         "not_ranked": "the five 'Other' groups (mixed specialties) and the Total"},
    }
    (OUT / "facts.json").write_text(json.dumps(facts, indent=2))
    print(json.dumps({k: facts[k] for k in ("1_year", "2_recent_months")}, indent=1))
    print("areas top", [(r["name"], r["change_points"]) for r in rows[:3]], "bottom", [(r["name"], r["change_points"]) for r in rows[-3:]])
    print("excluded", [(e["name"], e["reason"]) for e in excluded])
    print("frimley", json.dumps(frimley, indent=1))
    print("treatments", [(t["name"], t["change_points"], t["commissioner_basis_change_points"]) for t in treatments])
    print("top and bottom 3 same on commissioner basis:", same_ends, "like for like:", lfl_ends)
    print("lfl", [(t["name"], t["like_for_like_change_points"]) for t in treatments])


if __name__ == "__main__":
    main()
