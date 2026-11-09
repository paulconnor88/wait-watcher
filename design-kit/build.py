"""Build the Wait Watcher design kit (for people making their own Wait Watcher pictures).

Run from the project folder:
    PYTHONPATH=skills/leo-infographic/scripts .venv-slides/bin/python design-kit/build.py

Builds design-kit/:
  design-system.pdf         docs/design-system.md, typeset with its example images
  how-to-make-a-chart.md    the one-page guide (uploaded to Drive as a Google Doc)
  skills/                   the three skills as .skill files, and how to add one
  kit/fonts/                Figtree Regular and Bold, with the OFL licence (OFL.txt, fetched separately)
  kit/tokens.json           colours, type sizes and spacing
  kit/slides.py, README.md  the drawing code and a plain-English readme
  kit/wordmark-*.png, logo-square.png
  kit/examples/             approved slides, named by picture type, and three samples drawn by this script
Everything is drawn by code (matplotlib). No image model.
"""
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
KIT_DIR = PROJECT / "design-kit"
KIT = KIT_DIR / "kit"
SKILLS_SRC = PROJECT / "skills"
sys.path.insert(0, str(SKILLS_SRC / "leo-infographic" / "scripts"))
import slides as S  # noqa: E402
from slides import plt  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402
from matplotlib.textpath import TextPath  # noqa: E402
import matplotlib.image as mpimg  # noqa: E402

# Approved slides so far, named by picture type ("<type> - <topic>.png").
APPROVED = {
    "out/scans/1-sheffield-ultrasound.png": "100-people - sheffield-ultrasound",
    "out/scans/2-london-mri.png": "two-bars - london-mri",
    "out/scans/3-midlands-mri.png": "then-and-now-pairs - midlands-mri",
    "out/research/1-essex.png": "two-bars - essex-trials",
    "out/research/2-lungs-and-bones.png": "two-bars - lungs-and-bones-trials",
    "out/research/3-research-and-waits.png": "two-bars-against-aim - research-and-waits",
    "out/linkedin-2026-08-v2/slides/1-england.png": "line-over-time - england-18-weeks",
    "out/linkedin-2026-08-v2/slides/2-season.png": "same-months-several-years - year-long-waits",
    "out/linkedin-2026-08-v2/slides/3-places.png": "area-map - 18-weeks-by-area",
    "out/linkedin-2026-08-v2/slides/4-treatments.png": "then-and-now-pairs - departments",
    "out/ambulance-2026-v2/slides/1A-slowest-bars.png": "ranked-bars - ambulance-slowest",
    "out/ambulance-2026-v2/slides/2A-fastest-bars.png": "ranked-bars - ambulance-fastest",
    "out/ambulance-2026-v2/slides/3A-improved-bars.png": "ranked-change-bars - ambulance-improved",
    "out/ambulance-2026-v2/slides/4A-worse-bars.png": "ranked-change-bars - ambulance-worse",
    "out/ambulance-2026-v2/slides/1B-slowest-map.png": "area-map - ambulance-slowest",
    "out/ambulance-2026-v2/slides/2B-fastest-map.png": "area-map - ambulance-fastest",
    "out/ambulance-2026-v2/slides/3B-improved-map.png": "area-map - ambulance-improved",
    "out/ambulance-2026-v2/slides/4B-worse-map.png": "area-map - ambulance-worse",
}
SAMPLE_NOTE = "Sample drawn with the design kit, not yet published."


# ---------------------------------------------------------------------------
# kit/: fonts, tokens, code, wordmark
# ---------------------------------------------------------------------------

