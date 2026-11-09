"""Draw the Wait Watcher introductory post: three slides, every word from wording.md and every number
from facts.json. Code renders everything; no image model.

Run from the project folder:
    PYTHONPATH=skills/leo-infographic/scripts .venv-slides/bin/python out/intro-2026/draw.py
Writes out/intro-2026/slides/1-target-and-now.png, 2-longer-story.png, 3-how-many-of-us.png and
checks each for text past the margins, text on text, and text on shapes.
"""
import importlib.util
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
_spec = importlib.util.spec_from_file_location("draw_v1", PROJECT / "out/linkedin-2026-08/draw.py")
v1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(v1)
from slides import canvas, text, save, plt, _person, PAPER, INK, INK2, INK3, LINE, GREEN, CLAY, MARGIN  # noqa: E402

check, PROBLEMS, RIGHT = v1.check, v1.PROBLEMS, v1.RIGHT


def footer(ax, s):
    """The house footer (as v1), wrapped a little narrower so long words never pass the margin."""
    lines = v1.textwrap.wrap(s, 88)
    top = 1272 - 24 * len(lines)
    ax.plot([MARGIN, RIGHT], [top - 22, top - 22], color=LINE, lw=1)
    for i, line in enumerate(lines):
        text(ax, MARGIN, top + i * 24, line, 15, color=INK3)
    text(ax, MARGIN, 1290, "wait watcher", 26, bold=True)
    ax.text(302, 1290, ".", fontproperties=v1.B, fontsize=26, color=CLAY, va="top")
F = json.loads((HERE / "facts.json").read_text())
WORDS = (HERE / "wording.md").read_text()
OUT = HERE / "slides"


def field(n, name):
    block = WORDS.split(f"**{n}.**")[1].split("\n\n")[0]
    return re.search(rf"- {name}: (.+)", block).group(1).strip()


def wrap(s, width):
    words, lines, line = s.split(), [], ""
    for w in words:
        if len(line) + len(w) + 1 > width and line:
            lines.append(line); line = w
        else:
            line = f"{line} {w}".strip()
    return "\n".join(lines + [line])


def balanced(s, most):
    options = [wrap(s, w) for w in range(16, most + 1)]
    fewest = min(o.count("\n") for o in options)
    return max((o for o in options if o.count("\n") == fewest), key=lambda o: min(len(x) for x in o.split("\n")))


def header(ax, n, size=48):
    head = balanced(field(n, "Headline"), 28)
    text(ax, MARGIN, 100, head, size, bold=True, linespacing=1.15)
    y = 100 + size * 1.39 * 1.15 * (head.count("\n") + 1) + 30
    sub = wrap(field(n, "Subtitle"), 60)
    text(ax, MARGIN, y, sub, 24, color=INK2, linespacing=1.25)
    return y + 24 * 1.39 * 1.25 * (sub.count("\n") + 1) + 30


def finish(fig, ax, n, name):
    footer(ax, field(n, "Footer"))
    check(fig, ax, name)
    save(fig, OUT / f"{name}.png")


def month_x(m, x0, x1, first="2015-01", last="2029-06"):
    idx = lambda s: int(s[:4]) * 12 + int(s[5:7]) - 1
    return x0 + (idx(m) - idx(first)) / (idx(last) - idx(first)) * (x1 - x0)


# ---------- 1. The target and now: 100 figures ----------

def slide1():
    fig, ax = canvas()
    y = header(ax, 1)
    now = round(F["1_now"]["pct_under_18"])            # 65
    target = round(F["2_standard"]["pct"])              # 92
    cols, cw, ch = 10, 56, 66
    left, top = MARGIN + 8, y + 20
    for i in range(100):
        r, c = divmod(i, cols)
        _person(ax, left + c * cw + cw / 2, top + r * ch + 14, GREEN if i < now else CLAY, 21)
    # The target: an outline around the first 92 figures.
    L, T, W, H = left - 4, top - 14, cols * cw + 8, ch
    full, extra = divmod(target, cols)
    outline = [(L, T), (L + W, T), (L + W, T + full * H), (L + extra * cw + 4, T + full * H),
               (L + extra * cw + 4, T + (full + 1) * H), (L, T + (full + 1) * H), (L, T)]
    ax.plot(*zip(*outline), color=INK, lw=2.5, ls=(0, (5, 3)), zorder=5)
    # Labels to the right of the grid
    lx = left + cols * cw + 40
    text(ax, lx, top + 10, f"{now}", 64, bold=True, color=GREEN)
    text(ax, lx, top + 100, "waiting less than\n18 weeks", 24, color=INK, linespacing=1.15)
    text(ax, lx, top + 230, f"{100 - now}", 64, bold=True, color=CLAY)
    text(ax, lx, top + 320, "waiting longer than\n18 weeks", 24, color=INK, linespacing=1.15)
    ax.plot([lx, lx + 46], [top + 478, top + 478], color=INK, lw=2.5, ls=(0, (5, 3)))
    text(ax, lx, top + 494, f"the NHS target:\n{target} in 100", 24, bold=True, color=INK, linespacing=1.15)
    finish(fig, ax, 1, "1-target-and-now")


