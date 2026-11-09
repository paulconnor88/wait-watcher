"""kitchen/release.py - one release file per NHS England monthly publication, for the release pages.

    python kitchen/release.py            # the latest RTT month the kitchen has (icb_mapping.json's latest_month)
    python kitchen/release.py 2026-08    # a given month

Run after kitchen/run_all.py (it needs the gate's reconciliation.json for the month, and stops if the gate failed).
Writes data/releases/<yyyy-mm>.json. The release page (web/release_pages.py) reads only this file.

Where every number comes from:
  - Hospital waits: NHS England's RTT Full CSV extract for the month, last month and a year earlier
    (data/raw/rtt/*.csv). All departments (C_999 rows). Areas: the 36 ICBs as they are today (ONS April 2026
    boundaries), by where patients live, using the kitchen's own mapping (rtt.today_icb). Patients not commissioned
    by an English ICB (NONC) are left out, so England is NHS England's own figure (commissioner basis,
    kitchen/DEFINITIONS.md).
  - Tests: NHS England's DM01 full extract for the same three months (data/raw/dm01/*.zip), TOTAL rows, same basis.
  - Typical waits: the interpolated median of the weekly bands, the postcode lottery's own function
    (out/the-whole-wait/analyse.py), so the two pages can never disagree.
  - Missing trusts: NHS England's Missing data adjustments file, as the kitchen reads it
    (data/processed/rtt/missing_trusts.json, area_history.csv). An area where trusts that sent nothing held more
    than AREA_GAP_LIMIT % of its waits has no hospital figure that month (the postcode lottery's rule).
  - Small numbers: the postcode lottery's thresholds (out/the-whole-wait/method.md: 1,000 waits, 150 treated), and
    the data check's "under 150, don't rank" for counts (skills/wait-watcher-data-check/SKILL.md). A small figure is
    marked and never ranked in "changes".
  - Reconciliation: England's figures here against NHS England's own published series (the same files the gate,
    kitchen/reconcile.py, read): RTT Overview Timeseries and the Monthly Diagnostics Timeseries. Counts must match
    exactly; medians to two decimal places; shares to one.

Nothing is typed by hand: months, files and dates all come from the data. The script stops on any surprise rather
than guess (an old ICB it can't place, a file it can't find, a figure that differs from the postcode lottery's).
"""
import datetime
import hashlib
import json
import math
import re
import subprocess
import sys
import zipfile
from pathlib import Path

KITCHEN = Path(__file__).resolve().parent
PROJECT = KITCHEN.parent
sys.path.insert(0, str(PROJECT / ".venv/lib/python3.9/site-packages"))
sys.path.insert(0, str(KITCHEN / "sources"))
sys.path.insert(0, str(KITCHEN))
sys.path.insert(0, str(PROJECT / "out/the-whole-wait"))

import pandas as pd  # noqa: E402
import requests  # noqa: E402
from common import read_xlsx_rows  # noqa: E402
from rtt import AREA_GAP_LIMIT, raw_csv_for, today_icb  # noqa: E402
import analyse  # noqa: E402  (the postcode lottery's analysis: medians, band edges, thresholds, area names)

RAW = PROJECT / "data/raw"
PROCESSED = PROJECT / "data/processed"
OUT_DIR = PROJECT / "data/releases"
SCHEMA = "release/1"

MIN_WAITS, MIN_TREATED = analyse.MIN_WAITS, analyse.MIN_TREATED
MIN_RANK_COUNT = 150   # skills/wait-watcher-data-check/SKILL.md: "under 150, don't rank"
TOP = 3                # areas in each direction in "changes"

# Old ICBs whose local codes can't be put under today's ICBs (they don't appear in later data). Each lists the areas
# it fed; those areas get no figure in a month where the old ICB holds waits (the postcode lottery's Frimley rule).
UNPLACEABLE = {"NHS FRIMLEY INTEGRATED CARE BOARD": sorted(analyse.FRIMLEY)}
# Commissioners that aren't an area (national specialised commissioning and the like) count in England only.
NOT_AN_AREA = re.compile(r"^(NHS ENGLAND|Unknown$)", re.I)

PARTS = {"Incomplete Pathways": "waiting", "Completed Pathways For Admitted Patients": "admitted",
         "Completed Pathways For Non-Admitted Patients": "nonadmitted"}
DM01_BANDS, DM01_EDGES = analyse.DM01_BANDS, analyse.DM01_EDGES

MEASURES = {
    "waits": {"label": "Waiting list size", "unit": "waits", "kind": "count",
              "about": "Referral to treatment pathways still waiting at the end of the month (waits, not people).",
              "small_if": f"waits under {MIN_WAITS:,}", "rank_by": "percent change"},
    "pct_under_18": {"label": "Waiting under 18 weeks", "unit": "%", "kind": "share", "standard": 92,
                     "about": "Share of waits still waiting that had waited 18 weeks or less. The standard is 92%.",
                     "small_if": f"waits under {MIN_WAITS:,}", "rank_by": "percentage-point change"},
    "over_52": {"label": "Waits over a year", "unit": "waits", "kind": "count",
                "about": "Waits still waiting that had waited more than 52 weeks.",
                "small_if": f"waits under {MIN_WAITS:,}, or fewer than {MIN_RANK_COUNT} waits over 52 weeks",
                "rank_by": "percent change"},
    "median_waiting": {"label": "Typical wait, still waiting", "unit": "weeks", "kind": "weeks",
                       "about": "Median wait of waits still waiting at the end of the month (interpolated).",
                       "small_if": f"waits under {MIN_WAITS:,}", "rank_by": "change in weeks"},
    "median_treated": {"label": "Typical wait, treated", "unit": "weeks", "kind": "weeks",
                       "about": "Median total wait of pathways that ended in treatment that month, with or without an "
                                "admission (interpolated).",
                       "small_if": f"fewer than {MIN_TREATED} treated", "rank_by": "change in weeks"},
    "tests_pct_over_6": {"label": "Tests waiting over six weeks", "unit": "%", "kind": "share", "standard": "under 1%",
                         "about": "Share of waits for one of 15 key diagnostic tests (DM01) that had passed six weeks. "
                                  "DM01 counts waits for a test: someone waiting for two different tests counts twice.",
                         "small_if": f"tests waiting under {MIN_WAITS:,}", "rank_by": "percentage-point change"},
    "tests_over_6": {"label": "Tests waiting over six weeks (count)", "unit": "waits", "kind": "count",
                     "about": "Waits for one of 15 key diagnostic tests that had passed six weeks. The standard is "
                              "under 1% of waits.",
                     "small_if": f"tests waiting under {MIN_WAITS:,}, or fewer than {MIN_RANK_COUNT} over six weeks",
                     "rank_by": "percent change"},
}


