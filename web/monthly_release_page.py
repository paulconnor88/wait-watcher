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
details.notes p,details.notes li{font-size:15px;color:var(--mu);line-height:1.6}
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

def line_chart(months, values, lo, hi, fmt_axis, fmt_tip, ticks, notes_at, label, h=300, color=INK, ref=None):
    """One series over time. notes_at: {month: (text, above_bool)} direct labels. Hover per month."""
    N = W < 500
    L, R, Tp, B = (40 if N else 54), (10 if N else 16), 16, 34
    sx = lambda i: L + i * (W - L - R) / (len(months) - 1)
    sy = lambda v: Tp + (hi - v) / (hi - lo) * (h - Tp - B)
    out = []
    for t in ticks:
        out.append(f'<line x1="{L}" x2="{W - R}" y1="{sy(t):.1f}" y2="{sy(t):.1f}" stroke="{GRID}" stroke-width="1"/>')
        out.append(T(L - 8, sy(t) + 4, fmt_axis(t), 12, FAINT, "end"))
    years = [i for i, m in enumerate(months) if m.endswith("-01")]
    gap = (W - L - R) / max(len(months) - 1, 1) * 12          # pixels per year
    every = max(1, math.ceil(44 / gap))                         # keep year labels at least 44px apart
    for i in years:
        if int(months[i][:4]) % every == 0:
            out.append(T(sx(i), h - 10, months[i][:4] if gap * every > 34 else "'" + months[i][2:4], 12, FAINT, "middle"))
    if ref is not None:
        out.append(f'<line x1="{L}" x2="{W - R}" y1="{sy(ref[0]):.1f}" y2="{sy(ref[0]):.1f}" stroke="{CLAY}" '
                   f'stroke-width="1.5" stroke-dasharray="5 4"/>')
        out.append(T(W - R, sy(ref[0]) - 6, ref[1], 12, CLAY, "end", 700))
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
    """The month's three measures, charts first: a big number, one line, and the last 13 months as a small line."""
    L, O, P18, S = F["list"], F["over_52"], F["pct18"], F["series"]
    last = mon(F["last_month"])
    months = S["months"][-13:]

    def mini(vals, label):
        w, h, pad = 220, 64, 6
        lo, hi = min(vals), max(vals)
        sx = lambda i: pad + i * (w - 2 * pad) / (len(vals) - 1)
        sy = lambda v: h - pad - (v - lo) / ((hi - lo) or 1) * (h - 2 * pad)
        pts = " ".join(f"{sx(i):.1f},{sy(v):.1f}" for i, v in enumerate(vals))
        return (f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}"><polyline points="{pts}" fill="none" '
                f'stroke="{INK}" stroke-width="2" stroke-linejoin="round"/><circle cx="{sx(len(vals) - 2):.1f}" '
                f'cy="{sy(vals[-2]):.1f}" r="3.5" fill="{GREY}"/><circle cx="{sx(len(vals) - 1):.1f}" cy="{sy(vals[-1]):.1f}" '
                f'r="5" fill="{CLAY}" stroke="#FFFDF8" stroke-width="2"/></svg>')

    streak, up52 = O["streak"], O["direction"] == "up"
    cards = {
        "list": ("Waiting list", f"{L['now'] / 1e6:.2f}m", "waits",
                 f'<b>{"Up" if L["change"] > 0 else "Down"} about {about(abs(L["change"]))}</b> on {last}',
                 mini(S["waits_est"][-13:], f"Waiting list over the 13 months to {F['month_label']}")),
        "pct18": ("Under 18 weeks", f"{P18['now']:.1f}%", "of waits still open",
                  f'<b class="{"good" if P18["change_points"] > 0 else ""}">{"Up" if P18["change_points"] > 0 else "Down"}</b> '
                  f'from {P18["last"]:.1f}% in {last}',
                  mini(S["pct18"][-13:], f"Share of waits under 18 weeks over the 13 months to {F['month_label']}")),
        "long": ("Over a year", about(O["now"], -2), "waits",
                 (f'<b>{"Up" if up52 else "Down"} {WORDS.get(streak, streak)} months running</b>' if streak >= 2 else
                  f'<b>{"Up" if up52 else "Down"}</b> on {last}'),
                 mini(S["over_52_est"][-13:], f"Waits over a year over the 13 months to {F['month_label']}")),
    }
    html_ = "".join(f'<a class="card3" href="#{k}"><p class="l">{esc(c[0])}</p><p class="v">{esc(c[1])}</p>'
                    f'<p class="d">{c[3]}</p>{c[4]}</a>' for k in order if k in cards for c in [cards[k]])
    return (f'<section class="sum" id="summary" aria-labelledby="sumH"><h2 id="sumH">{esc(F["month_label"])} at a glance</h2>'
            f'<div class="cards">{html_}</div><div class="sumrow"><span>Each line is the last 13 months; the dot is '
            f'{esc(F["month_label"])}. Tap a card for the detail.</span>{copy_button("summary", "this summary")}</div></section>')


