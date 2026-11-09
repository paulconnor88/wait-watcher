"""The monthly release pages, for web/build.py.

    /releases/<yyyy-mm>/    one page per NHS England monthly publication
    /latest/                redirects (302, query string kept) to the newest release page

Each page is generated from one file, data/releases/<yyyy-mm>.json (kitchen/release.py), and nothing else: every
number on the page is read from it, and what the page's scripts need (the four numbers for each area, the movers for
each measure) is cut from it and embedded. Nothing is typed by hand except words, and the words are all here.

One question, one number, one verdict, one thread: the layout follows "Layer 3 - September release page" (design
mockups, 9 November 2026), on the design tokens in BRIEF.md.

Published pages don't change. A page is generated once, into web/releases/<yyyy-mm>/ with a frozen copy of its
release file and its sharing image beside it (all committed), and the build only copies that folder into dist. To
regenerate a page that hasn't been published yet, delete its folder or run
    RELEASE_REBUILD=2026-08 python3 web/build.py
"""
import datetime
import html
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

WEB = Path(__file__).resolve().parent
P = WEB.parent
SRC = P / "data/releases"
FROZEN = WEB / "releases"
esc = html.escape

# ---------------------------------------------------------------- words

CARD = {   # the four cards: label, the noun phrase for sentences, the standard (if any)
    "waits_headline": {"label": "Waiting list", "noun": "waits for hospital treatment", "mom": "the waiting list"},
    "pct_under_18": {"label": "Under 18 weeks", "standard": "Standard 92%", "mom": "the share of waits under 18 weeks",
                     "share_sentence": "{v}% of waits were under 18 weeks in {month}, {dir} {x} points on a year "
                                       "earlier. The standard is 92%."},
    "over_52": {"label": "Waits over a year", "noun": "waits of more than a year", "mom": "waits of more than a year"},
    "tests_pct_over_6": {"label": "Tests over six weeks", "standard": "Standard under 1%",
                         "mom": "the share of waits for a test past six weeks",
                         "share_sentence": "{v}% of waits for a test had passed six weeks in {month}, {dir} {x} points "
                                           "on a year earlier. The standard is under 1%."},
}
PILLS = [("over_52", "Waits over a year"), ("pct_under_18", "Under 18 weeks"), ("median_waiting", "Typical wait"),
         ("median_treated", "Typical wait, treated"), ("tests_pct_over_6", "Tests over six weeks"),
         ("waits", "Waiting list")]
AREA_FOUR = [("waits", "Waiting list", "count"), ("pct_under_18", "Under 18 weeks", "share"),
             ("over_52", "Waits over a year", "count"), ("tests_pct_over_6", "Tests over six weeks", "share")]
CAVEAT = "A place can look worse because it's treating its longest waiters first."   # Paul's wording, BRIEF.md item 7
CREDIT = "Source NHS England, analysis by The Waiting Times"
ONE_PERSON = "These are typical waits for groups of patients. They are not a prediction of any one person's wait."
FOOT = ("These are NHS England's figures with analysis by The Waiting Times. Waits, not people. Where you live doesn't "
        "cause your wait; waits differ from place to place.")
OGL = "Contains public sector information licensed under the Open Government Licence v3.0."


# ---------------------------------------------------------------- formatting

def n0(v):
    return f"{v:,.0f}"


def f1(v):
    return f"{v:.1f}"


def millions(v):
    return f"{v / 1e6:.2f}m"


def month_name(m):
    return datetime.date(int(m[:4]), int(m[5:]), 1).strftime("%B")


def month_label(m):
    return datetime.date(int(m[:4]), int(m[5:]), 1).strftime("%B %Y")


def short_month(m):
    """"2025-08" -> "Aug 2025" (cards are narrow on a phone)."""
    return datetime.date(int(m[:4]), int(m[5:]), 1).strftime("%b %Y")


def uk_zone(t):
    """UK time: BST from the last Sunday in March to the last Sunday in October (01:00 UTC)."""
    y = t.year
    last_sun = lambda m: max(datetime.date(y, m, d) for d in range(25, 32) if datetime.date(y, m, d).weekday() == 6)
    start = datetime.datetime.combine(last_sun(3), datetime.time(1), datetime.timezone.utc)
    end = datetime.datetime.combine(last_sun(10), datetime.time(1), datetime.timezone.utc)
    return datetime.timezone(datetime.timedelta(hours=1 if start <= t.astimezone(datetime.timezone.utc) < end else 0))