SERIES_MONTHS = 24          # the trend lines: this month and the 24 before it
WOBBLE_PAIRS = 12           # PROPOSED: a month's change is "bigger than usual" when it is bigger than
WOBBLE_PERCENTILE = 75      # 3 in 4 of the month-on-month changes in the 12 months before it (see wobble())
CARDS = ["waits_headline", "pct_under_18", "over_52", "tests_pct_over_6"]   # the four number cards, in order
RANKED = ["over_52", "pct_under_18", "median_waiting", "median_treated", "tests_pct_over_6", "waits"]  # the pills
GAP_EXCLUDE = re.compile(r"^(C_999|X\d\d)$")   # PROPOSED: "Total" and NHS England's "Other - ..." groups aren't
                                              # one type of treatment, so they're left out of the gap
ANNOUNCE = ("https://www.gov.uk/api/content/government/statistics/announcements/"
            "referral-to-treatment-waiting-times-statistics-for-consultant-led-elective-care-for-{slug}")
ANNOUNCEMENTS = OUT_DIR / "_announcements.json"
GAP_MISSING_PCT = 0.5       # PROPOSED: see treatments_and_gap()


# ---------------------------------------------------------------------------- small helpers

def month_add(month, n):
    y, m = int(month[:4]), int(month[5:]) + n
    while m < 1:
        y, m = y - 1, m + 12
    while m > 12:
        y, m = y + 1, m - 12
    return f"{y}-{m:02d}"


def label(month):
    return datetime.date(int(month[:4]), int(month[5:]), 1).strftime("%B %Y")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def rel(path):
    return str(Path(path).resolve().relative_to(PROJECT))


def source_entry(role, month, path, url):
    return {"role": role, "month": month, "file": Path(path).name, "path": rel(path), "url": url,
            "bytes": Path(path).stat().st_size, "sha256": sha256(path)}


def git(*args):
    return subprocess.run(["git", *args], cwd=PROJECT, capture_output=True, text=True).stdout.strip()


def r(v, k):
    return None if v is None or (isinstance(v, float) and math.isnan(v)) else round(float(v), k)


# ---------------------------------------------------------------------------- the raw files

def rtt_file(month):
    path = raw_csv_for(month)
    if not path:
        raise SystemExit(f"No RTT Full CSV for {month} in data/raw/rtt: run kitchen/sources/rtt.py first")
    urls = json.loads((RAW / "rtt/_sources.json").read_text())
    return path, urls.get(f"rtt-{month}.zip")


def dm01_file(month):
    urls = json.loads((RAW / "dm01/_sources.json").read_text())
    name = datetime.date(int(month[:4]), int(month[5:]), 1).strftime("DM01-%B-%Y-full-extract").upper()
    found = sorted((n for n in urls if n.upper().startswith(name) and n.endswith(".zip")),
                   key=lambda n: re.search(r"/uploads/sites/\d+/(\d{4}/\d{2})/", urls[n]).group(1))
    if not found or not (RAW / "dm01" / found[-1]).exists():
        raise SystemExit(f"No DM01 full extract for {month} in data/raw/dm01: run kitchen/sources/dm01.py first")
    return RAW / "dm01" / found[-1], urls[found[-1]]   # the newest upload, as the kitchen chooses


def publication_date(month):
    """The day NHS England put the month's RTT file up (HTTP Last-Modified), kept in data/raw/rtt/_published.json.
    A month not there yet gets one HEAD request, and is added."""
    path = RAW / "rtt/_published.json"
    known = json.loads(path.read_text())
    if month not in known:
        _, url = rtt_file(month)
        if not url:
            raise SystemExit(f"No source URL for RTT {month}, so no publication date")
        head = requests.head(url, allow_redirects=True, timeout=60)
        head.raise_for_status()
        day = datetime.datetime.strptime(head.headers["Last-Modified"], "%a, %d %b %Y %H:%M:%S %Z").date()
        known[month] = {"published": day.isoformat(), "revised": "revised" in url.lower(), "url": url}
        path.write_text(json.dumps(known, indent=1))
        print(f"  publication date for {month}: {day} (HEAD {url}), saved to _published.json")
    return known[month]["published"]


# ---------------------------------------------------------------------------- band counts by area

def check_areas(found, month, areas):
    """Every commissioner either lands in one of today's areas, counts in England only, or is an old ICB we know
    can't be placed. Anything else stops the run rather than being guessed."""
    unknown = sorted(a for a in found if a not in areas and a not in UNPLACEABLE and not NOT_AN_AREA.search(a))
    if unknown:
        raise SystemExit(f"{month}: waits under commissioners that aren't one of today's areas: {unknown}. "
                         "Add them to UNPLACEABLE (with the areas they fed) or to the mapping.")
    return {area for old, fed in UNPLACEABLE.items() if old in found for area in fed}


RTT_KEYS = ["Provider Org Code", "Commissioner Org Code", "Commissioner Parent Name", "RTT Part Description",
            "Treatment Function Code"]


def rtt_counts(month, mapping, areas, by_treatment=False):
    """Weekly bands by area and part (all departments), England's, the areas each provider's waits came from, and,
    for the release month, still-waiting bands by area and treatment."""
    path, _ = rtt_file(month)
    print(f"  RTT  {month}: {path.name}")
    t = pd.read_csv(path, usecols=lambda c: c in RTT_KEYS or c.startswith("Gt "), low_memory=False)
    bands = [c for c in t.columns if c.startswith("Gt ")]
    t[bands] = t[bands].fillna(0)
    t = t[t["RTT Part Description"].isin(PARTS) & (t["Commissioner Org Code"] != "NONC")].copy()
    t["part"] = t["RTT Part Description"].map(PARTS)
    t["area"] = today_icb(t, mapping)
    tf = t[(t["part"] == "waiting") & (t["Treatment Function Code"] != "C_999")] if by_treatment else None
    t = t[t["Treatment Function Code"] == "C_999"]
    by_area = t.groupby(["area", "part"])[bands].sum()
    england = t.groupby("part")[bands].sum()
    blocked = check_areas(set(t["area"]), month, areas)
    w = t[t["part"] == "waiting"]
    providers = {p: set(g["area"][g[bands].sum(axis=1) > 0]) for p, g in w.groupby("Provider Org Code")}
    treatments = tf.groupby(["area", "Treatment Function Code"])[bands].sum() if by_treatment else None
    return bands, by_area, england, blocked, providers, treatments


