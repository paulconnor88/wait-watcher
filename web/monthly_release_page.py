"""The monthly report page, /monthly-release/ (draft: not wired into web/build.py yet).

Usage:  python3 web/monthly_release_page.py --month 2026-09 --out <site root> [--draft] [--no-pdf]
Reads:  out/monthly-release/<month>/facts.json (out/monthly-release/compute.py), data/releases/<month>.json and the
        month's approved words, out/monthly-release/<month>/words.json
Writes: <site root>/monthly-release/index.html and the-waiting-times-<month>.pdf (the same page laid out for A4 with
        every note open, printed by headless Chrome; --no-pdf leaves it and its button out). CHROME overrides the path.

Structure (Paul's rebuild brief, 12 Nov 2026): a neutral title and dateline; a short data note; a visual summary of the
month's three measures; one section per measure, each with what we're seeing, a trend since April 2012, then where
patients live (areas) and who treats them (trusts), never mixed; a closing takeaway; then how we checked, who isn't
compared, and sources. Every number and every chart mark is drawn by code from the files above; only words are here.

Colour: dark ink for a single series, clay for this month or a worsening, grey for context, dark green (#1F4A36) for an
improvement. Dark green and clay together pass the dataviz colour-blind check (protan dE 16.7). Every coloured mark
also has a sign, a label or a position, so colour is never the only cue.
"""
import argparse
import calendar
import html
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from release_pages import CSS as REL_CSS, nice_name as _nice, CAVEAT, OGL, ONE_PERSON

WEB = Path(__file__).resolve().parent
P = WEB.parent
esc = html.escape

INK, MU, FAINT, GRID, GREY = "#1E1B16", "#5B554B", "#8A8478", "#E8DFCF", "#B4B2A9"
CLAY, GOOD, BAND = "#D85A30", "#1F4A36", "#F1EADC"
W = 680

# Tracking (assets/track.js, checked by netlify/functions/event-log.mjs's "monthly-release" family): a ?via= tag counts
# as a post arrival when it's one of these: the posts' own tags from web/data/posts.json, plus the monthly post and the
# personal repost, which link here every month (each event carries the page's month, so the tags don't need one).
MONTHLY_TAGS = ("linkedin-monthly", "linkedin-repost")
POST_TAGS = ",".join([pl["via"] for p in json.loads((WEB / "data/posts.json").read_text())["posts"]
                      for pl in p["platforms"] if pl.get("via")] + list(MONTHLY_TAGS))
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link href="https://fonts.googleapis.com/css2?family=Figtree:wght@400;500;600;700&display=swap" rel="stylesheet">')

# The 92% standard, word for word, and where it's written (checked 12 Nov 2026).
STANDARD_QUOTE = ("The NHS Constitution standard sets out that at least 92% of patients on incomplete pathways should "
                  "have been waiting no more than 18 weeks from referral.")
