"""/scan-waits/: "Waiting for a scan? See how waits differ near you." A test page: one scan (MRI), deployed unlinked.

The visitor picks the scan and where they are up to, and types a postcode. The page lists the providers nearest to them
that had 50 or more waits, lowest share over six weeks first, with the one that holds most of their area's waits
labelled. The figures count waits, not people (kitchen/DEFINITIONS.md), and the words say so. Every figure comes from data/scan-waits/mri.json (kitchen/scan_waits.py, which stops unless
England's totals and median match NHS England's published series); nothing here is typed by hand, and the build stops if
that file's checks didn't all pass.

"Near" is worked out in the visitor's own browser: the postcode function (netlify/functions/postcode.mjs, near: true)
returns the NHS sub-area's code and a location rounded to about half a mile, and the page measures straight-line
distance to each provider's main address (NHS Organisation Data Service, via kitchen/sources/ods.py). The postcode is
never stored, logged or put in an event.

Two things are placeholders until supplied, and the page says so where they are:
  - "What to ask your GP": Macarena writes it (GP_BLOCK_HTML). No clinical advice is drafted here.
  - the "Tell us more" form: FEEDBACK_FORM_URL, from Paul.
"""
import html
import json
import re
from pathlib import Path

from release_pages import CSS as REL_CSS, OGL

WEB = Path(__file__).resolve().parent
P = WEB.parent
DATA = P / "data" / "scan-waits" / "mri.json"
esc = html.escape

FEEDBACK_FORM_URL = ""    # Paul supplies this. While it's empty the page shows "form link to come" instead of a link.
GP_BLOCK_HTML = ""        # Macarena writes this. While it's empty the page shows a marked placeholder.
RANK_MIN = 150            # the kitchen's small-numbers rule: under 150 waits, show the figure but don't rank on it
NEAREST = 8               # how many of the nearest providers are listed (plus the area's own, if further away)
# The standard, as the postcode lottery's "Tests and scans" card words it (web/lottery_pages.py)
STANDARD = "The national standard is under 1%."
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link href="https://fonts.googleapis.com/css2?family=Figtree:wght@400;500;600;700&display=swap" rel="stylesheet">')
STAGES = [("referral", "Waiting to be referred for a scan"), ("scan", "Waiting for the scan"),
          ("results", "Waiting for the results"), ("treatment", "Waiting for treatment")]

CSS = """
.rel h1{font-size:30px}
.fld{margin:0 0 16px}.fld>label:not(.opt),.fld legend{display:block;font-weight:600;font-size:16px;margin:0 0 6px;padding:0}
fieldset.fld{border:0;padding:0;min-width:0}
.fld select{width:100%;min-height:48px;border:1.5px solid var(--in);border-radius:10px;background:#fff;padding:0 12px;
font-family:inherit;font-size:17px;color:var(--tx)}
.opt{display:flex;align-items:center;gap:10px;min-height:44px;font-size:16px;cursor:pointer}
.opt input{width:20px;height:20px;accent-color:var(--gr);margin:0;flex:none}
.res h2{margin-bottom:6px}.res .ctx{color:var(--mu);font-size:15px}
.plist{list-style:none;padding:0;margin:8px 0 0}
.plist li{padding:16px 0;border-top:1px solid var(--bd)}
.plist .nm{font-weight:700;font-size:18px;line-height:1.3;margin:0 0 2px}
.plist .wh{color:var(--mu);font-size:14px;margin:0 0 8px}
.plist .tag{display:inline-block;margin:0 6px 8px 0;padding:4px 12px;border-radius:999px;background:var(--np);font-size:14px}
.plist .tag.local{background:var(--gr);color:#fff}
.plist .say{font-size:16px;margin:0 0 2px}
.plist .big{font-weight:700;font-size:28px;line-height:1.15;letter-spacing:-.01em;margin:0 0 4px}
.plist .big.na{font-size:18px;font-weight:600}
.plist .med{font-size:15px;margin:0 0 6px}
.src{font-size:13px;color:var(--mu);line-height:1.45;margin:0}
.notyet{border:1.5px dashed var(--cl);border-radius:12px;padding:14px;background:var(--cltint);font-size:15px;line-height:1.5;margin:0}
.dont ul,.mean ul{padding-left:20px;margin:0}.dont li,.mean li{margin:0 0 10px;line-height:1.5}
.fb{display:flex;gap:10px;margin:0 0 4px}.fb .btn{flex:1}
.msg{font-size:16px;line-height:1.5;margin:0}
"""

