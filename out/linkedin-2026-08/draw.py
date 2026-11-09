"""Draw the August 2026 LinkedIn carousel: four slides, versions A and B, from facts.json.

Run from the project folder:  .venv-slides/bin/python out/linkedin-2026-08/draw.py
Writes out/linkedin-2026-08/slides/1A.png ... 4B.png (1080x1350, leo-infographic house style).
"""
import json
import sys
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
sys.path.insert(0, str(PROJECT / "skills" / "leo-infographic" / "scripts"))
from slides import (canvas, text, save, plt, B, R, PAPER, INK, INK2, INK3, LINE, GREEN, CLAY, GREY,  # noqa: E402
                    W, H, MARGIN)

F = json.loads((HERE / "facts.json").read_text())
OUT = HERE / "slides"
RIGHT = W - MARGIN
SOURCE = "Source: NHS England referral to treatment statistics."


# ---------- layout check ----------

PROBLEMS = []


def check(fig, ax, name):
    """Flag text past the margins, text on text, and text on a dot or bar."""
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    to_px = lambda bb: (bb.x0, H - bb.y1, bb.x1, H - bb.y0)          # figure pixels, y down
    boxes = [(t.get_text(), to_px(t.get_window_extent(r))) for t in ax.texts if t.get_text().strip()]
    for s, (x0, y0, x1, y1) in boxes:
        if x0 < MARGIN - 2 or x1 > RIGHT + 2:
            PROBLEMS.append(f"{name}: '{s[:30]}' past the margin ({x0:.0f}-{x1:.0f})")
    for i, (a, A) in enumerate(boxes):
        for b, Bx in boxes[i + 1:]:
            if A[0] < Bx[2] - 1 and Bx[0] < A[2] - 1 and A[1] < Bx[3] - 1 and Bx[1] < A[3] - 1:
                PROBLEMS.append(f"{name}: '{a[:25]}' overlaps '{b[:25]}'")
    shapes = []
    for coll in ax.collections:
        for off in coll.get_offsets():
            x, y = off
            shapes.append(("dot", (x - 14, y - 14, x + 14, y + 14)))
    for p in ax.patches:
        bb = p.get_extents()
        shapes.append(("shape", to_px(bb)))
    for s, (x0, y0, x1, y1) in boxes:
        for kind, (a0, b0, a1, b1) in shapes:
            if x0 < a1 - 1 and a0 < x1 - 1 and y0 < b1 - 1 and b0 < y1 - 1:
                inside = a0 <= x0 and x1 <= a1 and b0 <= y0 and y1 <= b1     # a label written inside its bar
                if not inside:
                    PROBLEMS.append(f"{name}: '{s[:25]}' touches a {kind}")


# ---------- shared pieces ----------

def headline(ax, s, size=50, y=100):
    text(ax, MARGIN, y, s, size, bold=True, linespacing=1.15)
    return y + size * 1.39 * 1.15 * (s.count("\n") + 1) + 40


def footer(ax, s):
    """Source lines wrapped to the margin, sitting just above the wordmark. Returns the hairline y."""
    lines = textwrap.wrap(s, 92)
    top = 1272 - 24 * len(lines)
    ax.plot([MARGIN, RIGHT], [top - 22, top - 22], color=LINE, lw=1)
    for i, line in enumerate(lines):
        text(ax, MARGIN, top + i * 24, line, 15, color=INK3)
    text(ax, MARGIN, 1290, "wait watcher", 26, bold=True)
    ax.text(302, 1290, ".", fontproperties=B, fontsize=26, color=CLAY, va="top")
    return top - 22


def about(n, to=1000):
    return f"about {round(n / to) * to:,}"


def change_label(v):
    if abs(v) < 0.5:
        return "no change" if v <= 0 else "less than 1"
    return f"{'+' if v > 0 else '−'}{abs(round(v))}"


def nice_area(name):
    return name.replace("Stoke-On-Trent", "Stoke-on-Trent")


# ---------- data ----------

year = F["1_year"]["over_52"]
recent = F["2_recent_months"]
areas = F["3_areas"]
treat = F["4_treatments"]
MONTHS = ["March", "April", "May", "June", "July", "August"]

