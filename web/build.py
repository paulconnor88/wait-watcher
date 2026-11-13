"""thewaitingtimes.co.uk: build the static site into web/dist/.

Run from the project folder (standard library only):
    python3 web/build.py
Pages: / (the holding page) and /postcode-lottery/ with its area pages (web/lottery_pages.py); /explore/ (the
explorer, unlinked) and /privacy/ (web/tool_pages.py); /scan-waits/ (web/scan_pages.py, a test page, unlinked); and one article per theme in web/content/*.md, unlinked. A theme page's figures come from {{placeholders}} filled
from the theme's checked outputs (for the postcode lottery: out/postcode-lottery/facts.json and rerun.json, plus two
counts read from the kitchen's area table and checked against facts.json). The build stops if a placeholder is unknown,
so nothing on a theme page is typed by hand. The explore data file is the findings page's page-data.json, which was
checked value by value against facts.json.
"""
import csv
import datetime
import html
import json
import re
import shutil
from pathlib import Path

from tool_pages import build_tool, post_live_link, EVENT_FORM   # the explorer (web/tool_pages.py)
from lottery_pages import build_home, build_lottery  # the holding page, the postcode lottery and its area pages
from release_pages import build_releases  # the monthly release pages and /latest/ (web/release_pages.py)
from scan_pages import build_scan  # /scan-waits/, a test page (unlinked)

WEB = Path(__file__).resolve().parent
P = WEB.parent
DIST = WEB / "dist"
SITE = json.loads((WEB / "data/site.json").read_text())
L = SITE["links"]
IMAGES = {"postcode-lottery": P / "out/postcode-lottery/charts-v3/feed", "where-england-stands": P / "out/intro-2026/slides-v2"}
esc = html.escape


def long_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%B %Y')}"


# ---------------------------------------------------------------- facts for the postcode lottery article

def postcode_facts():
    F = json.loads((P / "out/postcode-lottery/facts.json").read_text())
    R = json.loads((P / "out/postcode-lottery/rerun.json").read_text())
    c = F["values"]["c_now"]["C_140"]
    a_now, a_then = F["values"]["a_now"]["C_140"], F["values"]["a_then"]["C_140"]
    # Counts from the kitchen's area table, checked against facts.json's shares (as draw_v3.py does for the slides)
    rows = {}
    with open(P / "data/processed/rtt/area_history.csv", newline="") as f:
        for r in csv.DictReader(f):
            if r["treatment_function_code"] == "C_140" and r["month"] in ("2025-08", "2026-08"):
                rows[(r["month"], r["icb"])] = (int(float(r["total_patients"])), int(float(r["over_52_weeks"])))
    icb = lambda n: f"NHS {n.upper()} INTEGRATED CARE BOARD"
    ew, eo = rows[("2026-08", icb("Essex"))]
    nw, no = rows[("2026-08", icb("North East and North Cumbria"))]
    ew0, eo0 = rows[("2025-08", icb("Essex"))]
    assert round(eo / ew * 100, 2) == c["Essex"] and round(no / nw * 100, 2) == c["North East and North Cumbria"]
    rep = next(v for k, n, v in R["repeat"]["c_share_over_52"]["worst"] if k == "Essex")
    gaps = R["gap_a_year_on_year"]
    pct = lambda x: f"{x:.1f}%"
    return {"essex_o52": f"{eo:,}", "essex_waits": f"{ew:,}", "nenc_o52": f"{no:,}", "nenc_waits": f"{nw:,}",
            "essex_share": pct(c["Essex"]), "nel_share": pct(c["North East London"]),
            "essex_share_year_ago": pct(eo0 / ew0 * 100), "essex_depts": str(len(rep)),
            "depts_compared": str(R["repeat"]["c_share_over_52"]["departments"]),
            "essex_growth": f"{round((ew / ew0 - 1) * 100)}%", "essex_u18_now": f"{round(a_now['Essex'])}%",
            "essex_u18_then": f"{round(a_then['Essex'])}%",
            "narrowed": str(sum(1 for g in gaps.values() if float(g["aug_2026"]) < float(g["aug_2025"]) - 0.5)),
            "gap_depts": str(len(gaps))}


