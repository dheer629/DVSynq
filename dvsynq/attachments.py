"""Chat attachments: any file type, screenshots (paste), terminal captures.

Text is extracted locally (logs, configs, CSV/JSON/YAML, .gz, PDF, DOCX/XLSX/PPTX, zip/tar listings,
hexdump for binaries). Images and PDFs can also be sent to vision/document models as-is."""
from __future__ import annotations

import base64
import gzip
import hashlib
import io
import json
import mimetypes
import re
import tarfile
import threading
import time
import uuid
import zipfile
from pathlib import Path

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"}
TEXT_EXT = {".txt", ".log", ".out", ".err", ".csv", ".tsv", ".json", ".yaml", ".yml", ".xml", ".md", ".ini", ".conf",
            ".cfg", ".properties", ".sh", ".bash", ".ps1", ".py", ".js", ".ts", ".go", ".java", ".sql", ".html", ".htm",
            ".toml", ".env", ".pem", ".crt", ".asn", ".asn1", ".tf", ".j2", ".service", ".har", ".jsonl", ".ndjson"}
OFFICE_EXT = {".docx", ".xlsx", ".pptx"}
MAX_STORE = 200 * 1024 * 1024
MAX_TEXT = 3_000_000


def _kind(name: str, data: bytes) -> str:
    ext = Path(name).suffix.lower()
    if ext in IMAGE_EXT or data[:8].startswith(b"\x89PNG") or data[:3] == b"\xff\xd8\xff":
        return "image"
    if ext == ".pdf" or data[:5] == b"%PDF-":
        return "pdf"
    if ext in OFFICE_EXT:
        return "office"
    if ext in (".zip", ".tar", ".tgz") or name.lower().endswith((".tar.gz", ".tar.bz2")) or data[:4] == b"PK\x03\x04":
        return "archive"
    if ext == ".gz" or data[:2] == b"\x1f\x8b":
        return "gzip"
    if ext in TEXT_EXT:
        return "text"
    sample = data[:4096]
    if not sample or (b"\x00" not in sample and sum(32 <= b < 127 or b in (9, 10, 13) for b in sample) / len(sample) > 0.85):
        return "text"
    return "binary"


def _utf16_guess(data: bytes) -> str | None:
    """BOM-less UTF-16 (Notepad++ 'UCS-2 LE/BE' without BOM, some PowerShell output): NULs on every other byte."""
    s = data[:4096]
    if len(s) < 4:
        return None
    even, odd = s[0::2], s[1::2]
    ze, zo = even.count(0) / len(even), odd.count(0) / len(odd)
    if zo > 0.3 and ze < 0.05:
        return "utf-16-le"
    if ze > 0.3 and zo < 0.05:
        return "utf-16-be"
    return None


def _decode(data: bytes) -> str:
    """Decode text the way Notepad++ detects it: BOM (UTF-8 / UTF-16 LE/BE / UTF-32), BOM-less UTF-16, strict UTF-8,
    then ANSI (Windows-1252, the Notepad++ default on Western Windows), with latin-1 as the never-failing last resort."""
    boms = ((b"\xef\xbb\xbf", "utf-8-sig"), (b"\xff\xfe\x00\x00", "utf-32"), (b"\x00\x00\xfe\xff", "utf-32"),
            (b"\xff\xfe", "utf-16"), (b"\xfe\xff", "utf-16"))
    for bom, enc in boms:
        if data.startswith(bom):
            return data.decode(enc, errors="replace")
    g = _utf16_guess(data)
    if g:
        try:
            return data.decode(g)
        except UnicodeDecodeError:
            pass
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        pass
    try:
        return data.decode("cp1252")
    except UnicodeDecodeError:
        return data.decode("latin-1")


def looks_binary(data: bytes) -> bool:
    """True for executables / archives / images renamed to .txt (but not UTF-16 text or a log with a few NULs)."""
    s = data[:8192]
    if not s or s.startswith((b"\xef\xbb\xbf", b"\xff\xfe", b"\xfe\xff")) or _utf16_guess(s):
        return False
    if s.startswith((b"MZ", b"PK\x03\x04", b"\x7fELF", b"\x89PNG", b"\xff\xd8\xff", b"GIF8", b"%PDF", b"\x1f\x8b", b"Rar!", b"7z\xbc\xaf")):
        return True
    ctrl = sum(1 for b in s if b < 32 and b not in (9, 10, 12, 13))
    return ctrl / len(s) > 0.10


def _office_text(name: str, data: bytes) -> str:
    from . import office
    return office.text(name, data)