FOOT = {
    1: "Waits of over 52 weeks for hospital treatment, England, August 2025 and August 2026. " + SOURCE,
    2: "Waits of over 52 weeks for hospital treatment, England, March to August 2026. " + SOURCE,
    3: ("Change in the share of waits under 18 weeks, August 2025 to August 2026, by where patients live. "
        "30 of 36 areas; 6 left out for missing data or boundary changes. " + SOURCE),
    4: ("Change in the share of waits under 18 weeks by hospital department, England, August 2025 to August 2026. "
        "Care of older people is the department the NHS calls geriatric medicine. " + SOURCE),
}
HEAD = {
    1: "About 80,000 fewer waits of\nover a year than last August",
    2: "But year-long waits have\nrisen every month since March",
    3: "Shropshire, Telford and Wrekin\nimproved most. Humber and\nNorth Yorkshire least.",
    4: "Lung conditions improved\nmost. Care of older\npeople least.",
}


# ---------- slide 1 ----------

def s1a():
    fig, ax = canvas()
    y = headline(ax, HEAD[1], size=48)
    text(ax, MARGIN, y + 10, "about", 40, bold=True, color=CLAY)
    text(ax, MARGIN, y + 72, "110,000", 140, bold=True, color=CLAY)
    y += 360
    width, vmax = RIGHT - MARGIN, 200000
    for i, (lab, v, c) in enumerate([("August 2025", year["then"], GREY), ("August 2026", year["now"], GREEN)]):
        yy = y + i * 170
        text(ax, MARGIN, yy, lab, 28, bold=True)
        end = MARGIN + width * v / vmax
        ax.add_patch(plt.Rectangle((MARGIN, yy + 48), end - MARGIN, 72, color=c))
        if c == GREY:   # long bar: label inside, so it never runs off the page
            text(ax, end - 18, yy + 66, about(v), 30, bold=True, color=INK, ha="right")
        else:
            text(ax, end + 16, yy + 66, about(v), 30, bold=True, color=GREEN)
    footer(ax, FOOT[1])
    check(fig, ax, "1A")
    save(fig, OUT / "1A.png")