FACTS = {"postcode-lottery": postcode_facts, "where-england-stands": lambda: {}}


# ---------------------------------------------------------------- Markdown (the small subset the content uses)

def inline(s):
    s = esc(s, quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    return re.sub(r"\[(.+?)\]\((https?://[^)]+)\)", r'<a href="\2">\1</a>', s)


def picture(img_dir, name, alt, eager=False):
    stem = Path(name).stem
    load = 'loading="eager" fetchpriority="high"' if eager else 'loading="lazy"'
    return (f'<img src="{img_dir}/{stem}-540.webp" srcset="{img_dir}/{stem}-540.webp 540w, {img_dir}/{stem}-1080.webp 1080w" '
            f'sizes="(min-width: 600px) 560px, 92vw" alt="{esc(alt)}" width="1080" height="1350" {load} decoding="async">')


def markdown(text, img_dir):
    out, first = [], True
    for block in re.split(r"\n\s*\n", text.strip()):
        b = block.strip()
        if m := re.fullmatch(r"!\[(.+?)\]\((.+?)\)", b, re.S):
            out.append(f"<figure>{picture(img_dir, m.group(2), m.group(1), eager=first)}</figure>")
            first = False
        elif b.startswith("## "):
            title = b[3:].strip()
            out.append(f'<h2 id="{re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")}">{inline(title)}</h2>')
        elif all(l.startswith("- ") for l in b.splitlines()):
            out.append('<ul class="sources">' + "".join(f"<li>{inline(l[2:])}</li>" for l in b.splitlines()) + "</ul>")
        else:
            out.append(f"<p>{inline(' '.join(b.splitlines()))}</p>")
    return "\n".join(out)


def load_theme(path):
    raw = path.read_text()
    front, body = re.match(r"---\n(.*?)\n---\n(.*)", raw, re.S).groups()
    meta = dict(l.split(": ", 1) for l in front.splitlines())
    facts = FACTS[meta["id"]]()
    def fill(s):
        def sub(m):
            if m.group(1) not in facts:
                raise SystemExit(f"{path.name}: unknown placeholder {{{{{m.group(1)}}}}}")
            return facts[m.group(1)]
        return re.sub(r"\{\{(\w+)\}\}", sub, s)
    meta = {k: fill(v) for k, v in meta.items()}
    return meta, fill(body), facts


# ---------------------------------------------------------------- shared parts

# Fonts load without blocking the first paint (media=print, switched on load); text shows in the fallback until then
_F1 = "https://fonts.googleapis.com/css2?family=Figtree:wght@400;700&display=swap"
_F2 = "https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600&text=The%20WaitngTms.&display=swap"
# The stylesheet is inlined (about 3 KB compressed): one fewer request blocking the first paint
CSS = re.sub(r"/\*.*?\*/|\s*\n\s*", "", (WEB / "assets/site.css").read_text(), flags=re.S)
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         + "".join(f'<link rel="stylesheet" href="{u}" media="print" onload="this.media=\'all\'"><noscript><link rel="stylesheet" href="{u}"></noscript>'
                   for u in (_F1, _F2)))

# Static copies of the three forms, so Netlify detects them at deploy (the visible ones post with fetch)
DETECT = ('<form name="votes" data-netlify="true" netlify-honeypot="bot-field" hidden><input name="theme"><input name="bot-field"></form>'
          '<form name="useful" data-netlify="true" netlify-honeypot="bot-field" hidden><input name="page"><input name="answer"><input name="bot-field"></form>'
          '<form name="questions" data-netlify="true" netlify-honeypot="bot-field" hidden><input name="page"><textarea name="question"></textarea><input name="bot-field"></form>')


