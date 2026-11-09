"""Postcode lottery v2: a phone-first feed carousel (5 slides) and a denser newsletter set (4 charts), The Waiting Times.

Run from the project folder, after analyse.py:
    PYTHONPATH=skills/leo-infographic/scripts .venv-slides/bin/python -W ignore out/postcode-lottery/draw_v2.py
Same facts.json as v1, no new analysis. One added lookup: Leicestershire's mouth-and-jaw waiting list a year ago
(August 2025) for the newsletter "clearing the backlog" chart, read from the kitchen's area_history.csv and written
into facts.json under "leicestershire_mouth_and_jaw".
Phone rules: labels at least 21 pt (28 px), numbers at least 29 pt (40 px), at most five rows. Footers stay at 16 pt (22 px).
Writes charts-v2/feed/*.png|svg, charts-v2/newsletter/*.png|svg and charts-v2/alt-text.md.
"""
import importlib.util
import json
import re
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
spec = importlib.util.spec_from_file_location("pl_v1", HERE / "draw.py")
v1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v1)
from slides import canvas, text, plt, follow_cta, wordmark, PAPER, INK, INK2, INK3, LINE, GREEN, CLAY, GREY, MARGIN, W  # noqa: E402

F = v1.F
RIGHT = W - MARGIN
LABEL, NUMBER, FOOT = 21, 30, 16        # pt: 21 pt = 29 px, 30 pt = 42 px, 16 pt = 22 px
BRAND = {"name": "The Waiting Times", "linkedin": "The Waiting Times", "substack": "substack.com/@thewaitingtimes"}
FEED, NEWS = HERE / "charts-v2" / "feed", HERE / "charts-v2" / "newsletter"
PROBLEMS = v1.PROBLEMS
LEAD = F["lead"]["dept"]
# Short names on the slides; the full names go in the footer
SHORT = {"Leicester, Leicestershire and Rutland": "Leicestershire", "Staffordshire and Stoke-on-Trent": "Staffordshire",
         "Bristol, North Somerset and South Gloucestershire": "Bristol", "Bath and North East Somerset, Swindon and Wiltshire": "Bath and Wiltshire",
         "Herefordshire and Worcestershire": "Herefordshire and Worcs", "North East and North Cumbria": "North East and N Cumbria"}
LEICS = "Leicester, Leicestershire and Rutland"
CAVEAT = "Leicestershire's long treated waits are partly because it's treating people who have waited longest."
SRC = "Source: NHS England referral to treatment statistics."
MEASURE = ("Typical total wait for people treated with an operation or procedure (the median of completed admitted waits), "
           "June to August 2026, by where patients live.")
ONS = v1.ONS
DEPT_PLAIN = {"C_140": "Mouth and jaw surgery", "C_502": "Gynaecology", "C_160": "Plastic surgery", "C_100": "General surgery",
              "C_120": "Ear, nose and throat"}
ALT = {}


def short(n):
    return SHORT.get(n, n)


def full_names(names):
    used = sorted({n for n in names if n in SHORT})
    return " ".join(f"{SHORT[n]} = {n}." for n in used)


def headline(ax, s, sub=None, size=46):
    parts = re.split(r"(?<=\.) ", s)
    if len(parts) > 1 and all(v1.width(ax, p, size, True) <= RIGHT - MARGIN for p in parts):
        s = "\n".join(parts)                     # one sentence per line, so no number is split from its place
    else:
        s = v1.wrap_px(ax, s, size, RIGHT - MARGIN, bold=True)
    text(ax, MARGIN, 80, s, size, bold=True, linespacing=1.1)
    y = 80 + size * 1.39 * 1.1 * (s.count("\n") + 1) + 22
    if sub:
        sub = v1.wrap_px(ax, sub, LABEL, RIGHT - MARGIN)
        text(ax, MARGIN, y, sub, LABEL, color=INK2, linespacing=1.2)
        y += LABEL * 1.39 * 1.2 * (sub.count("\n") + 1) + 24
    return y