def when(ts):
    """An ISO timestamp -> "12 November 2026 at 9.30am" (UK time, as NHS England writes it)."""
    t = datetime.datetime.fromisoformat(ts.replace("Z", "+00:00"))
    if t.utcoffset() is not None:
        t = t.astimezone(uk_zone(t))
    hour = t.strftime("%I").lstrip("0") or "12"
    return f"{t.day} {t.strftime('%B %Y')} at {hour}.{t.strftime('%M')}{t.strftime('%p').lower()}"


def card_value(k, v):
    return millions(v) if k == "waits_headline" else f"{f1(v)}%" if k in ("pct_under_18", "tests_pct_over_6") else n0(v)


# ---------------------------------------------------------------- the three sentences

def year_sentence(y, month):
    k = y["measure"]
    if y["kind"] == "count":
        value = f"{y['now'] / 1e6:.2f} million" if k == "waits_headline" else n0(y["now"])
        word = "fewer" if y["change"] < 0 else "more"
        return (f"There were {value} {CARD[k]['noun']} in {month}, {f1(abs(y['relative_change_pct']))}% {word} than a "
                "year earlier.")
    return CARD[k]["share_sentence"].format(v=f1(y["now"]), month=month, dir="down" if y["change"] < 0 else "up",
                                            x=f1(abs(y["change"])))


def three_sentences(h, meta):
    """The three sentences, from the release file's headlines block (which chose the measures by rule)."""
    month, last = meta["data_month_label"], meta["last_month_label"]
    yoy = {y["measure"]: y for y in h["year_on_year"]}
    out = [year_sentence(yoy[h["sentence_1"]], month), year_sentence(yoy[h["sentence_2"]], month)]
    if h["little_changed"] or not h["sentence_3"]:
        out.append(f"Little changed between {last} and {month}.")
    else:
        m = {x["measure"]: x for x in h["month_on_month"]}[h["sentence_3"]]
        verb = "rose" if m["change"] > 0 else "fell"
        if m["kind"] == "count":
            x = (f"{abs(m['change']) / 1e6:.2f} million" if m["measure"] == "waits_headline" else n0(abs(m["change"])))
            x += f" ({f1(abs(m['percent_change']))}%)"
        else:
            x = f"{f1(abs(m['change_points']))} points"
        out.append(f"Compared with {last}, {CARD[m['measure']]['mom']} {verb} by {x}.")
    return out


# ---------------------------------------------------------------- pieces

def sparkline(values, months, label):
    """A 24-month trend: one ink line, the latest point in clay. Scaled to its own range (the note says so)."""
    pts = [(i, v) for i, v in enumerate(values) if v is not None]
    lo, hi = min(v for _, v in pts), max(v for _, v in pts)
    span = (hi - lo) or 1
    W, H, pad = 120, 36, 3
    xy = [(pad + i * (W - 2 * pad) / (len(values) - 1), pad + (hi - v) * (H - 2 * pad) / span) for i, v in pts]
    path = " ".join(f"{'M' if j == 0 else 'L'}{x:.1f},{y:.1f}" for j, (x, y) in enumerate(xy))
    lx, ly = xy[-1]
    return (f'<svg class="spark" viewBox="0 0 {W} {H}" preserveAspectRatio="none" role="img" aria-label="{esc(label)}">'
            f'<path d="{path}" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round" '
            f'vector-effect="non-scaling-stroke"/></svg><svg class="spark dotl" viewBox="0 0 {W} {H}" '
            f'preserveAspectRatio="none" aria-hidden="true"><circle cx="{lx:.1f}" cy="{ly:.1f}" r="3" class="dot"/></svg>'
            f'<span class="spk">{esc(short_month(months[0]))} to {esc(short_month(months[-1]))}</span>')


