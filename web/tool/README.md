# The explorer: the whole product, at /

The home page is the explorer (`assets/explorer.js`, `assets/explore-engine.js`, `tool/datasets.json`): a sentence with
four slots, a chart, a caption and a way to take the answer away. Its words all come from `/data/index.json`; its
figures from `/data/cuts/rtt/<treatment>/<month>.json` and `series.json`. The top bar and the foot of the page link to
LinkedIn, Substack and "Leave us feedback" (the `feedback` form). The two articles stay live, linked from Latest
writing and from each other, and each links to its live chart. `/privacy/` says what's kept.

Retired and redirected to `/` (query string kept, see `_redirects` from `tool_pages.py`): `/data/` and its view,
explore, build, saved and archive pages, and `/topics/`. Their source files (`assets/tool.js`, `tool-view.js`,
`tool-pages.js`, `tool.css`) are no longer built or shipped; delete them when you're happy.

## Run it

```
python3 kitchen/run_all.py          # as now: the raw RTT files and the kitchen's checked outputs
python3 web/tool/cuts.py            # about 90 seconds: web/tool/out/index.json and cuts/<treatment>/<yyyy-mm>.json
python3 web/tool/index.py           # the explorer's index.json: datasets.json's words + what the checked cuts hold
python3 web/tool/check_cuts.py      # the data check, as code; writes out/check.json and web/tool/data-check.md
python3 web/build.py                # refuses the cuts unless the check passed on exactly these files
# Netlify: this folder is linked to another site, so name The Waiting Times' site explicitly
cd web && netlify deploy --dir dist --functions netlify/functions --site b881c5d3-beef-4886-85ce-bd44ef20006a   # --prod when ready
```

## Files

| File | What it does |
|---|---|
| `tool/grammar.json` | Hand-written words: treatment synonyms, measures, place stopwords, personal-question patterns, suggested questions, explore threads. Adds no capability by itself. |
| `tool/cuts.py` | Raw RTT extracts to cut files (standard library). Suppression, missing-trust gaps and ranks are applied here, so the browser only displays. |
| `tool/check_cuts.py` | Reconciles England to NHS England's published figures, recounts every ICB and trust figure against the kitchen's pandas outputs, checks suppression. |
| `tool_pages.py` | The /data/ pages for `build.py`: home, view, explore, build, saved, archive, privacy. |
| `assets/tool.js` | Shared: the Query object and its one resolver (`TW.toUrl`), the parser, events, the gate (`GATE_TRIGGER`), saved views. |
| `assets/tool-view.js` | The finding view: sentence templates, SVG charts, cite-this, PNG, Save, pulse. |
| `assets/tool-pages.js` | Home (interpretation and clarification), explore, builder, saved. |
| `data/posts.json` | Every post and its live view. Adding a post is an edit here. |
| `data/pulse.json` | Pulse counts per view, by hand weekly from the `pulse` form (count each `pulse_id` once). |

## Before either launch drives traffic

1. Remove `noindex` (the `<meta>` in `build.py`'s `page()`, the `_headers` rule and `robots.txt`) and the "Draft preview" badge.
2. Move to the real domain, then add Open Graph tags (title, description, image) so LinkedIn shares show a card.
3. Set `links.patient_tool` and confirm `links.linkedin` in `data/site.json`.
5. Add the posts' real LinkedIn and Substack URLs to `data/posts.json` when they exist, and use each platform's `via` tag in the links.
6. Read `/data/privacy/` once: it promises emails are removed on request.
7. The site-wide `votes`, `useful` and `questions` forms on the article pages are unchanged; they aren't the data tool's.

## Substack sync (manual in this build)

The explorer has no Substack signup of its own: "Follow on Substack" links to Substack's subscribe page.

## How it's used (events)

The explorer sends one JSON event per thing a visitor does to the `event-log` Netlify Function
(`netlify/functions/event-log.mjs`), which checks the type and every field and forwards it to the Netlify Form
`event-log`. Types: `view-ping`, `control-change`, `highlight`, `view-switch`, `show-all`, `picker-open`, `miss` (the typed
text), `take-away`, `pulse` (the comment), `purpose`, `post-chart`, `post-click`, `talk-declined`, `substack-click`. Each
carries `type`, `view` (the `/data/?...` URL), `via`, `arrival` and `ts`, plus its own fields. No identifiers, no emails,
no cookies: the function refuses an event with a token, an email address or a field its type doesn't have, and the page
takes emails, phone numbers and postcodes out of free text first. The 15-minute-talk email goes to the `talk` form and
nowhere else. If you add an event field, add it to both `FIELDS` in the function and `EVENT_FIELDS` in `tool_pages.py`.

The earlier per-event forms (`view-ping`, `gate-ping`, `pulse`, `miss`, `save`, `signup`, `persona`) are gone, and so are the
gate, saved views and the visitor token. The earlier pages stay live and unlinked, collecting nothing.
