"""Flow view: the three review charts for Macarena (house style, 1080 x 1350), from facts.json.

Run from the project folder, after analyse.py:
    PYTHONPATH=skills/leo-infographic/scripts .venv-slides/bin/python -W ignore out/flow-view/draw.py
Reuses the postcode lottery v2 helpers (headline, footer, save with the layout check). Writes charts/*.png|svg and
charts/alt-text.md.
"""
import importlib.util
import json
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
spec = importlib.util.spec_from_file_location("pl_v2", PROJECT / "out/postcode-lottery/draw_v2.py")
v2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v2)
from slides import canvas, text, plt, INK, INK2, INK3, LINE, GREEN, CLAY, GREY, MARGIN  # noqa: E402

F = json.loads((HERE / "facts.json").read_text())
OUT = HERE / "charts"
RIGHT, LABEL = v2.RIGHT, 18
SRC = "Source: NHS England, Referral to Treatment waiting times (England, commissioner basis), matched to NHS England's published totals."
OTHER = ("Other removals = last month's list + referrals in - seen or treated - this month's list: waits that left without a "
         "recorded treatment (moved, went private, no longer needed it, died, or closed when lists were checked).")
SEEN = "Seen or treated = completed pathways, admitted and non-admitted (including discharged after being seen)."
E = F["england_by_month"]
MONTHS = sorted(E)


def mname(m, long=False):
    import datetime
    d = datetime.date(int(m[:4]), int(m[5:]), 1)
    return d.strftime("%B %Y" if long else "%b %Y")


def england_over_time():
    l12 = F["england_last12"]
    fig, ax = canvas()
    y = v2.headline(ax, "Every month, more join the list than are seen or treated.",
                    "England, waits per month, April 2024 to August 2026. The list falls only because some leave another way.", size=40)
    foot = v2.footer(ax, SEEN, OTHER, SRC)
    x0, x1 = MARGIN + 110, RIGHT - 250
    xs = lambda i: x0 + i / (len(MONTHS) - 1) * (x1 - x0)
    # Panel 1: flows, 0 to 2 million
    top, bot = y + 20, y + 470
    ys = lambda v: bot - v / 2_000_000 * (bot - top)
    for v in (0, 500_000, 1_000_000, 1_500_000, 2_000_000):
        ax.plot([x0, x1], [ys(v)] * 2, color=LINE, lw=1)
        text(ax, x0 - 12, ys(v) - 12, f"{v / 1e6:.1f}m" if v else "0", LABEL, color=INK3, ha="right")
    series = (("referrals_in", INK, "-", "Referrals in"), ("treated", GREEN, "-", "Seen or treated"), ("other_removals", CLAY, "--", "Other removals"))
    for key, c, ls, name in series:
        vals = [E[m][key] for m in MONTHS]
        ax.plot([xs(i) for i in range(len(MONTHS))], [ys(v) for v in vals], color=c, lw=3, ls=ls)
        text(ax, x1 + 14, ys(vals[-1]) - (30 if key == "referrals_in" else 0 if key == "treated" else 14), f"{name}\n{vals[-1] / 1e6:.2f}m",
             LABEL, bold=True, color=c, linespacing=1.1)
    # Panel 2: the list, 6.5 to 8 million
    top2, bot2 = bot + 110, foot - 70
    text(ax, MARGIN, bot + 50, "People waiting (the list)", 22, bold=True, color=INK)
    ys2 = lambda v: bot2 - (v - 6_500_000) / 1_500_000 * (bot2 - top2)
    for v in (6_500_000, 7_000_000, 7_500_000, 8_000_000):
        ax.plot([x0, x1], [ys2(v)] * 2, color=LINE, lw=1)
        text(ax, x0 - 12, ys2(v) - 12, f"{v / 1e6:.1f}m", LABEL, color=INK3, ha="right")
    vals = [E[m]["waiting"] for m in MONTHS]
    ax.plot([xs(i) for i in range(len(MONTHS))], [ys2(v) for v in vals], color=INK, lw=3)
    text(ax, x1 + 14, ys2(vals[-1]) - 14, f"{vals[-1] / 1e6:.2f}m", LABEL, bold=True, color=INK)
    for i in (0, len(MONTHS) - 1):
        text(ax, xs(i), bot2 + 12, mname(MONTHS[i]), LABEL, color=INK3, ha="center")
    v2.save(fig, ax, OUT, "1-england-over-time",
            f"Two line charts for England, April 2024 to August 2026. Top: referrals in (about 1.6 to 1.9 million a month) are above "
            f"waits seen or treated (about 1.3 to 1.7 million) in every month, with other removals of about 0.2 to 0.36 million a month. "
            f"In the last 12 months, {l12['referrals_in']:,} referrals in, {l12['treated']:,} seen or treated and {l12['other_removals']:,} "
            f"other removals. Bottom: the list, from {E['2024-04']['waiting']:,.0f} in April 2024 to {E['2026-08']['waiting']:,.0f} in August 2026.",
            shapes=False, min_label=LABEL)


