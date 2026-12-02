"""Tests for /scan-waits/ version 4 (web/scan_pages.py, built from docs/SCAN-WAITS-V2-BRIEF.md): the "in 100" rule and
the rating rule, in Python and in the page's own script, and the "in 10" rule the England card still uses; the
switches' defaults and the decisions still waiting for Paul; what the built page says and doesn't say; the answer the
page's own script gives for every NHS sub-area and scan (the local trust, its rating, its exact figure and
denominator); the better place nearby, specialist trusts, small numbers and choosing a trust, on a made-up area; and
the postcode function's answer for a postcode outside England.

    /usr/bin/python3 tests/test_scan_pages.py      (needs node)
"""
import copy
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
    """DECISION 3 in the brief: the nearest whole number, so 0.9% reads "1 in 100" and under 0.5% reads "0 in 100"."""
    cases = {0.0: 0, 0.4: 0, 0.5: 1, 0.9: 1, 1.4: 1, 1.5: 2, 7.4: 7, 7.5: 8, 7.7: 8, 19.6: 20, 50.0: 50, 98.4: 98, 99.4: 99, 99.5: 100, 100.0: 100}
    for pct, n in cases.items():
        assert sp.in100(pct) == n, (pct, sp.in100(pct))
    assert sp.in100_words(0.9) == "1 in 100" and sp.in100_words(0.4) == "0 in 100" and sp.in100_words(7.7) == "8 in 100"


def test_rating_rule():
    """DECISION 1: against England, on the percentages as shown. Under SAME_GAP apart: about the same. From SAME_GAP up to
    MUCH_GAP: slightly. MUCH_GAP or more: much. Lower is better."""
    e = 19.6
    cases = {19.6: 3, 17.7: 3, 21.5: 3, 17.6: 2, 9.7: 2, 9.6: 1, 0.0: 1, 21.6: 4, 29.5: 4, 29.6: 5, 76.7: 5}
    for pct, k in cases.items():
        assert sp.rating(pct, e) == k, (pct, sp.rating(pct, e))
    assert sp.RATING_WORDS == {1: "Much better", 2: "Slightly better", 3: "About the same", 4: "Slightly worse", 5: "Much worse"}
    assert sp.rating_phrase(3) == "about average" and sp.rating_phrase(1) == "much better than average" and sp.rating_phrase(4) == "slightly worse than average"


def test_rules_are_the_same_in_the_page_script():
    """Every percentage from 0.0 to 100.0: the script's in100() gives what Python's does, and so does rating() against
    three England figures. The script has no "in 10" rule of its own: that is for the England card, which the build writes."""
    fn = re.search(r"function t10\(p\)\{.*?\}\nfunction in100\(p\)\{.*?\}", sp.JS, re.S).group(0)
    rt = re.search(r"function rating\(p,e\)\{.*?\}\nvar WORD=\[.*?\];\nfunction phrase\(k\)\{.*?\}", sp.JS, re.S).group(0)
    d = json.dumps({"same_gap": round(sp.SAME_GAP * 10), "much_gap": round(sp.MUCH_GAP * 10)})
    got = node(f"const D={d};{fn};{rt};const o=[];for(let t=0;t<=1000;t++)o.push([in100(t/10),[9.7,19.6,20].map(e=>rating(t/10,e))]);"
               "console.log(JSON.stringify({o,w:WORD,p:[1,2,3,4,5].map(phrase)}))")
    for t, (n, ks) in enumerate(got["o"]):
        p = t / 10
        assert n == sp.in100(p) and ks == [sp.rating(p, e) for e in (9.7, 19.6, 20)], (p, n, ks)
    assert got["w"][1:] == [sp.RATING_WORDS[k] for k in range(1, 6)] and got["p"] == [sp.rating_phrase(k) for k in range(1, 6)]
    assert "function in10(" not in sp.JS and not re.search(r"\bin 10\b", sp.JS)
    assert "Fewer than 1 in 100" not in sp.JS and "fewer than 1 in 100" not in sp.JS and "lmost all" not in sp.JS


