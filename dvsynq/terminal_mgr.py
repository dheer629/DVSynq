"""Tab / terminal manager. All tab state is mutated on the asyncio loop thread;
transport reader threads hand bytes over with call_soon_threadsafe.

Features: scrollback text model (for AI + search), keyword highlighting (SecureCRT),
logon actions expect/send, startup commands, auto-reconnect, timestamped logging,
macro recording, wait_for(regex), command exec (typed into the terminal, never hidden).
"""
from __future__ import annotations

import asyncio
import logging
import codecs
import collections
import contextvars
import datetime as dt
import itertools
import re
import threading
import time
import uuid
from concurrent.futures import TimeoutError as FutureTimeout
from typing import Any, Callable

from .config import Store, production
from .logline import Lines, stamp, zone
from .outbox import HIGH, LOW
from .guard import Question
from .transports import TRANSPORTS, LoginCancelled, NeedPassword, Transport, TransportError
from .tasks import background

ANSI_RE = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b[PX^_][^\x1b]*\x1b\\|\x1b[()][0-9A-Za-z]|\x1b[=>78DEHMNOZc]")
# tokenizer for highlight: escape sequences vs text; incomplete escape at tail is held back
ESC_TOKEN = re.compile(r"(\x1b\[[0-?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b[PX^_][^\x1b]*\x1b\\|\x1b[()][0-9A-Za-z]|\x1b[^\[\]PX^_()])")
ALT_ON = ("\x1b[?1049h", "\x1b[?47h", "\x1b[?1047h")
ALT_OFF = ("\x1b[?1049l", "\x1b[?47l", "\x1b[?1047l")

_counter = itertools.count(1)


# 16 well-separated tab colours (readable on dark and light themes); open tabs never share one while a free one exists
TAB_PALETTE = ["#00E5FF", "#A855F7", "#2EE59D", "#FFB020", "#FF5D7A", "#3B82F6", "#F472B6", "#A3E635",
               "#FB923C", "#22D3EE", "#C084FC", "#FACC15", "#14B8A6", "#F87171", "#818CF8", "#4ADE80"]


def _hash_idx(key: str) -> int:
    h = 0
    for ch in key:
        h = (h * 131 + ord(ch)) & 0xFFFFFFFF
    return h % len(TAB_PALETTE)


CONTROL = re.compile(r"[\x00-\x08\x0a-\x1f]")


def strip_ansi(s: str) -> str:
    return ANSI_RE.sub("", s) if "\x1b" in s else s


def _typed_echo(body: str, typed: str) -> int:
    """Where the shell's echo of a typed line ends in raw terminal output (0 = not found). At the right-hand edge of
    the terminal readline repeats a character and returns ("N\\rN" or " \\rN"), so the text is not simply contained."""
    tail = typed[-24:]
    gap = r"(?:\x1b\[[0-9;?]*[A-Za-z])*"
    rx = "".join(rf"{gap}(?:(?:{re.escape(ch)}| )?\r+\n?{gap})?{re.escape(ch)}" for ch in tail)
    ends = [m.end() for m in re.finditer(rx + rf"{gap}[ ]?\r*{gap}\r*\n", body)]
    return ends[-1] if ends else 0        # typed before the prompt was there: the line is echoed twice


def _clean_line(line: str) -> str:
    if "\r" in line:
        parts = [p for p in line.split("\r") if p]
        line = parts[-1] if parts else ""
    while "\b" in line:
        i = line.index("\b")
        line = line[: max(0, i - 1)] + line[i + 1:]
    return CONTROL.sub("", line) if CONTROL.search(line) else line


class Highlighter:
    def __init__(self, rules: list[dict]):
        self.rules = []
        for r in rules or []:
            if not r.get("enabled", True) or not r.get("pattern"):
                continue
            try:
                rx = re.compile(r["pattern"], re.I if r.get("ignore_case", True) else 0)
            except re.error:
                continue
            self.rules.append((rx, r.get("color") or "1;31"))

    def apply(self, text: str) -> str:
        if not self.rules or not text.strip():
            return text
        spans: list[tuple[int, int, str]] = []            # sorted and never overlapping: an earlier rule wins
        for rx, color in self.rules:
            new, i, n = [], 0, len(spans)
            for m in rx.finditer(text):
                a, b = m.span()
                if a == b:
                    continue
                while i < n and spans[i][1] <= a:
                    i += 1
                if (i < n and spans[i][0] < b) or (new and new[-1][1] > a):
                    continue
                new.append((a, b, color))
            if new:
                spans = sorted(spans + new) if spans else new
        if not spans:
            return text
        out, pos = [], 0
        for a, b, c in spans:
            out.append(text[pos:a])
            out.append(f"\x1b[{c}m{text[a:b]}\x1b[22;39m")
            pos = b
        out.append(text[pos:])
        return "".join(out)


log = logging.getLogger("dvsynq")
VIEW_KEYS = ("font_family", "font_size", "cols", "rows", "scrollback", "cursor_style", "cursor_blink", "term_theme",
             "bell", "backspace", "close_on_exit", "convert_eol", "no_bracketed_paste", "remote_title",
             "confirm_close", "right_click", "copy_on_select", "local_echo")


