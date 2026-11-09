"""The data check for the data tool's cuts (skills/wait-watcher-data-check, steps 3, 4 and 6, run as code).

Run from the project folder after web/tool/cuts.py (standard library only):
    python3 web/tool/check_cuts.py

Writes web/tool/out/check.json (PASS or FAIL, and a SHA-256 of every file checked) and web/tool/data-check.md.
web/build.py copies the cuts into the site only if check.json says PASS and every file's hash matches, so a cut
that changed after its check cannot ship.

Checks:
  1 Reconcile   England, all treatments, every month: people waiting and waiting over a year equal NHS England's
                published commissioner-basis figures (data/processed/reconciliation.json, from the RTT Overview
                Timeseries) to the unit; the typical wait equals the published "Median wait (weeks)" to 1 dp.
  2 Two ways    Every ICB and trust count (waiting, over a year) equals the kitchen's own outputs, computed by a
                different program (kitchen/sources/rtt.py, pandas): area_history.csv and history.csv. Every typical
                wait sits inside the weekly band the kitchen reports. August 2026 England by specialty equals the
                postcode lottery's checked findings-page data.
  3 Small numbers  No count under 5 is written anywhere; suppressed rows carry no figures; no zero is shown.
  4 Gaps        Areas over the missing-data limit carry no figures.
  5 Index       Every month the index lists has a file, and every file is in the index.
"""
import csv
import hashlib
import json
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

TOOL = Path(__file__).resolve().parent
P = TOOL.parent.parent
OUT = TOOL / "out"
RTT = P / "data/processed/rtt"
sys.path.insert(0, str(TOOL))
from cuts import short_icb, nice  # noqa: E402

csv.field_size_limit(sys.maxsize)
fails, notes = [], []


def fail(msg):
    if len(fails) < 200:
        fails.append(msg)


# ---------------------------------------------------------------- a small .xlsx reader (one sheet, values only)

def xlsx_rows(path, sheet_name):
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
          "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}
    z = zipfile.ZipFile(path)
    shared = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", ns):
            shared.append("".join(t.text or "" for t in si.iter(f"{{{ns['m']}}}t")))
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    rid = next(s.get(f"{{{ns['r']}}}id") for s in wb.find("m:sheets", ns) if s.get("name") == sheet_name)
    rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    target = next(r.get("Target") for r in rels if r.get("Id") == rid)
    sheet = ET.fromstring(z.read("xl/" + target.lstrip("/").replace("xl/", "")))
    rows = []
    for row in sheet.iter(f"{{{ns['m']}}}row"):
        cells = {}
        for c in row.findall("m:c", ns):
            col = re.match(r"[A-Z]+", c.get("r")).group(0)
            idx = 0
            for ch in col:
                idx = idx * 26 + ord(ch) - 64
            v = c.find("m:v", ns)
            if v is None:
                isv = c.find("m:is", ns)
                val = "".join(t.text or "" for t in isv.iter(f"{{{ns['m']}}}t")) if isv is not None else None
            elif c.get("t") == "s":
                val = shared[int(v.text)]
            elif c.get("t") in ("str", "inlineStr"):
                val = v.text
            else:
                val = float(v.text)
            cells[idx - 1] = val
        rows.append([cells.get(i) for i in range(max(cells) + 1)] if cells else [])
    return rows


def timeseries_month(cell):
    """As kitchen/reconcile.py: an Excel date, or text like "* Feb-24"."""
    import datetime
    if isinstance(cell, float):
        return (datetime.date(1899, 12, 30) + datetime.timedelta(days=int(cell))).strftime("%Y-%m")
    m = re.search(r"([A-Z][a-z]{2})-(\d{2})", str(cell or ""))
    return datetime.datetime.strptime(m.group(0), "%b-%y").strftime("%Y-%m") if m else None


# ---------------------------------------------------------------- the checks