def test_decisions_are_marked_as_awaiting_paul():
    assert sp.THRESHOLDS_DECIDED is False and (sp.FEWER_GAP, sp.SAME_GAP, sp.MUCH_GAP) == (1.0, 2.0, 10.0)
    assert sp.SPECIALISTS_APPROVED is False and sp.COUNT_TRUST_CONFIRM is False
    blockers = sp.launch_blockers("2026-09")
    assert any("await Paul's decision" in b and all(n in b for n in ("FEWER_GAP", "SAME_GAP", "MUCH_GAP")) for b in blockers)
    listed = next(b for b in blockers if "specialist list awaits Paul's approval" in b)
    assert all(words in listed for words, _ in sp.SPECIALISTS.values())                  # the build prints the whole list
    pd_ = sp.page_data(sp.load())
    assert (pd_["fewer_gap"], pd_["same_gap"], pd_["much_gap"]) == (10, 20, 100)         # tenths of a percent, for whole-number sums
    assert pd_["count_confirm"] is False and set(pd_["spec"]) <= set(sp.SPECIALISTS) and len(pd_["spec"]) >= 12


def test_specialists_are_checked_against_the_data():
    ds = sp.load()
    names = {c: p["name"] for d in ds.values() for c, p in d["providers"].items()}
    for code, (words, what) in sp.SPECIALISTS.items():
        assert code in names and words in names[code] and what.endswith(" care"), (code, words)
    try:                                                                                 # a code that has come to mean another trust stops the build
        sp.SPECIALISTS["RR8"] = ("Royal Marsden", "cancer care")
        try:
            sp.page_data(ds)
            raise AssertionError("a wrong name on the specialist list should stop the build")
        except SystemExit:
            pass
    finally:
        del sp.SPECIALISTS["RR8"]


def test_switches_default_off():
    assert sp.CLINICAL_COPY_APPROVED is False and sp.SHOW_PRIVATE_PROVIDER is False and sp.FEEDBACK_FORM_URL == ""
    assert len(sp.launch_blockers("2026-09")) >= 4


def built():
    return sp.page(sp.load(), "https://example.org", today=date(2026, 11, 18))


