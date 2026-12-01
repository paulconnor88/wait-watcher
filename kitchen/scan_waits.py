"""
kitchen/scan_waits.py - the figures behind /scan-waits/ ("Waiting for a scan?").

What this script does, in plain English:
  READ   The newest month of NHS England's diagnostics full extract (DM01), already downloaded by
         kitchen/sources/dm01.py, and the provider addresses from kitchen/sources/ods.py.
  WORK   For each scan the page offers (MRI, CT and non-obstetric ultrasound: TESTS below), for every
         provider with someone waiting at the end of the month:
           - waits (DM01 counts waits, not people: kitchen/DEFINITIONS.md)
           - the share that had lasted six weeks or more (NHS England's own provider-level measure)
           - the median: the number of weeks half of them had lasted less than. NHS England publishes
             this for England only; we work it out from the same weekly bands, the same way.
         And for every NHS sub-area (sub-ICB location): how many of its waits are at each
         provider, so the page can say where most of an area's waits are.
  CHECK  Stops, writing nothing, unless all of these hold:
           - the providers add up to every row of the file (waits, and six weeks or more)
           - every provider matches data/processed/dm01/dm01.csv
           - England on NHS England's basis (all rows less NONC, kitchen/DEFINITIONS.md) matches
             NHS England's Monthly Diagnostics Timeseries exactly: waits and six weeks or more
           - our England median matches the timeseries' published median to 6 decimal places,
             and our England share matches its "6+ Week Waits %" sheet.
             This is the test of the median method; the provider medians use the same code.
  WRITE  data/scan-waits/mri.json, ct.json and ultrasound.json  (read by web/scan_pages.py)

What the figures are not: they are how long waits still open had lasted so far at the end of the
month. They are not how long a new patient will wait.

Run it with:   python kitchen/scan_waits.py
"""

import json
import re
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import xlrd   # NHS England's DM01 timeseries is a legacy .xls file (approved 22 October 2026)

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import PROCESSED_DIR, PROJECT_DIR, RAW_DIR  # noqa: E402

# The scans the page offers. "test" is the full extract's name, "id" the timeseries' "Diagnostic ID" (its official
# name is read from the timeseries and checked against "official"), "name" and "a" are the page's plain words.
# Ultrasound is NHS England's "Non-obstetric Ultrasound": it does not include pregnancy scans, and the page says so.
TESTS = [
    {"slug": "mri", "test": "MRI", "id": 1, "official": "Magnetic Resonance Imaging", "name": "MRI scan", "a": "an MRI scan"},
    {"slug": "ct", "test": "CT", "id": 2, "official": "Computed Tomography", "name": "CT scan", "a": "a CT scan"},
    {"slug": "ultrasound", "test": "NON_OBSTETRIC_ULTRASOUND", "id": 3, "official": "Non-obstetric Ultrasound",
     "name": "Ultrasound scan", "a": "an ultrasound scan"},
]
MIN_WAITING = 50                 # below this, a share or a median swings on a handful of waits: no figure shown
LOCAL_MIN_SHARE = 0.05           # an area's providers: those with at least this share of its waits
OUT_DIR = PROJECT_DIR / "data" / "scan-waits"
SOURCE_TITLE = "Monthly Diagnostics Waiting Times and Activity"
SOURCE_PAGE = ("https://www.england.nhs.uk/statistics/statistical-work-areas/diagnostics-waiting-times-and-activity/"
               "monthly-diagnostics-waiting-times-and-activity/")
BAND = re.compile(r"\d\d(\+| < \d\d) Weeks?$")
SIX_PLUS_FROM = 6                # bands are one week wide, in order: index 6 is "06 < 07 Weeks"


def nice(name):
    """"LEEDS TEACHING HOSPITALS NHS TRUST" -> "Leeds Teaching Hospitals NHS Trust" (web/lottery_pages.py's rules)."""
    keep, small = {"NHS", "MRI", "UK", "LLP", "CT", "II", "PPG", "ICATS"}, {"and", "of", "the", "upon", "on", "in", "for", "at"}
    words = []
    for i, w in enumerate(name.split()):
        bare = re.sub(r"[^A-Za-z]", "", w)
        words.append(w if bare in keep else w.lower() if i and w.lower() in small else
                     re.sub(r"(^|[-(/])([a-z])", lambda m: m.group(1) + m.group(2).upper(), w.lower()))
    out = re.sub(r"-(On|Upon|In|By|The|Under|Le)-", lambda m: m.group(0).lower(), " ".join(words))
    return re.sub(r"'S\b", "'s", out)


