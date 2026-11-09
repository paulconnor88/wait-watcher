"""The data tool's cuts: one JSON file per specialty per month, from NHS England's RTT full extracts.

Run from the project folder (standard library only), after kitchen/sources/rtt.py:
    python3 web/tool/cuts.py
then check them before the site build will ship them:
    python3 web/tool/check_cuts.py

What it makes, in web/tool/out/:
    cuts/<specialty-slug>/<yyyy-mm>.json   England, every ICB and every NHS trust, for people still waiting
    index.json                             the specialties, months, measures and areas that have cuts

How the numbers are worked out (the same rules as kitchen/make_findings.py and kitchen/DEFINITIONS.md):
  - Waits are incomplete pathways (people still waiting at the end of the month). Waits, not people.
  - England is on NHS England's commissioner basis: every row except commissioner NONC.
  - ICBs are where patients live (the commissioner's ICB), every row put under today's ICB with the kitchen's
    data/processed/rtt/icb_mapping.json. Only today's ICBs are listed; care NHS England commissions directly is in
    England but in no ICB.
  - Trusts are NHS providers (independent providers doing NHS work are in England and the ICBs, but not listed).
  - The typical wait is the median, interpolated within the weekly band where half of waits are reached, as NHS
    England does (kitchen/make_findings.py's interpolated_median).
  - Over a year: waits of more than 52 weeks.
  - Fewer than 5 waits over a year: suppressed (null, never 0). Fewer than 5 waits in all: the whole row is
    suppressed. Numbers that are suppressed are not written to the file at all.
  - An ICB whose waits are more than AREA_GAP_LIMIT % at trusts that sent no figures that month (the kitchen's
    area_history.csv pct_waits_missing) has no fair figure: its measures are null and "gap" is true.
  - Ranks only count rows with at least RANK_MIN waits, not suppressed and not gapped (data-check rule 6).
"""
import csv
import datetime
import json
import re
import shutil
import sys
from pathlib import Path

TOOL = Path(__file__).resolve().parent
P = TOOL.parent.parent
RAW = P / "data/raw/rtt"
RTT = P / "data/processed/rtt"
OUT = TOOL / "out"
GRAMMAR = json.loads((TOOL / "grammar.json").read_text())

FIRST_MONTH = "2024-04"          # "trends since April 2024"
WAITING = "Incomplete Pathways"
NONC = "NONC"
TOTAL = "C_999"
SUPPRESS_BELOW = 5               # fewer than five: "too few to report"
RANK_MIN = 150                   # data-check rule 6: under 150, don't rank
AREA_GAP_LIMIT = 2.0             # kitchen/sources/rtt.py
NHS_TYPES = {"acute", "specialist", "mental health", "community"}

csv.field_size_limit(sys.maxsize)


# ---------------------------------------------------------------- names (as kitchen/make_findings.py)

KEEP_CAPITALS = {"NHS", "ICB", "UK", "ENT", "II", "III"}
SMALL_WORDS = {"and", "of", "the", "for", "in", "at", "on", "upon", "to", "with", "by"}


def nice(name):
    words = []
    for i, word in enumerate(str(name).split()):
        bare = re.sub(r"[^A-Za-z]", "", word)
        if bare in KEEP_CAPITALS:
            words.append(word)
        elif i > 0 and word.lower() in SMALL_WORDS:
            words.append(word.lower())
        else:
            words.append(re.sub(r"(^|[-(])([a-z])", lambda m: m.group(1) + m.group(2).upper(), word.lower()))
    # "Stoke-On-Trent" -> "Stoke-on-Trent"
    return re.sub(r"-(On|Upon|In|By|The|Under|Le)-", lambda m: m.group(0).lower(), " ".join(words))


def short_icb(name):
    return nice(re.sub(r"^NHS |INTEGRATED CARE BOARD$", "", name).strip())


def month_label(month):
    return datetime.datetime.strptime(month, "%Y-%m").strftime("%B %Y")


# ---------------------------------------------------------------- reading one raw month

def band_upper_weeks(columns):
    """{column index: upper week}, as kitchen/sources/rtt.py: "Gt 17 To 18 Weeks" is week 18, "Gt 104 Weeks" 105."""
    out = {}
    for i, c in enumerate(columns):
        if m := re.match(r"Gt (\d+) To (\d+) Weeks", c):
            out[i] = int(m.group(2))
        elif m := re.match(r"Gt (\d+) Weeks", c):
            out[i] = int(m.group(1)) + 1
    return out


def raw_file(month):
    label = datetime.datetime.strptime(month, "%Y-%m").strftime("RTT-%B-%Y")
    found = sorted(RAW.glob(f"*{label}*full-extract*.csv"))
    return found[-1] if found else None


