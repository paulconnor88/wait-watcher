"""The private report page: summary.json (web/analytics/report.py) as one self-contained HTML file.

It lives in web/analytics/out/, which is git-ignored and outside web/dist, so the site build never serves it. Tokens are
the release page's (web/release_pages.py): paper, card, ink, house green, clay, Figtree. Every bar has its number
printed beside it, so nothing is read from length or colour alone. It is marked noindex in case it's ever opened
from somewhere public by mistake.
"""
import html
from datetime import date

esc = html.escape

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link href="https://fonts.googleapis.com/css2?family=Figtree:wght@400;500;600;700&display=swap" rel="stylesheet">')

CSS = """
:root{--bg:#F7F1E6;--cd:#FFFDF8;--bd:#E3D9C6;--in:#CFC4AE;--tx:#1E1B16;--mu:#5B554B;--gr:#2F6B4F;--grh:#1F4A36;
--cl:#B5542E;--clt:#8A3E1F;--cltint:#F3E4DC;--np:#EEF0E8;color-scheme:light}
*{box-sizing:border-box}
body{background:var(--bg);color:var(--tx);font-family:Figtree,system-ui,-apple-system,"Segoe UI",sans-serif;margin:0;-webkit-text-size-adjust:100%}
.wrap{max-width:880px;margin:0 auto;padding:28px 16px 56px}
.kick{font-weight:600;font-size:13px;letter-spacing:.06em;text-transform:uppercase;color:var(--clt);margin:0 0 8px}
h1{font-size:32px;line-height:1.15;margin:0 0 8px;letter-spacing:-.01em}
.by{font-size:14px;color:var(--mu);border-top:1px solid var(--bd);border-bottom:1px solid var(--bd);padding:10px 0;margin:0 0 22px;line-height:1.5}
.private{font-size:14px;background:var(--cltint);border-left:4px solid var(--cl);padding:10px 14px;margin:0 0 22px;border-radius:4px;line-height:1.5}
.tiles{display:grid;grid-template-columns:repeat(4,1fr);border-top:3px solid var(--tx);margin:0 0 28px}
.tile{padding:14px 12px 6px 0}.tile+.tile{padding-left:12px;border-left:1px solid var(--bd)}
.tile .l{font-size:13px;color:var(--mu);margin:0 0 4px;line-height:1.3}.tile .v{font-weight:700;font-size:30px;line-height:1.05;margin:0 0 4px;font-variant-numeric:tabular-nums}
.tile .d{font-size:13px;color:var(--mu);margin:0;line-height:1.35}
h2{font-size:22px;line-height:1.2;margin:34px 0 4px}
p.sub{font-size:15px;color:var(--mu);margin:0 0 14px;line-height:1.45}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.card{background:var(--cd);border:1.5px solid var(--bd);border-radius:14px;padding:16px 18px;margin:0 0 14px;min-width:0}
.card h3{font-size:15px;margin:0 0 10px;font-weight:600}
.bars{list-style:none;margin:0;padding:0}
.bars li{display:grid;grid-template-columns:minmax(90px,38%) 1fr auto;gap:10px;align-items:center;font-size:14px;padding:4px 0}
.bars .k{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.bars .t{height:12px;background:transparent;border-radius:0 4px 4px 0;position:relative}
.bars .b{height:12px;background:var(--gr);border-radius:0 4px 4px 0}.bars .b.z{background:none}.bars .b.hi{background:var(--cl)}
.bars .n{font-variant-numeric:tabular-nums;font-weight:600;text-align:right;min-width:3ch}
.bars .n small{font-weight:400;color:var(--mu);margin-left:4px}
.days{display:flex;align-items:flex-end;gap:2px;height:150px;border-bottom:1px solid var(--in);padding-top:18px}
.days div{flex:1;display:flex;flex-direction:column;justify-content:flex-end;align-items:center;height:100%;min-width:0}
.days .c{width:100%;max-width:44px;background:var(--gr);border-radius:4px 4px 0 0;position:relative}
.days .c:hover{background:var(--grh)}
.days .c span{position:absolute;top:-17px;left:50%;transform:translateX(-50%);font-size:12px;font-weight:600;color:var(--tx)}
.dl{display:flex;gap:2px;margin-top:4px}.dl span{flex:1;text-align:center;font-size:11px;color:var(--mu);min-width:0;overflow:hidden}
table{width:100%;border-collapse:collapse;font-size:14px;margin:6px 0 0}
th{text-align:left;font-weight:600;color:var(--mu);font-size:12px;padding:6px 8px 6px 0;border-bottom:1px solid var(--bd)}
td{padding:6px 8px 6px 0;border-bottom:1px solid var(--bd)}td.n,th.n{text-align:right;font-variant-numeric:tabular-nums}
.empty{font-size:14px;color:var(--mu);margin:0;line-height:1.5}
details{margin:8px 0 0}summary{font-size:14px;color:var(--gr);font-weight:600;cursor:pointer;min-height:32px}
ul.lim{padding-left:18px;margin:0}ul.lim li{font-size:15px;line-height:1.55;margin:0 0 8px}
code{font-size:13px;background:var(--np);padding:1px 4px;border-radius:4px}
.foot{font-size:13px;color:var(--mu);margin-top:36px;border-top:1px solid var(--bd);padding-top:12px;line-height:1.5}
@media (max-width:640px){.tiles{grid-template-columns:1fr 1fr}.tile:nth-child(3){padding-left:0;border-left:0}
.tile:nth-child(n+3){border-top:1px solid var(--bd)}.grid{grid-template-columns:1fr}h1{font-size:27px}.dl span{font-size:10px}}
"""

