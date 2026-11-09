# Data check: thewaitingtimes.co.uk draft preview (2 November 2026)

Preview: https://the-waiting-times.netlify.app (Netlify site `the-waiting-times`; no custom domain; `noindex` everywhere). Built by `web/build.py` (standard library only); images by `web/images.py`.

## The theme page (/postcode-lottery/)

| Step | Result | Note |
|---|---|---|
| 1 Sources | pass | Article figures: `out/postcode-lottery/facts.json` and `rerun.json` (both passed the data check, 31 October), plus four counts from the kitchen's `area_history.csv`, each asserted against `facts.json`'s share before use. Explore data: the findings page's `page-data.json`, checked value by value (1,736 area values equal `facts.json`; England row recounted from the raw files, 72 figures, 0 differences). |
| 2 Code | pass | Every number in the article is a `{{placeholder}}` filled at build time; the build stops on an unknown placeholder. `dist/facts-postcode-lottery.json` records the filled values. Nothing hand-typed. |
| 3 Reconcile | pass | 2,864 of 2,864 exact (kitchen, 1 November; RTT files unchanged since). |
| 4 Two ways | pass | The article's 14 values match the Thursday draft that passed the data check (week of 3 November). The explore data was recounted two ways (above). |
| 5 Definitions | pass | All four measures defined under "How we did it", with periods. Waits, not people. |
| 6 Kitchen's flags | pass | "Too few to report" and grey on the map, never a value; the few-people-treated note appears automatically (kept on every department, Paul, 2 November). |
| 7 Claims and voice | pass | "The figures show where the gaps are, not why." on the page. No causes. Areas named as facts. |
| 8 Licence | pass | NHS England and ONS attribution (OGL v3.0, OS copyright) under Sources. |
| 9 Human eyes | to do | Paul, Macarena, Leo. |
| 10 Show your working | pass | Definitions, checks, sources on the page; CSV downloads carry the source. |

## The rest of the site

| Item | Verdict | Note |
|---|---|---|
| "What we've built" | **changed** | The brief's "24 public NHS datasets ... checked against NHS England's own totals every month" isn't accurate. The kitchen holds **26** ingested public datasets, **18** of them published by the NHS (17 NHS England, 1 NHS Business Services Authority); the rest are from CQC, OHID, ONS, the Scottish, Welsh and NI governments and two trial registries. The monthly reconciliation checks **11** sources' England totals (2,864 checks). Now reads: "26 public datasets in one model, 18 of them published by the NHS. Every month, our England totals are checked against the publishers' own: 2,864 checks, all exact. Every number traceable, the code public on GitHub, and each theme reviewed by a clinician." |
| "Every week shipped to GitHub" | **removed** | Not true yet: nothing has been committed since 77fa831, and the site's own code isn't pushed. Replaced with "the code public on GitHub". Once we push weekly, it can go back. |
| "each theme reviewed by a clinician" | flag | True as a process, but Macarena hasn't yet signed off the postcode lottery. Fine at launch if her review is done first. |
| Footer "All figures from NHS England's published statistics" | flag | The intro page's "1 in 10 of us" uses ONS population, and the maps use ONS boundaries. Suggest: "Figures from NHS England's published statistics, reconciled to its totals; population and boundaries from the ONS." Left as briefed until you decide. |
| Intro page (/where-england-stands/) | pass | The live post's text, fact-checked 23 October; one change: "Wait Watcher takes those figures" → "The Waiting Times takes those figures". |
| Topics "why" lines | pass | One figure-like claim: "Most of last year's fall in the waiting list happened in a single month" (73% in March 2026, list-shape analysis). |

## Links

| Link | Status |
|---|---|
| Substack | confirmed live: https://thewaitingtimes.substack.com (and substack.com/@thewaitingtimes) |
| LinkedIn | **unconfirmed**: set to https://www.linkedin.com/company/the-waiting-times/ as a placeholder; the real page URL wasn't anywhere in the project. One line in `web/data/site.json`. |
| Macarena's deep dive | points to the Substack home until Friday's post has a URL |
| GitHub | https://github.com/paulconnor88/wait-watcher |
| Corrections policy | `docs/CORRECTIONS.md` (draft, written today); the link 404s until it's pushed |

## Forms

Three Netlify forms detected on deploy: `votes` (theme), `useful` (page, answer), `questions` (page, question), each with a `bot-field` honeypot. A test post with the honeypot filled returned 200 and was filtered (verified submissions stay at 0), so no real test data was created. Votes are limited to one per theme per browser session. Counts on the site come from `web/data/votes.json`, updated by hand weekly.

## Performance and accessibility (Lighthouse 12, mobile, 375 × 812)

| Page | Performance | Accessibility | Best practices | Before images |
|---|---|---|---|---|
| / | 99 | 100 | 100 | 44 KB |
| /topics/ | 100 | 100 | 100 | 44 KB |
| /postcode-lottery/ | 97 | 100 | 100 | 91 KB |
| /where-england-stands/ | 92 to 100 (one outlier run at 75) | 100 | 100 | 44 KB |

The variation is Netlify's own injected script (the "Powered by Netlify" badge, `/.netlify/scripts/hud`), not ours. SEO scores are low by design while `noindex` is on.

**Verdict: PASS for review**, with the wording changes above. Before launch: confirm the LinkedIn URL, add Friday's Substack link, push the repository (for the GitHub and corrections links), Macarena's sign-off, then remove `noindex`, the robots block and the "Draft preview" badge.
