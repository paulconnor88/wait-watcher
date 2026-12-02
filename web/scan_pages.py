"""/scan-waits/: "How do scan waits near you compare?" Version 4 of the test page. Unlinked and noindex.

Built from docs/SCAN-WAITS-V2-BRIEF.md (written 2 December 2026; the brief calls itself "v2", this file was already at
version 3) and the two mock-ups in design-kit/scan-waits-v2/. Words lead; numbers and method sit underneath.

The start screen asks three things: a postcode (or a trust by name), which scan, and, optionally, what best describes
the visitor. The results lead with a sentence that rates the visitor's local trust against England, then, in green, the
best rated place nearby if one is clearly better. A box says why that trust was picked and lets the visitor confirm it
or choose their own. Then a three-bar chart, the list of places with a rating word and a five-step strip each, the
specialist trusts apart, what to ask, and feedback. Every figure is one version 3 already showed: nothing in
kitchen/scan_waits.py or the data files changed.

Where every figure comes from: data/scan-waits/<scan>.json, written by kitchen/scan_waits.py, which stops unless
England's waits, six-week count, share and median match NHS England's timeseries. Nothing here is typed by hand, and the
build stops if a file's checks didn't all pass.

The rows are NHS trusts and independent providers, not hospitals: NHS England's figures don't say which hospital does a
scan, so the page never names one as a place to get a scan (brief, "The list"; Paul, 18 November 2026).

The "in 100" rule (display only): the percentage as shown, to one decimal place, rounded to the nearest whole number,
so 0.9% reads "1 in 100" and under 0.5% reads "0 in 100". The exact percentage is always beside it, and rows are sorted
by the exact share, never the rounded figure. in100() here and in100() in the page's script are the same rule, and so
are rating() and rating(); tests/test_scan_pages.py holds them together.

The "in 10" rule (V2 brief) is for the England card only: the percentage as shown divided by 10 and rounded to the
nearest whole number. Below 5%: "fewer than 1 in 10", nothing highlighted. 95% or above: "almost all".

AWAITING PAUL'S DECISION, each behind a switch that launch_blockers() reports on every build:
  THRESHOLDS_DECIDED    FEWER_GAP, SAME_GAP and MUCH_GAP, the gaps behind "clearly better" and the five rating words.
  SPECIALISTS_APPROVED  SPECIALISTS, the hand-kept list of trusts taken out of the ranking. The data has no flag for it.
  COUNT_TRUST_CONFIRM   whether a tap on "Yes, that's it" is counted in the event log. Off: nothing is sent.
The "in 100" rounding and the wording per situation are also Paul's and Macarena's to confirm (see the brief).

Three more switches, all off or empty until Paul changes them. launch_blockers() lists what still stops a launch, and the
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
# ---- AWAITING PAUL'S DECISION: all three gaps are Claude's guesses (docs/SCAN-WAITS-V2-BRIEF.md, DECISION 1). They
# work on the percentages as shown, to one decimal place.
FEWER_GAP = 1.0           # another place is named as better only when its share is lower than the local trust's by at least this (1 in 100)
SAME_GAP = 2.0            # "about the same" as England: the two shares are less than this apart (2 in 100)
MUCH_GAP = 10.0           # "much better" or "much worse": the two shares are this far apart or more (10 in 100). Between the two: "slightly"
THRESHOLDS_DECIDED = False   # Paul sets this to True once he has settled the three numbers above
RATING_WORDS = {1: "Much better", 2: "Slightly better", 3: "About the same", 4: "Slightly worse", 5: "Much worse"}
# ---- AWAITING PAUL'S DECISION: specialist trusts (DECISION 2). NHS England's figures have no flag for these, so this is
# a hand-kept list, proposed by Claude from the names of the NHS trusts in the September 2026 data: children's, eye,
# cancer, orthopaedic, heart and chest, women's and neurological trusts. They are taken out of the ranking and out of
# any "better place" sentence, and listed apart. Keyed by NHS England's organisation code; the build stops if a code's
# name no longer contains the words given, so a code can't quietly come to mean another trust.
SPECIALISTS = {
    "RBS": ("Alder Hey Children", "children's care"),
    "RQ3": ("Birmingham Women's and Children", "women's and children's care"),
    "RP4": ("Great Ormond Street", "children's care"),
    "RCU": ("Sheffield Children", "children's care"),
    "RP6": ("Moorfields Eye", "eye care"),
    "RBV": ("Christie", "cancer care"),
    "REN": ("Clatterbridge Cancer", "cancer care"),
    "RPY": ("Royal Marsden", "cancer care"),
    "RAN": ("Royal National Orthopaedic", "bone and joint care"),
    "RL1": ("Robert Jones and Agnes Hunt Orthopaedic", "bone and joint care"),
    "RRJ": ("Royal Orthopaedic", "bone and joint care"),
    "RBQ": ("Liverpool Heart and Chest", "heart and chest care"),
    "RGM": ("Royal Papworth", "heart and lung care"),
    "REP": ("Liverpool Women", "women's care"),
    "RET": ("Walton Centre", "brain and nerve care"),
}
SPECIALISTS_APPROVED = False   # Paul sets this to True once he has approved the list above
COUNT_TRUST_CONFIRM = False    # DECISION 4: count taps on "Yes, that's it" in the event log. New tracking, so off until Paul says yes
STAGES = [("waiting", "I'm waiting for a scan"), ("not-referred", "I'm about to be referred"),
          ("someone-else", "I'm looking for someone else"), ("interested", "Just interested")]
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
#notes:focus,#fbThanks:focus,#fb2:focus,#chipsH:focus{outline:0}
border:1px solid var(--ink3);border-radius:10px}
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
.plist{list-style:none;margin:12px 0 0;padding:0;background:var(--card);border:1px solid var(--line);border-radius:12px}
.plist li{padding:16px;border-top:1px solid var(--line)}.plist li:first-child{border-top:0}
.plist .wh{font-size:16px;color:var(--ink2);margin:4px 0 8px}
.plist .na{font-size:16px;margin:0}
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
.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.e2{font-size:16px;letter-spacing:.04em;margin:0 0 8px}
.opt:has(input:checked){border:2px solid var(--green);font-weight:700}
legend .o{font-weight:400;color:var(--ink2)}
.chips{display:flex;flex-wrap:wrap;gap:8px}
.chip{min-height:48px;padding:6px 14px;border:1px solid var(--ink3);border-radius:999px;background:var(--card);color:var(--ink);
font-family:inherit;font-weight:700;font-size:16px;line-height:1.2;cursor:pointer;text-align:left}
.chip[aria-expanded=true]{border:2px solid var(--green)}
#edit{margin-top:12px;padding:16px}
.eh{display:block;font-weight:700;margin:0 0 8px}
.vb{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.btn.sm{padding:0 16px}.btn.on{border:2px solid var(--green);color:var(--green)}
#epc{max-width:150px;text-transform:uppercase}
.ans{font-size:24px;line-height:1.25;font-weight:700;margin:0 0 12px}.ans.g{color:var(--green)}
.verify{background:var(--paper);border:1px solid var(--line);border-radius:10px;padding:12px 14px;margin:0 0 14px}
.verify p{font-size:16px;margin:0 0 8px}.verify p:last-child{margin:0}
.chart{margin:4px 0 0;padding:16px 0 0;border-top:1px solid var(--line)}
.chart figcaption{font-weight:700;font-size:16px;line-height:1.4;margin:0 0 12px}
.cb{margin:0 0 12px}.cb p{font-size:16px;line-height:1.4;margin:0 0 4px}
.br{display:flex;align-items:center;gap:10px}.br i{display:block;height:22px;border-radius:4px;flex:none}
.br i.g{background:var(--green)}.br i.k{background:var(--ink)}.br i.e{background:var(--grey)}
.br span{font-weight:700;font-variant-numeric:tabular-nums}
.src{font-size:16px;color:var(--ink2);margin:0 0 4px}
.plist .lab{font-size:16px;font-weight:700;color:var(--ink2);line-height:1.4;margin:0 0 4px}
.plist .nm{font-weight:700;line-height:1.3;margin:0}
.rt{font-size:22px;line-height:1.3;font-weight:700;margin:4px 0 0}.rt.g{color:var(--green)}
.strip{display:flex;gap:4px;margin:6px 0}.strip i{flex:1;height:10px;border-radius:5px;background:var(--line)}
.strip i.g{background:var(--green)}.strip i.k{background:var(--ink)}
.fg{font-size:16px;color:var(--ink2);margin:0}
.scale{display:flex;justify-content:space-between;font-size:16px;color:var(--ink2);margin:8px 4px 0}
details.fold.box{border:1px solid var(--line);border-radius:12px;padding:0 16px;margin-top:16px}
details.fold.box.sp{border:1px dashed var(--ink3)}
details.fold.box .in p{margin:0 0 10px}
.two{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin:0 0 10px}
.foldset{margin:36px 0 0;border-bottom:1px solid var(--line)}.foldset details.fold{margin-top:0}
@media (prefers-reduced-motion:reduce){.toast{transition:none}}
"""

