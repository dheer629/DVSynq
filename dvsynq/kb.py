"""Offline knowledge base (local RAG): built-in docs (package kb/), user docs (<data>/kb/), and agent-learned fixes
(<data>/kb/learned/).

* Formats: markdown / text / logs / configs / scripts, plus PDF, DOCX, XLSX, PPTX (text extracted locally and cached in
  <data>/kb/.cache, keyed by size + mtime). Originals are kept as uploaded.
* Chunking: markdown headings -> sections -> ~900-char windows on line boundaries with overlap; every chunk knows its
  start line (and PDF page) so answers can cite `doc:line`.
* Retrieval: pure-python BM25 with light stemming, heading and title boost, best-window excerpts, max 2 chunks per document.
  Works for every script: accents do not matter, Chinese and Japanese are matched by pairs of characters.
* What goes to an AI has private keys and password columns hidden, also when a passage shows only a part of them.
* Files dropped into / removed from the folder are picked up automatically (cheap stat signature on every query).
"""
from __future__ import annotations

import functools
import hashlib
import math
import re
import threading
import time
import unicodedata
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
READER = 2                          # of Office, PDF and image files: a new number reads them again
MAX_LINE = 1500                     # longer physical lines (minified JSON, base64) are cut into pieces for indexing
MAX_FILE = 60 * 1024 * 1024
CHUNK = 900
OVERLAP = 150
HEAD_EXT = {".md", ".txt", ".docx", ".pdf", ".html", ".htm"}          # "# text" is a heading here, in a script it is a comment


def _marks() -> str:
    """Vowel signs and other combining marks (Hindi, Arabic, Thai ...): part of a word, though not a letter for \\w."""
    out, a, last = [], None, -2
    for c in range(0x300, 0x3100):
        if unicodedata.category(chr(c))[0] == "M":
            if c != last + 1:
                if a is not None:
                    out.append((a, last))
                a = c
            last = c
    out.append((a, last))
    return "".join(f"{chr(x)}-{chr(y)}" for x, y in out) + "\u200c\u200d"


MARKS = _marks()
TOKEN = re.compile(rf"[^\W_][\w.\-/{MARKS}]*", re.U)
CJK = re.compile("[\u0e00-\u0eff\u1000-\u109f\u1780-\u17ff\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]+")       # written without spaces
CAMEL = re.compile(r"[A-Z]+(?=[A-Z][a-z])|[A-Z]?[a-z]+|[A-Z]+|\d+")
# OCR look-alike characters: matched as equal inside OCR'd passages only ("kangar0o", "approva1", "CA8")
_OCR_FOLD = str.maketrans({"0": "o", "1": "l", "i": "l", "|": "l", "5": "s", "8": "b", "6": "b", "2": "z", "9": "g", "q": "g"})


def _ocr_fold(s: str) -> str:
    return re.sub(r"[\s\W_]+", "", s.lower()).translate(_OCR_FOLD).replace("rn", "m").replace("vv", "w")
STOP = set("the a an and or of to in on for is are be with this that it as by at from you your can how what why when "
           "use using do does not if then into via was were will would should could i we my our me".split())


@functools.lru_cache(maxsize=100_000)
def _stem(t: str) -> str:
    """node = nodes, policy = policies, run = running, scale = scaled = scaling, stop = stopped."""
    if len(t) < 4 or not (t.isascii() and t.isalpha()):
        return t
    if t.endswith("ies") and len(t) > 4:
        t = t[:-3] + "y"
    elif t.endswith("s") and not t.endswith("ss"):
        t = t[:-1]
    for end in ("ing", "ed"):
        rest = t[:-len(end)]
        if t.endswith(end) and len(rest) >= 3 and re.search("[aeiouy]", rest):
            t = rest
            if len(t) > 3 and t[-1] == t[-2] and t[-1] not in "lsz":
                t = t[:-1]
            break
    return t[:-1] if len(t) > 3 and t.endswith("e") else t


def _plain(s: str) -> str:
    """One way of writing: full-width letters, ligatures, and accents of Latin, Greek and Cyrillic letters."""
    if s.isascii():
        return s
    s = re.sub(r"([\u0000-\u04ff\u1e00-\u1fff])[\u0300-\u036f]+", r"\1", unicodedata.normalize("NFKD", s))
    return unicodedata.normalize("NFC", s)


