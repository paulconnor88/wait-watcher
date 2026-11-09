"""What changed inside the waiting list: four slides drawn in code (matplotlib), as The Waiting Times.

Run from the project folder, after compute.py and analyse.py:
    PYTHONPATH=skills/leo-infographic/scripts .venv-slides/bin/python -W ignore out/list-shape-2026/draw.py
Every number comes from data/*.csv and facts.json; slide 3's department shares are recounted here from the two
August raw files without the four trusts with missing months, so all three data slides are like for like.
Writes slides/1-younger, 2-march, 3-departments, 4-follow (.png and .svg). Nothing on a slide is under 16 pt (22 px).
"""
import importlib.util
import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
_spec = importlib.util.spec_from_file_location("draw_v1", PROJECT / "out/linkedin-2026-08/draw.py")
v1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(v1)
from slides import canvas, text, plt, follow_cta, wordmark, R, B, PAPER, INK, INK2, INK3, LINE, GREEN, CLAY, GREY, MARGIN, W  # noqa: E402

# The kitchen's rtt.py needs the download libraries, which the drawing environment doesn't have,
# so its two small helpers are repeated here (same rules as kitchen/sources/rtt.py).
def band_upper_weeks(columns):
    import re
    bands = {}
    for column in columns:
        closed_band, open_band = re.match(r"Gt (\d+) To (\d+) Weeks", column), re.match(r"Gt (\d+) Weeks", column)
        if closed_band:
            bands[column] = int(closed_band.group(2))
        elif open_band:
            bands[column] = int(open_band.group(1)) + 1
    return bands


def raw_csv_for(month):
    label = pd.Period(month).strftime("RTT-%B-%Y")
    return sorted((PROJECT / "data/raw/rtt").glob(f"*{label}*.csv"))[-1]


BRAND = {"name": "The Waiting Times", "linkedin": "The Waiting Times", "substack": "substack.com/@thewaitingtimes"}
F = json.loads((HERE / "facts.json").read_text())
D = HERE / "data"
OUT = HERE / "slides"
RIGHT = W - MARGIN
MIN_PT = 16
TARGET = 92
MISSING = {"RHQ", "RA9", "RK9", "RNS"}
PROBLEMS = v1.PROBLEMS
FOOT = ("Waits for hospital treatment in England at the NHS trusts and independent providers that sent figures every month, "
        "April 2024 to August 2026 (four NHS trusts with missing months are left out). Source: NHS England referral to "
        "treatment statistics.")
# Plain names for the 18 named departments (treatment functions); official name in brackets where people may look for it
DEPT_NAME = {"C_100": "General surgery", "C_101": "Urology", "C_110": "Bones and joints (orthopaedics)",
             "C_120": "Ear, nose and throat", "C_130": "Eyes (ophthalmology)", "C_140": "Mouth and jaw (oral surgery)",
             "C_150": "Brain and spine surgery (neurosurgery)", "C_160": "Plastic surgery", "C_170": "Heart and lung surgery",
             "C_300": "General medicine", "C_301": "Stomach and bowel (gastroenterology)", "C_320": "Heart (cardiology)",
             "C_330": "Skin (dermatology)", "C_340": "Lungs (respiratory medicine)", "C_400": "Neurology",
             "C_410": "Joints and muscles (rheumatology)", "C_430": "Care of older people", "C_502": "Gynaecology"}


def width(ax, s, size, bold=False):
    t = ax.text(0, 0, s, fontproperties=B if bold else R, fontsize=size)
    w = t.get_window_extent(ax.figure.canvas.get_renderer()).width
    t.remove()
    return w


def wrap_px(ax, s, size, max_w, bold=False):
    lines, line = [], ""
    for word in s.split():
        trial = f"{line} {word}".strip()
        if line and width(ax, trial, size, bold) > max_w:
            lines.append(line); line = word
        else:
            line = trial
    return "\n".join(lines + [line])


def balanced(ax, s, size, max_w, bold=True):
    best = wrap_px(ax, s, size, max_w, bold)
    n = best.count("\n") + 1
    for w in range(int(max_w), 200, -20):
        trial = wrap_px(ax, s, size, w, bold)
        if trial.count("\n") + 1 > n:
            break
        best = trial
    return best