PAGE = {"home": "Home", "postcode-lottery": "Postcode lottery", "release": "Release pages", "monthly-release": "Monthly report",
        "explore": "Explorer", "scan-waits": "Scan waits"}
NAMES = {
    "direct": "Direct", "post": "From a post", "shared-link": "Shared link",
    "found": "Found", "not-recognised": "Not recognised", "outside-england": "Outside England", "service-down": "Lookup down",
    "postcode": "Typed a postcode", "picker": "Picked from the list", "compare": "From compare", "link": "Other link",
    "post-link": "A post's link",
    "waits": "Waiting list", "over_52": "Waits over a year", "pct_under_18": "Under 18 weeks", "tests_pct_over_6": "Tests over six weeks",
    "sentences": "The sentences", "linkedin": "LinkedIn", "substack": "Substack",
    "mri": "MRI scan", "referral": "Waiting to be referred", "scan": "Waiting for the scan", "results": "Waiting for the results",
    "treatment": "Waiting for treatment", "none": "No stage chosen", "yes": "Yes", "no": "No", "tell-us-more": "Tell us more",
}


WHERE = {"bar": "docked bar", "end": "end of report"}


def nm(k):
    return NAMES.get(k, PAGE.get(k, str(k).replace("-", " ").replace("_", " ").capitalize()))


def n0(v):
    return "–" if v is None else f"{v:,}" if isinstance(v, int) else f"{v:,.1f}"


def bars(d, hi=(), total=None, empty="Nothing yet.", label=nm):
    if not d:
        return f'<p class="empty">{esc(empty)}</p>'
    top = max(d.values()) or 1
    rows = []
    for k, v in d.items():
        share = f"<small>{100 * v / total:.0f}%</small>" if total else ""
        rows.append(f'<li title="{esc(label(k))}: {v:,}"><span class="k">{esc(label(k))}</span><span class="t">'
                    f'<span class="b{" hi" if k in hi else ""}{"" if v else " z"}" style="display:block;width:{max(100 * v / top, 0.8 if v else 0):.1f}%"></span></span>'
                    f'<span class="n">{v:,}{share}</span></li>')
    return f'<ul class="bars">{"".join(rows)}</ul>'