def usual_month_definition(rel, k, kind, H=None):
    """The exact rule behind a shaded band, from the release file (areas) or compute.py (trusts)."""
    if H is None:
        w = rel["measures"][k]["usual_monthly_change_in_an_area"]
        unit = "%" if kind == "count" else " points"
        return (f"How the band is worked out: we took every area's change from one month to the next over the 12 months "
                f"before this one ({w['pairs'][0].replace('..', ' to ')} through {w['pairs'][-1].replace('..', ' to ')}), "
                f"counting only areas with a fair figure in both months: {w['changes_looked_at']:,} changes. Ignoring whether "
                f"each went up or down, 3 in 4 of them were {w['value']:.1f}{unit} or smaller. The band runs that far either "
                f"side of no change. It describes the past year, not how much any area should move.")
    rule = H["wobble_rule"]
    return (f"How the band is worked out: we took the change from one month to the next for {rule['population']}, over "
            f"{rule['window']}. Ignoring whether each went up or down, 3 in 4 of them were no bigger than the band's edge. "
            "It describes the past year, not how much any trust should move.")


def area_block(F, rel, k, kind, bad_up, fmt, measure_words, first=False):
    """Where patients live, for one measure: the lead, every compared area as a dot, and who isn't shown."""
    A = F["areas"]["changes"][k]
    last, ml = mon(F["last_month"]), mon(F["month"])
    rows = area_rows(rel, k, kind)
    band = A["threshold"]
    marked, notes = recoding(F)
    marked_here = [r[0] for r in rows if r[0] in marked]
    moved = A["areas_above_threshold"]
    lead = []
    if first:
        lead.append("Each of England's 36 local NHS areas counts the waits of the people who live there, wherever they're "
                    "treated. Every area moves up and down a little each month. The shaded band shows a usual month: over "
                    "the past year, 3 in 4 monthly changes were smaller than its edge. Dots outside it moved more than usual.")
    of = f"the {len(rows)} areas we could compare"
    if moved:
        s_ = f"In {ml}, {num(moved)} of {of} moved more than usual on {measure_words}."
        clean = sorted([r for r in rows if abs(r[1]) > band and r[0] not in marked], key=lambda r: -abs(r[1]))
        if clean:
            s_ += f" The biggest move that isn't a recording change was in {clean[0][0]}: {fmt(clean[0][1])}."
        lead.append(s_)
    else:
        lead.append(f"In {ml}, none of {of} moved more than usual on {measure_words}.")
    big_marked = [m for m in marked_here if any(r[0] == m and abs(r[1]) > band for r in rows)]
    if big_marked:
        lead.append(f"Some of those moves are partly paperwork, not patients. {' '.join(notes)} The areas affected are "
                    f"marked * with an open circle.")
    elif marked_here and first:
        lead.append(f"{' '.join(notes)} The areas affected are marked * with an open circle.")
    left = "; ".join(f"{x['name']} ({why(x['why'], last)})" for x in A["left_out"])
    key = ('<div class="key"><span><i style="background:#D85A30"></i>Worse than usual</span>'
           '<span><i style="background:#1F4A36"></i>Better than usual</span><span><i class="band"></i>A usual month</span>'
           + ('<span><i class="ring"></i>* Recording change (see above)</span>' if marked_here else "") + '</div>')
    fid = f"areas-{k.replace('_', '-')}"
    chart = key + both(lambda: ranked_dots(rows, band, fmt, f"Change by area, {last} to {ml}", bad_up, set(marked_here)))
    notes_ = [usual_month_definition(rel, k, kind)]
    return ('<h3>Where patients live</h3>' + "".join(f'<p class="t">{esc(p)}</p>' for p in lead)
            + figure(f"Change by area, {last} to {ml}", f"{len(rows)} areas. The shaded band is a usual month: "
                     f"{fmt(band).lstrip('+')} either way.", chart,
                     (f"Not shown: {left}. " if left else "") + f"{CAVEAT} Areas are integrated care boards (April 2026 "
                     f"boundaries). Source: NHS England, Referral to Treatment waiting times, {F['month_label']}.",
                     notes_, fid))


