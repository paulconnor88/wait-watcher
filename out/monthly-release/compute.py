"""Monthly release: the England figures behind the three headline images.

Usage:  python out/monthly-release/compute.py --month 2026-08
Writes: out/monthly-release/<month>/facts.json

Every figure is read from NHS England's own published files in data/raw/published/
(the same files the kitchen's gate, kitchen/reconcile.py, reads), and from the month's
release file, data/releases/<month>.json. Nothing is typed in by hand.

Counts of waits use NHS England's series *with estimates for missing data*, so a
hospital that stops or starts sending figures between months doesn't move the
comparison. The figure from submitted data alone is kept beside it.
"""
import argparse
import calendar
import glob
import hashlib
import json
import os
from datetime import date

import pandas as pd

PROJECT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PUB = os.path.join(PROJECT, "data", "raw", "published")


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def prev_month(m):
    y, mo = map(int, m.split("-"))
    return f"{y - 1}-12" if mo == 1 else f"{y}-{mo - 1:02d}"


def label(m):
    y, mo = map(int, m.split("-"))
    return f"{calendar.month_name[mo]} {y}"


def one(pattern):
    hits = sorted(glob.glob(os.path.join(PUB, pattern)))
    if len(hits) != 1:
        raise SystemExit(f"Expected one file for {pattern}, found {len(hits)}: {hits}")
    return hits[0]


def rtt_overview(month):
    """NHS England's RTT Overview Timeseries for this month, by column header."""
    y, mo = month.split("-")
    tag = calendar.month_abbr[int(mo)] + y[2:]          # e.g. Aug26
    path = one(f"RTT-Overview-Timeseries-Including-Estimates-for-Missing-Trusts-{tag}-*.xlsx")
    raw = pd.read_excel(path, header=None)
    head = [str(c).replace("\n", " ").strip() for c in raw.iloc[11]]
    body = raw.iloc[12:].copy()
    body.columns = range(raw.shape[1])
    def as_month(v):
        """NHS England writes most months as dates, but footnoted ones as text, e.g. '* Feb-24'."""
        if isinstance(v, str):
            t = v.replace("*", "").strip()
            try:
                return pd.to_datetime(t, format="%b-%y").strftime("%Y-%m")
            except ValueError:
                return None
        d = pd.to_datetime(v, errors="coerce")
        return None if pd.isna(d) else d.strftime("%Y-%m")
    body["month"] = body[2].map(as_month)
    footnoted = sorted(m for m, v in zip(body["month"], body[2]) if m and isinstance(v, str) and "*" in v)
    body = body.dropna(subset=["month"]).set_index("month")

    def col(name, occurrence=0):
        idx = [i for i, h in enumerate(head) if h == name][occurrence]
        return pd.to_numeric(body[idx], errors="coerce")

    out = pd.DataFrame({
        "waits": col("Total waiting (mil)"),
        "waits_est": col("Total waiting (mil) with estimates for missing data"),
        "people_est": col("Estimated number of unique patients (mil)"),
        "over_52": col("No. > 52 weeks"),
        "over_52_est": col("No. > 52 weeks with estimates for missing data"),
        "pct_18": col("% within 18 weeks") * 100,
        "pct_18_est": col("% within 18 weeks with estimates for missing data") * 100,
        "median_waiting": col("Median wait (weeks)"),
    }).dropna(subset=["waits"])
    out.attrs["footnoted"] = footnoted
    return path, out


