"""Tests for the event log (web/netlify/functions/event-log.mjs) and the private report (web/analytics/report.py):
/monthly-release/ events validate, anything outside the "monthly-release" allow-list is refused, the page sends only
values the allow-list accepts, the static form carries every field, and the report keeps counts, never free text.

    /usr/bin/python3 tests/test_event_log.py      (needs node)
"""
import json
import re
import subprocess
import sys
from pathlib import Path

P = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(P / "web"))
sys.path.insert(0, str(P / "web" / "analytics"))
FN = P / "web/netlify/functions/event-log.mjs"

BASE = {"page": "monthly-release", "area": "none", "release": "2026-09", "via": None, "arrival": "direct",
        "ts": "2026-11-12T09:30:00.000Z"}


def validate(events):
    """Each event through the function's own validate(), in node; None means accepted."""
    js = (f"import {{ validate }} from {json.dumps(FN.as_uri())};"
          "let s='';process.stdin.on('data',d=>s+=d).on('end',()=>console.log(JSON.stringify(JSON.parse(s).map(validate))));")
    r = subprocess.run(["node", "--input-type=module", "-e", js], input=json.dumps(events), capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def ev(**kw):
    return {**BASE, **{k.rstrip("_"): v for k, v in kw.items()}}   # from_ -> from


def test_monthly_release_events_validate():
    good = [ev(type="page-view", first=True), ev(type="page-view"),
            ev(type="page-view", first=True, arrival="post", via="linkedin-monthly"),
            ev(type="page-view", first=True, arrival="shared-link", via="share"),
            ev(type="switch", control="area-measure", value="over_52"),
            ev(type="switch", control="area-measure", value="tests_pct_over_6"),
            ev(type="notes-open", section="waits-over-a-year"),
            ev(type="notes-open", section="sources-and-definitions"),
            ev(type="follow-click", channel="linkedin"),
            ev(type="copy", action="link", from_="bar"), ev(type="copy", action="link", from_="end"),
            ev(type="copy", action="chart-link", from_="chart", chart="trend-waits"),
            ev(type="copy", action="summary-link", from_="summary"),
            ev(type="download", action="pdf", from_="bar"), ev(type="download", action="pdf", from_="end")]
    assert validate(good) == [None] * len(good)


def test_monthly_release_refuses_what_isnt_listed():
    bad = [ev(type="lookup", result="found"),                         # not a monthly-release type
           ev(type="copy", action="link"),
           ev(type="switch", control="moved", value="waits"),          # the release page's control, not this one's
           ev(type="switch", control="area-measure", value="anything"),
           ev(type="notes-open", section="Has Capitals"),
           ev(type="notes-open"),                                      # missing section
           ev(type="page-view", first=True, area="north-east-london"),
           ev(type="page-view", release="September"),
           ev(type="page-view", question="what about my hospital"),   # free text never allowed here
           ev(type="page-view", id="abc123"),                         # no identifiers
           ev(type="notes-open", section="sw1a1aa"),                     # a postcode
           ev(type="follow-click", channel="x"),
           ev(type="copy", action="sentences", from_="bar"),          # the release page's copy, not this one's
           ev(type="copy", action="link"),                            # missing where it was clicked
           ev(type="download", action="png", from_="bar"),
           ev(type="copy", action="chart-link", from_="chart", chart="Has Capitals"),
           ev(type="copy", action="chart-link", from_="header"),
           ev(type="download", action="pdf", from_="header")]
    out = validate(bad)
    assert all(out), list(zip([b["type"] for b in bad], out))


def test_other_families_unchanged():
    out = validate([{"type": "page-view", "page": "home", "area": "none", "via": None, "arrival": "direct", "ts": BASE["ts"], "first": True},
                    {**BASE, "page": "release", "type": "switch", "control": "moved", "value": "waits"},
                    {**BASE, "page": "release", "type": "notes-open", "section": "x"}])
    assert out[0] is None and out[1] is None and out[2]


def test_page_sends_only_allowed_values():
    import monthly_release_page as mrp
    F = json.loads((P / "out/monthly-release/2026-08/facts.json").read_text())
    rel = json.loads((P / "data/releases/2026-08.json").read_text())
    html = mrp.page(F, rel, "2026-08", True, {})
    assert '<script src="/assets/track.js" defer></script>' in html
    body = re.search(r"<body ([^>]*)>", html).group(1)
    assert 'data-page="monthly-release"' in body and 'data-area="none"' in body and 'data-release="2026-08"' in body
    assert "linkedin-monthly" in body and "linkedin-repost" in body
    events = [ev(type="switch", control="area-measure", value=v) for v in re.findall(r'data-v="([^"]+)"', html)]
    events += [ev(type="notes-open", section=s) for s in set(re.findall(r'data-n="([^"]+)"', html))]
    events += [ev(type={"link": "copy", "pdf": "download"}[k], action=k, from_=w)
               for k, w in re.findall(r'data-share="(\w+)" data-from="(\w+)"', html)]
    copies = re.findall(r'data-copy="([^"]+)"', html)
    assert "summary" in copies and len(copies) >= 7
    events += [ev(type="copy", action="summary-link", from_="summary") if c == "summary" else
               ev(type="copy", action="chart-link", from_="chart", chart=c) for c in copies]
    assert len(events) >= 10 and validate(events) == [None] * len(events)


def test_share_bar_and_pdf_variant():
    import monthly_release_page as mrp
    F = json.loads((P / "out/monthly-release/2026-08/facts.json").read_text())
    rel = json.loads((P / "data/releases/2026-08.json").read_text())
    html = mrp.page(F, rel, "2026-08", True, {})
    assert 'id="sharebar"' in html and 'id="endshare"' in html and " hidden>" in html.split('id="sharebar"')[1][:200]
    assert html.count('href="the-waiting-times-2026-08.pdf" download') == 2
    assert html.count('data-share="link"') == 2
    no_pdf = mrp.page(F, rel, "2026-08", True, {}, pdf_link=False)
    assert ".pdf" not in no_pdf and no_pdf.count('data-share="link"') == 2
    pdf = mrp.page(F, rel, "2026-08", True, {}, for_pdf=True)
    assert "track.js" not in pdf and "<script>" not in pdf and 'id="sharebar"' not in pdf and 'data-share' not in pdf
    assert '<details class="notes"' not in pdf and pdf.count("<details open") >= 3
    assert "thewaitingtimes.co.uk/monthly-release" in pdf and "data-copy" in pdf  # copy buttons are hidden in print


def test_form_fields_match_function():
    import tool_pages
    fields = re.findall(r'"(\w+)"', re.search(r"export const FIELDS = \[(.*?)\];", FN.read_text(), re.S).group(1))
    assert "section" in fields and tool_pages.EVENT_FIELDS == fields
    for f in fields:
        assert f'name="{f}"' in tool_pages.EVENT_FORM


def test_me_flag_silences_both_senders():
    for f in ("web/assets/track.js", "web/assets/explorer.js"):
        js = (P / f).read_text()
        assert 'localStorage.setItem("twt.me", "1")' in js and "if (quiet) return;" in js, f


def test_report_counts_without_free_text():
    if not (P / "web/analytics/report.py").exists():
        print("  (skipped: web/analytics isn't on this branch)")
        return
    import report
    subs = [
        {"created_at": "2026-11-12T08:00:00Z", "data": {"type": "page-view", "page": "monthly-release", "release": "2026-09",
                                                        "arrival": "post", "via": "linkedin-monthly", "first": "true", "ip": "1.2.3.4", "user_agent": "node"}},
        {"created_at": "2026-11-12T08:01:00Z", "data": {"type": "switch", "page": "monthly-release", "control": "area-measure", "value": "over_52", "arrival": "post"}},
        {"created_at": "2026-11-12T08:02:00Z", "data": {"type": "notes-open", "page": "monthly-release", "section": "waits-over-a-year"}},
        {"created_at": "2026-11-12T08:03:00Z", "data": {"type": "download", "page": "monthly-release", "action": "pdf", "from": "bar"}},
        {"created_at": "2026-11-12T08:04:00Z", "data": {"type": "copy", "page": "monthly-release", "action": "link", "from": "end"}},
        {"created_at": "2026-11-12T09:00:00Z", "data": {"type": "page-view", "page": "home", "arrival": "shared-link", "via": "share", "first": "true"}},
        {"created_at": "2026-11-12T09:01:00Z", "data": {"type": "area-view", "page": "postcode-lottery", "area": "kent", "how": "postcode", "arrival": "shared-link"}},
        {"created_at": "2026-11-12T09:01:00Z", "data": {"type": "lookup", "page": "postcode-lottery", "result": "found", "arrival": "shared-link"}},
        {"created_at": "2026-11-12T10:00:00Z", "data": {"type": "miss", "page": "explore", "picker": "area", "question": "SECRET QUESTION TEXT"}},
        {"created_at": "2026-11-12T10:01:00Z", "data": {"type": "pulse", "page": "explore", "expected": "off", "comment": "SECRET COMMENT"}},
    ]
    events = [report.clean(s) for s in subs]
    assert not any(k in e for e in events for k in ("question", "comment", "ip", "user_agent", "referrer"))
    s = report.summarise(events)
    dump = json.dumps(s)
    assert "SECRET" not in dump and "1.2.3.4" not in dump
    assert s["visits"]["total"] == 2
    assert s["arrival"]["visits"] == {"post": 1, "shared-link": 1}
    assert s["arrival"]["shared_link_per_100_visits"] == 50.0 and s["arrival"]["post_tags"] == {"linkedin-monthly": 1}
    assert s["monthly_release"] == {"page_views": 1, "by_month": {"2026-09": 1}, "tab_switches": {"over_52": 1},
                                    "notes_opens": {"waits-over-a-year": 1}, "copy_link": {"end": 1}, "download_pdf": {"bar": 1},
                                    "per_100_views": {"copy_link": 100.0, "download_pdf": 100.0},
                                    "arrivals": {"linkedin-monthly": 1}, "copies_by_kind": {"link": 1}, "charts_copied": {}}
    assert s["lottery"]["lookup_results"] == {"found": 1} and s["lottery"]["area_views_how"] == {"postcode": 1}
    assert s["explore"]["misses"] == 1 and s["explore"]["pulse_with_comment"] == 1
    import page
    html = page.render(s)
    assert "SECRET" not in html and "<title>" in html


SCAN_BASE = {"page": "scan-waits", "area": "none", "via": None, "arrival": "direct", "ts": "2026-11-13T09:30:00.000Z"}


def test_scan_waits_events():
    sv = lambda **kw: {**SCAN_BASE, **kw}
    good = [sv(type="page-view", first=True), sv(type="page-view", arrival="shared-link", via="share"),
            sv(type="search-seen"), sv(type="choice", control="scan", value="ct"),
            sv(type="choice", control="stage", value="interested"),
            sv(type="lookup", result="found", scan="mri", how="postcode", stage="none"), sv(type="lookup", result="found", scan="ultrasound", how="trust", stage="waiting"),
            sv(type="lookup", result="no-fair-figure", scan="ct", how="postcode", stage="not-referred"), sv(type="lookup", result="outside-england", scan="mri", how="postcode", stage="someone-else"),
            sv(type="lookup", result="not-recognised", scan="mri", how="postcode", stage="interested"), sv(type="lookup", result="service-down", scan="mri", how="postcode", stage="none"),
            sv(type="trust-confirmed", scan="ct"),
            sv(type="results", count=9, scan="mri"), sv(type="show-more", scan="ct"), sv(type="scan-help"),
            sv(type="summary-copied", scan="mri"), sv(type="notes-open"),
            sv(type="feedback", useful="yes", private="none"), sv(type="feedback", useful="none", private="cannot-afford"),
            sv(type="tell-us-more"), sv(type="private-shown"), sv(type="private-link")]
    assert validate(good) == [None] * len(good), validate(good)
    bad = [sv(type="lookup", result="found", scan="mri", how="postcode", stage="none", postcode="LN1 3AA"),   # never the postcode
           sv(type="lookup", result="found", scan="mri", how="postcode", stage="none", sub="71E"),             # nor the place
           sv(type="lookup", result="outside-england", scan="mri", how="postcode", stage="none", country="Wales"),   # nor the country
           sv(type="lookup", result="found", scan="mri", how="trust", stage="none", code="RR8"),               # nor the trust searched for
           sv(type="lookup", result="found", scan="mri", how="postcode"),                                      # the stage answer, even if "none"
           sv(type="lookup", result="found", scan="mri", how="postcode", stage="results"),                     # version 2's answer, gone
           sv(type="trust-confirmed", scan="mri", code="RR8"), sv(type="choice", control="trust", value="RR8"),   # never which trust
           sv(type="results", count=9, scan="mri", provider="RWD"),                              # nor who was listed
           sv(type="results", count=2.5, scan="mri"), sv(type="results", count=99, scan="mri"),
           sv(type="lookup", result="found", scan="dexa", how="postcode", stage="none"),                       # only the three scans offered
           sv(type="choice", control="scan", value="ln13aa"), sv(type="feedback", useful="LN1 3AA", private="none"),
           sv(type="feedback", useful="yes", private="no", comment="it was great"),              # no free text
           sv(type="feedback", useful="yes", stage="waiting", private="no"),                     # version 2 and 3's third answer, gone
           sv(type="feedback", useful="yes"),                                                    # both answers, as counts
           sv(type="gp-seen"), sv(type="link-copied"),                                           # version 1's, gone
           sv(type="area-view", how="postcode")]
    assert all(validate(bad)), validate(bad)
    import tool_pages
    assert {"scan", "stage", "count", "useful", "private"} <= set(tool_pages.EVENT_FIELDS)


def test_scan_waits_page_sends_no_place():
    """The page's script never puts the postcode, the lookup's answer, a trust or a provider in an event, every event
    it sends is one the function accepts, and the only thing it keeps in the browser is the seen-once flag."""
    import scan_pages
    calls = re.findall(r'emit\("([a-z-]+)"(?:,(\{[^}]*\}))?\)', scan_pages.JS)
    assert len(calls) >= 13, calls
    for call in calls:
        assert not re.search(r"raw|place|\.sub|\.lat|\.lon|\.c\b|\.code|country|name|label", call[1]), call
    fn = FN.read_text()
    scan_family = fn[fn.index("const SCAN = {"):fn.index("const FAMILY")]
    for t, _ in calls:
        assert f'"{t}"' in scan_family, t
    assert "near:true" in scan_pages.JS and "localStorage" not in scan_pages.JS
    assert set(re.findall(r'sessionStorage\.\w+\("([^"]+)"', scan_pages.JS)) == {"twt.scanSeen"}


def test_scan_waits_report():
    import report, page
    d = lambda t, **kw: {"created_at": "2026-11-18T08:00:00Z", "data": {"type": t, "page": "scan-waits", **kw}}
    subs = [d("page-view", arrival="direct", first="true"), d("search-seen"), d("choice", control="scan", value="ct"),
            d("lookup", result="found", scan="ct", how="postcode", stage="waiting"), d("results", count="9", scan="ct"), d("show-more", scan="ct"),
            d("scan-help"), d("summary-copied", scan="ct"), d("notes-open"),
            d("feedback", useful="yes", private="none"), d("feedback", useful="none", private="maybe"), d("tell-us-more"),
            d("feedback", useful="no", stage="results", private="no"),   # a version 3 answer still in the log: all three counted
            d("feedback", action="yes")]                      # a version 1 answer still in the log: not counted as sent
    s = report.summarise([report.clean(x) for x in subs])
    S = s["scan_waits"]
    assert S["page_views"] == 1 and S["first_page_of_visit"] == 1 and "jump_tapped" not in S and S["search_card_seen"] == 1
    assert S["scan_chosen"] == {"ct": 1} and S["lookup_results"] == {"found": 1} and S["lookup_how"] == {"postcode": 1}
    assert S["results_shown"] == 1 and S["rows_listed"] == {"9": 1} and S["show_more"] == 1 and S["scan_help_opened"] == 1
    assert S["summary_copied"] == 1 and S["notes_opened"] == 1 and S["tell_us_more"] == 1
    assert S["feedback_sent"] == 2 and S["feedback_useful"] == {"yes": 1, "no": 1} and S["feedback_stage"] == {"waiting": 1, "results": 1}
    assert S["feedback_private"] == {"maybe": 1, "no": 1} and S["trust_confirmed"] == 0 and S["private_shown"] == 0 and S["private_link"] == 0
    assert s["lottery"]["lookups"] == 0     # the scan page's lookups aren't the lottery's
    html = page.render(s)
    assert "Scan waits" in html and "search card came into view" in html and "feedback sent" in html


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
