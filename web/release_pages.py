"""The monthly release pages, for web/build.py.

    /releases/<yyyy-mm>/    one page per NHS England monthly publication
    /latest/                redirects (302, query string kept) to the newest release page

Each page is generated from one file, data/releases/<yyyy-mm>.json (kitchen/release.py), and from nothing else:
every number on the page is read from it, and the explorer fetches the same file. Nothing is typed by hand except
words, and the words are all in WORDS below.

Published pages don't change. A page is generated once, into web/releases/<yyyy-mm>/ with a frozen copy of its
release file beside it (both committed), and the build only copies that folder into dist. A month with a release file
but no folder gets its page on the next build, so adding a month is: run the kitchen, run kitchen/release.py, run
web/build.py. To regenerate a page that hasn't been published yet, delete its folder or run
    RELEASE_REBUILD=2026-08 python3 web/build.py
"""
import datetime
import html
import json
import os
import re
import shutil
from pathlib import Path

WEB = Path(__file__).resolve().parent
P = WEB.parent
SRC = P / "data/releases"
FROZEN = WEB / "releases"
esc = html.escape

# Copy in [square brackets] is a placeholder: final wording comes from Paul. The page shows it highlighted.
WORDS = {
    "standfirst": "These are NHS England's figures, with analysis by The Waiting Times.",
    "caveat": "[some places look worse because they are clearing their longest waits]",
    "changes_intro": "The areas whose figures moved most between {last} and {now}, each way. Areas with no figure or "
                     "small numbers in either month aren't ranked.",
    "explore_intro": "Pick a measure and an area. The link keeps your choice, so you can share it.",
    "one_person": "These are typical waits for groups of patients. They are not a prediction of any one person's wait.",
    "ogl": "Contains public sector information licensed under the Open Government Licence v3.0.",
    "doesnt": {
        "waits": "How many people are waiting. Some people wait for more than one treatment, so there are fewer "
                 "people than waits.",
        "pct_under_18": "How long any one wait will last. Some people choose to wait longer, or are better off waiting "
                        "for medical reasons.",
        "over_52": "What the waits are for, or how close each one is to treatment.",
        "median_waiting": "How long these waits will last in the end. They haven't finished yet.",
        "median_treated": "How long anyone still on the list will wait. It counts only waits that ended in treatment "
                          "that month.",
        "tests_over_6": "Which tests. It counts 15 key tests and scans together, and some usually take longer than others.",
    },
}

# The explorer's measures, in dropdown order: the release file's key, the dropdown's words, and what the chart plots
# (counts can't sit beside England's on one scale, so the two year-long and test figures plot their share instead).
EXPLORER = [("waits", "the waiting list"), ("pct_under_18", "waits under 18 weeks"),
            ("over_52", "waits over a year"), ("median_waiting", "the typical wait, still waiting"),
            ("median_treated", "the typical wait, treated"), ("tests_over_6", "tests waiting over six weeks")]
CARDS = ["waits", "pct_under_18", "over_52", "tests_over_6"]


def long_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%B %Y')}"


def n0(v):
    return f"{v:,.0f}"


def f1(v):
    return f"{v:.1f}"


def fmt(key, v):
    kind = {"waits": "count", "over_52": "count", "tests_over_6": "count", "pct_under_18": "share"}.get(key, "weeks")
    if v is None:
        return "No figure"
    return n0(v) if kind == "count" else f"{f1(v)}%" if kind == "share" else f"{f1(v)} weeks"


def placeholder(text):
    """Bracketed copy is a placeholder: shown highlighted so nobody mistakes it for final wording."""
    return re.sub(r"\[([^\]]+)\]", lambda m: f'<mark class="ph" title="Placeholder wording">[{esc(m.group(1))}]</mark>',
                  esc(text).replace("&#x27;", "'"))


# ---------------------------------------------------------------- the sections

