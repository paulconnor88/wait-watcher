"""The whole wait: each stage by area, the illustrative journey total, ranks, correlations, neighbours and trend.

Run from the project folder, after compute.py:
    python -W ignore out/the-whole-wait/analyse.py
Writes out/the-whole-wait/facts.json and out/the-whole-wait/data/areas.csv (the find-your-area table).

Stages and measures (latest month of each source; a year earlier for the trend):
  1 GP      GP appointments in general practice, August 2026 (August 2025). Booking-to-appointment bands. Headline group:
            appointments with a GP (HCP_TYPE GP). Also every appointment ("all") and GP general consultations.
            Shares are of appointments with a known booking time. Typical days: half of appointments were within
            this many days of booking (interpolated within the bands; same day = day 0 to 1).
  2 Referral e-RS appointment slot issues per 100 directly bookable bookings, September 2026 (September 2025).
            Published by provider only; each provider's slot issues and bookings are shared out to areas in
            proportion to where its new RTT clock starts came from (August 2026; August 2025). A rate, not a time.
  3 Hospital RTT, all departments, August 2026 (August 2025). Still waiting: typical wait, share under 18 weeks,
            share over 52 weeks. Treated: typical total wait for completed pathways, admitted and non-admitted
            separately and pooled. Typical = interpolated median (NHS England's method; England reconciles).
  4 Tests   DM01, all 15 tests (TOTAL rows), August 2026 (August 2025). Share waiting 6+ weeks and typical wait.
            Primary basis: the commissioner on each DM01 row (where the patient lives). Also, as the brief asked,
            provider figures mapped to areas by each provider's RTT waiting-list split by area (the provider mix).
Journey total (illustrative, "if you waited the typical time at every stage"):
  headline = GP typical days / 7 + RTT treated typical weeks (pooled).  queue view = GP / 7 + RTT still-waiting typical.
  Tests are not added: they happen inside the hospital clock. Slot issues are a rate and sit beside the total.
Rules (as the postcode lottery method): at least 1,000 waits (RTT, DM01), 150 treated (RTT), 1,000 appointments with
a known booking time (GP) and 1,000 bookings shared to the area (e-RS). An area is "no data" for RTT in a month where
hospitals that sent no figures held more than 2% of its waits (kitchen AREA_GAP_LIMIT). The three areas that took in
Frimley are left out of August 2025 for RTT, DM01 and e-RS (their old local codes can't be mapped). e-RS: an area needs
at least 80% of its new clock starts at providers in the e-RS report.
"""
import json
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
sys.path.insert(0, str(PROJECT / ".venv/lib/python3.9/site-packages"))
sys.path.insert(0, str(PROJECT / "kitchen" / "sources"))
sys.path.insert(0, str(PROJECT / "kitchen"))

import pandas as pd  # noqa: E402
from make_findings import AREA_GAP_LIMIT, short_icb  # noqa: E402

D = HERE / "data"
NOW, YEAR_AGO = "2026-08", "2025-08"
ERS_NOW, ERS_YEAR_AGO = "2026-09", "2025-09"
MIN_WAITS, MIN_TREATED, MIN_APPTS, MIN_BOOKINGS = 1000, 150, 1000, 1000
ERS_MIN_COVER = 80.0
FRIMLEY = {"NHS THAMES VALLEY INTEGRATED CARE BOARD", "NHS SURREY AND SUSSEX INTEGRATED CARE BOARD",
           "NHS HAMPSHIRE AND ISLE OF WIGHT INTEGRATED CARE BOARD"}
GP_EDGES = {"same_day": (0, 1), "day_1": (1, 2), "days_2_7": (2, 8), "days_8_14": (8, 15), "days_15_21": (15, 22),
            "days_22_28": (22, 29), "over_28": (29, math.inf)}
SRC = {
    "rtt": "data/raw/rtt/20260831-RTT-August-2026-full-extract.csv (NHS England RTT Full CSV); "
           "Aug 2025: 20250831-RTT-August-2025-full-extract-revised.csv",
    "dm01": "data/raw/dm01/DM01-AUGUST-2026-full-extract_FT0CD.zip (NHS England DM01 full extract); "
            "Aug 2025: DM01-AUGUST-2025-full-extract_M0N7G.zip",
    "gp": "data/raw/gpad/Practice_Level_Crosstab_Aug_26.zip (NHS England, Appointments in General Practice, "
          "practice level crosstab); Aug 2025: Practice_Level_Crosstab_Oct_25.zip",
    "ers": "data/raw/ers/asisep26_v1_ebsx02.xlsx via data/processed/ers/asi_provider.csv (NHS England e-RS "
           "appointment slot issue report, Table 1); Sep 2025: asisep25_v1_ebsx02.xlsx",
    "missing": "data/processed/rtt/area_history.csv (pct_waits_missing, from NHS England Missing data adjustments)",
    "geo": "data/raw/icb_boundaries/icb_2026_bsc.geojson (ONS ICB April 2026 boundaries, BSC)",
}


def name(icb):
    return short_icb(icb).replace("Stoke-On-Trent", "Stoke-on-Trent")


