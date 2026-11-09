"""Postcode lottery v2: the core visuals, no titles (headline zone left blank), footers only. The Waiting Times house style.

Run from the project folder, after correlate_v2.py:
    PYTHONPATH=.venv-slides/lib/python3.9/site-packages:skills/leo-infographic/scripts /usr/bin/python3 -W ignore \
        out/postcode-lottery-v2/draw_pl2.py
Every value is read from facts.json. Each picture is drawn twice: feed (1080x1350) and web (1600x900), as PNG and SVG,
into charts/feed and charts/web, with alt text in charts/alt-text.md. A layout check flags text past the margins, text on
text and text on shapes; the count is printed at the end.
"""
import json
import re
from pathlib import Path

import numpy as np
from slides import plt, text, wordmark, R, B, PAPER, INK, INK2, INK3, LINE, GREEN, CLAY, GREY  # noqa: E402

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
F = json.loads(((HERE / "facts.json") if (HERE / "facts.json").exists() else (HERE / "facts_core.json")).read_text())
OUT = HERE / "charts"
BRAND = "The Waiting Times"
M = 80
SIZES = {"feed": (1080, 1350, 300), "web": (1600, 900, 170)}     # width, height, top of the content (headline zone above)
FOOT = {"feed": 16, "web": 15}
LABEL = {"feed": 21, "web": 19}
SRC = "Source: NHS England, referral to treatment (RTT) waiting times, Full CSV extracts."
ONS = ("Boundaries: Source: Office for National Statistics licensed under the Open Government Licence v.3.0. "
       "Contains OS data © Crown copyright and database right 2026.")
BASIS = ("By where patients live (today's 36 local NHS areas, ICBs). Waits, not people. Areas need 1,000+ waits and "
         "complete hospital figures (hospitals that sent none held 2% or less of the waits).")
CAVEAT = "36 areas (fewer where figures are missing), one month: an association, not a cause."
SHORT = {"Bath and North East Somerset, Swindon and Wiltshire": "Bath, Swindon and Wiltshire",
         "Bristol, North Somerset and South Gloucestershire": "Bristol, N Somerset and S Glos",
         "Leicester, Leicestershire and Rutland": "Leicester, Leics and Rutland",
         "Cornwall and the Isles of Scilly": "Cornwall and Scilly", "Staffordshire and Stoke-on-Trent": "Staffs and Stoke",
         "North East and North Cumbria": "North East and N Cumbria", "Herefordshire and Worcestershire": "Herefordshire and Worcs",
         "Shropshire, Telford and Wrekin": "Shropshire, Telford, Wrekin", "Humber and North Yorkshire": "Humber and N Yorkshire",
         "Hampshire and Isle of Wight": "Hampshire and IoW", "Nottingham and Nottinghamshire": "Nottingham and Notts",
         "Coventry and Warwickshire": "Coventry and Warwicks"}
PROBLEMS, ALT = [], {}
DEPT = F["departments"]


def short(n):
    return SHORT.get(n, n)


def full_names(names):
    used = sorted({n for n in names if n in SHORT})
    return ("Short names: " + "; ".join(f"{SHORT[n]} = {n}" for n in used) + ".") if used else ""


def dept_label(code):
    d = DEPT[code]
    same = d["plain"].replace(",", "").lower() == d["nhs"].replace(",", "").lower()
    return d["plain"] if same else f"{d['plain']} ({d['nhs'].lower()})"


# ----------------------------------------------------------------------------------------------- frame

