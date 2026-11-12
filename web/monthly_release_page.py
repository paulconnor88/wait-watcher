"""The monthly report page, /monthly-release/ (rehearsal: not wired into web/build.py yet).

Usage:  python3 web/monthly_release_page.py --month 2026-08 --out <site root> [--draft]
Reads:  out/monthly-release/<month>/facts.json (out/monthly-release/compute.py) and data/releases/<month>.json
Writes: <site root>/monthly-release/index.html

A chart-led article: short commentary, one chart per point, the method in notes underneath. Every number and
every chart mark is drawn by code from those two files; only words are written here. Tokens follow the release
page (web/release_pages.py). Where patients live (areas) and who treats them (hospitals) are separate sections
with separate counts, never mixed.

Colour: one dark ink line for a single series, clay for the thing the sentence is about, grey for context.
Where good and bad sit side by side, dark green (#1F4A36) and clay (#D85A30): this pair passes the dataviz
colour-blind check (protan dE 16.7); the house green with clay does not. Every coloured mark also has a sign
or a label, so colour is never the only cue.
"""
import argparse
import calendar
import html
import json
import math
import re
from pathlib import Path

from release_pages import CSS as REL_CSS, nice_name as _nice, CAVEAT, OGL, ONE_PERSON

WEB = Path(__file__).resolve().parent
P = WEB.parent
esc = html.escape

INK, MU, FAINT, GRID, GREY = "#1E1B16", "#5B554B", "#8A8478", "#E8DFCF", "#B4B2A9"
CLAY, GOOD, BAND = "#D85A30", "#1F4A36", "#F1EADC"
W = 680
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link href="https://fonts.googleapis.com/css2?family=Figtree:wght@400;500;600;700&display=swap" rel="stylesheet">')

SHORT = {"Bath and North East Somerset, Swindon and Wiltshire": "Bath, Swindon and Wiltshire",
         "Bristol, North Somerset and South Gloucestershire": "Bristol, N Somerset, S Glos",
         "Leicester, Leicestershire and Rutland": "Leicester, Leics and Rutland",
         "Cornwall and the Isles of Scilly": "Cornwall and Scilly",
         "Staffordshire and Stoke-on-Trent": "Staffs and Stoke", "North East and North Cumbria": "North East and N Cumbria",
         "Herefordshire and Worcestershire": "Herefordshire and Worcs", "Shropshire, Telford and Wrekin": "Shropshire, Telford, Wrekin",
         "Humber and North Yorkshire": "Humber and N Yorkshire", "Hampshire and Isle of Wight": "Hampshire and IoW",
         "Nottingham and Nottinghamshire": "Nottingham and Notts", "Coventry and Warwickshire": "Coventry and Warwicks",
         "Lancashire and South Cumbria": "Lancashire and S Cumbria", "Cambridgeshire and Peterborough": "Cambs and Peterborough",
         "Buckinghamshire, Oxfordshire and Berkshire West": "Bucks, Oxon, Berks West"}

CSS = """
.rel{max-width:720px}
.kick{font-weight:600;font-size:14px;letter-spacing:.06em;text-transform:uppercase;color:var(--clt);margin:0 0 10px}
.rel h1{font-size:36px;line-height:1.12;margin:0 0 14px}
.stand{font-size:20px;line-height:1.45;color:var(--tx);margin:0 0 14px}
.by{font-size:14px;color:var(--mu);border-top:1px solid var(--bd);border-bottom:1px solid var(--bd);padding:10px 0;margin:0 0 24px}
.draft{font-size:14px;background:var(--cltint);border-left:4px solid var(--cl);padding:10px 14px;margin:0 0 24px;border-radius:4px}
.tiles{display:grid;grid-template-columns:repeat(3,1fr);gap:0;border-top:3px solid var(--tx);margin:0 0 36px}
.tile{padding:14px 14px 4px 0}.tile+.tile{padding-left:14px;border-left:1px solid var(--bd)}
.tile .l{font-size:14px;color:var(--mu);margin:0 0 4px;line-height:1.3}.tile .v{font-weight:700;font-size:32px;line-height:1.05;margin:0 0 6px}
.tile .d{font-size:14px;margin:0;line-height:1.35}.tile .d b{color:var(--clt)}
article h2{font-size:26px;line-height:1.2;margin:44px 0 12px;font-weight:700}
article p.t{font-size:18px;line-height:1.6;margin:0 0 16px}
figure{margin:22px 0 28px}
figure .ct{font-weight:700;font-size:17px;margin:0 0 2px}figure .cs{font-size:15px;color:var(--mu);margin:0 0 10px;line-height:1.4}
figure svg{width:100%;height:auto;display:block;overflow:visible}
figure svg text{font-family:Figtree,system-ui,sans-serif}
figcaption{font-size:13px;color:var(--mu);line-height:1.5;margin-top:8px;border-top:1px solid var(--bd);padding-top:8px}
.tabs{display:flex;gap:8px;flex-wrap:wrap;margin:6px 0 12px}
.tab{min-height:40px;padding:0 14px;border-radius:999px;border:1.5px solid var(--in);background:var(--cd);font-family:inherit;
font-weight:600;font-size:14px;color:var(--tx);cursor:pointer}.tab.on{background:var(--tx);border-color:var(--tx);color:#fff}
.panel[hidden]{display:none}
.key{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:13px;color:var(--mu);margin:0 0 6px}
.key i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px;vertical-align:-1px}
.key i.band{border-radius:2px;background:#F1EADC;border:1px solid #E3D9C6}
table.mv{width:100%;border-collapse:collapse;font-size:15px;margin:8px 0 4px}
table.mv th{text-align:left;font-weight:600;color:var(--mu);font-size:13px;padding:6px 8px 6px 0;border-bottom:1px solid var(--bd)}
table.mv td{padding:7px 8px 7px 0;border-bottom:1px solid var(--bd);vertical-align:top}
table.mv td.n,table.mv th.n{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}
details.notes{margin:4px 0 0}details.notes summary{font-size:14px;min-height:36px}
details.notes p,details.notes li{font-size:14px;color:var(--mu);line-height:1.55}
.split{border-top:3px solid var(--tx);margin-top:48px;padding-top:4px}
.split p.kick{margin-top:10px}
#tip{position:fixed;pointer-events:none;background:var(--tx);color:var(--bg);font-size:13px;line-height:1.35;padding:6px 10px;
border-radius:6px;max-width:260px;opacity:0;transition:opacity .1s;z-index:9}#tip.on{opacity:1}
[data-tip]{cursor:default}[data-tip]:focus{outline:none}[data-tip]:focus-visible{outline:2px solid var(--cl)}
.cn{display:none}
@media (max-width:560px){.cw{display:none}.cn{display:block}.rel h1{font-size:29px}.stand{font-size:18px}.tiles{grid-template-columns:1fr}
.tile+.tile{padding-left:0;border-left:0;border-top:1px solid var(--bd)}article p.t{font-size:17px}}
@media (prefers-reduced-motion:reduce){#tip{transition:none}}
"""