def kit_files():
    (KIT / "fonts").mkdir(parents=True, exist_ok=True)
    for f in (SKILLS_SRC / "leo-infographic" / "assets" / "fonts").glob("*.ttf"):
        shutil.copy(f, KIT / "fonts" / f.name)
    if not (KIT / "fonts" / "OFL.txt").exists():
        raise SystemExit("kit/fonts/OFL.txt is missing: fetch it from https://github.com/google/fonts/tree/main/ofl/figtree")
    tokens = {
        "_about": "Wait Watcher design tokens. Sizes are in points at 100 pixels per inch on a 1080 x 1350 pixel page.",
        "colours": {
            "paper": {"hex": S.PAPER, "use": "background, always"},
            "ink": {"hex": S.INK, "use": "headlines and main text"},
            "ink_2": {"hex": S.INK2, "use": "subtitles and secondary text"},
            "ink_3": {"hex": S.INK3, "use": "footers, axis labels, small notes"},
            "line": {"hex": S.LINE, "use": "hairlines, empty bars, unfilled people"},
            "green": {"hex": S.GREEN, "use": "the good, 'you', the fastest, improvement"},
            "clay": {"hex": S.CLAY, "use": "the single accent: the worst, the target line, the thing to act on (at most twice per slide)"},
            "grey": {"hex": S.GREY, "use": "everyone else"},
            "other_area": {"hex": "#D3D0C6", "use": "maps: areas not highlighted"},
            "not_compared": {"hex": "#EAE6DC", "use": "maps: areas not compared (e.g. Scotland, Wales, Northern Ireland)"},
        },
        "type": {
            "font": "Figtree", "weights": [400, 700],
            "headline": {"size": [44, 56], "weight": 700, "colour": "ink"},
            "big_number": {"size": [110, 150], "weight": 700, "colour": "clay or green"},
            "subtitle_and_body": {"size": [20, 34], "weight": 400, "colour": "ink_2"},
            "labels": {"size": [17, 24], "weight": "400, or 700 when highlighted"},
            "footer": {"size": 15, "weight": 400, "colour": "ink_3"},
            "wordmark": {"size": 26, "weight": 700, "colour": "ink, full stop in clay"},
        },
        "page": {"width": S.W, "height": S.H, "margin_left_right": S.MARGIN, "headline_top": 100,
                 "footer_last_line_bottom": 1272, "footer_line_height": 24, "wordmark_top": 1290,
                 "line_spacing": {"headline": 1.15, "body": 1.25}, "gap_after_headline": 40},
        "rules": ["One picture per slide", "Clay at most twice per slide", "No gradients, shadows, icons, emoji or stock images",
                  "Every word, number, label and boundary drawn by code from checked data; no image models"],
    }
    (KIT / "tokens.json").write_text(json.dumps(tokens, indent=2) + "\n")
    shutil.copy(SKILLS_SRC / "leo-infographic" / "scripts" / "slides.py", KIT / "slides.py")

    # Wordmark on paper, wordmark on transparent, and a square logo for profile pictures.
    for name, bg in (("wordmark-on-paper", S.PAPER), ("wordmark-transparent", None)):
        fig = plt.figure(figsize=(6.0, 1.4), dpi=200)
        fig.patch.set_facecolor(bg or "none")
        fig.patch.set_alpha(1 if bg else 0)
        ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off"); ax.set_xlim(0, 600); ax.set_ylim(140, 0)
        t = ax.text(30, 70, "wait watcher", fontproperties=S.B, fontsize=60, color=S.INK, va="center")
        fig.canvas.draw()
        bb = t.get_window_extent().transformed(ax.transData.inverted())
        ax.text(bb.x1 + 2, 70, ".", fontproperties=S.B, fontsize=60, color=S.CLAY, va="center")
        fig.savefig(KIT / f"{name}.png", transparent=bg is None, facecolor=bg or "none")
        plt.close(fig)
    fig = plt.figure(figsize=(5.12, 5.12), dpi=200)
    fig.patch.set_facecolor(S.PAPER)
    ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off"); ax.set_xlim(0, 512); ax.set_ylim(512, 0)
    ax.text(70, 210, "wait", fontproperties=S.B, fontsize=78, color=S.INK, va="center")
    t = ax.text(70, 320, "watcher", fontproperties=S.B, fontsize=78, color=S.INK, va="center")
    fig.canvas.draw()
    bb = t.get_window_extent().transformed(ax.transData.inverted())
    ax.text(bb.x1 + 2, 320, ".", fontproperties=S.B, fontsize=78, color=S.CLAY, va="center")
    fig.savefig(KIT / "logo-square.png", facecolor=S.PAPER)
    plt.close(fig)

    (KIT / "README.md").write_text(KIT_README)


KIT_README = """# The Wait Watcher kit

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
"""


# ---------------------------------------------------------------------------
# kit/examples/: approved slides and three samples
# ---------------------------------------------------------------------------