def dm01(month):
    """NHS England's Monthly Diagnostics Timeseries: England total waiting and 6+ weeks."""
    y, mo = month.split("-")
    path = one(f"Monthly-Diagnostics-Timeseries-{calendar.month_name[int(mo)]}-{y}_*.xls")
    xl = pd.ExcelFile(path)

    def total_row(sheet):
        df = pd.read_excel(xl, sheet_name=sheet, header=None)
        dates = pd.to_datetime(df.iloc[14], errors="coerce", format="mixed")
        row = next(i for i in range(15, 40) if str(df.iloc[i, 2]).strip().lower().startswith("total"))
        return pd.Series({d.strftime("%Y-%m"): float(df.iloc[row, k])
                          for k, d in enumerate(dates) if d == d and pd.notna(pd.to_numeric(df.iloc[row, k], errors="coerce"))})

    waiting = total_row("Total Waiting List")
    over6 = total_row("6+ Week Waits")
    return path, pd.DataFrame({"tests_waiting": waiting, "tests_over_6": over6,
                               "pct_over_6": over6 / waiting * 100}).dropna()


def same_pair_history(series, month, first_year):
    """For each earlier year, did the measure go up between the same two calendar months?"""
    y, mo = map(int, month.split("-"))
    rows = []
    for yr in range(first_year, y):
        a, b = prev_month(f"{yr}-{mo:02d}"), f"{yr}-{mo:02d}"
        if a in series.index and b in series.index:
            rows.append({"year": yr, "from": float(series[a]), "to": float(series[b]),
                         "rose": bool(series[b] > series[a])})
    return rows


def streak(series, month):
    """The latest month's direction ('up', 'down' or 'flat') and how many months in a row, up to and including
    `month`, the measure moved that way. Returns (n, direction, month the streak started from)."""
    a, b = series[prev_month(month)], series[month]
    direction = "up" if b > a else "down" if b < a else "flat"
    if direction == "flat":
        return 0, direction, month
    n, m = 0, month
    while prev_month(m) in series.index and ((series[m] > series[prev_month(m)]) == (direction == "up")) \
            and series[m] != series[prev_month(m)]:
        n += 1
        m = prev_month(m)
    return n, direction, m


def shift_year(m, k):
    return f"{int(m[:4]) - k}{m[4:]}"


def pct18_block(rtt, month, last, year_ago, eng):
    """The share of waits within 18 weeks: NHS England's figure from submitted data (what the gate and the release
    file check), with its with-estimates figure beside it, the last month it was this high, and the same two
    months in earlier years."""
    s = rtt["pct_18"]
    now = float(s[month])
    ours = eng["pct_under_18"]["now"]["value"]
    if abs(ours - now) >= 0.005:
        raise SystemExit(f"18-week share: published {now:.3f} but release file {ours:.3f}")
    earlier = s[(s.index < month) & (s >= now)].dropna()
    return {
        "basis": "Waits still open at the month end that had waited 18 weeks or less, as a share of all open waits; "
                 "NHS England's figure from submitted data. The standard is 92%.",
        "now": round(now, 2), "last": round(float(s[last]), 2), "year_ago": round(float(s[year_ago]), 2),
        "now_est": round(float(rtt.loc[month, "pct_18_est"]), 2), "last_est": round(float(rtt.loc[last, "pct_18_est"]), 2),
        "change_points": round(now - float(s[last]), 2),
        "highest_since": earlier.index[-1] if len(earlier) else None,
        "highest_since_value": round(float(earlier.iloc[-1]), 2) if len(earlier) else None,
        "same_months_before": [dict(r, **{"from": round(r["from"], 2), "to": round(r["to"], 2)})
                               for r in same_pair_history(s, month, 2016)],
    }


def run_of_rises(series, month):
    """How many months in a row, up to and including `month`, the measure rose."""
    n, m = 0, month
    while prev_month(m) in series.index and series[m] > series[prev_month(m)]:
        n += 1
        m = prev_month(m)
    return n, m   # m is the month the run started from (the low point)


RTT_RAW = os.path.join(PROJECT, "data", "raw", "rtt")
SERIES_FROM = "2012-04"   # the long charts start when the 92% standard was introduced (NHS England's RTT user guidance)
MIN_WAITS = 10_000        # hospitals ranked: NHS acute or specialist trusts with 10,000+ waits in both months
MIN_RANK_COUNT = 150      # data check: under 150, don't rank (year-long waits)