def interp_median(counts, edges):
    """Interpolated median of banded counts: edges is [(low, high)] in the same order as counts."""
    total = sum(counts)
    if total <= 0:
        return None
    half, cum = total / 2, 0
    for n, (lo, hi) in zip(counts, edges):
        if n and cum + n >= half:
            if math.isinf(hi):
                return float(lo)
            return lo + (half - cum) / n * (hi - lo)
        cum += n
    return None


def rtt_edges(columns):
    out = []
    for c in columns:
        parts = c.split()
        if " To " in c:
            out.append((int(parts[1]), int(parts[3])))
        else:
            out.append((int(parts[1]), math.inf))
    return out


DM01_BANDS = ["00 < 01 Week", "01 < 02 Weeks", "02 < 03 Weeks", "03 < 04 Weeks", "04 < 05 Weeks", "05 < 06 Weeks",
              "06 < 07 Weeks", "07 < 08 Weeks", "08 < 09 Weeks", "09 < 10 Weeks", "10 < 11 Weeks", "11 < 12 Weeks",
              "12 < 13 Weeks", "13+ Weeks"]
DM01_EDGES = [(i, i + 1) for i in range(13)] + [(13, math.inf)]


# ---------------------------------------------------------------------------- stage tables

MISSING_TRUSTS = json.loads((PROJECT / "data/processed/rtt/missing_trusts.json").read_text())["months"]


def provider_key(month):
    """Provider x area split for a month: new clock starts and waits. Trusts that sent no RTT figures that month
    take their split from the base month NHS England used for its estimate."""
    k = pd.read_csv(D / "rtt_provider_area.csv")
    out = k[k.month == month]
    filled = {}
    for trust, base in MISSING_TRUSTS.get(month, {}).items():
        rows = k[(k.month == base) & (k.provider == trust)]
        if not rows.empty and trust not in set(out.provider):
            out = pd.concat([out, rows.assign(month=month)])
            filled[trust] = base
    return out, filled

def rtt_stage(month, missing):
    r = pd.read_csv(D / "rtt_area.csv")
    r = r[r.month == month]
    bands = [c for c in r.columns if c.startswith("Gt ")]
    edges = rtt_edges(bands)
    i18 = [c for c, (lo, hi) in zip(bands, edges) if hi <= 18]
    o52 = [c for c, (lo, hi) in zip(bands, edges) if lo >= 52]
    out = {}
    for area, g in r.groupby("area"):
        p = {row["part"]: row for _, row in g.iterrows()}
        def counts(part):
            return [float(p[part][b]) for b in bands] if part in p else None
        rec = {}
        w = counts("waiting")
        if w:
            n = sum(w)
            rec.update(waiting=n, waiting_median=interp_median(w, edges),
                       pct_under_18=sum(p["waiting"][b] for b in i18) / n * 100 if n else None,
                       pct_over_52=sum(p["waiting"][b] for b in o52) / n * 100 if n else None)
        a, na = counts("admitted"), counts("nonadmitted")
        if a and na:
            pooled = [x + y for x, y in zip(a, na)]
            rec.update(admitted=sum(a), admitted_median=interp_median(a, edges),
                       nonadmitted=sum(na), nonadmitted_median=interp_median(na, edges),
                       treated=sum(pooled), treated_median=interp_median(pooled, edges))
        rec["new_periods"] = float(p["new"]["count"]) if "new" in p else None
        rec["pct_waits_missing"] = missing.get((month, area), 0.0)
        out[area] = rec
    return out


def rtt_treated_months(months):
    """Pooled treated median over several months combined (robustness)."""
    r = pd.read_csv(D / "rtt_area.csv")
    r = r[r.month.isin(months) & r.part.isin(["admitted", "nonadmitted"])]
    bands = [c for c in r.columns if c.startswith("Gt ")]
    edges = rtt_edges(bands)
    g = r.groupby("area")[bands].sum()
    return {a: interp_median(list(row), edges) for a, row in g.iterrows()}


def dm01_stage(month):
    d = pd.read_csv(D / "dm01_area.csv")
    d = d[d.month == month]
    out = {}
    for _, row in d.iterrows():
        counts = [row[b] for b in DM01_BANDS]
        n = sum(counts)
        out[row["area"]] = {"tests_waiting": n, "tests_median": interp_median(counts, DM01_EDGES),
                            "pct_6_plus": sum(counts[6:]) / n * 100 if n else None}
    return out


def dm01_provider_mix(month):
    """Provider DM01 bands shared to areas by each provider's RTT waiting-list split by area (same month)."""
    dp = pd.read_csv(D / "dm01_provider.csv")
    dp = dp[dp.month == month].set_index("Provider Org Code")
    k, _ = provider_key(month)
    share = k.assign(w=k.waiting / k.groupby("provider").waiting.transform("sum"))
    share = share[share.w > 0]
    matched = dp.index.intersection(share.provider.unique())
    share[share.provider.isin(matched)][["provider", "area", "waiting", "w"]].rename(
        columns={"waiting": "rtt_waits_from_area", "w": "share_of_provider"}).to_csv(D / f"mapping_dm01_{month}.csv", index=False)
    cover = dp.loc[matched, "Total WL"].sum() / dp["Total WL"].sum() * 100
    m = share[share.provider.isin(matched)].merge(dp[DM01_BANDS], left_on="provider", right_index=True)
    for b in DM01_BANDS:
        m[b] = m[b] * m.w
    g = m.groupby("area")[DM01_BANDS].sum()
    out = {}
    for a, row in g.iterrows():
        counts = list(row)
        n = sum(counts)
        out[a] = {"tests_waiting_mix": n, "tests_median_mix": interp_median(counts, DM01_EDGES),
                  "pct_6_plus_mix": sum(counts[6:]) / n * 100 if n else None}
    unmatched = dp.drop(index=matched)["Total WL"].sort_values(ascending=False)
    return out, cover, unmatched