def read_month(month, icb_of):
    """Weekly band counts for people waiting: {tf: bands} for England, {(icb, tf): bands}, {(provider, tf): bands},
    plus provider names and ICB codes. Every row's bands are added, never averaged."""
    path = raw_file(month)
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = csv.reader(f)
        head = next(rows)
        col = {c: i for i, c in enumerate(head)}
        bands = band_upper_weeks(head)
        idx = list(bands)
        upper = [bands[i] for i in idx]
        i_part, i_tf, i_prov, i_pname = col["RTT Part Description"], col["Treatment Function Code"], col["Provider Org Code"], col["Provider Org Name"]
        i_ccode, i_cparent, i_cpcode = col["Commissioner Org Code"], col["Commissioner Parent Name"], col["Commissioner Parent Org Code"]
        england, icbs, provs, pnames, icb_codes = {}, {}, {}, {}, {}
        n = len(idx)

        def add(store, key, counts):
            cur = store.get(key)
            if cur is None:
                store[key] = counts[:]
            else:
                for k in range(n):
                    cur[k] += counts[k]

        for r in rows:
            if r[i_part] != WAITING:
                continue
            counts = [int(float(r[i])) if r[i] else 0 for i in idx]
            tf, prov = r[i_tf], r[i_prov]
            add(provs, (prov, tf), counts)
            pnames[prov] = r[i_pname]
            if r[i_ccode] != NONC:
                add(england, tf, counts)
            icb = icb_of(r[i_ccode], r[i_cparent])
            add(icbs, (icb, tf), counts)
            if icb == r[i_cparent]:
                icb_codes[icb] = r[i_cpcode]
    return england, icbs, provs, pnames, icb_codes, upper


# ---------------------------------------------------------------- measures from band counts

def interpolated_median(counts, upper):
    total = sum(counts)
    if total == 0:
        return None
    cum, i = 0, 0
    while cum + counts[i] < total / 2:
        cum += counts[i]
        i += 1
    lower = upper[i - 1] if i > 0 else 0
    return lower + (total / 2 - cum) / counts[i] * (upper[i] - lower)


def share(part, total):
    """A percentage to 1 dp, or to more places when 1 dp would show a real count as 0.0%."""
    pct = part / total * 100
    for places in (1, 2, 3, 4):
        if round(pct, places) > 0 or part == 0:
            return round(pct, places)
    return round(pct, 5)


def measures(counts, upper):
    total = sum(counts)
    over = sum(c for c, u in zip(counts, upper) if u > 52)
    row = {"total": total, "over52w": over, "over52wPct": share(over, total) if total else None,
           "oneIn": round(total / over) if over else None,
           "medianWeeks": round(interpolated_median(counts, upper), 1) if total else None, "suppressed": False}
    if total < SUPPRESS_BELOW:
        row.update(total=None, over52w=None, over52wPct=None, oneIn=None, medianWeeks=None, suppressed=True, suppressedAll=True)
    elif over < SUPPRESS_BELOW:
        row.update(over52w=None, over52wPct=None, oneIn=None, suppressed=True)
    return row


def add_ranks(rows):
    """Ranks among rows with RANK_MIN+ waits and a figure: 1 = highest share over a year / longest typical wait."""
    for key, field in (("rankOver52w", "over52wPct"), ("rankMedian", "medianWeeks")):
        ok = [r for r in rows if r.get(field) is not None and not r.get("gap") and (r.get("total") or 0) >= RANK_MIN]
        ok.sort(key=lambda r: (-r[field], r["name"]))
        for i, r in enumerate(ok, 1):
            r[key] = i
    return {"over52w": sum(1 for r in rows if "rankOver52w" in r), "median": sum(1 for r in rows if "rankMedian" in r)}


# ---------------------------------------------------------------- the build

