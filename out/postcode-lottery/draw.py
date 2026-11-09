"""Postcode lottery, v1 charts: no headlines, just labels, values, units and a source footer (The Waiting Times).

Run from the project folder, after analyse.py:
    PYTHONPATH=skills/leo-infographic/scripts .venv-slides/bin/python -W ignore out/postcode-lottery/draw.py
Every value is read from facts.json. Writes charts/1-gaps, 2-dot-strip, 3-map, 4-neighbours, 5-persistence (.png, .svg)
and charts/alt-text.md. Nothing is under 16 pt (22 px).
"""
import importlib.util
import json
import math
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
_spec = importlib.util.spec_from_file_location("draw_v1", PROJECT / "out/linkedin-2026-08/draw.py")
v1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(v1)
from slides import canvas, text, plt, wordmark, R, B, PAPER, INK, INK2, INK3, LINE, GREEN, CLAY, GREY, MARGIN, W  # noqa: E402

F = json.loads((HERE / "facts.json").read_text())
OUT = HERE / "charts"
RIGHT = W - MARGIN
MIN_PT = 16
PROBLEMS = v1.PROBLEMS
BRAND = "The Waiting Times"
LEAD = F["lead"]["dept"]
DEPTS = F["departments"]
SHORT = {"Bath and North East Somerset, Swindon and Wiltshire": "Bath, Swindon and Wiltshire",
         "Bristol, North Somerset and South Gloucestershire": "Bristol, N Somerset and S Glos",
         "Leicester, Leicestershire and Rutland": "Leicester, Leics and Rutland",
         "Cornwall and the Isles of Scilly": "Cornwall", "Staffordshire and Stoke-on-Trent": "Staffs and Stoke-on-Trent",
         "Shropshire, Telford and Wrekin": "Shropshire, Telford and Wrekin"}
SRC = "Source: NHS England referral to treatment statistics."
GAPS_UNIT = "Typical total wait for people treated, in weeks: best and worst local area in each department"
B_MEASURE = ("Typical total wait for people treated with an operation or procedure (the median of completed admitted waits), "
             "June to August 2026, by where patients live.")
ONS = ("Boundaries: Source: Office for National Statistics licensed under the Open Government Licence v.3.0. "
       "Contains OS data © Crown copyright and database right 2026.")


def short(n):
    return SHORT.get(n, n)


def dept_label(code):
    d = DEPTS[code]
    same = d["plain"].replace(",", "").lower() == d["nhs"].replace(",", "").lower()
    return d["plain"] if same else f"{d['plain']} ({d['nhs'].lower()})"


def width(ax, s, size, bold=False):
    t = ax.text(0, 0, s, fontproperties=B if bold else R, fontsize=size)
    w = t.get_window_extent(ax.figure.canvas.get_renderer()).width
    t.remove()
    return w


def wrap_px(ax, s, size, max_w, bold=False):
    lines, line = [], ""
    for word in s.split():
        trial = f"{line} {word}".strip()
        if line and width(ax, trial, size, bold) > max_w:
            lines.append(line); line = word
        else:
            line = trial
    return "\n".join(lines + [line])


def footer(ax, *paragraphs):
    lines = [l for p in paragraphs for l in wrap_px(ax, p, MIN_PT, RIGHT - MARGIN).split("\n")]
    top = 1262 - 26 * len(lines)
    ax.plot([MARGIN, RIGHT], [top - 18, top - 18], color=LINE, lw=1)
    for i, l in enumerate(lines):
        text(ax, MARGIN, top + i * 26, l, MIN_PT, color=INK3)
    wordmark(ax, BRAND)
    return top - 18


def unit_label(ax, s):
    """The chart's unit line at the top (a label, not a headline)."""
    s = wrap_px(ax, s, 22, RIGHT - MARGIN, bold=True)
    text(ax, MARGIN, 80, s, 22, bold=True, color=INK, linespacing=1.2)
    return 80 + 22 * 1.39 * 1.2 * (s.count("\n") + 1) + 24


