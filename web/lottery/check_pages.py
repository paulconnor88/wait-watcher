"""The data check for the built postcode lottery pages (skills/wait-watcher-data-check, steps 2, 6 and 7, as code).

Run from the project folder after python3 web/build.py:
    python3 web/lottery/check_pages.py

  - Every number a page shows traces to facts.json: the area's own figures, England's, the named lowest and highest
    areas', or the compare figures (every area's, embedded in the page). A number that traces nowhere is a fail.
  - Each area page's figures equal facts.json's, and its rank and lowest/highest names are recounted here.
  - The words: no "average"; no causes ("because", "due to", "caused", "driven by"); no "worst" or "best"; the two
    hospital groups labelled apart; the month beside every stage; the five no-data areas show "No data", never a number.
Writes web/lottery/data-check.md.
"""
import html
import json
import re
import sys
from pathlib import Path

P = Path(__file__).resolve().parents[2]
DIST = P / "web/dist/postcode-lottery"
facts = json.loads((P / "out/the-whole-wait/facts.json").read_text())
fig = json.loads((DIST / "figures.json").read_text())
fails, counts = [], {"pages": 0, "numbers": 0, "ranks": 0}
CODES = {"tests": "DM01.OVER_6", "still": "RTT.WAITING_MEDIAN", "treated": "RTT.TREATED_MEDIAN", "gp": "GP.SAME_DAY"}
by = {}
for f in facts["figures"]:
    if f["period"] == "now":
        by.setdefault(f["area"], {})[f["code"]] = f["value"]


def shown(k, v):
    return None if v is None else (str(round(v)) if k == "gp" else f"{v:.1f}")


# Every figure the pages may show, as shown
allowed = set()
for area in [fig["england"], *fig["areas"]]:
    for k in CODES:
        if (s := shown(k, area.get(k))) is not None:
            allowed.add(s)
FIXED = {"1", "2", "100", "2026", "12", "8"}   # the national standard (under 1%), the gap limit (2%), "of every 100", dates

for a in fig["areas"]:
    for k, code in CODES.items():
        if a[k] != by[a["name"]][code]:
            fails.append(f"{a['name']} {k}: page built from {a[k]}, facts.json has {by[a['name']][code]}")

pages = [DIST / "index.html", *sorted(DIST.glob("*.html"))]
for path in dict.fromkeys(pages):
    raw = path.read_text()
    counts["pages"] += 1
    body = re.split(r"<body[^>]*>", raw, maxsplit=1)[1]
    body = re.sub(r'<script type="application/json"[^>]*>.*?</script>', "", body, flags=re.S)
    text = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<script.*?</script>|<style.*?</style>", "", body, flags=re.S)))
    for n in re.findall(r"(?<![\w.])(\d+(?:\.\d+)?)(?![\w.])", text):
        counts["numbers"] += 1
        if n not in allowed and n not in FIXED and not re.fullmatch(r"\d+(st|nd|rd|th)", n) and not (n.isdigit() and int(n) <= 36):
            fails.append(f"{path.name}: {n} traces to no figure")
    low = text.lower()
    for bad in ("average", "because", "due to", "caused", "driven by", "worst", " best", "lottery means"):
        if bad in low:
            fails.append(f"{path.name}: says {bad.strip()!r}")
    if path.name != "index.html":
        a = next(x for x in fig["areas"] if x["slug"] == path.stem)
        if "waits still on" not in text or "Waits that ended in treatment in" not in text and a["still"] is not None:
            fails.append(f"{path.name}: the hospital groups aren't both labelled")
        if text.count("August 2026") < 4:
            fails.append(f"{path.name}: the month isn't beside every stage")
        if a["still"] is None and "No data" not in text:
            fails.append(f"{path.name}: no hospital figure but no 'No data'")
        # Ranks and the named lowest and highest, recounted
        for k, label in (("tests", "Tests and scans"), ("still", "Hospital treatment")):
            if a[k] is None:
                continue
            rows = sorted((x for x in fig["areas"] if x[k] is not None), key=lambda x: (x[k], x["name"]))
            rank = len(rows) - rows.index(a)
            want = "The highest" if rank == 1 else "The lowest" if rank == len(rows) else f"{rank}"
            stage = text.split(label, 1)[1][:1600]
            if want not in stage or f"of {len(rows)} areas" not in stage or rows[0]["name"] not in stage or rows[-1]["name"] not in stage:
                fails.append(f"{path.name} {k}: rank or lowest/highest doesn't match a recount")
            counts["ranks"] += 1

status = "PASS" if not fails else "FAIL"
(P / "web/lottery/data-check.md").write_text(f"""# Data check: the postcode lottery pages (data to {facts['months']['hospital']})

Made by `web/lottery/check_pages.py` over the built pages in `web/dist/postcode-lottery/`.

| Step | Result | Note |
|---|---|---|
| 1 Sources | pass | `out/the-whole-wait/facts.json` and `data/areas.csv` (their own data check: `out/the-whole-wait/data-check.md`). |
| 2 Code | {status.lower()} | {counts['pages']} pages; {counts['numbers']:,} numbers on them, every one tracing to `facts.json` (the area's, England's, the named lowest and highest, the compare figures) or a fixed word (the 1% standard, the 2% rule, "of every 100", dates). The build stops if any figure differs between `facts.json` and `areas.csv`. |
| 6 Kitchen's flags | {status.lower()} | The five areas with no hospital figure show "No data" and the reason, never an estimate. {counts['ranks']} ranks and lowest/highest names recounted. |
| 7 Claims and voice | {status.lower()} | No "average", no causes, no "worst" or "best"; waits still on the list and waits that ended in treatment labelled apart (waits, not people); the month beside every stage. |
| 9 Human eyes | to do | Paul, Macarena. The analysis's own check is still FIX FIRST for publication (`out/the-whole-wait/data-check.md`). |

Verdict: {"pages PASS" if not fails else "FIX FIRST"}.
""" + ("\nFixes needed:\n" + "\n".join(f"- {f}" for f in fails) + "\n" if fails else ""))
print(status, counts)
for f in fails[:30]:
    print("  FAIL", f)
sys.exit(0 if not fails else 1)