def median_weeks(counts):
    """The median wait in weeks from counts in one-week bands, by straight-line interpolation within the band the
    middle wait falls in. With the middle taken as the (N + 1) / 2-th wait this reproduces NHS England's England
    median to 6 decimal places (checked in main). None when the middle wait is in the last, open-ended band."""
    total = sum(counts)
    if not total:
        return None
    half, below = (total + 1) / 2, 0      # the middle wait: NHS England's figure is reproduced with (N + 1) / 2, not N / 2
    for i, n in enumerate(counts):
        if n and below + n >= half:
            return None if i == len(counts) - 1 else i + (half - below) / n
        below += n


def newest_extract(month):
    """The newest upload of a month's full extract in data/raw/dm01 (as kitchen/sources/dm01.py chooses)."""
    sources = json.loads((RAW_DIR / "dm01" / "_sources.json").read_text())
    label = datetime.strptime(month, "%Y-%m").strftime("%B-%Y").upper()
    found = []
    for name, url in sources.items():
        if re.match(rf"DM01-{label}-full-extract[^/]*\.zip$", name, re.I):
            found.append((re.search(r"/uploads/sites/\d+/(\d{4}/\d{2})/", url).group(1), name, url))
    if not found:
        raise SystemExit(f"scan_waits: no full extract for {month} in data/raw/dm01.")
    _, name, url = max(found)
    return RAW_DIR / "dm01" / name, url


def published_series(month, test_id):
    """NHS England's England figures for the test and month, from the newest Monthly Diagnostics Timeseries in
    data/raw/published that covers the month: (waiting, six_plus, median, share six-plus, file name, publication
    date, the test's official name)."""
    best = None
    for path in sorted((RAW_DIR / "published").glob("Monthly-Diagnostics-Timeseries-*.xls")):
        book = xlrd.open_workbook(str(path))

        def value(sheet_name):
            sheet = book.sheet_by_name(sheet_name)
            header = next(i for i in range(sheet.nrows) if sheet.row_values(i)[1] == "Diagnostic ID")
            months = {(pd.Timestamp("1899-12-30") + pd.Timedelta(days=int(v))).strftime("%Y-%m"): j
                      for j, v in enumerate(sheet.row_values(header)) if isinstance(v, float)}
            row = next(sheet.row_values(i) for i in range(header + 1, sheet.nrows) if sheet.row_values(i)[1] == test_id)
            published = next((str(sheet.row_values(i)[2]) for i in range(header)
                              if str(sheet.row_values(i)[1]).startswith("Published")), "")
            return (row[months[month]] if month in months else None), max(months), published, str(row[2]).strip()

        waiting, last, published, official = value("Total Waiting List")
        if waiting is None:
            continue
        six, median, pct = value("6+ Week Waits")[0], value("Median")[0], value("6+ Week Waits %")[0]
        if best is None or last > best[0]:
            best = (last, waiting, six, median, pct, path.name, published, official)
    if best is None:
        raise SystemExit(f"scan_waits: no Monthly Diagnostics Timeseries in data/raw/published covers {month}. "
                         "Run kitchen/reconcile.py first.")
    return best[1:]


def main():
    ours = pd.read_csv(PROCESSED_DIR / "dm01" / "dm01.csv")
    month = ours["month"].max()
    path, url = newest_extract(month)
    print(f"READ   {path.name}")
    with zipfile.ZipFile(path) as archive:
        name = next(n for n in archive.namelist() if n.lower().endswith(".csv"))
        everything = pd.read_csv(archive.open(name), low_memory=False)
    for t in TESTS:
        one_test(t, everything, ours, month, url)