def layout_check(fig, ax, name):
    import importlib.util
    spec = importlib.util.spec_from_file_location("draw_v1", PROJECT / "out/linkedin-2026-08/draw.py")
    v1 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(v1)
    v1.check(fig, ax, name)
    for p in v1.PROBLEMS:
        print("  layout:", p)
    return not v1.PROBLEMS


def examples():
    out = KIT / "examples"
    out.mkdir(parents=True, exist_ok=True)
    for src, name in APPROVED.items():
        shutil.copy(PROJECT / src, out / f"{name}.png")
    v2 = json.loads((PROJECT / "out/linkedin-2026-08-v2/facts.json").read_text())
    eng = {t["month"]: t for t in v2["2_england_24_months"]}

    def sample_footer(ax, s):
        lines = __import__("textwrap").wrap(SAMPLE_NOTE + " " + s, 92)
        top = 1272 - 24 * len(lines)
        ax.plot([S.MARGIN, S.W - S.MARGIN], [top - 22, top - 22], color=S.LINE, lw=1)
        for i, line in enumerate(lines):
            S.text(ax, S.MARGIN, top + i * 24, line, 15, color=S.INK3)
        S.text(ax, S.MARGIN, 1290, "wait watcher", 26, bold=True)
        ax.text(302, 1290, ".", fontproperties=S.B, fontsize=26, color=S.CLAY, va="top")

    # Big number: England's waits of over a year, August 2026 (commissioner basis, reconciled).
    over_52 = eng["2026-08"]["over_52"]
    fig, ax = S.canvas()
    S.text(ax, S.MARGIN, 150, "About", 44, bold=True, color=S.CLAY)
    S.text(ax, S.MARGIN, 220, f"{round(over_52, -4):,}", 150, bold=True, color=S.CLAY)
    S.text(ax, S.MARGIN, 470, "waits for hospital treatment in\nEngland had lasted more than a\nyear in August 2026.", 44,
           bold=True, linespacing=1.15)
    S.text(ax, S.MARGIN, 720, "That's about 80,000 fewer than a year earlier.", 28, color=S.INK2)
    sample_footer(ax, f"Waits of over 52 weeks for hospital treatment, England, August 2026: {over_52:,}. "
                      "Source: NHS England referral to treatment statistics.")
    layout_check(fig, ax, "sample-big-number - year-long-waits")
    S.save(fig, out / "sample-big-number - year-long-waits.png")

    # Dot strip: every local NHS area with complete figures, August 2026.
    areas = v2["4_areas_ranked_by_now"]
    vals = [a["pct_now"] for a in areas]
    fig, ax = S.canvas()
    S.text(ax, S.MARGIN, 100, "Across England's local NHS\nareas, between 56 and 72 in\nevery 100 waits are under\n18 weeks.", 46,
           bold=True, linespacing=1.15)
    S.dot_strip(ax, vals, 50, 80, "out of every 100 waits, how many are under 18 weeks. Each dot is one area.", y=760,
                best="max", labels=False)
    best, worst = areas[0], areas[-1]
    sx = lambda v: 110 + (v - 50) / 30 * 860
    # Names well above the dots, with a thin line down to each one.
    best_name = best["name"].replace(" and North", "\nand North") if len(best["name"]) > 18 else best["name"]
    S.text(ax, sx(best["pct_now"]) + 40, 410, f"{best_name}\n{round(best['pct_now'])} in 100", 22, bold=True,
           color=S.GREEN, ha="right", linespacing=1.15)
    ax.plot([sx(best["pct_now"])] * 2, [515, 745], color=S.GREEN, lw=1.2)
    S.text(ax, sx(worst["pct_now"]) - 40, 440, f"{worst['name']}\n{round(worst['pct_now'])} in 100", 22, bold=True,
           color=S.CLAY, linespacing=1.15)
    ax.plot([sx(worst["pct_now"])] * 2, [510, 745], color=S.CLAY, lw=1.2)
    S.text(ax, S.MARGIN, 960, "The NHS aim is 92 in every 100.", 28, color=S.INK2)
    sample_footer(ax, f"Share of waits under 18 weeks so far, August 2026, {len(areas)} of England's 36 local NHS areas "
                      f"({len(v2['4_areas_no_data'])} with missing hospital figures left out). Areas are by where patients live. "
                      "Source: NHS England referral to treatment statistics.")
    layout_check(fig, ax, "sample-dot-strip - areas-18-weeks")
    S.save(fig, out / "sample-dot-strip - areas-18-weeks.png")

    # Ladder: England, September 2024, August 2026 and the aim.
    then, now = eng["2024-09"]["pct_18"], eng["2026-08"]["pct_18"]
    fig, ax = S.canvas()
    S.text(ax, S.MARGIN, 100, f"Waits under 18 weeks: {round(then)} in\n100 two years ago, {round(now)} now.\nThe NHS aim is 92.",
           50, bold=True, linespacing=1.15)
    S.ladder(ax, 460, [("September 2024", "two years ago", round(then), S.INK2, False),
                       ("August 2026", "now", round(now), S.GREEN, False),
                       ("The NHS aim", "92 in every 100", 92, S.CLAY, True)])
    sample_footer(ax, "Share of waits under 18 weeks so far, England, September 2024 and August 2026, out of every 100. "
                      "Source: NHS England referral to treatment statistics.")
    layout_check(fig, ax, "sample-ladder - 18-weeks")
    S.save(fig, out / "sample-ladder - 18-weeks.png")

    # The closing slide, last in every carousel.
    fig, ax = S.follow_cta()
    layout_check(fig, ax, "follow-cta")
    S.save(fig, out / "follow-cta.png")