def trust_table(lst, cols):
    return ('<table class="mv"><thead><tr><th>Trust</th>' + "".join(f'<th class="n">{esc(c)}</th>' for c, _, _ in cols)
            + "</tr></thead><tbody>" + "".join(
                f'<tr><td>{esc(strip_t(r["name"]))}</td>' + "".join(f'<td class="n">{f(r)}</td>' for _, f, _ in cols) + "</tr>"
                for r in lst) + "</tbody></table>")


def trust_intro(H, first):
    s = ("This counts each hospital trust's own list, whoever the patients are and wherever they live. It's a different "
         "count from the areas above, so the two are never added together.")
    if first:
        s += (f" The shaded band works the same way, using trusts' own changes over the past year. {H['compared']} NHS "
              "acute and specialist trusts are compared: those with at least 10,000 waits that sent figures in both months.")
    return s


def trust_block_list(F):
    H = F["hospitals"]
    last, ml = mon(F["last_month"]), mon(F["month"])
    band = H["wobble_waits_pct"]
    rows = [(r["code"], r["waits_change_pct"], f"{nice_name(r['name'])}: {n0(r['waits_last'])} to {n0(r['waits_now'])} waits "
             f"({sgn(r['waits_change_pct'])}%)") for r in H["all"] if not r["check_first"]]
    up, down = H.get("waits_up", []), H.get("waits_down", [])
    n_out = sum(1 for _, v, _ in rows if abs(v) > band)
    named = {r["code"] for r in H["all"] if not r["check_first"] and abs(r["waits_change_pct"]) > band}
    lead = trust_intro(H, True) + f" {n_out} of {len(rows)} trusts' lists moved more than usual in {ml}."
    if up and down:
        lead += (f" {possessive(strip_t(up[0]['name']))} grew most ({sgn(up[0]['waits_change_pct'])}%); "
                 f"{possessive(strip_t(down[0]['name']))} fell most ({sgn(down[0]['waits_change_pct'])}%).")
    cols = [(last, lambda r: n0(r["waits_last"]), None), (ml, lambda r: n0(r["waits_now"]), None),
            ("Change", lambda r: f'<b style="color:{CLAY if r["waits_change_pct"] > 0 else GOOD}">{sgn(r["waits_change_pct"])}%</b>', None)]
    key = ('<div class="key"><span><i style="background:#D85A30"></i>List grew more than usual</span>'
           '<span><i style="background:#1F4A36"></i>List fell more than usual</span><span><i class="band"></i>A usual month</span></div>')
    return ('<h3>Who treats patients</h3>' + f'<p class="t">{esc(lead)}</p>'
            + figure(f"Every trust: change in its waiting list, {last} to {ml}",
                     f"Each dot is one trust, by % change in its waits. The shaded band is a usual month: {sgn(-band)}% to {sgn(band)}%.",
                     key + both(lambda: swarm(rows, band, lambda v: sgn(v, 1), f"Change in waits at {len(rows)} trusts", named, good_up=False))
                     + (f'<p class="cs" style="margin-top:10px">Biggest moves each way</p>' + trust_table(up + down, cols) if up or down else ""),
                     f"Trusts' own lists, all patients. A list can fall because people are treated, or because it's checked and "
                     f"people who no longer need to wait are removed. Source: NHS England, Referral to Treatment waiting times, "
                     f"{F['month_label']}.", [usual_month_definition(None, None, None, H)], "trusts-waits"))