def header(d):
    m = d["meta"]
    return (f'<p class="eyebrow">Monthly release</p>'
            f'<h1>{esc(m["data_month_label"])} NHS waiting times</h1>'
            f'<p class="rl-pub">Published by NHS England on {long_date(m["publication_date"])}</p>'
            f'<p class="lede">{placeholder(WORDS["standfirst"])}</p>')


def card(d, key):
    m, e, spec = d["meta"], d["england"][key], d["measures"][key]
    now, last, ago = e["now"], e["last_month"], e["year_ago"]
    unit = "%" if spec["kind"] == "share" else " waits"
    big = f1(now["value"]) if spec["kind"] == "share" else n0(now["value"])
    extra = ""
    if key == "waits" and now.get("nhs_england_headline_with_estimates"):
        k = len(d["missing"]["hospitals"])
        extra = (f'<p class="what">NHS England\'s headline figure, {n0(now["nhs_england_headline_with_estimates"])}, '
                 f'adds its estimates for {k} hospital{"s" if k != 1 else ""} that sent no figures.</p>')
    if key == "pct_under_18":
        std = spec["standard"]
        extra = (f'<div class="rl-meter" aria-hidden="true"><i style="width:{now["value"]:.1f}%"></i>'
                 f'<em style="left:{std}%"></em></div><p class="what">The standard is {std}% of waits under 18 weeks.</p>')
    if key == "over_52":
        extra = f'<p class="what">{f1(now["share_of_waits"])}% of all waits.</p>'
    if key == "tests_over_6":
        extra = (f'<p class="what">{f1(now["share_of_tests"])}% of the {n0(now["counts"]["tests_waiting"])} waits for a '
                 'test. The standard is under 1%.</p>')
    v = lambda c: f1(c["value"]) + "%" if spec["kind"] == "share" else n0(c["value"])
    return (f'<section class="stage"><h3>{esc(spec["label"])} <span>{esc(m["data_month_label"])}</span></h3>'
            f'<div class="nums"><div class="big">{big}<small>{unit}</small></div></div>{extra}'
            f'<dl class="rl-then"><div><dt>{esc(m["last_month_label"])}</dt><dd>{v(last)}</dd></div>'
            f'<div><dt>{esc(m["year_ago_label"])}</dt><dd>{v(ago)}</dd></div></dl></section>')


def mover(key, x, field):
    if field == "percent_change":
        ch = f'{"+" if x[field] > 0 else ""}{f1(x[field])}%'
    elif field == "change_points":
        ch = f'{"+" if x[field] > 0 else ""}{f1(x[field])} points'
    else:
        ch = f'{"+" if x[field] > 0 else ""}{f1(x[field])} weeks'
    return (f'<li><span class="rl-a">{esc(x["name"])}</span><span class="rl-c">{ch}</span>'
            f'<span class="rl-ft">{fmt(key, x["last_month"])} to {fmt(key, x["now"])}</span></li>')