def gp_stage(month, group):
    g = pd.read_csv(D / "gp_area.csv")
    g = g[(g.month == month) & (g.group == group)]
    out = {}
    for _, row in g.iterrows():
        counts = [row[b] for b in GP_EDGES]
        n = sum(counts)
        out[row["area"]] = {
            "appts_known": n, "unknown": row["unknown"], "practices": row.get("practices"),
            "gp_median_days": interp_median(counts, list(GP_EDGES.values())),
            "pct_same_day": row["same_day"] / n * 100 if n else None,
            "pct_within_7": (row["same_day"] + row["day_1"] + row["days_2_7"]) / n * 100 if n else None,
            "pct_over_14": (row["days_15_21"] + row["days_22_28"] + row["over_28"]) / n * 100 if n else None}
    return out


def ers_stage(ers_month, key_month, key="new", exclude=()):
    e = pd.read_csv(PROJECT / "data/processed/ers/asi_provider.csv")
    e = e[(e.month == ers_month)]
    england = e[e.provider_code == "ENGLAND"]
    e = e[e.provider_code != "ENGLAND"]
    e_all = e.copy()
    e = e[~e.provider_code.isin(exclude)].set_index("provider_code")
    k, filled = provider_key(key_month)
    tot = k.groupby("provider")[key].transform("sum")
    k = k.assign(w=k[key] / tot)
    k = k[k.w > 0]
    in_ers = set(e[e.dbs_bookings > 0].index)
    # Only providers with direct bookings count, in the top and the bottom of both rates (a provider with slot issues
    # but no bookings has no rate; leaving its slot issues in would inflate the area's).
    m = k[k.provider.isin(in_ers)].merge(e[["total_asis", "dbs_bookings"]], left_on="provider", right_index=True)
    if key == "new" and not exclude:
        m[["provider", "area", "new", "w", "total_asis", "dbs_bookings"]].rename(
            columns={"new": "rtt_clock_starts_from_area", "w": "share_of_provider"}).to_csv(
            D / f"mapping_ers_{ers_month}.csv", index=False)
    m["asis"], m["bookings"] = m.total_asis * m.w, m.dbs_bookings * m.w
    g = m.groupby("area")[["asis", "bookings"]].sum()
    cover = k.assign(inr=k.provider.isin(in_ers)).groupby("area").apply(
        lambda x: x.loc[x.inr, key].sum() / x[key].sum() * 100 if x[key].sum() else None)
    # Per 100 people referred: slot issues against new clock starts at the providers in the e-RS report.
    covered_new = k[k.provider.isin(in_ers)].groupby("area")[key].sum() if key == "new" else None
    out = {}
    for a, row in g.iterrows():
        out[a] = {"slot_issues": row.asis, "bookings": row.bookings,
                  "slot_issues_per_100_referred": (row.asis / covered_new.get(a) * 100
                                                   if covered_new is not None and covered_new.get(a) else None),
                  "slot_issues_per_100": row.asis / row.bookings * 100 if row.bookings else None,
                  "ers_cover": cover.get(a)}
    share_alloc = m.drop_duplicates("provider").total_asis.sum() / e.total_asis.sum() * 100
    # England = all providers added up (the processed file has no ENGLAND row; reconcile.py checks this sum
    # against the report's own ENGLAND row: 366,174 and 1,000,214 for September 2026).
    eng = {"slot_issues": int(e_all.total_asis.sum()), "bookings": int(e_all.dbs_bookings.sum()),
           "slot_issues_per_100": float(e_all.total_asis.sum() / e_all.dbs_bookings.sum() * 100)}
    mp = m.drop_duplicates("provider")
    eng["mapped_providers_slot_issues_per_100"] = float(mp.total_asis.sum() / mp.dbs_bookings.sum() * 100)
    eng["mapped_providers_share_of_bookings_pct"] = float(mp.dbs_bookings.sum() / e.dbs_bookings.sum() * 100)
    return out, share_alloc, eng


# ---------------------------------------------------------------------------- helpers

