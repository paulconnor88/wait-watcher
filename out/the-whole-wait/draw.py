"""The whole wait: the visuals. No titles (headline zone left blank), footers only. The Waiting Times house style.

Run from the project folder, after analyse.py:
    PYTHONPATH=.venv-slides/lib/python3.9/site-packages:skills/leo-infographic/scripts /usr/bin/python3 -W ignore \
        out/the-whole-wait/draw.py
Every value is read from facts.json and data/areas.csv (written by analyse.py). Each picture is drawn twice, feed
(1080x1350) and web (1600x900), as PNG and SVG, into charts/feed and charts/web, with alt text in charts/alt-text.md.
A layout check flags text past the margins, text on text and text on shapes; the count is printed at the end.

1 ladders        West Yorkshire and Leicester, Leicestershire and Rutland, England between (Paul's rule: fastest and
                 slowest only where the treated and queue views agree)
2 map            the illustrative journey total by area, light to clay
3 stage maps     four small maps, same layout, one per stage
4 surprise       Birmingham and Solihull against England: fast GP rung green, slow tests rung clay
5 table          find your area: all 36 (web), ten rows (feed)
6 scatters       the strongest and the weakest pair of stages
"""
import csv
import json
from pathlib import Path

import numpy as np
from slides import plt, text, wordmark, R, B, PAPER, INK, INK2, INK3, LINE, GREEN, CLAY, GREY  # noqa: E402

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
F = json.loads((HERE / "facts.json").read_text())
ROWS = list(csv.DictReader(open(HERE / "data/areas.csv")))
OUT = HERE / "charts"
BRAND = "The Waiting Times"
M = 80
SIZES = {"feed": (1080, 1350, 300), "web": (1600, 900, 170)}     # width, height, top of the content (headline zone above)
FOOT = {"feed": 16, "web": 15}
LABEL = {"feed": 21, "web": 19}

FAST, SLOW, SURPRISE = "West Yorkshire", "Leicester, Leicestershire and Rutland", "Birmingham and Solihull"
ILLUS = ("Illustrative total: the typical time at each stage added up (GP booking to appointment + typical total "
         "wait of people treated in hospital). Not any patient's actual wait. Tests sit inside the hospital wait and "
         "slot issues are a rate, so neither is added.")
BASIS = "Where patients live: 36 local NHS areas (ICBs). Hospital figures count waits, not people."
NO_FIG = ("No hospital figure, so no total: Cornwall and the Isles of Scilly, Derby and Derbyshire, Devon, Northamptonshire, "
          "South Yorkshire (hospitals that sent no figures held over 2% of the area's waits).")
SRC_ALL = ("Sources: NHS England: Appointments in General Practice (Aug 2026); e-Referral Service appointment slot issue "
           "reports (Sep 2026); Referral to Treatment and Diagnostic (DM01) waiting times (Aug 2026). Open Government "
           "Licence v3.0.")
ONS = ("Boundaries: Office for National Statistics, licensed under the Open Government Licence v3.0. Contains OS data "
       "© Crown copyright and database right 2026.")
SHORT = {"Bath and North East Somerset, Swindon and Wiltshire": "Bath, Swindon and Wiltshire",
         "Bristol, North Somerset and South Gloucestershire": "Bristol, N Somerset and S Glos",
         "Leicester, Leicestershire and Rutland": "Leicester, Leics and Rutland",
         "Cornwall and the Isles of Scilly": "Cornwall and Scilly", "Staffordshire and Stoke-on-Trent": "Staffs and Stoke",
         "North East and North Cumbria": "North East and N Cumbria", "Herefordshire and Worcestershire": "Herefordshire and Worcs",
         "Shropshire, Telford and Wrekin": "Shropshire, Telford, Wrekin", "Humber and North Yorkshire": "Humber and N Yorkshire",
         "Hampshire and Isle of Wight": "Hampshire and IoW", "Nottingham and Nottinghamshire": "Nottingham and Notts",
         "Coventry and Warwickshire": "Coventry and Warwicks", "Lancashire and South Cumbria": "Lancashire and S Cumbria"}
TIGHT = {"Bristol, North Somerset and South Gloucestershire": "Bristol, N Som, S Glos",
         "Bath and North East Somerset, Swindon and Wiltshire": "Bath, Swindon, Wilts",
         "Leicester, Leicestershire and Rutland": "Leicester, Leics, Rutland"}   # narrow table columns only
PROBLEMS, ALT = [], {}


def num(r, k):
    v = r.get(k, "")
    return float(v) if v not in ("", None) else None


AREA = {r["area"]: r for r in ROWS}
BY_ICB = {r["icb"]: r for r in ROWS}
ENG = F["england"]["now"]
ENG_SLOT_MAPPED = ENG["ers_mapped_providers_slot_issues_per_100"]


