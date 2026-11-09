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
    "tests_over_6": {"label": "Tests waiting over six weeks", "unit": "waits", "kind": "count",
                     "about": "Waits for one of 15 key diagnostic tests that had passed six weeks. The standard is "
                              "under 1% of waits.",
                     "small_if": f"tests waiting under {MIN_WAITS:,}, or fewer than {MIN_RANK_COUNT} over six weeks",
                     "rank_by": "percent change"},
}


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


def rtt_counts(month, mapping, areas):
    path, _ = rtt_file(month)
    print(f"  RTT  {month}: {path.name}")
    t = pd.read_csv(path, low_memory=False)
    bands = [c for c in t.columns if c.startswith("Gt ")]
    t[bands] = t[bands].fillna(0)
    t = t[(t["Treatment Function Code"] == "C_999") & t["RTT Part Description"].isin(PARTS)].copy()
    t = t[t["Commissioner Org Code"] != "NONC"]
    t["part"] = t["RTT Part Description"].map(PARTS)
    t["area"] = today_icb(t, mapping)
    by_area = t.groupby(["area", "part"])[bands].sum()
    england = t.groupby("part")[bands].sum()
    blocked = check_areas(set(t["area"]), month, areas)
    return bands, by_area, england, blocked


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
    months = {"now": month, "last_month": month_add(month, -1), "year_ago": month_add(month, -12)}
    mapping = json.loads((PROCESSED / "rtt/icb_mapping.json").read_text())
    geo = json.loads((RAW / "icb_boundaries/icb_2026_bsc.geojson").read_text())["features"]
    ons = {g["properties"]["ICB26NM"].upper(): g["properties"]["ICB26CD"] for g in geo}
    areas = sorted(ons)
    hist = pd.read_csv(PROCESSED / "rtt/area_history.csv")
    hist = hist[hist.treatment_function_code == "C_999"]
    gap = {(m, a): (p, t) for m, a, p, t in hist[["month", "icb", "pct_waits_missing", "missing_trusts"]]
           .fillna({"pct_waits_missing": 0, "missing_trusts": ""}).values}

    figs, eng, blocked_rtt, blocked_dm = {}, {}, {}, {}
    for label_, m in months.items():
        bands, by_area, england, blocked_rtt[label_] = rtt_counts(m, mapping, areas)
        dm_area, dm_eng, blocked_dm[label_] = dm01_counts(m, mapping, areas)
        eng[label_] = {**rtt_measures(bands, england), **dm01_measures(dm_eng)}
        for a in areas:
            f = rtt_measures(bands, by_area.loc[a]) if a in by_area.index.get_level_values(0) else {}
            if a in dm_area.index:
                f.update(dm01_measures(dm_area.loc[a]))
            figs[(label_, a)] = f

    def status(label_, a, key):
        m = months[label_]
        if key == "tests_over_6":
            return "no data: area boundaries changed (Frimley)" if a in blocked_dm[label_] else None
        if a in blocked_rtt[label_]:
            return "no data: area boundaries changed (Frimley)"
        pct, _ = gap.get((m, a), (0.0, ""))
        if pct > AREA_GAP_LIMIT:
            return f"no data: {pct:.1f}% of waits at hospitals that sent no figures"
        return None

    # England: the commissioner basis, which must equal the kitchen's england_basis.csv to the unit
    basis = pd.read_csv(PROCESSED / "rtt/england_basis.csv").set_index("month")
    dm_basis = pd.read_csv(PROCESSED / "dm01/england_basis.csv")
    dm_basis = dm_basis[dm_basis.test == "TOTAL"].set_index("month")
    for label_, m in months.items():
        e = eng[label_]
        for ours, col in (("waits", "waiting_commissioner_basis"), ("over_52", "over_52_commissioner_basis"),
                          ("within_18", "within_18_commissioner_basis")):
            if int(e[ours]) != int(basis.loc[m, col]):
                raise SystemExit(f"England {ours} {m}: {int(e[ours]):,} here but {int(basis.loc[m, col]):,} in "
                                 "england_basis.csv")
        for ours, all_, nonc in (("tests_waiting", "waiting_all", "waiting_nonc"),
                                 ("tests_over_6", "six_weeks_plus_all", "six_weeks_plus_nonc")):
            if int(e[ours]) != int(dm_basis.loc[m, all_] - dm_basis.loc[m, nonc]):
                raise SystemExit(f"England {ours} {m} differs from dm01/england_basis.csv")

    england = {k: {lab: cell(k, eng[lab]) for lab in months} for k in MEASURES}
    area_rows = []
    for a in areas:
        name = analyse.name(a)
        area_rows.append({"code": ons[a], "name": name, "icb": a, "slug": re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-"),
                          "measures": {k: {lab: cell(k, figs[(lab, a)], status(lab, a, k)) for lab in months}
                                       for k in MEASURES}})

    cross_check_lottery(month, eng["now"], {a["icb"]: figs[("now", a["icb"])] for a in area_rows},
                        {a["icb"]: a for a in area_rows})
    return months, england, area_rows, gap, eng


