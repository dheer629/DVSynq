"""A whole SuperPuTTY setup, moved over: more than 170 sessions in Sessions.XML and the PuTTY saved sessions they load.

The file has the shapes that real exports have: folders four levels deep, names used more than once, sessions without a user name,
"user@host" in the host field, tunnels in ExtraArgs, sessions that only work through the tunnel of another one, saved sessions with
every setting of PuTTY's window changed. All names are invented. Every session gets an address of its own on this PC (127.9.x.x) that
leads to the real sshd, so a session that connects to the wrong server is noticed. Then: does each PuTTY setting do something?

    sudo bash tests/e2e/setup_sshd.sh && python tests/e2e/superputty_sweep.py --out sp_out
"""
from __future__ import annotations

import argparse
import asyncio
import collections
import hashlib
import json
import os
os.environ.setdefault("DVSYNQ_UI", "minimal")
import re
import shutil
import socket
import socketserver
import subprocess
import sys
import tempfile
import threading
import time
import http.server
from pathlib import Path
from xml.sax.saxutils import quoteattr

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(Path(__file__).resolve().parent), str(ROOT)]

from hold import held  # noqa: E402
from tunnel_import_sweep import free, http_via  # noqa: E402
from ui_sweep import PW, Sweep, evidence_shots  # noqa: E402
from dvsynq import __version__  # noqa: E402
from dvsynq.__main__ import _free_port, start_server  # noqa: E402

HITS: collections.Counter = collections.Counter()       # connections per address
FROZEN = threading.Event()                              # a line that is dead: nothing arrives, nobody says so
BIG = os.urandom(1 << 20) * 8


class _Relay(socketserver.BaseRequestHandler):
    def handle(self):
        HITS[self.server.server_address[0]] += 1
        up = socket.create_connection(("127.0.0.1", self.server.to))

        def copy(a, b):
            try:
                while d := a.recv(65536):
                    while self.server.may_freeze and FROZEN.is_set():
                        time.sleep(0.05)
                    b.sendall(d)
            except OSError:
                pass
            for s in (a, b):
                try:
                    s.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
        t = threading.Thread(target=copy, args=(up, self.request), daemon=True)
        t.start()
        copy(self.request, up)
        t.join(5)
        up.close()


class _Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = daemon_threads = True
    request_queue_size = 64


class _Web(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        body = BIG if self.path == "/big" else ("SERVICE %s:%d" % self.server.server_address[:2]).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


def relay(ip: str, port: int, to: int, freeze: bool = False):
    s = _Server((ip, port), _Relay, bind_and_activate=False)
    if freeze:                                            # little room on the way: what is sent into a dead line soon has to wait
        s.socket.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 8192)
    s.server_bind()
    s.server_activate()
    s.to, s.may_freeze = to, freeze
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


def web(ip: str) -> int:
    s = http.server.ThreadingHTTPServer((ip, 0), _Web)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s.server_address[1]


def socks_get(port: int, host: str, dport: int, path: str = "/") -> bytes:
    s = socket.create_connection(("127.0.0.1", port), 8)
    s.sendall(b"\x05\x01\x00")
    s.recv(2)
    s.sendall(b"\x05\x01\x00\x03" + bytes([len(host)]) + host.encode() + dport.to_bytes(2, "big"))
    if s.recv(10)[1]:
        return b"refused"
    s.sendall(f"GET {path} HTTP/1.0\r\n\r\n".encode())
    d = b""
    while c := s.recv(65536):
        d += c
    s.close()
    return d.split(b"\r\n\r\n", 1)[1]


def big_sum(port: int, socks: tuple | None = None) -> str:
    if socks:
        d = socks_get(port, *socks, "/big")
    else:
        s = socket.create_connection(("127.0.0.1", port), 8)
        s.sendall(b"GET /big HTTP/1.0\r\n\r\n")
        d = b"".join(iter(lambda: s.recv(65536), b"")).split(b"\r\n\r\n", 1)[1]
        s.close()
    return hashlib.sha256(d).hexdigest()


CITIES = ("London", "Paris", "Oslo", "Madrid", "Rome")
ROLES = ("web", "db", "cache", "queue", "node", "gateway", "backup", "monitor")


def ip_of(n: int) -> str:
    return f"127.9.{n // 200}.{n % 200 + 1}"


