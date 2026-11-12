"""Monthly release: one image per headline, 1080x1350, house style.

Usage:  python out/monthly-release/draw.py --month 2026-08
Reads:  out/monthly-release/<month>/facts.json (from compute.py)
Writes: out/monthly-release/<month>/images/1-list.png, 2-year-long.png, 3-tests.png and alt-text.md

Every number on an image comes from facts.json. Style: skills/leo-infographic (tokens, Figtree,
sentence first, number underneath), wordmark and footer as out/the-whole-wait/draw.py.
"""
import argparse
import calendar
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(PROJECT, "skills", "leo-infographic", "scripts"))
from slides import plt, wordmark, R, B, PAPER, INK, INK2, INK3, LINE, CLAY, GREY, GREEN  # noqa: E402

BRAND = "The Waiting Times"
W, H, M = 1080, 1350, 80
PROBLEMS = []


def mon(m, short=False):
    y, mo = map(int, m.split("-"))
    return (calendar.month_abbr[mo] + f" {str(y)[2:]}") if short else calendar.month_name[mo]


def millions(n, dp=2):
    return f"{n / 1e6:.{dp}f} million"


def about_thousands(n):
    return f"{round(n, -3):,.0f}"


def hundreds(n):
    return f"{round(n, -2):,.0f}"


class Slide:
    def __init__(self):
        self.fig = plt.figure(figsize=(W / 100, H / 100), dpi=100)
        self.fig.patch.set_facecolor(PAPER)
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, W); self.ax.set_ylim(H, 0); self.ax.axis("off")
        self.foot_top = H

    def t(self, x, y, s, size, bold=False, color=INK, **kw):
        return self.ax.text(x, y, s, fontproperties=B if bold else R, fontsize=size, color=color, va="top", **kw)

    def width(self, s, size, bold=False):
        t = self.ax.text(0, 0, s, fontproperties=B if bold else R, fontsize=size)
        w = t.get_window_extent(self.fig.canvas.get_renderer()).width
        t.remove()
        return w

    def wrap(self, s, size, max_w=W - 2 * M, bold=False):
        lines, line = [], ""
        for word in s.split():
            trial = f"{line} {word}".strip()
            if line and self.width(trial, size, bold) > max_w:
                lines.append(line); line = word
            else:
                line = trial
        return "\n".join(lines + [line])

    def block(self, y, s, size, bold=False, color=INK, gap=1.25):
        s = self.wrap(s, size, bold=bold)
        self.t(M, y, s, size, bold, color, linespacing=gap)
        return y + size * gap * 1.39 * (s.count("\n") + 1)

    def footer(self, *paras, size=22):          # 22px: Paul's minimum, legible at phone size
        step = size * 1.62
        lines = [l for p in paras if p for l in self.wrap(p, size).split("\n")]
        bottom = H - 92
        top = bottom - step * len(lines)
        self.ax.plot([M, W - M], [top - 16, top - 16], color=LINE, lw=1)
        for i, l in enumerate(lines):
            self.ax.text(M, top + i * step + size * 1.1, l, fontproperties=R, fontsize=size, color=INK3, va="baseline")
        wordmark(self.ax, BRAND, y=H - 62, size=24)
        self.foot_top = top - 16

    def mark(self):
        """The share cards' only furniture: the wordmark, bottom left. No footer (Paul, 12 Nov 2026): sources and
        caveats go in the post's text and its first comment."""
        wordmark(self.ax, BRAND, y=H - 74, size=26)
        self.foot_top = H - 90

    def check_and_save(self, path, name):
        self.fig.canvas.draw()
        r = self.fig.canvas.get_renderer()
        boxes = []
        for t in self.ax.texts:
            if not t.get_text().strip():
                continue
            bb = t.get_window_extent(r)
            x0, y0, x1, y1 = bb.x0, H - bb.y1, bb.x1, H - bb.y0
            boxes.append((t.get_text(), (x0, y0, x1, y1)))
            if x0 < M - 2 or x1 > W - M + 2:
                PROBLEMS.append(f"{name}: '{t.get_text()[:30]}' past the margin")
            if y0 < self.foot_top < y1:
                PROBLEMS.append(f"{name}: '{t.get_text()[:30]}' crosses the footer line")
        for i, (a, (ax0, ay0, ax1, ay1)) in enumerate(boxes):
            for b, (bx0, by0, bx1, by1) in boxes[i + 1:]:
                if ax0 < bx1 - 1 and bx0 < ax1 - 1 and ay0 < by1 - 1 and by0 < ay1 - 1 and a != "." and b != ".":
                    PROBLEMS.append(f"{name}: '{a[:25]}' overlaps '{b[:25]}'")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.fig.savefig(path, facecolor=PAPER)
        plt.close(self.fig)


