"""Text of Word, Excel and PowerPoint files (standard library only).

Headings become Markdown headings, so a search hit knows its section. Table rows stay on one line. Deleted text of tracked
changes is left out: it is not part of the document any more. Sheets have their names, and dates are dates, not numbers.
"""
from __future__ import annotations

import datetime
import io
import posixpath
import re
import zipfile
from xml.etree import ElementTree as ET

from . import guard

MAX_XML = 300 * 1024 * 1024          # one part of a document, unpacked
MAX_TEXT = 40_000_000
OLE = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
DATE_IDS = set(range(14, 23)) | {27, 28, 29, 30, 31, 36, 45, 46, 47, 50, 51, 52, 53, 54, 57, 58}


def _n(el) -> str:
    """Name without the namespace."""
    return el.tag.rpartition("}")[2] if isinstance(el.tag, str) else ""


def _a(el, name: str, default: str = "") -> str:
    """An attribute, with or without a namespace."""
    for k, v in el.attrib.items():
        if k.rpartition("}")[2] == name:
            return v
    return default


class _Zip:
    def __init__(self, data: bytes):
        if data.startswith(OLE):
            raise ValueError("protected with a password, or in the old Office format. Open it in Office and save it without a password as .docx, .xlsx or .pptx")
        try:
            self.z = zipfile.ZipFile(io.BytesIO(data))
        except zipfile.BadZipFile:
            raise ValueError("the Office file is damaged or incomplete") from None
        self.names = set(self.z.namelist())

    def xml(self, name: str):
        if name not in self.names:
            return None
        if self.z.getinfo(name).file_size > MAX_XML:
            raise ValueError("the Office file is too large when unpacked")
        try:
            raw = self.z.read(name)
            try:
                return guard.xml(raw)
            except ET.ParseError as e:
                if "unbound prefix" not in str(e):
                    raise
                return guard.xml(re.sub(rb"(</?|\s)\w+:(?=[\w.]+[\s=/>])", rb"\1", raw))       # written by a tool that forgot the namespaces
        except (ET.ParseError, zipfile.BadZipFile, OSError, EOFError) as e:
            raise ValueError(f"the Office file is damaged ({posixpath.basename(name)}: {e})") from None

    def rels(self, name: str) -> dict[str, tuple[str, str]]:
        """id -> (type, target) of the relations of a part."""
        d, f = posixpath.split(name)
        root = self.xml(f"{d}/_rels/{f}.rels")
        out = {}
        for r in root if root is not None else ():
            t = r.get("Target", "")
            out[r.get("Id", "")] = (r.get("Type", "").rpartition("/")[2], t[1:] if t.startswith("/") else posixpath.normpath(posixpath.join(d, t)))
        return out


# ------------------------------------------------------------------ Word and PowerPoint: paragraphs and tables
_SKIP = {"del", "moveFrom", "delText", "instrText", "delInstrText", "Fallback", "pPr", "rPr", "tblPr", "trPr", "tcPr", "sectPr", "tblGrid", "bodyPr", "lstStyle"}


def _inline(el, boxes: list) -> str:
    out = []
    for c in el:
        n = _n(c)
        if n in _SKIP:
            continue
        if n == "t":
            out.append(c.text or "")
        elif n == "tab" or n == "ptab":
            out.append("\t")
        elif n in ("br", "cr"):
            out.append("\n")
        elif n == "noBreakHyphen":
            out.append("-")
        elif n in ("txbxContent", "txBody"):
            boxes.append(c)
        else:
            out.append(_inline(c, boxes))
    return "".join(out)


def _cell(el) -> str:
    parts: list[str] = []
    _blocks(el, parts, {}, True)
    return re.sub(r"\s*\n\s*", " <br> ", "\n".join(p for p in parts if p.strip()).strip()).replace("|", "\\|")


