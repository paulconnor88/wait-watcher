"""Draw the August 2026 LinkedIn carousel, version 2, from facts.json.

Run from the project folder:  .venv-slides/bin/python out/linkedin-2026-08-v2/draw.py
Needs data/raw/icb_boundaries/icb_2026_bsc.geojson (kitchen/sources/icb_boundaries.py).
Writes out/linkedin-2026-08-v2/slides/1-england.png ... 4-treatments.png (1080x1350, house style),
and checks every slide for text past the margins, text on text, and text on dots or bars.
"""
import importlib.util
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]

# The shared pieces (headline, wrapped footer, layout check) live in the first carousel's script.
_spec = importlib.util.spec_from_file_location("draw_v1", PROJECT / "out/linkedin-2026-08/draw.py")
v1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(v1)
from slides import canvas, text, save, plt, PAPER, INK, INK2, INK3, LINE, GREEN, CLAY, GREY, MARGIN, H  # noqa: E402

headline, footer, check, PROBLEMS, RIGHT = v1.headline, v1.footer, v1.check, v1.PROBLEMS, v1.RIGHT
F = json.loads((HERE / "facts.json").read_text())
WORDS = (HERE / "wording.md").read_text()
OUT = HERE / "slides"
AIM = F["aim"]
MONTH_NAMES = ["January", "February", "March", "April", "May", "June", "July", "August",
               "September", "October", "November", "December"]


def wording(slide, field):
    """Headline or footer for a slide, exactly as approved in wording.md."""
    block = WORDS.split(f"**{slide}.")[1].split("\n\n")[0]
    return re.search(rf"- {field}: (.+)", block).group(1).strip()


def wrap_headline(s, width):
    words, lines, line = s.split(), [], ""
    for w in words:
        if len(line) + len(w) + 1 > width and line:
            lines.append(line)
            line = w
        else:
            line = f"{line} {w}".strip()
    return "\n".join(lines + [line])


def footer_top(slide):
    """Where the footer's hairline will sit, so pictures can stop above it."""
    return 1272 - 24 * len(v1.textwrap.wrap(wording(slide, "Footer"), 92)) - 22


def finish(fig, ax, name, slide):
    footer(ax, wording(slide, "Footer"))
    check(fig, ax, name)
    save(fig, OUT / f"{name}.png")


# ---------- 1. England over time ----------

def england():
    fig, ax = canvas()
    y = headline(ax, wrap_headline(wording(1, "Headline"), 26), size=50)
    text(ax, MARGIN, y, "Waits under 18 weeks, out of every 100", 24, color=INK2)
    series = F["2_england_24_months"]
    top, base = y + 110, 1000
    x0, x1 = MARGIN + 50, RIGHT - 165
    sy = lambda v: base - v / 100 * (base - top)
    xs = [x0 + i * (x1 - x0) / (len(series) - 1) for i in range(len(series))]
    ys = [sy(s["pct_18"]) for s in series]
    for v in (0, 50, 100):
        ax.plot([x0, x1], [sy(v)] * 2, color=LINE, lw=1, zorder=0)
        text(ax, MARGIN, sy(v) - 12, str(v), 18, color=INK3)
    ax.plot([x0, x1], [sy(AIM)] * 2, color=CLAY, lw=2.5, ls=(0, (6, 4)), zorder=2)
    text(ax, x1 + 22, sy(AIM) - 26, "NHS aim:\n92", 22, bold=True, color=CLAY, linespacing=1.1)
    ax.plot(xs, ys, color=GREEN, lw=5, solid_capstyle="round", zorder=3)
    ax.scatter([xs[-1]], [ys[-1]], s=420, color=CLAY, zorder=5, edgecolors=PAPER, linewidths=2.5)
    first, last = series[0], series[-1]
    text(ax, xs[0], ys[0] + 22, f"{round(first['pct_18'])}\nSeptember 2024", 22, bold=True, color=GREEN, linespacing=1.15)
    text(ax, x1 + 22, ys[-1] - 30, f"{round(last['pct_18'])}\nAugust\n2026", 22, bold=True, color=CLAY, linespacing=1.1)
    for i, s in enumerate(series):
        if s["month"].endswith("-01"):
            ax.plot([xs[i]] * 2, [base, base + 10], color=INK3, lw=1)
            text(ax, xs[i], base + 18, s["month"][:4], 20, color=INK3, ha="center")
    finish(fig, ax, "1-england", 1)


# ---------- 2. Is the rise normal? ----------