class Frame:
    def __init__(self, kind):
        self.kind = kind
        self.W, self.H, self.top = SIZES[kind]
        self.R = self.W - M
        self.fig = plt.figure(figsize=(self.W / 100, self.H / 100), dpi=100)
        self.fig.patch.set_facecolor(PAPER)
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, self.W)
        self.ax.set_ylim(self.H, 0)
        self.ax.axis("off")
        self.foot_top = None

    def width(self, s, size, bold=False):
        t = self.ax.text(0, 0, s, fontproperties=B if bold else R, fontsize=size)
        w = t.get_window_extent(self.fig.canvas.get_renderer()).width
        t.remove()
        return w

    def wrap(self, s, size, max_w, bold=False):
        lines, line = [], ""
        for word in s.split():
            trial = f"{line} {word}".strip()
            if line and self.width(trial, size, bold) > max_w:
                lines.append(line)
                line = word
            else:
                line = trial
        return "\n".join(lines + [line])

    def footer(self, *paras):
        size = FOOT[self.kind]
        step = size * 1.62
        lines = [l for p in paras if p for l in self.wrap(p, size, self.R - M).split("\n")]
        bottom = self.H - 92 if self.kind == "feed" else self.H - 70
        top = bottom - step * len(lines)
        self.ax.plot([M, self.R], [top - 16, top - 16], color=LINE, lw=1)
        for i, l in enumerate(lines):
            self.ax.text(M, top + i * step + size * 1.1, l, fontproperties=R, fontsize=size, color=INK3, va="baseline")
        wordmark(self.ax, BRAND, y=self.H - 62 if self.kind == "feed" else self.H - 50, size=24 if self.kind == "feed" else 21)
        self.foot_top = top - 16
        return top - 16

    def check(self, name, shapes=True):
        fig, ax = self.fig, self.ax
        fig.canvas.draw()
        r = fig.canvas.get_renderer()
        to_px = lambda bb: (bb.x0, self.H - bb.y1, bb.x1, self.H - bb.y0)
        boxes = [(t.get_text(), to_px(t.get_window_extent(r))) for t in ax.texts if t.get_text().strip()]
        for s, (x0, y0, x1, y1) in boxes:
            if x0 < M - 2 or x1 > self.R + 2 or y1 > self.H - 10:
                PROBLEMS.append(f"{name}: '{s[:30]}' past the margin ({x0:.0f}-{x1:.0f})")
            if self.foot_top and y0 < self.foot_top < y1 and not s.startswith(BRAND):
                PROBLEMS.append(f"{name}: '{s[:30]}' crosses the footer line")
        for i, (a, A_) in enumerate(boxes):
            for b, Bx in boxes[i + 1:]:
                if A_[0] < Bx[2] - 1 and Bx[0] < A_[2] - 1 and A_[1] < Bx[3] - 1 and Bx[1] < A_[3] - 1 and b != ".":
                    PROBLEMS.append(f"{name}: '{a[:25]}' overlaps '{b[:25]}'")
        if shapes:
            shp = []
            for coll in ax.collections:
                for x, y in coll.get_offsets():
                    shp.append((x - 8, y - 8, x + 8, y + 8))
            for p in ax.patches:
                if getattr(p, "_skip_check", False):
                    continue
                shp.append(to_px(p.get_extents()))
            for s, (x0, y0, x1, y1) in boxes:
                for a0, b0, a1, b1 in shp:
                    if x0 < a1 - 1 and a0 < x1 - 1 and y0 < b1 - 1 and b0 < y1 - 1:
                        if not (a0 <= x0 and x1 <= a1 and b0 <= y0 and y1 <= b1):
                            PROBLEMS.append(f"{name}: '{s[:25]}' touches a shape")
                            break

    def save(self, name, alt, shapes=True):
        self.check(f"{self.kind}/{name}", shapes)
        small = [t.get_text()[:20] for t in self.ax.texts if t.get_text().strip() and t.get_fontsize() < FOOT[self.kind]]
        if small:
            PROBLEMS.append(f"{self.kind}/{name}: text under {FOOT[self.kind]} pt: {small}")
        folder = OUT / self.kind
        folder.mkdir(parents=True, exist_ok=True)
        self.fig.savefig(folder / f"{name}.png", facecolor=PAPER)
        self.fig.savefig(folder / f"{name}.svg", facecolor=PAPER)
        plt.close(self.fig)
        ALT[f"{self.kind}/{name}"] = alt


# ----------------------------------------------------------------------------------------------- map helpers

GEO = json.loads((PROJECT / "data/raw/icb_boundaries/icb_2026_bsc.geojson").read_text())["features"]
CODE_NAME = {v: k for k, v in F["area_codes"].items()}


def rings(geom):
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    return [p[0] for p in polys]


def map_frame(top, bottom, right, left_limit=None):
    xs = [p[0] for f in GEO for r in rings(f["geometry"]) for p in r]
    ys = [p[1] for f in GEO for r in rings(f["geometry"]) for p in r]
    minx, maxx, miny, maxy = min(xs), max(xs), min(ys), max(ys)
    s_ = (bottom - top) / (maxy - miny)
    if left_limit is not None and right - (maxx - minx) * s_ < left_limit:
        s_ = (right - left_limit) / (maxx - minx)
    left = right - (maxx - minx) * s_
    px = lambda v: left + (v - minx) * s_
    py = lambda v: top + (maxy - v) * s_
    cent = {}
    for f in GEO:
        big = max(rings(f["geometry"]), key=len)
        cent[CODE_NAME[f["properties"]["ICB26CD"]]] = (sum(px(p[0]) for p in big) / len(big), sum(py(p[1]) for p in big) / len(big))
    return px, py, cent, (left, right)