def trust_block_pct18(F):
    H = F["hospitals"]
    last, ml = mon(F["last_month"]), mon(F["month"])
    band = H["wobble_pct_points"]
    moved = [r for r in H["all"] if not r["check_first"] and abs(r["pct18_change"]) > band]
    rows = [(r["code"], r["pct18_change"], f"{nice_name(r['name'])}: {r['pct18_last']:.1f}% to {r['pct18_now']:.1f}% "
             f"({sgn(r['pct18_change'])} points)") for r in H["all"] if not r["check_first"]]
    up = sorted([r for r in moved if r["pct18_change"] > 0], key=lambda r: -r["pct18_change"])
    down = sorted([r for r in moved if r["pct18_change"] < 0], key=lambda r: r["pct18_change"])
    lead = trust_intro(H, False) + f" {len(moved)} of {len(rows)} trusts moved more than usual on this measure."
    if up:
        lead += f" {possessive(strip_t(up[0]['name']))} share rose most, from {up[0]['pct18_last']:.1f}% to {up[0]['pct18_now']:.1f}%."
    if down:
        lead += f" {possessive(strip_t(down[0]['name']))} fell most, from {down[0]['pct18_last']:.1f}% to {down[0]['pct18_now']:.1f}%."
    cols = [(last, lambda r: f"{r['pct18_last']:.1f}%", None), (ml, lambda r: f"{r['pct18_now']:.1f}%", None),
            ("Change", lambda r: f'<b style="color:{GOOD if r["pct18_change"] > 0 else CLAY}">{sgn(r["pct18_change"])}</b>', None)]
    key = ('<div class="key"><span><i style="background:#1F4A36"></i>Share rose more than usual</span>'
           '<span><i style="background:#D85A30"></i>Share fell more than usual</span><span><i class="band"></i>A usual month</span></div>')
    return ('<h3>Who treats patients</h3>' + f'<p class="t">{esc(lead)}</p>'
            + figure(f"Every trust: change in its share under 18 weeks, {last} to {ml}",
                     f"Each dot is one trust, in percentage points. The shaded band is a usual month: {sgn(-band)} to {sgn(band)} points.",
                     key + both(lambda: swarm(rows, band, lambda v: sgn(v, 1), f"Change in share under 18 weeks at {len(rows)} trusts",
                                              {r["code"] for r in moved}))
                     + (f'<p class="cs" style="margin-top:10px">Trusts that moved more than usual</p>' + trust_table(up + down, cols) if moved else ""),
                     f"Trusts' own lists, all patients. Source: NHS England, Referral to Treatment waiting times, {F['month_label']}.",
                     [usual_month_definition(None, None, None, H)], "trusts-pct-under-18"))