def changes(d):
    m = d["meta"]
    out = []
    for i, (key, _) in enumerate(EXPLORER):
        c, spec = d["changes"][key], d["measures"][key]
        field = c["rank_by"]
        up = "".join(mover(key, x, field) for x in c["up"]) or '<li class="rl-none">No area rose.</li>'
        down = "".join(mover(key, x, field) for x in c["down"]) or '<li class="rl-none">No area fell.</li>'
        left = c["left_out"]
        left_html = ""
        if left:
            left_html = (f'<details class="rl-left"><summary>Not ranked: {len(left)} area{"s" if len(left) != 1 else ""}'
                         '</summary><ul>' + "".join(f'<li>{esc(x["name"])}: {esc(x["why"])}</li>' for x in left)
                         + '</ul></details>')
        out.append(f'<details class="cblock rl-mv"{" open" if i == 0 else ""}><summary>{esc(spec["label"])}'
                   f'<span>{c["areas_ranked"]} areas ranked</span></summary>'
                   f'<h4>Rose most</h4><ol>{up}</ol><h4>Fell most</h4><ol>{down}</ol>{left_html}</details>')
    hosp, areas = d["missing"]["hospitals"], d["missing"]["areas"]
    miss = ""
    if hosp:
        hname = {h["code"]: nice_trust(h["name"]) for h in hosp}
        rows = "".join(f'<li><b>{esc(a["name"])}</b>: {f1(a["pct_waits_at_missing_hospitals"])}% of its waits '
                       f'({esc(", ".join(hname[c] for c in a["hospitals"]))})'
                       + ("; no hospital figure" if a["no_hospital_figure"] else "") + "</li>" for a in areas)
        k = len(hosp)
        miss = (f'<section class="gap rl-miss"><p><b>{k} hospital{"s" if k != 1 else ""} sent no waiting list figures '
                f'for {esc(m["data_month_label"])}:</b> {esc(", ".join(hname[h["code"]] for h in hosp))}. NHS England '
                f'estimated them. Where they held waits:</p><ul>{rows}</ul>'
                f'<p>An area has no hospital figure where hospitals that sent nothing held more than '
                f'{d["meta"]["thresholds"]["gap_limit_pct"]:g}% of its waits.</p></section>')
    intro = WORDS["changes_intro"].format(last=m["last_month_label"], now=m["data_month_label"])
    return (f'<section aria-labelledby="chH"><h2 class="sec" id="chH">What changed since last month</h2>'
            f'<p class="icb">{esc(intro)}</p>{"".join(out)}{miss}'
            f'<p class="rl-caveat">{placeholder(WORDS["caveat"])}</p></section>')


def nice_trust(name):
    """"TORBAY AND SOUTH DEVON NHS FOUNDATION TRUST" -> "Torbay and South Devon NHS Foundation Trust"."""
    keep, small = {"NHS"}, {"and", "of", "the", "upon", "on"}
    return " ".join(w if w in keep else w.lower() if i and w.lower() in small else w.capitalize()
                    for i, w in enumerate(name.split()))


def explorer(d):
    m_opts = "".join(f'<option value="{k}">{esc(w)}</option>' for k, w in EXPLORER)
    a_opts = "".join(f'<option value="{a["code"]}">{esc(a["name"])}</option>' for a in sorted(d["areas"], key=lambda a: a["name"]))
    return f"""<section aria-labelledby="exH" class="rl-ex">
    <h2 class="sec" id="exH">Explore it yourself</h2>
    <p class="icb">{esc(WORDS["explore_intro"])}</p>
    <form class="look rl-q" id="rlForm" onsubmit="return false">
      <p class="rl-sent">Show me <label class="vh" for="rlM">Measure</label><select id="rlM">{m_opts}</select>
      in <label class="vh" for="rlA">Area</label><select id="rlA">{a_opts}</select> compared with England.</p>
    </form>
    <div id="rlOut" aria-live="polite"><noscript><p class="small">The explorer needs JavaScript. Every figure is also in the
    <a href="release.json">release file</a>.</p></noscript></div>
    <div class="take"><button type="button" class="btn" id="rlCopy">Copy link</button></div>
  </section>"""


