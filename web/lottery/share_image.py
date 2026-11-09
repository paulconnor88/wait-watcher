"""The postcode lottery's one site-wide sharing image (1200 x 630, the Open Graph size): web/assets/share-postcode-lottery.png.

Run when its words change (needs Pillow; the slides venv has it):
    PYTHONPATH=.venv-slides/lib/python3.9/site-packages python3 web/lottery/share_image.py
No figures on it, so it never goes out of date when the data refreshes.
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

P = Path(__file__).resolve().parents[2]
FONTS = P / "design-kit/kit/fonts"
PAPER, INK, INK2, GREEN, CLAY, LINE = "#F7F1E6", "#1F2A26", "#5F5E5A", "#2F6B4F", "#D85A30", "#D3D1C7"


def main():
    W, H, M = 1200, 630, 80
    im = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(im)
    bold = lambda s: ImageFont.truetype(str(FONTS / "Figtree-Bold-static.ttf"), s)
    reg = lambda s: ImageFont.truetype(str(FONTS / "Figtree-Regular-static.ttf"), s)
    d.text((M, 92), "THE POSTCODE LOTTERY", font=bold(26), fill=GREEN)
    y = 140
    for line in ("How long do people wait", "where you live?"):
        d.text((M, y), line, font=bold(76), fill=INK)
        y += 90
    d.text((M, y + 22), "Tests, hospital treatment and GP appointments,", font=reg(34), fill=INK2)
    d.text((M, y + 66), "for every NHS area in England.", font=reg(34), fill=INK2)
    d.line((M, H - 104, W - M, H - 104), fill=LINE, width=2)
    mark = "The Waiting Times"
    d.text((M, H - 84), mark, font=bold(36), fill=INK)
    d.text((M + d.textlength(mark, font=bold(36)), H - 84), ".", font=bold(36), fill=CLAY)
    out = P / "web/assets/share-postcode-lottery.png"
    im.save(out, optimize=True)
    print(out, im.size)


if __name__ == "__main__":
    main()