def cards_html(d):
    meta, s = d["meta"], d["series"]
    last, ago = meta["last_month"], meta["year_ago"]
    idx = {m: i for i, m in enumerate(s["months"])}
    out = []
    for k in ("waits_headline", "pct_under_18", "over_52", "tests_pct_over_6"):
        vals = s["england"][k]
        now, prev, then = vals[-1], vals[idx[last]], vals[idx[ago]]
        sub = f"{month_name(last)} {card_value(k, prev)} · "
        sub += CARD[k]["standard"] if "standard" in CARD[k] else f"{short_month(ago)} {card_value(k, then)}"
        trend = (f"{CARD[k]['label']}, 24 months: {card_value(k, vals[0])} in {month_label(s['months'][0])}, "
                 f"{card_value(k, now)} in {month_label(s['months'][-1])}")
        out.append(f'<section class="card num"><h3>{esc(CARD[k]["label"])}</h3>'
                   f'<p class="big">{esc(card_value(k, now))}</p><p class="sub">{esc(sub)}</p>'
                   f'<div class="trend">{sparkline(vals, s["months"], trend)}</div></section>')
    e = d["england"]
    headline = e["waits_headline"]["now"]["value"]
    k_missing = len(d["missing"]["hospitals"])
    note = (f'<p class="note"><b>Waiting list.</b> NHS England\'s {headline / 1e6:.2f} million includes its estimates for '
            f'{k_missing} hospital{"s" if k_missing != 1 else ""} that sent no figures. Counting only the figures '
            f'hospitals sent, it was {n0(e["waits"]["now"]["value"])} waits: that is the total we check against NHS '
            'England below. The other three cards count only the figures hospitals sent. Each trend line is scaled to '
            'its own range.</p>')
    return f'<div class="grid">{"".join(out)}</div>{note}'


def treatment_plain(name):
    """NHS England's treatment function name, as the kitchen shortens it: "Rheumatology Service" -> "rheumatology"."""
    n = re.sub(r"\s+Services?$", "", name).strip()
    return n if n.startswith("Ear") else n.lower()


def gap_html(d):
    g = d["gap"]["widest"]
    if not g:
        return ('<section class="card gap"><p class="eyebrow clay">The gap this month</p>'
                '<p class="gh">No two neighbouring areas could be compared this month.</p></section>')
    a, b = g["longer"], g["shorter"]
    slug = next(x["slug"] for x in d["areas"] if x["code"] == a["code"])
    return (f'<section class="card gap" aria-labelledby="gapH"><p class="eyebrow clay" id="gapH">The gap this month</p>'
            f'<p class="gh">Same type of treatment. {f1(a["median_waiting"])} weeks in {esc(a["name"])}. '
            f'{f1(b["median_waiting"])} weeks in {esc(b["name"])}, next door.</p>'
            f'<p class="muted">The widest gap between neighbouring areas for {esc(treatment_plain(g["treatment"]))}, '
            'typical wait for waits still on the list. Areas with small numbers or missing hospitals aren\'t compared.</p>'
            f'<a class="go" href="/postcode-lottery/{esc(slug)}">See both areas side by side</a></section>')


def area_data(d):
    """The four numbers for each area, this month and last, and the usual monthly change for each (the verdict)."""
    rows = {}
    for a in d["areas"]:
        rows[a["code"]] = {"n": a["name"], "s": a["slug"],
                           "m": {k: [a["measures"][k]["now"]["value"], a["measures"][k]["last_month"]["value"],
                                     a["measures"][k]["now"]["status"]] for k, _, _ in AREA_FOUR}}
    usual = {k: d["measures"][k]["usual_monthly_change_in_an_area"]["value"] for k, _, _ in AREA_FOUR}
    return {"areas": rows, "usual": usual, "last": month_name(d["meta"]["last_month"]),
            "four": [[k, label, kind] for k, label, kind in AREA_FOUR]}


def movers_data(d):
    out = {}
    for k, _ in PILLS:
        c = d["changes"][k]
        f = c["rank_by"]
        out[k] = {"up": [[x["name"], x[f]] for x in c["up"]], "down": [[x["name"], x[f]] for x in c["down"]], "by": f,
                  "left": [x["name"] for x in c["left_out"]]}
    return out


def moved_html(d):
    pills = "".join(f'<button type="button" class="pill{" on" if i == 0 else ""}" data-k="{k}" aria-pressed='
                    f'"{"true" if i == 0 else "false"}">{esc(label)}</button>' for i, (k, label) in enumerate(PILLS))
    last = month_name(d["meta"]["last_month"])
    return (f'<section class="card" aria-labelledby="mvH"><h2 id="mvH">Where it moved most</h2>'
            f'<div class="pills" role="group" aria-label="Measure">{pills}</div>'
            f'<div id="mvOut" aria-live="polite" data-last="{esc(last)}"><noscript><p class="small">Switching measures '
            'needs JavaScript. Every figure is in the <a href="release.json">release file</a>.</p></noscript></div>'
            f'<p class="muted small">Only changes bigger than a normal month\'s wobble are listed. {esc(CAVEAT)} '
            '<span id="mvLeft"></span></p><details class="left"><summary>Areas not ranked</summary>'
            '<p class="small" id="mvLeftList"></p></details></section>')