def footer(ax, *paras):
    lines = [l for p in paras if p for l in v1.wrap_px(ax, p, FOOT, RIGHT - MARGIN).split("\n")]
    top = 1262 - 26 * len(lines)
    ax.plot([MARGIN, RIGHT], [top - 18, top - 18], color=LINE, lw=1)
    for i, l in enumerate(lines):
        text(ax, MARGIN, top + i * 26, l, FOOT, color=INK3)
    wordmark(ax, BRAND["name"])
    return top - 18


def save(fig, ax, folder, name, alt, shapes=True, min_label=LABEL):
    if shapes:
        v1.v1.check(fig, ax, name)
    else:
        patches = list(ax.patches)
        for p in patches:
            p.remove()
        v1.v1.check(fig, ax, name)
        for p in patches:
            ax.add_patch(p)
    small = [t.get_text()[:20] for t in ax.texts if t.get_text().strip() and FOOT < t.get_fontsize() < min_label]
    if small:
        PROBLEMS.append(f"{name}: label text under {min_label} pt: {small}")
    fig.savefig(folder / f"{name}.png", facecolor=PAPER)
    fig.savefig(folder / f"{name}.svg", facecolor=PAPER)
    plt.close(fig)
    ALT[f"{folder.name}/{name}"] = alt


# ---------------- feed ----------------

def feed_pair():
    g = F["gaps"]["b_admitted_median_weeks"][LEAD]
    months = g["gap"] / (52 / 12)
    apart = f"more than {int(months)} months apart"
    fig, ax = canvas()
    y = headline(ax, f"{g['best_value']} weeks in {g['best']}. {g['worst_value']} in {short(g['worst'])}.",
                 "Typical total wait for mouth and jaw surgery, by where patients live, June to August 2026.")
    foot = footer(ax, MEASURE + " Mouth and jaw surgery = oral surgery.", full_names([g["worst"]]), CAVEAT, SRC)
    mid = (y + foot) / 2 - 150
    for i, (nm, v, c) in enumerate(((g["best"], g["best_value"], GREEN), (short(g["worst"]), g["worst_value"], CLAY))):
        cx = MARGIN + 230 + i * 460
        text(ax, cx, mid, nm, 28, bold=True, color=INK, ha="center")
        text(ax, cx, mid + 50, f"{v}", 150, bold=True, color=c, ha="center")
        text(ax, cx, mid + 260, "weeks", 28, color=INK2, ha="center")
    text(ax, W / 2, mid + 340, apart, 34, bold=True, color=INK, ha="center")
    save(fig, ax, FEED, "1-pair",
         f"Two large numbers compare the typical total wait for mouth and jaw surgery, June to August 2026: {g['best_value']} weeks "
         f"for patients living in {g['best']} and {g['worst_value']} weeks in Leicester, Leicestershire and Rutland, {apart}.")


def map_frame(ax, top, bottom, right, left_limit=None):
    """Project the ONS boundaries into a box; returns (features, px, py, centroid by lower-case short name)."""
    geo = json.loads((PROJECT / "data/raw/icb_boundaries/icb_2026_bsc.geojson").read_text())["features"]
    xs = [p[0] for f in geo for r in v1.rings(f["geometry"]) for p in r]
    ys = [p[1] for f in geo for r in v1.rings(f["geometry"]) for p in r]
    minx, maxx, miny, maxy = min(xs), max(xs), min(ys), max(ys)
    s_ = (bottom - top) / (maxy - miny)
    if left_limit is not None and right - (maxx - minx) * s_ < left_limit:
        s_ = (right - left_limit) / (maxx - minx)
    left = right - (maxx - minx) * s_
    px = lambda v: left + (v - minx) * s_
    py = lambda v: top + (maxy - v) * s_
    named, cent = [], {}
    for f in geo:
        nm = re.sub(r"^NHS |\s*Integrated Care Board$", "", f["properties"]["ICB26NM"], flags=re.I).strip().lower()
        big = max(v1.rings(f["geometry"]), key=len)
        cent[nm] = (sum(px(p[0]) for p in big) / len(big), sum(py(p[1]) for p in big) / len(big))
        named.append((nm, f))
    return named, px, py, cent