def one_test(t, everything, ours, month, url):
    TEST, TEST_ID, TEST_NAME, OUT = t["test"], t["id"], t["name"], OUT_DIR / f"{t['slug']}.json"
    print(f"WORK   {TEST}")
    raw = everything[everything["Diagnostic Tests"] == TEST].copy()
    bands = [c for c in raw.columns if BAND.match(c)]
    if len(bands) != 14 or not bands[SIX_PLUS_FROM].startswith("06") or not bands[-1].startswith("13+"):
        raise SystemExit(f"scan_waits: the weekly bands aren't the 14 expected: {bands}")
    if raw[bands + ["Total WL"]].isna().any().any():
        raise SystemExit("scan_waits: blank counts in the file. Look before treating them as zero.")
    raw[bands] = raw[bands].astype(int)
    if (raw[bands].sum(axis=1) != raw["Total WL"]).any() or (raw[bands] < 0).any().any():
        raise SystemExit("scan_waits: the weekly bands don't add up to Total WL on every row, or a count is negative.")
    six = bands[SIX_PLUS_FROM:]

    # ---- providers
    locations = json.loads((PROCESSED_DIR / "ods" / "locations.json").read_text())
    by_provider = raw.groupby("Provider Org Code")[bands].sum()
    names = raw.groupby("Provider Org Code")["Provider Org Name"].first()
    providers = {}
    for code, counts in by_provider.iterrows():
        waiting = int(counts.sum())
        if not waiting:
            continue
        enough = waiting >= MIN_WAITING
        med = median_weeks(counts.tolist()) if enough else None
        upper = names[code].upper()
        kind = "nhs" if re.search(r"NHS (FOUNDATION )?TRUST", upper) else "independent"
        # An independent provider reporting as a whole organisation (a 3-character code) has sites in several places
        # and its one address is a head office: no location, so it is never listed as "near" anyone.
        many_sites = kind == "independent" and len(code) == 3
        place = {} if many_sites else (locations.get(code) or {})
        providers[code] = {
            "name": nice(names[code]),
            "kind": kind,
            "many_sites": many_sites,
            "town": place.get("town", "").title() or None,
            "lat": round(place["latitude"], 4) if place.get("latitude") is not None else None,
            "lon": round(place["longitude"], 4) if place.get("longitude") is not None else None,
            "waiting": waiting,
            "six_plus": int(counts[six].sum()),
            "pct_6_plus": round(counts[six].sum() / waiting * 100, 1) if enough else None,
            "median_weeks": round(med, 1) if med is not None else None,
            "median_13_plus": bool(enough and med is None),
        }

    # ---- areas: where each sub-ICB's waits are
    areas = {}
    flows = raw[raw["Commissioner Org Code"].ne("NONC")].assign(n=raw[bands].sum(axis=1))
    for sub, rows in flows.groupby("Commissioner Org Code"):
        totals = rows.groupby("Provider Org Code")["n"].sum()
        totals = totals[totals > 0].sort_values(ascending=False, kind="stable")
        if not len(totals) or sub == "X24":      # X24 is NHS England's own commissioning, not a place
            continue
        all_ = int(totals.sum())
        area_name = nice(re.sub(r"\s+ICB\b.*$", "", rows["Commissioner Org Name"].iloc[0], flags=re.I))
        areas[sub] = {"name": area_name, "waiting": all_, "providers": [[code, int(n)] for code, n in totals.items()
                                                     if n / all_ >= LOCAL_MIN_SHARE]}

    # ---- checks
    print("CHECK")
    checks = []

    def check(what, a, b, places=None):
        ok = (round(a, places) == round(b, places)) if places is not None else (a == b)
        checks.append({"check": what, "ours": a, "against": b, "status": "PASS" if ok else "FAIL"})
        print(f"  {'PASS' if ok else 'FAIL'}  {what}: {a:,} against {b:,}")

    all_waiting, all_six = int(raw[bands].sum().sum()), int(raw[six].sum().sum())
    check("providers add up to every row: waits", sum(p["waiting"] for p in providers.values()), all_waiting)
    check("providers add up to every row: six weeks or more", sum(p["six_plus"] for p in providers.values()), all_six)

    kitchen = ours[(ours["month"] == month) & (ours["test"] == TEST) & (ours["total_waiting"] > 0)].set_index("provider_code")
    same = (set(kitchen.index) == set(providers)
            and all(int(kitchen.at[c, "total_waiting"]) == p["waiting"] for c, p in providers.items())
            and all(p["pct_6_plus"] is None or float(kitchen.at[c, "pct_6_weeks_plus"]) == p["pct_6_plus"]
                    for c, p in providers.items()))
    check("providers match data/processed/dm01/dm01.csv (count that match)", len(providers) if same else 0, len(kitchen))

    nonc = raw[raw["Commissioner Org Code"].eq("NONC")]
    basis = raw[raw["Commissioner Org Code"].ne("NONC")]
    eng_waiting, eng_six = int(basis[bands].sum().sum()), int(basis[six].sum().sum())
    eng_median = median_weeks(basis[bands].sum().tolist())
    pub_waiting, pub_six, pub_median, pub_pct, pub_file, pub_date, pub_name = published_series(month, TEST_ID)
    ok = pub_name == t["official"]
    checks.append({"check": f"the timeseries' name for Diagnostic ID {TEST_ID}", "ours": t["official"], "against": pub_name,
                   "status": "PASS" if ok else "FAIL"})
    print(f"  {'PASS' if ok else 'FAIL'}  official name: {t['official']} against {pub_name}")
    check(f"England, waits, against {pub_file}", eng_waiting, int(round(pub_waiting)))
    check(f"England, six weeks or more, against {pub_file}", eng_six, int(round(pub_six)))
    check(f"England, median weeks, against {pub_file} (6 decimal places)", round(eng_median, 6), round(pub_median, 6), 6)
    pub_pct = pub_pct * 100 if pub_pct <= 1 else pub_pct
    check(f"England, share six weeks or more (%), against {pub_file} (4 decimal places)", round(eng_six / eng_waiting * 100, 4), round(pub_pct, 4), 4)
    if any(c["status"] != "PASS" for c in checks):
        raise SystemExit(f"scan_waits: a check failed for {TEST}. Nothing written for it.")

    shown = [p for p in providers.values() if p["pct_6_plus"] is not None]
    # NHS England's own provider table leaves out waits not commissioned by an English ICB (NONC, mostly patients from
    # Wales); ours count every wait at the provider (kitchen/DEFINITIONS.md). How many shown figures that changes:
    eng_only = basis.groupby("Provider Org Code")[bands].sum()
    differs = sorted(p["name"] for c, p in providers.items() if p["pct_6_plus"] is not None and (
        c not in eng_only.index or not eng_only.loc[c].sum()
        or round(eng_only.loc[c][six].sum() / eng_only.loc[c].sum() * 100, 1) != p["pct_6_plus"]))
    no_place = sorted(p["name"] for p in shown if p["lat"] is None)
    listed = {c for a in areas.values() for c, _ in a["providers"]}
    nowhere = sorted(p["name"] for c, p in providers.items() if p["pct_6_plus"] is not None and p["lat"] is None and c not in listed)
    label = datetime.strptime(month, "%Y-%m").strftime("%B %Y")
    out = {
        "meta": {
            "test": TEST, "slug": t["slug"], "test_name": TEST_NAME, "a_test": t["a"], "official_name": pub_name,
            "month": month, "month_label": label,
            "source": f"NHS England, {SOURCE_TITLE}, {label}",
            "source_page": SOURCE_PAGE, "source_file": url,
            "published": re.sub(r"(\d)(st|nd|rd|th)\b", r"\1", pub_date).strip(),
            "min_waiting": MIN_WAITING,
            "generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
            "definitions": {
                "waiting": "Waits for the test at the end of the month. Waits, not people: someone waiting for two tests counts twice.",
                "pct_6_plus": "The share of waits at the end of the month that had lasted six weeks or more.",
                "median_weeks": ("The median: half of the waits at the end of the month had lasted less than "
                                 "this. NHS England publishes it for England only; provider figures are worked out "
                                 "by The Waiting Times from the same weekly counts, the same way."),
            },
        },
        "england": {"waiting": eng_waiting, "six_plus": eng_six, "pct_6_plus": round(eng_six / eng_waiting * 100, 1),
                    "median_weeks": round(pub_median, 1), "nonc_waiting": int(nonc[bands].sum().sum()),
                    "basis": "NHS England's England figure: every row of the file less waits not commissioned by an English ICB (NONC)."},
        "counts": {"providers_with_anyone_waiting": len(providers), "providers_with_a_figure": len(shown),
                   "too_few_waiting": len(providers) - len(shown),
                   "share_of_waits_at_providers_with_a_figure": round(sum(p["waiting"] for p in shown) / all_waiting * 100, 1),
                   "figure_differs_from_nhs_england_provider_table": differs,
                   "with_a_figure_but_no_address": no_place, "with_a_figure_but_never_listed": nowhere, "areas": len(areas)},
        "checks": checks,
        "providers": dict(sorted(providers.items())),
        "areas": dict(sorted(areas.items())),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    print(f"WRITE  {OUT.relative_to(PROJECT_DIR)}: {label}, {len(providers)} providers "
          f"({len(shown)} with a figure, {len(no_place)} of those with no address), {len(areas)} areas")
    print(f"       England: {eng_waiting:,} waits, {eng_six / eng_waiting * 100:.1f}% for six weeks or more, "
          f"median {pub_median:.1f} weeks")


if __name__ == "__main__":
    main()