def header(ax, head, sub, size=46):
    head = balanced(ax, head, size, RIGHT - MARGIN)
    text(ax, MARGIN, 90, head, size, bold=True, linespacing=1.12)
    y = 90 + size * 1.39 * 1.12 * (head.count("\n") + 1) + 24
    sub = balanced(ax, sub, 20, RIGHT - MARGIN, bold=False)
    text(ax, MARGIN, y, sub, 20, color=INK2, linespacing=1.25)
    return y + 20 * 1.39 * 1.25 * (sub.count("\n") + 1) + 24


def footer(ax, s):
    lines = wrap_px(ax, s, MIN_PT, RIGHT - MARGIN).split("\n")
    top = 1262 - 26 * len(lines)
    ax.plot([MARGIN, RIGHT], [top - 18, top - 18], color=LINE, lw=1)
    for i, line in enumerate(lines):
        text(ax, MARGIN, top + i * 26, line, MIN_PT, color=INK3)
    wordmark(ax, BRAND["name"])
    return top - 18


def save(fig, ax, name):
    v1.check(fig, ax, name)
    small = [t.get_text()[:20] for t in ax.texts if t.get_text().strip() and t.get_fontsize() < MIN_PT]
    if small:
        PROBLEMS.append(f"{name}: text under {MIN_PT} pt: {small}")
    fig.savefig(OUT / f"{name}.png", facecolor=PAPER)
    fig.savefig(OUT / f"{name}.svg", facecolor=PAPER)
    plt.close(fig)


def thousands(v):
    return f"{abs(v) / 1000:,.0f},000"


# ---------- 1. Same number of waits, different mix ----------

def younger():
    p = pd.read_csv(D / "provider.csv")
    lf = p[~p.provider.isin(MISSING)].groupby("month")[["up_to_18", "w18_52", "over_52"]].sum()
    lf["waits"] = lf.sum(axis=1)
    ll = F["1_like_for_like"]
    for m in ("2025-08", "2026-08"):          # the drawn figures must equal the analysis figures
        assert int(lf.loc[m, "waits"]) == ll[m]["waits"] and int(lf.loc[m, "up_to_18"]) == ll[m]["up_to_18"], m
    fig, ax = canvas()
    y = header(ax, "About the same number of waits. A different mix.",
               "Waits on the list at the end of each month, by how long they had lasted, April 2024 to August 2026.")
    foot = footer(ax, FOOT)
    x0, x1 = MARGIN + 70, RIGHT - 190                 # labels for the bands sit to the right of the last bar
    top, base = y + 70, foot - 70
    vmax = 8_000_000
    sy = lambda v: base - v / vmax * (base - top)
    n = len(lf)
    slot = (x1 - x0) / n
    for v in range(0, vmax + 1, 2_000_000):
        ax.plot([x0, x1], [sy(v)] * 2, color=LINE, lw=1, zorder=0)
        text(ax, x0 - 10, sy(v) - 12, f"{v / 1e6:.0f}m", MIN_PT, color=INK3, ha="right")
    colours = (("up_to_18", GREEN), ("w18_52", GREY), ("over_52", CLAY))
    for i, (m, r) in enumerate(lf.iterrows()):
        bottom = 0
        for col, c in colours:
            ax.add_patch(plt.Rectangle((x0 + i * slot + 1.5, sy(bottom + r[col])), slot - 3, sy(bottom) - sy(bottom + r[col]),
                                       color=c, lw=0, zorder=2))
            bottom += r[col]
        if m[5:] == "01" or m == lf.index[0]:
            text(ax, x0 + i * slot + slot / 2, base + 10, m[:4] if m[5:] == "01" else "Apr\n2024", MIN_PT, color=INK3,
                 ha="center", linespacing=1.0)
    # The share under 18 weeks, a year apart: a label above each of the two Augusts
    for m in ("2025-08", "2026-08"):
        i = list(lf.index).index(m)
        share = lf.loc[m, "up_to_18"] / lf.loc[m, "waits"] * 100
        cx = x0 + i * slot + slot / 2
        ax.plot([cx, cx], [sy(lf.loc[m, "waits"]) - 6, top + 52], color=INK, lw=1, zorder=3)
        text(ax, cx, top - 34, f"Aug {m[:4]}\n{lf.loc[m, 'waits'] / 1e6:.2f}m waits\n{share:.0f}% under 18 weeks", MIN_PT,
             bold=True, color=INK, ha="right", linespacing=1.05)   # each label ends on its own bar
    # Band labels at the right, level with the middle of each band in the last month
    last = lf.iloc[-1]
    mids = {"up_to_18": last.up_to_18 / 2, "w18_52": last.up_to_18 + last.w18_52 / 2,
            "over_52": last.up_to_18 + last.w18_52 + last.over_52 / 2}
    names = {"up_to_18": ("Under 18\nweeks", GREEN), "w18_52": ("18 to 52\nweeks", INK2), "over_52": ("Over a year", CLAY)}
    over_y = min(sy(mids["over_52"]) - 12, sy(mids["w18_52"]) - 70)
    for col, (label, c) in names.items():
        ly = sy(mids[col]) - 24 if col != "over_52" else over_y - 30
        text(ax, x1 + 14, ly, label, MIN_PT + 2, bold=True, color=c, linespacing=1.05)
    save(fig, ax, "1-mix")