def draw_map(fr, px, py, colour_of):
    for f in GEO:
        nm = CODE_NAME[f["properties"]["ICB26CD"]]
        for r in rings(f["geometry"]):
            p = plt.Polygon([(px(a), py(b)) for a, b in r], closed=True, fc=colour_of(nm), ec=PAPER, lw=0.8, zorder=1)
            p._skip_check = True
            fr.ax.add_patch(p)


def ramp(lo, hi, light, dark):
    def shade(v):
        t = max(0.0, min(1.0, (v - lo) / (hi - lo)))
        return "#" + "".join(f"{round(a + (b - a) * t):02X}" for a, b in zip(light, dark))
    return shade


LIGHT_G, DARK_G = (0xE4, 0xEC, 0xE3), (0x1F, 0x50, 0x3A)
LIGHT_C, DARK_C = (0xF4, 0xE6, 0xD6), (0xB0, 0x3E, 0x1A)


def key(fr, x, y, shade, lo, hi, lo_lab, hi_lab, nodata="no figure"):
    lab = LABEL[fr.kind] - 2
    for i in range(60):
        p = plt.Rectangle((x + i * 4, y), 4, 24, color=shade(lo + (hi - lo) * i / 59))
        p._skip_check = True
        fr.ax.add_patch(p)
    text(fr.ax, x, y + 32, lo_lab, lab, color=INK2)
    text(fr.ax, x + 240, y + 32, hi_lab, lab, color=INK2, ha="right")
    if nodata:
        p = plt.Rectangle((x + 280, y), 24, 24, color=GREY)
        p._skip_check = True
        fr.ax.add_patch(p)
        text(fr.ax, x + 312, y - 2, nodata, lab, color=INK2)


def pct(v, dp=1):
    return "<0.1%" if v < 0.05 else f"{v:.{dp}f}%"


# ----------------------------------------------------------------------------------------------- 1. top five lotteries

def lotteries(kind):
    s1 = F["s1_lotteries"]
    top = s1["top5"]
    vals = s1["values"]["a_now"]
    fr = Frame(kind)
    names = []
    for e in top:
        names += [e["a"]["best"], e["a"]["worst"]]
    foot = fr.footer("Share of each department's waits still on the list that had lasted 18 weeks or less, August 2026. "
                     "Each dot is a local area; green the best, clay the worst. The five departments with the biggest gap "
                     "between best and worst area.", BASIS, full_names(names), SRC)
    lo, hi = 30, 100
    x0, x1 = (M, fr.R) if kind == "feed" else (M + 400, fr.R)
    sc = lambda v: x0 + (v - lo) / (hi - lo) * (x1 - x0)
    axis_h = 70
    row_h = (foot - 30 - axis_h - fr.top) / 5
    lab = LABEL[kind]
    for i, e in enumerate(top):
        y = fr.top + i * row_h
        d = e["dept"]
        if kind == "feed":
            text(fr.ax, M, y, dept_label(d), lab + 1, bold=True, color=INK)
            sy = y + lab * 2.1
        else:
            text(fr.ax, M, y + 2, fr.wrap(dept_label(d), lab + 1, 380, True), lab + 1, bold=True, color=INK, linespacing=1.1)
            sy = y + 16
        fr.ax.plot([x0, x1], [sy, sy], color=LINE, lw=1.5, zorder=1)
        others = [v for k, v in vals[d].items() if k not in (e["a"]["best"], e["a"]["worst"])]
        fr.ax.scatter([sc(v) for v in others], [sy] * len(others), s=110 if kind == "feed" else 90, color=GREY,
                      edgecolors=PAPER, linewidths=1, zorder=3)
        bx, wx = sc(e["a"]["best_value"]), sc(e["a"]["worst_value"])
        fr.ax.scatter([bx], [sy], s=300, color=GREEN, edgecolors=PAPER, linewidths=1.5, zorder=5)
        fr.ax.scatter([wx], [sy], s=300, color=CLAY, edgecolors=PAPER, linewidths=1.5, zorder=5)
        btxt = f"{short(e['a']['best'])} {e['a']['best_value']:.1f}%"
        wtxt = f"{short(e['a']['worst'])} {e['a']['worst_value']:.1f}%"
        ty = sy + 13
        bw, ww = fr.width(btxt, lab - 2, True), fr.width(wtxt, lab - 2, True)
        wl = max(wx - 14, x0)
        br = min(bx + 14, fr.R)
        clash = br - bw < wl + ww + 24
        text(fr.ax, wl, ty, wtxt, lab - 2, bold=True, color=CLAY)
        text(fr.ax, br, ty + (lab * 1.32 if clash else 0), btxt, lab - 2, bold=True, color=GREEN, ha="right")
    ay = foot - 30 - axis_h + 10
    fr.ax.plot([x0, x1], [ay, ay], color=LINE, lw=1)
    for v in range(lo, hi + 1, 10):
        fr.ax.plot([sc(v)] * 2, [ay - 6, ay + 6], color=LINE, lw=1)
        text(fr.ax, sc(v), ay + 12, f"{v}", lab - 3, color=INK3, ha="center" if lo < v < hi else ("left" if v == lo else "right"))
    text(fr.ax, (x0 + x1) / 2, ay + 40, "out of every 100 waits, the number under 18 weeks", lab - 3, color=INK3, ha="center")
    listed = "; ".join(f"{e['plain']}: {e['a']['best']} {e['a']['best_value']}%, {e['a']['worst']} {e['a']['worst_value']}%"
                       for e in top)
    fr.save("1-top-five-lotteries",
            "Five rows of dots, one row per hospital department, each dot a local NHS area, showing the share of waits under "
            f"18 weeks in August 2026, best area in green and worst in clay. Best and worst: {listed}.", shapes=False)