def provider_month(month):
    """Waits still open by provider from the RTT Full CSV: total, within 18 weeks, over 52 weeks."""
    y, mo = month.split("-")
    hits = glob.glob(os.path.join(RTT_RAW, f"{y}{mo}*-RTT-{calendar.month_name[int(mo)]}-{y}-full-extract*.csv"))
    if len(hits) != 1:
        raise SystemExit(f"Expected one RTT Full CSV for {month}, found {hits}")
    t = pd.read_csv(hits[0], low_memory=False)
    t = t[(t["RTT Part Description"] == "Incomplete Pathways") & (t["Treatment Function Code"] == "C_999")].copy()
    bands = [c for c in t.columns if c.startswith("Gt ") and c.endswith("SUM 1")]
    t[bands] = t[bands].fillna(0)
    upper = {c: int(c.split()[3]) if "To" in c else 105 for c in bands}
    t["total"] = t[bands].sum(axis=1)
    t["within_18"] = t[[c for c in bands if upper[c] <= 18]].sum(axis=1)
    t["over_52"] = t[[c for c in bands if upper[c] > 52]].sum(axis=1)
    g = t.groupby(["Provider Org Code"]).agg(name=("Provider Org Name", "first"), total=("total", "sum"),
                                              within_18=("within_18", "sum"), over_52=("over_52", "sum"))
    return hits[0], g


def usual_wobble(month, measure):
    """75th percentile of the size of month-on-month changes for ranked-size NHS trusts, previous 12 months
    (same rule as the release file's proposed wobble), from the kitchen's provider history."""
    h = pd.read_csv(os.path.join(PROJECT, "data", "processed", "rtt", "history.csv"))
    h = h[(h["treatment_function_code"] == "C_999") & (h["rtt_part"] == "Incomplete Pathways")]
    months = []
    m = prev_month(month)
    for _ in range(13):
        months.append(m); m = prev_month(m)
    h = h[h["month"].isin(months)].pivot_table(index="provider_code", columns="month",
                                                 values=["total_patients", "pct_within_18_weeks", "over_52_weeks"])
    ms = sorted(months)
    changes = []
    for a, b in zip(ms, ms[1:]):
        ok = (h[("total_patients", a)] >= MIN_WAITS) & (h[("total_patients", b)] >= MIN_WAITS)
        if measure == "pct":
            d = (h[("pct_within_18_weeks", b)] - h[("pct_within_18_weeks", a)])[ok]
        elif measure == "waits":
            d = ((h[("total_patients", b)] / h[("total_patients", a)] - 1) * 100)[ok]
        else:
            ok &= (h[("over_52_weeks", a)].clip(lower=0) + 0 >= MIN_RANK_COUNT) | (h[("over_52_weeks", b)] >= MIN_RANK_COUNT)
            d = ((h[("over_52_weeks", b)] / h[("over_52_weeks", a)] - 1) * 100)[ok]
        changes += list(d.dropna().abs())
    return round(float(pd.Series(changes).quantile(0.75)), 2), len(changes)


RECODE_MAX_TOTAL_PCT = 3.0   # the hospital's own list moved less than this...
RECODE_MIN_SHIFT = 2_000     # ...but at least this many of its waits left one area and this many arrived in another