# ---------- 2. March 2026 ----------

def march():
    p = pd.read_csv(D / "provider.csv")
    p["over_18"] = p.w18_52 + p.over_52
    s = p[~p.provider.isin(MISSING)].groupby("month").over_18.sum()
    ch = s.diff().loc["2025-09":"2026-08"]
    m4 = F["4_march_like_for_like"]
    assert int(-ch["2026-03"]) == m4["march_fall"] and int(ch.loc["2026-04":"2026-08"].sum()) == m4["over_18_aug26"] - m4["over_18_mar26"]
    fig, ax = canvas()
    y = header(ax, "Waits over 18 weeks fell most in March 2026.",
               "Change in the number of waits over 18 weeks from the end of the month before, September 2025 to August 2026.")
    foot = footer(ax, FOOT)
    net = int(ch.sum())
    assert net == -F["4_march_like_for_like"]["year_fall"]
    note = balanced(ax, f"This shows how the number changed, not why. Over the whole year, the net fall was {thousands(net)}.",
                    20, RIGHT - MARGIN, bold=False)
    note_h = 20 * 1.39 * 1.25 * (note.count("\n") + 1)
    text(ax, MARGIN, foot - 30 - note_h, note, 20, color=INK, linespacing=1.25)
    x0, x1 = MARGIN + 124, RIGHT
    top, bottom = y + 70, foot - 70 - note_h
    lo, hi = -250_000, 100_000
    sy = lambda v: top + (hi - v) / (hi - lo) * (bottom - top)
    for v in range(lo, hi + 1, 50_000):
        ax.plot([x0, x1], [sy(v)] * 2, color=INK if v == 0 else LINE, lw=1.2 if v == 0 else 1, zorder=0)
        if v % 100_000 == 0:
            text(ax, x0 - 10, sy(v) - 12, "0" if v == 0 else ("+" if v > 0 else "−") + thousands(v), MIN_PT, color=INK3, ha="right")
    slot = (x1 - x0) / len(ch)
    for i, (m, v) in enumerate(ch.items()):
        c = CLAY if m == "2026-03" else GREY
        ax.add_patch(plt.Rectangle((x0 + i * slot + 6, min(sy(0), sy(v))), slot - 12, abs(sy(v) - sy(0)), color=c, lw=0, zorder=2))
        mon = pd.Period(m).strftime("%b")
        text(ax, x0 + i * slot + slot / 2, sy(0) + (8 if v < 0 or True else 0) if v >= 0 else sy(0) - 30, mon,
             MIN_PT, color=INK3, ha="center")
    # Labels: March, and April to August
    mi = list(ch.index).index("2026-03")
    # one line, centred between the -150,000 and -200,000 gridlines so it touches neither
    text(ax, x0 + mi * slot - 8, sy(-175_000) - 13, f"March: down {thousands(ch['2026-03'])}", MIN_PT + 2, bold=True,
         color=CLAY, ha="right")
    back = int(ch.loc["2026-04":"2026-08"].sum())
    ai, zi = list(ch.index).index("2026-04"), len(ch) - 1
    bx0, bx1 = x0 + ai * slot + 6, x0 + zi * slot + slot - 6
    by = sy(hi) + 10
    ax.plot([bx0, bx0, bx1, bx1], [by + 16, by, by, by + 16], color=INK, lw=1, zorder=3)
    text(ax, bx1, by - 34, f"End of March to end of August: up {thousands(back)}", MIN_PT + 2, bold=True, color=INK, ha="right")
    save(fig, ax, "2-march")


# ---------- 3. Departments ----------