def dm01_counts(month, mapping, areas):
    path, _ = dm01_file(month)
    print(f"  DM01 {month}: {path.name}")
    with zipfile.ZipFile(path) as z:
        inner = [n for n in z.namelist() if n.endswith(".csv")][0]
        with z.open(inner) as f:
            t = pd.read_csv(f, low_memory=False)
    t = t[(t["Diagnostic Tests"] == "TOTAL") & (t["Commissioner Org Code"] != "NONC")].copy()
    t[DM01_BANDS] = t[DM01_BANDS].fillna(0)
    t["area"] = today_icb(t, mapping)
    blocked = check_areas(set(t["area"]), month, areas)
    return t.groupby("area")[DM01_BANDS].sum(), t[DM01_BANDS].sum(), blocked


def rtt_measures(bands, rows):
    """The five hospital figures, and the counts behind them, from one area's (or England's) weekly bands."""
    edges = analyse.rtt_edges(bands)
    i18 = [i for i, (lo, hi) in enumerate(edges) if hi <= 18]
    o52 = [i for i, (lo, hi) in enumerate(edges) if lo >= 52]
    get = lambda part: [float(x) for x in rows.loc[part, bands]] if part in rows.index else None
    w, a, na = get("waiting"), get("admitted"), get("nonadmitted")
    out = {}
    if w:
        n = sum(w)
        within, over = sum(w[i] for i in i18), sum(w[i] for i in o52)
        out.update(waits=n, within_18=within, over_52=over,
                   pct_under_18=within / n * 100 if n else None, pct_over_52=over / n * 100 if n else None,
                   median_waiting=analyse.interp_median(w, edges))
    if a and na:
        pooled = [x + y for x, y in zip(a, na)]
        out.update(treated=sum(pooled), admitted=sum(a), nonadmitted=sum(na),
                   median_treated=analyse.interp_median(pooled, edges),
                   median_admitted=analyse.interp_median(a, edges),
                   median_nonadmitted=analyse.interp_median(na, edges))
    return out


def dm01_measures(counts):
    c = [float(x) for x in counts]
    n = sum(c)
    return {"tests_waiting": n, "tests_over_6": sum(c[6:]), "tests_pct_over_6": sum(c[6:]) / n * 100 if n else None,
            "tests_median": analyse.interp_median(c, DM01_EDGES)}


# ---------------------------------------------------------------------------- one measure, one period

def cell(key, f, status=None):
    """{value, counts, small, status}. f is the area's (or England's) figures for one month."""
    if status:
        return {"value": None, "status": status, "small": False}
    if key in ("waits", "pct_under_18", "over_52", "median_waiting"):
        if f.get("waits") is None:
            return {"value": None, "status": "no data", "small": False}
        counts = {"waits": int(f["waits"])}
        if key == "pct_under_18":
            counts["within_18"] = int(f["within_18"])
        if key == "over_52":
            counts["over_52"] = int(f["over_52"])
        value = {"waits": int(f["waits"]), "pct_under_18": r(f["pct_under_18"], 4), "over_52": int(f["over_52"]),
                 "median_waiting": r(f["median_waiting"], 4)}[key]
        small = f["waits"] < MIN_WAITS or (key == "over_52" and f["over_52"] < MIN_RANK_COUNT)
        extra = {"share_of_waits": r(f["pct_over_52"], 4)} if key == "over_52" else {}
    elif key == "median_treated":
        if f.get("treated") is None:
            return {"value": None, "status": "no data", "small": False}
        counts = {"treated": int(f["treated"]), "admitted": int(f["admitted"]), "nonadmitted": int(f["nonadmitted"])}
        value, small, extra = r(f["median_treated"], 4), f["treated"] < MIN_TREATED, {}
    elif key == "tests_pct_over_6":
        if f.get("tests_waiting") is None:
            return {"value": None, "status": "no data", "small": False}
        counts = {"tests_waiting": int(f["tests_waiting"]), "tests_over_6": int(f["tests_over_6"])}
        value, small, extra = r(f["tests_pct_over_6"], 4), f["tests_waiting"] < MIN_WAITS, {}
    else:  # tests_over_6
        if f.get("tests_waiting") is None:
            return {"value": None, "status": "no data", "small": False}
        counts = {"tests_waiting": int(f["tests_waiting"]), "tests_over_6": int(f["tests_over_6"])}
        value = int(f["tests_over_6"])
        small = f["tests_waiting"] < MIN_WAITS or f["tests_over_6"] < MIN_RANK_COUNT
        extra = {"share_of_tests": r(f["tests_pct_over_6"], 4)}
    return {"value": value, **extra, "counts": counts, "small": bool(small), "status": "small" if small else "ok"}


# ---------------------------------------------------------------------------- the blocks

