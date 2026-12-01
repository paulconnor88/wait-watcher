"""/scan-waits/: "How do scan waits near you compare?" Version 3 of the test page. Deployed unlinked and noindex.

The search comes first, with England's 6-week card below it. The answer leads with the visitor's own place, compared
with England: for a postcode, the provider with more of their NHS sub-area's waits than any other; for a search by
name, the one searched for. Then it lists each NHS trust or independent provider nearby with how many in every 100
waits for the chosen scan had already lasted 6 weeks or more, and says plainly what that can and can't tell them.
Layout and wording follow the V3 brief (out/scan-waits-v3/CHANGES.md, 1 December 2026) on top of the V2 brief
(18 November 2026) and docs/DESIGN.md; the data work, lookup and event log are V1's.

Where every figure comes from: data/scan-waits/<scan>.json, written by kitchen/scan_waits.py, which stops unless
England's waits, six-week count, share and median match NHS England's timeseries. Nothing here is typed by hand, and the
build stops if a file's checks didn't all pass.

The rows are NHS trusts and independent providers, not hospitals: NHS England's figures don't say which hospital does a
scan, so the page never names one as a place to get a scan (brief, "The list"; Paul, 18 November 2026).

The "in 100" rule (V3 brief), for the answer and the list: take the percentage as shown (one decimal place) and round
to the nearest whole number. Below 1.0%: "fewer than 1 in 100". 99.0% or above: "almost all". The exact percentage is
always shown close by, and rows are sorted by the exact share, never the rounded figure. in100() here and in100() in
the page's script are the same rule; tests/test_scan_pages.py holds them together.

The "in 10" rule (V2 brief), now for the England card only: the percentage as shown divided by 10 and rounded to the
nearest whole number. Below 5%: "fewer than 1 in 10", nothing highlighted. 95% or above: "almost all".

Two thresholds, FEWER_GAP and SAME_GAP below, decide the words "fewer" and "about the same". Both are Claude's guesses
from the V3 brief and AWAIT PAUL'S DECISION; launch_blockers() says so on every build.

"Near" is worked out in the visitor's own browser: the postcode function (netlify/functions/postcode.mjs, near: true)
returns the NHS sub-area's code and a location rounded to about half a mile, and the page measures straight-line distance
to each provider's main address. The postcode is never stored, logged or put in an event.

Three switches, all off or empty until Paul changes them. launch_blockers() lists what still stops a launch, and the
build prints it:
  CLINICAL_COPY_APPROVED  False: the clinical wording is a draft (not Macarena's words), shown with a visible
                          "Draft - awaiting clinical review" label and no byline. True needs CLINICAL_AUTHOR.
  SHOW_PRIVATE_PROVIDER   False: the private follow-up (Scan.com) is not in the page at all.
  FEEDBACK_FORM_URL       "": the "Tell us more in your own words" link is left out.
"""
import html
import json
import re
from datetime import date, datetime
from pathlib import Path

from release_pages import OGL

WEB = Path(__file__).resolve().parent
P = WEB.parent
DATA_DIR = P / "data" / "scan-waits"
SCANS = ["mri", "ct", "ultrasound"]          # the order of the select; the first is chosen by default
esc = html.escape

CLINICAL_COPY_APPROVED = False   # Paul sets this to True after Macarena signs off the clinical wording below
CLINICAL_AUTHOR = ""             # "Dr Firstname Lastname". Needed before CLINICAL_COPY_APPROVED can be True
SHOW_PRIVATE_PROVIDER = False    # Paul turns this on once the Scan.com link is cleared with Simplyhealth in writing
FEEDBACK_FORM_URL = ""           # Paul supplies this. While it's empty the "Tell us more" link is left out

RANK_MIN = 150            # V1's small-numbers rule: under 150 waits, show the figure but don't put it in order
NEAREST = 8               # at most this many of the nearest providers with a figure are listed (plus the area's own, if further)
NEAR_MILES = 50           # "near": within this many miles in a straight line. V1 took the nearest 8 however far, which
NEAR_MIN = 3              # from Truro reached Poole, 140 miles away. Always at least the nearest NEAR_MIN, so no list is empty
FIRST_ROWS = 5            # rows before "Show more"
# ---- AWAITING PAUL'S DECISION: both thresholds are Claude's guesses from the V3 brief (out/scan-waits-v3/CHANGES.md,
# "Decisions still open"). They work on the percentages as shown, to one decimal place.
FEWER_GAP = 1.0           # another place near you "had fewer" when its share is lower than the lead place's by at least this (1 in 100)
SAME_GAP = 2.0            # the lead place is "about the same as across England" when the two shares are less than this apart (2 in 100)
THRESHOLDS_DECIDED = False   # Paul sets this to True once he has settled the two numbers above
# When NHS England publishes the month after the one in the data. Read from NHS England's Statistics Calendar 2026/27
# ("12 month plan for 2026-27 (19 October 2026)", linked from
# https://www.england.nhs.uk/statistics/12-months-statistics-calendar/), checked 18 November 2026: "10/12/2026
# Diagnostic waiting times and activity for October 2026". Keyed by the data's month. If the month isn't here, or the
# date has passed when the page is built, the "Next figures due" sentence is left out. Never guess one.
NEXT_FIGURES_DUE = {"2026-09": "2026-12-10", "2026-10": "2027-01-14"}
SOURCE_SHORT = "NHS England, Monthly Diagnostics Waiting Times and Activity"
SELECT_LABEL = {"mri": "MRI scan", "ct": "CT scan", "ultrasound": "Ultrasound (not pregnancy scans)"}

# ---- Clinical wording: DRAFT, drafted by Claude in chat as a stand-in. Not Macarena's words until she approves them.
CLINICAL_QUESTIONS_INTRO = "You can ask where your scan will be done. Three questions worth asking your GP or the hospital:"
CLINICAL_QUESTIONS = [
    "Is there another hospital or scanning centre I could have this scan at, and would it be sooner?",
    "Is my referral routine or urgent, and who do I contact if my symptoms get worse while I wait?",
    "After the scan, how will I get the results, and roughly how long do they take?",
]
CLINICAL_SCAN_LINES = {
    "mri": ("MRI scan", "uses strong magnets and radio waves to make detailed pictures of the inside of the body. "
                        "You lie inside a tube-shaped scanner."),
    "ct": ("CT scan", "uses X-rays and a computer to make detailed pictures of the inside of the body."),
    "ultrasound": ("Ultrasound", "uses sound waves to make pictures of the inside of the body. "
                                 "These figures do not include pregnancy scans."),
}
CLINICAL_PRIVATE_CHECKS = [
    "Whether you need a referral, and who will make it.",
    "Who reads the scan, and whether your NHS doctor will get the report.",
    "What the price includes, and what happens if the scan finds something that needs follow-up.",
]
DRAFT_LABEL = '<p class="draft">Draft - awaiting clinical review</p>'

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link href="https://fonts.googleapis.com/css2?family=Figtree:wght@400;700&family=Fraunces:wght@600&display=swap" rel="stylesheet">')

