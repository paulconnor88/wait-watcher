"""Postcode lottery v3: the week of 3 November, led by year-long waits (the area rerun, rerun-findings.md).

Run from the project folder, after analyse.py and rerun.py:
    PYTHONPATH=skills/leo-infographic/scripts .venv-slides/bin/python -W ignore out/postcode-lottery/draw_v3.py
Reuses draw_v2's frame, headline, footer, map and save helpers. Numbers come from facts.json (values.c_now), rerun.json
(repeat) and two counts read from area_history.csv and checked against facts.json.
Writes charts-v3/feed/*.png|svg (Tuesday teaser and the Thursday carousel) and charts-v3/alt-text.md.
"""
import importlib.util
import json
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("pl_v2", HERE / "draw_v2.py")
v2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v2)
from slides import canvas, text, plt, follow_cta, PAPER, INK, INK2, INK3, LINE, GREEN, CLAY, GREY, MARGIN, W  # noqa: E402

F, R = v2.F, json.loads((HERE / "rerun.json").read_text())
RIGHT, LABEL, NUMBER = v2.RIGHT, v2.LABEL, v2.NUMBER
OUT = HERE / "charts-v3" / "feed"
LEAD = "C_140"
ESSEX, NENC, NEL = "Essex", "North East and North Cumbria", "North East London"
C = F["values"]["c_now"][LEAD]                     # share of waits over a year, August 2026, by area
SRC = v2.SRC
MEASURE = ("Share of waits still on the list that had lasted over a year (52 weeks), August 2026, by where patients live. "
           "Mouth and jaw surgery = oral surgery. Areas need at least 1,000 waits and complete hospital figures.")
SHORT = dict(v2.SHORT, **{"North East and North Cumbria": "North East and N Cumbria"})


def counts():
    """Waits and year-long waits for the named areas, from the kitchen's area table, checked against facts.json."""
    h = pd.read_csv(v2.PROJECT / "data/processed/rtt/area_history.csv")
    h = h[(h.month == "2026-08") & (h.treatment_function_code == LEAD)]
    out = {}
    for nm in (ESSEX, NENC, NEL):
        r = h[h.icb == f"NHS {nm.upper()} INTEGRATED CARE BOARD"].iloc[0]
        out[nm] = {"waits": int(r.total_patients), "over_52": int(r.over_52_weeks)}
        assert round(r.over_52_weeks / r.total_patients * 100, 2) == C[nm], nm
    return out


N = counts()


def pct(v):
    return "under 0.1%" if v < 0.05 else f"{v:.1f}%"


def teaser():
    fig, ax = canvas()
    y = v2.headline(ax, "Where you live in England changes how long you wait.",
                    "We rebuilt NHS England's monthly waiting figures by where patients live, for every hospital department.")
    foot = v2.footer(ax, "Waits for mouth and jaw surgery (oral surgery) still on the list in August 2026 that had lasted over a "
                     "year, in one local area. Waits, not people: one person can wait for more than one treatment.", SRC)
    mid = (y + foot) / 2 - 190
    text(ax, MARGIN, mid, "In one part of England,", 34, bold=True, color=INK)
    text(ax, MARGIN, mid + 60, "1 in 10", 150, bold=True, color=CLAY)
    text(ax, MARGIN, mid + 270, "waits for mouth and jaw surgery\nhave lasted over a year.", 34, bold=True, color=INK, linespacing=1.15)
    text(ax, MARGIN, mid + 420, "Thursday: where.", 34, bold=True, color=GREEN)
    v2.save(fig, ax, OUT, "0-tuesday-teaser",
            "A teaser slide: \"Where you live in England changes how long you wait.\" In one part of England, 1 in 10 waits for "
            "mouth and jaw surgery have lasted over a year. Thursday: where.")