def season():
    fig, ax = canvas()
    y = headline(ax, wrap_headline(wording(2, "Headline"), 30), size=46)
    text(ax, MARGIN, y, "Waits of over a year, January to August", 24, color=INK2)
    top, base, vmax = y + 110, 1000, 350000
    x0, x1 = MARGIN + 100, RIGHT - 225
    sx = lambda i: x0 + i * (x1 - x0) / 7
    sy = lambda v: base - v / vmax * (base - top)
    for v in (0, 100000, 200000, 300000):
        ax.plot([x0, x1], [sy(v)] * 2, color=LINE, lw=1, zorder=0)
        text(ax, MARGIN, sy(v) - 12, f"{v:,}", 18, color=INK3)
    for i, m in enumerate(MONTH_NAMES[:8]):
        text(ax, sx(i), base + 18, m[:3], 20, color=INK3, ha="center")
    for year, colour, lw in (("2024", GREY, 4), ("2025", GREY, 4), ("2026", GREEN, 6)):
        vals = [p["over_52"] for p in F["3_season_over_52"][year]]
        pts = [(sx(i), sy(v)) for i, v in enumerate(vals)]
        start = 0
        if year == "2024":
            # January 2024 still included community service waits: dotted, not joined as like for like.
            ax.plot(*zip(*pts[:2]), color=colour, lw=lw, ls=(0, (1.5, 2.5)), zorder=2)
            ax.scatter([pts[0][0]], [pts[0][1]], s=90, facecolor=PAPER, edgecolor=colour, linewidths=2, zorder=3)
            start = 1
        ax.plot(*zip(*pts[start:]), color=colour, lw=lw, solid_capstyle="round", zorder=4 if year == "2026" else 2)
        end_colour = INK2 if colour == GREY else GREEN
        text(ax, sx(7) + 16, pts[-1][1] - 30, f"{year}\nabout {round(vals[-1], -3):,}", 20, bold=True, color=end_colour,
             linespacing=1.1)
    # March, where the rise starts
    ax.plot([sx(2)] * 2, [top - 10, base], color=INK3, lw=1, ls=(0, (2, 3)), zorder=1)
    finish(fig, ax, "2-season", 2)


# ---------- 3. Places: map ----------

def shade(v, lo, hi):
    """Light to dark green: darker is closer to the aim."""
    light, dark = (0xDF, 0xEA, 0xE1), (0x1F, 0x50, 0x3A)
    t = max(0.0, min(1.0, (v - lo) / (hi - lo)))
    return "#" + "".join(f"{round(a + (b - a) * t):02X}" for a, b in zip(light, dark))


def short(name):
    return re.sub(r"^NHS |\s*Integrated Care Board$", "", name).strip().lower().replace("stoke-on-trent", "stoke-on-trent")


def rings(geom):
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    return [p[0] for p in polys]          # outer rings (ICBs have no holes worth drawing at this size)