def trust_block_long(F):
    H = F["hospitals"]
    last, ml = mon(F["last_month"]), mon(F["month"])
    o = H["over_52_up"] + H["over_52_down"]
    lead = trust_intro(H, False)
    if not o:
        return '<h3>Who treats patients</h3>' + f'<p class="t">{esc(lead)} No trust\'s year-long waits moved more than usual.</p>'
    big = max(o, key=lambda r: abs(r["over52_change"]))
    lead += (f" The biggest move was at {strip_t(big['name'])}: {n0(big['over52_last'])} to {n0(big['over52_now'])} "
             f"year-long waits.")
    rows = [(strip_t(r["name"]), r["over52_last"], r["over52_now"],
             f"{nice_name(r['name'])}: {n0(r['over52_last'])} in {last}, {n0(r['over52_now'])} in {ml}") for r in o]
    n_more = sum(r["over52_bigger_than_usual"] for r in H["all"])
    return ('<h3>Who treats patients</h3>' + f'<p class="t">{esc(lead)}</p>'
            + figure(f"Year-long waits: the biggest moves by trust, {last} to {ml}",
                     "Grey dot: last month. Arrow: this month.",
                     both(lambda: arrows(rows, "Year-long waits at the trusts that moved most")),
                     f"Up to five biggest rises and falls among the {n_more} trusts with at least 150 year-long waits in either "
                     f"month whose change was bigger than usual ({H['wobble_over52_pct']:.0f}%). {CAVEAT} A fall can also come "
                     f"from checking the list and removing people who no longer need to wait. Source: NHS England, Referral to "
                     f"Treatment waiting times, {F['month_label']}.", [usual_month_definition(None, None, None, H)], "trusts-over-52"))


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
    subs = F["submission_changes"]
    stopped = subs["stopped"]
    diff = L["change"] - L["submitted_only_change"]
    gap = sum(x["waits_in_last_month"] or 0 for x in stopped)
    so = L["submitted_only_change"]
    cav = (f"These figures include NHS England's estimates for the {num(len(F['missing_hospitals']))} trusts that sent no figures. "
           f"Counting only the figures trusts sent, the list {'fell' if so < 0 else 'rose'} by {n0(abs(so))} rather than "
           f"{'rising' if L['change'] > 0 else 'falling'} by {n0(abs(L['change']))}.")
    if stopped and gap and abs(diff - gap) <= 0.02 * gap:
        stopped = sorted(stopped, key=lambda x: -(x["waits_in_last_month"] or 0))
        named = [(f"the {strip_t(x['name'])} trust" if " and " in strip_t(x["name"]) else strip_t(x["name"]))
                 + f" ({n0(x['waits_in_last_month'])} waits in {last})" for x in stopped]
        names = named[0] if len(named) == 1 else ", ".join(named[:-1]) + " and " + named[-1]
        cav += (f" The {n0(abs(diff))} difference is the waits at the trust{'s' if len(stopped) > 1 else ''} that stopped "
                f"sending figures this month: {names}.")
    notes_at = {months[0]: (f"{m2(wv[0])}\n{mabbr(months[0])}", False), months[peak_i]: (f"Peak {m2(wv[peak_i])}\n{mabbr(months[peak_i])}", True)}
    if low_i not in (peak_i, len(wv) - 1):
        notes_at[months[low_i]] = (f"{m2(wv[low_i])}\n{mabbr(months[low_i])}", False)
    notes_at[months[-1]] = (m2(wv[-1]), True)
    lo, hi, ticks = nice_range(wv, zero=True)
    chart = both(lambda: line_chart(months, wv, lo, hi, lambda v: f"{v / 1e6:.0f}m", lambda v: f"{n0(v)} waits", ticks, notes_at,
                                    f"Waiting list, {mabbr(months[0])} to {mabbr(months[-1])}"))
    body = (f'<p class="t">{esc(p1)}</p><p class="t">{esc(p2)}</p><p class="caveat">{esc(cav)}</p>'
            + figure("The waiting list since 2012", f"Waits for hospital treatment in England, {mabbr(months[0])} to "
                     f"{mabbr(months[-1])}, with NHS England's estimates for trusts that sent no figures.", chart,
                     f"Source: NHS England, Referral to Treatment waiting times, {F['month_label']} (RTT Overview Timeseries).",
                     [f"A wait is one person waiting for one treatment. The number of people is NHS England's estimate.",
                      f"The chart starts in April 2012, when the 92% standard was introduced. NHS England's series goes back to "
                      f"August 2007."]
                     + ([f"NHS England marks {', '.join(mabbr(m) for m in F['series']['footnoted_months'])} with an asterisk in "
                         f"its series; the file gives no note for it."] if F["series"].get("footnoted_months") else []),
                     "trend-waits")
            + area_block(F, rel, "waits", "count", True, lambda v: sgn(v, 1, "%"), "the size of their waiting list", first)
            + trust_block_list(F))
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
    cav = ("This counts waits that haven't finished yet. It isn't the share of people treated within 18 weeks, and a "
           "higher share doesn't on its own mean that waits got shorter.")
    met = [m for m, v in zip(months, pv) if v >= 92]
    p2 = f"A year ago it was {P18['year_ago']:.1f}%."
    std = (f"The standard, in NHS England's words: “{STANDARD_QUOTE}”"
           + (f" It was last met in {mon(met[-1])} {met[-1][:4]}." if met else ""))
    notes_at = {months[0]: (f"{pv[0]:.1f}%\n{mabbr(months[0])}", True)}
    if met:
        notes_at[met[-1]] = (f"Last at 92%+\n{mabbr(met[-1])}", True)
    lo_i = min(range(len(pv)), key=lambda i: pv[i])
    notes_at[months[lo_i]] = (f"{pv[lo_i]:.1f}%\n{mabbr(months[lo_i])}", False)
    if hs and hs in months:
        notes_at[hs] = (f"{P18['highest_since_value']:.1f}%\n{mabbr(hs)}", True)
    notes_at[months[-1]] = (f"{pv[-1]:.1f}%", True)
    chart = both(lambda: line_chart(months, pv, 40, 100, lambda v: f"{v:g}%", lambda v: f"{v:.1f}% under 18 weeks",
                                    [40, 60, 80, 100], notes_at, f"Share of waits under 18 weeks, {mabbr(months[0])} to "
                                    f"{mabbr(months[-1])}", ref=(92, "Standard: 92%")))
    body = (f'<p class="t">{esc(p1)}</p><p class="caveat">{esc(cav)}</p><p class="t">{esc(p2)} {esc(std)}</p>'
            + figure("The share of waits under 18 weeks since 2012", f"Waits still open that had lasted 18 weeks or less, "
                     f"England, {mabbr(months[0])} to {mabbr(months[-1])}. The dashed line is the 92% standard. The axis "
                     f"starts at 40%.", chart,
                     f"NHS England's figure from the waits trusts reported. Source: NHS England, Referral to Treatment waiting "
                     f"times, {F['month_label']}; the standard: {STANDARD_SOURCE}.",
                     [f"Including NHS England's estimates for trusts that sent no figures, it was {P18['now_est']:.2f}% in {ml} "
                      f"and {P18['last_est']:.2f}% in {last}."], "trend-pct-under-18")
            + area_block(F, rel, "pct_under_18", "share", False, lambda v: sgn(v, 1, " pts"), "the share of waits under 18 weeks", first)
            + trust_block_pct18(F))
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
    p2 = ""
    if up52 and yoy < 0 and streak >= 2:
        low = O["series_run"][start]
        frac = (O["now"] - low) / (O["year_ago"] - low) if O["year_ago"] > low else 0
        p2 = (f"So how can it still be {abs(yoy):.0f}% lower than a year ago? Because it fell a long way first: from "
              f"{about(O['year_ago'], -2)} in {F['year_ago_label']} to {about(low, -2)} in {mon(start)} {start[:4]}. The "
              f"{WORDS.get(streak, streak)} rises since have added back {fraction_words(frac)} of that fall.")
    else:
        p2 = f"That's {abs(yoy):.0f}% {'lower' if yoy < 0 else 'higher'} than a year ago."
    peak_i = max(range(len(ov)), key=lambda i: ov[i])
    notes_at = {months[peak_i]: (f"Peak {about(ov[peak_i], -2)}\n{mabbr(months[peak_i])}", True)}
    if F["year_ago"] in months:
        notes_at[F["year_ago"]] = (f"{about(O['year_ago'], -2)}\n{mabbr(F['year_ago'])}", True)
    if start in months and start != months[-1]:
        notes_at[start] = (f"{about(O['series_run'][start], -2)}\n{mabbr(start)}", False)
    notes_at[months[-1]] = (about(ov[-1], -2), True)
    lo, hi, ticks = nice_range(ov, zero=True)
    chart = both(lambda: line_chart(months, ov, lo, hi, lambda v: f"{v / 1000:.0f}k", lambda v: f"{n0(v)} waits over a year",
                                    ticks, notes_at, f"Waits over a year, {mabbr(months[0])} to {mabbr(months[-1])}"))
    body = (f'<p class="t">{esc(p1)}</p><p class="t">{esc(p2)}</p>'
            + figure("Waits over a year since 2012", f"Waits still open that had lasted more than 52 weeks, England, "
                     f"{mabbr(months[0])} to {mabbr(months[-1])}, with NHS England's estimates for trusts that sent no figures.",
                     chart, f"Source: NHS England, Referral to Treatment waiting times, {F['month_label']} (RTT Overview Timeseries).",
                     [f"From the figures trusts sent alone, it went {O['direction_submitted_only']} "
                      + (f"{WORDS.get(O['streak_submitted_only'], O['streak_submitted_only'])} months running"
                         if O["streak_submitted_only"] >= 2 else "this month") + f", to {n0(O['submitted_only_now'])}."],
                     "trend-over-52")
            + area_block(F, rel, "over_52", "count", True, lambda v: sgn(v, 0, "%"), "year-long waits", first)
            + trust_block_long(F))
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
    rows = "".join(f"<li>{esc(strip_t(h['name']))}, last sent figures for {esc(mabbr(h['last_sent']))}</li>" for h in miss)
    return (f'<div class="dnote"><p>Based on NHS England\'s referral to treatment figures: waits for planned hospital care '
            f'in England. {num(len(miss)).capitalize()} hospital trusts sent no figures for {esc(ml)}, so England\'s totals include NHS '
            f'England\'s estimates for them.</p>'
            f'<details class="notes" data-n="data-note"><summary>Which trusts, and how that\'s handled</summary>'
            f'<ul>{rows}</ul><p>NHS England estimates each missing trust from the last figures it sent, and adds those '
            f'estimates to England\'s totals. We use those totals for England. We don\'t compare these trusts, and we don\'t '
            f'show an area when trusts that sent nothing hold more than 2% of its waits: '
            f'{esc(", ".join(no_fig))}.</p></details></div>')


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


