"""Offline knowledge base (local RAG): built-in docs (package kb/), user docs (<data>/kb/), and agent-learned fixes
(<data>/kb/learned/).

* Formats: markdown / text / logs / configs / scripts, plus PDF, DOCX, XLSX, PPTX (text extracted locally and cached in
  <data>/kb/.cache, keyed by size + mtime). Originals are kept as uploaded.
* Chunking: markdown headings -> sections -> ~900-char windows on line boundaries with overlap; every chunk knows its
  start line (and PDF page) so answers can cite `doc:line`.
* Retrieval: pure-python BM25 with light stemming, heading boost, best-window excerpts, max 2 chunks per document.
* Files dropped into / removed from the folder are picked up automatically (cheap stat signature on every query).
"""
from __future__ import annotations

import hashlib
import math
import re
import threading
import time
from collections import Counter
from pathlib import Path

BUILTIN = Path(__file__).parent / "kb"
MARK = re.compile(r"^--- (page|slide|sheet) ?(\d+|[^ ]+?)(?:\.xml)? ---")
TEXT_EXT = {".md", ".txt", ".log", ".csv", ".tsv", ".yaml", ".yml", ".json", ".sh", ".ps1", ".conf", ".cfg", ".ini",
            ".xml", ".html", ".htm", ".properties", ".sql", ".py", ".toml", ".env", ".service", ".j2", ".tf"}
IMG_EXT = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".tif", ".tiff"}
BIN_EXT = {".pdf", ".docx", ".xlsx", ".pptx"} | IMG_EXT
SKIP_EXT = {".exe", ".dll", ".zip", ".7z", ".rar", ".gz", ".tgz", ".msi", ".iso", ".jar", ".class", ".pyc", ".so", ".bin", ".dat",
            ".db", ".sqlite", ".mp4", ".mp3", ".wav", ".avi", ".mov", ".ico", ".ttf", ".woff", ".woff2", ".lnk", ".tmp", ".part"}
MAX_LINE = 1500                     # longer physical lines (minified JSON, base64) are cut into pieces for indexing
MAX_FILE = 60 * 1024 * 1024
CHUNK = 900
OVERLAP = 150
TOKEN = re.compile(r"[^\W_][\w.\-/]*", re.U)
# OCR look-alike characters: matched as equal inside OCR'd passages only ("kangar0o", "approva1", "CA8")
_OCR_FOLD = str.maketrans({"0": "o", "1": "l", "i": "l", "|": "l", "5": "s", "8": "b", "6": "b", "2": "z", "9": "g", "q": "g"})


def _ocr_fold(s: str) -> str:
    return re.sub(r"[\s\W_]+", "", s.lower()).translate(_OCR_FOLD).replace("rn", "m").replace("vv", "w")
STOP = set("the a an and or of to in on for is are be with this that it as by at from you your can how what why when "
           "use using do does not if then into via was were will would should could i we my our me".split())


def _stem(t: str) -> str:
    if len(t) > 5 and t.endswith("ing"):
        return t[:-3]
    if len(t) > 4 and t.endswith("ed"):
        return t[:-2]
    if len(t) > 4 and t.endswith("es") and not t.endswith("ses"):
        return t[:-2]
    if len(t) > 3 and t.endswith("s") and not t.endswith("ss"):
        return t[:-1]
    return t


def _tok(s: str) -> list[str]:
    out = []
    for t in TOKEN.findall(s.lower()):
        t = t.strip(".-/:")
        if not t or t in STOP:
            continue
        out.append(_stem(t))
        if any(c in t for c in "-/.:"):
            out += [_stem(p) for p in re.split(r"[-/.:]", t) if p and p not in STOP]
    return out


def extract_text(path: Path) -> str:
    """Text of any supported file: Notepad++-style text in any encoding / EOL, PDF (OCR when scanned),
    DOCX/XLSX/PPTX, images (local OCR)."""
    from . import attachments as A
    from . import ocr
    ext = path.suffix.lower()
    data = path.read_bytes()
    if ext in IMG_EXT:
        return ocr.image_text(data)                       # raises if OCR is not installed -> flagged
    if ext == ".pdf":
        t = A._pdf_text(data)[0]
        if not _has_text(t) and ocr.available():
            t = ocr.pdf_text(data)[0]
        return t
    if ext in BIN_EXT:
        return A._office_text(path.name, data)
    if A.looks_binary(data):
        raise ValueError("binary file (not text) - e.g. an .exe/.zip renamed; not indexed")
    return A._decode(data).replace("\x00", "")


