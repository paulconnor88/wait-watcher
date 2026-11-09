"""A release's sharing image (1200 x 630, the Open Graph size): the month and its four headline numbers.

    PYTHONPATH=.venv-slides/lib/python3.9/site-packages python3 web/release_share_image.py data/releases/2026-08.json out.png

Called by web/release_pages.py when it generates a release page. Every number comes from the release file.
"""
import datetime
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

P = Path(__file__).resolve().parents[1]
FONTS = P / "design-kit/kit/fonts"
BG, CARD, BORDER, INK, MUTED, GREEN, CLAY = "#F7F1E6", "#FFFDF8", "#E3D9C6", "#1E1B16", "#5B554B", "#2F6B4F", "#B5542E"


def main(release_path, out_path):
    d = json.loads(Path(release_path).read_text())
    m, s = d["meta"], d["series"]["england"]
    month = datetime.date(int(m["data_month"][:4]), int(m["data_month"][5:]), 1)
    bold = lambda n: ImageFont.truetype(str(FONTS / "Figtree-Bold-static.ttf"), n)
    reg = lambda n: ImageFont.truetype(str(FONTS / "Figtree-Regular-static.ttf"), n)
    W, H, M = 1200, 630, 64
    im = Image.new("RGB", (W, H), BG)
    g = ImageDraw.Draw(im)
    g.text((M, 56), "THE WAITING TIMES · MONTHLY RELEASE", font=bold(24), fill=MUTED)
    g.text((M, 92), f"{month.strftime('%B')}'s waiting times", font=bold(66), fill=INK)
    g.text((M, 176), f"NHS England figures for {month.strftime('%B %Y')}", font=reg(30), fill=MUTED)
    cards = [("Waiting list", f"{s['waits_headline'][-1] / 1e6:.2f}m"),
             ("Under 18 weeks", f"{s['pct_under_18'][-1]:.1f}%"),
             ("Waits over a year", f"{s['over_52'][-1]:,.0f}"),
             ("Tests over six weeks", f"{s['tests_pct_over_6'][-1]:.1f}%")]
    gap = 20
    cw = (W - 2 * M - 3 * gap) / 4
    top, ch = 250, 220
    for i, (label, value) in enumerate(cards):
        x = M + i * (cw + gap)
        g.rounded_rectangle((x, top, x + cw, top + ch), radius=18, fill=CARD, outline=BORDER, width=3)
        g.text((x + 22, top + 26), label, font=reg(24), fill=MUTED)
        size = 54
        while g.textlength(value, font=bold(size)) > cw - 44:
            size -= 2
        g.text((x + 22, top + 80), value, font=bold(size), fill=INK)
    g.text((M, H - 80), "Source NHS England, analysis by The Waiting Times. Waits, not people.", font=reg(24), fill=MUTED)
    g.text((W - M - g.textlength("thewaitingtimes.co.uk", font=bold(24)), H - 80), "thewaitingtimes.co.uk",
           font=bold(24), fill=GREEN)
    im.save(out_path, optimize=True)
    print(f"  sharing image: {out_path}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