JS = r"""(function(){var t=document.getElementById("tip");
function show(e,el){t.textContent=el.getAttribute("data-tip");t.classList.add("on");var x=(e.clientX||el.getBoundingClientRect().left)+14,
y=(e.clientY||el.getBoundingClientRect().top)+14;if(x+270>innerWidth)x=innerWidth-270;t.style.left=x+"px";t.style.top=y+"px"}
document.addEventListener("mouseover",function(e){var el=e.target.closest("[data-tip]");if(el)show(e,el)});
document.addEventListener("mousemove",function(e){var el=e.target.closest("[data-tip]");if(el)show(e,el);else t.classList.remove("on")});
document.addEventListener("focusin",function(e){var el=e.target.closest("[data-tip]");if(el)show({},el)});
document.addEventListener("focusout",function(){t.classList.remove("on")});
[].forEach.call(document.querySelectorAll(".tabs"),function(g){g.addEventListener("click",function(e){var b=e.target.closest(".tab");if(!b)return;
[].forEach.call(g.querySelectorAll(".tab"),function(x){var on=x===b;x.classList.toggle("on",on);x.setAttribute("aria-selected",on);
document.getElementById(x.getAttribute("aria-controls")).hidden=!on})})})})();"""


# ---------------------------------------------------------------- formatting

def nice_name(n):
    return re.sub(r"\bMsk\b", "MSK", _nice(n))


def mon(m):
    return calendar.month_name[int(m[5:])]


def mabbr(m):
    return f"{calendar.month_abbr[int(m[5:])]} {m[:4]}"


def n0(v):
    return f"{round(v):,}"


def about(n, to=-3):
    return f"{round(n, to):,.0f}"


def m2(v):
    return f"{v / 1e6:.2f}m"


def sgn(v, dp=1, unit=""):
    s = "+" if v > 0 else "-" if v < 0 else ""
    return f"{s}{abs(v):,.{dp}f}{unit}"


def short(n):
    return SHORT.get(n, n)


def T(x, y, s, size=13, color=MU, anchor="start", weight=400, extra=""):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" text-anchor="{anchor}" '
            f'font-weight="{weight}"{extra}>{esc(str(s))}</text>')


def both(draw):
    """Each chart twice: 680 wide for desktop, 340 wide for phones (so text stays readable), swapped by CSS."""
    global W
    W = 680
    wide = draw()
    W = 340
    narrow = draw()
    W = 680
    return f'<div class="cw">{wide}</div><div class="cn">{narrow}</div>'


def svg(h, body, label):
    return f'<svg viewBox="0 0 {W} {h}" role="img" aria-label="{esc(label)}">{body}</svg>'


def figure(title, sub, chart, caption, notes=None):
    n = ""
    if notes:
        n = '<details class="notes"><summary>About this chart</summary>' + "".join(f"<p>{esc(x)}</p>" for x in notes) + "</details>"
    return (f'<figure><p class="ct">{esc(title)}</p><p class="cs">{esc(sub)}</p>{chart}'
            f'<figcaption>{esc(caption)}</figcaption>{n}</figure>')


# ---------------------------------------------------------------- charts

def line_chart(months, values, lo, hi, fmt_axis, fmt_tip, ticks, notes_at, label, h=300, color=INK):
    """One series over time. notes_at: {month: (text, above_bool)} direct labels. Hover per month."""
    N = W < 500
    L, R, Tp, B = (40 if N else 54), (10 if N else 16), 16, 34
    sx = lambda i: L + i * (W - L - R) / (len(months) - 1)
    sy = lambda v: Tp + (hi - v) / (hi - lo) * (h - Tp - B)
    out = []
    for t in ticks:
        out.append(f'<line x1="{L}" x2="{W - R}" y1="{sy(t):.1f}" y2="{sy(t):.1f}" stroke="{GRID}" stroke-width="1"/>')
        out.append(T(L - 8, sy(t) + 4, fmt_axis(t), 12, FAINT, "end"))
    for i, m in enumerate(months):
        if m.endswith("-01"):
            out.append(T(sx(i), h - 10, m[:4], 12, FAINT, "middle"))
    pts = " ".join(f"{sx(i):.1f},{sy(v):.1f}" for i, v in enumerate(values))
    out.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2.25" stroke-linejoin="round"/>')
    for m, (txt, above) in notes_at.items():
        i = months.index(m)
        x, y = sx(i), sy(values[i])
        last = i == len(months) - 1
        c = CLAY if last else INK
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{5 if last else 4}" fill="{c}" stroke="#FFFDF8" stroke-width="2"/>')
        anchor = "end" if x > W - (90 if N else 140) else "start" if x < (80 if N else 120) else "middle"
        lines = txt.split("\n")
        if N and i == 0:      # phones: no room for a start label beside a steep line; the hover still gives it
            continue
        for k, line in enumerate(lines):
            yy = (y - 14 - 15 * (len(lines) - 1 - k)) if above else (y + 22 + 15 * k)
            out.append(T(x, yy, line, 13, CLAY if last else INK, anchor, 700 if k == 0 else 400))
    step = (W - L - R) / (len(months) - 1)
    for i, (m, v) in enumerate(zip(months, values)):
        out.append(f'<rect x="{sx(i) - step / 2:.1f}" y="{Tp}" width="{step:.1f}" height="{h - Tp - B}" fill="transparent" '
                   f'data-tip="{esc(mabbr(m))}: {esc(fmt_tip(v))}"/>')
    return svg(h, "".join(out), label)


def year_bars(rows, fmt, label, h=230, highlight_last=True):
    """Vertical bars from zero, one per year. rows: [(year_label, value)]."""
    L, R, Tp, B = (8 if W < 500 else 54), 10, 22, 30
    vmax = max(v for _, v in rows) * 1.15
    vmin = min(0, min(v for _, v in rows) * 1.15)
    sy = lambda v: Tp + (vmax - v) / (vmax - vmin) * (h - Tp - B)
    slot = (W - L - R) / len(rows)
    bw = slot * 0.62
    out = [f'<line x1="{L}" x2="{W - R}" y1="{sy(0):.1f}" y2="{sy(0):.1f}" stroke="{FAINT}" stroke-width="1"/>']
    top = max(r[1] for r in rows)
    for i, (yr, v) in enumerate(rows):
        x = L + slot * i + (slot - bw) / 2
        last = highlight_last and i == len(rows) - 1
        y0, y1 = sorted((sy(0), sy(v)))
        out.append(f'<rect x="{x:.1f}" y="{y0:.1f}" width="{bw:.1f}" height="{max(y1 - y0, 1):.1f}" rx="3" fill="{CLAY if last else GREY}" '
                   f'data-tip="{esc(yr)}: {esc(fmt(v))}" tabindex="0"/>')
        out.append(T(x + bw / 2, h - 10, ("’" + yr[2:]) if W < 500 else yr, 12, INK if last else FAINT, "middle", 700 if last else 400))
        if last or v == top:
            out.append(T(x + bw / 2, (sy(v) - 6) if v >= 0 else sy(v) + 16, fmt(v), 12, CLAY if last else MU, "middle", 700 if last else 400))
    return svg(h, "".join(out), label)