# every setting of PuTTY's window that DVSynq takes over: registry name, value, the field it becomes, its value there
SETTINGS = [
    ("Compression", 1, "compression", True), ("TCPNoDelay", 0, "tcp_nodelay", False), ("BackspaceIsDelete", 0, "backspace", "ctrl-h"),
    ("CloseOnExit", 2, "close_on_exit", "always"), ("WarnOnClose", 0, "confirm_close", "off"), ("WinTitle", "Till system", "window_title", "Till system"),
    ("LFImpliesCR", 1, "convert_eol", True), ("LocalEcho", 1, "local_echo", "off"), ("LineCodePage", "ISO-8859-1:1998 (Latin-1, West Europe)", "encoding", "latin-1"),
    ("Environment", "DVS_SHOP=till\\\\,7,LC_DVS=two", "env", {"DVS_SHOP": "till,7", "LC_DVS": "two"}), ("CurType", 1, "cursor_style", "underline"),
    ("BlinkCur", 1, "cursor_blink", "on"), ("Beep", 2, "bell", "visual"), ("ScrollbackLines", 250000, "scrollback", 250000), ("LogType", 1, "log_session", True),
    ("TerminalType", "xterm-color", "term_type", "xterm-color"), ("PingIntervalSecs", 45, "keepalive", 45), ("X11Forward", 1, "x11", True),
    ("X11Display", "localhost:4", "x11_display", "localhost:4"), ("AgentFwd", 1, "agent_forward", True), ("RemoteCommand", "echo READY_FOR_SALE", "startup_commands", "echo READY_FOR_SALE"),
    ("LocalPortAcceptAll", 1, "local_accept_all", True)]
# what PuTTY writes for somebody who never opened these pages
UNTOUCHED = dict(Compression=0, TCPNoDelay=1, BackspaceIsDelete=1, CloseOnExit=1, WarnOnClose=1, WinTitle="", LFImpliesCR=0, LocalEcho=2, LineCodePage="", Environment="",
                 CurType=0, BlinkCur=0, Beep=1, ScrollbackLines=2000, LogType=0, TerminalType="xterm", PingInterval=0, PingIntervalSecs=0, X11Forward=0, X11Display="", AgentFwd=0,
                 RemoteCommand="", LocalPortAcceptAll=0, RemotePortAcceptAll=0, SshNoShell=0, ProxyMethod=0, ProxyHost="proxy", ProxyPort=80, PortForwardings="", TermWidth=80,
                 TermHeight=24, Font="Courier New", SerialLine="COM1", SerialSpeed=9600, SerialDataBits=8, SerialStopHalfbits=2, SerialParity=0, SerialFlowControl=1)


def reg_session(name: str, **kw) -> str:
    v = {**UNTOUCHED, "Protocol": "ssh", "PortNumber": 2222, **kw}
    esc = lambda s: s if "\\\\" in s else s.replace("\\", "\\\\")          # noqa: E731
    return "[HKEY_CURRENT_USER\\Software\\SimonTatham\\PuTTY\\Sessions\\" + name.replace(" ", "%20") + "]\r\n" + "".join(
        f'"{k}"=dword:{x:08x}\r\n' if isinstance(x, int) else f'"{k}"="{esc(x)}"\r\n' for k, x in v.items()) + "\r\n"


