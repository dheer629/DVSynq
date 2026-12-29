"""Local OCR (offline, nothing leaves the PC): images and scanned PDFs -> text.

Engine: RapidOCR (PaddleOCR models on onnxruntime, bundled in the exe). Scanned PDF pages are rendered with pypdfium2.
Everything degrades gracefully: if the packages are missing, available() is False and callers flag the file instead.
"""
from __future__ import annotations

import io
import threading

IMG_EXT = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".tif", ".tiff"}
VERSION = "rapidocr-2"          # part of the KB extraction-cache key (v2: enhanced second pass for hard images)
MIN_CONF = 0.5
_engine = None
_lock = threading.Lock()
_err = ""


def available() -> bool:
    return _get() is not None


def status() -> str:
    return "ready" if available() else f"unavailable ({_err or 'rapidocr-onnxruntime not installed'})"


def _get():
    global _engine, _err
    if _engine is not None:
        return _engine
    with _lock:
        if _engine is None and not _err:
            try:
                from rapidocr_onnxruntime import RapidOCR
                _engine = RapidOCR()
            except Exception as e:          # missing package / model / onnxruntime DLL
                _err = f"{type(e).__name__}: {e}"
    return _engine


def _prep(img):
    """RGB, sensible size: upscale small screenshots (OCR accuracy), downscale huge photos (speed/memory)."""
    from PIL import Image, ImageOps
    try:
        img.seek(0)                      # first frame of GIF / multi-page TIFF handled by caller
    except Exception:
        pass
    img = ImageOps.exif_transpose(img)
    if img.mode in ("RGBA", "LA", "P"):
        bg = Image.new("RGB", img.size, (255, 255, 255))
        rgba = img.convert("RGBA")
        bg.paste(rgba, mask=rgba.split()[-1])
        img = bg
    else:
        img = img.convert("RGB")
    w, h = img.size
    long_side = max(w, h)
    if long_side < 900:
        f = min(3.0, 1400 / max(1, long_side))
        img = img.resize((int(w * f), int(h * f)), Image.LANCZOS)
    elif long_side > 3000:
        f = 3000 / long_side
        img = img.resize((int(w * f), int(h * f)), Image.LANCZOS)
    return img


def _enhance(img):
    """Second pass for hard images (thin fonts, blur, noise, low contrast): grayscale, despeckle, stretch contrast,
    sharpen, upscale. Recovers lines whose strokes the text detector misses (9/9 thin/light fonts vs 5/9 without)."""
    from PIL import Image, ImageFilter, ImageOps
    g = ImageOps.grayscale(img).filter(ImageFilter.MedianFilter(3))
    g = ImageOps.autocontrast(g, cutoff=2).filter(ImageFilter.UnsharpMask(2, 150, 3))   # faint/thin strokes become detectable
    f = 1.5 if max(g.size) * 1.5 <= 4000 else 4000 / max(g.size)
    return g.resize((int(g.width * f), int(g.height * f)), Image.LANCZOS).convert("RGB")


def _confs(result) -> list[float]:
    out = []
    for _, _, c in result or []:
        try:
            out.append(float(c))
        except (TypeError, ValueError):
            pass
    return out


def _ocr_best(eng, img, photo: bool) -> str:
    """Run OCR; when the first pass looks unreliable (photo/scan, low confidence, little text) also run an enhanced
    pass and keep whichever recovered more text."""
    import numpy as np
    res, _ = eng(np.array(img))
    t1 = _lines(res)
    conf = _confs(res)
    avg = sum(conf) / len(conf) if conf else 0.0
    if not (photo or avg < 0.88 or len(t1.replace(" ", "")) < 40):
        return t1
    res2, _ = eng(np.array(_enhance(img)))
    t2 = _lines(res2)
    n1, n2 = len("".join(t1.split())), len("".join(t2.split()))
    return t2 if n2 > n1 * 1.1 else t1


def _lines(result) -> str:
    """Group RapidOCR boxes into reading-order text lines (same row -> one line, left to right)."""
    boxes = []
    for box, text, conf in result or []:
        try:
            conf = float(conf)
        except (TypeError, ValueError):
            conf = 1.0
        if conf < MIN_CONF or not str(text).strip():
            continue
        ys = [p[1] for p in box]
        xs = [p[0] for p in box]
        boxes.append({"y0": min(ys), "y1": max(ys), "x": min(xs), "t": str(text).strip()})
    boxes.sort(key=lambda b: (b["y0"], b["x"]))
    rows: list[list[dict]] = []
    for b in boxes:
        h = b["y1"] - b["y0"]
        for row in rows:
            r0 = sum(x["y0"] for x in row) / len(row)
            r1 = sum(x["y1"] for x in row) / len(row)
            overlap = min(r1, b["y1"]) - max(r0, b["y0"])
            if overlap > 0.5 * min(h, r1 - r0):
                row.append(b)
                break
        else:
            rows.append([b])
    return "\n".join("  ".join(x["t"] for x in sorted(r, key=lambda x: x["x"])) for r in rows)


def image_text(data: bytes, max_frames: int = 10) -> str:
    """OCR an image (all pages of a multi-page TIFF, first frame of an animated GIF)."""
    eng = _get()
    if eng is None:
        raise RuntimeError("local OCR " + status())
    from PIL import Image, UnidentifiedImageError
    try:
        im = Image.open(io.BytesIO(data))
        im.load()
    except (UnidentifiedImageError, OSError, SyntaxError) as e:
        raise ValueError(f"cannot read image (corrupt, truncated or unsupported format): {e}") from None
    frames = getattr(im, "n_frames", 1) if im.format == "TIFF" else 1
    photo = im.format in ("JPEG", "MPO", "WEBP", "TIFF")          # photos / scans: allow the enhanced second pass
    out = []
    for i in range(min(frames, max_frames)):
        im.seek(i)
        t = _ocr_best(eng, _prep(im.copy()), photo)
        out.append(t if frames == 1 else f"--- page {i + 1} ---\n{t}")
    return "\n".join(out).strip()


def pdf_text(data: bytes, max_pages: int = 60) -> tuple[str, int]:
    """OCR a scanned PDF page by page (rendered at ~200 dpi). Returns (text with page markers, pages OCRed)."""
    eng = _get()
    if eng is None:
        raise RuntimeError("local OCR " + status())
    import pypdfium2 as pdfium
    pdf = pdfium.PdfDocument(data)
    n = min(len(pdf), max_pages)
    parts = []
    for i in range(n):
        page = pdf[i]
        img = page.render(scale=200 / 72).to_pil()
        parts.append(f"--- page {i + 1} ---\n" + _ocr_best(eng, _prep(img), True))
        page.close()
    pdf.close()
    return "\n".join(parts), n


def pdf_pages(data: bytes, pages: list[int], max_pages: int = 60) -> dict[int, str]:
    """OCR only these pages (counted from 0): scans between pages that have text."""
    eng = _get()
    if eng is None:
        return {}
    import pypdfium2 as pdfium
    pdf, out = pdfium.PdfDocument(data), {}
    for i in pages[:max_pages]:
        if i < len(pdf):
            page = pdf[i]
            out[i] = _ocr_best(eng, _prep(page.render(scale=200 / 72).to_pil()), True)
            page.close()
    pdf.close()
    return out