def department_shares():
    """Share under 18 weeks by department, August 2025 and August 2026, without the four trusts with missing months."""
    out = {}
    for m in ("2025-08", "2026-08"):
        t = pd.read_csv(raw_csv_for(m), low_memory=False)
        t = t[(t["RTT Part Description"] == "Incomplete Pathways") & (t["Treatment Function Code"] != "C_999")
              & ~t["Provider Org Code"].isin(MISSING)]
        upper = band_upper_weeks(t.columns)
        t[list(upper)] = t[list(upper)].fillna(0)
        t["waits"] = t[list(upper)].sum(axis=1)
        t["up_to_18"] = t[[c for c, w in upper.items() if w <= 18]].sum(axis=1)
        g = t.groupby("Treatment Function Code")[["waits", "up_to_18"]].sum()
        out[m] = g.up_to_18 / g.waits * 100
        out[f"over_18_{m}"] = g.waits - g.up_to_18
    df = pd.DataFrame(out)
    df["over_18_change"] = df["over_18_2026-08"] - df["over_18_2025-08"]
    return df


def departments():
    shares = department_shares()
    named = shares.drop(index=[c for c in shares.index if c.startswith("X")])     # the "other" groups aren't departments
    assert set(named.index) == set(DEPT_NAME), set(named.index) ^ set(DEPT_NAME)
    improved = int((named["2026-08"] > named["2025-08"]).sum())
    top_dept = named["2026-08"].idxmax()
    if improved != len(named) or named["2026-08"].max() >= TARGET:
        raise SystemExit(f"departments: {improved} of {len(named)} improved; highest {named['2026-08'].max():.1f}%")
    rows = list(named.sort_values("over_18_change").index[:6])     # the six where waits over 18 weeks fell most
    fig, ax = canvas()
    y = header(ax, f"All {len(named)} departments improved. None has reached the {TARGET}% standard.",
               "Share of waits under 18 weeks, August 2025 and August 2026, in the six departments where the number "
               "of waits over 18 weeks fell most.")
    foot = footer(ax, FOOT)
    # key
    ax.add_patch(plt.Rectangle((MARGIN, y + 4), 22, 22, color=GREY)); text(ax, MARGIN + 30, y + 2, "Aug 2025", MIN_PT, color=INK2)
    ax.add_patch(plt.Rectangle((MARGIN + 150, y + 4), 22, 22, color=GREEN)); text(ax, MARGIN + 180, y + 2, "Aug 2026", MIN_PT, color=INK2)
    spread = (f"\u201cImproved\u201d means a bigger share of waits under 18 weeks than a year before. The highest of the "
              f"{len(named)} is {DEPT_NAME[top_dept].lower()}, at {named.loc[top_dept, '2026-08']:.1f}%.")
    spread = balanced(ax, spread, 20, RIGHT - MARGIN, bold=False)
    sh = 20 * 1.39 * 1.25 * (spread.count("\n") + 1)
    text(ax, MARGIN, foot - 28 - sh, spread, 20, color=INK, linespacing=1.25)
    top, bottom = y + 56, foot - 50 - sh
    bar_x0, bar_full = MARGIN, RIGHT - MARGIN - 80
    bx = lambda v: bar_x0 + bar_full * v / 100
    step = (bottom - top) / len(rows)
    for i, code in enumerate(rows):
        ry = top + i * step
        text(ax, MARGIN, ry, DEPT_NAME[code], MIN_PT + 2, bold=True, color=INK)
        for j, (m, c) in enumerate((("2025-08", GREY), ("2026-08", GREEN))):
            v = shares.loc[code, m]
            yy = ry + 34 + j * 26
            ax.add_patch(plt.Rectangle((bar_x0, yy), bx(v) - bar_x0, 20, color=c, lw=0, zorder=2))
            text(ax, bx(v) + 8, yy - 2, f"{v:.1f}%", MIN_PT, bold=j == 1, color=INK if j == 1 else INK2)
    ax.plot([bx(TARGET)] * 2, [top + 26, bottom - 6], color=CLAY, lw=1.6, ls=(0, (4, 3)), zorder=4)
    text(ax, bx(TARGET), top - 4, f"{TARGET}% standard", MIN_PT, bold=True, color=CLAY, ha="center")
    save(fig, ax, "3-departments")
    return named.loc[rows, ["2025-08", "2026-08", "over_18_change"]]


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    younger()
    march()
    dept = departments()
    fig, ax = follow_cta(BRAND["linkedin"], BRAND["substack"], BRAND["name"])
    save(fig, ax, "4-follow")
    print(dept.round(1).to_string())
    print("layout problems:", len(PROBLEMS))
    for p in PROBLEMS:
        print("  " + p)
