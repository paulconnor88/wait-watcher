"""Draw the ambulance slides, version 2: each of four findings as A (ranked bars, all 11 services)
and B (map of the 11 service areas). Every word comes from the approved wording.md, every number
from facts.json, and every boundary from ONS (kitchen/ambulance_areas.json). No image model.

Run from the project folder:
    PYTHONPATH=skills/leo-infographic/scripts .venv-slides/bin/python out/ambulance-2026-v2/draw.py
Writes out/ambulance-2026-v2/slides/1A-slowest-bars.png ... 4B-worse-map.png, then checks every
slide for text past the margins, text on text, text on bars or shapes, and every map pointer for
landing inside its own service area.
"""
import importlib.util
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# Shared house pieces (headline, wrapped footer, layout check) and the map drawing from the first set.
v1 = _load("draw_v1", PROJECT / "out/linkedin-2026-08/draw.py")
maps = _load("draw_maps", PROJECT / "out/ambulance-2026/draw.py")
from slides import canvas, text, save, plt, R, PAPER, INK, INK2, INK3, GREY, GREEN, CLAY, MARGIN  # noqa: E402
from matplotlib import patheffects  # noqa: E402
from matplotlib.path import Path as MPath  # noqa: E402

headline, footer, check, PROBLEMS, RIGHT = v1.headline, v1.footer, v1.check, v1.PROBLEMS, v1.RIGHT
wrap, rings, draw_map = maps.wrap, maps.rings, maps.draw_map
OTHER_ENGLAND, OTHER_NATION = maps.OTHER_ENGLAND, maps.OTHER_NATION
F = json.loads((HERE / "facts.json").read_text())
WORDS = (HERE / "wording.md").read_text()
OUT = HERE / "slides"
SERVICES = {s["code"]: s for s in F["services"]}


def setting(name):
    return re.search(rf"{name}: (.+)", WORDS).group(1).strip()


SUBTITLE, STANDARD, CITATION = setting("Subtitle on every slide"), setting("Standard on every slide"), setting("Citation in every footer")
NATIONS_LABEL = setting("Map label for the other nations")
BAR_FOOTER, MAP_FOOTER = setting(r"Footer \(bars\)"), setting(r"Footer \(maps\)")


def field(n, name):
    block = WORDS.split(f"**{n}.**")[1].split("\n\n")[0]
    m = re.search(rf"- {re.escape(name)}: (.+)", block)
    return m.group(1).strip() if m else ""


def num(x):
    return f"{x:.1f}"


def signed(x):
    return ("+" if x > 0 else "−" if x < 0 else "") + f"{abs(x):.1f}"


def then_now(s):
    return f"{num(s['last_year_shown'])} → {num(s['this_year_shown'])} minutes | {signed(s['change_shown'])} min"


def footer_text(n, kind):
    template = BAR_FOOTER if kind == "bars" else MAP_FOOTER
    return template.replace("<Period>", field(n, "Period")).replace("<Citation>", CITATION)


def balanced(s, most):
    """Fewest lines that fit, then the most even: no single word left on the last line."""
    options = [wrap(s, w) for w in range(18, most + 1)]
    fewest = min(o.count("\n") for o in options)
    return max((o for o in options if o.count("\n") == fewest), key=lambda o: min(len(line) for line in o.split("\n")))


def header(ax, n):
    """Headline, subtitle, period and standard: the same on every slide. Returns the y below."""
    y = headline(ax, balanced(field(n, "Headline"), 30), size=44)
    sub = wrap(SUBTITLE, 66)
    text(ax, MARGIN, y - 16, sub, 20, color=INK2, linespacing=1.25)
    y += (sub.count("\n") + 1) * 20 * 1.39 * 1.25 - 4
    text(ax, MARGIN, y, field(n, "Period") + ".", 21, bold=True, color=INK)
    text(ax, MARGIN, y + 34, STANDARD, 21, color=INK)
    return y + 82


def key(ax, y, colour, label, extra=()):
    """Small colour key, one line per entry."""
    for c, lab in ((colour, label),) + tuple(extra):
        ax.add_patch(plt.Rectangle((MARGIN, y + 3), 22, 22, color=c))
        text(ax, MARGIN + 34, y, lab, 18, color=INK2)
        y += 32
    return y


def foot_top(n, kind):
    return 1272 - 24 * len(v1.textwrap.wrap(footer_text(n, kind), 92)) - 22


def finish(fig, ax, n, kind, name, allowed=()):
    footer(ax, footer_text(n, kind))
    before = len(PROBLEMS)
    check(fig, ax, name)
    PROBLEMS[before:] = [p for p in PROBLEMS[before:] if not any(re.match(a, p) for a in allowed)]
    save(fig, OUT / f"{name}.png")


# ---------- A: ranked bars, all 11 services ----------

