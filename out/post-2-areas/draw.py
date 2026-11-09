"""Wait Watcher post two: how does your area compare? Three slides drawn in code (matplotlib).

Run from the project folder:
    PYTHONPATH=skills/leo-infographic/scripts .venv-slides/bin/python out/post-2-areas/draw.py
Reads facts.json (compute.py) and the ONS boundaries (data/raw/icb_boundaries/icb_2026_bsc.geojson).
Writes slides/1-map, 2-find-your-area, 3-follow (.png and .svg). Every number comes from facts.json;
the script stops if any area on the map has no figure. Nothing on a slide is under 16 pt (22 px).
"""
import importlib.util
import json
import math
import re
import textwrap
from pathlib import Path

from matplotlib.path import Path as MPath

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
_spec = importlib.util.spec_from_file_location("draw_v1", PROJECT / "out/linkedin-2026-08/draw.py")
v1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(v1)
from slides import (canvas, text, plt, follow_cta, R, B, PAPER, INK, INK2, INK3, LINE, GREEN, CLAY, GREY,  # noqa: E402
                    MARGIN, W, H)

F = json.loads((HERE / "facts.json").read_text())
OUT = HERE / "slides"
RIGHT = W - MARGIN
MIN_PT = 16
TARGET = 92          # NHS standard: at least 92% of waits under 18 weeks (NHS England RTT user guidance)
PROBLEMS = v1.PROBLEMS
# Shortened names for the ranking (approved by Paul, 23 October 2026). The map keeps the full names.
SHORT = {"Bath and North East Somerset, Swindon and Wiltshire": "Bath, Swindon and Wiltshire",
         "Bristol, North Somerset and South Gloucestershire": "Bristol, N Somerset and S Glos",
         "Leicester, Leicestershire and Rutland": "Leicester, Leics and Rutland"}
# Grey (no data) areas on the map are labelled with the plain name; the ranking lists the full names.
MAP_GREY_NAME = {"Cornwall and the Isles of Scilly": "Cornwall", "Derby and Derbyshire": "Derbyshire"}
ONS_LINES = ("Source: Office for National Statistics licensed under the Open Government Licence v.3.0.",
             "Contains OS data © Crown copyright and database right 2026.")      # word for word, as the licence asks
BASE_FOOTER = "Share of waits under 18 weeks, August 2026, by where patients live. Source: NHS England referral to treatment statistics."


def pct(v):
    return f"{v:.1f}%"


def width(ax, s, size, bold=False):
    t = ax.text(0, 0, s, fontproperties=B if bold else R, fontsize=size)
    w = t.get_window_extent(ax.figure.canvas.get_renderer()).width
    t.remove()
    return w


def wrap_px(ax, s, size, max_w, bold=False):
    """Wrap to a pixel width, measured by the renderer."""
    lines, line = [], ""
    for word in s.split():
        trial = f"{line} {word}".strip()
        if line and width(ax, trial, size, bold) > max_w:
            lines.append(line); line = word
        else:
            line = trial
    return "\n".join(lines + [line])


def balanced(ax, s, size, max_w, bold=True):
    """Fewest lines that fit, with the lines as even as possible (no orphan word)."""
    words = s.split()
    best = wrap_px(ax, s, size, max_w, bold=bold)
    n = best.count("\n") + 1
    for w in range(int(max_w), 200, -20):
        trial = wrap_px(ax, s, size, w, bold=bold)
        if trial.count("\n") + 1 > n:
            break
        best = trial
    return best


def header(ax, head, sub, size=46):
    """Headline and subtitle at the margin. Returns the y below them."""
    parts = re.split(r"(?<=\.) ", head)
    fit = next((sz for sz in range(size, 35, -1) if len(parts) > 1 and all(width(ax, p, sz, True) <= RIGHT - MARGIN for p in parts)), None)
    if fit:
        head, size = "\n".join(parts), fit       # one sentence per line, so no name is split
    else:
        head = balanced(ax, head, size, RIGHT - MARGIN)
    text(ax, MARGIN, 90, head, size, bold=True, linespacing=1.12)
    y = 90 + size * 1.39 * 1.12 * (head.count("\n") + 1) + 24
    sub = balanced(ax, sub, 20, RIGHT - MARGIN, bold=False)
    text(ax, MARGIN, y, sub, 20, color=INK2, linespacing=1.25)
    return y + 20 * 1.39 * 1.25 * (sub.count("\n") + 1) + 20