# ---------------------------------------------------------------------------
# skills/: .skill packages
# ---------------------------------------------------------------------------

def skills():
    out = KIT_DIR / "skills"
    out.mkdir(parents=True, exist_ok=True)
    for name in ("leo-analyst", "leo-infographic", "wait-watcher-data-check"):
        with zipfile.ZipFile(out / f"{name}.skill", "w", zipfile.ZIP_DEFLATED) as z:
            for f in sorted((SKILLS_SRC / name).rglob("*")):
                if f.is_file() and f.name != ".DS_Store" and "__pycache__" not in f.parts:
                    z.write(f, f"{name}/{f.relative_to(SKILLS_SRC / name)}")
            z.write(PROJECT / "docs/VOICE.md", f"{name}/references/VOICE.md")   # the voice guide travels with each skill
    (out / "how-to-add-a-skill.md").write_text(HOW_TO_ADD_SKILL)


HOW_TO_ADD_SKILL = """# How to add a skill to Claude

A skill is a set of instructions Claude follows for a particular job. Each .skill file here is one skill:

- **leo-analyst** finds the story in a data file.
- **leo-infographic** draws it as a Wait Watcher slide. It contains the fonts and drawing code.
- **wait-watcher-data-check** checks the numbers and the wording before anything is published.

To add them (claude.ai, on a computer):

1. Download the three .skill files to your computer. Don't unzip them.
2. In Claude, open Settings and find the Skills section (under Capabilities). Menu names can change slightly
   between versions; if you can't see it, search Claude's help for "skills".
3. Make sure code execution and file creation is switched on. The skills need it to draw slides.
4. Choose "Upload skill" and pick one .skill file. Repeat for the other two.
5. Check all three are switched on in the list.

That's it. Claude uses a skill when your request matches what it's for, or when you name it ("use
leo-infographic"). If we update a skill, delete the old one and upload the new file.
"""


# ---------------------------------------------------------------------------
# how-to-make-a-chart (one page)
# ---------------------------------------------------------------------------

HOW_TO = """# How to make a Wait Watcher chart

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
"""


# ---------------------------------------------------------------------------
# design-system.pdf: docs/design-system.md, typeset by code
# ---------------------------------------------------------------------------

PW, PH, PM = 827, 1169, 70          # A4 at 100 px per inch; margin
IMG_W, GUTTER = 250, 22             # picture-type images sit on the left, their text beside them
PT = 100 / 72                       # pixels per point
_measure = {}


def width(word, prop, size):
    """Width of a word in pixels, as the renderer will actually draw it."""
    key = (word, prop is S.B, size)
    if key not in _measure:
        fig = plt.figure(figsize=(1, 1), dpi=100)
        renderer = fig.canvas.get_renderer()
        p = prop.copy(); p.set_size(size)
        _measure[key] = renderer.get_text_width_height_descent(word, p, ismath=False)[0]
        plt.close(fig)
    return _measure[key]