def method(d, links):
    m, rec = d["meta"], d["reconciliation"]
    titles = {"rtt": "Referral to Treatment waiting times, Full CSV data file", "dm01": "Diagnostic waiting times (DM01), full extract",
              "missing trusts": "Referral to Treatment waiting times, Missing data adjustments",
              "area boundaries": "Integrated Care Boards (April 2026) Boundaries EN BSC"}
    pub = {"area boundaries": "Office for National Statistics"}
    src = "".join(
        f'<li>{esc(pub.get(s["role"], "NHS England"))}, <a href="{esc(s["url"])}">{esc(titles[s["role"]])}, '
        f'{esc(datetime.date(int(s["month"][:4]), int(s["month"][5:]), 1).strftime("%B %Y"))}</a></li>'
        for s in m["sources"] if s.get("url"))
    files = "".join(f'<li><code>{esc(s["file"])}</code><br>SHA-256 <code>{s["sha256"]}</code></li>' for s in m["sources"])
    files += "".join(f'<li><code>{esc(s["file"])}</code> (published totals)<br>SHA-256 <code>{s["sha256"]}</code></li>'
                     for s in rec["published_files"])
    method_url = links["github"] + "/blob/main/docs/RELEASE-METHOD.md"
    return f"""<section aria-labelledby="mH" class="foot rl-method">
    <h2 class="sec" id="mH">Method, sources and corrections</h2>
    <p><b>Checked against NHS England.</b> England's figures on this page match NHS England's published totals:
    {esc(rec["summary"])}. England is NHS England's own figure, which leaves out patients whose care is paid for
    outside England. Areas are the 36 NHS areas in England, by where patients live.</p>
    <p><b>Small numbers.</b> An area's figure is marked and left out of the rankings when it rests on fewer than
    {n0(m["thresholds"]["min_waits"])} waits ({m["thresholds"]["min_treated"]} for waits that ended in treatment),
    or a count under {m["thresholds"]["min_rank_count"]}.</p>
    <p><b>Sources.</b></p><ul class="sources">{src}</ul>
    <p>{esc(WORDS["ogl"])}</p>
    <p><a href="{esc(method_url)}">How we made this page</a> · <a href="{esc(links["corrections"])}">Corrections log</a> ·
    <a href="release.json">The release file</a></p>
    <details><summary>Files and checksums</summary><ul class="rl-files">{files}</ul>
    <p>Built by <code>{esc(m["script"])}</code> at commit <code>{esc(m["kitchen_commit"][:7])}</code>.</p></details>
    <p>{esc(WORDS["one_person"])}</p>
  </section>"""


# ---------------------------------------------------------------- the page

CSS = """.rl-pub{margin:0 0 6px;font-weight:700}.rl-then{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:12px 0 0;
padding-top:10px;border-top:1px solid var(--line)}.rl-then div{margin:0}.rl-then dt{font-size:13px;color:var(--ink2)}
.rl-then dd{margin:0;font-size:18px;font-weight:700}.rl-meter{position:relative;height:10px;background:var(--line);
border-radius:5px;margin:12px 0 0}.rl-meter i{display:block;height:100%;background:var(--ink);border-radius:5px}
.rl-meter em{position:absolute;top:-4px;width:3px;height:18px;background:var(--clay);margin-left:-1px;border-radius:2px}
.rl-mv{padding:0}.rl-mv summary{cursor:pointer;list-style:none;padding:14px 16px;min-height:44px;font:700 16px/1.3 var(--sans);
display:grid;grid-template-columns:1fr auto 14px;gap:8px;align-items:baseline}.rl-mv summary::-webkit-details-marker{display:none}
.rl-mv summary span{font-size:13px;font-weight:400;color:var(--ink2)}.rl-mv summary:after{content:"+";font-weight:400}
.rl-mv[open] summary:after{content:"\\2212"}.rl-mv>h4,.rl-mv>ol,.rl-mv>.rl-left{margin-left:16px;margin-right:16px}
.rl-mv h4{font:700 14px/1.3 var(--sans);color:var(--ink2);margin:4px 16px 4px;text-transform:uppercase;letter-spacing:.06em}
.rl-mv ol{list-style:none;padding:0;margin-bottom:10px}.rl-mv li{display:grid;grid-template-columns:1fr auto;gap:0 10px;
padding:8px 0;border-top:1px solid var(--line);font-size:15px}.rl-a{font-weight:700}.rl-c{font-weight:700;text-align:right}
.rl-ft{grid-column:1/-1;color:var(--ink2);font-size:14px}.rl-none{color:var(--ink2)}.rl-left{font-size:14px;color:var(--ink2);
padding-bottom:12px}.rl-left summary{padding:8px 0;font-size:14px;min-height:0}.rl-left summary:after{content:none}
.rl-left ul{margin:0;padding-left:18px}.rl-miss ul{margin:6px 0;padding-left:18px}.rl-caveat{font-size:15px;margin:12px 0 0}
mark.ph{background:#FFF1BF;color:var(--ink);outline:1px dashed #B08A00;padding:0 2px}
.rl-sent{font-size:19px;line-height:2.1;margin:0}.rl-sent select{font:700 17px var(--sans);color:var(--ink);background:var(--paper);
border:1px solid var(--ink3);border-radius:10px;min-height:44px;padding:0 8px;max-width:100%}
.rl-chart{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:14px 16px;margin-top:12px}
.rl-chart h3{font:700 16px/1.3 var(--sans);margin:0 0 4px}.rl-chart .key{font-size:13px;color:var(--ink2);margin:0 0 6px}
.rl-chart .key b{display:inline-block;width:10px;height:10px;border-radius:2px;margin:0 4px 0 10px;vertical-align:0}
.rl-chart .key b.a{background:var(--clay)}.rl-chart .key b.e{background:var(--ink)}
.rl-p{padding:6px 0;border-top:1px solid var(--line)}.rl-p .pl{font-size:13px;color:var(--ink2);margin:0 0 2px}
.rl-row{display:grid;grid-template-columns:72px 1fr auto;gap:8px;align-items:center;font-size:14px;min-height:22px}
.rl-row .tk{height:10px;background:var(--line);border-radius:3px;overflow:hidden}.rl-row .tk i{display:block;height:100%}
.rl-row.a .tk i{background:var(--clay)}.rl-row.e .tk i{background:var(--ink)}.rl-row .v{font-weight:700;text-align:right}
.rl-sentence{font-size:19px;line-height:1.45;font-weight:700;margin:14px 0 6px;padding-left:14px;border-left:4px solid var(--ink3)}
.rl-ex .gap{margin-top:12px}.rl-method h2{color:var(--ink)}.rl-method ul{padding-left:18px}.rl-files code{word-break:break-all;font-size:12px}
.rl-method details summary{cursor:pointer;min-height:44px;display:flex;align-items:center}"""

