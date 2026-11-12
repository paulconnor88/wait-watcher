# The monthly release: approved format and how to rerun it

The Waiting Times publishes a three-headline monthly roundup each time NHS England releases new waiting-time figures. The format was rehearsed on August 2026 data and approved by Paul on 11 November 2026 (the page scored 9/10). The rehearsal outputs in `out/monthly-release/2026-08/` are the reference for the shape, look and checks. **They are never published, and their figures and findings are never carried forward.** Every month is recalculated from that month's official files.

## The package

Build and review one output at a time, in this order. Paul approves each one, and nothing goes live without his say-so.

| # | Output | Made by | Reference |
|---|---|---|---|
| 0 | Three proposed headlines, one short sentence each | `compute.py`, then judgement (below) | this file |
| 1 | LinkedIn post | written from `facts.json`, using the template below | `out/monthly-release/2026-08/post.md` |
| 2 | One image per headline, 1080×1350 | `out/monthly-release/draw.py` | `out/monthly-release/2026-08/images/` |
| 3 | The report page at `/monthly-release/` | `web/monthly_release_page.py` | `out/monthly-release/2026-08/page/monthly-release/index.html` |
| 4 | A short personal repost from Paul | written last | template below |

## A new month, step by step

```bash
# 0. Is it out? Check the official source first: NHS England's RTT statistics page for the year, and the
#    GOV.UK statistics announcement ("Referral to Treatment waiting times statistics ... for <Month YYYY>").
#    Confirm which month the release covers. If it isn't live, say so and stop.

# 1. Fetch and clean everything, and run the gate (kitchen/reconcile.py). It stops on any mismatch.
PYTHONPATH=.venv/lib/python3.9/site-packages /usr/bin/python3 kitchen/run_all.py

# 2. The month's release file, data/releases/<yyyy-mm>.json (one file per month; never overwrite a published one).
PYTHONPATH=.venv/lib/python3.9/site-packages /usr/bin/python3 kitchen/release.py

# 3. The figures behind the headlines, from NHS England's own published files. Stops unless they match the release file.
PYTHONPATH=.venv/lib/python3.9/site-packages /usr/bin/python3 out/monthly-release/compute.py --month <yyyy-mm>
```

4. **Propose the three headlines to Paul and wait for approval.** Use the rules below. Flag missing submissions, comparison gaps and anything that can't be verified.
5. Once they're approved, write `out/monthly-release/<yyyy-mm>/words.json` with the approved title, standfirst and section headings. Copy the keys from `2026-08/words.json`. Words only, never numbers: the page fills numbers from `facts.json`. Without the file, the page falls back to plain wording that follows the data's direction.
6. Write `out/monthly-release/<yyyy-mm>/post.md` from the template, then run the copy checks (below). Paul reviews it.
7. Draw the images, then look at every one:
   ```bash
   PYTHONPATH=.venv-slides/lib/python3.9/site-packages:.venv/lib/python3.9/site-packages /usr/bin/python3 out/monthly-release/draw.py --month <yyyy-mm>
   ```
   It prints "layout check: no problems", or lists overlaps and text past the margins.
8. Build the page as a draft and preview it. macOS blocks serving from `~/Downloads`, so write it into the scratchpad and serve it from there:
   ```bash
   cd web && /usr/bin/python3 monthly_release_page.py --month <yyyy-mm> --out <scratchpad>/site --draft
   /usr/bin/python3 tests/test_monthly_release_page.py
   ```
   Check it at desktop and phone widths: no sideways scrolling, and no labels overlapping.
9. Write the personal repost.
10. Run the `wait-watcher-data-check` skill over the whole package, then get human review (see the checklist in that skill). Paul approves. Only then deploy, as a draft first (see the Netlify note in `CLAUDE.md`).

## Choosing the three headlines

Let the checked data decide. The slots are fixed. What fills them changes every month.

1. **The size of the waiting list.** The change since last month, in waits.
2. **How long people are waiting.** Pick whichever of these moved most meaningfully:
   - waits over a year
   - the share of waits under 18 weeks
   - the typical wait