JS = r"""(function(){"use strict";
var $=function(i){return document.getElementById(i)},D=JSON.parse($("scanData").textContent);
// place: where the visitor is ({sub,lat,lon,out} from a postcode) or the trust they searched for ({code,label,lat,lon}).
// over: a trust chosen with "No, choose my trust". okd: "Yes, that's it" tapped. stage: the optional third question.
var place=null,over=null,okd=false,stage="none",scanV=D.scan0,open="",copyText="",last=null;
function emit(t,x){if(window.TWT)window.TWT.emit(t,x||{})}
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}
function n0(v){return Math.round(v).toLocaleString("en-GB")}
function f1(v){return v.toFixed(1)}
function scan(){return scanV}
function toast(t){var e=$("toast");e.textContent=t;e.classList.add("on");setTimeout(function(){e.classList.remove("on")},2000)}
// The "in 100" rule (display only): the percentage as shown, to one decimal place, rounded to the nearest whole number.
// In whole tenths of a percent, so no gap is lost to floating point. The same rule as in100() in web/scan_pages.py
function t10(p){return Math.round(p*10)}
function in100(p){return Math.floor((t10(p)+5)/10)}
// The rating, each place against England for the same scan: 1 much better, 2 slightly better, 3 about the same,
// 4 slightly worse, 5 much worse. The same rule as rating() in web/scan_pages.py
function rating(p,e){var g=t10(p)-t10(e),a=Math.abs(g);return a<D.same_gap?3:g<0?(a>=D.much_gap?1:2):(a>=D.much_gap?5:4)}
var WORD=["","Much better","Slightly better","About the same","Slightly worse","Much worse"];
function phrase(k){return k===3?"about average":WORD[k].toLowerCase()+" than average"}
function short(n){return n.replace(/ NHS (Foundation )?Trust$/,"").replace(/^The /,"")}
var STAGES={"waiting":["Waiting for a scan","Because you're waiting for a scan"],"not-referred":["About to be referred","Because you're about to be referred"],
"someone-else":["Looking for someone else","Because you're looking for someone else"],"interested":["Just interested",""]};
function miles(a,b,c,d){var R=3958.8,t=Math.PI/180,x=(c-a)*t,y=(d-b)*t,h=Math.sin(x/2)*Math.sin(x/2)+Math.cos(a*t)*Math.cos(c*t)*Math.sin(y/2)*Math.sin(y/2);
return 2*R*Math.asin(Math.sqrt(h))}
function far(m){return m==null?"":m<1?"under 1 mile":n0(m)+(n0(m)==="1"?" mile":" miles")}
// Which scan: the 6-week card, the small print and the notes each have one copy per scan, made by the build
function setScan(){[].forEach.call(document.querySelectorAll("[data-scan]"),function(e){e.hidden=e.dataset.scan!==scan()})}
// The list: the nearest providers with a figure (within D.near_miles, but always the nearest D.near_min), plus the ones
// holding most of this area's waits, plus the one searched for or chosen. Specialist trusts (D.spec) are taken out of
// the list and shown apart. Order: 150 or more waits, lowest exact share first; then small numbers, nearest first;
// then those with too few waits for a figure.
function pick(p){var sc=D.scans[scan()],local=p.sub?(sc.areas[p.sub]||[]):[],all=[],by={};
Object.keys(sc.w).forEach(function(c){var b=D.providers[c],w=sc.w[c],r={c:c,b:b,n:w[0],x:w[0]?w[1]/w[0]:0,pct:w[2],sp:D.spec[c]||"",d:b.la==null?null:miles(p.lat,p.lon,b.la,b.lo)};
all.push(r);by[c]=r});
var byD=all.filter(function(r){return r.pct!=null&&r.d!=null}).sort(function(a,b){return a.d-b.d}),have={},rows=[],specs=[];
byD.filter(function(r,i){return i<D.near_min||r.d<=D.near_miles}).slice(0,D.nearest).forEach(function(r){have[r.c]=1;(r.sp?specs:rows).push(r)});
all.forEach(function(r){if((local.indexOf(r.c)>=0||r.c===p.code||r.c===over)&&!have[r.c]){have[r.c]=1;if(!r.sp)rows.push(r);else if(r.pct!=null)specs.push(r)}});
// A provider with sites in several places has no one address, so it can't be called near anyone: shown, not rated
rows.forEach(function(r){r.g=r.pct==null?2:(r.n<D.rank_min||r.d==null)?1:0});
rows.sort(function(a,b){if(a.g!==b.g)return a.g-b.g;if(a.g)return(a.d==null?1e9:a.d)-(b.d==null?1e9:b.d);
return a.x-b.x||(a.d==null?1e9:a.d)-(b.d==null?1e9:b.d)||a.b.n.localeCompare(b.b.n)});
specs.sort(function(a,b){return(a.d==null?1e9:a.d)-(b.d==null?1e9:b.d)});
// The lead place. A trust the visitor chose, or searched for, comes first. Otherwise, for a postcode: the provider
// holding more of the visitor's sub-area's waits than any other (the first of the area's list; main=true), if it has
// a figure and isn't level with the second. Otherwise the nearest listed place with a figure.
var lead=null,main=false,why="";
if(over){lead=by[over]&&by[over].pct!=null?by[over]:null;why="chosen"}
else if(p.code){lead=by[p.code]&&by[p.code].pct!=null?by[p.code]:null;why="searched"}
else{if(local.length&&sc.tie.indexOf(p.sub)<0)lead=by[local[0]]&&by[local[0]].pct!=null?by[local[0]]:null;main=!!lead;why="area";
if(!lead){why="nearest";rows.forEach(function(r){if(r.pct!=null&&r.d!=null&&(!lead||r.d<lead.d))lead=r})}}
// The best rated place nearby other than the lead: in order (150 or more waits, one address), within the near limit,
// not a specialist. It is named only when its share is lower than the lead's by at least D.fewer_gap tenths of a percent.
var rated=rows.filter(function(r){return r.g===0&&r.d<=D.near_miles&&(!lead||r.c!==lead.c)}),best=rated[0]||null,leadRated=!!lead&&lead.n>=D.rank_min;
var clear=!!best&&!!lead&&(!leadRated||t10(lead.pct)-t10(best.pct)>=D.fewer_gap);
return{rows:rows,specs:specs,lead:lead,main:main,why:why,rated:rated,best:best,clear:clear,leadRated:leadRated,fair:!!lead}}
function strip(k){var h='<div class="strip" role="img" aria-label="'+WORD[k]+": step "+k+' of 5 on a scale from much better to much worse">';
for(var i=1;i<=5;i++)h+="<i"+(i===k?' class="'+(k<3?"g":"k")+'"':"")+"></i>";return h+"</div>"}
function kind(r){return r.b.k?"provider":"trust"}
function leadLabel(R){return R.why==="area"?"Your local "+kind(R.lead)+" - where people from your area most often wait":R.why==="nearest"?"The nearest to you":"Your "+kind(R.lead)}
// The lead place's row is never folded away behind "Show more"
function row(r,R,E,i){var b=r.b,mine=R.lead&&r.c===R.lead.c,h="<li"+(i>=D.first_rows&&!mine?' class="x" hidden':"")+">";
if(mine)h+='<p class="lab">'+leadLabel(R)+"</p>";
h+='<p class="nm">'+esc(b.n)+"</p>";
var wh=[b.t,far(r.d)].filter(Boolean).join(" - ");
if(r.d==null)wh=(b.m?"Sites in several places":"We hold no address for it")+", so no distance and not rated";
if(b.k)wh+=(wh?". ":"")+"Not an NHS trust: another provider seeing NHS patients";
if(r.g===1&&r.n<D.rank_min)wh+=(wh?". ":"")+"Small numbers: fewer than "+D.rank_min+" waits, so not rated";
if(wh)h+='<p class="wh">'+esc(wh)+"</p>";
if(r.pct==null)h+='<p class="na">Not available. Too few waits to give a fair figure.</p>';
else{if(r.g===0){var k=rating(r.pct,E.pct);h+='<p class="rt'+(k<3?" g":"")+'">'+WORD[k]+"</p>"+strip(k)}
h+='<p class="fg">'+in100(r.pct)+" in 100 had waited 6 weeks or more ("+f1(r.pct)+"%)</p>"}
return h+"</li>"}
function bar(name,tag,p,cls,max){return'<div class="cb"><p><b>'+esc(name)+"</b> - "+tag+'</p><div class="br"><i class="'+cls+'" style="width:'+Math.max(1,Math.round(p/max*85))+'%"></i><span>'+in100(p)+"</span></div></div>"}
function chip(k,t){return'<button type="button" class="chip" data-k="'+k+'" aria-expanded="'+(open===k)+'" aria-controls="edit">'+esc(t)+' <span aria-hidden="true">&#9662;</span></button>'}
function opt(k,v,t,on){return'<button type="button" class="btn ghost sm'+(on?" on":"")+'" data-k="'+k+'" data-v="'+v+'" aria-pressed="'+!!on+'">'+esc(t)+"</button>"}
// Your search, tap to change: four chips, and under them the one that is open
function chips(R){var sc=D.scans[scan()],L=R.lead,e=$("edit"),h="";
$("chips").innerHTML=chip("scan",sc.name)+chip("pc",place.out?"Near "+place.out:"Use a postcode")+chip("stage",STAGES[stage]?STAGES[stage][0]:"About you")
+chip("trust",L?(place.code||over?"Trust: ":"Local trust: ")+short(L.b.n):"Choose my trust");
if(open==="scan")h='<p class="eh">Which scan?</p><div class="vb">'+D.scan_order.map(function(s){return opt("setscan",s,D.scans[s].name,s===scan())}).join("")+"</div>";
else if(open==="stage")h='<p class="eh">What best describes you?</p><div class="vb">'+Object.keys(STAGES).map(function(s){return opt("setstage",s,STAGES[s][0],s===stage)}).join("")+"</div>";
else if(open==="pc")h='<label class="eh" for="epc">Your postcode</label><p class="err" id="eErr" role="alert" hidden></p><div class="vb"><input type="text" id="epc" autocomplete="postal-code" maxlength="9" spellcheck="false">'
+'<button type="button" class="btn ghost sm" data-k="pcgo">Update</button></div><p class="sm" style="margin-top:8px">We look it up and don\'t keep it.</p>';
else if(open==="trust")h='<label class="eh" for="enm">Name of your NHS trust or provider</label><input type="text" id="enm" autocomplete="off" spellcheck="false"><p class="sm" style="margin-top:8px">Its name is usually on your referral letter.'
+(place.code?"":" This changes the trust we compare. The list of places stays the same.")+'</p><ul class="hits" id="ehits"></ul><p id="eNo" hidden>We don\'t have a trust or provider with that name for this scan. Try part of the name.</p>';
e.innerHTML=h;e.hidden=!h}
function render(){var s=scan(),sc=D.scans[s],E=sc.eng,M=D.meta,R=pick(place),L=R.lead,B=R.clear?R.best:null,there=place.code?"there":"you",me=place.code?"there":"me";
var where=place.code?short(place.label):place.out,nm=sc.a.replace(/^an? /,""),h="";last=R;chips(R);
if(L){var who=kind(L),ls=short(L.b.n),k=R.leadRated?rating(L.pct,E.pct):0,bk=B?rating(B.pct,E.pct):0;
var tag=R.why==="area"?"your local "+who:R.why==="nearest"?"the nearest to you":"your "+who;
h+='<section class="card" aria-labelledby="ansH"><p class="eyebrow e2">'+esc(sc.name)+"s near "+esc(where)+"</p>";
h+='<h2 class="ans" id="ansH">'+(R.why==="area"?"Your local "+who:R.why==="nearest"?"The nearest "+who+" to you":"Your "+who)+", "+esc(ls)+", "+(k?"is "+phrase(k)+".":"has too few waits to rate fairly.")+"</h2>";
if(B)h+='<p class="ans g">'+esc(short(B.b.n))+", "+far(B.d)+" away, "+(!k||bk!==k?"is "+phrase(bk)+".":"has fewer long waits: "+in100(B.pct)+" in 100 against "+in100(L.pct)+".")+"</p>";
else if(R.rated.length)h+='<p class="ans g">Nowhere near '+there+" is clearly better.</p>";
if(!place.code){h+='<div class="verify">';
if(over)h+="<p>You chose "+esc(ls)+'.</p><div class="vb"><button type="button" class="btn ghost sm" data-act="auto">Use the one we picked</button></div>';
else if(!okd)h+="<p>We picked "+esc(ls)+" because it is "+(R.main?"where people from your area most often wait for "+esc(sc.a):"the nearest to you with a figure")
+'. Is that where you\'ve been referred?</p><div class="vb"><button type="button" class="btn ghost sm" data-act="yes">Yes, that\'s it</button><button type="button" class="btn ghost sm" data-act="no">No, choose my trust</button></div>';
else h+="<p>Showing "+esc(ls)+", as you confirmed.</p>";
h+="</div>"}
if(!R.leadRated)h+='<p class="sm">'+esc(ls)+" had fewer than "+D.rank_min+" waits, so its figure can swing on small numbers.</p>";
if(L.b.k)h+='<p class="sm">This is not an NHS trust. Providers like it often see different patients from a general hospital, so the figures are not like for like.</p>';
if(L.sp)h+='<p class="sm">'+esc(ls)+" is a specialist trust ("+esc(L.sp)+"), so it is not in the list below.</p>";
var max=Math.max(L.pct,E.pct,B?B.pct:0,1),alt=(B?short(B.b.n)+", best near "+there+": "+in100(B.pct)+" in 100. ":"")+ls+", "+tag+": "+in100(L.pct)+" in 100. England, average: "+in100(E.pct)+" in 100.";
h+='<figure class="chart"><figcaption>Out of every 100 people waiting for '+esc(sc.a)+', how many had waited 6 weeks or more</figcaption><div role="img" aria-label="'+esc(alt)+'">'
+(B?bar(short(B.b.n),"best near "+there,B.pct,"g",max):"")+bar(ls,tag,L.pct,"k",max)+bar("England","average",E.pct,"e",max)
+'</div><p class="src">End of '+esc(M.month)+". Source: NHS England. Not a forecast of your own wait.</p></figure>";
h+='<details class="fold"><summary>What is this based on?</summary><div class="in"><p>The NHS aims for almost everyone to have their scan within 6 weeks of being referred.</p>'+$("howBody").innerHTML
+"<p>The exact figures: "+(B?f1(B.pct)+"% of "+n0(B.n)+" "+esc(nm)+" waits at "+esc(B.b.n)+"; ":"")+f1(L.pct)+"% of "+n0(L.n)+" "+esc(nm)+" waits at "+esc(L.b.n)+"; "+f1(E.pct)+"% of "+n0(E.n)+" across England. End of "+esc(M.month)+". Source: "+esc(M.source)+".</p>"
+"<p>Each figure covers a whole NHS trust, so hospitals in the same trust show the same number. Someone waiting for two scans is counted twice.</p>"
+(R.rated.length?"<p>We name another place as better only when its figure is lower by at least "+D.fewer_gap/10+" in 100.</p>":"")
+"<p><b>We can't tell you how long you will wait.</b> That isn't in the figures the NHS publishes.</p></div></details></section>";
copyText=sc.name+" waits near "+(place.code?place.label:"me")+", from The Waiting Times\n\nOut of every 100 people waiting for "+sc.a+", how many had already waited 6 weeks or more, at the end of "+M.month+":\n"
+"- "+L.b.n+" ("+(R.why==="area"?"my local "+who:R.why==="nearest"?"the nearest to me":"my "+who)+"): "+in100(L.pct)+" in 100 ("+f1(L.pct)+"% of "+n0(L.n)+" waits)"+(k?". "+WORD[k]+" compared with England":"")+"\n"
+(B?"- "+B.b.n+" (best near "+me+", "+far(B.d)+" away): "+in100(B.pct)+" in 100 ("+f1(B.pct)+"% of "+n0(B.n)+" waits). "+WORD[bk]+" compared with England\n":"")
+"- Across England: "+in100(E.pct)+" in 100 ("+f1(E.pct)+"% of "+n0(E.n)+" waits)\n\n"
+D.questions_intro+(D.draft?" (Draft wording, awaiting clinical review.)":"")+"\n"+D.questions.map(function(q,i){return(i+1)+". "+q}).join("\n")+"\n\n"
+"We can't tell you how long you will wait. That isn't in the figures the NHS publishes. Each figure covers a whole NHS trust or provider, and someone waiting for two scans is counted twice.\n\n"
+"Source: "+M.source+", "+M.month+"."}
else{copyText="";h+='<section class="card" aria-label="The answer"><p><b>We don\'t have a fair figure for '+(place.code||over?esc(short(D.providers[over||place.code].n)):"the places closest to you")+".</b> "
+(place.code||over?"It":"They")+" had too few waits for this scan to give one. Here are the nearest places that do have a figure.</p>"
+(over?'<div class="vb"><button type="button" class="btn ghost sm" data-act="auto">Use the one we picked</button></div>':"")+"</section>"}
var hid=R.rows.filter(function(r,i){return i>=D.first_rows&&!(L&&r.c===L.c)}).length,sg=D.same_gap/10,mg=D.much_gap/10;
h+='<section class="sec" aria-labelledby="listH"><h2 id="listH">Places near '+esc(where)+', best first</h2><p class="sm">Each place is rated against the England average for '+esc(nm)+"s. "+esc(M.month)+".</p>";
h+='<ul class="plist">'+R.rows.map(function(r,i){return row(r,R,E,i)}).join("")+"</ul>";
h+='<p class="scale" aria-hidden="true"><span>Much better</span><span>About the same</span><span>Much worse</span></p>';
if(hid)h+='<p class="more"><button type="button" class="btn ghost wide" data-act="more">Show more places</button></p>';
h+='<details class="fold box"><summary>How the ratings are worked out</summary><div class="in"><p>We compare each place with the England average: out of every 100 people waiting for '+esc(sc.a)+", how many had already waited 6 weeks or more.</p>"
+"<p><b>About the same:</b> less than "+sg+" in 100 apart. <b>Slightly better or worse:</b> a gap of "+sg+" in 100 or more, but less than "+mg+". <b>Much better or worse:</b> a gap of "+mg+" in 100 or more.</p>"
+"<p>The list is in order of the exact figure, lowest first. Each figure covers a whole NHS trust, the organisation that runs one or more hospitals, or one independent provider. Hospitals in the same trust show the same figure, and we can't tell which hospital does the scan.</p>"
+"<p>Places with fewer than "+D.rank_min+" waits come after the rest, nearest first, and are not rated, because their figures swing on small numbers. So do providers with no single address. Distances are a straight line to each trust's main address, not a travel distance.</p></div></details>";
if(R.specs.length)h+='<details class="fold box sp"><summary>'+R.specs.length+" specialist hospital"+(R.specs.length>1?" trusts":" trust")+' nearby, not rated above</summary><div class="in">'+D.draft
+"<p>These hospitals treat specific conditions. You would normally only have a scan there if you are already under their care.</p>"
+R.specs.map(function(r){return"<p><b>"+esc(r.b.n)+"</b> ("+esc(r.sp)+")"+(r.d==null?"":" - "+far(r.d))+" - "+in100(r.pct)+" in 100 had waited 6 weeks or more ("+f1(r.pct)+"%)</p>"}).join("")+"</div></details>";
h+="</section>";
$("out").innerHTML=h;
var st=STAGES[stage];$("do").hidden=stage==="interested"||!copyText;$("doE").textContent=st?st[1]:"";$("doE").hidden=!(st&&st[1]);
setScan();return R}
function view(after){$("start").hidden=after;$("res").hidden=!after}
function rerun(){var R=render();emit("results",{count:R.rows.length,scan:scan()})}
function results(how){clearState();view(true);var R=render();
emit("lookup",{result:R.fair?"found":"no-fair-figure",scan:scan(),how:how,stage:stage});emit("results",{count:R.rows.length,scan:scan()});
var t=$("top");if(t.scrollIntoView)t.scrollIntoView({block:"start"});$("chipsH").focus()}
function clearState(){$("state").innerHTML="";$("pcErr").hidden=true;$("pc").classList.remove("bad");$("pc").removeAttribute("aria-invalid")}
function state(t){$("state").innerHTML='<div class="msg">'+t+"</div>"}
var FULL=/^[A-Z]{1,2}\d[A-Z\d]?\d[A-Z]{2}$/,PLACES={"Scotland":"Scotland","Wales":"Wales","Northern Ireland":"Northern Ireland","Channel Islands":"the Channel Islands","Isle of Man":"the Isle of Man"};
function norm(v){return String(v).trim().toUpperCase().replace(/\s+/g,"")}
// Ask the postcode function. The postcode is never stored, logged or put in an event
async function find(raw,btn){var result,a={};
if(!FULL.test(raw))result="not-recognised";else{if(btn)btn.disabled=true;
try{var r=await fetch("/.netlify/functions/postcode",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({postcode:raw,near:true}),signal:AbortSignal.timeout(5000)});
a=r.ok?await r.json():{result:"service-down"};result=a.result;
if(result==="found"&&(typeof a.lat!=="number"||typeof a.lon!=="number"))result="service-down"}
catch(e){result="service-down"}finally{if(btn)btn.disabled=false}}
a.result=result;return a}
function here(a,raw){place={sub:a.sub,lat:a.lat,lon:a.lon,out:raw.slice(0,-3)};over=null;okd=false}
async function lookup(){clearState();var raw=norm($("pc").value),a=await find(raw,$("go")),result=a.result;
if(result==="found"){here(a,raw);return results("postcode")}
place=null;emit("lookup",{result:result,scan:scan(),how:"postcode",stage:stage});
if(result==="not-recognised"){$("pcErr").hidden=false;$("pc").classList.add("bad");$("pc").setAttribute("aria-invalid","true");$("pc").focus();return}
if(result==="outside-england")state("<p><b>That postcode is "+(PLACES[a.country]?"in "+PLACES[a.country]:"outside England")+".</b> Our figures cover NHS England only, so we can't show waits near you. Sorry about that.</p><p><a href=\"#six\">See the figures for England</a></p>");
else state("<p><b>Our postcode lookup isn't working right now.</b> Please try again in a few minutes. The figures for England are still shown below.</p>");
var s=$("state");if(s.scrollIntoView)s.scrollIntoView({block:"center"})}
// A new postcode from the chip: the results change in place
async function repc(){var raw=norm($("epc").value),a=await find(raw),result=a.result,er=$("eErr");
if(result==="found"){here(a,raw);open="";var R=render();emit("lookup",{result:R.fair?"found":"no-fair-figure",scan:scan(),how:"postcode",stage:stage});emit("results",{count:R.rows.length,scan:scan()});return}
emit("lookup",{result:result,scan:scan(),how:"postcode",stage:stage});
er.textContent=result==="not-recognised"?"We couldn't find that postcode. Check it and try again.":result==="outside-england"?"That postcode is "+(PLACES[a.country]?"in "+PLACES[a.country]:"outside England")+". Our figures cover NHS England only."
:"Our postcode lookup isn't working right now. Please try again in a few minutes.";er.hidden=false}
function hits(v,list,none){var q=String(v).trim().toLowerCase(),sc=D.scans[scan()],out=[];
if(q.length>=3)Object.keys(sc.w).forEach(function(c){var b=D.providers[c];if(b.la!=null&&b.n.toLowerCase().indexOf(q)>=0)out.push([c,b.n])});
out.sort(function(a,b){return a[1].localeCompare(b[1])});
$(list).innerHTML=out.slice(0,8).map(function(o){return'<li><button type="button" data-code="'+esc(o[0])+'">'+esc(o[1])+"</button></li>"}).join("");
$(none).hidden=!(q.length>=3&&!out.length)}
function trust(code){var v=D.providers[code];return{code:code,label:v.n,lat:v.la,lon:v.lo}}
// The start screen: three questions and one button
$("go").addEventListener("click",lookup);$("pc").addEventListener("keydown",function(e){if(e.key==="Enter")lookup()});
$("scanF").addEventListener("change",function(e){if(e.target.name!=="scan")return;scanV=e.target.value;setScan();hits($("nm").value,"hits","noHit");emit("choice",{control:"scan",value:scanV})});
$("stageF").addEventListener("change",function(e){if(e.target.name==="stage")stage=e.target.value});
$("whichL").addEventListener("click",function(){var p=$("which"),o=p.hidden;p.hidden=!o;this.setAttribute("aria-expanded",o?"true":"false");if(o)emit("scan-help")});
$("nameL").addEventListener("click",function(){var p=$("byName"),o=p.hidden;p.hidden=!o;this.setAttribute("aria-expanded",o?"true":"false");if(o)$("nm").focus()});
$("nm").addEventListener("input",function(){hits($("nm").value,"hits","noHit")});
$("hits").addEventListener("click",function(e){var b=e.target.closest("button");if(!b)return;place=trust(b.dataset.code);over=null;okd=false;results("trust")});
// The results screen: the chips, the panel under them, and the buttons inside the answer
$("chips").addEventListener("click",function(e){var b=e.target.closest("button");if(!b)return;open=open===b.dataset.k?"":b.dataset.k;chips(last);
var ed=$("edit"),f=ed.querySelector?ed.querySelector("input,button"):null;if(f)f.focus()});
$("edit").addEventListener("click",function(e){var b=e.target.closest("button");if(!b)return;var d=b.dataset;
if(d.k==="setscan"){scanV=d.v;open="";emit("choice",{control:"scan",value:scanV});rerun()}
else if(d.k==="setstage"){stage=d.v;open="";emit("choice",{control:"stage",value:stage});render()}
else if(d.k==="pcgo")repc();
else if(d.code){if(place.code)place=trust(d.code);else{over=d.code;okd=false}open="";rerun()}});
$("edit").addEventListener("input",function(e){if(e.target.id==="enm")hits($("enm").value,"ehits","eNo")});
$("edit").addEventListener("keydown",function(e){if(e.key==="Enter"&&e.target.id==="epc")repc()});
$("out").addEventListener("click",function(e){var b=e.target.closest("button");if(!b)return;var a=b.dataset.act;
if(a==="yes"){okd=true;if(D.count_confirm)emit("trust-confirmed",{scan:scan()});render()}
else if(a==="no"){open="trust";chips(last);var t=$("chipsH");if(t.scrollIntoView)t.scrollIntoView({block:"start"});var f=$("enm");if(f&&f.focus)f.focus()}
else if(a==="auto"){over=null;okd=false;rerun()}
else if(a==="more"){[].forEach.call(document.querySelectorAll(".plist .x"),function(x){x.hidden=false});b.parentNode.hidden=true;emit("show-more",{scan:scan()})}});
$("cpS").addEventListener("click",function(){function ok(){toast("Copied");emit("summary-copied",{scan:scan()})}
if(navigator.clipboard)navigator.clipboard.writeText(copyText).then(ok,function(){prompt("Copy this",copyText)});else prompt("Copy this",copyText)});
$("dontF").addEventListener("toggle",function(){if(this.open)emit("notes-open")});
// Feedback: Yes or No, then one optional question. Sent as counts. Nothing typed, nothing about the visitor
function helped(u){emit("feedback",{useful:u,private:"none"});$("fb1").hidden=true;$("fb2").hidden=false;$("fb2").focus()}
$("fbY").addEventListener("click",function(){helped("yes")});$("fbN").addEventListener("click",function(){helped("no")});
$("send").addEventListener("click",function(){var r=document.querySelector('input[name="private"]:checked'),pv=r?r.value:"none";
if(pv==="none"){$("fbErr").hidden=false;return}
emit("feedback",{useful:"none",private:pv});$("fb2").hidden=true;$("fbThanks").hidden=false;
var p=$("priv");if(p&&(pv==="yes"||pv==="maybe")){p.hidden=false;emit("private-shown")}$("fbThanks").focus()});
var tm=$("tellMore");if(tm)tm.addEventListener("click",function(){emit("tell-us-more")});
var pl=$("privLink");if(pl)pl.addEventListener("click",function(){emit("private-link")});
// The search card coming into view, counted once per visit (a flag for this tab only; it holds nothing about the visitor)
if("IntersectionObserver" in window){var seen=new IntersectionObserver(function(es){es.forEach(function(e){if(!e.isIntersecting)return;seen.disconnect();
var done=false;try{done=sessionStorage.getItem("twt.scanSeen")==="1";sessionStorage.setItem("twt.scanSeen","1")}catch(x){}
if(!done)emit("search-seen")})},{threshold:0.5});seen.observe($("search"))}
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
    """The "in 100" rule (display only) on a percentage shown to one decimal place: the nearest whole number, so 0.9
    reads 1 and anything under 0.5 reads 0. Whole-number arithmetic on tenths of a percent, so 7.5 rounds up and 7.4
    down with no floating point in it. DECISION 3 in the brief: Paul to confirm."""
    return (round(pct * 10) + 5) // 10


def in100_words(pct):
    return f"{in100(pct)} in 100"


def rating(pct, england):
    """A place against England for the same scan, on the percentages as shown: 1 much better, 2 slightly better,
    3 about the same, 4 slightly worse, 5 much worse (RATING_WORDS). Lower is better: fewer waits past 6 weeks."""
    gap = round(pct * 10) - round(england * 10)
    size = abs(gap)
    if size < round(SAME_GAP * 10):
        return 3
    much = size >= round(MUCH_GAP * 10)
    return (1 if much else 2) if gap < 0 else (5 if much else 4)


def rating_phrase(k):
    return "about average" if k == 3 else RATING_WORDS[k].lower() + " than average"


def short_name(name):
    return re.sub(r"^The ", "", re.sub(r" NHS (Foundation )?Trust$", "", name))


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
    providers, scans, spec = {}, {}, {}
    for slug, d in ds.items():
        for code, (words, what) in SPECIALISTS.items():
            if code in d["providers"]:
                if words not in d["providers"][code]["name"]:
                    raise SystemExit(f"scan-waits: SPECIALISTS says {code} is {words!r}, but the data calls it {d['providers'][code]['name']!r}.")
                spec[code] = what
        for sub, a in d["areas"].items():
            if a["providers"] and a["providers"][0][0] in SPECIALISTS:
                raise SystemExit(f"scan-waits: {slug}, area {sub}: the provider with most of its waits is on the SPECIALISTS list. "
                                 "The page would lead with a trust it doesn't rate. Decide the rule before building.")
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
            "much_gap": round(MUCH_GAP * 10), "spec": spec, "scan0": SCANS[0], "scan_order": SCANS, "count_confirm": COUNT_TRUST_CONFIRM,
            "draft": "" if CLINICAL_COPY_APPROVED else DRAFT_LABEL, "questions_intro": CLINICAL_QUESTIONS_INTRO, "questions": CLINICAL_QUESTIONS,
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
<li><b>In 100.</b> The share rounded to the nearest whole number, so 7.7% is "8 in 100" and 0.9% is "1 in 100". Under 0.5% it reads "0 in 100". The exact percentage is shown beside it, and the list is in order of the exact share.</li>
<li><b>In 10.</b> For England's overall figure we also say it in 10: the share divided by ten and rounded to the nearest whole number, so 19.6% is "about 2 in 10". Under 5% we say "fewer than 1 in 10", and 95% or more "almost all".</li>
<li><b>Your local trust.</b> For a postcode, the provider with more of your NHS area's waits for this scan than any other. Your NHS area is the local NHS commissioning area your postcode is in. If that provider has no figure, we show the nearest one that has. You can choose a different trust, and for a search by name it is the one you searched for.</li>
<li><b>The ratings.</b> Each place is compared with England for the same scan. About the same: the two shares are less than {SAME_GAP:g} in 100 apart. Slightly better or worse: {SAME_GAP:g} in 100 or more apart, but less than {MUCH_GAP:g}. Much better or worse: {MUCH_GAP:g} in 100 or more apart. Places with fewer than {RANK_MIN} waits, or with no single address, are not rated.</li>
<li><b>A better place nearby.</b> We name one only when it is within {NEAR_MILES} miles, has {RANK_MIN} or more waits, is not a specialist trust, and its share is lower than your local trust's by at least {FEWER_GAP:g} in 100.</li>
<li><b>Specialist trusts.</b> Trusts that treat specific conditions, such as children's, eye, cancer, bone and joint, heart and chest, women's, and brain and nerve hospitals, are listed apart and not rated against the others. NHS England's figures don't mark them, so we keep the list by hand.</li>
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
        out.append(f'The thresholds await Paul\'s decision: a better place is named at a gap of {FEWER_GAP:g} in 100 (FEWER_GAP), '
                   f'"about the same" is within {SAME_GAP:g} in 100 (SAME_GAP) and "much better" or "much worse" is {MUCH_GAP:g} in 100 '
                   "or more (MUCH_GAP). All three are Claude's guesses.")
    if not SPECIALISTS_APPROVED:
        out.append("The specialist list awaits Paul's approval (SPECIALISTS, a hand-kept list; the data has no flag): "
                   + "; ".join(f"{words} ({what})" for words, what in SPECIALISTS.values()) + ".")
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
    draft, byline = clinical_label()
    scan_lines = "".join(f"<li><b>{esc(n)}</b> - {esc(t)}</li>" for n, t in (CLINICAL_SCAN_LINES[s] for s in SCANS))
    questions = "".join(f"<li>{esc(q)}</li>" for q in CLINICAL_QUESTIONS)
    tell_more = (f'<p><a class="lnk" id="tellMore" href="{esc(FEEDBACK_FORM_URL)}" target="_blank" rel="noopener">Tell us more in '
                 "your own words (optional)</a></p>" if FEEDBACK_FORM_URL else "")

    def radios(name, opts, checked=None):
        return "".join(f'<label class="opt"><input type="radio" name="{name}" value="{v}"{" checked" if v == checked else ""}><span>{esc(t)}</span></label>'
                       for v, t in opts)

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
  <main id="main">
  <div id="start">
    <p class="eyebrow">Scan waits</p>
    <h1>{esc(title)}</h1>
    <p>Three short questions, then we show you the NHS trusts near you, best first.</p>
    <section class="card search" id="search" aria-labelledby="seH">
      <h2 class="vh" id="seH">Check the NHS trusts near you</h2>
      <div id="state" aria-live="polite"></div>
      <div class="fld"><label for="pc">1. Where are you?</label>
        <p class="err" id="pcErr" role="alert" hidden>We couldn't find that postcode. Check it and try again.</p>
        <input type="text" id="pc" autocomplete="postal-code" maxlength="9" spellcheck="false" aria-describedby="pcHelp">
        <p class="sm" id="pcHelp" style="margin:8px 0 0">Your postcode. We look it up and don't keep it.</p>
        <button type="button" class="lnk" id="nameL" aria-expanded="false" aria-controls="byName">Already referred? Choose your NHS trust by name</button>
        <div class="panel" id="byName" hidden>
          <label for="nm" style="display:block;font-weight:700;margin:0 0 8px">Name of the NHS trust or provider</label>
          <input type="text" id="nm" autocomplete="off" spellcheck="false" aria-describedby="nmHelp">
          <p class="sm" id="nmHelp" style="margin:8px 0 0">The figures don't say which hospital does a scan, so this searches by NHS trust, the organisation that runs the hospital. Its name is usually on your referral letter. Choose the scan below first if it isn't an MRI.</p>
          <ul class="hits" id="hits" aria-live="polite"></ul>
          <p id="noHit" hidden>We don't have a trust or provider with that name for this scan. Try part of the name, or use your postcode.</p>
        </div>
      </div>
      <fieldset id="scanF"><legend>2. Which scan?</legend>
        {radios("scan", [(s, SELECT_LABEL[s]) for s in SCANS], SCANS[0])}
        <button type="button" class="lnk" id="whichL" aria-expanded="false" aria-controls="which">Not sure which scan? See what each one is</button>
        <div class="panel" id="which" hidden>
          <p><b>Not sure which scan it is?</b> The name is on the referral letter or text. If you don't have it yet, your GP surgery can tell you.</p>
          {draft}
          <ul>{scan_lines}</ul>
        </div>
      </fieldset>
      <fieldset id="stageF"><legend>3. What best describes you? <span class="o">(optional)</span></legend>
        {radios("stage", STAGES)}
        <p class="sm">This changes the next steps we suggest. We count the answers and keep nothing that identifies you.</p>
      </fieldset>
      <button type="button" class="btn wide" id="go">Show waits near me</button>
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
  </div>
  <div id="res" hidden>
    <section aria-labelledby="chipsH">
      <p class="eyebrow e2" id="chipsH" tabindex="-1">Your search - tap to change</p>
      <div class="chips" id="chips"></div>
      <div class="card" id="edit" hidden></div>
    </section>
    <div id="out" aria-live="polite"></div>
    <section class="card" id="do" aria-labelledby="doH">
      <p class="eyebrow e2" id="doE" hidden></p>
      <h2 id="doH">What you can do</h2>
      {draft}
      <p>{esc(CLINICAL_QUESTIONS_INTRO)}</p>
      <ol class="qs">{questions}</ol>
      {byline}
      <button type="button" class="btn wide" id="cpS">Copy a summary for your appointment</button>
      <p class="sm" style="margin-top:10px">The summary has these questions and the figures above, with their source and month.</p>
    </section>
    <section class="sec" id="fb" aria-labelledby="fbH">
      <h2 id="fbH">Did this help you?</h2>
      <div id="fb1">
        <div class="two"><button type="button" class="btn ghost" id="fbY">Yes</button><button type="button" class="btn ghost" id="fbN">No</button></div>
        <p class="sm">One more short question follows. We count the answers and keep nothing that identifies you.</p>
      </div>
      <div id="fb2" tabindex="-1" hidden>
        <p><b>Thank you.</b> One more question, if you'd like to answer it.</p>
        <fieldset><legend>Would you consider paying for a private scan to be seen sooner? (optional)</legend>
          <p class="sm">We don't sell scans and no provider pays us. We're asking so we know what people want help with.</p>
          {radios("private", [("yes", "Yes, I'd look at prices"), ("maybe", "Maybe, if the wait was long"), ("no", "No, I'd stay with the NHS"), ("cannot-afford", "I couldn't afford to")])}</fieldset>
        <p class="err" id="fbErr" role="alert" hidden>Choose an answer first.</p>
        <button type="button" class="btn ghost wide" id="send">Send</button>
        {tell_more}
      </div>
      <div id="fbThanks" tabindex="-1" hidden><p><b>Thank you. That helps us.</b> Your answers have been counted. We kept nothing that identifies you.</p></div>
      {private_block(draft)}
    </section>
  </div>
  <div class="foldset">
    <details class="fold" id="dontF"><summary>What this doesn't tell you</summary><div class="in">
      <ul class="dont">
        <li><b>How soon you'd be seen.</b> The figures show waits that were still open, not a forecast.</li>
        <li><b>How long results take.</b> The figure is for the scan only.</li>
        <li><b>Which hospital does the scan.</b> Each figure covers a whole trust.</li>
        <li><b>What's happened since.</b> The figures are for {esc(m['month_label'])}.</li>
      </ul>
      <div id="notes">{"".join(notes(ds[s]) for s in SCANS)}</div>
    </div></details>
    <details class="fold" id="srcF"><summary>Sources and dates</summary><div class="in">
      <p>Source: <a href="{esc(m['source_page'])}">{esc(SOURCE_SHORT)}</a>, {esc(m['month_label'])}. The figure is the share of waits at the end of the month that had lasted 6 weeks or more.</p>
      <p>Latest figures: {esc(m['month_label'])}, published {esc(m['published'])}.{esc(next_due(m['month'], today))}</p>
      <p>Trust addresses: NHS England, Organisation Data Service. Postcode locations: Office for National Statistics postcode data, through postcodes.io. Distances are a straight line.</p>
      <p>{esc(OGL)}</p>
    </div></details>
  </div>
  </main>
  <footer class="foot">
    <p>Built on NHS England figures for {esc(m['month_label'])}. The Waiting Times is independent. It is not part of, or endorsed by, the NHS.</p>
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