def short(n):
    return SHORT.get(n, n)


def full_names(names):
    used = sorted({n for n in names if n in SHORT})
    return ("Short names: " + "; ".join(f"{SHORT[n]} = {n}" for n in used) + ".") if used else ""


# ----------------------------------------------------------------------------------------------- frame (as postcode lottery v2)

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
            if self.foot_top and y0 < self.top - 12 and not s.startswith(BRAND):
                PROBLEMS.append(f"{name}: '{s[:30]}' is in the headline zone")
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


def rect(fr, x, y, w, h, c, check=False):
    p = plt.Rectangle((x, y), w, h, color=c, lw=0)
    p._skip_check = not check
    fr.ax.add_patch(p)


# ----------------------------------------------------------------------------------------------- ladder cells

def gp_word(d):
    """The typical GP appointment in words: half were within this long of booking."""
    return "same day" if d < 1 else "next day" if d < 2 else f"{d:.0f} days"


def ladder_values(r, eng=False):
    """Rung values (big, small) for an area row or England."""
    if eng:
        g = {"gp_median_days": ENG["gp_median_days"], "pct_same_day": ENG["pct_same_day"],
             "slot_issues_per_100": ENG_SLOT_MAPPED, "tests_median": ENG["tests_median"],
             "tests_pct_6_plus": ENG["tests_pct_6_plus"], "treated_median": ENG["treated_median"],
             "total_treated": ENG["total_treated"]}
    else:
        g = {k: num(r, k) for k in ("gp_median_days", "pct_same_day", "slot_issues_per_100", "tests_median",
                                    "tests_pct_6_plus", "treated_median", "total_treated")}
    return {"gp": (gp_word(g["gp_median_days"]), f"{g['pct_same_day']:.0f}% on the day"),
            "referral": ((f"{g['slot_issues_per_100']:.0f}", "per 100 bookings")
                         if g["slot_issues_per_100"] is not None else ("no figure", "")),
            "tests": (f"{g['tests_median']:.1f} weeks", f"{g['tests_pct_6_plus']:.0f}% over 6 weeks"),
            "hospital": (f"{g['treated_median']:.1f} weeks", "people treated"),
            "total": g["total_treated"]}


STAGES = [("gp", "1  Seeing a GP", "booking to appointment"),
          ("referral", "2  Getting referred", "slot issues: a rate, not added"),
          ("tests", "3  Tests and scans", "inside the hospital wait, not added"),
          ("hospital", "4  Hospital treatment", "typical total wait")]


def draw_ladders(fr, columns, foot, value_colour=None):
    """columns: [(heading, values, colour)]. value_colour: {(column, stage): colour} for highlighted rungs."""
    kind = fr.kind
    feed = kind == "feed"
    name_s, note_s = (21, 16) if feed else (19, 15)
    big, sub = (26, 16) if feed else (24, 15)
    label_w = 272 if feed else 340
    x_start = M + label_w
    col_w = (fr.R - x_start) / len(columns)
    heads = [fr.wrap(short(h), name_s, col_w - 20, True) for h, _, _ in columns]
    head_h = max(h.count("\n") + 1 for h in heads) * name_s * 1.35 + 18
    total_h = big * 1.6 + 40
    rung_top = fr.top + head_h
    rung_h = (foot - 30 - total_h - rung_top) / len(STAGES)
    for ci, ((head, vals, colour), hd) in enumerate(zip(columns, heads)):
        cx = x_start + ci * col_w + col_w / 2
        hw = col_w / 2 - 12
        text(fr.ax, cx, fr.top, hd, name_s, bold=True, color=colour, ha="center", linespacing=1.1)
        for x in (cx - hw, cx + hw):
            fr.ax.plot([x, x], [rung_top - 6, rung_top + rung_h * len(STAGES)], color=LINE, lw=3,
                       solid_capstyle="butt", zorder=1)
        for si, (key_, _, _) in enumerate(STAGES):
            y = rung_top + si * rung_h
            fr.ax.plot([cx - hw, cx + hw], [y + rung_h, y + rung_h], color=LINE, lw=3, zorder=1)
            v, small_ = vals[key_]
            c = (value_colour or {}).get((ci, key_), INK)
            block = big * 1.3 + (sub * 1.3 if small_ else 0)
            vy = y + (rung_h - block) / 2 - 2
            text(fr.ax, cx, vy, v, big, bold=True, color=c, ha="center")
            if small_:
                text(fr.ax, cx, vy + big * 1.3, small_, sub, color=INK2 if c != GREY else GREY, ha="center")
        ty = rung_top + rung_h * len(STAGES) + 16
        t = vals["total"]
        text(fr.ax, cx, ty, f"{t:.1f} weeks", big + 2, bold=True, color=INK if colour in (GREEN, CLAY) else colour,
             ha="center")   # clay at most twice: heading and bar
        maxw = col_w - 44
        tmax = max(c[1]["total"] for c in columns)
        rect(fr, cx - maxw / 2, ty + big * 1.6, maxw, 12, LINE)
        rect(fr, cx - maxw / 2, ty + big * 1.6, maxw * t / tmax, 12, colour)
    for si, (_, nm, note) in enumerate(STAGES):
        nt = fr.wrap(note, note_s, label_w - 16)
        block = name_s * 1.3 + note_s * 1.25 * (nt.count("\n") + 1)
        y = rung_top + si * rung_h + (rung_h - block) / 2
        text(fr.ax, M, y, nm, name_s, bold=True, color=INK)
        text(fr.ax, M, y + name_s * 1.35, nt, note_s, color=INK2, linespacing=1.15)
    ty = rung_top + rung_h * len(STAGES) + 16
    text(fr.ax, M, ty + 2, "Illustrative total", name_s, bold=True, color=INK)
    text(fr.ax, M, ty + 2 + name_s * 1.35, fr.wrap("typical time at every stage", note_s, label_w - 16), note_s,
         color=INK2, linespacing=1.15)