def feed_map():
    vals = {k.lower(): v for k, v in F["values"]["b_now"][LEAD].items()}
    original = {k.lower(): k for k in F["values"]["b_now"][LEAD]}
    lo, hi = min(vals.values()), max(vals.values())
    def shade(v):          # light for short waits, darkening towards clay for long ones
        light, dark = (0xF1, 0xE4, 0xD3), (0xB0, 0x3E, 0x1A)
        t = max(0.0, min(1.0, (v - lo) / (hi - lo)))
        return "#" + "".join(f"{round(a + (b - a) * t):02X}" for a, b in zip(light, dark))
    ranked = sorted(vals, key=vals.get)
    shortest = ranked[:3]
    third_longest = vals[ranked[-3]]
    longest = [k for k in ranked if vals[k] >= third_longest][::-1]       # ties at the cut-off are all shown
    ties = [original[k] for k in longest if vals[k] == third_longest]
    fig, ax = canvas()
    y = headline(ax, "Waits for mouth and jaw surgery vary hugely by area.",
                 "Typical total wait for people treated, June to August 2026.")
    names_used = [original[k] for k in shortest + longest]
    tie_note = (f"{len(ties)} areas tie at {third_longest} weeks, so all are shown." if len(longest) > 3 else "")
    foot = footer(ax, MEASURE + " Mouth and jaw surgery = oral surgery. " + tie_note, full_names(names_used), CAVEAT, SRC, ONS)
    for i in range(60):
        ax.add_patch(plt.Rectangle((MARGIN + i * 4, y + 4), 4, 26, color=shade(lo + (hi - lo) * i / 59)))
    text(ax, MARGIN, y + 36, f"{lo} weeks", LABEL, color=INK2)
    text(ax, MARGIN + 240, y + 36, f"{hi}", LABEL, color=INK2, ha="right")
    ax.add_patch(plt.Rectangle((MARGIN + 290, y + 4), 26, 26, color=GREY))
    text(ax, MARGIN + 326, y + 2, "no figure", LABEL, color=INK2)
    col_right = MARGIN + 440
    named, px, py, cent = map_frame(ax, y + 90, foot - 20, RIGHT, left_limit=col_right + 30)
    for nm, f in named:
        for r in v1.rings(f["geometry"]):
            ax.add_patch(plt.Polygon([(px(a), py(b)) for a, b in r], closed=True, fc=shade(vals[nm]) if nm in vals else GREY,
                                     ec=PAPER, lw=0.8, zorder=1))
    # Two lists on the left, each in map order (north first), with a line to each area
    ry = y + 100
    for title, keys, colour in (("Shortest", shortest, GREEN), ("Longest", longest, CLAY)):
        text(ax, MARGIN, ry, f"{title} (weeks)", LABEL, bold=True, color=colour)
        ry += 44
        for k in sorted(keys, key=lambda k: cent[k][1]):
            text(ax, MARGIN, ry + 6, short(original[k]), 22, bold=True, color=INK)
            text(ax, col_right, ry - 4, f"{vals[k]}", NUMBER, bold=True, color=colour, ha="right")
            cx, cy = cent[k]
            ax.plot([col_right + 8, cx], [ry + 20, cy], color=INK, lw=1, zorder=3)
            ax.scatter([cx], [cy], s=30, color=INK, zorder=4)
            ry += 56
        ry += 36
    listed = "; ".join(f"{original[k]} {vals[k]} weeks" for k in shortest + longest)
    save(fig, ax, FEED, "2-map",
         f"A map of England's local areas shaded from light (short waits) to dark orange (long waits) for the typical total wait for "
         f"mouth and jaw surgery, June to August 2026, listing the shortest and longest: {listed}; {36 - len(vals)} areas are grey "
         f"with no figure.", shapes=False)