def save(fig, ax, name, shapes=True):
    if shapes:
        v1.check(fig, ax, name)
    else:                                   # maps: margins and text-on-text only (polygon boxes overlap everything)
        patches = list(ax.patches)
        for p in patches:
            p.remove()
        v1.check(fig, ax, name)
        for p in patches:
            ax.add_patch(p)
    small = [t.get_text()[:20] for t in ax.texts if t.get_text().strip() and t.get_fontsize() < MIN_PT]
    if small:
        PROBLEMS.append(f"{name}: text under {MIN_PT} pt: {small}")
    fig.savefig(OUT / f"{name}.png", facecolor=PAPER)
    fig.savefig(OUT / f"{name}.svg", facecolor=PAPER)
    plt.close(fig)


# ---------- 1. Departments ranked by gap ----------

def gaps_chart():
    g = F["gaps"]["b_admitted_median_weeks"]
    rows = sorted(((c, r) for c, r in g.items() if r["areas"] >= 20), key=lambda kv: -kv[1]["gap"])
    few = [DEPTS[c]["plain"].lower() for c, r in g.items() if r["areas"] < 20]
    fig, ax = canvas()
    y = unit_label(ax, GAPS_UNIT)
    foot = footer(ax, B_MEASURE + f" Departments with at least 20 areas that had 150 or more people treated ({' and '.join(few)} "
                  "have fewer, so aren't shown).", SRC)
    x0, x1 = MARGIN + 6, RIGHT - 60
    vmax = 60
    sx = lambda v: x0 + v / vmax * (x1 - x0)
    step = (foot - 40 - y) / len(rows)
    for i, (code, r) in enumerate(rows):
        ry = y + i * step
        text(ax, MARGIN, ry, f"{dept_label(code)}: {r['gap']:.0f} weeks apart", MIN_PT, bold=True, color=INK)
        ly = ry + round(MIN_PT * 2.4)                 # rows scale with the type size
        ax.plot([sx(r["best_value"]), sx(r["worst_value"])], [ly, ly], color=INK3, lw=2, zorder=2)
        ax.scatter([sx(r["best_value"])], [ly], s=110, color=GREEN, zorder=3, linewidths=0)
        ax.scatter([sx(r["worst_value"])], [ly], s=110, color=CLAY, zorder=3, linewidths=0)
        text(ax, sx(r["worst_value"]) + 14, ly - 12, f"{r['worst_value']:.0f}", MIN_PT, bold=True, color=CLAY)
        if sx(r["best_value"]) - 14 - width(ax, f"{r['best_value']:.0f}", MIN_PT, True) >= MARGIN:
            text(ax, sx(r["best_value"]) - 14, ly - 12, f"{r['best_value']:.0f}", MIN_PT, bold=True, color=GREEN, ha="right")
        names = f"{short(r['best'])} {r['best_value']:.0f}  ·  {short(r['worst'])} {r['worst_value']:.0f}"
        text(ax, MARGIN, ly + round(MIN_PT * 0.95), names, MIN_PT, color=INK2)
    save(fig, ax, "1-gaps")


# ---------- 2. Dot strip for the lead department ----------

