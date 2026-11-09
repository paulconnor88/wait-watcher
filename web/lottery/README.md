# The postcode lottery page

`/postcode-lottery/` (England, the postcode box, the area list) and one static page per NHS area,
`/postcode-lottery/<area>` (written as `<area>.html`; Netlify serves it without the extension), each with its own
sharing card: title "[Area]: how long do people wait?", description its finding sentence. The article that used to
live at `/postcode-lottery/` is now at `/postcode-lottery/article/`.

## Run it (after the analysis reruns)

```
python3 out/the-whole-wait/compute.py && python3 out/the-whole-wait/analyse.py   # the analysis: facts.json, data/areas.csv
python3 web/lottery/neighbours.py      # only if the boundaries change: the 83 neighbour pairs
python3 web/build.py                   # stops if any figure differs between facts.json and areas.csv
python3 web/lottery/check_pages.py     # every number on every page traces to facts.json; writes data-check.md
```

## Files

| File | What it does |
|---|---|
| `web/lottery_pages.py` | Builds the pages from `out/the-whole-wait/facts.json`, checked against `data/areas.csv`: figures, finding sentences, ranks, lowest and highest, the latest-data line (month and next publication date from the data). |
| `web/lottery/neighbours.py` | The neighbour pairs from the ONS April 2026 boundaries (any point within 100 m: 83 pairs), and each area's centroid. Compare starts with the two nearest. |
| `web/lottery/share_image.py` | The one site-wide sharing image, with no figures on it. |
| `web/lottery/check_pages.py` | The page data check. |
| `web/assets/lottery.js`, `lottery.css` | The area list, the postcode box, compare and copy link. |

## Tracking

`assets/track.js` on `/` and every postcode lottery page sends one JSON event per action to the `event-log` function,
which checks it and forwards it to the `event-log` Netlify Form. Every event carries `type`, `page` (`home` or
`postcode-lottery`), `area` (the area page's name, or `none`), `via`, `arrival` and `ts`.

| Event | Its own field |
|---|---|
| `page-view` | (the holding page and `/postcode-lottery/`); `first: true` on the page a visit lands on |
| `area-view` | `how`: postcode, picker, compare, post-link, shared-link, link; `first: true` on the page a visit lands on |
| `lookup` | `result`: found, not-recognised, outside-england, service-down. Never the postcode. |
| `picker-open`, `link-copied` | |
| `compare-add`, `compare-remove`, `compare-open` | `to`: the other area |
| `follow-click` | `channel`: linkedin, substack |

`arrival` is set once per visit: `shared-link` for `?via=share` (what "Copy link to this page" adds), `post` when `via`
is one of `posts.json`'s tags, otherwise `direct` (with no tag). No identifiers, no cookies. The function refuses any
event with a field its type doesn't have, an email address or a postcode.

**The key metric:** shared-link arrivals per hundred visitors. Export `event-log` and keep the rows with `first = true`
(one per visit, the page it landed on). Shared-link arrivals per hundred visitors is 100 × the rows with
`arrival = shared-link` ÷ all of them. Filter to `page = postcode-lottery` for the lottery alone. A visit is a browser
tab's session, so one person opening the site in two tabs counts twice.