def months_to_clear():
    rows = sorted([d for d in F["departments"] if d["months_to_clear"] is not None], key=lambda d: -d["months_to_clear"])
    eng = F["england_now"]
    fig, ax = canvas()
    y = v2.headline(ax, "How long each list would take to clear at today's rate.",
                    f"Months to clear, August 2026, with a year earlier marked. England: {eng['months_to_clear']} months "
                    f"({eng['months_to_clear_year_ago']} a year ago).", size=40)
    foot = v2.footer(ax, "Months to clear = people waiting / the average seen or treated a month over the latest three months. "
                     "It's a ratio, not a forecast or a wait: it assumes nobody joins and nobody leaves another way.", SEEN, SRC)
    x0, x1 = MARGIN + 330, RIGHT - 90
    xs = lambda v: x0 + v / 8 * (x1 - x0)
    step = (foot - 40 - y) / len(rows)
    for i, d in enumerate(rows):
        ry = y + i * step
        text(ax, x0 - 16, ry + 2, d["plain"], LABEL, color=INK, ha="right")
        ax.add_patch(plt.Rectangle((x0, ry + 4), xs(d["months_to_clear"]) - x0, step * 0.62, color=INK2, lw=0))
        ax.plot([xs(d["months_to_clear_year_ago"])] * 2, [ry, ry + step * 0.62 + 8], color=CLAY, lw=3)
        text(ax, max(xs(d["months_to_clear"]), xs(d["months_to_clear_year_ago"])) + 12, ry + 2, f"{d['months_to_clear']:.1f}", LABEL,
             bold=True, color=INK)
    text(ax, x0, y - 6 + len(rows) * step, "0", LABEL, color=INK3, ha="center")
    text(ax, xs(8), y - 6 + len(rows) * step, "8 months", LABEL, color=INK3, ha="center")
    kx, ky = x0 + 90, y - 6 + len(rows) * step
    ax.plot([kx, kx], [ky + 2, ky + 26], color=CLAY, lw=3)
    text(ax, kx + 12, ky, "a year earlier", LABEL, color=INK2)
    listed = "; ".join(f"{d['plain'].lower()} {d['months_to_clear']:.1f} ({d['months_to_clear_year_ago']:.1f})" for d in rows)
    v2.save(fig, ax, OUT, "2-months-to-clear",
            f"Bars for {len(rows)} hospital departments, months to clear at today's rate of treatment in August 2026, with a year "
            f"earlier in brackets: {listed}. England {eng['months_to_clear']} ({eng['months_to_clear_year_ago']}).", shapes=False, min_label=LABEL)


def march():
    ms = ["2026-01", "2026-02", "2026-03", "2026-04", "2026-05"]
    typical = statistics.median(E[m]["other_removals"] for m in MONTHS)
    fig, ax = canvas()
    y = v2.headline(ax, "March's fall came mostly from the second plughole.",
                    "England, January to May 2026. More were seen or treated in March than any month since April 2024, "
                    "but other removals jumped too, and April and May took the fall back.", size=40)
    foot = v2.footer(ax, SEEN, OTHER, f"Typical month = the median of other removals, April 2024 to August 2026 ({typical:,.0f}).", SRC)
    x0, x1 = MARGIN + 110, RIGHT - 20
    bw = (x1 - x0) / len(ms)
    panels = (("Other removals", "other_removals", 0, 400_000, CLAY, True), ("Change in the list", "list_change", -150_000, 100_000, INK, False))
    ph = (foot - 60 - y) / 2
    for p, (title, key, lo, hi, colour, typ) in enumerate(panels):
        top = y + 20 + p * (ph + 20) + 50
        bot = top + ph - 110
        text(ax, MARGIN, top - 56, title, 24, bold=True, color=INK)
        ys = lambda v: bot - (v - lo) / (hi - lo) * (bot - top)
        ax.plot([x0, x1], [ys(0)] * 2, color=INK3, lw=1)
        for k, m in enumerate(ms):
            v = E[m][key]
            c = colour if m == "2026-03" else GREY
            ax.add_patch(plt.Rectangle((x0 + k * bw + bw * 0.18, min(ys(0), ys(v))), bw * 0.64, abs(ys(v) - ys(0)), color=c, lw=0))
            sign = "+" if (key == "list_change" and v > 0) else "−" if v < 0 else ""
            text(ax, x0 + k * bw + bw / 2, (ys(v) - 34) if v >= 0 else ys(v) + 6, f"{sign}{abs(v) / 1000:.0f}k", LABEL, bold=True,
                 color=INK, ha="center")
            if p == 1:
                text(ax, x0 + k * bw + bw / 2, bot + 34, mname(m)[:3], LABEL, color=INK3, ha="center")
        if typ:
            ax.plot([x0, x1], [ys(typical)] * 2, color=INK, lw=1.5, ls="--")
            text(ax, x0 - 8, ys(typical) - 12, "typical", LABEL, color=INK2, ha="right")
    v2.save(fig, ax, OUT, "3-march",
            "Two bar charts for England, January to May 2026. Other removals: " +
            ", ".join(f"{mname(m)} {E[m]['other_removals']:,.0f}" for m in ms) + f", against a typical month of {typical:,.0f}. "
            "Change in the list: " + ", ".join(f"{mname(m)} {E[m]['list_change']:+,.0f}" for m in ms) + ".", shapes=False, min_label=LABEL)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    england_over_time(); months_to_clear(); march()
    (OUT / "alt-text.md").write_text("# Alt text, flow view review charts\n\n" + "\n".join(f"- **{k}:** {v}" for k, v in v2.ALT.items()) + "\n")
    print("layout problems:", len(v2.PROBLEMS))
    for p in v2.PROBLEMS:
        print("  " + p)
