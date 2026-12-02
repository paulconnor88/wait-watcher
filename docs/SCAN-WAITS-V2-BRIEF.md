# Scan waits v2 - build brief for Claude Code

Written by Claude in chat for Paul, 2 December 2026. Paul has approved the direction from a mock-up; he has NOT yet signed off the numbers marked DECISION below.

Mock-ups (layout and wording reference only - they are design-canvas files, not production code):
- `design-kit/scan-waits-v2/mock-start.html` - the start screen
- `design-kit/scan-waits-v2/mock-results.html` - the results screen

Read `CLAUDE.md`, `docs/DESIGN.md`, `docs/VOICE.md` and `docs/PRE-LAUNCH-REVIEW.md` first. Work on a new branch off the scan-waits branch. Do not merge and do not deploy with `--prod`.

## What the page is for

Someone on, or about to join, a scan waiting list wants to know at a glance: how does my local trust compare, and is anywhere near me better? Words lead. Numbers and method sit underneath, collapsed. "Don't make me think."

## Hard rules

1. Do not change any existing calculation in `kitchen/scan_waits.py` or the data files. Every figure shown must be one the page already has.
2. The gates in `web/scan_pages.py` stay: `CLINICAL_COPY_APPROVED`, `CLINICAL_AUTHOR`, `THRESHOLDS_DECIDED`, `launch_blockers()`. The "Draft - awaiting clinical review" label stays until Paul sets `CLINICAL_COPY_APPROVED`. Do not remove or bypass it.
3. The page stays `noindex` and unlinked.
4. Never lose the denominator, the month or the source. Every verdict has the exact figure under it.
5. Keep the existing small-numbers rules (`RANK_MIN`, minimum waiting) exactly as they are.
6. Update `tests/test_scan_pages.py` for the new wording and add tests for every new rule below. All tests pass before you report back.

## Start screen

One screen, three questions, one button (see mock-start.html):
1. Where are you? - postcode. Helper: "Your postcode. We look it up and don't keep it." Keep the existing "Already referred? Choose your NHS trust by name" route.
2. Which scan? - MRI, CT, Ultrasound (not pregnancy scans) as radio buttons. Keep "Not sure which scan? See what each one is".
3. What best describes you? (optional) - I'm waiting for a scan / I'm about to be referred / I'm looking for someone else / Just interested. This moves here from the feedback form; remove it from the feedback form so nobody is asked twice. Log it through the existing event log in the same anonymous way.

The England-wide figures still show before a search, so the page is never empty.

## Results screen (see mock-results.html, top to bottom)

1. **Your search, tap to change** - chips for scan, postcode, situation and local trust. Changing any chip re-runs the results in place without going back to the start.
2. **Lead card**
   - Label: "{scan} near {outward code}".
   - Sentence 1: "Your local trust, {name}, is {rating vs England}."
   - Sentence 2 (green), only if a rated place nearby is better than the local trust by at least `FEWER_GAP`: "{best place}, {distance} away, is {its rating}." If none: "Nowhere near you is clearly better."
   - Verify box: "We picked {name} because it is where most people from {outward code} wait for {scan}. Is that where you've been referred?" Buttons "Yes, that's it" / "No, choose my trust". Choosing a trust changes the lead and the chart only. Uses the existing "where people from your area most often wait" rule.
   - Chart: three labelled horizontal bars from zero - best near you, your local trust, England average - "Out of every 100 people waiting for {scan}, how many had waited 6 weeks or more". Inline SVG or plain divs, with a text alternative. Month and source under it.
   - Collapsed "What is this based on?" with the exact percentages and denominators.
3. **Places near {outward code}, best first** - same providers and order as today (share waiting 6+ weeks, lowest first). Each row: name, distance, rating word, five-step strip, then "N in 100 had waited 6 weeks or more (x.x%)". No per-row bar with an England mark. "Show more" as today.
4. Collapsed "How the ratings are worked out".
5. Collapsed "Specialist hospitals nearby, not rated above" (see DECISION 2).
6. **What you can do** - directly under the list. Existing three questions and copy-a-summary button, existing draft label / byline logic. Eyebrow plays back the situation ("Because you're waiting for a scan"). Wording per situation is NOT written yet - use the same three questions for all until Macarena supplies variants; hide the block for "Just interested".
7. Feedback - Yes / No, then the private-scan question as today.
8. Collapsed: "What this doesn't tell you", "Sources and dates" (all existing notes and caveats move here, none are deleted).

## DECISIONS - Paul must confirm; build them as named constants

1. **Ratings, each place against the England average for that scan.**
   - About the same: gap under `SAME_GAP` (existing, 2 in 100).
   - Slightly better / slightly worse: gap from `SAME_GAP` up to `MUCH_GAP`.
   - Much better / much worse: gap of `MUCH_GAP` or more. `MUCH_GAP = 10.0` is new and is Claude's guess.
   - The mock-up text says "within 1 in 100" for about the same - that was a placeholder; use `SAME_GAP`.
   - Keep `THRESHOLDS_DECIDED` as the gate and add `MUCH_GAP` to its launch-blocker message.
2. **Specialist trusts** are taken out of the ranking and out of any "better place" sentence, and listed separately. There is no flag for this in the data. Propose a hand-kept list in one constant (children's, eye, cancer, orthopaedic, heart and chest, women's, neurological trusts), print it for Paul to approve, and gate it with a launch blocker until he does. The sentence "You would normally only have a scan there if you are already under their care" is a draft for Macarena.
3. **Rounding in "N in 100"**: nearest whole number, exact percentage beside it (0.9% reads "1 in 100", under 0.5% reads "0 in 100"). This replaces "Fewer than 1 in 100". Display only.
4. **Counting "Yes, that's it" taps** in the event log - new tracking, off unless Paul says yes.

## How Paul tests it

1. `python3 web/build.py` (see CLAUDE.md for the Python path), run the tests.
2. Draft deploy from `web/`, no `--prod`: `netlify deploy --site b881c5d3-beef-4886-85ce-bd44ef20006a --dir dist --functions netlify/functions`. Give Paul the draft URL.
3. Report back in the PRE-LAUNCH-REVIEW format, with the launch blockers the build prints, and a list of anything you could not do as specified.
4. Paul runs wait-watcher-data-check with Claude in chat on the draft URL before deciding on `--prod`.
