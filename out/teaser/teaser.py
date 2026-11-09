"""Tuesday teaser video, postcode lottery week (v2, 1 November): code-rendered, no image or video models.

Run from the project folder, after kitchen/reconcile.py passes and out/flow-view/compute.py has run:
    .venv-slides/bin/python -W ignore out/teaser/teaser.py
Writes out/teaser/: facts.json, teaser.mp4 (1080x1350, 30 fps, H.264), teaser.gif (720 wide), final-frame.png,
contact-sheet.png and frames/beat-*.png (one per beat, for the contact sheet and the layout check).

Facts, all from the kitchen:
  trusts   NHS trusts (acute and specialist; independent providers excluded) with waits in the August 2026 RTT file,
           types from lab/data/meta.json; each trust's area = the local NHS area (ICB) where most of its waits live
           (out/flow-view/data/flow_long.csv, the kitchen's commissioner-to-area mapping), falling back to the trust's own ICB
  shading  share of waits over 52 weeks, all departments, August 2026, by where patients live (area_history.csv);
           an area is grey (no figure) where hospitals that sent no figures held over 2% of its waits
Everything is drawn at 2x and halved, so edges are smooth.
"""
import json
import math
import random
import re
import subprocess
import sys
from pathlib import Path

import pandas as pd
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
FONTS = PROJECT / "skills/leo-infographic/assets/fonts"
W, H, FPS, S = 1080, 1350, 30, 2                 # S: supersampling
PAPER, INK, INK2, INK3 = "#F7F1E6", "#1F2A26", "#5F5E5A", "#888780"
GREEN, CLAY, GREY, LINE, NEUTRAL = "#2F6B4F", "#D85A30", "#B4B2A9", "#D3D1C7", "#E6E0D2"
M = 80                                            # side margin
GAP_LIMIT = 2.0
FOOT9 = "Independent. Not affiliated with or endorsed by the NHS."
FOOT_ONS = "Map boundaries: Office for National Statistics, Open Government Licence. Contains OS data © Crown copyright and database right 2026."
# Beats: (start, length) in seconds
BEATS = [(0, 2.5), (2.5, 6.5), (9, 0), (9, 4.5), (13.5, 5.5), (19, 4), (23, 4.5), (27.5, 3.5), (31, 3.5)]
TOTAL = 34.5
TITLE = "THE POSTCODE LOTTERY"
random.seed(7)


# ---------------------------------------------------------------- facts

def facts():
    meta = json.loads((PROJECT / "lab/data/meta.json").read_text())["providers"]
    L = pd.read_csv(PROJECT / "out/flow-view/data/flow_long.csv")
    w = L[(L.month == "2026-08") & (L.measure == "waiting")]
    nhs = sorted(c for c in set(w.provider) if meta.get(c, {}).get("type") in ("acute", "specialist"))
    own = json.loads((PROJECT / "data/processed/rtt/icb_mapping.json").read_text())
    by = w[w.provider.isin(nhs) & (w.area != "Unknown")].groupby(["provider", "area"]).value.sum()
    trusts = {}
    for c in nhs:
        if c in by.index.get_level_values(0):
            s = by.loc[c]
            trusts[c] = {"area": s.idxmax(), "share_of_its_waits": round(s.max() / s.sum() * 100, 1), "fallback": False}
        else:
            trusts[c] = {"area": own.get("by_provider_code", {}).get(c), "fallback": True}
    h = pd.read_csv(PROJECT / "data/processed/rtt/area_history.csv")
    g = h[(h.month == "2026-08") & (h.treatment_function_code == "C_999") & (h.icb != "Unknown")]
    shade = {}
    for r in g.itertuples():
        ok = (r.pct_waits_missing if r.pct_waits_missing == r.pct_waits_missing else 0) <= GAP_LIMIT
        shade[r.icb] = {"share_over_52": round(r.over_52_weeks / r.total_patients * 100, 2) if ok else None,
                        "over_52": int(r.over_52_weeks), "waits": int(r.total_patients),
                        "pct_waits_missing": round(float(r.pct_waits_missing or 0), 1)}
    rec = pd.read_csv(HERE.parent / "flow-view/data/reconcile.csv")
    row = rec[(rec.month == "2026-08") & (rec.measure == "waiting")].iloc[0]
    assert bool(row.match) and int(row.ours) == int(row.published)
    f = {"england_total": int(row.ours), "england_total_published": int(row.published), "england_total_matches": True,"month": "2026-08", "nhs_trusts": len(nhs), "trust_types": "acute and specialist (lab/data/meta.json), independent excluded",
         "trusts": trusts, "areas": len(shade), "shading": shade,
         "shading_measure": "share of waits over 52 weeks, all departments, by where patients live; null = hospitals that sent no figures held over 2% of the area's waits",
         "no_figure": sorted(k for k, v in shade.items() if v["share_over_52"] is None)}
    (HERE / "facts.json").write_text(json.dumps(f, indent=1))
    return f