def card(title, body):
    return f'<div class="card"><h3>{esc(title)}</h3>{body}</div>'


def tile(label, value, note=""):
    return f'<div class="tile"><p class="l">{esc(label)}</p><p class="v">{value}</p><p class="d">{note}</p></div>'


def dlabel(d):
    y, m, dd = map(int, d.split("-"))
    return date(y, m, dd).strftime("%a %-d")


def days_chart(by_day, by_day_page, window):
    if not by_day:
        return '<p class="empty">No visits yet.</p>'
    start, end = date.fromisoformat(window["from"]), date.fromisoformat(window["to"])
    ds = [date.fromordinal(o).isoformat() for o in range(start.toordinal(), end.toordinal() + 1)]
    top = max(by_day.values())
    cols, labs = [], []
    for d in ds:
        v = by_day.get(d, 0)
        parts = ", ".join(f"{nm(p)} {c}" for p, c in by_day_page.get(d, {}).items())
        tip = f"{dlabel(d)}: {v} visits" + (f" ({parts})" if parts else "")
        cols.append(f'<div><span class="c" title="{esc(tip)}" style="height:{max(100 * v / top, 0.6 if v else 0):.1f}%">'
                    f'{f"<span>{v}</span>" if v else ""}</span></div>')
        labs.append(f"<span>{esc(dlabel(d))}</span>")
    return f'<div class="days" role="img" aria-label="Visits by day">{"".join(cols)}</div><div class="dl">{"".join(labs)}</div>'


def day_table(by_day_page):
    pages = sorted({p for v in by_day_page.values() for p in v}, key=lambda p: list(PAGE).index(p) if p in PAGE else 99)
    head = "".join(f'<th class="n">{esc(nm(p))}</th>' for p in pages)
    rows = "".join(f'<tr><td>{esc(dlabel(d))}</td>{"".join(f"<td class=n>{v.get(p, 0)}</td>" for p in pages)}'
                   f'<td class="n"><b>{sum(v.values())}</b></td></tr>' for d, v in by_day_page.items())
    return f'<table><thead><tr><th>Day</th>{head}<th class="n">All</th></tr></thead><tbody>{rows}</tbody></table>'


def nested_table(d, cols):
    if not d:
        return '<p class="empty">Nothing yet.</p>'
    head = "".join(f'<th class="n">{esc(nm(c))}</th>' for c in cols)
    rows = "".join(f'<tr><td>{esc(nm(k))}</td>{"".join(f"<td class=n>{v.get(c, 0)}</td>" for c in cols)}</tr>' for k, v in d.items())
    return f'<table><thead><tr><th></th>{head}</tr></thead><tbody>{rows}</tbody></table>'


SCAN_NAMES = {"mri": "MRI scan", "ct": "CT scan", "ultrasound": "Ultrasound", "found": "Found", "not-recognised": "Not recognised",
              "outside-england": "Outside England", "no-fair-figure": "No fair figure nearby", "service-down": "Lookup down",
              "postcode": "By postcode", "trust": "By trust name", "yes": "Yes", "no": "No", "none": "No answer",
              "not-referred": "Not referred yet", "waiting": "Waiting for the scan", "results": "Had the scan, waiting for results",
              "someone-else": "Looking for someone else", "interested": "Just interested"}
PRIVATE_NAMES = {"yes": "Yes, I'd look at prices", "maybe": "Maybe, if the wait was long", "no": "No, I'd stay with the NHS",
                 "cannot-afford": "I couldn't afford to", "none": "No answer"}


