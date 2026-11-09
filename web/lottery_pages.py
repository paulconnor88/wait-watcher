"""The postcode lottery page and its 36 area pages, and the holding page at /, for web/build.py.

    /postcode-lottery/              England's three stages, the postcode box and the area list
    /postcode-lottery/<area>        one static page per NHS area (written as <area>.html; Netlify serves it without
                                    the extension), with its own sharing card

Every figure comes from out/the-whole-wait/facts.json (the analysis's figures, by ONS area code and month), and each
one is checked against out/the-whole-wait/data/areas.csv before it's used: the build stops on any difference. The
neighbours come from web/lottery/neighbours.json (web/lottery/neighbours.py). The latest-data line reads the month and
NHS England's publication dates from the data. Nothing here is typed by hand except words.
"""
import csv
import datetime
import html
import json
import re
from pathlib import Path

WEB = Path(__file__).resolve().parent
P = WEB.parent
WW = P / "out/the-whole-wait"
esc = html.escape
# The posts' via tags (web/data/posts.json): a visit arriving with one of these counts as arrival "post"
POST_TAGS = ",".join(pl["via"] for p in json.loads((WEB / "data/posts.json").read_text())["posts"] for pl in p["platforms"] if pl.get("via"))
NUM = ["", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]

# The three stages: facts.json code, areas.csv column (for the cross-check), how it's shown
STAGES = {
    "tests": ("DM01.OVER_6", "tests_pct_6_plus", 1),
    "still": ("RTT.WAITING_MEDIAN", "waiting_median", 1),
    "treated": ("RTT.TREATED_MEDIAN", "treated_median", 1),
    "gp": ("GP.SAME_DAY", "pct_same_day", 0),
}


def nice(name):
    """"NHS LINCOLNSHIRE INTEGRATED CARE BOARD" -> "NHS Lincolnshire Integrated Care Board" (kitchen's rules)."""
    keep, small = {"NHS", "ICB"}, {"and", "of", "the", "upon", "on"}
    words = []
    for i, w in enumerate(name.split()):
        bare = re.sub(r"[^A-Za-z]", "", w)
        words.append(w if bare in keep else w.lower() if i and w.lower() in small else
                     re.sub(r"(^|[-(])([a-z])", lambda m: m.group(1) + m.group(2).upper(), w.lower()))
    return re.sub(r"-(On|Upon|In|By|The|Under|Le)-", lambda m: m.group(0).lower(), " ".join(words))


def slug(n):
    return re.sub(r"[^a-z0-9]+", "-", n.lower()).strip("-")


def month_label(m):
    return datetime.date(int(m[:4]), int(m[5:]), 1).strftime("%B %Y")


def second_thursday(y, m):
    d = datetime.date(y, m, 1)
    return d + datetime.timedelta(days=(3 - d.weekday()) % 7 + 7)


# ---------------------------------------------------------------- the data

