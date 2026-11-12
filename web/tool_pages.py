"""The explorer for web/build.py: /explore/ (assets/explorer.js), deployed but unlinked, /privacy/, the data files
under /data/, and the redirects that send the earlier pages (/data/, its view, explore, build, saved and archive pages)
to the explorer, and /topics/ to the home page.

The cuts come from web/tool/out/ (made by web/tool/cuts.py and web/tool/index.py) and only ship if
web/tool/check_cuts.py passed and no file has changed since: the build stops otherwise. The posts' charts, the
from-the-post banner, the back-links and Latest writing come from web/data/posts.json, checked here against the index.
"""
import hashlib
import html
import json
import re
import shutil
from pathlib import Path
from urllib.parse import quote

WEB = Path(__file__).resolve().parent
OUT = WEB / "tool" / "out"
POSTS = json.loads((WEB / "data/posts.json").read_text())["posts"]
esc = html.escape

# The explorer's forms, as static copies so Netlify detects them at deploy (the page posts with fetch): event-log,
# which netlify/functions/event-log.mjs forwards every event to (these fields are that file's FIELDS); talk, the
# 15-minute-call email; and feedback, "Leave us feedback". There are no per-event forms.
EVENT_FIELDS = re.findall(r'"(\w+)"', re.search(r"export const FIELDS = \[(.*?)\];",
                          (WEB / "netlify/functions/event-log.mjs").read_text(), re.S).group(1))   # the function's own list
_form = lambda name, fields: (f'<form name="{name}" data-netlify="true" netlify-honeypot="bot-field" hidden>'
                              + "".join(f'<input name="{f}">' for f in fields) + '<input name="bot-field"></form>')
EVENT_FORM = _form("event-log", EVENT_FIELDS)
EXPLORER_FORMS = EVENT_FORM + _form("talk", ["email", "purpose"]) + _form("feedback", ["message", "email", "view"])

# The earlier pages, retired: each redirects to the explorer (Netlify passes the query string through)
REDIRECTS = """/data/            /explore/  301
/data/index.html  /explore/  301
/data/view/*      /explore/  301
/data/explore/*   /explore/  301
/data/build/*     /explore/  301
/data/saved/*     /explore/  301
/data/archive/*   /explore/  301
/data/privacy/*   /privacy/  301
/topics/*         /          301
"""


def explorer_url(st, via=None):
    """The same URL as EXP.toQuery() in assets/explore-engine.js, parameter for parameter."""
    p = []
    for k in ("sp", "by", "measure", "window", "month", "hl", "view", "via"):
        v = via if k == "via" else st.get(k)
        if k == "window" and st.get("measure") != "trend":
            continue
        if k == "view" and (v == "rank" or st.get("measure") == "trend"):
            continue
        if not v:
            continue
        p.append(f"{k}={','.join(quote(x, safe='') for x in v) if k == 'hl' else quote(str(v), safe='')}")
    return "/explore/?" + "&".join(p)


def checked_index():
    """The explorer's index.json, if the data check passed on exactly these files."""
    check_path = OUT / "check.json"
    if not check_path.exists():
        raise SystemExit("No web/tool/out/check.json: run cuts.py, index.py, then check_cuts.py (web/tool/README.md).")
    check = json.loads(check_path.read_text())
    if check["status"] != "PASS":
        raise SystemExit(f"The cuts failed their check ({len(check['fails'])} problems): see web/tool/data-check.md.")
    files = {str(p.relative_to(OUT)): p for p in OUT.rglob("*.json") if p.name != "check.json"}
    if set(files) != set(check["files"]):
        raise SystemExit("The cut files changed since their check: run python3 web/tool/check_cuts.py again.")
    for rel, p in files.items():
        if hashlib.sha256(p.read_bytes()).hexdigest() != check["files"][rel]:
            raise SystemExit(f"{rel} changed since its check: run python3 web/tool/check_cuts.py again.")
    return json.loads((OUT / "index-v2.json").read_text())


