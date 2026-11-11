"""Tests for the monthly report page (web/monthly_release_page.py): it renders for the approved August 2026 rehearsal,
and its words follow the data when things go the other way (list falls, year-long waits fall, no streak, tests improve),
so a new month can never inherit last month's phrasing.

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

F = json.loads((P / "out/monthly-release/2026-08/facts.json").read_text())
REL = json.loads((P / "data/releases/2026-08.json").read_text())


def text(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))


def test_august_renders_with_approved_words():
    words = json.loads((P / "out/monthly-release/2026-08/words.json").read_text())
    t = text(mrp.page(F, REL, "2026-08", True, words))
    assert "The waiting list grew in August, and year-long waits rose for a fifth month" in t
    assert "7.37m" in t and "113,300" in t and "24.7%" in t
    assert "This usually gets worse in August" in t


def test_default_words_follow_direction_when_things_improve():
    f = copy.deepcopy(F)
    L, O, T = f["list"], f["over_52"], f["tests"]
    L["now"], L["change"] = L["last"] - 20_000, -20_000
    f["series"]["waits_est"][-1] = L["now"]
    O["now"], O["change"], O["streak"], O["direction"] = O["last"] - 1_000, -1_000, 1, "down"
    O["streak_submitted_only"], O["direction_submitted_only"] = 1, "down"
    f["series"]["over_52_est"][-1] = O["now"]
    T["pct_now"] = T["pct_last"] - 1.0
    t = text(mrp.page(f, REL, "2026-08", True, {}))
    assert "The waiting list shrank in August, and year-long waits fell" in t
    assert "rose for a" not in t and "months in a row" not in t
    assert "about 20,000 fewer than in July" in t
    assert "Fewer waits for tests passed six weeks" in t
    assert "This usually gets worse" not in t


def test_both_widths_drawn():
    html = mrp.page(F, REL, "2026-08", True, {})
    assert html.count('class="cw"') == html.count('class="cn"') >= 8


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