def change(key, now, before):
    if MEASURES[key]["kind"] == "count":
        return {"change": now - before, "percent_change": r((now - before) / before * 100, 4) if before else None}
    if MEASURES[key]["kind"] == "share":
        return {"change_points": r(now - before, 4)}
    return {"change_weeks": r(now - before, 4)}


def changes_block(area_rows):
    """For each measure, the areas that moved most since last month, both ways. Only areas whose figure is ok (not
    small, not no data) in both months are ranked; the rest are listed as left out, with why."""
    out = {}
    for key, spec in MEASURES.items():
        rank_field = {"count": "percent_change", "share": "change_points", "weeks": "change_weeks"}[spec["kind"]]
        ranked, left_out = [], []
        for a in area_rows:
            now, before = a["measures"][key]["now"], a["measures"][key]["last_month"]
            if now["status"] != "ok" or before["status"] != "ok":
                left_out.append({"code": a["code"], "name": a["name"],
                                 "why": now["status"] if now["status"] != "ok" else f"last month: {before['status']}"})
                continue
            c = change(key, now["value"], before["value"])
            if c.get(rank_field) is None:
                continue
            ranked.append({"code": a["code"], "name": a["name"], "now": now["value"], "last_month": before["value"],
                           **c, "counts_now": now["counts"], "counts_last_month": before["counts"]})
        ranked.sort(key=lambda x: (x[rank_field], x["name"]))
        up = [x for x in reversed(ranked) if x[rank_field] > 0][:TOP]
        down = [x for x in ranked if x[rank_field] < 0][:TOP]
        out[key] = {"rank_by": rank_field, "areas_ranked": len(ranked), "up": up, "down": down, "left_out": left_out}
    return out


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
    months, england, area_rows, gap, eng = build(month)
    reconciliation = reconciliation_block(months, england, eng)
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
            "publisher": "NHS England", "licence": "Open Government Licence v3.0",
            "sources": rtt_sources + dm_sources + other,
            "kitchen_commit": git("rev-parse", "HEAD"), "kitchen_dirty": dirty,
            "script": "kitchen/release.py", "generated_at": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
            "basis": "England: NHS England's commissioner basis (all rows less NONC). Areas: the 36 ICBs as of April "
                     "2026, by where patients live (the commissioner on each row), NONC left out.",
            "thresholds": {"min_waits": MIN_WAITS, "min_treated": MIN_TREATED, "min_rank_count": MIN_RANK_COUNT,
                           "gap_limit_pct": AREA_GAP_LIMIT,
                           "sources": {"min_waits": "out/the-whole-wait/method.md (postcode lottery)",
                                       "min_treated": "out/the-whole-wait/method.md (postcode lottery)",
                                       "min_rank_count": "skills/wait-watcher-data-check/SKILL.md (under 150, don't rank)",
                                       "gap_limit_pct": "kitchen/sources/rtt.py AREA_GAP_LIMIT"}},
        },
        "measures": MEASURES,
        "england": england,
        "areas": [{k: v for k, v in a.items() if k != "icb"} for a in area_rows],
        "changes": changes_block(area_rows),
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
