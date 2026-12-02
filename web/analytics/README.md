# The private analytics report

Counts from the site's own event log: no cookies, no third-party analytics, no identifiers. Private: the output is never deployed or committed.

```
/usr/bin/python3 web/analytics/report.py [--since yyyy-mm-dd]
```

- **Reads** the Netlify Form `event-log` on site `b881c5d3-beef-4886-85ce-bd44ef20006a` through `netlify api`, using the CLI's own login. The site ID is always passed, because without it the CLI points at a different project.
- **Writes** `web/analytics/out/summary.json` (counts only) and `web/analytics/out/report.html`, a page that opens straight from disk. `out/` is git-ignored and sits outside `web/dist`, so neither file is served.
- **Never keeps** what people type into the explorer (`question` on "miss", `comment` on "pulse"): only whether there was text. It also drops `ip`, `user_agent` and `referrer`. Netlify adds those to every submission, but they describe the event-log function's own request (the user agent is always "node"), not the visitor's.
- **Leaves out** events tagged `via=deploy-check`, and counts how many it dropped.

## Where events come from

| Page | Sender | Allow-list family in `netlify/functions/event-log.mjs` |
|---|---|---|
| `/` and `/postcode-lottery/` | `assets/track.js` and `assets/lottery.js` | `LOTTERY` |
| `/releases/<month>/` | `assets/track.js` and the page | `RELEASE` |
| `/monthly-release/` | `assets/track.js` and the page's own script | `MONTHLY`: page-view, area tab `switch`, `notes-open`, follow-click, `copy` (link) and `download` (pdf), each with `from` (bar or end) |
| `/explore/` | `assets/explorer.js` | `EXPLORE` |
| `/scan-waits/` | `assets/track.js` and the page's own script (`web/scan_pages.py`, version 4) | `SCAN`: page-view, `search-seen` (the search card came into view, once per visit), `choice` (scan), `lookup` (result, scan, by postcode or trust name, and the optional "what best describes you" answer), `results` (how many rows were listed), `show-more`, `scan-help`, `summary-copied`, `notes-open`, `feedback` (two answers as counts, sent apart: useful, private), `trust-confirmed` (only when `COUNT_TRUST_CONFIRM` is on), `tell-us-more`, and `private-shown` / `private-link` when the private follow-up is switched on. Never the postcode, the place, the trust searched for or the providers shown |

A new field must go into `FIELDS` in `event-log.mjs` and into `KEEP` in `report.py`. `web/tool_pages.py` builds the static form from that list, and Netlify only stores fields it detected at deploy.

## Leaving yourself out

Open any page once with `?me=1`. That browser then sends nothing, on every page, until you open a page with `?me=0`. It's a flag in that browser's localStorage, it is never sent anywhere, and each browser and device needs it set separately. Events sent before the flag was set can't be separated out.

## Tagging post links

A visit counts as "post" only when it arrives with `?via=<tag>` and the page lists that tag in `data-post-tags`:

- the posts in `web/data/posts.json`, on every page;
- `linkedin-monthly` (the monthly post) and `linkedin-repost` (the personal repost), on `/monthly-release/` only.

An untagged LinkedIn link counts as direct.

## What a visit is

A visit is an event with `first=true`: the first page a browser tab opened on the site. It is not a person. There are no sessions and nothing links one event to the next.