def pair():
    fig, ax = canvas()
    y = v2.headline(ax, "In Essex, more than 1 in 10 mouth and jaw waits have passed a year.",
                    "Waits for mouth and jaw surgery still on the list, August 2026, in two areas with lists of a similar size.")
    foot = v2.footer(ax, MEASURE, f"North East and N Cumbria = {NENC}.", SRC)
    mid = (y + foot) / 2 - 180
    for i, (nm, label, c) in enumerate(((ESSEX, ESSEX, CLAY), (NENC, "North East and\nN Cumbria", GREEN))):
        cx = MARGIN + 230 + i * 460
        text(ax, cx, mid - (34 if "\n" in label else 0), label, 28, bold=True, color=INK, ha="center", linespacing=1.1)
        text(ax, cx, mid + 50, f"{N[nm]['over_52']:,}", 130, bold=True, color=c, ha="center")
        text(ax, cx, mid + 240, "waits over a year", 26, color=INK2, ha="center")
        text(ax, cx, mid + 280, f"out of {N[nm]['waits']:,}", 26, color=INK2, ha="center")
    v2.save(fig, ax, OUT, "1-pair",
            f"Two large numbers compare waits for mouth and jaw surgery that had lasted over a year, August 2026: {N[ESSEX]['over_52']:,} "
            f"of {N[ESSEX]['waits']:,} in Essex and {N[NENC]['over_52']} of {N[NENC]['waits']:,} in North East and North Cumbria.")


def shade_fn(lo, hi):
    def shade(v):
        light, dark = (0xF1, 0xE4, 0xD3), (0xB0, 0x3E, 0x1A)
        t = max(0.0, min(1.0, (v - lo) / (hi - lo)))
        return "#" + "".join(f"{round(a + (b - a) * t):02X}" for a, b in zip(light, dark))
    return shade


def area_map():
    vals = {k.lower(): v for k, v in C.items()}
    original = {k.lower(): k for k in C}
    lo, hi = 0, max(vals.values())
    shade = shade_fn(lo, hi)
    ranked = sorted(vals, key=vals.get)
    lowest, highest = ranked[:3], ranked[-3:][::-1]
    fig, ax = canvas()
    y = v2.headline(ax, "Essex stands out for year-long mouth and jaw waits.",
                    "Share of waits over a year, August 2026, by local area.")
    names_used = [original[k] for k in lowest + highest if original[k] != "Cornwall and the Isles of Scilly"]
    foot = v2.footer(ax, MEASURE, v2.full_names([n for n in names_used if n != NENC]) + f" North East = {NENC}.", SRC, v2.ONS)
    for i in range(60):
        ax.add_patch(plt.Rectangle((MARGIN + i * 4, y + 4), 4, 26, color=shade(lo + (hi - lo) * i / 59)))
    text(ax, MARGIN, y + 36, "0%", LABEL, color=INK2)
    text(ax, MARGIN + 240, y + 36, f"{hi:.0f}%", LABEL, color=INK2, ha="right")
    ax.add_patch(plt.Rectangle((MARGIN + 290, y + 4), 26, 26, color=GREY))
    text(ax, MARGIN + 326, y + 2, "no figure", LABEL, color=INK2)
    col_right = MARGIN + 440
    named, px, py, cent = v2.map_frame(ax, y + 90, foot - 20, RIGHT, left_limit=col_right + 30)
    for nm, f in named:
        for r in v2.v1.rings(f["geometry"]):
            ax.add_patch(plt.Polygon([(px(a), py(b)) for a, b in r], closed=True, fc=shade(vals[nm]) if nm in vals else GREY,
                                     ec=PAPER, lw=0.8, zorder=1))
    ry = y + 100
    for title, keys, colour in (("Highest", highest, CLAY), ("Lowest", lowest, GREEN)):
        text(ax, MARGIN, ry, title, LABEL, bold=True, color=colour)
        ry += 44
        for k in sorted(keys, key=lambda k: cent[k][1]):
            text(ax, MARGIN, ry + 6, {NENC: "North East", "Cornwall and the Isles of Scilly": "Cornwall"}.get(original[k], v2.short(original[k])), 22, bold=True, color=INK)
            v = vals[k]
            text(ax, col_right, ry - 4, "<0.1%" if v < 0.05 else f"{v:.1f}%", NUMBER, bold=True, color=colour, ha="right")
            cx, cy = cent[k]
            ax.plot([col_right + 8, cx], [ry + 20, cy], color=INK, lw=1, zorder=3)
            ax.scatter([cx], [cy], s=30, color=INK, zorder=4)
            ry += 56
        ry += 36
    listed = "; ".join(f"{original[k]} {pct(vals[k])}" for k in highest + lowest)
    v2.save(fig, ax, OUT, "2-map",
            f"A map of England's local areas shaded from light (few year-long waits) to dark orange (many) for mouth and jaw surgery, "
            f"August 2026. Highest and lowest shares of waits over a year: {listed}. {36 - len(vals)} areas are grey with no figure.",
            shapes=False)