3. **One other useful change.** For example:
   - tests waiting over six weeks (August's choice)
   - the number of people treated
   - a change in which hospitals sent figures

Before proposing, check each candidate four ways:

- **The season.** `facts.json` holds the same two months in every year since 2016 (`same_months_before`). If a change happens most years, say so in the post and on the page. In August, the list grows every year, and the test share rose in 9 of 10 years.
- **A usual month.** Compare against the release file's "usual monthly change" rule: the size of 3 in 4 monthly changes over the previous 12 months. If nothing beats it, say little changed rather than dressing a wobble up as news.
- **Streaks.** `over_52.streak` and `direction` count months in a row moving the same way. Compare the same window in the last two years (`run_same_months_previous_years`) before calling a streak unusual.
- **Waits, not people.** Counts are waits. Only NHS England's unique-patient estimate is people, and it must be called an estimate.

## Definitions

| Measure | What it counts | Source and basis |
|---|---|---|
| Waiting list | Referral to treatment waits still open at the month end, England | NHS England RTT Overview Timeseries, **with estimates for hospitals that sent no figures** (the like-for-like basis when the set of missing hospitals changes between months). The figure from submitted data alone sits beside it. |
| People waiting | NHS England's estimated unique patients | Same file. Always "about" and "estimate" |
| Waits over a year | Open waits past 52 weeks | Same file, with estimates |
| Share under 18 weeks | Open waits at 18 weeks or less, of all open waits | Same file |
| Test waits over six weeks | Waits for one of 15 key tests (DM01) at six weeks or more, of all test waits. A person waiting for two tests counts twice | NHS England Monthly Diagnostics Timeseries |
| By area | Waits by where the patient lives: 36 integrated care boards, April 2026 boundaries, by the commissioner on each row | `data/releases/<m>.json` (`kitchen/release.py`, rules in `docs/RELEASE-METHOD.md`). An area isn't compared when hospitals that sent no figures held over 2% of its waits |
| By hospital | Waits by who treats them: each NHS acute or specialist trust's own list (all rows for that provider, any commissioner, `C_999` total rows only) | RTT Full CSV extract for both months. Compared only with 10,000+ waits in both months and figures sent in both |
| A usual month (hospitals) | 75th percentile of trusts' month-on-month changes over the previous 12 months | 18-week share in points; year-long waits in % (with 150+ year-long waits in either month) |

**Never mix areas and hospitals.** They are different counts and sit in separate sections. No trust is called "most improved" or "worst": these are the biggest moves on one defined measure in one month, and the page states the measure and the eligibility rule.

## Checks (all must pass)

- **The gate.** `kitchen/reconcile.py` passes, and the release file's reconciliation shows every check matching NHS England (27 of 27 in August).
- **Self-check.** `compute.py` stops unless NHS England's published series equal the release file's counts (10 checks).
- **Hospital totals.** The sum across providers equals the file's England all-rows total. This catches double counting: the CSV has an all-departments total row beside each department.
- **Missing submissions.** `facts.json` lists hospitals that sent no figures, plus `submission_changes`: which providers stopped or started sending figures between the two months. Both are named on the page.
- **Area recoding.** `compute.py` flags any hospital whose own list moved under 3% while at least 2,000 of its waits left one area and 2,000 arrived in another (`areas.recoding` in `facts.json`). The page keeps those areas in the ranking, marks them with *, and explains the shift above the chart (agreed with Paul for September 2026: St George's moved about 13,400 waits out of South West London's records).
- **Footnoted months.** NHS England marks some months with an asterisk (February 2024). The parser keeps them, and the page notes them.
- **Images.** The layout check in `draw.py` reports no problems, and every image is looked at.
- **Page.** `tests/test_monthly_release_page.py` passes, and the page has been checked at desktop and phone widths.
- **Copy.** No colons, em dashes, exclamation marks, hashtags, emoji or question marks in the LinkedIn copy. No RTT, pathway, median, ICB or trust in the post. No "today" unless it is release day.
- **The data-check skill and human review** before anything is published.

## Where the report lives, and the links to post

Each month's report is published at `/monthly-report/<month name>/` (September 2026: `/monthly-report/september/`).
Build it with `web/monthly_release_page.py --month <yyyy-mm> --out <dir> --path monthly-report/<month name>`. The old
`/monthly-release/` address redirects there (`_redirects`, 301), and the homepage tile links to it. Next year's months
need the year in the address (for example `/monthly-report/september-2027/`) so this year's links keep working.
Post the link in the first comment with its tracking tag, so each account's visits are counted apart:
`?via=linkedin-monthly` from The Waiting Times page, and `?via=linkedin-repost` from Paul's own account.

## The post

Short, plain, and the human meaning first. No colons, emojis or hashtags. Bullets are allowed for the three changes.

```
The latest NHS waiting time figures cover <Month>. Here's what's changed since <last month>.
   (Use "The NHS released new waiting time data today." only if it is release day.)

• <Size of the list: change and new total in waits, then the people estimate>
• <How long people wait: the change, with a year-ago or streak in plain words>
• <One other change>

<One honest line on what's normal for the time of year, if the checks say so>

We've also looked at which areas have changed most and which hospitals have improved or fallen behind.
   (Only once the page exists with that section.)

The detail is in our monthly report at thewaitingtimes.co.uk/monthly-report/<month>/

Follow The Waiting Times for the next update.

Figures from NHS England's <publication titles>, <Month YYYY>, including its estimates for <n> hospitals that sent no figures.
```

First comment: "Sources", then one line per publication with its direct link.

## The images

Share cards, built for LinkedIn (Paul, 12 November 2026), focused on the change since last month: a title, the change in words, and two tall bars from zero (last month in grey, this month in colour, exact values on top, so the change always adds up). A share is drawn out of 100, with its standard as a dashed line. There's
no footer. The wordmark sits bottom left, and an axis caption appears only where a chart's axis doesn't start at zero.
Sources, coverage notes (missing trusts, estimates) and caveats go in the post's text and its first comment.
`out/monthly-release/draw.py` draws one card per approved headline, in `words.json` order (`card_list`, `card_pct18`,
`card_year_long`). Text is never under 22px. Changes are shown at the same precision as the chart's labels, worked out
from the raw counts. Clay marks a worsening and green an improvement. Single post images get no closing slide.

## The page

A chart-led article, in the style of a BBC or Guardian in-depth piece. **No LinkedIn images on the page.** Keep the commentary short: one or two sentences before each chart, with method in "About this chart" notes.

Rebuilt to Paul's brief of 12 November 2026 (target: readable top to bottom by a non-analyst, with the rigour underneath). From top to bottom:
1. A neutral title ("September 2026 waiting times") and a dateline with NHS England's publication date. No headline.
2. A short data note: what the page is based on and how many trusts sent no figures, with names and handling in an expandable.
3. "At a glance": three cards, each a big number, one line and the last 13 months as a small line; one Copy link for the summary.
4. One section per measure, in the approved order (`sections` in `words.json`): what we're seeing, then a trend since April 2012 (when the 92% standard began), then "Where patients live" (every compared area, the usual-month band) and "Who treats patients" (every compared trust). Caveats that change how a number reads sit visibly beside it.
5. A takeaway: what the month adds up to, and what to watch next month.
6. How we checked, who isn't compared, sources and definitions, footer.

Rules the page keeps: the usual-month band is taught once in plain words, with its exact rule (window, population, 75th percentile) in "About this chart", worded as a description of the past year, never a prediction. Areas a trust's recording change affects get an open circle and *, and the lead says so. Year-on-year percentages are worked out from counts, never from a rounded figure. The 18-week share is always "of waits still open", never people treated, with the standard quoted word for word from NHS England's RTT statistics user guidance. Every chart has an anchor and its own Copy link; the share bar and end row carry Copy link and Download PDF; copies and downloads are tracked (`event-log.mjs`, `monthly-release` family). Test waits aren't in the monthly report; their figures and chart code stay for future use.

Every chart is drawn by code twice: 680 wide for desktop and 340 wide for phones. Every mark has a hover or focus label. When green and clay sit together, the colours are dark green `#1F4A36` and clay `#D85A30`. That pair passes the colour-blind check; the house green with clay doesn't.

## The personal repost

Keep the sentiment of:

> A few weeks ago, I built a tool using publicly available NHS waiting time data. Now I'm using it to produce monthly reports on what's changing. This is the first one. Take a look at The Waiting Times and tell me what you think.

Before publishing, check the timing ("a few weeks ago") and whether it really is "the first one". Don't state a number of data sources.

## Where this differs from older guidance

The three-headline monthly roundup is the agreed format. Where older guidance says otherwise, this file wins for the monthly release only:

| Older guidance | For the monthly release |
|---|---|
| `docs/RELEASE-METHOD.md`: three sentences, two of them year on year, at `/releases/<yyyy-mm>/` and `/latest/` | Three headlines since **last month**, at `/monthly-release/`. The `/releases/` pages are still generated by `web/build.py`; how the two relate is not decided yet |
| `docs/VOICE.md`: no bullets; a "Sources:" line after "Follow for more."; up to three hashtags | Bullets for the three changes; no colons, so the last line names the publications without "Sources:"; no hashtags; ends "Follow The Waiting Times for the next update." |
| `docs/VOICE.md`: never "trust" | The post says "hospitals"; the page says "hospital trust" in the section that ranks them, because readers need the unit |
| `skills/leo-infographic`: "wait watcher" wordmark; a fixed six-slide monthly set | The Waiting Times wordmark; one image per headline |

## Still open

- **The DM01 "under 1%" standard** comes from the release file but wasn't checked against NHS England's guidance in the rehearsal, so it isn't shown on the images or the page. Verify it before using it.
- **The page isn't in the site build.** `web/monthly_release_page.py` isn't wired into `web/build.py` yet, so it's built by hand into a folder. Decide how `/monthly-release/` relates to `/releases/<m>/` and `/latest/` before going live.
- **The personal repost** wasn't drafted in the rehearsal.
- **February 2024's asterisk** in NHS England's RTT Overview Timeseries has no footnote text in the file.