def build(month):
    series = [month_add(month, -i) for i in range(SERIES_MONTHS, -1, -1)]   # oldest first, the release month last
    months = {"now": month, "last_month": month_add(month, -1), "year_ago": month_add(month, -12)}
    mapping = json.loads((PROCESSED / "rtt/icb_mapping.json").read_text())
    geo = json.loads((RAW / "icb_boundaries/icb_2026_bsc.geojson").read_text())["features"]
    ons = {g["properties"]["ICB26NM"].upper(): g["properties"]["ICB26CD"] for g in geo}
    areas = sorted(ons)
    hist = pd.read_csv(PROCESSED / "rtt/area_history.csv")
    hist = hist[hist.treatment_function_code == "C_999"]
    gap = {(m, a): (p, t) for m, a, p, t in hist[["month", "icb", "pct_waits_missing", "missing_trusts"]]
           .fillna({"pct_waits_missing": 0, "missing_trusts": ""}).values}

    figs, eng, blocked_rtt, blocked_dm, providers = {}, {}, {}, {}, {}
    treatments, bands_now = None, None
    for m in series:
        bands, by_area, england, blocked_rtt[m], providers[m], tr = rtt_counts(m, mapping, areas, m == month)
        if m == month:
            treatments, bands_now = tr, bands
        dm_area, dm_eng, blocked_dm[m] = dm01_counts(m, mapping, areas)
        eng[m] = {**rtt_measures(bands, england), **dm01_measures(dm_eng)}
        for a in areas:
            f = rtt_measures(bands, by_area.loc[a]) if a in by_area.index.get_level_values(0) else {}
            if a in dm_area.index:
                f.update(dm01_measures(dm_area.loc[a]))
            figs[(m, a)] = f

    def status(m, a, key):
        if key in ("tests_over_6", "tests_pct_over_6"):
            return "no data: area boundaries changed (Frimley)" if a in blocked_dm[m] else None
        if a in blocked_rtt[m]:
            return "no data: area boundaries changed (Frimley)"
        pct, _ = gap.get((m, a), (0.0, ""))
        if pct > AREA_GAP_LIMIT:
            return f"no data: {pct:.1f}% of waits at hospitals that sent no figures"
        return None

    # England: the commissioner basis, which must equal the kitchen's england_basis.csv to the unit, every month
    basis = pd.read_csv(PROCESSED / "rtt/england_basis.csv").set_index("month")
    dm_basis = pd.read_csv(PROCESSED / "dm01/england_basis.csv")
    dm_basis = dm_basis[dm_basis.test == "TOTAL"].set_index("month")
    for m in series:
        e = eng[m]
        for ours, col in (("waits", "waiting_commissioner_basis"), ("over_52", "over_52_commissioner_basis"),
                          ("within_18", "within_18_commissioner_basis")):
            if int(e[ours]) != int(basis.loc[m, col]):
                raise SystemExit(f"England {ours} {m}: {int(e[ours]):,} here but {int(basis.loc[m, col]):,} in "
                                 "england_basis.csv")
        for ours, all_, nonc in (("tests_waiting", "waiting_all", "waiting_nonc"),
                                 ("tests_over_6", "six_weeks_plus_all", "six_weeks_plus_nonc")):
            if int(e[ours]) != int(dm_basis.loc[m, all_] - dm_basis.loc[m, nonc]):
                raise SystemExit(f"England {ours} {m} differs from dm01/england_basis.csv")

    cells = {(m, a, k): cell(k, figs[(m, a)], status(m, a, k)) for m in series for a in areas for k in MEASURES}
    england = {k: {lab: cell(k, eng[m]) for lab, m in months.items()} for k in MEASURES}
    area_rows = []
    for a in areas:
        name = analyse.name(a)
        area_rows.append({"code": ons[a], "name": name, "icb": a, "slug": re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-"),
                          "measures": {k: {lab: cells[(m, a, k)] for lab, m in months.items()} for k in MEASURES}})

    cross_check_lottery(month, eng[month], {a["icb"]: figs[(month, a["icb"])] for a in area_rows},
                        {a["icb"]: a for a in area_rows})
    context = {"series": series, "months": months, "areas": areas, "ons": ons, "cells": cells, "eng": eng,
               "providers": providers, "treatments": treatments, "bands_now": bands_now, "blocked_rtt": blocked_rtt}
    eng_by_label = {lab: eng[m] for lab, m in months.items()}
    return months, england, area_rows, gap, eng_by_label, context


def change(key, now, before):
    if MEASURES[key]["kind"] == "count":
        return {"change": now - before, "percent_change": r((now - before) / before * 100, 4) if before else None}
    if MEASURES[key]["kind"] == "share":
        return {"change_points": r(now - before, 4)}
    return {"change_weeks": r(now - before, 4)}


RANK_FIELD = {"count": "percent_change", "share": "change_points", "weeks": "change_weeks"}


def unit_change(key, now, before):
    """The change in the unit it's ranked by: percent for counts, points for shares, weeks for typical waits."""
    if now is None or before is None:
        return None
    return change(key, now, before)[RANK_FIELD[MEASURES[key]["kind"]]]


def percentile(values, q):
    v = sorted(values)
    if not v:
        return None
    k = (len(v) - 1) * q / 100
    lo, hi = math.floor(k), math.ceil(k)
    return v[lo] + (v[hi] - v[lo]) * (k - lo)


def wobble(series_of_pairs):
    """PROPOSED rule for "a normal month's wobble": the 75th percentile of the size of every month-on-month change
    in the 12 months before this one. A change bigger than that is bigger than 3 in 4 recent monthly changes."""
    sizes = [abs(c) for c in series_of_pairs if c is not None]
    return {"value": r(percentile(sizes, WOBBLE_PERCENTILE), 4), "changes_looked_at": len(sizes),
            "rule": f"{WOBBLE_PERCENTILE}th percentile of the size of month-on-month changes over the "
                    f"{WOBBLE_PAIRS} months before this one (proposed, to be agreed)"}


def area_wobbles(ctx):
    """For each ranked measure, the usual size of an area's month-on-month change (areas with an ok figure in both
    months, the 12 month-pairs before this one)."""
    s, out = ctx["series"], {}
    pairs = list(zip(s[-WOBBLE_PAIRS - 2:-2], s[-WOBBLE_PAIRS - 1:-1]))
    for key in MEASURES:
        changes = []
        for a in ctx["areas"]:
            for m0, m1 in pairs:
                c0, c1 = ctx["cells"][(m0, a, key)], ctx["cells"][(m1, a, key)]
                if c0["status"] == "ok" and c1["status"] == "ok":
                    changes.append(unit_change(key, c1["value"], c0["value"]))
        out[key] = {**wobble(changes), "unit": RANK_FIELD[MEASURES[key]["kind"]],
                    "pairs": [f"{a}..{b}" for a, b in (pairs[0], pairs[-1])]}
    return out


def changes_block(area_rows, wobbles):
    """For each measure, the areas that moved most since last month, both ways, counting only changes bigger than
    the usual monthly wobble. Only areas whose figure is ok (not small, not no data) in both months are ranked; the
    rest are listed once, with why."""
    out = {}
    for key, spec in MEASURES.items():
        rank_field = RANK_FIELD[spec["kind"]]
        limit = wobbles[key]["value"] or 0
        ranked, left_out, below = [], [], 0
        for a in area_rows:
            now, before = a["measures"][key]["now"], a["measures"][key]["last_month"]
            if now["status"] != "ok" or before["status"] != "ok":
                left_out.append({"code": a["code"], "name": a["name"],
                                 "why": now["status"] if now["status"] != "ok" else f"last month: {before['status']}"})
                continue
            c = change(key, now["value"], before["value"])
            if c.get(rank_field) is None:
                continue
            if abs(c[rank_field]) <= limit:
                below += 1
                continue
            ranked.append({"code": a["code"], "name": a["name"], "now": now["value"], "last_month": before["value"],
                           **c, "counts_now": now["counts"], "counts_last_month": before["counts"]})
        ranked.sort(key=lambda x: (x[rank_field], x["name"]))
        up = [x for x in reversed(ranked) if x[rank_field] > 0][:TOP]
        down = [x for x in ranked if x[rank_field] < 0][:TOP]
        out[key] = {"rank_by": rank_field, "threshold": limit, "areas_compared": len(ranked) + below,
                    "areas_above_threshold": len(ranked), "little_changed": not ranked,
                    "up": up, "down": down, "left_out": left_out}
    return out


