"""Regenerate every icon / installer image from dvsynq/static/logo.svg.

    python tools/make_icons.py        (needs: pip install cairosvg pillow)

Writes assets/dvsynq.png (256), assets/dvsynq.ico (16-256), assets/wizard_large.bmp (164x314) and
assets/wizard_small.bmp (55x58) for the Inno Setup wizard.
"""
import io
from pathlib import Path

import cairosvg
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SVG = (ROOT / "dvsynq" / "static" / "logo.svg").read_bytes()
A = ROOT / "assets"


def render(px: int) -> Image.Image:
    return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=SVG, output_width=px, output_height=px))).convert("RGBA")


big = render(256)
big.save(A / "dvsynq.png")
big.save(A / "dvsynq.ico", sizes=[(s, s) for s in (16, 24, 32, 48, 64, 128, 256)])

# installer wizard: black panel with the logo, white name, the five icon colours as a thin band
W, H = 164, 314
wl = Image.new("RGB", (W, H), (0, 0, 0))
logo = render(120)
wl.paste(logo, ((W - 120) // 2, 70), logo)
band = ["#FFFFFF", "#FF8A00", "#1E88FF", "#22C55E"]
for i, c in enumerate(band):
    wl.paste(Image.new("RGB", (W // len(band) + 1, 6), c), (i * W // len(band), H - 6))
try:
    from PIL import ImageDraw, ImageFont
    d = ImageDraw.Draw(wl)
    try:
        f1, f2 = ImageFont.truetype("DejaVuSans-Bold.ttf", 20), ImageFont.truetype("DejaVuSans.ttf", 10)
    except OSError:
        f1 = f2 = ImageFont.load_default()
    d.text((W // 2, 210), "DVSynq AI", fill="#FFFFFF", font=f1, anchor="mm")
    d.text((W // 2, 234), "Think. Connect. Command.", fill="#FF8A00", font=f2, anchor="mm")
except Exception:
    pass
wl.save(A / "wizard_large.bmp")

ws = Image.new("RGB", (55, 58), (255, 255, 255))
sm = render(52)
ws.paste(sm, (1, 3), sm)
ws.save(A / "wizard_small.bmp")
print("icons written to", A)
