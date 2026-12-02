"""The private analytics report: every event in the site's event log, counted.

Usage:  /usr/bin/python3 web/analytics/report.py [--since yyyy-mm-dd] [--out web/analytics/out]
Reads:  the Netlify Form "event-log" on site b881c5d3-beef-4886-85ce-bd44ef20006a, through `netlify api` (the CLI's own
        login). The site ID is always passed: without it the CLI points at a different project.
Writes: <out>/summary.json (counts only) and <out>/report.html (web/analytics/page.py). <out> is git-ignored and is not
        under web/dist, so neither file is ever deployed.

Privacy. Counts only. The free text people type into the explorer (`question` on "miss", `comment` on "pulse") is
counted and never kept or printed. Netlify adds `ip`, `user_agent` and `referrer` to every submission; those belong to
the event-log function's own server request (the user agent is always "node"), not to the visitor, and they are
dropped as each submission is read. Nothing raw is written to disk.

No identifiers exist, so there are no sessions: a "visit" is an event with first=true (the first page a browser tab
opened on the site; track.js keeps the arrival in sessionStorage for that tab only). Ratios are per visit, not per
person, and one person in two tabs counts twice.
"""
import argparse
import json
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

try:
    from zoneinfo import ZoneInfo
    LONDON = ZoneInfo("Europe/London")
except Exception:  # pragma: no cover
    LONDON = timezone.utc

SITE = "b881c5d3-beef-4886-85ce-bd44ef20006a"
FORM = "event-log"
HERE = Path(__file__).resolve().parent
FREE_TEXT = ("question", "comment")                 # counted, never kept
SERVER_FIELDS = ("ip", "user_agent", "referrer")    # Netlify's, about the function's request: dropped on read
TEST_VIA = {"deploy-check"}                         # tags used only for checking a deploy: left out, and counted
KEEP = ("type", "page", "view", "area", "via", "arrival", "ts", "first", "result", "how", "to", "channel", "control",
        "value", "on", "picker", "action", "expected", "purpose", "post", "chart", "from", "release", "section",
        "scan", "stage", "count", "useful", "private")


def api(method, data):
    r = subprocess.run(["netlify", "api", method, "--data", json.dumps(data)], capture_output=True, text=True,
                       cwd=HERE.parent)
    if r.returncode != 0:
        raise SystemExit(f"netlify api {method} failed: {r.stderr.strip()[:300]}")
    return json.loads(r.stdout)


def clean(sub):
    """One submission to one event: the allowed fields, with free text reduced to a has-text flag."""
    d = sub.get("data") or {}
    ev = {k: d.get(k) for k in KEEP if d.get(k) not in (None, "")}
    for k in FREE_TEXT:
        if (d.get(k) or "").strip():
            ev[f"has_{k}"] = True
    # The explorer's first events (3 to 5 Nov 2026, at / and /data/) went out before it sent a page name
    if not ev.get("page") and ev.get("view"):
        ev["page"], ev["legacy"] = "explore", True
    ev["created_at"] = sub.get("created_at")
    return ev


def fetch():
    forms = [f for f in api("listSiteForms", {"site_id": SITE}) if f["name"] == FORM]
    if not forms:
        raise SystemExit(f"no {FORM} form on site {SITE}")
    form = forms[0]
    events, page = [], 1
    while True:
        batch = api("listFormSubmissions", {"form_id": form["id"], "per_page": 100, "page": page})
        events += [clean(s) for s in batch]
        if len(batch) < 100:
            break
        page += 1
    return form, events


def day(ev):
    t = ev.get("created_at") or ev.get("ts")
    return datetime.fromisoformat(t.replace("Z", "+00:00")).astimezone(LONDON).date().isoformat()


def truthy(v):
    return v is True or v == "true"


def per100(n, d):
    return round(100 * n / d, 1) if d else None


def nested(pairs):
    out = defaultdict(Counter)
    for a, b in pairs:
        out[a][b] += 1
    return {k: dict(v.most_common()) for k, v in sorted(out.items())}


