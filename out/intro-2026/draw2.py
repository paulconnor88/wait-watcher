"""Wait Watcher intro post, second pass: three graphics drawn in code (matplotlib) from facts.json.

Run from the project folder:
    PYTHONPATH=skills/leo-infographic/scripts .venv-slides/bin/python out/intro-2026/draw2.py
Writes out/intro-2026/slides-v2/1-target-and-now.png/.svg, 2-long-chart.png/.svg, 3-one-in-ten.png/.svg and
numbers.md (every number on a graphic -> its field in facts.json -> the NHS England or ONS figure it must
match). Stops if any number on a graphic differs from the reference figure. No image model; no number is
typed into a graphic by hand.
"""
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
_spec = importlib.util.spec_from_file_location("draw_v1", PROJECT / "out/linkedin-2026-08/draw.py")
v1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(v1)
from slides import canvas, text, plt, _person, follow_cta, wordmark, R, B, PAPER, INK, INK2, INK3, LINE, GREEN, CLAY, GREY, MARGIN, W  # noqa: E402

check, PROBLEMS = v1.check, v1.PROBLEMS
# Paul, 27 October 2026: the images for the first article carry the new name.
BRAND = {"name": "The Waiting Times", "linkedin": "The Waiting Times", "substack": "substack.com/@thewaitingtimes"}
F = json.loads((HERE / "facts.json").read_text())
OUT = HERE / "slides-v2"
RIGHT = W - MARGIN
MIN_PT = 16                       # 16 pt = 22 px at 1080 wide: the smallest text anywhere
PRESS = "NHS England, RTT statistical press notice, August 2026 (8 October 2026)"

# The reference figures from the brief, each with where it was checked. Every number drawn must equal one.
REFERENCE = {
    "pct_under_18": (65.2, PRESS + ": 65.2% of waits up to 18 weeks"),
    "waits_million": (7.4, PRESS + ": 7.4 million pathways, including estimates for missing trusts"),
    "people_million": (6.2, PRESS + ": unique patients around 6.2 million"),
    "standard": (92, "NHS England RTT user guidance: at least 92% (NHS Constitution)"),
    "last_met": ("2016-02", "NHS England press notice, February 2016 (92.1%); RTT Annual Report 2018-19, 1.1.2"),
    "target_2026_27": (70, "NHS England, Medium Term Planning Framework 2026/27 to 2028/29"),
    "target_2029": (92, "NHS England, Reforming elective care for patients: by March 2029"),
    "population": (58834800, "ONS mid-2025 bulletin, Table 1: England 58,834,800 (rounded to 100)"),
}
ROWS = []
FOOTER_NOTES = []


def number(graphic, shown, field, value, ref_key, ok):
    """Record a number on a graphic and stop if it doesn't match the reference."""
    ref, source = REFERENCE[ref_key]
    ROWS.append((graphic, shown, field, value, ref, source, "match" if ok else "DIFFERS"))
    if not ok:
        raise SystemExit(f"{graphic}: '{shown}' ({field} = {value}) doesn't match the reference {ref} ({source})")
    return shown


def wrap(s, width):
    words, lines, line = s.split(), [], ""
    for w in words:
        if len(line) + len(w) + 1 > width and line:
            lines.append(line); line = w
        else:
            line = f"{line} {w}".strip()
    return "\n".join(lines + [line])


def balanced(s, most):
    options = [wrap(s, w) for w in range(16, most + 1)]
    fewest = min(o.count("\n") for o in options)
    return max((o for o in options if o.count("\n") == fewest), key=lambda o: min(len(x) for x in o.split("\n")))


def width(ax, s, size, bold=False):
    """Width in px of a line of text, measured by the renderer."""
    t = ax.text(0, 0, s, fontproperties=B if bold else R, fontsize=size)
    w = t.get_window_extent(ax.figure.canvas.get_renderer()).width
    t.remove()
    return w


def pd_month(m, short=False):
    names = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
             "November", "December"]
    name = names[int(m[5:7]) - 1]
    return f"{name[:3] if short else name} {m[:4]}"


def header(ax, head, sub, size=46):
    head = balanced(head, 30)
    text(ax, MARGIN, 90, head, size, bold=True, linespacing=1.12)
    y = 90 + size * 1.39 * 1.12 * (head.count("\n") + 1) + 26
    sub = balanced(sub, 62)
    text(ax, MARGIN, y, sub, 20, color=INK2, linespacing=1.25)
    return y + 20 * 1.39 * 1.25 * (sub.count("\n") + 1) + 24