def footer(ax, s):
    """Footer wrapped to the margin, last line ending just above the wordmark (same place as slides.footer()).
    Returns the hairline's y."""
    paragraphs = s if isinstance(s, (list, tuple)) else [s]          # each starts on its own line
    lines = [l for para in paragraphs for l in wrap_px(ax, para, MIN_PT, RIGHT - MARGIN).split("\n")]
    step = 26
    top = 1262 - step * len(lines)
    ax.plot([MARGIN, RIGHT], [top - 18, top - 18], color=LINE, lw=1)
    for i, line in enumerate(lines):
        text(ax, MARGIN, top + i * step, line, MIN_PT, color=INK3)
    text(ax, MARGIN, 1290, "wait watcher", 26, bold=True)
    ax.text(302, 1290, ".", fontproperties=B, fontsize=26, color=CLAY, va="top")
    return top - 18


def save(fig, ax, name, shape_check=True):
    if shape_check:
        v1.check(fig, ax, name)
    small = [t.get_text()[:20] for t in ax.texts if t.get_text().strip() and t.get_fontsize() < MIN_PT]
    if small:
        PROBLEMS.append(f"{name}: text under {MIN_PT} pt: {small}")
    fig.savefig(OUT / f"{name}.png", facecolor=PAPER)
    fig.savefig(OUT / f"{name}.svg", facecolor=PAPER)
    plt.close(fig)


def v1_margin_and_overlap(fig, ax, name):
    """The shared check without the shape test (map polygons' bounding boxes overlap everything)."""
    patches = list(ax.patches)
    for p_ in patches:
        p_.remove()
    v1.check(fig, ax, name)
    for p_ in patches:
        ax.add_patch(p_)


# ---------- 1. The map ----------