def dot_strip():
    vals = F["values"]["b_now"][LEAD]
    fig, ax = canvas()
    y = unit_label(ax, f"{dept_label(LEAD)}: typical total wait for people treated, in weeks, each local area")
    n_excl = 36 - len(vals)
    foot = footer(ax, B_MEASURE + f" Each dot is one local area; {n_excl} of the 36 areas are left out (fewer than 150 people "
                  "treated, or hospital figures missing).", SRC)
    x0, x1 = MARGIN + 20, RIGHT - 20
    vmax = 60
    sx = lambda v: x0 + v / vmax * (x1 - x0)
    base = (y + foot) / 2 + 60
    ax.plot([x0, x1], [base + 40, base + 40], color=LINE, lw=2)
    for v in range(0, vmax + 1, 10):
        ax.plot([sx(v)] * 2, [base + 32, base + 48], color=LINE, lw=2)
        text(ax, sx(v), base + 58, str(v), MIN_PT + 2, color=INK3, ha="center")
    text(ax, (x0 + x1) / 2, base + 96, "weeks", MIN_PT + 2, color=INK3, ha="center")
    best, worst = min(vals.values()), max(vals.values())
    placed = []
    for area, v in sorted(vals.items(), key=lambda kv: kv[1]):
        x, yy = sx(v), base
        while any(abs(x - px) < 22 and abs(yy - py) < 22 for px, py in placed):
            yy -= 24
        placed.append((x, yy))
        c = GREEN if v == best else CLAY if v == worst else GREY
        ax.scatter([x], [yy], s=330, color=c, zorder=5 if c != GREY else 3, edgecolors=PAPER, linewidths=1.5)
    top_y = min(py for _, py in placed)
    for area in (a for a, v in vals.items() if v in (best, worst)):
        v = vals[area]
        lab = wrap_px(ax, short(area), 20, 330, bold=True) + f"\n{v:.0f} weeks"
        text(ax, sx(v), top_y - 150, lab, 20, bold=True, color=GREEN if v == best else CLAY,
             ha="left" if v == best else "right", linespacing=1.1)
        ax.plot([sx(v), sx(v)], [top_y - 150 + 22 * 1.39 * 1.1 * (lab.count("\n") + 1) + 6, base - 16 - (base - [py for px, py in placed if abs(px - sx(v)) < 1][0])],
                color=INK3, lw=1, zorder=2)
    save(fig, ax, "2-dot-strip")


# ---------- 3. Map ----------

def rings(geom):
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    return [p[0] for p in polys]


def map_chart():
    vals = {k.lower(): v for k, v in F["values"]["b_now"][LEAD].items()}
    lo, hi = min(vals.values()), max(vals.values())
    def shade(v):      # shorter waits darker green
        light, dark = (0xDF, 0xEA, 0xE1), (0x1F, 0x50, 0x3A)
        t = max(0.0, min(1.0, (hi - v) / (hi - lo)))
        return "#" + "".join(f"{round(a + (b - a) * t):02X}" for a, b in zip(light, dark))
    geo = json.loads((PROJECT / "data/raw/icb_boundaries/icb_2026_bsc.geojson").read_text())["features"]
    fig, ax = canvas()
    y = unit_label(ax, f"{dept_label(LEAD)}: typical total wait for people treated, in weeks, by local area")
    foot = footer(ax, B_MEASURE, SRC, ONS)
    # key
    for i in range(60):
        ax.add_patch(plt.Rectangle((MARGIN + i * 4, y + 6), 4, 22, color=shade(hi - (hi - lo) * i / 59)))
    text(ax, MARGIN, y + 34, f"{hi:.0f} weeks", MIN_PT, color=INK3)
    text(ax, MARGIN + 240, y + 34, f"{lo:.0f}", MIN_PT, color=INK3, ha="right")
    ax.add_patch(plt.Rectangle((MARGIN + 290, y + 6), 22, 22, color=GREY))
    text(ax, MARGIN + 322, y + 4, "no figure: too few treated, or hospital figures missing", MIN_PT, color=INK2)
    xs = [p[0] for f in geo for r in rings(f["geometry"]) for p in r]
    ys = [p[1] for f in geo for r in rings(f["geometry"]) for p in r]
    minx, maxx, miny, maxy = min(xs), max(xs), min(ys), max(ys)
    box_top, box_bottom = y + 90, foot - 24
    s = (box_bottom - box_top) / (maxy - miny)
    left = RIGHT - (maxx - minx) * s
    px = lambda v: left + (v - minx) * s
    py = lambda v: box_top + (maxy - v) * s
    cent = {}
    for f in geo:
        nm = re.sub(r"^NHS |\s*Integrated Care Board$", "", f["properties"]["ICB26NM"], flags=re.I).strip().lower()
        c = shade(vals[nm]) if nm in vals else GREY
        big = max(rings(f["geometry"]), key=len)
        for r in rings(f["geometry"]):
            ax.add_patch(plt.Polygon([(px(a), py(b)) for a, b in r], closed=True, fc=c, ec=PAPER, lw=0.8, zorder=1))
        cent[nm] = (sum(px(p[0]) for p in big) / len(big), sum(py(p[1]) for p in big) / len(big))
    best = min(vals, key=vals.get); worst = max(vals, key=vals.get)
    original = {k.lower(): k for k in F["values"]["b_now"][LEAD]}
    for i, (key, col) in enumerate(((best, GREEN), (worst, CLAY))):
        ty = box_top + 40 + i * 230
        lab = wrap_px(ax, short(original[key]), 20, 280, bold=True)
        n = lab.count("\n") + 1
        text(ax, MARGIN, ty, lab, 20, bold=True, color=INK, linespacing=1.1)
        text(ax, MARGIN, ty + 30 * n + 2, f"{vals[key]:.0f} weeks", 20, bold=True, color=col)
        cx, cy = cent[key]
        ax.plot([MARGIN + 290, cx], [ty + 14, cy], color=INK, lw=1, zorder=3)
        ax.scatter([cx], [cy], s=30, color=INK, zorder=4)
    save(fig, ax, "3-map", shapes=False)


