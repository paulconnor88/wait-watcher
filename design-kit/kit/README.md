# The Wait Watcher kit

You don't need any of this to make a chart with Claude: the leo-infographic skill already contains the fonts
and the drawing code. The kit is here so the files are in one place, for designers, for other tools, or for
checking that something matches the house style.

What's here:
- **fonts/**: Figtree Regular and Bold, the only two weights we use, with their licence (OFL.txt). You can
  install them on your computer by double-clicking each file. The licence lets you use them freely.
- **tokens.json**: every colour (with its hex code and what it's for), the type sizes and the page spacing.
  It's a plain text file you can open in any text editor.
- **slides.py**: the code that draws Wait Watcher pictures. Claude runs it for you inside the
  leo-infographic skill, so you never need to open it. If you do have Python with matplotlib, `python slides.py --demo`
  draws one of each basic picture into a folder called out. The demo's figures come from an older round and
  aren't current: never publish them.
- **wordmark-on-paper.png, wordmark-transparent.png**: "wait watcher." for documents and slides.
- **logo-square.png**: a square version for profile pictures.
- **The closing slide**: every carousel ends with it. slides.py draws it with `follow_cta()`, and
  examples/follow-cta.png shows it.
- **examples/**: the slides we've published or approved so far, named by picture type, so you can see what
  each one looks like in real use. Files starting "sample-" were drawn as examples for this kit and haven't been
  published. Slides made before 23 October 2026 predate some of the newer rules in the design system (for
  example, the research and scan slides say "people waiting" rather than "waits").

Every picture is drawn by code from checked data. Never use an AI image tool to draw a Wait Watcher chart:
image models invent numbers, labels and map shapes.