def places():
    fig, ax = canvas()
    y = headline(ax, wrap_headline(wording(3, "Headline"), 26), size=50)
    geo = json.loads((PROJECT / "data/raw/icb_boundaries/icb_2026_bsc.geojson").read_text())["features"]
    by_name = {a["name"].lower(): a for a in F["4_areas_ranked_by_now"]}
    no_data = {a["name"].lower() for a in F["4_areas_no_data"]}
    values = [a["pct_now"] for a in F["4_areas_ranked_by_now"]]
    lo, hi = min(values), max(values)
    # Map frame: right-hand part of the slide, labels in a column on the left.
    xs = [p[0] for f in geo for r in rings(f["geometry"]) for p in r]
    ys = [p[1] for f in geo for r in rings(f["geometry"]) for p in r]
    minx, maxx, miny, maxy = min(xs), max(xs), min(ys), max(ys)
    box_top, box_bottom, box_right = y + 120, footer_top(3) - 20, RIGHT
    s = (box_bottom - box_top) / (maxy - miny)
    left = box_right - (maxx - minx) * s
    px = lambda x: left + (x - minx) * s
    py = lambda yy: box_top + (maxy - yy) * s
    centroids = {}
    for f in geo:
        name = short(f["properties"]["ICB26NM"])
        area = by_name.get(name)
        colour = GREY if name in no_data else shade(area["pct_now"], lo, hi) if area else None
        if colour is None:
            raise SystemExit(f"map: no figure for {name}")
        biggest = max(rings(f["geometry"]), key=len)
        for r in rings(f["geometry"]):
            ax.add_patch(plt.Polygon([(px(a), py(b)) for a, b in r], closed=True, fc=colour, ec=PAPER, lw=0.8, zorder=1))
        cx = sum(p[0] for p in biggest) / len(biggest)
        cy = sum(p[1] for p in biggest) / len(biggest)
        centroids[name] = (px(cx), py(cy))
    # Key
    key_y = y + 10
    for i in range(60):
        ax.add_patch(plt.Rectangle((MARGIN + i * 4, key_y + 40), 4, 22, color=shade(lo + (hi - lo) * i / 59, lo, hi)))
    text(ax, MARGIN, key_y, "Waits under 18 weeks, out of every 100", 22, color=INK2)
    text(ax, MARGIN, key_y + 68, str(round(lo)), 18, color=INK3)
    text(ax, MARGIN + 240, key_y + 68, str(round(hi)), 18, color=INK3, ha="right")
    ax.add_patch(plt.Rectangle((MARGIN + 290, key_y + 40), 22, 22, color=GREY))
    text(ax, MARGIN + 322, key_y + 40, "no data", 20, color=INK2)
    # Best three and worst three, labelled in a column on the left, in map order (north first)
    ranked = F["4_areas_ranked_by_now"]
    labelled = ranked[:3] + ranked[-3:]
    labelled.sort(key=lambda a: centroids[a["name"].lower()][1])
    slots = [box_top + 20 + i * (box_bottom - box_top - 170) / 5 for i in range(6)]
    below = 0
    for a, sy_ in zip(labelled, slots):
        cx, cy = centroids[a["name"].lower()]
        name = wrap_headline(a["name"], 24)
        lines = name.count("\n") + 1
        sy_ = max(sy_, below + 16)                       # never on top of the label above
        below = sy_ + 27 * lines + 30
        text(ax, MARGIN, sy_, name, 19, bold=True, color=INK, linespacing=1.1)
        text(ax, MARGIN, sy_ + 27 * lines + 2, f"{round(a['pct_now'])} in 100", 19, color=INK2)
        ax.plot([MARGIN + 290, cx], [sy_ + 14, cy], color=INK, lw=1, zorder=3)
        ax.scatter([cx], [cy], s=30, color=INK, zorder=4)
    finish(fig, ax, "3-places", 3)


# ---------- 4. Treatments ----------

def treatments():
    fig, ax = canvas()
    y = headline(ax, wrap_headline(wording(4, "Headline"), 26), size=50)
    depts = F["5_departments_ranked_by_now"]
    rows = [(d, GREEN) for d in depts[:3]] + [(d, CLAY) for d in depts[-3:]]
    text(ax, MARGIN, y, "Waits under 18 weeks, out of every 100", 24, color=INK2)
    ax.add_patch(plt.Rectangle((MARGIN, y + 46), 22, 22, color=GREY))
    text(ax, MARGIN + 32, y + 44, "August 2025", 20, color=INK2)
    ax.add_patch(plt.Rectangle((MARGIN + 220, y + 46), 22, 22, color=GREEN))
    ax.add_patch(plt.Rectangle((MARGIN + 244, y + 46), 22, 22, color=CLAY))
    text(ax, MARGIN + 276, y + 44, "August 2026", 20, color=INK2)
    width = RIGHT - MARGIN
    sc = lambda v: width * v / 100
    yy = y + 100
    top = yy
    for i, (d, c) in enumerate(rows):
        if i == 3:
            yy += 26
        text(ax, MARGIN, yy, d["name"], 22, bold=True)
        for j, (v, colour) in enumerate(((d["pct_year_ago"], GREY), (d["pct_now"], c))):
            by = yy + 34 + j * 30
            ax.add_patch(plt.Rectangle((MARGIN, by), sc(v), 26, color=colour))
            text(ax, MARGIN + sc(v) - 10, by + 2, str(round(v)), 19, bold=True, color=INK if colour == GREY else PAPER, ha="right")
        yy += 34 + 2 * 30 + 18
    aim = MARGIN + sc(AIM)
    ax.plot([aim, aim], [top + 4, yy - 20], color=CLAY, lw=2.5, ls=(0, (6, 4)), zorder=5)
    text(ax, aim + 8, top - 28, "NHS aim: 92", 20, bold=True, color=CLAY, ha="right")
    finish(fig, ax, "4-treatments", 4)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for f in (england, season, places, treatments):
        f()
    print("drew", sorted(p.name for p in OUT.glob("*.png")))
    print("layout problems:", len(PROBLEMS))
    for p in PROBLEMS:
        print("  " + p)