# ----------------------------------------------------------------------------------------------- 2. maps

def overall_map(kind, measure):
    s2 = F["s2_overall_by_area"]["table"]
    col, col25 = ("a", "a_2025") if measure == "a" else ("c", "c_2025")
    vals = {r["area"]: r[col] for r in s2 if r[col] is not None}
    missing = [r["area"] for r in s2 if r[col] is None]
    if measure == "a":
        lo, hi = 55, 72
        shade = ramp(lo, hi, LIGHT_G, DARK_G)
        good = sorted(vals, key=lambda k: -vals[k])[:3]
        bad = sorted(vals, key=lambda k: vals[k])[:3]
        measure_line = "Share of all waits still on the list that had lasted 18 weeks or less, August 2026, all hospital departments."
        klo, khi = f"{lo}%", f"{hi}%"
        name = "2a-map-under-18-weeks"
        what = "share of waits under 18 weeks"
    else:
        lo, hi = 0, 5.5
        shade = ramp(lo, hi, LIGHT_C, DARK_C)
        good = sorted(vals, key=lambda k: vals[k])[:3]
        bad = sorted(vals, key=lambda k: -vals[k])[:3]
        measure_line = "Share of all waits still on the list that had lasted over a year (52 weeks), August 2026, all hospital departments."
        klo, khi = "0%", f"{hi:g}%"
        name = "2b-map-over-52-weeks"
        what = "share of waits over a year"
    fr = Frame(kind)
    foot = fr.footer(measure_line, BASIS.replace("1,000+ waits and ", ""),
                     "No figure: " + ", ".join(missing) + " (hospitals that sent no figures held over 2% of the area's waits).",
                     SRC, ONS)
    left_col = M + (360 if kind == "feed" else 520)
    px, py, cent, (mleft, mright) = map_frame(fr.top + (70 if kind == "feed" else 10), foot - 20, fr.R, left_limit=left_col + 40)
    draw_map(fr, px, py, lambda nm: shade(vals[nm]) if nm in vals else GREY)
    key(fr, M, fr.top, shade, lo, hi, klo, khi)
    lab = LABEL[kind]
    ry = fr.top + (90 if kind == "feed" else 70)
    groups = (("Highest", good, GREEN), ("Lowest", bad, CLAY)) if measure == "a" else (("Highest", bad, CLAY), ("Lowest", good, GREEN))
    block = (lab * 1.39 * 2 + 22) if kind == "feed" else lab * 2.4
    avail = foot - 30 - ry - 2 * lab * 2.2
    block = min(block, avail / 6)
    for title, keys, colour in groups:
        text(fr.ax, M, ry, title, lab, bold=True, color=colour)
        ry += lab * 2.0
        for k in sorted(keys, key=lambda k: cent[k][1]):
            v = pct(vals[k], 1 if measure == "a" else 2 if vals[k] < 1 else 1)
            if kind == "feed":
                text(fr.ax, M, ry, short(k), lab, bold=True, color=INK)
                text(fr.ax, M, ry + lab * 1.39, v, lab + 2, bold=True, color=colour)
                lx, ly = M + fr.width(short(k), lab, True) + 10, ry + lab * 0.7
            else:
                text(fr.ax, M, ry + 2, short(k), lab, bold=True, color=INK)
                text(fr.ax, left_col, ry, v, lab + 3, bold=True, color=colour, ha="right")
                lx, ly = left_col + 8, ry + lab * 0.75
            cx, cy = cent[k]
            fr.ax.plot([lx, cx], [ly, cy], color=INK, lw=0.8, zorder=3)
            fr.ax.scatter([cx], [cy], s=18, color=INK, zorder=4)
            ry += block
        ry += lab * 1.0
    listed = "; ".join(f"{k} {pct(vals[k], 2)}" for k in (bad + good))
    fr.save(name, f"A map of England's 36 local NHS areas shaded by the {what}, all hospital departments, August 2026. "
                  f"Labelled highest and lowest three: {listed}. Grey, no figure: {', '.join(missing)}.", shapes=False)
    ALT[f"{kind}/{name}"] += " " + full_names(list(vals))


