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
            sv(type="choice", control="stage", value="results"), sv(type="choice", control="scan", value="mri"),
            sv(type="lookup", result="found", scan="mri", stage="scan"), sv(type="lookup", result="service-down", scan="mri", stage="none"),
            sv(type="results", count=9, scan="mri", stage="referral"), sv(type="results", count=0, scan="mri", stage="treatment"),
            sv(type="gp-seen"), sv(type="feedback", action="yes"), sv(type="feedback", action="tell-us-more"), sv(type="link-copied")]
    assert validate(good) == [None] * len(good)
    bad = [sv(type="lookup", result="found", scan="mri", stage="scan", postcode="LN1 3AA"),   # never the postcode
           sv(type="lookup", result="found", scan="mri", stage="scan", sub="71E"),             # nor the place
           sv(type="results", count=9, scan="mri", stage="scan", provider="RWD"),             # nor who was listed
           sv(type="results", count=2.5, scan="mri", stage="scan"), sv(type="results", count=99, scan="mri", stage="scan"),
           sv(type="lookup", result="found", scan="ct", stage="scan"),                         # one scan at launch
           sv(type="choice", control="stage", value="ln13aa"), sv(type="feedback", action="LN1 3AA"),
           sv(type="feedback", action="yes", comment="it was great"),                          # no free text
           sv(type="area-view", how="postcode")]
    assert all(validate(bad)), validate(bad)
    import tool_pages
    assert {"scan", "stage", "count"} <= set(tool_pages.EVENT_FIELDS)


def test_scan_waits_page_sends_no_place():
    """The page's script never puts the postcode, the lookup's answer or a provider in an event."""
    import scan_pages
    for call in re.findall(r'emit\("([a-z-]+)"(?:,(\{[^}]*\}))?\)', scan_pages.JS):
        assert not re.search(r"raw|place|\.sub|\.lat|\.lon|\.c\b|name", call[1]), call
    assert "near:true" in scan_pages.JS and "localStorage" not in scan_pages.JS and "sessionStorage" not in scan_pages.JS


def test_scan_waits_report():
    import report, page
    subs = [{"created_at": "2026-11-13T08:00:00Z", "data": {"type": "page-view", "page": "scan-waits", "arrival": "direct", "first": "true"}},
            {"created_at": "2026-11-13T08:00:10Z", "data": {"type": "choice", "page": "scan-waits", "control": "stage", "value": "scan"}},
            {"created_at": "2026-11-13T08:00:20Z", "data": {"type": "lookup", "page": "scan-waits", "result": "found", "scan": "mri", "stage": "scan"}},
            {"created_at": "2026-11-13T08:00:21Z", "data": {"type": "results", "page": "scan-waits", "count": "9", "scan": "mri", "stage": "scan"}},
            {"created_at": "2026-11-13T08:00:40Z", "data": {"type": "gp-seen", "page": "scan-waits"}},
            {"created_at": "2026-11-13T08:01:00Z", "data": {"type": "feedback", "page": "scan-waits", "action": "yes"}},
            {"created_at": "2026-11-13T08:01:10Z", "data": {"type": "link-copied", "page": "scan-waits"}}]
    s = report.summarise([report.clean(x) for x in subs])
    S = s["scan_waits"]
    assert S["page_views"] == 1 and S["first_page_of_visit"] == 1 and S["stage_chosen"] == {"scan": 1} and S["scan_chosen"] == {"mri": 1}
    assert S["lookup_results"] == {"found": 1} and S["results_shown"] == 1 and S["providers_listed"] == {"9": 1}
    assert S["gp_block_seen"] == 1 and S["feedback"] == {"yes": 1} and S["link_copied"] == 1
    assert s["lottery"]["lookups"] == 0 and s["lottery"]["link_copied"] == 0     # the scan page's aren't the lottery's
    assert "Scan waits" in page.render(s)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