def checked_posts(ix, themes, long_date):
    """posts.json for the page: titles, dates and findings from the theme pages, every chart an explorer state that
    resolves to a checked cut with every highlight in it."""
    things = {t["id"]: (d, t) for d in ix["datasets"] if d["status"] == "live" for t in d["things"]}

    def check_chart(pid, i, c):
        s = c["state"]
        if s["sp"] not in things:
            raise SystemExit(f"posts.json: {pid} chart {i}: no checked data for {s['sp']}.")
        d, t = things[s["sp"]]
        if s["month"] not in t["months"]:
            raise SystemExit(f"posts.json: {pid} chart {i}: no {s['sp']} cut for {s['month']}.")
        g = next((x for x in d["geographies"] if x["id"] == s["by"] and x["status"] == "live"), None)
        m = next((x for x in d["measures"] if x["id"] == s["measure"]), None)
        if not g or not m or s.get("view", "rank") not in {v["id"] for v in ix["views"]}:
            raise SystemExit(f"posts.json: {pid} chart {i}: geography, measure or view isn't in the index.")
        if m["kind"] == "series" and s.get("window") not in {w["id"] for w in m["windows"]}:
            raise SystemExit(f"posts.json: {pid} chart {i}: a series needs one of the index's windows.")
        cut = json.loads((OUT / "rtt" / s["sp"] / f"{s['month']}.json").read_text())
        ids = {r["id"] for r in cut[g["rows"]]}
        for h in s.get("hl", []):
            if h not in ids:
                raise SystemExit(f"posts.json: {pid} chart {i}: highlight {h} isn't in the {s['month']} cut.")
        return {"label": c["label"], "state": {"view": "rank", "hl": [], **s}}

    meta = {m["id"]: m for m, _, _ in themes}
    posts = []
    for p in POSTS:
        m = meta.get(p["id"], {})
        post = {"id": p["id"], "title": p.get("title") or m["title"], "date": p.get("date") or m["date"],
                "finding": p.get("finding") or m.get("headline", ""), "read": p["read"], "platforms": p["platforms"],
                "charts": [check_chart(p["id"], i, c) for i, c in enumerate(p.get("charts", []), 1)]}
        post["dateLabel"] = long_date(post["date"])
        posts.append(post)
    return sorted(posts, key=lambda x: x["date"], reverse=True)


def post_live_link(pid):
    """The explorer URL of a post's first chart, for the article's "pull the thread" link (None if it has none)."""
    p = next((x for x in POSTS if x["id"] == pid and x.get("charts")), None)
    return explorer_url({"view": "rank", "hl": [], **p["charts"][0]["state"]}) if p else None