def footer(ax, *lines):
    """One line, source only, the same place on every slide: the first wording that fits at 22 px."""
    line = next((l for l in lines if width(ax, l, MIN_PT) <= RIGHT - MARGIN), lines[-1])
    if line != lines[0]:
        FOOTER_NOTES.append(f"footer shortened to fit one line at 22 px: '{line}' (the brief's wording is {width(ax, lines[0], MIN_PT):.0f} px wide; the space is {RIGHT - MARGIN} px)")
    ax.plot([MARGIN, RIGHT], [1210, 1210], color=LINE, lw=1)      # same places as slides.footer(), so the
    text(ax, MARGIN, 1230, line, MIN_PT, color=INK3)                 # closing slide's wordmark doesn't jump
    wordmark(ax, BRAND["name"])


def save(fig, ax, name):
    check(fig, ax, name)
    sizes = [t.get_fontsize() for t in ax.texts]
    if min(sizes) < MIN_PT:
        PROBLEMS.append(f"{name}: text at {min(sizes)} pt is under {MIN_PT} pt (22 px)")
    fig.savefig(OUT / f"{name}.png", facecolor=PAPER)
    fig.savefig(OUT / f"{name}.svg", facecolor=PAPER)
    plt.close(fig)


# ---------- 1. The target and now ----------