# ---------- 4. The worst neighbouring pair ----------

def neighbours_chart():
    pair = next(e for e in F["top5"]["b_admitted_median_weeks"] if e["dept"] == LEAD)["neighbours"]
    fig, ax = canvas()
    y = unit_label(ax, f"{dept_label(LEAD)}: typical total wait for people treated, in weeks, in two neighbouring areas")
    foot = footer(ax, B_MEASURE + " The two areas share a border.", SRC)
    rows = [(pair["better"], pair["better_value"], GREEN), (pair["worse"], pair["worse_value"], CLAY)]
    vmax = 60
    bar_full = RIGHT - MARGIN - 200
    mid = y + 140
    for i, (nm, v, c) in enumerate(rows):
        ry = mid + i * 170
        text(ax, MARGIN, ry, short(nm), 26, bold=True, color=INK)
        ax.add_patch(plt.Rectangle((MARGIN, ry + 50), bar_full * v / vmax, 56, color=c, lw=0))
        text(ax, MARGIN + bar_full * v / vmax + 14, ry + 56, f"{v:.0f} weeks", 26, bold=True, color=c)
    text(ax, MARGIN, mid + 360, f"{pair['gap']:.0f} weeks apart, about {pair['gap'] / (52 / 12):.0f} months.", 22, color=INK2)
    save(fig, ax, "4-neighbours")


# ---------- 5. Persistence ----------

