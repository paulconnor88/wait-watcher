# How to make a Wait Watcher chart

One page, for making your own Wait Watcher slide with Claude. No coding needed.

## 1. Add the three skills (once)

Upload leo-analyst, leo-infographic and wait-watcher-data-check to Claude. The steps are in "how-to-add-a-skill" in the skills folder: Settings, Skills, "Upload skill", one file at a time, and make sure code execution is switched on.

## 2. Get a data file from the Lab

1. Go to the Wait Watcher Lab: https://wait-watcher-lab.netlify.app
2. Open Explore (in the menu at the top).
3. Pick the dataset and measure you want, then click "Download CSV". The file is saved to your Downloads folder.

The Lab's figures come straight from the official NHS files. For the main waiting-time datasets, the England totals are checked against the NHS's own every month; the data check will tell you if a dataset needs extra care.

## 3. Upload it to Claude

Start a new chat in Claude, attach the CSV file (the paperclip or the + button), and paste this:

> Use leo-analyst to find the story in this file, then leo-infographic to draw it as one 1080x1350 slide. Run wait-watcher-data-check and tell me the verdict.

If you already know the story you want, add one line, for example: "I'm interested in how my area compares with its neighbours."

## 4. Ask for changes

Just say what you want, in plain words. For example:
- "Make the headline shorter."
- "Use ranked bars instead of the map."
- "Highlight my area in green."
- "Show one decimal place, the top two look the same."
- "Why did you leave Devon out?"

Claude redraws the slide each time. Ask it to show you the numbers behind any picture.

## 5. Before anything goes out as Wait Watcher

- **It must pass the data check.** The verdict has to be PUBLISH, or FIX FIRST with every fix done.
- **It must get a second review by a person:** send it to Paul before posting.
- Never use an AI image tool to draw or "tidy up" a chart. It invents numbers and labels.

The full rules (colours, wording, picture types) are in the design system in this folder.
