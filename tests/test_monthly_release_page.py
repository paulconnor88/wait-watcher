"""Tests for the monthly report page (web/monthly_release_page.py), rebuilt to Paul's brief of 12 Nov 2026: a neutral
title, three metric sections each with areas and trusts inside, a takeaway, then checks. The accuracy rules are tested
on September 2026's real figures, and the words are tested against made-up figures that go the other way, so a new
month can never inherit last month's phrasing.

    python3 tests/test_monthly_release_page.py
"""
import copy
import json
import re
import sys
from pathlib import Path

P = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(P / "web"))
import monthly_release_page as mrp  # noqa: E402

F = json.loads((P / "out/monthly-release/2026-09/facts.json").read_text())
REL = json.loads((P / "data/releases/2026-09.json").read_text())
WORDS = json.loads((P / "out/monthly-release/2026-09/words.json").read_text())


def text(html):
    html = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html, flags=re.S)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).replace("&#x27;", "'").replace("&quot;", '"').replace("&amp;", "&")


def prose(html):
    """The page's sentences only: no chart labels or tooltips."""
    return " ".join(text(m) for m in re.findall(r'<p class="(?:t|caveat|by)"[^>]*>(.*?)</p>', html, re.S))


SEPT = mrp.page(F, REL, "2026-09", True, WORDS)


def test_structure_and_neutral_title():
    t = text(SEPT)
    assert "<h1>September 2026 waiting times</h1>" in SEPT
    assert "These figures, for September 2026, were released on 12 November 2026." in t
    order = [SEPT.index(f'id="{i}"') for i in ("summary", "list", "pct18", "long", "takeaway", "checks")]
    assert order == sorted(order)
    for sec in ("list", "pct18", "long"):   # each metric carries its own areas and trusts
        part = SEPT.split(f'id="{sec}"')[1].split('<section')[0]
        assert "By area" in part and "By hospital" in part
        assert part.index("<figure") < part.index('<p class="t">')         # the chart leads
    assert "tests-over-six" not in SEPT and "Tests over six weeks" not in SEPT


def test_accuracy_rules():
    p = prose(SEPT)
    t = text(SEPT)                     # the missing-trusts detail sits in its dropdown, under the chart
    assert "rather than rising by 5,766" in t and "fell by 83,840" in t
    assert "89,606 difference" in t and "Nottingham University Hospitals" in t
    assert t.index('What the missing trusts do to this number') < t.index("Since 2012")
    assert "highest share since September 2021" in p
    assert ";" not in prose(SEPT) and ";" not in text(SEPT.split('class="dnote"')[1].split("</div>")[0])
    assert "35% lower than a year ago" in p and "36%" not in p          # 116,353 / 180,329 - 1 = -35.5%
    assert mrp.STANDARD_QUOTE[1:] in text(SEPT)          # quoted mid-sentence, so lower-case "the"
    assert "isn't the share of people treated within 18 weeks" in p
    for banned in ("most improved", "best performing", "worst", "because of", "due to", "we don't know why"):
        assert banned not in p.lower(), banned
    assert "More waits were under 18 weeks" not in SEPT                # the share rose; the count didn't
    for name in ("Torbay and South Devon", "Sheffield Teaching Hospitals", "University Hospitals Plymouth",
                 "Northampton General", "Lancashire and South Cumbria", "Nottingham University Hospitals"):
        assert name in text(SEPT), name


def test_recording_change_marked_in_chart_and_lead():
    lead = prose(SEPT.split('id="list"')[1].split('id="trusts-waits"')[0])
    assert "aren't patients moving" in lead and "St George's" in lead and "paperwork" not in SEPT
    assert "were recorded under South West London in August and under other areas in September" in lead
    assert "South West London *" in SEPT and 'fill="#FFFDF8" stroke=' in SEPT


def test_copy_links_and_audit_kept():
    ids = re.findall(r'<figure id="([^"]+)"', SEPT)
    copies = re.findall(r'data-copy="([^"]+)"', SEPT)
    assert set(ids) <= set(copies) and "summary" in copies and len(ids) == len(set(ids)) >= 9
    for keep in ('id="checks"', "Sources and definitions", "Who isn't compared", "Open Government Licence",
                 "Independent. Not affiliated with or endorsed by the NHS.", "<b>Draft.</b>", 'id="sharebar"'):
        assert keep in SEPT, keep


def test_default_words_follow_direction():
    f = copy.deepcopy(F)
    L, O, P18 = f["list"], f["over_52"], f["pct18"]
    L["now"], L["change"], L["submitted_only_change"] = L["last"] - 20_000, -20_000, -30_000
    O["now"], O["change"], O["streak"], O["direction"] = O["last"] - 1_000, -1_000, 1, "down"
    O["streak_submitted_only"], O["direction_submitted_only"] = 1, "down"
    P18["now"], P18["change_points"] = P18["last"] - 0.5, -0.5
    f["areas"]["recoding"] = []
    t = prose(mrp.page(f, REL, "2026-09", True, {"sections": ["list", "pct18", "long"]}))
    h = mrp.page(f, REL, "2026-09", True, {})
    assert "The list got shorter" in h and "A smaller share of waits were under 18 weeks" in h and "Year-long waits fell" in h
    assert "green because it is better than August" in h
    assert "about 20,000 fewer than in August" in t and "rather than falling by 20,000" in text(h)
    assert "month in a row" not in t and "paperwork" not in t


def test_both_widths_and_august_still_builds():
    assert SEPT.count('class="cw"') == SEPT.count('class="cn"') >= 9
    fa = json.loads((P / "out/monthly-release/2026-08/facts.json").read_text())
    ra = json.loads((P / "data/releases/2026-08.json").read_text())
    aug = mrp.page(fa, ra, "2026-08", True, {})
    assert "<h1>August 2026 waiting times</h1>" in aug and "7.37 million waits" in text(aug)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