def england_cards(ctx, headline):
    """England's four card measures for every month of the series: NHS England's headline waiting list (with its
    estimates for missing hospitals), then the share under 18 weeks, waits over a year and the share of tests over
    six weeks on the commissioner basis."""
    out = {}
    for m in ctx["series"]:
        e = ctx["eng"][m]
        out[m] = {"waits_headline": headline.get(m), "pct_under_18": e["pct_under_18"], "over_52": e["over_52"],
                  "tests_pct_over_6": e["tests_pct_over_6"]}
    return out


CARD_KIND = {"waits_headline": "count", "pct_under_18": "share", "over_52": "count", "tests_pct_over_6": "share"}


def headlines_block(ctx, cards):
    """What the three sentences say, chosen by rule (the words are the page's):
    1. the largest year-on-year change of the four card measures, by relative size;
    2. the next largest, preferring one that moved the other way;
    3. the month-on-month change that is largest against England's usual monthly wobble, or "little changed"."""
    m, last, ago = ctx["months"]["now"], ctx["months"]["last_month"], ctx["months"]["year_ago"]
    yoy = []
    for k in CARDS:
        now, then = cards[m][k], cards[ago][k]
        yoy.append({"measure": k, "kind": CARD_KIND[k], "now": r(now, 4), "year_ago": r(then, 4),
                    "change": r(now - then, 4), "relative_change_pct": r((now - then) / then * 100, 4),
                    "direction": "up" if now > then else "down" if now < then else "same"})
    order = sorted(yoy, key=lambda x: (-abs(x["relative_change_pct"]), x["measure"]))
    first = order[0]
    rest = order[1:]
    other_way = [x for x in rest if x["direction"] not in (first["direction"], "same")]
    second = other_way[0] if other_way else rest[0]
    s = ctx["series"]
    pairs = list(zip(s[-WOBBLE_PAIRS - 2:-2], s[-WOBBLE_PAIRS - 1:-1]))
    mom = []
    for k in CARDS:
        unit = "percent_change" if CARD_KIND[k] == "count" else "change_points"
        f = (lambda a, b: (a - b) / b * 100) if CARD_KIND[k] == "count" else (lambda a, b: a - b)
        w = wobble([f(cards[b][k], cards[a][k]) for a, b in pairs])
        c = f(cards[m][k], cards[last][k])
        mom.append({"measure": k, "kind": CARD_KIND[k], "now": r(cards[m][k], 4), "last_month": r(cards[last][k], 4),
                    "change": r(cards[m][k] - cards[last][k], 4), unit: r(c, 4), "unit": unit,
                    "usual_wobble": w, "times_usual": r(abs(c) / w["value"], 4) if w["value"] else None})
    above = [x for x in mom if x["times_usual"] is not None and x["times_usual"] > 1]
    third = max(above, key=lambda x: (x["times_usual"], x["measure"])) if above else None
    return {"year_on_year": yoy, "sentence_1": first["measure"], "sentence_2": second["measure"],
            "sentence_2_rule": "moved the other way" if other_way else "next largest (nothing moved the other way)",
            "month_on_month": mom, "sentence_3": third["measure"] if third else None,
            "little_changed": third is None}


def series_block(ctx, cards):
    """24 months of England's four card measures (the trend lines), and each area's figures (for later pages)."""
    s = ctx["series"]
    eng = {k: [r(cards[m][k], 4) for m in s] for k in CARDS}
    eng["waits"] = [int(ctx["eng"][m]["waits"]) for m in s]
    areas = {}
    for a in ctx["areas"]:
        areas[ctx["ons"][a]] = {k: [ctx["cells"][(m, a, k)]["value"] for m in s]
                                for k in ("waits", "pct_under_18", "over_52", "median_waiting", "median_treated",
                                          "tests_pct_over_6")}
    return {"months": s, "england": eng, "areas": areas,
            "about": "Oldest first; the release month last. Area values are null where the area has no figure "
                     "(hospitals that sent nothing, or the Frimley boundary change)."}