def _blocks(el, out: list[str], styles: dict[str, int], cell: bool = False) -> None:
    for c in el:
        n = _n(c)
        if n in _SKIP:
            continue
        if n == "p":
            boxes: list = []
            text = _inline(c, boxes).strip("\n")
            level = 0
            for p in c:
                if _n(p) == "pPr" and not cell:
                    for q in p:
                        if _n(q) == "pStyle":
                            level = styles.get(_a(q, "val"), 0) or level
                        elif _n(q) == "outlineLvl" and _a(q, "val").isdigit():
                            level = level or (int(_a(q, "val")) + 1 if int(_a(q, "val")) < 6 else 0)
            if level and text.strip():
                out.append("")
                text = "#" * level + " " + " ".join(text.split())
            out.append(text)
            if level and text.strip():
                out.append("")
            for b in boxes:
                _blocks(b, out, styles, cell)
        elif n == "tbl":
            if out and out[-1].strip() and not cell:
                out.append("")
            for row in c.iter():
                if _n(row) == "tr":
                    cells = [_cell(x) for x in row.iter() if _n(x) == "tc"]
                    if any(x.strip() for x in cells):
                        out.append("; ".join(x for x in cells if x) if cell else "| " + " | ".join(cells) + " |")
            if not cell:
                out.append("")
        else:
            _blocks(c, out, styles, cell)


def _tidy(parts: list[str]) -> str:
    return re.sub(r"\n{3,}", "\n\n", "\n".join(p.rstrip() for p in parts)).strip()


def docx(data: bytes) -> str:
    z = _Zip(data)
    main = next((t for ty, t in z.rels("").values() if ty == "officeDocument"), "") if "_rels/.rels" in z.names else ""
    main = main if main in z.names else "word/document.xml"
    doc = z.xml(main)
    if doc is None:
        raise ValueError("the Word file has no text part")
    styles: dict[str, int] = {}
    st = z.xml(posixpath.join(posixpath.dirname(main), "styles.xml"))
    based = {}
    for s in st if st is not None else ():
        if _n(s) != "style":
            continue
        sid, level = _a(s, "styleId"), 0
        for c in s.iter():
            v = _a(c, "val")
            if _n(c) == "name":
                m = re.fullmatch(r"heading (\d)", v.lower())
                level = min(int(m.group(1)), 6) if m else 1 if v.lower() == "title" else level
            elif _n(c) == "outlineLvl" and v.isdigit() and int(v) < 6:
                level = level or int(v) + 1
            elif _n(c) == "basedOn":
                based[sid] = v
        styles[sid] = level
    for sid in styles:
        p, n = sid, 0
        while not styles.get(p) and p in based and n < 12:
            p, n = based[p], n + 1
        styles[sid] = styles.get(p, 0)
    out: list[str] = []
    _blocks(doc, out, styles)
    extra: list[str] = []
    for ty, part in z.rels(main).values():                          # footnotes, comments, page header and footer: once, at the end
        if ty in ("header", "footer", "footnotes", "endnotes", "comments"):
            root = z.xml(part)
            for item in ([root] if ty in ("header", "footer") else list(root)) if root is not None else ():
                parts: list[str] = []
                _blocks(item, parts, {}, True)
                t = " ".join(" ".join(parts).split())
                line = f"[{ {'footnotes': 'footnote', 'endnotes': 'endnote', 'comments': 'comment'}.get(ty, 'page ' + ty) }] {t}"
                if t and line not in extra:
                    extra.append(line)
    return _tidy(out + ([""] + extra if extra else []))[:MAX_TEXT]


def pptx(data: bytes) -> str:
    z = _Zip(data)
    order = []
    pres, rel = z.xml("ppt/presentation.xml"), z.rels("ppt/presentation.xml")
    for s in pres.iter() if pres is not None else ():
        if _n(s) == "sldId" and s.get(REL + "id") in rel:
            order.append(rel[s.get(REL + "id")][1])
    order = [n for n in order if n in z.names] or sorted((n for n in z.names if re.match(r"ppt/slides/slide\d+\.xml$", n)), key=lambda n: int(re.findall(r"\d+", n)[-1]))
    out = []
    for i, name in enumerate(order, 1):
        parts: list[str] = []
        _blocks(z.xml(name), parts, {})
        for ty, part in z.rels(name).values():
            if ty == "notesSlide" and part in z.names:
                notes: list[str] = []
                for sp in z.xml(part).iter():
                    if _n(sp) == "sp" and any(_n(p) == "ph" and _a(p, "type") == "body" for p in sp.iter()):
                        _blocks(sp, notes, {}, True)
                t = _tidy(notes)
                if t:
                    parts += ["", "Notes: " + t]
        out.append(f"--- slide {i} ---\n" + _tidy([p for p in parts if p.strip()]))
    return "\n\n".join(out)[:MAX_TEXT]