def slide1():
    now = F["1_now"]
    pct = now["pct_under_18"]
    fill = round(pct)
    number("1", f"{fill}%", "1_now.pct_under_18 (and _with_estimates)", pct, "pct_under_18",
           round(pct, 1) == REFERENCE["pct_under_18"][0] and round(now["pct_under_18_with_estimates"], 1) == REFERENCE["pct_under_18"][0])
    number("1", f"{100 - fill}%", "100 - round(1_now.pct_under_18)", 100 - fill, "pct_under_18", fill + (100 - fill) == 100)
    t1, t2 = F["2_targets"]
    number("1", f"{t1['pct']}% in 2026/27", "2_targets[0].pct", t1["pct"], "target_2026_27", t1["pct"] == REFERENCE["target_2026_27"][0])
    number("1", f"{t2['pct']}% by March 2029", "2_targets[1].pct", t2["pct"], "target_2029", t2["pct"] == REFERENCE["target_2029"][0])
    month = pd_month(F["latest_month"])

    fig, ax = canvas()
    y = header(ax, "The NHS aims to start hospital treatment within 18 weeks.",
               f"They're aiming for {t2['pct']}% of waits to last fewer than 18 weeks by March 2029.")
    text(ax, MARGIN, y - 4, f"{month} numbers", 22, bold=True, color=INK)
    size, gap = 44, 9
    left, top = MARGIN, y + 46
    for i in range(100):
        r, c = divmod(i, 10)
        ax.add_patch(plt.Rectangle((left + c * (size + gap), top + r * (size + gap)), size, size,
                                   color=GREEN if i < fill else CLAY))
    grid_w = 10 * size + 9 * gap
    lx = left + grid_w + 40
    text(ax, lx, top - 8, f"{fill}%", 72, bold=True, color=GREEN)
    text(ax, lx, top + 94, "of waits lasting fewer\nthan 18 weeks", 22, color=INK, linespacing=1.15)
    longer_top = top + (fill // 10) * (size + gap)          # level with the first row that has orange in it
    text(ax, lx, longer_top - 8, f"{100 - fill}%", 72, bold=True, color=CLAY)
    text(ax, lx, longer_top + 94, "of waits lasting more\nthan 18 weeks", 22, color=INK, linespacing=1.15)
    # The two targets, as text
    by = top + 10 * (size + gap) - gap + 40
    ax.plot([MARGIN, RIGHT], [by - 18, by - 18], color=LINE, lw=1)
    text(ax, MARGIN, by, "NHS targets", 22, bold=True, color=INK)
    col = (RIGHT - MARGIN) / 2
    for i, (big, words) in enumerate(((f"{t1['pct']}%", "of waits under 18 weeks\nin 2026/27"),
                                      (f"{t2['pct']}%", "of waits under 18 weeks\nby March 2029"))):
        x = MARGIN + i * col
        text(ax, x, by + 46, big, 56, bold=True, color=GREEN)
        text(ax, x, by + 128, words, 22, color=INK, linespacing=1.15)
    footer(ax, "Source: NHS England, Referral to Treatment statistics, August 2026.")
    save(fig, ax, "1-target-and-now")


# ---------- 2. The long chart ----------

def slide2():
    lr = F["2_long_run"]
    met = F["2_standard"]["last_met"]
    number("2", f"Last met: {pd_month(met)}", "2_standard.last_met", met, "last_met", met == REFERENCE["last_met"][0])
    latest = lr[-1]
    number("2", f"{round(latest['pct_18'])} in {pd_month(latest['month'], short=True)}", "2_long_run[-1].pct_18", latest["pct_18"], "pct_under_18",
           round(latest["pct_18"], 1) == REFERENCE["pct_under_18"][0])
    std = F["2_standard"]["pct"]
    number("2", f"NHS standard: {round(std)}", "2_standard.pct", std, "standard", std == REFERENCE["standard"][0])
    t1, t2 = F["2_targets"]
    number("2", f"Target 2026/27: {t1['pct']} in 100", "2_targets[0].pct", t1["pct"], "target_2026_27", t1["pct"] == REFERENCE["target_2026_27"][0])
    number("2", f"Target by March 2029: {t2['pct']} in 100", "2_targets[1].pct", t2["pct"], "target_2029", t2["pct"] == REFERENCE["target_2029"][0])

    fig, ax = canvas()
    y = header(ax, f"The 18-week target was last met in {met[:4]}.",
               "Out of every 100 waits, how many had lasted under 18 weeks.")
    lo, hi = 40, 100
    x0, x1 = MARGIN + width(ax, "100", MIN_PT) + 10, RIGHT   # tick labels in one column, inside the margins
    top, base = y + 22, 1000
    callout_top = 1098
    sy = lambda v: base - (v - lo) / (hi - lo) * (base - top)
    idx = lambda m: int(m[:4]) * 12 + int(m[5:7]) - 1
    # Each target as a dot at the month it's due: 2026/27 at the end of that year (March 2027).
    target_months = {t1["label"]: "2027-03", t2["label"]: "2029-03"}
    first, last = idx(lr[0]["month"]), idx(max(target_months.values())) + 4      # a little room so the last dot isn't cut off
    sx = lambda m: x0 + (idx(m) - first) / (last - first) * (x1 - x0)
    value = lambda m: next(p["pct_18"] for p in lr if p["month"] == m)
    for v in range(lo, hi + 1, 10):
        ax.plot([x0, x1], [sy(v)] * 2, color=LINE, lw=1, zorder=0)
        text(ax, x0 - 10, sy(v) - 12, str(v), MIN_PT, color=INK3, ha="right")
    for yr in range(2015, int(max(target_months.values())[:4]) + 1, 2):
        x = sx(f"{yr}-01")
        ax.plot([x, x], [base, base + 8], color=INK3, lw=1)
        text(ax, x, base + 14, str(yr), MIN_PT, color=INK3, ha="center")
    text(ax, MARGIN, base + 52, f"Axis starts at {lo}", MIN_PT, color=INK3)
    # The standard: one thin dashed line, full width, labelled at its left end, above the data.
    ax.plot([x0, x1], [sy(std)] * 2, color=CLAY, lw=1.6, ls=(0, (5, 4)), zorder=2)
    text(ax, x0 + 4, sy(97.6), f"NHS standard: {round(std)}", MIN_PT + 2, bold=True, color=CLAY)
    # The line, one stroke width. (The February 2024 change in what's counted is explained in the first comment.)
    ax.plot([sx(p["month"]) for p in lr], [sy(p["pct_18"]) for p in lr], color=GREEN, lw=3.5,
            solid_capstyle="butt", solid_joinstyle="round", zorder=3)
    # Targets: open dots, explained in the key under the chart. No line joins them to the data.
    ring = dict(s=190, facecolors=PAPER, edgecolors=INK, linewidths=2.5, zorder=5)
    for t in (t1, t2):
        ax.scatter([sx(target_months[t["label"]])], [sy(t["pct"])], **ring)
    # Last met: a dot on the line, the label below it in clear space.
    mx, my = sx(met), sy(value(met))
    ax.scatter([mx], [my], s=80, color=INK, zorder=4, linewidths=0)   # no outline: it would cut a gap in the line
    ax.plot([mx, mx], [my + 9, sy(84.6) - 6], color=INK, lw=1)
    month_name = pd_month(met)
    text(ax, mx - 6, sy(84.6), f"Last met:\n{month_name}", MIN_PT + 2, bold=True, color=INK, linespacing=1.1)
    # Covid-19, beside the dip, below the line
    dip = min(lr, key=lambda p: p["pct_18"])
    text(ax, sx(dip["month"]) - 20, sy(dip["pct_18"]) - 6, "Covid-19", MIN_PT, color=INK2, ha="right")
    # Latest point
    lx, ly = sx(latest["month"]), sy(latest["pct_18"])
    ax.scatter([lx], [ly], s=170, color=CLAY, zorder=5, linewidths=0)
    text(ax, lx, sy(69.4), f"{round(latest['pct_18'])} in {pd_month(latest['month'], short=True)}", MIN_PT + 2, bold=True,
         color=CLAY, ha="right")
    # Key
    for i, t in enumerate((t1, t2)):
        ky = callout_top + i * 44
        ax.scatter([MARGIN + 12], [ky + 11], **ring)
        text(ax, MARGIN + 38, ky, f"{t['label']}: {t['pct']} in 100", MIN_PT + 2, color=INK)
    footer(ax, "Source: NHS England, Referral to Treatment statistics, August 2026.")
    save(fig, ax, "2-long-chart")
    return x1 - x0, base - top


# ---------- 3. One in ten ----------

def slide3():
    people = F["1_now"]["people_estimate_press_notice"]
    pop = F["3_population"]["england_mid_2025"]
    waits_m = F["1_now"]["waiting_with_estimates_million"]
    people_m = F["3_population"]["people_waiting_published"] / 1e6
    one_in = pop / F["3_population"]["people_waiting_published"]
    number("3", f"About {people_m:.1f} million people", "3_population.people_waiting_published", people_m, "people_million",
           round(people_m, 1) == REFERENCE["people_million"][0] and "6.2 million" in people["quote"])
    number("3", f"{waits_m} million waits", "1_now.waiting_with_estimates_million", waits_m, "waits_million", waits_m == REFERENCE["waits_million"][0])
    share = F["3_population"]["people_waiting_published"] / pop * 100
    number("3", "About 1 in 10", f"3_population.people_waiting_published / england_mid_2025 = 6.2m / {pop / 1e6:.1f}m "
           f"= {share:.1f}% (1 in {one_in:.1f})", round(share, 1), "population",
           round(pop, -2) == REFERENCE["population"][0] and 9 <= one_in < 11)
    fig, ax = canvas()
    y = header(ax, "About 1 in 10 people in England is waiting for hospital treatment.",
               f"About {people_m:.1f} million people. Some are waiting for more than one treatment, so the NHS "
               f"counts {waits_m} million waits.")
    # Ten people, the first body flush with the left margin and the last with the right, evenly spaced.
    n, s = 10, 78
    step = (RIGHT - MARGIN - s) / (n - 1)
    group_h = 2.27 * s + 30 + 32                              # head to feet, gap, label
    head = (y + 1222) / 2 - group_h / 2 + 0.42 * s - 40      # a little above centre, where the eye expects it
    for i in range(n):
        _person(ax, MARGIN + s / 2 + i * step, head, CLAY if i == 0 else LINE, s)
    text(ax, MARGIN, head + 1.85 * s + 30, "1 in 10 is waiting", 22, bold=True, color=CLAY)
    footer(ax, "Sources: NHS England, Referral to Treatment statistics, August 2026; ONS mid-2025 population estimates.",
           "Sources: NHS England, Referral to Treatment statistics, August 2026; ONS, mid-2025.",
           "Sources: NHS England, Referral to Treatment, August 2026; ONS, mid-2025.")
    save(fig, ax, "3-one-in-ten")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    slide1()
    plot_w, plot_h = slide2()
    slide3()
    fig, ax = follow_cta(BRAND["linkedin"], BRAND["substack"], BRAND["name"])   # the closing slide, last in every carousel
    save(fig, ax, "4-follow")
    md = ["# Numbers on the intro graphics", "",
          "| Graphic | On the graphic | facts.json field | Value | Reference | Source | Check |", "|---|---|---|---|---|---|---|"]
    md += [f"| {g} | {s} | {f} | {v} | {r} | {src} | {ok} |" for g, s, f, v, r, src, ok in ROWS]
    (HERE / "numbers.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))
    print(f"\nchart plot area: {plot_w:.0f} x {plot_h:.0f} px")
    for n in FOOTER_NOTES:
        print(n)
    print("layout problems:", len(PROBLEMS))
    for p in PROBLEMS:
        print("  " + p)