def treatments_and_gap(ctx, month):
    """Each area's still-waiting typical wait by treatment (NHS England's treatment function names), and the widest
    gap between two neighbouring areas for one treatment."""
    names = json.loads((PROCESSED / "rtt/lookup.json").read_text())["treatment_functions"]
    nb = json.loads((PROJECT / "web/lottery/neighbours.json").read_text())
    edges = analyse.rtt_edges(ctx["bands_now"])
    t = ctx["treatments"]
    # PROPOSED: an area and treatment is left out when hospitals that sent no figures held 0.5% or more of its waits
    # (the kitchen's own line for naming a missing hospital against an area, kitchen/sources/rtt.py add_area_gaps).
    # "Any waits at all" would leave out every area: the missing hospitals have a few patients from almost everywhere.
    h = pd.read_csv(PROCESSED / "rtt/area_history.csv", usecols=["month", "icb", "treatment_function_code",
                                                                 "pct_waits_missing"])
    h = h[h.month == month].fillna({"pct_waits_missing": 0})
    missing_pct = {(a, c): p for a, c, p in h[["icb", "treatment_function_code", "pct_waits_missing"]].values}
    per_area = {}
    for a in ctx["areas"]:
        rows = {}
        if a in t.index.get_level_values(0):
            for code, row in t.loc[a].iterrows():
                counts = [float(x) for x in row[ctx["bands_now"]]]
                n = sum(counts)
                if n <= 0:
                    continue
                rows[code] = {"name": names.get(code, code), "waits": int(n),
                              "median_waiting": r(analyse.interp_median(counts, edges), 4), "small": n < MIN_WAITS}
        per_area[a] = rows
    by_code = {ctx["ons"][a]: a for a in ctx["areas"]}
    blocked = ctx["blocked_rtt"][month]
    candidates, pairs_checked, left_missing = [], 0, set()
    for p, q in nb["pairs"]:
        a, b = by_code[p], by_code[q]
        if a in blocked or b in blocked:
            continue
        pairs_checked += 1
        for code in sorted(set(per_area[a]) & set(per_area[b])):
            if GAP_EXCLUDE.match(code):
                continue
            if missing_pct.get((a, code), 0) >= GAP_MISSING_PCT or missing_pct.get((b, code), 0) >= GAP_MISSING_PCT:
                left_missing.add((analyse.name(a) if missing_pct.get((a, code), 0) >= GAP_MISSING_PCT else analyse.name(b)))
                continue
            x, y = per_area[a][code], per_area[b][code]
            if x["small"] or y["small"] or x["median_waiting"] is None or y["median_waiting"] is None:
                continue
            hi, lo = (x, a), (y, b)
            if y["median_waiting"] > x["median_waiting"]:
                hi, lo = (y, b), (x, a)
            candidates.append({"treatment_code": code, "treatment": names.get(code, code),
                               "longer": {"code": ctx["ons"][hi[1]], "name": analyse.name(hi[1]),
                                          "median_waiting": hi[0]["median_waiting"], "waits": hi[0]["waits"]},
                               "shorter": {"code": ctx["ons"][lo[1]], "name": analyse.name(lo[1]),
                                           "median_waiting": lo[0]["median_waiting"], "waits": lo[0]["waits"]},
                               "gap_weeks": r(hi[0]["median_waiting"] - lo[0]["median_waiting"], 4)})
    candidates.sort(key=lambda c: (-c["gap_weeks"], c["treatment_code"], c["longer"]["name"]))
    gap = {"widest": candidates[0] if candidates else None, "next": candidates[1:5],
           "measure": "typical wait (median, interpolated) of waits still on the list",
           "neighbours": f"{nb.get('_about', 'web/lottery/neighbours.json')}",
           "neighbour_pairs": len(nb["pairs"]), "pairs_compared": pairs_checked,
           "areas_with_a_treatment_left_out_for_missing_hospitals": sorted(left_missing),
           "rule": f"Neighbouring areas only. For the treatment, both areas need under {GAP_MISSING_PCT:g}% of their "
                   f"waits at hospitals that sent no figures this month, and at least {MIN_WAITS:,} waits. NHS "
                   "England's 'Total' and 'Other - ...' groups are left out (proposed).",
           "candidates": len(candidates)}
    treatments = {ctx["ons"][a]: rows for a, rows in per_area.items()}
    return treatments, gap


def announcement(month, refresh=True):
    """NHS England's announced release time for a month's RTT statistics, from the GOV.UK release calendar. GOV.UK
    drops an announcement once the statistics are out, so each one is kept in data/releases/_announcements.json
    when first seen."""
    known = json.loads(ANNOUNCEMENTS.read_text()) if ANNOUNCEMENTS.exists() else {}
    if month not in known and refresh:
        slug = datetime.date(int(month[:4]), int(month[5:]), 1).strftime("%B-%Y").lower()
        url = ANNOUNCE.format(slug=slug)
        try:
            resp = requests.get(url, timeout=30)
            d = resp.json().get("details", {}) if resp.ok else {}
            if d.get("release_timestamp"):   # an announcement (a published release redirects to its page instead)
                known[month] = {"release_timestamp": d.get("release_timestamp"), "display_date": d.get("display_date"),
                                "state": d.get("state"), "url": url.replace("/api/content", ""),
                                "seen": datetime.datetime.now().astimezone().isoformat(timespec="seconds")}
                OUT_DIR.mkdir(parents=True, exist_ok=True)
                ANNOUNCEMENTS.write_text(json.dumps(known, indent=1) + "\n")
                print(f"  GOV.UK announcement for {month}: {d.get('display_date')} ({d.get('state')})")
        except requests.RequestException as error:
            print(f"  GOV.UK announcement for {month}: not reachable ({error})")
    return known.get(month)


def missing_block(month, area_rows, gap):
    """Hospitals that sent no waiting-list figures this month (NHS England estimated them), and the areas where they
    held waits. An area's share is for all of its missing hospitals together, so it's given once, per area."""
    trusts = json.loads((PROCESSED / "rtt/missing_trusts.json").read_text())
    names = json.loads((PROCESSED / "rtt/lookup.json").read_text())["providers"]
    estimated = trusts["months"].get(month, {})
    areas = []
    for a in area_rows:
        pct, named = gap.get((month, a["icb"]), (0.0, ""))
        mine = [c for c in str(named).split() if c in estimated]
        if mine:
            areas.append({"code": a["code"], "name": a["name"], "pct_waits_at_missing_hospitals": r(pct, 1),
                          "hospitals": mine, "no_hospital_figure": pct > AREA_GAP_LIMIT})
    areas.sort(key=lambda x: (-x["pct_waits_at_missing_hospitals"], x["name"]))
    hospitals = [{"code": c, "name": names.get(c, c), "estimated_by_nhs_england_from": base,
                  "areas": [x["code"] for x in areas if c in x["hospitals"]]} for c, base in sorted(estimated.items())]
    return {"source": trusts["source"],
            "rule": f"An area has no hospital figure when hospitals that sent nothing held more than {AREA_GAP_LIMIT:g}% "
                    "of its waits (in the month NHS England based its estimate on). Hospitals are named against an "
                    "area where they held at least 0.5% of its waits.",
            "hospitals": hospitals, "areas": areas}


# ---------------------------------------------------------------------------- reconciliation

def gate_files(month):
    """The published files the gate (kitchen/reconcile.py) read, and its verdict for this month."""
    rows = json.loads((PROCESSED / "reconciliation.json").read_text())
    mine = [x for x in rows if x.get("period") == month and x["source"] in ("rtt", "dm01")]
    if not any(x["source"] == "rtt" for x in mine) or not any(x["source"] == "dm01" for x in mine):
        raise SystemExit(f"The gate hasn't checked {month}: run kitchen/reconcile.py first")
    failed = [x for x in mine if x.get("status") != "PASS"]
    if failed:
        raise SystemExit(f"The gate failed for {month}: {failed[:3]}")
    against = lambda s: {x["against"] for x in mine if x["source"] == s}
    (rtt_file_,), (dm_file,) = against("rtt"), against("dm01")
    return RAW / "published" / rtt_file_, RAW / "published" / dm_file