class Tab:
    def __init__(self, mgr: "TabManager", session: dict, title: str | None = None):
        self.mgr = mgr
        self.id = "t" + uuid.uuid4().hex[:8]
        self.session = dict(session)
        self.title = title or session.get("window_title") or session.get("name") or session.get("host") or "tab"
        self.status = "connecting"
        self.reason = ""
        self.transport: Transport | None = None
        self.created = time.time()
        self.connection_id = uuid.uuid4().hex
        self.connected_at = 0.0
        self.bytes_in = 0
        self.bytes_out = 0
        self.cols, self.rows = 120, 32
        self.replay: collections.deque[str] = collections.deque()
        self.replay_at: collections.deque[float] = collections.deque()       # when each piece arrived
        self.replay_size = 0
        self.log_text = Lines()
        self.lines: collections.deque[str] = collections.deque(maxlen=int(mgr.store.settings.get("scrollback", 20000)))
        self.partial = ""
        self.stream = ""          # tail of stripped text for wait_for
        self.stream_off = 0        # absolute offset of stream[0]
        self.waiters: list[tuple[re.Pattern, int, asyncio.Future]] = []
        self.no_way = b""                       # why a session on this PC's own address has nobody to talk to
        self.decoder = codecs.getincrementaldecoder(session.get("encoding") or "utf-8")("replace")
        self.alt = False
        self.esc_hold = ""
        self.cut = ""                                  # the start of an escape sequence whose rest has not arrived yet
        self.log_fh = None
        self.log_error = ""
        self.user_closed = False
        self.reconnects = 0
        self.recording: list[dict] | None = None
        self.rec_t = 0.0
        self.color = session.get("color", "")
        self.prompt_fut = None        # PuTTY-style inline prompt ("login as:", "password:") waiting for keystrokes
        self.prompt_buf = ""
        self.prompt_echo = True
        self.question: Question | None = None    # what the tab asks before it connects (guard.py)
        self.conn_gen = 0
        self.tunnel_errors = []
        self.preauth = None           # (open SSH connection, user) waiting for the password
        self.exec_lock = asyncio.Lock()
        self.tunnels: list[Any] = []
        self.latency_ms: float | None = None
        self.slots = threading.Semaphore(8)      # pieces read from the server and not handled yet
        self.gate = threading.Event()            # cleared while the window is far behind (outbox.py)
        self.gate.set()

    # --------------------------------------------------------------- info
    def info(self) -> dict:
        t = self.transport
        return {
            "id": self.id, "title": self.title, "status": self.status, "reason": self.reason,
            "session_id": self.session.get("id"), "session_name": self.session.get("name"),
            "protocol": self.session.get("protocol"), "host": self.session.get("host"),
            "username": self.session.get("username"), "color": self.color,
            "connection_id": self.connection_id, "connected_at": self.connected_at, "bytes_in": self.bytes_in, "bytes_out": self.bytes_out,
            "supports_sftp": bool(t and t.supports_sftp and self.status == "connected"),
            "supports_exec": bool(t and self.status == "connected"),
            "recording": self.recording is not None, "logging": self.log_fh is not None, "via": self.via(), "port": self.session.get("port"), "latency_ms": self.latency_ms,
            "tunnels": [tn.info() for tn in self.tunnels],
            "view": {k: self.session.get(k) for k in VIEW_KEYS if self.session.get(k)},
            "lines": len(self.lines), "prod": production(self.session, self.title),
        }

    def via(self) -> str:
        """How the connection gets there: the jump host or the proxy, without any password."""
        s = self.session
        px = s.get("proxy") or {}
        if s.get("jump_session"):
            other = self.mgr.store.find_session(s["jump_session"])
            return other["name"] if other else str((s.get("jump") or {}).get("host") or s["jump_session"])
        if px.get("type") and px["type"] != "none" and px.get("host"):
            return f"{px['type']} {px['host']}:{px.get('port') or ''}".rstrip(":")
        return ""

    @property
    def stream_end(self) -> int:
        return self.stream_off + len(self.stream)

    # --------------------------------------------------------------- data in
    def arrived(self, data: bytes, slot: bool) -> None:
        if slot:
            self.slots.release()
        self.ingest(data)
        self.mgr.flow(self.id)

    def ingest(self, data: bytes) -> None:
        self.bytes_in += len(data)
        now = time.time()                       # one time for the window and the log
        text = self.decoder.decode(data)
        if not text:
            return
        # alt-screen tracking (vim/top/less): don't highlight inside full-screen apps
        for s in ALT_ON:
            if s in text:
                self.alt = True
        for s in ALT_OFF:
            if s in text:
                self.alt = False
        shown = text
        hl = self.mgr.highlighter
        if hl and self.session.get("highlight", True) and self.mgr.store.settings.get("highlight_enabled") and not self.alt:
            shown = self._highlight(text, hl)
        self._push_replay(shown, now)
        self.mgr.emit({"t": "out", "tab": self.id, "d": shown, "at": now})
        text = self._whole(text)
        self._model(text)
        self._log(text, now)

    def note(self, text: str) -> None:
        """A line from DVSynq itself, shown in the terminal but never sent to the host."""
        shown = f"\r\n\x1b[2m[DVSynq] {strip_ansi(text)}\x1b[0m\r\n"
        now = time.time()
        self._push_replay(shown, now)
        self.mgr.emit({"t": "out", "tab": self.id, "d": shown, "at": now})

    def _highlight(self, text: str, hl: Highlighter) -> str:
        text = self.esc_hold + text
        self.esc_hold = ""
        k = text.rfind("\x1b")
        if k != -1 and not ESC_TOKEN.match(text, k) and len(text) - k < 64:
            self.esc_hold, text = text[k:], text[:k]
        parts = ESC_TOKEN.split(text)
        return "".join(p if (i % 2 == 1) else hl.apply(p) for i, p in enumerate(parts))

    def _whole(self, text: str) -> str:
        """For the plain text (log file, search, Brain): a colour or title that arrives in two pieces must not leave its second half behind as text."""
        text, self.cut = self.cut + text, ""
        k = text.rfind("\x1b")
        if k != -1 and k == len(text) - 1 and (j := text.rfind("\x1b", 0, k)) != -1 and text[j + 1] in "]PX^_" and not ESC_TOKEN.match(text, j):
            k = j                                          # only half of the end mark of a title has arrived
        if k != -1 and len(text) - k < 4096 and not ESC_TOKEN.match(text, k):
            text, self.cut = text[:k], text[k:]
        return text

    def _push_replay(self, s: str, now: float) -> None:
        self.replay.append(s)
        self.replay_at.append(now)
        self.replay_size += len(s)
        while self.replay_size > 400_000 and len(self.replay) > 1:
            self.replay_size -= len(self.replay.popleft())
            self.replay_at.popleft()

    def _model(self, text: str) -> None:
        plain = strip_ansi(text)
        if not plain:
            return
        self.stream += plain
        if len(self.stream) > 300_000:
            cut = len(self.stream) - 200_000
            self.stream = self.stream[cut:]
            self.stream_off += cut
        buf = self.partial + plain
        parts = buf.split("\n")
        self.partial = parts.pop()
        for p in parts:
            self.lines.append(_clean_line(p))
        if self.waiters:
            self._check_waiters()

    def _check_waiters(self) -> None:
        keep = []
        for rx, start, fut in self.waiters:
            if fut.done():
                continue
            rel = max(0, start - self.stream_off)
            m = rx.search(self.stream, rel)
            if m:
                fut.set_result((m, self.stream_off + m.start(), self.stream_off + m.end()))
            else:
                keep.append((rx, start, fut))
        self.waiters = keep

    def _log(self, text: str, now: float = 0.0) -> None:
        if self.log_fh:
            now = now or time.time()
            self._log_lines(self.log_text.feed(text, now, self.cols), now)

    def log_event(self, what: str) -> None:
        """Connected, connection lost: in a log with times, so that a gap explains itself."""
        if self.log_fh and self.mgr.store.settings.get("log_timestamps", True):
            self._log_lines([x for x in (self.log_text.rest(), f"--- {what} ---") if x], time.time())

    def _log_lines(self, lines: list[str], now: float) -> None:
        if not lines:
            return
        st = self.mgr.store.settings
        head = stamp(now, bool(st.get("log_exact")), bool(st.get("times_utc"))) if st.get("log_timestamps", True) else ""
        try:
            self.log_fh.write("".join(f"{head}{x}\n" for x in lines))
            self.log_fh.flush()
            self.log_error = ""
        except Exception as e:                            # a full disk: say it once. Nobody should rely on a log that is not written
            if not self.log_error:
                self.log_error = str(getattr(e, "strerror", "") or e)
                self.mgr.loop.call_soon(self.note, f"the log of this terminal is not written: {self.log_error}. The terminal goes on; the log continues when there is room again")

    def text_between(self, a: int, b: int) -> str:
        a = max(a, self.stream_off)
        return self.stream[a - self.stream_off: b - self.stream_off]

    def tail_lines(self, n: int = 200) -> list[str]:
        out = list(self.lines)[-n:] if n else list(self.lines)
        if self.partial:
            out.append(_clean_line(self.partial))
        return out


#: Set while Brain (the AI agent) works. App.open_session refuses a session that was not approved.
#: {"open": True} = the sessions of this call were approved on a card.
BRAIN: contextvars.ContextVar = contextvars.ContextVar("dvsynq_brain", default=None)


class VisibleShell:
    """What the file transfer and similar helpers get instead of an SSH command channel: exec() types the command into the
    tab's terminal, where the user sees it and its output. Call it from a worker thread."""

    def __init__(self, mgr: "TabManager", tab: Tab):
        self._mgr, self._tab, self.client = mgr, tab, getattr(tab.transport, "client", None)

    def exec(self, command: str, timeout: float = 60, **_) -> tuple[int | None, bytes, bytes, bool]:
        r = asyncio.run_coroutine_threadsafe(self._mgr.exec(self._tab, command, timeout), self._mgr.loop).result(timeout + 30)
        return r["exit_code"], r["stdout"].encode(), b"", r["timed_out"]

    def note(self, text: str) -> None:
        self._mgr.loop.call_soon_threadsafe(self._tab.note, text)


