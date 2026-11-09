"""The explorer's /data/index.json: web/tool/datasets.json (every word the page shows) merged with what the checked
cuts actually hold (each thing's months, the areas, each month's publication date).

Run from the project folder after web/tool/cuts.py (standard library only):
    python3 web/tool/index.py

A thing, geography or month without a checked cut is listed disabled with the reason, never offered. Every template's
{slot} must be one the sentence engine fills, or the build stops.
"""
import datetime
import json
import re
import sys
from pathlib import Path

TOOL = Path(__file__).resolve().parent
P = TOOL.parent.parent
OUT = TOOL / "out"
SLOTS = {"area", "value", "waits", "month", "oneIn", "england", "geos", "min", "max", "typical", "start", "startMonth", "end",
         "eStart", "eEnd", "name", "measure", "thing", "geo", "firstMonth", "count", "v", "gapLimitPct"}


def label(m):
    return datetime.date(int(m[:4]), int(m[5:]), 1).strftime("%B %Y")


def check_slots(obj, where):
    if isinstance(obj, dict):
        for k, v in obj.items():
            check_slots(v, f"{where}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            check_slots(v, f"{where}[{i}]")
    elif isinstance(obj, str):
        for slot in re.findall(r"\{(\w+)\}", obj):
            if slot not in SLOTS and not where.endswith(("cutPath", "seriesPath")):
                raise SystemExit(f"datasets.json {where}: unknown template slot {{{slot}}}")


def main():
    vocab = json.loads((TOOL / "datasets.json").read_text())
    checked = json.loads((OUT / "index.json").read_text())          # the cut builder's own index of checked cuts
    published = json.loads((P / "data/raw/rtt/_published.json").read_text())
    check_slots(vocab, "datasets")
    have = {s["code"]: s for s in checked["specialties"]}
    out = {k: vocab[k] for k in ("views", "highlightMax", "defaults", "suppressedText", "suppressedNote", "gapText", "noneText", "gapNote", "missPrompt")}
    out["generated"] = datetime.date.today().isoformat()
    out["rules"] = checked["rules"]
    out["datasets"] = []
    for ds in vocab["datasets"]:
        if ds["status"] != "live":
            out["datasets"].append({k: v for k, v in ds.items() if k != "kitchen"})
            continue
        d = {k: v for k, v in ds.items() if k not in ("things", "geographies")}
        months = checked["months"]
        d["months"] = [{"id": m, "label": label(m), "published": published[m]["published"], "revised": published[m]["revised"]} for m in months]
        d["latest"] = months[-1]
        d["firstMonth"] = months[0]
        d["things"] = []
        for t in ds["things"]:
            c = have.get(t["code"])
            d["things"].append({**t, "months": c["months"]} if c else {**t, "months": [], "disabled": "No checked cut yet"})
        unknown = set(have) - {t["code"] for t in ds["things"]}
        if unknown:
            print(f"  note: checked cuts with no words in datasets.json, not offered: {sorted(unknown)}")
        areas = {"icb": checked["areas"]["icb"],
                 "trust": [{"id": a["id"], "name": a["name"], "short": re.sub(r" NHS( Foundation)? Trust$", "", a["name"])} for a in checked["areas"]["trust"]]}
        d["geographies"] = []
        for g in ds["geographies"]:
            g = dict(g)
            if g["status"] == "live":
                g["areas"] = areas[g["id"]]
                g["about"] = g["about"].replace("{count}", str(len(g["areas"])))
            d["geographies"].append(g)
        out["datasets"].append(d)
    (OUT / "index-v2.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    live = out["datasets"][0]
    print(f"index-v2.json: {len(out['datasets'])} datasets ({', '.join(x['id'] + ':' + x['status'] for x in out['datasets'])}); "
          f"rtt {len(live['things'])} things, {len(live['months'])} months, latest {live['latest']} published {live['months'][-1]['published']}")


if __name__ == "__main__":
    sys.exit(main())