def delta_line(s, y, before, after, change, change_color):
    """'7.33 million → 7.37 million   +42,000' with the change in colour."""
    parts = ((before, INK2), ("  →  ", INK3), (after, INK), ("    ", INK), (change, change_color))
    size = 32
    while size > 22 and sum(s.width(p_, size, bold=p_ in (after, change)) for p_, _ in parts) > W - 2 * M:
        size -= 1                                   # shrink to fit rather than run past the margin
    x = M
    for part, color in parts:
        s.t(x, y, part, size, bold=part in (after, change), color=color)
        x += s.width(part, size, bold=part in (after, change))
    return y + size * 1.8


def level_line(s, y, level, change, change_color, size=32, gap="    "):
    """'September 7.38m    Up about 6,000 since August': the level, then the change in words, in colour."""
    while size > 22 and s.width(level + gap, size, bold=True) + s.width(change, size, bold=True) > W - 2 * M:
        size -= 1
    s.t(M, y, level, size, bold=True, color=INK)
    s.t(M + s.width(level + gap, size, bold=True), y, change, size, bold=True, color=change_color)
    return y + size * 1.8


def source_line(F):
    return f"Source: NHS England, Referral to Treatment waiting times, {F['month_label']}. Open Government Licence v3.0."


def missing_line(F):
    names = {"TORBAY AND SOUTH DEVON NHS FOUNDATION TRUST": "Torbay and South Devon",
             "SHEFFIELD TEACHING HOSPITALS NHS FOUNDATION TRUST": "Sheffield Teaching Hospitals",
             "UNIVERSITY HOSPITALS PLYMOUTH NHS TRUST": "University Hospitals Plymouth",
             "NORTHAMPTON GENERAL HOSPITAL NHS TRUST": "Northampton General"}
    hs = F["missing_hospitals"]
    listed = ", ".join(names.get(h["name"], h["name"].title()) for h in hs)
    return f"Includes NHS England's estimates for {({1: 'one', 2: 'two', 3: 'three', 4: 'four', 5: 'five', 6: 'six', 7: 'seven', 8: 'eight', 9: 'nine'}).get(len(hs), len(hs))} hospital trusts that sent no figures."


# ------------------------------------------------------------------------------------------------ 1. the list