def bars_now(n, name, highlighted, colour, fastest_first):
    fig, ax = canvas()
    y = header(ax, n)
    codes = {s["code"] for s in highlighted}
    rows = sorted(F["services"], key=lambda s: s["now_minutes"], reverse=not fastest_first)
    bottom = foot_top(n, "bars") - 84
    top = y + 60
    step = (bottom - top) / len(rows)
    x0, x1, vmax = MARGIN + 230, RIGHT - 70, 40
    sx = lambda v: x0 + v / vmax * (x1 - x0)
    for j, (v, lab) in enumerate(((F["standard_minutes"], "standard"), (F["target_2026_27_minutes"], "2026/27 target"))):
        ax.plot([sx(v)] * 2, [top - 32 + j * 24, bottom - 6], color=INK2, lw=1.5, ls=(0, (4, 3)), zorder=3)
        text(ax, sx(v) + 6, top - 58 + j * 24, f"{v} min {lab}", 16, color=INK2)
    for i, s in enumerate(rows):
        yy = top + i * step
        hi = s["code"] in codes
        c = colour if hi else GREY
        text(ax, MARGIN, yy + 2, s["name"], 19, bold=hi, color=INK if hi else INK2)
        ax.add_patch(plt.Rectangle((x0, yy), sx(s["now_shown"]) - x0, step * 0.62, color=c, zorder=2))
        value = ax.text(sx(s["now_shown"]) + 10, yy + 2, num(s["now_shown"]), fontproperties=v1.B if hi else R, fontsize=19,
                        color=colour if hi else INK2, va="top", zorder=4)
        value.set_path_effects([patheffects.withStroke(linewidth=5, foreground=PAPER)])   # the dashed lines break around it
    key(ax, bottom + 8, colour, field(n, "Key"), ((GREY, "Other English ambulance services"),))
    finish(fig, ax, n, "bars", name)


def bars_change(n, name, highlighted, colour, improved_first):
    fig, ax = canvas()
    y = header(ax, n)
    note = field(n, "Note (bars version only)")
    if note:
        text(ax, MARGIN, y - 4, wrap(note, 80), 18, color=INK2)
        y += 30 * (wrap(note, 80).count("\n") + 1)
    codes = {s["code"] for s in highlighted}
    rows = sorted(F["services"], key=lambda s: s["change_minutes"], reverse=not improved_first)
    bottom = foot_top(n, "bars") - 84
    top = y + 40
    step = (bottom - top) / (len(rows) + len(codes) * 0.8)   # highlighted rows get room for then and now
    lo = min(min(s["change_shown"] for s in rows), 0)
    hi_ = max(max(s["change_shown"] for s in rows), 0)
    zero = MARGIN + 400 + (-lo) * 1                              # names and then-and-now on the left
    unit = (RIGHT - 70 - (MARGIN + 400)) / (hi_ - lo)            # pixels per minute
    zero = MARGIN + 400 + (-lo) * unit
    sx = lambda v: zero + v * unit
    ax.plot([zero, zero], [top - 10, bottom - 8], color=INK3, lw=1, zorder=1)
    text(ax, zero - 10, top - 38, "← faster (minutes)", 16, color=INK3, ha="right")
    text(ax, zero + 10, top - 38, "slower (minutes) →", 16, color=INK3)
    yy = top - step
    for i, s in enumerate(rows):
        hi = s["code"] in codes
        yy += step if i == 0 or rows[i - 1]["code"] not in codes else step * 1.8
        c = colour if hi else GREY
        v = s["change_shown"]
        text(ax, MARGIN, yy - 4, s["name"], 19, bold=hi, color=INK if hi else INK2)
        if hi:   # then and now, under the name
            text(ax, MARGIN, yy + 22, then_now(s), 16, color=colour)
        left = min(sx(v), zero)
        if abs(v) > 0:
            ax.add_patch(plt.Rectangle((left, yy), abs(sx(v) - zero), step * 0.55, color=c, zorder=2))
        end = f"{signed(v)}"
        if v < 0:
            text(ax, sx(v) - 8, yy - 1, end, 17, bold=hi, color=colour if hi else INK2, ha="right")
        else:
            text(ax, sx(v) + 8, yy - 1, end, 17, bold=hi, color=colour if hi else INK2)
    key(ax, bottom + 8, colour, field(n, "Key"), ((GREY, "Other English ambulance services"),))
    finish(fig, ax, n, "bars", name)


# ---------- B: maps ----------