def published_rtt(path):
    rows = read_xlsx_rows(path, "Full Time Series")
    head = rows[11]
    i = lambda name, start=0: head.index(name, start)
    adm = i("Median wait (weeks)", 24)
    non = i("Median wait (weeks)", adm + 1)
    cols = {"median_waiting": i("Median wait (weeks)"), "within_18": i("No. within 18 weeks"),
            "over_18": i("No. > 18 weeks"), "over_52": i("No. > 52 weeks"), "pct_under_18": i("% within 18 weeks"),
            "within_18_est": i("No. within 18 weeks with estimates for missing data"),
            "over_18_est": i("No. > 18 weeks with estimates for missing data"),
            "median_admitted": adm, "median_nonadmitted": non}
    import reconcile  # the gate's own month reader
    out = {}
    for row in rows[12:]:
        m = reconcile.timeseries_month(row[2]) if len(row) > non else None
        if m and isinstance(row[cols["within_18"]], (int, float)):
            out[m] = {k: row[c] for k, c in cols.items()}
            out[m]["waits"] = row[cols["within_18"]] + row[cols["over_18"]]
            if isinstance(row[cols["within_18_est"]], (int, float)):
                out[m]["waits_with_estimates"] = row[cols["within_18_est"]] + row[cols["over_18_est"]]
    return out


def published_dm01(path):
    import xlrd
    import reconcile
    book = xlrd.open_workbook(str(path))
    out = {}
    for sheet_name, key in (("Total Waiting List", "tests_waiting"), ("6+ Week Waits", "tests_over_6")):
        sheet = book.sheet_by_name(sheet_name)
        h = next(i for i in range(sheet.nrows) if sheet.row_values(i)[1] == "Diagnostic ID")
        months = {j: (pd.Timestamp("1899-12-30") + pd.Timedelta(days=int(v))).strftime("%Y-%m")
                  for j, v in enumerate(sheet.row_values(h)) if isinstance(v, float)}
        for i in range(h + 1, sheet.nrows):
            row = sheet.row_values(i)
            if row[2] == "Total":
                for j, m in months.items():
                    if isinstance(row[j], float):
                        out.setdefault(m, {})[key] = row[j]
    assert reconcile.DM01_TESTS  # same module the gate uses
    return out


def reconciliation_block(months, england, eng):
    rtt_path, dm_path = gate_files(months["now"])
    pub_rtt, pub_dm = published_rtt(rtt_path), published_dm01(dm_path)
    checks = []

    def add(measure, period, ours, published, against, how, places=None):
        if published is None or (isinstance(published, str)):
            checks.append({"measure": measure, "period": period, "ours": ours, "published": None, "against": against,
                           "match": how, "status": "NOT PUBLISHED"})
            return
        a, b = (round(ours, places), round(float(published), places)) if places is not None else (int(ours), int(published))
        checks.append({"measure": measure, "period": period, "ours": a, "published": b, "against": against,
                       "match": how, "status": "PASS" if a == b else "FAIL"})

    for lab, m in months.items():
        if m not in pub_rtt or m not in pub_dm:
            raise SystemExit(f"{m} isn't in NHS England's published series ({rtt_path.name}, {dm_path.name})")
        e, p, d = england, pub_rtt[m], pub_dm[m]
        add("waits", m, e["waits"][lab]["value"], p["waits"], rtt_path.name, "exact")
        if p.get("waits_with_estimates") is not None:   # NHS England's headline: shown beside ours, never instead
            e["waits"][lab]["nhs_england_headline_with_estimates"] = int(p["waits_with_estimates"])
            e["waits"][lab]["headline_source"] = (f"{rtt_path.name}: No. within 18 weeks plus No. > 18 weeks, "
                                                  "with estimates for missing data")
        add("waits within 18 weeks", m, e["pct_under_18"][lab]["counts"]["within_18"], p["within_18"], rtt_path.name, "exact")
        add("share under 18 weeks (%)", m, e["pct_under_18"][lab]["value"], p["pct_under_18"] * 100, rtt_path.name,
            "one decimal place", 1)
        add("waits over 52 weeks", m, e["over_52"][lab]["value"], p["over_52"], rtt_path.name, "exact")
        add("typical wait, still waiting (weeks)", m, e["median_waiting"][lab]["value"], p["median_waiting"],
            rtt_path.name, "two decimal places", 2)
        add("typical wait, treated with an admission (weeks)", m, eng[lab]["median_admitted"], p["median_admitted"],
            rtt_path.name, "two decimal places", 2)
        add("typical wait, treated without an admission (weeks)", m, eng[lab]["median_nonadmitted"],
            p["median_nonadmitted"], rtt_path.name, "two decimal places", 2)
        add("tests waiting", m, e["tests_over_6"][lab]["counts"]["tests_waiting"], d["tests_waiting"], dm_path.name, "exact")
        add("tests waiting over six weeks", m, e["tests_over_6"][lab]["value"], d["tests_over_6"], dm_path.name, "exact")
    failed = [c for c in checks if c["status"] == "FAIL"]
    return {"status": "fail" if failed else "pass",
            "summary": f"{sum(c['status'] == 'PASS' for c in checks)} of {len(checks)} checks match NHS England",
            "basis": "England on NHS England's commissioner basis: all rows of the Full CSV extract less patients "
                     "commissioned outside England (NONC), as kitchen/DEFINITIONS.md sets out.",
            "not_checked": "The pooled typical wait for treated waits isn't published by NHS England. It is worked out "
                           "from the same weekly counts as the two treated medians checked here.",
            "published_files": [{"file": f.name, "path": rel(f), "sha256": sha256(f)} for f in (rtt_path, dm_path)],
            "gate": "kitchen/reconcile.py passed for this month (data/processed/reconciliation.json)",
            "checks": checks}


# ---------------------------------------------------------------------------- the postcode lottery cross-check

def cross_check_lottery(month, eng_now, area_now, rows_by_icb):
    """When the postcode lottery's analysis is on the same month, every shared figure must agree with its own."""
    areas_csv = PROJECT / "out/the-whole-wait/data/areas.csv"
    facts = PROJECT / "out/the-whole-wait/facts.json"
    if not facts.exists() or json.loads(facts.read_text())["months"]["hospital"] != month:
        print("  postcode lottery cross-check: skipped (its analysis is on another month)")
        return
    t = pd.read_csv(areas_csv).set_index("icb")
    pairs = {"median_waiting": "waiting_median", "pct_under_18": "pct_under_18", "median_treated": "treated_median",
             "tests_pct_over_6": "tests_pct_6_plus", "waits": "waiting", "treated": "treated"}
    n = 0
    for icb, f in area_now.items():
        if rows_by_icb[icb]["measures"]["waits"]["now"]["status"].startswith("no data"):
            continue
        for ours, theirs in pairs.items():
            a, b = f.get(ours), t.loc[icb, theirs]
            if a is None or pd.isna(b):
                continue
            if abs(float(a) - float(b)) > 1e-6:
                raise SystemExit(f"{icb} {ours}: {a} here but {b} in the postcode lottery's areas.csv")
            n += 1
    print(f"  postcode lottery cross-check: {n} area figures identical")