def test_page_as_built():
    h, ds = built(), sp.load()
    text = re.sub(r"<script.*?</script>|<style.*?</style>", "", h, flags=re.S)
    assert '<meta name="robots" content="noindex, nofollow">' in h
    assert "<title>How do scan waits near you compare? | The Waiting Times</title>" in h and "<h1>How do scan waits near you compare?</h1>" in h
    # the start screen: three questions, one button, then England's card
    assert h.index("1. Where are you?") < h.index("2. Which scan?") < h.index("3. What best describes you?") < h.index('id="go"') < h.index('id="six"')
    assert "Your postcode. We look it up and don't keep it." in h and "Already referred? Choose your NHS trust by name" in h
    assert "Not sure which scan? See what each one is" in h
    assert h.count('type="radio" name="scan"') == 3 and h.count('name="scan" value="mri" checked') == 1
    assert h.count('type="radio" name="stage"') == 4 and "checked" not in "".join(re.findall(r'<input type="radio" name="stage"[^>]*>', h))
    for v, t in sp.STAGES:
        assert f'name="stage" value="{v}"' in h and sp.esc(t) in h
    assert 'name="stage"' not in h[h.index('id="fb"'):] and "Where are you up to?" not in h      # asked once, on the start screen
    assert h.count("<select") == 0 and 'id="jump"' not in h
    # the results screen's fixed parts, in the brief's order
    order = ['id="chips"', 'id="out"', 'id="do"', 'id="fb"', 'id="dontF"', 'id="srcF"']
    assert [h.index(x) for x in order] == sorted(h.index(x) for x in order)
    assert "Your search - tap to change" in h and "Did this help you?" in h and 'id="fbY"' in h and 'id="fbN"' in h
    assert "Would you consider paying for a private scan to be seen sooner? (optional)" in h
    assert not re.search(r"\[[A-Z][^\]]{2,}\]", text), "a bracketed placeholder is in the page"
    assert "Draft - awaiting clinical review" in h and "Written by" not in h           # a draft never carries a byline
    assert "scan.com" not in h.lower() and "Simplyhealth" not in h                      # the private follow-up is off
    assert "Tell us more in your own words" not in h                                    # no form address yet
    assert "—" not in text and "worst" not in text.lower()
    assert "Fewest long waits" not in h and "most people" not in h
    assert "Next figures due 10 December 2026." in h
    for slug, d in ds.items():                                                          # every figure with its month, source, what it counts
        e, m = d["england"], d["meta"]
        assert f'{e["pct_6_plus"]:.1f}% of {e["waiting"]:,} waits, England, end of {m["month_label"]}' in h
        assert f'About <b>{sp.in10(e["pct_6_plus"])} in 10</b>' in h
    assert h.count("Someone waiting for two scans is counted twice") >= 4               # wherever "people" is used for a figure
    assert "These figures do not include pregnancy scans." in h and "Ultrasound (not pregnancy scans)" in h
    assert h.count('class="btn wide"') == 2 and 'class="btn"' not in h                  # green: "Show waits near me" and "Copy a summary" only
    # nothing that was a note or a caveat in version 3 has gone: it sits in the two folds at the foot
    foot = h[h.index('id="dontF"'):]
    for kept in ("How soon you'd be seen.", "Which hospital does the scan.", "What the figures mean", "Providers that are not NHS trusts.",
                 "Organisation Data Service", "postcodes.io", "Open Government Licence", "not part of, or endorsed by, the NHS"):
        assert kept in foot, kept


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

# The page's own script, run in node against a stand-in for the page. Each case starts the page afresh and walks through
# steps a visitor could take: a postcode lookup (the postcode function's answer is supplied, so nothing leaves this
# machine), a trust chosen by name, the start screen's scan and "what best describes you" answers, a chip, a button in
# the chip's panel, or a button in the answer. Gives back what the page showed, the summary it would copy, the events.
HARNESS = r"""import fs from "fs";
const I=JSON.parse(fs.readFileSync(0,"utf8"));let els={};
const el=(id)=>els[id]||(els[id]={id,value:"",hidden:false,innerHTML:"",textContent:"",dataset:{},h:{},classList:{add(){},remove(){}},
addEventListener(t,f){this.h[t]=f},setAttribute(){},removeAttribute(){},focus(){},parentNode:{}});
globalThis.document={getElementById:el,querySelectorAll:()=>[],querySelector:()=>null};
const ev=[];globalThis.window={TWT:{emit:(t,x)=>ev.push([t,x])}};globalThis.setTimeout=()=>0;
let copied="",ans;Object.defineProperty(globalThis,"navigator",{value:{clipboard:{writeText:(t)=>{copied=t;return Promise.resolve()}}},configurable:true});
globalThis.fetch=async()=>({ok:true,json:async()=>ans});
const btn=(d)=>({target:{closest:()=>({dataset:d,parentNode:{}})}});
const out=[];
for(const c of I.cases){els={};ev.length=0;copied="";el("scanData").textContent=c.data?JSON.stringify(c.data):I.data;(0,eval)(I.js);
for(const s of c.steps){
if(s.op==="scan")el("scanF").h.change({target:{name:"scan",value:s.v}});
else if(s.op==="stage")el("stageF").h.change({target:{name:"stage",value:s.v}});
else if(s.op==="pc"){ans=s.ans||{result:"found",sub:s.sub,lat:s.lat,lon:s.lon};el("pc").value=s.pc||"AB1 2CD";await el("go").h.click()}
else if(s.op==="trust")el("hits").h.click(btn({code:s.code}));
else if(s.op==="chip")el("chips").h.click(btn({k:s.k}));
else if(s.op==="edit"){if(s.pc){ans=s.ans||{result:"found",sub:s.sub,lat:s.lat,lon:s.lon};el("epc").value=s.pc}el("edit").h.click(btn(s.d));await 0;await 0;await 0;await 0}
else if(s.op==="out")el("out").h.click(btn({act:s.act}));
else if(s.op==="copy"){el("cpS").h.click();await 0}}
out.push({html:el("out").innerHTML,chips:el("chips").innerHTML,edit:el("edit").innerHTML,editHidden:el("edit").hidden,copy:copied,events:ev.slice(),
doHidden:el("do").hidden,doE:el("doE").textContent,doEHidden:el("doE").hidden,startHidden:el("start").hidden,resHidden:el("res").hidden,eErr:el("eErr").textContent})}
console.log(JSON.stringify(out));"""