def _pdf_text(data: bytes, scans: bool = False) -> tuple[str, int]:
    """Text of a PDF with a marker for each page. scans=True also reads pages that are only a picture (local OCR), marked (OCR)."""
    try:
        from pypdf import PdfReader
        from pypdf.errors import PyPdfError
    except ImportError:
        return "(PDF text extraction needs pypdf; the PDF itself is still sent to document-capable models)", 0
    try:
        r = PdfReader(io.BytesIO(data))
        if r.is_encrypted and not r.decrypt(""):
            raise ValueError("the PDF is protected with a password. Save a copy without a password")
        pages = list(r.pages)
    except PyPdfError as e:
        raise ValueError(f"the PDF is damaged or incomplete ({e})") from None
    parts, pictures = [], []
    for i, p in enumerate(pages):
        try:
            t = p.extract_text() or ""
            parts.append(f"--- page {i + 1} ---\n" + t)
            if len(t.strip()) < 20 and _has_picture(p):
                pictures.append(i)
        except Exception:
            parts.append(f"--- page {i + 1} --- (unreadable)")
    if scans and pictures and len(pictures) < len(parts):
        from . import ocr
        if ocr.available():
            for i, t in ocr.pdf_pages(data, pictures).items():
                if len(t.strip()) > len(parts[i].partition("\n")[2].strip()):
                    parts[i] = f"--- page {i + 1} --- (OCR)\n" + t
    return "\n".join(parts), len(parts)


def _has_picture(page) -> bool:
    try:
        x = page["/Resources"]["/XObject"]
        return any(x[n].get("/Subtype") in ("/Image", "/Form") for n in x)
    except Exception:
        return False


def _archive_listing(name: str, data: bytes) -> tuple[str, dict]:
    lines, texts = [], {}
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            for i in z.infolist()[:2000]:
                lines.append(f"{i.file_size:>12}  {i.filename}")
                if not i.is_dir() and i.file_size < 2_000_000 and _kind(i.filename, b"") in ("text",) and len(texts) < 40:
                    texts[i.filename] = _decode(z.read(i))[:200_000]
    except zipfile.BadZipFile:
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:*") as t:
            for m in t.getmembers()[:2000]:
                lines.append(f"{m.size:>12}  {m.name}")
                if m.isfile() and m.size < 2_000_000 and _kind(m.name, b"") == "text" and len(texts) < 40:
                    f = t.extractfile(m)
                    if f:
                        texts[m.name] = _decode(f.read())[:200_000]
    return "\n".join(lines), texts


def _hexdump(data: bytes, n: int = 512) -> str:
    out = []
    for i in range(0, min(len(data), n), 16):
        chunk = data[i:i + 16]
        out.append(f"{i:08x}  {chunk.hex(' '):<47}  {''.join(chr(b) if 32 <= b < 127 else '.' for b in chunk)}")
    return "\n".join(out)


def _image_dims(data: bytes) -> tuple[int, int] | None:
    try:
        from PIL import Image
        with Image.open(io.BytesIO(data)) as im:
            return im.size
    except Exception:
        if data[:8].startswith(b"\x89PNG") and len(data) > 24:
            return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
    return None