def area_recoding(month, last, rel):
    """Hospitals whose own waiting list barely changed while thousands of their waits moved between areas: a change
    in which commissioner (area) the patients are recorded under, not in how many are waiting. Areas are matched to
    the release file's areas by today's ICB (kitchen mapping). Returns one entry per such hospital."""
    mapping = json.load(open(os.path.join(PROJECT, "data", "processed", "rtt", "icb_mapping.json")))["by_commissioner_code"]

    def norm(n):
        n = str(n).upper().replace("INTEGRATED CARE BOARD", "").replace("NHS ", "").strip()
        return " ".join(n.split())

    names = {norm(a["name"]): a["name"] for a in rel["areas"]}

    def table(m):
        path = provider_month(m)[0]
        t = pd.read_csv(path, low_memory=False)
        t = t[(t["RTT Part Description"] == "Incomplete Pathways") & (t["Treatment Function Code"] == "C_999")
              & (t["Commissioner Org Code"].astype(str) != "NONC")].copy()
        bands = [c for c in t.columns if c.startswith("Gt ") and c.endswith("SUM 1")]
        t["w"] = t[bands].fillna(0).sum(axis=1)
        t["area"] = t["Commissioner Org Code"].map(mapping).map(lambda n: names.get(norm(n)) if isinstance(n, str) else None)
        return t.groupby(["Provider Org Code", "area"])["w"].sum(), t.groupby("Provider Org Code").agg(
            name=("Provider Org Name", "first"), total=("w", "sum"))

    by_now, tot_now = table(month)
    by_last, tot_last = table(last)
    both = pd.concat([by_last.rename("last"), by_now.rename("now")], axis=1).fillna(0)
    both["change"] = both["now"] - both["last"]
    out = []
    for code in both.index.get_level_values(0).unique():
        if code not in tot_now.index or code not in tot_last.index:
            continue
        t0, t1 = tot_last.loc[code, "total"], tot_now.loc[code, "total"]
        if not t0 or abs(t1 / t0 - 1) * 100 >= RECODE_MAX_TOTAL_PCT:
            continue
        rows = both.loc[code]
        # A recoding moves waits out of one area and into another: a big loss AND a big gain, at the same hospital.
        if rows["change"].min() > -RECODE_MIN_SHIFT or rows["change"].max() < RECODE_MIN_SHIFT:
            continue
        small = rows[(rows["change"].abs() >= 500)].sort_values("change")
        out.append({"code": code, "name": tot_now.loc[code, "name"], "total_last": int(t0), "total_now": int(t1),
                    "moves": [{"area": a, "change": int(r["change"]), "last": int(r["last"]), "now": int(r["now"])}
                              for a, r in small.iterrows()]})
    return out