def ladder_alt(cols):
    parts = []
    for head, v, _ in cols:
        gp_pct = v["gp"][1].split()[0]
        parts.append(f"{head}: GP {v['gp'][0]} ({gp_pct} of appointments with a GP on the day booked); slot issues {v['referral'][0]} "
                     f"{v['referral'][1]}; tests {v['tests'][0]} typical wait so far ({v['tests'][1]}); hospital "
                     f"{v['hospital'][0]} typical total wait of people treated; illustrative total {v['total']:.1f} weeks")
    return "; ".join(parts)


# ----------------------------------------------------------------------------------------------- 1. two ladders

def ladders(kind):
    fr = Frame(kind)
    foot = fr.footer(ILLUS, "GP: half of appointments with a GP were within this long of booking (Aug 2026). Slot issues per "
                     f"100 direct bookings, Sep 2026 (England: hospitals that can be matched to areas; all hospitals "
                     f"{ENG['ers_slot_issues_per_100']:.1f}). Tests: typical wait so far, Aug 2026. Hospital: Aug 2026.",
                     BASIS, SRC_ALL)
    cols = [(FAST, ladder_values(AREA[FAST]), GREEN), ("England", ladder_values(None, eng=True), INK2),
            (SLOW, ladder_values(AREA[SLOW]), CLAY)]
    draw_ladders(fr, cols, foot)
    fr.save("1-two-ladders", "Three ladders side by side, one rung per stage of the journey from GP to hospital treatment, "
                             "with the illustrative total at the foot (the typical time at every stage added up; not any "
                             "patient's actual wait). " + ladder_alt(cols) + ".", shapes=False)


# ----------------------------------------------------------------------------------------------- map helpers

GEO = json.loads((PROJECT / "data/raw/icb_boundaries/icb_2026_bsc.geojson").read_text())["features"]


def rings(geom):
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    return [p[0] for p in polys]


XS = [p[0] for f in GEO for r in rings(f["geometry"]) for p in r]
YS = [p[1] for f in GEO for r in rings(f["geometry"]) for p in r]
ASPECT = (max(XS) - min(XS)) / (max(YS) - min(YS))


def map_frame(top, bottom, right, left_limit=None):
    minx, maxx, miny, maxy = min(XS), max(XS), min(YS), max(YS)
    s_ = (bottom - top) / (maxy - miny)
    if left_limit is not None and right - (maxx - minx) * s_ < left_limit:
        s_ = (right - left_limit) / (maxx - minx)
    left = right - (maxx - minx) * s_
    px = lambda v: left + (v - minx) * s_
    py = lambda v: top + (maxy - v) * s_
    cent = {}
    for f in GEO:
        big = max(rings(f["geometry"]), key=len)
        cent[BY_ICB[f["properties"]["ICB26NM"].upper()]["area"]] = (sum(px(p[0]) for p in big) / len(big),
                                                                    sum(py(p[1]) for p in big) / len(big))
    return px, py, cent, (left, right)


def draw_map(fr, px, py, colour_of, lw=0.8):
    for f in GEO:
        nm = BY_ICB[f["properties"]["ICB26NM"].upper()]["area"]
        for r in rings(f["geometry"]):
            p = plt.Polygon([(px(a), py(b)) for a, b in r], closed=True, fc=colour_of(nm), ec=PAPER, lw=lw, zorder=1)
            p._skip_check = True
            fr.ax.add_patch(p)