def _has_text(t: str) -> bool:
    return bool(re.sub(r"--- (page|slide) \d+ ---( \(unreadable\))?", "", t).strip())


def _is_text_file(p: Path) -> bool:
    """Files without a known extension (hosts, *.bak, *.log.1, *.out, *.nfo...) are indexed when the content is text."""
    try:
        with p.open("rb") as f:
            head = f.read(8192)
    except OSError:
        return False
    from .attachments import looks_binary
    return bool(head) and not looks_binary(head)


class KnowledgeBase:
    def __init__(self, data_root: Path, later: bool = False):
        """later=True reads the documents in the background. Whoever needs them first waits for them."""
        self._done = threading.Event()
        self._parts: dict[str, tuple] = {}          # what was read from each file, by path: only changed files are read again
        self.user_dir = data_root / "kb"
        self.learned_dir = self.user_dir / "learned"
        self.cache_dir = self.user_dir / ".cache"
        self.learned_dir.mkdir(parents=True, exist_ok=True)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._ocr_docs: set[str] = set()
        self._phys: dict[str, list[int]] = {}
        self._sig: tuple = ()
        self._built = 0.0
        self._chunks: list[dict] = []
        self._errors: dict[str, str] = {}
        self.idf: dict[str, float] = {}
        self.avgdl = 0.0
        if later:
            threading.Thread(target=self._first, daemon=True, name="documents").start()
        else:
            self.reindex()

    def _first(self) -> None:
        try:
            self.reindex()
        finally:
            self._done.set()

    @property
    def ready(self) -> bool:
        return self._done.is_set()

    @property
    def chunks(self) -> list[dict]:
        self._done.wait()
        return self._chunks

    @property
    def errors(self) -> dict[str, str]:
        self._done.wait()
        return self._errors

    # ------------------------------------------------------------------ files
    def _files(self) -> list[tuple[str, Path]]:
        out = []
        for src, d in (("builtin", BUILTIN), ("user", self.user_dir)):
            if not d.exists():
                continue
            for p in sorted(d.rglob("*")):
                if not p.is_file() or ".cache" in p.parts or p.name.startswith("~$"):
                    continue
                ext = p.suffix.lower()
                if ext in SKIP_EXT:
                    continue
                if ext in TEXT_EXT | BIN_EXT or _is_text_file(p):
                    out.append(("learned" if "learned" in p.relative_to(d).parts else src, p))
        return out

    def _signature(self) -> tuple:
        sig = []
        for _, p in self._files():
            try:
                st = p.stat()
                sig.append((str(p), st.st_size, int(st.st_mtime)))
            except OSError:
                pass
        return tuple(sig)

    def _maybe_refresh(self) -> None:
        self._done.wait()
        if time.time() - self._built < 1.0:
            return
        sig = self._signature()
        if sig != self._sig:
            self.reindex()
        else:
            self._built = time.time()

    def _text_of(self, p: Path) -> str:
        if p.suffix.lower() not in BIN_EXT:
            return extract_text(p)
        from . import ocr
        st = p.stat()
        key = hashlib.sha1(f"{p}|{st.st_size}|{st.st_mtime}|{ocr.VERSION}".encode()).hexdigest()[:16]
        c = self.cache_dir / f"{key}.txt"
        flag = self.cache_dir / f"{key}.ocr"
        if c.exists():
            if flag.exists():
                self._ocr_docs.add(str(p))
            return c.read_text(encoding="utf-8", errors="replace")
        from . import attachments as A
        t = extract_text(p)
        ext = p.suffix.lower()
        if ext in IMG_EXT or (ext == ".pdf" and not _has_text(A._pdf_text(p.read_bytes())[0]) and _has_text(t)):
            flag.write_text("1")
            self._ocr_docs.add(str(p))
        c.write_text(t, encoding="utf-8")
        return t

    # ------------------------------------------------------------------ index
    @staticmethod
    def _windows(lines: list[str], first_line: int) -> list[tuple[int, str]]:
        """Split a section into ~CHUNK-char windows on line boundaries with ~OVERLAP chars of overlap."""
        out, i = [], 0
        while i < len(lines):
            size, j = 0, i
            while j < len(lines) and (size < CHUNK or j == i):
                size += len(lines[j]) + 1
                j += 1
            text = "\n".join(lines[i:j])
            if text.strip():
                out.append((first_line + i, text))
            if j >= len(lines):
                break
            back, k = 0, j
            while k > i + 1 and back < OVERLAP:
                k -= 1
                back += len(lines[k]) + 1
            i = max(k, i + 1)
        return out

    def reindex(self, everything: bool = False) -> int:
        """Read new and changed files. everything=True reads all of them again."""
        with self._lock:
            chunks, errors, parts, phys = [], {}, {}, {}
            sig = self._signature()
            for src, p in self._files():
                doc = self._doc_id(src, p)
                try:
                    st = p.stat()
                    key = (st.st_size, st.st_mtime_ns, doc, src)
                    part = None if everything else self._parts.get(str(p))
                    if part is None or part[0] != key:
                        part = (key, *self._read_one(src, p, doc))
                except Exception as e:
                    errors[doc] = str(e)
                    continue
                if part[3]:
                    errors[doc] = part[3]              # not kept: OCR or a reader may be installed later
                    continue
                parts[str(p)] = part
                chunks += part[1]
                if part[2]:
                    phys[doc] = part[2]
            n = len(chunks) or 1
            df = Counter()
            for c in chunks:
                df.update(c["tokens"].keys())
            self._phys = phys
            self._chunks = chunks
            self.avgdl = sum(c["size"] for c in chunks) / n
            self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}
            self._errors = errors
            self._parts = parts
            self._sig = sig
            self._built = time.time()
            self._done.set()
            return len(chunks)

    def _read_one(self, src: str, p: Path, doc: str) -> tuple[list[dict], list[int] | None, str]:
        """(passages, physical line numbers if they differ, why it cannot be read)"""
        if p.stat().st_size > MAX_FILE:
            raise ValueError(f"file larger than {MAX_FILE // 1048576} MB")
        text = self._text_of(p)
        if not _has_text(text):
            ext = p.suffix.lower()
            return [], None, ("empty file" if not p.stat().st_size or ext not in BIN_EXT else
                              "no readable text found (OCR found nothing)" if ext in IMG_EXT else
                              "no extractable text - scanned/image-only document and local OCR is " + __import__("dvsynq.ocr", fromlist=["x"]).status())
        chunks: list[dict] = []
        doc_title = p.stem.replace("_", " ")
        front = re.match(r"\ufeff?---\s*\n(.*?)\n---\s*(?:\n|$)", text[:6000], re.S)            # Hugo, Jekyll, Docusaurus, Obsidian
        named = re.search(r"^title:\s*(['\"]?)(.+?)\1\s*$", front.group(1), re.M) if front else None
        m = re.search(r"^#\s+(.+)$", text, re.M)
        if named:
            doc_title = named.group(2)
        elif m:
            doc_title = m.group(1).strip()
        lines, phys = [], []
        for no, ln in enumerate(text.splitlines(), 1):
            if len(ln) <= MAX_LINE:
                lines.append(ln)
                phys.append(no)
            else:   # cut giant lines into pieces; every piece remembers its physical line for citations
                for i in range(0, len(ln), MAX_LINE):
                    lines.append(("\u21aa " if i else "") + ln[i:i + MAX_LINE])
                    phys.append(no)
        if len(phys) != len(lines) or phys[-1:] != [len(lines)]:
            many = phys
        else:
            many = None
        is_ocr = str(p) in self._ocr_docs
        name = frozenset(_tok(doc_title))
        # sections start at markdown headings (#..###) or PDF page markers
        starts = [i for i, ln in enumerate(lines) if re.match(r"^#{1,3}\s+\S", ln) or MARK.match(ln)]
        if not starts or starts[0] != 0:
            starts = [0] + starts
        page, unit = None, "page"
        for si, a in enumerate(starts):
            b = starts[si + 1] if si + 1 < len(starts) else len(lines)
            sec = lines[a:b]
            if not sec:
                continue
            pm = MARK.match(sec[0])
            if pm:
                unit, page = pm.group(1), pm.group(2)
                page = int(page) if page.isdigit() else page
            h = re.match(r"^#{1,3}\s+(.+)$", sec[0])
            heading = h.group(1).strip() if h else (f"{doc_title} ({unit} {page})" if page else doc_title)
            for line_no, body in self._windows(sec, a + 1):
                chunks.append({"doc": doc, "source": src, "title": doc_title, "heading": heading, "line": line_no,
                               "page": page, "unit": unit, "text": body, "ext": p.suffix.lower(), "ocr": is_ocr,
                               "tokens": Counter(_tok(heading + " " + heading + " " + body)),
                               # OCR often drops spaces ("walrusscreenshotmarker"): keep a space-free copy for matching
                               "flat": _ocr_fold(heading + " " + body) if is_ocr else ""})
                chunks[-1]["name"] = name
                chunks[-1]["size"] = sum(chunks[-1]["tokens"].values())
        return chunks, many, ""

    def _doc_id(self, src: str, p: Path) -> str:
        base = BUILTIN if src == "builtin" else self.user_dir
        return f"{src if src != 'learned' else 'user'}:{p.relative_to(base).as_posix()}"

    # ------------------------------------------------------------------ search
    @staticmethod
    def _excerpt(text: str, q: set[str], width: int = 700) -> tuple[str, int, int]:
        """Window of `text` around the lines that match the query best -> (excerpt, start offset, best-line offset)."""
        lines = text.splitlines() or [text]
        def score(ln: str) -> float:
            n = len(q & set(_tok(ln)))
            if n:
                return n
            flat = _ocr_fold(ln)                            # OCR text with merged words / look-alike chars
            return 0.8 * sum(1 for t in q if len(t) >= 3 and _ocr_fold(t) in flat)
        scores = [score(ln) for ln in lines]
        best, best_i = -1, 0
        for i in range(len(lines)):
            s, size, j = 0, 0, i
            while j < len(lines) and size < width:
                s += scores[j]
                size += len(lines[j]) + 1
                j += 1
            if s > best:
                best, best_i = s, i
        # start a couple of lines before the first hit for context
        i = best_i
        while i > 0 and scores[i] == 0 and i < len(lines) - 1:
            i += 1
        i = max(0, i - 2)
        out, size, j = [], 0, i
        while j < len(lines) and size < width:
            out.append(lines[j])
            size += len(lines[j]) + 1
            j += 1
        window = range(i, j)
        top = max(window, key=lambda x: (scores[x], -x)) if len(window) else i
        return "\n".join(out), i, top

    def search(self, query: str, k: int = 6, source: str = "") -> list[dict]:
        self._maybe_refresh()
        q = _tok(query)
        if not q:
            return []
        qset = set(q)
        # relevance floor: a passage must cover enough of the question, so one incidental common word ("line", "port")
        # never reaches the model as "evidence"
        need = 1 if len(qset) <= 2 else math.ceil(0.4 * len(qset))
        n_chunks = len(self.chunks) or 1
        qfold = {t: _ocr_fold(t) for t in qset}
        k1, b = 1.5, 0.75
        scored = []
        with self._lock:
            for c in self._chunks:
                if source and c["source"] != source:
                    continue
                tf = c["tokens"]
                dl = c["size"] or 1
                s, matched = 0.0, 0
                flat = c.get("flat")
                for t in qset:
                    f = tf.get(t, 0)
                    w = 1.0
                    if not f and flat and len(t) >= 3 and qfold[t] in flat:   # OCR: merged words / look-alike chars
                        f, w = 1, 0.8
                    if f:
                        matched += 1
                        s += w * self.idf.get(t, math.log(1 + n_chunks)) * f * (k1 + 1) / (f + k1 * (1 - b + b * dl / self.avgdl))
                if not s or matched < need:
                    continue
                s *= 1 + 0.5 * (matched / len(qset)) ** 2      # reward chunks that cover more of the question
                if qset & c["name"]:                            # the question is the title of the document, or most of it
                    s *= 1 + 0.8 * (len(qset & c["name"]) / len(qset | c["name"])) ** 2
                if c["source"] == "learned":
                    s *= 1.15
                elif c["source"] == "user":       # the user's own runbooks are authoritative for their environment
                    s *= 1.1
                scored.append((s, c))
        scored.sort(key=lambda x: -x[0])
        out, per_doc, used = [], Counter(), []
        for s, c in scored:
            if per_doc[c["doc"]] >= 2:
                continue
            if any(u["doc"] == c["doc"] and abs(u["line"] - c["line"]) < 8 for u in used):   # overlapping window
                continue
            ex, off, best = self._excerpt(c["text"], qset)
            used.append(c)
            per_doc[c["doc"]] += 1
            line = c["line"] + best
            pm = self._phys.get(c["doc"])
            if pm and 0 < line <= len(pm):
                line = pm[line - 1]
            loc = (f" ({c['unit']} {c['page']})" if c["page"] else "") + (" [OCR]" if c["ocr"] else "")
            out.append({"doc": c["doc"], "title": c["title"], "heading": c["heading"], "source": c["source"], "ocr": c["ocr"],
                        "line": line, "excerpt_line": c["line"] + off, "page": c["page"], "score": round(s, 2), "excerpt": ex,
                        "cite": f"{c['doc']}:{line}{loc}"})
            if len(out) >= k:
                break
        return out

    # ------------------------------------------------------------------ docs
    def list_docs(self) -> list[dict]:
        self._maybe_refresh()
        docs: dict[str, dict] = {}
        for c in self.chunks:
            d = docs.setdefault(c["doc"], {"doc": c["doc"], "title": c["title"], "source": c["source"], "sections": 0, "ext": c["ext"], "ocr": c["ocr"]})
            d["sections"] += 1
        for doc, err in self.errors.items():
            docs.setdefault(doc, {"doc": doc, "title": doc.split(":", 1)[1], "source": doc.split(":", 1)[0], "sections": 0, "error": err})
        return sorted(docs.values(), key=lambda d: ({"builtin": 0, "user": 1, "learned": 2}.get(d["source"], 3), d["title"].lower()))

    def stats(self) -> dict:
        self._maybe_refresh()
        docs = self.list_docs()
        return {"documents": len(docs), "chunks": len(self.chunks), "user_documents": sum(1 for d in docs if d["source"] != "builtin"),
                "errors": self.errors, "folder": str(self.user_dir)}

    def _path(self, doc: str) -> Path:
        src, _, rel = doc.partition(":")
        if src not in ("builtin", "user") or not rel:
            raise ValueError("bad doc id")
        base = (BUILTIN if src == "builtin" else self.user_dir).resolve()
        p = (base / rel).resolve()
        if not p.is_relative_to(base) or ".cache" in p.relative_to(base).parts:
            raise ValueError("bad doc path")
        if not p.is_file():
            raise FileNotFoundError(doc)
        return p

    def read(self, doc: str, start_line: int = 0, lines: int = 0) -> str:
        p = self._path(doc)
        text = self._text_of(p)
        if start_line or lines:
            ls = text.splitlines()
            a = max(0, (start_line or 1) - 1)
            text = "\n".join(ls[a:a + (lines or 200)])
        return text

    @staticmethod
    def _safe_name(name: str) -> str:
        stem, ext = Path(name).stem, Path(name).suffix.lower()
        stem = re.sub(r"[^\w.\- ]+", "_", stem, flags=re.U).strip(" ._") or "document"
        return stem[:90] + ext

    def add(self, title: str, content: str, learned: bool = False, tags: list[str] | None = None) -> str:
        slug = re.sub(r"[^A-Za-z0-9]+", "-", title).strip("-").lower()[:70] or "note"
        d = self.learned_dir if learned else self.user_dir
        p = d / f"{slug}.md"
        if not content.lstrip().startswith("#"):
            content = f"# {title}\n\n" + content
        if tags:
            content += "\n\nTags: " + ", ".join(tags) + "\n"
        content += f"\n_Saved {time.strftime('%Y-%m-%d %H:%M')} by DVSynq{' (Brain)' if learned else ''}_\n"
        p.write_text(content, encoding="utf-8")
        self.reindex()
        return self._doc_id("learned" if learned else "user", p)

    def add_file(self, name: str, data: bytes, folder: str = "") -> dict:
        """Store an uploaded file as-is (PDF/DOCX/... kept in original format) and index it."""
        ext = Path(name).suffix.lower()
        from .attachments import looks_binary
        if ext in SKIP_EXT or (ext not in TEXT_EXT | BIN_EXT and (not data or looks_binary(data))):
            raise ValueError(f"unsupported file type {ext or '(no extension)'}: not a text document, PDF, Office file or image")
        if ext in TEXT_EXT and data and looks_binary(data):
            raise ValueError("binary file (not text) - e.g. an .exe/.zip renamed to " + ext)
        if len(data) > MAX_FILE:
            raise ValueError(f"file larger than {MAX_FILE // 1048576} MB")
        d = self.user_dir
        if folder:
            sub = re.sub(r"[^\w\- /]+", "_", folder).strip(" /")
            d = (self.user_dir / sub).resolve()
            if not d.is_relative_to(self.user_dir.resolve()):
                raise ValueError("bad folder")
            d.mkdir(parents=True, exist_ok=True)
        p = d / self._safe_name(name)
        replaced = p.exists()
        p.write_bytes(data)
        self.reindex()
        doc = self._doc_id("user", p)
        n = sum(1 for c in self.chunks if c["doc"] == doc)
        return {"doc": doc, "chunks": n, "error": self.errors.get(doc, ""), "replaced": replaced,
                "ocr": any(c["ocr"] for c in self.chunks if c["doc"] == doc)}

    def add_mop(self, mop: dict) -> dict:
        """File a MOP in kb/MOP (the local RAG folder) as one searchable Markdown article.
        Creating the same MOP again (title + environment) replaces its article, so search never cites an outdated
        version. An article the user has edited is left alone and the new one gets a number."""
        from . import mop as mopmod
        m = mopmod.normalize(mop)
        return self._file_article("MOP", m["title"], m["environment"], mopmod.to_md(m))

    def add_cheatsheet(self, cheatsheet: dict) -> dict:
        """File a user cheat sheet in kb/Cheatsheets, with the same replace-or-number rules as add_mop."""
        from . import cheatsheet as csmod
        c = csmod.normalize(cheatsheet)
        return self._file_article("Cheatsheets", c["title"], c["environment"], csmod.to_md(c))

    def _file_article(self, folder: str, title: str, environment: str, markdown: str) -> dict:
        key = hashlib.sha1(f"{title}\n{environment}".encode()).hexdigest()[:12]
        text = markdown.replace("\r\n", "\n").rstrip() + "\n"
        d = self.user_dir / folder
        d.mkdir(parents=True, exist_ok=True)
        stem = Path(self._safe_name(title.replace(".", "_") + ".md")).stem
        n, replaced = 1, False
        while True:
            p = d / (f"{stem}.md" if n == 1 else f"{stem} {n}.md")
            if not p.exists():
                break
            body, _, mark = p.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n").rpartition("<!-- dvsynq-mop ")
            if mark.split(" -->")[0] == f"{key} {hashlib.sha1(body.encode()).hexdigest()}":
                replaced = True                          # same document, untouched since DVSynq wrote it
                break
            n += 1
        text += "\n"
        mark = f"<!-- dvsynq-mop {key} {hashlib.sha1(text.encode()).hexdigest()} -->\n"
        p.write_bytes((text + mark).encode("utf-8"))
        self.reindex()
        doc = self._doc_id("user", p)
        return {"doc": doc, "path": str(p), "replaced": replaced, "chunks": sum(1 for c in self.chunks if c["doc"] == doc)}

    def delete(self, doc: str) -> None:
        if doc.startswith("builtin:"):
            raise ValueError("built-in docs cannot be deleted")
        self._path(doc).unlink(missing_ok=True)
        self.reindex()