class TabManager:
    def __init__(self, store: Store, loop: asyncio.AbstractEventLoop, emit: Callable[[dict], None]):
        self.store = store
        self.loop = loop
        self._emit = emit
        self.behind: Callable[[str], int] = lambda tab_id: 0      # the server knows the windows
        self.tabs: dict[str, Tab] = {}
        self.order: list[str] = []
        self.closed: list[dict] = []                      # sessions of closed tabs, newest last: Ctrl+Shift+T opens them again
        self.reload_highlighter()

    def reload_highlighter(self) -> None:
        self.highlighter = Highlighter(self.store.settings.get("highlight_rules", []))

    def emit(self, ev: dict) -> None:
        self._emit(ev)

    def flow(self, tab_id: str) -> None:
        """Stop or go on reading, by how much the window still has to draw."""
        tab = self.tabs.get(tab_id)
        if tab is None:
            return
        n = self.behind(tab_id)
        if n > HIGH:
            tab.gate.clear()
        elif n < LOW:
            tab.gate.set()

    def list(self) -> list[dict]:
        return [self.tabs[i].info() for i in self.order if i in self.tabs]

    def get(self, key: str) -> Tab | None:
        if not key:
            return None
        if key in self.tabs:
            return self.tabs[key]
        low = key.lower()
        for t in self.tabs.values():
            if t.title.lower() == low or (t.session.get("name") or "").lower() == low or (t.session.get("id") == key):
                return t
        try:  # 1-based index
            idx = int(key) - 1
            if 0 <= idx < len(self.order):
                return self.tabs[self.order[idx]]
        except ValueError:
            pass
        return None

    def resolve_route(self, ids, connections):
        """Resolve every exact tab and transport before sending any batch input."""
        if (not isinstance(ids, list) or not ids or not all(isinstance(i, str) for i in ids)
                or len(set(ids)) != len(ids) or not isinstance(connections, dict)
                or set(connections) != set(ids)):
            raise ValueError("Invalid recipient list. Select connected terminals again.")
        tabs = []
        for tid in ids:
            tab = self.tabs.get(tid)  # Never fall back to name, session alias or index.
            if (not tab or tab.status != "connected" or not tab.transport or tab.transport.closed
                    or tab.prompt_fut is not None or tab.connection_id != connections[tid]):
                raise ValueError("Terminal connection changed. Stopped sending. Verify all recipients.")
            tabs.append(tab)
        return tabs

    def _changed(self, tab: Tab) -> None:
        if tab.id in self.tabs:                       # a late event must not bring a closed tab back into the window
            self.emit({"t": "tab", "tab": tab.info()})

    def _status(self, tab: Tab, status: str, reason: str = "") -> None:
        was, tab.status, tab.reason = tab.status, status, reason
        if status != was and status in ("connected", "disconnected", "closed", "error"):
            tab.log_event(status + (f": {strip_ansi(str(reason)).splitlines()[0][:200]}" if str(reason or "").strip() else ""))
        self._changed(tab)

    # --------------------------------------------------------------- open
    async def open(self, session: dict, password: str | None = None, cols: int = 120, rows: int = 32,
                   title: str | None = None, reuse: Tab | None = None) -> Tab:
        proto = session.get("protocol", "ssh")
        if proto not in TRANSPORTS:
            raise TransportError(f"protocol '{proto}' cannot be opened in a tab (use launch_external)")
        tab = reuse or Tab(self, session, title)
        if not reuse and not tab.color:
            tab.color = self.pick_color(session)
        # PuTTY "Window": a fixed size of the session wins over the size of the pane
        if int(session.get("cols") or 0) > 0 and int(session.get("rows") or 0) > 0:
            cols, rows = int(session["cols"]), int(session["rows"])
        tab.cols, tab.rows = cols, rows
        if not reuse:
            self.tabs[tab.id] = tab
            self.order.append(tab.id)
            self.emit({"t": "tab_opened", "tab": tab.info()})
        else:
            self._status(tab, "connecting")
        await self._run_connect(tab, password)
        return tab

    async def _run_connect(self, tab: Tab, password: str | None) -> None:
        """Run the connection; return once it is finished or is waiting for the user at an inline prompt."""
        task = asyncio.ensure_future(self._connect(tab, password))
        while not task.done() and tab.prompt_fut is None:
            await asyncio.sleep(0.05)
        if task.done():
            task.result()

    def pick_color(self, session: dict) -> str:
        """DevOps-friendly tab colours. settings.tab_colors: distinct (default: every open tab its own colour, stable
        per session where possible) | folder (one colour per site folder, e.g. all PROD/ALPHA tabs alike) | off."""
        mode = self.store.settings.get("tab_colors", "distinct")
        if mode == "off":
            return ""
        if mode == "folder":
            return TAB_PALETTE[_hash_idx(session.get("folder") or session.get("host") or "")]
        used = {t.color.upper() for t in self.tabs.values() if t.color}
        for c in TAB_PALETTE:             # palette order: the 8 most distinct hues come first, then their variants
            if c.upper() not in used:
                return c
        return TAB_PALETTE[len(self.tabs) % len(TAB_PALETTE)]

    # ---- PuTTY-style inline prompts: typed straight into the terminal, no dialogs, nothing else running
    async def ask_inline(self, tab: Tab, prompt: str, echo: bool = True):
        self.cancel_inline(tab)
        tab.prompt_buf, tab.prompt_echo = "", echo
        tab.prompt_fut = self.loop.create_future()
        tab.ingest(prompt.encode())
        fut = tab.prompt_fut
        try:
            return await fut
        finally:
            if tab.prompt_fut is fut:
                tab.prompt_fut = None

    def cancel_inline(self, tab: Tab) -> None:
        fut, tab.prompt_fut = tab.prompt_fut, None
        if fut and not fut.done():
            fut.set_result(None)

    def _inline_key(self, tab: Tab, data: str) -> None:
        for ch in data:
            if ch in "\r\n":
                tab.ingest(b"\r\n")
                if not tab.prompt_fut.done():
                    tab.prompt_fut.set_result(tab.prompt_buf)
                return
            if ch == "\x03":                                   # Ctrl+C: give up
                tab.ingest(b"^C\r\n")
                self.cancel_inline(tab)
                return
            if ch in "\x7f\b":
                if tab.prompt_buf:
                    tab.prompt_buf = tab.prompt_buf[:-1]
                    if tab.prompt_echo:
                        tab.ingest(b"\b \b")
                continue
            if ch == "\x15":                                   # Ctrl+U clears the line
                if tab.prompt_echo:
                    tab.ingest(b"\b \b" * len(tab.prompt_buf))
                tab.prompt_buf = ""
                continue
            if ch == "\x1b" or ord(ch) < 32:
                continue
            tab.prompt_buf += ch
            if tab.prompt_echo:
                tab.ingest(ch.encode("utf-8", "replace"))

    # ---- interdependent sessions (SuperPuTTY habit): B reaches its host through A's tunnel (SOCKS proxy on A's D1080,
    # or host 127.0.0.x:port on A's L forward), or uses A as its SSH jump host. Connect A first - like doing it by hand.
    def _tab_for(self, sid: str):
        return next((t for t in self.tabs.values() if t.session.get("id") == sid and not t.user_closed), None)

    @staticmethod
    def _port_open(port: int, host: str = "127.0.0.1") -> bool:
        import socket as _s
        try:
            with _s.create_connection((host, int(port)), timeout=0.4):
                return True
        except OSError:
            return False

    @staticmethod
    def _forwards_port(sess: dict, port: int, kinds: str = "LD") -> bool:
        return any(str(t.get("type", "L")).upper()[:1] in tuple(kinds) and int(t.get("listen_port") or 0) == int(port)
                   for t in sess.get("tunnels") or [])

    def _repair_from_putty(self, s: dict) -> bool:
        """Sessions imported from PuTTY/SuperPuTTY get anything the import missed (e.g. dynamic D1080 forwards)
        from the PuTTY saved session in the registry - the settings SuperPuTTY itself uses."""
        from . import importers
        rev = int(s.get("putty_rev") or 0)
        if rev >= 3:
            return False                                  # already repaired once: later edits in DVSynq win
        try:
            p = importers.putty_for(s)
        except Exception:
            p = None
        if not p:
            return False
        if rev >= 2:                                      # tunnels, key and proxy came over earlier: the user may have removed some since
            importers.merge_putty_options(s, p)
        else:
            importers.merge_putty_into(s, p)
        s["putty_rev"] = 3
        if s.get("id") and self.store.find_session(s["id"]):
            self.store.upsert_session(dict(s))
        return True

    def _provider_of(self, port: int, me: dict, kinds: str = "LD"):
        """kinds: "L" for a session that connects to the port itself, "D" and "L" for a proxy. The session whose tunnel provides 127.0.0.1:port. An open tab wins, then the session's own
        'connect first' choice, then one in the same folder, then any saved session, then a PuTTY saved session."""
        from . import importers
        mid = me.get("id", "")
        for t in self.tabs.values():
            if t.user_closed or t.session.get("id") == mid and mid:
                continue
            if self._forwards_port(t.session, port, kinds):
                return t.session
        first = me.get("connect_first")
        if first:
            fs = self.store.find_session(first)
            if fs:
                self._repair_from_putty(fs)
                if self._forwards_port(fs, port, kinds):
                    return fs
        allp = {}
        try:
            allp = importers.putty_all()
        except Exception:
            pass
        cands = []
        for s in self.store.sessions:
            if s.get("id") == mid or s.get("protocol", "ssh") != "ssh":
                continue
            if self._forwards_port(s, port, kinds):
                cands.append(s)
                continue
            p = allp.get(s.get("putty_session") or "") or allp.get(s.get("name") or "")
            if p and int(s.get("putty_rev") or 0) < 2 and self._forwards_port(p, port, kinds):
                cands.append(s)
        if cands:
            open_ids = {t.session.get("id") for t in self.tabs.values() if not t.user_closed}
            cands.sort(key=lambda x: (x.get("id") not in open_ids, x.get("folder") != me.get("folder"), x.get("name", "").lower()))
            best = cands[0]
            if not self._forwards_port(best, port, kinds):
                p = allp.get(best.get("putty_session") or "") or allp.get(best.get("name") or "")
                p and importers.merge_putty_into(best, p)
                best["putty_rev"] = 3
                if best.get("id") and self.store.find_session(best["id"]):
                    self.store.upsert_session(dict(best))
            return best
        for name, p in sorted(allp.items()):                         # only in PuTTY: open it as an unsaved tab
            if name != me.get("name") and p.get("protocol", "ssh") == "ssh" and self._forwards_port(p, port, kinds):
                return dict(p, id="putty:" + name)
        return None

    def _tab_with(self, port: int, kinds: str):
        return next((t for t in self.tabs.values() if not t.user_closed and t.status == "connected" and self._forwards_port(t.session, port, kinds)), None)

    async def _direct_way(self, tab: Tab, port: int, why: str, wanted: dict | None = None) -> bool:
        """A session on this PC's own address, and no other session has a local forward for that port. False = it cannot work."""
        name = tab.session.get("name")
        if wanted:                                        # the right session exists, but another tab has the port
            other = self._tab_with(port, "D").session.get("name")
            tab.ingest((f"\x1b[33m[DVSynq] '{name}' needs {why} from session '{wanted['name']}', but the open tab '{other}' uses port {port} as a SOCKS proxy "
                        f"(D{port}).\r\nClose that tab, or give one of the two another port. Then press Enter here to retry.\x1b[0m\r\n").encode())
            self._status(tab, "error", f"port {port} is in use by '{other}'")
            return False
        socks = await self.loop.run_in_executor(None, self._provider_of, port, tab.session, "D")
        if socks and (self._tab_for(socks["id"]) or not await self.loop.run_in_executor(None, self._port_open, port)):
            tab.ingest((f"\x1b[33m[DVSynq] '{name}' connects to {why}. Session '{socks['name']}' opens port {port} as a SOCKS proxy (D{port}), "
                        f"and an SSH connection cannot go straight into a SOCKS proxy.\r\nEither give this session the real address of the server "
                        f"and the proxy SOCKS 5 localhost:{port} (Change Settings, Connection, Proxy), or give '{socks['name']}' a local forward "
                        f"L{port} to that server.\x1b[0m\r\n").encode())
            self._status(tab, "error", f"port {port} is a SOCKS proxy")
            return False
        tab.no_way = (f"\x1b[33m[DVSynq] nothing listens on {why}, and no saved session forwards port {port} (L{port}).\r\n"
                      f"If the tunnel is in a PuTTY saved session, import PuTTY's sessions too. Or add L{port} to the session that leads there "
                      f"(Change Settings, Connection, SSH, Tunnels).\x1b[0m\r\n").encode()          # said when the connection fails: no extra knock on the port
        return True

    async def _ensure_dependencies(self, tab: Tab, gen: int) -> bool:
        from .transports import _is_loopback, _live_client, proxy_applies
        s = tab.session
        # PuTTY / SuperPuTTY sessions: pick up what the import missed from the PuTTY saved session (live registry)
        if s.get("putty_session") or s.get("folder") or s.get("name"):
            if await self.loop.run_in_executor(None, self._repair_from_putty, s):
                tab.session = s
        need_port, why, kinds = 0, "", "LD"
        tab.no_way = b""
        px = s.get("proxy")
        if proxy_applies(px, s.get("host", "")) and _is_loopback(px.get("host", "127.0.0.1")) and px.get("type") != "cmd":
            need_port, why = int(px.get("port") or 0), f"{px.get('type', '').upper()} proxy {px.get('host')}:{px.get('port')}"
        elif not s.get("jump_session") and _is_loopback(str(s.get("host", "")).rsplit("@", 1)[-1]):
            need_port, why, kinds = int(s.get("port") or 22), f"{s.get('host')}:{s.get('port') or 22}", "L"
        provider = await self.loop.run_in_executor(None, self._provider_of, need_port, s, kinds) if need_port else None
        if kinds == "L" and need_port and not s.get("connect_first") and (not provider or self._tab_with(need_port, "D") and not self._tab_with(need_port, "L")) \
                and not await self._direct_way(tab, need_port, why, provider):
            return False
        if need_port and not provider and s.get("connect_first"):
            provider = self.store.find_session(s["connect_first"])       # the user's explicit choice, even if its forward is unknown
        if provider and await self.loop.run_in_executor(None, self._port_open, need_port):
            provider = None                                   # already up (that session is open, or another program)
        elif need_port and not provider and px and px.get("type") and px.get("type") != "cmd" \
                and not await self.loop.run_in_executor(None, self._port_open, need_port):
            tab.ingest(f"\x1b[33m[DVSynq] '{s.get('name')}' uses {why}, but no saved session or PuTTY session "
                       f"forwards port {need_port} (D{need_port} or L{need_port}). Connect the session that provides it, "
                       f"or pick it in Change Settings -> Connection -> Proxy -> 'Connect this session first'.\x1b[0m\r\n".encode())
        elif s.get("connect_first") and not need_port:
            cf = self.store.find_session(s["connect_first"])
            if cf and not self._tab_for(cf["id"]):
                provider, why = cf, "the session it depends on"
        js = None
        if s.get("jump_session"):
            js = self.store.find_session(s["jump_session"])
            if js and _live_client(js["id"]) is not None:
                js = None                                     # already open: shared
        dep = provider or js
        if not dep:
            return True
        other = self._tab_for(dep["id"])
        what = why if provider else "its SSH jump host"
        tab.ingest(f"\x1b[36m[DVSynq] '{s.get('name')}' needs {what} from session '{dep['name']}' - "
                   f"{'waiting for' if other else 'connecting'} that session first...\x1b[0m\r\n".encode())
        self._status(tab, "connecting", f"waiting for {dep['name']}")
        if not other:
            other = await self.open(dict(dep))
            self.emit({"t": "ui", "action": "tab_note", "tab": other.id})
        elif provider and need_port and other.status == "connected" and not self._forwards_port(other.session, need_port, kinds) \
                and self._forwards_port(provider, need_port, kinds):
            # the provider tab is already open but was started without that forward (older import): add it live
            spec = next(t for t in provider["tunnels"] if self._forwards_port({"tunnels": [t]}, need_port, kinds))
            await self.apply_settings(other, dict(other.session, tunnels=list(other.session.get("tunnels") or []) + [dict(spec)]))
        for _ in range(600):                                  # up to 5 minutes (time to type a password there)
            await asyncio.sleep(0.5)
            if gen != tab.conn_gen or tab.id not in self.tabs or tab.user_closed:
                return False
            if provider and need_port and await self.loop.run_in_executor(None, self._port_open, need_port):
                tab.ingest(f"\x1b[36m[DVSynq] {why} is up - connecting\x1b[0m\r\n".encode())
                return True
            if provider and not need_port and other.status == "connected":
                return True
            if js and _live_client(js["id"]) is not None:
                tab.ingest(f"\x1b[36m[DVSynq] jump host '{js['name']}' is connected - connecting through it\x1b[0m\r\n".encode())
                return True
            if other.id not in self.tabs or other.status in ("error", "closed"):
                tab.ingest(f"\x1b[31m[DVSynq] '{dep['name']}' did not connect ({other.reason or other.status}) - "
                           f"connect it, then press Enter here to retry\x1b[0m\r\n".encode())
                self._status(tab, "error", f"{dep['name']} not connected")
                return False
            if provider and need_port and other.status == "connected" and not any(
                    int(getattr(t, "listen_port", 0) or 0) == need_port and getattr(t, "running", False) for t in other.tunnels) \
                    and any(int((e.get("spec") or {}).get("listen_port") or 0) == need_port for e in (other.tunnel_errors or [])):
                err = next(e for e in other.tunnel_errors if int((e.get("spec") or {}).get("listen_port") or 0) == need_port)
                tab.ingest(f"\x1b[31m[DVSynq] '{dep['name']}' is connected but could not open {why}: {err.get('reason')}\x1b[0m\r\n".encode())
                self._status(tab, "error", "tunnel not available")
                return False
        self._status(tab, "error", f"timed out waiting for {dep['name']}")
        return False

    async def check_tunnels(self, tab: Tab) -> dict:
        """Quick check of everything this tab's connection depends on and provides: the proxy it goes through,
        and each forward - is it listening here, and does the server let it reach its destination."""
        from .transports import _is_loopback, proxy_applies
        from .nettools import tcp_check
        from .tunnel_doctor import probe_forwarding
        s, out = tab.session, {"connected": tab.status == "connected", "proxy": None, "tunnels": []}
        px = s.get("proxy") or {}
        if proxy_applies(px, s.get("host", "")) and px.get("type") != "cmd":
            ph, pp = px.get("host") or "127.0.0.1", int(px.get("port") or 0)
            up = await self.loop.run_in_executor(None, self._port_open, pp, "127.0.0.1" if _is_loopback(ph) else ph)
            prov = await self.loop.run_in_executor(None, self._provider_of, pp, s) if _is_loopback(ph) else None
            out["proxy"] = {"what": f"{px.get('type', '').upper()} {ph}:{pp}", "ok": up,
                            "detail": ("reachable" if up else "not reachable") + (f" - provided by session '{prov['name']}'" if prov else
                                                                                   (" - no session forwards this port" if _is_loopback(ph) else ""))}
        client = getattr(tab.transport, "client", None) if tab.status == "connected" else None
        live = {(str(getattr(t, "type", "")).upper(), int(getattr(t, "listen_port", 0) or 0)): t for t in tab.tunnels}
        errs = {int((e.get("spec") or {}).get("listen_port") or 0): e.get("reason") for e in (tab.tunnel_errors or [])}
        key_of = lambda t: [str(t.get(k) or "") for k in ("type", "listen_host", "listen_port", "dest_host", "dest_port")]  # noqa: E731
        for spec in s.get("tunnels") or []:
            typ, lp = str(spec.get("type", "L")).upper()[:1], int(spec.get("listen_port") or 0)
            tn = live.get((typ, lp)) or next((t for t in tab.tunnels if key_of(getattr(t, "spec", {})) == key_of(spec)), None)       # port 0: the real one is another
            row = {"type": typ, "listen": f"{spec.get('listen_host') or ('127.0.0.1' if typ != 'R' else '')}:{lp}",
                   "dest": "SOCKS (any destination)" if typ == "D" else f"{spec.get('dest_host')}:{spec.get('dest_port')}",
                   "running": bool(tn and getattr(tn, "running", False)), "connections": getattr(tn, "connections", 0) if tn else 0}
            if not client:
                row.update(ok=False, detail="session not connected")
            elif not row["running"]:
                row.update(ok=False, detail=errs.get(lp) or "not running - Apply in Change Settings starts it")
            elif typ == "L":
                r = await self.loop.run_in_executor(None, probe_forwarding, client, "L", spec.get("dest_host"), spec.get("dest_port"))
                row.update(ok=bool(r.get("dest_ok")), detail=r.get("detail"))
            elif typ == "D":
                row.update(ok=True, detail="SOCKS listener running - each connection is opened through the server on demand")
            else:
                r = await self.loop.run_in_executor(None, tcp_check, str(spec.get("dest_host") or "127.0.0.1"), int(spec.get("dest_port") or 0), 4)
                row.update(ok=bool(r["open"]), detail="the server is listening and forwarding back to this PC" if r["open"] else f"the server is listening, but nothing answers on {row['dest']} from this PC")
            out["tunnels"].append(row)
        return out

    async def apply_settings(self, tab: Tab, new: dict) -> dict:
        """PuTTY 'Change Settings' on an open tab: new forwards start now, removed ones stop; the rest applies
        to the next connection (or at once for display settings, which the window handles)."""
        def key(t):
            return (str(t.get("type", "L")).upper()[:1], str(t.get("listen_host") or ""), int(t.get("listen_port") or 0),
                    str(t.get("dest_host") or ""), int(t.get("dest_port") or 0))
        old_keys = {key(t) for t in tab.session.get("tunnels") or []}
        new_tunnels = list(new.get("tunnels") or [])
        new_keys = {key(t) for t in new_tunnels}
        if (new.get("encoding") or "utf-8") != (tab.session.get("encoding") or "utf-8"):
            tab.decoder = codecs.getincrementaldecoder(new.get("encoding") or "utf-8")("replace")
        if (new.get("color") or "") != (tab.session.get("color") or ""):
            tab.color = new.get("color") or self.pick_color(new)
        if tab.session.get("window_title") and not new.get("window_title") and tab.title == tab.session["window_title"]:
            tab.title = new.get("name") or new.get("host") or tab.title
        tab.session = dict(new)
        if tab.transport is not None:                     # read while the connection runs
            tab.transport.session.update(encoding=new.get("encoding"), local_echo=new.get("local_echo"))
        started, stopped = 0, 0
        for tn in list(tab.tunnels):
            if key(tn.spec if hasattr(tn, "spec") else tn.info()) not in new_keys:
                tn.stop()
                tab.tunnels.remove(tn)
                stopped += 1
        add = [t for t in new_tunnels if key(t) not in old_keys or not any(
            key(getattr(x, "spec", None) or x.info()) == key(t) for x in tab.tunnels)]
        if add and tab.status == "connected" and tab.transport is not None and getattr(tab.transport, "client", None):
            before = len(tab.tunnels)
            await self._start_session_tunnels(tab, tab.transport, add)
            started = len(tab.tunnels) - before
        self._changed(tab)
        return {"started": started, "stopped": stopped, "errors": tab.tunnel_errors or []}

    def _needs_username(self, tab: Tab) -> bool:
        s = tab.session
        if s.get("protocol", "ssh") != "ssh" or s.get("username") or self.store.settings.get("default_username"):
            return False
        try:
            return not self.store.resolve_credentials(dict(s)).get("username")
        except Exception:
            return True

    async def _connect(self, tab: Tab, password: str | None) -> None:
        """Whatever goes wrong is shown in the tab. It never stays on "connecting"."""
        try:
            await self._connect_steps(tab, password)
        except Exception as e:                                  # noqa: BLE001
            log.exception("connecting failed")
            if tab.id in self.tabs and tab.status != "connected":
                self._status(tab, "error", str(e) or type(e).__name__)
                tab.ingest(f"\r\n\x1b[1;31m[DVSynq] connection failed: {e or type(e).__name__}\x1b[0m\r\n".encode())

    async def _connect_steps(self, tab: Tab, password: str | None) -> None:
        """Connect like PuTTY: ask "login as:" in the terminal when there is no user name, and
        "user@host's password:" when the server wants one (3 tries). Nothing else runs in the background."""
        tab.conn_gen += 1
        gen = tab.conn_gen
        if tab.session.get("protocol", "ssh") == "ssh":
            ok = await self._ensure_dependencies(tab, gen)
            if not ok or gen != tab.conn_gen or tab.id not in self.tabs:
                return
        if self._needs_username(tab):
            self._status(tab, "connecting", "login")
            user = await self.ask_inline(tab, "login as: ")
            if gen != tab.conn_gen or tab.id not in self.tabs:
                return                                          # superseded by Reconnect / closed
            if not user or not user.strip():
                self._status(tab, "closed", "no user name")
                tab.ingest(b"\x1b[33m[DVSynq] no user name - press Enter or Reconnect to try again\x1b[0m\r\n")
                return
            tab.session = dict(tab.session, username=user.strip())
        for attempt in range(4):
            res = await self._connect_once(tab, password)
            for _ in range(8):                                  # server keys along the way (jump hosts), a program from an imported file
                if res != "question":
                    break
                q = tab.question
                self._status(tab, "need_answer", q.refused)
                ans = await self.ask_inline(tab, "\x1b[1;33m" + q.text.replace("\n", "\r\n") + "\x1b[0m")
                if gen != tab.conn_gen or tab.id not in self.tabs:
                    return
                if (ans or "").strip().lower() != q.yes:
                    self._status(tab, "error", q.refused)
                    tab.ingest(f"\x1b[1;31m[DVSynq] not connected: {q.refused}. Nothing was sent.\x1b[0m\r\n".encode())
                    return
                await self.loop.run_in_executor(None, q.do)
                self._status(tab, "connecting")
                res = await self._connect_once(tab, password)
            if res not in ("need_password", "denied") or tab.user_closed or tab.id not in self.tabs:
                return
            if attempt == 3:
                break
            if res == "denied":
                tab.ingest(b"Access denied\r\n")
            s = tab.session
            who = f"{s.get('username') or self.store.settings.get('default_username') or ''}@{s.get('host')}"
            label = "Passphrase for the private key: " if "passphrase" in (tab.reason or "") else f"{who}'s password: "
            self._status(tab, "need_password", tab.reason or "password required")
            pw = await self.ask_inline(tab, label, echo=False)
            if gen != tab.conn_gen or tab.id not in self.tabs:
                return
            if pw is None:
                self._drop_preauth(tab)
                self._status(tab, "closed", "cancelled")
                return
            password = pw
            self._status(tab, "connecting")
        self._drop_preauth(tab)
        self._status(tab, "error", "authentication failed")
        tab.ingest(b"\x1b[1;31m[DVSynq] authentication failed - use Session -> Reconnect to try again\x1b[0m\r\n")

    async def _connect_once(self, tab: Tab, password: str | None):
        cls = TRANSPORTS[tab.session.get("protocol", "ssh")]
        loop = self.loop

        def on_data(b: bytes) -> None:                     # in the reader's thread: never far ahead of the program and the window
            slot = tab.slots.acquire(timeout=2)
            loop.call_soon_threadsafe(tab.arrived, b, slot)
            tab.gate.wait(2)                                # a window that hangs slows the server down, it never stops it

        def on_close(reason: str) -> None:
            loop.call_soon_threadsafe(self._on_closed, tab, reason)

        tr = cls(tab.session, self.store, on_data, on_close, password=password, cols=tab.cols, rows=tab.rows)
        pre = getattr(tab, "preauth", None)
        if pre is not None and password:
            tr.preauth = pre                     # try the password on the connection that asked for it
        tab.connection_id = uuid.uuid4().hex
        tab.transport = tr

        async def question(text: str, echo: bool):
            if gone():
                return None
            self._status(tab, "need_password", "the server asks")
            self.emit({"t": "need_password", "tab": tab.id, "reason": text.strip(), "session": tab.session.get("name"), "inline": True})
            a = await self.ask_inline(tab, text, echo)
            if a is not None and not gone():
                self._status(tab, "connecting")
            return a

        def ask(text: str, echo: bool):                    # in the thread that signs in
            if not loop.is_running():
                return None
            fut = asyncio.run_coroutine_threadsafe(question(text, echo), loop)
            while True:
                try:
                    return fut.result(0.5)
                except FutureTimeout:
                    if not loop.is_running():              # DVSynq closes while the server waits for an answer: this thread must end too
                        return None
        tr.ask = ask
        tr.say = lambda text: loop.call_soon_threadsafe(tab.ingest, (text.replace("\n", "\r\n") + "\r\n").encode())

        def gone() -> bool:                                # closed or reconnected while this connection was being made
            return tab.id not in self.tabs or tab.transport is not tr
        try:
            port = tab.session.get("port") or 0
            if tab.session.get("protocol", "ssh") in ("ssh", "telnet", "raw") and port and not 0 < int(port) < 65536:
                raise TransportError(f"there is no port {port}. Ports go from 1 to 65535. Right-click the tab, Change Settings")
            await loop.run_in_executor(None, tr.connect)
            if gone():
                await loop.run_in_executor(None, tr.close)      # never keep a connection that has no tab
                return "closed"
            tab.preauth = None
        except Question as e:
            if gone():
                return "closed"
            tab.question = e
            self.emit({"t": "need_password", "tab": tab.id, "reason": e.refused, "session": tab.session.get("name"), "inline": True})
            return "question"
        except NeedPassword as e:
            if gone():
                if getattr(e, "client", None) is not None:
                    await loop.run_in_executor(None, e.client.close)
                return "closed"
            if getattr(e, "client", None) is not None:
                self._drop_preauth(tab)
                tab.preauth = (e.client, e.username)
            tab.reason = str(e)
            self._status(tab, "need_password", str(e))
            self.emit({"t": "need_password", "tab": tab.id, "reason": str(e), "session": tab.session.get("name"), "inline": True})
            return "need_password"
        except LoginCancelled:
            if not gone():
                self._status(tab, "closed", "cancelled")
            return "closed"
        except Exception as e:
            if gone():
                return "closed"
            if password and "authentication failed" in str(e).lower():
                tab.reason = "password required"
                if "closed the connection" in str(e):
                    self._drop_preauth(tab)
                return "denied"
            self._drop_preauth(tab)
            self._status(tab, "error", str(e))
            tab.ingest(f"\r\n\x1b[1;31m[DVSynq] connection failed: {e}\x1b[0m\r\n".encode())
            if tab.no_way and ("Unable to connect" in str(e) or "refused" in str(e)):
                tab.ingest(tab.no_way)
            if tab.session.get("auto_reconnect") and not tab.user_closed:
                self._schedule_reconnect(tab)
            return "error"
        tab.connected_at = time.time()
        tab.reconnects = 0
        said = getattr(getattr(getattr(tr, "client", None), "_policy", None), "said", "")
        if said:
            tab.ingest(f"\x1b[2m[DVSynq] {said}\x1b[0m\r\n".encode())
        if (tab.session.get("log_session") or self.store.settings.get("log_all_sessions")) and not tab.log_fh:
            self.start_log(tab)
        tr.start_reader()
        self._status(tab, "connected")
        if (tr.cols, tr.rows) != (tab.cols, tab.rows):     # the window was resized while the connection was being made
            self.resize(tab, tab.cols, tab.rows)
        if tab.session.get("protocol") == "ssh" and tab.session.get("tunnels"):
            await self._start_session_tunnels(tab, tr)
        background(self._post_login(tab))
        return "connected"

    @staticmethod
    def _drop_preauth(tab: Tab) -> None:
        pre, tab.preauth = getattr(tab, "preauth", None), None
        if pre is not None:
            try:
                j = getattr(pre[0], "_dt_jump", None)
                pre[0].close()
                j and j.close()
            except Exception:
                pass

    async def _start_session_tunnels(self, tab: Tab, tr, specs: list | None = None) -> None:
        """Start the session's port forwards like PuTTY: silently when they work; one short, readable block when some can't."""
        from . import nettools
        from .tunnels import Tunnel
        failed = []
        specs = tab.session["tunnels"] if specs is None else specs
        for spec in specs:
            try:
                tn = Tunnel(spec, client=tr.client, owner=tab.id)
                # like PuTTY's event log: a problem on a forwarded connection never writes into your shell session -
                # it shows as a notification and on the tab's tunnel list
                tn.on_event = lambda m, tab=tab: self.loop.call_soon_threadsafe(
                    self.emit, {"t": "toast", "level": "warn", "msg": f"{tab.title}: {m}"})
                await self.loop.run_in_executor(None, tn.start)
                if tab.id not in self.tabs or tab.transport is not tr:      # closed meanwhile: leave no open port behind
                    await self.loop.run_in_executor(None, tn.stop)
                    return
                tab.tunnels.append(tn)
            except Exception as e:
                failed.append((spec, str(e)))
        tab.tunnel_errors = []
        if failed:
            owners = await self.loop.run_in_executor(None, nettools.listeners)
            lines = []
            for spec, err in failed:
                typ = (spec.get("type") or "L").upper()[0]
                lh = spec.get("listen_host") or "127.0.0.1"
                lp = spec.get("listen_port")
                dest = f"{spec.get('dest_host')}:{spec.get('dest_port')}" if typ != "D" else "SOCKS"
                mine = next((t for t in self.tabs.values() if t is not tab and any(
                    int(getattr(x, "listen_port", 0) or 0) == int(lp or 0) and getattr(x, "running", False) for x in t.tunnels)), None)
                if mine is not None:
                    why = f"port {lp} is already forwarded by DVSynq tab '{mine.title}' - the forward is shared, nothing to do"
                else:
                    why = await self.loop.run_in_executor(None, nettools.explain_bind_failure, int(lp or 0), err, owners) if typ in "LD" else err
                tab.tunnel_errors.append({"spec": spec, "reason": why})
                lines.append(f"   {typ} {lh}:{lp} -> {dest}  -  {why}")
            ok = len(specs) - len(failed)
            msg = (f"\r\n\x1b[33m[DVSynq] {len(failed)} of {len(specs)} port forwards not started"
                   + (f" ({ok} running)" if ok else "") + ":\x1b[0m\r\n" + "\r\n".join(lines) + "\r\n")
            if any("in use" in (x["reason"] or "") for x in tab.tunnel_errors):
                msg += ("\x1b[2m   Another program (often PuTTY/SuperPuTTY with the same session open) already has these ports."
                        " Close it, or change the local port in the session's Tunnels tab.\x1b[0m\r\n")
            tab.ingest(msg.encode())
        self._changed(tab)

    async def _post_login(self, tab: Tab) -> None:
        for act in tab.session.get("logon_actions") or []:
            exp, send = act.get("expect", ""), act.get("send", "")
            if exp:
                try:
                    await self.wait_for(tab, exp, float(act.get("timeout") or 15), since=0)
                except asyncio.TimeoutError:
                    tab.ingest(f"\r\n[DVSynq] logon action: '{exp}' not seen, stopping actions\r\n".encode())
                    return
                except TransportError:                           # the tab was closed meanwhile
                    return
            if send:
                self.write(tab, _unescape(send))
                await asyncio.sleep(0.15)
        cmds = [c for c in (tab.session.get("startup_commands") or "").splitlines() if c.strip()]
        if cmds:
            await asyncio.sleep(0.6)
            for c in cmds:
                self.write(tab, c + "\r")
                await asyncio.sleep(0.25)

    @staticmethod
    def _fail_waiters(tab: Tab, why: str, commands_only: bool = False) -> None:
        """Whoever waits for output of this tab gets an answer now, not after the time limit."""
        for rx, _, f in tab.waiters:
            if not f.done() and (not commands_only or rx.pattern.startswith("__DT")):
                f.set_exception(TransportError(why))

    def _on_closed(self, tab: Tab, reason: str) -> None:
        for tn in tab.tunnels:
            tn.stop(leaving=True)
        tab.tunnels = []
        if tab.id not in self.tabs:
            return
        if tab.user_closed:
            return
        self._status(tab, "closed", reason)
        self._fail_waiters(tab, "The connection closed while the command was running.", commands_only=True)
        tab.ingest(f"\r\n\x1b[33m[DVSynq] session closed: {reason}\x1b[0m\r\n".encode())
        if tab.session.get("auto_reconnect"):
            self._schedule_reconnect(tab)

    def _schedule_reconnect(self, tab: Tab) -> None:
        if tab.reconnects >= 20:
            return
        tab.reconnects += 1
        delay = min(30, 2 * tab.reconnects)
        tab.ingest(f"\r\n[DVSynq] auto-reconnect #{tab.reconnects} in {delay}s...\r\n".encode())

        async def go():
            await asyncio.sleep(delay)
            if tab.id in self.tabs and not tab.user_closed and tab.status in ("closed", "error"):
                self._status(tab, "connecting")
                await self._connect(tab, None)
        background(go())

    async def reconnect(self, tab: Tab, password: str | None = None) -> None:
        self.cancel_inline(tab)
        if tab.transport and not tab.transport.closed:
            tab.user_closed = True
            tab.transport.close()
        tab.user_closed = False
        self._status(tab, "connecting")
        await self._run_connect(tab, password)

    def close(self, tab: Tab) -> None:
        if tab.id in self.tabs:
            self.closed = [*self.closed[-19:], dict(tab.session)]
        tab.user_closed = True
        self.cancel_inline(tab)
        self._drop_preauth(tab)
        for tn in tab.tunnels:
            tn.stop(leaving=True)
        if tab.transport:
            try:
                tab.transport.close()
            except Exception:
                pass
        self._end_log(tab)
        self.tabs.pop(tab.id, None)
        if tab.id in self.order:
            self.order.remove(tab.id)
        self._fail_waiters(tab, "The tab was closed.")
        self.emit({"t": "tab_closed", "tab": tab.id})

    # --------------------------------------------------------------- io
    def write(self, tab: Tab, data: str) -> None:
        if tab.prompt_fut is not None:          # answering "login as:" / "password:"
            self._inline_key(tab, data)
            return
        if not tab.transport or tab.status != "connected":
            if tab.status in ("closed", "error") and data in ("\r", "\n") and not tab.user_closed and tab.session.get("protocol", "ssh") == "ssh":
                background(self.reconnect(tab))        # PuTTY "press Enter to reconnect"
            return
        raw = data.encode(tab.session.get("encoding") or "utf-8", "replace")
        tab.bytes_out += len(raw)
        if tab.recording is not None:
            now = time.time()
            tab.recording.append({"d": data, "dt": round(now - tab.rec_t, 3)})
            tab.rec_t = now
        try:
            tab.transport.send(raw)
        except Exception as e:
            self._on_closed(tab, f"write failed: {e}")

    def resize(self, tab: Tab, cols: int, rows: int) -> None:
        cols, rows = max(10, min(1000, int(cols))), max(3, min(200, int(rows)))
        tab.cols, tab.rows = cols, rows
        if tab.transport and tab.status == "connected":
            try:
                tab.transport.fit(cols, rows)
            except Exception:
                pass

    async def wait_for(self, tab: Tab, pattern: str, timeout: float = 30, since: int | None = None):
        rx = re.compile(pattern, re.M)
        start = tab.stream_end if since is None else since
        fut = self.loop.create_future()
        tab.waiters.append((rx, start, fut))
        tab._check_waiters()
        return await asyncio.wait_for(fut, timeout)

    async def exec(self, tab: Tab, command: str, timeout: float = 60) -> dict:
        """Run a command and capture its output. There is one way only: typed into the terminal, where the user sees the
        command and the output. DVSynq has no hidden command channel. An echoed marker tells where it ends."""
        tr = tab.transport
        if not tr or tab.status != "connected":
            raise TransportError(f"tab {tab.id} is not connected ({tab.status})")
        async with tab.exec_lock:
            n = next(_counter)
            marker = f"__DT{n}END"
            start = tab.stream_end
            if tab.transport is not tr or tab.status != "connected":
                raise TransportError("Connection changed while waiting for terminal")
            family = getattr(tr, "family", "sh")             # a local shell on Windows: cmd, PowerShell, or bash (Git Bash, WSL)
            if family == "cmd":
                typed = f"(call )&{command}"                 # (call ) sets the code to 0: echo and others keep the one of the command before
                line = f"{typed}\recho {marker}_%errorlevel%_"
            elif family == "ps":
                line = f'{command}; Write-Output "{marker}_$(if ($?) {{0}} elseif ($LASTEXITCODE) {{$LASTEXITCODE}} else {{1}})_"'
            else:
                sep = " " if command.rstrip().endswith((";", "&")) else "; "
                line = f"{command}{sep}echo {marker}_$?_"
            self.write(tab, line + "\r")
            t0 = time.time()
            try:
                m, a, _ = await self.wait_for(tab, rf"{marker}_(-?\d+)_", timeout, since=start)
                body = tab.text_between(start, a)
                code = int(m.group(1))
                to = False
            except asyncio.TimeoutError:
                body = tab.text_between(start, tab.stream_end)
                code, to = None, True
            if family == "cmd":                              # the marker is typed as a line of its own: what is between the two typed lines is the output
                line, k = typed, body.rfind("echo " + marker)
                body = body[:body.rfind("\n", 0, k) + 1] if k >= 0 else body
            lines = body.replace("\r\n", "\n").replace("\r", "").split("\n")
            if "\n" not in command.strip() and (echo := _typed_echo(body, line)):
                lines = body[echo:].replace("\r\n", "\n").replace("\r", "").split("\n")
            elif lines and marker in lines[0]:
                lines = lines[1:]  # drop echoed command
            out = "\n".join(_clean_line(x) for x in lines).rstrip()
            out = re.sub(r"\n?[^\n]*$", "", out) if out.endswith(marker) else out
            return {"exit_code": code, "stdout": out, "stderr": "", "timed_out": to,
                    "seconds": round(time.time() - t0, 2), "via": "terminal"}

    # --------------------------------------------------------------- logging
    def start_log(self, tab: Tab) -> str:
        if tab.log_fh:
            return tab.log_fh.name
        safe = re.sub(r"[^\w.-]+", "_", tab.title)[:60].strip("._") or "terminal"
        stem, n = f"{dt.datetime.now():%Y%m%d-%H%M%S}_{safe}", 1
        while True:                                       # two tabs with the same name in the same second: a file each
            path = self.store.root / "logs" / f"{stem}{'' if n == 1 else f'_{n}'}.log"
            try:
                tab.log_fh = open(path, "x", encoding="utf-8")
                break
            except FileExistsError:
                n += 1
        now, st = time.time(), self.store.settings
        tab.log_text = Lines()
        if tab.alt:
            tab.log_text.alt_from = now
        who = "@".join(x for x in (tab.session.get("username"), tab.session.get("host")) if x)
        if st.get("log_timestamps", True):
            tab._log_lines([f"--- log of {tab.title}{f' ({who})' if who and who != tab.title else ''}. Times are {zone(now, bool(st.get('times_utc')))}. A line has the time when it was finished ---"], now)
        self._changed(tab)
        return str(path)

    @staticmethod
    def _end_log(tab: Tab) -> None:
        if tab.log_fh:
            tab.log_event("end of the log")
            if rest := tab.log_text.rest():                # without times: the last prompt still belongs to it
                tab._log_lines([rest], time.time())
        fh, tab.log_fh = tab.log_fh, None
        try:
            fh and fh.close()
        except OSError:                                   # the last lines do not fit on the disk: the tab closes all the same
            pass

    def stop_log(self, tab: Tab) -> None:
        if tab.log_fh:
            self._end_log(tab)
            self._changed(tab)

    # --------------------------------------------------------------- macros
    def start_recording(self, tab: Tab) -> None:
        tab.recording = []
        tab.rec_t = time.time()
        self._changed(tab)

    def stop_recording(self, tab: Tab, name: str) -> dict:
        steps = tab.recording or []
        tab.recording = None
        macro = {"name": name, "steps": steps, "created": time.time()}
        if steps:
            self.store.macros[name] = macro
            self.store.save_macros()
        else:
            self.emit({"t": "toast", "level": "warn", "msg": "Nothing was typed while recording, so no macro was saved."})
        self._changed(tab)
        return macro

    async def play_macro(self, tab: Tab, name: str, speed: float = 1.0) -> int:
        m = self.store.macros.get(name)
        if not m:
            raise KeyError(f"macro '{name}' not found")
        route = {tab.id: tab.connection_id}
        for st in m["steps"]:
            await asyncio.sleep(min(2.0, float(st.get("dt", 0))) / max(0.1, speed))
            self.resolve_route([tab.id], route)
            self.write(tab, st["d"])
        return len(m["steps"])

    async def measure_latency(self) -> None:
        for tab in list(self.tabs.values()):
            tr = tab.transport
            if tab.status != "connected" or not tr or tr.protocol != "ssh":
                continue
            def ping():
                t0 = time.time()
                tr.client.get_transport().global_request("keepalive@openssh.com", wait=True)
                return (time.time() - t0) * 1000
            try:
                tab.latency_ms = round(await asyncio.wait_for(self.loop.run_in_executor(None, ping), 8), 1)
            except Exception:
                tab.latency_ms = None
            self._changed(tab)


def _unescape(s: str) -> str:
    return s.replace("\\r", "\r").replace("\\n", "\n").replace("\\t", "\t").replace("\\e", "\x1b")