# ----------------------------------------------------------------------------------------------- 3. neighbours

def neighbours(kind):
    pairs = F["s3_neighbours"]["top10_all_departments"][:5]
    fr = Frame(kind)
    names = [p["better"] for p in pairs] + [p["worse"] for p in pairs]
    foot = fr.footer("Share of all waits still on the list that had lasted 18 weeks or less, August 2026, all hospital departments: "
                     "the five pairs of neighbouring areas (sharing a border) with the biggest difference.",
                     BASIS.replace("1,000+ waits and ", ""), full_names(names), SRC, ONS)
    better = {p["better"] for p in pairs}
    worse = {p["worse"] for p in pairs}
    lab = LABEL[kind]
    if kind == "feed":
        map_top, map_bottom = fr.top - 40, fr.top + 270
        px, py, cent, _ = map_frame(map_top, map_bottom, fr.R)
        rows_top, rows_left, rows_right = map_bottom + 30, M, fr.R
    else:
        px, py, cent, (ml, mr) = map_frame(fr.top, foot - 20, M + 420)
        rows_top, rows_left, rows_right = fr.top, M + 470, fr.R
    draw_map(fr, px, py, lambda nm: GREEN if nm in better else CLAY if nm in worse else LINE)
    if kind == "feed":
        text(fr.ax, M, fr.top - 10, "On the map:", lab, bold=True, color=INK)
        text(fr.ax, M, fr.top + 30, "green, the better-off\nneighbour", lab, bold=True, color=GREEN, linespacing=1.1)
        text(fr.ax, M, fr.top + 110, "clay, the worse-off\nneighbour", lab, bold=True, color=CLAY, linespacing=1.1)
    row_h = (foot - 30 - rows_top) / 5
    name_w = 330 if kind == "feed" else 360
    bar_x0 = rows_left + name_w
    bar_w = rows_right - bar_x0 - 90
    bh = min(24, row_h * 0.25)
    for i, p in enumerate(pairs):
        y = rows_top + i * row_h
        for j, (nm, v, c) in enumerate(((p["better"], p["better_value"], GREEN), (p["worse"], p["worse_value"], CLAY))):
            yy = y + j * (bh + 10)
            text(fr.ax, rows_left, yy - 2, short(nm), lab - 2, bold=True, color=INK)
            bg = plt.Rectangle((bar_x0, yy), bar_w, bh, color=LINE, lw=0)
            bg._skip_check = True
            fr.ax.add_patch(bg)
            fr.ax.add_patch(plt.Rectangle((bar_x0, yy), bar_w * v / 100, bh, color=c, lw=0))
            text(fr.ax, bar_x0 + bar_w + 10, yy - 2, f"{v:.1f}%", lab - 1, bold=True, color=c)
    text(fr.ax, bar_x0, rows_top + 5 * row_h - 14, "bars run from 0 to 100 out of every 100 waits", lab - 4, color=INK3)
    listed = "; ".join(f"{p['better']} {p['better_value']}% and {p['worse']} {p['worse_value']}%" for p in pairs)
    fr.save("3-neighbours", "Five pairs of bars beside a small map of England, comparing neighbouring local NHS areas on the share "
                            f"of all waits under 18 weeks, August 2026. Better-off neighbour in green, worse-off in clay: {listed}.",
            shapes=False)


