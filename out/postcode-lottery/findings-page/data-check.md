# Data check: "The postcode lottery: full findings, August 2026" (draft page, 2 November 2026)

Scope: every figure on the page, the notes that appear automatically, the map and the downloads. Built by `build.py` from checked outputs only; checked by `check.py`.

| Step | Result | Note |
|---|---|---|
| 1 Sources | pass | Area values: `facts.json` only (the postcode lottery rerun, which passed the data check on 31 October). England row: the flow view's England table (its all-department totals reconcile 150 of 150 with NHS England) and the postcode lottery's admitted band counts. Map: ONS ICB boundaries (April 2026), OGL. |
| 2 Code | pass | `build.py` copies the area values and stops if any differs from `facts.json`. Nothing is typed by hand. |
| 3 Reconcile | pass | `kitchen/reconcile.py`: 2,864 of 2,864 exact (re-run 1 November; the RTT files are unchanged since). The page says so in "How we did it". |
| 4 Two ways | pass | `check.py`: (1) all **1,736** area values in the built page equal `facts.json`; (2) the England row (share under 18 weeks August 2026 and 2025, share over a year), recounted from the raw files with the csv module: 18 departments × 3 measures, **0 differences**; (3) the England typical treated wait, recounted the same way: 18 departments, **0 differences**. |
| 5 Definitions | pass | All four measures are defined on the page in plain words, with the period. Waits, not people, is stated. |
| 6 Kitchen's flags | pass | Small numbers and missing-data areas show "too few to report", never a value; they're unranked and grey on the map. Frimley areas are "too few to report" for August 2025. |
| 7 Claims and voice | pass | See the notes below. No causes; "The figures show where the gaps are, not why." appears on every view and in the method. No em dashes or exclamation marks. Areas named as facts. |
| 8 Licence | pass | NHS England and ONS attribution (OGL v3.0), with the OS copyright line, in "Sources" and the footer. "Independent. Not affiliated with or endorsed by the NHS." in the footer. |
| 9 Human eyes | to do | Paul, Macarena, Leo. |
| 10 Show your working | pass | Definitions, exclusions, checks and sources on the page; both CSVs carry the source and say blank = too few to report. |

## What the page adds beyond facts.json (for review)

1. **England row per department.** Not in `facts.json`; built from the same raw files on NHS England's own basis, and recounted independently (step 4).
2. **The "few people treated" note.** Rule: an area's people treated with an operation or procedure (June to August) per 100 waits (August) is under half the middle area's rate for that department. It marks the typical-wait cell with † and adds a note. Areas flagged:
   - Gynaecology: Birmingham and Solihull (3.2), Leicestershire (3.6); middle area 8.6
   - Mouth and jaw: Leicestershire (4.9)
   - Ear, nose and throat: Birmingham and Solihull, Coventry and Warwickshire
   - Plastic surgery: North East London, West and North London
   - Stomach and bowel: six areas; Skin: six areas; Heart: Greater Manchester

   Stomach and bowel, and skin, are mostly clinic work, so their low admitted rates are expected; the note still reads correctly there. Paul chose to keep it on every department (2 November).
3. **Neighbours:** the 82 pairs from the ONS boundaries (shared points), as used in the findings.
4. **Frimley:** it existed in August 2025 and has a year-ago value in 13 departments, but it isn't one of today's 36 areas, so it isn't shown. The three areas that took it in show "too few to report" for August 2025.

## Display rules

- Shares under 0.05% show as "under 0.1%" (Bristol mouth and jaw: 2 of 5,581 waits).
- Map labels are placed by code: the best area, the worst area and your chosen area, nudged apart so they never overlap.
- The page has `noindex` and a "Draft: not for sharing" badge, and robots.txt blocks crawlers on the draft deploy.

**Verdict: PASS for review.** Every figure is traceable and recounted. Not for sharing until Paul approves and Macarena and Leo have read it. Decided by Paul (2 November): the "few people treated" note stays on every department.