STANDARD_SOURCE = "NHS England, RTT statistics user guidance"
STANDARD_URL = ("https://www.england.nhs.uk/statistics/statistical-work-areas/rtt-waiting-times/"
                "rtt-statistics-user-guidance/")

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
.rel h1{font-size:38px;line-height:1.1;margin:0 0 10px}
.by{font-size:16px;color:var(--mu);margin:0 0 18px;line-height:1.45}
.draft{font-size:14px;background:var(--cltint);border-left:4px solid var(--cl);padding:10px 14px;margin:0 0 16px;border-radius:4px}
.dnote{border-top:1px solid var(--bd);border-bottom:1px solid var(--bd);padding:12px 0 4px;margin:0 0 28px}
.dnote p{font-size:16px;line-height:1.55;margin:0 0 4px}
article h2{font-size:28px;line-height:1.2;margin:0 0 14px;font-weight:700}
article h3{font-size:19px;line-height:1.3;margin:30px 0 8px;font-weight:700}
article p.t{font-size:18px;line-height:1.65;margin:0 0 16px}
.metric{border-top:3px solid var(--tx);padding-top:18px;margin:52px 0 0}
.metric .kick{margin:0 0 6px}
.caveat{font-size:16px;line-height:1.6;color:var(--tx);background:var(--np);border-radius:8px;padding:12px 14px;margin:0 0 18px}
.sum{margin:0 0 8px}
.sum h2{font-size:15px;letter-spacing:.06em;text-transform:uppercase;color:var(--mu);margin:0 0 10px;font-weight:600}
.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
.card3{background:var(--cd);border:1.5px solid var(--bd);border-radius:12px;padding:14px 14px 10px;display:flex;flex-direction:column;
text-decoration:none;color:inherit}
.card3:hover{border-color:var(--in)}
.card3 .l{font-size:14px;color:var(--mu);margin:0 0 4px;font-weight:600}
.card3 .v{font-weight:700;font-size:34px;line-height:1.05;margin:0 0 4px}
.card3 .d{font-size:14px;line-height:1.4;margin:0 0 8px}.card3 .d b{color:var(--clt)}.card3 .d b.good{color:var(--grh)}
.card3 svg{width:100%;height:auto;display:block;margin-top:auto}
.sumrow{display:flex;justify-content:space-between;align-items:center;gap:10px;margin:10px 0 0;font-size:13px;color:var(--mu)}
figure{margin:20px 0 30px}
figure .fh{display:flex;justify-content:space-between;align-items:flex-start;gap:12px}
figure .ct{font-weight:700;font-size:17px;margin:0 0 2px}figure .cs{font-size:15px;color:var(--mu);margin:0 0 10px;line-height:1.45}
figure svg{width:100%;height:auto;display:block;overflow:visible}
figure svg text{font-family:Figtree,system-ui,sans-serif}
figcaption{font-size:14px;color:var(--mu);line-height:1.55;margin-top:8px;border-top:1px solid var(--bd);padding-top:8px}
.cl{flex:none;display:inline-flex;align-items:center;gap:6px;min-height:36px;padding:0 12px;border-radius:999px;border:1.5px solid var(--in);
background:transparent;color:var(--gr);font-family:inherit;font-weight:600;font-size:13px;cursor:pointer;white-space:nowrap}
.cl:hover{background:var(--np)}.cl svg{width:14px;height:14px}.cl:focus-visible{outline:2px solid var(--cl);outline-offset:2px}
.key{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:13px;color:var(--mu);margin:0 0 8px}
.key i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px;vertical-align:-1px}
.key i.band{border-radius:2px;background:#F1EADC;border:1px solid #E3D9C6}.key i.ring{background:transparent;border:2px solid #5B554B;width:8px;height:8px}
table.mv{width:100%;border-collapse:collapse;font-size:15px;margin:8px 0 4px}
table.mv th{text-align:left;font-weight:600;color:var(--mu);font-size:13px;padding:6px 8px 6px 0;border-bottom:1px solid var(--bd)}
table.mv td{padding:7px 8px 7px 0;border-bottom:1px solid var(--bd);vertical-align:top}
table.mv td.n,table.mv th.n{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}
details.notes{margin:6px 0 0}details.notes summary{font-size:15px;min-height:40px}
details.notes p,details.notes li{font-size:15px;color:var(--mu);line-height:1.6}details.notes a,details.notes code{overflow-wrap:anywhere}
.quiet{padding:10px 14px;border-radius:10px;background:var(--np);font-size:15px;line-height:1.55;margin:6px 0 12px}
.take{background:var(--cd);border:1.5px solid var(--bd);border-radius:12px;padding:18px 20px;margin:52px 0 0}
.take h2{font-size:22px;margin:0 0 8px}.take p{font-size:18px;line-height:1.6;margin:0 0 8px}
.split{border-top:3px solid var(--tx);margin-top:48px;padding-top:4px}.split p.kick{margin-top:10px}
#tip{position:fixed;pointer-events:none;background:var(--tx);color:var(--bg);font-size:14px;line-height:1.35;padding:7px 10px;
border-radius:6px;max-width:260px;opacity:0;transition:opacity .1s;z-index:30}#tip.on{opacity:1}
[data-tip]{cursor:default}[data-tip]:focus{outline:none}[data-tip]:focus-visible{outline:2px solid var(--cl)}
.cn{display:none}
.sharebar{position:fixed;left:0;right:0;bottom:0;z-index:20;background:rgba(247,241,230,.94);-webkit-backdrop-filter:blur(8px);
backdrop-filter:blur(8px);border-top:1px solid var(--bd);padding:10px 16px calc(10px + env(safe-area-inset-bottom));
transform:translateY(110%);visibility:hidden;transition:transform .25s ease,visibility 0s linear .25s}
.sharebar.on{transform:none;visibility:visible;transition:transform .25s ease}
.sharebar .in{max-width:720px;margin:0 auto;display:flex;align-items:center;gap:8px}
.sharebar .lab{flex:1;min-width:0;font-size:14px;color:var(--mu);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin:0}
.sb{display:inline-flex;align-items:center;justify-content:center;gap:6px;min-height:44px;padding:0 14px;border-radius:999px;
border:1.5px solid var(--gr);background:transparent;color:var(--gr);font-family:inherit;font-weight:600;font-size:14px;
text-decoration:none;cursor:pointer;white-space:nowrap}.sb:hover{background:var(--np)}
.sb.pri{background:var(--gr);color:#fff}.sb.pri:hover{background:var(--grh);border-color:var(--grh)}
.sb:focus-visible{outline:2px solid var(--cl);outline-offset:2px}.sb svg{width:16px;height:16px;flex:none}
.endshare{display:flex;flex-wrap:wrap;align-items:center;gap:8px;border-top:3px solid var(--tx);margin:44px 0 0;padding-top:14px}
.endshare p{flex:1 1 220px;margin:0;font-size:15px;color:var(--mu)}
.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
@media (max-width:560px){.cw{display:none}.cn{display:block}.rel h1{font-size:31px}.cards{grid-template-columns:1fr}
.card3{display:grid;grid-template-columns:1fr 120px;column-gap:12px}.card3 svg{grid-column:2;grid-row:1/4;align-self:center}
article p.t{font-size:17px}.sharebar .lab{display:none}.sharebar .sb{flex:1}figure .fh{flex-direction:column;gap:6px}}
@media (prefers-reduced-motion:reduce){#tip,.sharebar,.sharebar.on{transition:none}}
@page{size:A4;margin:14mm 14mm 16mm}
@media print{body{background:#fff}.sharebar,.endshare,.skip,#tip,.cl,.sumrow{display:none!important}
.metric,.cw,.card3,table.mv tr,figcaption{break-inside:avoid}h2,h3,.kick,.ct,.cs,.key{break-after:avoid}
figure svg,.cards,.key i{-webkit-print-color-adjust:exact;print-color-adjust:exact}}
"""

JS = r"""(function(){"use strict";var t=document.getElementById("tip");
function emit(n,x){if(window.TWT)TWT.emit(n,x)}
function hide(){t.classList.remove("on")}
function show(x,y,el){t.textContent=el.getAttribute("data-tip");t.classList.add("on");x+=14;y+=14;
if(x+270>innerWidth)x=Math.max(8,innerWidth-270);if(y+60>innerHeight)y-=70;t.style.left=x+"px";t.style.top=y+"px"}
document.addEventListener("mousemove",function(e){var el=e.target.closest&&e.target.closest("[data-tip]");if(el)show(e.clientX,e.clientY,el);else hide()});
document.addEventListener("mouseleave",hide);
document.addEventListener("touchstart",function(e){var el=e.target.closest&&e.target.closest("[data-tip]");var p=e.touches[0];
if(el)show(p.clientX,p.clientY,el);else hide()},{passive:true});
window.addEventListener("scroll",hide,{passive:true});document.addEventListener("scroll",hide,{passive:true,capture:true});
window.addEventListener("wheel",hide,{passive:true});window.addEventListener("resize",hide);
document.addEventListener("focusin",function(e){var el=e.target.closest&&e.target.closest("[data-tip]");if(el){var r=el.getBoundingClientRect();show(r.left,r.top,el)}else hide()});
document.addEventListener("focusout",hide);document.addEventListener("keydown",function(e){if(e.key==="Escape")hide()});
document.addEventListener("toggle",function(e){var d=e.target;if(d.open&&d.dataset&&d.dataset.n)emit("notes-open",{section:d.dataset.n})},true);
var st=document.getElementById("sharest");
function say(m){if(st){st.textContent=m;setTimeout(function(){st.textContent=""},2000)}}
function copy(url,lab,done){var was=lab.textContent;function ok(){lab.textContent="Link copied";say("Link copied");setTimeout(function(){lab.textContent=was},2000);done()}
if(navigator.clipboard)navigator.clipboard.writeText(url).then(ok,function(){prompt("Copy this link",url);done()});else{prompt("Copy this link",url);done()}}
document.addEventListener("click",function(e){
var c=e.target.closest("[data-copy]");if(c){e.preventDefault();var id=c.getAttribute("data-copy"),url=location.origin+location.pathname+"?via=share#"+id;
copy(url,c.querySelector("span"),function(){emit("copy",id==="summary"?{action:"summary-link",from:"summary"}:{action:"chart-link",from:"chart",chart:id})});return}
var b=e.target.closest("[data-share]");if(!b)return;var from=b.getAttribute("data-from");
if(b.getAttribute("data-share")==="pdf"){emit("download",{action:"pdf",from:from});return}
e.preventDefault();copy(location.origin+location.pathname+"?via=share",b.querySelector("span"),function(){emit("copy",{action:"link",from:from})})});
var bar=document.getElementById("sharebar"),end=document.getElementById("endshare"),top=document.querySelector(".by");
if(bar&&end&&top&&"IntersectionObserver"in window){bar.hidden=false;var past=false,atEnd=false;
function upd(){var on=past&&!atEnd;bar.classList.toggle("on",on);bar.setAttribute("aria-hidden",!on);
[].forEach.call(bar.querySelectorAll("a,button"),function(x){x.tabIndex=on?0:-1})}
new IntersectionObserver(function(es){past=!es[0].isIntersecting&&es[0].boundingClientRect.top<0;upd()}).observe(top);
new IntersectionObserver(function(es){atEnd=es[0].isIntersecting||es[0].boundingClientRect.top<0;upd()}).observe(end)}})();"""

LINK_SVG = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true">'
            '<path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7"/><path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7"/></svg>')
PDF_SVG = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true">'
           '<path d="M12 4v11"/><path d="m7 10 5 5 5-5"/><path d="M5 20h14"/></svg>')


def pdf_name(month):
    return f"the-waiting-times-{month}.pdf"


def share_buttons(month, label, where, pdf=True):
    """Copy link and Download PDF: in the bar that docks once the header has scrolled away, and again at the end,
    where the bar steps aside. Both tracked (copy / download, with where they were clicked)."""
    b = f'<button type="button" class="sb" data-share="link" data-from="{where}">{LINK_SVG}<span>Copy link</span></button>'
    if pdf:
        b += (f'<a class="sb pri" href="{pdf_name(month)}" download data-share="pdf" data-from="{where}" '
              f'aria-label="Download the {esc(label)} report as a PDF">{PDF_SVG}<span>Download PDF</span></a>')
    return b


def copy_button(target, what):
    return (f'<button type="button" class="cl" data-copy="{target}" aria-label="Copy a link to {esc(what)}">'
            f'{LINK_SVG}<span>Copy link</span></button>')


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


def figure(title, sub, chart, caption, notes=None, fid=None):
    """A chart with its title and subtitle first, the source underneath, the method in "About this chart", and (with
    fid) a stable anchor and its own Copy link."""
    n = ""
    if notes:
        n = (f'<details class="notes" data-n="{fid or "chart"}-about"><summary>About this chart</summary>'
             + "".join(f"<p>{esc(x)}</p>" for x in notes) + "</details>")
    head = f'<div><p class="ct">{esc(title)}</p><p class="cs">{esc(sub)}</p></div>'
    if fid:
        head = f'<div class="fh">{head}{copy_button(fid, "this chart")}</div>'
    return (f'<figure{f" id={chr(34)}{fid}{chr(34)}" if fid else ""}>{head}{chart}'
            f'<figcaption>{esc(caption)}</figcaption>{n}</figure>')


# ---------------------------------------------------------------- charts

HALO = ' stroke="#F7F1E6" stroke-width="4" stroke-linejoin="round" paint-order="stroke"'


def line_chart(months, values, lo, hi, fmt_axis, fmt_tip, ticks, notes_at, label, h=300, color=INK, ref=None,
               end_color=CLAY, extra=()):
    """One series over time. notes_at: {month: (text, prefer_above)} direct labels, each placed on whichever side of
    the line keeps it clear of the line, with a paper halo. extra: [(month, value, text)] plain notes in the plot.
    Months label the x axis for a year or so of data, years for longer runs. Hover per month."""
    N = W < 500
    L, R, Tp, B = (40 if N else 54), (10 if N else 16), 18, 34
    sx = lambda i: L + i * (W - L - R) / (len(months) - 1)
    sy = lambda v: Tp + (hi - v) / (hi - lo) * (h - Tp - B)
    out = []
    for t in ticks:
        out.append(f'<line x1="{L}" x2="{W - R}" y1="{sy(t):.1f}" y2="{sy(t):.1f}" stroke="{GRID}" stroke-width="1"/>')
        out.append(T(L - 8, sy(t) + 4, fmt_axis(t), 12, FAINT, "end"))
    per = (W - L - R) / max(len(months) - 1, 1)
    if len(months) <= 25:                                       # a year or so: label months
        every = max(1, math.ceil(46 / per))
        for i, m in enumerate(months):
            if (len(months) - 1 - i) % every == 0:
                out.append(T(sx(i), h - 10, f"{calendar.month_abbr[int(m[5:])]} {m[2:4]}", 12, FAINT, "middle"))
    else:
        every = max(1, math.ceil(44 / (per * 12)))
        for i, m in enumerate(months):
            if m.endswith("-01") and int(m[:4]) % every == 0:
                out.append(T(sx(i), h - 10, m[:4] if per * 12 * every > 34 else "'" + m[2:4], 12, FAINT, "middle"))
    if ref is not None:
        out.append(f'<line x1="{L}" x2="{W - R}" y1="{sy(ref[0]):.1f}" y2="{sy(ref[0]):.1f}" stroke="{CLAY}" '
                   f'stroke-width="1.5" stroke-dasharray="5 4"/>')
        out.append(T(W - R, sy(ref[0]) - 6, ref[1], 12, CLAY, "end", 700, HALO))
    pts = [(sx(i), sy(v)) for i, v in enumerate(values)]
    out.append(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="none" stroke="{color}" '
               f'stroke-width="2.25" stroke-linejoin="round"/>')
    for m, v, txt in extra:
        i = months.index(m)
        out.append(T(sx(i), sy(v), txt, 12, MU, "middle", 400, HALO))
    dense = []                                                  # the line, sampled finely, to keep labels off it
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        for k in range(6):
            dense.append((x0 + (x1 - x0) * k / 6, y0 + (y1 - y0) * k / 6))
    dense.append(pts[-1])
    placed = []                                                 # boxes of labels already drawn
    order = sorted(notes_at.items(), key=lambda kv: months.index(kv[0]) != len(months) - 1)   # this month first
    for m, (txt, above) in order:
        i = months.index(m)
        x, y = pts[i]
        last = i == len(months) - 1
        c = end_color if last else INK
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{5 if last else 4}" fill="{c}" stroke="#FFFDF8" stroke-width="2"/>')
        if N and i == 0:      # phones: no room for a start label beside a steep line; the hover still gives it
            continue
        lines = txt.split("\n")
        wd = max(len(t_) for t_ in lines) * 7.2 + 6
        ht = 15 * len(lines) + 2
        centre = "end" if x > W - (90 if N else 140) else "start" if x < (80 if N else 120) else "middle"

        def cand(kind):
            """(anchor, text x, box left, box top) for a label above, below, left or right of the point."""
            if kind in ("above", "below"):
                left = x - wd if centre == "end" else x if centre == "start" else x - wd / 2
                top = (y - 12 - 15 * len(lines)) if kind == "above" else (y + 9)
                return centre, x, left, top
            top = y - ht / 2
            return ("end", x - 9, x - 9 - wd, top) if kind == "left" else ("start", x + 9, x + 9, top)

        def score(kind):
            _, _, bl, bt = cand(kind)
            off = 0 if (Tp - 14 <= bt and bt + ht <= h - B + 4 and L - 4 <= bl and bl + wd <= W - R + 6) else 99
            line = sum(1 for px, py in dense if bl - 2 <= px <= bl + wd + 2 and bt - 2 <= py <= bt + ht + 2)
            clash = sum(1 for ql, qt, qw, qh in placed if bl < ql + qw and ql < bl + wd and bt < qt + qh and qt < bt + ht)
            return off + line + 50 * clash

        kinds = ["above", "below", "left", "right"] if above else ["below", "above", "right", "left"]
        best = min(kinds, key=lambda k_: (score(k_), kinds.index(k_)))
        anchor, tx, bl, bt = cand(best)
        placed.append((bl, bt, wd, ht))
        for k, line in enumerate(lines):
            out.append(T(tx, bt + 12 + 15 * k, line, 13, c, anchor, 700 if k == 0 else 400, HALO))
    step = (W - L - R) / (len(months) - 1)
    for i, (m, v) in enumerate(zip(months, values)):
        out.append(f'<rect x="{sx(i) - step / 2:.1f}" y="{Tp}" width="{step:.1f}" height="{h - Tp - B}" fill="transparent" '
                   f'data-tip="{esc(mabbr(m))}: {esc(fmt_tip(v))}"/>')
    return svg(h, "".join(out), label)


def trust_bars(items, label, band=None, fmt=lambda v: sgn(v, 1), good_up=False):
    """The biggest movers each way, as bars either side of no change. items: [(name, change, tip)], rises first.
    Names sit left of the bars on desktop and above them on phones. The shaded band, if given, is a usual month."""
    N = W < 500
    L, R, rh = (12, 12, 44) if N else (250, 64, 30)
    gap_after = sum(1 for _, v, _ in items if v > 0)
    h = rh * len(items) + (10 if gap_after and gap_after < len(items) else 0) + 30
    ext = max([abs(v) for _, v, _ in items] + [(band or 0) * 1.3]) * (1.35 if N else 1.12)
    cx = L + (W - L - R) / 2
    sx = lambda v: cx + v / ext * (W - L - R) / 2
    out = []
    if band:
        out.append(f'<rect x="{sx(-band):.1f}" y="0" width="{sx(band) - sx(-band):.1f}" height="{h - 22}" fill="{BAND}"/>')
    out.append(f'<line x1="{cx:.1f}" x2="{cx:.1f}" y1="0" y2="{h - 22}" stroke="{FAINT}"/>')
    out.append(T(cx, h - 6, "no change", 11, FAINT, "middle"))
    y = 4
    for k, (name, v, tip) in enumerate(items):
        if k == gap_after and 0 < k:
            y += 10
        c = GOOD if (v > 0) == good_up else CLAY
        bar_y = y + (20 if N else 7)
        if N:
            out.append(T(L, y + 13, name, 12.5, INK, "start"))
        else:
            out.append(T(L - 12, y + 19, name, 12.5, INK, "end"))
        x0, x1 = sorted((cx, sx(v)))
        out.append(f'<rect x="{x0:.1f}" y="{bar_y}" width="{max(x1 - x0, 1):.1f}" height="16" rx="3" fill="{c}"/>')
        lx, anchor = (sx(v) + 6, "start") if v > 0 else (sx(v) - 6, "end")
        out.append(T(lx, bar_y + 13, fmt(v), 12.5, c, anchor, 700, HALO))
        out.append(f'<rect x="0" y="{y}" width="{W}" height="{rh}" fill="transparent" tabindex="0" data-tip="{esc(tip)}"/>')
        y += rh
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
        if name in marked:      # a recording change: open circle, so it's visible without the note
            out.append(f'<circle cx="{sx(v):.1f}" cy="{y:.1f}" r="5" fill="#FFFDF8" stroke="{c if out_ else MU}" stroke-width="2.5"/>')
        else:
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

# ---------------------------------------------------------------- helpers for the sections

ORD = ["", "first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth"]
WORDS = {2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten"}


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


def fraction_words(f):
    """A share as people say it: about a quarter, about a third, about half."""
    for lo, hi, w in ((0.2, 0.3, "about a quarter"), (0.3, 0.4, "about a third"), (0.4, 0.6, "about half"),
                      (0.6, 0.7, "about two-thirds"), (0.7, 0.8, "about three-quarters")):
        if lo <= f < hi:
            return w
    return f"about {round(f * 100):.0f}%"


def strip_t(n):
    n = nice_name(n).replace(" & ", " and ")
    n = re.sub(r",?\s*NHS (Foundation )?Trust$", "", n)
    return n.rstrip(", ")


def trust_names(names):
    """Join trust names so a name with "and" in it doesn't run into the next: "X and the Y and Z trust"."""
    names = [f"the {n} trust" if " and " in n else n for n in names]
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def num(n):
    """Small whole numbers in words, as people write them."""
    return {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine"}.get(n, f"{n:,}")


def mlong(m):
    return f"{calendar.month_name[int(m[5:])]} {m[:4]}"


def millions(v):
    return f"{v / 1e6:.2f} million"


def possessive(n):
    return n + ("'" if n.endswith("s") else "'s")


def why(w, last):
    w = w.replace("last month: ", f"in {last}, ")
    w = re.sub(r"no data: ([\d.]+)% of waits at hospitals that sent no figures", r"\1% of waits at trusts that sent no figures", w)
    return "too few to compare" if w == "small" else w


def area_rows(rel, k, kind):
    rows = []
    for a in rel["areas"]:
        m = a["measures"][k]
        if m["now"]["status"] != "ok" or m["last_month"]["status"] != "ok":
            continue
        now, last = m["now"]["value"], m["last_month"]["value"]
        if kind == "count":
            ch = (now / last - 1) * 100
            tip = f"{a['name']}: {n0(last)} to {n0(now)} waits ({sgn(ch)}%)"
        else:
            ch = now - last
            tip = f"{a['name']}: {last:.1f}% to {now:.1f}% ({sgn(ch)} points)"
        rows.append((a["name"], ch, tip))
    return rows


def recoding(F):
    """Areas whose figures this month partly reflect a trust recording its patients under different areas
    (compute.py's area_recoding), and one plain sentence about each such trust."""
    marked, notes = set(), []
    last, ml = mon(F["last_month"]), mon(F["month"])
    for h in F["areas"].get("recoding", []):
        lost = [m for m in h["moves"] if m["change"] < 0]
        gained = sorted([m for m in h["moves"] if m["change"] > 0], key=lambda m: -m["change"])
        marked.update(m["area"] for m in h["moves"] if abs(m["change"]) >= 2000)
        gained_txt = ", ".join("%s (%s)" % (m["area"], sgn(m["change"], 0)) for m in gained[:3])
        notes.append(f"{possessive(strip_t(h['name']))} own list barely changed ({n0(h['total_last'])} to "
                     f"{n0(h['total_now'])} waits). But about {about(-sum(m['change'] for m in lost), -2)} of its waits "
                     f"were recorded under {' and '.join(m['area'] for m in lost)} in {last} and under other areas in {ml}, "
                     f"mostly {gained_txt}.")
    return marked, notes


# ---------------------------------------------------------------- the page's parts

def summary(F, order):
    """The month's three measures, charts first: a big number, one line, and the last 13 months as a small line. The
    last dot is green when the month is better than the one before and red when it's worse, and the key says so."""
    L, O, P18, S = F["list"], F["over_52"], F["pct18"], F["series"]
    last, ml = mon(F["last_month"]), mon(F["month"])

    def mini(vals, label, better):
        w, h, pad = 220, 64, 6
        lo, hi = min(vals), max(vals)
        sx = lambda i: pad + i * (w - 2 * pad) / (len(vals) - 1)
        sy = lambda v: h - pad - (v - lo) / ((hi - lo) or 1) * (h - 2 * pad)
        pts = " ".join(f"{sx(i):.1f},{sy(v):.1f}" for i, v in enumerate(vals))
        return (f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}"><polyline points="{pts}" fill="none" '
                f'stroke="{INK}" stroke-width="2" stroke-linejoin="round"/><circle cx="{sx(len(vals) - 2):.1f}" '
                f'cy="{sy(vals[-2]):.1f}" r="3.5" fill="{GREY}"/><circle cx="{sx(len(vals) - 1):.1f}" cy="{sy(vals[-1]):.1f}" '
                f'r="5" fill="{GOOD if better else CLAY}" stroke="#FFFDF8" stroke-width="2"/></svg>')

    streak, up52 = O["streak"], O["direction"] == "up"
    p_up = P18["change_points"] > 0
    cards = {
        "list": ("Waiting list", f"{L['now'] / 1e6:.2f}m", L["change"] < 0,
                 f'{"Up" if L["change"] > 0 else "Down"} about {about(abs(L["change"]))} on {last}',
                 S["waits_est"][-13:], f"Waiting list over the 13 months to {F['month_label']}"),
        "pct18": ("Under 18 weeks", f"{P18['now']:.1f}%", p_up,
                  f'{"Up" if p_up else "Down"} from {P18["last"]:.1f}% in {last}',
                  S["pct18"][-13:], f"Share of waits under 18 weeks over the 13 months to {F['month_label']}"),
        "long": ("Over a year", about(O["now"], -2), not up52,
                 (f'{"Up" if up52 else "Down"} {WORDS.get(streak, streak)} months running' if streak >= 2 else
                  f'{"Up" if up52 else "Down"} on {last}'),
                 S["over_52_est"][-13:], f"Waits over a year over the 13 months to {F['month_label']}"),
    }
    html_ = "".join(f'<a class="card3" href="#{k}"><p class="l">{esc(c[0])}</p><p class="v">{esc(c[1])}</p>'
                    f'<p class="d"><b class="{"good" if c[2] else ""}">{esc(c[3])}</b></p>{mini(c[4], c[5], c[2])}</a>'
                    for k in order if k in cards for c in [cards[k]])
    key = (f'<div class="key" style="margin-top:10px"><span><i style="background:{GREY}"></i>{esc(last)}</span>'
           f'<span><i style="background:{GOOD}"></i>{esc(ml)}, better than {esc(last)}</span>'
           f'<span><i style="background:{CLAY}"></i>{esc(ml)}, worse than {esc(last)}</span></div>'
           f'<p class="small muted" style="margin:0">Better means a shorter list, a bigger share under 18 weeks, or fewer '
           f'waits over a year. Each line is the last 13 months.</p>')
    return (f'<section class="sum" id="summary" aria-labelledby="sumH"><h2 id="sumH">{esc(F["month_label"])} at a glance</h2>'
            f'<div class="cards">{html_}</div>{key}<div class="sumrow"><span>Tap a card for the detail.</span>'
            f'{copy_button("summary", "this summary")}</div></section>')


def usual_month_definition(rel, k, kind, H=None):
    """The exact rule behind a shaded band, from the release file (areas) or compute.py (trusts)."""
    if H is None:
        w = rel["measures"][k]["usual_monthly_change_in_an_area"]
        unit = "%" if kind == "count" else " points"
        return (f"How the band is worked out. We took every area's change from one month to the next over the 12 months "
                f"before this one ({w['pairs'][0].replace('..', ' to ')} through {w['pairs'][-1].replace('..', ' to ')}), "
                f"counting only areas with a fair figure in both months. That's {w['changes_looked_at']:,} changes. Ignoring "
                f"whether each went up or down, 3 in 4 of them were {w['value']:.1f}{unit} or smaller. The band runs that far "
                f"either side of no change. It describes the past year, not how much any area should move.")
    rule = H["wobble_rule"]
    c = rule["counts"]
    return ("How the band is worked out. We took the change from one month to the next at every provider in our data, NHS "
            "or independent, with at least 10,000 waits in both months, over the 12 monthly changes before this month. "
            f"That's {c['waits']:,} changes for list size and {c['pct']:,} for the share under 18 weeks. For year-long waits a "
            f"provider also needs at least 150 such waits in either month ({c['over52']:,} changes). Ignoring whether each "
            "went up or down, 3 in 4 of them were no bigger than the band's edge. It describes the past year, not how much "
            "any trust should move.")


def area_block(F, rel, k, kind, bad_up, fmt, measure_words, first=False):
    """By area, for one measure: one line on what the count is, the chart, then what moved and who isn't shown."""
    A = F["areas"]["changes"][k]
    last, ml = mon(F["last_month"]), mon(F["month"])
    rows = area_rows(rel, k, kind)
    band = A["threshold"]
    marked = set()
    recode = F["areas"].get("recoding", [])
    for h in recode:
        marked.update(m["area"] for m in h["moves"] if abs(m["change"]) >= 2000)
    marked_here = [r[0] for r in rows if r[0] in marked]
    moved = A["areas_above_threshold"]
    lead = []
    if first:
        lead.append("Every area moves up and down a little each month. The shaded band shows a usual month. Over the past "
                    "year, 3 in 4 monthly changes were smaller than its edge. Dots outside it moved more than usual.")
    of = f"the {len(rows)} areas we could compare"
    if moved:
        s_ = f"In {ml}, {num(moved)} of {of} moved more than usual on {measure_words}."
        clean = sorted([r for r in rows if abs(r[1]) > band and r[0] not in marked], key=lambda r: -abs(r[1]))
        if clean:
            s_ += f" The biggest move that isn't a recording change was in {clean[0][0]} ({fmt(clean[0][1])})."
        lead.append(s_)
    else:
        lead.append(f"In {ml}, none of {of} moved more than usual on {measure_words}.")
    if marked_here:
        for h in recode:
            lost = [m for m in h["moves"] if m["change"] < 0]
            if first:
                lead.append(f"About {about(-sum(m['change'] for m in lost), -2)} of {possessive(strip_t(h['name']))} waits "
                            f"were recorded under {' and '.join(m['area'] for m in lost)} in {last} and under other areas "
                            f"in {ml}, while its own list barely changed ({n0(h['total_last'])} to {n0(h['total_now'])} waits). "
                            f"So those area moves aren't patients moving. The areas affected are marked * with an open circle.")
            else:
                lead.append(f"Areas marked * with an open circle are affected by {possessive(strip_t(h['name']))} recording "
                            f"change, explained under the waiting list.")
    key = ('<div class="key"><span><i style="background:#D85A30"></i>Worse than usual</span>'
           '<span><i style="background:#1F4A36"></i>Better than usual</span><span><i class="band"></i>A usual month</span>'
           + ('<span><i class="ring"></i>* Recording change, not patients moving</span>' if marked_here else "")
           + '<span><i style="background:#B4B2A9"></i>Within a usual month</span></div>')
    fid = f"areas-{k.replace('_', '-')}"
    chart = key + both(lambda: ranked_dots(rows, band, fmt, f"Change by area, {last} to {ml}", bad_up, set(marked_here)))
    left = A["left_out"]
    left_html = ""
    if left:
        left_html = (f'<details class="notes" data-n="{fid}-not-shown"><summary>Areas not shown, and why</summary><ul>'
                     + "".join(f"<li>{esc(x['name'])}: {esc(why(x['why'], last))}</li>" for x in left) + "</ul></details>")
    return ('<h3>By area</h3><p class="t">Areas count the waits of the people who live there, wherever they\'re treated.</p>'
            + figure(f"Change by area, {last} to {ml}", f"{len(rows)} areas. The shaded band is a usual month, "
                     f"{fmt(band).lstrip('+')} either way.", chart,
                     f"{CAVEAT} Areas are integrated care boards (April 2026 boundaries). Source: NHS England, Referral to "
                     f"Treatment waiting times, {F['month_label']}.", [usual_month_definition(rel, k, kind)], fid)
            + left_html + "".join(f'<p class="t">{esc(p)}</p>' for p in lead))


def trust_table(lst, cols):
    return ('<table class="mv"><thead><tr><th>Hospital trust</th>' + "".join(f'<th class="n">{esc(c)}</th>' for c, _ in cols)
            + "</tr></thead><tbody>" + "".join(
                f'<tr><td>{esc(strip_t(r["name"]))}</td>' + "".join(f'<td class="n">{f(r)}</td>' for _, f in cols) + "</tr>"
                for r in lst) + "</tbody></table>")


HOSP_LINE = ("Hospitals count their own lists, whoever the patients are and wherever they live. The two counts are never "
             "added together.")


def trust_figure(F, fid, title, sub, items, band, fmt, good_up, table, caption, H, key_words):
    better, worse = key_words
    key = (f'<div class="key"><span><i style="background:#1F4A36"></i>{esc(better)}</span>'
           f'<span><i style="background:#D85A30"></i>{esc(worse)}</span>'
           + ('<span><i class="band"></i>A usual month</span>' if band else "") + '</div>')
    return figure(title, sub, key + both(lambda: trust_bars(items, title, band, fmt, good_up)) + table, caption,
                  [usual_month_definition(None, None, None, H)], fid)


def trust_block_list(F, first):
    H = F["hospitals"]
    last, ml = mon(F["last_month"]), mon(F["month"])
    band = H["wobble_waits_pct"]
    ok = [r for r in H["all"] if not r["check_first"]]
    up, down = H.get("waits_up", []), H.get("waits_down", [])
    n_out = sum(1 for r in ok if abs(r["waits_change_pct"]) > band)
    items = [(strip_t(r["name"]), r["waits_change_pct"], f"{nice_name(r['name'])}: {n0(r['waits_last'])} to "
              f"{n0(r['waits_now'])} waits ({sgn(r['waits_change_pct'])}%)") for r in up + down]
    lead = f"{num(n_out).capitalize()} of the {len(ok)} trusts we compared saw their list move more than usual in {ml}."
    if first:
        lead += (" We compare NHS acute and specialist trusts with at least 10,000 waits that sent figures in both months. "
                 "The shaded band works the same way as for areas, using trusts' own changes over the past year.")
    cols = [(last, lambda r: n0(r["waits_last"])), (ml, lambda r: n0(r["waits_now"])),
            ("Change", lambda r: f'<b style="color:{CLAY if r["waits_change_pct"] > 0 else GOOD}">{sgn(r["waits_change_pct"])}%</b>')]
    fig = trust_figure(F, "trusts-waits", f"The biggest changes in trusts' lists, {last} to {ml}",
                       f"Up to five each way, by % change in waits. The shaded band is a usual month, "
                       f"{band:.1f}% either way.", items, band, lambda v: sgn(v, 1, "%"), False, trust_table(up + down, cols),
                       f"A list can fall because people are treated, or because it's checked and people who no longer need "
                       f"to wait are removed. Source: NHS England, Referral to Treatment waiting times, {F['month_label']}.",
                       H, ("List shrank", "List grew"))
    return '<h3>By hospital</h3>' + f'<p class="t">{esc(HOSP_LINE)}</p>' + fig + f'<p class="t">{esc(lead)}</p>'


def trust_block_pct18(F, first):
    H = F["hospitals"]
    last, ml = mon(F["last_month"]), mon(F["month"])
    band = H["wobble_pct_points"]
    moved = [r for r in H["all"] if not r["check_first"] and abs(r["pct18_change"]) > band]
    up = sorted([r for r in moved if r["pct18_change"] > 0], key=lambda r: -r["pct18_change"])[:5]
    down = sorted([r for r in moved if r["pct18_change"] < 0], key=lambda r: r["pct18_change"])[:5]
    ok = [r for r in H["all"] if not r["check_first"]]
    items = [(strip_t(r["name"]), r["pct18_change"], f"{nice_name(r['name'])}: {r['pct18_last']:.1f}% to "
              f"{r['pct18_now']:.1f}% ({sgn(r['pct18_change'])} points)") for r in up + down]
    lead = f"{num(len(moved)).capitalize()} of the {len(ok)} trusts we compared moved more than usual on this measure."
    if len(moved) > len(items):
        lead += " The chart shows the biggest five each way."
    cols = [(last, lambda r: f"{r['pct18_last']:.1f}%"), (ml, lambda r: f"{r['pct18_now']:.1f}%"),
            ("Change", lambda r: f'<b style="color:{GOOD if r["pct18_change"] > 0 else CLAY}">{sgn(r["pct18_change"])}</b>')]
    if not items:
        return ('<h3>By hospital</h3>' + f'<p class="t">{esc(HOSP_LINE)} No trust moved more than usual on this measure.</p>')
    fig = trust_figure(F, "trusts-pct-under-18", f"The biggest changes in trusts' share under 18 weeks, {last} to {ml}",
                       f"Percentage points, up to five each way. The shaded band is a usual month, {band:.1f} points either way.",
                       items, band, lambda v: sgn(v, 1), True, trust_table(up + down, cols),
                       f"Trusts' own lists, all patients. Source: NHS England, Referral to Treatment waiting times, "
                       f"{F['month_label']}.", H, ("Share rose", "Share fell"))
    return '<h3>By hospital</h3>' + f'<p class="t">{esc(HOSP_LINE)}</p>' + fig + f'<p class="t">{esc(lead)}</p>'


def trust_block_long(F, first):
    H = F["hospitals"]
    last, ml = mon(F["last_month"]), mon(F["month"])
    up, down = H["over_52_up"], H["over_52_down"]
    if not up and not down:
        return '<h3>By hospital</h3>' + f'<p class="t">{esc(HOSP_LINE)} No trust\'s year-long waits moved more than usual.</p>'
    n_more = sum(r["over52_bigger_than_usual"] for r in H["all"])
    items = [(strip_t(r["name"]), r["over52_change"], f"{nice_name(r['name'])}: {n0(r['over52_last'])} in {last}, "
              f"{n0(r['over52_now'])} in {ml}") for r in up + down]
    cols = [(last, lambda r: n0(r["over52_last"])), (ml, lambda r: n0(r["over52_now"])),
            ("Change", lambda r: f'<b style="color:{CLAY if r["over52_change"] > 0 else GOOD}">{sgn(r["over52_change"], 0)}</b>')]
    lead = (f"{num(n_more).capitalize()} trusts with at least 150 year-long waits moved more than usual "
            f"(a change of more than {H['wobble_over52_pct']:.0f}%). The chart shows the biggest five each way, in waits.")
    fig = trust_figure(F, "trusts-over-52", f"The biggest changes in trusts' year-long waits, {last} to {ml}",
                       "Change in the number of waits over 52 weeks, up to five each way.", items, None,
                       lambda v: sgn(v, 0), False, trust_table(up + down, cols),
                       f"{CAVEAT} A fall can also come from checking the list and removing people who no longer need to wait. "
                       f"Source: NHS England, Referral to Treatment waiting times, {F['month_label']}.", H,
                       ("Fewer year-long waits", "More year-long waits"))
    return '<h3>By hospital</h3>' + f'<p class="t">{esc(HOSP_LINE)}</p>' + fig + f'<p class="t">{esc(lead)}</p>'


def recent(F, key, fmt_axis, fmt_tip, better, title, sub_measure, zero=False, ref=None):
    """The last year: this month last year to now, month by month."""
    S = F["series"]
    months, vals = S["months"][-13:], S[key][-13:]
    lo, hi, ticks = nice_range(vals, n=4, zero=zero)
    ml, last = mon(F["month"]), mon(F["last_month"])
    notes_at = {months[0]: (fmt_tip(vals[0]), True), months[-1]: (fmt_tip(vals[-1]), True)}
    # The one genuine turning point, if there is one: the month furthest from a straight line between the year's ends.
    n_ = len(vals) - 1
    dev = [abs(v - (vals[0] + (vals[-1] - vals[0]) * i / n_)) for i, v in enumerate(vals)]
    k = max(range(1, n_), key=lambda i: dev[i])
    if dev[k] > 0.25 * (max(vals) - min(vals)):
        notes_at[months[k]] = (f"{fmt_tip(vals[k])}\n{mabbr(months[k])}", vals[k] >= max(vals[0], vals[-1]))
    chart = both(lambda: line_chart(months, vals, lo, hi, fmt_axis, fmt_tip, ticks, notes_at, title, h=240,
                                    end_color=GOOD if better else CLAY, ref=ref))
    axis = "" if zero else f" The axis starts at {fmt_axis(lo)}."
    return (chart, f"{sub_measure}, {mabbr(months[0])} to {mabbr(months[-1])}.{axis} The last dot is {ml}, "
                   f"{'green because it is better' if better else 'red because it is worse'} than {last}.")


def section_list(F, rel, words, first):
    L, S = F["list"], F["series"]["from_2012"]
    last, ml = mon(F["last_month"]), mon(F["month"])
    months, wv = S["months"], S["waits_est"]
    up = L["change"] > 0
    peak_i = max(range(len(wv)), key=lambda i: wv[i])
    low_i = min(range(peak_i, len(wv)), key=lambda i: wv[i]) if peak_i < len(wv) - 1 else len(wv) - 1
    rises = sum(1 for i in range(low_i + 1, len(wv)) if wv[i] > wv[i - 1])
    p1 = (f"There were {L['now'] / 1e6:.2f} million waits for hospital treatment at the end of {ml}, about "
          f"{about(abs(L['change']))} {'more' if up else 'fewer'} than in {last}. That's roughly "
          f"{L['people_est_now'] / 1e6:.2f} million people, because some people are waiting for more than one treatment.")
    p2 = f"The list peaked at {millions(wv[peak_i])} in {mlong(months[peak_i])}."
    if low_i not in (peak_i, len(wv) - 1):
        p2 += (f" It then fell to {millions(wv[low_i])} in {mlong(months[low_i])}, and has risen in {num(rises)} of the "
               f"{num(len(wv) - 1 - low_i)} months since.")
    stopped = sorted(F["submission_changes"]["stopped"], key=lambda x: -(x["waits_in_last_month"] or 0))
    diff = L["change"] - L["submitted_only_change"]
    gap = sum(x["waits_in_last_month"] or 0 for x in stopped)
    so = L["submitted_only_change"]
    n_miss = num(len(F["missing_hospitals"]))
    detail = (f"Counting only the figures trusts sent, the list {'fell' if so < 0 else 'rose'} by {n0(abs(so))} rather "
              f"than {'rising' if L['change'] > 0 else 'falling'} by {n0(abs(L['change']))}.")
    if stopped and gap and abs(diff - gap) <= 0.02 * gap:
        named = [(f"the {strip_t(x['name'])} trust" if " and " in strip_t(x["name"]) else strip_t(x["name"]))
                 + f" ({n0(x['waits_in_last_month'])} waits in {last})" for x in stopped]
        names = named[0] if len(named) == 1 else ", ".join(named[:-1]) + " and " + named[-1]
        detail += (f" The {n0(abs(diff))} difference is the waits at the trust{'s' if len(stopped) > 1 else ''} that "
                   f"stopped sending figures this month, {names}.")
    detail_html = (f'<details class="notes" data-n="list-missing-trusts"><summary>What the missing trusts do to this '
                   f'number</summary><p>{esc(detail)}</p><p>NHS England estimates each missing trust from the last figures '
                   f'it sent, and adds those estimates to England\'s totals.</p></details>')
    ch_r, sub_r = recent(F, "waits_est", lambda v: f"{v / 1e6:.2f}m", lambda v: f"{v / 1e6:.2f}m", not up,
                         "Waiting list, the last year", "Waits for hospital treatment in England")
    notes_at = {months[0]: (f"{m2(wv[0])}\n{mabbr(months[0])}", False), months[peak_i]: (f"Peak {m2(wv[peak_i])}\n{mabbr(months[peak_i])}", True)}
    if low_i not in (peak_i, len(wv) - 1):
        notes_at[months[low_i]] = (f"{m2(wv[low_i])}\n{mabbr(months[low_i])}", False)
    notes_at[months[-1]] = (m2(wv[-1]), True)
    lo, hi, ticks = nice_range(wv, zero=True)
    ch_l = both(lambda: line_chart(months, wv, lo, hi, lambda v: f"{v / 1e6:.0f}m", lambda v: f"{n0(v)} waits", ticks,
                                   notes_at, f"Waiting list, {mabbr(months[0])} to {mabbr(months[-1])}",
                                   end_color=GOOD if not up else CLAY))
    visible = f"Includes NHS England's estimates for the {n_miss} trusts that sent no figures."
    body = (figure("The last year", sub_r, ch_r, f"{visible} Source: NHS England, Referral to Treatment waiting times, "
                   f"{F['month_label']}.", None, "recent-waits")
            + detail_html
            + figure("Since 2012", f"Waits for hospital treatment in England, {mabbr(months[0])} to {mabbr(months[-1])}.",
                     ch_l, f"{visible} Source: NHS England, Referral to Treatment waiting times, {F['month_label']} (RTT "
                     f"Overview Timeseries).",
                     ["A wait is one person waiting for one treatment. The number of people is NHS England's estimate.",
                      "The chart starts in April 2012, when the 92% standard was introduced. NHS England's series goes back "
                      "to August 2007."]
                     + ([f"NHS England marks {', '.join(mabbr(m) for m in F['series']['footnoted_months'])} with an asterisk "
                         f"in its series. The file gives no note for it."] if F["series"].get("footnoted_months") else []),
                     "trend-waits")
            + f'<p class="t">{esc(p1)}</p><p class="t">{esc(p2)}</p>'
            + area_block(F, rel, "waits", "count", True, lambda v: sgn(v, 1, "%"), "the size of their waiting list", first)
            + trust_block_list(F, first))
    return (f'<section class="metric" id="list"><p class="kick">The waiting list</p>'
            f'<h2>{esc(words.get("h_list") or ("The list grew" if up else "The list got shorter"))}</h2>{body}</section>')


def section_pct18(F, rel, words, first):
    P18, S = F["pct18"], F["series"]["from_2012"]
    last, ml = mon(F["last_month"]), mon(F["month"])
    months, pv = S["months"], S["pct18"]
    p_up = P18["change_points"] > 0
    hs = P18["highest_since"]
    p1 = (f"Of the waits still open at the end of {ml}, {P18['now']:.1f}% had lasted 18 weeks or less, "
          f"{'up' if p_up else 'down'} from {P18['last']:.1f}% in {last}.")
    if p_up and hs and hs < F["year_ago"]:
        p1 += f" That's the highest share since {mon(hs)} {hs[:4]}."
    p1 += f" A year ago it was {P18['year_ago']:.1f}%."
    cav = ("This counts waits that haven't finished yet. It isn't the share of people treated within 18 weeks, and a "
           "higher share doesn't on its own mean that waits got shorter.")
    met = [m for m, v in zip(months, pv) if v >= 92]
    std = (f"The standard, in NHS England's words, is that “{STANDARD_QUOTE[0].lower() + STANDARD_QUOTE[1:]}”"
           + (f" It was last met in {mon(met[-1])} {met[-1][:4]}." if met else ""))
    ch_r, sub_r = recent(F, "pct18", lambda v: f"{v:g}%", lambda v: f"{v:.1f}%", p_up,
                         "Share under 18 weeks, the last year", "Waits still open that had lasted 18 weeks or less, England")
    notes_at = {months[0]: (f"{pv[0]:.1f}%\n{mabbr(months[0])}", True)}
    if met:
        notes_at[met[-1]] = (f"Last at 92%+\n{mabbr(met[-1])}", True)
    lo_i = min(range(len(pv)), key=lambda i: pv[i])
    notes_at[months[lo_i]] = (f"{pv[lo_i]:.1f}%\n{mabbr(months[lo_i])}", False)
    if hs and hs in months:
        notes_at[hs] = (f"{P18['highest_since_value']:.1f}%\n{mabbr(hs)}", True)
    notes_at[months[-1]] = (f"{pv[-1]:.1f}%", True)
    ch_l = both(lambda: line_chart(months, pv, 40, 100, lambda v: f"{v:g}%", lambda v: f"{v:.1f}% under 18 weeks",
                                   [40, 60, 80, 100], notes_at, f"Share of waits under 18 weeks, {mabbr(months[0])} to "
                                   f"{mabbr(months[-1])}", ref=(92, "Standard 92%"), end_color=GOOD if p_up else CLAY))
    body = (figure("The last year", sub_r, ch_r, f"NHS England's figure from the waits trusts reported. Source: NHS England, "
                   f"Referral to Treatment waiting times, {F['month_label']}.",
                   [f"Including NHS England's estimates for trusts that sent no figures, it was {P18['now_est']:.2f}% in {ml} "
                    f"and {P18['last_est']:.2f}% in {last}."], "recent-pct-under-18")
            + f'<p class="caveat">{esc(cav)}</p>'
            + figure("Since 2012", f"Waits still open that had lasted 18 weeks or less, England, {mabbr(months[0])} to "
                     f"{mabbr(months[-1])}. The dashed red line is the 92% standard. The axis starts at 40%.", ch_l,
                     f"Source: NHS England, Referral to Treatment waiting times, {F['month_label']}. The standard is from "
                     f"{STANDARD_SOURCE}.", None, "trend-pct-under-18")
            + f'<p class="t">{esc(p1)}</p><p class="t">{esc(std)}</p>'
            + area_block(F, rel, "pct_under_18", "share", False, lambda v: sgn(v, 1, " pts"), "the share of waits under 18 weeks", first)
            + trust_block_pct18(F, first))
    return (f'<section class="metric" id="pct18"><p class="kick">Waits under 18 weeks</p>'
            f'<h2>{esc(words.get("h_pct18") or ("A bigger share of waits were under 18 weeks" if p_up else "A smaller share of waits were under 18 weeks"))}</h2>{body}</section>')


def section_long(F, rel, words, first):
    O, S = F["over_52"], F["series"]["from_2012"]
    last, ml = mon(F["last_month"]), mon(F["month"])
    months, ov = S["months"], S["over_52_est"]
    streak, up52, start = O["streak"], O["direction"] == "up", O["run_started_from"]
    p1 = f"{about(O['now'], -2)} waits had lasted more than a year at the end of {ml}."
    if streak >= 2:
        p1 += (f" That's {'up' if up52 else 'down'} for the {ORD[min(streak, 10)]} month in a row, from "
               f"{about(O['series_run'][start], -2)} in {mon(start)}.")
    yoy = (O["now"] / O["year_ago"] - 1) * 100       # from the counts: the stored figure is already rounded
    if up52 and yoy < 0 and streak >= 2:
        low = O["series_run"][start]
        frac = (O["now"] - low) / (O["year_ago"] - low) if O["year_ago"] > low else 0
        p2 = (f"So how can it still be {abs(yoy):.0f}% lower than a year ago? Because it fell a long way first, from "
              f"{about(O['year_ago'], -2)} in {F['year_ago_label']} to {about(low, -2)} in {mon(start)} {start[:4]}. The "
              f"{WORDS.get(streak, streak)} rises since have added back {fraction_words(frac)} of that fall.")
    else:
        p2 = f"That's {abs(yoy):.0f}% {'lower' if yoy < 0 else 'higher'} than a year ago."
    ch_r, sub_r = recent(F, "over_52_est", lambda v: f"{v / 1000:.0f}k", lambda v: f"{about(v, -2)}", not up52,
                         "Waits over a year, the last year", "Waits still open that had lasted more than 52 weeks, England",
                         zero=True)
    peak_i = max(range(len(ov)), key=lambda i: ov[i])
    # The long view keeps to the peak and this month: the last year's turns are labelled on the chart above.
    notes_at = {months[peak_i]: (f"Peak {about(ov[peak_i], -2)}\n{mabbr(months[peak_i])}", True),
                months[-1]: (about(ov[-1], -2), True)}
    lo, hi, ticks = nice_range(ov, zero=True)
    big = next((i for i, v in enumerate(ov) if v > 10_000), None)
    extra, flat_note = [], []
    if big and big > 24:     # a long run of small numbers: say so on the chart, so the span doesn't look empty
        small = ov[:big]
        mid = months[big // 2]
        extra = [(mid, hi * 0.12, f"{n0(min(small))} to {n0(max(small))} a month")]
        flat_note = [f"The line is close to zero from {mlong(months[0])} to {mlong(months[big - 1])} because the numbers "
                     f"were small, between {n0(min(small))} and {n0(max(small))} a month. It first passed 10,000 in "
                     f"{mlong(months[big])}."]
    ch_l = both(lambda: line_chart(months, ov, lo, hi, lambda v: f"{v / 1000:.0f}k", lambda v: f"{n0(v)} waits over a year",
                                   ticks, notes_at, f"Waits over a year, {mabbr(months[0])} to {mabbr(months[-1])}",
                                   end_color=GOOD if not up52 else CLAY, extra=extra))
    visible = "Includes NHS England's estimates for trusts that sent no figures."
    body = (figure("The last year", sub_r, ch_r, f"{visible} Source: NHS England, Referral to Treatment waiting times, "
                   f"{F['month_label']}.",
                   [f"From the figures trusts sent alone, it went {O['direction_submitted_only']} "
                    + (f"{WORDS.get(O['streak_submitted_only'], O['streak_submitted_only'])} months running"
                       if O["streak_submitted_only"] >= 2 else "this month") + f", to {n0(O['submitted_only_now'])}."],
                   "recent-over-52")
            + figure("Since 2012", f"Waits still open that had lasted more than 52 weeks, England, {mabbr(months[0])} to "
                     f"{mabbr(months[-1])}.", ch_l, f"{visible} Source: NHS England, Referral to Treatment waiting times, "
                     f"{F['month_label']} (RTT Overview Timeseries).", flat_note or None, "trend-over-52")
            + f'<p class="t">{esc(p1)}</p><p class="t">{esc(p2)}</p>'
            + area_block(F, rel, "over_52", "count", True, lambda v: sgn(v, 0, "%"), "year-long waits", first)
            + trust_block_long(F, first))
    return (f'<section class="metric" id="long"><p class="kick">Waits over a year</p>'
            f'<h2>{esc(words.get("h_long") or ("Year-long waits rose" if up52 else "Year-long waits fell"))}</h2>{body}</section>')


def takeaway(F, words, order, rel_headlines):
    L, O, P18 = F["list"], F["over_52"], F["pct18"]
    ml, nxt = mon(F["month"]), calendar.month_name[int(F["month"][5:]) % 12 + 1]
    if words.get("takeaway"):
        text = words["takeaway"]
    else:
        mom = {x["measure"]: x for x in rel_headlines.get("month_on_month", [])}
        steady = mom.get("waits_headline", {}).get("times_usual", 2) < 1
        bits = ["the list held steady" if steady else f"the list {'grew' if L['change'] > 0 else 'shrank'}"]
        if "pct18" in order:
            bits.append(f"{'a bigger' if P18['change_points'] > 0 else 'a smaller'} share of waits were under 18 weeks")
        bits.append(f"year-long waits {'rose' if O['direction'] == 'up' else 'fell'}")
        text = f"In {ml}, {', '.join(bits[:-1])} and {bits[-1]}."
        watch = []
        if O["streak"] >= 2:
            watch.append(f"whether year-long waits {'rise' if O['direction'] == 'up' else 'fall'} for a "
                         f"{ORD[min(O['streak'] + 1, 10)]} month")
        stopped = F["submission_changes"]["stopped"]
        if stopped:
            stopped = sorted(stopped, key=lambda x: -(x["waits_in_last_month"] or 0))
            watch.append(f"whether {trust_names([strip_t(x['name']) for x in stopped])} send{'s' if len(stopped) == 1 else ''} "
                         f"figures again")
        if watch:
            text += f" In {nxt}, watch {' and '.join(watch)}."
    return f'<section class="take" id="takeaway"><h2>What {esc(F["month_label"])} adds up to</h2><p>{esc(text)}</p></section>'


def data_note(F, rel):
    ml = F["month_label"]
    miss = F["missing_hospitals"]
    no_fig = [a["name"] for a in rel["missing"]["areas"] if a["no_hospital_figure"]]
    rows = "".join(f"<li>{esc(strip_t(h['name']))}, which last sent figures for {esc(mlong(h['last_sent']))}</li>" for h in miss)
    return (f'<div class="dnote"><p>{num(len(miss)).capitalize()} trusts sent no figures for {esc(ml)}, so England\'s totals '
            f'include NHS England\'s estimates for them.</p>'
            f'<details class="notes" data-n="data-note"><summary>Which trusts, and how that\'s handled</summary>'
            f'<ul>{rows}</ul><p>NHS England estimates each missing trust from the last figures it sent, and adds those '
            f'estimates to England\'s totals. We use those totals for England. We don\'t compare these trusts. We also '
            f'leave out any area where trusts that sent nothing hold more than 2% of its waits. This month that\'s '
            f'{esc(", ".join(no_fig[:-1]) + " and " + no_fig[-1] if len(no_fig) > 1 else "".join(no_fig))}.</p></details></div>')


def checks_block(F, rel):
    r = rel["reconciliation"]
    sc = F["self_check"]
    H = F["hospitals"]
    missing = ", ".join(strip_t(h["name"]) for h in F["missing_hospitals"])
    return (f'<div class="split" id="checks"><p class="kick">How we checked</p></div>'
            f'<p class="t" style="font-size:16px">Every figure comes from NHS England\'s own files, read by code anyone can '
            f're-run. Our England totals match NHS England\'s published figures ({sum(c["status"] == "PASS" for c in r["checks"])} '
            f'of {len(r["checks"])} checks). The figures on this page match the checked release file '
            f'({sum(v["match"] for v in sc.values())} of {len(sc)}). And the trusts\' own lists add up to England\'s total '
            f'({n0(H["provider_totals_all_rows"]["now_all_rows"])} waits, every row of NHS England\'s file).</p>'
            f'<details class="notes" data-n="who-isnt-compared"><summary>Who isn\'t compared, and why</summary>'
            f'<p>Trusts that sent no figures for {esc(F["month_label"])}: {esc(missing)}. Private providers and community '
            f'or mental health trusts aren\'t ranked. No trust or area is called "best", "worst" or "most improved": these '
            f'are the biggest moves on one measure in one month.</p></details>'
            f'<details class="notes" data-n="sources-and-definitions"><summary>Sources and definitions</summary><ul>'
            + "".join(f"<li>{esc(s['title'])}. <code>{esc(s['file'])}</code></li>" for s in F["sources"])
            + f'<li>The 92% standard: {esc(STANDARD_SOURCE)}, <a href="{STANDARD_URL}">{esc(STANDARD_URL)}</a>.</li>'
              f'<li>A wait is one person waiting for one treatment. We say "people" only when quoting NHS England\'s '
              f'estimate. {esc(ONE_PERSON)}</li></ul></details>')


def page(F, rel, month, draft, words=None, pdf_link=True, for_pdf=False, url_path="monthly-release"):
    """words: the approved words for this month (out/monthly-release/<month>/words.json): sections (order), h_list,
    h_pct18, h_long, takeaway. Missing ones fall back to plain wording that follows the data's direction."""
    words = words or {}
    order = [k for k in (words.get("sections") or ["list", "pct18", "long"]) if k in ("list", "pct18", "long")]
    if "pct18" in order and "pct18" not in F:
        order.remove("pct18")
    y, mo, d = rel["meta"]["publication_date"].split("-")
    label = F["month_label"]
    title = f"{label} waiting times"
    dateline = (f"The NHS publishes its waiting time figures a couple of months after the month they cover. These figures, "
                f"for {label}, were released on {int(d)} {calendar.month_name[int(mo)]} {y}.")
    makers = {"list": section_list, "pct18": section_pct18, "long": section_long}
    sections = "".join(makers[k](F, rel, words, i == 0) for i, k in enumerate(order))
    banner = '<p class="draft"><b>Draft.</b> Built for review on a branch. Not published.</p>' if draft else ""
    if for_pdf:
        share_end = share_bar = script = ""
        source = (f'<p>From thewaitingtimes.co.uk/{esc(url_path)}/, the report for {esc(label)}. Charts are interactive on '
                  f'the page.</p>')
    else:
        share_end = (f'<div class="endshare" id="endshare"><p>Pass it on, or keep a copy.</p>'
                     f'{share_buttons(month, label, "end", pdf_link)}</div>')
        share_bar = (f'<div class="sharebar" id="sharebar" role="region" aria-label="Share this report" aria-hidden="true" hidden>'
                     f'<div class="in"><p class="lab">The Waiting Times · {esc(label)} report</p>'
                     f'{share_buttons(month, label, "bar", pdf_link)}</div></div>')
        script = f"<script>{JS}</script>"
        source = ""
    css = re.sub(r"\s*\n\s*", "", REL_CSS + CSS)
    desc = f"{dateline} The waiting list, waits under 18 weeks and waits over a year, by area and by trust."
    out = f"""<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)} | The Waiting Times</title>
<meta name="description" content="{esc(desc)}">
{'<meta name="robots" content="noindex">' if draft else ''}
<meta name="theme-color" content="#F7F1E6">
{FONTS}
<style>{css}</style>
<link rel="icon" href="/assets/mark.svg" type="image/svg+xml">
{'' if for_pdf else '<script src="/assets/track.js" defer></script>'}
</head>
<body data-page="monthly-release" data-area="none" data-release="{esc(month)}" data-post-tags="{POST_TAGS}">
<a class="skip" href="#main">Skip to content</a>
<div class="rel">
  <p class="kick">The Waiting Times · Monthly report</p>
  <h1>{esc(title)}</h1>
  <p class="by">{esc(dateline)}</p>
  {banner}
  {data_note(F, rel)}
  <main id="main"><article>
    {summary(F, order)}
    {sections}
    {takeaway(F, words, order, rel["headlines"])}
    {checks_block(F, rel)}
    {share_end}
  </article></main>
  <footer class="foot" style="margin-top:32px">{source}<p>These numbers are based on NHS England's referral to treatment figures, the waits for planned hospital care in England. We compare each month with the month before.</p><p>NHS England's figures, analysis by The Waiting Times. {esc(OGL)}</p><p>Independent. Not affiliated with or endorsed by the NHS.</p></footer>
</div>
{share_bar}
<p class="vh" id="sharest" role="status" aria-live="polite"></p>
<div id="tip" aria-hidden="true"></div>
{script}
</body>
</html>
"""
    if for_pdf:
        out = out.replace('<details class="notes"', '<details open class="notes"')
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--month", required=True)
    ap.add_argument("--out", required=True, help="site root to write the page into")
    ap.add_argument("--path", default="monthly-release",
                    help="the page's address under the site root, e.g. monthly-report/september (default monthly-release)")
    ap.add_argument("--draft", action="store_true")
    ap.add_argument("--no-pdf", action="store_true", help="skip the PDF (and its download button)")
    a = ap.parse_args()
    F = json.loads((P / "out" / "monthly-release" / a.month / "facts.json").read_text())
    rel = json.loads((P / "data" / "releases" / f"{a.month}.json").read_text())
    if rel["reconciliation"]["status"] != "pass" or not all(v["match"] for v in F["self_check"].values()):
        raise SystemExit("Checks didn't pass, so no page.")
    dest = Path(a.out) / a.path.strip("/")
    dest.mkdir(parents=True, exist_ok=True)
    for old in ("1-list.png", "2-year-long.png", "3-tests.png"):
        (dest / old).unlink(missing_ok=True)
    wpath = P / "out" / "monthly-release" / a.month / "words.json"
    words = json.loads(wpath.read_text()) if wpath.exists() else {}
    (dest / "index.html").write_text(page(F, rel, a.month, a.draft, words, pdf_link=not a.no_pdf))
    print(f"wrote {dest / 'index.html'}")
    if not a.no_pdf:
        pdf = make_pdf(page(F, rel, a.month, a.draft, words, for_pdf=True, url_path=a.path.strip("/")), dest / pdf_name(a.month))
        print(f"wrote {pdf} ({pdf.stat().st_size // 1024} KB)")


CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")


def make_pdf(html_text, target):
    """Print the PDF variant with headless Chrome. Works in a temp folder (Chrome can't read or write ~/Downloads on
    macOS), then copies the file into place. Fails loudly: the page links to this file."""
    if not Path(CHROME).exists():
        raise SystemExit(f"No Chrome at {CHROME}: set CHROME, or build with --no-pdf (which drops the download button).")
    with tempfile.TemporaryDirectory() as tmp:
        src, out = Path(tmp) / "report.html", Path(tmp) / "report.pdf"
        src.write_text(html_text)
        r = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
                            f"--user-data-dir={tmp}/profile", "--no-pdf-header-footer", "--virtual-time-budget=10000",
                            f"--print-to-pdf={out}", src.as_uri()], capture_output=True, text=True, timeout=120)
        if not out.exists() or out.stat().st_size < 10_000:
            raise SystemExit(f"Chrome didn't print the PDF: {r.stderr.strip()[-400:]}")
        shutil.copyfile(out, target)
    return target


if __name__ == "__main__":
    main()