class Doc:
    def __init__(self, path):
        self.pdf = PdfPages(path)
        self.page_no = 0
        self.side = None                # (left x, bottom y) while text flows beside an image
        self.last_image = None          # (x, top, bottom) of an image just placed
        self.new_page()

    def new_page(self):
        if self.page_no:
            self.finish_page()
        self.page_no += 1
        self.fig = plt.figure(figsize=(PW / 100, PH / 100), dpi=100)
        self.fig.patch.set_facecolor(S.PAPER)
        self.ax = self.fig.add_axes([0, 0, 1, 1]); self.ax.axis("off")
        self.ax.set_xlim(0, PW); self.ax.set_ylim(PH, 0)
        self.y = PM
        self.side, self.last_image = None, None

    def finish_page(self):
        ax = self.ax
        ax.plot([PM, PW - PM], [PH - 62, PH - 62], color=S.LINE, lw=0.8)
        ax.text(PM, PH - 50, "wait watcher", fontproperties=S.B, fontsize=11, color=S.INK, va="top")
        ax.text(PM + width("wait watcher", S.B, 11) + 1, PH - 50, ".", fontproperties=S.B, fontsize=11, color=S.CLAY, va="top")
        ax.text(PW - PM, PH - 50, f"Design system  |  page {self.page_no}", fontproperties=S.R, fontsize=9,
                color=S.INK3, va="top", ha="right")
        self.pdf.savefig(self.fig, facecolor=S.PAPER)
        plt.close(self.fig)

    def left(self):
        if self.side and self.y < self.side[1]:
            return self.side[0]
        self.side = None
        return PM

    def end_side(self, gap=10):
        if self.side:
            self.y = max(self.y, self.side[1]) + gap
            self.side = None
        self.last_image = None

    def need(self, h):
        if self.y + h > PH - 80:
            self.new_page()

    def runs(self, text):
        """'Plain **bold** plain' -> [(word, bold)]."""
        out = []
        for i, part in enumerate(re.split(r"\*\*", text)):
            out += [(w, i % 2 == 1) for w in part.split()]
        return out

    def lines(self, text, size, avail):
        space = width("a a", S.R, size) - width("aa", S.R, size)
        line, lines, cur = [], [], 0
        for w, b in self.runs(text):
            ww = width(w, S.B if b else S.R, size)
            if line and cur + space + ww > avail:
                lines.append(line); line, cur = [], 0
            line.append((w, b, ww)); cur += (space if len(line) > 1 else 0) + ww
        return lines + ([line] if line else []), space

    def para(self, text, size=10.5, color=S.INK, x=None, right=PW - PM, gap=8, lead=1.45):
        x = self.left() if x is None else x
        lines, space = self.lines(text, size, right - x)
        h = size * PT * lead
        for ln in lines:
            self.need(h)
            cx = x
            for w, b, ww in ln:
                self.ax.text(cx, self.y + size * PT * 0.95, w, fontproperties=S.B if b else S.R, fontsize=size, color=color,
                             va="baseline")      # every word on one baseline, whatever its letters
                cx += ww + space
            self.y += h
        self.y += gap

    def heading(self, text, level, keep_with=0):
        self.end_side()
        size = {1: 26, 2: 17, 3: 13}[level]
        before = {1: 0, 2: 18, 3: 14}[level]
        self.need(before + size * PT * 1.3 + max(60, keep_with))
        self.y += before
        self.para(text, size=size, x=PM, gap=6 if level > 1 else 12, lead=1.25)
        if level == 2:
            self.ax.plot([PM, PM + 40], [self.y - 2, self.y - 2], color=S.CLAY, lw=2)
            self.y += 8

    def bullet(self, text, indent=0, marker="•"):
        x = self.left() + 14 + indent
        self.need(22)
        self.ax.text(x - 12, self.y + 10.5 * PT * 0.95, marker, fontproperties=S.R, fontsize=10.5, color=S.INK2, va="baseline")
        self.para(text, x=x + 4, gap=3)

    def table(self, rows):
        self.end_side()
        header, body = rows[0], rows[1:]
        n = len(header)
        lens = [max(len(re.sub(r"\*\*", "", r[i])) for r in rows) for i in range(n)]
        widths = [max(70, l) for l in lens]
        cols = [(PW - 2 * PM) * w / sum(widths) for w in widths]
        size = 9.5
        for r, cells in enumerate([header] + body):
            h = max(len(self.lines(c, size, cols[i] - 12)[0]) * size * PT * 1.35 for i, c in enumerate(cells)) + 10
            self.need(h)
            if r == 0:
                self.ax.add_patch(plt.Rectangle((PM, self.y - 4), PW - 2 * PM, h, color=S.LINE, zorder=0))
            x, y0 = PM, self.y
            for i, c in enumerate(cells):
                tx = x + 6
                if re.fullmatch(r"#[0-9A-Fa-f]{6}", c.strip()):
                    self.ax.add_patch(plt.Rectangle((tx, y0), 14, 14, color=c.strip(), ec=S.INK3, lw=0.4))
                    tx += 20
                self.y = y0
                self.para(("**" + c + "**") if r == 0 else c, size=size, x=tx, right=x + cols[i] - 6, gap=0, lead=1.35)
                x += cols[i]
            self.y = y0 + h
            self.ax.plot([PM, PW - PM], [self.y - 4, self.y - 4], color=S.LINE, lw=0.6)
        self.y += 10

    def image(self, path, caption):
        img = mpimg.imread(path)
        h = IMG_W * img.shape[0] / img.shape[1]
        if self.last_image:                       # a second image straight after the first: beside it
            x, top = PM + IMG_W + GUTTER, self.last_image[1]
            self.side = None
        else:
            self.end_side()
            self.need(h + 24)
            x, top = PM, self.y
        self.ax.imshow(img, extent=(x, x + IMG_W, top + h, top), zorder=2)
        self.ax.add_patch(plt.Rectangle((x, top), IMG_W, h, fill=False, ec=S.LINE, lw=0.8, zorder=3))
        self.ax.set_xlim(0, PW); self.ax.set_ylim(PH, 0)
        self.ax.text(x, top + h + 5, caption, fontproperties=S.R, fontsize=8.5, color=S.INK3, va="top")
        bottom = top + h + 24
        if self.last_image:
            self.y = max(bottom, self.last_image[2]) + 8
            self.last_image = None
        else:
            self.y = top
            self.side = (PM + IMG_W + GUTTER, bottom)
            self.last_image = (x, top, bottom)

    def close(self):
        self.finish_page()
        self.pdf.close()