def ramp(lo, hi, light=(0xF4, 0xE6, 0xD6), dark=(0xB0, 0x3E, 0x1A)):
    def shade(v):
        t = max(0.0, min(1.0, (v - lo) / (hi - lo)))
        return "#" + "".join(f"{round(a + (b - a) * t):02X}" for a, b in zip(light, dark))
    return shade


def key(fr, x, y, shade, lo, hi, lo_lab, hi_lab, nodata="no figure", w=240, lab=None, below_nodata=False):
    lab = lab or LABEL[fr.kind] - 2
    for i in range(60):
        rect(fr, x + i * w / 60, y, w / 60 + 0.5, 20, shade(lo + (hi - lo) * i / 59))
    text(fr.ax, x, y + 28, lo_lab, lab, color=INK2)
    text(fr.ax, x + w, y + 28, hi_lab, lab, color=INK2, ha="right")
    if nodata:
        nx, ny = (x, y + 28 + lab * 1.7) if below_nodata else (x + w + 30, y)
        rect(fr, nx, ny, 20, 20, GREY)
        text(fr.ax, nx + 28, ny - 2, nodata, lab, color=INK2)


# ----------------------------------------------------------------------------------------------- 2. journey map

def journey_map(kind):
    vals = {r["area"]: num(r, "total_treated") for r in ROWS if num(r, "total_treated") is not None}
    lo, hi = 7.0, 13.5
    shade = ramp(lo, hi)
    fast3 = sorted(vals, key=lambda k: vals[k])[:3]
    slow3 = sorted(vals, key=lambda k: -vals[k])[:3]
    fr = Frame(kind)
    foot = fr.footer("Illustrative journey from GP to hospital treatment, in weeks, Aug 2026. " + ILLUS, NO_FIG, BASIS,
                     SRC_ALL, ONS)
    lab = LABEL[kind]
    left_col = M + (360 if kind == "feed" else 520)
    px, py, cent, _ = map_frame(fr.top + (70 if kind == "feed" else 10), foot - 20, fr.R, left_limit=left_col + 40)
    draw_map(fr, px, py, lambda nm: shade(vals[nm]) if nm in vals else GREY)
    key(fr, M, fr.top, shade, lo, hi, f"{lo:g} weeks", f"{hi:g}")
    ry = fr.top + (90 if kind == "feed" else 70)
    block = (lab * 1.39 * 2 + 22) if kind == "feed" else lab * 2.4
    block = min(block, (foot - 30 - ry - 2 * lab * 3.0) / 6)
    for title, keys, colour in (("Shortest", fast3, GREEN), ("Longest", slow3, CLAY)):
        text(fr.ax, M, ry, title, lab, bold=True, color=colour)
        ry += lab * 2.0
        for k in sorted(keys, key=lambda k: cent[k][1]):
            v = f"{vals[k]:.1f} weeks"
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
    listed = "; ".join(f"{k} {vals[k]:.1f} weeks" for k in fast3 + slow3)
    fr.save("2-map-journey", "A map of England's 36 local NHS areas shaded from light (shorter) to dark orange (longer) by the "
                             "illustrative journey from GP to hospital treatment (the typical time at every stage added up; "
                             f"not any patient's actual wait), August 2026. Labelled shortest and longest three: {listed}. "
                             "Grey, no figure: Cornwall and the Isles of Scilly, Derby and Derbyshire, Devon, Northamptonshire, "
                             "South Yorkshire.", shapes=False)


# ----------------------------------------------------------------------------------------------- 3. four stage maps

def stage_panels():
    def v(k, f=lambda x: x):
        return {r["area"]: f(num(r, k)) for r in ROWS if num(r, k) is not None}
    return [
        ("1  Seeing a GP", "GP appointments more than a week after booking, Aug 2026", v("pct_within_7", lambda x: 100 - x),
         10, 35, "%"),
        ("2  Getting referred", "slot issues per 100 direct bookings, Sep 2026", v("slot_issues_per_100"), 0, 150, ""),
        ("3  Tests and scans", "people waiting over 6 weeks for a test, Aug 2026", v("tests_pct_6_plus"), 5, 55, "%"),
        ("4  Hospital treatment", "typical total wait of people treated, weeks, Aug 2026", v("treated_median"), 7, 13.5, ""),
    ]


def fmt_val(v, unit):
    return f"{v:.0f}{unit}" if unit == "%" or v >= 20 else f"{v:.1f}"