def hospitals(month, last, missing_codes):
    import json as _j
    types = _j.load(open(os.path.join(PROJECT, "data", "processed", "rtt", "lookup.json")))["provider_types"]
    p_now, now = provider_month(month)
    p_last, prev = provider_month(last)
    both = now.join(prev, lsuffix="_now", rsuffix="_last", how="outer")
    rows, left_out = [], []
    for code, r in both.iterrows():
        kind = types.get(code, "unknown")
        name = r["name_now"] if isinstance(r["name_now"], str) else r["name_last"]
        big = max(r["total_now"] if r["total_now"] == r["total_now"] else 0, r["total_last"] if r["total_last"] == r["total_last"] else 0)
        if kind not in ("acute", "specialist"):
            continue
        if big < MIN_WAITS:
            continue
        if code in missing_codes or not (r["total_now"] > 0 and r["total_last"] > 0):
            left_out.append({"code": code, "name": name, "why": "sent no figures for one or both months"})
            continue
        if min(r["total_now"], r["total_last"]) < MIN_WAITS:
            left_out.append({"code": code, "name": name, "why": f"fewer than {MIN_WAITS:,} waits in one month"})
            continue
        rows.append({
            "code": code, "name": name, "type": kind,
            "waits_now": int(r["total_now"]), "waits_last": int(r["total_last"]),
            "pct18_now": round(r["within_18_now"] / r["total_now"] * 100, 2),
            "pct18_last": round(r["within_18_last"] / r["total_last"] * 100, 2),
            "pct18_change": round(r["within_18_now"] / r["total_now"] * 100 - r["within_18_last"] / r["total_last"] * 100, 2),
            "over52_now": int(r["over_52_now"]), "over52_last": int(r["over_52_last"]),
            "over52_change": int(r["over_52_now"] - r["over_52_last"]),
            "waits_change_pct": round((r["total_now"] / r["total_last"] - 1) * 100, 2),
        })
    both_total = {"now_all_rows": int(now["total"].sum()), "last_all_rows": int(prev["total"].sum())}
    w_pct, n_pct = usual_wobble(month, "pct")
    w_52, n_52 = usual_wobble(month, "52")
    w_w, n_w = usual_wobble(month, "waits")
    for r in rows:
        r["pct18_bigger_than_usual"] = abs(r["pct18_change"]) > w_pct
        r["over52_rankable"] = max(r["over52_now"], r["over52_last"]) >= MIN_RANK_COUNT
        r["over52_change_pct"] = round((r["over52_now"] / r["over52_last"] - 1) * 100, 1) if r["over52_last"] else None
        r["over52_bigger_than_usual"] = r["over52_rankable"] and r["over52_change_pct"] is not None and abs(r["over52_change_pct"]) > w_52
    # Check flag: a share moving 10+ points in a month is more often a recording change than a real one.
    for r in rows:
        r["check_first"] = abs(r["pct18_change"]) >= 10 or abs(r["waits_change_pct"]) >= 15
        r["waits_bigger_than_usual"] = abs(r["waits_change_pct"]) > w_w
    rank = [r for r in rows if not r["check_first"]]
    by_pct = sorted([r for r in rank if r["pct18_bigger_than_usual"]], key=lambda r: r["pct18_change"])
    rank52 = sorted([r for r in rank if r["over52_bigger_than_usual"]], key=lambda r: r["over52_change"])
    return {
        "wobble_pct_points": w_pct, "wobble_over52_pct": w_52, "wobble_waits_pct": w_w,
        "wobble_rule": {"window": "the 12 month-on-month changes before this month", "percentile": 75,
                        "population": f"every provider in the kitchen's history (NHS and independent) with at least {MIN_WAITS:,} waits "
                                      "in both months of a pair; year-long waits also need 150+ in either month",
                        "counts": {"pct": n_pct, "over52": n_52, "waits": n_w}},
        "basis": "Who treats patients: each NHS acute or specialist trust's own waits (all rows of the RTT Full CSV for that provider, any commissioner).",
        "files": [os.path.basename(p_now), os.path.basename(p_last)],
        "rule": {
            "eligible": f"NHS acute and specialist trusts (kitchen provider types) with at least {MIN_WAITS:,} waits in both months and figures sent in both months",
            "under_18": f"change in share of waits under 18 weeks, percentage points; listed only if bigger than a usual month ({w_pct} points, 75th percentile of {n_pct} trust changes over the previous 12 months)",
            "over_52": f"change in waits over 52 weeks; ranked only with {MIN_RANK_COUNT}+ in either month and a change bigger than a usual month ({w_52}% , 75th percentile of {n_52} changes)",
            "check_first": "left out of rankings: share moved 10+ points, or waits moved 15%+, in a month (more often a recording change than a real one)",
        },
        "compared": len(rows),
        "provider_totals_all_rows": both_total,
        "under_18_up": [r for r in reversed(by_pct[-5:]) if r["pct18_change"] > 0],
        "under_18_down": [r for r in by_pct[:5] if r["pct18_change"] < 0],
        "over_52_down": [r for r in rank52[:5] if r["over52_change"] < 0],
        "over_52_up": [r for r in reversed(rank52[-5:]) if r["over52_change"] > 0],
        "waits_up": sorted([r for r in rank if r["waits_bigger_than_usual"] and r["waits_change_pct"] > 0],
                           key=lambda r: -r["waits_change_pct"])[:5],
        "waits_down": sorted([r for r in rank if r["waits_bigger_than_usual"] and r["waits_change_pct"] < 0],
                             key=lambda r: r["waits_change_pct"])[:5],
        "check_first": [{k: r[k] for k in ("code", "name", "pct18_change", "waits_change_pct")} for r in rows if r["check_first"]],
        "left_out": left_out,
        "all": rows,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--month", required=True, help="reporting month, yyyy-mm")
    month = ap.parse_args().month
    last = prev_month(month)
    year_ago = f"{int(month[:4]) - 1}{month[4:]}"

    rel_path = os.path.join(PROJECT, "data", "releases", f"{month}.json")
    rel = json.load(open(rel_path))
    if rel["reconciliation"]["status"] != "pass":
        raise SystemExit(f"Release file for {month} did not pass reconciliation; stopping.")

    rtt_path, rtt = rtt_overview(month)
    dm_path, dm = dm01(month)
    for m in (month, last, year_ago):
        if m not in rtt.index or m not in dm.index:
            raise SystemExit(f"{m} is missing from NHS England's published series.")

    # Self-check: published series must equal the release file's own counts (submitted data).
    eng = rel["england"]
    checks = {
        "waits now": (int(rtt.loc[month, "waits"]), eng["waits"]["now"]["value"]),
        "waits last month": (int(rtt.loc[last, "waits"]), eng["waits"]["last_month"]["value"]),
        "waits with estimates now": (int(rtt.loc[month, "waits_est"]), eng["waits_headline"]["now"]["value"]),
        "waits with estimates last month": (int(rtt.loc[last, "waits_est"]), eng["waits_headline"]["last_month"]["value"]),
        "over 52 now": (int(rtt.loc[month, "over_52"]), eng["over_52"]["now"]["value"]),
        "over 52 last month": (int(rtt.loc[last, "over_52"]), eng["over_52"]["last_month"]["value"]),
        "tests waiting now": (int(dm.loc[month, "tests_waiting"]), eng["tests_pct_over_6"]["now"]["counts"]["tests_waiting"]),
        "tests over 6 now": (int(dm.loc[month, "tests_over_6"]), eng["tests_pct_over_6"]["now"]["counts"]["tests_over_6"]),
        "tests waiting last month": (int(dm.loc[last, "tests_waiting"]), eng["tests_pct_over_6"]["last_month"]["counts"]["tests_waiting"]),
        "tests over 6 last month": (int(dm.loc[last, "tests_over_6"]), eng["tests_pct_over_6"]["last_month"]["counts"]["tests_over_6"]),
    }
    failed = {k: v for k, v in checks.items() if v[0] != v[1]}
    if failed:
        raise SystemExit(f"Published series and release file disagree: {failed}")

    run52, run52_from = run_of_rises(rtt["over_52_est"], month)
    run52_sub, _ = run_of_rises(rtt["over_52"], month)
    s52, dir52, s52_from = streak(rtt["over_52_est"], month)
    s52_sub, dir52_sub, _ = streak(rtt["over_52"], month)
    # The window the year-long waits charts compare: the current streak if it's 2+ months, otherwise the last 6 months.
    win_from = s52_from if s52 >= 2 else prev_month(prev_month(prev_month(prev_month(prev_month(month)))))
    window = [m for m in rtt.index if win_from <= m <= month]
    yr13 = [m for m in rtt.index if year_ago <= m <= month]

    facts = {
        "month": month, "month_label": label(month),
        "last_month": last, "last_month_label": label(last),
        "year_ago": year_ago, "year_ago_label": label(year_ago),
        "generated_on": date.today().isoformat(),
        "sources": [
            {"file": os.path.basename(rtt_path), "sha256": sha(rtt_path),
             "title": f"NHS England, Referral to Treatment waiting times, {label(month)}: RTT Overview Timeseries including estimates for missing trusts"},
            {"file": os.path.basename(dm_path), "sha256": sha(dm_path),
             "title": f"NHS England, Diagnostic waiting times and activity (DM01), {label(month)}: Monthly Diagnostics Timeseries"},
            {"file": os.path.basename(rel_path), "sha256": sha(rel_path),
             "title": "The Waiting Times release file (missing hospitals, reconciliation)"},
        ],
        "self_check": {k: {"published": a, "release_file": b, "match": a == b} for k, (a, b) in checks.items()},
        "missing_hospitals": [{"code": h["code"], "name": h["name"], "last_sent": h["estimated_by_nhs_england_from"]}
                              for h in rel["missing"]["hospitals"]],
        "list": {
            "basis": "Waits still open at the month end, with NHS England's estimates for hospitals that sent no figures. Waits, not people.",
            "now": int(rtt.loc[month, "waits_est"]), "last": int(rtt.loc[last, "waits_est"]),
            "change": int(rtt.loc[month, "waits_est"] - rtt.loc[last, "waits_est"]),
            "change_pct": round(float((rtt.loc[month, "waits_est"] / rtt.loc[last, "waits_est"] - 1) * 100), 2),
            "submitted_only_now": int(rtt.loc[month, "waits"]), "submitted_only_last": int(rtt.loc[last, "waits"]),
            "submitted_only_change": int(rtt.loc[month, "waits"] - rtt.loc[last, "waits"]),
            "people_est_now": int(round(rtt.loc[month, "people_est"])),
            "people_est_last": int(round(rtt.loc[last, "people_est"])),
            "year_ago": int(rtt.loc[year_ago, "waits_est"]),
            "series_13": {m: int(rtt.loc[m, "waits_est"]) for m in yr13},
            "same_months_before": same_pair_history(rtt["waits_est"], month, 2016),
        },
        "over_52": {
            "basis": "Waits still open that had lasted more than 52 weeks, with NHS England's estimates for hospitals that sent no figures.",
            "now": int(rtt.loc[month, "over_52_est"]), "last": int(rtt.loc[last, "over_52_est"]),
            "change": int(rtt.loc[month, "over_52_est"] - rtt.loc[last, "over_52_est"]),
            "submitted_only_now": int(rtt.loc[month, "over_52"]), "submitted_only_last": int(rtt.loc[last, "over_52"]),
            "rises_in_a_row": run52, "rises_in_a_row_submitted_only": run52_sub, "run_started_from": win_from,
            "streak": s52, "direction": dir52, "streak_submitted_only": s52_sub, "direction_submitted_only": dir52_sub,
            "window_is_streak": s52 >= 2,
            "series_run": {m: int(rtt.loc[m, "over_52_est"]) for m in window},
            "year_ago": int(rtt.loc[year_ago, "over_52_est"]),
            "change_vs_year_ago_pct": round(float((rtt.loc[month, "over_52_est"] / rtt.loc[year_ago, "over_52_est"] - 1) * 100), 1),
            "run_same_months_previous_years": {
                shift_year(month, k)[:4]: {shift_year(m2, k): int(rtt.loc[shift_year(m2, k), "over_52_est"])
                                           for m2 in window if shift_year(m2, k) in rtt.index}
                for k in (2, 1)},
        },
        "pct18": pct18_block(rtt, month, last, year_ago, eng),
        "tests": {
            "basis": "Waits for one of 15 key tests (DM01) at the month end; someone waiting for two tests counts twice. Standard: under 1% waiting over six weeks.",
            "pct_now": round(float(dm.loc[month, "pct_over_6"]), 2), "pct_last": round(float(dm.loc[last, "pct_over_6"]), 2),
            "over_6_now": int(dm.loc[month, "tests_over_6"]), "over_6_last": int(dm.loc[last, "tests_over_6"]),
            "waiting_now": int(dm.loc[month, "tests_waiting"]), "waiting_last": int(dm.loc[last, "tests_waiting"]),
            "pct_year_ago": round(float(dm.loc[year_ago, "pct_over_6"]), 2),
            "same_months_before": [dict(r, **{"from": round(r["from"], 2), "to": round(r["to"], 2)})
                                   for r in same_pair_history(dm["pct_over_6"], month, 2016)],
        },
    }
    # Longer series for the web charts (all NHS England published figures, with estimates).
    start = f"{int(month[:4]) - 4}{month[4:]}"
    long_m = [m for m in rtt.index if start <= m <= month]
    facts["series"] = {
        "months": long_m,
        "footnoted_months": rtt.attrs.get("footnoted", []),
        "waits_est": [int(rtt.loc[m, "waits_est"]) for m in long_m],
        "over_52_est": [int(rtt.loc[m, "over_52_est"]) for m in long_m],
        "pct18": [round(float(rtt.loc[m, "pct_18"]), 2) for m in long_m],
        # From April 2012, when the 92% standard began (NHS England's series starts in August 2007).
        "from_2012": {"months": [m for m in rtt.index if SERIES_FROM <= m <= month],
                      "waits_est": [int(rtt.loc[m, "waits_est"]) for m in rtt.index if SERIES_FROM <= m <= month],
                      "over_52_est": [int(rtt.loc[m, "over_52_est"]) for m in rtt.index if SERIES_FROM <= m <= month],
                      "pct18": [round(float(rtt.loc[m, "pct_18"]), 2) for m in rtt.index if SERIES_FROM <= m <= month]},
        "tests_pct_by_year": {str(y): {m: round(float(dm.loc[m, "pct_over_6"]), 2) for m in dm.index if m.startswith(str(y))}
                              for y in range(int(month[:4]) - 2, int(month[:4]) + 1)},
    }
    facts["hospitals"] = hospitals(month, last, {h["code"] for h in rel["missing"]["hospitals"]})
    # Which providers stopped or started sending figures between the two months (NHS England's missing-data file).
    miss = json.load(open(os.path.join(PROJECT, "data", "processed", "rtt", "missing_trusts.json")))["months"]
    lk = json.load(open(os.path.join(PROJECT, "data", "processed", "rtt", "lookup.json")))
    hist = pd.read_csv(os.path.join(PROJECT, "data", "processed", "rtt", "history.csv"))
    hist = hist[(hist["treatment_function_code"] == "C_999") & (hist["rtt_part"] == "Incomplete Pathways")]
    def size(code, m):
        v = hist[(hist["provider_code"] == code) & (hist["month"] == m)]["total_patients"]
        return int(v.iloc[0]) if len(v) else None
    now_m, last_m = set(miss.get(month, {})), set(miss.get(last, {}))
    facts["submission_changes"] = {
        "stopped": [{"code": c, "name": lk["providers"].get(c, c), "type": lk["provider_types"].get(c), "waits_in_last_month": size(c, last)}
                    for c in sorted(now_m - last_m)],
        "returned": [{"code": c, "name": lk["providers"].get(c, c), "type": lk["provider_types"].get(c), "waits_this_month": size(c, month)}
                     for c in sorted(last_m - now_m)],
    }
    facts["areas"] = {"basis": rel["meta"]["basis"], "changes": rel["changes"],
                      "missing": rel["missing"]["areas"], "from": os.path.basename(rel_path),
                      "recoding": area_recoding(month, last, rel)}
    out_dir = os.path.join(os.path.dirname(__file__), month)
    os.makedirs(out_dir, exist_ok=True)
    json.dump(facts, open(os.path.join(out_dir, "facts.json"), "w"), indent=1)
    print("submission changes:", facts["submission_changes"])
    H = facts["hospitals"]
    print(json.dumps({k: H[k] for k in ("compared", "provider_totals_all_rows", "check_first", "left_out")}, indent=1))
    for k in ("under_18_up", "under_18_down", "over_52_down", "over_52_up"):
        print(k, [(r["name"][:40], r["pct18_change"], r["over52_last"], r["over52_now"]) for r in H[k]])
    print("self-check:", "all match" if not failed else failed)


if __name__ == "__main__":
    main()
