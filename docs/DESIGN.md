# DESIGN.md - The Waiting Times

How the site and its charts should look, feel and behave. Read this before building or changing any page.

**Status:** draft for Paul's approval, 15 November 2026.
**Values below** were read from the live site (thewaitingtimes.co.uk, home page and /postcode-lottery/) on 15 November 2026. If the code and this file disagree, stop and ask Paul - don't silently pick one.

---

## 1. The one line

**NHS data made clear for everyone.**

Every page should feel **credible, simple, and usable by anyone**. Someone who has never seen an NHS statistic should get their answer in one look and trust it.

## 2. Who it's for

Write and design for an intelligent person who doesn't work in the NHS. For the scan page specifically: someone about to be referred for a scan, or already on the waiting list, probably on their phone, probably a bit worried.

They arrive with one question. The page answers that question first and does everything else second.

## 3. Two jobs, two sets of references

Every screen is doing one of two jobs. Know which before you start.

### Job A - Simple: help someone do one thing

Used for tools and lookups (postcode lottery, the scan page).

| Reference | What we borrow | What we leave behind |
|---|---|---|
| **GOV.UK** | One question per page. The page title is the user's question. Plain labels, no placeholder-only fields, big tap targets, nothing decorative. Works on a slow phone. | The plain black-and-white look. We have our own palette. |
| **NHS app** | Calm and reassuring. Short cards, one clear next step, kind wording when the news isn't good. | NHS blue, the NHS logo shape, anything that makes us look official. We are independent and must look it. |
| **Martin Lewis / MoneySavingExpert** | The verdict first, in a sentence. Then "what this means for you" and "what you can do". Clearly on the reader's side. Says plainly what it doesn't know. | Dense pages, long link lists, urgency. |
| **Compare the Market** | One input in, a like-for-like ranked list out. The sort order is obvious. Easy to compare three options at a glance. | Badges, "best deal" bursts, sponsored placement, mascots, countdowns. |

### Job B - Wow: show how clear data can be

Used for reports, findings and any chart. The wow comes from clarity, not decoration - the reader should think "oh, I get it" within three seconds.

| Reference | What we borrow |
|---|---|
| **The Guardian** | One big confident number or picture per idea. Bold use of a single accent colour. Lets a chart breathe with white space. |
| **BBC InDepth** | Explains step by step, one chart per point, plain captions. "Find your area" personalisation so the national story becomes your story. |
| **Financial Times** | The chart title is the finding, not a label ("Scan waits are shortest in the north east", not "Diagnostic waits by region"). Labels sit on the chart, not in a legend. Annotations point at the thing that matters. |
| **The Times** | Clean ranked tables and league lists. A serif voice that feels like a publication, not a dashboard. |

We borrow patterns, never assets. No copied layouts, logos, colours or fonts from any of the above.

## 4. Rules for every number

These are not style choices. They are the accuracy rules, expressed as design.

1. **Sentence first, number second.** A plain sentence anyone understands, then the exact figure underneath or beside it.
2. **Every figure carries its source, month and definition**, close to the number - not only in a footer.
3. **Keep the denominator.** "24.7% of people still waiting for a test" - never just "24.7%".
4. **Say what it doesn't tell you.** A short, honest "What this doesn't tell you" wherever a figure could be misread.
5. **Typical, not personal.** These are waits for groups of patients, never a prediction for one person. Say so on every tool page.
6. **Say how fresh it is.** Name the latest published month, and when the next one is due.
7. **Never round, relabel or simplify in a way that changes the meaning.** Simpler words, same truth.

## 5. Colour

| Token | Value | Its one job |
|---|---|---|
| `--paper` | `#F7F1E6` | Page background, always |
| `--card` | `#FBF8F2` | Cards sitting on paper |
| `--ink` | `#1F2A26` | Headlines and body text |
| `--ink2` | `#5F5E5A` | Supporting text |
| `--ink3` | `#6A6963` | Small print, footers, form borders |
| `--line` | `#D3D1C7` | Hairlines, gridlines, empty bars |
| `--green` | `#2F6B4F` | The good: quicker, improving, "you". Also primary buttons |
| `--green-ink` | `#F7F1E6` | Text on green |
| `--clay` | `#D85A30` | The one thing to notice: the worst, the target line. Shapes and lines only |
| `--clay-ink` | `#B04A26` | Clay when it has to be text |
| `--grey` | `#B4B2A9` | Everyone else on a chart |

- **Clay appears at most twice on any screen or chart.** If everything is highlighted, nothing is.
- **Clay (`#D85A30`) is not for text.** It is about 3.4:1 on paper, below the 4.5:1 needed for normal text. Use `--clay-ink` (4.9:1) for words.
- **Grey and line are for shapes only**, never text.
- **Colour never carries meaning alone.** There is always a word, a label or a position too.
- **No red, no purple, no NHS blue.** No gradients, no shadows.

Contrast on paper, checked 15 November 2026: ink 13.2:1, ink2 5.8:1, ink3 4.9:1, green 5.6:1, clay-ink 4.9:1, paper-on-green 5.6:1.

## 6. Type

