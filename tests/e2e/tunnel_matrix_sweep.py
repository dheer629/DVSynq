"""Tunnelling and port forwarding, end to end on real OpenSSH servers (127.0.0.1:2222 normal, 2223 forwarding refused,
2224 no SFTP, 2225 key-only like AWS EC2). Real bytes are checked at every hop; nothing in DVSynq is mocked.

    python tests/e2e/tunnel_matrix_sweep.py --out tunnel_matrix_out

Covers: -L / -R / -D with data integrity (32 MB, SHA-256) and 30 parallel connections; a session whose SOCKS proxy is
another session's -D (opened automatically, like a gateway + site pair); HTTP CONNECT proxy; jump host carrying the
target's forwards; key-only server with a .ppk key; refused forwarding; busy local port; saved tunnels (free port
pick, stop frees the port); Change Settings live; reconnect restarts the forwards; closing a tab frees its ports;
IPv6 loopback; Check tunnels report.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import http.server
import json
import os
import select
import socket
import socketserver
import struct
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

os.environ.setdefault("DVSYNQ_UI", "minimal")                # the view of a new installation
from ui_sweep import PW  # noqa: E402
from dvsynq import __version__  # noqa: E402
from dvsynq.__main__ import _free_port, start_server  # noqa: E402

BLOB = os.urandom(32 * 1024 * 1024)
BLOB_SHA = hashlib.sha256(BLOB).hexdigest()
TOKEN = "MATRIX_OK_" + os.urandom(4).hex()


def free() -> int:
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close()
    return p


class _Web(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"

    def do_GET(self):
        body = BLOB if self.path == "/blob" else f"{TOKEN} {self.path}".encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


def start_web():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Web)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, srv.server_address[1]


class _Connect(socketserver.BaseRequestHandler):
    """A plain HTTP CONNECT proxy (like a corporate web proxy) that records what it relayed."""
    seen: list[str] = []

    def handle(self):
        head = b""
        while b"\r\n\r\n" not in head:
            c = self.request.recv(1024)
            if not c:
                return
            head += c
        line = head.split(b"\r\n")[0].decode()
        _m, target, _v = line.split()
        _Connect.seen.append(target)
        host, port = target.rsplit(":", 1)
        up = socket.create_connection((host, int(port)), timeout=10)
        self.request.sendall(b"HTTP/1.1 200 Connection established\r\n\r\n")
        socks = [self.request, up]
        while True:
            r, _, _ = select.select(socks, [], [], 30)
            if not r:
                break
            for s in r:
                d = s.recv(65536)
                if not d:
                    up.close()
                    return
                (up if s is self.request else self.request).sendall(d)


def start_connect_proxy():
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), _Connect)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, srv.server_address[1]


def _read_all(s) -> bytes:
    data = b""
    while True:
        c = s.recv(1 << 16)
        if not c:
            return data
        data += c


def http_get(port, path="/x", host="127.0.0.1", timeout=20) -> bytes:
    fam = socket.AF_INET6 if ":" in host else socket.AF_INET
    s = socket.socket(fam, socket.SOCK_STREAM)
    s.settimeout(timeout)
    s.connect((host, port))
    s.sendall(f"GET {path} HTTP/1.0\r\nHost: x\r\n\r\n".encode())
    d = _read_all(s)
    s.close()
    return d.split(b"\r\n\r\n", 1)[1] if b"\r\n\r\n" in d else d


def socks_get(socks_port, dest_port, path="/x", dest="127.0.0.1", timeout=20) -> tuple[int, bytes]:
    s = socket.create_connection(("127.0.0.1", socks_port), timeout=timeout)
    s.sendall(b"\x05\x01\x00")
    s.recv(2)
    if dest.replace(".", "").isdigit():
        s.sendall(b"\x05\x01\x00\x01" + socket.inet_aton(dest) + struct.pack(">H", dest_port))
    else:                                          # hostname: resolved on the SSH server's side
        s.sendall(b"\x05\x01\x00\x03" + bytes([len(dest)]) + dest.encode() + struct.pack(">H", dest_port))
    rep = s.recv(10)
    if len(rep) < 2 or rep[1] != 0:
        s.close()
        return (rep[1] if len(rep) > 1 else -1), b""
    s.sendall(f"GET {path} HTTP/1.0\r\nHost: x\r\n\r\n".encode())
    d = _read_all(s)
    s.close()
    return 0, d.split(b"\r\n\r\n", 1)[1] if b"\r\n\r\n" in d else d


def port_open(port, host="127.0.0.1") -> bool:
    try:
        socket.create_connection((host, port), timeout=1).close()
        return True
    except OSError:
        return False


class Matrix:
    def __init__(self):
        self.steps: list[dict] = []

    @staticmethod
    def chk(rec, name, ok, ev=""):
        rec["checks"].append({"name": name, "ok": bool(ok), "evidence": str(ev)[:400]})
        return bool(ok)

    async def step(self, title, fn):
        rec = {"id": f"T{len(self.steps) + 1:02d}", "title": title, "status": "FAIL", "checks": [], "shot": None}
        print(f"[{rec['id']}] {title}", flush=True)
        t0 = time.time()
        try:
            res = await fn(rec)
            rec["status"] = "SKIP" if res == "SKIP" else ("PASS" if rec["checks"] and all(c["ok"] for c in rec["checks"]) else "FAIL")
        except Exception as e:
            import traceback
            rec["error"] = f"{type(e).__name__}: {e}"
            rec["trace"] = traceback.format_exc()[-1500:]
        rec["seconds"] = round(time.time() - t0, 1)
        marks = "; ".join(("✓ " if c["ok"] else "✗ ") + c["name"] for c in rec["checks"])
        print(f"     -> {rec['status']}  {marks}" + (f"  ERR {rec['error']}" if rec.get("error") else ""), flush=True)
        self.steps.append(rec)


async def run(out: Path):
    out.mkdir(parents=True, exist_ok=True)
    websrv, web = start_web()
    proxysrv, hproxy = start_connect_proxy()
    data = Path(tempfile.mkdtemp(prefix="dt_matrix_"))
    loop = asyncio.get_running_loop()
    core, link, _, stop = await loop.run_in_executor(None, start_server, _free_port(), str(data))
    st = core.store
    M = Matrix()
    S = M.chk
    pool = ThreadPoolExecutor(40)

    def blocking(fn, *a):
        return loop.run_in_executor(pool, fn, *a)

    async def on_core(coro):
        return await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(coro, core.tabs.loop))

    def save(name, **kw):
        s = {"name": name, "host": "127.0.0.1", "port": 2222, "username": "opsuser", "auth": "password", "save_password": True,
             "folder": "MATRIX", **kw}
        return st.upsert_session(s, PW if s.get("auth") == "password" else None)

    async def open_tab(sess, password=PW):
        tab = await on_core(core.tabs.open(dict(sess), password))
        for _ in range(120):
            if tab.status == "connected" and len(tab.tunnels) + len(tab.tunnel_errors or []) >= len(sess.get("tunnels") or []):
                break
            await asyncio.sleep(0.25)
        await asyncio.sleep(0.3)
        return tab

    async def remote(tab, cmd, timeout=30):
        return (await on_core(core.tabs.exec(tab, cmd, timeout)))["stdout"]

    def close(tab):
        core.tabs.loop.call_soon_threadsafe(core.tabs.close, tab)

    P = {k: free() for k in ("gw_d", "gw_l", "site_l", "R", "busy", "free_l", "jump_l", "ec2_l", "ec2_d", "ec2_r", "http_l", "live_l", "v6")}

    # ------------------------------------------------------------------ -L / -D / -R basics + integrity + parallel
    gw = save("Jump gateway", tunnels=[
        {"type": "D", "listen_port": P["gw_d"]},
        {"type": "L", "listen_port": P["gw_l"], "dest_host": "127.0.0.1", "dest_port": web},
        {"type": "R", "listen_port": P["R"], "dest_host": "127.0.0.1", "dest_port": web}])
    T = {}

    async def t_basic(r):
        T["gw"] = tab = await open_tab(gw)
        for _ in range(100):                                  # the forwards start just after the session
            if len(tab.tunnels) == 3 and all(x.running for x in tab.tunnels):
                break
            await asyncio.sleep(0.05)
        S(r, "gateway connected with its three forwards running", tab.status == "connected" and len(tab.tunnels) == 3
          and all(t.running for t in tab.tunnels), [t.describe() for t in tab.tunnels])
        body = await blocking(http_get, P["gw_l"], "/L")
        S(r, f"-L {P['gw_l']} -> web server through SSH", TOKEN.encode() in body, body[:60])
        rep, body = await blocking(socks_get, P["gw_d"], web, "/D")
        S(r, f"-D {P['gw_d']} SOCKS5 by IP", rep == 0 and TOKEN.encode() in body)
        rep, body = await blocking(socks_get, P["gw_d"], web, "/Dname", "localhost")
        S(r, "-D SOCKS5 by host name (resolved on the server side)", rep == 0 and TOKEN.encode() in body)
        rep, _ = await blocking(socks_get, P["gw_d"], free(), "/closed")
        S(r, "-D to a closed port: SOCKS error returned, listener stays up", rep != 0 and port_open(P["gw_d"]), rep)
        out_r = await remote(tab, f"curl -s --max-time 8 http://127.0.0.1:{P['R']}/R || python3 -c \"import urllib.request;"
                                  f"print(urllib.request.urlopen('http://127.0.0.1:{P['R']}/R',timeout=8).read().decode())\"")
        S(r, f"-R {P['R']}: the server reaches back to this PC", TOKEN in out_r, out_r[:80])
    await M.step("-L, -D (by IP and by name) and -R carry real traffic", t_basic)

    async def t_integrity(r):
        t0 = time.time()
        body = await blocking(http_get, P["gw_l"], "/blob", "127.0.0.1", 120)
        secs = time.time() - t0
        S(r, f"32 MB through -L: SHA-256 identical ({len(body) / secs / 1e6:.1f} MB/s)", hashlib.sha256(body).hexdigest() == BLOB_SHA, len(body))
        rep, body = await blocking(socks_get, P["gw_d"], web, "/blob", "127.0.0.1", 120)
        S(r, "32 MB through -D SOCKS5: SHA-256 identical", rep == 0 and hashlib.sha256(body).hexdigest() == BLOB_SHA, len(body))
        res = await asyncio.gather(*[blocking(http_get, P["gw_l"], f"/p{i}") for i in range(30)])
        S(r, "30 parallel connections through -L all answered correctly", all(f"/p{i}".encode() in b for i, b in enumerate(res)))
        res = await asyncio.gather(*[blocking(socks_get, P["gw_d"], web, f"/s{i}") for i in range(30)])
        S(r, "30 parallel SOCKS5 connections all answered correctly", all(rc == 0 and f"/s{i}".encode() in b for i, (rc, b) in enumerate(res)))
        conns = {t.type: t.connections for t in T["gw"].tunnels}
        S(r, "connection counters count every use", conns.get("L", 0) >= 32 and conns.get("D", 0) >= 33, conns)
    await M.step("Data integrity (32 MB) and 30 parallel connections", t_integrity)

    # ------------------------------------------------------------------ interdependent sessions (gateway + site)
    site = save("Site A GitOps UI", port=2224, proxy={"type": "socks5", "host": "127.0.0.1", "port": P["gw_d"], "localhost": True},
                connect_first=gw["id"], tunnels=[{"type": "L", "listen_port": P["site_l"], "dest_host": "127.0.0.1", "dest_port": web}])

    async def t_dependent(r):
        close(T["gw"])
        for _ in range(40):
            if not port_open(P["gw_d"]):
                break
            await asyncio.sleep(0.25)
        S(r, "gateway closed: its SOCKS port is free again", not port_open(P["gw_d"]))
        tab = await open_tab(site)
        for _ in range(60):
            if tab.status == "connected" and tab.tunnels:
                break
            await asyncio.sleep(0.5)
        txt = "".join(tab.tail_lines(40))
        gw_tab = core.tabs._tab_for(gw["id"])
        S(r, "opening the site session connects the gateway first (it provides the SOCKS proxy)",
          gw_tab is not None and gw_tab.status == "connected" and "connecting that session first" in txt, txt[-300:])
        S(r, "the site session connects through the gateway's -D proxy", tab.status == "connected" and (await remote(tab, "echo $SSH_CONNECTION")).strip() != "")
        body = await blocking(http_get, P["site_l"], "/site")
        S(r, "the site's own -L works through the chain (PC -> SOCKS -> gateway -> site -> web)", TOKEN.encode() in body)
        chk = await on_core(core.tabs.check_tunnels(tab))
        S(r, "Check tunnels: proxy reachable and provided by the gateway session",
          chk["proxy"] and chk["proxy"]["ok"] and "Jump gateway" in chk["proxy"]["detail"], chk["proxy"])
        S(r, "Check tunnels: the site's -L reaches its destination", chk["tunnels"] and all(t["ok"] for t in chk["tunnels"]), chk["tunnels"])
        T["site"], T["gw"] = tab, gw_tab
    await M.step("Session behind another session's SOCKS tunnel (gateway opened first automatically)", t_dependent)

    async def t_dependent_no_provider(r):
        lone = save("Site without provider", port=2224, proxy={"type": "socks5", "host": "127.0.0.1", "port": free(), "localhost": True})
        tab = await on_core(core.tabs.open(dict(lone), PW))
        await asyncio.sleep(3)
        txt = "".join(tab.tail_lines(40))
        S(r, "proxy port nobody provides: clear message naming the missing forward, no hang", tab.status != "connected"
          and ("no saved session or PuTTY session forwards port" in txt or "not reachable" in txt), txt[-300:])
        close(tab)
    await M.step("Missing proxy provider is explained", t_dependent_no_provider)

    # ------------------------------------------------------------------ HTTP CONNECT proxy
    async def t_http_proxy(r):
        s = save("Via web proxy", proxy={"type": "http", "host": "127.0.0.1", "port": hproxy, "localhost": True},
                 tunnels=[{"type": "L", "listen_port": P["http_l"], "dest_host": "127.0.0.1", "dest_port": web}])
        _Connect.seen.clear()
        tab = await open_tab(s)
        S(r, "connected through an HTTP CONNECT proxy", tab.status == "connected" and "127.0.0.1:2222" in _Connect.seen, _Connect.seen)
        S(r, "-L of a proxied session works", TOKEN.encode() in await blocking(http_get, P["http_l"], "/hp"))
        close(tab)
    await M.step("HTTP CONNECT proxy", t_http_proxy)

    # ------------------------------------------------------------------ jump host
    async def t_jump(r):
        s = save("Behind jump host", port=2224, jump_session=gw["id"],
                 tunnels=[{"type": "L", "listen_port": P["jump_l"], "dest_host": "127.0.0.1", "dest_port": web}])
        tab = await open_tab(s)
        S(r, "connected through the jump host (shared gateway connection)", tab.status == "connected", tab.reason)
        S(r, "-L of the target behind the jump host works", TOKEN.encode() in await blocking(http_get, P["jump_l"], "/jump"))
        close(tab)
    await M.step("Jump host carries the target's forwards", t_jump)

    # ------------------------------------------------------------------ key-only server (.ppk)
    async def t_ec2(r):
        key = Path("/etc/ssh/e2e/client/ec2-ed25519.ppk")
        if not key.exists():
            r["note"] = "key-only sshd on 2225 not set up"
            return "SKIP"
        s = st.upsert_session({"name": "EC2 tunnels", "host": "127.0.0.1", "port": 2225, "username": "ec2-user", "auth": "key",
                               "key_file": str(key), "folder": "MATRIX", "tunnels": [
                                   {"type": "L", "listen_port": P["ec2_l"], "dest_host": "127.0.0.1", "dest_port": web},
                                   {"type": "D", "listen_port": P["ec2_d"]},
                                   {"type": "R", "listen_port": P["ec2_r"], "dest_host": "127.0.0.1", "dest_port": web}]})
        tab = await open_tab(s, None)
        for _ in range(100):                                  # the forwards start just after the session
            if len(tab.tunnels) == 3 and all(x.running for x in tab.tunnels):
                break
            await asyncio.sleep(0.05)
        S(r, "key-only server with a .ppk key: connected, three forwards running", tab.status == "connected"
          and len(tab.tunnels) == 3 and all(t.running for t in tab.tunnels), tab.reason)
        S(r, "-L over the .ppk session", TOKEN.encode() in await blocking(http_get, P["ec2_l"], "/ec2"))
        rep, body = await blocking(socks_get, P["ec2_d"], web, "/ec2d")
        S(r, "-D over the .ppk session", rep == 0 and TOKEN.encode() in body)
        out_r = await remote(tab, f"python3 -c \"import urllib.request;print(urllib.request.urlopen('http://127.0.0.1:{P['ec2_r']}/ec2r',timeout=8).read().decode())\"")
        S(r, "-R over the .ppk session", TOKEN in out_r, out_r[:80])
        close(tab)
    await M.step("Forwards over a key-only server with a PuTTY .ppk key (EC2 style)", t_ec2)

    # ------------------------------------------------------------------ failures are explained
    async def t_refused(r):
        s = save("Hardened server", port=2223, tunnels=[{"type": "L", "listen_port": free(), "dest_host": "127.0.0.1", "dest_port": web}])
        tab = await open_tab(s)
        lp = s["tunnels"][0]["listen_port"]
        try:
            await blocking(http_get, lp, "/refused", "127.0.0.1", 6)
        except OSError:
            pass
        await asyncio.sleep(1)
        chk = await on_core(core.tabs.check_tunnels(tab))
        row = chk["tunnels"][0] if chk["tunnels"] else {}
        S(r, "server with AllowTcpForwarding no: Check tunnels marks the -L failed with the reason", row and not row["ok"]
          and ("prohibited" in (row.get("detail") or "").lower() or "refused" in (row.get("detail") or "").lower()
               or "allowtcpforwarding" in (row.get("detail") or "").lower()), row)
        S(r, "the shell session itself stays usable", (await remote(tab, "echo alive")).strip() == "alive")
        close(tab)
    await M.step("Forwarding refused by the server is reported", t_refused)

    async def t_busy(r):
        blocker = socket.socket(); blocker.bind(("127.0.0.1", P["busy"])); blocker.listen(1)
        s = save("Busy port", tunnels=[{"type": "L", "listen_port": P["busy"], "dest_host": "127.0.0.1", "dest_port": web},
                                       {"type": "L", "listen_port": P["free_l"], "dest_host": "127.0.0.1", "dest_port": web}])
        tab = await open_tab(s)
        txt = "".join(tab.tail_lines(30))
        S(r, "busy local port: '1 of 2 port forwards not started' with the reason", "1 of 2 port forwards not started" in txt
          and str(P["busy"]) in txt, txt[-300:])
        S(r, "the other forward still runs", TOKEN.encode() in await blocking(http_get, P["free_l"], "/other"))
        blocker.close()
        close(tab)
    await M.step("Busy local port: reported, the other forwards still start", t_busy)

    # ------------------------------------------------------------------ saved tunnels (Tunnels panel)
    async def t_saved(r):
        spec = core.tunnels.upsert({"name": "web via gateway", "type": "L", "listen_port": 0, "dest_host": "127.0.0.1",
                                    "dest_port": web, "session": gw["id"]})
        info = await blocking(core.tunnels.start, spec["id"])
        lp = info["listen_port"]
        S(r, "saved tunnel with port 0 picks a free port and keeps it", lp > 0 and next(t for t in st.tunnels if t["id"] == spec["id"])["listen_port"] == lp, info)
        S(r, "saved tunnel carries traffic", TOKEN.encode() in await blocking(http_get, lp, "/saved"))
        await blocking(core.tunnels.stop, spec["id"])
        await asyncio.sleep(0.5)
        S(r, "stop frees the port", not port_open(lp))
        info = await blocking(core.tunnels.start, spec["id"])
        S(r, "start again on the same port works", info["listen_port"] == lp and TOKEN.encode() in await blocking(http_get, lp, "/again"))
        await blocking(core.tunnels.stop, spec["id"])
    await M.step("Saved tunnels: free port pick, stop and restart", t_saved)

    # ------------------------------------------------------------------ live changes, reconnect, close
    async def t_live(r):
        tab = T["gw"]
        new = dict(tab.session, tunnels=list(tab.session["tunnels"]) + [{"type": "L", "listen_port": P["live_l"], "dest_host": "127.0.0.1", "dest_port": web}])
        await on_core(core.tabs.apply_settings(tab, new))
        S(r, "Change Settings: a new -L starts on the open tab", TOKEN.encode() in await blocking(http_get, P["live_l"], "/live"))
        new = dict(tab.session, tunnels=[t for t in tab.session["tunnels"] if int(t.get("listen_port") or 0) != P["live_l"]])
        await on_core(core.tabs.apply_settings(tab, new))
        await asyncio.sleep(0.5)
        S(r, "Change Settings: removing it stops it and frees the port", not port_open(P["live_l"]))
    await M.step("Change Settings adds and removes a forward live", t_live)

    async def t_reconnect(r):
        tab = T["gw"]
        old = tab.info().get("connection_id")
        await on_core(core.tabs.reconnect(tab, PW))
        for _ in range(60):
            if tab.status == "connected" and tab.info().get("connection_id") != old and len(tab.tunnels) >= 3:
                break
            await asyncio.sleep(0.25)
        S(r, "reconnect: new connection, forwards restarted", tab.status == "connected" and tab.info().get("connection_id") != old
          and all(t.running for t in tab.tunnels), [t.describe() for t in tab.tunnels])
        S(r, "-L works after reconnect", TOKEN.encode() in await blocking(http_get, P["gw_l"], "/after"))
        rep, body = await blocking(socks_get, P["gw_d"], web, "/after-d")
        S(r, "-D works after reconnect", rep == 0 and TOKEN.encode() in body)
        out_r = await remote(tab, f"python3 -c \"import urllib.request;print(urllib.request.urlopen('http://127.0.0.1:{P['R']}/after-r',timeout=8).read().decode())\"")
        S(r, "-R works after reconnect", TOKEN in out_r)
    await M.step("Reconnect restarts every forward", t_reconnect)

    async def t_v6(r):
        if not socket.has_ipv6:
            return "SKIP"
        try:
            t = socket.socket(socket.AF_INET6); t.bind(("::1", 0)); t.close()
        except OSError:
            r["note"] = "no IPv6 loopback on this machine"
            return "SKIP"
        tab = T["gw"]
        new = dict(tab.session, tunnels=list(tab.session["tunnels"]) + [{"type": "L", "listen_host": "::1", "listen_port": P["v6"], "dest_host": "127.0.0.1", "dest_port": web}])
        await on_core(core.tabs.apply_settings(tab, new))
        try:
            body = await blocking(http_get, P["v6"], "/v6", "::1")
        except OSError as e:
            body = str(e).encode()
        S(r, "-L listening on IPv6 loopback [::1]", TOKEN.encode() in body, body[:80])
    await M.step("IPv6 loopback listener", t_v6)

    async def t_close(r):
        ports = [P["gw_d"], P["gw_l"], P["site_l"]]
        close(T["site"])
        close(T["gw"])
        for _ in range(40):
            if not any(port_open(p) for p in ports):
                break
            await asyncio.sleep(0.25)
        S(r, "closing the tabs frees every local forward port", not any(port_open(p) for p in ports), [p for p in ports if port_open(p)])
        for _ in range(20):                                       # the server closes it when it sees the end of the connection
            out_ss = os.popen(f"ss -ltn 2>/dev/null | grep -c ':{P['R']} '").read().strip()
            if out_ss in ("0", ""):
                break
            await asyncio.sleep(0.1)
        S(r, "the server-side -R listener is gone too", out_ss in ("0", ""), out_ss)
    await M.step("Closing tabs frees all ports (local and on the server)", t_close)

    stop()
    websrv.shutdown()
    proxysrv.shutdown()
    pool.shutdown(wait=False)
    res = {"title": f"DVSynq {__version__}: tunnelling and port forwarding matrix on real SSH servers", "steps": M.steps,
           "page_errors": [], "counts": {k: sum(1 for s in M.steps if s["status"] == k) for k in ("PASS", "FAIL", "SKIP")},
           "started": time.strftime("%Y-%m-%d %H:%M:%S"), "platform": sys.platform}
    (out / "ui_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"\nTUNNEL MATRIX: {res['counts']}")
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="tunnel_matrix_out")
    res = asyncio.run(run(Path(ap.parse_args().out)))
    sys.exit(1 if res["counts"]["FAIL"] else 0)
