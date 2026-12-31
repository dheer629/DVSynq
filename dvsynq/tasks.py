"""Work that goes on by itself. asyncio keeps only a weak reference to a task: without a strong one Python may drop it halfway."""
from __future__ import annotations

import asyncio
import logging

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
