"""Image fixtures for local OCR: real-world shapes of the images ops people keep (terminal screenshots, whiteboard
photos, scanned pages) in every supported format, plus corner cases. Each: (name, bytes, needle phrase or None)."""
from __future__ import annotations

import glob
import io
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont


def _font(size, mono=True):
    pats = ["/usr/share/fonts/**/DejaVuSansMono.ttf", "/usr/share/fonts/**/DejaVuSans.ttf", "/usr/share/fonts/**/*.ttf",
            "C:/Windows/Fonts/consola.ttf", "C:/Windows/Fonts/arial.ttf"]
    for p in pats if mono else pats[1:]:
        f = glob.glob(p, recursive=True)
        if f:
            return ImageFont.truetype(f[0], size)
    return ImageFont.load_default()


def _canvas(lines, size=(1200, 320), bg=(12, 14, 20), fg=(214, 222, 235), fs=22, mono=True):
    im = Image.new("RGB", size, bg)
    d = ImageDraw.Draw(im)
    f = _font(fs, mono)
    for i, ln in enumerate(lines):
        d.text((24, 24 + i * int(fs * 1.9)), ln, fill=fg, font=f)
    return im


def _save(im, fmt, **kw):
    b = io.BytesIO()
    im.save(b, fmt, **kw)
    return b.getvalue()


def make() -> list[tuple[str, bytes, str | None]]:
    random.seed(7)
    out = []
    term = _canvas(["opsuser@alpha9-dir:~$ kubectl -n alpha9-prod-app-1131 get pods",
                    "app-data-fileserver6-0   0/1   CrashLoopBackOff   14   2h",
                    "walrus screenshot marker: scale statefulset app-data-fileserver6"])
    out.append(("terminal_screenshot.png", _save(term, "PNG"), "walrus screenshot marker"))
    wb = _canvas(["CHANGE FREEZE 20-24 DEC", "kangaroo whiteboard: CAB approval needed for BRAVO"], size=(1400, 360),
                 bg=(232, 230, 222), fg=(30, 40, 90), fs=44, mono=False).rotate(2.5, expand=True, fillcolor=(232, 230, 222))
    wb = wb.filter(ImageFilter.GaussianBlur(0.8))
    px = wb.load()
    for _ in range(9000):
        x, y = random.randrange(wb.width), random.randrange(wb.height)
        px[x, y] = tuple(max(0, c - random.randrange(60)) for c in px[x, y])
    out.append(("whiteboard_photo.jpg", _save(wb, "JPEG", quality=72), "kangaroo whiteboard"))
    thin = [f for pat in ("/usr/share/fonts/**/FiraSans-Thin.ttf", "/usr/share/fonts/**/DejaVuSans-ExtraLight.ttf",
                          "C:/Windows/Fonts/segoeuil.ttf") for f in glob.glob(pat, recursive=True)]
    if thin:      # hard case: hairline font + blur + noise + JPEG -> needs the enhanced second OCR pass
        hw = Image.new("RGB", (1400, 360), (232, 230, 222))
        dd = ImageDraw.Draw(hw)
        ft = ImageFont.truetype(thin[0], 44)
        for i, ln in enumerate(["CHANGE FREEZE 20-24 DEC", "wombat thin marker: CAB approval needed for BRAVO"]):
            dd.text((24, 24 + i * 83), ln, fill=(30, 40, 90), font=ft)
        hw = hw.rotate(2.5, expand=True, fillcolor=(232, 230, 222)).filter(ImageFilter.GaussianBlur(0.8))
        px = hw.load()
        for _ in range(9000):
            x, y = random.randrange(hw.width), random.randrange(hw.height)
            px[x, y] = tuple(max(0, c - random.randrange(60)) for c in px[x, y])
        out.append(("whiteboard_thin_font.jpg", _save(hw, "JPEG", quality=72), "wombat thin marker"))
    out.append(("network_diagram.gif", _save(_canvas(["platypus gif: bastion 10.20.30.40 port 2222"], size=(900, 120), bg=(255, 255, 255), fg=(0, 0, 0)).convert("P"), "GIF"), "platypus gif"))
    out.append(("legacy_capture.bmp", _save(_canvas(["narwhal bmp: genericdb failover drill"], size=(900, 120)), "BMP"), "narwhal bmp"))
    out.append(("teams_paste.webp", _save(_canvas(["axolotl webp: rollback helm release 41"], size=(900, 120)), "WEBP", quality=85), "axolotl webp"))
    p1 = _canvas(["SCANNED MOP PAGE 1", "pelican tiff page one: pre-checks"], size=(1000, 200), bg=(255, 255, 255), fg=(0, 0, 0))
    p2 = _canvas(["SCANNED MOP PAGE 2", "flamingo tiff page two: verification"], size=(1000, 200), bg=(255, 255, 255), fg=(0, 0, 0))
    b = io.BytesIO()
    p1.save(b, "TIFF", save_all=True, append_images=[p2])
    out.append(("scanned_mop_2pages.tiff", b.getvalue(), "flamingo tiff page two"))
    out.append(("tiny_crop.png", _save(_canvas(["lemur tiny"], size=(180, 40), fs=14), "PNG"), "lemur tiny"))
    huge = Image.new("RGB", (6000, 4000), (250, 250, 250))
    ImageDraw.Draw(huge).text((300, 300), "gorilla huge photo: node-3 disk full", fill=(0, 0, 0), font=_font(140, False))
    out.append(("huge_phone_photo.jpg", _save(huge, "JPEG", quality=80), "gorilla huge photo"))
    tr = Image.new("RGBA", (900, 120), (0, 0, 0, 0))
    ImageDraw.Draw(tr).text((20, 30), "otter transparent: ingress cert renew", fill=(0, 0, 0, 255), font=_font(30))
    out.append(("transparent_overlay.png", _save(tr, "PNG"), "otter transparent"))
    rot = _canvas(["badger exif: rotated phone picture"], size=(900, 120), bg=(255, 255, 255), fg=(0, 0, 0)).rotate(90, expand=True)
    exif = Image.Exif()
    exif[0x0112] = 6                       # "rotate 90 CW to view" (phone held sideways) -> exif_transpose must fix it
    out.append(("rotated_exif.jpg", _save(rot, "JPEG", exif=exif.tobytes()), "badger exif"))
    out.append(("blank_image.png", _save(Image.new("RGB", (800, 600), (255, 255, 255)), "PNG"), None))
    out.append(("corrupt.png", _save(term, "PNG")[:300], None))
    sc = _canvas(["SCANNED HANDOVER", "heron scanned pdf: DELTA flows stay stopped"], size=(1240, 400), bg=(255, 255, 255), fg=(0, 0, 0), fs=34)
    out.append(("scanned_handover.pdf", _save(sc, "PDF", resolution=150), "heron scanned pdf"))
    return out