def nice_name(n):
    return " ".join(w if w == "NHS" else w.lower() if i and w.lower() in ("and", "of", "the") else w.capitalize()
                    for i, w in enumerate(n.split()))


def checked_html(d, links):
    rec, miss, meta = d["reconciliation"], d["missing"], d["meta"]
    k = len(miss["hospitals"])
    hosp = "".join(f'<li>{esc(nice_name(h["name"]))}</li>' for h in miss["hospitals"])
    by_area = "".join(f'<li>{esc(a["name"])}: {f1(a["pct_waits_at_missing_hospitals"])}% of its waits'
                      + ("; no hospital figure" if a["no_hospital_figure"] else "") + "</li>" for a in miss["areas"])
    titles = {"rtt": "Referral to Treatment waiting times, Full CSV data file",
              "dm01": "Diagnostic waiting times and activity (DM01), full extract",
              "missing trusts": "Referral to Treatment waiting times, Missing data adjustments",
              "area boundaries": "Integrated Care Boards (April 2026) Boundaries EN BSC"}
    pub = {"area boundaries": "Office for National Statistics"}
    src = "".join(f'<li>{esc(pub.get(s["role"], "NHS England"))}, <a href="{esc(s["url"])}">{esc(titles[s["role"]])}, '
                  f'{esc(month_label(s["month"]))}</a></li>' for s in meta["sources"] if s.get("url"))
    files = "".join(f'<li><code>{esc(s["file"])}</code><br>SHA-256 <code>{s["sha256"]}</code></li>'
                    for s in meta["sources"] + rec["published_files"])
    matched = sum(c["status"] == "PASS" for c in rec["checks"])
    return (f'<section class="card" aria-labelledby="ckH"><h2 id="ckH">Checked against NHS England</h2>'
            f'<p>{matched} of {len(rec["checks"])} totals match NHS England\'s published figures. {k} hospital'
            f'{"s" if k != 1 else ""} sent no figures this month; NHS England estimated them.</p>'
            f'<details class="how" id="method"><summary>How we made this page, sources and corrections</summary>'
            f'<p><b>Hospitals that sent no figures</b></p><ul>{hosp}</ul>'
            f'<p><b>Where they held waits.</b> An area has no hospital figure where they held more than '
            f'{meta["thresholds"]["gap_limit_pct"]:g}% of its waits.</p><ul>{by_area}</ul>'
            f'<p><b>Small numbers.</b> An area\'s figure isn\'t ranked when it rests on fewer than '
            f'{n0(meta["thresholds"]["min_waits"])} waits ({meta["thresholds"]["min_treated"]} for waits that ended in '
            f'treatment), or a count under {meta["thresholds"]["min_rank_count"]}.</p>'
            f'<p><b>Sources</b></p><ul>{src}</ul><p>{esc(OGL)}</p>'
            f'<p><a href="{esc(links["github"])}/blob/main/docs/RELEASE-METHOD.md">How we made this page</a> · '
            f'<a href="{esc(links["corrections"])}">Corrections log</a> · <a href="release.json">The release file</a></p>'
            f'<details><summary>Files and checksums</summary><ul class="files">{files}</ul>'
            f'<p class="small">Built by <code>{esc(meta["script"])}</code> at commit '
            f'<code>{esc(meta["kitchen_commit"][:7])}</code>.</p></details></details></section>')


def next_html(d, links):
    n = d["meta"]["next_release"]
    name = month_name(n["data_month"])
    if n.get("release_timestamp"):
        line = f"{name}'s figures are due on {when(n['release_timestamp'])}. Get the three sentences the day they land."
    else:
        line = f"NHS England hasn't announced when {name}'s figures are due yet. Get the three sentences the day they land."
    return (f'<section class="card" aria-labelledby="nxH"><h2 id="nxH">Next release</h2><p>{esc(line)}</p>'
            f'<a class="btn ghost wide" href="{esc(links["substack_subscribe"])}" data-f="substack">Get it by email</a>'
            '</section>')


# ---------------------------------------------------------------- the page