# Colours, type and components: docs/DESIGN.md sections 5 to 7. This page has its own stylesheet so that it follows
# DESIGN.md without changing the shared one the other pages use.
CSS = """
:root{--paper:#F7F1E6;--card:#FBF8F2;--ink:#1F2A26;--ink2:#5F5E5A;--ink3:#6A6963;--line:#D3D1C7;--green:#2F6B4F;
--green-ink:#F7F1E6;--clay:#D85A30;--grey:#B4B2A9}
*{box-sizing:border-box}
body{background:var(--paper);color:var(--ink);font-family:Figtree,system-ui,-apple-system,"Segoe UI",sans-serif;
font-size:17px;line-height:1.6;margin:0;-webkit-text-size-adjust:100%}
[hidden]{display:none!important}
a{color:var(--ink);text-decoration:underline}a:hover{color:var(--green)}
:focus-visible{outline:3px solid var(--ink);outline-offset:2px}
.skip{position:absolute;left:-999px}.skip:focus{left:8px;top:8px;background:var(--card);padding:8px;z-index:2}
.mast{border-bottom:1px solid var(--line)}
.mast a{display:block;max-width:560px;margin:0 auto;padding:16px 20px;font-family:Fraunces,Georgia,serif;font-weight:600;
font-size:20px;line-height:1.3;text-decoration:none}
.wrap{max-width:560px;margin:0 auto;padding:28px 20px 32px}
.eyebrow{font-size:16px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:var(--ink2);margin:0 0 14px}
h1{font-size:36px;line-height:1.15;font-weight:700;margin:0 0 14px}
h2{font-size:20px;line-height:1.3;font-weight:700;margin:0 0 12px}
h2.big{font-size:24px;line-height:1.25}
p{margin:0 0 12px}p:last-child{margin-bottom:0}
.sm{font-size:16px;color:var(--ink2)}
.btn{display:inline-flex;align-items:center;justify-content:center;min-height:48px;padding:0 24px;border-radius:999px;
font-family:inherit;font-weight:700;font-size:16px;line-height:1.2;border:1px solid var(--green);background:var(--green);
color:var(--green-ink);text-decoration:none;cursor:pointer;text-align:center}
.btn:hover{color:var(--green-ink)}
.btn.ghost{background:none;border-color:var(--ink);color:var(--ink)}.btn.ghost:hover{color:var(--ink);background:var(--card)}
.btn.wide{width:100%}
.lnk{display:inline-flex;align-items:center;min-height:48px;font:inherit;color:var(--ink);text-decoration:underline;
background:none;border:0;padding:0;cursor:pointer;text-align:left}.lnk:hover{color:var(--green)}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:20px;margin:24px 0 0}
.card.search{border:2px solid var(--green)}
.sec{margin:36px 0 0}
.sumrow{display:flex;justify-content:space-between;align-items:center;gap:12px;min-height:48px;padding:8px 16px;
border:1px solid var(--ink3);border-radius:10px}
.sumrow a{font-weight:700;display:inline-flex;align-items:center;min-height:48px}
.sumrow:focus,#notes:focus,#fbThanks:focus{outline:0}
.queue{display:block;width:100%;max-width:300px;height:auto;margin:0 0 12px}
.fld{margin:0 0 18px}.fld>label{display:block;font-weight:700;margin:0 0 8px}
select,input[type=text]{width:100%;min-height:48px;padding:0 12px;font-family:inherit;font-size:17px;color:var(--ink);
background:var(--paper);border:1px solid var(--ink3);border-radius:10px}
#pc{max-width:200px;text-transform:uppercase}
input.bad{border:2px solid var(--ink)}
.err{font-weight:700;margin:0 0 8px}
.msg{border:1px solid var(--ink3);border-radius:10px;padding:14px;margin:0 0 18px}
.panel{border-top:1px solid var(--line);margin:4px 0 14px;padding:14px 0 0}
.panel ul{margin:0;padding-left:22px}.panel li{margin:0 0 10px}
.draft{display:inline-block;border:1px dashed var(--ink3);border-radius:6px;padding:2px 10px;font-size:16px;font-weight:700;margin:0 0 10px}
.hits{list-style:none;margin:8px 0 0;padding:0}.hits li{margin:0 0 8px}
.hits button{width:100%;min-height:48px;padding:8px 14px;text-align:left;font:inherit;color:var(--ink);background:var(--paper);
border:1px solid var(--ink3);border-radius:10px;cursor:pointer}
.rule{border-top:1px solid var(--line);padding-top:12px;margin:0}
details.fold{border-top:1px solid var(--line);margin-top:14px}
details.fold+details.fold{margin-top:0}
details.fold summary{min-height:48px;display:flex;align-items:center;gap:8px;font-weight:700;cursor:pointer;list-style:none}
details.fold summary::-webkit-details-marker{display:none}
details.fold summary::after{content:"Show";margin-left:auto;font-weight:400;text-decoration:underline}
details.fold[open] summary::after{content:"Hide"}
details.fold .in{padding:0 0 14px}
.ans{font-size:22px;line-height:1.3;font-weight:700}
.fig{font-family:Fraunces,Georgia,serif;font-weight:600;font-size:44px;line-height:1.1;color:var(--green);margin:0 0 8px}
.verdict{margin-top:14px}
.wfs{display:flex;gap:28px;margin:16px 0 14px}
.wfs>div{flex:1;min-width:0;max-width:170px}
.wf{display:grid;grid-template-columns:repeat(10,minmax(0,1fr));gap:3px;margin:0 0 8px}
.wf i{display:block;aspect-ratio:1;border-radius:50%;background:var(--line)}
.wf.me i.on{background:var(--green)}.wf.en i.on{background:var(--ink2)}
.wfs b{display:block;line-height:1.25}
.wfs small{display:block;font-size:16px;color:var(--ink2);line-height:1.3;overflow-wrap:anywhere}
.plist{list-style:none;margin:12px 0 0;padding:0;background:var(--card);border:1px solid var(--line);border-radius:12px}
.plist li{padding:16px;border-top:1px solid var(--line)}.plist li:first-child{border-top:0}
.plist .lab{font-size:16px;font-weight:700;margin:0 0 4px}.plist .lab.best{color:var(--green)}
.plist .top{display:flex;justify-content:space-between;gap:6px 12px;align-items:baseline;flex-wrap:wrap}
.plist .nm{font-weight:700;line-height:1.3}
.plist .n10{font-size:20px;font-weight:700;font-variant-numeric:tabular-nums;white-space:nowrap}
.plist .n10 small{font-size:16px;font-weight:400;color:var(--ink2);margin-left:6px}
.plist .wh{font-size:16px;color:var(--ink2);margin:4px 0 8px}
.plist .na{font-size:16px;margin:0}
.bar{position:relative;height:12px;background:var(--line);border-radius:6px;margin:10px 0 4px}
.bar span{display:block;height:12px;background:var(--grey);border-radius:6px;min-width:2px}.bar.best span{background:var(--green)}
.bar em{position:absolute;top:-4px;width:2px;height:20px;background:var(--ink)}
.more{margin:16px 0}
ol.qs{margin:0 0 14px;padding-left:22px}ol.qs li{margin:0 0 10px}
ul.dont{margin:0 0 12px;padding-left:22px}ul.dont li{margin:0 0 10px}
#notes ul{padding-left:22px;margin:0 0 12px}#notes li{margin:0 0 10px}#notes h3{font-size:17px;margin:16px 0 8px}
fieldset{margin:0 0 20px;padding:0;border:0;min-width:0}
legend{padding:0;margin:0 0 8px;font-weight:700}
.opt{display:flex;align-items:center;gap:12px;min-height:48px;padding:6px 14px;margin:0 0 8px;border:1px solid var(--ink3);
border-radius:10px;cursor:pointer}
.opt input{width:22px;height:22px;margin:0;flex:none;accent-color:var(--ink)}
.priv{margin-top:24px;border-top:1px solid var(--line);padding-top:20px}
.priv .pcard{border:1px solid var(--line);border-radius:12px;padding:16px;margin:0 0 14px;background:var(--paper)}
.foot{margin:36px 0 0;border-top:1px solid var(--line);padding-top:20px;font-size:16px;color:var(--ink2)}
.foot p{margin:0 0 10px}.foot a{color:var(--ink2)}
.toast{position:fixed;left:50%;bottom:calc(20px + env(safe-area-inset-bottom,0px));transform:translateX(-50%);background:var(--ink);
color:var(--paper);padding:10px 16px;border-radius:999px;font-size:16px;opacity:0;pointer-events:none;transition:opacity .2s}
.toast.on{opacity:1}
@media (prefers-reduced-motion:reduce){.toast{transition:none}}
"""