def run_page(cases, data=None):
    data = data or sp.page_data(sp.load())
    r = subprocess.run(["node", "--input-type=module", "-e", HARNESS], capture_output=True, text=True, check=True,
                       input=json.dumps({"js": sp.JS, "data": json.dumps(data), "cases": cases}))
    return json.loads(r.stdout)


def plist(h):
    return h[h.index('<ul class="plist">'):h.index("</ul>", h.index('<ul class="plist">'))]


def test_the_answer_for_every_area_and_scan():
    """A postcode in each NHS sub-area, for each scan: the answer rates the provider holding more of that area's waits
    than any other, and its exact percentage, its denominator, England's, the month and the source are all there."""
    ds = sp.load()
    spec_names = {p["name"] for d in ds.values() for c, p in d["providers"].items() if c in sp.SPECIALISTS}
    cases, want = [], []
    for slug, d in ds.items():
        for sub, a in d["areas"].items():
            (code, n), rest = a["providers"][0], a["providers"][1:]
            assert not rest or rest[0][1] < n, f"{slug} {sub}: the first two providers are level, so check the page leads with the nearest"
            lead = d["providers"][code]
            assert lead["pct_6_plus"] is not None and lead["waiting"] >= sp.RANK_MIN, f"{slug} {sub}: the area's first provider has no figure or small numbers"
            near = next(d["providers"][c] for c, _ in a["providers"] if d["providers"][c]["lat"] is not None)
            cases.append({"steps": [{"op": "scan", "v": slug}, {"op": "pc", "sub": sub, "lat": near["lat"], "lon": near["lon"], "pc": "ZZ9 9ZZ"}, {"op": "copy"}]})
            want.append((slug, sub, lead))
    got = run_page(cases)
    for (slug, sub, lead), g in zip(want, got):
        m, e, h, where = ds[slug]["meta"], ds[slug]["england"], g["html"], (slug, sub, lead["name"])
        name, short, pct, eng = JS_ESC(lead["name"]), JS_ESC(sp.short_name(lead["name"])), lead["pct_6_plus"], e["pct_6_plus"]
        who, k, scan_name = ("provider" if lead["kind"] == "independent" else "trust"), sp.rating(pct, eng), re.sub("^an? ", "", m["a_test"])
        assert g["startHidden"] is True and g["resHidden"] is False, where
        assert f'<p class="eyebrow e2">{m["test_name"]}s near ZZ9</p>' in h, where
        assert f'<h2 class="ans" id="ansH">Your local {who}, {short}, is {sp.rating_phrase(k)}.</h2>' in h, where
        assert h.count('<p class="ans g">') <= 1, where
        assert (f"We picked {short} because it is where people from your area most often wait for {m['a_test']}. Is that where you've been referred?") in h, where
        assert 'data-act="yes">Yes, that\'s it</button>' in h and 'data-act="no">No, choose my trust</button>' in h, where
        assert f"<figcaption>Out of every 100 people waiting for {m['a_test']}, how many had waited 6 weeks or more</figcaption>" in h, where
        assert f"<b>{short}</b> - your local {who}</p>" in h and "<b>England</b> - average</p>" in h, where
        assert f'{short}, your local {who}: {sp.in100(pct)} in 100. England, average: {sp.in100(eng)} in 100."' in h, where
        assert f'<p class="src">End of {m["month_label"]}. Source: NHS England. Not a forecast of your own wait.</p>' in h, where
        assert (f'{pct:.1f}% of {lead["waiting"]:,} {scan_name} waits at {name}; {eng:.1f}% of {e["waiting"]:,} across England. '
                f'End of {m["month_label"]}. Source: {sp.SOURCE_SHORT}.') in h, where
        assert "<summary>What is this based on?</summary>" in h and "<summary>How the ratings are worked out</summary>" in h, where
        assert f"<h2 id=\"listH\">Places near ZZ9, best first</h2>" in h and f"rated against the England average for {scan_name}s. {m['month_label']}." in h, where
        rows = plist(h)
        assert rows.count(f'<p class="lab">Your local {who} - where people from your area most often wait</p>') == 1 and rows.count('<p class="lab">') == 1, where
        if lead["lat"] is not None:                                                      # one with no single address is shown, not rated
            lead_row = rows[rows.index('<p class="lab">'):].split("</li>")[0]
            assert name in lead_row and f'{sp.RATING_WORDS[k]}</p>' in lead_row and f"{sp.RATING_WORDS[k]}: step {k} of 5" in lead_row, where
            assert f"{sp.in100(pct)} in 100 had waited 6 weeks or more ({pct:.1f}%)</p>" in lead_row, where
            assert "hidden" not in rows[:rows.index('<p class="lab">')].rsplit("<li", 1)[1], where
        assert rows.count('class="strip"') == rows.count('class="rt') and 'class="bar' not in h, where
        assert not any(JS_ESC(n) in rows for n in spec_names), where                     # specialist trusts are never in the ranking
        assert not re.search(r"\bin 10\b", h + g["copy"]) and "ewer than 1 in 100" not in h + g["copy"] and "most people" not in h + g["copy"], where
        c = g["copy"]
        assert f'- {lead["name"]} (my local {who}): {sp.in100(pct)} in 100 ({pct:.1f}% of {lead["waiting"]:,} waits). {sp.RATING_WORDS[k]} compared with England\n' in c, where
        assert f'- Across England: {sp.in100(eng)} in 100 ({eng:.1f}% of {e["waiting"]:,} waits)' in c, where
        assert all(q in c for q in sp.CLINICAL_QUESTIONS) and "(Draft wording, awaiting clinical review.)" in c, where
        assert f'Source: {sp.SOURCE_SHORT}, {m["month_label"]}.' in c and "counted twice" in c, where
        assert [t for t, _ in g["events"]] == ["choice", "lookup", "results", "summary-copied"], where
        assert g["events"][1][1] == {"result": "found", "scan": slug, "how": "postcode", "stage": "none"}, where
        assert lead["name"] not in json.dumps(g["events"]) and sub not in json.dumps(g["events"]) and "ZZ9" not in json.dumps(g["events"]), where