CSS = """
:root{--bg:#F7F1E6;--cd:#FFFDF8;--bd:#E3D9C6;--in:#CFC4AE;--tx:#1E1B16;--mu:#5B554B;--gr:#2F6B4F;--grh:#1F4A36;
--cl:#B5542E;--clt:#8A3E1F;--cltint:#F3E4DC;--np:#EEF0E8}
*{box-sizing:border-box}
body{background:var(--bg);color:var(--tx);font-family:Figtree,system-ui,-apple-system,"Segoe UI",sans-serif;margin:0;
-webkit-text-size-adjust:100%}
.rel{max-width:560px;margin:0 auto;padding:28px 20px 48px}
.rel .eyebrow{font-weight:600;font-size:14px;line-height:1.3;letter-spacing:.06em;text-transform:uppercase;color:var(--mu);margin:0 0 8px}
.rel .eyebrow.clay{color:var(--clt)}
.rel h1{font-weight:700;font-size:32px;line-height:1.15;letter-spacing:-.01em;margin:0 0 10px}
.rel .pub{color:var(--mu);font-size:15px;line-height:1.45;margin:0 0 20px}
.card{background:var(--cd);border:1.5px solid var(--bd);border-radius:14px;padding:20px;margin:0 0 16px}
.card h2{font-weight:700;font-size:20px;line-height:1.3;margin:0 0 12px}
.card p{margin:0 0 10px;line-height:1.5}
.sent #sent p{font-size:17px}
.qrow{display:flex;justify-content:space-between;align-items:center;gap:12px;border-top:1px solid var(--bd);padding-top:12px;margin-top:6px}
.qrow span{color:var(--mu);font-size:14px}
.btn{display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:0 18px;border-radius:12px;font-family:inherit;
font-weight:600;font-size:16px;border:1.5px solid var(--gr);background:var(--gr);color:#fff;text-decoration:none;cursor:pointer}
.btn:hover{background:var(--grh);border-color:var(--grh)}.btn.ghost{background:transparent;color:var(--gr)}
.btn.ghost:hover{background:var(--np)}.btn.pillb{border-radius:999px}.btn.wide{width:100%}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.num{padding:14px;margin:0;display:flex;flex-direction:column}.num h3{font-weight:500;font-size:14px;line-height:1.3;color:var(--mu);margin:0 0 4px}
.num .big{font-weight:700;font-size:28px;line-height:1.1;letter-spacing:-.01em;margin:0 0 6px}.num .sub{font-size:13px;color:var(--mu);margin:0 0 8px;line-height:1.4}
.trend{margin-top:auto;position:relative}.spark{width:100%;height:36px;display:block;color:var(--tx)}
.spark.dotl{position:absolute;top:0;left:0}.spark .dot{fill:var(--cl)}
.spk{display:block;font-size:11px;color:var(--mu);text-align:center;margin-top:2px}
.note{font-size:14px;color:var(--mu);margin:12px 2px 16px;line-height:1.5}
.gap{border-color:var(--cl)}.gh{font-weight:700;font-size:22px;line-height:1.3}
.muted{color:var(--mu)}.small{font-size:14px}
a.go{display:inline-flex;align-items:center;min-height:44px;color:var(--gr);font-weight:600;text-decoration:none}
a.go:hover{text-decoration:underline}
.lrow{display:flex;gap:10px}.lrow input{flex:1;min-width:0;min-height:48px;border:1.5px solid var(--in);border-radius:10px;
background:#fff;padding:0 14px;font-family:inherit;font-size:17px;color:var(--tx);text-transform:uppercase}.lrow input::placeholder{text-transform:none}
.four{list-style:none;padding:0;margin:6px 0 0}.four li{padding:10px 0;border-top:1px solid var(--bd)}
.four .t{display:flex;justify-content:space-between;gap:10px;font-size:15px}.four b{font-size:17px}
.verdict{display:inline-block;margin-top:6px;padding:4px 12px;border-radius:999px;background:var(--np);font-size:14px}
.pills{display:flex;gap:8px;overflow-x:auto;padding:2px 2px 10px;margin:0 0 6px;scrollbar-width:thin}
.pill{flex:none;min-height:44px;padding:0 16px;border-radius:999px;border:1.5px solid var(--in);background:var(--cd);
font-family:inherit;font-weight:600;font-size:15px;color:var(--tx);cursor:pointer}.pill.on{background:var(--gr);border-color:var(--gr);color:#fff}
.mv h4{font-weight:600;font-size:16px;margin:10px 0 4px}.mv h4.up{color:var(--clt)}.mv h4.down{color:var(--gr)}
.mv ol{list-style:none;padding:0;margin:0 0 8px}.mv li{display:flex;justify-content:space-between;gap:10px;padding:5px 0;font-size:16px}
.mv li b{white-space:nowrap}
details summary{cursor:pointer;min-height:44px;display:flex;align-items:center;color:var(--gr);font-weight:600}
details.left summary{font-size:14px}
.how ul{padding-left:18px}.files code{font-size:12px;word-break:break-all}
.two{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:0 0 16px}
.foot{font-size:14px;color:var(--mu);line-height:1.55;margin:8px 2px 0}.foot p{margin:0 0 10px}
.toast{position:fixed;left:50%;bottom:calc(20px + env(safe-area-inset-bottom,0px));transform:translateX(-50%);background:var(--tx);
color:var(--bg);padding:10px 16px;border-radius:999px;font-size:14px;opacity:0;pointer-events:none;transition:opacity .2s}
.toast.on{opacity:1}.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
.skip{position:absolute;left:-999px}.skip:focus{left:8px;top:8px;background:#fff;padding:8px}
a{color:var(--gr)}:focus-visible{outline:3px solid var(--cl);outline-offset:2px}
@media (min-width:700px){.rel{padding-top:44px}.rel h1{font-size:40px}.num .big{font-size:34px}}
@media (prefers-reduced-motion:reduce){.toast{transition:none}}
"""