def page(F, rel, month, draft, words=None, pdf_link=True, for_pdf=False):
    """words: the approved words for this month (out/monthly-release/<month>/words.json): sections (order), h_list,
    h_pct18, h_long, takeaway. Missing ones fall back to plain wording that follows the data's direction."""
    words = words or {}
    order = [k for k in (words.get("sections") or ["list", "pct18", "long"]) if k in ("list", "pct18", "long")]
    if "pct18" in order and "pct18" not in F:
        order.remove("pct18")
    y, mo, d = rel["meta"]["publication_date"].split("-")
    label = F["month_label"]
    title = f"{label} waiting times"
    dateline = (f"NHS England figures for {label}, published {int(d)} {calendar.month_name[int(mo)]} {y}. "
                f"Compared with {mon(F['last_month'])}.")
    makers = {"list": section_list, "pct18": section_pct18, "long": section_long}
    sections = "".join(makers[k](F, rel, words, i == 0) for i, k in enumerate(order))
    banner = '<p class="draft"><b>Draft.</b> Built for review on a branch. Not published.</p>' if draft else ""
    if for_pdf:
        share_end = share_bar = script = ""
        source = f'<p>From thewaitingtimes.co.uk/monthly-release, the report for {esc(label)}. Charts are interactive on the page.</p>'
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
  <footer class="foot" style="margin-top:32px">{source}<p>NHS England's figures, analysis by The Waiting Times. {esc(OGL)}</p><p>Independent. Not affiliated with or endorsed by the NHS.</p></footer>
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
    ap.add_argument("--out", required=True, help="site root to write monthly-release/ into")
    ap.add_argument("--draft", action="store_true")
    ap.add_argument("--no-pdf", action="store_true", help="skip the PDF (and its download button)")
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
    (dest / "index.html").write_text(page(F, rel, a.month, a.draft, words, pdf_link=not a.no_pdf))
    print(f"wrote {dest / 'index.html'}")
    if not a.no_pdf:
        pdf = make_pdf(page(F, rel, a.month, a.draft, words, for_pdf=True), dest / pdf_name(a.month))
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
