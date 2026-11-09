"""Tests for the release page's three sentences: the rules in kitchen/release.py (headlines_block) and the words in
web/release_pages.py (three_sentences). Made-up figures, so every case is covered whatever the month's data says.

    PYTHONPATH=.venv/lib/python3.9/site-packages python3 tests/test_release_sentences.py
"""
import sys
from pathlib import Path

P = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(P / "kitchen"))
sys.path.insert(0, str(P / "web"))
import release  # noqa: E402
from release_pages import three_sentences  # noqa: E402

META = {"data_month_label": "August 2026", "last_month_label": "July 2026"}


def series(months=26):
    return [release.month_add("2026-08", -i) for i in range(months - 1, -1, -1)]


def ctx_with(cards_by_month):
    s = sorted(cards_by_month)
    return {"series": s, "months": {"now": s[-1], "last_month": s[-2], "year_ago": release.month_add(s[-1], -12)}}


def steady(now_overrides=None, last_overrides=None, ago_overrides=None, wobble=None):
    """Four card measures, each moving by a fixed small step a month (the usual wobble), with the release month,
    last month and a year ago overridable."""
    base = {"waits_headline": 7_400_000, "pct_under_18": 60.0, "over_52": 190_000, "tests_pct_over_6": 24.0}
    step = wobble or {"waits_headline": 10_000, "pct_under_18": 0.3, "over_52": 2_000, "tests_pct_over_6": 0.4}
    cards = {}
    for i, m in enumerate(series()):
        sign = 1 if i % 2 else -1   # zig-zag, so the usual monthly change is about one step
        cards[m] = {k: base[k] + sign * step[k] for k in base}
    s = series()
    for which, over in ((s[-1], now_overrides), (s[-2], last_overrides), (release.month_add(s[-1], -12), ago_overrides)):
        if over:
            cards[which].update(over)
    return cards


def run(cards):
    h = release.headlines_block(ctx_with(cards), cards)
    return h, three_sentences(h, META)


def test_largest_year_change_first_then_other_way():
    cards = steady(now_overrides={"over_52": 110_000, "pct_under_18": 65.2},
                   last_overrides={"over_52": 110_000 - 1_000, "pct_under_18": 65.2 + 0.1},
                   ago_overrides={"over_52": 188_000, "pct_under_18": 61.0})
    h, s = run(cards)
    assert h["sentence_1"] == "over_52", h
    assert h["sentence_2"] == "pct_under_18" and h["sentence_2_rule"] == "moved the other way", h
    assert s[0] == "There were 110,000 waits of more than a year in August 2026, 41.5% fewer than a year earlier.", s[0]
    assert s[1] == ("65.2% of waits were under 18 weeks in August 2026, up 4.2 points on a year earlier. "
                    "The standard is 92%."), s[1]


def test_next_largest_when_nothing_moved_the_other_way():
    cards = steady(now_overrides={"over_52": 100_000, "pct_under_18": 50.0, "waits_headline": 7_000_000,
                                  "tests_pct_over_6": 20.0},
                   ago_overrides={"over_52": 200_000, "pct_under_18": 60.0, "waits_headline": 7_100_000,
                                  "tests_pct_over_6": 21.0})
    h, s = run(cards)
    assert h["sentence_1"] == "over_52" and h["sentence_2"] == "pct_under_18", h
    assert h["sentence_2_rule"].startswith("next largest"), h
    assert "down 10.0 points" in s[1], s[1]


def test_little_changed():
    cards = steady()
    s0 = series()
    # last month to this month: smaller than the usual zig-zag for every measure
    for k in cards[s0[-1]]:
        cards[s0[-1]][k] = cards[s0[-2]][k] * 1.0001
    h, s = run(cards)
    assert h["little_changed"] and h["sentence_3"] is None, h["month_on_month"]
    assert s[2] == "Little changed between July 2026 and August 2026.", s[2]


def test_month_on_month_rise():
    cards = steady()
    s0 = series()
    cards[s0[-1]]["over_52"] = cards[s0[-2]]["over_52"] + 20_000   # ten times the usual step
    h, s = run(cards)
    assert h["sentence_3"] == "over_52", h["month_on_month"]
    assert s[2].startswith("Compared with July 2026, waits of more than a year rose by 20,000 ("), s[2]


def test_share_fall_month_on_month():
    cards = steady()
    s0 = series()
    cards[s0[-1]]["pct_under_18"] = cards[s0[-2]]["pct_under_18"] - 3.0
    h, s = run(cards)
    assert h["sentence_3"] == "pct_under_18", h["month_on_month"]
    assert s[2] == "Compared with July 2026, the share of waits under 18 weeks fell by 3.0 points.", s[2]


def test_august_2026_file():
    import json
    d = json.loads((P / "data/releases/2026-08.json").read_text())
    s = three_sentences(d["headlines"], d["meta"])
    assert s == ["There were 109,936 waits of more than a year in August 2026, 41.7% fewer than a year earlier.",
                 "65.2% of waits were under 18 weeks in August 2026, up 4.2 points on a year earlier. The standard is 92%.",
                 "Little changed between July 2026 and August 2026."], s


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print(f"  pass  {t.__name__}")
    print(f"{len(tests)} of {len(tests)} passed")