def page(title, body, current, description, scripts=(), css="", forms="", bar=None):
    """One page. bar replaces the top bar's contents (the explorer puts its follow and feedback links there)."""
    cur = ' aria-current="page"'
    nav = f'<a href="/"{cur if current == "home" else ""}>Explore the data</a>'
    bar = bar or f'<nav aria-label="Site">{nav}</nav><a class="gh" href="{L["github"]}">Built in the open · GitHub</a>'
    js = "".join(f'<script src="/assets/{s}" defer></script>' for s in scripts)
    return f"""<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<meta name="theme-color" content="#F7F1E6">
{FONTS}
<style>{CSS}{css}</style>
<link rel="icon" href="/assets/mark.svg" type="image/svg+xml">
{js}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<div class="wrap">
<header class="site-head">
  <div class="bar">{bar}</div>
</header>
{body}
<footer class="site-foot">
  <p class="wm">The Waiting Times</p>
  <p>Independent. Not affiliated with or endorsed by the NHS. All figures from NHS England's published statistics, reconciled to its totals.</p>
  <ul class="links">
    <li><a href="/postcode-lottery/article/#sources">Sources</a></li>
    <li><a href="{L['github']}">GitHub</a></li>
    <li><a href="{L['linkedin']}">LinkedIn</a></li>
    <li><a href="{L['substack']}">Substack</a></li>
    <li><a href="{L['corrections']}">Corrections policy</a></li>
  </ul>
</footer>
</div>
{DETECT}{forms}
</body>
</html>
"""


def masthead(small=False):
    return f"""<div class="masthead{' small' if small else ''}">
  <p class="name"><a href="/">The Waiting Times</a></p>
  <div class="rule" aria-hidden="true"></div>
  <p class="strap">{esc(SITE['strapline'])}</p>
</div>"""


def ask_form(page_id, heading="What do you want to know?"):
    return f"""<section class="block" id="tell-us" aria-labelledby="ask-{page_id}">
  <h2 id="ask-{page_id}">{esc(heading)}</h2>
  <form class="ask" data-page="{page_id}" name="questions">
    <label class="vh" for="q-{page_id}">Your question</label>
    <textarea id="q-{page_id}" name="question" placeholder="For example: how long do people wait for a hip operation near me?" required></textarea>
    <p class="hp"><label>Leave this empty <input name="bot-field" tabindex="-1" autocomplete="off"></label></p>
    <div class="row"><button class="btn" type="submit">Send</button><span class="small">No account, no email needed.</span><span class="small status-msg" role="status"></span></div>
  </form>
</section>"""


# ---------------------------------------------------------------- pages

EXPLORE = """<section class="block" id="explore-your-area" aria-labelledby="explore-h">
  <h2 id="explore-h">Explore your area</h2>
  <p class="muted">Every local NHS area, by where patients live. Pick a department; choose your area to see the areas next door.</p>
  <div id="explore" data-src="/data/postcode-lottery.json" data-dept="C_140">
    <div class="controls">
      <div><label class="f" for="dept">Hospital department</label><select id="dept"></select></div>
      <div><label class="f" for="area">Your area</label><select id="area"></select></div>
      <div><span class="f" id="m-label" style="display:block;font:700 13px var(--sans);color:var(--ink2);margin-bottom:4px">Rank and map by</span>
        <div class="seg" role="group" aria-labelledby="m-label">
          <button data-m="a_now" aria-pressed="true">Under 18 weeks</button><button data-m="b_now">Typical wait</button><button data-m="c_now">Over a year</button></div></div>
    </div>
    <div class="notes" id="notes" aria-live="polite"></div>
    <div class="table-wrap" tabindex="0" aria-label="Table of areas, scrolls sideways"><table id="table"></table></div>
    <p class="small">Best first. "Too few to report": fewer than 1,000 waits, fewer than 150 people treated in the three months, or hospital figures missing.</p>
    <div class="map-row"><div class="map" id="map"></div><div><p class="small" id="map-caption"></p><div class="legend" id="legend"></div></div></div>
    <div class="buttons"><button class="btn small" id="csv-dept">Download this department (CSV)</button><button class="btn small ghost" id="csv-all">Every department (CSV)</button></div>
  </div>
</section>"""