# ---------- 2. The longer story: a line since 2015 ----------

def slide2():
    fig, ax = canvas()
    y = header(ax, 2, size=46)
    series = [(p["month"], p["pct_18_with_estimates"]) for p in F["2_long_run"]]
    x0, x1 = MARGIN + 50, RIGHT - 10
    top, base = y + 60, 1020
    sy = lambda v: base - v / 100 * (base - top)
    for v in (0, 50, 100):
        ax.plot([x0, x1], [sy(v)] * 2, color=LINE, lw=1, zorder=0)
        text(ax, MARGIN, sy(v) - 12, str(v), 18, color=INK3)
    for yr in range(2015, 2030, 2):
        x = month_x(f"{yr}-01", x0, x1)
        ax.plot([x, x], [base, base + 10], color=INK3, lw=1)
        text(ax, x, base + 18, str(yr), 18, color=INK3, ha="center")
    # The standard: 92, dashed clay, out to March 2029
    ax.plot([x0, month_x("2029-03", x0, x1)], [sy(92)] * 2, color=CLAY, lw=2.5, ls=(0, (6, 4)), zorder=2)
    xs = [month_x(m, x0, x1) for m, _ in series]
    ys = [sy(v) for _, v in series]
    ax.plot(xs, ys, color=GREEN, lw=4, solid_capstyle="round", zorder=3)
    # Last met
    met = F["2_standard"]["last_met_with_estimates"]
    met_v = dict(series)[met]
    mx, my = month_x(met, x0, x1), sy(met_v)
    ax.scatter([mx], [my], s=110, color=GREEN, zorder=4, edgecolors=PAPER, linewidths=2)
    ax.plot([mx, mx], [my + 10, sy(80) - 6], color=INK, lw=1)
    text(ax, mx - 4, sy(80), "Last met:\nSeptember 2015", 20, bold=True, color=INK, linespacing=1.15)
    # Latest point
    lm, lv = series[-1]
    ax.scatter([xs[-1]], [ys[-1]], s=320, color=CLAY, zorder=5, edgecolors=PAPER, linewidths=2.5)
    text(ax, xs[-1] - 30, ys[-1] + 26, f"{round(lv)}\nAugust 2026", 20, bold=True, color=CLAY, ha="right", linespacing=1.15)
    # Milestones: 70 in 2026/27 (by March 2027) and 92 by March 2029, hollow ink circles
    for m, v, label, dy, ha, dx in (("2027-03", 70, "70 in\n2026/27", 22, "left", 4),
                                    ("2029-03", 92, "92 by\nMarch 2029", 22, "right", 14)):
        mx_, my_ = month_x(m, x0, x1), sy(v)
        ax.scatter([mx_], [my_], s=150, facecolor=PAPER, edgecolor=INK, linewidths=2.5, zorder=6)
        text(ax, mx_ + dx, my_ + dy, label, 18, bold=True, color=INK, ha=ha, linespacing=1.1)
    finish(fig, ax, 2, "2-longer-story")


# ---------- 3. How many of us: 10 figures, one clay ----------

def slide3():
    fig, ax = canvas()
    y = header(ax, 3)
    n = 10
    slot = (RIGHT - MARGIN) / n
    mid = (y + 1100) / 2 - 80                      # centred in the space between subtitle and footer
    for i in range(n):
        _person(ax, MARGIN + slot * (i + 0.5), mid, CLAY if i == n - 1 else LINE, 60)
    text(ax, RIGHT, mid + 140, "waiting", 26, bold=True, color=CLAY, ha="right")
    finish(fig, ax, 3, "3-how-many-of-us")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    slide1(); slide2(); slide3()
    print("drew", sorted(p.name for p in OUT.glob("*.png")))
    print("layout problems:", len(PROBLEMS))
    for p in PROBLEMS:
        print("  " + p)
