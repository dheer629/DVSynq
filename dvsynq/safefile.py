"""Files that must survive a power cut, a full disk, a virus scanner and a crash.

write()    the new content is on the disk before it takes the place of the old one. A file that another program holds for a moment is tried again.
load()     reads a file. Held by another program: tried again, then an error - never "empty". Damaged: set aside, and the newest good copy is used.
Copies     backups/auto/ has the last saved content of each file, and one copy for each of the last days on which it changed.
"""
from __future__ import annotations

import os
import re
import time
import uuid
from pathlib import Path

TRIES = 12               # with growing pauses: about 4 seconds
DAYS = 7


class Held(OSError):
    """The file is there, but another program does not let DVSynq read it."""


def _again(fn, tries: int = TRIES):
    for n in range(tries):
        try:
            return fn()
        except FileNotFoundError:
            raise
        except PermissionError:                     # Windows: a scanner, a backup or a sync program has it open
            if n == tries - 1:
                raise
            time.sleep(0.05 * (n + 1))


def write(path: Path, text: str, copy: Path | None = None, private: bool = False) -> None:
    """path gets text, or stays as it was. copy: the same content goes there too, afterwards."""
    path = Path(path)
    tmp = path.with_name(f"{path.name}.{uuid.uuid4().hex[:6]}.tmp")
    try:
        with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600 if private else 0o666), "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())                    # without it a power cut can leave a file of the right length, full of zeros
        _again(lambda: os.replace(tmp, path))
    except BaseException:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
        raise
    if copy:
        try:
            copy.parent.mkdir(parents=True, exist_ok=True)
            write(copy, text, private=private)
        except OSError:
            pass                                    # the file itself is safe


def copies(root: Path, name: str) -> list[Path]:
    """Copies of a file, the newest first."""
    d = root / "backups" / "auto"
    days = sorted((p for p in d.glob("*-" + name) if re.fullmatch(r"\d{8}-" + re.escape(name), p.name)), reverse=True) if d.is_dir() else []
    return [p for p in [d / name, *days] if p.exists()]


def keep_day(root: Path, name: str, text: str, days: int = DAYS) -> None:
    """One copy a day, of what DVSynq could read at its start. Nothing changed: no new copy."""
    try:
        d = root / "backups" / "auto"
        old = [p for p in copies(root, name) if p.name != name]
        if old and old[0].read_text(encoding="utf-8") == text:
            return
        d.mkdir(parents=True, exist_ok=True)
        write(d / f"{time.strftime('%Y%m%d')}-{name}", text)
        for p in [p for p in copies(root, name) if p.name != name][days:]:
            p.unlink()
    except (OSError, UnicodeError):
        pass


def _where(e: Exception, raw: bytes) -> str:
    """For people: the line to look at after editing by hand, and no words of a parser."""
    if not raw.strip(b"\0 \r\n\t"):
        return " (it was empty)"
    line = getattr(getattr(e, "problem_mark", None), "line", None)
    line = line + 1 if line is not None else getattr(e, "lineno", None)
    if line:
        return f" (line {line})"
    return f" ({e})" if type(e) is ValueError else ""


def load(root: Path, name: str, parse, tell, days: int = DAYS):
    """parse(text) of root/name, or None when there is no such file. parse raises ValueError (or similar) for content that is not good.
    tell(sentence) is called when something else than the file itself had to be used."""
    p = root / name
    try:
        raw = _again(p.read_bytes)
    except FileNotFoundError:
        return None
    except OSError as e:
        raise Held(f"{p} cannot be read: {e.strerror or e}. Another program may hold it. Nothing was changed. Start DVSynq again in a moment.") from e
    try:
        text = raw.decode("utf-8")
        d = parse(text)
    except Exception as e:                          # noqa: BLE001 - whatever is wrong with it, it is not a file of DVSynq
        bad = p.with_name(f"{p.stem}.corrupt-{int(time.time())}" if p.suffix == ".json" else f"{name}.corrupt-{int(time.time())}")
        _again(lambda: os.replace(p, bad))
        why = _where(e, raw)
        for c in copies(root, name):
            try:
                text = c.read_text(encoding="utf-8")
                d = parse(text)
            except Exception:                       # noqa: BLE001, S112 - this copy is damaged too: the next one
                continue
            when = time.strftime("%Y-%m-%d %H:%M", time.localtime(c.stat().st_mtime))
            write(p, text, private=not days)
            tell(f"{name} was damaged{why}. DVSynq uses its copy of {when}. The damaged file was kept: {bad.name}")
            return d
        tell(f"{name} could not be read{why}. It was set aside as {bad.name}, nothing was deleted")
        return None
    if days:
        keep_day(root, name, text, days)
    return d