def diverging_rows(rows, fmt, label, highlight=None):
    """Horizontal bars either side of zero. rows: [(label, value)]."""
    L, R, rh = (60, 50, 40) if W < 500 else (120, 70, 40)
    h = rh * len(rows) + 16
    vmax = max(abs(v) for _, v in rows) * 1.05
    cx = L + (W - L - R) / 2
    sx = lambda v: cx + v / vmax * (W - L - R) / 2
    out = [f'<line x1="{cx:.1f}" x2="{cx:.1f}" y1="0" y2="{h - 8}" stroke="{FAINT}" stroke-width="1"/>']
    for i, (lab, v) in enumerate(rows):
        y = 8 + i * rh
        hi_ = lab == highlight
        x0, x1 = sorted((cx, sx(v)))
        out.append(T(L - 12, y + 19, lab, 14, INK if hi_ else MU, "end", 700 if hi_ else 400))
        out.append(f'<rect x="{x0:.1f}" y="{y + 6}" width="{max(x1 - x0, 1):.1f}" height="20" rx="3" '
                   f'fill="{CLAY if hi_ else GREY}" data-tip="{esc(lab)}: {esc(fmt(v))}" tabindex="0"/>')
        narrow_neg = W < 500 and v < 0      # phones: no room left of a negative bar, so label it right of zero
        tx = cx + 8 if narrow_neg else sx(v) + (8 if v >= 0 else -8)
        out.append(T(tx, y + 20, fmt(v), 13, CLAY if hi_ else MU, "start" if (v >= 0 or narrow_neg) else "end", 700 if hi_ else 400))
    return svg(h, "".join(out), label)


def year_lines(by_year, highlight, lo, hi, ticks, fmt, label, mark_month=None, h=300):
    """Jan to Dec, one line per year: the highlighted year in clay, earlier years grey, labelled at their ends."""
    N = W < 500
    L, R, Tp, B = (36, 44, 14, 30) if N else (44, 54, 14, 30)
    sx = lambda i: L + i * (W - L - R) / 11
    sy = lambda v: Tp + (hi - v) / (hi - lo) * (h - Tp - B)
    out = []
    if mark_month:
        out.append(f'<rect x="{sx(mark_month - 1) - (9 if N else 14):.1f}" y="{Tp}" width="{18 if N else 28}" height="{h - Tp - B}" fill="{BAND}"/>')
    for t in ticks:
        out.append(f'<line x1="{L}" x2="{W - R}" y1="{sy(t):.1f}" y2="{sy(t):.1f}" stroke="{GRID}"/>')
        out.append(T(L - 8, sy(t) + 4, fmt(t), 12, FAINT, "end"))
    for i in range(12):
        out.append(T(sx(i), h - 10, calendar.month_abbr[i + 1][0] if N else calendar.month_abbr[i + 1], 12, INK if mark_month == i + 1 else FAINT, "middle",
                     700 if mark_month == i + 1 else 400))
    for yr in sorted(by_year, key=lambda y: y == highlight):
        vals = by_year[yr]
        pts = [(sx(int(m[5:]) - 1), sy(v), m, v) for m, v in sorted(vals.items())]
        c = CLAY if yr == highlight else GREY
        out.append(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y, _, _ in pts)}" fill="none" stroke="{c}" '
                   f'stroke-width="{2.5 if yr == highlight else 2}" stroke-linejoin="round"/>')
        for x, y, m, v in pts:
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{3.5 if yr == highlight else 2.5}" fill="{c}"/>')
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="11" fill="transparent" data-tip="{esc(mabbr(m))}: {esc(fmt(v))}"/>')
        x, y = pts[-1][0], pts[-1][1]
        out.append(T(x + 8, y + 4, yr, 13, CLAY if yr == highlight else MU, "start", 700 if yr == highlight else 400))
    return svg(h, "".join(out), label)


def ranked_dots(rows, band, fmt, label, bad_up=True, marked=()):
    """Every compared area, sorted by change, around zero, with a usual month shaded.
    rows: [(name, change, tip)]. Outside the band: clay if worse, dark green if better, labelled; inside: grey."""
    rows = sorted(rows, key=lambda r: r[1], reverse=True)
    N = W < 500
    L, R, rh, Tp, pad, fs = (138, 44, 22, 26, 40, 11.5) if N else (200, 60, 21, 26, 56, 12.5)
    h = Tp + rh * len(rows) + 10
    ext = max(max(abs(r[1]) for r in rows), band * 1.6) * 1.08
    sx = lambda v: L + pad + (v + ext) / (2 * ext) * (W - L - R - pad)
    out = [f'<rect x="{sx(-band):.1f}" y="{Tp - 6}" width="{sx(band) - sx(-band):.1f}" height="{rh * len(rows) + 6}" fill="{BAND}"/>',
           f'<line x1="{sx(0):.1f}" x2="{sx(0):.1f}" y1="{Tp - 6}" y2="{h - 6}" stroke="{FAINT}"/>',
           T(sx(-band), 14, fmt(-band), 11, FAINT, "middle"), T(sx(band), 14, fmt(band), 11, FAINT, "middle")]
    for i, (name, v, tip) in enumerate(rows):
        y = Tp + i * rh + rh / 2
        out_ = abs(v) > band
        worse = (v > 0) == bad_up
        c = (CLAY if worse else GOOD) if out_ else GREY
        out.append(T(L - 8, y + 4, short(name) + (" *" if name in marked else ""), fs, INK if out_ else MU, "end", 600 if out_ else 400))
        out.append(f'<line x1="{sx(0):.1f}" x2="{sx(v):.1f}" y1="{y:.1f}" y2="{y:.1f}" stroke="{c}" stroke-width="1.5" opacity=".6"/>')
        out.append(f'<circle cx="{sx(v):.1f}" cy="{y:.1f}" r="5.5" fill="{c}" stroke="#FFFDF8" stroke-width="2"/>')
        if out_:
            out.append(T(sx(v) + (10 if v > 0 else -10), y + 4, fmt(v), 12, c, "start" if v > 0 else "end", 700))
        out.append(f'<rect x="0" y="{y - rh / 2:.1f}" width="{W}" height="{rh}" fill="transparent" data-tip="{esc(tip)}" tabindex="0"/>')
    return svg(h, "".join(out), label)