def load():
    facts = json.loads((WW / "facts.json").read_text())
    csv_rows = {r["area"]: r for r in csv.DictReader(open(WW / "data/areas.csv"))}
    nb = json.loads((WEB / "lottery/neighbours.json").read_text())
    by = {}
    for f in facts["figures"]:
        if f["period"] == "now":
            by.setdefault(f["area"], {})[f["code"]] = f
    months = {f["month"] for a in by.values() for k, (code, _, _) in STAGES.items() if (f := a.get(code))}
    if len(months) != 1:
        raise SystemExit(f"The postcode lottery's stages don't share one month: {sorted(months)}")
    month = months.pop()

    def value(area, key):
        code, col, _ = STAGES[key]
        f = by[area][code]
        if f["month"] != month:
            raise SystemExit(f"{area} {code}: month {f['month']}, not {month}")
        v = f["value"]
        if area != "England":
            c = csv_rows[area][col]
            cv = round(float(c), 2) if c not in ("", None) else None
            if cv != v:
                raise SystemExit(f"{area} {code}: facts.json {v} but areas.csv {cv}: rerun the analysis")
        return v

    no_data = facts["coverage"]["rtt_no_data_now"]
    areas = []
    for area in sorted(a for a in by if a != "England"):
        f0 = by[area][STAGES["tests"][0]]
        a = {"name": area, "ons": f0["ons"], "ods": f0["ods"], "slug": slug(area),
             "icb": nice(csv_rows[area]["icb"]), **{k: value(area, k) for k in STAGES}}
        if (a["still"] is None) != (area in no_data):
            raise SystemExit(f"{area}: the hospital figure and the no-data list disagree")
        a["noData"] = no_data.get(area)
        areas.append(a)
    if len(areas) != facts["coverage"]["areas"]:
        raise SystemExit(f"{len(areas)} areas, not the {facts['coverage']['areas']} the analysis covers")
    eng = {k: value("England", k) for k in STAGES}

    # Neighbours, by ONS code, nearest centroid first
    ons = {a["ons"]: a for a in areas}
    if set(ons) != set(nb["centroid_km"]):
        raise SystemExit("neighbours.json and facts.json name different areas")
    for a in areas:
        mine = [b for p in nb["pairs"] for b in p if a["ons"] in p and b != a["ons"]]
        cx, cy = nb["centroid_km"][a["ons"]]
        dist = lambda o: ((nb["centroid_km"][o][0] - cx) ** 2 + (nb["centroid_km"][o][1] - cy) ** 2) ** .5
        a["neighbours"] = [ons[o]["slug"] for o in sorted(mine, key=lambda o: (dist(o), ons[o]["name"]))]

    # The latest-data line: the month, and when NHS England publishes the next one (RTT and DM01 publish together,
    # on the second Thursday of the month after next; the date the current month went up is in _published.json)
    pub = json.loads((P / "data/raw/rtt/_published.json").read_text())[month]["published"]
    py, pm = int(pub[:4]), int(pub[5:7])
    nxt = second_thursday(py + pm // 12, pm % 12 + 1)
    ny, nm = int(month[:4]), int(month[5:])
    next_month = datetime.date(ny + nm // 12, nm % 12 + 1, 1).strftime("%B")
    return {"areas": areas, "eng": eng, "month": month, "monthLabel": month_label(month), "published": pub,
            "next": nxt, "nextMonth": next_month, "gapLimit": facts["rules"]["gap_limit_pct"]}


# ---------------------------------------------------------------- words (as the prototype has them)

def f1(v):
    return f"{v:.1f}"


def gp(v):
    return str(round(v))


def share(p):
    """A share in words: "more than half of", "almost half of", "about one in four"."""
    if p >= 50:
        return "more than half of"
    if p >= 40:
        return "almost half of"
    n = round(100 / p)
    return f"about one in {NUM[n] if n < len(NUM) else n}"


def ordinal(n):
    return f"{n}{'th' if 11 <= n % 100 <= 13 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def finding(a, d):
    """The stage where the area is furthest from England, relative to England's figure: tests or hospital (people still
    waiting), never GP. With no hospital figure, tests only."""
    e, m = d["eng"], d["monthLabel"]
    tg = abs(a["tests"] - e["tests"]) / e["tests"]
    hg = abs(a["still"] - e["still"]) / e["still"] if a["still"] is not None else -1
    if tg >= hg:
        return (f"In {a['name']}, {share(a['tests'])} waits for a test had passed six weeks in {m} "
                f"({f1(a['tests'])}%). Across England it was {share(e['tests'])} ({f1(e['tests'])}%)."), "tests"
    return (f"In {a['name']}, the typical wait on the hospital waiting list was {f1(a['still'])} weeks in {m}, "
            f"against {f1(e['still'])} weeks across England."), "still"


def direction(v, e, dp):
    """hi / lo / level, compared at the precision shown, so a "higher" never sits beside two equal numbers."""
    rv, re_ = round(v, dp), round(e, dp)
    return "hi" if rv > re_ else "lo" if rv < re_ else "level"


# ---------------------------------------------------------------- HTML

def spread(d, a, key, unit, lo_word, hi_word, judged):
    rows = sorted((x for x in d["areas"] if x[key] is not None), key=lambda x: (x[key], x["name"]))
    lo, hi, e = rows[0], rows[-1], d["eng"][key]
    dp = STAGES[key][2]
    show = (lambda v: f"{f1(v)}{unit}") if dp else (lambda v: f"{gp(v)}{unit}")
    pos = lambda v: f"{(v - lo[key]) / (hi[key] - lo[key]) * 100:.1f}"
    rank = len(rows) - rows.index(a)
    dot = direction(a[key], e, dp) if judged else "n"
    out = (f'<div class="spread" aria-hidden="true"><div class="tr"></div><em class="e" style="left:{pos(e)}%"></em>'
           f'<i class="me {dot}" style="left:{pos(a[key])}%"></i></div>'
           f'<div class="spkey"><span>{lo_word} in England<b>{esc(lo["name"])}, {show(lo[key])}</b></span>'
           f'<span class="r">{hi_word} in England<b>{esc(hi["name"])}, {show(hi[key])}</b></span></div>')
    if judged:
        place = "The highest" if rank == 1 else "The lowest" if rank == len(rows) else f"{ordinal(rank)} highest"
        out += f'<p class="rank">{place} of {len(rows)} areas. The black line is England.</p>'
    else:
        out += f'<p class="rank plain">Where {esc(a["name"])} sits, out of {len(rows)} areas. The black line is England.</p>'
    return out


def stage_tests(d, a=None):
    e, m = d["eng"]["tests"], d["monthLabel"]
    if a is None:
        nums, extra = f'<div class="big">{f1(e)}<small>%</small></div>', ""
    else:
        c = direction(a["tests"], e, 1)
        word = {"hi": "Higher than England", "lo": "Lower than England", "level": "Level with England"}[c]
        nums = f'<div class="big {c}">{f1(a["tests"])}<small>%</small></div><div class="eng">England <b>{f1(e)}%</b></div>'
        extra = f'<span class="cmp {c}">{word}</span>'
    return (f'<section class="stage" aria-labelledby="st1"><h3 id="st1">Tests and scans <span>{m}</span></h3>'
            f'<div class="nums">{nums}</div>{extra}'
            '<p class="what">Share of waits for a test that had passed six weeks. The national standard is under 1%.</p>'
            + (spread(d, a, "tests", "%", "Lowest", "Highest", True) if a else "") + "</section>")


def stage_hospital(d, a=None):
    e, et, m = d["eng"]["still"], d["eng"]["treated"], d["monthLabel"]
    head = f'<section class="stage" aria-labelledby="st2"><h3 id="st2">Hospital treatment <span>{m}</span></h3>'
    if a is not None and a["still"] is None:
        return (head + '<div class="big nd">No data</div>'
                f'<p class="gap">Hospitals holding more than {d["gapLimit"]:g}% of this area\'s waits sent no figures, so we don\'t '
                f'estimate one. England\'s typical wait was {f1(e)} weeks.</p></section>')
    if a is None:
        nums, extra = f'<div class="big">{f1(e)}<small> weeks</small></div>', ""
        second = f'Waits that ended in treatment in {m} had lasted <b>{f1(et)} weeks</b>.'
    else:
        c = direction(a["still"], e, 1)
        word = {"hi": "Longer than England", "lo": "Shorter than England", "level": "Level with England"}[c]
        nums = f'<div class="big {c}">{f1(a["still"])}<small> weeks</small></div><div class="eng">England <b>{f1(e)} weeks</b></div>'
        extra = f'<span class="cmp {c}">{word}</span>'
        second = f'Waits that ended in treatment in {m} had lasted <b>{f1(a["treated"])} weeks</b> (England {f1(et)} weeks).'
    return (head + f'<div class="nums">{nums}</div>{extra}'
            '<p class="what">Typical wait so far for <b>waits still on</b> the planned hospital waiting list.</p>'
            f'<div class="second">{second}</div>'
            + (spread(d, a, "still", " wks", "Shortest", "Longest", True) if a else "") + "</section>")


def stage_gp(d, a=None):
    e, m = d["eng"]["gp"], d["monthLabel"]
    v = e if a is None else a["gp"]
    eng = "" if a is None else f'<div class="eng">England <b>{gp(e)}%</b></div>'
    return (f'<section class="stage" aria-labelledby="st3"><h3 id="st3">GP appointments: seen the same day <span>{m}</span></h3>'
            f'<div class="nums"><div class="big">{gp(v)}<small>%</small></div>{eng}</div>'
            f'<p class="what">Of every 100 GP appointments, {gp(v)} happened on the same day they were booked.</p>'
            '<p class="gap"><b>What this doesn\'t tell you.</b> How long it took to get through on the phone or online before the '
            'booking was made. And it counts check-ups and jabs booked weeks ahead on purpose, so a lower number doesn\'t mean '
            'it\'s harder to see a GP.</p>'
            + (spread(d, a, "gp", "%", "Lowest", "Highest", False) if a else "") + "</section>")


def latest_line(d):
    when = f"{d['next'].day} {d['next'].strftime('%B')}"
    return (f'<p class="latest" id="latest">{d["monthLabel"]} is the latest month NHS England has '
            f'published for hospital waits and tests. {d["nextMonth"]}\'s figures are due on {when}. '
            f'<a href="/latest/">What changed in {d["monthLabel"]}</a></p>')


def look_box(d):
    return f"""<section class="look" aria-label="Find your area">
    <label for="pc">Your postcode</label>
    <div class="lrow"><input id="pc" autocomplete="postal-code" placeholder="e.g. LN1 3AA" maxlength="9" spellcheck="false"><button type="button" class="btn" id="go">Show</button></div>
    <p class="small">We don't store your postcode. <button type="button" class="linkbtn" id="pickT" aria-expanded="false" aria-controls="areaList">Or choose your area</button></p>
    <div id="lookMsg" aria-live="polite"></div>
    <div id="areaList" hidden>
      <label for="af" class="vh">Search areas</label>
      <input id="af" class="search" placeholder="Start typing an area" autocomplete="off">
      <ul class="arealist" id="al">{''.join(f'<li><a href="/postcode-lottery/{x["slug"]}" data-a="{x["slug"]}">{esc(x["name"])}</a></li>' for x in d["areas"])}</ul>
      <p class="small" id="alNone" hidden>No area matches that.</p>
    </div>
    <script type="application/json" id="areaCodes">{json.dumps({x["ons"]: x["slug"] for x in d["areas"]}, separators=(",", ":"))}</script>
  </section>
  {latest_line(d)}"""


def follow(links):
    return f"""<section class="follow" aria-labelledby="fH">
    <h2 id="fH">Follow the investigation</h2>
    <p>New NHS figures land every month. We follow what changes.</p>
    <div class="fbtns"><a class="btn ghost" href="{esc(links['linkedin'])}" data-f="linkedin">LinkedIn</a><a class="btn ghost" href="{esc(links['substack_subscribe'])}" data-f="substack">Substack</a></div>
  </section>"""


def footer(d):
    m = d["monthLabel"]
    return f"""<footer class="foot">
    <p><b>What the figures mean.</b> Tests: the share of waits for a test that had passed six weeks. Hospital: the typical (median) wait on the planned hospital waiting list, for waits still on the list and for waits that ended in treatment that month. It doesn't cover urgent or cancer care. GP: of all GP appointments, the share that took place on the same day they were booked. All figures {m}.</p>
    <p><b>Sources.</b> NHS England referral to treatment (RTT), diagnostics (DM01) and GP appointments data; ONS boundaries. Open Government Licence v3.0.</p>
    <p>These are typical waits for groups of patients. They are not a prediction of any one person's wait.</p>
  </footer>"""


def compare_data(d, a):
    """The figures the compare blocks redraw from, for every area and England (no figure is computed in the page)."""
    rows = [{"s": x["slug"], "n": x["name"], "t": round(x["tests"], 1), "h": None if x["still"] is None else round(x["still"], 1),
             "g": round(x["gp"])} for x in d["areas"]]
    return json.dumps({"me": a["slug"], "start": a["neighbours"][:2], "month": d["monthLabel"], "areas": rows,
                       "eng": {"t": round(d["eng"]["tests"], 1), "h": round(d["eng"]["still"], 1), "g": round(d["eng"]["gp"])}},
                      separators=(",", ":")).replace("</", "<\\/")


def area_body(d, a, links):
    sentence, stage = finding(a, d)
    key = "tests" if stage == "tests" else "still"
    c = direction(a[key], d["eng"][key], 1)
    n = len(a["neighbours"][:2])
    start, them = ("the two nearest areas", "them") if n == 2 else ("the nearest area", "it")
    return f"""{look_box(d)}
  <main id="main" class="result">
    <h2 class="area-h" id="aH">{esc(a['name'])}</h2><p class="icb">{esc(a['icb'])}</p>
    <p class="finding {c}">{esc(sentence)}</p>
    <div class="stages">{stage_tests(d, a)}{stage_hospital(d, a)}{stage_gp(d, a)}</div>
    <div class="take"><button type="button" class="btn" id="lk" data-slug="{a['slug']}">Copy link to this page</button></div>
    <section aria-labelledby="cmpH">
      <h2 class="sec" id="cmpH">Compare areas</h2><p class="icb">We've started you with {start}. Swap {them} for any area in England.</p>
      <div class="cmpchips" id="cmpchips"></div>
      <div id="cmpAdd" hidden><label for="cf" class="vh">Search areas to add</label><input id="cf" class="search" placeholder="Start typing an area" autocomplete="off"><ul class="arealist" id="cl"></ul></div>
      <div id="cmpbody"><noscript><p class="small">Comparing areas needs JavaScript.</p></noscript></div>
    </section>
    <script type="application/json" id="cmpData">{compare_data(d, a)}</script>
  </main>
  {follow(links)}
  {footer(d)}""", sentence


def base_body(d, links):
    return f"""{look_box(d)}
  <main id="main" class="result">
    <h2 class="sec">Across England</h2><p class="icb">{d['monthLabel']}. Enter a postcode to see your area beside these.</p>
    <div class="stages">{stage_tests(d)}{stage_hospital(d)}{stage_gp(d)}</div>
  </main>
  {follow(links)}
  {footer(d)}"""


def shell(title, description, url, body, css, fonts, base_url, forms="", area="none"):
    """A page with nothing but the masthead and its own content: no navigation, no site footer."""
    abs_url = base_url.rstrip("/") + url
    image = base_url.rstrip("/") + "/assets/share-postcode-lottery.png"
    return f"""<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{esc(abs_url)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="The Waiting Times">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{esc(abs_url)}">
<meta property="og:image" content="{esc(image)}">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:image:alt" content="The Waiting Times: the postcode lottery. How long do people wait where you live?">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#F7F1E6">
{fonts}
<style>{css}</style>
<link rel="icon" href="/assets/mark.svg" type="image/svg+xml">
<script src="/assets/track.js" defer></script><script src="/assets/lottery.js" defer></script>
</head>
<body data-page="postcode-lottery" data-area="{area}" data-post-tags="{POST_TAGS}">
<a class="skip" href="#main">Skip to content</a>
<div class="wrap lottery">
  <header class="mast"><p class="name">The Waiting Times</p><div class="rule" aria-hidden="true"></div></header>
  <p class="eyebrow">The postcode lottery</p>
  <h1>How long do people wait where you live?</h1>
  <p class="lede">See waits for tests, hospital treatment and GP appointments in your area, compared with the rest of England.</p>
  {body}
</div>
<div class="toast" id="toast" role="status"></div>
{forms}
</body>
</html>
"""


def build_lottery(dist, site_css, fonts, links, base_url, forms=""):
    d = load()
    css = site_css + re.sub(r"/\*.*?\*/|\s*\n\s*", "", (WEB / "assets/lottery.css").read_text(), flags=re.S)
    out = dist / "postcode-lottery"
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(shell("The postcode lottery: how long do people wait where you live?",
        f"Waits for tests, hospital treatment and GP appointments in every NHS area in England, against England, {d['monthLabel']}.",
        "/postcode-lottery/", base_body(d, links), css, fonts, base_url, forms))
    for a in d["areas"]:
        body, sentence = area_body(d, a, links)
        (out / f"{a['slug']}.html").write_text(shell(f"{a['name']}: how long do people wait?", sentence,
                                                     f"/postcode-lottery/{a['slug']}", body, css, fonts, base_url, forms, a["slug"]))
    # What the area pages were built from, figure by figure (for the data check)
    (out / "figures.json").write_text(json.dumps({"month": d["month"], "england": d["eng"],
        "areas": [{k: a[k] for k in ("name", "slug", "ons", "tests", "still", "treated", "gp", "noData", "neighbours")} for a in d["areas"]]}, indent=1))
    print(f"  postcode lottery: 1 page + {len(d['areas'])} area pages, {d['monthLabel']}, next due {d['next']}")
    return d


# ---------------------------------------------------------------- the holding page, /

STRAPLINE = "NHS waiting data, made clear for everyone."


def build_home(dist, site_css, fonts, links, base_url):
    """The masthead, the strapline, one card into the postcode lottery and the two follow buttons. Nothing else: no
    navigation, no other links."""
    css = site_css + re.sub(r"/\*.*?\*/|\s*\n\s*", "", (WEB / "assets/lottery.css").read_text(), flags=re.S)
    url, image = base_url.rstrip("/") + "/", base_url.rstrip("/") + "/assets/share-postcode-lottery.png"
    title = "The Waiting Times"
    posted = re.search(r"^date: (\d{4}-\d\d-\d\d)$", (WEB / "content/postcode-lottery.md").read_text(), re.M).group(1)   # the post's date
    pd_ = datetime.date.fromisoformat(posted)
    posted_label = f"{pd_.day} {pd_.strftime('%B %Y')}"
    (dist / "index.html").write_text(f"""<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{title}</title>
<meta name="description" content="{esc(STRAPLINE)}">
<link rel="canonical" href="{esc(url)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="The Waiting Times">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{esc(STRAPLINE)} The postcode lottery: how long do people wait where you live?">
<meta property="og:url" content="{esc(url)}">
<meta property="og:image" content="{esc(image)}">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:image:alt" content="The Waiting Times: the postcode lottery. How long do people wait where you live?">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#F7F1E6">
{fonts}
<style>{css}</style>
<link rel="icon" href="/assets/mark.svg" type="image/svg+xml">
<script src="/assets/track.js" defer></script>
</head>
<body data-page="home" data-post-tags="{POST_TAGS}">
<div class="wrap lottery home">
  <header class="mast home-mast"><h1 class="name">The Waiting Times</h1><div class="rule" aria-hidden="true"></div>
    <p class="strap">{esc(STRAPLINE)}</p></header>
  <main id="main">
    <a class="home-card" href="/postcode-lottery/"><span class="eyebrow">The postcode lottery <span class="home-date">· <time datetime="{posted}">{posted_label}</time></span></span><span class="home-q">How long do people wait where you live?</span><span class="home-go" aria-hidden="true">See your area →</span></a>
    <div class="fbtns home-follow"><a class="btn ghost" href="{esc(links['linkedin'])}" data-f="linkedin">Follow us on LinkedIn</a><a class="btn ghost" href="{esc(links['substack_subscribe'])}" data-f="substack">Follow us on Substack</a></div>
  </main>
</div>
</body>
</html>
""")
    print("  home: the holding page")