# ---------------------------------------------------------------- helpers

def font(size, bold=False):
    return ImageFont.truetype(str(FONTS / ("Figtree-Bold-static.ttf" if bold else "Figtree-Regular-static.ttf")), int(size * S))


def serif(size):
    return ImageFont.truetype(str(HERE / "fonts/fraunces-latin-600-normal.woff2"), int(size * S))


def ease(t):                                      # ease-out cubic, clamped
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def prog(t, start, length):
    return ease((t - start) / length) if length else float(t >= start)


def mix(c1, c2, a):
    c1, c2 = [tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in (c1, c2)]
    return tuple(round(x + (y - x) * a) for x, y in zip(c1, c2))


def rgba(c, a):
    return (*[int(c[i:i + 2], 16) for i in (1, 3, 5)], int(255 * max(0, min(1, a))))


def wrap(text, f, width):
    words, lines, cur = text.split(), [], ""
    for wd in words:
        trial = (cur + " " + wd).strip()
        if f.getlength(trial) <= width * S or not cur:
            cur = trial
        else:
            lines.append(cur); cur = wd
    return lines + [cur]


class Frame:
    """A 2x canvas with an alpha-composited text and shape API in 1x coordinates."""
    def __init__(self):
        self.img = Image.new("RGBA", (W * S, H * S), PAPER)
        self.boxes = []                           # (name, x0, y0, x1, y1) of text, for the layout check

    def text(self, x, y, s, f, color, alpha=1.0, anchor="la", name=None):
        if alpha <= 0.01:
            return
        d = ImageDraw.Draw(self.img)
        b = d.textbbox((x * S, y * S), s, font=f, anchor=anchor)
        if b[2] <= 0 or b[0] >= self.img.width or b[3] <= 0 or b[1] >= self.img.height:
            return                                                         # entirely off the canvas (mid-swipe)
        x0, y0 = max(0, int(b[0]) - 4), max(0, int(b[1]) - 4)           # draw on a small layer, then composite it
        layer = Image.new("RGBA", (int(b[2]) - x0 + 8, int(b[3]) - y0 + 8), (0, 0, 0, 0))
        ImageDraw.Draw(layer).text((x * S - x0, y * S - y0), s, font=f, fill=rgba(color, alpha), anchor=anchor)
        self.img.alpha_composite(layer, (x0, y0))
        self.boxes.append((name or s[:24], *[v / S for v in b]))

    def para(self, x, y, s, size, color, width, alpha=1.0, bold=False, gap=1.25, anchor="la", name=None):
        f = font(size, bold)
        for i, line in enumerate(wrap(s, f, width)):
            self.text(x, y + i * size * gap, line, f, color, alpha, anchor, name or s[:24])
        return y + len(wrap(s, f, width)) * size * gap

    def layer(self, im, alpha):
        if alpha <= 0.01:
            return
        if alpha < 0.999:
            im = im.copy()
            im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
        self.img.alpha_composite(im)

    def layer_masked(self, im, edge, soft, alpha):
        """Composite im where y < edge (1x), with a soft band of `soft` px, scaled by alpha."""
        if alpha <= 0.01:
            return
        mask = Image.new("L", im.size, 0)
        d = ImageDraw.Draw(mask)
        e, sft = edge * S, soft * S
        d.rectangle([0, 0, im.width, max(0, e - sft)], fill=int(255 * alpha))
        steps = 24
        for i in range(steps):
            y0 = e - sft + i * sft / steps
            d.rectangle([0, y0, im.width, y0 + sft / steps + 1], fill=int(255 * alpha * (1 - (i + 0.5) / steps)))
        cut = im.copy()
        cut.putalpha(Image.fromarray((__import__("numpy").asarray(cut.getchannel("A"), dtype="uint16") * __import__("numpy").asarray(mask, dtype="uint16") // 255).astype("uint8")))
        self.img.alpha_composite(cut)

    def out(self):
        return self.img.convert("RGB").reduce(S)


# ---------------------------------------------------------------- the map

MAP = (110, 360, 970, 1185)                       # x0, y0, x1, y1 (1x) of the map box


def load_map(f):
    geo = json.loads((PROJECT / "data/raw/icb_boundaries/icb_2026_bsc.geojson").read_text())["features"]
    rings = lambda g: [r for p in (g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]) for r in p]
    xs = [p[0] for ft in geo for r in rings(ft["geometry"]) for p in r]
    ys = [p[1] for ft in geo for r in rings(ft["geometry"]) for p in r]
    sc = min((MAP[2] - MAP[0]) / (max(xs) - min(xs)), (MAP[3] - MAP[1]) / (max(ys) - min(ys)))
    ox = MAP[0] + ((MAP[2] - MAP[0]) - (max(xs) - min(xs)) * sc) / 2
    px = lambda x: ox + (x - min(xs)) * sc
    py = lambda y: MAP[1] + (max(ys) - y) * sc
    areas = {}
    for ft in geo:
        nm = ft["properties"]["ICB26NM"].upper()
        polys = [[(px(x), py(y)) for x, y in r[::2] or r] for r in rings(ft["geometry"]) if len(r) > 6]   # simplified: every 2nd point
        big = max(polys, key=lambda p: abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1]))))
        area2 = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(big, big[1:] + big[:1])) / 2
        cx = sum((a[0] + b[0]) * (a[0] * b[1] - b[0] * a[1]) for a, b in zip(big, big[1:] + big[:1])) / (6 * area2)
        cy = sum((a[1] + b[1]) * (a[0] * b[1] - b[0] * a[1]) for a, b in zip(big, big[1:] + big[:1])) / (6 * area2)
        areas[nm] = {"polys": polys, "centre": (cx, cy)}
    vals = [v["share_over_52"] for v in f["shading"].values() if v["share_over_52"] is not None]
    lo, hi = 0, max(vals)
    def draw(fill):
        im = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for nm, a in areas.items():
            for p in a["polys"]:
                d.polygon([(x * S, y * S) for x, y in p], fill=fill(nm), outline=PAPER, width=2 * S // 2 + 1)
        return im
    neutral = draw(lambda nm: NEUTRAL)
    def shade(nm):
        v = f["shading"].get(nm, {}).get("share_over_52")
        return GREY if v is None else mix(NEUTRAL, CLAY, (v - lo) / (hi - lo))
    shaded = draw(shade)
    return areas, neutral, shaded, (lo, hi)


# ---------------------------------------------------------------- scenes

ENGLAND_TOTAL = None                              # set in main() from facts.json


def grid_layout(n, cols=13, pitch=66):
    """A neat grid, columns aligned, centred in the map box."""
    rows = math.ceil(n / cols)
    x0 = (MAP[0] + MAP[2]) / 2 - (cols - 1) * pitch / 2
    y0 = (MAP[1] + MAP[3]) / 2 - (rows - 1) * pitch / 2 + 10
    return [(x0 + (i % cols) * pitch, y0 + (i // cols) * pitch) for i in range(n)]


def hospital_icon(fr, x, y, size, alpha):
    """A small building with a cross: a rounded square in grey with a paper cross."""
    if alpha <= 0.01 or size < 2:
        return
    d = ImageDraw.Draw(fr.img)
    r = size / 2
    d.rounded_rectangle([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], radius=int(size * 0.18 * S), fill=rgba(GREY, alpha))
    if size >= 14:
        arm, th = size * 0.28, size * 0.11
        d.rectangle([(x - arm) * S, (y - th) * S, (x + arm) * S, (y + th) * S], fill=rgba(PAPER, alpha))
        d.rectangle([(x - th) * S, (y - arm) * S, (x + th) * S, (y + arm) * S], fill=rgba(PAPER, alpha))


def heartbeat(fr, cx, cy, w, p, blip=0.0):
    """The logo mark drawn like a monitor trace: flat, a dip, a small rise, a dip, the tall peak, back to flat, then the
    clay dot. The dot is the moving tip while it draws (p in 0..1), and settles as the full stop. blip pulses the dot."""
    h = w * 0.5
    trace = [(0, 0), (0.26, 0), (0.34, 0.55), (0.42, -0.08), (0.50, 0.55), (0.59, -1.0), (0.67, 0), (0.84, 0)]
    pts = [(cx - w / 2 + x * w, cy + y * h * 0.5) for x, y in trace]
    seg = [math.dist(a, b) for a, b in zip(pts, pts[1:])]
    target = sum(seg) * max(0.0, min(p, 1.0))
    drawn, acc = [pts[0]], 0
    for (a, b), L in zip(zip(pts, pts[1:]), seg):
        if acc + L <= target:
            drawn.append(b); acc += L
        else:
            k = (target - acc) / L
            drawn.append((a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)); break
    d = ImageDraw.Draw(fr.img)
    lw = int(w / 26 * S)
    if len(drawn) > 1:
        d.line([(x * S, y * S) for x, y in drawn], fill=GREEN, width=lw, joint="curve")
        for x, y in (drawn[0], drawn[-1]):
            d.ellipse([x * S - lw / 2, y * S - lw / 2, x * S + lw / 2, y * S + lw / 2], fill=GREEN)
    # The dot: at the tip while drawing, then at rest after the flat line, with a pulse
    if p < 1.0:
        dx, dy = drawn[-1]
    else:
        dx, dy = cx - w / 2 + w * 0.91, cy
    r = w / 24 * (1 + 0.35 * blip) * S
    d.ellipse([dx * S - r, dy * S - r, dx * S + r, dy * S + r], fill=CLAY)
    fr.boxes.append(("heartbeat", cx - w / 2, cy - h * 0.55, cx - w / 2 + w * 0.95, cy + h * 0.35))


def legend(fr, alpha):
    """A small key under the map: a bar from paper-grey to clay, and a grey swatch for areas with no figure."""
    if alpha <= 0.01:
        return
    d = ImageDraw.Draw(fr.img)
    x0, x1, y = W / 2 - 230, W / 2 + 230, MAP[3] + 14
    n = 60
    for i in range(n):
        d.rectangle([(x0 + (x1 - x0) * i / n) * S, y * S, (x0 + (x1 - x0) * (i + 1) / n) * S + 1, (y + 14) * S],
                    fill=rgba("#%02X%02X%02X" % mix(NEUTRAL, CLAY, i / (n - 1)), alpha))
    f = font(28)
    fr.text(x0, y + 26, "Fewer", f, INK2, alpha, name="legend-l")
    fr.text(x1, y + 26, "More waits over a year", f, INK2, alpha, "ra", name="legend-r")
    sx = W / 2 - 86
    d.rectangle([sx * S, (y + 74) * S, (sx + 22) * S, (y + 96) * S], fill=rgba(GREY, alpha))
    fr.text(sx + 34, y + 70, "Figures incomplete", f, INK2, alpha, name="legend-g")


def tick(fr, cx, cy, size, p):
    if p <= 0:
        return
    k = 1.4 - 0.4 * p
    pts = [(-0.45, 0.0), (-0.12, 0.33), (0.5, -0.38)]
    d = ImageDraw.Draw(fr.img)
    r = size * k
    d.ellipse([(cx - r * 0.75) * S, (cy - r * 0.75) * S, (cx + r * 0.75) * S, (cy + r * 0.75) * S], fill=rgba(GREEN, p))
    d.line([((cx + x * r) * S, (cy + y * r) * S) for x, y in pts], fill=rgba(PAPER, p), width=int(r * 0.16 * S), joint="curve")
    fr.boxes.append(("tick", cx - r * 0.75, cy - r * 0.75, cx + r * 0.75, cy + r * 0.75))


def footer(fr, lines, alpha):
    f = font(22)
    ls = [l for t in lines for l in wrap(t, f, W - 2 * M)]
    y = H - 50 - len(ls) * 29
    for i, l in enumerate(ls):
        fr.text(M, y + i * 29, l, f, INK3, alpha, name="footer")


def ease_in(t):
    t = max(0.0, min(1.0, t))
    return t ** 3


def render(t, F, MAPS, blocks):
    areas, neutral, shaded, _ = MAPS
    fr = Frame()
    b = [s for s, _ in BEATS]
    fade_out = lambda end, d=0.35: 1 - prog(t, end - d, d)
    cx = W / 2
    n = F["nhs_trusts"]

    # 1. This week on / masthead
    if t < b[1] + 0.4:
        a = prog(t, 0.1, 0.8) * fade_out(b[1] + 0.4)
        fr.text(cx, 470, "This week on", font(36), INK2, a, "ma")
        a2 = prog(t, 0.6, 1.0) * fade_out(b[1] + 0.4)
        fr.text(cx, 530 + 30 * (1 - prog(t, 0.6, 1.0)), "The Waiting Times", serif(88), INK, a2, "ma", name="masthead")
        fr.text(cx, 680, "Monday 2 November 2026", font(28), INK3, prog(t, 1.2, 0.8) * fade_out(b[1] + 0.4), "ma", name="date1")

    # 2. The reel title: letters spin and lock left to right, hold, then the line rises in under it
    if b[1] <= t < b[3] + 0.4:
        a = fade_out(b[3] + 0.4)
        f = font(92, True)
        lines = ["THE POSTCODE", "LOTTERY"]
        letters = [(li, ci, ch) for li, line in enumerate(lines) for ci, ch in enumerate(line) if ch != " "]
        for k, (li, ci, ch) in enumerate(letters):
            x = M + f.getlength(lines[li][:ci]) / S
            lock = b[1] + 0.4 + k * 0.12
            if t < lock:
                rnd = random.Random(int(t * FPS) * 100 + k)
                glyph = rnd.choice("ABCDEFGHJKLNOPQRSTUVXYZ")          # no M or W: too wide for a letter slot
                gx = x + (f.getlength(ch) - f.getlength(glyph)) / S / 2
                fr.text(gx, 430 + li * 110, glyph, f, CLAY, 0.45 * a, name="reel")
            else:
                fr.text(x, 430 + li * 110 - 12 * (1 - prog(t, lock, 0.25)), ch, f, CLAY, a, name="title")
        rise = prog(t, b[1] + 3.0, 0.8)
        if rise > 0:
            fr.para(M, 700 + 18 * (1 - rise), "How where you live in England affects how long you wait for the same kind of treatment.",
                    44, INK, W - 2 * M, rise * a, bold=True, name="line3")

    # 4-7: the text at the top, one line per beat
    lines = {3: ("What we did", "We took the monthly waiting list data NHS England publishes for every hospital trust."),
             4: (None, "We rebuilt it for England's 36 local NHS areas."),
             5: (None, "We matched our England totals to NHS England's own figures."),
             6: (None, "Now we can see how waits for the same kind of treatment differ by where you live.")}
    for k, (label, s) in lines.items():
        start, length = BEATS[k]
        end = start + length
        if start - 0.05 <= t < end + 0.3:
            a = prog(t, start, 0.6) * fade_out(end + 0.3, 0.3)
            y = 110
            if label:
                fr.text(M, y, label.upper(), font(28, True), GREEN, a, name="label")
                y += 52
            fr.para(M, y, s, 46, INK, W - 2 * M, a, bold=True, name=f"text{k}")

    # 4. Hospital icons tile on in a neat grid, and hold
    # 5. ...then shrink to dots and travel, slowly, to their area; the map rises beneath them and they settle into it
    if b[3] <= t < b[5]:
        for i, (code, (gx, gy)) in enumerate(blocks):
            appear = prog(t, b[3] + 0.7 + i * (2.0 / n), 0.4)
            if appear <= 0:
                continue
            target = areas.get(F["trusts"][code]["area"], {}).get("centre", (gx, gy))
            fly = prog(t, b[4] + 0.6 + i * (1.2 / n), 1.8)
            x, y = gx + (target[0] - gx) * fly, gy + (target[1] - gy) * fly
            size = 40 * (0.6 + 0.4 * appear) * (1 - 0.72 * fly)
            alpha = appear * (1 - prog(t, b[4] + 3.6, 1.0))
            if fly > 0.9:
                d = ImageDraw.Draw(fr.img)
                r = size / 2
                d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=rgba(INK2, alpha))
            else:
                hospital_icon(fr, x, y, size, alpha)
    if b[4] + 1.6 <= t < b[6]:
        fr.layer(neutral, prog(t, b[4] + 1.6, 1.6) * (fade_out(b[5] + 0.9, 0.5) if t < b[6] else 1))

    # 6. The matching: two totals count up and lock on the same number, then a tick
    if b[5] <= t < b[6] + 0.3:
        a = prog(t, b[5] + 0.3, 0.5) * fade_out(b[6] + 0.3, 0.3)
        count = prog(t, b[5] + 0.6, 1.8)
        locked = count >= 0.999
        total = ENGLAND_TOTAL
        shown = int(total * count) if not locked else total
        y0 = 560
        for i, (label, xx) in enumerate((("Our total", 300), ("NHS England's", 780))):
            fr.text(xx, y0, label, font(30), INK2, a, "ma", name=f"lab{i}")
            wobble = 0 if locked else random.Random(int(t * FPS) * 7 + i).randint(0, 999) if count < 0.95 else 0
            v = shown if locked else (shown // 1000) * 1000 + wobble
            fr.text(xx, y0 + 50, f"{v:,}", font(64, True), GREEN if locked else INK, a, "ma", name=f"num{i}")
        fr.text(cx, y0 + 60, "=", font(64, True), GREEN if locked else INK3, a, "ma", name="equals")
        fr.text(cx, y0 + 170, "waits in England, August 2026", font(30), INK2, a, "ma", name="sub")
        tick(fr, cx, y0 + 330, 70, prog(t, b[5] + 2.6, 0.5) * a)

    # 7. The map comes back, and the shading is revealed by a slow scan from north to south, with a hairline at the
    #    edge; then a small legend fades in under it
    if b[6] <= t < b[7] + 0.5:
        out = fade_out(b[7] + 0.5, 0.5)
        fr.layer(neutral, prog(t, b[6], 0.8) * out)
        scan = prog(t, b[6] + 0.9, 2.2)
        if scan > 0:
            top, bot = MAP[1] - 30, MAP[3] + 30
            edge = top + (bot - top) * scan
            fr.layer_masked(shaded, edge, 70, out)
            if scan < 1:
                d = ImageDraw.Draw(fr.img)
                d.line([(MAP[0] - 20) * S, edge * S, (MAP[2] + 20) * S, edge * S], fill=rgba(INK, 0.55 * out * (1 - prog(t, b[6] + 2.9, 0.3))), width=S)
        legend(fr, prog(t, b[6] + 2.6, 0.7) * out)

    # 8. The headline card
    if b[7] <= t < b[8] + 0.3:
        a = fade_out(b[8] + 0.3, 0.3)
        fr.text(cx, 470 - 16 * (1 - prog(t, b[7] + 0.3, 0.6)), "The Postcode Lottery", font(80, True), CLAY, prog(t, b[7] + 0.3, 0.6) * a, "ma", name="head8")
        for i, (line, date, colour) in enumerate((("Thursday: results (LinkedIn)", "5 November 2026", INK),
                                                  ("Friday: opinion (Substack)", "6 November 2026", GREEN))):
            p = prog(t, b[7] + 1.0 + i * 0.6, 0.6)
            y = 630 + i * 140 - 16 * (1 - p)
            fr.text(cx, y, line, font(46, True), colour, p * a, "ma", name=f"day{i}")
            fr.text(cx, y + 62, date, font(28), INK3, p * a, "ma", name=f"date{i}")

    # 9. Close: the trace draws like a monitor, the dot blips, then the masthead
    if t >= b[8]:
        p = (t - b[8] - 0.2) / 1.5
        blip = max(0.0, math.sin((t - b[8] - 1.7) * 9)) * (1 - prog(t, b[8] + 2.6, 0.4)) if t >= b[8] + 1.7 else 0.0
        if t >= b[8] + 0.2:
            heartbeat(fr, cx, 440, 320, p, blip)
        a = prog(t, b[8] + 1.7, 0.6)
        fr.text(cx, 540, "The Waiting Times", serif(84), INK, a, "ma", name="masthead9")
        fr.para(cx, 680, "What the numbers reveal about access to care.", 34, INK2, W - 2 * M, prog(t, b[8] + 2.1, 0.6), anchor="ma", name="tagline")
        fr.text(cx, 780, "Follow for more.", font(48, True), GREEN, prog(t, b[8] + 2.5, 0.6), "ma", name="follow")
        footer(fr, [FOOT9, FOOT_ONS], prog(t, b[8] + 1.7, 0.6))
    return fr


# ---------------------------------------------------------------- checks and output

def check(fr, name):
    """Text inside the margins, no two text boxes overlapping (each line counts once; reel and title share slots)."""
    problems = []
    boxes = [bx for bx in fr.boxes if bx[0] not in ("reel",)]
    for nm, x0, y0, x1, y1 in boxes:
        if nm not in ("heartbeat", "tick") and (x0 < M - 2 or x1 > W - M + 2 or y0 < 20 or y1 > H - 20):
            problems.append(f"{name}: '{nm}' outside the margins ({x0:.0f}, {y0:.0f}, {x1:.0f}, {y1:.0f})")
    for i, a in enumerate(boxes):
        for c in boxes[i + 1:]:
            same = a[0] == c[0]
            if not same and a[1] < c[3] and c[1] < a[3] and a[2] < c[4] and c[2] < a[4]:
                problems.append(f"{name}: '{a[0]}' overlaps '{c[0]}'")
    return problems


def main():
    F = facts()
    print(f"NHS trusts (acute and specialist) in the August 2026 file: {F['nhs_trusts']}; fallbacks: "
          f"{sum(v['fallback'] for v in F['trusts'].values())}; areas with no figure: {len(F['no_figure'])}")
    MAPS = load_map(F)
    global ENGLAND_TOTAL
    ENGLAND_TOTAL = F["england_total"]
    codes = sorted(F["trusts"], key=lambda c: MAPS[0].get(F["trusts"][c]["area"], {"centre": (0, 0)})["centre"][1])
    blocks = list(zip(codes, grid_layout(len(codes))))
    (HERE / "frames").mkdir(exist_ok=True)
    # One check frame per beat, near its end (when everything in it is showing)
    beats = [s + l - 0.5 for s, l in BEATS]
    beats[1] = BEATS[1][0] + 2.7                  # the title locked in, before the line under it
    beats[2] = BEATS[1][0] + 5.5                  # title and line together
    beats[-1] = TOTAL - 1 / FPS
    problems = []
    for i, t in enumerate(beats):
        fr = render(t, F, MAPS, blocks)
        problems += check(fr, f"beat {i + 1}")
        fr.out().save(HERE / "frames" / f"beat-{i + 1}.png")
        if i == 8:
            fr.out().save(HERE / "final-frame.png")
            hb = [b for b in fr.boxes if b[0] == "heartbeat"][0]
            centre = (hb[1] + hb[3]) / 2
            if abs(centre - W / 2) > 25:
                problems.append(f"logo off centre by {centre - W / 2:.0f}px")
    print("layout problems:", len(problems))
    for p in problems:
        print("  " + p)
    # Contact sheet: 3 x 3
    sheet = Image.new("RGB", (3 * 360 + 40, 3 * 450 + 40), "white")
    for i in range(9):
        im = Image.open(HERE / "frames" / f"beat-{i + 1}.png").resize((360, 450))
        sheet.paste(im, (10 + (i % 3) * 370, 10 + (i // 3) * 460))
    sheet.save(HERE / "contact-sheet.png")
    if "--sheet-only" in sys.argv:
        return
    # The video: raw frames piped to ffmpeg
    mp4 = HERE / "teaser.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                           "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "slow", "-crf", "18", "-movflags", "+faststart",
                           str(mp4)], stdin=subprocess.PIPE)
    for k in range(int(TOTAL * FPS)):
        ff.stdin.write(render(k / FPS, F, MAPS, blocks).out().tobytes())
        if k % 150 == 0:
            print(f"  frame {k}/{int(TOTAL * FPS)}", flush=True)
    ff.stdin.close(); ff.wait()
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp4), "-vf",
                    "fps=15,scale=720:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=bayer:bayer_scale=4",
                    str(HERE / "teaser.gif")], check=True)
    print("wrote", mp4, HERE / "teaser.gif")


if __name__ == "__main__":
    main()