def neighbours(tol=100):
    """Areas that share a border. ONS generalised (BSC) boundaries, in metres (EPSG:27700). Two areas are neighbours
    if any boundary point of one lies within `tol` metres of a boundary point of the other. Every pair the
    postcode lottery's rule found (two exact shared points, 82 pairs) qualifies, plus one border the generalisation
    reduced to a single near-touch (e.g. Rutland meets Peterborough: Leicester, Leicestershire and Rutland with Central East)."""
    geo = json.loads((PROJECT / "data/raw/icb_boundaries/icb_2026_bsc.geojson").read_text())["features"]
    pts = {}
    for f in geo:
        g = f["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        pts[f["properties"]["ICB26NM"].upper()] = [(x, y) for p in polys for ring in p for x, y in ring]
    grid = {}
    for a, ps in pts.items():
        cells = {}
        for x, y in ps:
            cells.setdefault((int(x // tol), int(y // tol)), []).append((x, y))
        grid[a] = cells
    names = sorted(pts)
    pairs = set()
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            near = 0
            for (cx, cy), ps in grid[a].items():
                cand = [q for dx in (-1, 0, 1) for dy in (-1, 0, 1) for q in grid[b].get((cx + dx, cy + dy), [])]
                if not cand:
                    continue
                for x, y in ps:
                    if any((x - qx) ** 2 + (y - qy) ** 2 <= tol * tol for qx, qy in cand):
                        near += 1
                        if near >= 1:
                            break
                if near >= 1:
                    pairs.add((a, b))
                    break
    return pairs


def spearman(x, y, perms=20000, seed=1):
    s = pd.DataFrame({"x": x, "y": y}).dropna()
    n = len(s)
    if n < 5:
        return None, n, None
    rx, ry = s.x.rank(), s.y.rank()
    r = rx.corr(ry)
    rnd = random.Random(seed)
    ys = list(ry)
    hits = 0
    for _ in range(perms):
        rnd.shuffle(ys)
        if abs(pd.Series(ys, index=rx.index).corr(rx)) >= abs(r) - 1e-12:
            hits += 1
    return r, n, (hits + 1) / (perms + 1)


def rnd(v, k=1):
    return None if v is None or (isinstance(v, float) and math.isnan(v)) else round(float(v), k)


# ---------------------------------------------------------------------------- main

def main():
    hist = pd.read_csv(PROJECT / "data/processed/rtt/area_history.csv")
    hist = hist[hist.treatment_function_code == "C_999"]
    missing = {(m, a): v for m, a, v in hist[["month", "icb", "pct_waits_missing"]].fillna(0).values}
    gp_flags = json.loads((PROJECT / "data/processed/gpad/check_before_using.json").read_text())
    ers_flags = json.loads((PROJECT / "data/processed/ers/check_before_using.json").read_text())
    pairs = neighbours()
    geo = json.loads((PROJECT / "data/raw/icb_boundaries/icb_2026_bsc.geojson").read_text())["features"]
    areas36 = sorted(f["properties"]["ICB26NM"].upper() for f in geo)
    assert len(areas36) == 36, len(areas36)

    stages = {}
    for label, m, em in (("now", NOW, ERS_NOW), ("year_ago", YEAR_AGO, ERS_YEAR_AGO)):
        rtt = rtt_stage(m, missing)
        dm = dm01_stage(m)
        mix, mix_cover, mix_unmatched = dm01_provider_mix(m)
        gp = gp_stage(m, "gp")
        gp_all = gp_stage(m, "all")
        gp_con = gp_stage(m, "gp_consult")
        ers, ers_alloc, ers_eng = ers_stage(em, m)
        ers_wait_key, _, _ = ers_stage(em, m, key="waiting")
        flagged = [p for p, why in ers_flags.items() if why.endswith(f"(to {em})") or why.endswith(f"(to {m})")]
        ers_noflag, _, _ = ers_stage(em, m, exclude=flagged)
        stages[label] = dict(rtt=rtt, dm=dm, mix=mix, mix_cover=mix_cover, mix_unmatched=mix_unmatched, gp=gp,
                             gp_all=gp_all, gp_con=gp_con, ers=ers, ers_alloc=ers_alloc, ers_eng=ers_eng,
                             ers_wait_key=ers_wait_key, ers_noflag=ers_noflag, ers_flagged=flagged)

    def area_row(label, a):
        s = stages[label]
        m = NOW if label == "now" else YEAR_AGO
        row = {"area": name(a), "icb": a}
        r = s["rtt"].get(a, {})
        bad_rtt = (r.get("pct_waits_missing", 0) > AREA_GAP_LIMIT) or (label == "year_ago" and a in FRIMLEY)
        row["rtt_missing_pct"] = rnd(r.get("pct_waits_missing"), 1)
        row["rtt_status"] = ("no data: Frimley change" if label == "year_ago" and a in FRIMLEY else
                             f"no data: {r.get('pct_waits_missing', 0):.1f}% of waits at hospitals that sent no figures"
                             if bad_rtt else "ok")
        ok_w = not bad_rtt and r.get("waiting", 0) >= MIN_WAITS
        ok_t = not bad_rtt and r.get("treated", 0) >= MIN_TREATED
        for k in ("waiting_median", "pct_under_18", "pct_over_52"):
            row[k] = r.get(k) if ok_w else None
        for k in ("treated_median", "admitted_median", "nonadmitted_median"):
            row[k] = r.get(k) if ok_t else None
        for k in ("waiting", "treated", "admitted", "nonadmitted"):
            row[k] = r.get(k)
        g = s["gp"].get(a, {})
        ok_g = g.get("appts_known", 0) >= MIN_APPTS
        for k in ("gp_median_days", "pct_same_day", "pct_within_7", "pct_over_14"):
            row[k] = g.get(k) if ok_g else None
        row["gp_appts"] = g.get("appts_known")
        ga, gc = s["gp_all"].get(a, {}), s["gp_con"].get(a, {})
        row["all_median_days"], row["all_pct_within_7"] = ga.get("gp_median_days"), ga.get("pct_within_7")
        row["consult_median_days"], row["consult_pct_within_7"] = gc.get("gp_median_days"), gc.get("pct_within_7")
        e = s["ers"].get(a, {})
        ok_e = e.get("bookings", 0) >= MIN_BOOKINGS and (e.get("ers_cover") or 0) >= ERS_MIN_COVER \
            and not (label == "year_ago" and a in FRIMLEY)
        row["slot_issues_per_100"] = e.get("slot_issues_per_100") if ok_e else None
        row["ers_bookings"], row["ers_cover"] = e.get("bookings"), e.get("ers_cover")
        row["slot_issues_per_100_referred"] = e.get("slot_issues_per_100_referred") if ok_e else None
        row["slot_issues_per_100_waitkey"] = s["ers_wait_key"].get(a, {}).get("slot_issues_per_100") if ok_e else None
        row["slot_issues_per_100_noflag"] = s["ers_noflag"].get(a, {}).get("slot_issues_per_100") if ok_e else None
        dm = s["dm"].get(a, {})
        ok_d = dm.get("tests_waiting", 0) >= MIN_WAITS and not (label == "year_ago" and a in FRIMLEY)
        row["tests_pct_6_plus"] = dm.get("pct_6_plus") if ok_d else None
        row["tests_median"] = dm.get("tests_median") if ok_d else None
        row["tests_waiting"] = dm.get("tests_waiting")
        mx = s["mix"].get(a, {})
        row["tests_pct_6_plus_mix"] = mx.get("pct_6_plus_mix")
        row["tests_median_mix"] = mx.get("tests_median_mix")
        gpw = row["gp_median_days"] / 7 if row["gp_median_days"] is not None else None
        row["gp_weeks"] = gpw
        row["total_treated"] = gpw + row["treated_median"] if gpw is not None and row["treated_median"] is not None else None
        row["total_queue"] = gpw + row["waiting_median"] if gpw is not None and row["waiting_median"] is not None else None
        row["total_admitted"] = gpw + row["admitted_median"] if gpw is not None and row["admitted_median"] is not None else None
        row["total_nonadmitted"] = gpw + row["nonadmitted_median"] if gpw is not None and row["nonadmitted_median"] is not None else None
        return row

    now = pd.DataFrame([area_row("now", a) for a in areas36]).set_index("icb")
    ago = pd.DataFrame([area_row("year_ago", a) for a in areas36]).set_index("icb")
    t3 = rtt_treated_months(["2026-06", "2026-07", "2026-08"])
    now["treated_median_3m"] = [t3.get(a) if now.loc[a, "treated_median"] is not None and
                                not pd.isna(now.loc[a, "treated_median"]) else None for a in now.index]

    # England, commissioner basis
    def england(label):
        s = stages[label]
        r, g, ga, gc, dm = (s["rtt"]["_ENGLAND"], s["gp"]["_ENGLAND"], s["gp_all"]["_ENGLAND"],
                            s["gp_con"]["_ENGLAND"], s["dm"]["_ENGLAND"])
        out = {**{k: r.get(k) for k in ("waiting", "waiting_median", "pct_under_18", "pct_over_52", "treated",
                                        "treated_median", "admitted", "admitted_median", "nonadmitted",
                                        "nonadmitted_median")},
               "gp_appts": g["appts_known"], "gp_unknown": g["unknown"], "gp_median_days": g["gp_median_days"],
               "pct_same_day": g["pct_same_day"], "pct_within_7": g["pct_within_7"], "pct_over_14": g["pct_over_14"],
               "all_appts": ga["appts_known"], "all_unknown": ga["unknown"], "all_median_days": ga["gp_median_days"],
               "all_pct_same_day": ga["pct_same_day"], "all_pct_within_7": ga["pct_within_7"],
               "all_pct_over_14": ga["pct_over_14"], "consult_median_days": gc["gp_median_days"],
               "consult_pct_within_7": gc["pct_within_7"],
               "tests_waiting": dm["tests_waiting"], "tests_pct_6_plus": dm["pct_6_plus"], "tests_median": dm["tests_median"],
               **{f"ers_{k}": v for k, v in s["ers_eng"].items()}}
        out["gp_weeks"] = out["gp_median_days"] / 7
        out["total_treated"] = out["gp_weeks"] + out["treated_median"]
        out["total_queue"] = out["gp_weeks"] + out["waiting_median"]
        return out
    eng_now, eng_ago = england("now"), england("year_ago")

    # Ranks (1 = fastest / best) on the measures used for profiles
    STAGE_MEASURES = {"gp": "gp_median_days", "referral": "slot_issues_per_100", "hospital": "treated_median",
                      "tests": "tests_pct_6_plus"}
    ALT_MEASURES = {"gp_within7": ("pct_within_7", False), "gp_over14": ("pct_over_14", True),
                    "hospital_queue": ("waiting_median", True), "hospital_under18": ("pct_under_18", False),
                    "hospital_over52": ("pct_over_52", True), "tests_median": ("tests_median", True),
                    "tests_mix": ("tests_pct_6_plus_mix", True),
                    "referral_per_referred": ("slot_issues_per_100_referred", True),
                    "gp_sameday": ("pct_same_day", False)}
    ranks = pd.DataFrame(index=now.index)
    for st, col in STAGE_MEASURES.items():
        ranks[st] = now[col].astype(float).rank(method="min")
    ranks["total"] = now["total_treated"].astype(float).rank(method="min")
    ranks["total_queue"] = now["total_queue"].astype(float).rank(method="min")
    counts = {st: int(now[col].notna().sum()) for st, col in STAGE_MEASURES.items()}

    # Correlations between stages across areas
    corr = {}
    cols = {**{k: (v, True) for k, v in STAGE_MEASURES.items()}, **ALT_MEASURES}
    keys = list(STAGE_MEASURES)
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            r, n, p = spearman(now[STAGE_MEASURES[a]].astype(float), now[STAGE_MEASURES[b]].astype(float))
            corr[f"{a}~{b}"] = {"r": rnd(r, 2), "n": n, "p": rnd(p, 3)}
    extra_pairs = [("gp_within7", "hospital"), ("gp_over14", "hospital"), ("gp", "hospital_queue"),
                   ("referral", "hospital_queue"), ("tests", "hospital_queue"), ("hospital_queue", "hospital"),
                   ("tests_median", "hospital"), ("tests_mix", "tests"), ("hospital_under18", "tests"),
                   ("hospital_over52", "tests"), ("gp_over14", "referral"),
                   ("referral_per_referred", "hospital"), ("referral_per_referred", "hospital_queue"),
                   ("referral_per_referred", "gp"), ("referral_per_referred", "tests"),
                   ("gp_sameday", "referral"), ("gp_sameday", "hospital")]   # the pairs drawn in the scatters
    for a, b in extra_pairs:
        ca = cols[a][0] if a in ALT_MEASURES else STAGE_MEASURES[a]
        cb = cols[b][0] if b in ALT_MEASURES else STAGE_MEASURES[b]
        r, n, p = spearman(now[ca].astype(float), now[cb].astype(float))
        corr[f"{a}~{b}"] = {"r": rnd(r, 2), "n": n, "p": rnd(p, 3), "measures": [ca, cb]}
    # GP stage on its three definitions: do they rank areas the same way?
    for a, b in (("gp_median_days", "all_median_days"), ("gp_median_days", "consult_median_days"),
                 ("pct_within_7", "all_pct_within_7"), ("slot_issues_per_100", "slot_issues_per_100_waitkey"),
                 ("slot_issues_per_100", "slot_issues_per_100_noflag"),
                 ("slot_issues_per_100", "slot_issues_per_100_referred"), ("tests_pct_6_plus", "tests_pct_6_plus_mix"),
                 ("treated_median", "treated_median_3m"), ("total_treated", "total_queue"),
                 ("treated_median", "admitted_median"), ("treated_median", "nonadmitted_median")):
        r, n, p = spearman(now[a].astype(float), now[b].astype(float), perms=2000)
        corr[f"check:{a}~{b}"] = {"r": rnd(r, 2), "n": n}

    # Profiles: percentile rank per stage (0 = fastest, 1 = slowest)
    pct = pd.DataFrame(index=now.index)
    for st in STAGE_MEASURES:
        n = counts[st]
        pct[st] = (ranks[st] - 1) / (n - 1)
    pct["n_stages"] = pct[list(STAGE_MEASURES)].notna().sum(axis=1)
    pct["spread"] = pct[list(STAGE_MEASURES)].max(axis=1) - pct[list(STAGE_MEASURES)].min(axis=1)
    third = 1 / 3
    slow_all = [a for a in pct.index if pct.loc[a, "n_stages"] == 4 and
                (pct.loc[a, list(STAGE_MEASURES)].dropna() >= 2 * third).all()]
    slow_measured = [a for a in pct.index if pct.loc[a, "n_stages"] == 3 and
                     (pct.loc[a, list(STAGE_MEASURES)].dropna() >= 2 * third).all()]
    fast_all = [a for a in pct.index if pct.loc[a, "n_stages"] == 4 and
                (pct.loc[a, list(STAGE_MEASURES)].dropna() <= third).all()]
    mixed = [a for a in pct.index if pct.loc[a, "n_stages"] >= 3 and
             (pct.loc[a, list(STAGE_MEASURES)].dropna() >= 2 * third).any() and
             (pct.loc[a, list(STAGE_MEASURES)].dropna() <= third).any()]
    slow_count = (pct[list(STAGE_MEASURES)] >= 2 * third).sum(axis=1)
    # How often an area is in the slowest third on k stages, versus what independence would give
    dist = slow_count[pct.n_stages == 4].value_counts().sort_index().to_dict()

    # Neighbours
    def nb(col, k=5):
        out = []
        for a, b in sorted(pairs):
            va, vb = now.loc[a, col], now.loc[b, col]
            if pd.notna(va) and pd.notna(vb):
                out.append({"a": name(a), "b": name(b), "a_value": rnd(va, 1), "b_value": rnd(vb, 1),
                            "gap": rnd(abs(va - vb), 1), "_exact": float(abs(va - vb))})
        out = sorted(out, key=lambda x: (-x["_exact"], x["a"], x["b"]))[:k]
        for x in out:
            x.pop("_exact")
        return out
    neigh = {c: nb(c) for c in ("total_treated", "total_queue", "gp_median_days", "pct_within_7",
                                "slot_issues_per_100", "slot_issues_per_100_referred", "treated_median", "waiting_median",
                                "tests_pct_6_plus")}

    # Trend
    both = now.join(ago, rsuffix="_ago")
    change = {}
    for c in ("total_treated", "total_queue", "gp_median_days", "pct_within_7", "slot_issues_per_100", "treated_median",
              "waiting_median", "pct_under_18", "tests_pct_6_plus", "admitted_median", "nonadmitted_median"):
        d = (both[c].astype(float) - both[c + "_ago"].astype(float)).dropna()
        change[c] = {"n": int(len(d)), "most_up": [(name(a), rnd(both.loc[a, c + "_ago"], 1), rnd(both.loc[a, c], 1))
                                                   for a in d.sort_values(ascending=False).index[:5]],
                     "most_down": [(name(a), rnd(both.loc[a, c + "_ago"], 1), rnd(both.loc[a, c], 1))
                                   for a in d.sort_values().index[:5]],
                     "areas_up": int((d > 0).sum()), "areas_down": int((d < 0).sum()), "median_change": rnd(d.median(), 2)}

    # Output table
    table = now.copy()
    for st in STAGE_MEASURES:
        table[f"rank_{st}"] = ranks[st]
    table["rank_total"] = ranks["total"]
    table["rank_total_queue"] = ranks["total_queue"]
    table["spread"] = pct["spread"]
    table = table.sort_values(["rank_total", "area"], na_position="last")
    table.to_csv(D / "areas.csv")
    ago.to_csv(D / "areas_year_ago.csv")

    def stage_card(a):
        r = table.loc[a]
        return {k: (rnd(r[k], 2) if isinstance(r[k], float) else (None if pd.isna(r[k]) else r[k]))
                for k in ("area", "total_treated", "total_queue", "gp_median_days", "pct_same_day", "pct_within_7",
                          "pct_over_14", "slot_issues_per_100", "slot_issues_per_100_referred", "treated_median", "admitted_median",
                          "nonadmitted_median", "waiting_median", "pct_under_18", "pct_over_52", "tests_pct_6_plus",
                          "tests_median", "rank_total", "rank_gp", "rank_referral", "rank_hospital", "rank_tests",
                          "rank_total_queue", "spread")}

    ranked = table[table.rank_total.notna()]
    facts = {
        "_label": "Illustrative: if you waited the typical time at every stage. Not any patient's actual wait.",
        "months": {"gp": NOW, "referral": ERS_NOW, "hospital": NOW, "tests": NOW,
                   "year_ago": {"gp": YEAR_AGO, "referral": ERS_YEAR_AGO, "hospital": YEAR_AGO, "tests": YEAR_AGO}},
        "sources": SRC,
        "rules": {"min_waits": MIN_WAITS, "min_treated": MIN_TREATED, "min_appts": MIN_APPTS,
                  "min_bookings": MIN_BOOKINGS, "gap_limit_pct": AREA_GAP_LIMIT, "ers_min_cover_pct": ERS_MIN_COVER},
        "coverage": {"areas": 36, "stage_counts": counts, "total_ranked": int(ranked.shape[0]),
                     "rtt_no_data_now": {name(a): now.loc[a, "rtt_status"] for a in now.index if now.loc[a, "rtt_status"] != "ok"},
                     "rtt_no_data_year_ago": {name(a): ago.loc[a, "rtt_status"] for a in ago.index if ago.loc[a, "rtt_status"] != "ok"},
                     "ers_share_of_england_slot_issues_allocated_pct": rnd(stages["now"]["ers_alloc"], 1),
                     "ers_cover_min": rnd(now.ers_cover.min(), 1), "ers_flagged_providers": stages["now"]["ers_flagged"],
                     "dm01_mix_share_of_tests_matched_pct": rnd(stages["now"]["mix_cover"], 1),
                     "dm01_mix_unmatched_top": {k: int(v) for k, v in stages["now"]["mix_unmatched"].head(10).items()},
                     "ers_no_data": [name(a) for a in now.index if pd.isna(now.loc[a, "slot_issues_per_100"])]},
        "england": {"now": {k: rnd(v, 4) for k, v in eng_now.items()}, "year_ago": {k: rnd(v, 4) for k, v in eng_ago.items()}},
        "fastest5": [stage_card(a) for a in ranked.index[:5]],
        "slowest5": [stage_card(a) for a in ranked.index[-5:][::-1]],
        "correlations": corr,
        "profiles": {"slow_at_every_stage": [name(a) for a in slow_all], "fast_at_every_stage": [name(a) for a in fast_all],
                     "slow_on_all_three_measured_no_hospital_figure": [name(a) for a in slow_measured],
                     "total_rank_equals_hospital_rank": bool((ranks.total.dropna() == ranks.hospital.dropna()).all()),
                     "slow_somewhere_fast_elsewhere": [name(a) for a in mixed],
                     "slowest_third_count_distribution_4_stages": {int(k): int(v) for k, v in dist.items()},
                     "biggest_spread": [stage_card(a) for a in pct.sort_values("spread", ascending=False).index[:5]]},
        "neighbours": neigh,
        "change": change,
        "gp_flagged_practices": len(gp_flags),
    }
    # Every figure, one row each, with the area's codes, the measure code, month and source file.
    ons = {f["properties"]["ICB26NM"].upper(): f["properties"]["ICB26CD"] for f in geo}
    gpi = pd.read_csv(PROJECT / "data/processed/gpad/icb_month.csv")
    ods = {n.upper(): c for c, n in gpi[gpi.month == NOW][["icb_code", "icb_name"]].values}
    MEASURES = {  # code: (column, stage, unit, source key, label)
        "TW.TOTAL": ("total_treated", "total", "weeks", "rtt+gp", "Illustrative journey: GP typical + treated typical"),
        "TW.TOTAL_QUEUE": ("total_queue", "total", "weeks", "rtt+gp", "Illustrative journey, queue view: GP typical + still-waiting typical"),
        "GP.MEDIAN_DAYS": ("gp_median_days", "gp", "days", "gp", "GP appointments: half were within this many days of booking"),
        "GP.SAME_DAY": ("pct_same_day", "gp", "%", "gp", "GP appointments on the day of booking"),
        "GP.WITHIN_7": ("pct_within_7", "gp", "%", "gp", "GP appointments within 7 days of booking"),
        "GP.OVER_14": ("pct_over_14", "gp", "%", "gp", "GP appointments more than 14 days after booking"),
        "ERS.PER_100_BOOKINGS": ("slot_issues_per_100", "referral", "per 100", "ers", "Slot issues per 100 direct bookings"),
        "ERS.PER_100_REFERRED": ("slot_issues_per_100_referred", "referral", "per 100", "ers", "Slot issues per 100 new clock starts"),
        "RTT.TREATED_MEDIAN": ("treated_median", "hospital", "weeks", "rtt", "Typical total wait, people treated (admitted + non-admitted)"),
        "RTT.ADMITTED_MEDIAN": ("admitted_median", "hospital", "weeks", "rtt", "Typical total wait, treated with an operation or procedure"),
        "RTT.NONADMITTED_MEDIAN": ("nonadmitted_median", "hospital", "weeks", "rtt", "Typical total wait, treated in clinic"),
        "RTT.WAITING_MEDIAN": ("waiting_median", "hospital", "weeks", "rtt", "Typical wait so far, people still waiting"),
        "RTT.UNDER_18": ("pct_under_18", "hospital", "%", "rtt", "Still waiting: share under 18 weeks"),
        "RTT.OVER_52": ("pct_over_52", "hospital", "%", "rtt", "Still waiting: share over 52 weeks"),
        "DM01.OVER_6": ("tests_pct_6_plus", "tests", "%", "dm01", "Tests: share waiting 6+ weeks (where patients live)"),
        "DM01.MEDIAN": ("tests_median", "tests", "weeks", "dm01", "Tests: typical wait so far"),
        "DM01.OVER_6_MIX": ("tests_pct_6_plus_mix", "tests", "%", "dm01", "Tests: share 6+ weeks, provider-mix mapping (check only)"),
    }
    def month_of(stage, label):
        if stage == "referral":
            return ERS_NOW if label == "now" else ERS_YEAR_AGO
        return NOW if label == "now" else YEAR_AGO
    figures = []
    for label, tab, eng in (("now", now, eng_now), ("year_ago", ago, eng_ago)):
        for code, (col, stage, unit, src, lab) in MEASURES.items():
            srcs = "; ".join(SRC[s] for s in src.split("+"))
            ev = eng.get(col) if col in eng else (eng.get("ers_slot_issues_per_100") if col == "slot_issues_per_100" else None)
            figures.append({"code": code, "area": "England", "ons": "E92000001", "ods": None, "period": label,
                            "month": month_of(stage, label), "value": rnd(ev, 2), "unit": unit, "measure": lab,
                            "basis": "commissioner basis (NONC left out)" if src in ("rtt", "dm01", "rtt+gp") else "all",
                            "source": srcs, "script": "out/the-whole-wait/analyse.py"})
            for icb in tab.index:
                v = tab.loc[icb, col]
                figures.append({"code": code, "area": name(icb), "ons": ons.get(icb), "ods": ods.get(icb),
                                "period": label, "month": month_of(stage, label), "value": rnd(v, 2), "unit": unit,
                                "measure": lab, "status": "ok" if pd.notna(v) else "too few to report / no data",
                                "source": srcs, "script": "out/the-whole-wait/analyse.py"})
    facts["figures"] = figures
    (HERE / "facts.json").write_text(json.dumps(facts, indent=1, default=lambda o: None if pd.isna(o) else o))
    print(json.dumps({k: facts[k] for k in ("coverage", "england")}, indent=1, default=str))


if __name__ == "__main__":
    main()