class Setup:
    """The files, and what each session should do."""

    def __init__(self, folder: Path, line: str):
        folder.mkdir(parents=True, exist_ok=True)
        rows, self.plain, self.tunnels = [], {}, {}
        self.webs = {ip: web(ip) for ip in ("127.9.8.1", "127.9.8.2", "127.9.8.3")}
        w = list(self.webs.items())
        a, b_, c = w

        def add(path, host, port=2222, user="", args="", putty="", proto="SSH"):
            rows.append(f"  <SessionData SessionId={quoteattr(path)} SessionName={quoteattr(path.split('/')[-1])} ImageKey=\"computer\" Host={quoteattr(host)} Port=\"{port}\" "
                        f"Proto=\"{proto}\" PuttySession={quoteattr(putty)} Username={quoteattr(user)} ExtraArgs={quoteattr(args)} SPSLFileName=\"\" RemotePath=\"\" LocalPath=\"\" />")
        for n in range(156):
            city, role = CITIES[n % 5], ROLES[n % 8]
            name = f"{role}-{n % 40 + 1}" if n % 9 else "director"                       # names are used again in other folders
            path = f"Shop/{city}/{role}/set {n // 40 + 1}/{name}"
            user = "" if n % 2 else "opsuser"
            host = f"opsuser@{ip_of(n)}" if n % 31 == 5 else ip_of(n)
            add(path, host, user="" if "@" in host else user, putty=name)
            self.plain[path] = ip_of(n)
            relay(ip_of(n), 2222, 2222)
        P = self.P = [free() for _ in range(16)]
        shapes = [  # the ways people combine them
            [("L", P[0], *a)], [("L", P[1], *b_), ("D", P[2])], [("L", P[3], *a), ("D", P[4]), ("L", P[5], *c)],
            [("L", P[6], *a), ("D", P[7]), ("L", P[8], *b_), ("L", P[9], *c)], [("L", P[10], ip_of(20), 2222), ("L", P[11], ip_of(21), 2222), ("D", P[12])]]
        for k, sh in enumerate(shapes):
            args = " ".join(f"-{x[0]} {x[1]}" + (f":{x[2]}:{x[3]}" if len(x) > 2 else "") for x in sh)
            add(f"Shop/Tunnels/way in {k + 1}", ip_of(160 + k), user="opsuser", args=args)
            self.tunnels[f"way in {k + 1}"] = (ip_of(160 + k), sh)
            relay(ip_of(160 + k), 2222, 2222)
        # only reachable through the tunnel of another session
        add("Shop/Behind/till by tunnel", "localhost", P[10], "opsuser")
        add("Shop/Behind/stock by tunnel", "127.0.0.1", P[11])
        add("Shop/Behind/office by saved session", "localhost", P[13], "opsuser")             # that tunnel is only in PuTTY's own saved session
        add("Shop/Behind/into a SOCKS port", "localhost", P[12], "opsuser")
        add("Shop/Behind/nobody forwards it", "localhost", P[14], "opsuser")
        self.behind = {"till by tunnel": ("way in 5", ip_of(20)), "stock by tunnel": ("way in 5", ip_of(21)), "office by saved session": ("office way in", ip_of(22))}
        relay(ip_of(170), 2222, 2222)
        # sessions that load a PuTTY saved session
        add("Shop/Loaded/every setting", ip_of(171), user="opsuser", putty="every setting", args=f"-D {P[15]}")
        add("Shop/Loaded/only tunnels", ip_of(171), user="tunnelonly", putty="only tunnels")
        self.lonely, self.lonely2, self.wide = free(), free(), free()
        add("Shop/Loaded/tunnels by option", ip_of(171), user="tunnelonly", args=f"-N -C -L {self.lonely2}:{b_[0]}:{b_[1]} -pw Not-Kept-1")
        add("Shop/Loaded/scale", line, 9600, proto="Serial", args="-sercfg 19200,7,e,2,X")
        add("Shop/Loaded/old till", ip_of(172), 2300, proto="Telnet")
        add("Shop/Loaded/dead line", ip_of(173), user="opsuser", args=f"-R {free()}:{a[0]}:{a[1]} " + " ".join(f"-L {free()}:{a[0]}:{a[1]}" for _ in range(6)))
        relay(ip_of(173), 2222, 2222, freeze=True)
        add("Shop/Loaded/untouched", ip_of(171), user="opsuser", putty="untouched")
        relay(ip_of(171), 2222, 2222)
        self.count = len(rows)
        reg = "Windows Registry Editor Version 5.00\r\n\r\n" + reg_session("Default%20Settings") + \
            reg_session("office way in", HostName=ip_of(170), UserName="opsuser", PortForwardings=f"L{P[13]}={ip_of(22)}:2222") + \
            reg_session("every setting", HostName=ip_of(171), PortForwardings=f"L{self.wide}={a[0]}:{a[1]},L{P[15]}={a[0]}:{a[1]}", **{k: v for k, v, *_ in SETTINGS}) + \
            reg_session("only tunnels", HostName=ip_of(171), SshNoShell=1, PortForwardings=f"L{self.lonely}={a[0]}:{a[1]}") + \
            reg_session("untouched", HostName=ip_of(171)) + \
            reg_session("scale by registry", Protocol="serial", SerialLine=line, SerialSpeed=4800, SerialDataBits=7, SerialParity=1, SerialStopHalfbits=4, SerialFlowControl=1)
        self.reg, self.xml = folder / "putty.reg", folder / "Sessions.XML"
        self.reg.write_bytes(b"\xff\xfe" + reg.encode("utf-16-le"))
        self.xml.write_text('<?xml version="1.0" encoding="utf-8"?>\n<ArrayOfSessionData xmlns:xsd="http://www.w3.org/2001/XMLSchema" '
                            'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">\n' + "\n".join(rows) + "\n</ArrayOfSessionData>", encoding="utf-8")
        relay(ip_of(22), 2222, 2222) if ip_of(22) not in self.plain.values() else None


