"""Draw the four ambulance map slides (category 2) from facts.json and the approved wording.md.

Run from the project folder:
    PYTHONPATH=skills/leo-infographic/scripts .venv-slides/bin/python out/ambulance-2026/draw.py
Needs kitchen/ambulance_areas.json and data/raw/ambulance_areas/lad_2026_uk_buc.geojson
(kitchen/sources/ambulance_areas.py). Writes out/ambulance-2026/slides/1-longest.png ... 4-worse.png
and checks every slide for text past the margins, text on text, and text on dots or shapes.
"""
import importlib.util
import json
import re
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
_spec = importlib.util.spec_from_file_location("draw_v1", PROJECT / "out/linkedin-2026-08/draw.py")
v1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(v1)
from slides import canvas, text, save, plt, R, PAPER, INK, INK2, INK3, GREEN, CLAY, MARGIN  # noqa: E402
from matplotlib import patheffects  # noqa: E402

headline, footer, check, PROBLEMS, RIGHT = v1.headline, v1.footer, v1.check, v1.PROBLEMS, v1.RIGHT
F = json.loads((HERE / "facts.json").read_text())
WORDS = (HERE / "wording.md").read_text()
AREAS = json.loads((PROJECT / "kitchen/ambulance_areas.json").read_text())["districts"]
GEO = json.loads((PROJECT / "data/raw/ambulance_areas/lad_2026_uk_buc.geojson").read_text())["features"]
OUT = HERE / "slides"
OTHER_ENGLAND = "#D3D0C6"      # light grey: English services not highlighted
OTHER_NATION = "#EAE6DC"       # paler: Scotland, Wales, Northern Ireland
SUBTITLE = re.search(r"Subtitle on every slide: (.+)", WORDS).group(1).strip()
TOP_Y = 760_000                # map is cut here: England, Wales, Northern Ireland and southern Scotland


def minutes(x):
    return int(Decimal(str(x)).quantize(Decimal("1"), ROUND_HALF_UP))


def wording(slide, field):
    block = WORDS.split(f"**{slide}.**")[1].split("\n\n")[0]
    return re.search(rf"- {field}:(.*)", block).group(1).strip()


def wrap(s, width):
    words, lines, line = s.split(), [], ""
    for w in words:
        if len(line) + len(w) + 1 > width and line:
            lines.append(line)
            line = w
        else:
            line = f"{line} {w}".strip()
    return "\n".join(lines + [line]) if s else ""


def rings(geom):
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    return [p[0] for p in polys]


def service_edges():
    """Segments where two different services (or a service and the sea) meet: drawn as outlines."""
    seen = Counter()
    owner = {}
    for f in GEO:
        svc = AREAS[f["properties"]["LAD26CD"]]["service_code"] or AREAS[f["properties"]["LAD26CD"]]["nation"]
        for r in rings(f["geometry"]):
            for a, b in zip(r, r[1:]):
                key = tuple(sorted((tuple(round(c) for c in a), tuple(round(c) for c in b))))
                seen[key] += 1
                owner.setdefault(key, set()).add(svc)
    return [k for k in seen if seen[k] >= 2 and len(owner[k]) > 1]


EDGES = service_edges()


def draw_map(ax, frame, colours):
    """frame: (left, top, right, bottom) in pixels. colours: {service code: colour}. Returns (to_px, centroids)."""
    left, top, right, bottom = frame
    xs = [p[0] for f in GEO for r in rings(f["geometry"]) for p in r]
    minx, maxx, miny = min(xs), max(xs), 0
    s = min((right - left) / (maxx - minx), (bottom - top) / (TOP_Y - miny))
    x_off = right - (maxx - minx) * s
    px = lambda x: x_off + (x - minx) * s
    py = lambda y: top + (TOP_Y - y) * s
    sums = {}
    for f in GEO:
        info = AREAS[f["properties"]["LAD26CD"]]
        code = info["service_code"]
        c = colours.get(code, OTHER_ENGLAND) if code else OTHER_NATION
        for r in rings(f["geometry"]):
            if min(p[1] for p in r) >= TOP_Y:
                continue                                  # wholly above the cut: not drawn
            # Cut at the top edge (the map stops part-way up Scotland).
            poly = plt.Polygon([(px(a), py(min(b, TOP_Y))) for a, b in r], closed=True, fc=c, ec=c, lw=0.6, zorder=1)
            ax.add_patch(poly)
            key_ = code or info["nation"]
            sx, sy, k = sums.get(key_, (0, 0, 0))
            sums[key_] = (sx + sum(p[0] for p in r), sy + sum(p[1] for p in r), k + len(r))
    for (a, b) in EDGES:
        if a[1] > TOP_Y or b[1] > TOP_Y:
            continue
        ax.plot([px(a[0]), px(b[0])], [py(a[1]), py(b[1])], color=PAPER, lw=1.4, zorder=2, solid_capstyle="round")
    centroids = {c: (px(x / k), py(y / k)) for c, (x, y, k) in sums.items()}
    return (px, py), centroids