JS = r"""(function(){"use strict";
var M=document.getElementById("rlM"),A=document.getElementById("rlA"),out=document.getElementById("rlOut"),D=null;
var DOESNT=__DOESNT__;
function n0(v){return Math.round(v).toLocaleString("en-GB")}function f1(v){return(Math.round(v*10)/10).toFixed(1)}
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}
function plot(k,c){if(!c||c.value==null)return null;if(k==="over_52")return c.share_of_waits;if(k==="tests_over_6")return c.share_of_tests;return c.value}
function shown(k,c){if(!c||c.value==null)return"No figure";var kind=D.measures[k].kind;if(k==="over_52")return n0(c.value)+" ("+f1(c.share_of_waits)+"%)";
if(k==="tests_over_6")return n0(c.value)+" ("+f1(c.share_of_tests)+"%)";return kind==="count"?n0(c.value):kind==="share"?f1(c.value)+"%":f1(c.value)+" wks"}
function eshown(k,c){if(k==="waits")return"";if(k==="over_52")return f1(c.share_of_waits)+"%";if(k==="tests_over_6")return f1(c.share_of_tests)+"%";
return D.measures[k].kind==="share"?f1(c.value)+"%":f1(c.value)+" wks"}
function pc(a,b){return(a-b)/b*100}
function dir(x,up,down,same){return Math.abs(x)<0.05?same:x>0?up:down}
function sentence(k,a,area,e){var m=D.meta,c=a.now,E=e.now,L=a.last_month;
if(c.value==null)return area.name+" has no figure for "+D.measures[k].label.toLowerCase()+" in "+m.data_month_label+" ("+c.status.replace(/^no data: /,"")+").";
switch(k){
case"waits":return"In "+area.name+", there were "+n0(c.value)+" waits on the hospital waiting list in "+m.data_month_label+(L.value!=null?", "+dir(pc(c.value,L.value),f1(Math.abs(pc(c.value,L.value)))+"% more than in "+m.last_month_label,f1(Math.abs(pc(c.value,L.value)))+"% fewer than in "+m.last_month_label,"about the same as in "+m.last_month_label):"")+". Across England, the list "+dir(pc(E.value,e.last_month.value),"grew by "+f1(Math.abs(pc(E.value,e.last_month.value)))+"%","shrank by "+f1(Math.abs(pc(E.value,e.last_month.value)))+"%","stayed about the same")+".";
case"pct_under_18":return"In "+area.name+", "+f1(c.value)+"% of waits had lasted under 18 weeks in "+m.data_month_label+". Across England it was "+f1(E.value)+"%. The standard is "+D.measures[k].standard+"%.";
case"over_52":return"In "+area.name+", "+n0(c.value)+" waits had lasted over a year in "+m.data_month_label+", "+f1(c.share_of_waits)+"% of the area's waits. Across England it was "+f1(E.share_of_waits)+"%.";
case"median_waiting":return"In "+area.name+", the typical wait on the hospital waiting list was "+f1(c.value)+" weeks in "+m.data_month_label+", against "+f1(E.value)+" weeks across England.";
case"median_treated":return"In "+area.name+", waits that ended in treatment in "+m.data_month_label+" had typically lasted "+f1(c.value)+" weeks, against "+f1(E.value)+" weeks across England.";
case"tests_over_6":return"In "+area.name+", "+n0(c.value)+" waits for a test had passed six weeks in "+m.data_month_label+", "+f1(c.share_of_tests)+"% of the area's waits for a test. Across England it was "+f1(E.share_of_tests)+"%.";}}
function render(){var k=M.value,area=null;for(var i=0;i<D.areas.length;i++)if(D.areas[i].code===A.value)area=D.areas[i];if(!area)return;
var a=area.measures[k],e=D.england[k],m=D.meta,per=[["year_ago",m.year_ago_label],["last_month",m.last_month_label],["now",m.data_month_label]];
var withE=k!=="waits",vals=[];per.forEach(function(p){var v=plot(k,a[p[0]]);if(v!=null)vals.push(v);if(withE)vals.push(plot(k,e[p[0]]))});
var max=Math.max.apply(null,vals.concat([k==="pct_under_18"?100:0]))||1,unit=k==="over_52"||k==="tests_over_6"?" (share of waits)":"";
var h='<div class="rl-chart"><h3>'+esc(D.measures[k].label)+esc(unit)+'</h3><p class="key"><b class="a"></b>'+esc(area.name)+(withE?'<b class="e"></b>England':'')+'</p>';
per.forEach(function(p){var c=a[p[0]],v=plot(k,c),ev=plot(k,e[p[0]]);h+='<div class="rl-p"><p class="pl">'+esc(p[1])+'</p>';
h+='<div class="rl-row a"><span>'+esc(area.name.length>11?"Area":area.name)+'</span><span class="tk"><i style="width:'+(v==null?0:v/max*100)+'%"></i></span><span class="v">'+esc(shown(k,c))+(c&&c.small?" *":"")+'</span></div>';
if(withE)h+='<div class="rl-row e"><span>England</span><span class="tk"><i style="width:'+(ev/max*100)+'%"></i></span><span class="v">'+esc(eshown(k,e[p[0]]))+'</span></div>';h+='</div>'});
h+='</div>';var small=per.some(function(p){return a[p[0]]&&a[p[0]].small});
if(small)h+='<p class="small">* Based on a small number of waits, so it can move a lot from month to month.</p>';
h+='<p class="rl-sentence">'+esc(sentence(k,a,area,e))+'</p>';
h+='<p class="gap"><b>What this doesn\'t tell you.</b> '+esc(DOESNT[k])+'</p>';out.innerHTML=h}
function sync(push){var q=new URLSearchParams(location.search);q.set("measure",M.value);q.set("area",A.value);q.delete("via");
history.replaceState(null,"",location.pathname+"?"+q.toString())}
function track(type,extra){if(window.TWT)window.TWT.emit(type,extra||{})}
fetch("release.json").then(function(r){return r.json()}).then(function(d){D=d;var q=new URLSearchParams(location.search);
var mk=q.get("measure"),ac=q.get("area");if(mk&&D.measures[mk])M.value=mk;if(ac&&D.areas.some(function(x){return x.code===ac}))A.value=ac;
render();M.addEventListener("change",function(){render();sync();track("explore-change",{control:"measure",value:M.value})});
A.addEventListener("change",function(){render();sync();track("explore-change",{control:"area",value:A.value})});
document.getElementById("rlCopy").addEventListener("click",function(){var u=location.origin+location.pathname+"?measure="+M.value+"&area="+A.value+"&via=share";
var t=document.getElementById("toast");function done(){t.textContent="Link copied";t.classList.add("on");setTimeout(function(){t.classList.remove("on")},2000)}
if(navigator.clipboard)navigator.clipboard.writeText(u).then(done,function(){prompt("Copy this link",u)});else prompt("Copy this link",u);track("link-copied")})})
.catch(function(){out.innerHTML='<p class="small">The explorer couldn\'t load its figures. Every figure is in the <a href="release.json">release file</a>.</p>'})})();"""