class AttachmentStore:
    def __init__(self, root: Path):
        self.dir = root / "attachments"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.index_path = self.dir / "index.json"
        self._lock = threading.Lock()
        try:
            self.index: dict[str, dict] = json.loads(self.index_path.read_text("utf-8"))
        except Exception:
            self.index = {}

    def _save(self):
        tmp = self.index_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.index, indent=1), encoding="utf-8")
        tmp.replace(self.index_path)

    def add(self, name: str, data: bytes, source: str = "upload") -> dict:
        if len(data) > MAX_STORE:
            raise ValueError(f"attachment too large ({len(data) // 1048576} MB > 200 MB)")
        name = Path(name or "file").name or "file"
        aid = "a" + uuid.uuid4().hex[:8]
        kind = _kind(name, data)
        safe = re.sub(r"[^A-Za-z0-9._-]+", "_", name)[:80]
        path = self.dir / f"{aid}_{safe}"
        path.write_bytes(data)
        meta = {"id": aid, "name": name, "size": len(data), "kind": kind, "source": source,
                "mime": mimetypes.guess_type(name)[0] or ("image/png" if kind == "image" else "application/octet-stream"),
                "sha256": hashlib.sha256(data).hexdigest(), "created": time.time(), "file": path.name}
        text, extra = self._extract(name, data, kind)
        if text is not None:
            (self.dir / f"{aid}.txt").write_text(text[:MAX_TEXT], encoding="utf-8")
            meta["text_chars"] = len(text)
            meta["text_lines"] = text.count("\n") + 1
            meta["truncated"] = len(text) > MAX_TEXT
        meta.update(extra)
        with self._lock:
            self.index[aid] = meta
            self._save()
        return meta

    def _extract(self, name: str, data: bytes, kind: str) -> tuple[str | None, dict]:
        try:
            if kind == "text":
                return _decode(data), {}
            if kind == "gzip":
                with gzip.GzipFile(fileobj=io.BytesIO(data)) as g:
                    raw = g.read(50_000_000)               # never more, whatever the file claims
                inner = name[:-3] if name.lower().endswith(".gz") else name
                if name.lower().endswith((".tar.gz", ".tgz")):
                    listing, texts = _archive_listing(name, data)
                    return listing + "".join(f"\n\n===== {k} =====\n{v}" for k, v in texts.items()), {"members": listing.count("\n") + 1}
                return _decode(raw) if _kind(inner, raw) == "text" else _hexdump(raw), {"uncompressed": len(raw)}
            if kind == "pdf":
                t, pages = _pdf_text(data, scans=True)
                meta = {"pages": pages, "mime": "application/pdf"}
                if not re.sub(r"--- page \d+ ---( \((?:unreadable|OCR)\))?", "", t).strip():
                    from . import ocr
                    if ocr.available():
                        try:
                            t, _ = ocr.pdf_text(data)
                            meta["ocr"] = True
                        except Exception as e:
                            meta["ocr_error"] = str(e)[:200]
                return t, meta
            if kind == "office":
                return _office_text(name, data), {}
            if kind == "archive":
                listing, texts = _archive_listing(name, data)
                return ("MEMBERS (size  path):\n" + listing + "".join(f"\n\n===== {k} =====\n{v}" for k, v in texts.items())), \
                    {"members": listing.count("\n") + 1}
            if kind == "image":
                d = _image_dims(data)
                meta = {"width": d[0], "height": d[1]} if d else {}
                from . import ocr
                if ocr.available():
                    try:
                        t = ocr.image_text(data)
                        meta["ocr"] = True
                        return ("OCR text (local):\n" + t) if t else None, meta
                    except Exception as e:
                        meta["ocr_error"] = str(e)[:200]
                return None, meta
            return "BINARY FILE - first 512 bytes:\n" + _hexdump(data), {}
        except Exception as e:
            return f"(could not extract text: {e})", {}

    # ------------------------------------------------------------------ access
    def get(self, aid: str) -> dict:
        m = self.index.get(aid)
        if not m:
            low = (aid or "").lower().lstrip("#")
            m = next((x for x in self.index.values() if x["name"].lower() == low), None)
        if not m:
            raise KeyError(f"attachment '{aid}' not found")
        return m

    def path(self, aid: str) -> Path:
        return self.dir / self.get(aid)["file"]

    def data(self, aid: str) -> bytes:
        return self.path(aid).read_bytes()

    def text(self, aid: str) -> str:
        m = self.get(aid)
        p = self.dir / f"{m['id']}.txt"
        return p.read_text("utf-8") if p.exists() else ""

    def read(self, aid: str, start_line: int = 1, lines: int = 400, grep: str = "", context: int = 0, hide: bool = False) -> dict:
        m = self.get(aid)
        if m["kind"] == "image":
            return {"id": m["id"], "name": m["name"], "kind": "image", "note": "Image - use view_image to look at it."}
        text = self.text(aid)
        if hide:                                           # for an AI: a part of a key or a table does not show what it is
            from .ai.privacy import hide_in_document
            text = hide_in_document(text)
        all_lines = text.splitlines()
        if grep:
            rx = re.compile(grep, re.I)
            hits = [i for i, ln in enumerate(all_lines) if rx.search(ln)]
            keep = sorted({j for i in hits for j in range(max(0, i - context), min(len(all_lines), i + context + 1))})
            out = [f"{j + 1}: {all_lines[j]}" for j in keep][: max(1, lines)]
            return {"id": m["id"], "name": m["name"], "matches": len(hits), "lines": out}
        s = max(1, int(start_line)) - 1
        return {"id": m["id"], "name": m["name"], "total_lines": len(all_lines), "from": s + 1,
                "lines": [f"{s + i + 1}: {ln}" for i, ln in enumerate(all_lines[s:s + lines])]}

    def list(self, ids: list[str] | None = None) -> list[dict]:
        # ids=None -> every stored attachment; a list (even empty) -> only those (a new conversation has none)
        items = [self.index[i] for i in ids if i in self.index] if ids is not None else sorted(self.index.values(), key=lambda m: m["created"])
        return [dict(m) for m in items]

    def delete(self, aid: str) -> None:
        m = self.get(aid)
        for p in (self.dir / m["file"], self.dir / f"{m['id']}.txt"):
            p.unlink(missing_ok=True)
        with self._lock:
            self.index.pop(m["id"], None)
            self._save()

    def data_url(self, aid: str, max_px: int = 1600) -> str:
        m = self.get(aid)
        data = self.data(aid)
        mime = m["mime"] if m["mime"].startswith("image/") else "image/png"
        if m["kind"] == "image":
            try:  # downscale big screenshots (token cost) and normalise exotic formats
                from PIL import Image
                im = Image.open(io.BytesIO(data))
                if max(im.size) > max_px or im.format not in ("PNG", "JPEG", "WEBP", "GIF"):
                    im.thumbnail((max_px, max_px))
                    buf = io.BytesIO()
                    im.convert("RGB").save(buf, "JPEG", quality=88)
                    data, mime = buf.getvalue(), "image/jpeg"
            except Exception:
                pass
        elif m["kind"] == "pdf":
            mime = "application/pdf"
        return f"data:{mime};base64," + base64.b64encode(data).decode()

    def summary_line(self, m: dict) -> str:
        bits = [m["kind"], f"{m['size']:,} bytes"]
        for k in ("text_lines", "pages", "members"):
            if m.get(k):
                bits.append(f"{m[k]} {k.replace('text_', '')}")
        if m.get("width"):
            bits.append(f"{m['width']}x{m['height']}px")
        return f"[attachment {m['id']}] {m['name']} ({', '.join(bits)})"
