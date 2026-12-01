"""Tests for /scan-waits/ version 3 (web/scan_pages.py): the "in 100" rule, in Python and in the page's own script,
and the "in 10" rule the England card still uses; the switches' defaults; what the built page says and doesn't say;
the answer the page's own script gives for every NHS sub-area and scan (the lead place, its exact figure and
denominator, the verdict against England); and the postcode function's answer for a postcode outside England.

    /usr/bin/python3 tests/test_scan_pages.py      (needs node)
"""
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

P = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(P / "web"))
import scan_pages as sp  # noqa: E402


def node(js, stdin=""):
    r = subprocess.run(["node", "--input-type=module", "-e", js], input=stdin, capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def test_in10_rule():
    cases = {0.0: 0, 4.9: 0, 5.0: 1, 9.7: 1, 14.9: 1, 15.0: 2, 19.6: 2, 20.0: 2, 24.9: 2, 25.0: 3, 45.0: 5, 94.9: 9, 95.0: 10, 100.0: 10}
    for pct, n in cases.items():
        assert sp.in10(pct) == n, (pct, sp.in10(pct))
    assert sp.in10_words(3.2) == "fewer than 1 in 10" and sp.in10_words(96.0, True) == "Almost all" and sp.in10_words(19.6) == "2 in 10"


def test_in100_rule():
    cases = {0.0: 0, 0.9: 0, 1.0: 1, 1.4: 1, 1.5: 2, 7.4: 7, 7.5: 8, 7.7: 8, 19.6: 20, 50.0: 50, 98.4: 98, 98.9: 99, 99.0: 100, 100.0: 100}
    for pct, n in cases.items():
        assert sp.in100(pct) == n, (pct, sp.in100(pct))
    assert sp.in100_words(0.4) == "fewer than 1 in 100" and sp.in100_words(99.2, True) == "Almost all"
    assert sp.in100_words(7.7) == "8 in 100" and sp.in100_words(7.7, True, True) == "About 8 in 100"
    assert sp.in100_words(0.4, True, True) == "Fewer than 1 in 100" and sp.in100_words(99.0, about=True) == "almost all"


def test_in100_is_the_same_in_the_page_script():
    """Every percentage from 0.0 to 100.0: the script's in100(), lab100() and about100() give what Python's do. The
    script no longer has an "in 10" rule of its own: that is for the England card, which the build writes."""
    fn = re.search(r"function t10\(p\)\{.*?\}\nfunction in100\(p\)\{.*?\}\nfunction lab100\(p,cap\)\{.*?\}\nfunction about100\(p,cap\)\{.*?\}", sp.JS, re.S).group(0)
    got = node(fn + ";const o=[];for(let t=0;t<=1000;t++)o.push([in100(t/10),lab100(t/10,true),about100(t/10),about100(t/10,true)]);console.log(JSON.stringify(o))")
    for t, (n, words, about, about_cap) in enumerate(got):
        p = t / 10
        assert n == sp.in100(p) and words == sp.in100_words(p, True), (p, n, words)
        assert about == sp.in100_words(p, about=True) and about_cap == sp.in100_words(p, True, True), (p, about, about_cap)
    assert "function in10(" not in sp.JS and not re.search(r"\bin 10\b", sp.JS)


def test_thresholds_are_marked_as_awaiting_a_decision():
    assert sp.THRESHOLDS_DECIDED is False and (sp.FEWER_GAP, sp.SAME_GAP) == (1.0, 2.0)
    assert any("await Paul's decision" in b and "FEWER_GAP" in b and "SAME_GAP" in b for b in sp.launch_blockers("2026-09"))
    pd_ = sp.page_data(sp.load())
    assert (pd_["fewer_gap"], pd_["same_gap"]) == (10, 20)                               # tenths of a percent, for whole-number sums


def test_switches_default_off():
    assert sp.CLINICAL_COPY_APPROVED is False and sp.SHOW_PRIVATE_PROVIDER is False and sp.FEEDBACK_FORM_URL == ""
    assert len(sp.launch_blockers("2026-09")) >= 3


def built():
    return sp.page(sp.load(), "https://example.org", today=date(2026, 11, 18))


def test_page_as_built():
    h, ds = built(), sp.load()
    text = re.sub(r"<script.*?</script>|<style.*?</style>", "", h, flags=re.S)
    assert '<meta name="robots" content="noindex, nofollow">' in h
    assert "<title>How do scan waits near you compare? | The Waiting Times</title>" in h and "<h1>How do scan waits near you compare?</h1>" in h
    assert h.index('id="search"') < h.index('id="six"')                                 # the search card, then England's card
    assert 'id="seH">Check the NHS trusts near you</h2>' in h
    assert 'id="jump"' not in h and "Go straight to the postcode search" not in h and '"jump"' not in h
    assert "Fewest long waits" not in h and "How that compares" not in h and "Your nearest" not in h
    assert "How many in every 100 people waiting for" in h and "Where people from your area most often wait" in h
    assert not re.search(r"\[[A-Z][^\]]{2,}\]", text), "a bracketed placeholder is in the page"
    assert "Draft - awaiting clinical review" in h and "Written by" not in h           # a draft never carries a byline
    assert "scan.com" not in h.lower() and "Simplyhealth" not in h                      # the private follow-up is off
    assert "Tell us more in your own words" not in h                                    # no form address yet
    assert "—" not in text and "best" not in re.sub(r'class="[^"]*"', "", text.lower()) and "worst" not in text.lower()
    assert "Next figures due 10 December 2026." in h
    for slug, d in ds.items():                                                          # every figure with its month, source, what it counts
        e, m = d["england"], d["meta"]
        assert f'{e["pct_6_plus"]:.1f}% of {e["waiting"]:,} waits, England, end of {m["month_label"]}' in h
        assert f'About <b>{sp.in10(e["pct_6_plus"])} in 10</b>' in h
    assert h.count("Someone waiting for two scans is counted twice") >= 4               # wherever "people" is used for a figure
    assert "These figures do not include pregnancy scans." in h and "Ultrasound (not pregnancy scans)" in h
    assert h.count('class="btn wide"') == 2 and 'class="btn"' not in h                  # green: "Show waits near me" and "Send" only


def test_next_due_is_left_out_when_unknown_or_past():
    assert sp.next_due("2026-09", date(2026, 11, 18)) == " Next figures due 10 December 2026."
    assert sp.next_due("2026-09", date(2026, 12, 11)) == "" and sp.next_due("2031-01", date(2026, 11, 18)) == ""


def test_page_data_matches_the_kitchen():
    ds = sp.load()
    pd_ = sp.page_data(ds)
    for slug, d in ds.items():
        for c, (waiting, six, pct) in pd_["scans"][slug]["w"].items():
            p = d["providers"][c]
            assert (waiting, six, pct) == (p["waiting"], p["six_plus"], p["pct_6_plus"])
            assert pct is None or (waiting >= 50 and round(six / waiting * 100, 1) == pct)
    assert "postcode" not in json.dumps(pd_).lower()


JS_ESC = lambda t: t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")   # the script's esc()

# The page's own script, run in node against a stand-in for the page: each case is a lookup (the postcode function's
# answer is supplied, so nothing leaves this machine) or a tap on a trust in the search by name. Gives back what the
# page showed, the summary it would copy and the events it sent.
HARNESS = r"""import fs from "fs";
const I=JSON.parse(fs.readFileSync(0,"utf8")),els={};
const el=(id)=>els[id]||(els[id]={id,value:"",hidden:false,innerHTML:"",textContent:"",dataset:{},h:{},classList:{add(){},remove(){}},
addEventListener(t,f){this.h[t]=f},setAttribute(){},removeAttribute(){},focus(){},parentNode:{}});
globalThis.document={getElementById:el,querySelectorAll:()=>[],querySelector:()=>null};
const ev=[];globalThis.window={TWT:{emit:(t,x)=>ev.push([t,x])}};globalThis.setTimeout=()=>0;
let copied="",ans;Object.defineProperty(globalThis,"navigator",{value:{clipboard:{writeText:(t)=>{copied=t;return Promise.resolve()}}},configurable:true});
globalThis.fetch=async()=>({ok:true,json:async()=>ans});
el("scanData").textContent=I.data;el("scan").value="mri";(0,eval)(I.js);
const out=[];
for(const c of I.cases){el("scan").value=c.scan;ev.length=0;copied="";
if(c.code)el("hits").h.click({target:{closest:()=>({dataset:{code:c.code}})}});
else{ans={result:"found",sub:c.sub,lat:c.lat,lon:c.lon};el("pc").value="AB1 2CD";await el("go").h.click()}
el("cpS").h.click();await 0;
out.push({html:el("out").innerHTML,copy:copied,events:ev.slice(),copyHidden:el("cpS").hidden})}
console.log(JSON.stringify(out));"""


def run_page(cases, data=None):
    data = data or sp.page_data(sp.load())
    r = subprocess.run(["node", "--input-type=module", "-e", HARNESS], capture_output=True, text=True, check=True,
                       input=json.dumps({"js": sp.JS, "data": json.dumps(data), "cases": cases}))
    return json.loads(r.stdout)


def verdict(pct, eng):
    gap = round(pct * 10) - round(eng * 10)
    return ("About the same as across England" if abs(gap) < round(sp.SAME_GAP * 10)
            else "Fewer than across England" if gap < 0 else "More than across England")


def test_the_answer_for_every_area_and_scan():
    """A postcode in each NHS sub-area, for each scan: the answer leads with the provider holding more of that area's
    waits than any other, with its exact percentage, its denominator, England's, the month and the source."""
    ds = sp.load()
    cases, want = [], []
    for slug, d in ds.items():
        for sub, a in d["areas"].items():
            (code, n), rest = a["providers"][0], a["providers"][1:]
            assert not rest or rest[0][1] < n, f"{slug} {sub}: the first two providers are level, so check the page leads with the nearest"
            lead = d["providers"][code]
            assert lead["pct_6_plus"] is not None, f"{slug} {sub}: the area's first provider has no figure"
            near = next(d["providers"][c] for c, _ in a["providers"] if d["providers"][c]["lat"] is not None)
            cases.append({"scan": slug, "sub": sub, "lat": near["lat"], "lon": near["lon"]})
            want.append((slug, sub, lead))
    got = run_page(cases)
    for (slug, sub, lead), g in zip(want, got):
        m, e, h, where = ds[slug]["meta"], ds[slug]["england"], g["html"], (slug, sub, lead["name"])
        name, pct = JS_ESC(lead["name"]), lead["pct_6_plus"]
        assert f'<p class="ans">More people from your area are waiting for {m["a_test"]} at {name} than anywhere else.</p>' in h, where
        assert f'<p class="fig">{sp.in100_words(pct, True, True)}</p><p>people waiting for {m["a_test"]} there had already waited 6 weeks or more.' in h, where
        assert f'<p class="verdict"><b>{verdict(pct, e["pct_6_plus"])},</b> where it was {sp.in100_words(e["pct_6_plus"], about=True)}.</p>' in h, where
        assert (f'The exact figures: {pct:.1f}% of {lead["waiting"]:,} {re.sub("^an? ", "", m["a_test"])} waits at {name}; {e["pct_6_plus"]:.1f}% of '
                f'{e["waiting"]:,} across England. End of {m["month_label"]}. Source: NHS England.') in h, where
        assert h.count('class="wf me" role="img" aria-label="') == 1 and h.count('class="wf en" role="img" aria-label="Across England: ') == 1, where
        assert h.count("<i") == 200 and h.count('<i class="on">') == sum(0 if round(p * 10) < 10 else (round(p * 10) + 5) // 10 for p in (pct, e["pct_6_plus"])), where
        assert h.count('<p class="lab best">Where people from your area most often wait</p>') == 1 and h.count('class="bar best"') == 1, where
        lead_row = h[h.index('<p class="lab best">'):].split("</li>")[0]
        assert name in lead_row and f"<small>{pct:.1f}%</small>" in lead_row and "hidden" not in h[:h.index('<p class="lab best">')].rsplit("<li", 1)[1], where
        assert "Fewest long waits" not in h and "How that compares" not in h and not re.search(r"\bin 10\b", h + g["copy"]), where
        assert "How many in every 100 people waiting for " + m["a_test"] in h, where
        others = re.search(r"<p><b>(?:(\d+) of the|None of the|All|The one other place)[^<]*</b>", h)
        assert others or " other place" not in h, where
        c = g["copy"]
        assert f'- {lead["name"]} (more people from my area are waiting here than anywhere else): {sp.in100_words(pct, about=True)} ({pct:.1f}% of {lead["waiting"]:,} waits)' in c, where
        assert f'- Across England: {sp.in100_words(e["pct_6_plus"], about=True)} ({e["pct_6_plus"]:.1f}% of {e["waiting"]:,} waits)' in c, where
        assert f'- {verdict(pct, e["pct_6_plus"])}\n' in c and f'Source: {sp.SOURCE_SHORT}, {m["month_label"]}.' in c and "counted twice" in c, where
        types = [t for t, _ in g["events"]]
        assert types == ["lookup", "results", "summary-copied"] and g["events"][0][1] == {"result": "found", "scan": slug, "how": "postcode"}, where
        assert lead["name"] not in json.dumps(g["events"]) and sub not in json.dumps(g["events"]), where


def test_the_answer_for_a_search_by_name_a_tie_and_no_figure():
    ds = sp.load()
    d, pd_ = ds["mri"], sp.page_data(ds)
    w = pd_["scans"]["mri"]["w"]
    with_fig = next(c for c, v in w.items() if v[2] is not None and pd_["providers"][c]["la"] is not None)
    # No provider the search by name can find is without a figure in the September 2026 data, so one is made here:
    # a copy of the page data with the figure taken off another provider (as the kitchen does under 50 waits)
    without = [c for c, v in w.items() if v[2] is not None and pd_["providers"][c]["la"] is not None][1]
    gone = json.loads(json.dumps(pd_))
    gone["scans"]["mri"]["w"][without][2] = None
    a, b = run_page([{"scan": "mri", "code": with_fig}])[0], run_page([{"scan": "mri", "code": without}], gone)[0]
    name = JS_ESC(d["providers"][with_fig]["name"])
    assert f'<p class="ans">The one you searched for is {name}.</p>' in a["html"] and "your area" not in a["html"].split("How to read this")[0]
    assert a["html"].count('<p class="lab best">The one you searched for</p>') == 1 and "(the one searched for): " in a["copy"]
    assert a["events"][0] == ["lookup", {"result": "found", "scan": "mri", "how": "trust"}]
    assert f"<b>We don't have a fair figure for {JS_ESC(d['providers'][without]['name'])}.</b>" in b["html"] and 'class="fig"' not in b["html"]
    assert b["copy"] == "" and b["copyHidden"] is True and b["events"][0][1]["result"] == "no-fair-figure"
    # an area whose first two providers are level: no "more than anywhere else", the nearest leads instead
    sub = next(s for s, x in d["areas"].items() if d["providers"][x["providers"][0][0]]["lat"] is not None)
    lead = d["providers"][d["areas"][sub]["providers"][0][0]]
    assert pd_["scans"]["mri"]["tie"] == []
    pd_["scans"]["mri"]["tie"] = [sub]
    t = run_page([{"scan": "mri", "sub": sub, "lat": lead["lat"], "lon": lead["lon"]}], pd_)[0]
    assert '<p class="ans">The nearest to you is ' in t["html"] and "than anywhere else" not in t["html"] + t["copy"]
    assert '<p class="lab best">The nearest to you</p>' in t["html"] and "(the nearest to me): " in t["copy"]


def test_approved_copy_needs_a_name_and_drops_the_label():
    try:
        sp.CLINICAL_COPY_APPROVED = True
        try:
            built()
            raise AssertionError("approved with no author should stop the build")
        except SystemExit:
            pass
        sp.CLINICAL_AUTHOR = "Dr Test Name"
        h = built()
        assert "Draft - awaiting clinical review" not in h and "Written by Dr Test Name, a practising doctor." in h
    finally:
        sp.CLINICAL_COPY_APPROVED, sp.CLINICAL_AUTHOR = False, ""


def test_private_follow_up_when_switched_on():
    try:
        sp.SHOW_PRIVATE_PROVIDER = True
        h = built()
        assert 'href="https://uk.scan.com/" target="_blank" rel="noopener nofollow"' in h and "utm_" not in h
        assert "work for Simplyhealth" in h and "largest" not in h and "£" not in h and 'id="priv" hidden' in h
    finally:
        sp.SHOW_PRIVATE_PROVIDER = False


def test_postcode_function_says_which_country():
    fn = (P / "web/netlify/functions/postcode.mjs").as_uri()
    js = (f"import {{ lookup }} from {json.dumps(fn)};"
          "const f=(c)=>async()=>({status:200,ok:true,json:async()=>({result:{country:c,codes:{icb:'E54000008',ccg_id:'15F'},latitude:53.2345,longitude:-0.5432}})});"
          "console.log(JSON.stringify([await lookup('EH1 1YZ',f('Scotland'),true),await lookup('EH1 1YZ',f('Scotland')),"
          "await lookup('JE2 3AB',f('x'),true),await lookup('LN1 3AA',f('England'),true),await lookup('EH1 1YZ',f('Atlantis'),true)]))")
    got = node(js)
    assert got[0] == {"result": "outside-england", "country": "Scotland"} and got[1] == {"result": "outside-england"}
    assert got[2] == {"result": "outside-england", "country": "Channel Islands"}
    assert got[3] == {"result": "found", "ons": "E54000008", "sub": "15F", "lat": 53.23, "lon": -0.54}
    assert got[4] == {"result": "outside-england"}


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