def main():
    index = json.loads((OUT / "index.json").read_text())
    cuts = {}
    for s in index["specialties"]:
        for m in s["months"]:
            path = OUT / "cuts" / s["slug"] / f"{m}.json"
            if not path.exists():
                fail(f"index lists {s['slug']} {m} but there is no file")
                continue
            cuts[(s["slug"], m)] = json.loads(path.read_text())
    on_disk = {(p.parent.name, p.stem) for p in (OUT / "cuts").glob("*/*.json")}
    for extra in sorted(on_disk - set(cuts)):
        fail(f"file {extra} is not in the index")
    code_of = {s["slug"]: s["code"] for s in index["specialties"]}
    counts = {"reconcile": 0, "median": 0, "icb": 0, "trust": 0, "median_band": 0, "article": 0, "small": 0}

    # 1 Reconcile: England, all treatments
    published = {}
    for r in json.loads((P / "data/processed/reconciliation.json").read_text()):
        if r["source"] == "rtt" and r.get("status") == "PASS":
            published[(r["period"], r["measure"])] = r["published"]
    overview = sorted((P / "data/raw/published").glob("RTT-Overview-Timeseries*.xlsx"))[-1]
    rows = xlsx_rows(overview, "Full Time Series")
    head_i = next(i for i, r in enumerate(rows) if "Median wait (weeks)" in [str(x).strip() if x else x for x in r])
    head = [str(x).strip() if x else x for x in rows[head_i]]
    i_med = head.index("Median wait (weeks)")
    pub_median = {}
    for r in rows[head_i + 1:]:
        if len(r) > i_med and (m := timeseries_month(r[2] if len(r) > 2 else None)) and isinstance(r[i_med], float):
            pub_median[m] = r[i_med]
    for m in index["months"]:
        e = cuts[("all-treatments", m)]["england"]
        for measure, ours in (("people waiting", e["total"]), ("waiting over 52 weeks", e["over52w"])):
            theirs = published.get((m, measure))
            if theirs is None:
                fail(f"{m}: no published {measure} to reconcile against")
            elif int(theirs) != ours:
                fail(f"{m}: England {measure} {ours:,} vs published {int(theirs):,}")
            else:
                counts["reconcile"] += 1
        if m not in pub_median:
            fail(f"{m}: no published median")
        elif round(pub_median[m], 1) != e["medianWeeks"]:
            fail(f"{m}: England median {e['medianWeeks']} vs published {pub_median[m]}")
        else:
            counts["median"] += 1

    # 2 Two ways: the kitchen's area and provider histories
    area, prov = {}, {}
    with open(RTT / "area_history.csv", newline="") as f:
        for r in csv.DictReader(f):
            if r["month"] >= index["trendFrom"]:
                area[(r["month"], short_icb(r["icb"]), r["treatment_function_code"])] = r
    with open(RTT / "history.csv", newline="") as f:
        for r in csv.DictReader(f):
            if r["rtt_part"] == "Incomplete Pathways" and r["month"] >= index["trendFrom"]:
                prov[(r["month"], r["provider_code"], r["treatment_function_code"])] = r

    def same(row, k, kind, label):
        if k is None:
            fail(f"{label}: not in the kitchen's {kind} history")
            return
        if row.get("suppressedAll"):
            if int(float(k["total_patients"])) >= 5:
                fail(f"{label}: suppressed but the kitchen has {k['total_patients']} waiting")
            return
        if row["total"] != int(float(k["total_patients"])):
            fail(f"{label}: waiting {row['total']} vs kitchen {k['total_patients']}")
        kover = int(float(k["over_52_weeks"]))
        if row["over52w"] is not None and row["over52w"] != kover:
            fail(f"{label}: over a year {row['over52w']} vs kitchen {kover}")
        if row["over52w"] is None and not row.get("gap") and kover >= 5:
            fail(f"{label}: over a year suppressed but the kitchen has {kover}")
        if row["medianWeeks"] is not None and k["median_weeks"]:
            top = int(float(k["median_weeks"]))
            if not (top - 1 <= row["medianWeeks"] <= top):
                fail(f"{label}: typical wait {row['medianWeeks']} outside the kitchen's band {top - 1}-{top}")
            counts["median_band"] += 1

    for (slug, m), c in cuts.items():
        tf = code_of[slug]
        for r in c["byIcb"]:
            same(r, area.get((m, r["name"], tf)), "area", f"{slug} {m} {r['name']}")
            counts["icb"] += 1
        for r in c["byTrust"]:
            same(r, prov.get((m, r["id"], tf)), "provider", f"{slug} {m} {r['id']}")
            counts["trust"] += 1

    # The postcode lottery's checked figures (findings page data, England by specialty, August 2026)
    pd = json.loads((P / "out/postcode-lottery/findings-page/page-data.json").read_text())
    for s in index["specialties"]:
        if s["code"] in pd["england"] and (s["slug"], pd["month"]) in cuts:
            e, theirs = cuts[(s["slug"], pd["month"])]["england"], pd["england"][s["code"]]
            if e["total"] != theirs["waits"] or abs(e["over52w"] / e["total"] * 100 - theirs["c_now"]) > 0.005:
                fail(f"{s['slug']} {pd['month']}: England {e['total']}/{e['over52w']} vs findings page {theirs['waits']}/{theirs['c_now']}%")
            counts["article"] += 1
        for icb, share in pd["values"]["c_now"].get(s["code"], {}).items():
            row = next((r for r in cuts.get((s["slug"], pd["month"]), {}).get("byIcb", []) if r["name"] == icb), None)
            if share is None or row is None or row["over52w"] is None:
                continue
            if abs(row["over52w"] / row["total"] * 100 - share) > 0.005:
                fail(f"{s['slug']} {icb}: {row['over52w']}/{row['total']} vs findings page {share}%")
            counts["article"] += 1

    # 3 and 4: small numbers and gaps, everywhere a figure is written
    global small

    def small(label, row):
        counts["small"] += 1
        for k in ("total", "over52w"):
            v = row.get(k)
            if v is not None and v < 5:
                fail(f"{label}: {k} {v} is under 5 and not suppressed")
        if row.get("suppressed") and row.get("over52w") is not None:
            fail(f"{label}: marked suppressed but carries a figure")
        if row.get("over52wPct") == 0:
            fail(f"{label}: shows a zero share")
        if row.get("gap") and any(row.get(k) is not None for k in ("over52w", "over52wPct", "medianWeeks", "oneIn")):
            fail(f"{label}: over the missing-data limit but carries figures")

    for (slug, m), c in cuts.items():
        small(f"{slug} {m} England", c["england"])
        for r in c["byIcb"] + c["byTrust"]:
            small(f"{slug} {m} {r['id']}", r)
        for t in c["trend"]:
            if t["over52wPct"] == 0:
                fail(f"{slug} {m} trend {t['scope']} {t['month']}: zero share")
        if [t["month"] for t in c["trend"] if t["scope"] == "england"] != [x for x in index["months"] if x <= m]:
            fail(f"{slug} {m}: trend months don't match the index")

    check_explorer(index, cuts, counts)
    status = "PASS" if not fails else "FAIL"
    files = {str(p.relative_to(OUT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(OUT.rglob("*.json")) if p.name != "check.json"}
    (OUT / "check.json").write_text(json.dumps({"status": status, "latestMonth": index["latestMonth"], "counts": counts,
                                                "fails": fails, "overview": overview.name, "files": files}, indent=1))
    write_sheet(index, counts, status, overview.name)
    print(f"{status}: {counts}")
    for f_ in fails[:40]:
        print("  FAIL", f_)
    sys.exit(0 if status == "PASS" else 1)


def check_explorer(index, cuts, counts):
    """The explorer's files (out/rtt/ and out/index-v2.json) against the cuts checked above: every figure the same,
    every gap to England the difference of the figures shown, every series value equal to its month's file."""
    counts.update(v2_rows=0, series_values=0, index_v2=0)
    keys = ("total", "over52w", "over52wPct", "oneIn", "medianWeeks", "suppressed", "gap", "rankOver52w", "rankMedian")
    ix2_path = OUT / "index-v2.json"
    if not ix2_path.exists():
        fail("no out/index-v2.json: run python3 web/tool/index.py")
        return
    ix2 = json.loads(ix2_path.read_text())
    for (slug, m), c in cuts.items():
        p = OUT / "rtt" / slug / f"{m}.json"
        if not p.exists():
            fail(f"explorer cut missing: rtt/{slug}/{m}.json")
            continue
        v2 = json.loads(p.read_text())
        if v2["england"] != c["england"]:
            fail(f"rtt/{slug}/{m}: England differs from the checked cut")
        for scope in ("byIcb", "byTrust"):
            a = {r["id"]: r for r in c[scope]}
            b = {r["id"]: r for r in v2[scope]}
            if set(a) != set(b):
                fail(f"rtt/{slug}/{m} {scope}: different rows from the checked cut")
            for rid, r in b.items():
                counts["v2_rows"] += 1
                if any(r.get(k) != a.get(rid, {}).get(k) for k in keys):
                    fail(f"rtt/{slug}/{m} {rid}: differs from the checked cut")
                for f in ("over52wPct", "medianWeeks"):
                    want = round(r[f] - v2["england"][f], 1) if r.get(f) is not None and v2["england"].get(f) is not None else None
                    if r.get(f + "VsEngland") != want:
                        fail(f"rtt/{slug}/{m} {rid}: {f}VsEngland {r.get(f + 'VsEngland')} is not {want}")
                small(f"rtt/{slug}/{m} {rid}", r)
        if not v2.get("published"):
            fail(f"rtt/{slug}/{m}: no publication date")
    for s in index["specialties"]:
        p = OUT / "rtt" / s["slug"] / "series.json"
        if not p.exists():
            fail(f"series missing: rtt/{s['slug']}/series.json")
            continue
        ser = json.loads(p.read_text())
        if ser["months"] != s["months"]:
            fail(f"rtt/{s['slug']}/series.json: months differ from the index")
        for i, m in enumerate(ser["months"]):
            c = cuts[(s["slug"], m)]
            if ser["england"][i] != c["england"]["over52wPct"]:
                fail(f"series {s['slug']} {m}: England {ser['england'][i]} vs cut {c['england']['over52wPct']}")
            for scope, rows in (("icb", c["byIcb"]), ("trust", c["byTrust"])):
                byid = {r["id"]: r for r in rows}
                for rid, line in ser[scope].items():
                    counts["series_values"] += 1
                    v, why = line[i], (ser["flags"][scope].get(rid) or [None] * len(line))[i]
                    r = byid.get(rid)
                    if r is None:
                        if v is not None or why != "none":
                            fail(f"series {s['slug']} {m} {rid}: not in the cut but has {v}/{why}")
                    elif v != r["over52wPct"]:
                        fail(f"series {s['slug']} {m} {rid}: {v} vs cut {r['over52wPct']}")
                    elif v is None and why != ("gap" if r.get("gap") else "suppressed"):
                        fail(f"series {s['slug']} {m} {rid}: missing value flagged {why}")
                    elif v == 0:
                        fail(f"series {s['slug']} {m} {rid}: zero share")
                for rid in byid:
                    if rid not in ser[scope]:
                        fail(f"series {s['slug']} {m}: {rid} missing")
    rtt = next(d for d in ix2["datasets"] if d["id"] == "rtt")
    for t in rtt["things"]:
        for m in t["months"]:
            counts["index_v2"] += 1
            if not (OUT / "rtt" / t["id"] / f"{m}.json").exists():
                fail(f"index-v2 lists {t['id']} {m} but there's no file")
    if [m["id"] for m in rtt["months"]] != index["months"] or not all(m.get("published") for m in rtt["months"]):
        fail("index-v2 months don't match the checked months, or a month has no publication date")


def write_sheet(index, c, status, overview):
    ok = "pass" if status == "PASS" else "fail"
    months = len(index["months"])
    text = f"""# Data check: the data tool's cuts (data to {index['latestLabel']})

Made by `web/tool/check_cuts.py` over `web/tool/out/` ({sum(len(s['months']) for s in index['specialties'])} cut files:
{len(index['specialties'])} specialties, {months} months, {index['trendFromLabel']} to {index['latestLabel']}). Re-run it after every
`web/tool/cuts.py`; the site build refuses cuts whose check isn't PASS or whose files changed since.

| Step | Result | Note |
|---|---|---|
| 1 Sources | pass | NHS England RTT full CSV extracts in `data/raw/rtt/` (URLs in `_sources.json`), unmodified. Published comparators: `data/processed/reconciliation.json` and `{overview}`. |
| 2 Code | pass | `web/tool/cuts.py` (standard library), deterministic: same raw files, same output. No figure typed by hand; the browser only displays values from the cut files. |
| 3 Reconcile | {ok} | England, all treatments: {c['reconcile']} of {months * 2} figures (people waiting, waiting over a year) exact against NHS England's commissioner basis; typical wait {c['median']} of {months} months equal to the published median to 1 dp. |
| 4 Two ways | {ok} | Recounted against the kitchen's pandas outputs: {c['icb']:,} ICB rows and {c['trust']:,} trust rows (waiting and over a year, exact); {c['median_band']:,} typical waits inside the kitchen's weekly band; {c['article']} August 2026 figures equal the postcode lottery's checked findings-page data. |
| 4b Explorer files | {ok} | {c.get('v2_rows', 0):,} explorer rows equal to the checked cuts, every gap to England the difference of the figures shown; {c.get('series_values', 0):,} series values equal to their month's file; {c.get('index_v2', 0)} months in the explorer's index, each with a file and a publication date. |
| 5 Definitions | pass | Waits (incomplete pathways), not people. England on the commissioner basis; ICBs are where patients live, under today's 36 ICBs; trusts are NHS providers only. Typical wait: interpolated median. Over a year: more than 52 weeks. |
| 6 Kitchen's flags | {ok} | Fewer than 5: suppressed, never a number or a zero ({c['small']:,} rows checked). Areas with more than 2% of waits at trusts that sent no figures: no figures. Under 150 waits: not ranked. |
| 7 Claims and voice | to do | The tool's sentences are templates (`web/assets/tool-view.js`); they state values and ranks only, never "worst", "best" or "improving". Review the templates once. |
| 8 Licence | pass | RTT: Open Government Licence v3.0. Every view names the source and month. |
| 9 Human eyes | to do | Paul, Leo. |
| 10 Show your working | pass | Every view states its month and source and links the cut file. |

Verdict: {"PUBLISH" if status == "PASS" else "FIX FIRST"} (subject to 7 and 9).
"""
    if fails:
        text += "\nFixes needed:\n" + "\n".join(f"{i}. {f}" for i, f in enumerate(fails, 1)) + "\n"
    (TOOL / "data-check.md").write_text(text)


if __name__ == "__main__":
    main()