POSTCODE_METHOD = """<section class="block" id="sources" aria-labelledby="src-h">
  <h2 id="src-h">How we did it</h2>
  <dl class="defs">
    <dt>Where you live</dt><dd>Each wait is counted in the local NHS area that pays for the patient's care, mapped to today's 36 areas.</dd>
    <dt>Waits under 18 weeks</dt><dd>Waits still on the list at the end of August 2026 (and August 2025) that had lasted 18 weeks or less, as a share of all waits.</dd>
    <dt>Typical wait for people treated</dt><dd>For people treated with an operation or procedure in June to August 2026: half had waited this long or less, in whole weeks.</dd>
    <dt>Waits over a year</dt><dd>Waits still on the list at the end of August 2026 that had lasted more than 52 weeks, as a share of all waits.</dd>
    <dt>Waits, not people</dt><dd>One person can be waiting for more than one treatment.</dd>
    <dt>Checks</dt><dd>Our England totals match NHS England's own: 2,864 checks, all exact. Every area figure was recounted from the raw files by two routes.</dd>
  </dl>
  <h3 style="margin-top:22px">Sources</h3>
  <ul class="sources">
    <li><a href="https://www.england.nhs.uk/statistics/statistical-work-areas/rtt-waiting-times/rtt-data-2025-26/">NHS England, Referral to Treatment waiting times, 2025-26</a></li>
    <li><a href="https://www.england.nhs.uk/statistics/statistical-work-areas/rtt-waiting-times/rtt-data-2026-27/">NHS England, Referral to Treatment waiting times, 2026-27</a></li>
    <li><a href="https://geoportal.statistics.gov.uk/datasets/f056a39bd34e4313a090138a7877fad6">Office for National Statistics, Integrated Care Boards (April 2026) Boundaries EN BSC</a>. Source: Office for National Statistics licensed under the Open Government Licence v.3.0. Contains OS data © Crown copyright and database right 2026.</li>
  </ul>
  <p class="small">Contains public sector information licensed under the Open Government Licence v3.0.</p>
</section>"""


def theme_page(meta, body_md, facts):
    img_dir = f"/img/{meta['id']}"
    explore = meta.get("explore") == "true"
    extra = ""
    if explore:
        extra = f"""{EXPLORE}
<p class="note-line">The figures show where the gaps are, not why.</p>
<section class="block" aria-labelledby="next-h">
  <h2 id="next-h">Was this useful?</h2>
  <form class="useful" data-page="{meta['id']}" name="useful" aria-labelledby="next-h"><button class="btn small" value="yes">Yes</button><button class="btn small ghost" value="no">No</button></form>
  <p style="margin-top:22px"><a class="btn green" href="{L['macarena_deep_dive']}">Read Macarena's deep dive on Substack</a></p>
</section>
{ask_form(meta['id'], "What would you want to know next?")}
{POSTCODE_METHOD}"""
    else:
        extra = f"""<section class="block" aria-labelledby="u-h">
  <h2 id="u-h" class="vh">Feedback</h2>
  <form class="useful" data-page="{meta['id']}" name="useful"><p>Was this useful?</p><button class="btn small" value="yes">Yes</button><button class="btn small ghost" value="no">No</button></form>
</section>
{ask_form(meta['id'], "What would you want to know next?")}"""
    url = post_live_link(meta["id"])
    live = f'<p class="note-line"><a href="{esc(url)}">Pull the thread yourself: open the live data behind this story</a></p>' if url else ""
    body = f"""{masthead(small=True)}
<main id="main">
<header class="article-head">
  <p class="date">{long_date(meta['date'])}</p>
  <h1>{esc(meta['title'])}</h1>
  <p class="headline">{esc(meta['headline'])}</p>
</header>
<article class="article">
{markdown(body_md, img_dir)}
</article>
{live}
{extra}
</main>"""
    return page(f"{meta['title']} | The Waiting Times", body, "theme", meta["summary"], ["forms.js"] + (["explore.js"] if explore else []))