# ----------------------------------------------------------------------------------------------- 4. scatters

def scatter(kind, name, xs, ys, labels, xlab, ylab, foot_paras, alt, rho, n, ylim=None, xlim=None, label_ids=None,
            fit=True, xfmt="{:.0f}", yfmt="{:.0f}"):
    fr = Frame(kind)
    foot = fr.footer(*foot_paras)
    lab = LABEL[kind]
    x0, x1 = M + 70, fr.R - 20
    y0, y1 = fr.top + 10, foot - 110
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    xlo, xhi = xlim or (np.nanmin(xs), np.nanmax(xs))
    ylo, yhi = ylim or (np.nanmin(ys), np.nanmax(ys))
    padx, pady = (xhi - xlo) * 0.06, (yhi - ylo) * 0.08
    xlo, xhi, ylo, yhi = (max(0, xlo - padx) if xlo >= 0 else xlo - padx), xhi + padx, \
        (max(0, ylo - pady) if ylo >= 0 else ylo - pady), yhi + pady
    sx = lambda v: x0 + (v - xlo) / (xhi - xlo) * (x1 - x0)
    sy = lambda v: y1 - (v - ylo) / (yhi - ylo) * (y1 - y0)
    xt, yt = nice_ticks(xlo, xhi), nice_ticks(ylo, yhi)
    for t in xt:
        fr.ax.plot([sx(t)] * 2, [y1, y1 + 8], color=LINE, lw=1)
        text(fr.ax, sx(t), y1 + 14, tick_fmt(t, xt), lab - 3, color=INK3, ha="center")
    for t in yt:
        fr.ax.plot([x0 - 8, x1], [sy(t)] * 2, color=LINE, lw=0.6, zorder=0)
        text(fr.ax, x0 - 14, sy(t) - 10, tick_fmt(t, yt), lab - 3, color=INK3, ha="right")
    fr.ax.plot([x0, x1], [y1, y1], color=LINE, lw=1)
    text(fr.ax, (x0 + x1) / 2, y1 + 48, xlab, lab - 2, color=INK2, ha="center")
    text(fr.ax, M, y0 - 52, ylab, lab - 2, color=INK2)
    ok = ~np.isnan(xs) & ~np.isnan(ys)
    if fit and ok.sum() > 2:
        b, a = np.polyfit(xs[ok], ys[ok], 1)
        fx = np.array([np.nanmin(xs[ok]), np.nanmax(xs[ok])])
        fr.ax.plot([sx(v) for v in fx], [sy(a + b * v) for v in fx], color=INK2, lw=2, ls=(0, (5, 4)), zorder=2)
    fr.ax.scatter([sx(v) for v in xs[ok]], [sy(v) for v in ys[ok]], s=150 if kind == "feed" else 120, color=GREEN,
                  edgecolors=PAPER, linewidths=1.2, zorder=4, alpha=0.9)
    placed = []
    for i in (label_ids or []):
        if not ok[i]:
            continue
        cx, cy = sx(xs[i]), sy(ys[i])
        right = cx < (x0 + x1) / 2
        s_ = short(labels[i])
        w_ = fr.width(s_, lab - 4)
        lx0 = cx + 14 if right else cx - 14 - w_
        for dy in (-34, 12, -64, 42):
            box = (lx0, cy + dy, lx0 + w_, cy + dy + 26)
            if not any(box[0] < b[2] and b[0] < box[2] and box[1] < b[3] and b[1] < box[3] for b in placed):
                break
        placed.append(box)
        text(fr.ax, cx + (14 if right else -14), cy + dy, s_, lab - 4, color=INK, ha="left" if right else "right")
    fr.save(name, alt, shapes=False)


def tick_fmt(t, ticks):
    step = ticks[1] - ticks[0] if len(ticks) > 1 else 1
    dp = 0 if step >= 1 and float(step).is_integer() else (1 if (step * 10) % 1 < 1e-6 else 2)
    t = 0.0 if abs(t) < 1e-9 else t
    return f"{t:,.{dp}f}"