def scan_section(S):
    """/scan-waits/, version 4: the test page. Counts only. The search card seen and feedback sent lead."""
    if not S or not S["page_views"]:
        return ('<h2>Scan waits</h2>' + card("Nothing yet", '<p class="empty">/scan-waits/ is a test page, deployed but unlinked. '
                "It records page views, the search card coming into view, the scan chosen, lookup results, "
                "how many rows were listed, show more, the scan help and notes opened, the summary copied, what best "
                "describes the visitor and the two feedback answers. Never the postcode.</p>"))
    p = S["per_100_views"]
    sn, pn = (lambda k: SCAN_NAMES.get(k, str(k))), (lambda k: PRIVATE_NAMES.get(k, str(k)))
    return (f'<h2>Scan waits</h2><p class="sub">/scan-waits/, a test page, deployed but unlinked: {S["page_views"]} page views, '
            f'{S["first_page_of_visit"]} of them the first page of a visit. The two that matter most for the first test: '
            f'<b>{S["search_card_seen"]}</b> visits where the search card came into view ({n0(p["search_card_seen"])} per 100 page views) and '
            f'<b>{S["feedback_sent"]}</b> feedback sent ({n0(p["feedback_sent"])} per 100 page views). Lookups: {n0(p["lookups"])} per 100 page views.</p>'
            '<div class="grid">' + card("Getting to the search", bars({"Page views": S["page_views"], "Search card came into view (once per visit)": S["search_card_seen"],
                                                                      '"Not sure which scan" opened': S["scan_help_opened"]}, label=str))
            + card("Scan type chosen (changed in the select)", bars(S["scan_chosen"], label=sn)) + "</div>"
            + '<div class="grid">' + card("Lookup results", bars(S["lookup_results"], hi=("not-recognised", "outside-england", "no-fair-figure", "service-down"), label=sn))
            + card("Scan looked up, and how", bars({**{sn(k): v for k, v in S["scan_looked_up"].items()}, **{sn(k): v for k, v in S["lookup_how"].items()}}, label=str)) + "</div>"
            + '<div class="grid">' + card("After the answer", bars({"Results shown": S["results_shown"], '"Show more" tapped': S["show_more"],
                                                                 "Summary copied": S["summary_copied"], '"Read all the notes" opened': S["notes_opened"],
                                                                 '"Tell us more" tapped': S["tell_us_more"]}, label=str))
            + card("Rows listed per result", bars(S["rows_listed"], label=lambda k: f"{k} listed")) + "</div>"
            + '<div class="grid">' + card("Feedback: did this help you?", bars(S["feedback_useful"], label=sn))
            + card("What best describes you? (asked before the lookup since version 4)", bars(S["feedback_stage"], label=sn)) + "</div>"
            + '<div class="grid">' + card("Feedback: would you consider paying for a private scan?", bars(S["feedback_private"], label=pn))
            + card("Private follow-up (only when switched on)", bars({"Shown": S["private_shown"], "Link tapped": S["private_link"]}, label=str)) + "</div>"
            + card("How visits to it arrived", bars(S["arrivals"])))