JS = r"""(function(){"use strict";
var $=function(i){return document.getElementById(i)},AREA=JSON.parse($("areaData").textContent),MV=JSON.parse($("mvData").textContent);
function emit(t,x){if(window.TWT)window.TWT.emit(t,x||{})}
function n0(v){return Math.round(v).toLocaleString("en-GB")}function f1(v){return(Math.round(v*10)/10).toFixed(1)}
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}
function toast(t){var e=$("toast");e.textContent=t;e.classList.add("on");setTimeout(function(){e.classList.remove("on")},2000)}
function copy(text,what){function ok(){toast("Copied");emit("copy",{action:what})}
if(navigator.clipboard)navigator.clipboard.writeText(text).then(ok,function(){prompt("Copy this",text)});else prompt("Copy this",text)}
$("cpS").addEventListener("click",function(){var s=[].map.call(document.querySelectorAll("#sent p"),function(p){return p.textContent});copy(s.join(" ")+" "+$("cpS").dataset.credit+".","sentences")});
$("cpL").addEventListener("click",function(){var q=new URLSearchParams(location.search);q.set("via","share");copy(location.origin+location.pathname+"?"+q.toString(),"link")});
function fmt(by,v){var s=v>0?"+":v<0?"-":"";v=Math.abs(v);return by==="percent_change"?s+f1(v)+"%":by==="change_points"?s+f1(v)+" points":s+f1(v)+" weeks"}
function showMv(k,track){var m=MV[k],last=$("mvOut").dataset.last,h="";
[].forEach.call(document.querySelectorAll(".pill"),function(b){var on=b.dataset.k===k;b.classList.toggle("on",on);b.setAttribute("aria-pressed",on)});
if(!m.up.length&&!m.down.length)h='<p class="mv"><b>Little changed this month.</b></p>';
else{h='<div class="mv">';if(m.up.length)h+='<h4 class="up">Rose most since '+esc(last)+'</h4><ol>'+m.up.map(function(r){return"<li><span>"+esc(r[0])+"</span><b>"+fmt(m.by,r[1])+"</b></li>"}).join("")+"</ol>";
if(m.down.length)h+='<h4 class="down">Fell most since '+esc(last)+'</h4><ol>'+m.down.map(function(r){return"<li><span>"+esc(r[0])+"</span><b>"+fmt(m.by,r[1])+"</b></li>"}).join("")+"</ol>";h+="</div>"}
$("mvOut").innerHTML=h;var n=m.left.length;$("mvLeft").textContent=n?n+" area"+(n>1?"s":"")+" aren't ranked: hospitals there sent no figures, or the numbers are small.":"";
$("mvLeftList").textContent=m.left.join(", ");document.querySelector("details.left").hidden=!n;
if(track){var q=new URLSearchParams(location.search);q.set("measure",k);q.delete("via");history.replaceState(null,"",location.pathname+"?"+q.toString());emit("switch",{control:"moved",value:k})}}
[].forEach.call(document.querySelectorAll(".pill"),function(b){b.addEventListener("click",function(){showMv(b.dataset.k,true)})});
var start=new URLSearchParams(location.search).get("measure");showMv(MV[start]?start:document.querySelector(".pill").dataset.k,false);
var FULL=/^[A-Z]{1,2}\d[A-Z\d]?\d[A-Z]{2}$/;
function verdict(k,kind,now,before){if(now==null||before==null)return"No comparison with "+AREA.last;var u=AREA.usual[k];
var c=kind==="count"?(now-before)/before*100:now-before,unit=kind==="count"?"%":" points";
if(Math.abs(c)<=u)return"About the same as "+AREA.last;return(c>0?"Up ":"Down ")+f1(Math.abs(c))+unit+" on "+AREA.last}
function showArea(code){var a=AREA.areas[code];if(!a)return;var h='<p style="margin-top:14px"><b>'+esc(a.n)+'</b></p><ul class="four">';
AREA.four.forEach(function(f){var v=a.m[f[0]],now=v[0],st=v[2];var shown=now==null?"No figure":f[2]==="count"?n0(now):f1(now)+"%";
h+='<li><div class="t"><span>'+esc(f[1])+'</span><b>'+shown+'</b></div><span class="verdict">'+(now==null?esc(st.replace(/^no data: /,"")):esc(verdict(f[0],f[2],now,v[1]))+(st==="small"?", small numbers":""))+'</span></li>'});
h+='</ul><a class="go" href="/postcode-lottery/'+a.s+'">'+esc(a.n)+' in full</a>';$("pcOut").innerHTML=h}
async function lookup(){var raw=$("pc").value.trim().toUpperCase().replace(/\s+/g,""),msg=function(t){$("pcOut").innerHTML='<p class="small" style="margin-top:12px">'+t+'</p>'},result;
if(!raw)return msg("Type a postcode.");if(!FULL.test(raw))result="not-recognised";else{$("go").disabled=true;
try{var r=await fetch("/.netlify/functions/postcode",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({postcode:raw}),signal:AbortSignal.timeout(5000)});
var a=r.ok?await r.json():{result:"service-down"};result=a.result==="found"&&!AREA.areas[a.ons]?"service-down":a.result;if(result==="found"){emit("lookup",{result:result});showArea(a.ons);return}}
catch(e){result="service-down"}finally{$("go").disabled=false}}emit("lookup",{result:result});
if(result==="outside-england")return msg("This covers England only. Health data for Scotland, Wales and Northern Ireland is published separately.");
if(result==="not-recognised")return msg("We couldn't find that postcode. Check it, or see <a href=\"/postcode-lottery/\">every area</a>.");
msg("We can't look up postcodes just now. <a href=\"/postcode-lottery/\">Choose your area from the list</a>.")}
$("go").addEventListener("click",lookup);$("pc").addEventListener("keydown",function(e){if(e.key==="Enter")lookup()});
window.__showArea=showArea;})();"""


