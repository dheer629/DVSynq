"""Work that goes on by itself. asyncio keeps only a weak reference to a task: without a strong one Python may drop it halfway."""
from __future__ import annotations

import asyncio
import logging
import logging.handlers
from pathlib import Path

_running: set = set()


def _done(task) -> None:
    _running.discard(task)
    if not task.cancelled() and (e := task.exception()):
        logging.getLogger("dvsynq").error("background work failed: %s: %s", type(e).__name__, e, exc_info=e)


def background(coro) -> asyncio.Task:
    task = asyncio.ensure_future(coro)
    _running.add(task)
    task.add_done_callback(_done)
    return task


def write_errors_to(folder: Path) -> None:
    """Mistakes of the program go to logs/errors.log (1 MB at most). The window has no console where anybody could see them."""
    log = logging.getLogger("dvsynq")
    for h in [h for h in log.handlers if getattr(h, "dvsynq", False)]:
        log.removeHandler(h)
        h.close()
    h = logging.handlers.RotatingFileHandler(folder / "errors.log", maxBytes=500_000, backupCount=1, encoding="utf-8", delay=True)
    h.dvsynq = True                                       # type: ignore[attr-defined]
    h.setLevel(logging.ERROR)
    h.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
    log.addHandler(h)
