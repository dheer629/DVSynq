"""What is left of a crash: logs/crash.log. It stays on this PC; DVSynq sends it to nobody."""
from __future__ import annotations

import faulthandler
import json
import os
import sys
import threading
import time
import traceback
from pathlib import Path

_file = None                 # faulthandler writes to it while the program is dying: it stays open


def _died(root: Path) -> bool:
    """runtime.json is removed at every normal end. Still there, and its process gone: the last one did not end by itself."""
    try:
        import psutil
        return not psutil.pid_exists(int(json.loads((root / "runtime.json").read_text(encoding="utf-8")).get("pid") or 0))
    except Exception:                               # noqa: BLE001 - no file, or nonsense in it
        return False


def start(root: Path, version: str) -> str:
    """Call it before the window opens. Returns a sentence when the last run crashed."""
    global _file
    said, log = "", root / "logs" / "crash.log"
    try:
        log.parent.mkdir(parents=True, exist_ok=True)
        if log.exists():
            text = log.read_text(encoding="utf-8", errors="replace")
            last = text[text.rfind("=== start"):]
            if _died(root) and ("Fatal Python error" in last or "fatal exception" in last):       # Windows writes there, too, what a library caught: that alone is no crash
                keep = log.with_name(time.strftime("crash-%Y%m%d-%H%M%S.log", time.localtime(log.stat().st_mtime)))
                os.replace(log, keep)
                said = f"DVSynq ended with an error last time. Your sessions are saved. Details: logs\\{keep.name}"
                for p in sorted(log.parent.glob("crash-*.log"))[:-5]:
                    p.unlink()
            elif len(text) > 1_000_000:
                os.replace(log, log.with_name("crash.log.old"))
        _file = open(log, "a", encoding="utf-8", buffering=1)      # noqa: SIM115
        _file.write(f"=== start {time.strftime('%Y-%m-%d %H:%M:%S')} {version} pid {os.getpid()}\n")
        faulthandler.enable(_file)
    except OSError:
        return said

    def thread(a):
        if a.exc_type is not SystemExit:
            note(f"thread {a.thread.name if a.thread else '?'}", a.exc_type, a.exc_value, a.exc_traceback)
    threading.excepthook = thread
    sys.excepthook = lambda t, v, tb: note("main", t, v, tb)
    return said


def note(where: str, t, v, tb) -> None:
    try:
        _file.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {where}\n{''.join(traceback.format_exception(t, v, tb))}\n")
    except Exception:                               # noqa: BLE001, S110 - a full disk must not make it worse
        pass