def image_list(F, path, steady=False):
    L = F["list"]
    s = Slide()
    up = L["change"] > 0
    head = (f"The waiting list barely changed in {mon(F['month'])}." if steady else
            f"The waiting list {'grew' if up else 'shrank'} by about {about_thousands(abs(L['change']))} in {mon(F['month'])}.")
    y = s.block(100, head, 52, bold=True)
    y = s.block(y + 16, f"{millions(L['now'])} waits, for about {millions(L['people_est_now'])} people. "
                        f"Some people wait for more than one thing.", 28, color=INK2)
    y = level_line(s, y + 34, f"{mon(F['month'])} {L['now'] / 1e6:.2f}m",
                   f"{'Up' if up else 'Down'} about {about_thousands(abs(L['change']))} since {mon(F['last_month'])}",
                   CLAY if up else GREEN)

    # Line: the last 13 months. Axis starts at 7 million and says so.
    series = L["series_13"]
    months = list(series)
    vals = list(series.values())
    step = 250_000 if max(vals) - min(vals) > 300_000 else 100_000
    lo = (min(vals) // step) * step
    if min(vals) - lo < step * 0.3:      # keep the lowest point off the bottom line
        lo -= step
    hi = lo + step * max(2, -(-(max(vals) - lo) // step))
    top, bot = y + 80, y + 400
    x0, x1 = M + 70, W - M - 20
    sx = lambda i: x0 + i * (x1 - x0) / (len(months) - 1)
    sy = lambda v: bot - (v - lo) / (hi - lo) * (bot - top)
    for g in [lo + step * k for k in range(int((hi - lo) / step) + 1)]:
        s.ax.plot([x0 - 10, x1], [sy(g)] * 2, color=LINE, lw=1, zorder=1)
        s.t(M, sy(g) - 11, f"{g / 1e6:.2f}".rstrip("0").rstrip(".") + "m", 17, color=INK3)
    xs = [sx(i) for i in range(len(months))]
    ys = [sy(series[m]) for m in months]
    s.ax.plot(xs, ys, color=GREY, lw=3, zorder=2, solid_capstyle="round")
    s.ax.scatter(xs[:-1], ys[:-1], s=60, color=GREY, zorder=3)
    s.ax.scatter([xs[-1]], [ys[-1]], s=260, color=CLAY if up else GREEN, zorder=4, edgecolors=PAPER, linewidths=2)
    s.t(xs[-1], ys[-1] - 64, mon(F["month"]), 22, bold=True, color=CLAY if up else GREEN, ha="right")
    s.t(xs[-2], ys[-2] + 34, mon(F["last_month"]), 20, color=INK2, ha="center")
    for i in (0, len(months) // 2, len(months) - 1):
        s.t(xs[i], bot + 18, mon(months[i], short=True), 18, color=INK3,
            ha="left" if i == 0 else "right" if i == len(months) - 1 else "center")
    s.t(M, top - 52, f"Waits, last 13 months (axis starts at {lo / 1e6:g} million)", 18, color=INK3)

    seas = L["same_months_before"]
    rose = sum(r["rose"] for r in seas)
    since = seas[0]["year"]
    lg = F.get("series", {}).get("from_2012")
    if steady and lg:
        pk = max(range(len(lg["waits_est"])), key=lambda i: lg["waits_est"][i])
        pm = lg["months"][pk]
        y = s.block(bot + 70, f"It's still below its peak of {lg['waits_est'][pk] / 1e6:.2f} million in "
                              f"{calendar.month_name[int(pm[5:])]} {pm[:4]}.", 26, color=INK2)
    else:
      y = s.block(bot + 70, (f"The list has grown between {mon(F['last_month'])} and {mon(F['month'])} every year since {since}."
                           if rose == len(seas) else
                           f"The list has shrunk between {mon(F['last_month'])} and {mon(F['month'])} every year since {since}."
                           if rose == 0 else
                           f"The list grew between {mon(F['last_month'])} and {mon(F['month'])} in {rose} of the "
                           f"{len(seas)} years since {since}."), 26, color=INK2)
    s.footer("Waits still open at each month end, England. People: NHS England's estimate.",
             missing_line(F),
             source_line(F))
    s.check_and_save(path, "1-list")
    return (f"Line chart of England's hospital waiting list over the 13 months to {F['month_label']}. It {'rose' if up else 'fell'} from "
            f"{millions(L['last'])} waits in {mon(F['last_month'])} to {millions(L['now'])} in {mon(F['month'])}, "
            f"{'up' if up else 'down'} about {about_thousands(abs(L['change']))}. About {millions(L['people_est_now'])} people.")


# ------------------------------------------------------------------------------------------------ 2. year-long waits

def image_year_long(F, path):
    O = F["over_52"]
    s = Slide()
    n, up = O["streak"], O["direction"] == "up"
    words = {2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten"}
    verb = "risen" if up else "fallen"
    y = s.block(100, (f"Waits of over a year have {verb} {words.get(n, n)} months in a row." if n >= 2 else
                      f"Waits of over a year {'rose' if up else 'fell'} in {mon(F['month'])}."), 52, bold=True)
    y = s.block(y + 16, "Waits for hospital treatment that had passed 52 weeks, at the end of each month.", 28, color=INK2)
    first = O["run_started_from"]
    d = O["now"] - O["series_run"][first]
    y = level_line(s, y + 34, f"{mon(F['month'])} {hundreds(O['now'])}",
                   f"About {hundreds(abs(d))} {'more' if d > 0 else 'fewer'} since {mon(first)}", CLAY if d > 0 else GREEN)

    series = O["series_run"]
    months = list(series)
    vmax = max(series.values()) * 1.12
    top, bot = y + 50, y + 320
    slot = (W - 2 * M) / len(months)
    bw = slot * 0.62
    for i, m in enumerate(months):
        v = series[m]
        cx = M + slot * (i + 0.5)
        h = (bot - top) * v / vmax
        last = m == F["month"]
        hc = CLAY if up else GREEN
        s.ax.add_patch(plt.Rectangle((cx - bw / 2, bot - h), bw, h, color=hc if last else GREY, lw=0))
        s.t(cx, bot - h - 36, hundreds(v), 20 if not last else 22, bold=last, color=hc if last else INK2, ha="center")
        s.t(cx, bot + 16, calendar.month_abbr[int(m[5:])], 20, bold=last, color=INK if last else INK3, ha="center")
    s.ax.plot([M, W - M], [bot, bot], color=INK3, lw=1)

    yoy = (O["now"] / O["year_ago"] - 1) * 100      # from the counts: the stored figure is already rounded
    y = s.block(bot + 76, f"About {abs(yoy):.0f}% {'fewer' if yoy < 0 else 'more'} than a year ago "
                          f"({hundreds(O['year_ago'])} in {F['year_ago_label']}).", 26, color=INK2)
    s.footer("Waits still open after 52 weeks at each month end, England. Counts waits, not people. Rounded to the "
             "nearest hundred.",
             missing_line(F) + (f" From submitted figures alone it went {O['direction_submitted_only']} "
                                f"{words.get(O['streak_submitted_only'], O['streak_submitted_only'])} months running."
                                if O["streak_submitted_only"] >= 2 else
                                f" From submitted figures alone it went {O['direction_submitted_only']} this month."),
             source_line(F))
    s.check_and_save(path, "2-year-long")
    return (f"Bar chart of waits over a year in England, {mon(first)} to {F['month_label']}, from "
            f"about {hundreds(series[first])} to about {hundreds(O['now'])}. About "
            f"{abs(yoy):.0f}% {'fewer' if yoy < 0 else 'more'} than a year earlier.")


# ------------------------------------------------------------------------------------------------ 3. tests

def image_tests(F, path):
    T = F["tests"]
    s = Slide()
    up = T["pct_now"] > T["pct_last"]
    y = s.block(100, f"{'More' if up else 'Fewer'} waits for tests passed six weeks in {mon(F['month'])}.", 52, bold=True)
    y = s.block(y + 16, "Out of every 100 waits for one of 15 key tests, such as MRI scans and endoscopies.", 28, color=INK2)

    y += 50
    width = W - 2 * M
    for lab, v, c, bold in ((mon(F["last_month"]), T["pct_last"], GREY, False), (mon(F["month"]), T["pct_now"], CLAY if up else GREEN, True)):
        s.t(M, y, lab, 28, bold=True, color=INK if bold else INK2)
        s.ax.add_patch(plt.Rectangle((M, y + 48), width, 56, color=LINE, lw=0))
        s.ax.add_patch(plt.Rectangle((M, y + 48), width * v / 100, 56, color=c, lw=0))
        s.t(M + width * v / 100 + 16, y + 54, f"{v:.1f} in every 100", 28, bold=True, color=c if bold else INK2)
        y += 160
    s.t(M, y - 40, "0", 17, color=INK3)
    s.t(W - M, y - 40, "100", 17, color=INK3, ha="right")

    seas = T["same_months_before"]
    rose = sum(r["rose"] for r in seas)
    fewer = T["waiting_now"] < T["waiting_last"]
    y = s.block(y + 40, f"That's about 1 in {round(100 / T['pct_now'])}. {'Fewer' if fewer else 'More'} tests were waiting "
                        f"overall: {millions(T['waiting_now'])}, {'down' if fewer else 'up'} from {millions(T['waiting_last'])}.",
                26, color=INK2)
    y = s.block(y + 18, f"This share went up between {mon(F['last_month'])} and {mon(F['month'])} in {rose} of "
                        f"the {len(seas)} years since {seas[0]['year']}.", 26, color=INK2)
    s.footer(f"Waits for one of 15 key diagnostic tests that had lasted six weeks or more at the month end, England "
             f"({T['over_6_last']:,} of {T['waiting_last']:,}; {T['over_6_now']:,} of {T['waiting_now']:,}). Counts waits, not people.",
             f"Source: NHS England, Diagnostic waiting times and activity (DM01), {F['month_label']} (Monthly Diagnostics "
             f"Timeseries). Open Government Licence v3.0.")
    s.check_and_save(path, "3-tests")
    return (f"Two bars, out of every 100 waits for a key test: {T['pct_last']:.1f} had passed six weeks in "
            f"{mon(F['last_month'])}, {T['pct_now']:.1f} in {mon(F['month'])}.")


def image_pct18(F, path):
    """The share of waits still open that had lasted 18 weeks or less: this month against the last time it was this
    high, with the 92% standard. Then and now as shares, never a points delta (leo-infographic rule)."""
    P = F["pct18"]
    lg = F["series"]["from_2012"]
    s = Slide()
    up = P["change_points"] > 0
    y = s.block(100, f"A {'bigger' if up else 'smaller'} share of waits were under 18 weeks.", 52, bold=True)
    hs = P["highest_since"]
    if up and hs and hs < F["year_ago"]:
        sub = f"The highest share of waits still open under 18 weeks since {calendar.month_name[int(hs[5:])]} {hs[:4]}."
    else:
        sub = "The share of waits still open that had lasted 18 weeks or less."
    y = s.block(y + 16, sub, 28, color=INK2)
    y = level_line(s, y + 34, f"{P['now']:.1f}%,", f"{'up' if up else 'down'} from {P['last']:.1f}% in {mon(F['last_month'])}",
                   INK2, size=30, gap=" ")

    start = hs if (hs and hs in lg["months"]) else lg["months"][-61]
    i0 = lg["months"].index(start)
    months, vals = lg["months"][i0:], lg["pct18"][i0:]
    lo, hi = 50, 95
    top, bot = y + 60, y + 400
    x0, x1 = M + 56, W - M - 10
    sx = lambda i: x0 + i * (x1 - x0) / (len(months) - 1)
    sy = lambda v: bot - (v - lo) / (hi - lo) * (bot - top)
    for g in (50, 60, 70, 80, 90):
        s.ax.plot([x0 - 10, x1], [sy(g)] * 2, color=LINE, lw=1, zorder=1)
        s.t(M, sy(g) - 11, f"{g}%", 17, color=INK3)
    s.ax.plot([x0 - 10, x1], [sy(92)] * 2, color=CLAY, lw=2, ls=(0, (5, 4)), zorder=1)
    s.t(x1, sy(92) - 34, "NHS standard: 92%", 19, bold=True, color=CLAY, ha="right")
    xs = [sx(i) for i in range(len(months))]
    ys = [sy(v) for v in vals]
    s.ax.plot(xs, ys, color=GREY, lw=3, zorder=2, solid_capstyle="round")
    end_c = GREEN if up else CLAY
    s.ax.scatter([xs[0]], [ys[0]], s=90, color=INK2, zorder=3)
    s.t(xs[0] + 6, ys[0] - 46, f"{vals[0]:.1f}% in {calendar.month_abbr[int(months[0][5:])]} {months[0][:4]}", 19, color=INK2)
    s.ax.scatter([xs[-1]], [ys[-1]], s=260, color=end_c, zorder=4, edgecolors=PAPER, linewidths=2)
    s.t(xs[-1], ys[-1] - 50, f"{vals[-1]:.1f}%", 24, bold=True, color=end_c, ha="right")
    for i, m in enumerate(months):
        if m.endswith("-01"):
            s.t(xs[i], bot + 18, m[:4], 18, color=INK3, ha="center")
    s.t(M, top - 46, f"Share of waits under 18 weeks, {calendar.month_abbr[int(months[0][5:])]} {months[0][:4]} to "
                     f"{calendar.month_abbr[int(months[-1][5:])]} {months[-1][:4]} (axis starts at 50%)", 18, color=INK3)
    met = [m for m, v in zip(lg["months"], lg["pct18"]) if v >= 92]
    if met:
        y = s.block(bot + 70, f"The NHS last met its 92% standard in {calendar.month_name[int(met[-1][5:])]} {met[-1][:4]}.",
                    26, color=INK2)
    s.footer("This isn't the share of people treated within 18 weeks.",
             f"Standard: NHS England, RTT statistics user guidance. {source_line(F)}")
    s.check_and_save(path, "2-pct18")
    return (f"Line chart of the share of waits under 18 weeks in England, {calendar.month_name[int(months[0][5:])]} "
            f"{months[0][:4]} to {F['month_label']}, against the 92% standard. It was {vals[0]:.1f}% at the start and "
            f"{vals[-1]:.1f}% in {mon(F['month'])}, up from {P['last']:.1f}% in {mon(F['last_month'])}.")


# ------------------------------------------------------------------------------------------------ share cards
# Title, the one number that matters, and a big chart: built for LinkedIn sharing (Paul, 12 Nov 2026).

WORDS_N = {2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten"}


def card_list(F, path, steady=False):
    L = F["list"]
    s = Slide()
    up = L["change"] > 0
    head = (f"The waiting list barely changed in {mon(F['month'])}." if steady else
            f"The waiting list {'grew' if up else 'shrank'} in {mon(F['month'])}.")
    y = s.block(100, head, 58, bold=True)
    y = level_line(s, y + 30, f"{mon(F['month'])} {L['now'] / 1e6:.2f}m",
                   f"{'Up' if up else 'Down'} about {about_thousands(abs(L['change']))} since {mon(F['last_month'])}",
                   CLAY if up else GREEN, size=34)
    series = L["series_13"]
    months, vals = list(series), list(series.values())
    step = 100_000
    lo = (min(vals) // step) * step
    if min(vals) - lo < step * 0.3:
        lo -= step
    hi = lo + step * max(2, -(-(max(vals) - lo) // step))
    top, bot = y + 110, H - 190
    x0, x1 = M + 78, W - M - 24
    sx = lambda i: x0 + i * (x1 - x0) / (len(months) - 1)
    sy = lambda v: bot - (v - lo) / (hi - lo) * (bot - top)
    s.t(M, top - 62, f"Waits, last 13 months. The axis starts at {lo / 1e6:g} million.", 22, color=INK3)
    for g in [lo + step * k for k in range(int((hi - lo) / step) + 1)]:
        s.ax.plot([x0 - 10, x1], [sy(g)] * 2, color=LINE, lw=1.2, zorder=1)
        s.t(M, sy(g) - 13, f"{g / 1e6:.2f}".rstrip("0").rstrip(".") + "m", 22, color=INK3)
    xs, ys = [sx(i) for i in range(len(months))], [sy(v) for v in vals]
    c = CLAY if up else GREEN
    s.ax.plot(xs, ys, color=GREY, lw=5, zorder=2, solid_capstyle="round", solid_joinstyle="round")
    s.ax.scatter(xs[:-1], ys[:-1], s=90, color=GREY, zorder=3)
    s.ax.scatter([xs[-1]], [ys[-1]], s=420, color=c, zorder=4, edgecolors=PAPER, linewidths=3)
    lo_i = min(range(len(vals)), key=lambda i: vals[i])
    if 0 < lo_i < len(vals) - 1:
        s.t(xs[lo_i], ys[lo_i] + 30, f"{vals[lo_i] / 1e6:.2f}m in {calendar.month_abbr[int(months[lo_i][5:])]}", 24,
            color=INK2, ha="center")
    s.t(xs[-1], ys[-1] - 66, f"{vals[-1] / 1e6:.2f}m", 30, bold=True, color=c, ha="right")
    for i in (0, len(months) // 2, len(months) - 1):
        s.t(xs[i], bot + 22, mon(months[i], short=True), 22, color=INK3,
            ha="left" if i == 0 else "right" if i == len(months) - 1 else "center")
    s.mark()
    s.check_and_save(path, "card-list")
    return (f"Line chart of England's hospital waiting list over the 13 months to {F['month_label']}: "
            f"{millions(L['now'])} waits in {mon(F['month'])}, {'up' if up else 'down'} about "
            f"{about_thousands(abs(L['change']))} on {mon(F['last_month'])}.")


def card_pct18(F, path):
    P = F["pct18"]
    lg = F["series"]["from_2012"]
    s = Slide()
    up = P["change_points"] > 0
    y = s.block(100, f"A {'bigger' if up else 'smaller'} share of waits were under 18 weeks.", 58, bold=True)
    y = level_line(s, y + 30, f"{P['now']:.1f}%,", f"{'up' if up else 'down'} from {P['last']:.1f}% in {mon(F['last_month'])}",
                   INK2, size=34, gap=" ")
    hs = P["highest_since"]
    start = hs if (hs and hs in lg["months"]) else lg["months"][-61]
    i0 = lg["months"].index(start)
    months, vals = lg["months"][i0:], lg["pct18"][i0:]
    lo, hi = 50, 95
    top, bot = y + 110, H - 190
    x0, x1 = M + 70, W - M - 14
    sx = lambda i: x0 + i * (x1 - x0) / (len(months) - 1)
    sy = lambda v: bot - (v - lo) / (hi - lo) * (bot - top)
    s.t(M, top - 62, "Share of waits still open that had lasted 18 weeks or less", 22, color=INK3)
    for g in (50, 60, 70, 80, 90):
        s.ax.plot([x0 - 10, x1], [sy(g)] * 2, color=LINE, lw=1.2, zorder=1)
        s.t(M, sy(g) - 13, f"{g}%", 22, color=INK3)
    s.ax.plot([x0 - 10, x1], [sy(92)] * 2, color=CLAY, lw=2.5, ls=(0, (6, 5)), zorder=1)
    s.t(x1, sy(92) - 40, "NHS standard: 92%", 24, bold=True, color=CLAY, ha="right")
    xs, ys = [sx(i) for i in range(len(months))], [sy(v) for v in vals]
    c = GREEN if up else CLAY
    s.ax.plot(xs, ys, color=GREY, lw=5, zorder=2, solid_capstyle="round", solid_joinstyle="round")
    s.ax.scatter([xs[0]], [ys[0]], s=130, color=INK2, zorder=3)
    if hs and hs == start:
        s.t(xs[0] + 8, ys[0] - 58, f"{vals[0]:.1f}% in {calendar.month_abbr[int(months[0][5:])]} {months[0][:4]},", 24, color=INK2)
        s.t(xs[0] + 8, ys[0] - 28, "the last time it was higher", 24, color=INK2)
    s.ax.scatter([xs[-1]], [ys[-1]], s=420, color=c, zorder=4, edgecolors=PAPER, linewidths=3)
    s.t(xs[-1], ys[-1] - 66, f"{vals[-1]:.1f}%", 30, bold=True, color=c, ha="right")
    for i, m in enumerate(months):
        if m.endswith("-01"):
            s.t(xs[i], bot + 22, m[:4], 22, color=INK3, ha="center")
    s.mark()
    s.check_and_save(path, "card-pct18")
    return (f"Line chart of the share of waits under 18 weeks in England, {calendar.month_name[int(months[0][5:])]} "
            f"{months[0][:4]} to {F['month_label']}, against the 92% standard: {vals[-1]:.1f}% in {mon(F['month'])}, "
            f"up from {P['last']:.1f}% in {mon(F['last_month'])}, the highest since {calendar.month_name[int(months[0][5:])]} {months[0][:4]}.")


def card_year_long(F, path):
    O = F["over_52"]
    s = Slide()
    n, up = O["streak"], O["direction"] == "up"
    head = (f"Year-long waits {'rose' if up else 'fell'} {WORDS_N.get(n, n)} months in a row." if n >= 2 else
            f"Year-long waits {'rose' if up else 'fell'} in {mon(F['month'])}.")
    y = s.block(100, head, 58, bold=True)
    first = O["run_started_from"]
    d = O["now"] - O["series_run"][first]
    y = level_line(s, y + 30, f"{mon(F['month'])} {hundreds(O['now'])}",
                   f"About {hundreds(abs(d))} {'more' if d > 0 else 'fewer'} since {mon(first)}", CLAY if d > 0 else GREEN,
                   size=34)
    series = O["series_run"]
    months = list(series)
    vmax = max(series.values()) * 1.1
    top, bot = y + 90, H - 190
    slot = (W - 2 * M) / len(months)
    bw = slot * 0.66
    hc = CLAY if up else GREEN
    for i, m in enumerate(months):
        v = series[m]
        cx = M + slot * (i + 0.5)
        h = (bot - top) * v / vmax
        last = m == F["month"]
        s.ax.add_patch(plt.Rectangle((cx - bw / 2, bot - h), bw, h, color=hc if last else GREY, lw=0))
        s.t(cx, bot - h - 40, f"{v / 1000:.1f}k", 24 if not last else 26, bold=last, color=hc if last else INK2, ha="center")
        s.t(cx, bot + 18, calendar.month_abbr[int(m[5:])], 24, bold=last, color=INK if last else INK3, ha="center")
    s.ax.plot([M, W - M], [bot, bot], color=INK3, lw=1.2)
    s.mark()
    s.check_and_save(path, "card-year-long")
    return (f"Bar chart of waits over a year in England, {mon(first)} to {F['month_label']}, rising each month from about "
            f"{hundreds(series[first])} to about {hundreds(O['now'])}.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--month", required=True)
    month = ap.parse_args().month
    base = os.path.join(HERE, month)
    F = json.load(open(os.path.join(base, "facts.json")))
    out = os.path.join(base, "images")
    alt = [f"# Alt text, {F['month_label']}", ""]
    # The month's three headlines, in their approved order (words.json "sections"), one image each.
    wpath = os.path.join(base, "words.json")
    order = (json.load(open(wpath)).get("sections") if os.path.exists(wpath) else None) or ["list", "long", "tests"]
    rel = json.load(open(os.path.join(PROJECT, "data", "releases", f"{month}.json")))
    mom = {x["measure"]: x for x in rel["headlines"].get("month_on_month", [])}
    steady = mom.get("waits_headline", {}).get("times_usual", 2) < 1     # inside England's usual monthly movement
    makers = {"list": ("list", lambda F_, p_: card_list(F_, p_, steady)), "long": ("year-long", card_year_long),
              "tests": ("tests", image_tests), "pct18": ("pct18", card_pct18)}
    for f in os.listdir(out) if os.path.isdir(out) else []:
        if f.endswith(".png"):
            os.remove(os.path.join(out, f))
    for i, k in enumerate(order, 1):
        slug, fn = makers[k]
        name = f"{i}-{slug}"
        alt += [f"**{name}.png** {fn(F, os.path.join(out, name + '.png'))}", ""]
    open(os.path.join(out, "alt-text.md"), "w").write("\n".join(alt))
    print("\n".join(PROBLEMS) if PROBLEMS else "layout check: no problems")


if __name__ == "__main__":
    main()