def feed_neighbours():
    pair = next(e for e in F["top5"]["b_admitted_median_weeks"] if e["dept"] == LEAD)["neighbours"]
    fig, ax = canvas()
    y = headline(ax, f"Cross one county border and the wait is {pair['gap']:.0f} weeks longer.",
                 "Typical total wait for mouth and jaw surgery, June to August 2026, in two areas that share a border.")
    foot = footer(ax, MEASURE + " Mouth and jaw surgery = oral surgery.", full_names([pair["worse"]]), CAVEAT, SRC, ONS)
    # Locator map on the right: every area light, the two areas in their colours
    named, px, py, cent = map_frame(ax, y + 30, foot - 30, RIGHT, left_limit=MARGIN + 470)
    colour_of = {pair["better"].lower(): GREEN, pair["worse"].lower(): CLAY}
    for nm, f in named:
        for r in v1.rings(f["geometry"]):
            ax.add_patch(plt.Polygon([(px(a), py(b)) for a, b in r], closed=True, fc=colour_of.get(nm, LINE), ec=PAPER,
                                     lw=0.8, zorder=1))
    # Bars on the left, value under each bar
    col_w = 400
    mid = (y + foot) / 2 - 230
    for i, (nm, v, c) in enumerate(((pair["better"], pair["better_value"], GREEN), (short(pair["worse"]), pair["worse_value"], CLAY))):
        ry = mid + i * 250
        text(ax, MARGIN, ry, nm, 30, bold=True, color=INK)
        ax.add_patch(plt.Rectangle((MARGIN, ry + 56), col_w * v / 60, 64, color=c, lw=0))
        text(ax, MARGIN, ry + 132, f"{v:.0f} weeks", 44, bold=True, color=c)
    save(fig, ax, FEED, "3-neighbours",
         f"Two bars compare the typical total wait for mouth and jaw surgery, June to August 2026, in two neighbouring areas, "
         f"{pair['better']} {pair['better_value']:.0f} weeks and Leicester, Leicestershire and Rutland {pair['worse_value']:.0f} "
         f"weeks, beside a map of England with the two areas highlighted.", shapes=False)


def feed_top5():
    g = F["gaps"]["b_admitted_median_weeks"]
    rows = sorted(g.items(), key=lambda kv: -kv[1]["gap"])[:5]
    fig, ax = canvas()
    y = headline(ax, "The postcode lottery is biggest for mouth and jaw surgery.",
                 "Typical total wait for people treated, shortest and longest local area, June to August 2026.")
    names = [r["best"] for _, r in rows] + [r["worst"] for _, r in rows]
    foot = footer(ax, MEASURE + " Mouth and jaw surgery = oral surgery.", full_names(names), CAVEAT, SRC)
    step = (foot - 20 - y) / 5
    for i, (code, r) in enumerate(rows):
        ry = y + i * step
        if i:
            ax.plot([MARGIN, RIGHT], [ry - 10, ry - 10], color=LINE, lw=1)
        text(ax, MARGIN, ry, DEPT_PLAIN[code], 24, bold=True, color=INK)
        text(ax, MARGIN, ry + 38, f"{short(r['best'])} {r['best_value']:.0f}", LABEL, bold=True, color=GREEN)
        text(ax, MARGIN, ry + 72, f"{short(r['worst'])} {r['worst_value']:.0f}", LABEL, bold=True, color=CLAY)
        text(ax, RIGHT, ry + 4, f"{r['gap']:.0f}", 56, bold=True, color=INK, ha="right")
        text(ax, RIGHT, ry + 84, "weeks apart", LABEL, color=INK2, ha="right")
    rows_txt = "; ".join(f"{DEPT_PLAIN[c].lower()} {r['gap']:.0f} weeks ({r['best']} {r['best_value']:.0f}, {r['worst']} {r['worst_value']:.0f})"
                         for c, r in rows)
    save(fig, ax, FEED, "4-top-five",
         f"Five hospital departments with the biggest gap in typical total wait for people treated between local areas, June to "
         f"August 2026: {rows_txt}.")