JS = r"""(function(){"use strict";
var $=function(i){return document.getElementById(i)},D=JSON.parse($("scanData").textContent),place=null,shown=null,copyText="";
function emit(t,x){if(window.TWT)window.TWT.emit(t,x||{})}
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}
function n0(v){return Math.round(v).toLocaleString("en-GB")}
function f1(v){return v.toFixed(1)}
function scan(){return $("scan").value}
function toast(t){var e=$("toast");e.textContent=t;e.classList.add("on");setTimeout(function(){e.classList.remove("on")},2000)}
// The "in 100" rule, on the percentage as shown (one decimal place), in whole tenths of a percent so that no gap
// is lost to floating point. The same rule as in100() in web/scan_pages.py
function t10(p){return Math.round(p*10)}
function in100(p){var t=t10(p);return t<10?0:t>=990?100:Math.floor((t+5)/10)}
function lab100(p,cap){var n=in100(p);return n===0?(cap?"Fewer":"fewer")+" than 1 in 100":n===100?(cap?"Almost all":"almost all"):n+" in 100"}
function about100(p,cap){var n=in100(p);return n===0||n===100?lab100(p,cap):(cap?"About ":"about ")+lab100(p)}
// 100 dots, the filled ones for waits that had already lasted 6 weeks or more, with the same thing in words
function dots(p,cls,name){var t=t10(p),n=t<10?0:Math.floor((t+5)/10),h='<div><div class="wf '+cls+'" role="img" aria-label="'+esc(name)+": "+about100(p)
+" had already waited 6 weeks or more. "+n+' of 100 dots filled.">';for(var i=0;i<100;i++)h+="<i"+(i<n?' class="on"':"")+"></i>";
return h+"</div><b>"+lab100(p,true)+"</b><small>"+esc(name)+"</small></div>"}
function miles(a,b,c,d){var R=3958.8,t=Math.PI/180,x=(c-a)*t,y=(d-b)*t,h=Math.sin(x/2)*Math.sin(x/2)+Math.cos(a*t)*Math.cos(c*t)*Math.sin(y/2)*Math.sin(y/2);
return 2*R*Math.asin(Math.sqrt(h))}
function far(m){return m==null?"":m<1?"under 1 mile":n0(m)+(n0(m)==="1"?" mile":" miles")}
// Which scan: the 6-week card, the small print and the notes each have one copy per scan, made by the build
function setScan(){[].forEach.call(document.querySelectorAll("[data-scan]"),function(e){e.hidden=e.dataset.scan!==scan()})}
// The list: the nearest providers with a figure (within D.near_miles, but always the nearest D.near_min), plus the ones holding most of this area's waits, plus (for a search
// by name) the one searched for. Order: 150 or more waits, lowest exact share first; then small numbers, nearest
// first; then those with too few waits for a figure.
function pick(p){var sc=D.scans[scan()],local=p.sub?(sc.areas[p.sub]||[]):[],all=[];
Object.keys(sc.w).forEach(function(c){var b=D.providers[c],w=sc.w[c];
all.push({c:c,b:b,n:w[0],x:w[0]?w[1]/w[0]:0,pct:w[2],d:b.la==null?null:miles(p.lat,p.lon,b.la,b.lo)})});
var byD=all.filter(function(r){return r.pct!=null&&r.d!=null}).sort(function(a,b){return a.d-b.d}),have={};
var rows=byD.filter(function(r,i){return i<D.near_min||r.d<=D.near_miles}).slice(0,D.nearest);
rows.forEach(function(r){have[r.c]=1});
all.forEach(function(r){if((local.indexOf(r.c)>=0||r.c===p.code)&&!have[r.c]){rows.push(r);have[r.c]=1}});
// A provider with sites in several places has no one address, so it can't be called near anyone: shown, not put in order
rows.forEach(function(r){r.g=r.pct==null?2:(r.n<D.rank_min||r.d==null)?1:0});
rows.sort(function(a,b){if(a.g!==b.g)return a.g-b.g;if(a.g)return(a.d==null?1e9:a.d)-(b.d==null?1e9:b.d);
return a.x-b.x||(a.d==null?1e9:a.d)-(b.d==null?1e9:b.d)||a.b.n.localeCompare(b.b.n)});
// The lead place, the one the answer is about. For a search by name: the one searched for. For a postcode: the provider
// holding more of the visitor's sub-area's waits than any other (the first of the area's list; main=true), if it has a
// figure and isn't level with the second. Otherwise the nearest listed place with a figure, small numbers or not.
// Never the nearest by distance first: in Sheffield that picks Sheffield Children's.
var mine=null,main=false;
if(p.code)mine=rows.filter(function(r){return r.c===p.code&&r.pct!=null})[0]||null;
else{if(local.length&&sc.tie.indexOf(p.sub)<0)mine=rows.filter(function(r){return r.c===local[0]&&r.pct!=null})[0]||null;main=!!mine;
if(!mine)rows.forEach(function(r){if(r.pct!=null&&r.d!=null&&(!mine||r.d<mine.d))mine=r})}
// The other places in order (150 or more waits, one address) within the near limit, and how many of them had a share
// lower than the lead place's by at least D.fewer_gap tenths of a percent. No place is named as a winner.
var others=mine?rows.filter(function(r){return r.g===0&&r.c!==mine.c&&r.d<=D.near_miles}):[];
var fewer=others.filter(function(r){return t10(mine.pct)-t10(r.pct)>=D.fewer_gap}).length;
return{rows:rows,mine:mine,main:main,others:others,fewer:fewer,fair:!!mine}}
function leadLabel(R){return place.code?"The one you searched for":R.main?"Where people from your area most often wait":"The nearest to you"}
// The lead place's row is never folded away behind "Show more": the answer points at it
function row(r,R,E,i){var b=r.b,mine=R.mine&&r.c===R.mine.c,h="<li"+(i>=D.first_rows&&!mine?' class="x" hidden':"")+">";
if(mine)h+='<p class="lab best">'+leadLabel(R)+"</p>";
else if(place.code&&r.c===place.code)h+='<p class="lab">The one you searched for</p>';
h+='<div class="top"><span class="nm">'+esc(b.n)+"</span>";
if(r.pct!=null)h+='<span class="n10">'+lab100(r.pct,true)+"<small>"+f1(r.pct)+"%</small></span>";
h+="</div>";
var wh=[b.t,far(r.d)].filter(Boolean).join(" - ");
if(r.d==null)wh=(b.m?"Sites in several places":"We hold no address for it")+", so no distance and not put in order";
if(b.k)wh+=(wh?". ":"")+"Not an NHS trust: another provider seeing NHS patients";
if(r.g===1&&r.n<D.rank_min)wh+=(wh?". ":"")+"Small numbers: fewer than "+D.rank_min+" waits, so not put in order";
if(wh)h+='<p class="wh">'+esc(wh)+"</p>";
if(r.pct==null)h+='<p class="na">Not available. Too few waits to give a fair figure.</p>';
else h+='<div class="bar'+(mine?" best":"")+'"><span style="width:'+f1(r.pct)+'%"></span><em style="left:'+f1(E.pct)+'%"></em></div>';
return h+"</li>"}
function render(){var s=scan(),sc=D.scans[s],E=sc.eng,M=D.meta,R=pick(place),there=place.code?"there":"you",h="";
var how='<details class="fold"><summary>How to read this</summary><div class="in"><p><b>We can\'t tell you how long you will wait.</b> That isn\'t in the figures the NHS publishes.</p>'+$("howBody").innerHTML
+"<p>Each figure covers a whole NHS trust, so hospitals in the same trust show the same number. Someone waiting for two scans is counted twice.</p></div></details>";
var Mi=R.mine;
if(Mi){var d=t10(Mi.pct)-t10(E.pct),cmp=Math.abs(d)<D.same_gap?"About the same as across England":d<0?"Fewer than across England":"More than across England",k=R.others.length,f=R.fewer;
var small=Mi.n<D.rank_min?" It had fewer than "+D.rank_min+" waits, so its figure can swing on small numbers.":"";
var oB=k===1?"The one other place near "+there:f===k?"All "+k+" other places near "+there:(f?f+" of the ":"None of the ")+k+" other places near "+there;
var oT=f?" had fewer people waiting that long. See the list below.":k===1?" did not have clearly fewer people waiting that long.":" had clearly fewer people waiting that long.";
h+='<section class="card" aria-label="The answer"><p class="ans">'+(place.code?"The one you searched for is "+esc(Mi.b.n)+".":R.main?"More people from your area are waiting for "+esc(sc.a)+" at "+esc(Mi.b.n)+" than anywhere else.":"The nearest to you is "+esc(Mi.b.n)+".")+"</p>";
h+='<p class="fig">'+about100(Mi.pct,true)+"</p><p>people waiting for "+esc(sc.a)+" there had already waited 6 weeks or more."+small+"</p>";
h+='<p class="verdict"><b>'+cmp+",</b> where it was "+about100(E.pct)+".</p>";
h+='<div class="wfs">'+dots(Mi.pct,"me",Mi.b.n)+dots(E.pct,"en","Across England")+"</div>";
if(k)h+="<p><b>"+oB+"</b>"+oT+"</p>";
h+='<p class="sm">The exact figures: '+f1(Mi.pct)+"% of "+n0(Mi.n)+" "+esc(sc.a.replace(/^an? /,""))+" waits at "+esc(Mi.b.n)+"; "+f1(E.pct)+"% of "+n0(E.n)+" across England. End of "+esc(M.month)+". Source: NHS England."
+(k?" We say a place had fewer when the gap is at least "+D.fewer_gap/10+" in 100.":"")+"</p>";
if(Mi.b.k)h+='<p class="sm">This is not an NHS trust. Providers like it often see different patients from a general hospital, so the figures are not like for like.</p>';
h+=how+"</section>";
copyText=sc.name+" waits near "+(place.code?place.label:"me")+", from The Waiting Times\n\nHow many people waiting for "+sc.a+" had already waited 6 weeks or more, at the end of "+M.month+":\n"
+"- "+Mi.b.n+(place.code?" (the one searched for)":R.main?" (more people from my area are waiting here than anywhere else)":" (the nearest to me)")+": "+about100(Mi.pct)+" ("+f1(Mi.pct)+"% of "+n0(Mi.n)+" waits)\n"
+"- Across England: "+about100(E.pct)+" ("+f1(E.pct)+"% of "+n0(E.n)+" waits)\n"
+"- "+cmp+"\n"
+(k?"- "+oB.replace(/ you$/," me")+oT.replace(" See the list below.","")+"\n":"")
+"\nWe can't tell you how long you will wait. That isn't in the figures the NHS publishes. Each figure covers a whole NHS trust or provider, and someone waiting for two scans is counted twice.\n\n"
+"Source: "+M.source+", "+M.month+"."}
else{copyText="";h+='<section class="card" aria-label="The answer"><p><b>We don\'t have a fair figure for '+(place.code?esc(place.label):"the places closest to you")+".</b> "
+(place.code?"It":"They")+" had too few waits for this scan to give one. Here are the nearest places that do have a figure.</p>"+how+"</section>"}
h+='<section class="sec" aria-labelledby="listH"><h2 id="listH">NHS trusts and other providers near '+there+'</h2><p class="sm">How many in every 100 people waiting for '+esc(sc.a)
+" had already waited 6 weeks or more. Fewest first. "+esc(M.month)+". The dark mark on each bar is England overall.</p>";
h+='<ul class="plist">'+R.rows.map(function(r,i){return row(r,R,E,i)}).join("")+"</ul>";
if(R.rows.length>D.first_rows)h+='<p class="more"><button type="button" class="btn ghost wide" id="more">Show more</button></p>';
h+='<p class="sm" style="margin-top:16px">Each figure covers a whole NHS trust, the organisation that runs one or more hospitals, or one independent provider. Hospitals in the same trust show the same figure, and we can\'t tell which hospital does the scan.</p>'
+'<p class="sm">Places with fewer than '+D.rank_min+" waits come after the rest, nearest first, because their figures swing on small numbers. So do providers with no single address. Distances are a straight line to each trust's main address, not a travel distance.</p></section>";
$("out").innerHTML=h;$("cpS").hidden=!copyText;shown={count:R.rows.length,fair:R.fair};
var m=$("more");if(m)m.addEventListener("click",function(){[].forEach.call(document.querySelectorAll(".plist .x"),function(e){e.hidden=false});m.parentNode.hidden=true;emit("show-more",{scan:scan()})});
return R}
function view(after){["six","search"].forEach(function(i){$(i).hidden=after});
["sum","out","do","dont","fb"].forEach(function(i){$(i).hidden=!after});if(!after){$("notes").hidden=true}}
function results(label,how){clearState();var R=render();$("sumT").textContent=D.scans[scan()].name+" near "+label;view(true);
emit("lookup",{result:R.fair?"found":"no-fair-figure",scan:scan(),how:how});emit("results",{count:R.rows.length,scan:scan()});
var t=$("top");if(t.scrollIntoView)t.scrollIntoView({block:"start"});$("sum").focus()}
function clearState(){$("state").innerHTML="";$("pcErr").hidden=true;$("pc").classList.remove("bad");$("pc").removeAttribute("aria-invalid")}
function state(t){$("state").innerHTML='<div class="msg">'+t+"</div>"}
var FULL=/^[A-Z]{1,2}\d[A-Z\d]?\d[A-Z]{2}$/,PLACES={"Scotland":"Scotland","Wales":"Wales","Northern Ireland":"Northern Ireland","Channel Islands":"the Channel Islands","Isle of Man":"the Isle of Man"};
async function lookup(){clearState();var raw=$("pc").value.trim().toUpperCase().replace(/\s+/g,""),result,a={};
if(!FULL.test(raw))result="not-recognised";else{$("go").disabled=true;
try{var r=await fetch("/.netlify/functions/postcode",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({postcode:raw,near:true}),signal:AbortSignal.timeout(5000)});
a=r.ok?await r.json():{result:"service-down"};result=a.result;
if(result==="found"&&(typeof a.lat!=="number"||typeof a.lon!=="number"))result="service-down"}
catch(e){result="service-down"}finally{$("go").disabled=false}}
if(result==="found"){place={sub:a.sub,lat:a.lat,lon:a.lon};return results(raw.slice(0,-3),"postcode")}
place=null;emit("lookup",{result:result,scan:scan(),how:"postcode"});
if(result==="not-recognised"){$("pcErr").hidden=false;$("pc").classList.add("bad");$("pc").setAttribute("aria-invalid","true");$("pc").focus();return}
if(result==="outside-england")state("<p><b>That postcode is "+(PLACES[a.country]?"in "+PLACES[a.country]:"outside England")+".</b> Our figures cover NHS England only, so we can't show waits near you. Sorry about that.</p><p><a href=\"#six\">See the figures for England</a></p>");
else state("<p><b>Our postcode lookup isn't working right now.</b> Please try again in a few minutes. The figures for England are still shown below.</p>");
var s=$("state");if(s.scrollIntoView)s.scrollIntoView({block:"center"})}
$("go").addEventListener("click",lookup);$("pc").addEventListener("keydown",function(e){if(e.key==="Enter")lookup()});
$("scan").addEventListener("change",function(){setScan();hits();emit("choice",{control:"scan",value:scan()})});
$("chg").addEventListener("click",function(e){e.preventDefault();view(false);$("search").scrollIntoView({block:"start"});$("scan").focus()});
// "Not sure which scan?" and the search by trust name: two panels inside the search card
$("whichL").addEventListener("click",function(){var p=$("which"),open=p.hidden;p.hidden=!open;this.setAttribute("aria-expanded",open?"true":"false");if(open)emit("scan-help")});
$("nameL").addEventListener("click",function(){var p=$("byName"),open=p.hidden;p.hidden=!open;this.setAttribute("aria-expanded",open?"true":"false");if(open)$("nm").focus()});
function hits(){var q=$("nm").value.trim().toLowerCase(),sc=D.scans[scan()],out=[];
if(q.length>=3)Object.keys(sc.w).forEach(function(c){var b=D.providers[c];if(b.la!=null&&b.n.toLowerCase().indexOf(q)>=0)out.push([c,b.n])});
out.sort(function(a,b){return a[1].localeCompare(b[1])});
$("hits").innerHTML=out.slice(0,8).map(function(o){return'<li><button type="button" data-code="'+esc(o[0])+'">'+esc(o[1])+"</button></li>"}).join("");
$("noHit").hidden=!(q.length>=3&&!out.length)}
$("nm").addEventListener("input",hits);
$("hits").addEventListener("click",function(e){var b=e.target.closest("button");if(!b)return;var v=D.providers[b.dataset.code];
place={code:b.dataset.code,label:v.n,lat:v.la,lon:v.lo};results(v.n,"trust")});
$("cpS").addEventListener("click",function(){function ok(){toast("Copied");emit("summary-copied",{scan:scan()})}
if(navigator.clipboard)navigator.clipboard.writeText(copyText).then(ok,function(){prompt("Copy this",copyText)});else prompt("Copy this",copyText)});
$("notesL").addEventListener("click",function(){var n=$("notes"),open=n.hidden;n.hidden=!open;this.setAttribute("aria-expanded",open?"true":"false");if(open){emit("notes-open");n.focus()}});
// Feedback: three answers, sent as counts. Nothing typed, nothing about the visitor
function val(n){var r=document.querySelector('input[name="'+n+'"]:checked');return r?r.value:"none"}
$("send").addEventListener("click",function(){var u=val("useful"),st=val("stage"),pv=val("private");
if(u==="none"&&st==="none"&&pv==="none"){$("fbErr").hidden=false;return}
emit("feedback",{useful:u,stage:st,private:pv});$("fbForm").hidden=true;$("fbThanks").hidden=false;
var p=$("priv");if(p&&(pv==="yes"||pv==="maybe")){p.hidden=false;emit("private-shown")}$("fbThanks").focus()});
var tm=$("tellMore");if(tm)tm.addEventListener("click",function(){emit("tell-us-more")});
var pl=$("privLink");if(pl)pl.addEventListener("click",function(){emit("private-link")});
// The search card coming into view, counted once per visit (a flag for this tab only; it holds nothing about the visitor)
if("IntersectionObserver" in window){var seen=new IntersectionObserver(function(es){es.forEach(function(e){if(!e.isIntersecting)return;seen.disconnect();
var done=false;try{done=sessionStorage.getItem("twt.scanSeen")==="1";sessionStorage.setItem("twt.scanSeen","1")}catch(x){}
if(!done)emit("search-seen")})},{threshold:1});seen.observe($("seH"))}
setScan();
})();"""