def stage_maps(kind):
    fr = Frame(kind)
    foot = fr.footer("Darker = slower, each stage on its own scale. Slot issues: scale capped at 150 (Birmingham and "
                     "Solihull 949, Lincolnshire 171); it tracks how hospitals set up the booking system. Grey: no figure.",
                     BASIS, SRC_ALL, ONS)
    feed = kind == "feed"
    t_s, s_s, k_s = (20, 16, 16) if feed else (18, 15, 15)
    cols, rows_ = (2, 2) if feed else (4, 1)
    gap = 36 if feed else 30
    pw = (fr.R - M - (cols - 1) * gap) / cols
    ph = (foot - 24 - fr.top) / rows_
    alts = []
    for i, (title, what, vals, lo, hi, unit) in enumerate(stage_panels()):
        x0 = M + (i % cols) * (pw + gap)
        y0 = fr.top + (i // cols) * ph
        shade = ramp(lo, hi)
        text(fr.ax, x0, y0, title, t_s, bold=True, color=INK)
        wt = fr.wrap(what, s_s, pw)
        text(fr.ax, x0, y0 + t_s * 1.45, wt, s_s, color=INK2, linespacing=1.15)
        body_top = y0 + t_s * 1.45 + s_s * 1.3 * (wt.count("\n") + 1) + 14
        worst = max(vals, key=lambda k: vals[k])
        best = min(vals, key=lambda k: vals[k])
        hi_lab = f"{hi:g}{unit}" + ("+" if title.startswith("2") else "")
        if feed:
            # map on the left, key and slowest/fastest on the right
            body_bottom = y0 + ph - 26
            mh = body_bottom - body_top
            mw = mh * ASPECT
            px, py, cent, (ml, mr) = map_frame(body_top, body_bottom, x0 + mw)
            draw_map(fr, px, py, lambda nm: shade(vals[nm]) if nm in vals else GREY, lw=0.5)
            tx = x0 + mw + 18
            tw = x0 + pw - tx
            key(fr, tx, body_top + 6, shade, lo, hi, f"{lo:g}{unit}", hi_lab, w=min(150, tw), lab=k_s, below_nodata=True)
            ly = body_top + 6 + 28 + k_s * 1.7 + 44
            for lbl, nm in (("Slowest", worst), ("Fastest", best)):
                text(fr.ax, tx, ly, lbl, k_s, bold=True, color=INK)
                nt = fr.wrap(f"{fmt_val(vals[nm], unit)}, {short(nm)}", k_s, tw)
                text(fr.ax, tx, ly + k_s * 1.35, nt, k_s, color=INK, linespacing=1.15)
                ly += k_s * 1.35 + k_s * 1.3 * (nt.count("\n") + 1) + 14
        else:
            key(fr, x0, body_top, shade, lo, hi, f"{lo:g}{unit}", hi_lab, w=min(150, pw * 0.45), lab=k_s)
            lab_lines = [fr.wrap(f"{l}: {fmt_val(vals[nm], unit)}, {short(nm)}", k_s, pw) for l, nm in
                         (("Slowest", worst), ("Fastest", best))]
            n_l = sum(l.count("\n") + 1 for l in lab_lines)
            ly = y0 + ph - n_l * k_s * 1.35 - 8
            mh = ly - 14 - (body_top + 60)
            mw = min(mh * ASPECT, pw)
            px, py, cent, _ = map_frame(body_top + 60, ly - 14, x0 + (pw + mw) / 2, left_limit=x0)
            draw_map(fr, px, py, lambda nm: shade(vals[nm]) if nm in vals else GREY, lw=0.5)
            for l in lab_lines:
                text(fr.ax, x0, ly, l, k_s, color=INK, linespacing=1.15)
                ly += k_s * 1.35 * (l.count("\n") + 1)
        missing = [r["area"] for r in ROWS if r["area"] not in vals]
        alts.append(f"{title.split('  ')[1]} ({what}): slowest {worst} {fmt_val(vals[worst], unit)}, fastest {best} "
                    f"{fmt_val(vals[best], unit)}" + (f"; no figure for {', '.join(missing)}" if missing else ""))
    fr.save("3-four-stage-maps", "Four small maps of England's 36 local NHS areas in the same layout, one per stage of the journey "
                                 "from GP to hospital treatment, each shaded light to dark orange on its own scale, darker "
                                 "meaning slower. The dark patches sit in different places on each map. " + "; ".join(alts) + ".",
            shapes=False)


# ----------------------------------------------------------------------------------------------- 4. surprise area

def surprise(kind):
    r = AREA[SURPRISE]
    fr = Frame(kind)
    b_slot = num(r, "slot_issues_per_100")
    foot = fr.footer(ILLUS,
                     f"Green, faster than England: GP, {num(r, 'pct_same_day'):.0f}% of appointments with a GP on the day "
                     f"booked (England {ENG['pct_same_day']:.0f}%). Clay, slower: tests, {num(r, 'tests_pct_6_plus'):.0f}% "
                     f"waiting over 6 weeks (England {ENG['tests_pct_6_plus']:.0f}%). Grey: {b_slot:.0f} slot issues per "
                     "100 direct bookings reflects how the area's main hospital uses the booking system, not a comparable "
                     f"wait (England, matched hospitals: {ENG_SLOT_MAPPED:.0f}).", BASIS, SRC_ALL)
    vals = ladder_values(r)
    vals["referral"] = (f"{b_slot:.0f}", "booking setup, see note")
    cols = [(SURPRISE, vals, INK), ("England", ladder_values(None, eng=True), INK2)]
    draw_ladders(fr, cols, foot, value_colour={(0, "gp"): GREEN, (0, "tests"): CLAY, (0, "referral"): GREY})
    fr.save("4-surprise-birmingham", f"Two ladders side by side, {SURPRISE} and England, one rung per stage from GP to hospital "
                                     "treatment, with the illustrative total at the foot (the typical time at every stage added "
                                     "up; not any patient's actual wait). The GP rung is green (faster than England) and the "
                                     "tests rung is clay (slower). " + ladder_alt(cols) + f". The slot-issue figure for "
                                     f"{SURPRISE} reflects how its main hospital uses the booking system and is shown in grey.",
            shapes=False)


# ----------------------------------------------------------------------------------------------- 5. find your area

TABLE_COLS = [("pct_same_day", "GP same day", "{:.0f}%"), ("slot_issues_per_100", "Slot issues /100", "{:.0f}"),
              ("tests_pct_6_plus", "Tests 6+ weeks", "{:.0f}%"), ("treated_median", "Hospital weeks", "{:.1f}"),
              ("total_treated", "Journey weeks", "{:.1f}")]


def table_block(fr, rows, x0, x1, y0, y_end, size, num_w, gap_text=None):
    rank_w = 50 if num_w >= 90 else 40
    name_w = (x1 - x0) - rank_w - len(TABLE_COLS) * num_w
    hs = size - 2 if size - 2 >= FOOT[fr.kind] else FOOT[fr.kind]
    if num_w < 90:   # narrow web columns: a short word over its unit
        heads = ["GP\nsame day", "Slots\nper 100", "Tests\n6+ wks", "Hosp.\nweeks", "Total\nweeks"]
    else:
        heads = [fr.wrap(h, hs, num_w - 10, True) for _, h, _ in TABLE_COLS]
    n_head = max(h.count("\n") + 1 for h in heads)
    head_h = n_head * hs * 1.3
    for j, h in enumerate(heads):
        cx = x0 + rank_w + name_w + (j + 1) * num_w - 2
        pad = (n_head - (h.count("\n") + 1)) * hs * 1.3
        text(fr.ax, cx, y0 + pad, h, hs, bold=True, color=INK2, ha="right", linespacing=1.1)
    text(fr.ax, x0 + rank_w, y0 + head_h - hs * 1.3, "Area", hs, bold=True, color=INK2)
    line_y = y0 + head_h + 8
    fr.ax.plot([x0, x1], [line_y, line_y], color=INK3, lw=1)
    row_h = (y_end - line_y - 10) / len(rows)
    y = line_y + 10 + (row_h - size * 1.3) / 2
    for i, r in enumerate(rows):
        if r == "gap":
            text(fr.ax, x0 + rank_w, y, gap_text, size - 2, color=INK3)
            y += row_h
            continue
        c = GREEN if r["area"] == FAST else CLAY if r["area"] == SLOW else INK
        bold = r["area"] in (FAST, SLOW)
        rank = r["rank_total"]
        text(fr.ax, x0 + rank_w - 10, y, f"{float(rank):.0f}" if rank else "–", size, color=INK3, ha="right")
        nm = short(r["area"])
        if fr.width(nm, size, bold) > name_w - 8:
            nm = TIGHT.get(r["area"], nm)
        if fr.width(nm, size, bold) > name_w - 8:
            nm = fr.wrap(nm, size, name_w - 8, bold).split("\n")[0] + "…"
        text(fr.ax, x0 + rank_w, y, nm, size, bold=bold, color=c)
        for j, (k, _, f) in enumerate(TABLE_COLS):
            v = num(r, k)
            s_ = f.format(v) if v is not None else "–"
            text(fr.ax, x0 + rank_w + name_w + (j + 1) * num_w - 2, y, s_, size, bold=(k == "total_treated"),
                 color=c if k == "total_treated" else INK, ha="right")
        y += row_h
        if i < len(rows) - 1 and rows[i + 1] != "gap" and r != "gap":
            fr.ax.plot([x0, x1], [y - (row_h - size * 1.3) / 2 - 2] * 2, color=LINE, lw=0.5)


def table(kind):
    ranked = sorted([r for r in ROWS if r["rank_total"]], key=lambda r: float(r["rank_total"]))
    nodata = sorted([r for r in ROWS if not r["rank_total"]], key=lambda r: r["area"])
    fr = Frame(kind)
    common = ("Ranked by the illustrative journey, weeks: GP plus hospital, which sets the order. " + ILLUS.split(". ", 1)[1] +
              " GP: appointments with a GP on the day booked, Aug 2026. Slot issues per 100 direct bookings, Sep 2026 "
              f"(England, matched hospitals: {ENG_SLOT_MAPPED:.0f}). Tests: waiting over 6 weeks, Aug 2026. Hospital: typical "
              "total wait of people treated, Aug 2026. – = no figure.")
    if kind == "feed":
        rows = ranked[:5] + ["gap"] + ranked[-5:]
        foot = fr.footer(common, f"The five shortest and five longest of {len(ranked)} areas with a figure; all 36 at "
                         "thewaitingtimes.co.uk/the-whole-wait.", SRC_ALL)
        table_block(fr, rows, M, fr.R, fr.top, foot - 24, 20, 100, gap_text=f"… {len(ranked) - 10} more areas …")
        listed = "; ".join(f"{float(r['rank_total']):.0f}. {r['area']} {float(r['total_treated']):.1f} weeks"
                           for r in rows if r != "gap")
        alt = ("A table of the five local NHS areas with the shortest and the five with the longest illustrative journey from GP "
               "to hospital treatment (the typical time at every stage added up; not any patient's actual wait), with each "
               f"stage: GP same day, slot issues, tests over 6 weeks, hospital wait and the journey total. {listed}.")
        name = "5-find-your-area-ten"
    else:
        rows = ranked + nodata
        foot = fr.footer(common, NO_FIG, SRC_ALL)
        half = (len(rows) + 1) // 2
        gap = 36
        w = (fr.R - M - gap) / 2
        table_block(fr, rows[:half], M, M + w, fr.top, foot - 20, 15, 80)
        table_block(fr, rows[half:], M + w + gap, fr.R, fr.top, foot - 20, 15, 80)
        listed = "; ".join(f"{r['area']} {float(r['total_treated']):.1f}" if r["total_treated"] else f"{r['area']} no figure"
                           for r in rows)
        alt = ("A table of all 36 local NHS areas ranked by the illustrative journey from GP to hospital treatment, in weeks "
               "(the typical time at every stage added up; not any patient's actual wait), with each stage: GP same day, "
               f"slot issues, tests over 6 weeks, hospital wait. Journey totals: {listed}.")
        name = "5-find-your-area-all"
    fr.save(name, alt, shapes=False)


# ----------------------------------------------------------------------------------------------- 6. scatters

def nice_ticks(lo, hi, n=5):
    span = hi - lo
    step = 10 ** np.floor(np.log10(span / n))
    for m in (1, 2, 2.5, 5, 10):
        if span / (step * m) <= n:
            step *= m
            break
    first = np.ceil(lo / step) * step
    return [round(v, 6) for v in np.arange(first, hi + 1e-9, step)]


def scatter(kind, name, xk, yk, xlab, ylab, cap=None, stat=None, what="", foot_extra="", yunit=""):
    pts = [(r["area"], num(r, xk), num(r, yk)) for r in ROWS if num(r, xk) is not None and num(r, yk) is not None]
    fr = Frame(kind)
    foot = fr.footer(f"Each dot is a local NHS area. {what}",
                     f"Spearman's r = {stat['r']:.2f}, n = {stat['n']} areas (permutation p = {stat['p']:.2f}). Across "
                     "areas, one month: an association, not a cause; 21 pairs were tested, so p near 0.05 alone is not a "
                     "finding." + (" " + foot_extra if foot_extra else ""), BASIS, SRC_ALL)
    lab = LABEL[kind]
    x0, x1 = M + 84, fr.R - 20
    y0, y1 = fr.top + 40, foot - 110
    xs = np.array([p[1] for p in pts])
    ys = np.array([min(p[2], cap) if cap else p[2] for p in pts])
    xlo, xhi = xs.min(), xs.max()
    ylo, yhi = 0 if cap else ys.min(), cap if cap else ys.max()
    padx, pady = (xhi - xlo) * 0.06, (yhi - ylo) * 0.08
    xlo, xhi, ylo, yhi = xlo - padx, xhi + padx, max(0, ylo - pady), yhi + pady
    sx = lambda v: x0 + (v - xlo) / (xhi - xlo) * (x1 - x0)
    sy = lambda v: y1 - (v - ylo) / (yhi - ylo) * (y1 - y0)
    for t in nice_ticks(xlo, xhi):
        fr.ax.plot([sx(t)] * 2, [y1, y1 + 8], color=LINE, lw=1)
        text(fr.ax, sx(t), y1 + 14, f"{t:g}", lab - 3, color=INK3, ha="center")
    yt = nice_ticks(ylo, cap if cap else yhi)
    for t in yt:
        fr.ax.plot([x0 - 8, x1], [sy(t)] * 2, color=LINE, lw=0.6, zorder=0)
        lab_t = f"{t:g}" + ("+" if cap and t == yt[-1] and t >= cap else "")
        text(fr.ax, x0 - 14, sy(t) - 10, lab_t, lab - 3, color=INK3, ha="right")
    fr.ax.plot([x0, x1], [y1, y1], color=LINE, lw=1)
    text(fr.ax, (x0 + x1) / 2, y1 + 48, xlab, lab - 2, color=INK2, ha="center")
    text(fr.ax, M, y0 - 44, ylab, lab - 2, color=INK2)
    dots = [(sx(a), sy(b)) for a, b in zip(xs, ys)]
    fr.ax.scatter([d[0] for d in dots], [d[1] for d in dots], s=150 if kind == "feed" else 120, color=GREEN,
                  edgecolors=PAPER, linewidths=1.2, zorder=4, alpha=0.9)
    ids = sorted({int(np.argmin(xs)), int(np.argmax(xs)), int(np.argmin(ys)), int(np.argmax(ys))})
    placed, listed = [], []
    ls = lab - 4 if lab - 4 >= FOOT[kind] else FOOT[kind]
    for i in ids:
        nm, xv, yv = pts[i]
        cx, cy = dots[i]
        lbl = short(nm) + (f" ({yv:.0f}, off the scale)" if cap and yv > cap else "")
        w_, h_ = fr.width(lbl, ls), ls * 1.35
        best = None
        for dx, dy in ((14, -h_ / 2), (-14 - w_, -h_ / 2), (-w_ / 2, -h_ - 14), (-w_ / 2, 14), (14, -h_ - 10), (-14 - w_, 10),
                       (14, 10), (-14 - w_, -h_ - 10)):
            box = (cx + dx, cy + dy, cx + dx + w_, cy + dy + h_)
            if box[0] < M or box[2] > fr.R or box[1] < y0 - 20 or box[3] > y1:
                continue
            hit_dot = any(box[0] - 9 < ax_ < box[2] + 9 and box[1] - 9 < ay_ < box[3] + 9 for ax_, ay_ in dots)
            hit_lab = any(box[0] < b[2] and b[0] < box[2] and box[1] < b[3] and b[1] < box[3] for b in placed)
            if not hit_dot and not hit_lab:
                best = box
                break
            if best is None and not hit_lab:
                best = box
        if best is None:
            best = (cx + 14, cy - h_ / 2, cx + 14 + w_, cy + h_ / 2)
        placed.append(best)
        text(fr.ax, best[0], best[1], lbl, ls, color=INK)
        listed.append(f"{nm} {xv:.0f}% same day and {yv:.1f} {yunit}")
    fr.save(name, f"A scatter plot of {stat['n']} local NHS areas: {xlab} across, {ylab} up. Spearman's r = {stat['r']:.2f}. "
                  f"Labelled: {'; '.join(listed)}.", shapes=False)


def scatters(kind):
    c = F["correlations"]
    scatter(kind, "6a-scatter-strongest-gp-slot-issues", "pct_same_day", "slot_issues_per_100",
            "GP appointments on the day booked, %", "slot issues per 100 direct bookings", cap=200,
            stat=c["gp_sameday~referral"],
            what="Across: appointments with a GP on the day booked, Aug 2026. Up: slot issues per 100 direct bookings, "
                 "Sep 2026, capped at 200. The strongest link between any two of the four stages, and still weak.",
            foot_extra="Slot issues track how each hospital set up the booking system.", yunit="slot issues per 100 bookings")
    scatter(kind, "6b-scatter-weakest-gp-hospital", "pct_same_day", "treated_median",
            "GP appointments on the day booked, %", "typical total wait of people treated, weeks",
            stat=c["gp_sameday~hospital"],
            what="Across: appointments with a GP on the day booked, Aug 2026. Up: typical total wait of people treated in "
                 "hospital, all departments, Aug 2026. The weakest link between any two of the four stages.",
            yunit="weeks")


if __name__ == "__main__":
    for kind in SIZES:
        ladders(kind)
        journey_map(kind)
        stage_maps(kind)
        surprise(kind)
        table(kind)
        scatters(kind)
    (OUT / "alt-text.md").write_text("# Alt text, the whole wait\n\nNo titles: the headline zone is left blank on purpose. "
                                     "Same alt text applies to the PNG and SVG of each.\n\n" +
                                     "\n".join(f"- **{k}:** {v}" for k, v in sorted(ALT.items())) + "\n")
    print("layout problems:", len(PROBLEMS))
    for p in PROBLEMS:
        print("  " + p)