def main():
    mapping = json.loads((RTT / "icb_mapping.json").read_text())
    by_code = mapping["by_commissioner_code"]
    single = {old: today[0] for old, today in mapping["old_icb_to_today"].items() if len(today) == 1}
    icb_of = lambda code, parent: by_code.get(code) or single.get(parent) or parent or "Unknown"
    lookup = json.loads((RTT / "lookup.json").read_text())
    types = lookup["provider_types"]
    is_nhs = lambda code: types.get(code) in NHS_TYPES or (code not in types and code.startswith("R"))
    today_icbs = sorted(set(by_code.values()))

    # Gaps: the kitchen's area_history.csv (pct_waits_missing, from NHS England's missing data adjustments)
    gaps = {}
    with open(RTT / "area_history.csv", newline="") as f:
        for r in csv.DictReader(f):
            if r["month"] >= FIRST_MONTH and float(r["pct_waits_missing"] or 0) > AREA_GAP_LIMIT:
                gaps[(r["month"], r["icb"], r["treatment_function_code"])] = float(r["pct_waits_missing"])

    months = []
    m = FIRST_MONTH
    while raw_file(m):
        months.append(m)
        y, mo = map(int, m.split("-"))
        m = f"{y + mo // 12}-{mo % 12 + 1:02d}"
    if not months:
        raise SystemExit(f"No raw RTT files from {FIRST_MONTH} in {RAW}.")
    sources = json.loads((RAW / "_sources.json").read_text())

    specs = [s for s in GRAMMAR["specialties"]]
    data, names, icb_codes = {}, {}, {}
    for month in months:
        print(f"  reading {raw_file(month).name}")
        data[month] = read_month(month, icb_of)
        names.update(data[month][3])
        icb_codes.update(data[month][4])
    latest = months[-1]
    latest_names = data[latest][3]

    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "cuts").mkdir(parents=True)
    published = json.loads((RAW / "_published.json").read_text())

    icb_ids = {icb: icb_codes.get(icb, icb) for icb in today_icbs}
    trend_cache = {}
    index_specs = []
    for s in specs:
        code, slug = s["code"], s["slug"]
        (OUT / "cuts" / slug).mkdir()
        (OUT / "rtt" / slug).mkdir(parents=True)
        trend = []
        spec_months = []
        series = {"dataset": "rtt", "sp": slug, "code": code, "field": "over52wPct", "months": [], "england": [],
                  "icb": {}, "trust": {}, "flags": {"icb": {}, "trust": {}}}
        for month in months:
            england_b, icbs_b, provs_b, _, _, upper = data[month]
            if code not in england_b:
                continue
            eng = measures(england_b[code], upper)
            eng.pop("suppressed")
            by_icb = []
            for icb in today_icbs:
                if (icb, code) not in icbs_b:
                    continue
                row = {"id": icb_ids[icb], "name": short_icb(icb), **measures(icbs_b[(icb, code)], upper)}
                if (month, icb, code) in gaps:
                    row.update(over52w=None, over52wPct=None, oneIn=None, medianWeeks=None, gap=True,
                               pctWaitsMissing=gaps[(month, icb, code)])
                by_icb.append(row)
            by_trust = []
            for (prov, tf), b in provs_b.items():
                if tf == code and is_nhs(prov):
                    by_trust.append({"id": prov, "name": nice(latest_names.get(prov) or names[prov]), **measures(b, upper)})
            by_trust.sort(key=lambda r: r["name"])
            ranked = {"icb": add_ranks(by_icb), "trust": add_ranks(by_trust)}
            add_vs_england(by_icb + by_trust, eng)
            add_to_series(series, month, eng, by_icb, by_trust)
            trend.append({"month": month, "scope": "england", "over52wPct": eng["over52wPct"]})
            for r in by_icb:
                trend.append({"month": month, "scope": f"icb:{r['id']}", "over52wPct": r["over52wPct"],
                              **({"gap": True} if r.get("gap") else {}), **({"suppressed": True} if r["suppressed"] else {})})
            zipname = f"rtt-{month}.zip"
            cut = {"specialty": slug, "specialtyName": s["name"], "nhsName": s["nhs"], "code": code, "month": month,
                   "monthLabel": month_label(month), "source": "RTT, NHS England",
                   "sourceFile": raw_file(month).name, "sourceUrl": sources.get(zipname),
                   "sourcePublished": published_month(sources.get(zipname)),
                   "rules": {"suppressBelow": SUPPRESS_BELOW, "rankMin": RANK_MIN, "gapLimitPct": AREA_GAP_LIMIT},
                   "england": eng, "ranked": ranked, "byIcb": by_icb, "byTrust": by_trust,
                   "trendFrom": FIRST_MONTH, "trend": list(trend)}
            (OUT / "cuts" / slug / f"{month}.json").write_text(json.dumps(cut, separators=(",", ":")))
            # The explorer's cut: the same month, without the trend (that's in series.json), with its publication date
            pub = published[month]
            v2 = {"dataset": "rtt", "sp": slug, "code": code, "month": month, "monthLabel": month_label(month),
                  "published": pub["published"], "revised": pub["revised"], "source": "RTT, NHS England",
                  "sourceFile": raw_file(month).name, "sourceUrl": sources.get(zipname), "rules": cut["rules"],
                  "england": eng, "ranked": ranked, "byIcb": by_icb, "byTrust": by_trust}
            (OUT / "rtt" / slug / f"{month}.json").write_text(json.dumps(v2, separators=(",", ":")))
            spec_months.append(month)
        finish_series(series)
        (OUT / "rtt" / slug / "series.json").write_text(json.dumps(series, separators=(",", ":")))
        index_specs.append({"slug": slug, "name": s["name"], "nhsName": s["nhs"], "code": code,
                            "synonyms": s["synonyms"], "months": spec_months})

    # Areas from the latest month: today's ICBs, and NHS trusts with anyone waiting
    latest_provs = {prov for (prov, tf) in data[latest][2] if tf == TOTAL and is_nhs(prov)}
    index = {
        "generated": datetime.date.today().isoformat(),
        "source": "RTT, NHS England",
        "sourceTitle": "NHS England, Referral to Treatment (RTT) waiting times",
        "sourcePage": "https://www.england.nhs.uk/statistics/statistical-work-areas/rtt-waiting-times/",
        "latestMonth": latest, "latestLabel": month_label(latest),
        "sourcePublished": published_month(sources.get(f"rtt-{latest}.zip")),
        "months": months, "trendFrom": FIRST_MONTH, "trendFromLabel": month_label(FIRST_MONTH),
        "rules": {"suppressBelow": SUPPRESS_BELOW, "rankMin": RANK_MIN, "gapLimitPct": AREA_GAP_LIMIT},
        "groupings": GRAMMAR["groupings"],
        "measures": GRAMMAR["measures"],
        "specialties": index_specs,
        "areas": {
            "icb": [{"id": icb_ids[i], "name": short_icb(i), "full": nice(i)} for i in today_icbs],
            "trust": sorted(({"id": p, "name": nice(latest_names[p])} for p in latest_provs), key=lambda a: a["name"]),
        },
        "grammar": {k: GRAMMAR[k] for k in ("england", "areaStopwords", "areaBroad", "personal", "monthNames", "ambiguousSpecialty")},
        "suggested": [],
        "explore": GRAMMAR["explore"],
    }

    def resolve_suggested(items):
        """Suggested questions name their area; give it the id, and stop if it isn't in the latest month."""
        ids = {(t, a["name"]): a["id"] for t in ("icb", "trust") for a in index["areas"][t]}
        slugs = {s["slug"] for s in index_specs}
        out = []
        for item in items:
            q = json.loads(json.dumps(item["query"]))
            if q["sp"] not in slugs:
                raise SystemExit(f"Suggested question has no cut: {item['text']}")
            if q["area"]["type"] != "england":
                key = (q["area"]["type"], q["area"]["name"])
                if key not in ids:
                    raise SystemExit(f"Suggested question's area isn't in {latest}: {item['text']}")
                q["area"]["id"] = ids[key]
            out.append({"text": item["text"], "query": q})
        return out
    index["suggested"] = resolve_suggested(GRAMMAR["suggested"])
    (OUT / "index.json").write_text(json.dumps(index, separators=(",", ":")))
    n = sum(len(s["months"]) for s in index_specs)
    size = sum(p.stat().st_size for p in (OUT / "cuts").rglob("*.json"))
    print(f"{n} cuts ({len(index_specs)} specialties x {len(months)} months, {size / 1e6:.1f} MB), latest {latest}")