def _tok(s: str) -> list[str]:
    out = []
    for w in TOKEN.findall(_plain(s)):
        w = w.strip(".-/:")
        t = w.lower()
        if not t or t in STOP:
            continue
        if not t.isascii() and CJK.search(t):
            for run in CJK.findall(t):
                out += [run[i:i + 2] for i in range(max(1, len(run) - 1))]
            t = CJK.sub(" ", t).strip()
            out += [_stem(p) for p in t.split() if p not in STOP]
            continue
        out.append(_stem(t))
        if any(c in t for c in "-/._"):
            out += [_stem(p) for p in re.split(r"[-/._]", t) if p and p not in STOP]
        if w != t and not w.isupper() and w.isascii():
            parts = CAMEL.findall(w)                                    # CrashLoopBackOff: crash loop back off
            if len(parts) > 1 and len(parts) < 9:
                out += [_stem(p.lower()) for p in parts if len(p) > 1]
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
        t = A._pdf_text(data, scans=True)[0]
        if not _has_text(t) and ocr.available():
            t = ocr.pdf_text(data)[0]
        return t
    if ext in BIN_EXT:
        return A._office_text(path.name, data)
    if A.looks_binary(data):
        raise ValueError("binary file (not text) - e.g. an .exe/.zip renamed; not indexed")
    t = A._decode(data).replace("\x00", "")
    if ext in (".html", ".htm"):
        from .mopcheck import _html_text
        return _html_text(t)                              # what a reader sees, without scripts and styles
    return t