def page(d, fonts, links, base_url):
    meta = d["meta"]
    month = meta["data_month"]
    url = f"{base_url.rstrip('/')}/releases/{month}/"
    pub = datetime.date.fromisoformat(meta["publication_date"])
    pub_line = f"Published by NHS England on {pub.day} {pub.strftime('%B %Y')}"
    if meta.get("publication_time"):
        pub_line = f"Published by NHS England on {when(meta['publication_time'])}"
    sentences = three_sentences(d["headlines"], meta)
    title = f"{month_name(month)}'s waiting times"
    desc = " ".join(sentences[:2])
    data_area = json.dumps(area_data(d), separators=(",", ":")).replace("</", "<\\/")
    data_mv = json.dumps(movers_data(d), separators=(",", ":")).replace("</", "<\\/")
    image = f"{base_url.rstrip('/')}/releases/{month}/share.png"
    css = re.sub(r"\s*\n\s*", "", CSS)
    return f"""<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)} ({esc(meta['data_month_label'])}) | The Waiting Times</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(url)}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="The Waiting Times">
<meta property="og:title" content="{esc(title)}: {esc(meta['data_month_label'])}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(url)}">
<meta property="og:image" content="{esc(image)}">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(title)}, {esc(meta['data_month_label'])}: the four headline numbers.">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#F7F1E6">
{fonts}
<style>{css}</style>
<link rel="icon" href="/assets/mark.svg" type="image/svg+xml">
<script src="/assets/track.js" defer></script>
</head>
<body data-page="release" data-area="none" data-release="{month}" data-post-tags="">
<a class="skip" href="#main">Skip to content</a>
<div class="rel">
  <p class="eyebrow">The Waiting Times · Monthly release</p>
  <h1>{esc(title)}</h1>
  <p class="pub">{esc(pub_line)}. Checked by The Waiting Times on {esc(when(meta['checked_at']))}. Figures for {esc(meta['data_month_label'])}.</p>
  <main id="main">
    <section class="card sent" aria-labelledby="snH"><h2 id="snH">What changed, in three sentences</h2>
      <div id="sent">{''.join(f'<p>{esc(s)}</p>' for s in sentences)}</div>
      <div class="qrow"><span>Quote these, credited to The Waiting Times</span><button type="button" class="btn ghost pillb" id="cpS" data-credit="{esc(CREDIT)}">Copy</button></div>
    </section>
    {cards_html(d)}
    {gap_html(d)}
    <section class="card" aria-labelledby="pcH"><h2 id="pcH">What changed where you live</h2>
      <label class="vh" for="pc">Postcode</label>
      <div class="lrow"><input id="pc" autocomplete="postal-code" placeholder="Postcode" maxlength="9" spellcheck="false"><button type="button" class="btn" id="go">Show</button></div>
      <p class="muted small" style="margin:10px 0 0">Your area's four numbers, this month against last month, with a plain verdict for each. We don't store your postcode.</p>
      <div id="pcOut" aria-live="polite"></div>
    </section>
    {moved_html(d)}
    {checked_html(d, links)}
    <div class="two"><button type="button" class="btn ghost" id="cpL">Copy link</button><a class="btn" href="/postcode-lottery/">Your area in full</a></div>
    {next_html(d, links)}
  </main>
  <footer class="foot"><p>{esc(FOOT)} {esc(OGL)}</p><p>{esc(ONE_PERSON)}</p></footer>
</div>
<div class="toast" id="toast" role="status"></div>
<script type="application/json" id="areaData">{data_area}</script>
<script type="application/json" id="mvData">{data_mv}</script>
<script>{JS}</script>
</body>
</html>
"""