def made_up(beta=(1000, 39, 3.9)):
    """A copy of the page data with one made-up area for MRI: Alpha (the area's own, 19.0%), Beta 3 miles north, a
    specialist trust, a small independent clinic and a provider with too few waits for a figure. England stays 19.6%."""
    pd_ = copy.deepcopy(sp.page_data(sp.load()))
    at = lambda code, n, north, k=0: pd_["providers"].__setitem__(code, {"n": n, "k": k, "t": "Testtown", "la": 53.0 + north, "lo": -1.0, "m": 0})
    at("ZA", "The Alpha Hospitals NHS Foundation Trust", 0.0); at("ZB", "Beta & District NHS Trust", 0.05); at("ZC", "Gamma Cancer Centre NHS Foundation Trust", 0.02)
    at("ZS", "Small Clinic", 0.03, 1); at("ZN", "Nofigure NHS Trust", 0.04)
    pd_["spec"] = {"ZC": "cancer care"}
    pd_["scans"]["mri"].update({"w": {"ZA": [500, 95, 19.0], "ZB": list(beta), "ZC": [300, 3, 0.9], "ZS": [100, 1, 1.0], "ZN": [20, 5, None]},
                                "areas": {"X1": ["ZA", "ZN"]}, "tie": []})
    assert pd_["scans"]["mri"]["eng"]["pct"] == 19.6
    return pd_