- **Figtree** (400 and 700 only) for everything people read and use.
- **Fraunces** (600) for the wordmark and the big answer figures only. It is the "publication" voice - use it sparingly so it stays special.
- Body text 17px, line height about 1.6. Never below 16px for anything a person needs to read.
- Page title (h1) 36px bold. Section heading (h2) 20px bold. Big answer figure 30px Fraunces or larger.
- Numbers that line up in a column use tabular figures.
- Sentence case everywhere. Small capitals-style eyebrows ("THE POSTCODE LOTTERY") are the one exception.
- Hyphens, not em dashes. UK spelling. Acronyms spelled out the first time.

## 7. Components

- **Buttons:** green fill, paper text, pill shape (fully rounded), 48px minimum height, bold 16px. One primary button per screen. Secondary actions are "ghost" (outline) buttons or plain underlined links.
- **Text inputs:** paper background, 1px `--ink3` border, 10px radius, 48px minimum height, 17px text. Always a visible label above. A reassurance line under anything personal ("We don't store your postcode").
- **Links:** ink colour, underlined. Never colour alone.
- **Cards:** `--card` on paper with a hairline. No shadows.
- **Tap targets:** 48px minimum. Visible focus outline on everything. Skip link at the top of every page.

## 8. The shape of a tool page

Use this order for the scan page and any lookup that follows it.

1. **Eyebrow** - what this is ("SCAN WAITS").
2. **The question as the title** - "Where can you get a scan quicker?"
3. **One sentence** on what they'll get.
4. **One input.** Postcode, plus scan type only if the answer needs it. Nothing else before the answer.
5. **The answer as a sentence**, with the number under it.
6. **A short ranked list** - like for like, nearest sensible options, quickest marked in green. Five rows before any "show more".
7. **What you can do with this** - plain next steps (for example, what to ask your GP or the hospital).
8. **What this doesn't tell you.**
9. **Was this useful?** - the feedback form, including where they are in the process. This is how we learn; don't bury it below the footer.
10. **Sources, month, definitions, licence.**

England-wide figures show before a postcode is entered, so the page is never empty.

**The scan page (`/scan-waits/`, version 3)** follows this order: eyebrow, title, the search card, then England's 6-week card below it. After a search the answer leads with the visitor's own place compared with England, always visible, and no place is named as a winner. From Paul's design review, 1 December 2026 (`out/scan-waits-v3/CHANGES.md`). It replaces version 2's departure (the 6-week explainer and a jump button before the input), approved 18 November 2026.

**Version 4 (branch `scan-waits-ratings`, from `docs/SCAN-WAITS-V2-BRIEF.md`, 2 December 2026, not yet approved for launch)** changes that: a start screen of three questions and one button, with England's card under it; then a results screen that leads with words ("Your local trust, X, is about average."), names a better place nearby when one is clearly better, asks the visitor to confirm the trust, and shows a three-bar chart. Places are listed best first with a rating word and a five-step strip. Method, caveats and sources sit in folds at the foot; none were removed. Mock-ups: `design-kit/scan-waits-v2/`.

## 9. Chart grammar

- **The title is the finding**, under 15 words, understandable without the chart.
- **One point per chart.** If it needs two points, it's two charts.
- **Five chart types cover almost everything:** one big number, a dot strip (best to worst), 100 people (a share), two bars (then and now, here and there), ranked bars (five rows, the one that matters in clay).
- Green for the good or "you", clay for the one thing to notice, grey for everyone else.
- Labels on the chart, not in a legend. No gridlines that aren't needed. Target or standard shown as a dashed clay line with its name on it.
- Source and month in small print under every chart.
- On the website, charts are inline SVG with a text alternative that states the finding.
- Social images follow the leo-infographic skill (1080 x 1350). Same palette, same grammar.

## 10. Tests before anything ships

- **Bus test:** could you read it out to a stranger on the bus and have them understand it first time?
- **One-look test:** cover everything but the headline sentence and the chart. Does it still make sense?
- **Phone test:** at 360px wide, is the answer visible without hunting, and is every control easy to tap?
- **Wow test (Job B only):** does it make a complicated thing feel obvious? If it only looks nice, it fails.
- **Grey test:** view it in greyscale. Is anything now unreadable or ambiguous?
- **Then the data check:** nothing publishes without passing wait-watcher-data-check.

## 11. Don't

- Don't look like the NHS, a government department or a comparison-site advert.
- Don't lead with a number nobody can interpret.
- Don't use more than one accent per view.
- Don't add icons, emoji, stock photos, badges, carousels or pop-ups.
- Don't ask for anything personal unless the answer needs it.
- Don't make it feel alarming. Calm and factual, even when the figures are bad.

---

## Open decisions for Paul

1. **Independence rule.** An earlier version of the site (in the GitHub repo, October) had a firm rule: "Not NHS (no NHS blue, no lozenges) and not a deals site (no badges, bursts)". This draft keeps that rule and borrows only behaviours from the NHS app and Compare the Market. Confirm you're happy with that.
2. **"Maureen" north star.** The October code opened with: "When Maureen opens Wait Watcher she should feel reassured, and armed with reliable information, communicated to her in a kind and simple manner." Keep it as the persona line in section 2, or retire it?
3. **Fraunces.** Currently wordmark and big figures only. Using it for report headlines too would push the "publication" feel (The Times, The Guardian). Recommendation: try it on the next monthly report headline only, and judge it there.
4. **Dark mode.** The October site had one; the live site doesn't appear to. Recommendation: leave it out until someone asks.