def render(s):
    V, A, L, R, M, Fo, X = s["visits"], s["arrival"], s["lottery"], s["release"], s["monthly_release"], s["follow"], s["explore"]
    w = s["window"]
    nv = V["total"]
    found = L["lookup_results"].get("found", 0)
    long = lambda d: date.fromisoformat(d).strftime("%-d %b %Y")
    span = f'{long(w["from"])} to {long(w["to"])}' if w["from"] else "no events"
    tiles = "".join([
        tile("Visits", n0(nv), f"first page a tab opened, {w['days']} days"),
        tile("Shared-link arrivals", n0(A["shared_link_per_100_visits"]), f"per 100 visits ({A['visits'].get('shared-link', 0)} in all)"),
        tile("Arrivals from a post", n0(A["visits"].get("post", 0)), f"{n0(A['post_per_100_visits'])} per 100 visits"),
        tile("Postcode lookups", n0(L["lookups"]), f"{100 * found / L['lookups']:.0f}% found" if L["lookups"] else "none yet"),
    ])

    mr_empty = ("No events yet. The September report went live at /monthly-report/september/ on 12 November 2026, with "
                "tracking for page views, notes opened, Copy link (whole page, each chart, the summary) and Download PDF. "
                "Links posted with ?via=linkedin-monthly (The Waiting Times page) or ?via=linkedin-repost (your account) "
                "count as arrivals from that post.")
    sections = [
        f'<h2>Visits</h2><p class="sub">A visit is the first page a browser tab opened on the site. Day by day, every page. '
        f'Hover a day for its pages.</p>'
        + card("Visits by day", days_chart(V["by_day"], V["by_day_page"], w)
               + f'<details><summary>As a table</summary>{day_table(V["by_day_page"])}</details>')
        + '<div class="grid">' + card("Where visits landed", bars(V["by_page"], total=nv))
        + card("How visits arrived", bars(A["visits"], hi=("post", "shared-link"), total=nv)
               + (f'<p class="empty" style="margin-top:8px">Post tags: {esc(", ".join(f"{k} {v}" for k, v in A["post_tags"].items()))}</p>'
                  if A["post_tags"] else "")) + "</div>"
        + card("Arrival by landing page", nested_table(A["by_page"], ["direct", "post", "shared-link"])),

        f'<h2>The postcode lottery</h2><p class="sub">{n0(L["lookups_per_100_visits"])} postcode lookups per 100 visits. '
        f'{L["area_views"]} area pages seen, {L["areas_distinct"]} different areas.</p>'
        '<div class="grid">' + card("Lookup results", bars(L["lookup_results"], hi=("not-recognised", "outside-england", "service-down"), total=L["lookups"]))
        + card("How people reached an area page", bars(L["area_views_how"], total=L["area_views"])) + "</div>"
        + '<div class="grid">' + card("Areas seen most", bars(L["areas_top"], label=lambda k: k.replace("-", " ").capitalize()))
        + card("Other actions", bars({"Picker opened": L["picker_opens"], "Compare: added": L["compare"]["add"],
                                      "Compare: removed": L["compare"]["remove"], "Compare: opened": L["compare"]["open"],
                                      "Link copied": L["link_copied"]}, label=str)) + "</div>",

        '<h2>The monthly report</h2><p class="sub">/monthly-report/september/ (it was /monthly-release/ until 12 Nov): where '
        'visits came from, the notes people open, and what they copy or download.</p>'
        + ('<div class="grid">' + card("Where visits came from",
                                       bars(M.get("arrivals", {}), hi=("linkedin-monthly", "linkedin-repost"),
                                            label=lambda k: {"linkedin-monthly": "LinkedIn, The Waiting Times page",
                                                             "linkedin-repost": "LinkedIn, your repost",
                                                             "shared-link": "A shared link", "direct": "Direct or untagged"}.get(k, k)))
           + card("Page views by month", bars(M["by_month"], label=lambda k: "No month (early preview links)"
                                              if k in (None, "None", "null") else str(k))) + "</div>"
           + ('<div class="grid">' + card("Copy link, by kind", bars(M.get("copies_by_kind", {}),
                                          label=lambda k: {"link": "Whole page", "chart-link": "One chart",
                                                           "summary-link": "The summary"}.get(k, k)))
              + card("Charts whose link was copied", bars(M.get("charts_copied", {}),
                                                          label=lambda k: k.replace("-", " ").capitalize())) + "</div>"
              if M.get("copies_by_kind") else "")
           + (card("Area tab switches (earlier version of the page)", bars(M["tab_switches"])) if M["tab_switches"] else "")
           + '<div class="grid">' + card("Notes opened", bars(M["notes_opens"], label=lambda k: k.replace("-", " ").capitalize()))
           + card("Copy link and Download PDF",
                  bars({**{f"Copied link, {WHERE.get(k, k)}": v for k, v in M["copy_link"].items()},
                        **{f"PDF, {WHERE.get(k, k)}": v for k, v in M["download_pdf"].items()}}, label=str)
                  + f'<p class="empty" style="margin-top:8px">Per 100 page views: {n0(M["per_100_views"]["copy_link"])} copies, '
                    f'{n0(M["per_100_views"]["download_pdf"])} PDFs. Copied links carry ?via=share, so their visits show as shared-link '
                    f'arrivals.</p>') + "</div>"
           if M["page_views"] else card("Nothing yet", f'<p class="empty">{esc(mr_empty)}</p>')),

        f'<h2>Release pages</h2><p class="sub">/releases/&lt;month&gt;/: {R["page_views"]} page views.</p>'
        '<div class="grid">' + card("Measure switches", bars(R["switches"]))
        + card("Copies and lookups", bars({**{f"Copied {nm(k).lower()}": v for k, v in R["copies"].items()},
                                           **{f"Lookup {nm(k).lower()}": v for k, v in R["lookups"].items()}}, label=str)) + "</div>",

        scan_section(s.get("scan_waits")),

        f'<h2>Follow clicks</h2><p class="sub">{n0(Fo["per_100_visits"])} per 100 visits.</p>'
        + card("By page and channel", nested_table(Fo["by_page_channel"], ["linkedin", "substack"])),

        f'<h2>The explorer</h2><p class="sub">/explore/ is deployed but unlinked. {X["events"]} events, '
        f'{X["legacy_events"]} of them from its first version (3 to 5 Nov, before it named its page). It doesn\'t mark '
        f'a first page, so its visits aren\'t in the count above.</p>'
        '<div class="grid">' + card("Events by type", bars(X["by_type"]))
        + card("Typed and rated", bars({"Can't find it": X["misses"],
                                        "Pulse answers": sum(X["pulse"].values()),
                                        "Pulse comments": X["pulse_with_comment"]}, label=str)
               + '<p class="empty" style="margin-top:8px">What people typed is counted here and never kept.</p>'
               + (f'<p class="empty" style="margin-top:8px">Post-tagged events: {esc(", ".join(f"{k} {v}" for k, v in X["post_events"].items()))}</p>'
                  if X.get("post_events") else "")) + "</div>",
    ]

    limits = """<h2>What these numbers can't say</h2><div class="card"><ul class="lim">
<li><b>Visits aren't people.</b> No identifiers, so one person in two tabs or on two days counts twice, and nothing links one visit to the next.</li>
<li><b>Some of it is Paul.</b> Paul's testing so far can't be told apart from anyone else's visits. From the next deploy, open the site once with <code>?me=1</code> and that browser sends nothing; <code>?me=0</code> undoes it. Events tagged <code>deploy-check</code> are left out.</li>
<li><b>Direct means untagged.</b> A link from LinkedIn without a <code>?via=</code> tag counts as direct. "From a post" only works when the post's link carries its tag.</li>
<li><b>Visits start on 5 Nov.</b> Earlier events didn't mark the first page, so 3 and 4 Nov have events but no visits.</li>
<li><b>Ad blockers and failed requests</b> send nothing, so every count is a floor.</li>
<li><b>Small numbers.</b> Under a few hundred visits, a rate per 100 moves a lot on a handful of people.</li>
</ul></div>"""

    gen = s["generated"][:16].replace("T", " ")
    return f"""<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="robots" content="noindex, nofollow">
<title>Event log report</title>
{FONTS}
<style>{CSS}</style>
</head>
<body>
<div class="wrap">
  <p class="kick">Private · The Waiting Times</p>
  <h1>What people do on the site</h1>
  <p class="by">The event log, {esc(span)} · {s["events"]["total"]:,} events · {s["excluded"]["deploy_checks"]} deploy checks left out · built {esc(gen)} UTC</p>
  <p class="private"><b>Private.</b> A local file, not part of the site. Counts only: the text people type in the explorer is counted, never kept.</p>
  <div class="tiles">{tiles}</div>
  {"".join(sections)}
  {limits}
  <p class="foot">From the Netlify form <code>event-log</code> on site b881c5d3, by <code>web/analytics/report.py</code>. Rebuild with <code>/usr/bin/python3 web/analytics/report.py</code>.</p>
</div>
</body>
</html>
"""