def nice_ticks(lo, hi, n=5):
    span = hi - lo
    step = 10 ** np.floor(np.log10(span / n))
    for m in (1, 2, 2.5, 5, 10):
        if span / (step * m) <= n:
            step *= m
            break
    first = np.ceil(lo / step) * step
    return [round(v, 6) for v in np.arange(first, hi + 1e-9, step)]


def label_extremes(xs, ys, k=2):
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    ok = np.where(~np.isnan(xs) & ~np.isnan(ys))[0]
    picks = set()
    for arr in (xs, ys):
        order = ok[np.argsort(arr[ok])]
        picks |= set(order[:1]) | set(order[-1:])
    return sorted(picks)[: 2 * k]


def correlates(kind):
    s4 = F["s4_correlates"]
    outs = s4["outcomes"]
    areas = sorted(outs["share_under_18"])
    survivors = [r for r in s4["results"] if r["earns_mention"]]
    made = []
    for r in survivors:
        for oc, ylab, unit in (("share_under_18", "out of every 100 waits, the number under 18 weeks", "under 18 weeks"),
                               ("share_over_52", "out of every 100 waits, the number over a year", "over a year")):
            st = r[oc]
            if not (abs(st["rho"]) >= 0.35 and st["p"] < 0.05):
                continue
            xs = [r["values"].get(a) for a in areas]
            ys = [outs[oc].get(a) for a in areas]
            xs = [np.nan if v is None else v for v in xs]
            ys = [np.nan if v is None else v for v in ys]
            nm = f"4-scatter-{r['variable']}-{'under18' if oc == 'share_under_18' else 'over52'}"
            xfmt = "{:,.0f}" if max(x for x in xs if x == x) > 100 else "{:.0f}" if max(x for x in xs if x == x) > 10 else "{:.1f}"
            yfmt = "{:.0f}" if oc == "share_under_18" else "{:.0f}"
            ids = label_extremes(xs, ys)
            listed = "; ".join(f"{areas[i]} {xs[i]:,.1f} and {ys[i]:.1f}%" for i in ids)
            scatter(kind, nm, xs, ys, areas, f"{r['label']}: {r['unit']}", ylab,
                    [f"Each dot is a local NHS area. Up: share of all waits {unit}, August 2026. Across: {r['label'].lower()}, "
                     f"{r['unit']}. Dashed line: straight-line fit.",
                     f"Spearman's r = {st['rho']:.2f}, n = {st['n']} areas (permutation p = {st['p']:.3f}). {CAVEAT}",
                     f"Sources: NHS England RTT waiting times; {r['source']}."],
                    f"A scatter plot of {st['n']} local NHS areas: {r['label'].lower()} ({r['unit']}) across, share of waits "
                    f"{unit} in August 2026 up, with a dashed straight-line fit. Spearman's r = {st['rho']:.2f}. "
                    f"Labelled: {listed}.", st["rho"], st["n"], label_ids=ids, xfmt=xfmt, yfmt=yfmt)
            made.append(nm)
    return made


# ----------------------------------------------------------------------------------------------- 5. gynae and mouth and jaw