def page(d, site_css, fonts, links, base_url):
    m = d["meta"]
    month = m["data_month"]
    url = f"{base_url.rstrip('/')}/releases/{month}/"
    title = f"{m['data_month_label']} NHS waiting times | The Waiting Times"
    e = d["england"]
    desc = (f"{n0(e['waits']['now']['value'])} waits for hospital treatment in England in {m['data_month_label']}, "
            f"{f1(e['pct_under_18']['now']['value'])}% under 18 weeks. NHS England's figures, by area.")
    css = site_css + re.sub(r"/\*.*?\*/|\s*\n\s*", "", (WEB / "assets/lottery.css").read_text(), flags=re.S) + CSS.replace("\n", "")
    js = JS.replace("__DOESNT__", json.dumps(WORDS["doesnt"]))
    cards = "".join(card(d, k) for k in CARDS)
    return f"""<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(url)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="The Waiting Times">
<meta property="og:title" content="{esc(m['data_month_label'])} NHS waiting times">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(url)}">
<meta property="og:image" content="{esc(base_url.rstrip('/'))}/assets/share-postcode-lottery.png">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#F7F1E6">
{fonts}
<style>{css}</style>
<link rel="icon" href="/assets/mark.svg" type="image/svg+xml">
<script src="/assets/track.js" defer></script>
</head>
<body data-page="release" data-area="none" data-release="{month}" data-post-tags="">
<a class="skip" href="#main">Skip to content</a>
<div class="wrap lottery">
  <header class="mast"><p class="name"><a href="/" style="color:inherit;text-decoration:none">The Waiting Times</a></p><div class="rule" aria-hidden="true"></div></header>
  {header(d)}
  <main id="main">
    <h2 class="sec">The numbers</h2><p class="icb">England, {esc(m['data_month_label'])}, with the month before and a year before.</p>
    <div class="stages">{cards}</div>
    {changes(d)}
    {explorer(d)}
  </main>
  {method(d, links)}
</div>
<div class="toast" id="toast" role="status"></div>
<script>{js}</script>
</body>
</html>
"""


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
        (folder / "index.html").write_text(page(d, site_css, fonts, links, base_url))
        print(f"  release page generated: /releases/{month}/")
    months = sorted(p.name for p in FROZEN.glob("[0-9]*") if (p / "index.html").exists())
    for month in months:
        target = dist / "releases" / month
        shutil.copytree(FROZEN / month, target)
    if not months:
        return None, ""
    newest = months[-1]
    print(f"  release pages: {', '.join(months)}; /latest/ -> /releases/{newest}/")
    redirects = (f"/latest            /releases/{newest}/  302\n/latest/           /releases/{newest}/  302\n"
                 f"/latest/*          /releases/{newest}/:splat  302\n")
    return newest, redirects