def in10(pct):
    """The "in 10" rule on a percentage shown to one decimal place: 0 means "fewer than 1 in 10", 10 means "almost
    all". Whole-number arithmetic on tenths of a percent, so 15.0 rounds up and 14.9 down with no floating point in it."""
    tenths = round(pct * 10)
    return 0 if tenths < 50 else 10 if tenths >= 950 else (tenths + 50) // 100


def in10_words(pct, capital=False):
    n = in10(pct)
    return (("Fewer" if capital else "fewer") + " than 1 in 10" if n == 0
            else ("Almost all" if capital else "almost all") if n == 10 else f"{n} in 10")


def in100(pct):
    """The "in 100" rule on a percentage shown to one decimal place: 0 means "fewer than 1 in 100", 100 means "almost
    all", anything else is the nearest whole number. Whole-number arithmetic on tenths of a percent, so 7.5 rounds up
    and 7.4 down with no floating point in it."""
    tenths = round(pct * 10)
    return 0 if tenths < 10 else 100 if tenths >= 990 else (tenths + 5) // 10


def in100_words(pct, capital=False, about=False):
    n = in100(pct)
    if n == 0:
        return ("Fewer" if capital else "fewer") + " than 1 in 100"
    if n == 100:
        return "Almost all" if capital else "almost all"
    return (("About " if capital else "about ") if about else "") + f"{n} in 100"