HERE = {"op": "pc", "sub": "X1", "lat": 53.0, "lon": -1.0, "pc": "ZZ9 9ZZ"}


def test_better_place_specialists_and_small_numbers():
    a = run_page([{"steps": [HERE, {"op": "copy"}]}], made_up())[0]
    h, rows = a["html"], plist(a["html"])
    assert '<h2 class="ans" id="ansH">Your local trust, Alpha Hospitals, is about average.</h2>' in h
    assert '<p class="ans g">Beta &amp; District, 3 miles away, is much better than average.</p>' in h
    assert "<b>Beta &amp; District</b> - best near you</p>" in h and 'style="width:17%"></i><span>4</span>' in h and "<span>19</span>" in h and "<span>20</span>" in h
    assert "3.9% of 1,000 MRI scan waits at Beta &amp; District NHS Trust; 19.0% of 500 MRI scan waits at The Alpha Hospitals NHS Foundation Trust; 19.6% of 374,417 across England." in h
    assert [n for n in ("Beta &amp; District NHS Trust", "The Alpha Hospitals", "Small Clinic", "Nofigure NHS Trust") if n in rows] == \
        ["Beta &amp; District NHS Trust", "The Alpha Hospitals", "Small Clinic", "Nofigure NHS Trust"]
    assert rows.index("Beta &amp; District NHS Trust") < rows.index("The Alpha Hospitals") < rows.index("Small Clinic") < rows.index("Nofigure NHS Trust")
    assert "Gamma" not in rows and rows.count('class="rt') == 2                          # the specialist is out; small numbers and no figure aren't rated
    small = rows[rows.index("Small Clinic"):].split("</li>")[0]
    assert "Small numbers: fewer than 150 waits, so not rated" in small and "1 in 100 had waited 6 weeks or more (1.0%)" in small and "strip" not in small
    assert "Not available. Too few waits to give a fair figure." in rows[rows.index("Nofigure"):]
    assert "<summary>1 specialist hospital trust nearby, not rated above</summary>" in h
    spec = h[h.index("1 specialist hospital trust nearby"):]
    assert "Draft - awaiting clinical review" in spec and "You would normally only have a scan there if you are already under their care." in spec
    assert "<b>Gamma Cancer Centre NHS Foundation Trust</b> (cancer care) - 1 mile - 1 in 100 had waited 6 weeks or more (0.9%)" in spec
    assert "- Beta & District NHS Trust (best near me, 3 miles away): 4 in 100 (3.9% of 1,000 waits). Much better compared with England" in a["copy"]
    assert "Gamma" not in a["copy"]
    # the same rating as the local trust, but lower by at least FEWER_GAP: named with the two figures, not a rating word
    b = run_page([{"steps": [HERE]}], made_up((1000, 180, 18.0)))[0]["html"]
    assert '<p class="ans g">Beta &amp; District, 3 miles away, has fewer long waits: 18 in 100 against 19.</p>' in b
    # lower by less than FEWER_GAP: not named, and no "best near you" bar
    c = run_page([{"steps": [HERE]}], made_up((1000, 185, 18.5)))[0]["html"]
    assert '<p class="ans g">Nowhere near you is clearly better.</p>' in c and "best near you" not in c and c.count('class="cb"') == 2
    # a specialist is never the better place, however low its figure
    d = made_up((1000, 185, 18.5)); d["scans"]["mri"]["w"]["ZC"] = [3000, 3, 0.1]
    assert "Nowhere near you is clearly better." in run_page([{"steps": [HERE]}], d)[0]["html"]