def twin_maps(kind, measure):
    s5 = F["s5_gyn_vs_mouth"][measure]
    g, o = s5["gynaecology"], s5["mouth_and_jaw"]
    if measure == "c":
        lo, hi = 0, 10.5
        shade = ramp(lo, hi, LIGHT_C, DARK_C)
        m_line = "Share of each department's waits still on the list that had lasted over a year (52 weeks), August 2026."
        klo, khi, name, what = "0%", "10.5%", "5a-twin-maps-over-52-weeks", "share of waits over a year"
    else:
        lo, hi = 40, 75
        shade = ramp(lo, hi, LIGHT_G, DARK_G)
        m_line = "Share of each department's waits still on the list that had lasted 18 weeks or less, August 2026."
        klo, khi, name, what = "40%", "75%", "5b-twin-maps-under-18-weeks", "share of waits under 18 weeks"
    fr = Frame(kind)
    foot = fr.footer(m_line + " Same colour scale on both maps. Mouth and jaw = oral surgery.", BASIS, SRC, ONS)
    lab = LABEL[kind]
    key(fr, M, fr.top, shade, lo, hi, klo, khi, nodata="no figure: under 1,000 waits or figures missing")
    half = (fr.R - M) / 2
    worst = (lambda d: sorted(d, key=lambda k: -d[k])[:3]) if measure == "c" else (lambda d: sorted(d, key=lambda k: d[k])[:3])
    for i, (vals, title) in enumerate(((g, "Gynaecology"), (o, "Mouth and jaw"))):
        left = M + i * half + (10 if i else 0)
        right = left + half - 20
        text(fr.ax, left, fr.top + 70, title, lab + 3, bold=True, color=INK)
        px, py, cent, (ml, mr) = map_frame(fr.top + 120, foot - (150 if kind == "feed" else 100), right, left_limit=left)
        draw_map(fr, px, py, lambda nm: shade(vals[nm]) if nm in vals else GREY)
        ws = worst(vals)
        ty = foot - (130 if kind == "feed" else 86)
        text(fr.ax, left, ty, "Worst three: " if kind == "web" else "Worst three:", lab - 3, bold=True, color=CLAY)
        lines = [f"{short(k)} {pct(vals[k])}" for k in ws]
        if kind == "feed":
            text(fr.ax, left, ty + 30, "\n".join(lines), lab - 4, color=INK, linespacing=1.25)
        else:
            text(fr.ax, left, ty + 28, fr.wrap("; ".join(lines), lab - 4, half - 40), lab - 4, color=INK, linespacing=1.2)
    sp = s5["spearman"]
    alt = (f"Two maps of England's local NHS areas side by side on the same colour scale, the {what} in August 2026: "
           f"gynaecology on the left, mouth and jaw surgery on the right. Worst three for gynaecology: "
           + ", ".join(f"{k} {pct(g[k])}" for k in worst(g)) + "; for mouth and jaw: "
           + ", ".join(f"{k} {pct(o[k])}" for k in worst(o)) + f". Across the {sp['n']} areas with both, Spearman's r = {sp['rho']:.2f}.")
    fr.save(name, alt, shapes=False)


def twin_scatter(kind, measure):
    s5 = F["s5_gyn_vs_mouth"][measure]
    g, o = s5["gynaecology"], s5["mouth_and_jaw"]
    both = sorted(set(g) & set(o))
    sp = s5["spearman"]
    if measure == "c":
        lab_x, lab_y, unit, name = "gynaecology: out of every 100 waits, the number over a year", \
            "mouth and jaw: out of every 100 waits, the number over a year", "over a year (52 weeks)", "5c-scatter-over-52-weeks"
    else:
        lab_x, lab_y, unit, name = "gynaecology: out of every 100 waits, the number under 18 weeks", \
            "mouth and jaw: out of every 100 waits, the number under 18 weeks", "under 18 weeks", "5d-scatter-under-18-weeks"
    xs, ys = [g[a] for a in both], [o[a] for a in both]
    ids = label_extremes(xs, ys)
    scatter(kind, name, xs, ys, both, lab_x, lab_y,
            [f"Each dot is a local NHS area: the share of its waits still on the list that had lasted {unit}, August 2026, "
             "for gynaecology (across) and mouth and jaw surgery (oral surgery, up). Dashed line: straight-line fit.",
             f"Spearman's r = {sp['rho']:.2f}, n = {sp['n']} areas with 1,000+ waits and complete figures in both "
             f"(permutation p = {sp['p']:.3f}). {CAVEAT}", SRC],
            f"A scatter plot of {sp['n']} local NHS areas comparing the share of waits {unit} in August 2026 for gynaecology "
            f"(across) and mouth and jaw surgery (up), with a dashed straight-line fit. Spearman's r = {sp['rho']:.2f}. Labelled: "
            + "; ".join(f"{both[i]} {xs[i]:.1f}% and {ys[i]:.1f}%" for i in ids) + ".",
            sp["rho"], sp["n"], label_ids=ids, xfmt="{:.0f}", yfmt="{:.0f}")


if __name__ == "__main__":
    made = []
    for kind in SIZES:
        lotteries(kind)
        overall_map(kind, "a")
        overall_map(kind, "c")
        neighbours(kind)
        made = correlates(kind) if "s4_correlates" in F else []
        twin_maps(kind, "c")
        twin_maps(kind, "a")
        twin_scatter(kind, "c")
        twin_scatter(kind, "a")
    (OUT / "alt-text.md").write_text("# Alt text, postcode lottery v2 core visuals\n\nNo titles: the headline zone is left blank "
                                     "on purpose. Same alt text applies to the PNG and SVG of each.\n\n" +
                                     "\n".join(f"- **{k}:** {v}" for k, v in sorted(ALT.items())) + "\n")
    print("scatters drawn:", made)
    print("layout problems:", len(PROBLEMS))
    for p in PROBLEMS:
        print("  " + p)