def load():
    """The kitchen's files, refused unless every one of their checks passed and they are for the same month."""
    out = {}
    for slug in SCANS:
        path = DATA_DIR / f"{slug}.json"
        if not path.exists():
            raise SystemExit(f"scan-waits: {path.name} is missing. Run kitchen/scan_waits.py.")
        d = json.loads(path.read_text())
        failed = [c["check"] for c in d["checks"] if c["status"] != "PASS"]
        if failed or len(d["checks"]) < 8:
            raise SystemExit(f"scan-waits: {path.name} hasn't passed its checks ({failed or 'checks missing'}). Run kitchen/scan_waits.py.")
        out[slug] = d
    if len({d["meta"]["month"] for d in out.values()}) != 1:
        raise SystemExit("scan-waits: the scans' files are for different months. Run kitchen/scan_waits.py.")
    return out


def page_data(ds):
    """What the page needs in the browser. A provider's name, town and place once; then, for each scan, its waits,
    how many had lasted six weeks or more (for sorting on the exact share) and the kitchen's share to one decimal
    place (what the page shows; None under the kitchen's 50-wait minimum)."""
    providers, scans = {}, {}
    for slug, d in ds.items():
        areas = {sub: [code for code, _ in a["providers"]] for sub, a in d["areas"].items()}
        # Areas whose first two providers hold exactly the same number of its waits: there the page can't say "more
        # than anywhere else", so it leads with the nearest instead
        tie = sorted(sub for sub, a in d["areas"].items() if len(a["providers"]) > 1 and a["providers"][0][1] == a["providers"][1][1])
        keep = {c for codes in areas.values() for c in codes} | {c for c, p in d["providers"].items() if p["pct_6_plus"] is not None}
        w = {}
        for c, p in d["providers"].items():
            if c not in keep:
                continue
            w[c] = [p["waiting"], p["six_plus"], p["pct_6_plus"]]
            providers[c] = {"n": p["name"], "k": int(p["kind"] == "independent"), "t": p["town"], "la": p["lat"],
                            "lo": p["lon"], "m": int(p["many_sites"])}
        m = d["meta"]
        scans[slug] = {"name": m["test_name"], "a": m["a_test"], "eng": {"pct": d["england"]["pct_6_plus"], "n": d["england"]["waiting"]}, "w": w,
                       "areas": areas, "tie": tie}
    m = next(iter(ds.values()))["meta"]
    return {"meta": {"month": m["month_label"], "source": SOURCE_SHORT}, "nearest": NEAREST, "near_miles": NEAR_MILES, "near_min": NEAR_MIN, "rank_min": RANK_MIN,
            "first_rows": FIRST_ROWS, "fewer_gap": round(FEWER_GAP * 10), "same_gap": round(SAME_GAP * 10),   # in tenths of a percent
            "providers": providers, "scans": scans}