def summarise(events, since=None):
    """Counts from cleaned events. Pure: tests call it with made-up events."""
    if since:
        events = [e for e in events if day(e) >= since]
    tests = [e for e in events if e.get("via") in TEST_VIA]
    events = [e for e in events if e.get("via") not in TEST_VIA]
    events = sorted(events, key=lambda e: e.get("created_at") or e.get("ts") or "")
    by = defaultdict(list)
    for e in events:
        by[e.get("type")].append(e)
    visits = [e for e in events if truthy(e.get("first"))]
    days = sorted({day(e) for e in events})

    arrival = Counter(e.get("arrival") or "unknown" for e in visits)
    nv = len(visits)

    def count(t, key):
        return dict(Counter(e.get(key) or "none" for e in by[t]).most_common())

    def on(page, t=None):
        return [e for e in events if e.get("page") == page and (t is None or e.get("type") == t)]

    def mr_rate(t):
        views = sum(1 for e in events if e.get("page") == "monthly-release" and e.get("type") == "page-view")
        return per100(sum(1 for e in events if e.get("page") == "monthly-release" and e.get("type") == t), views)

    lookups = [e for e in by["lookup"] if e.get("page") != "scan-waits"]   # the scan page's lookups are its own, below
    sw = on("scan-waits")
    sw_views = sum(1 for e in sw if e.get("type") == "page-view")

    def sw_count(t, key=None):
        rows = [e for e in sw if e.get("type") == t]
        return dict(Counter(str(e.get(key)) for e in rows).most_common()) if key else len(rows)
    area_views = by["area-view"]
    rel = on("release")
    mr = on("monthly-release")
    ex = on("explore")
    s = {
        "generated": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "since": since,
        "window": {"from": days[0] if days else None, "to": days[-1] if days else None, "days": len(days)},
        "excluded": {"deploy_checks": len(tests)},
        "events": {"total": len(events), "by_type": dict(Counter(e.get("type") for e in events).most_common()),
                   "by_page": dict(Counter(e.get("page") for e in events).most_common()),
                   "by_day": dict(sorted(Counter(day(e) for e in events).items()))},
        "visits": {
            "total": nv,
            "by_page": dict(Counter(e.get("page") for e in visits).most_common()),
            "by_day": dict(sorted(Counter(day(e) for e in visits).items())),
            "by_day_page": nested((day(e), e.get("page")) for e in visits),
            "landing_area_pages": sum(1 for e in visits if e.get("type") == "area-view"),
        },
        "arrival": {
            "visits": dict(arrival.most_common()),
            "shared_link_per_100_visits": per100(arrival["shared-link"], nv),
            "post_per_100_visits": per100(arrival["post"], nv),
            "post_tags": dict(Counter(e.get("via") for e in visits if e.get("arrival") == "post").most_common()),
            "by_page": nested((e.get("page"), e.get("arrival")) for e in visits),
        },
        "lottery": {
            "page_views": len(on("postcode-lottery", "page-view")),
            "lookups": len(lookups),
            "lookup_results": dict(Counter(e.get("result") for e in lookups).most_common()),
            "lookups_by_page": dict(Counter(e.get("page") for e in lookups).most_common()),
            "lookups_per_100_visits": per100(len(lookups), nv),
            "picker_opens": len(on("postcode-lottery", "picker-open")),
            "area_views": len(area_views),
            "area_views_how": count("area-view", "how"),
            "areas_distinct": len({e.get("area") for e in area_views}),
            "areas_top": dict(Counter(e.get("area") for e in area_views).most_common(10)),
            "compare": {"add": len(by["compare-add"]), "remove": len(by["compare-remove"]), "open": len(by["compare-open"])},
            "link_copied": len([e for e in by["link-copied"] if e.get("page") != "scan-waits"]),
        },
        # /scan-waits/, version 4 (unlinked): counts only. Never a postcode, a place or which providers were
        # listed. The two that matter most for the first test: search_card_seen and feedback_sent.
        "scan_waits": {
            "page_views": sw_views,
            "first_page_of_visit": sum(1 for e in sw if e.get("type") == "page-view" and truthy(e.get("first"))),
            "arrivals": dict(Counter((e.get("via") if e.get("arrival") == "post" else e.get("arrival")) or "unknown"
                                     for e in sw if e.get("type") == "page-view" and truthy(e.get("first"))).most_common()),
            "search_card_seen": sw_count("search-seen"),
            "scan_chosen": dict(Counter(e.get("value") for e in sw if e.get("type") == "choice" and e.get("control") == "scan").most_common()),
            "scan_looked_up": sw_count("lookup", "scan"),
            "lookup_results": sw_count("lookup", "result"),
            "lookup_how": sw_count("lookup", "how"),
            "results_shown": sum(1 for e in sw if e.get("type") == "results" and int(e.get("count") or 0) > 0),
            "rows_listed": sw_count("results", "count"),
            "show_more": sw_count("show-more"),
            "scan_help_opened": sw_count("scan-help"),
            "summary_copied": sw_count("summary-copied"),
            "notes_opened": sw_count("notes-open"),
            # Version 4 sends the two answers apart: "did this help" (private "none"), then the private question (useful "none").
            # Version 2 and 3 sent them together, with "where are you up to" (stage), which version 4 asks before the lookup instead
            "feedback_sent": sum(1 for e in sw if e.get("type") == "feedback" and e.get("useful") in ("yes", "no")),
            "feedback_useful": dict(Counter(e.get("useful") for e in sw if e.get("type") == "feedback" and e.get("useful") in ("yes", "no")).most_common()),
            "feedback_stage": dict(Counter(e.get("stage") for e in sw if e.get("type") in ("feedback", "lookup") and e.get("stage") not in (None, "", "none")).most_common()),
            "feedback_private": dict(Counter(e.get("private") for e in sw if e.get("type") == "feedback" and e.get("private") not in (None, "", "none")).most_common()),
            "trust_confirmed": sw_count("trust-confirmed"),
            "tell_us_more": sw_count("tell-us-more"),
            "private_shown": sw_count("private-shown"),
            "private_link": sw_count("private-link"),
            "per_100_views": {"search_card_seen": per100(sw_count("search-seen"), sw_views), "lookups": per100(sw_count("lookup"), sw_views),
                              "feedback_sent": per100(sum(1 for e in sw if e.get("type") == "feedback" and e.get("useful") in ("yes", "no")), sw_views)},
        },
        "release": {
            "page_views": len([e for e in rel if e.get("type") == "page-view"]),
            "by_month": dict(Counter(e.get("release") for e in rel if e.get("type") == "page-view").most_common()),
            "switches": dict(Counter(e.get("value") for e in rel if e.get("type") == "switch").most_common()),
            "lookups": dict(Counter(e.get("result") for e in rel if e.get("type") == "lookup").most_common()),
            "copies": dict(Counter(e.get("action") for e in rel if e.get("type") == "copy").most_common()),
        },
        "monthly_release": {
            "page_views": len([e for e in mr if e.get("type") == "page-view"]),
            "by_month": dict(Counter(e.get("release") for e in mr if e.get("type") == "page-view").most_common()),
            "tab_switches": dict(Counter(e.get("value") for e in mr if e.get("type") == "switch").most_common()),
            "notes_opens": dict(Counter(e.get("section") for e in mr if e.get("type") == "notes-open").most_common()),
            "copy_link": dict(Counter(e.get("from") for e in mr if e.get("type") == "copy").most_common()),
            # Which LinkedIn account a visit came from: ?via=linkedin-monthly (The Waiting Times page) or
            # ?via=linkedin-repost (Paul's own account); shared links and direct visits beside them.
            "arrivals": dict(Counter((e.get("via") if e.get("arrival") == "post" else e.get("arrival")) or "unknown"
                                     for e in mr if e.get("type") == "page-view" and truthy(e.get("first"))).most_common()),
            "copies_by_kind": dict(Counter(e.get("action") for e in mr if e.get("type") == "copy").most_common()),
            "charts_copied": dict(Counter(e.get("chart") for e in mr
                                          if e.get("type") == "copy" and e.get("action") == "chart-link").most_common()),
            "download_pdf": dict(Counter(e.get("from") for e in mr if e.get("type") == "download").most_common()),
            "per_100_views": {"copy_link": mr_rate("copy"), "download_pdf": mr_rate("download")},
        },
        "follow": {
            "clicks": len(by["follow-click"]),
            "by_page_channel": nested((e.get("page"), e.get("channel")) for e in by["follow-click"]),
            "per_100_visits": per100(len(by["follow-click"]), nv),
        },
        "explore": {
            "events": len(ex),
            "legacy_events": sum(1 for e in ex if e.get("legacy")),
            "by_day": dict(sorted(Counter(day(e) for e in ex).items())),
            "post_events": dict(Counter(e.get("via") for e in ex if e.get("arrival") == "post").most_common()),
            "by_type": dict(Counter(e.get("type") for e in ex).most_common()),
            "view_switch": dict(Counter(e.get("to") for e in ex if e.get("type") == "view-switch").most_common()),
            "control_change": dict(Counter(e.get("control") for e in ex if e.get("type") == "control-change").most_common()),
            "take_away": dict(Counter(e.get("action") for e in ex if e.get("type") == "take-away").most_common()),
            "pulse": dict(Counter(e.get("expected") for e in ex if e.get("type") == "pulse").most_common()),
            "pulse_with_comment": sum(1 for e in ex if e.get("has_comment")),
            "misses": sum(1 for e in ex if e.get("type") == "miss"),
            "misses_by_picker": dict(Counter(e.get("picker") for e in ex if e.get("type") == "miss").most_common()),
            "purpose": dict(Counter(e.get("purpose") for e in ex if e.get("type") == "purpose").most_common()),
        },
    }
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", help="only events on or after this London date, yyyy-mm-dd")
    ap.add_argument("--out", default=str(HERE / "out"))
    a = ap.parse_args()
    form, events = fetch()
    s = summarise(events, a.since)
    s["form"] = {"name": form["name"], "submission_count": form.get("submission_count"), "fetched": len(events)}
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(json.dumps(s, indent=1))
    sys.path.insert(0, str(HERE))
    import page
    (out / "report.html").write_text(page.render(s))
    print(f"{len(events)} events, {s['visits']['total']} visits, {s['window']['from']} to {s['window']['to']}")
    print(f"wrote {out / 'summary.json'} and {out / 'report.html'}")


if __name__ == "__main__":
    main()