def feed_follow():
    fig, ax = follow_cta(BRAND["linkedin"], BRAND["substack"], BRAND["name"])
    save(fig, ax, FEED, "5-follow", "The Waiting Times heartbeat logo above the words \"Follow for more. NHS data, made clear for "
         "everyone.\", with The Waiting Times on LinkedIn and substack.com/@thewaitingtimes on Substack.", min_label=20)


# ---------------- newsletter ----------------

def newsletter():
    # v1's charts, with larger type and the Leicestershire footer
    v1.OUT = NEWS
    v1.BRAND = BRAND["name"]
    v1.MIN_PT = 17          # larger than v1 (16); 18 pt does not fit 11 rows with the longer footer
    v1.SHORT.update({LEICS: "Leicestershire"})
    v1.B_MEASURE = ("Typical total wait for people treated with an operation or procedure (median), June to August 2026, "
                    "by where patients live. " + CAVEAT + " Leicestershire = " + LEICS + ".")
    v1.GAPS_UNIT = "Typical wait for people treated, weeks: best and worst area"
    v1.gaps_chart(); ALT["newsletter/1-gaps"] = "See v1 alt text 1: departments ranked by gap in typical total wait for people treated, larger type."
    v1.persistence_chart(); ALT["newsletter/5-persistence"] = "See v1 alt text 5: the mouth and jaw gap each month, September 2024 to August 2026."
    dot_strip_tight()
    leics_then_now()


def dot_strip_tight():
    vals = F["values"]["b_now"][LEAD]
    g = F["gaps"]["b_admitted_median_weeks"][LEAD]
    fig, ax = canvas()
    y = headline(ax, "Mouth and jaw surgery: typical total wait for people treated, each local area", size=28)
    foot = footer(ax, MEASURE + f" Each dot is one local area; {36 - len(vals)} of 36 are left out (fewer than 150 treated, or "
                  "hospital figures missing).", full_names([LEICS]), CAVEAT, SRC)
    x0, x1 = MARGIN + 20, RIGHT - 20
    sx = lambda v: x0 + v / 60 * (x1 - x0)
    base = y + 330
    ax.plot([x0, x1], [base + 40, base + 40], color=LINE, lw=2)
    for v in range(0, 61, 10):
        ax.plot([sx(v)] * 2, [base + 32, base + 48], color=LINE, lw=2)
        text(ax, sx(v), base + 58, str(v), LABEL, color=INK3, ha="center")
    text(ax, (x0 + x1) / 2, base + 100, "weeks", LABEL, color=INK3, ha="center")
    placed = []
    for area, v in sorted(vals.items(), key=lambda kv: kv[1]):
        x, yy = v1.MARGIN and sx(v), base
        while any(abs(x - px_) < 22 and abs(yy - py_) < 22 for px_, py_ in placed):
            yy -= 24
        placed.append((x, yy))
        c = GREEN if v == g["best_value"] else CLAY if v == g["worst_value"] else GREY
        ax.scatter([x], [yy], s=330, color=c, zorder=5 if c != GREY else 3, edgecolors=PAPER, linewidths=1.5)
    for nm, v, c, ha in ((g["best"], g["best_value"], GREEN, "left"), (short(g["worst"]), g["worst_value"], CLAY, "right")):
        text(ax, sx(v), y + 20, f"{nm}\n{v} weeks", 24, bold=True, color=c, ha=ha, linespacing=1.1)
        ax.plot([sx(v)] * 2, [y + 100, base - 16], color=INK3, lw=1)
    text(ax, MARGIN, base + 160, f"More than {int(g['gap'] / (52 / 12))} months apart.", 30, bold=True, color=INK)
    save(fig, ax, NEWS, "2-dot-strip",
         f"A dot strip of {len(vals)} local areas' typical total wait for mouth and jaw surgery, June to August 2026, from "
         f"{g['best_value']} weeks in {g['best']} to {g['worst_value']} weeks in Leicester, Leicestershire and Rutland, more than "
         f"{int(g['gap'] / (52 / 12))} months apart.")