def queue_svg(n, a_test):
    """Ten people in a queue, n of them highlighted in clay (the chart for the 6-week card)."""
    figs = "".join(f'<circle cx="{14 + i * 28}" cy="8" r="7" fill="{"#D85A30" if i < n else "#B4B2A9"}"/>'
                   f'<path d="M{4 + i * 28} 46V30a10 10 0 0 1 20 0v16z" fill="{"#D85A30" if i < n else "#B4B2A9"}"/>' for i in range(10))
    if n == 0:
        alt = f"Ten people in a queue for {a_test}. None is highlighted: fewer than 1 in 10 had already been waiting 6 weeks or more."
    elif n == 10:
        alt = f"Ten people in a queue for {a_test}. All are highlighted: almost all had already been waiting 6 weeks or more."
    else:
        alt = (f"Ten people in a queue for {a_test}. {n} {'is' if n == 1 else 'are'} highlighted, for the {n} in 10 who had "
               "already been waiting 6 weeks or more.")
    return f'<svg class="queue" role="img" aria-label="{esc(alt)}" viewBox="0 0 280 46" width="280" height="46">{figs}</svg>'


def six_week_body(d):
    """The 6-week card's body for one scan: the sentence, the ten people, the caption and the footnote."""
    m, e = d["meta"], d["england"]
    n, month = in10(e["pct_6_plus"]), m["month_label"].split()[0]
    if n == 0:
        say, cap = "Fewer than <b>1 in 10</b>", "<b>Fewer than 1 in 10</b> had been waiting 6 weeks or more. The others had been waiting less than that so far."
    elif n == 10:
        say, cap = "<b>Almost all</b>", "<b>Almost all</b> had been waiting 6 weeks or more."
    else:
        say = f"About <b>{n} in 10</b>"
        cap = f"<b>{n} in 10</b> had been waiting 6 weeks or more. The other {10 - n} had been waiting less than that so far."
    return (f'<div data-scan="{m["slug"]}"><p>Across England, imagine everyone in the queue for {esc(m["a_test"])} at the end of '
            f'{esc(month)}*. {say} of them had already been waiting 6 weeks or more.</p>{queue_svg(n, m["a_test"])}<p>{cap}</p>'
            f'<p class="sm">* {esc(m["month_label"])} is the latest month the NHS has published.'
            f'{" These figures do not include pregnancy scans." if m["slug"] == "ultrasound" else ""}</p></div>')


def numbers_line(d):
    m, e = d["meta"], d["england"]
    return (f'<p class="sm rule" data-scan="{m["slug"]}">The numbers: {e["pct_6_plus"]:.1f}% of {e["waiting"]:,} waits, England, end of '
            f'{esc(m["month_label"])}. Someone waiting for two scans is counted twice. Source: {esc(SOURCE_SHORT)}.</p>')


def notes(d):
    """V1's full "What this doesn't tell you" and "What the figures mean", for one scan. Kept as V1 had them, except
    that the two lines about the median are gone (V2 doesn't show one) and the list's rules are worded as V2 shows them."""
    m, e, c = d["meta"], d["england"], d["counts"]
    a, name, month = esc(m["a_test"]), esc(m["test_name"]), esc(m["month_label"])
    no_address = c["with_a_figure_but_no_address"]
    missing = (f" {len(no_address)} providers with a figure can't be placed near anyone, because they have sites in several "
               f"places or we hold no address for them. Each is listed only for areas that have 5% or more of their waits "
               f"there." if no_address else "")
    differs = c["figure_differs_from_nhs_england_provider_table"]
    nonc = (f" Each provider's figure counts every wait there. NHS England's own provider table leaves out waits that the NHS "
            f"in England doesn't pay for, such as those of patients from Wales. So for {len(differs)} of the {c['providers_with_a_figure']} "
            "providers with a figure, ours differs from theirs." if differs else "")
    not_pregnancy = (" NHS England's name for this test is non-obstetric ultrasound: it does not include pregnancy scans."
                     if m["slug"] == "ultrasound" else "")
    return f"""<div data-scan="{m['slug']}">
<h3>What this doesn't tell you</h3>
<ul>
<li><b>How soon you'd be seen.</b> The figures show how long waits that were still open at the end of {month} had lasted so far. They are not a forecast of anyone's own wait.</li>
<li><b>How many people.</b> These are waits, not people. Someone waiting for two scans counts twice.</li>
<li><b>How long results take.</b> The figure is the wait for the scan only.</li>
<li><b>The rest of the wait.</b> A scan is one part of a longer wait. Getting referred comes before it. Results and any treatment come after.</li>
<li><b>What's happened since.</b> The figures are for {month} and will have moved. NHS England can also revise them.</li>
<li><b>Which hospital.</b> Each figure covers a whole provider, usually an NHS trust (the organisation that runs one or more hospitals). We can't tell which of its hospitals does the scans. Distances are to its main address.</li>
<li><b>Urgent or routine.</b> Every {name} wait is counted together.</li>
<li><b>Why.</b> Waits differ from place to place. These figures don't show why.</li>
</ul>
<h3>What the figures mean</h3>
<ul>
<li><b>Share that had lasted six weeks or more.</b> {esc(m['definitions']['pct_6_plus'])} This is NHS England's own measure for each provider.{nonc}{not_pregnancy} NHS England's standard is that less than 1% of waits should last six weeks or more.</li>
<li><b>In 100.</b> The share rounded to the nearest whole number, so 7.7% is "about 8 in 100". Under 1% we say "fewer than 1 in 100", and 99% or more "almost all". The exact percentage is shown beside it, and the list is in order of the exact share.</li>
<li><b>In 10.</b> For England's overall figure we also say it in 10: the share divided by ten and rounded to the nearest whole number, so 19.6% is "about 2 in 10". Under 5% we say "fewer than 1 in 10", and 95% or more "almost all".</li>
<li><b>The place we show first.</b> For a postcode, the provider with more of your NHS area's waits for this scan than any other. Your NHS area is the local NHS commissioning area your postcode is in. If that provider has no figure, we show the nearest one that has. For a search by name, the one you searched for.</li>
<li><b>Fewer, more or about the same.</b> We say a place is about the same as England when the two shares are less than {SAME_GAP:g} in 100 apart. We say another place near you had fewer when its share is lower by at least {FEWER_GAP:g} in 100. That count covers places within {NEAR_MILES} miles that had {RANK_MIN} or more waits.</li>
<li><b>England.</b> There were {e['waiting']:,} waits for {a} at the end of {month}, and {e['pct_6_plus']:.1f}% had lasted six weeks or more. The counts and the share match NHS England's published England figures.</li>
<li><b>Who is listed.</b> Up to {NEAREST} of the providers nearest to you that had {m['min_waiting']} or more waits: those within {NEAR_MILES} miles, and always the nearest {NEAR_MIN}, however far. Plus any others that hold many of your area's waits. With fewer than {m['min_waiting']}, a share can swing on a handful of waits, so we show "not available". With fewer than {RANK_MIN}, we show the figure, say "small numbers" and don't put it in order. {c['providers_with_a_figure']} of {c['providers_with_anyone_waiting']} providers have a figure. They hold {c['share_of_waits_at_providers_with_a_figure']:.1f}% of the waits.{missing}</li>
<li><b>Providers that are not NHS trusts.</b> Some NHS scans are done by other providers: independent companies and, in a few places, GP practices and community services. Their figures count NHS-funded waits only. They and specialist hospitals often see different patients from a general hospital, so their figures are not like for like.</li>
<li><b>Near you.</b> A straight line from the rough location of your postcode to each provider's main address. It is not a travel distance.</li>
</ul>
</div>"""


