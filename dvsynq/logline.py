"""What a log file gets: the lines as they stood on the screen when they were finished, each with the time of that moment.

A terminal does not send lines. A typing mistake comes as letter, backspace, letter; a progress bar as "10%", back to the start, "20%";
a long command returns to the left edge at every screen width. Written down as it arrives, that is not readable.
The time of a line is the time when it was finished: for a command the moment of Enter, and not when its prompt appeared.
"""
from __future__ import annotations

import datetime as dt
import re

COLOUR = re.compile(r"\x1b\[[0-9;:]*m|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b[PX^_][^\x1b]*\x1b\\")
CODE = re.compile(r"\x1b\[([0-?]*)[ -/]*([@-~])|\x1b[()][0-9A-Za-z]|\x1b[^\[\]PX^_()]|([\x00-\x08\x0b-\x1f\x7f])")
SPECIAL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")
ALT = re.compile(r"\x1b\[\?(?:1049|1047|47)([hl])")
LONGEST = 200_000                 # a line without an end (a binary file on the screen) is written in pieces


def stamp(t: float, exact: bool = False, utc: bool = False) -> str:
    """[2027-01-02 14:26:05], or exact: [2027-01-02T14:26:05.123+05:30], which sorts and compares between time zones."""
    d = dt.datetime.fromtimestamp(t, dt.timezone.utc if utc else None)
    if exact:
        return f"[{d.astimezone().isoformat(timespec='milliseconds') if not utc else d.strftime('%Y-%m-%dT%H:%M:%S.') + f'{d.microsecond // 1000:03d}Z'}] "
    return d.strftime("[%Y-%m-%d %H:%M:%SZ] " if utc else "[%Y-%m-%d %H:%M:%S] ")


def zone(t: float, utc: bool = False) -> str:
    if utc:
        return "UTC"
    z = dt.datetime.fromtimestamp(t).astimezone().strftime("%z")
    return f"UTC{z[:3]}:{z[3:5]}"


class Lines:
    """feed() returns the lines that are finished now. rest() the one that is not."""

    def __init__(self) -> None:
        self.buf: list[str] = []
        self.pos = 0
        self.alt_from = 0.0              # since when a program uses the whole screen

    def feed(self, text: str, now: float, cols: int = 120) -> list[str]:
        out: list[str] = []
        if self.alt_from or "\x1b[?" in text:
            keep, at = [], 0
            for m in ALT.finditer(text):
                if m[1] == "h" and not self.alt_from:
                    keep.append(text[at:m.start()])
                    self.alt_from = now
                elif m[1] == "l" and self.alt_from:
                    self._plain("".join(keep), cols, out)
                    keep = []
                    self._end(out)
                    out.append(f"(a program used the whole screen for {_span(now - self.alt_from)}: not in the log)")
                    self.alt_from = 0.0
                at = m.end()
            if not self.alt_from:
                keep.append(text[at:])
            text = "".join(keep)
        self._plain(text, cols, out)
        return out

    def rest(self) -> str:
        s = "".join(self.buf).rstrip()
        self.buf, self.pos = [], 0
        return s

    def _end(self, out: list[str]) -> None:
        if self.buf:
            out.append(self.rest())

    def _plain(self, text: str, cols: int, out: list[str]) -> None:
        if "\x1b" in text:
            text = COLOUR.sub("", text)
        pieces = text.split("\n")
        last = len(pieces) - 1
        for n, p in enumerate(pieces):
            if n < last and not self.buf and not self.pos:  # nearly every line: nothing in it that moves
                q = p.rstrip("\r")
                if not SPECIAL.search(q):
                    out.append(q.rstrip())
                    continue
            if p:
                self._draw(p, max(1, cols), out)
            if n < last:
                out.append(self.rest())
            elif len(self.buf) > LONGEST:
                self._end(out)

    def _put(self, s: str) -> None:
        b, p = self.buf, self.pos
        if p > len(b):
            b.extend(" " * (p - len(b)))
        b[p:p + len(s)] = s
        self.pos = p + len(s)

    def _draw(self, s: str, cols: int, out: list[str]) -> None:
        at = 0
        for m in CODE.finditer(s):
            if m.start() > at:
                self._put(s[at:m.start()])
            at = m.end()
            c, f = m[3], m[2]
            if c == "\r":
                self.pos = max(0, self.pos - 1) // cols * cols      # the left edge of this row; a full row has not wrapped yet
            elif c == "\b":
                self.pos = max(0, self.pos - 1)
            elif f:
                a = m[1].split(";")
                n = int(a[0]) if a[0].isdigit() else 0
                one, row = min(n or 1, 10_000), self.pos // cols * cols
                if f == "C":
                    self.pos += one
                elif f == "D":
                    self.pos = max(0, self.pos - one)
                elif f == "G":
                    self.pos = row + one - 1
                elif f == "K":
                    if n == 0:
                        del self.buf[self.pos:]
                    elif n == 1:
                        self.buf[row:self.pos] = " " * max(0, min(len(self.buf), self.pos) - row)
                    else:
                        del self.buf[row:]
                elif f == "J" and n == 0:
                    del self.buf[self.pos:]
                elif f == "P":
                    del self.buf[self.pos:self.pos + one]
                elif f == "X":
                    k = self.pos
                    self._put(" " * min(one, max(0, len(self.buf) - k)))
                    self.pos = k
                elif f == "@":
                    self.buf[self.pos:self.pos] = " " * one
                elif f == "A" and self.pos - one * cols >= 0:
                    self.pos -= one * cols                           # back into the first row of a long command
                elif f in "ABEFHfd" or f == "J":                     # somewhere else on the screen: what stands here is finished
                    if f == "B" and self.pos + one * cols <= len(self.buf):
                        self.pos += one * cols
                    else:
                        self._end(out)
        if at < len(s):
            self._put(s[at:])


def _span(s: float) -> str:
    s = round(s)
    return f"{s} s" if s < 60 else f"{s // 60} min {s % 60} s" if s < 3600 else f"{s // 3600} h {s % 3600 // 60} min"