JS = r"""(function(){"use strict";
var $=function(i){return document.getElementById(i)},D=JSON.parse($("scanData").textContent),M=D.meta;
function emit(t,x){if(window.TWT)window.TWT.emit(t,x||{})}
function n0(v){return Math.round(v).toLocaleString("en-GB")}function f1(v){return(Math.round(v*10)/10).toFixed(1)}
function esc(s){return String(s).replace(/[&<>"]/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]})}
function toast(t){var e=$("toast");e.textContent=t;e.classList.add("on");setTimeout(function(){e.classList.remove("on")},2000)}
var FULL=/^[A-Z]{1,2}\d[A-Z\d]?\d[A-Z]{2}$/,place=null;
function scan(){return $("scan").value}
function stage(){var r=document.querySelector('input[name="stage"]:checked');return r?r.value:"none"}
function miles(a,b,c,d){var R=3958.8,t=Math.PI/180,x=(c-a)*t,y=(d-b)*t,h=Math.sin(x/2)*Math.sin(x/2)+Math.cos(a*t)*Math.cos(c*t)*Math.sin(y/2)*Math.sin(y/2);
return 2*R*Math.asin(Math.sqrt(h))}
function far(m){return m==null?"":m<1?"under a mile away in a straight line":"about "+n0(m)+(n0(m)==="1"?" mile":" miles")+" away in a straight line"}
// The list: the nearest providers with a figure, plus the ones holding most of this area's waits
function pick(p){var local=((D.areas[p.sub]||{}).p||[]),top=local[0],all=[];
Object.keys(D.providers).forEach(function(c){var v=D.providers[c];all.push({c:c,v:v,d:v.lat==null?null:miles(p.lat,p.lon,v.lat,v.lon)})});
var near=all.filter(function(r){return r.v.pct!=null&&r.d!=null}).sort(function(a,b){return a.d-b.d}).slice(0,D.nearest);
var have={};near.forEach(function(r){have[r.c]=1});
all.forEach(function(r){if(local.indexOf(r.c)>=0&&!have[r.c]){near.push(r);have[r.c]=1}});
near.forEach(function(r){r.local=r.c===top});
// Order: providers with enough waits to compare, lowest share first; then those with small numbers, nearest
// first (not ranked on their figure: kitchen rule, under 150 don't rank); then those with no figure
near.forEach(function(r){r.g=r.v.pct==null?2:r.v.waiting<D.rank_min?1:0});
return near.sort(function(a,b){if(a.g!==b.g)return a.g-b.g;if(a.g)return(a.d==null?1e9:a.d)-(b.d==null?1e9:b.d);
return a.v.pct-b.v.pct||(a.v.med==null?99:a.v.med)-(b.v.med==null?99:b.v.med)||a.v.name.localeCompare(b.v.name)})}
function row(r){var v=r.v,h="<li>";
if(r.local)h+='<span class="tag local">More waits from your area are here than anywhere else</span>';
if(r.g===1)h+='<span class="tag">Small numbers</span>';
if(v.many)h+='<span class="tag">Sites in several places, so no distance</span>';
if(v.kind==="independent")h+='<span class="tag">Independent provider seeing NHS patients</span>';
h+='<p class="nm">'+esc(v.name)+'</p><p class="wh">'+esc([v.town,far(r.d)].filter(Boolean).join(", "))+"</p>";
if(v.pct==null)h+='<p class="say">'+n0(v.waiting)+" "+(v.waiting===1?"wait":"waits")+" for an "+esc(M.test_name)+" here at the end of "+esc(M.month_label)+'.</p><p class="big na">Not available</p><p class="med">Too few waits to give a figure.</p>';
else{h+='<p class="say">Of '+n0(v.waiting)+" waits for an "+esc(M.test_name)+" here at the end of "+esc(M.month_label)+', the share that had lasted six weeks or more:</p><p class="big">'+f1(v.pct)+"%</p>";
h+='<p class="med">'+(v.med13?"Half of these waits had lasted 13 weeks or more so far.":"Half of these waits had lasted less than "+f1(v.med)+" weeks so far.")+" Our calculation, from the same figures.</p>"}
return h+'<p class="src">Source: '+esc(M.source)+".</p></li>"}
var NOTE={referral:"You're not on a waiting list for a scan yet. These figures cover waits that were on one at the end of "+M.month_label+".",
results:"These figures stop at the scan. NHS England doesn't publish how long results take, so we can't show that, here or anywhere near you.",
treatment:"These figures are about the wait for a scan, so we haven't shown them. For waits for hospital treatment where you live, see <a href=\"/postcode-lottery/\">your area's waits</a>."};
function card(inner){$("out").innerHTML='<section class="card res" aria-labelledby="resH">'+inner+"</section>"}
function show(scroll){var st=stage();
if(st==="results"||st==="treatment"){card('<h2 id="resH">We don\'t have figures for that</h2><p class="msg">'+NOTE[st]+"</p>");emit("results",{count:0,scan:scan(),stage:st})}
else{if(!place)return;var rows=pick(place),E=D.england;
var h='<h2 id="resH">'+esc(M.test_name)+" waits near you</h2>";
if(st==="referral")h+='<p class="msg" style="margin-bottom:10px">'+NOTE.referral+"</p>";
h+='<p class="ctx">How long waits had lasted so far, not how soon you would be seen. Lowest share at six weeks or more first. Providers with fewer than '+D.rank_min+' waits come after those, nearest first, because their figures swing on small numbers. Specialist hospitals and independent providers often see different patients from a general hospital, so the figures are not like for like. Across England the share was '+f1(E.pct)+"%. "+esc(D.standard)+"</p>";
var an=(D.areas[place.sub]||{}).name;if(an)h+='<p class="ctx">"Your area" is the part of '+esc(an)+" that your postcode falls in.</p>";
h+='<ul class="plist">'+rows.map(row).join("")+"</ul>";
card(h);emit("results",{count:rows.length,scan:scan(),stage:st})}
if(scroll){var o=$("out");if(o.scrollIntoView)o.scrollIntoView({behavior:matchMedia("(prefers-reduced-motion:reduce)").matches?"auto":"smooth",block:"start"})}}
function msg(t){$("out").innerHTML='<section class="card"><p class="msg">'+t+"</p></section>"}
async function lookup(){var st=stage();if(st==="results"||st==="treatment")return show(true);
var raw=$("pc").value.trim().toUpperCase().replace(/\s+/g,""),result;
if(!raw)return msg("Type a postcode.");
if(!FULL.test(raw))result="not-recognised";else{$("go").disabled=true;
try{var r=await fetch("/.netlify/functions/postcode",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({postcode:raw,near:true}),signal:AbortSignal.timeout(5000)});
var a=r.ok?await r.json():{result:"service-down"};result=a.result;
if(result==="found"&&(typeof a.lat!=="number"||typeof a.lon!=="number"))result="service-down";
if(result==="found"){place={sub:a.sub,lat:a.lat,lon:a.lon};emit("lookup",{result:result,scan:scan(),stage:st});show(true);return}}
catch(e){result="service-down"}finally{$("go").disabled=false}}
place=null;emit("lookup",{result:result,scan:scan(),stage:st});
if(result==="outside-england")return msg("This covers England only. Health data for Scotland, Wales and Northern Ireland is published separately.");
if(result==="not-recognised")return msg("We couldn't find that postcode. Check it and try again.");
msg("We can't look up postcodes just now. Please try again in a few minutes.")}
$("go").addEventListener("click",lookup);$("pc").addEventListener("keydown",function(e){if(e.key==="Enter")lookup()});
$("scan").addEventListener("change",function(){emit("choice",{control:"scan",value:scan()});if(place)show(false)});
[].forEach.call(document.querySelectorAll('input[name="stage"]'),function(r){r.addEventListener("change",function(){
emit("choice",{control:"stage",value:r.value});if(place||r.value==="results"||r.value==="treatment")show(false);else $("out").innerHTML=""})});
$("cpL").addEventListener("click",function(){var u=location.origin+location.pathname+"?via=share";function ok(){toast("Copied");emit("link-copied")}
if(navigator.clipboard)navigator.clipboard.writeText(u).then(ok,function(){prompt("Copy this",u)});else prompt("Copy this",u)});
[].forEach.call(document.querySelectorAll("[data-fb]"),function(b){b.addEventListener("click",function(){
emit("feedback",{action:b.dataset.fb});if(b.dataset.fb!=="tell-us-more"){$("fbBtns").hidden=true;$("fbThanks").hidden=false}})});
if("IntersectionObserver" in window){var seen=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){emit("gp-seen");seen.disconnect()}})},{threshold:.5});seen.observe($("gp"))}
})();"""