def build_tool(themes, page, masthead, long_date, links, dist):
    ix = checked_index()
    data = dist / "data"
    data.mkdir(exist_ok=True)
    shutil.copy(OUT / "index-v2.json", data / "index.json")
    shutil.copytree(OUT / "rtt", data / "cuts" / "rtt")
    posts = checked_posts(ix, themes, long_date)
    (data / "posts.json").write_text(json.dumps({"posts": posts}, separators=(",", ":")))
    (dist / "_redirects").write_text(REDIRECTS)

    patient = links.get("patient_tool")
    if not patient:
        print("  WARNING: site.json links.patient_tool is not set; the patient link points to a placeholder.")
        patient = "/#patient-tool-link-needed"
    css = re.sub(r"/\*.*?\*/|\s*\n\s*", "", (WEB / "assets/explorer.css").read_text(), flags=re.S)
    follow = (f'<a href="{esc(links["linkedin"])}">Follow on LinkedIn</a><a href="{esc(links["substack_subscribe"])}">Follow on Substack</a>'
              f'<button type="button" class="head-link" data-feedback aria-haspopup="dialog">Leave us feedback</button>')

    # The first question, written from the index's defaults so the page has its heading before the script runs
    rtt = next(d for d in ix["datasets"] if d["status"] == "live")
    dflt = ix["defaults"]
    first_q = (f"{next(m['label'] for m in rtt['measures'] if m['id'] == dflt['measure'])} for "
               f"{next(t['name'] for t in rtt['things'] if t['id'] == dflt['sp'])} across "
               f"{next(g['label'] for g in rtt['geographies'] if g['id'] == dflt['by'])}, {rtt['months'][-1]['label']}")
    tabs = "".join(f'<button type="button" id="tab-{v["id"]}" data-view="{v["id"]}" aria-pressed="{str(v["id"] == "rank").lower()}">{esc(v["label"])}</button>'
                   for v in ix["views"])
    words = ["No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine"]
    charts_line = lambda n: f"{words[n] if n < 10 else n} live chart{'' if n == 1 else 's'}." if n else "No live charts yet."
    writing = f"""<section class="writing" aria-labelledby="wH">
    <h2 id="wH">Latest writing</h2>
    <ul>{''.join(f'<li><a href="{esc(p["read"])}" data-post="{esc(p["id"])}" data-from="latest-writing">{esc(p["title"])}</a><span>{esc(p["dateLabel"])}. {charts_line(len(p["charts"]))}</span></li>' for p in posts[:3])}</ul>
    <a href="{esc(links['substack'])}" data-post="substack" data-from="latest-writing">All writing on Substack</a>
  </section>"""

    (dist / "explore").mkdir(parents=True, exist_ok=True)
    (dist / "explore/index.html").write_text(page("Explore the data | The Waiting Times", f"""<div class="mast-compact"><p class="name"><a href="/">The Waiting Times</a></p><div class="rule" aria-hidden="true"></div></div>
<main id="main" class="explorer">
<div id="explorer">
  <aside class="from" id="from" hidden aria-label="From the post">
    <div class="from-body"><p><b id="fromTitle"></b> <span id="fromLine"></span> <a id="readPost" href="/">Read the post</a></p>
      <div class="pcharts" id="pcharts" role="group" aria-label="Charts in this post"></div></div>
    <button type="button" class="x" id="fromX" aria-label="Dismiss the post's charts">×</button>
  </aside>
  <h1 class="q" id="q">{esc(first_q)}</h1>
  <div class="hlrow" id="hlrow"></div>
  <section class="card" aria-label="Chart">
    <div class="tabs3" role="group" aria-label="Chart view">{tabs}</div>
    <div id="chart"><noscript><p>The explorer needs JavaScript to draw its charts. The posts below have their figures in the text.</p></noscript></div>
    <div id="notes"></div>
    <p class="source"><span class="dot" aria-hidden="true"></span><span id="srcLine"></span></p>
  </section>
  <p class="caption" id="caption" aria-live="polite"></p>
  <p class="writ" id="writ" hidden></p>
  <div class="pulse" id="pulse"><span>Does this look right to you?</span><button type="button" class="pb" data-pl="yes">Yes</button><button type="button" class="pb" data-pl="unsure">Not sure</button><button type="button" class="pb" data-pl="off">Something looks off</button></div>
  <div class="take"><button type="button" class="btn" id="dl">Download chart</button><button type="button" class="btn ghost" id="cp">Copy sentence and source</button><button type="button" class="btn ghost" id="lk">Copy link</button></div>
  <section class="after" id="after" hidden aria-labelledby="afterH">
    <h2 id="afterH">Quick one: what's it for?</h2>
    <p id="afterP">Optional, and it helps decide what to build next.</p>
    <div class="purpose" id="purpose" role="group" aria-labelledby="afterH">
      <button type="button" class="pchip" data-p="news" data-talk="yes">A news story</button><button type="button" class="pchip" data-p="nhs" data-talk="yes">NHS work</button><button type="button" class="pchip" data-p="own-care">My own care</button><button type="button" class="pchip" data-p="research">Research or teaching</button><button type="button" class="pchip" data-p="curious">Just curious</button>
    </div>
  </section>
  <section class="card ask-card" id="talk" hidden aria-labelledby="talkH">
    <h2 id="talkH">Could we talk for 15 minutes?</h2>
    <p>We're shaping this with the people who use it. Leave an email and we'll be in touch to set up a call. Nothing else is sent to it.</p>
    <label for="talkEmail" class="vh">Email address</label><input id="talkEmail" type="email" placeholder="you@newsroom.co.uk" autocomplete="email">
    <p class="source err" id="talkErr" role="alert"></p>
    <p class="hp"><label>Leave this empty <input id="talkBot" tabindex="-1" autocomplete="off"></label></p>
    <button type="button" class="btn" id="talkBtn">Count me in</button> <button type="button" class="linkish" id="talkNo">Not now</button>
  </section>
  <section class="card ask-card" id="sub" hidden aria-labelledby="subH">
    <h2 id="subH">Get the next analysis</h2>
    <p>New NHS data lands every month. We write up what changed, about twice a month, on Substack.</p>
    <a class="btn ghost" id="subBtn" href="{esc(links['substack_subscribe'])}">Follow on Substack</a>
  </section>
  {writing}
  <nav class="follow" aria-label="Follow and feedback">{follow}</nav>
  <p class="foot"><span id="foot-note"></span><br>On a waiting list yourself? <a href="{esc(patient)}">Find where you could be seen sooner</a> · <a href="/privacy/">What we keep</a></p>
</div>
</main>
<dialog class="sheet" id="sheet" aria-labelledby="sheetH"><h2><span id="sheetH"></span><button type="button" id="sheetX" aria-label="Close">×</button></h2><div id="sheetBody"></div></dialog>
<div class="toast" id="toast" role="status"></div>""", "home", "Ask NHS England's waiting list data a question, and take the answer away: the share waiting over a year, typical waits and trends, by NHS area and hospital trust.",
        ["explore-engine.js", "explorer.js"], css=css, forms=EXPLORER_FORMS, bar=f'<nav aria-label="Follow and feedback" class="head-follow">{follow}</nav>'))

    (dist / "privacy").mkdir()
    (dist / "privacy/index.html").write_text(page("What we keep | The Waiting Times", f"""{masthead(small=True)}<main id="main">
<section class="block"><h1>What we keep</h1>
<ul class="sources">
<li>Our pages count what people do on them: which page a visit starts on, which charts and tabs they open, what they change, what they copy or download, whether a chart looked right, and which post or shared link they came from. Each of those is sent on its own, with no name, email, code or cookie attached, so nothing ties one visit to the next.</li>
<li>If you tell us what you couldn't find, or that something looks off, we keep what you typed, with any email address, phone number or postcode taken out.</li>
<li>If you leave feedback, we keep your message (with email addresses, phone numbers and postcodes taken out) and the chart you were on. An email is optional: leave one only if you'd like a reply.</li>
<li>If you leave an email to talk to us for 15 minutes, it goes to a form of its own with the one thing you chose ("a news story" or "NHS work"). We use it to set up the call and nothing else.</li>
<li>No accounts, no passwords, no third-party analytics and no cookies. Forms are handled by Netlify, our host.</li>
<li>To have your email removed, reply to any of our Substack emails or message us on <a href="{esc(links['linkedin'])}">LinkedIn</a>.</li>
</ul></section>
</main>""", "", "What The Waiting Times keeps, and why."))
    print(f"  explorer: {sum(len(t['months']) for t in rtt['things'])} cuts, data to {rtt['months'][-1]['label']}")