def neighbours():
    fig, ax = canvas()
    y = v2.headline(ax, "Next door in North East London, it's about 1 in 100.",
                    "Share of waits for mouth and jaw surgery over a year, August 2026, in two areas that share a border.")
    foot = v2.footer(ax, MEASURE, SRC, v2.ONS)
    named, px, py, cent = v2.map_frame(ax, y + 30, foot - 30, RIGHT, left_limit=MARGIN + 470)
    colour_of = {NEL.lower(): GREEN, ESSEX.lower(): CLAY}
    for nm, f in named:
        for r in v2.v1.rings(f["geometry"]):
            ax.add_patch(plt.Polygon([(px(a), py(b)) for a, b in r], closed=True, fc=colour_of.get(nm, LINE), ec=PAPER, lw=0.8, zorder=1))
    col_w = 400
    mid = (y + foot) / 2 - 230
    for i, (nm, label, c) in enumerate(((ESSEX, ESSEX, CLAY), (NEL, "North East London", GREEN))):
        ry = mid + i * 250
        v = C[nm]
        text(ax, MARGIN, ry, label, 30, bold=True, color=INK)
        ax.add_patch(plt.Rectangle((MARGIN, ry + 56), max(6, col_w * v / 12), 64, color=c, lw=0))
        text(ax, MARGIN, ry + 132, f"{v:.1f}%", 44, bold=True, color=c)
    v2.save(fig, ax, OUT, "3-neighbours",
            f"Two bars compare the share of waits for mouth and jaw surgery over a year, August 2026, in two neighbouring areas: Essex "
            f"{C[ESSEX]:.1f}% and North East London {C[NEL]:.1f}%, beside a map of England with the two areas highlighted.", shapes=False)


def essex_departments():
    rep = R["repeat"]["c_share_over_52"]
    depts = next(v for k, n, v in rep["worst"] if k == ESSEX)
    total = rep["departments"]
    fig, ax = canvas()
    y = v2.headline(ax, "It isn't only mouth and jaw.",
                    "Hospital departments where Essex is among the three areas with the highest share of year-long waits, August 2026.")
    foot = v2.footer(ax, "Share of waits still on the list that had lasted over a year, August 2026, by where patients live, for the "
                     f"{total} hospital departments with enough areas to compare. The {len(depts)}: " + ", ".join(d.lower() for d in depts) + ".",
                     SRC)
    mid = (y + foot) / 2 - 200
    text(ax, MARGIN, mid, f"{len(depts)}", 200, bold=True, color=CLAY)
    text(ax, MARGIN + v2.v1.width(ax, f"{len(depts)}", 200, True) + 24, mid + 110, f"of {total}", 60, bold=True, color=INK)
    text(ax, MARGIN, mid + 270, "hospital departments", 34, bold=True, color=INK)
    size, gap = 52, 12
    for i in range(total):
        ax.add_patch(plt.Rectangle((MARGIN + i * (size + gap), mid + 350), size, size, color=CLAY if i < len(depts) else LINE, lw=0))
    v2.save(fig, ax, OUT, "4-essex-departments",
            f"A large number: Essex is among the three areas with the highest share of year-long waits in {len(depts)} of {total} "
            f"hospital departments, August 2026, shown as {total} squares with {len(depts)} filled: " + ", ".join(depts).lower() + ".",
            shapes=False)


def follow():
    fig, ax = follow_cta(v2.BRAND["linkedin"], v2.BRAND["substack"], v2.BRAND["name"])
    v2.save(fig, ax, OUT, "5-follow", "The Waiting Times heartbeat logo above the words \"Follow for more. NHS data, made clear for "
            "everyone.\", with The Waiting Times on LinkedIn and substack.com/@thewaitingtimes on Substack.", min_label=20)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    teaser(); pair(); area_map(); neighbours(); essex_departments(); follow()
    (HERE / "charts-v3" / "alt-text.md").write_text("# Alt text, postcode lottery v3 (week of 3 November)\n\n" +
                                                   "\n".join(f"- **{k}:** {v}" for k, v in v2.ALT.items()) + "\n")
    print("layout problems:", len(v2.PROBLEMS))
    for p in v2.PROBLEMS:
        print("  " + p)