def clinical_label():
    """The draft label while the clinical wording is unapproved; the byline once it is. Never both, never a byline on a draft."""
    if not CLINICAL_COPY_APPROVED:
        return DRAFT_LABEL, ""
    if not CLINICAL_AUTHOR.strip():
        raise SystemExit("scan-waits: CLINICAL_COPY_APPROVED is True but CLINICAL_AUTHOR is empty. The byline needs the doctor's name.")
    return "", (f'<p class="sm">Written by {esc(CLINICAL_AUTHOR)}, a practising doctor. General information, not personal '
                "medical advice.</p>")


def private_block(draft):
    """The private follow-up, shown after Send to people who answered Yes or Maybe. Not in the page unless switched on."""
    if not SHOW_PRIVATE_PROVIDER:
        return ""
    checks = "".join(f"<li>{esc(t)}</li>" for t in CLINICAL_PRIVATE_CHECKS)
    return f"""<div class="priv" id="priv" hidden>
<p class="eyebrow">You said you'd consider a private scan</p>
<h2>For your information: one place to look at prices</h2>
<div class="pcard"><p><b>Scan.com</b></p>
<p>Scan.com is a private company where you can book scans such as MRI, CT and ultrasound at centres around the UK. You pay for these yourself.</p>
<p><a class="btn ghost" id="privLink" href="https://uk.scan.com/" target="_blank" rel="noopener nofollow">See private scan prices on Scan.com</a></p>
<p class="sm">Opens another website. We are not paid for this link, and we have not checked their service or prices.</p>
<p class="sm">The people who run this site work for Simplyhealth, which offers Scan.com to its members.</p></div>
<h3>What to check before paying for a scan</h3>{draft}
<ol class="qs">{checks}</ol>
<p>This is for information. It is not a recommendation to go private, and it is not medical advice.</p>
<p><a href="#top">Back to hospitals near you</a></p>
</div>"""


def next_due(month, today=None):
    """"Next figures due 10 December 2026." from NHS England's calendar, or nothing if we don't hold the date or it has passed."""
    due = NEXT_FIGURES_DUE.get(month)
    if not due or date.fromisoformat(due) < (today or date.today()):
        return ""
    return f" Next figures due {datetime.strptime(due, '%Y-%m-%d').strftime('%-d %B %Y')}."


def launch_blockers(month=None):
    """What still stops this page going live. The build prints these; the page stays unlinked and noindex regardless."""
    out = []
    if not CLINICAL_COPY_APPROVED:
        out.append("CLINICAL_COPY_APPROVED is False: the clinical wording is a draft awaiting Macarena's review.")
    if not FEEDBACK_FORM_URL:
        out.append('FEEDBACK_FORM_URL is empty: the "Tell us more in your own words" link is left out.')
    if not THRESHOLDS_DECIDED:
        out.append(f'The thresholds await Paul\'s decision: "fewer" is a gap of at least {FEWER_GAP:g} in 100 (FEWER_GAP) and '
                   f'"about the same as England" is within {SAME_GAP:g} in 100 (SAME_GAP). Both are Claude\'s guesses.')
    if month and not next_due(month):
        out.append(f'No confirmed "Next figures due" date for the month after {month}: the sentence is left out.')
    return out