# ------------------------------------------------------------------ Excel
def _col(ref: str) -> int:
    n = 0
    for ch in ref:
        if not ch.isalpha():
            break
        n = n * 26 + ord(ch.upper()) - 64
    return n - 1


def _is_date(code: str) -> bool:
    code = re.sub(r'"[^"]*"|\[(?!h|m|s)[^\]]*\]|\\.|_.|\*.', "", code.lower())
    return bool(re.search(r"[ymdhs]", code)) and "general" not in code


def _date(v: str, base1904: bool) -> str:
    try:
        x = float(v)
        if not 0 <= x < 2958466:
            return v
        if x < 1:
            s = round(x * 86400)
            return f"{s // 3600:02}:{s % 3600 // 60:02}" + (f":{s % 60:02}" if s % 60 else "")
        d = (datetime.datetime(1904, 1, 1) if base1904 else datetime.datetime(1899, 12, 30)) + datetime.timedelta(seconds=round(x * 86400))
        return d.strftime("%Y-%m-%d") + ("" if x == int(x) else d.strftime(" %H:%M") + (f":{d.second:02}" if d.second else ""))
    except (ValueError, OverflowError):
        return v


def xlsx(data: bytes) -> str:
    z = _Zip(data)

    def text(el) -> str:
        return "".join(t.text or "" for c in el for t in ([c] if _n(c) == "t" else c.iter() if _n(c) == "r" else ()) if _n(t) == "t")
    root = z.xml("xl/sharedStrings.xml")
    shared = [text(si) for si in root if _n(si) == "si"] if root is not None else []
    dates, codes, st = set(), {}, z.xml("xl/styles.xml")
    for g in st if st is not None else ():
        if _n(g) == "numFmts":
            codes = {_a(f, "numFmtId"): _is_date(_a(f, "formatCode")) for f in g}
        elif _n(g) == "cellXfs":
            dates = {i for i, x in enumerate(g) if codes.get(_a(x, "numFmtId"), int(_a(x, "numFmtId", "0") or 0) in DATE_IDS)}
    book, rel, sheets, base1904 = z.xml("xl/workbook.xml"), z.rels("xl/workbook.xml"), [], False
    for s in book.iter() if book is not None else ():
        if _n(s) == "sheet" and s.get(REL + "id") in rel and rel[s.get(REL + "id")][1] in z.names:
            sheets.append((s.get("name", ""), rel[s.get(REL + "id")][1]))
        elif _n(s) == "workbookPr":
            base1904 = _a(s, "date1904") in ("1", "true")
    sheets = sheets or [("", n) for n in sorted((n for n in z.names if re.match(r"xl/worksheets/sheet\d+\.xml$", n)), key=lambda n: int(re.findall(r"\d+", n)[-1]))]
    out, size = [], 0
    for i, (name, part) in enumerate(sheets, 1):
        root = z.xml(part)
        if _n(root) != "worksheet":                       # a chart on its own sheet
            continue
        out.append(f"--- sheet {i} ---" + (f" {name}" if name else ""))
        for row in root.iter():
            if _n(row) != "row":
                continue
            cells: list[str] = []
            for c in row:
                if _n(c) != "c":
                    continue
                at, kind, v = _col(_a(c, "r")) if _a(c, "r") else len(cells), _a(c, "t"), ""
                for x in c:
                    if _n(x) == "v":
                        v = x.text or ""
                    elif _n(x) == "is":
                        v = text(x)
                if kind == "s":
                    v = shared[int(v)] if v.isdigit() and int(v) < len(shared) else v
                elif kind == "b":
                    v = {"1": "TRUE", "0": "FALSE"}.get(v, v)
                elif kind in ("", "n") and v and _a(c, "s").isdigit() and int(_a(c, "s")) in dates:
                    v = _date(v, base1904)
                if 0 < at - len(cells) <= 60:
                    cells += [""] * (at - len(cells))
                cells.append(re.sub(r"[\r\n\t]+", " ", v).strip())
            line = "\t".join(cells).rstrip("\t")
            if line.strip():
                out.append(line)
                size += len(line)
                if size > MAX_TEXT:
                    return "\n".join(out)
    return "\n".join(out)


def text(name: str, data: bytes) -> str:
    ext = name.lower().rpartition(".")[2]
    return {"docx": docx, "xlsx": xlsx, "pptx": pptx}[ext](data) if ext in ("docx", "xlsx", "pptx") else ""