MARK = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="12" fill="#F7F1E6"/>
<polyline points="6,34 18,34 23,44 28,30 33,44 39,18 44,34 50,34" fill="none" stroke="#2F6B4F" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>
<circle cx="56" cy="34" r="4.5" fill="#D85A30"/></svg>"""

# Articles whose own address now belongs to something else: the postcode lottery article moved under its page
ARTICLE_PATH = {"postcode-lottery": "postcode-lottery/article"}


def main():
    if DIST.exists():
        shutil.rmtree(DIST)
    (DIST / "assets").mkdir(parents=True)
    for f in ("site.css", "forms.js", "explore.js", "explore-engine.js", "explorer.js", "lottery.js", "track.js", "share-postcode-lottery.png"):
        shutil.copy(WEB / "assets" / f, DIST / "assets" / f)
    (DIST / "assets/mark.svg").write_text(MARK)
    themes = [load_theme(p) for p in sorted((WEB / "content").glob("*.md"))]
    for meta, body, facts in themes:
        out = DIST / ARTICLE_PATH.get(meta["id"], meta["id"])
        out.mkdir(parents=True)
        (out / "index.html").write_text(theme_page(meta, body, facts))
        shutil.copytree(WEB / "img" / meta["id"], DIST / "img" / meta["id"])     # WebP copies, from images.py
        (DIST / f"facts-{meta['id']}.json").write_text(json.dumps(facts, indent=1))  # what the article's numbers were filled from
    (DIST / "data").mkdir()
    data = json.loads((P / "out/postcode-lottery/findings-page/page-data.json").read_text())
    (DIST / "data/postcode-lottery.json").write_text(json.dumps(data, separators=(",", ":")))
    build_tool(themes, page=page, masthead=masthead, long_date=long_date, links=L, dist=DIST)
    build_lottery(DIST, CSS, FONTS, L, SITE["base_url"], forms=EVENT_FORM)
    build_home(DIST, CSS, FONTS, L, SITE["base_url"])
    build_scan(DIST, SITE["base_url"], forms=EVENT_FORM)
    newest, release_redirects = build_releases(DIST, CSS, FONTS, L, SITE["base_url"])
    if release_redirects:
        with open(DIST / "_redirects", "a") as f:
            f.write(release_redirects)
    # Search engines: the two launched things (the holding page and the postcode lottery with its area pages) are in the
    # sitemap and indexable; everything else from earlier work is deployed but unlinked, and stays out (noindex)
    launched = ["/", "/postcode-lottery/"] + sorted(f"/releases/{p.name}/" for p in (DIST / "releases").glob("*")) + sorted(f"/postcode-lottery/{p.stem}" for p in (DIST / "postcode-lottery").glob("*.html") if p.stem != "index")
    base = SITE["base_url"].rstrip("/")
    (DIST / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                      + "".join(f"  <url><loc>{base}{u}</loc></url>\n" for u in launched) + "</urlset>\n")
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {base}/sitemap.xml\n")
    unlinked = "".join(f"{p}\n  X-Robots-Tag: noindex, nofollow\n" for p in ("/explore/*", "/postcode-lottery/article/*", "/where-england-stands/*", "/privacy/*", "/scan-waits/*"))
    # Netlify headers: long cache for images, short for CSS/JS/data (names aren't hashed), noindex for the unlinked pages
    (DIST / "_headers").write_text("/*\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n" + unlinked +
                                   "/img/*\n  Cache-Control: public, max-age=604800\n"
                                   "/assets/*\n  Cache-Control: public, max-age=3600\n/data/*\n  Cache-Control: public, max-age=3600\n  X-Robots-Tag: noindex, nofollow\n")
    (DIST / "404.html").write_text(page("Not found | The Waiting Times", f'{masthead(small=True)}<main id="main"><section class="block"><h1>Not found</h1><p><a href="/">Back to the home page</a></p></section></main>', "", "Not found"))
    for p in sorted(DIST.rglob("index.html")):
        print(f"  {p.relative_to(DIST)}: {p.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