def crosses(p1, p2, q1, q2):
    """True if segment p1-p2 crosses segment q1-q2."""
    def side(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    return (side(p1, p2, q1) * side(p1, p2, q2) < 0) and (side(q1, q2, p1) * side(q1, q2, p2) < 0)


def box_hits_segment(box, a, b, steps=40):
    x0, y0, x1, y1 = box
    return any(x0 <= a[0] + (b[0] - a[0]) * t / steps <= x1 and y0 <= a[1] + (b[1] - a[1]) * t / steps <= y1
               for t in range(steps + 1))


def shade(v, lo, hi):
    """Light to dark green: darker is closer to the target (the same scale as the August map)."""
    light, dark = (0xDF, 0xEA, 0xE1), (0x1F, 0x50, 0x3A)
    t = max(0.0, min(1.0, (v - lo) / (hi - lo)))
    return "#" + "".join(f"{round(a + (b - a) * t):02X}" for a, b in zip(light, dark))


def key_name(name):
    return re.sub(r"^NHS |\s*Integrated Care Board$", "", name, flags=re.I).strip().lower()


def rings(geom):
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    return [p[0] for p in polys]


def map_slide():
    ranked, no_data = F["ranked"], F["no_data"]
    best, worst = ranked[0], ranked[-1]
    head = f"{round(best['pct'])}% in {best['name']}. {round(worst['pct'])}% in {worst['name']}."
    fig, ax = canvas()
    y = header(ax, head, f"Share of waits under 18 weeks in each local NHS area, August 2026. The target is {TARGET}%.")
    foot_y = footer(ax, [BASE_FOOTER, *ONS_LINES])

    # Key
    values = [a["pct"] for a in ranked]
    lo, hi = min(values), max(values)
    for i in range(60):
        ax.add_patch(plt.Rectangle((MARGIN + i * 4, y + 6), 4, 22, color=shade(lo + (hi - lo) * i / 59, lo, hi)))
    text(ax, MARGIN, y + 34, f"{lo:.0f}%", MIN_PT, color=INK3)
    text(ax, MARGIN + 240, y + 34, f"{hi:.0f}%", MIN_PT, color=INK3, ha="right")
    ax.add_patch(plt.Rectangle((MARGIN + 290, y + 6), 22, 22, color=GREY))
    text(ax, MARGIN + 322, y + 4, "no data: some hospital figures missing", MIN_PT, color=INK2)

    # Map, right-aligned, as tall as the space allows
    geo = json.loads((PROJECT / "data/raw/icb_boundaries/icb_2026_bsc.geojson").read_text())["features"]
    figure = {a["name"].lower(): a for a in ranked}
    grey = {a["name"].lower(): a for a in no_data}
    xs = [p[0] for f in geo for r in rings(f["geometry"]) for p in r]
    ys = [p[1] for f in geo for r in rings(f["geometry"]) for p in r]
    minx, maxx, miny, maxy = min(xs), max(xs), min(ys), max(ys)
    box_top, box_bottom = y + 80, foot_y - 24
    s = (box_bottom - box_top) / (maxy - miny)
    left = RIGHT - (maxx - minx) * s
    px = lambda x: left + (x - minx) * s
    py = lambda v: box_top + (maxy - v) * s
    centroids, paths = {}, []
    for f in geo:
        name = key_name(f["properties"]["ICB26NM"])
        if name in grey:
            colour = GREY
        elif name in figure:
            colour = shade(figure[name]["pct"], lo, hi)
        else:
            raise SystemExit(f"map: no figure for {name}")
        biggest = max(rings(f["geometry"]), key=len)
        for r in rings(f["geometry"]):
            pts = [(px(a), py(b)) for a, b in r]
            ax.add_patch(plt.Polygon(pts, closed=True, fc=colour, ec=PAPER, lw=0.8, zorder=1))
            paths.append(MPath(pts))
        centroids[name] = (sum(px(p[0]) for p in biggest) / len(biggest), sum(py(p[1]) for p in biggest) / len(biggest))

    placed = []          # (x0, y0, x1, y1) of every label so far
    leaders = []         # every pointer line so far, ((x, y), (x, y))

    def clear(box, pad=6):
        x0, y0, x1, y1 = box[0] - pad, box[1] - pad, box[2] + pad, box[3] + pad
        if x0 < MARGIN or x1 > RIGHT or y0 < box_top - 10 or y1 > foot_y - 10:
            return False
        if any(x0 < b[2] and b[0] < x1 and y0 < b[3] and b[1] < y1 for b in placed):
            return False
        grid = [(x0 + (x1 - x0) * i / 8, y0 + (y1 - y0) * j / 4) for i in range(9) for j in range(5)]
        if any(box_hits_segment((x0, y0, x1, y1), a, b) for a, b in leaders):
            return False
        return not any(p.contains_points(grid).any() for p in paths)

    # Closest and furthest three: a column on the left, in map order (north first), with a line to each area
    labelled = ranked[:3] + ranked[-3:]
    labelled.sort(key=lambda a: centroids[a["name"].lower()][1])
    col_w = 300
    slot_top, slot_h = box_top + 10, (box_bottom - box_top - 20) / 6
    for i, a in enumerate(labelled):
        cx, cy = centroids[a["name"].lower()]
        name = wrap_px(ax, a["name"], 18, col_w, bold=True)
        n = name.count("\n") + 1
        ty = slot_top + i * slot_h
        colour = GREEN if a in ranked[:3] else CLAY
        text(ax, MARGIN, ty, name, 18, bold=True, color=INK, linespacing=1.1)
        text(ax, MARGIN, ty + 27 * n + 2, pct(a["pct"]), 18, bold=True, color=colour)
        placed.append((MARGIN, ty, MARGIN + col_w, ty + 27 * n + 30))
        ax.plot([MARGIN + col_w + 8, cx], [ty + 14, cy], color=INK, lw=1, zorder=3)
        leaders.append(((MARGIN + col_w + 8, ty + 14), (cx, cy)))
        ax.scatter([cx], [cy], s=30, color=INK, zorder=4)

    # Grey areas: each labelled in the nearest clear space, with a thin grey line
    for a in sorted(no_data, key=lambda a: centroids[a["name"].lower()][1]):
        cx, cy = centroids[a["name"].lower()]
        forms = []
        for wrap_w in (110, 160, 230):
            lab = wrap_px(ax, MAP_GREY_NAME.get(a["name"], a["name"]), MIN_PT, wrap_w, bold=True)
            if lab not in [f[0] for f in forms]:
                forms.append((lab, max(width(ax, l, MIN_PT, True) for l in lab.split("\n")), 24 * (lab.count("\n") + 1)))
        best_spot = None                       # (leader length, box, label)
        for lab, w_, h_ in forms:
            for dist in range(30, 460, 8):
                for k in range(72):
                    ang = math.radians(k * 5)
                    lx, ly = cx + dist * math.cos(ang), cy + dist * math.sin(ang)
                    box = (lx - w_ / 2, ly - h_ / 2, lx + w_ / 2, ly + h_ / 2)
                    if not clear(box):
                        continue
                    end = (min(max(cx, box[0]), box[2]), min(max(cy, box[1]), box[3]))
                    if any(crosses(end, (cx, cy), p1, p2) for p1, p2 in leaders):
                        continue
                    if any(box_hits_segment(b, end, (cx, cy)) for b in placed):
                        continue
                    length = math.dist(end, (cx, cy))
                    if best_spot is None or length < best_spot[0]:
                        best_spot = (length, box, lab)
                if best_spot and best_spot[0] < dist - 40:
                    break
        if best_spot is None:
            raise SystemExit(f"map: no clear space to label {a['name']}")
        _, (x0, y0, x1, y1), label = best_spot
        text(ax, (x0 + x1) / 2, y0, label, MIN_PT, bold=True, color=INK2, ha="center", linespacing=1.05)
        placed.append((x0, y0, x1, y1))
        # line from the label's nearest edge to the area
        ex = min(max(cx, x0), x1); ey = min(max(cy, y0), y1)
        ax.plot([ex, cx], [ey, cy], color=INK3, lw=0.9, zorder=3)
        ax.scatter([cx], [cy], s=14, color=INK3, zorder=4)
        leaders.append(((ex, ey), (cx, cy)))
    v1_margin_and_overlap(fig, ax, "1-map")
    save(fig, ax, "1-map", shape_check=False)    # the map's own check (clear()) keeps labels off every area and line
    return centroids


# ---------- 2. Find your area ----------

def ranking_slide():
    ranked, no_data = F["ranked"], F["no_data"]
    eng = F["england"][F["month"]]
    fig, ax = canvas()
    y = header(ax, "Find your area.", f"Share of waits under 18 weeks, August 2026, in England's 36 local NHS areas. "
                                      f"The target is {TARGET}%.")
    foot_y = footer(ax, BASE_FOOTER)
    rows = [("area", a) for a in ranked]
    at = next(i for i, a in enumerate(ranked) if a["pct"] < eng["pct"])
    rows.insert(at, ("england", {"name": "England", "pct": eng["pct"]}))
    nd_text = "No data (some hospital figures missing): " + ", ".join(sorted(SHORT.get(a["name"], a["name"]) for a in no_data)) + "."
    nd = wrap_px(ax, nd_text, MIN_PT, RIGHT - MARGIN)
    nd_h = 26 * (nd.count("\n") + 1)
    top, bottom = y + 34, foot_y - 26 - nd_h - 18
    step = (bottom - top) / len(rows)
    name_w = max(width(ax, SHORT.get(a["name"], a["name"]), MIN_PT) for _, a in rows) + 16
    bar_x0 = MARGIN + name_w
    bar_full = (RIGHT - 70) - bar_x0           # 100% ends here, leaving room for the value
    bx = lambda v: bar_x0 + bar_full * v / 100
    bar_h = min(step * 0.62, 18)
    # 92% target line and its label, above the first row
    ax.plot([bx(TARGET)] * 2, [top - 6, bottom], color=CLAY, lw=1.6, ls=(0, (4, 3)), zorder=4)
    text(ax, bx(TARGET), top - 32, f"Target {TARGET}%", MIN_PT, bold=True, color=CLAY, ha="center")
    for i, (kind, a) in enumerate(rows):
        ry = top + i * step
        name = SHORT.get(a["name"], a["name"])
        is_eng = kind == "england"
        text(ax, MARGIN, ry + (step - 22) / 2 - 1, name, MIN_PT, bold=is_eng, color=INK)
        ax.add_patch(plt.Rectangle((bar_x0, ry + (step - bar_h) / 2), bx(a["pct"]) - bar_x0, bar_h,
                                   color=INK if is_eng else GREEN, zorder=2))
        text(ax, bx(a["pct"]) + 8, ry + (step - 22) / 2 - 1, pct(a["pct"]), MIN_PT, bold=True,
             color=INK if is_eng else INK2)
    text(ax, MARGIN, bottom + 18, nd, MIN_PT, color=INK2, linespacing=1.15)
    save(fig, ax, "2-find-your-area")
    return step


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    map_slide()
    step = ranking_slide()
    fig, ax = follow_cta()
    save(fig, ax, "3-follow")
    print(f"ranking row height {step:.1f} px")
    print("layout problems:", len(PROBLEMS))
    for p in PROBLEMS:
        print("  " + p)