# ---------------------------------------------------------------------------- main

def main():
    mapping = json.loads((PROCESSED / "rtt/icb_mapping.json").read_text())
    month = sys.argv[1] if len(sys.argv) > 1 else mapping["latest_month"]
    if not re.fullmatch(r"\d{4}-\d{2}", month):
        raise SystemExit("Month as yyyy-mm, e.g. 2026-08")
    print(f"Release file for {label(month)}")
    months, england, area_rows, gap, eng, ctx = build(month)
    reconciliation = reconciliation_block(months, england, eng)
    headline = {m: v["waits_with_estimates"] for m, v in published_rtt(gate_files(month)[0]).items()
                if "waits_with_estimates" in v}
    missing_hl = [m for m in ctx["series"] if m not in headline]
    if missing_hl:
        raise SystemExit(f"NHS England's headline waiting list isn't published for {missing_hl}")
    cards = england_cards(ctx, headline)
    wobbles = area_wobbles(ctx)
    for k in MEASURES:
        MEASURES[k]["usual_monthly_change_in_an_area"] = wobbles[k]
    england["waits_headline"] = {lab: {"value": int(headline[m]), "status": "ok",
                                       "source": "NHS England RTT Overview Timeseries, with estimates for missing data"}
                                 for lab, m in months.items()}
    treatments, neighbour_gap = treatments_and_gap(ctx, month)
    for a in area_rows:
        a["treatments"] = treatments[a["code"]]
    this_time, next_time = announcement(month), announcement(month_add(month, 1))
    rtt_sources = [source_entry("rtt", m, *rtt_file(m)) for m in months.values()]
    dm_sources = [source_entry("dm01", m, *dm01_file(m)) for m in months.values()]
    other = [source_entry("missing trusts", month, RAW / "rtt" / json.loads(
                 (PROCESSED / "rtt/missing_trusts.json").read_text())["source"],
                 json.loads((RAW / "rtt/_sources.json").read_text()).get(
                     json.loads((PROCESSED / "rtt/missing_trusts.json").read_text())["source"])),
             source_entry("area boundaries", "2026-04", RAW / "icb_boundaries/icb_2026_bsc.geojson",
                          json.loads((RAW / "icb_boundaries/_sources.json").read_text()).get("icb_2026_bsc.geojson"))]
    dirty = bool(git("status", "--porcelain", "--", "kitchen", "out/the-whole-wait/analyse.py"))
    release = {
        "schema": SCHEMA,
        "meta": {
            "data_month": month, "data_month_label": label(month),
            "last_month": months["last_month"], "last_month_label": label(months["last_month"]),
            "year_ago": months["year_ago"], "year_ago_label": label(months["year_ago"]),
            "publication_date": publication_date(month),
            "publication_date_source": "HTTP Last-Modified of NHS England's RTT Full CSV file (data/raw/rtt/_published.json)",
            "publication_time": (this_time or {}).get("release_timestamp"),
            "publication_time_source": (this_time or {}).get("url") or "not recorded: GOV.UK had dropped the "
                                       "announcement before the kitchen first looked",
            "checked_at": datetime.datetime.now().astimezone().isoformat(timespec="minutes"),
            "next_release": {"data_month": month_add(month, 1), "data_month_label": label(month_add(month, 1)),
                             "release_timestamp": (next_time or {}).get("release_timestamp"),
                             "state": (next_time or {}).get("state"), "source": (next_time or {}).get("url"),
                             "note": None if next_time else "Not yet announced on the GOV.UK release calendar"},
            "publisher": "NHS England", "licence": "Open Government Licence v3.0",
            "sources": rtt_sources + dm_sources + other,
            "kitchen_commit": git("rev-parse", "HEAD"), "kitchen_dirty": dirty,
            "script": "kitchen/release.py", "generated_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
            "basis": "England: NHS England's commissioner basis (all rows less NONC). Areas: the 36 ICBs as of April "
                     "2026, by where patients live (the commissioner on each row), NONC left out.",
            "thresholds": {"min_waits": MIN_WAITS, "min_treated": MIN_TREATED, "min_rank_count": MIN_RANK_COUNT,
                           "gap_limit_pct": AREA_GAP_LIMIT,
                           "proposed": {"wobble": f"{WOBBLE_PERCENTILE}th percentile of month-on-month change sizes, "
                                                  f"previous {WOBBLE_PAIRS} months",
                                        "gap_excludes": "NHS England's Total and 'Other - ...' treatment groups",
                                        "gap_missing_hospitals": "an area and treatment is left out when hospitals that "
                                                                 "sent no figures held 0.5% or more of its waits",
                                        "status": "proposed by Claude, to be agreed by Paul and Macarena"},
                           "sources": {"min_waits": "out/the-whole-wait/method.md (postcode lottery)",
                                       "min_treated": "out/the-whole-wait/method.md (postcode lottery)",
                                       "min_rank_count": "skills/wait-watcher-data-check/SKILL.md (under 150, don't rank)",
                                       "gap_limit_pct": "kitchen/sources/rtt.py AREA_GAP_LIMIT"}},
        },
        "measures": MEASURES,
        "england": england,
        "areas": [{k: v for k, v in a.items() if k != "icb"} for a in area_rows],
        "headlines": headlines_block(ctx, cards),
        "series": series_block(ctx, cards),
        "gap": neighbour_gap,
        "changes": changes_block(area_rows, wobbles),
        "missing": missing_block(month, area_rows, gap),
        "reconciliation": reconciliation,
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / f"{month}.json"
    out.write_text(json.dumps(release, indent=1, ensure_ascii=False) + "\n")
    print(f"  {reconciliation['summary']}: {reconciliation['status'].upper()}")
    print(f"  wrote {rel(out)} ({out.stat().st_size // 1024} KB)")
    if reconciliation["status"] != "pass":
        raise SystemExit("Reconciliation failed: the release file is written but must not be published")


if __name__ == "__main__":
    main()