def load():
    """The kitchen's file, refused unless every one of its checks passed."""
    d = json.loads(DATA.read_text())
    failed = [c["check"] for c in d["checks"] if c["status"] != "PASS"]
    if failed or len(d["checks"]) < 6:
        raise SystemExit(f"scan-waits: {DATA.name} hasn't passed its checks ({failed or 'checks missing'}). Run kitchen/scan_waits.py.")
    return d


def page_data(d):
    """What the page needs in the browser: providers with a figure, plus any area's own providers without one."""
    areas = {sub: {"name": a["name"], "p": [code for code, _ in a["providers"]]} for sub, a in d["areas"].items()}
    keep = {c for a in areas.values() for c in a["p"]} | {c for c, p in d["providers"].items() if p["pct_6_plus"] is not None}
    providers = {c: {"name": p["name"], "kind": p["kind"], "town": p["town"], "lat": p["lat"], "lon": p["lon"],
                     "waiting": p["waiting"], "many": p["many_sites"], "pct": p["pct_6_plus"], "med": p["median_weeks"], "med13": p["median_13_plus"]}
                 for c, p in d["providers"].items() if c in keep}
    m = d["meta"]
    return {"meta": {"test_name": m["test_name"], "month_label": m["month_label"], "source": m["source"]},
            "england": {"pct": d["england"]["pct_6_plus"], "med": d["england"]["median_weeks"]},
            "standard": STANDARD, "nearest": NEAREST, "rank_min": RANK_MIN, "providers": providers, "areas": areas}


