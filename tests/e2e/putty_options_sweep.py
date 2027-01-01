"""Every option of the session window, set by hand in that window, and what it does to a real connection.

superputty_sweep looks at settings that are imported. Here each one is clicked: in the window of a saved session before it is
opened, and in "Change Settings" of an open tab. Sessions come from a SuperPuTTY export with invented names, or from a file of
your own (--xml FILE, see the lab notes in docs/testing.md): nothing of it is printed.

    sudo bash tests/e2e/setup_sshd.sh && python tests/e2e/putty_options_sweep.py --out po_out
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import json
import os
os.environ.setdefault("DVSYNQ_UI", "minimal")
import re
import shutil
import socket
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(Path(__file__).resolve().parent), str(ROOT)]

from hold import held  # noqa: E402
from superputty_sweep import ip_of, relay, web  # noqa: E402
from tunnel_import_sweep import free, http_via  # noqa: E402
from ui_sweep import PW, Sweep, evidence_shots  # noqa: E402
from dvsynq import __version__  # noqa: E402
from dvsynq.__main__ import _free_port, start_server  # noqa: E402


def listen(fn, host="127.0.0.1") -> int:
    """fn(connection) in a thread for each caller."""
    s = socket.socket()
    s.bind((host, 0))
    s.listen(50)

    def loop():
        while True:
            c, _ = s.accept()
            threading.Thread(target=guarded, args=(c,), daemon=True).start()

    def guarded(c):
        try:
            fn(c)
        except OSError:
            pass
        finally:
            c.close()
    threading.Thread(target=loop, daemon=True).start()
    return s.getsockname()[1]


def join(a, b):
    def copy(x, y):
        try:
            while d := x.recv(65536):
                y.sendall(d)
        except OSError:
            pass
        for s in (x, y):
            try:
                s.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
    t = threading.Thread(target=copy, args=(b, a), daemon=True)
    t.start()
    copy(a, b)


class Proxies:
    """One of each kind that PuTTY knows. They ask for a name and a password, and write down whom they led where."""

    def __init__(self):
        self.seen: list[tuple] = []
        self.ports = {k: listen(getattr(self, k)) for k in ("socks4", "socks5", "http", "telnet")}

    def _go(self, c, kind, who, host, port, ok=b""):
        self.seen.append((kind, who, host, port))
        up = socket.create_connection((host, port), 5)
        c.sendall(ok)
        join(c, up)

    def socks4(self, c):
        h = c.recv(8)
        rest = b""
        while rest.count(b"\0") < (2 if h[4:7] == b"\0\0\0" else 1):
            rest += c.recv(1)
        user, *more = rest.split(b"\0")
        host = more[0].decode() if h[4:7] == b"\0\0\0" else socket.inet_ntoa(h[4:8])
        self._go(c, "socks4", user.decode(), host, int.from_bytes(h[2:4], "big"), b"\0\x5a" + bytes(6))

    def socks5(self, c):
        n = c.recv(2)[1]
        if 2 not in c.recv(n):
            return c.sendall(b"\5\xff")
        c.sendall(b"\5\2")
        u = c.recv(2)[1]
        user = c.recv(u).decode()
        pw = c.recv(c.recv(1)[0]).decode()
        if pw != "proxy-pw":
            return c.sendall(b"\1\1")
        c.sendall(b"\1\0")
        t = c.recv(4)[3]
        host = socket.inet_ntoa(c.recv(4)) if t == 1 else c.recv(c.recv(1)[0]).decode()
        self._go(c, "socks5", user, host, int.from_bytes(c.recv(2), "big"), b"\5\0\0\1" + bytes(6))

    def http(self, c):
        head = b""
        while b"\r\n\r\n" not in head:
            head += c.recv(1)
        m = re.match(rb"CONNECT ([^ :]+):(\d+)", head)
        a = re.search(rb"Proxy-Authorization: Basic (\S+)", head, re.I)
        who = base64.b64decode(a[1]).decode() if a else ""
        if not who.endswith(":proxy-pw"):
            return c.sendall(b"HTTP/1.1 407 Proxy Authentication Required\r\n\r\n")
        self._go(c, "http", who.split(":")[0], m[1].decode(), int(m[2]), b"HTTP/1.1 200 OK\r\n\r\n")

    def telnet(self, c):
        line = b""
        while not line.endswith(b"\n"):
            line += c.recv(1)
        _, host, port, who = line.decode().split()
        self._go(c, "telnet", who, host, int(port))


async def run(out: Path, xml: str | None):
    from playwright.async_api import async_playwright
    W = Sweep(out)
    loop = asyncio.get_running_loop()
    core, link, _, stop = await loop.run_in_executor(None, start_server, _free_port(), tempfile.mkdtemp(prefix="dvs_po_"))
    W.core, W.base = core, link.split("/?")[0]
    st, S = core.store, W.chk
    errors: list[str] = []
    if xml:
        await core.import_sessions("file", data=Path(xml).read_bytes(), filename="Sessions.XML")
        base = [s for s in st.sessions if s["protocol"] == "ssh" and not s.get("tunnels") and s["host"] not in ("localhost", "127.0.0.1")]
    else:
        base = []
        for n in range(40):
            relay(ip_of(n), 2222, 2222)
            base.append(st.upsert_session({"name": f"{('web', 'db', 'cache', 'node')[n % 4]}-{n + 1}", "folder": f"Shop/{('London', 'Paris')[n % 2]}", "host": ip_of(n), "port": 2222,
                                           "username": "opsuser"}))
    turn = iter(base * 9)
    px = Proxies()
    site = ("127.9.8.9", web("127.9.8.9"))
    off = lambda f, *a: loop.run_in_executor(None, f, *a)        # noqa: E731

    async def on_core(coro):
        return await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(coro, core.tabs.loop))

    async def until(f, secs=8.0):
        for _ in range(int(secs * 10)):
            if f():
                return True
            await asyncio.sleep(0.1)
        return bool(f())

    async def answering():
        seen = set()
        while True:
            await asyncio.sleep(0.05)
            for t in list(core.tabs.tabs.values()):
                if t.prompt_fut is None or t.prompt_fut.done():
                    seen = {x for x in seen if x[0] != t.id}
                    continue
                last = (re.sub(r"\x1b\[[0-9;?]*[a-zA-Z]", "", t.stream[-300:]).rstrip().splitlines() or [""])[-1]
                if not last.endswith(":") or (t.id, id(t.prompt_fut), last) in seen:
                    continue
                seen.add((t.id, id(t.prompt_fut), last))
                core.tabs.loop.call_soon_threadsafe(core.tabs.write, t, ("opsuser" if last.endswith("login as:") else PW) + "\r")

    chrome = os.environ.get("E2E_CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
    async with async_playwright() as p:
        b = await (p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch())
        ctx = await held(await b.new_context(viewport={"width": 1500, "height": 940}))
        await ctx.grant_permissions(["clipboard-read", "clipboard-write"])
        pg = await ctx.new_page()
        W.pg = pg
        js = pg.evaluate
        asked: list[str] = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.on("dialog", lambda d: (asked.append(d.message), asyncio.ensure_future(d.accept())))
        await pg.add_init_script("""window.__beeps = 0; window.AudioContext = class { createOscillator() { return { frequency: {}, connect() {}, start() { window.__beeps++ }, stop() {} } }
            createGain() { return { gain: {}, connect() {} } } get currentTime() { return 0 } };""")
        person = asyncio.ensure_future(answering())
        await pg.goto(link)
        await pg.wait_for_timeout(1000)

        async def put(opts: dict):
            """Sets controls of the open window, as a person does: page first, then the control."""
            for k, v in opts.items():
                page = await js("k => (document.querySelector('.pcfg #' + k) || document.querySelector(`.pcfg input[name=\"${k}\"]`)).closest('[data-mt]').dataset.mt", k)
                await pg.click(f'.pcfg .ptree [data-mt="{page}"]')
                if await pg.query_selector(f'.pcfg input[name="{k}"]'):
                    await pg.check(f'.pcfg input[name="{k}"][value="{v}"]')
                elif isinstance(v, bool):
                    await pg.set_checked(f"#{k}", v)
                elif await js("k => document.getElementById(k).tagName === 'SELECT'", k):
                    await pg.select_option(f"#{k}", v)
                elif await js("k => document.getElementById(k).type === 'color'", k):
                    await js("([k, v]) => { document.getElementById(k).value = v }", [k, v])
                else:
                    await pg.fill(f"#{k}", str(v))

        async def press(name):
            await pg.click(f'.overlay .mf button:text-is("{name}")')
            await pg.wait_for_selector(".pcfg", state="detached")

        async def window(s):
            await js(f"editSession(findSession('{s['id']}'))")
            await pg.wait_for_selector(".pcfg")

        async def opened(before, secs=15, sid=None):
            new = lambda: next((t for i, t in core.tabs.tabs.items() if i not in before and sid in (None, t.session["id"])), None)     # noqa: E731
            await until(lambda: new() and new().status in ("connected", "error", "closed"), secs)
            t = new()
            if t and t.status == "connected":
                await until(lambda: t.transport.session.get("no_shell") or "$" in t.stream[-20:] or t.session["protocol"] not in ("ssh", "local"), 5)
                await pg.wait_for_function("id => S.active === id && S.tabs.get(id).term", arg=t.id)
                await pg.wait_for_timeout(150)
                await js("S.tabs.get(S.active).term.focus()")
            return t

        async def session(opts: dict, **plain):
            """Takes the next session of the list, sets the options in its window, presses Open."""
            s = st.upsert_session({**{k: v for k, v in next(turn).items() if k != "id"}, **plain})      # a copy: the list itself stays as it came
            core.broadcast_sessions()
            await pg.wait_for_function("id => S.state.sessions.sessions.some(x => x.id === id)", arg=s["id"])
            before = set(core.tabs.tabs)
            await window(s)
            await put(opts)
            await press("Open")
            return await opened(before, sid=s["id"])

        async def change(t, opts: dict):
            """Change Settings of an open tab, Apply."""
            await js(f"activate('{t.id}'); tabSettings(S.tabs.get('{t.id}'))")
            await pg.wait_for_selector(".pcfg")
            await put(opts)
            await press("Apply")
            await pg.wait_for_timeout(250)
            await js("S.tabs.get(S.active).term.focus()")

        async def send(t, text, want=None, secs=6):
            n = len(t.stream)
            await pg.keyboard.type(text)
            await pg.keyboard.press("Enter")
            if want is None:
                return await pg.wait_for_timeout(500)
            return await until(lambda: want in t.stream[n:].replace("\r", ""), secs)

        async def shut(*tabs):
            for t in tabs:
                if t and t.id in core.tabs.tabs:
                    core.tabs.loop.call_soon_threadsafe(core.tabs.close, t)
            await pg.wait_for_timeout(300)
        opt = lambda t, k: js("([i, k]) => S.tabs.get(i).term.options[k]", [t.id, k])          # noqa: E731

        # ------------------------------------------------------------------ the pages, one after the other
        async def s_page_session(r):
            s = next(turn)
            await window(s)
            for v, port in (("serial", None), ("ssh", "22")):
                await pg.click('.pcfg .ptree [data-mt="session"]')
                await pg.check(f'input[name="f-ct"][value="{v}"]')
                S(r, f"connection type {v}", await pg.input_value("#f-protocol") == v and (port is None or await pg.input_value("#f-port") == port))
            await pg.click('.pcfg .ptree [data-mt="session"]')
            for v, port in (("telnet", "23"), ("raw", "23"), ("rdp", "3389"), ("vnc", "5900"), ("ssh", "22")):
                await pg.select_option("#f-protocol", v)
                S(r, f"{v}: port {port}, and the right type is marked", await pg.input_value("#f-port") == port and
                  await js("document.querySelector('input[name=f-ct]:checked').value") == ("ssh" if v == "ssh" else "other"))
            n = await js("document.querySelector('#f-slist').options.length")
            S(r, f"the list has all {n} saved sessions", n == len([x for x in st.sessions]))
            other = base[7]
            await pg.fill("#f-sfind", other["name"])
            S(r, "the filter of the list", 0 < await js("document.querySelector('#f-slist').options.length") < n)
            await pg.select_option("#f-slist", other["id"])
            await pg.click("#f-sload")
            await pg.wait_for_timeout(300)
            S(r, "Load fills the window with that session", await pg.input_value("#f-host") == other["host"] and await pg.input_value("#f-name") == other["name"])
            await js("document.querySelector('.overlay [data-close]').click(); editSession({})")
            await pg.wait_for_selector(".pcfg")
            await pg.fill("#f-host", "192.0.2.77")
            await pg.fill("#f-name", "saved by button")
            await pg.click("#f-ssave")
            await pg.wait_for_timeout(600)
            new = next((x for x in st.sessions if x["name"] == "saved by button"), None)
            S(r, "Save keeps the window open and stores the session", new and await pg.query_selector(".pcfg") is not None)
            await pg.fill("#f-sfind", "saved by")
            await pg.select_option("#f-slist", new["id"])
            await pg.click("#f-sdel")
            await pg.wait_for_timeout(700)
            S(r, "Delete asks and removes it", not any(x["name"] == "saved by button" for x in st.sessions) and any("saved by button" in a for a in asked), asked[-2:])
            await js("document.querySelector('.overlay [data-close]').click()")
            for how, code, goes in (("always", 3, True), ("clean", 0, True), ("clean", 3, False), ("", 0, False)):
                t = await session({"f-coe": how})
                await send(t, f"exit {code}")
                await pg.wait_for_timeout(900)
                S(r, f"close on exit '{how or 'never'}', exit code {code}: the tab {'goes' if goes else 'stays'}", (t.id not in core.tabs.tabs) == goes, (t.status, t.reason))
                await shut(t)
            t = await session({"f-nocolor": False, "f-color": "#ff8800", "f-prod": "on", "f-notes": "call the shop first"})
            tab = f'.tab[data-tid="{t.id}"]'
            S(r, "tab colour", await js("s => getComputedStyle(document.querySelector(s)).getPropertyValue('--tc').trim()", tab) == "#ff8800")
            S(r, "production: the red mark", await pg.query_selector(tab + " .prod-tag") is not None)
            S(r, "notes are kept", st.find_session(t.session["id"])["notes"] == "call the shop first")
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_colour_production.png"))
            await change(t, {"f-nocolor": True, "f-prod": "off"})
            S(r, "both off again, in the open tab", await pg.query_selector(tab + " .prod-tag") is None and await js("s => getComputedStyle(document.querySelector(s)).getPropertyValue('--tc').trim()", tab) != "#ff8800")
            await shut(t)
        await W.step("Page Session: type, saved sessions, closing, colour, production", s_page_session)

        async def s_terminal(r):
            t = await session({"f-log": True})
            await send(t, "echo LOGGED_$((40+2))", "LOGGED_42")
            name = getattr(t.log_fh, "name", "")
            t.log_fh and t.log_fh.flush()
            S(r, "log all output: the file has it", name and "LOGGED_42" in Path(name).read_text("utf-8", "replace"), name and Path(name).name)
            await shut(t)
            for on in (False, True):
                t = await session({"f-eol": on, "f-hl": on})
                await send(t, "stty -onlcr; clear; printf 'abc\\ndef\\n'; stty onlcr")
                await pg.wait_for_timeout(300)
                col = await js("i => { const b = S.tabs.get(i).term.buffer.active; for (let y = 0; y < b.length; y++) { const l = b.getLine(y).translateToString(true); if (/^ *def/.test(l)) return l.search('def'); } return -1 }", t.id)
                S(r, f"implicit CR in every LF {'on' if on else 'off'}: the second line starts at column {0 if on else 3}", col == (0 if on else 3), col)
                await send(t, "clear; echo one ERROR here")
                red = await js("""i => { const b = S.tabs.get(i).term.buffer.active; for (let y = b.length - 1; y >= 0; y--) { const l = b.getLine(y), x = l.translateToString(true).indexOf('ERROR');
                    if (x > 3 && !l.translateToString(true).includes('echo')) return !l.getCell(x).isFgDefault(); } return null }""", t.id)
                S(r, f"highlighting {'on' if on else 'off'}", red is on, red)
                await shut(t)
            t = await session({"f-eol": False})
            await change(t, {"f-eol": True})
            S(r, "changed in the open tab: at once", await opt(t, "convertEol") is True)
            await shut(t)

            got = []

            def silent(c):                                 # a service that does not echo: mail, a printer port
                c.sendall(b"220 ready\r\n")
                while d := c.recv(1000):
                    got.append(d)
            raw = listen(silent)
            screen = lambda t: js("i => { const b = S.tabs.get(i).term.buffer.active; return [...Array(b.length).keys()].map(y => b.getLine(y).translateToString(true)).join('\\n').trim() }", t.id)   # noqa: E731
            for how, shows in (("on", True), ("off", False), ("", True)):
                got.clear()
                t = await session({"f-protocol": "raw", "f-host": "127.0.0.1", "f-port": raw, "f-lecho": how}, username="")
                await pg.keyboard.type("HELP mex")
                await pg.keyboard.press("Backspace")
                await pg.keyboard.type("!")
                await pg.keyboard.press("Enter")
                await pg.wait_for_timeout(400)
                text = await screen(t)
                S(r, f"raw connection, local echo '{how or 'auto'}': what I type is {'shown' if shows else 'not shown'}", ("HELP me!" in text) is shows, text)
                S(r, "... and sent", b"".join(got).startswith(b"HELP me"), got)
                await shut(t)

            def chatty(c):                                 # a telnet server that echoes, as it says
                c.sendall(b"\xff\xfb\x01\xff\xfb\x03login: ")
                while d := c.recv(1000):
                    c.sendall(re.sub(rb"\xff[\xfb-\xfe].", b"", d))
            t = await session({"f-protocol": "telnet", "f-host": "127.0.0.1", "f-port": listen(chatty), "f-lecho": ""}, username="")
            await pg.wait_for_timeout(300)
            await pg.keyboard.type("john")
            await pg.wait_for_timeout(500)
            S(r, "telnet, auto: the server echoes, so nothing is doubled", "login: john" in await screen(t) and "jj" not in await screen(t), await screen(t))
            await shut(t)
            t = await session({"f-protocol": "telnet", "f-host": "127.0.0.1", "f-port": listen(silent), "f-lecho": ""}, username="")
            await pg.keyboard.type("john")
            await pg.wait_for_timeout(500)
            S(r, "telnet, auto: the server does not echo, so DVSynq does", "john" in await screen(t), await screen(t))
            await shut(t)
        await W.step("Pages Logging and Terminal: log, line ends, highlighting, local echo", s_terminal)

        async def s_keyboard(r):
            for how, want in (("", "till^?"), ("ctrl-h", "till^H")):
                t = await session({"f-bs": how})
                await send(t, "stty -echo erase ^Z; cat -v")
                await pg.keyboard.type("till")
                await pg.keyboard.press("Backspace")
                S(r, f"Backspace sends {want[-2:]}", await send(t, "", want), t.stream[-60:])
                await pg.keyboard.press("Control+c")
                if how == "":
                    await change(t, {"f-bs": "ctrl-h"})
                    await send(t, "cat -v")
                    await pg.keyboard.press("Backspace")
                    S(r, "changed in the open tab: at once", await send(t, "", "^H"), t.stream[-60:])
                await shut(t)
            for how, flash, beep in (("none", 0, 0), ("visual", 1, 0), ("sound", 0, 1), ("", 1, 0)):
                t = await session({"f-bell": how})
                await js("i => { window.__beeps = 0; window.__flash = 0; const w = S.tabs.get(i).wrap; new MutationObserver(() => { if (w.classList.contains('bell')) window.__flash = 1 }).observe(w, {attributes: true}) }", t.id)
                await send(t, "printf '\\a'")
                await pg.wait_for_timeout(300)
                got = [await js("window.__flash"), min(1, await js("window.__beeps"))]
                S(r, f"bell '{how or 'global setting'}'", got == [flash, beep], got)
                await shut(t)
            for off_ in (False, True):
                t = await session({"f-nobp": off_, "f-rtitle": off_})
                await send(t, "printf '\\033[?2004h'; cat -v")
                await js("navigator.clipboard.writeText('pasted')")
                await pg.keyboard.press("Shift+Insert")
                S(r, f"bracketed paste {'disabled: the plain text' if off_ else 'on: the marks are sent'}", await send(t, "", "pasted") and ("^[[200~pasted" in t.stream) is not off_, t.stream[-80:])
                await pg.keyboard.press("Control+c")
                old = t.title
                await send(t, "printf '\\033]0;from the server\\007'; sleep 3")
                await pg.wait_for_timeout(700)
                S(r, f"the server {'may' if off_ else 'may not'} set the title", (t.title == "from the server") is off_ and bool(old), t.title)
                await shut(t)
        await W.step("Pages Keyboard, Bell and Features", s_keyboard)

        async def s_window(r):
            t = await session({"f-cols": 91, "f-rows": 27, "f-sb": 700, "f-wt": "Counter 7"})
            S(r, "columns and rows: the server sees them", await send(t, "stty size", "27 91"), t.stream[-60:])
            S(r, "window title", "Counter 7" in await pg.inner_text(f'.tab[data-tid="{t.id}"]'))
            await send(t, "seq 1 3000", "3000")
            await pg.wait_for_timeout(300)
            n = await js("i => S.tabs.get(i).term.buffer.active.length", t.id)
            S(r, "lines of scrollback", n == 727, n)
            await change(t, {"f-cols": 0, "f-rows": 0})
            await send(t, "stty size")
            c, rows = await js("i => [S.tabs.get(i).term.cols, S.tabs.get(i).term.rows]", t.id)
            S(r, "0 × 0 in the open tab: it fits again, and the server knows", c > 100 and f"{rows} {c}" in t.stream[-200:], (c, rows, t.stream[-60:]))
            await change(t, {"f-cols": 77})
            await send(t, "stty size")
            c2, rows2 = await js("i => [S.tabs.get(i).term.cols, S.tabs.get(i).term.rows]", t.id)
            S(r, "only the columns set: the rows still fit", c2 == 77 and abs(rows2 - rows) <= 1 and f"{rows2} 77" in t.stream[-200:], (c2, rows2))
            await change(t, {"f-wt": "Counter 8", "f-cols": 0})
            S(r, "another window title in the open tab", "Counter 8" in await pg.inner_text(f'.tab[data-tid="{t.id}"]'), t.title)
            await change(t, {"f-wt": ""})
            S(r, "no window title any more: the name of the session again", t.title == t.session["name"], t.title)
            await shut(t)
            t = await session({"f-font": "DejaVu Sans Mono", "f-fs": 22, "f-cur": "underline", "f-blink": "on", "f-tt": "dracula"})
            S(r, "font, size, cursor, blinking", [await opt(t, k) for k in ("fontSize", "cursorStyle", "cursorBlink")] == [22, "underline", True] and "DejaVu Sans Mono" in await opt(t, "fontFamily"),
              [await opt(t, k) for k in ("fontFamily", "fontSize", "cursorStyle", "cursorBlink")])
            one = await js("i => S.tabs.get(i).term.options.theme.background", t.id)
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_font_cursor_colours.png"))
            await change(t, {"f-font": "", "f-fs": 0, "f-cur": "bar", "f-blink": "off", "f-tt": ""})
            S(r, "changed in the open tab: at once", [await opt(t, k) for k in ("cursorStyle", "cursorBlink")] == ["bar", False] and await opt(t, "fontSize") == st.settings["font_size"])
            S(r, "colour scheme of the session, and the global one again", one != await js("i => S.tabs.get(i).term.options.theme.background", t.id) and one.lower() == "#282a36", one)
            await change(t, {"f-fs": 60})
            S(r, "a very large font, as on a wall screen", await opt(t, "fontSize") == 60, await opt(t, "fontSize"))
            await shut(t)
            for how in ("on", "off"):
                t = await session({"f-cc": how})
                asked.clear()
                await pg.keyboard.press("Control+w")
                await until(lambda: t.id not in core.tabs.tabs, 3)
                S(r, f"warn before closing '{how}'", bool(asked) is (how == "on") and t.id not in core.tabs.tabs, asked)
        await W.step("Pages Window, Appearance, Behaviour and Colours", s_window)

        async def s_charset(r):
            for enc, text in (("utf-8", "Käse €"), ("latin-1", "Käse ñ"), ("cp1252", "Käse €"), ("cp437", "Käse ±"), ("cp850", "Käse õ"), ("koi8-r", "касса"), ("shift_jis", "レジ"), ("gb18030", "收银")):
                t = await session({"f-enc": enc})
                hex_ = text.encode(enc).hex()
                S(r, f"{enc}: shown right", await send(t, f"printf '{''.join(chr(92) + oct(x)[2:].zfill(3) for x in text.encode(enc))}.\\n'", text + "."), t.stream[-60:])
                await send(t, "stty -echo; head -n1 | od -An -tx1 | tr -d ' \\n'; echo =")
                S(r, f"{enc}: typed right", await send(t, text, hex_ + "0a="), t.stream[-60:])
                await shut(t)
            t = await session({"f-enc": "utf-8"})
            await change(t, {"f-enc": "cp1252"})
            S(r, "changed in the open tab: at once", await send(t, "printf '\\200uro\\n'", "€uro"), t.stream[-60:])
            await shut(t)
        await W.step("Page Translation: every character set, both ways", s_charset)

        async def s_selection(r):
            box = "i => { const q = S.tabs.get(i).wrap.querySelector('.xterm-screen').getBoundingClientRect(), t = S.tabs.get(i).term; return [q.x, q.y, q.width / t.cols, q.height / t.rows] }"
            for cos in ("on", "off"):
                t = await session({"f-cos": cos, "f-rc": "paste" if cos == "on" else "menu"})
                await send(t, "clear; echo SELECTED")
                await js("navigator.clipboard.writeText('before')")
                x, y, w, h = await js(box, t.id)
                row = await js("i => { const b = S.tabs.get(i).term.buffer.active; for (let y = 0; y < 50; y++) if (b.getLine(b.viewportY + y)?.translateToString(true) === 'SELECTED') return y; return -1 }", t.id)
                await pg.mouse.dblclick(x + w * 3, y + h * (row + .5))
                await pg.wait_for_timeout(500)
                clip = await js("navigator.clipboard.readText()")
                S(r, f"copy on select '{cos}'", clip == ("SELECTED" if cos == "on" else "before"), clip)
                await js("i => S.tabs.get(i).term.clearSelection()", t.id)
                n = len(t.stream)
                await pg.mouse.click(x + w * 30, y + h * 8, button="right")
                await pg.wait_for_timeout(500)
                menu = await js("!document.querySelector('#ctxmenu').classList.contains('hidden')")
                S(r, "right mouse button: " + ("pastes" if cos == "on" else "opens the menu"), (not menu and "SELECTED" in t.stream[n:]) if cos == "on" else (menu and "before" not in t.stream[n:]), (menu, t.stream[n:]))
                await pg.keyboard.press("Escape")
                if cos == "on":
                    await pg.keyboard.down("Shift")
                    await pg.mouse.click(x + w * 30, y + h * 8, button="right")
                    await pg.keyboard.up("Shift")
                    await pg.wait_for_timeout(300)
                    S(r, "Shift and the right button: always the menu", await js("!document.querySelector('#ctxmenu').classList.contains('hidden')"))
                    await pg.keyboard.press("Escape")
                await shut(t)
        await W.step("Page Selection: copy and paste with the mouse", s_selection)

        async def s_connection(r):
            for on in (True, False):
                t = await session({"f-nodelay": on, "f-ka": 7 if on else 0, "f-comp": on})
                tr = t.transport.client.get_transport()
                S(r, f"Nagle's algorithm {'disabled' if on else 'left on'}", bool(tr.sock.getsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY)) is on)
                ka = tr.packetizer._Packetizer__keepalive_interval
                S(r, f"keepalives {'every 7 s' if on else 'off'}", ka == (7 if on else 0), ka)
                S(r, f"compression {'on' if on else 'off'}", ("zlib" in str(tr.local_compression)) is on, tr.local_compression)
                await shut(t)
            for on in (True, False):
                t = await session({"f-reconnect": on})
                S(r, "the same box on the page Behaviour follows", st.find_session(t.session["id"])["auto_reconnect"] is on)
                old = t.transport
                old.client.get_transport().close()
                await until(lambda: t.status == "connected" and t.transport is not old, 12 if on else 4)
                S(r, f"reconnect automatically {'on' if on else 'off'}", (t.status == "connected" and t.transport is not old) is on, t.status)
                await shut(t)
            t = await session({"f-username": "opsuser", "f-term": "vt220", "f-env": "DVS_SHOP=a b=c\nLC_TILL=7"})
            S(r, "terminal type and environment variables", await send(t, 'echo "<$TERM|$DVS_SHOP|$LC_TILL>"', "<vt220|a b=c|7>"), t.stream[-80:])
            await shut(t)
            t = await session({"f-username": "", "f-startup": "cd /tmp\necho HERE_$(pwd)", "f-logon": "Last login => read -p Shop: X; echo ANSWERED_$X\\r\nShop: => 7\\r"})
            S(r, "no user name: it is asked", "login as:" in t.stream and t.status == "connected")
            S(r, "logon actions, then the remote commands", await until(lambda: "HERE_/tmp" in t.stream and "ANSWERED_7" in t.stream), t.stream[-200:])
            await shut(t)
            t = await session({"f-username": "opsuser", "f-auth": "password", "f-pw": PW, "f-savepw": False})
            s = st.find_session(t.session["id"])
            S(r, "a password that is not to be saved works once and is not on the disk", t.status == "connected" and "assword:" not in t.stream and not s.get("save_password") and not core.store.session_password(s["id"]), ("assword:" in t.stream, s.get("save_password"), bool(core.store.session_password(s["id"]))))
            await shut(t)
        await W.step("Pages Connection, Data, SSH, Auth and Automation", s_connection)

        async def s_proxy(r):
            for kind, port in px.ports.items():
                px.seen.clear()
                t = await session({"f-pxt": kind, "f-pxh": "127.0.0.1", "f-pxp": port, "f-pxu": "till", "f-pxw": "proxy-pw", "f-pxl": True, **({"f-pxc": "connect %host %port %user\\n"} if kind == "telnet" else {})})
                S(r, f"{kind}: through the proxy, with its user name", t.status == "connected" and px.seen and px.seen[-1][:2] == (kind, "till") and px.seen[-1][3] == t.session["port"], (t.status, t.reason, [x[:2] for x in px.seen]))
                S(r, f"{kind}: the password is not in the settings of the tab", "proxy-pw" not in json.dumps(t.info()))
                await shut(t)
            s = next(turn)
            host = s["host"]
            px.seen.clear()
            t = await session({"f-pxt": "socks5", "f-pxh": "127.0.0.1", "f-pxp": px.ports["socks5"], "f-pxx": "*." + ".".join(host.split(".")[1:]) + "," + ".".join(host.split(".")[:3]) + ".*", "f-pxl": True}, host=host, port=s["port"])
            S(r, "excluded hosts go directly", t.status == "connected" and not px.seen, px.seen and "through the proxy")
            await shut(t)
            t = await session({"f-pxt": "cmd", "f-pxc": "socat - TCP:%host:%port", "f-pxl": True})
            S(r, "local command", t.status == "connected", (t.status, t.reason))
            await shut(t)
            await window(next(turn))
            await put({"f-pxt": "socks5", "f-pxh": "127.0.0.1", "f-pxp": px.ports["socks5"], "f-pxu": "till", "f-pxw": "proxy-pw", "f-pxl": True})
            await pg.click("#f-pxtest")
            await until_js("/✔/.test(document.querySelector('#f-pxres').innerText)")
            S(r, "Test proxy now: works", "✔" in await pg.inner_text("#f-pxres"), await pg.inner_text("#f-pxres"))
            await pg.fill("#f-pxw", "wrong")
            await pg.click("#f-pxtest")
            await until_js("/✖/.test(document.querySelector('#f-pxres').innerText)")
            S(r, "... and says what is wrong", "✖" in await pg.inner_text("#f-pxres"), await pg.inner_text("#f-pxres"))
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_proxy.png"))
            await js("document.querySelector('.overlay [data-close]').click()")
            way = next(turn)
            px.seen.clear()
            t = await session({"f-jump": way["id"]})
            S(r, "SSH jump host: opened first, in its own tab, and used", t.status == "connected" and f"jump host '{way['name']}' is connected - connecting through it" in t.stream
              and any(x.session["id"] == way["id"] for x in core.tabs.tabs.values()), (t.status, t.stream[:300]))
            await shut(*list(core.tabs.tabs.values()))
            first = st.upsert_session({**next(turn), "tunnels": []})
            core.broadcast_sessions()
            await pg.wait_for_timeout(200)
            t = await session({"f-cf": first["id"]}, **({} if xml else {"host": "0.0.0.0"}))             # an address that does not read as "this PC"
            S(r, "Connect this session first", t.status == "connected" and any(x.session["id"] == first["id"] and x.status == "connected" for x in core.tabs.tabs.values()), (t.status, t.session.get("connect_first") == first["id"], [(x.status, x.session["name"]) for x in core.tabs.tabs.values()]))
            await shut(*list(core.tabs.tabs.values()))

        async def until_js(code, secs=8):
            for _ in range(secs * 10):
                if await js(code):
                    return True
                await asyncio.sleep(0.1)
        await W.step("Page Proxy: every type, exceptions, test, jump host", s_proxy)

        async def s_tunnels(r):
            A, B, C, D = (free() for _ in range(4))
            s = next(turn)
            await window(s)
            await pg.click('.pcfg .ptree [data-mt="tunnels"]')

            async def add(kind, src, dst=""):
                await pg.check(f'input[name="f-ttyp"][value="{kind}"]')
                await pg.fill("#f-tsp", str(src))
                dst and await pg.fill("#f-tdst", dst)
                await pg.click("#f-tadd")
            listed = lambda: js("[...document.querySelector('#f-tl').options].map(o => o.text.replace(/\\s+/g, ' '))")         # noqa: E731
            await add("L", A, f"{site[0]}:{site[1]}")
            await add("D", B)
            await add("R", C, f"{site[0]}:{site[1]}")
            S(r, "Add: local, dynamic, remote", await listed() == [f"L{A} {site[0]}:{site[1]}", f"D{B}", f"R{C} {site[0]}:{site[1]}"], await listed())
            n = len(await listed())
            await add("L", A, "x:1")
            await add("L", "abc", "x:1")
            await add("L", D, "nowhere")
            S(r, "a port twice, no number, no port in the destination: refused, with the reason", len(await listed()) == n and await js("document.querySelectorAll('.toast').length") >= 3, await listed())
            await pg.select_option("#f-tl", "2")
            await pg.click("#f-tup")
            S(r, "▲ moves it", (await listed())[1].startswith("R"), await listed())
            await pg.select_option("#f-tl", "1")
            await pg.click("#f-trm")
            S(r, "Remove", len(await listed()) == 2)
            await pg.dispatch_event("#f-tl", "dblclick")
            await js("document.querySelector('#f-tl').selectedIndex = 0")
            await pg.dispatch_event("#f-tl", "dblclick")
            S(r, "a double click takes it back into the fields", await pg.input_value("#f-tsp") == str(A) and await pg.input_value("#f-tdst") == f"{site[0]}:{site[1]}")
            await pg.click("#f-tadd")
            before = set(core.tabs.tabs)
            await press("Open")
            t = await opened(before)
            await until(lambda: len([x for x in t.info()["tunnels"] if x["running"]]) == 2)
            S(r, "they carry data", "SERVICE" in await off(http_via, A) and len([x for x in t.info()["tunnels"] if x["running"]]) == 2, t.info()["tunnels"])
            await change(t, {"f-lall": True})
            await pg.wait_for_timeout(500)
            hosts = {x.get("listen_host") for x in t.session["tunnels"]}
            own = socket.gethostbyname(socket.gethostname())
            other = socket.create_connection((own if not own.startswith("127.0.0.1") else "127.0.0.2", A), 3)
            other.close()
            S(r, "ports for other hosts, in the open tab: reached on another address of this PC", hosts == {"0.0.0.0"}, hosts)
            await js(f"tabSettings(S.tabs.get('{t.id}'), 'tunnels')")
            await pg.wait_for_selector(".pcfg")
            await pg.click("#f-tcheck")
            await pg.wait_for_selector(".chk-table", timeout=15000)
            S(r, "Check tunnels now", await pg.locator(".chk-table tr.ok").count() == 2, await pg.inner_text(".chk-table"))
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_checked.png"))
            await js("document.querySelectorAll('.overlay [data-close]').forEach(x => x.click())")
            await shut(t)
        await W.step("Page Tunnels: add, move, remove, edit, other hosts, check", s_tunnels)

        async def s_x11(r):
            calls = []

            def xserver(c):
                calls.append(c.recv(12))
            port = listen(xserver)
            t = await session({"f-x11": True, "f-x11d": f"127.0.0.1:{port - 6000}"})
            S(r, "X11: the server has a display", await send(t, 'echo "<$DISPLAY>"', "<localhost:"), t.stream[-60:])
            await send(t, "D=${DISPLAY#*:}; exec 3<>/dev/tcp/127.0.0.1/$((6000+${D%.*})); printf 'l\\0\\013\\0\\0\\0\\0\\0\\0\\0\\0\\0' >&3; sleep 1")
            S(r, "a program there reaches the X display location set here", await until(lambda: calls and calls[0][:1] == b"l", 5), calls)
            await shut(t)
            t = await session({"f-x11": False})
            S(r, "off: no display", await send(t, 'echo "<$DISPLAY>"', "<>"), t.stream[-60:])
            await shut(t)
            t = await session({"f-protocol": "local", "f-shell": "/bin/sh"})
            S(r, "local shell: the one that was chosen", t.status == "connected" and await send(t, "echo \"<$0>\"", "sh>"), (t.status, t.stream[-60:]))
            await shut(t)
        await W.step("Pages X11 and Local shell", s_x11)

        async def s_live(r):
            """What an open tab does with settings that need a new connection."""
            t = await session({})
            await change(t, {"f-term": "vt100", "f-env": "DVS_X=later", "f-comp": True, "f-bs": "ctrl-h"})
            S(r, "the running connection goes on", t.status == "connected" and await send(t, "echo STILL_$((1+1))", "STILL_2"))
            await js("i => tabAction(i, 'reconnect')", t.id)
            await pg.wait_for_timeout(500)
            await until(lambda: t.status == "connected")
            await pg.wait_for_timeout(500)
            await js("S.tabs.get(S.active).term.focus()")
            S(r, "after Reconnect they are in force", await send(t, 'echo "<$TERM|$DVS_X>"', "<vt100|later>") and "zlib" in str(t.transport.client.get_transport().local_compression), t.stream[-80:])
            saved = st.find_session(t.session["id"])
            S(r, "and in the saved session", (saved["term_type"], saved["env"], saved["compression"], saved["backspace"]) == ("vt100", {"DVS_X": "later"}, True, "ctrl-h"))
            await shut(t)
        await W.step("Change Settings, then Reconnect", s_live)

        keys = {"Home": "^[[H", "End": "^[[F", "Insert": "^[[2~", "Delete": "^[[3~", "PageUp": "^[[5~", "PageDown": "^[[6~", "ArrowUp": "^[[A", "ArrowDown": "^[[B", "ArrowRight": "^[[C",
                "ArrowLeft": "^[[D", "Shift+Tab": "^[[Z", "Escape": "^[", "Tab": "\t", "Backspace": "^?", "F1": "^[OP", "F2": "^[OQ", "F3": "^[OR", "F4": "^[OS", "F5": "^[[15~", "F6": "^[[17~",
                "F7": "^[[18~", "F8": "^[[19~", "F9": "^[[20~", "F10": "^[[21~", "F11": "^[[23~", "F12": "^[[24~", "Control+ArrowLeft": "^[[1;5D", "Control+ArrowRight": "^[[1;5C",
                "Alt+b": "^[b", "Alt+d": "^[d", "Alt+.": "^[.", **{f"Control+{c}": "^" + c.upper() for c in "abcdefghklnoprtuwxyz"}}

        async def s_keys(r):
            for how, before, more in (("in a full-screen program", "printf '\\033[?1049h'; ", {}), ("with 'Pass Ctrl and Alt keys to shell'", "", {"Alt+f": "^[f"})):
                t = await session({})
                if more:
                    await js("toggleShellKeys()")
                await send(t, before + "stty raw -echo; cat -v")
                wrong = {}
                for k, want in {**keys, **more}.items():
                    n = len(t.stream)
                    await pg.keyboard.press(k)
                    await until(lambda: len(t.stream) - n >= len(want), .7)
                    if t.stream[n:] != want:
                        wrong[k] = t.stream[n:]
                        await js("document.querySelectorAll('.overlay').forEach(o => o.remove()); document.querySelector('#ctxmenu').classList.add('hidden'); S.tabs.get(S.active)?.term.focus()")
                S(r, f"{how}: all {len(keys) + len(more)} keys reach the program, with the codes of xterm", not wrong, wrong)
                if more:
                    await js("toggleShellKeys()")
                await shut(t)
            t = await session({})
            await send(t, "rm -f ~/dvs_k; nano ~/dvs_k")
            await pg.wait_for_timeout(700)
            await pg.keyboard.type("prices")
            await pg.keyboard.press("Control+o")
            await pg.keyboard.press("Enter")
            await pg.wait_for_timeout(400)
            await pg.keyboard.press("Control+x")
            await pg.wait_for_timeout(400)
            S(r, "nano: Ctrl+O saves, Ctrl+X ends", await send(t, "echo \"<$(cat ~/dvs_k)>\"", "<prices>"), t.stream[-200:])
            await send(t, "vim -u NONE ~/dvs_k")
            await pg.wait_for_timeout(700)
            await pg.keyboard.press("Control+w")
            await pg.keyboard.type("s:call writefile([winnr('$')], expand('~/dvs_k'))")
            await pg.keyboard.press("Enter")
            await pg.keyboard.type(":qa!")
            await pg.keyboard.press("Enter")
            await pg.wait_for_timeout(400)
            S(r, "vim: Ctrl+W s splits the window, the tab stays open", t.id in core.tabs.tabs and await send(t, "echo \"<$(cat ~/dvs_k)>\"", "<2>"), t.stream[-200:])
            asked.clear()
            await pg.keyboard.press("Control+w")
            await pg.wait_for_timeout(600)
            S(r, "at the prompt Ctrl+W closes the tab, as before", t.id not in core.tabs.tabs)
            await shut(t)
        await W.step("Keys inside programs", s_keys)

        async def s_list(r):
            for n in ("0 0 1 till", "0 0 2 till", "0 1 till"):
                st.upsert_session({"name": n, "folder": "A list", "host": "192.0.2.5", "username": "x"})
            core.broadcast_sessions()
            await pg.wait_for_timeout(400)
            await js("showPanel('sessions'); document.querySelector('#sess-tree').focus()")
            await pg.keyboard.press("Home")
            opened_ = 0
            for _ in range(60):                             # every folder, with the keys only
                row, rows, item = await js("(() => { const r = [...document.querySelectorAll('#sess-tree .row, #sess-tree .item')].filter(x => x.offsetParent), c = document.querySelector('#sess-tree .kcur'); return [r.indexOf(c), r.length, c.matches('.item')] })()")
                if item or row == rows - 1:
                    break
                await pg.keyboard.press("ArrowRight")
                await pg.wait_for_timeout(60)
                opened_ += 1
                await pg.keyboard.press("ArrowDown")
            S(r, "the arrow keys open folders down to a session", item and opened_ >= 1, (row, rows, opened_))
            await pg.wait_for_timeout(1000)
            await js("document.querySelector('#sess-tree').focus()")
            await pg.keyboard.type("0 0 2", delay=20)
            await pg.wait_for_timeout(100)
            S(r, "a name with spaces is found by typing it", "0 0 2 till" in await js("document.querySelector('#sess-tree .kcur').innerText"), await js("document.querySelector('#sess-tree .kcur').innerText"))
        await W.step("Session list: folders and names by keyboard", s_list)

        person.cancel()
        await b.close()
    stop()
    res = {"title": f"DVSynq {__version__}: every option of the session window", "steps": W.steps, "page_errors": errors,
           "counts": {k: sum(1 for s in W.steps if s["status"] == k) for k in ("PASS", "FAIL", "SKIP")},
           "started": time.strftime("%Y-%m-%d %H:%M:%S"), "platform": sys.platform}
    await evidence_shots(W.steps, W.shots, res["title"])
    (out / "ui_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"\nPUTTY OPTIONS: {res['counts']}  page errors: {len(errors)} {errors[:3]}")
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="po_out")
    ap.add_argument("--xml", help="a SuperPuTTY export whose hosts are reachable (only in a closed lab)")
    a = ap.parse_args()
    res = asyncio.run(run(Path(a.out), a.xml))
    sys.exit(1 if res["counts"]["FAIL"] or res["page_errors"] else 0)