def swarm(rows, band, fmt, label, labelled, good_up=True):
    """Every compared hospital as a dot on one axis (a beeswarm), the usual month shaded, the named ones coloured."""
    N = W < 500
    L, R, r = (12, 12, 4) if N else (20, 20, 5)
    mid = 0
    ext = max(max(abs(x[1]) for x in rows), band * 1.6) * 1.08
    sx = lambda v: L + (v + ext) / (2 * ext) * (W - L - R)
    placed, marks = [], []
    for code, v, tip in sorted(rows, key=lambda x: abs(x[1])):
        x = sx(v)
        dy = 0
        for k in range(0, 60):
            dy = ((k + 1) // 2) * (2 * r + 1) * (1 if k % 2 else -1)
            if all((x - px) ** 2 + (mid + dy - py) ** 2 >= (2 * r + 0.5) ** 2 for px, py in placed):
                break
        placed.append((x, mid + dy))
        marks.append((code, v, tip, x, mid + dy))
    top_y, bot_y = min(m[4] for m in marks), max(m[4] for m in marks)
    shift = 34 - top_y + r
    marks = [(c_, v_, t_, x_, y_ + shift) for c_, v_, t_, x_, y_ in marks]
    h = int(bot_y - top_y + 2 * r + 34 + 40)
    out = [f'<rect x="{sx(-band):.1f}" y="18" width="{sx(band) - sx(-band):.1f}" height="{h - 44}" fill="{BAND}"/>',
           f'<line x1="{sx(0):.1f}" x2="{sx(0):.1f}" y1="18" y2="{h - 26}" stroke="{FAINT}"/>']
    t = -int(ext)
    while t <= ext:
        out.append(T(sx(t), h - 8, sgn(t, 0) if t else "0", 11, FAINT, "middle"))
        t += 1
    out.append(T(sx(band) + 6, 13, "a usual month", 11, FAINT, "start"))
    for code, v, tip, x, y in marks:
        named = code in labelled
        good = (v > 0) == good_up
        c = (GOOD if good else CLAY) if named else GREY
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{c}" stroke="#FFFDF8" stroke-width="1.5" data-tip="{esc(tip)}" tabindex="0"/>')
    return svg(h, "".join(out), label)


def arrows(rows, label):
    """Last month to this month for each named hospital, on one count axis. rows: [(name, last, now)]."""
    N = W < 500
    L, R, rh = (12, 44, 48) if N else (250, 30, 34)
    h = rh * len(rows) + 30
    vmax = max(max(a, b) for _, a, b, _ in rows) * 1.1
    sx = lambda v: L + v / vmax * (W - L - R)
    out = []
    for t in range(0, int(vmax) + 1, (1000 if N else 500) if vmax < 3000 else (2000 if N else 1000)):
        out.append(f'<line x1="{sx(t):.1f}" x2="{sx(t):.1f}" y1="0" y2="{h - 24}" stroke="{GRID}"/>')
        out.append(T(sx(t), h - 6, n0(t), 11, FAINT, "middle"))
    for i, (name, a, b, tip) in enumerate(rows):
        y = 6 + i * rh + rh / 2 + (8 if N else 0)
        c = CLAY if b > a else GOOD
        d = 1 if b > a else -1
        if N:
            out.append(T(L, y - 12, name, 12, INK, "start"))
        else:
            out.append(T(L - 12, y + 4, name, 12.5, INK, "end"))
        out.append(f'<line x1="{sx(a):.1f}" x2="{sx(b) - 6 * d:.1f}" y1="{y:.1f}" y2="{y:.1f}" stroke="{c}" stroke-width="2.25"/>')
        out.append(f'<path d="M{sx(b):.1f},{y:.1f} l{-9 * d},-5 l0,10 z" fill="{c}"/>')
        out.append(f'<circle cx="{sx(a):.1f}" cy="{y:.1f}" r="4" fill="{GREY}"/>')
        lx = sx(b) + 12 if d > 0 else sx(a) + 10      # rises: past the arrowhead; falls: right of where it started
        out.append(T(lx, y + 4, sgn(b - a, 0), 12, c, "start", 700))
        out.append(f'<rect x="0" y="{y - rh / 2:.1f}" width="{W}" height="{rh}" fill="transparent" tabindex="0" data-tip="{esc(tip)}"/>')
    return svg(h, "".join(out), label)


# ---------------------------------------------------------------- sections

def area_rows(rel, k, kind):
    rows = []
    for a in rel["areas"]:
        m = a["measures"][k]
        if m["now"]["status"] != "ok" or m["last_month"]["status"] != "ok":
            continue
        now, last = m["now"]["value"], m["last_month"]["value"]
        if kind == "count":
            ch = (now / last - 1) * 100
            tip = f"{a['name']}: {n0(last)} to {n0(now)} ({sgn(ch)}%)"
        else:
            ch = now - last
            tip = f"{a['name']}: {last:.1f}% to {now:.1f}% ({sgn(ch)} points)"
        rows.append((a["name"], ch, tip))
    return rows


def areas_section(F, rel):
    A = F["areas"]["changes"]
    last, ml = mon(F["last_month"]), mon(F["month"])
    specs = [("waits", "Waiting list", "count", True, lambda v: sgn(v, 1, "%"), "Change in the number of waits"),
             ("over_52", "Waits over a year", "count", True, lambda v: sgn(v, 0, "%"), "Change in waits over 52 weeks"),
             ("pct_under_18", "Under 18 weeks", "share", False, lambda v: sgn(v, 1), "Change in the share of waits under 18 weeks, points"),
             ("tests_pct_over_6", "Tests over six weeks", "share", True, lambda v: sgn(v, 1), "Change in the share of test waits past six weeks, points")]

    def why(w):
        w = w.replace("last month: ", f"in {last}, ")
        w = re.sub(r"no data: ([\d.]+)% of waits at hospitals that sent no figures", r"\1% of waits at hospitals that sent no figures", w)
        return "too few to compare" if w == "small" else w

    # Hospitals whose waits switched areas without their own list changing (compute.py's area_recoding).
    marked, recode_notes = set(), []
    for h in F["areas"].get("recoding", []):
        lost = [m for m in h["moves"] if m["change"] < 0]
        gained = sorted([m for m in h["moves"] if m["change"] > 0], key=lambda m: -m["change"])
        big = [m for m in h["moves"] if abs(m["change"]) >= 2000]
        marked.update(m["area"] for m in big)
        nm = strip_t(h["name"])
        poss = nm + ("'" if nm.endswith("s") else "'s")
        gained_txt = ", ".join("%s (%s)" % (m["area"], sgn(m["change"], 0)) for m in gained[:3])
        recode_notes.append(
            f"* {poss} own list barely changed ({n0(h['total_last'])} to {n0(h['total_now'])} waits), "
            f"but about {about(-sum(m['change'] for m in lost), -2)} of its waits were recorded under "
            f"{' and '.join(m['area'] for m in lost)} in {last} and under other areas in {ml}, mostly {gained_txt}. "
            f"So the moves marked * are partly a change in which area patients are recorded under, not in how many are waiting.")
    tabs, panels = [], []
    for i, (k, lab, kind, bad_up, fmt, sub) in enumerate(specs):
        c = A[k]
        rows = area_rows(rel, k, kind)
        band = c["threshold"]
        left = "; ".join(f"{x['name']} ({why(x['why'])})" for x in c["left_out"])
        moved = c["areas_above_threshold"]
        tabs.append(f'<button type="button" role="tab" class="tab{" on" if i == 0 else ""}" aria-selected="{str(i == 0).lower()}" '
                    f'aria-controls="ap{i}">{esc(lab)}</button>')
        panels.append(
            f'<div class="panel" id="ap{i}" role="tabpanel"{"" if i == 0 else " hidden"}>'
            f'<p class="cs">{esc(sub)}, {last} to {ml}. {len(rows)} areas. '
            f'{"No area moved more than in a usual month." if not moved else f"{moved} moved more than in a usual month."}</p>'
            + both(lambda: ranked_dots(rows, band, fmt, f"{lab}: change by area, {last} to {ml}", bad_up, marked))
            + f'<p class="small muted" style="margin-top:8px">Shaded: a usual month for an area ({fmt(band)} either way, the size of '
              f'3 in 4 monthly changes over the past year).{" Not shown: " + esc(left) + "." if left else ""}</p></div>')
    quiet = "Most areas barely moved. " if A["waits"]["areas_above_threshold"] <= A["waits"]["areas_compared"] / 3 else ""
    lead = A["waits"]["up"][0] if A["waits"]["up"] else None
    tests_top = A["tests_pct_over_6"]["up"][0] if A["tests_pct_over_6"]["up"] else None
    words = []
    if lead:
        words.append(f'{esc(lead["name"])}\'s waiting list grew fastest, by {abs(lead["percent_change"]):.1f}% in a month, about '
                     f'{about(lead["change"], -2)} more waits.')
    if not A["over_52"]["up"] and not A["over_52"]["down"]:
        words.append("Year-long waits rose across England, but no single area moved further than it would in a usual month.")
    if tests_top:
        words.append(f'The sharpest change was in tests: in {esc(tests_top["name"])} the share waiting over six weeks went from '
                     f'{tests_top["last_month"]:.0f}% to {tests_top["now"]:.0f}%.')
    return (f'<div class="split"><p class="kick">Where patients live</p></div><h2>Which areas changed most</h2>'
            f'<p class="t">England has 36 local NHS areas. Here every wait counts towards the area where the patient lives, '
            f'wherever they\'re treated. {quiet}{" ".join(words)}</p>'
            '<figure><p class="ct">Change since last month, by area</p>'
            '<div class="key"><span><i style="background:#D85A30"></i>Worse than a usual month</span>'
            '<span><i style="background:#1F4A36"></i>Better than a usual month</span>'
            '<span><i class="band"></i>A usual month</span></div>'
            + "".join(f'<p class="quiet">{esc(n)}</p>' for n in recode_notes)
            + f'<div class="tabs" role="tablist" aria-label="Measure">{"".join(tabs)}</div>{"".join(panels)}'
            f'<figcaption>Areas are integrated care boards (April 2026 boundaries). An area isn\'t shown when hospitals that '
            f'sent no figures held more than 2% of its waits. {esc(CAVEAT)} Source: NHS England, Referral to Treatment and '
            f'Diagnostic waiting times, {esc(F["month_label"])}.</figcaption></figure>')


def strip_t(n):
    return nice_name(n).replace(" NHS Foundation Trust", "").replace(" NHS Trust", "")


def hospitals_section(F):
    H = F["hospitals"]
    last, ml = mon(F["last_month"]), mon(F["month"])
    rows = [(r["code"], r["pct18_change"], f"{nice_name(r['name'])}: {r['pct18_last']:.1f}% to {r['pct18_now']:.1f}% "
             f"({sgn(r['pct18_change'])} points)") for r in H["all"] if not r["check_first"]]
    band = H["wobble_pct_points"]
    moved = [r for r in H["all"] if not r["check_first"] and abs(r["pct18_change"]) > band]
    up = sorted([r for r in moved if r["pct18_change"] > 0], key=lambda r: -r["pct18_change"])
    down = sorted([r for r in moved if r["pct18_change"] < 0], key=lambda r: r["pct18_change"])
    named = {r["code"] for r in up + down}
    band = H["wobble_pct_points"]
    table = (f'<table class="mv"><thead><tr><th>Moved more than a usual month</th><th class="n">{last}</th><th class="n">{ml}</th>'
             '<th class="n">Change</th></tr></thead><tbody>' + "".join(
                 f'<tr><td>{esc(strip_t(r["name"]))}</td><td class="n">{r["pct18_last"]:.1f}%</td><td class="n">{r["pct18_now"]:.1f}%</td>'
                 f'<td class="n"><b style="color:{GOOD if r["pct18_change"] > 0 else CLAY}">{sgn(r["pct18_change"])}</b></td></tr>'
                 for r in up + down) + "</tbody></table>")
    t = (f'<div class="split"><p class="kick">Who treats patients</p></div><h2>Which hospitals changed most</h2>'
         f'<p class="t">This counts each hospital trust\'s own list, whoever the patients are and wherever they live. It\'s a '
         f'different count from the areas, so the two are never mixed. Of {H["compared"]} hospital trusts, '
         f'{H["compared"] - len(moved)} moved no more than in a usual month.</p>')
    if down:
        t += (f'<p class="t">{esc(strip_t(down[0]["name"]))} had the biggest drop in the share of waits under 18 weeks, from '
              f'{down[0]["pct18_last"]:.1f}% to {down[0]["pct18_now"]:.1f}%.'
              + (f' {esc(strip_t(up[0]["name"]))} had the biggest rise, from {up[0]["pct18_last"]:.1f}% to {up[0]["pct18_now"]:.1f}%.' if up else "")
              + "</p>")
    t += figure("Every hospital trust: change in the share of waits under 18 weeks",
                f"{last} to {ml}, percentage points. Each dot is one trust. Coloured: moved more than in a usual month.",
                '<div class="key"><span><i style="background:#1F4A36"></i>Share rose (better)</span><span><i style="background:#D85A30">'
                '</i>Share fell (worse)</span><span><i class="band"></i>A usual month</span></div>'
                + both(lambda: swarm(rows, band, lambda v: sgn(v, 1), f"Change in share under 18 weeks for {len(rows)} hospital trusts", named)) + table,
                f"NHS acute and specialist trusts with at least 10,000 waits in both months that sent figures for both "
                f"({H['compared']}). A usual month: {band} points, the size of 3 in 4 trust changes over the past year. "
                f"Source: NHS England, Referral to Treatment waiting times, {F['month_label']}.")
    o = H["over_52_up"] + H["over_52_down"]
    if o:
        o_rows = [(strip_t(r["name"]), r["over52_last"], r["over52_now"],
                   f"{nice_name(r['name'])}: {n0(r['over52_last'])} in {last}, {n0(r['over52_now'])} in {ml}") for r in o]
        big = max(o, key=lambda r: abs(r["over52_change"]))
        t += (f'<p class="t">The biggest move in year-long waits was at {esc(strip_t(big["name"]))}: '
              f'{n0(big["over52_last"])} to {n0(big["over52_now"])}. {esc(CAVEAT)}</p>')
        t += figure("Waits over a year: the biggest moves", f"{last} to {ml}, number of waits over 52 weeks",
                    both(lambda: arrows(o_rows, "Waits over a year at the hospitals that moved most")),
                    f"Up to five biggest rises and falls among the {sum(r['over52_bigger_than_usual'] for r in H['all'])} trusts "
                    f"with at least 150 year-long waits in either month and a change bigger than a usual month "
                    f"({H['wobble_over52_pct']:.0f}%). A fall can also come from checking the list and removing people who no "
                    f"longer need to wait. Source: NHS England, Referral to Treatment waiting times, {F['month_label']}.")
    missing = ", ".join(nice_name(h["name"]) for h in F["missing_hospitals"])
    t += (f'<details class="notes"><summary>Who isn\'t compared, and why</summary><p>Not compared because they sent no figures '
          f'for {esc(F["month_label"])}: {esc(missing)}. Private providers and community or mental health trusts aren\'t ranked. '
          'No trust is called "most improved" or "worst": these are the biggest moves on one measure in one month.</p></details>')
    return t


# ---------------------------------------------------------------- page

ORD = ["", "first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth"]
WORDS = {2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight"}


def nice_range(values, n=5, zero=False):
    """Axis limits and about n round ticks that hold the values; from zero when asked (counts shown as bars or a long fall)."""
    lo, hi = (0 if zero else min(values)), max(values)
    span = (hi - lo) or abs(hi) or 1
    raw = span / (n - 1)
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw * 0.8)
    a = 0 if zero else math.floor((lo - span * 0.06) / step) * step
    b = math.ceil((hi + span * 0.08) / step) * step
    ticks = []
    t = a
    while t <= b + 1e-9:
        ticks.append(round(t, 6))
        t += step
    return a, b, ticks


def page(F, rel, month, draft, words=None):
    """words: the approved words for this month (out/monthly-release/<month>/words.json), any of title, standfirst,
    h_list, h_long, h_tests. Missing ones fall back to plain wording that follows the data's direction."""
    words = words or {}
    L, O, Tt, S = F["list"], F["over_52"], F["tests"], F["series"]
    last, ml = mon(F["last_month"]), mon(month)
    y, mo, d = rel["meta"]["publication_date"].split("-")
    streak, up52, win_from = O["streak"], O["direction"] == "up", O["run_started_from"]
    list_up = L["change"] > 0
    tests_up = Tt["pct_now"] > Tt["pct_last"]

    def streak_phrase(verb_up="rose", verb_down="fell"):
        v = verb_up if up52 else verb_down
        return f"{v} for a {ORD[min(streak, 8)]} month in a row" if streak >= 2 else f"{v}"

    title = words.get("title") or (f"The waiting list {'grew' if list_up else 'shrank'} in {ml}, and year-long waits "
                                   f"{streak_phrase()}")
    stand = words.get("standfirst") or (f"NHS England's figures for {ml} show about {about(abs(L['change']))} "
                                        f"{'more' if list_up else 'fewer'} waits than in {last}.")

    # Chart A: the list, four years
    months, wv = S["months"], S["waits_est"]
    peak_i = max(range(len(wv)), key=lambda i: wv[i])
    low_i = min(range(len(wv) - 12, len(wv)), key=lambda i: wv[i])
    a_lo, a_hi, a_ticks = nice_range(wv)
    notes_a = {months[peak_i]: (f"Peak {m2(wv[peak_i])}\n{mabbr(months[peak_i])}", True)}
    if low_i not in (peak_i, len(wv) - 1):
        notes_a[months[low_i]] = (f"{m2(wv[low_i])}\n{mabbr(months[low_i])}", False)
    notes_a[months[-1]] = (f"{m2(wv[-1])}", True)
    chartA = both(lambda: line_chart(months, wv, a_lo, a_hi, lambda v: f"{v / 1e6:.1f}m", lambda v: f"{n0(v)} waits",
                                     a_ticks, notes_a, f"Waiting list, {mabbr(months[0])} to {mabbr(months[-1])}"))
    seas = L["same_months_before"] + [{"year": int(month[:4]), "from": L["last"], "to": L["now"]}]
    earlier = L["same_months_before"]
    rose_n = sum(r["rose"] for r in earlier)
    chartB = both(lambda: year_bars([(str(r["year"]), r["to"] - r["from"]) for r in seas], lambda v: sgn(v / 1000, 0, "k"),
                                    f"Change in the waiting list between {last} and {ml}, each year"))
    # Charts C and D: year-long waits
    ov = S["over_52_est"]
    c_lo, c_hi, c_ticks = nice_range(ov, zero=True)
    notes_c = {months[0]: (f"{about(ov[0], -2)}\n{mabbr(months[0])}", False)}
    if win_from in months and win_from not in (months[0], months[-1]):
        notes_c[win_from] = (f"{about(O['series_run'][win_from], -2)}\n{mabbr(win_from)}", not up52)
    notes_c[months[-1]] = (f"{about(ov[-1], -2)}", True)
    chartC = both(lambda: line_chart(months, ov, c_lo, c_hi, lambda v: f"{v / 1000:.0f}k",
                                     lambda v: f"{n0(v)} waits over a year", c_ticks, notes_c,
                                     f"Waits over a year, {mabbr(months[0])} to {mabbr(months[-1])}"))
    span = f"{calendar.month_abbr[int(win_from[5:])]} to {calendar.month_abbr[int(month[5:])]}"
    d_rows = [(yr, (list(v.values())[-1] / list(v.values())[0] - 1) * 100)
              for yr, v in O["run_same_months_previous_years"].items() if len(v) >= 2]
    this_window = (O["now"] / O["series_run"][win_from] - 1) * 100
    d_rows.append((month[:4], this_window))
    chartD = both(lambda: diverging_rows(d_rows, lambda v: sgn(v, 0, "%"), f"Change in waits over a year, {span}, by year",
                                         highlight=month[:4]))
    # Chart E: tests by year
    tvals = [v for yr in S["tests_pct_by_year"].values() for v in yr.values()]
    e_lo, e_hi, e_ticks = nice_range(tvals, n=4)
    chartE = both(lambda: year_lines(S["tests_pct_by_year"], month[:4], e_lo, e_hi, e_ticks, lambda v: f"{v:.1f}%",
                                     "Share of test waits over six weeks, by month and year", mark_month=int(month[5:])))
    seas_t = Tt["same_months_before"]
    t_rose = sum(r["rose"] for r in seas_t)

    run_txt = (f"{'up' if up52 else 'down'} {WORDS.get(streak, streak)} months running" if streak >= 2
               else f"{'up' if up52 else 'down'} since {last}")
    order = words.get("sections") or ["list", "long", "tests"]     # the three approved headlines, in order
    P18 = F.get("pct18")
    tile = {
        "list": f'<div class="tile"><p class="l">Waiting list</p><p class="v">{L["now"] / 1e6:.2f}m</p><p class="d"><b>{sgn(L["change"], 0)}</b> since {last}</p></div>',
        "long": f'<div class="tile"><p class="l">Waits over a year</p><p class="v">{about(O["now"], -2)}</p><p class="d"><b>{sgn(O["change"], 0)}</b>, {run_txt}</p></div>',
        "tests": f'<div class="tile"><p class="l">Test waits over six weeks</p><p class="v">{Tt["pct_now"]:.1f}%</p><p class="d">{"up" if tests_up else "down"} from {Tt["pct_last"]:.1f}% in {last}</p></div>',
    }
    if P18:
        tile["pct18"] = (f'<div class="tile"><p class="l">Waits under 18 weeks</p><p class="v">{P18["now"]:.1f}%</p>'
                         f'<p class="d">{"up" if P18["change_points"] > 0 else "down"} from {P18["last"]:.1f}% in {last}</p></div>')
    tiles = '<div class="tiles">' + "".join(tile[k] for k in order) + '</div>'

    subs = F["submission_changes"]
    sub_txt = "; ".join([f"{nice_name(x['name'])} sent figures for {last} but not {ml}" for x in subs["stopped"]]
                        + [f"{nice_name(x['name'])} sent figures for {ml} but not {last}" for x in subs["returned"]])
    change = L["now"] - L["last"]
    # Seasonal context for the list: how this change compares with the same two months in earlier years.
    if rose_n == len(earlier):
        seas_txt = f"The list has grown between {last} and {ml} every year since {earlier[0]['year']}."
    elif rose_n == 0:
        seas_txt = f"The list has shrunk between {last} and {ml} every year since {earlier[0]['year']}."
    else:
        seas_txt = f"The list grew between {last} and {ml} in {rose_n} of the {len(earlier)} years since {earlier[0]['year']}."
    bigger = [r["year"] for r in earlier if r["to"] - r["from"] > change]
    smaller_recent = [str(r["year"]) for r in earlier[-2:] if 0 < r["to"] - r["from"] < change]
    fell_recent = [str(r["year"]) for r in earlier[-2:] if r["to"] - r["from"] < 0]
    if not bigger:
        cmp_txt = f"This year's change was the biggest rise of the {len(earlier) + 1} years."
    else:
        cmp_txt = f"{len(bigger)} of the previous {len(earlier)} years saw a bigger rise."
        if smaller_recent:
            cmp_txt += f" It was bigger than in {' and '.join(smaller_recent)}."
        if fell_recent:
            cmp_txt += f" In {' and '.join(fell_recent)} the list fell."
    where_txt = []
    if L["now"] < wv[peak_i] and peak_i != len(wv) - 1:
        where_txt.append(f"The list is still below its peak in {mabbr(months[peak_i])}")
    if low_i != len(wv) - 1 and L["now"] > wv[low_i]:
        where_txt.append(f"it has been creeping back up since {mon(months[low_i])}")
    elif low_i == len(wv) - 1:
        where_txt.append("it's the shortest it has been in at least a year")
    where_p = (f'<p class="t">{", but ".join(where_txt)}.</p>') if where_txt else ""
    S1 = (f'<h2>{esc(words.get("h_list") or ("The list grew again" if list_up else "The list got shorter"))}</h2>'
          f'<p class="t">There were {L["now"] / 1e6:.2f} million waits for hospital treatment at the end of {ml}, about '
          f'{about(abs(L["change"]))} {"more" if list_up else "fewer"} than in {last}. That\'s roughly '
          f'{L["people_est_now"] / 1e6:.2f} million people, as some are waiting for more than one thing.</p>'
          + where_p
          + figure("The waiting list", f"Waits for hospital treatment in England, {mabbr(months[0])} to {mabbr(months[-1])}. "
                   f"The axis starts at {a_lo / 1e6:.1f} million.", chartA,
                   f"Includes NHS England's estimates for hospitals that sent no figures. Source: NHS England, Referral to "
                   f"Treatment waiting times, {F['month_label']}.",
                   [f"Waits still open at the end of each month. One person can be waiting for more than one treatment; the "
                    f"number of people is NHS England's estimate."]
                   + ([f"Counting only the figures hospitals sent, the list {'grew' if L['submitted_only_change'] > 0 else 'fell'} by "
                       f"{n0(abs(L['submitted_only_change']))} rather than {n0(abs(L['change']))}, because the hospitals sending figures changed: {sub_txt}."] if sub_txt else
                      [f"Counting only the figures hospitals sent, the list changed by {sgn(L['submitted_only_change'], 0)}."])
                   + ([f"NHS England marks {', '.join(mabbr(m) for m in S['footnoted_months'])} with an asterisk in its series."]
                      if S["footnoted_months"] else []))
          + f'<p class="t">{seas_txt} {cmp_txt if list_up else ""}</p>'
          + figure(f"The list between {last} and {ml}, every year since {earlier[0]['year']}",
                   f"Change in the waiting list from {last} to {ml}, each year, in thousands of waits", chartB,
                   "With NHS England's estimates for missing hospitals. Source: NHS England, Referral to Treatment waiting times."))

    prev_same_dir = [yr for yr, v in d_rows[:-1] if (v > 0) == up52]
    bigger_prev = [yr for yr, v in d_rows[:-1] if abs(v) >= abs(this_window) and (v > 0) == up52]
    s2_p1 = (f'{about(O["now"], -2)} waits had passed a year by the end of {ml}, {"up" if O["change"] > 0 else "down"} '
             f'from {about(O["last"], -2)} in {last}.')
    if streak >= 2:
        s2_p1 += (f' That\'s the {ORD[min(streak, 8)]} {"rise" if up52 else "fall"} in a row, from '
                  f'{about(O["series_run"][win_from], -2)} in {mon(win_from)}.')
    yoy = O["change_vs_year_ago_pct"]
    s2_p2 = (f'It\'s still far lower than it was: {abs(yoy):.0f}% lower than a year ago.' if yoy <= -20 else
             f'That\'s {abs(yoy):.0f}% {"lower" if yoy < 0 else "higher"} than a year ago.')
    s2_p3 = (f"Over the same months of the last two years, it didn't {'climb' if up52 else 'fall'} this much."
             if not bigger_prev else
             f"It moved as much or more over the same months in {' and '.join(bigger_prev)}.")
    S2 = (f'<h2>{esc(words.get("h_long") or ("Year-long waits rose again" if up52 else "Year-long waits fell"))}</h2>'
          f'<p class="t">{s2_p1}</p><p class="t">{s2_p2}</p>'
          + figure("Waits over a year", f"England, {mabbr(months[0])} to {mabbr(months[-1])}", chartC,
                   f"With NHS England's estimates for missing hospitals. Source: NHS England, Referral to Treatment waiting "
                   f"times, {F['month_label']}.",
                   [f"From submitted figures alone it went {O['direction_submitted_only']} "
                    + (f"{WORDS.get(O['streak_submitted_only'], O['streak_submitted_only'])} months running" if O['streak_submitted_only'] >= 2 else "this month")
                    + f", to {n0(O['submitted_only_now'])}."])
          + f'<p class="t">{s2_p3}</p>'
          + figure(f"{span}: this year against the last two", f"Change in waits over a year between {mon(win_from)} and {ml}",
                   chartD, "With NHS England's estimates for missing hospitals. Source: NHS England, Referral to Treatment "
                           "waiting times."))

    fewer = Tt["waiting_now"] < Tt["waiting_last"]
    S3 = (f'<h2>{esc(words.get("h_tests") or ("More waits for tests passed six weeks" if tests_up else "Fewer waits for tests passed six weeks"))}</h2>'
          f'<p class="t">{Tt["pct_now"]:.1f}% of waits for a key test, such as an MRI scan or an endoscopy, had lasted more than '
          f'six weeks in {ml}, {"up" if tests_up else "down"} from {Tt["pct_last"]:.1f}%. '
          + (f'That happened even though fewer tests were waiting, {Tt["waiting_now"] / 1e6:.2f} million against '
             f'{Tt["waiting_last"] / 1e6:.2f} million.' if tests_up and fewer else
             f'{Tt["waiting_now"] / 1e6:.2f} million tests were waiting, {"down" if fewer else "up"} from '
             f'{Tt["waiting_last"] / 1e6:.2f} million.') + '</p>'
          + (f'<p class="t">This usually gets worse in {ml}. It rose between {last} and {ml} in {t_rose} of the '
             f'{len(seas_t)} years since {seas_t[0]["year"]}.</p>' if tests_up and t_rose >= 0.7 * len(seas_t) else
             f'<p class="t">This share rose between {last} and {ml} in {t_rose} of the {len(seas_t)} years since '
             f'{seas_t[0]["year"]}.</p>')
          + figure("Test waits over six weeks, by year", "Share of waits for one of 15 key tests that had passed six weeks, "
                   f"England. The axis starts at {e_lo:g}%.", chartE,
                   f"Someone waiting for two tests counts twice. Source: NHS England, Diagnostic waiting times and activity "
                   f"(DM01), {F['month_label']}."))

    S18 = ""
    if P18:
        p_up = P18["change_points"] > 0
        hs = P18["highest_since"]
        since_txt = ""
        if p_up and hs and hs < F["year_ago"]:
            since_txt = f" That's the highest share since {mon(hs)} {hs[:4]}."
        elif p_up and not hs:
            since_txt = " That's the highest share in NHS England's series."
        p18 = S["pct18"]
        f_lo, f_hi, f_ticks = nice_range(p18, n=4)
        notes_f = {months[0]: (f"{p18[0]:.1f}%\n{mabbr(months[0])}", False), months[-1]: (f"{p18[-1]:.1f}%", True)}
        lo_i = min(range(len(p18)), key=lambda i: p18[i])
        if lo_i not in (0, len(p18) - 1):
            notes_f[months[lo_i]] = (f"{p18[lo_i]:.1f}%\n{mabbr(months[lo_i])}", False)
        chartF = both(lambda: line_chart(months, p18, f_lo, f_hi, lambda v: f"{v:g}%", lambda v: f"{v:.1f}% under 18 weeks",
                                         f_ticks, notes_f, f"Share of waits under 18 weeks, {mabbr(months[0])} to {mabbr(months[-1])}"))
        seas18 = P18["same_months_before"]
        rows18 = [(str(r_["year"]), r_["to"] - r_["from"]) for r_ in seas18] + [(month[:4], P18["change_points"])]
        chartG = both(lambda: year_bars(rows18, lambda v: sgn(v, 1, " pts"),
                                        f"Change in the share under 18 weeks between {last} and {ml}, each year"))
        fell = sum(not r_["rose"] for r_ in seas18)
        recent = seas18[-2:]
        recent_txt = (" It rose in each of the last two years too." if all(r_["rose"] for r_ in recent) and p_up else
                      " It fell in each of the last two years too." if not any(r_["rose"] for r_ in recent) and not p_up else "")
        S18 = (f'<h2>{esc(words.get("h_pct18") or ("More waits were under 18 weeks" if p_up else "Fewer waits were under 18 weeks"))}</h2>'
               f'<p class="t">{P18["now"]:.1f}% of waits had lasted 18 weeks or less at the end of {ml}, '
               f'{"up" if p_up else "down"} from {P18["last"]:.1f}% in {last}.{since_txt}</p>'
               f'<p class="t">A year ago it was {P18["year_ago"]:.1f}%. The NHS standard is 92%.</p>'
               + figure("Waits under 18 weeks", f"Share of waits for hospital treatment that had lasted 18 weeks or less, England, "
                        f"{mabbr(months[0])} to {mabbr(months[-1])}. The axis starts at {f_lo:g}%.", chartF,
                        f"NHS England's figure from the waits hospitals reported. Source: NHS England, Referral to Treatment "
                        f"waiting times, {F['month_label']}.",
                        [f"Including NHS England's estimates for hospitals that sent no figures, it was {P18['now_est']:.2f}%, "
                         f"against {P18['last_est']:.2f}% in {last}."])
               + f'<p class="t">This share fell between {last} and {ml} in {fell} of the {len(seas18)} years since '
                 f'{seas18[0]["year"]}.{recent_txt}</p>'
               + figure(f"The share under 18 weeks between {last} and {ml}, every year since {seas18[0]['year']}",
                        f"Change from {last} to {ml}, each year, percentage points", chartG,
                        "Source: NHS England, Referral to Treatment waiting times."))

    r = rel["reconciliation"]
    sc = F["self_check"]
    checks = (f'<div class="split"><p class="kick">How we checked</p></div>'
              f'<p class="t" style="font-size:16px">Every figure comes from NHS England\'s own files, read by code anyone can '
              f're-run. Our totals match NHS England\'s published figures ({sum(c["status"] == "PASS" for c in r["checks"])} of '
              f'{len(r["checks"])} checks), the page matches the checked release file ({sum(v["match"] for v in sc.values())} of '
              f'{len(sc)}), and hospital totals add up to England\'s ({n0(F["hospitals"]["provider_totals_all_rows"]["now_all_rows"])} waits).</p>'
              f'<details class="notes"><summary>Sources and definitions</summary><ul>'
              + "".join(f"<li>{esc(s['title'])}. <code>{esc(s['file'])}</code></li>" for s in F["sources"])
              + f'<li>{len(F["missing_hospitals"])} hospitals sent no waiting-list figures for {esc(F["month_label"])}: '
                f'{esc(", ".join(nice_name(h["name"]) for h in F["missing_hospitals"]))}. NHS England estimated them for '
                f'England\'s totals; they aren\'t in the area or hospital comparisons.</li>'
                f'<li>Waits, not people, unless we say so. {esc(ONE_PERSON)}</li></ul></details>')

    banner = '<p class="draft"><b>Draft.</b> Built for review on a branch. Not published.</p>' if draft else ""
    css = re.sub(r"\s*\n\s*", "", REL_CSS + CSS)
    return f"""<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(ml)}'s waiting times: what changed | The Waiting Times</title>
<meta name="description" content="{esc(stand)}">
{'<meta name="robots" content="noindex">' if draft else ''}
<meta name="theme-color" content="#F7F1E6">
{FONTS}
<style>{css}</style>
<link rel="icon" href="/assets/mark.svg" type="image/svg+xml">
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<div class="rel">
  <p class="kick">Monthly report · {esc(F['month_label'])}</p>
  <h1>{esc(title)}</h1>
  <p class="stand">{esc(stand)}</p>
  <p class="by">The Waiting Times · NHS England figures for {esc(F['month_label'])}, published {int(d)} {calendar.month_name[int(mo)]} {y} · Compared with {esc(F['last_month_label'])}</p>
  {banner}
  <main id="main"><article>
    {tiles}
    {"".join({"list": S1, "long": S2, "tests": S3, "pct18": S18}[k] for k in order)}
    {areas_section(F, rel)}
    {hospitals_section(F)}
    {checks}
  </article></main>
  <footer class="foot" style="margin-top:32px"><p>NHS England's figures, analysis by The Waiting Times. {esc(OGL)}</p><p>Independent. Not affiliated with or endorsed by the NHS.</p></footer>
</div>
<div id="tip" role="status" aria-live="polite"></div>
<script>{JS}</script>
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--month", required=True)
    ap.add_argument("--out", required=True, help="site root to write monthly-release/ into")
    ap.add_argument("--draft", action="store_true")
    a = ap.parse_args()
    F = json.loads((P / "out" / "monthly-release" / a.month / "facts.json").read_text())
    rel = json.loads((P / "data" / "releases" / f"{a.month}.json").read_text())
    if rel["reconciliation"]["status"] != "pass" or not all(v["match"] for v in F["self_check"].values()):
        raise SystemExit("Checks didn't pass, so no page.")
    dest = Path(a.out) / "monthly-release"
    dest.mkdir(parents=True, exist_ok=True)
    for old in ("1-list.png", "2-year-long.png", "3-tests.png"):
        (dest / old).unlink(missing_ok=True)
    wpath = P / "out" / "monthly-release" / a.month / "words.json"
    words = json.loads(wpath.read_text()) if wpath.exists() else {}
    (dest / "index.html").write_text(page(F, rel, a.month, a.draft, words))
    print(f"wrote {dest / 'index.html'}")


if __name__ == "__main__":
    main()