def gp_block():
    if GP_BLOCK_HTML:
        return GP_BLOCK_HTML
    return ('<p class="notyet"><b>Placeholder, not for publication.</b> Macarena is writing this section. '
            "Nothing here yet is advice.</p>")


def feedback_link():
    if FEEDBACK_FORM_URL:
        return (f'<a class="go" href="{esc(FEEDBACK_FORM_URL)}" data-fb="tell-us-more" target="_blank" rel="noopener">'
                "Tell us more</a>")
    return '<p class="notyet">Tell us more: form link to come (placeholder, not for publication).</p>'


def page(d, base_url, forms=""):
    m, e, c = d["meta"], d["england"], d["counts"]
    url = f"{base_url.rstrip('/')}/scan-waits/"
    title = "Waiting for a scan? See how waits differ near you."
    desc = (f"How long waits for an {m['test_name']} had lasted so far at providers near you, from NHS England's figures "
            f"for {m['month_label']}.")
    data = json.dumps(page_data(d), separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")
    css = re.sub(r"\s*\n\s*", "", REL_CSS + CSS)
    stages = "".join(f'<label class="opt"><input type="radio" name="stage" value="{v}"> {esc(t)}</label>' for v, t in STAGES)
    no_address = c["with_a_figure_but_no_address"]
    missing = (f" {len(no_address)} providers with a figure can't be placed near anyone, because they have sites in several "
               f"places or we hold no address for them. Each is listed only for areas that have 5% or more of their waits "
               f"there." if no_address else "")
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
<div class="rel">
  <p class="eyebrow">The Waiting Times · Scan waits</p>
  <h1>{esc(title)}</h1>
  <p class="pub">NHS England's figures for {esc(m['month_label'])}, published {esc(m['published'])}. The Waiting Times is independent and not affiliated with the NHS.</p>
  <main id="main">
    <section class="card" aria-label="Your scan">
      <div class="fld"><label for="scan">Which scan</label>
        <select id="scan"><option value="mri">{esc(m['test_name'])} (magnetic resonance imaging)</option></select></div>
      <fieldset class="fld"><legend>Where you are up to</legend>{stages}</fieldset>
      <div class="fld" style="margin-bottom:0"><label for="pc">Your postcode</label>
        <div class="lrow"><input id="pc" autocomplete="postal-code" placeholder="e.g. LN1 3AA" maxlength="9" spellcheck="false"><button type="button" class="btn" id="go">Show</button></div>
        <p class="muted small" style="margin:10px 0 0">We don't store your postcode.</p></div>
    </section>
    <div id="out" aria-live="polite"></div>
    <section class="card" id="gp" aria-labelledby="gpH"><h2 id="gpH">What to ask your GP</h2>
      {gp_block()}
    </section>
    <section class="card dont" aria-labelledby="dtH"><h2 id="dtH">What this doesn't tell you</h2>
      <ul>
        <li><b>How soon you'd be seen.</b> The figures show how long waits that were still open at the end of {esc(m['month_label'])} had lasted so far. They are not a forecast of anyone's own wait.</li>
        <li><b>How many people.</b> These are waits, not people. Someone waiting for two scans counts twice.</li>
        <li><b>How long results take.</b> The figure is the wait for the scan only.</li>
        <li><b>The rest of the wait.</b> A scan is one part of a longer wait. Getting referred comes before it. Results and any treatment come after.</li>
        <li><b>What's happened since.</b> The figures are for {esc(m['month_label'])} and will have moved. NHS England can also revise them.</li>
        <li><b>Which hospital.</b> Each figure covers a whole provider, usually an NHS trust (the organisation that runs one or more hospitals). We can't tell which of its hospitals does the scans. Distances are to its main address.</li>
        <li><b>Urgent or routine.</b> Every {esc(m['test_name'])} wait is counted together.</li>
        <li><b>Why.</b> Waits differ from place to place. These figures don't show why.</li>
      </ul>
    </section>
    <section class="card mean" aria-labelledby="mnH"><h2 id="mnH">What the figures mean</h2>
      <ul>
        <li><b>Share that had lasted six weeks or more.</b> {esc(m['definitions']['pct_6_plus'])} This is NHS England's own measure for each provider. {esc(STANDARD)}</li>
        <li><b>Half had lasted less than.</b> The median. NHS England publishes it for England only ({e['median_weeks']:.1f} weeks for an {esc(m['test_name'])} in {esc(m['month_label'])}). For each provider it is our calculation from NHS England's weekly counts, done the same way. Our England figure matches theirs to six decimal places.</li>
        <li><b>England.</b> There were {e['waiting']:,} waits for an {esc(m['test_name'])} at the end of {esc(m['month_label'])}, and {e['pct_6_plus']:.1f}% had lasted six weeks or more. The counts, the share and the median all match NHS England's published England figures.</li>
        <li><b>Who is listed.</b> The {NEAREST} providers nearest to you that had {m['min_waiting']} or more waits, plus any others that hold many of your area's waits. With fewer than {m['min_waiting']}, a share can swing on a handful of waits, so we show "not available". With fewer than {RANK_MIN}, we show the figure, mark it "small numbers" and don't put it in order. {c['providers_with_a_figure']} of {c['providers_with_anyone_waiting']} providers have a figure. They hold {c['share_of_waits_at_providers_with_a_figure']:.1f}% of the waits.{missing}</li>
        <li><b>Independent providers.</b> Some NHS scans are done by independent providers. Their figures count NHS-funded waits only. Independent providers and specialist hospitals often see different patients from a general hospital, so their figures are not like for like.</li>
        <li><b>Near you.</b> A straight line from the rough location of your postcode to each provider's main address. It is not a travel distance.</li>
      </ul>
      <p class="src" style="margin-top:12px">Sources: <a href="{esc(m['source_page'])}">{esc(m['source'])}</a>, full extract and Monthly Diagnostics Timeseries; NHS England, Organisation Data Service (provider addresses); Office for National Statistics postcode data, through postcodes.io. {esc(OGL)}</p>
    </section>
    <section class="card" aria-labelledby="fbH"><h2 id="fbH">Was this useful?</h2>
      <div class="fb" id="fbBtns"><button type="button" class="btn ghost" data-fb="yes">Yes</button><button type="button" class="btn ghost" data-fb="no">No</button></div>
      <p id="fbThanks" hidden>Thanks. That's recorded as a count, with nothing about you.</p>
      {feedback_link()}
    </section>
    <button type="button" class="btn ghost wide" id="cpL">Copy link to this page</button>
  </main>
  <footer class="foot" style="margin-top:20px"><p>NHS England's figures, analysis by The Waiting Times. {esc(OGL)}</p><p>Independent. Not affiliated with or endorsed by the NHS.</p></footer>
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
    d = load()
    out = dist / "scan-waits"
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(page(d, base_url, forms))
    return d["meta"]["month"]
