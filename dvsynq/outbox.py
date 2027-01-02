"""The way from the engine to a window.

Output of a terminal is joined while the window is still busy, so a flood arrives in a few large pieces instead of
thousands of small ones. The window confirms what it has drawn. When too much is waiting, the terminal stops reading from the
server for a moment: the server then waits too, memory stays small, and Ctrl+C works at once. Nothing is ever dropped.
"""
from __future__ import annotations

import asyncio
import collections
import json

PIECE = 256_000           # characters in one message
HIGH, LOW = 200_000, 80_000        # characters of one terminal waiting for the window: stop reading, go on


def times_of(pieces, times) -> list:
    """[[when in ms, length], ...] for text that is sent in one piece."""
    out: list = []
    for s, at in zip(pieces, times):
        ms, size = int(at * 1000), len(s) if s.isascii() else len(s.encode("utf-16-le", "surrogatepass")) // 2
        if out and ms == out[-1][0]:
            out[-1][1] += size
        else:
            out.append([ms, size])
    return out


class Outbox:
    def __init__(self, ws):
        self.ws = ws
        self.queue: collections.deque = collections.deque()       # text, or ["tab id", [pieces], length, [[when in ms, length], ...]]
        self.open: dict[str, list] = {}                             # output that can still be joined, by tab
        self.task = None
        self.flow = False                                           # does this window confirm?
        self.waiting: dict[str, int] = collections.defaultdict(int)

    def out(self, tab: str, text: str, at: float = 0.0) -> None:
        ms, size = int(at * 1000), len(text) if text.isascii() else len(text.encode("utf-16-le", "surrogatepass")) // 2      # as the window counts
        self.waiting[tab] += len(text)
        o = self.open.get(tab)
        if o is not None and o[2] + len(text) <= PIECE:
            o[1].append(text)
            o[2] += len(text)
            if ms == o[3][-1][0]:
                o[3][-1][1] += size
            else:
                o[3].append([ms, size])
        else:
            o = self.open[tab] = [tab, [text], len(text), [[ms, size]]]
            self.queue.append(o)
        self._wake()

    def put(self, data: str) -> None:
        self.open.clear()                 # the order of output and other messages stays as it was
        self.queue.append(data)
        self._wake()

    def ack(self, tab: str, n: int) -> None:
        self.flow = True
        self.waiting[tab] = max(0, self.waiting[tab] - n)

    def _wake(self) -> None:
        if self.task is None or self.task.done():
            self.task = asyncio.ensure_future(self._run())

    async def _run(self) -> None:
        while self.queue and not self.ws.closed:
            x = self.queue.popleft()
            if not isinstance(x, str):
                if self.open.get(x[0]) is x:
                    del self.open[x[0]]
                x = json.dumps({"t": "out", "tab": x[0], "d": "".join(x[1]), "at": x[3]})
            try:
                await self.ws.send_str(x)
            except Exception:             # the window is gone
                self.queue.clear()
                self.open.clear()
                return