def _has_text(t: str) -> bool:
    return bool(re.sub(r"(?m)^--- (?:page|slide) \d+ ---(?: \((?:unreadable|OCR)\))?|^--- sheet \d+ ---.*$", "", t).strip())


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
        self._bad: dict[str, tuple] = {}             # files that cannot be read: not tried again until something changes
        self._retry = 0.0                              # when to try a file again that another program had open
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
                sig.append((str(p), st.st_size, st.st_mtime_ns))
            except OSError:
                pass
        return tuple(sig)

    def _maybe_refresh(self) -> None:
        self._done.wait()
        if time.time() - self._built < 1.0:
            return
        sig = self._signature()
        if sig != self._sig or (self._retry and time.time() > self._retry):
            self.reindex()
        else:
            self._built = time.time()

    @staticmethod
    def _cache_key(p: Path) -> str:
        from . import ocr
        st = p.stat()
        return hashlib.sha1(f"{p}|{st.st_size}|{st.st_mtime}|{ocr.VERSION}|{READER}".encode(), usedforsecurity=False).hexdigest()[:16]

    def _tidy_cache(self) -> None:
        """The text of a document that was deleted or changed does not stay behind."""
        keep = set()
        for f in self._parts:
            if Path(f).suffix.lower() in BIN_EXT:
                try:
                    keep.add(self._cache_key(Path(f)))
                except OSError:
                    return                                     # a file comes or goes right now: next time
        for c in self.cache_dir.glob("*"):
            if c.is_file() and c.stem not in keep:
                c.unlink(missing_ok=True)

    def _text_of(self, p: Path) -> str:
        if p.suffix.lower() not in BIN_EXT:
            return extract_text(p)
        key = self._cache_key(p)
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
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            flag.write_text("1")
            self._ocr_docs.add(str(p))
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        tmp = c.with_suffix(f".{threading.get_ident()}.part")
        tmp.write_text(t, encoding="utf-8")
        tmp.replace(c)                                    # never half a text, also when the PC goes off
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
            chunks, errors, parts, phys, bad, busy = [], {}, {}, {}, {}, False
            sig = self._signature()
            for src, p in self._files():
                doc = self._doc_id(src, p)
                key = None
                try:
                    st = p.stat()
                    key = (st.st_size, st.st_mtime_ns, doc, src)
                    old = None if everything else self._bad.get(str(p))
                    if old and old[0] == key:
                        errors[doc], bad[str(p)] = old[1], old
                        continue
                    part = None if everything else self._parts.get(str(p))
                    if part is None or part[0] != key:
                        part = (key, *self._read_one(src, p, doc))
                except PermissionError:
                    errors[doc], busy = "open in another program, or no permission. DVSynq tries again", True
                    continue
                except Exception as e:                       # noqa: BLE001 - shown in the list of documents
                    errors[doc] = str(e) or type(e).__name__
                    if key and not isinstance(e, OSError):
                        bad[str(p)] = (key, errors[doc])
                    continue
                if part[3]:
                    errors[doc] = part[3]
                    bad[str(p)] = (key, part[3])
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
            self._parts, self._bad = parts, bad
            self._retry = time.time() + 20 if busy else 0.0
            self._tidy_cache()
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
        from .ai.privacy import hide_in_document
        chunks: list[dict] = []
        ext = p.suffix.lower()
        doc_title = p.stem.replace("_", " ") if ext in HEAD_EXT | BIN_EXT else p.name
        front = re.match(r"\ufeff?---\s*\n(.*?)\n---\s*(?:\n|$)", text[:6000], re.S)            # Hugo, Jekyll, Docusaurus, Obsidian
        named = re.search(r"^title:\s*(['\"]?)(.+?)\1\s*$", front.group(1), re.M) if front else None
        heads = self._headings(text) if ext in HEAD_EXT else {}
        m = next((t for lv, t in heads.values() if lv == 1), "")
        if named:
            doc_title = named.group(2)
        elif m:
            doc_title = m
        raw = text.splitlines()
        shown = hide_in_document("\n".join(raw)).split("\n")                  # the same lines, for an AI
        secret = shown != raw and len(shown) == len(raw)
        lines, phys, safe = [], [], []
        for no, ln in enumerate(raw, 1):
            if len(ln) <= MAX_LINE:
                lines.append(ln)
                phys.append(no)
                safe.append(shown[no - 1] if secret else ln)
            else:   # cut giant lines into pieces; every piece remembers its physical line for citations
                sl = shown[no - 1] if secret else ln
                for i in range(0, len(ln), MAX_LINE):
                    end = i + MAX_LINE
                    lines.append(("\u21aa " if i else "") + ln[i:end])
                    phys.append(no)
                    safe.append(lines[-1] if sl == ln else ("\u21aa " if i else "") + sl[i:end if end < len(ln) else None])
        if len(phys) != len(lines) or phys[-1:] != [len(lines)]:
            many = phys
        else:
            many = None
        whole_ocr, scanned = str(p) in self._ocr_docs, False
        name = frozenset(_tok(doc_title))
        # sections start at markdown headings (#..###) or PDF page markers
        starts = [i for i, ln in enumerate(lines) if (heads.get(phys[i], (9, ""))[0] <= 3 and not ln.startswith("\u21aa ")) or MARK.match(ln)]
        if not starts or starts[0] != 0:
            starts = [0] + starts
        page, unit, sheet, columns = None, "page", "", (raw[0].strip() if ext in (".csv", ".tsv") and raw else "")
        for si, a in enumerate(starts):
            b = starts[si + 1] if si + 1 < len(starts) else len(lines)
            sec = lines[a:b]
            if not sec:
                continue
            pm = MARK.match(sec[0])
            if pm:
                unit, page = pm.group(1), pm.group(2)
                page = int(page) if page.isdigit() else page
                rest = sec[0][pm.end():].strip()
                scanned = rest == "(OCR)"
                sheet = f": {rest}" if unit == "sheet" and rest else ""
                if unit == "sheet":
                    columns = next((x for x in sec[1:] if x.strip()), "")
            h = heads.get(phys[a])
            heading = h[1] if h and not pm else (f"{doc_title} ({unit} {page}{sheet})" if page else doc_title)
            for line_no, body in self._windows(sec, a + 1):
                hidden = "\n".join(safe[line_no - 1:line_no + body.count("\n")]) if secret else body
                is_ocr = whole_ocr or scanned
                chunks.append({"doc": doc, "safe": hidden if hidden != body else "", "columns": "" if not columns or columns in body else columns[:600], "source": src, "title": doc_title, "heading": heading, "line": line_no,
                               "page": page, "unit": unit, "text": body, "ext": p.suffix.lower(), "ocr": is_ocr,
                               "tokens": Counter(_tok(heading + " " + heading + " " + body)),
                               # OCR often drops spaces ("walrusscreenshotmarker"): keep a space-free copy for matching
                               "flat": _ocr_fold(heading + " " + body) if is_ocr else ""})
                chunks[-1]["name"] = name
                chunks[-1]["size"] = sum(chunks[-1]["tokens"].values())
        return chunks, many, ""

    @staticmethod
    def _headings(text: str) -> dict[int, tuple[int, str]]:
        """line number -> (level, text). Not the comments in a block of commands."""
        out, fence, before = {}, "", ""
        for no, ln in enumerate(text.splitlines(), 1):
            f = re.match(r"^\s{0,3}(`{3,}|~{3,})", ln)
            if f:
                fence = "" if fence and f.group(1).startswith(fence) else fence or f.group(1)
            elif not fence:
                m = re.match(r"^(#{1,6})\s+(.+?)\s*#*\s*$", ln)
                if m:
                    out[no] = (len(m.group(1)), m.group(2).strip())
                elif re.match(r"^={3,}\s*$", ln) and before.strip() and len(before) < 120 and no - 1 not in out:
                    out[no - 1] = (1, before.strip())
            before = ln
        return out if not fence or out else {n: (len(m.group(1)), m.group(2).strip()) for n, ln in enumerate(text.splitlines(), 1) if (m := re.match(r"^(#{1,6})\s+(.+?)\s*$", ln))}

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

    def search(self, query: str, k: int = 6, source: str = "", hide: bool = False) -> list[dict]:
        """hide=True for an AI: no private keys, no columns of passwords."""
        self._maybe_refresh()
        k = max(1, min(int(k or 6), 50))
        q = _tok(str(query)[:20000])
        if not q:
            return []
        qset = set(q)
        # relevance floor: a passage must cover enough of the question, so one incidental common word ("line", "port")
        # never reaches the model as "evidence"
        need = 1 if len(qset) <= 2 else min(5, math.ceil(0.4 * len(qset)))          # a pasted error has many words that no runbook has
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
        if len(qset) > 12:                              # ... and many that every runbook has: only what is close to the best
            scored = [x for x in scored if x[0] > 0.35 * scored[0][0]]
        out, per_doc, used, same = [], Counter(), [], set()
        for s, c in scored:
            if per_doc[c["doc"]] >= 2:
                continue
            if any(u["doc"] == c["doc"] and abs(u["line"] - c["line"]) < 8 for u in used):   # overlapping window
                continue
            if c["text"] in same:                           # a copy of the same document
                continue
            same.add(c["text"])
            ex, off, best = self._excerpt(c["text"], qset)
            columns = c["columns"]
            if hide and c["safe"]:
                n = ex.count("\n") + 1
                ex = "\n".join(c["safe"].split("\n")[off:off + n])
            used.append(c)
            per_doc[c["doc"]] += 1
            line = c["line"] + best
            pm = self._phys.get(c["doc"])
            if pm and 0 < line <= len(pm):
                line = pm[line - 1]
            loc = (f" ({c['unit']} {c['page']})" if c["page"] else "") + (" [OCR]" if c["ocr"] else "")
            out.append({"doc": c["doc"], "title": c["title"], "heading": c["heading"], "source": c["source"], "ocr": c["ocr"],
                        "line": line, "excerpt_line": c["line"] + off, "page": c["page"], "score": round(s, 2), "excerpt": ex,
                        "cite": f"{c['doc']}:{line}{loc}", **({"columns": columns} if columns else {})})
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

    def read(self, doc: str, start_line: int = 0, lines: int = 0, hide: bool = False) -> str:
        p = self._path(doc)
        text = self._text_of(p)
        if hide:
            from .ai.privacy import hide_in_document
            text = hide_in_document("\n".join(text.splitlines()))
        if start_line or lines:
            ls = text.splitlines()
            a = max(0, (start_line or 1) - 1)
            text = "\n".join(ls[a:a + (lines or 200)])
        return text

    @staticmethod
    def _short(stem: str, size: int = 150) -> str:
        """Short enough for every file system: a letter of another script takes up to four bytes."""
        return stem.encode("utf-8")[:size].decode("utf-8", "ignore").rstrip(" .")

    @classmethod
    def _safe_name(cls, name: str) -> str:
        stem, ext = Path(name).stem, Path(name).suffix.lower()
        stem = re.sub(rf"[^\w.\- {MARKS}]+", "_", stem, flags=re.U).strip(" ._") or "document"
        if re.fullmatch(r"(?i)(con|prn|aux|nul|com\d|lpt\d)(\..*)?", stem):          # names of devices on Windows
            stem = "_" + stem
        return cls._short(stem[:90]) + ext

    def add(self, title: str, content: str, learned: bool = False, tags: list[str] | None = None) -> str:
        title, content = " ".join(str(title or "").split()), str(content or "")
        if not title:
            raise ValueError("Give the article a title.")
        if not content.strip():
            raise ValueError("Write the text of the article.")
        slug = self._short(re.sub(rf"[^\w{MARKS}]+|_+", "-", title).strip("-").lower()[:70]) or "note"
        d = self.learned_dir if learned else self.user_dir
        d.mkdir(parents=True, exist_ok=True)
        if not content.lstrip().startswith("#"):
            content = f"# {title}\n\n" + content
        if tags:
            content += "\n\nTags: " + ", ".join(str(t) for t in tags) + "\n"
        n = 1
        while True:                                     # an article of the same title stays. The same text is not saved twice
            p = d / (f"{slug}.md" if n == 1 else f"{slug}-{n}.md")
            if not p.exists() or p.read_text(encoding="utf-8", errors="replace").rpartition("\n_Saved ")[0] == content:
                break
            n += 1
        content += f"\n_Saved {time.strftime('%Y-%m-%d %H:%M')} by DVSynq{' (Brain)' if learned else ''}_\n"
        p.write_text(content, encoding="utf-8", newline="\n")
        self.reindex()
        return self._doc_id("learned" if learned else "user", p)

    def add_file(self, name: str, data: bytes, folder: str = "", taken: set | None = None) -> dict:
        """Store an uploaded file as-is (PDF/DOCX/... kept in original format) and index it.
        taken: names already used in this upload. They are filled in, and indexing waits for file_result()."""
        name = name.replace("\\", "/")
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
        p = first = d / self._safe_name(name)
        n, changed = 2, first.name.casefold() != (Path(name).stem + ext).casefold()
        # the same name is a new version. Another name that only looks the same after cleaning, or in the same upload, is another file
        while p.exists() and p.read_bytes() != data and (changed or str(p).casefold() in (taken or ())):
            p, n = first.with_name(f"{first.stem} {n}{first.suffix}"), n + 1
        replaced = p.exists() and p.read_bytes() != data
        p.write_bytes(data)
        doc = self._doc_id("user", p)
        if taken is not None:
            taken.add(str(p).casefold())
            return {"doc": doc, "replaced": replaced}
        self.reindex()
        return self.file_result(doc, replaced)

    def file_result(self, doc: str, replaced: bool) -> dict:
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
        key = hashlib.sha1(f"{title}\n{environment}".encode(), usedforsecurity=False).hexdigest()[:12]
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
            if mark.split(" -->")[0] == f"{key} {hashlib.sha1(body.encode(), usedforsecurity=False).hexdigest()}":
                replaced = True                          # same document, untouched since DVSynq wrote it
                break
            n += 1
        text += "\n"
        mark = f"<!-- dvsynq-mop {key} {hashlib.sha1(text.encode(), usedforsecurity=False).hexdigest()} -->\n"
        p.write_bytes((text + mark).encode("utf-8"))
        self.reindex()
        doc = self._doc_id("user", p)
        return {"doc": doc, "path": str(p), "replaced": replaced, "chunks": sum(1 for c in self.chunks if c["doc"] == doc)}

    def delete(self, doc: str) -> None:
        if doc.startswith("builtin:"):
            raise ValueError("built-in docs cannot be deleted")
        self._path(doc).unlink(missing_ok=True)
        self.reindex()