def anchor(code, px, py):
    """A point inside the service's own area, as near its middle as possible (checked, not assumed)."""
    paths, pts = [], []
    for f in maps.GEO:
        if maps.AREAS[f["properties"]["LAD26CD"]]["service_code"] != code:
            continue
        for r in rings(f["geometry"]):
            poly = [(px(a), py(min(b, maps.TOP_Y))) for a, b in r]
            paths.append(MPath(poly))
            pts += poly
    cx, cy = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    inside = lambda x, y: any(p.contains_point((x, y)) for p in paths)
    if inside(cx, cy):
        return cx, cy, paths
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    grid = [(x, y) for x in range(int(min(xs)), int(max(xs)), 3) for y in range(int(min(ys)), int(max(ys)), 3)]
    best = min((g for g in grid if inside(*g)), key=lambda g: (g[0] - cx) ** 2 + (g[1] - cy) ** 2)
    return best[0], best[1], paths


def map_slide(n, name, highlighted, colour, label_lines):
    fig, ax = canvas()
    y = header(ax, n)
    legend_top = foot_top(n, "maps") - 112
    frame = (MARGIN, y + 6, RIGHT, legend_top - 14)
    (px, py), centroids = draw_map(ax, frame, {s["code"]: colour for s in highlighted})
    map_left = px(min(p[0] for f in maps.GEO for r in rings(f["geometry"]) for p in r))
    column_right = map_left - 16
    order = sorted(highlighted, key=lambda s: anchor(s["code"], px, py)[1])
    slot_top, slot_bottom = frame[1] + 150, frame[3] - 100
    leaders = []
    for i, s in enumerate(order):
        ax_, ay, paths = anchor(s["code"], px, py)
        if not any(p.contains_point((ax_, ay)) for p in paths):
            PROBLEMS.append(f"{name}: pointer for {s['name']} is outside its area")
        first, second = label_lines(s)
        ly = slot_top + i * (slot_bottom - slot_top) / 2
        text(ax, MARGIN, ly, first, 22, bold=True, color=colour)
        if second:
            text(ax, MARGIN, ly + 32, second, 18, color=INK)
        ax.plot([column_right, ax_], [ly + 14, ay], color=INK, lw=1, zorder=3)
        ax.scatter([ax_], [ay], s=34, color=INK, zorder=4)
        leaders.append(((column_right, ly + 14), (ax_, ay)))

    # Nation names, placed where no pointer crosses them; the legend explains the grey.
    def crosses(box, seg):
        (x0, y0, x1, y1), ((ax0, ay0), (bx, by)) = box, seg
        return any(x0 <= ax0 + (bx - ax0) * t / 50 <= x1 and y0 <= ay0 + (by - ay0) * t / 50 <= y1 for t in range(51))
    for nation, (nx, ny) in (("Scotland", (px(260_000), frame[1] + 22)), ("Wales", centroids["Wales"]),
                             ("Northern Ireland", centroids["Northern Ireland"])):
        width = len(nation) * 8.6
        for dx, dy in ((0, 0), (-30, 0), (-30, -34), (-30, 34), (0, -34), (0, 34), (-50, -60), (0, 60), (0, 90)):
            box = (nx + dx - width / 2 - 14, ny + dy - 20, nx + dx + width / 2 + 14, ny + dy + 20)
            if not any(crosses(box, seg) for seg in leaders):
                break
        t = ax.text(nx + dx, ny + dy - 9, nation, fontproperties=R, fontsize=16, color=INK3, ha="center", va="top", zorder=5)
        t.set_path_effects([patheffects.withStroke(linewidth=6, foreground=OTHER_NATION)])
    key(ax, legend_top, colour, field(n, "Key"),
        ((OTHER_ENGLAND, "Other English ambulance services"),
         (OTHER_NATION, f"Scotland, Wales, Northern Ireland: {NATIONS_LABEL.lower()}")))
    # Nation names sit on their own pale areas on purpose.
    finish(fig, ax, n, "maps", name, allowed=(rf"{name}: '(Scotland|Wales|Northern Ireland)' touches a shape$",))


def now_label(s):
    return f"{s['name']}: {num(s['now_shown'])} min", None


def change_label(s):
    return s["name"], then_now(s)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    bars_now(1, "1A-slowest-bars", F["1_longest_now"], CLAY, fastest_first=False)
    map_slide(1, "1B-slowest-map", F["1_longest_now"], CLAY, now_label)
    bars_now(2, "2A-fastest-bars", F["2_shortest_now"], GREEN, fastest_first=True)
    map_slide(2, "2B-fastest-map", F["2_shortest_now"], GREEN, now_label)
    bars_change(3, "3A-improved-bars", F["3_most_improved"], GREEN, improved_first=True)
    map_slide(3, "3B-improved-map", F["3_most_improved"], GREEN, change_label)
    bars_change(4, "4A-worse-bars", F["4_least_improved"], CLAY, improved_first=False)
    map_slide(4, "4B-worse-map", F["4_least_improved"], CLAY, change_label)
    print("drew", sorted(p.name for p in OUT.glob("*.png")))
    print("layout problems:", len(PROBLEMS))
    for p in PROBLEMS:
        print("  " + p)
