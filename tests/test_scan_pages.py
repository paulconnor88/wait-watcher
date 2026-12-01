"""Tests for /scan-waits/ version 2 (web/scan_pages.py): the "in 10" rule, in Python and in the page's own script;
the switches' defaults; what the built page says and doesn't say; and the postcode function's answer for a postcode
outside England.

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


def test_in10_is_the_same_in_the_page_script():
    """Every percentage from 0.0 to 100.0: the script's in10() and lab() give what Python's do."""
    fn = re.search(r"function in10\(p\)\{.*?\}\nfunction lab\(p,cap\)\{.*?\}", sp.JS, re.S).group(0)
    got = node(fn + ";const o=[];for(let t=0;t<=1000;t++)o.push([in10(t/10),lab(t/10,true)]);console.log(JSON.stringify(o))")
    for t, (n, words) in enumerate(got):
        assert n == sp.in10(t / 10) and words == sp.in10_words(t / 10, True), (t / 10, n, words)


def test_switches_default_off():
    assert sp.CLINICAL_COPY_APPROVED is False and sp.SHOW_PRIVATE_PROVIDER is False and sp.FEEDBACK_FORM_URL == ""
    assert len(sp.launch_blockers("2026-09")) >= 2


def built():
    return sp.page(sp.load(), "https://example.org", today=date(2026, 11, 18))


def test_page_as_built():
    h, ds = built(), sp.load()
    text = re.sub(r"<script.*?</script>|<style.*?</style>", "", h, flags=re.S)
    assert '<meta name="robots" content="noindex, nofollow">' in h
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
