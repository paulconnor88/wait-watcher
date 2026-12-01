# Pre-launch review - "what stops someone using this?"

A brief for Claude Code to run on a page once it is built and before Paul posts about it. First use: the scan waiting-times page.

**The question this review answers:** can someone about to be referred for a scan, or already waiting for one, find out where they could get it quicker, understand the answer, and tell us whether it helped?

It is not a code review and not a data check. The data check (wait-watcher-data-check) runs separately and still gates publication.

## How to run it

1. Read `docs/DESIGN.md` and `docs/VOICE.md` first.
2. Open the built page at 360px wide (phone) and at desktop width. Look at it; don't only read the code.
3. Walk through it three times as three different people:
   - **Not yet referred** - GP has mentioned a scan, wants to know what to expect.
   - **On the list** - has been waiting a few weeks, wants to know if somewhere else is quicker.
   - **Helping someone else** - looking on behalf of a parent, doesn't know the scan type.
4. For each walk-through, note the first moment you would hesitate, misread something, or give up.
5. Check the page against the list below.
6. Report back in the format at the bottom. Do not fix anything yet.

## What to check

**Getting to the answer**
- Is the page title the question the person has?
- How many things must they do before they see an answer? (Target: one input, one tap.)
- Is there something useful on screen before they enter anything?
- If they don't know their scan type, can they still get somewhere?
- What happens with a wrong postcode, a Scottish, Welsh or Northern Irish postcode, or an area with no data? Is the message kind and clear?

**Understanding the answer**
- Is the answer a plain sentence first, with the number second?
- Does every figure show its month, source and what it measures?
- Is the denominator kept (who is being counted)?
- Is the ranked list like for like, and is it obvious what it is sorted by?
- Is it clear these are typical waits for groups, not a prediction for this person?
- Is there a "what this doesn't tell you"?
- Could any wording be read as medical advice or as a recommendation to go private? Flag it.

**Knowing what to do next**
- Is there a plain next step (for example, what to ask the GP or hospital)?
- If private options are mentioned, is it clear this is a question we are asking, not something we are selling?

**Telling us if it helped**
- Is the feedback form visible without scrolling past the footer?
- Does it ask where they are in the process?
- How many fields? (Fewer is better. Anything optional should say so.)
- Is it clear what happens to what they type, and is anything personal being collected that the page doesn't need?

**Trust and freshness**
- Does the page say which month the data is from and when the next release is due - and is that statement still true today?
- Is it clear who runs the site and that it is independent of the NHS?
- Are sources and the licence named?

**Usability basics**
- Tap targets at least 48px, visible focus, labels on every field, works with keyboard only.
- Text contrast meets 4.5:1. Clay (`#D85A30`) is not used for text.
- Nothing relies on colour alone.
- Page loads and works on a slow connection; nothing essential depends on a third-party script.

## Report format

Lead with one sentence: **the single biggest thing stopping someone using this page.**

Then the five biggest fixes, in priority order. For each:

| | |
|---|---|
| **What's wrong** | One plain sentence |
| **Who it stops** | Which of the three people, and at what moment |
| **Fix** | The smallest change that solves it |
| **Effort** | Small / medium / large |
| **Who does it** | Paul, Claude Code, or Claude in chat |

Then a short list of anything that touches accuracy (stale dates, missing denominators, unclear definitions). These go to the data check and are fixed before launch regardless of priority.

Stop at five. If there are more, say how many and offer the rest only if Paul asks.