def leics_then_now():
    h = pd.read_csv(PROJECT / "data/processed/rtt/area_history.csv")
    r = h[(h.icb == "NHS LEICESTER, LEICESTERSHIRE AND RUTLAND INTEGRATED CARE BOARD") & (h.treatment_function_code == LEAD)]
    r = r.set_index("month").loc[["2025-08", "2026-08"]]
    d = {m: {"waits": int(x.total_patients), "pct_under_18": float(x.pct_within_18_weeks), "over_52": int(x.over_52_weeks),
             "pct_over_52": round(x.over_52_weeks / x.total_patients * 100, 1), "pct_waits_missing": float(x.pct_waits_missing)}
         for m, x in r.iterrows()}
    assert d["2026-08"]["pct_under_18"] == F["values"]["a_now"][LEAD][LEICS] and d["2025-08"]["pct_under_18"] == F["values"]["a_then"][LEAD][LEICS]
    F["leicestershire_mouth_and_jaw"] = d
    (HERE / "facts.json").write_text(json.dumps(F, indent=1))
    fig, ax = canvas()
    y = headline(ax, "Leicestershire, mouth and jaw surgery: the waiting list, a year apart", size=28)
    foot = footer(ax, "Waits still on the list for mouth and jaw surgery (oral surgery), August 2025 and August 2026, patients "
                  f"living in {LEICS}. Its list was about the same size both years ({d['2025-08']['waits']:,} and "
                  f"{d['2026-08']['waits']:,} waits).", CAVEAT, SRC)
    blocks = (("Waits under 18 weeks", "pct_under_18", GREEN), ("Waits over a year", "pct_over_52", CLAY))
    bar_full = RIGHT - MARGIN - 170
    for i, (lab, key, c) in enumerate(blocks):
        by = y + 40 + i * 330
        text(ax, MARGIN, by, lab, 26, bold=True, color=INK)
        for j, m in enumerate(("2025-08", "2026-08")):
            v = d[m][key]
            yy = by + 56 + j * 100
            text(ax, MARGIN, yy, "Aug 2025" if j == 0 else "Aug 2026", LABEL, color=INK2)
            ax.add_patch(plt.Rectangle((MARGIN, yy + 34), bar_full * v / 60, 46, color=GREY if j == 0 else c, lw=0))
            text(ax, MARGIN + bar_full * v / 60 + 14, yy + 36, f"{v:.1f}%", 30, bold=True, color=INK2 if j == 0 else c)
    save(fig, ax, NEWS, "4-leicestershire-then-now",
         f"Paired bars for Leicester, Leicestershire and Rutland's mouth and jaw surgery waiting list show the share of waits under 18 "
         f"weeks rising from {d['2025-08']['pct_under_18']:.1f}% in August 2025 to {d['2026-08']['pct_under_18']:.1f}% in August 2026, "
         f"and waits over a year falling from {d['2025-08']['pct_over_52']:.1f}% to {d['2026-08']['pct_over_52']:.1f}%, with the "
         f"list about the same size.")


if __name__ == "__main__":
    FEED.mkdir(parents=True, exist_ok=True); NEWS.mkdir(parents=True, exist_ok=True)
    feed_pair(); feed_map(); feed_neighbours(); feed_top5(); feed_follow()
    newsletter()
    (HERE / "charts-v2" / "alt-text.md").write_text("# Alt text, postcode lottery v2\n\n" +
                                                   "\n".join(f"- **{k}:** {v}" for k, v in ALT.items()) + "\n")
    print("layout problems:", len(PROBLEMS))
    for p in PROBLEMS:
        print("  " + p)