def persistence_chart():
    p = F["persistence"]["b_admitted_median_weeks"][LEAD]
    series = [(m, v) for m, v in p["by_month"].items() if v is not None]
    fig, ax = canvas()
    y = unit_label(ax, f"{dept_label(LEAD)}: gap in weeks between the best and worst local area, each month")
    foot = footer(ax, "Gap in the typical total wait for people treated with an operation or procedure (median of completed "
                      "admitted waits, three months to each month), best area against worst, by where patients live, "
                      "September 2024 to August 2026.", SRC)
    x0, x1 = MARGIN + 50, RIGHT - 40
    top, base = y + 60, foot - 90
    vmax = 60
    sy = lambda v: base - v / vmax * (base - top)
    sx = lambda i: x0 + i / (len(series) - 1) * (x1 - x0)
    for v in range(0, vmax + 1, 10):
        ax.plot([x0, x1], [sy(v)] * 2, color=LINE, lw=1, zorder=0)
        text(ax, x0 - 10, sy(v) - 12, str(v), MIN_PT, color=INK3, ha="right")
    ax.plot([sx(i) for i in range(len(series))], [sy(v) for _, v in series], color=GREEN, lw=3.5, zorder=3)
    for i, (m, v) in enumerate(series):
        if m[5:] in ("01",) or i in (0, len(series) - 1):
            lab = {0: "Sep\n2024", len(series) - 1: "Aug\n2026"}.get(i, m[:4])
            text(ax, sx(i), base + 12, lab, MIN_PT, color=INK3, ha="center", linespacing=1.0)
    for i in (0, len(series) - 1):
        v = series[i][1]
        ax.scatter([sx(i)], [sy(v)], s=90, color=CLAY if i else INK, zorder=4, linewidths=0)
        text(ax, sx(i) + (12 if i == 0 else -12), sy(v) - 40, f"{v:.0f} weeks", MIN_PT + 2, bold=True,
             color=CLAY if i else INK, ha="left" if i == 0 else "right")
    lo_i = min(range(len(series)), key=lambda i: series[i][1])
    text(ax, sx(lo_i), sy(series[lo_i][1]) + 16, f"lowest {series[lo_i][1]:.0f}", MIN_PT, color=INK2, ha="center")
    save(fig, ax, "5-persistence")


def alt_text():
    g = F["gaps"]["b_admitted_median_weeks"]
    top = sorted(g.items(), key=lambda kv: -kv[1]["gap"])
    lead = g[LEAD]
    pair = next(e for e in F["top5"]["b_admitted_median_weeks"] if e["dept"] == LEAD)["neighbours"]
    p = F["persistence"]["b_admitted_median_weeks"][LEAD]
    vals = F["values"]["b_now"][LEAD]
    lines = [
        "# Alt text, postcode lottery v1 charts", "",
        f"1. A chart of {len(top)} hospital departments ranked by the gap between the local areas with the shortest and longest typical "
        f"total wait for people treated, June to August 2026, led by mouth and jaw at {lead['gap']:.0f} weeks ({lead['best']} "
        f"{lead['best_value']:.0f} weeks, {lead['worst']} {lead['worst_value']:.0f} weeks) and ending with skin at "
        f"{g['C_330']['gap']:.0f} weeks.",
        f"2. A dot strip of {len(vals)} local areas' typical total wait for people treated in mouth and jaw (oral surgery), June to "
        f"August 2026, from {lead['best_value']:.0f} weeks in {lead['best']} to {lead['worst_value']:.0f} weeks in {lead['worst']}.",
        f"3. A map of England's 36 local areas shaded by the typical total wait for people treated in mouth and jaw (oral surgery), "
        f"June to August 2026, shortest in {lead['best']} ({lead['best_value']:.0f} weeks) and longest in {lead['worst']} "
        f"({lead['worst_value']:.0f} weeks), with {36 - len(vals)} areas in grey where there is no figure.",
        f"4. Two bars compare neighbouring areas' typical total wait for people treated in mouth and jaw (oral surgery), June to "
        f"August 2026: {pair['better']} {pair['better_value']:.0f} weeks and {pair['worse']} {pair['worse_value']:.0f} weeks.",
        f"5. A line shows the gap in typical total wait for mouth and jaw (oral surgery) treatment between the best and worst local "
        f"area each month from September 2024 to August 2026, between {p['min']:.0f} and {p['max']:.0f} weeks throughout and "
        f"{list(p['by_month'].values())[-1]:.0f} weeks in August 2026.",
    ]
    (OUT / "alt-text.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    gaps_chart(); dot_strip(); map_chart(); neighbours_chart(); persistence_chart(); alt_text()
    print("layout problems:", len(PROBLEMS))
    for p in PROBLEMS:
        print("  " + p)