def share_image(release_path, out_path):
    """The release's sharing image (web/release_share_image.py, with Pillow from the slides venv)."""
    env = dict(os.environ, PYTHONPATH=str(P / ".venv-slides/lib/python3.9/site-packages"))
    subprocess.run(["/usr/bin/python3", str(WEB / "release_share_image.py"), str(release_path), str(out_path)],
                   check=True, env=env)


def build_releases(dist, site_css, fonts, links, base_url, forms=""):
    """Generate any release page not yet generated, copy every frozen page into dist, and point /latest/ at the newest.
    Returns the newest month (or None) and the redirect lines for _redirects."""
    rebuild = set(filter(None, os.environ.get("RELEASE_REBUILD", "").split(",")))
    for src in sorted(SRC.glob("[0-9][0-9][0-9][0-9]-[0-9][0-9].json")):
        month = src.stem
        folder = FROZEN / month
        if (folder / "index.html").exists() and month not in rebuild:
            continue
        d = json.loads(src.read_text())
        if d["meta"]["data_month"] != month:
            raise SystemExit(f"{src.name} is for {d['meta']['data_month']}")
        if d["reconciliation"]["status"] != "pass":
            raise SystemExit(f"{src.name}: reconciliation {d['reconciliation']['status']}, so no page")
        folder.mkdir(parents=True, exist_ok=True)
        shutil.copy(src, folder / "release.json")
        share_image(src, folder / "share.png")
        (folder / "index.html").write_text(page(d, fonts, links, base_url))
        print(f"  release page generated: /releases/{month}/")
    months = sorted(p.name for p in FROZEN.glob("[0-9]*") if (p / "index.html").exists())
    for month in months:
        shutil.copytree(FROZEN / month, dist / "releases" / month)
    if not months:
        return None, ""
    newest = months[-1]
    print(f"  release pages: {', '.join(months)}; /latest/ -> /releases/{newest}/")
    redirects = (f"/latest            /releases/{newest}/  302\n/latest/           /releases/{newest}/  302\n"
                 f"/latest/*          /releases/{newest}/:splat  302\n")
    return newest, redirects