def test_confirming_and_choosing_a_trust():
    yes, no, chose, back = run_page([
        {"steps": [HERE, {"op": "out", "act": "yes"}]},
        {"steps": [HERE, {"op": "out", "act": "no"}]},
        {"steps": [HERE, {"op": "out", "act": "no"}, {"op": "edit", "d": {"code": "ZB"}}]},
        {"steps": [HERE, {"op": "out", "act": "no"}, {"op": "edit", "d": {"code": "ZB"}}, {"op": "out", "act": "auto"}]}], made_up())
    assert "Showing Alpha Hospitals, as you confirmed." in yes["html"] and "Is that where" not in yes["html"]
    assert [t for t, _ in yes["events"]] == ["lookup", "results"]                         # the tap isn't counted while COUNT_TRUST_CONFIRM is off
    assert 'id="enm"' in no["edit"] and no["editHidden"] is False and 'data-k="trust" aria-expanded="true"' in no["chips"]
    h = chose["html"]
    assert '<h2 class="ans" id="ansH">Your trust, Beta &amp; District, is much better than average.</h2>' in h and "You chose Beta &amp; District." in h
    assert "Trust: Beta &amp; District" in chose["chips"] and chose["editHidden"] is True
    assert plist(h).count("<li") == plist(yes["html"]).count("<li")                       # the list of places is the same
    assert '<p class="lab">Your trust</p>' in plist(h) and "Alpha Hospitals, 3 miles away" not in h
    assert "ZB" not in json.dumps(chose["events"]) and "Beta" not in json.dumps(chose["events"])
    assert "Your local trust, Alpha Hospitals, is about average." in back["html"] and "Local trust: Alpha Hospitals" in back["chips"]
    try:                                                                                  # switched on, the tap is counted, and never which trust
        sp.COUNT_TRUST_CONFIRM = True
        d = made_up(); d["count_confirm"] = True
        ev = run_page([{"steps": [HERE, {"op": "out", "act": "yes"}]}], d)[0]["events"]
        assert ev[-1] == ["trust-confirmed", {"scan": "mri"}]
    finally:
        sp.COUNT_TRUST_CONFIRM = False


