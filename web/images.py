"""Make web-sized WebP copies of each theme's images (540 and 1080 wide) into web/img/<theme>/.
Run when a theme's images change (needs Pillow; the site build itself is standard library only):
    .venv-slides/bin/python web/images.py
"""
import re
from pathlib import Path

from PIL import Image

WEB = Path(__file__).resolve().parent
P = WEB.parent
SOURCES = {"postcode-lottery": P / "out/postcode-lottery/charts-v3/feed", "where-england-stands": P / "out/intro-2026/slides-v2"}

for theme, src in SOURCES.items():
    text = (WEB / "content" / f"{theme}.md").read_text()
    names = set(re.findall(r"\]\((\S+?\.png)\)", text)) | set(re.findall(r"card_image: (\S+)", text))
    out = WEB / "img" / theme
    out.mkdir(parents=True, exist_ok=True)
    for name in sorted(names):
        im = Image.open(src / name).convert("RGB")
        for w in (540, 1080):
            im.resize((w, round(im.height * w / im.width)), Image.LANCZOS).save(out / f"{Path(name).stem}-{w}.webp", "WEBP", quality=82, method=6)
        print(theme, name, [f"{(out / f'{Path(name).stem}-{w}.webp').stat().st_size // 1024} KB" for w in (540, 1080)])