def page(ds, base_url, forms="", today=None):
    first = ds[SCANS[0]]
    m = first["meta"]
    url = f"{base_url.rstrip('/')}/scan-waits/"
    title = "How do scan waits near you compare?"
    desc = ("How many waits for an MRI, CT or ultrasound scan had already lasted 6 weeks or more at NHS trusts near you, "
            f"compared with England, from NHS England's figures for {m['month_label']}. Not a prediction of your own wait.")
    data = json.dumps(page_data(ds), separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")
    css = re.sub(r"\s*\n\s*", "", CSS)
    options = "".join(f'<option value="{s}">{esc(SELECT_LABEL[s])}</option>' for s in SCANS)
    draft, byline = clinical_label()
    scan_lines = "".join(f"<li><b>{esc(n)}</b> - {esc(t)}</li>" for n, t in (CLINICAL_SCAN_LINES[s] for s in SCANS))
    questions = "".join(f"<li>{esc(q)}</li>" for q in CLINICAL_QUESTIONS)
    tell_more = (f'<p><a class="lnk" id="tellMore" href="{esc(FEEDBACK_FORM_URL)}" target="_blank" rel="noopener">Tell us more in '
                 "your own words (optional)</a></p>" if FEEDBACK_FORM_URL else "")

    def radios(name, opts):
        return "".join(f'<label class="opt"><input type="radio" name="{name}" value="{v}"><span>{esc(t)}</span></label>' for v, t in opts)

    return f"""<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="robots" content="noindex, nofollow">
<title>{esc(title)} | The Waiting Times</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(url)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="The Waiting Times">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(url)}">
<meta name="theme-color" content="#F7F1E6">
{FONTS}
<style>{css}</style>
<link rel="icon" href="/assets/mark.svg" type="image/svg+xml">
<script src="/assets/track.js" defer></script>
</head>
<body data-page="scan-waits" data-area="none" data-post-tags="{esc(POST_TAGS)}">
<a class="skip" href="#main">Skip to content</a>
<header class="mast"><a href="/">The Waiting Times</a></header>
<div class="wrap" id="top">
  <p class="eyebrow">Scan waits</p>
  <h1>{esc(title)}</h1>
  <div class="sumrow" id="sum" tabindex="-1" hidden><span id="sumT"></span><a href="#search" id="chg">Change</a></div>
  <main id="main">
    <section class="card search" id="search" aria-labelledby="seH">
      <h2 class="big" id="seH">Check the NHS trusts near you</h2>
      <div id="state" aria-live="polite"></div>
      <div class="fld"><label for="scan">Which scan</label>
        <select id="scan">{options}</select>
        <button type="button" class="lnk" id="whichL" aria-expanded="false" aria-controls="which">Not sure which scan? See what each one is</button>
        <div class="panel" id="which" hidden>
          <p><b>Not sure which scan it is?</b> The name is on the referral letter or text. If you don't have it yet, your GP surgery can tell you.</p>
          {draft}
          <ul>{scan_lines}</ul>
        </div>
      </div>
      <div class="fld"><label for="pc">Your postcode</label>
        <p class="err" id="pcErr" role="alert" hidden>We couldn't find that postcode. Check it and try again.</p>
        <input type="text" id="pc" autocomplete="postal-code" maxlength="9" spellcheck="false" aria-describedby="pcHelp">
        <p class="sm" id="pcHelp" style="margin:8px 0 0">We don't store your postcode.</p>
      </div>
      <button type="button" class="btn wide" id="go">Show waits near me</button>
      <p style="margin:10px 0 0"><button type="button" class="lnk" id="nameL" aria-expanded="false" aria-controls="byName">Already referred? Search by NHS trust name</button></p>
      <div class="panel" id="byName" hidden>
        <label for="nm" style="display:block;font-weight:700;margin:0 0 8px">Name of the NHS trust or provider</label>
        <input type="text" id="nm" autocomplete="off" spellcheck="false" aria-describedby="nmHelp">
        <p class="sm" id="nmHelp" style="margin:8px 0 0">The figures don't say which hospital does a scan, so this searches by NHS trust, the organisation that runs the hospital. Its name is usually on your referral letter.</p>
        <ul class="hits" id="hits" aria-live="polite"></ul>
        <p id="noHit" hidden>We don't have a trust or provider with that name for this scan. Try part of the name, or use your postcode.</p>
      </div>
    </section>
    <section class="card" id="six" aria-labelledby="sixH">
      <p class="eyebrow" style="margin-bottom:8px">Across England</p>
      <h2 class="big" id="sixH">The NHS aims for almost everyone to have their scan within 6 weeks of being referred.</h2>
      {"".join(six_week_body(ds[s]) for s in SCANS)}
      <p style="margin-top:12px"><b>We can't tell you how long you will wait.</b> That isn't in the figures the NHS publishes.</p>
      <details class="fold" id="how"><summary>How to read this</summary><div class="in">
      <div id="howBody"><p><b>What we can show:</b> at the end of each month, the NHS counts every scan someone is still waiting for, and how long they have waited so far. We show how many had passed 6 weeks.</p>
      <p><b>Use it to</b> compare places and to ask your GP or hospital better questions.</p>
      <p><b>Don't use it as</b> a prediction of your own wait.</p></div>
      {"".join(numbers_line(ds[s]) for s in SCANS)}
      </div></details>
    </section>
    <div id="out" aria-live="polite" hidden></div>
    <section class="sec" id="do" aria-labelledby="doH" hidden>
      <h2 id="doH">What you can do with this</h2>
      {draft}
      <p>{esc(CLINICAL_QUESTIONS_INTRO)}</p>
      <ol class="qs">{questions}</ol>
      {byline}
      <button type="button" class="btn ghost" id="cpS">Copy a summary for your appointment</button>
    </section>
    <section class="sec" id="dont" aria-labelledby="dtH" hidden>
      <h2 id="dtH">What this doesn't tell you</h2>
      <ul class="dont">
        <li><b>How soon you'd be seen.</b> The figures show waits that were still open, not a forecast.</li>
        <li><b>How long results take.</b> The figure is for the scan only.</li>
        <li><b>Which hospital does the scan.</b> Each figure covers a whole trust.</li>
        <li><b>What's happened since.</b> The figures are for {esc(m['month_label'])}.</li>
      </ul>
      <button type="button" class="lnk" id="notesL" aria-expanded="false" aria-controls="notes">Read all the notes and definitions</button>
      <div id="notes" tabindex="-1" hidden>{"".join(notes(ds[s]) for s in SCANS)}</div>
    </section>
    <section class="card" id="fb" aria-labelledby="fbH" hidden>
      <h2 id="fbH">Was this useful?</h2>
      <div id="fbForm">
        <fieldset><legend>Did this help you?</legend>{radios("useful", [("yes", "Yes"), ("no", "No")])}</fieldset>
        <fieldset><legend>Where are you up to?</legend>{radios("stage", [("not-referred", "Not referred yet"), ("waiting", "Waiting for the scan"), ("results", "Had the scan, waiting for results"), ("someone-else", "Looking for someone else")])}</fieldset>
        <fieldset><legend>Would you consider paying for a private scan to be seen sooner? (optional)</legend>
          <p class="sm">We don't sell scans and no provider pays us. We're asking so we know what people want help with.</p>
          {radios("private", [("yes", "Yes, I'd look at prices"), ("maybe", "Maybe, if the wait was long"), ("no", "No, I'd stay with the NHS"), ("cannot-afford", "I couldn't afford to")])}</fieldset>
        <p class="err" id="fbErr" role="alert" hidden>Choose an answer first.</p>
        <button type="button" class="btn wide" id="send">Send</button>
        <p class="sm" style="margin:12px 0 0">We count the answers and keep nothing that identifies you.</p>
        {tell_more}
      </div>
      <div id="fbThanks" tabindex="-1" hidden><p><b>Thank you. That helps us.</b> Your answers have been counted. We kept nothing that identifies you.</p></div>
      {private_block(draft)}
    </section>
  </main>
  <footer class="foot">
    <p>Source: <a href="{esc(m['source_page'])}">{esc(SOURCE_SHORT)}</a>, {esc(m['month_label'])}. The figure is the share of waits at the end of the month that had lasted 6 weeks or more.</p>
    <p>Latest figures: {esc(m['month_label'])}, published {esc(m['published'])}.{esc(next_due(m['month'], today))}</p>
    <p>Trust addresses: NHS England, Organisation Data Service. Postcode locations: Office for National Statistics postcode data, through postcodes.io.</p>
    <p>{esc(OGL)}</p>
    <p>Independent. Not affiliated with or endorsed by the NHS.</p>
  </footer>
</div>
<div class="toast" id="toast" role="status"></div>
{forms}
<script type="application/json" id="scanData">{data}</script>
<script>{JS}</script>
</body>
</html>
"""


# A ?via= tag counts as a post arrival when it's one of the posts' own tags (web/data/posts.json) or this page's
POST_TAGS = ",".join([pl["via"] for p in json.loads((WEB / "data/posts.json").read_text())["posts"]
                      for pl in p["platforms"] if pl.get("via")] + ["linkedin-scan-waits"])


def build_scan(dist, base_url, forms=""):
    ds = load()
    out = dist / "scan-waits"
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(page(ds, base_url, forms))
    month = ds[SCANS[0]]["meta"]["month"]
    for b in launch_blockers(month):
        print(f"  scan-waits, not for launch yet: {b}")
    return month