def test_chips_change_the_results_in_place():
    got = run_page([
        {"steps": [{"op": "stage", "v": "waiting"}, HERE]},
        {"steps": [{"op": "stage", "v": "interested"}, HERE]},
        {"steps": [HERE, {"op": "chip", "k": "stage"}, {"op": "edit", "d": {"k": "setstage", "v": "not-referred"}}]},
        {"steps": [HERE, {"op": "chip", "k": "scan"}, {"op": "edit", "d": {"k": "setscan", "v": "ct"}}]},
        {"steps": [HERE, {"op": "chip", "k": "pc"}, {"op": "edit", "d": {"k": "pcgo"}, "pc": "YY1 1YY", "sub": "X1", "lat": 53.05, "lon": -1.0}]},
        {"steps": [HERE, {"op": "chip", "k": "pc"}, {"op": "edit", "d": {"k": "pcgo"}, "pc": "CF10 1AA", "ans": {"result": "outside-england", "country": "Wales"}}]},
        {"steps": [HERE, {"op": "chip", "k": "pc"}]}], made_up())
    waiting, interested, changed, ct, moved, wales, pc_open = got
    assert waiting["doHidden"] is False and waiting["doE"] == "Because you're waiting for a scan" and waiting["doEHidden"] is False
    assert waiting["events"][0] == ["lookup", {"result": "found", "scan": "mri", "how": "postcode", "stage": "waiting"}]
    assert "Waiting for a scan" in waiting["chips"] and "MRI scan" in waiting["chips"] and "Near ZZ9" in waiting["chips"] and "Local trust: Alpha Hospitals" in waiting["chips"]
    assert interested["doHidden"] is True and "Just interested" in interested["chips"]    # no "What you can do" for someone just looking
    assert changed["doE"] == "Because you're about to be referred" and changed["events"][-1] == ["choice", {"control": "stage", "value": "not-referred"}]
    assert "About you" in pc_open["chips"] and 'id="epc"' in pc_open["edit"] and 'data-k="pc" aria-expanded="true"' in pc_open["chips"]
    assert "CT scans near ZZ9" in ct["html"] and "CT scan " in ct["chips"] and ct["resHidden"] is False
    assert ct["events"][-2:] == [["choice", {"control": "scan", "value": "ct"}], ["results", {"count": ct["html"].count("<li"), "scan": "ct"}]]
    assert "MRI scans near YY1" in moved["html"] and "Near YY1" in moved["chips"] and moved["editHidden"] is True
    assert "under 1 mile away, is much better" in moved["html"]                           # the new place is beside Beta
    assert moved["events"][-2][1] == {"result": "found", "scan": "mri", "how": "postcode", "stage": "none"}
    assert wales["eErr"] == "That postcode is in Wales. Our figures cover NHS England only." and "MRI scans near ZZ9" in wales["html"]
    assert wales["events"][-1] == ["lookup", {"result": "outside-england", "scan": "mri", "how": "postcode", "stage": "none"}]
    for g in got:
        assert "YY1" not in json.dumps(g["events"]) and "ZZ9" not in json.dumps(g["events"]) and "CF10" not in json.dumps(g["events"])


def test_the_answer_for_a_search_by_name_a_tie_and_no_figure():
    d = made_up()
    named, spec, none_ = run_page([{"steps": [{"op": "trust", "code": "ZB"}, {"op": "copy"}]}, {"steps": [{"op": "trust", "code": "ZC"}]},
                                   {"steps": [{"op": "trust", "code": "ZN"}, {"op": "copy"}]}], d)
    h = named["html"]
    assert '<h2 class="ans" id="ansH">Your trust, Beta &amp; District, is much better than average.</h2>' in h and "MRI scans near Beta &amp; District" in h
    assert "We picked" not in h and "your area" not in h and "Nowhere near there is clearly better." in h
    assert "Trust: Beta &amp; District" in named["chips"] and "Use a postcode" in named["chips"]
    assert "- Beta & District NHS Trust (my trust): 4 in 100 (3.9% of 1,000 waits). Much better compared with England" in named["copy"]
    assert named["events"][0] == ["lookup", {"result": "found", "scan": "mri", "how": "trust", "stage": "none"}]
    # a specialist the visitor searched for is rated in the answer, and still kept out of the list
    assert "Your trust, Gamma Cancer Centre, is much better than average." in spec["html"] and "is a specialist trust (cancer care), so it is not in the list below." in spec["html"]
    assert "Gamma" not in plist(spec["html"])
    assert "<b>We don't have a fair figure for Nofigure.</b>" in none_["html"] and 'class="chart"' not in none_["html"]
    assert none_["copy"] == "" and none_["doHidden"] is True and none_["events"][0][1]["result"] == "no-fair-figure"
    # an area whose first two providers are level: not "where people from your area most often wait", the nearest leads instead
    d["scans"]["mri"]["tie"] = ["X1"]
    t = run_page([{"steps": [HERE]}], d)[0]["html"]
    assert "The nearest trust to you, Alpha Hospitals, is about average." in t and "We picked Alpha Hospitals because it is the nearest to you with a figure." in t
    assert "most often wait" not in t and '<p class="lab">The nearest to you</p>' in t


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