def add_vs_england(rows, eng):
    """Each row's gap to England, from the rounded figures readers see (10.5% against 2.4% reads 8.1 points), so the
    browser never subtracts."""
    for r in rows:
        for f in ("over52wPct", "medianWeeks"):
            if r.get(f) is not None and eng.get(f) is not None:
                r[f + "VsEngland"] = round(r[f] - eng[f], 1)


def add_to_series(series, month, eng, by_icb, by_trust):
    """One month of the over-a-year share for England, every ICB and every NHS trust. Every missing value carries why:
    "gap" (missing trust figures), "suppressed" (fewer than five) or "none" (not in that month's file)."""
    i = len(series["months"])
    series["months"].append(month)
    series["england"].append(eng["over52wPct"])
    for scope, rows in (("icb", by_icb), ("trust", by_trust)):
        values, flags = series[scope], series["flags"][scope]
        present = {r["id"]: r for r in rows}
        for rid in sorted(set(values) | set(present)):
            line, why = values.setdefault(rid, [None] * i), flags.setdefault(rid, ["none"] * i)
            r = present.get(rid)
            if r is None:
                line.append(None)
                why.append("none")
            else:
                line.append(r["over52wPct"])
                why.append(None if r["over52wPct"] is not None else "gap" if r.get("gap") else "suppressed")


def finish_series(series):
    """Flags only where a line has a missing value, to keep the file small."""
    for scope in ("icb", "trust"):
        for rid, why in list(series["flags"][scope].items()):
            if not any(why):
                del series["flags"][scope][rid]


def published_month(url):
    """The month NHS England uploaded the file, from its URL (".../uploads/sites/2/2026/10/...") -> "2026-10"."""
    m = re.search(r"/uploads/sites/\d+/(\d{4})/(\d{2})/", url or "")
    return f"{m.group(1)}-{m.group(2)}" if m else None


if __name__ == "__main__":
    main()