def slide(n, name, highlighted, colour, label_lines):
    """highlighted: list of service dicts; label_lines(service) -> (bold line, second line or None)."""
    fig, ax = canvas()
    y = headline(ax, wrap(wording(n, "Headline"), 28), size=46)
    text(ax, MARGIN, y - 14, wrap(SUBTITLE, 64), 21, color=INK2, linespacing=1.25)
    y += 2 * 21 * 1.39 * 1.25 + 14
    key = wording(n, "Key")
    text(ax, MARGIN, y, wrap(key, 60), 22, bold=True, color=INK, linespacing=1.2)
    y += (wrap(key, 60).count("\n") + 1) * 22 * 1.39 * 1.2 + 6
    note = wording(n, "Note")
    if note:
        text(ax, MARGIN, y, wrap(note, 64), 20, color=INK2)
        y += (wrap(note, 64).count("\n") + 1) * 20 * 1.39 + 6
    foot_top = 1272 - 24 * len(v1.textwrap.wrap(wording(n, "Footer"), 92)) - 22
    legend_top = foot_top - 150
    frame = (MARGIN, y + 10, RIGHT, legend_top - 16)
    codes = {s["code"] for s in highlighted}
    (px, py), centroids = draw_map(ax, frame, {c: colour for c in codes})
    # Labels for the highlighted services, in a column on the left, in map order (north first)
    order = sorted(highlighted, key=lambda s: centroids[s["code"]][1])
    leaders = []
    map_left = px(min(p[0] for f in GEO for r in rings(f["geometry"]) for p in r))
    column_right = map_left - 20
    slot_top, slot_bottom = frame[1] + 150, frame[3] - 90
    for i, s in enumerate(order):
        cx, cy = centroids[s["code"]]
        first, second = label_lines(s)
        ly = slot_top + i * (slot_bottom - slot_top) / 2
        text(ax, MARGIN, ly, first, 24, bold=True, color=colour)
        if second:
            text(ax, MARGIN, ly + 36, second.replace(", ", ",\n"), 20, color=INK, linespacing=1.15)
        ax.plot([column_right, cx], [ly + 16, cy], color=INK, lw=1, zorder=3)
        leaders.append(((column_right, ly + 16), (cx, cy)))
        ax.scatter([cx], [cy], s=36, color=INK, zorder=4)
    # Scotland, Wales and Northern Ireland: named on the map (explained in the legend), each placed at the
    # first spot near its middle that no leader line crosses.
    def crosses(box, seg):
        (x0, y0, x1, y1), ((ax_, ay), (bx, by)) = box, seg
        return any(x0 <= ax_ + (bx - ax_) * t / 50 <= x1 and y0 <= ay + (by - ay) * t / 50 <= y1 for t in range(51))
    for nation, (nx, ny) in (("Scotland", (px(260_000), frame[1] + 22)), ("Wales", centroids["Wales"]),
                             ("Northern Ireland", centroids["Northern Ireland"])):
        width = len(nation) * 8.6
        for dx, dy in ((0, 0), (-30, 0), (-30, -34), (-30, 34), (0, -34), (0, 34), (-50, -60), (0, 60), (0, 90)):
            box = (nx + dx - width / 2 - 14, ny + dy - 20, nx + dx + width / 2 + 14, ny + dy + 20)
            if not any(crosses(box, seg) for seg in leaders):
                break
        label = ax.text(nx + dx, ny + dy - 9, nation, fontproperties=R, fontsize=16, color=INK3, ha="center", va="top", zorder=5)
        label.set_path_effects([patheffects.withStroke(linewidth=6, foreground=OTHER_NATION)])
    # Legend
    items = [(colour, wording(n, "Legend")), (OTHER_ENGLAND, "Other English ambulance services"),
             (OTHER_NATION, "Scotland, Wales, Northern Ireland: own ambulance services, measured differently, not shown")]
    ly = legend_top
    for c, lab in items:
        ax.add_patch(plt.Rectangle((MARGIN, ly + 3), 24, 24, color=c))
        lab = wrap(lab, 70)
        text(ax, MARGIN + 36, ly, lab, 19, color=INK2, linespacing=1.15)
        ly += 36 + lab.count("\n") * 25
    footer(ax, wording(n, "Footer"))
    before = len(PROBLEMS)
    check(fig, ax, name)
    # The nation names sit on their own (pale grey) areas on purpose; anything else is a real problem.
    PROBLEMS[before:] = [p for p in PROBLEMS[before:]
                         if not re.match(rf"{name}: '(Scotland|Wales|Northern Ireland)' touches a shape$", p)]
    save(fig, OUT / f"{name}.png")


def now_label(s):
    return f"{s['name']}: {minutes(s['now_minutes'])} min", None


def change_label(s):
    return s["name"], f"{minutes(s['last_year_minutes'])} min last year, {minutes(s['this_year_minutes'])} min this year"


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    slide(1, "1-longest", F["1_longest_now"], CLAY, now_label)
    slide(2, "2-fastest", F["2_shortest_now"], GREEN, now_label)
    slide(3, "3-improved", F["3_most_improved"], GREEN, change_label)
    slide(4, "4-worse", F["4_least_improved"], CLAY, change_label)
    print("drew", sorted(p.name for p in OUT.glob("*.png")))
    print("layout problems:", len(PROBLEMS))
    for p in PROBLEMS:
        print("  " + p)