def typeset(md_path, pdf_path):
    doc = Doc(pdf_path)
    lines = md_path.read_text().splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1; continue
        if line.startswith("#"):
            level = len(line) - len(line.lstrip("#"))
            nxt = next((l for l in lines[i + 1:] if l.strip()), "")
            keep = 0
            if nxt.startswith("!["):
                path = (md_path.parent / re.match(r"!\[(.*)\]\((.*)\)", nxt).group(2)).resolve()
                img = mpimg.imread(path)
                keep = IMG_W * img.shape[0] / img.shape[1] + 24
            doc.heading(line.lstrip("#").strip(), level, keep_with=keep)
        elif line.startswith("!["):
            m = re.match(r"!\[(.*)\]\((.*)\)", line)
            doc.image((md_path.parent / m.group(2)).resolve(), m.group(1))
        elif line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r"-+", c) for c in cells):
                    rows.append(cells)
                i += 1
            doc.table(rows)
            continue
        elif re.match(r"\s*- ", line):
            doc.last_image = None
            indent = (len(line) - len(line.lstrip())) * 7
            doc.bullet(line.strip()[2:], indent=indent)
        elif re.match(r"\d+\. ", line):
            doc.last_image = None
            n, rest = line.split(". ", 1)
            doc.bullet(rest, marker=f"{n}.")
        else:
            doc.para(line.strip())
        i += 1
    doc.close()


if __name__ == "__main__":
    kit_files()
    examples()
    skills()
    (KIT_DIR / "how-to-make-a-chart.md").write_text(HOW_TO)
    typeset(PROJECT / "docs/design-system.md", KIT_DIR / "design-system.pdf")
    for f in sorted(KIT_DIR.rglob("*")):
        if f.is_file() and f.name != "build.py":
            print(f"{f.stat().st_size:>10,}  {f.relative_to(KIT_DIR)}")