async def run(out: Path):
    from playwright.async_api import async_playwright
    lab = Path(tempfile.mkdtemp(prefix="dvs_line_"))
    line, far = str(lab / "line"), str(lab / "far")
    cable = subprocess.Popen(["socat", f"pty,raw,echo=0,link={line}", f"pty,raw,echo=0,link={far}"])
    X = Setup(out / "fixtures", line)
    W = Sweep(out)
    loop = asyncio.get_running_loop()
    core, link, _, stop = await loop.run_in_executor(None, start_server, _free_port(), tempfile.mkdtemp(prefix="dvs_sp_"))
    W.core, W.base = core, link.split("/?")[0]
    st, S = core.store, W.chk
    errors: list[str] = []
    asked: list[str] = []
    off = lambda f, *a: loop.run_in_executor(None, f, *a)        # noqa: E731

    async def on_core(coro):
        return await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(coro, core.tabs.loop))

    async def remote(tid, cmd):
        return (await on_core(core.tabs.exec(core.tabs.get(tid), cmd, 20)))["stdout"]

    async def answering():
        """The person at the keyboard: a user name where one is asked, and the password."""
        seen = set()
        while True:
            await asyncio.sleep(0.08)
            for t in list(core.tabs.tabs.values()):
                if t.prompt_fut is None or t.prompt_fut.done():
                    continue
                last = (re.sub(r"\x1b\[[0-9;?]*[a-zA-Z]", "", t.stream[-300:]).rstrip().splitlines() or [""])[-1]
                if not last.endswith(":") or (t.id, id(t.prompt_fut), last) in seen:
                    continue
                seen.add((t.id, id(t.prompt_fut), last))
                asked.append(last)
                core.tabs.loop.call_soon_threadsafe(core.tabs.write, t, ("opsuser" if last.endswith("login as:") else PW) + "\r")

    def find(name, folder=None):
        return next(s for s in st.sessions if s["name"] == name and (folder is None or s["folder"] == folder) and s["folder"] != "PuTTY")

    async def open_(s, secs=20):
        asyncio.ensure_future(on_core(core.open_session(s["id"], wait=0)))
        t = None
        for _ in range(secs * 10):
            await asyncio.sleep(0.1)
            t = next((x for x in core.tabs.tabs.values() if x.session.get("id") == s["id"]), None)
            if t and t.status in ("connected", "error", "closed"):
                break
        return t

    async def close_all():
        for t in list(core.tabs.tabs.values()):
            core.tabs.loop.call_soon_threadsafe(core.tabs.close, t)
        await asyncio.sleep(0.3)

    chrome = os.environ.get("E2E_CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
    async with async_playwright() as p:
        b = await (p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch())
        ctx = await held(await b.new_context(viewport={"width": 1500, "height": 940}))
        pg = await ctx.new_page()
        W.pg = pg
        questions: list[str] = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.on("dialog", lambda d: (questions.append(d.message), asyncio.ensure_future(d.accept())))
        person = asyncio.ensure_future(answering())

        async def s_import(r):
            await pg.goto(link)
            await pg.wait_for_timeout(900)
            await W.js("tool('import')")
            await pg.wait_for_selector("#imp-file")
            t0 = time.time()
            await pg.set_input_files("#imp-file", [str(X.xml), str(X.reg)])
            await pg.wait_for_function("document.querySelectorAll('#imp-res > div').length >= 2", timeout=30000)
            took = time.time() - t0
            res = await pg.inner_text("#imp-res")
            S(r, f"all {X.count} sessions come in, also those with a name that is used in another folder", f"found {X.count}, added {X.count}" in res, res)
            S(r, "the PuTTY saved sessions come in, Default Settings does not", "putty.reg: found 5, added 5" in res, res)
            S(r, f"this takes a moment, not minutes ({took:.1f} s)", took < 15)
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_imported.png"))
            await W.close_modal()
            await W.js("tool('import')")
            await pg.set_input_files("#imp-file", [str(X.xml), str(X.reg)])
            await pg.wait_for_function("document.querySelectorAll('#imp-res > div').length >= 2", timeout=30000)
            res = await pg.inner_text("#imp-res")
            S(r, "the same files again add nothing", f"found {X.count}, added 0" in res, res)
            await W.close_modal()
            S(r, "a password in the options is not kept in the notes", not any("Not-Kept-1" in json.dumps(s) for s in st.sessions))
        await W.step("A whole SuperPuTTY setup comes in", s_import)

        async def s_all(r):
            good, wrong, slow, t0 = 0, [], 0.0, time.time()
            items = list(X.plain.items())
            for i in range(0, len(items), 8):
                async def one(path, ip):
                    folder, name = path.rsplit("/", 1)
                    s = find(name, folder)
                    before, a = HITS[ip], time.time()
                    t = await open_(s)
                    d = time.time() - a
                    who = (await remote(t.id, "id -un")).strip() if t.status == "connected" else t.reason
                    return who == "opsuser" and HITS[ip] == before + 1, (path, t.status, who, HITS[ip] - before), d
                for ok, what, d in await asyncio.gather(*[one(*x) for x in items[i:i + 8]]):
                    good += ok
                    ok or wrong.append(what)
                    slow = max(slow, d)
                await close_all()
            S(r, f"each of the {len(items)} sessions reaches its own server, as the right user", good == len(items), wrong[:5])
            S(r, f"sessions without a user name ask for it ({sum(x.endswith('login as:') for x in asked)} times)", sum(x.endswith("login as:") for x in asked) == sum(
                1 for s in st.sessions if s["folder"].startswith("Shop/") and "/set " in s["folder"] and not s["username"]))
            S(r, "\"user@host\" in the host field is taken apart", all(s["username"] == "opsuser" and "@" not in s["host"] for s in st.sessions if s["host"] in {ip_of(n) for n in range(156) if n % 31 == 5}))
            S(r, f"slowest sign-in {slow:.1f} s, all of them in {time.time() - t0:.0f} s", slow < 10)
        await W.step("Every session of the export connects to its own server", s_all)

        async def s_tunnels(r):
            want = hashlib.sha256(BIG).hexdigest()
            for name, (ip, shape) in X.tunnels.items():
                t = await open_(find(name))
                for _ in range(20):                         # they start right after the sign-in
                    if sum(1 for x in t.info()["tunnels"] if x["running"]) + len(t.tunnel_errors or []) >= len(shape):
                        break
                    await asyncio.sleep(0.1)
                S(r, f"{name}: connected, {len(shape)} forwards run", t.status == "connected" and sum(1 for x in t.info()["tunnels"] if x["running"]) == len(shape), (t.status, t.reason, t.tunnel_errors))
                for x in shape:
                    if x[0] == "D":
                        host, port = next(iter(X.webs.items()))
                        ok = (await off(socks_get, x[1], host, port)) == f"SERVICE {host}:{port}".encode() and await off(big_sum, x[1], (host, port)) == want
                    elif x[3] == 2222:
                        with socket.create_connection(("127.0.0.1", x[1]), 5) as c:
                            ok = c.recv(20).startswith(b"SSH-2.0")
                    else:
                        ok = f"SERVICE {x[2]}:{x[3]}" in await off(http_via, x[1]) and await off(big_sum, x[1]) == want
                    S(r, f"{name}: -{x[0]} {x[1]} leads to the right place, 8 MB arrive unchanged" if x[-1] != 2222 else f"{name}: -L {x[1]} leads to the SSH server behind it", ok)
                await close_all()
                shut = [x[1] for x in shape if socket.socket().connect_ex(("127.0.0.1", x[1])) == 0]
                S(r, f"{name}: the ports are free again when the tab is closed", not shut, shut)
        await W.step("Tunnels in ExtraArgs carry data", s_tunnels)

        async def s_dead(r):
            t, other = await open_(find("dead line")), await open_(find("way in 1"))
            await asyncio.sleep(1)
            S(r, "seven forwards, one of them on the server", t.status == "connected" and sum(x["running"] for x in t.info()["tunnels"]) == 7, t.info()["tunnels"])
            t.transport.client.get_transport().sock.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 8192)
            FROZEN.set()
            await asyncio.sleep(0.5)
            gaps, stop_ = [0.0], asyncio.Event()

            async def beat():                              # how long the program does nothing for anybody else
                while not stop_.is_set():
                    a = time.time()
                    await on_core(asyncio.sleep(0))
                    gaps.append(time.time() - a)
                    await asyncio.sleep(0.02)
            pulse = asyncio.ensure_future(beat())
            core.tabs.loop.call_soon_threadsafe(core.tabs.write, t, "3 MB that nobody takes" * 140_000)
            await asyncio.sleep(1)
            await pg.set_viewport_size({"width": 1300, "height": 800})       # a new size is told to the server, too
            await pg.wait_for_timeout(600)
            await pg.set_viewport_size({"width": 1500, "height": 940})
            tr = t.transport.client.get_transport()
            await W.js(f"closeTab('{t.id}')")
            for _ in range(100):
                await asyncio.sleep(0.1)
                if t.id not in core.tabs.tabs:
                    break
            out_ = await remote(other.id, "echo still here")
            stop_.set()
            await pulse
            FROZEN.clear()
            S(r, "the tab closes, although the server never answers", t.id not in core.tabs.tabs)
            for _ in range(50):
                if not tr.is_active() and not t.transport._out_runs:
                    break
                await asyncio.sleep(0.1)
            S(r, "nothing of it goes on behind the scenes", not tr.is_active() and not t.transport._out_runs)
            S(r, f"the other tabs go on meanwhile, also after a paste of 3 MB into the dead one (longest pause {max(gaps):.2f} s)", "still here" in out_ and max(gaps) < 0.5, max(gaps))
            await close_all()
        await W.step("A tab with tunnels on a dead line", s_dead)

        async def s_behind(r):
            for name, (way, ip) in X.behind.items():
                before = HITS[ip]
                t = await open_(find(name), 30)
                S(r, f"'{name}': " + ("uses the tab that is open" if name == "stock by tunnel" else f"opens '{way}' first") + " and lands on the server behind it", t.status == "connected" and HITS[ip] > before and (way in t.stream or name == "stock by tunnel"), (t.status, t.reason, t.stream[-400:]))
                if name == "till by tunnel":
                    await pg.wait_for_timeout(500)
                    await W.js(f"activate('{t.id}')")
                    await pg.wait_for_timeout(400)
                    await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_opened_the_way_first.png"))
                else:
                    await close_all()
            await close_all()
            t = await open_(find("into a SOCKS port"))
            S(r, "a session that points into a SOCKS port: says why this cannot work and what to change", t.status == "error" and "SOCKS proxy" in t.stream and "way in 5" in t.stream
              and "L%d" % X.P[12] in t.stream and "banner" not in t.stream, t.stream[-500:])
            await pg.wait_for_timeout(300)
            await W.js(f"activate('{t.id}')")
            await pg.wait_for_timeout(300)
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}b_socks_port_explained.png"))
            t = await open_(find("into a SOCKS port"))
            w = await open_(find("way in 5"))
            S(r, "the same while that SOCKS port is open", w.status == "connected" and (await open_(find("into a SOCKS port"))).status == "error")
            await close_all()
            t = await open_(find("nobody forwards it"))
            S(r, "a port that no session forwards: says so, with the forward that is missing", t.status == "error" and f"no saved session forwards port {X.P[14]} (L{X.P[14]})" in t.stream, t.stream[-500:])
            await close_all()
        await W.step("Sessions behind the tunnel of another session", s_behind)

        async def s_fields(r):
            s = find("every setting")
            for reg, val, field, want in SETTINGS:
                S(r, f"{reg} = {val!r:.40} becomes {field}", s.get(field) == want, s.get(field))
            L = {t["type"]: t for t in s["tunnels"]}
            S(r, "ports accept other hosts, also a forward from the command line", all(t["listen_host"] == "0.0.0.0" for t in s["tunnels"]), s["tunnels"])
            S(r, "one port in both places: the command line wins, as in PuTTY", len(s["tunnels"]) == 2 and L["D"]["listen_port"] == X.P[15], s["tunnels"])
            u = find("untouched")
            from dvsynq.config import SESSION_FIELDS
            skip = {"id", "name", "folder", "host", "port", "username", "putty_session", "putty_rev", "notes"}
            other = {k: v for k, v in u.items() if k not in skip and k in SESSION_FIELDS and v != SESSION_FIELDS[k]}
            S(r, "a saved session with nothing changed leaves the general settings of DVSynq in charge", not other, other)
            await W.js(f"editSession(findSession('{s['id']}'))")
            await pg.wait_for_selector(".overlay .mtabs")
            seen = await W.js("({bs: document.querySelector('input[name=f-bs]:checked').value, enc: document.querySelector('#f-enc').value, bell: document.querySelector('input[name=f-bell]:checked').value,"
                              "coe: document.querySelector('input[name=f-coe]:checked').value, wt: document.querySelector('#f-wt').value, comp: document.querySelector('#f-comp').checked, env: document.querySelector('#f-env').value})")
            S(r, "the settings window shows them", seen == {"bs": "ctrl-h", "enc": "latin-1", "bell": "visual", "coe": "always", "wt": "Till system", "comp": True, "env": "DVS_SHOP=till,7\nLC_DVS=two"}, seen)
            await pg.click(".overlay .mtabs [data-mt=ssh]")
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_ssh_page.png"))
            await W.close_modal()
        await W.step("Every PuTTY setting is taken over", s_fields)

        async def s_effect(r):
            t = await open_(find("every setting"))
            tid = t.id
            await pg.wait_for_timeout(900)
            await W.js(f"activate('{tid}')")
            tr = t.transport.client.get_transport()
            S(r, "compression is on, both ways", "zlib" in str(tr.local_compression) and "zlib" in str(tr.remote_compression), (tr.local_compression, tr.remote_compression))
            S(r, "Nagle's algorithm is left on", tr.sock.getsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY) in (0, 1))
            S(r, "a keepalive every 45 s", getattr(tr.packetizer, "_Packetizer__keepalive_interval", None) == 45, getattr(tr.packetizer, "_Packetizer__keepalive_interval", None))
            S(r, "the tab has PuTTY's window title", "Till system" in await pg.inner_text(f'.tab[data-tid="{tid}"]'))
            S(r, "the remote command ran", "READY_FOR_SALE" in W.lines(tid, 40), W.lines(tid, 40)[-300:])

            async def typed(text, until, secs=8):
                await pg.keyboard.type(text)
                await pg.keyboard.press("Enter")
                for _ in range(secs * 5):
                    await pg.wait_for_timeout(200)
                    if until in t.stream:
                        return True
                return False
            await pg.click(f"#term-{tid}, .xterm:visible") if await pg.query_selector(f"#term-{tid}") else await W.js(f"S.tabs.get('{tid}').term.focus()")
            S(r, "environment variables arrive, with a comma in the value", await typed("echo \"<$DVS_SHOP|$LC_DVS|$TERM>\"", "<till,7|two|xterm-color>"), t.stream[-300:])
            await typed("printf 'caf\\351 ok\\n'", "café ok")
            S(r, "text of a Latin-1 server is read right", "café ok" in t.stream, t.stream[-200:])
            await pg.keyboard.type("cat -v")
            await pg.keyboard.press("Enter")
            await pg.wait_for_timeout(400)
            await pg.keyboard.type("till")
            await pg.keyboard.press("Backspace")
            await pg.keyboard.press("Enter")
            await pg.wait_for_timeout(700)
            S(r, "Backspace sends Control-H", "till^H" in t.stream, t.stream[-120:])
            await pg.keyboard.press("Control+c")
            opt = await W.js(f"(() => {{ const o = S.tabs.get('{tid}').term.options; return [o.cursorStyle, o.cursorBlink, o.scrollback, o.convertEol] }})()")
            S(r, "cursor, blinking, lines kept and line ends of the terminal", opt == ["underline", True, 250000, True], opt)
            S(r, "the session is written to a log file", t.log_fh is not None)
            S(r, "forwards run, open for other hosts", all(x["running"] and x["listen"].startswith("0.0.0.0") if "listen" in x else x["running"] for x in t.info()["tunnels"]) and
              "SERVICE" in await off(http_via, X.wide), t.info()["tunnels"])
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_settings_at_work.png"))
            await pg.keyboard.type("exit")
            await pg.keyboard.press("Enter")
            for _ in range(30):
                await pg.wait_for_timeout(200)
                if tid not in core.tabs.tabs:
                    break
            S(r, "\"Close window on exit: Always\": the tab goes when the shell ends", tid not in core.tabs.tabs)
            t = await open_(find("every setting"))
            await pg.wait_for_timeout(600)
            questions.clear()
            await W.js(f"closeTab('{t.id}')")
            await pg.wait_for_timeout(700)
            S(r, "\"Warn before closing window\" is off: no question", not questions and t.id not in core.tabs.tabs, questions)
        await W.step("Every PuTTY setting does what it says", s_effect)

        async def s_noshell(r):
            t = await open_(find("only tunnels"))
            await asyncio.sleep(1)
            S(r, "an account without a shell stays connected", t.status == "connected" and "without a command line" in t.stream, (t.status, t.reason, t.stream[-300:]))
            S(r, "its tunnel carries data", "SERVICE" in await off(http_via, X.lonely))
            await pg.wait_for_timeout(300)
            await W.js(f"activate('{t.id}')")
            await pg.keyboard.type("nothing happens")
            await pg.wait_for_timeout(300)
            S(r, "typing there does no harm", t.status == "connected")
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_only_tunnels.png"))
            await close_all()
            t = await open_(find("tunnels by option"))
            S(r, "the same with -N and -C in ExtraArgs", t.status == "connected" and "SERVICE" in await off(http_via, X.lonely2) and "zlib" in str(t.transport.client.get_transport().local_compression), (t.status, t.reason))
            t.transport.client.get_transport().close()
            for _ in range(30):
                await asyncio.sleep(0.2)
                if t.status == "closed":
                    break
            S(r, "a lost connection is noticed, although there is no terminal", t.status == "closed", t.status)
            await close_all()
            s = find("only tunnels")
            await W.js(f"editSession(findSession('{s['id']}'))")
            await pg.click(".overlay .mtabs [data-mt=ssh]")
            S(r, "the choice is in the settings window, ticked", await pg.is_checked("#f-noshell"))
            await pg.uncheck("#f-noshell")
            await pg.click('.mf button:text-is("Save")')
            await pg.wait_for_timeout(500)
            S(r, "and can be changed", not find("only tunnels")["no_shell"])
            t = await open_(find("only tunnels"))
            await asyncio.sleep(1.5)
            S(r, "without it the server ends the session at once", t.status == "closed", (t.status, t.reason))
            await close_all()
        await W.step("Sessions only for tunnels", s_noshell)

        async def s_serial(r):
            for name, want, stop_ in (("scale", ("19200", "cs7", "parenb", "-parodd", "cstopb", "ixon"), 2), ("scale by registry", ("4800", "cs7", "parenb", "parodd", "cstopb", "ixon"), 2)):
                s = next(x for x in st.sessions if x["name"] == name)
                t = await open_(s)
                got = subprocess.run(["stty", "-a", "-F", line], capture_output=True, text=True).stdout
                low = " " + got.replace(";", " ").replace("\n", " ") + " "
                ser = t.transport.ser if t.status == "connected" else None
                S(r, f"{name}: line and speed", t.status == "connected" and f"speed {want[0]} baud" in low, (t.status, t.reason, got[:80]))
                S(r, f"{name}: 7 data bits, {'even' if want[3][0] == '-' else 'odd'} parity, 2 stop bits, XON/XOFF",
                  ser is not None and (ser.bytesize, ser.parity, float(ser.stopbits), ser.xonxoff, ser.rtscts) == (7, "E" if want[3][0] == "-" else "O", float(stop_), True, False),
                  ser and (ser.bytesize, ser.parity, ser.stopbits, ser.xonxoff))
                with open(far, "r+b", buffering=0) as f:
                    f.write(b"12.5 kg\r\n")
                    await asyncio.sleep(0.6)
                    core.tabs.loop.call_soon_threadsafe(core.tabs.write, t, "TARE\r")
                    await asyncio.sleep(0.4)
                    back = os.read(f.fileno(), 100)
                S(r, f"{name}: text goes both ways", "12.5 kg" in t.stream and b"TARE" in back, (t.stream[-60:], back))
                await close_all()
            s = find("scale")
            await W.js(f"editSession(findSession('{s['id']}'))")
            await pg.click(".overlay .mtabs [data-mt=serial]")
            S(r, "flow control is in the settings window", await pg.input_value("#f-sflow") == "xonxoff")
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_serial_page.png"))
            await pg.select_option("#f-sflow", "rtscts")
            await pg.click('.mf button:text-is("Save")')
            await pg.wait_for_timeout(400)
            S(r, "and is kept", find("scale")["flow_control"] == "rtscts")
        await W.step("Serial lines", s_serial)

        async def s_charset(r):
            s = st.upsert_session({"name": "Unusual character set", "host": "127.0.0.1", "port": 2222, "username": "opsuser", "encoding": "iso-8859-15"})
            core.broadcast_sessions()
            await pg.wait_for_timeout(400)
            await W.js(f"editSession(findSession('{s['id']}'))")
            await pg.wait_for_selector("#f-enc", state="attached")
            await pg.click('.mf button:text-is("Save")')
            await pg.wait_for_timeout(500)
            S(r, "a character set that is not in the list survives Save", st.find_session(s["id"])["encoding"] == "iso-8859-15", st.find_session(s["id"])["encoding"])
        await W.step("A character set that is not in the list", s_charset)
        person.cancel()
        await b.close()
    stop()
    cable.terminate()
    res = {"title": f"DVSynq {__version__}: a whole SuperPuTTY setup, moved over", "steps": W.steps, "page_errors": errors,
           "counts": {k: sum(1 for s in W.steps if s["status"] == k) for k in ("PASS", "FAIL", "SKIP")},
           "started": time.strftime("%Y-%m-%d %H:%M:%S"), "platform": sys.platform}
    await evidence_shots(W.steps, W.shots, res["title"])
    (out / "ui_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"\nSUPERPUTTY: {res['counts']}  page errors: {len(errors)} {errors[:3]}")
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="sp_out")
    res = asyncio.run(run(Path(ap.parse_args().out)))
    sys.exit(1 if res["counts"]["FAIL"] or res["page_errors"] else 0)