def s1b():
    """189 squares, one per 1,000 waits: 110 still waiting over a year, 79 gone since last August."""
    fig, ax = canvas()
    y = headline(ax, HEAD[1], size=48)
    now, then = round(year["now"] / 1000), round(year["then"] / 1000)      # 110, 189
    cols, size, gap = 21, 36, 8
    y0 = y + 110
    text(ax, MARGIN, y, "Each square is 1,000 waits of over a year", 26, color=INK2)
    for i in range(then):
        r, c = divmod(i, cols)
        x, yy = MARGIN + c * (size + gap), y0 + r * (size + gap)
        if i < now:
            ax.add_patch(plt.Rectangle((x, yy), size, size, color=GREEN))
        else:
            ax.add_patch(plt.Rectangle((x + 1.5, yy + 1.5), size - 3, size - 3, fc=PAPER, ec=GREY, lw=2))
    rows = -(-then // cols)
    yb = y0 + rows * (size + gap) + 40
    ax.add_patch(plt.Rectangle((MARGIN, yb + 6), 28, 28, color=GREEN))
    text(ax, MARGIN + 44, yb, f"August 2026: {about(year['now'])}", 28, bold=True, color=GREEN)
    ax.add_patch(plt.Rectangle((MARGIN + 1.5, yb + 67.5), 25, 25, fc=PAPER, ec=GREY, lw=2))
    text(ax, MARGIN + 44, yb + 60, f"Fewer than August 2025: {about(year['then'] - year['now'], 10000)}", 28, bold=True, color=INK2)
    footer(ax, FOOT[1])
    check(fig, ax, "1B")
    save(fig, OUT / "1B.png")


# ---------- slide 2 ----------

def s2a():
    fig, ax = canvas()
    y = headline(ax, HEAD[2], size=46)
    vals = [m["over_52"] for m in recent]
    x0, x1, top, base, vmax = MARGIN + 40, RIGHT - 60, y + 200, 1020, 120000
    xs = [x0 + i * (x1 - x0) / 5 for i in range(6)]
    ys = [base - (v / vmax) * (base - top) for v in vals]
    ax.plot([MARGIN, RIGHT], [base, base], color=LINE, lw=2)
    text(ax, MARGIN, base - 30, "0", 18, color=INK3)
    ax.plot(xs, ys, color=GREEN, lw=6, solid_capstyle="round", zorder=3)
    ax.scatter(xs[:-1], ys[:-1], s=160, color=GREEN, zorder=4, edgecolors=PAPER, linewidths=2)
    ax.scatter([xs[-1]], [ys[-1]], s=520, color=CLAY, zorder=5, edgecolors=PAPER, linewidths=2.5)
    text(ax, MARGIN, ys[0] - 80, about(vals[0]), 30, bold=True, color=GREEN)
    text(ax, RIGHT, ys[-1] - 90, about(vals[-1]), 30, bold=True, color=CLAY, ha="right")
    for x, m in zip(xs, MONTHS):
        text(ax, x, base + 18, m, 20, color=INK3, ha="center")
    footer(ax, FOOT[2])
    check(fig, ax, "2A")
    save(fig, OUT / "2A.png")


def s2b():
    """A staircase: one column per month, each step up labelled with how much it rose."""
    fig, ax = canvas()
    y = headline(ax, HEAD[2], size=46)
    vals = [m["over_52"] for m in recent]
    top, base, vmax = y + 230, 1020, 120000
    slot = (RIGHT - MARGIN) / 6
    bw = slot * 0.62
    for i, (v, m) in enumerate(zip(vals, MONTHS)):
        cx = MARGIN + slot * (i + 0.5)
        h = v / vmax * (base - top)
        c = CLAY if i == 5 else GREY
        ax.add_patch(plt.Rectangle((cx - bw / 2, base - h), bw, h, color=c))
        text(ax, cx, base - h - 44, f"{round(v / 1000)},000", 22, bold=True, color=CLAY if i == 5 else INK, ha="center")
        text(ax, cx, base + 18, m, 20, color=INK3, ha="center")
    text(ax, MARGIN, y + 10, "Waits of over a year, at the end of each month", 24, color=INK2)
    footer(ax, FOOT[2])
    check(fig, ax, "2B")
    save(fig, OUT / "2B.png")


# ---------- slides 3 and 4: ranked lists ----------

def ranked(fig, ax, y, rows, lo, hi):
    """Six rows, name above its bar. rows: [(name, change, colour)]. Bars from zero; negative goes left."""
    x_zero = MARGIN + (0 - lo) / (hi - lo) * (RIGHT - MARGIN - 120)
    sc = lambda v: (RIGHT - MARGIN - 120) * v / (hi - lo)
    step = 112
    for i, (name, v, c) in enumerate(rows):
        yy = y + i * step + (40 if i >= 3 else 0)
        text(ax, MARGIN, yy, name, 26, bold=True, color=INK)
        bx = x_zero + min(0, sc(v))
        width = abs(sc(v))
        if abs(v) >= 0.25:
            ax.add_patch(plt.Rectangle((bx, yy + 44), width, 40, color=c))
        text(ax, x_zero + (max(sc(v), 0) if abs(v) >= 0.25 else 0) + 14, yy + 48, change_label(v), 26, bold=True, color=c)
    ax.plot([x_zero, x_zero], [y + 36, y + 6 * step + 40], color=INK3, lw=1, zorder=0)
    return y + 6 * step + 40


def s3a():
    fig, ax = canvas()
    y = headline(ax, HEAD[3], size=46)
    text(ax, MARGIN, y, "Change in waits under 18 weeks, out of every 100", 24, color=INK2)
    rows = [(nice_area(a["name"]), a["change_points"], GREEN) for a in areas["top_3"]] + \
           [(nice_area(a["name"]), a["change_points"], CLAY) for a in areas["bottom_3"][::-1]]
    ranked(fig, ax, y + 70, rows, 0, 11)
    footer(ax, FOOT[3])
    check(fig, ax, "3A")
    save(fig, OUT / "3A.png")


def s4a():
    fig, ax = canvas()
    y = headline(ax, HEAD[4], size=50)
    text(ax, MARGIN, y, "Change in waits under 18 weeks, out of every 100", 24, color=INK2)
    rows = [(t["name"], t["change_points"], GREEN) for t in treat["top_3"]] + \
           [(t["name"], t["change_points"], CLAY) for t in treat["bottom_3"][::-1]]
    ranked(fig, ax, y + 70, rows, 0, 10)
    footer(ax, FOOT[4])
    check(fig, ax, "4A")
    save(fig, OUT / "4A.png")


def s3b():
    """Every one of the 30 areas as a dot: the spread, with the first and last named."""
    fig, ax = canvas()
    y = headline(ax, HEAD[3], size=46)
    vals = sorted((a["change_points"], nice_area(a["name"])) for a in areas["all_ranked"])
    lo, hi = -2, 12
    x0, x1 = MARGIN + 20, RIGHT - 30
    sc = lambda v: x0 + (v - lo) / (hi - lo) * (x1 - x0)
    base = 860
    ax.plot([x0, x1], [base + 40, base + 40], color=LINE, lw=2)
    for v in range(0, 13, 2):
        ax.plot([sc(v)] * 2, [base + 30, base + 50], color=LINE, lw=2)
        text(ax, sc(v), base + 62, ("+" if v > 0 else "") + str(v), 20, color=INK3, ha="center")
    text(ax, (x0 + x1) / 2, base + 104, "change in waits under 18 weeks, out of every 100", 20, color=INK3, ha="center")
    placed = []
    best, worst = vals[-1], vals[0]
    order = [p for p in vals if p not in (best, worst)] + [worst, best]
    for v, name in order:
        x, yy = sc(v), base
        while any(abs(x - px) < 30 and abs(yy - py) < 30 for px, py in placed):
            yy -= 32
        placed.append((x, yy))
        c = GREEN if (v, name) == best else CLAY if (v, name) == worst else GREY
        ax.scatter([x], [yy], s=520, color=c, zorder=5 if c != GREY else 3, edgecolors=PAPER, linewidths=2)
    label_y = base - 330
    text(ax, sc(best[0]) + 20, label_y, "Shropshire,\nTelford and\nWrekin: +10", 24, bold=True, color=GREEN,
         ha="right", linespacing=1.15)
    ax.plot([sc(best[0])] * 2, [label_y + 112, base - 22], color=GREEN, lw=1.5)
    text(ax, sc(worst[0]) - 20, label_y, "Humber and\nNorth Yorkshire:\nno change", 24, bold=True, color=CLAY,
         linespacing=1.15)
    ax.plot([sc(worst[0])] * 2, [label_y + 112, base - 22], color=CLAY, lw=1.5)
    text(ax, MARGIN, y + 10, "Each dot is one area. All but one improved.", 28, color=INK)
    footer(ax, FOOT[3])
    check(fig, ax, "3B")
    save(fig, OUT / "3B.png")


def s4b():
    """First and last department, then and now, against the NHS aim of 92 in 100."""
    fig, ax = canvas()
    y = headline(ax, HEAD[4], size=50)
    first, last = treat["top_3"][0], treat["bottom_3"][0]
    width = RIGHT - MARGIN
    sc = lambda v: width * v / 100
    yy = y + 40
    text(ax, MARGIN, yy - 10, "Waits under 18 weeks, out of every 100", 24, color=INK2)
    yy += 60
    for t, c_now in ((first, GREEN), (last, CLAY)):
        text(ax, MARGIN, yy, t["name"], 30, bold=True)
        for j, (lab, v, c) in enumerate((("August 2025", t["pct_then"], GREY), ("August 2026", t["pct_now"], c_now))):
            by = yy + 56 + j * 74
            ax.add_patch(plt.Rectangle((MARGIN, by), sc(v), 52, color=c))
            text(ax, MARGIN + 16, by + 12, lab, 22, bold=True, color=PAPER if c != GREY else INK)
            text(ax, MARGIN + sc(v) - 14, by + 10, str(round(v)), 28, bold=True, color=PAPER if c != GREY else INK, ha="right")
        yy += 56 + 2 * 74 + 70
    aim = MARGIN + sc(92)
    ax.plot([aim, aim], [y + 150, yy - 60], color=CLAY, lw=2, ls=(0, (5, 4)))
    text(ax, aim + 10, yy - 50, "NHS aim: 92", 22, bold=True, color=CLAY, ha="right")
    footer(ax, FOOT[4])
    check(fig, ax, "4B")
    save(fig, OUT / "4B.png")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for f in (s1a, s1b, s2a, s2b, s3a, s3b, s4a, s4b):
        f()
    print("drew", sorted(p.name for p in OUT.glob("*.png")))
    print("layout problems:", len(PROBLEMS))
    for p in PROBLEMS:
        print("  " + p)
