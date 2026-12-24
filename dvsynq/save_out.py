"""Write exported text where the user wants it: new files in Downloads, a file or folder they choose, or the end of an existing log file."""
from __future__ import annotations

import os
import re
import time
from pathlib import Path

IS_WINDOWS = os.name == "nt"
TEXT = {".log", ".txt", ".md", ".out", ".text", ""}
KINDS = TEXT | {".html", ".json", ".zip"}


class Exists(Exception):
    """The chosen file exists and the user has not said that it may be replaced."""


def clean(name: str, fallback: str = "file") -> str:
    return re.sub(r"[^\w-]+", "_", name, flags=re.ASCII).strip("_")[:60] or fallback


def encode(text: str, bom: bool = False) -> bytes:
    text = text.replace("\r\n", "\n").replace("\n", "\r\n")          # opens well in Notepad and Notepad++
    return text.encode("utf-8-sig" if bom else "utf-8")


def _path(raw: str, kinds: set[str]) -> Path:
    p = Path(os.path.expandvars(os.path.expanduser((raw or "").strip().strip('"'))))
    if not (raw or "").strip():
        raise ValueError("Choose a file first.")
    if not p.is_absolute():
        raise ValueError("Enter the full path, for example C:\\Logs\\shift.log")
    if p.suffix.lower() not in kinds:
        raise ValueError(f"Files of the type {p.suffix} are not written. Use {', '.join(sorted(k for k in kinds if k))}.")
    if not p.parent.is_dir():
        raise ValueError(f"The folder {p.parent} does not exist.")
    if p.is_dir():
        raise ValueError(f"{p} is a folder.")
    return p


def _new_files(folder: Path, files: list[tuple[str, str, bytes]]) -> list[str]:
    stamp, out = time.strftime("%Y%m%d_%H%M%S"), []
    for name, ext, data in files:
        stem = f"dvsynq_{clean(name)}_{stamp}"
        for n in range(1, 1000):
            p = folder / f"{stem}{'' if n == 1 else f'_{n}'}.{ext}"
            try:
                with open(p, "xb") as fh:
                    fh.write(data)
                out.append(str(p))
                break
            except FileExistsError:
                continue
        else:
            raise OSError("no free file name")
    return out


def append(path: Path, text: str) -> None:
    """Add text to the end of a log file, in the encoding the file already has."""
    enc, sep = "utf-8", ""
    if path.exists() and path.stat().st_size:
        with open(path, "rb") as fh:
            head = fh.read(4096)
            fh.seek(max(0, path.stat().st_size - 4))
            tail = fh.read()
        if head[:2] in (b"\xff\xfe", b"\xfe\xff"):
            enc = "utf-16-le" if head[:2] == b"\xff\xfe" else "utf-16-be"
        elif b"\0" in head:
            raise ValueError("This is not a text file.")
        sep = "" if tail.decode(enc, "replace").endswith("\n") else "\n"
    data = (sep + text).replace("\r\n", "\n").replace("\n", "\r\n" if IS_WINDOWS else "\n").encode(enc)
    with open(path, "ab") as fh:
        fh.write(data)


def save(files: list[tuple[str, str, bytes]], to: dict | None = None, text: str = "") -> list[str]:
    """files: [(name, extension, bytes)]. to: {"mode": downloads | file | folder | append, "path", "replace"}. text: what append writes."""
    from .transfer import places
    to = to or {}
    mode = to.get("mode") or "downloads"
    if mode == "downloads":
        return _new_files(Path(places().get("Downloads") or Path.home()), files)
    if mode == "folder":
        p = Path(os.path.expandvars(os.path.expanduser(str(to.get("path") or "").strip().strip('"'))))
        if not str(to.get("path") or "").strip() or not p.is_absolute() or not p.is_dir():
            raise ValueError("Choose an existing folder.")
        return _new_files(p, files)
    if mode == "append":
        p = _path(str(to.get("path") or ""), TEXT)
        append(p, text)
        return [str(p)]
    if mode == "file":
        if len(files) != 1:
            raise ValueError("Choose a folder for several files.")
        raw = str(to.get("path") or "").strip().strip('"')
        p = _path(raw if Path(raw).suffix or not raw else f"{raw}.{files[0][1]}", KINDS)
        if p.exists() and not to.get("replace"):
            raise Exists(str(p))
        p.write_bytes(files[0][2])
        return [str(p)]
    raise ValueError("mode: downloads | file | folder | append")


def terminals(items: list[dict], ext: str = "log", separate: bool = False, heading: bool = True) -> list[tuple[str, str, bytes]]:
    """Output of terminals as files: one each, or all in one."""
    if ext not in ("log", "txt"):
        raise ValueError("format: log | txt")
    if not items:
        raise ValueError("Choose at least one terminal.")
    if separate:
        return [(str(i.get("title") or "terminal"), ext, encode(terminal_text([i], heading))) for i in items]
    return [(str(items[0].get("title") or "terminal") if len(items) == 1 else "terminals", ext, encode(terminal_text(items, heading or len(items) > 1)))]


def terminal_text(items: list[dict], heading: bool = True) -> str:
    out = []
    for i in items:
        body = str(i.get("text") or "").rstrip("\n") + "\n"
        if heading:
            line = "=" * 78
            who = " · ".join(x for x in (str(i.get("title") or "terminal"), str(i.get("host") or ""), time.strftime("%Y-%m-%d %H:%M:%S")) if x)
            body = f"{line}\n{who}\n{line}\n{body}"
        out.append(body)
    return "\n".join(out)
