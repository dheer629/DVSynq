"""Import + tunnelling sweep on a real OpenSSH host, driven through the real UI (Playwright).

Real SuperPuTTY Sessions.XML and a PuTTY registry export (.reg, UTF-16 like `reg export` writes it) are imported
through Tools -> Import. The imported sessions then connect to the real sshd. Their PuTTY / SuperPuTTY port
forwards (-L, -D SOCKS5, -R) start with the tab and real HTTP traffic is pushed through each one. A hardened sshd
(AllowTcpForwarding no) shows a failed forward and the Tunnel Doctor diagnosis. Ends with an OpenSSH config
export -> re-import round trip. Screenshots for every step.

    sudo bash tests/e2e/setup_sshd.sh && python tests/e2e/tunnel_import_sweep.py --out tun_out
"""
from __future__ import annotations

import argparse
import asyncio
import http.server
import json
import os
os.environ.setdefault("DVSYNQ_UI", "full")   # sweeps drive the full toolbar (sudo may drop the CI env); minimal look has its own steps
import shutil
import socket
import struct
import sys
import tempfile
import threading
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from ui_sweep import PW, Sweep, evidence_shots  # noqa: E402
from dvsynq import __version__  # noqa: E402
from dvsynq.__main__ import _free_port, start_server  # noqa: E402

TOKEN = "TUNNEL_OK_" + uuid.uuid4().hex[:8]


def free():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


class _H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        body = f"{TOKEN} path={self.path}".encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


def start_web():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, srv.server_address[1]


def http_via(port, path="/l"):
    s = socket.create_connection(("127.0.0.1", port), timeout=6)
    s.sendall(f"GET {path} HTTP/1.0\r\nHost: x\r\n\r\n".encode())
    data = b""
    while True:
        c = s.recv(4096)
        if not c:
            break
        data += c
    s.close()
    return data.decode("latin-1")


def http_via_socks(socks_port, dest_port, path="/socks"):
    s = socket.create_connection(("127.0.0.1", socks_port), timeout=6)
    s.sendall(b"\x05\x01\x00")
    s.recv(2)
    s.sendall(b"\x05\x01\x00\x01" + socket.inet_aton("127.0.0.1") + struct.pack(">H", dest_port))
    rep = s.recv(10)
    s.sendall(f"GET {path} HTTP/1.0\r\nHost: x\r\n\r\n".encode())
    data = b""
    while True:
        c = s.recv(4096)
        if not c:
            break
        data += c
    s.close()
    return rep[1] if len(rep) > 1 else -1, data.decode("latin-1")


def make_files(out: Path, web: int, P: dict) -> tuple[Path, Path]:
    reg = f'''Windows Registry Editor Version 5.00

[HKEY_CURRENT_USER\\Software\\SimonTatham\\PuTTY\\Sessions]

[HKEY_CURRENT_USER\\Software\\SimonTatham\\PuTTY\\Sessions\\Default%20Settings]
"HostName"=""
"PortForwardings"=""

[HKEY_CURRENT_USER\\Software\\SimonTatham\\PuTTY\\Sessions\\ALPHA%20k8s1%20bastion]
"HostName"="opsuser@127.0.0.1"
"PortNumber"=dword:{2222:08x}
"Protocol"="ssh"
"PortForwardings"="L{P['putty_l']}=127.0.0.1:{web},4D{P['putty_d']}=,R{P['putty_r']}=127.0.0.1:{web}"
"LocalPortAcceptAll"=dword:00000000
"PingIntervalSecs"=dword:00000014
"AgentFwd"=dword:00000000
"TerminalType"="xterm-256color"

[HKEY_CURRENT_USER\\Software\\SimonTatham\\PuTTY\\Sessions\\CHARLIE%20hardened]
"HostName"="127.0.0.1"
"UserName"="opsuser"
"PortNumber"=dword:{2223:08x}
"Protocol"="ssh"
"PortForwardings"="L{P['hard_l']}=127.0.0.1:{web}"

[HKEY_CURRENT_USER\\Software\\SimonTatham\\PuTTY\\Sessions\\BRAVO%20via%20bastion]
"HostName"="127.0.0.1"
"UserName"="opsuser"
"PortNumber"=dword:{2222:08x}
"ProxyMethod"=dword:00000006
"ProxyHost"="ALPHA k8s1 bastion"

[HKEY_CURRENT_USER\\Software\\SimonTatham\\PuTTY\\Sessions\\COM3%20console]
"Protocol"="serial"
"SerialLine"="COM3"
"SerialSpeed"=dword:00002580
'''
    xml = f'''<?xml version="1.0" encoding="utf-8"?>
<ArrayOfSessionData xmlns:xsd="http://www.w3.org/2001/XMLSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <SessionData SessionId="PROD/ALPHA/alpha-via-putty" SessionName="alpha-via-putty" ImageKey="computer" Host="127.0.0.1" Port="2222" Proto="SSH" PuttySession="ALPHA k8s1 bastion" Username="opsuser" ExtraArgs="" SPSLFileName="" RemotePath="" LocalPath="" />
  <SessionData SessionId="PROD/BRAVO/bravo-extraargs" SessionName="bravo-extraargs" ImageKey="computer" Host="127.0.0.1" Port="2222" Proto="SSH" PuttySession="Default Settings" Username="opsuser" ExtraArgs="-L {P['sp_l']}:127.0.0.1:{web} -D {P['sp_d']} -R {P['sp_r']}:127.0.0.1:{web} -A" SPSLFileName="" RemotePath="" LocalPath="" />
  <SessionData SessionId="PROD/DELTA/delta-telnet" SessionName="delta-telnet" ImageKey="computer" Host="10.3.3.3" Port="23" Proto="Telnet" PuttySession="Default Settings" Username="" ExtraArgs="" />
</ArrayOfSessionData>'''
    out.mkdir(parents=True, exist_ok=True)
    rp, xp = out / "putty_sessions.reg", out / "Sessions.XML"
    rp.write_bytes(b"\xff\xfe" + reg.replace("\n", "\r\n").encode("utf-16-le"))     # exactly what `reg export` writes
    xp.write_text(xml, encoding="utf-8")
    return xp, rp


async def run(out: Path):
    from playwright.async_api import async_playwright
    websrv, web = start_web()
    P = {k: free() for k in ("putty_l", "putty_d", "putty_r", "hard_l", "sp_l", "sp_d", "sp_r")}
    xp, rp = make_files(out / "fixtures", web, P)
    data = Path(tempfile.mkdtemp(prefix="dt_tun_"))
    W = Sweep(out)
    loop = asyncio.get_running_loop()
    core, link, _, stop = await loop.run_in_executor(None, start_server, _free_port(), str(data))
    W.core, W.base = core, link.split("/?")[0]
    st = core.store
    S = W.chk

    async def on_core(coro):
        return await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(coro, core.tabs.loop))

    async def remote(tid, cmd):
        return (await on_core(core.tabs.exec(core.tabs.get(tid), cmd, 20)))["stdout"]

    chrome = os.environ.get("E2E_CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
    errors: list[str] = []
    async with async_playwright() as p:
        b = await (p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch())
        ctx = await b.new_context(viewport={"width": 1600, "height": 940})
        pg = await ctx.new_page()
        W.pg = pg
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.on("dialog", lambda d: asyncio.ensure_future(d.accept()))

        async def connect(name, tree_text=None, save=False):
            await pg.click("[data-side=sessions]")
            await pg.evaluate("expandAllSessions()")
            await pg.dblclick(f"#sess-tree >> text={tree_text or name}")
            # PuTTY style: "user@host's password:" is asked in the terminal
            prompt, tid = "", None
            for _ in range(60):
                await pg.wait_for_timeout(250)
                tid = await W.active()
                t = W.core.tabs.get(tid) if tid else None
                if t and "password:" in t.stream:
                    prompt = t.stream.rstrip().splitlines()[-1]
                    break
            await pg.keyboard.type(PW)
            await pg.keyboard.press("Enter")
            await pg.wait_for_timeout(500)
            ok = await W.wait_status(tid)
            if save:                                   # remember it like Session -> Edit -> save password
                sid = W.core.tabs.get(tid).session.get("id")
                sess = W.core.store.find_session(sid)
                if sess:
                    W.core.store.upsert_session(dict(sess, save_password=True), PW)
            await pg.wait_for_timeout(1500)
            return tid, ok, prompt

        # ------------------------------------------------------------------ import
        async def s_import(r):
            await pg.goto(link)
            await pg.wait_for_timeout(900)
            await W.js("tool('import')")
            await pg.wait_for_selector("#imp-file")
            await pg.set_input_files("#imp-file", [str(xp), str(rp)])      # SuperPuTTY first, PuTTY second
            await pg.wait_for_function("document.querySelectorAll('#imp-res > div').length >= 2", timeout=15000)
            await pg.wait_for_timeout(400)
            res = await pg.inner_text("#imp-res")
            S(r, "Sessions.XML imported (3 SuperPuTTY sessions)", "Sessions.XML: found 3, added 3" in res, res)
            S(r, "putty_sessions.reg (UTF-16 reg export) imported, Default Settings skipped", "putty_sessions.reg: found 4, added 4" in res, res)
            S(r, "SuperPuTTY session linked to its PuTTY session (file order XML -> REG)", "linked 1 SuperPuTTY" in res, res)
            rows = await W.js("[...document.querySelectorAll('#imp-table tbody tr')].map(tr=>tr.innerText)")
            S(r, "serial session shown as COM3 @ 9600", any("serial COM3 @ 9600" in x for x in rows), rows)
            S(r, "results table lists every session with its tunnels", len(rows) >= 7 and any(f"-D 127.0.0.1:{P['sp_d']}" in x for x in rows), rows)
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_import_dialog.png"))
            await W.close_modal()
        await W.step("Import SuperPuTTY Sessions.XML + PuTTY .reg together (Tools -> Import)", s_import)

        async def s_mapping(r):
            g = st.find_session
            alpha = g("ALPHA k8s1 bastion")
            S(r, "PuTTY: name URL-decoded, user@host split, port, folder", alpha and (alpha["host"], alpha["username"], alpha["port"], alpha["folder"]) == ("127.0.0.1", "opsuser", 2222, "PuTTY"), alpha)
            S(r, "PuTTY PortForwardings -> L, D (4D), R tunnels", [(t["type"], t["listen_port"]) for t in alpha["tunnels"]] == [("L", P["putty_l"]), ("D", P["putty_d"]), ("R", P["putty_r"])], alpha["tunnels"])
            S(r, "PuTTY keepalive (PingIntervalSecs) and terminal type", alpha["keepalive"] == 20 and alpha["term_type"] == "xterm-256color")
            S(r, "PuTTY SSH proxy (ProxyMethod 6) -> DVSynq jump host", g("BRAVO via bastion")["jump_session"] == alpha["id"])
            S(r, "PuTTY serial session", g("COM3 console")["protocol"] == "serial" and g("COM3 console")["baud"] == 9600 and g("COM3 console")["serial_port"] == "COM3")
            via = g("alpha-via-putty")
            S(r, "SuperPuTTY folder tree kept (PROD/ALPHA)", via["folder"] == "PROD/ALPHA")
            S(r, "SuperPuTTY PuttySession inherits the PuTTY tunnels + keepalive", len(via["tunnels"]) == 3 and via["keepalive"] == 20 and via["putty_session"] == "ALPHA k8s1 bastion")
            cj = g("bravo-extraargs")
            S(r, "SuperPuTTY ExtraArgs -L / -D / -R / -A parsed", [(t["type"], t["listen_port"]) for t in cj["tunnels"]] == [("L", P["sp_l"]), ("D", P["sp_d"]), ("R", P["sp_r"])] and cj["agent_forward"])
            S(r, "SuperPuTTY telnet session", g("delta-telnet")["protocol"] == "telnet")
            await pg.click("[data-side=sessions]")
            await pg.wait_for_timeout(300)
            closed = await pg.evaluate("[...document.querySelectorAll('#sess-tree .folder')].every(f => f.classList.contains('collapsed'))")
            S(r, "session tree starts with every folder collapsed", closed)
            await pg.evaluate("expandAllSessions()")
            tree = await pg.inner_text("#sess-tree")
            S(r, "session tree shows PROD/ALPHA|BRAVO|DELTA and PuTTY folders", all(x in tree for x in ("PROD", "ALPHA", "BRAVO", "DELTA", "PuTTY", "alpha-via-putty", "ALPHA k8s1 bastion")))
        await W.step("Imported fields mapped correctly (folders, ports, forwards, keepalive, proxy, serial)", s_mapping)

        async def s_editor(r):
            await W.js(f"editSession(findSession('{st.find_session('alpha-via-putty')['id']}'))")
            await pg.click(".overlay .mtabs [data-mt=tunnels]")
            await pg.wait_for_selector("#f-tl", state="visible")
            tn = await pg.inner_text("#f-tl")
            S(r, "PuTTY-style Tunnels page lists the inherited forwards", f"L{P['putty_l']}" in tn and f"127.0.0.1:{web}" in tn and f"D{P['putty_d']}" in tn and "R" in tn, tn)
            cats = await pg.inner_text(".overlay .ptree")
            S(r, "settings window has the PuTTY categories", all(x in cats for x in ("Session", "Logging", "Terminal", "Keyboard", "Bell", "Window", "Appearance", "Colours", "Connection", "Data", "Proxy", "SSH", "Auth", "X11", "Tunnels")), cats)
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_session_editor_tunnels.png"))
            await W.close_modal()
        await W.step("Session editor shows the imported tunnels", s_editor)

        # ------------------------------------------------------------------ tunnels with real traffic
        async def check_tunnels(r, tid, l, d, rport, label):
            tinfo = core.tabs.get(tid).info()["tunnels"]
            S(r, f"{label}: {len(tinfo)} tunnels started with the tab", len(tinfo) == 3 and all(t["running"] for t in tinfo), tinfo)
            body = http_via(l, "/L")
            S(r, f"{label}: -L {l} -> web server through SSH", TOKEN in body and "path=/L" in body, body[-80:])
            rep, body = http_via_socks(d, web, "/D")
            S(r, f"{label}: -D {d} SOCKS5 CONNECT -> web server", rep == 0 and TOKEN in body, body[-80:])
            out = await remote(tid, f"curl -s --max-time 5 http://127.0.0.1:{rport}/R || python3 -c \"import urllib.request;print(urllib.request.urlopen('http://127.0.0.1:{rport}/R',timeout=5).read().decode())\"")
            S(r, f"{label}: -R {rport} on the SSH server -> back to this PC", TOKEN in out and "path=/R" in out, out[:120])
            await pg.click("[data-side=tunnels]")
            await W.js("refreshTunnels()")
            await pg.wait_for_timeout(600)
            txt = await pg.inner_text("#tunnel-list")
            conns = [t["connections"] for t in core.tabs.get(tid).info()["tunnels"]]
            S(r, f"{label}: live connection counters (each tunnel used once)", all(c >= 1 for c in conns) and "1 conn" in txt, (conns, txt[-200:]))
            S(r, f"{label}: Tunnels panel lists them under 'Running inside tabs'", "running inside tabs" in txt.lower() and str(l) in txt and f"SOCKS5 -D 127.0.0.1:{d}" in txt, txt[-300:])
            S(r, f"{label}: status bar shows 3 tunnel(s)", "3 tunnel(s)" in await pg.inner_text("#status"))

        async def s_putty_conn(r):
            tid, ok, prompt = await connect("ALPHA k8s1 bastion", save=True)
            S(r, "password asked in the terminal for the imported PuTTY session; connected to real sshd", ok and "password:" in prompt, prompt)
            await check_tunnels(r, tid, P["putty_l"], P["putty_d"], P["putty_r"], "PuTTY")
            W.t_putty = tid
        await W.step("PuTTY session: -L, -D (SOCKS5), -R tunnels carry real traffic", s_putty_conn)

        async def s_change_settings(r):
            # PuTTY habit: right-click the tab -> Change Settings -> Connection -> SSH -> Tunnels -> Add -> Apply
            with socket.socket() as so:
                so.bind(("127.0.0.1", 0)); newp = so.getsockname()[1]
            await pg.click(f'.tab[data-tid="{W.t_putty}"]', button="right")
            await pg.click('#ctxmenu >> text=Change Settings…')
            await pg.wait_for_selector(".overlay .ptree")
            await pg.click(".overlay .mtabs [data-mt=tunnels]")
            tl = await pg.inner_text("#f-tl")
            S(r, "Tunnels page marks the forwards running on this connection", tl.count("running") >= 3, tl)
            await pg.fill("#f-tsp", str(newp))
            await pg.fill("#f-tdst", f"127.0.0.1:{web}")
            await pg.check('input[name="f-ttyp"][value="L"]')
            await pg.click("#f-tadd")
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_change_settings_tunnels.png"))
            await pg.click('.mf button:text-is("Apply")')
            await pg.wait_for_timeout(600)
            await pg.click(f'.tab[data-tid="{W.t_putty}"]', button="right")
            await pg.click('#ctxmenu >> text=Check tunnels')
            await pg.wait_for_selector(".chk-table")
            ct = await pg.inner_text(".overlay .modal")
            S(r, "Check tunnels: L forwards verified through the server, D and R listed", ct.count("✔") >= 4 and "test channel" in ct and "✖" not in ct, ct[-600:])
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}b_check_tunnels.png"))
            await W.close_modal()
            ok = False
            for _ in range(40):
                await pg.wait_for_timeout(250)
                try:
                    ok = TOKEN in http_via(newp, "/live")
                    break
                except OSError:
                    pass
            S(r, f"Apply started L{newp} on the open connection (real traffic)", ok)
            S(r, "the change was saved to the session", any(int(t["listen_port"]) == newp for t in st.find_session("ALPHA k8s1 bastion")["tunnels"]))
            await pg.click(f'.tab[data-tid="{W.t_putty}"]', button="right")
            await pg.click('#ctxmenu >> text=Change Settings…')
            await pg.click(".overlay .mtabs [data-mt=tunnels]")
            await pg.select_option("#f-tl", label=next(o for o in (await pg.inner_text("#f-tl")).split("\n") if o.startswith(f"L{newp}")))
            await pg.click("#f-trm")
            await pg.click('.mf button:text-is("Apply")')
            await pg.wait_for_timeout(800)
            try:
                http_via(newp, "/gone"); freed = False
            except OSError:
                freed = True
            S(r, "Remove + Apply stopped it again", freed)
        await W.step("Change Settings on an open tab: add and remove a forward live", s_change_settings)

        async def s_super_linked(r):
            await W.js(f"closeTab('{W.t_putty}')")
            await pg.wait_for_timeout(1200)
            try:
                http_via(P["putty_l"])
                freed = False
            except OSError:
                freed = True
            S(r, "closing the tab stops its tunnels (port freed)", freed)
            tid, ok, _ = await connect("alpha-via-putty")
            S(r, "SuperPuTTY session connected", ok)
            await check_tunnels(r, tid, P["putty_l"], P["putty_d"], P["putty_r"], "SuperPuTTY (via PuTTY session)")
            await W.js(f"closeTab('{tid}')")
            await pg.wait_for_timeout(800)
        await W.step("SuperPuTTY session using a PuTTY saved session: same tunnels work", s_super_linked)

        async def s_super_args(r):
            tid, ok, _ = await connect("bravo-extraargs")
            S(r, "SuperPuTTY ExtraArgs session connected", ok)
            await check_tunnels(r, tid, P["sp_l"], P["sp_d"], P["sp_r"], "ExtraArgs")
            W.t_args = tid
        await W.step("SuperPuTTY ExtraArgs (-L -D -R) tunnels carry real traffic", s_super_args)

        async def s_hardened(r):
            tid, ok, _ = await connect("CHARLIE hardened", save=True)
            S(r, "hardened sshd session connects (shell works)", ok)
            await pg.wait_for_timeout(800)
            tinfo = core.tabs.get(tid).info()["tunnels"]
            # like PuTTY: forwards start without probing; the refusal is reported the moment the forward is used
            for t in tinfo:
                if t.get("type") in ("L", None) and t.get("listen_port"):
                    try:
                        c = socket.create_connection(("127.0.0.1", int(t["listen_port"])), timeout=3)
                        c.sendall(b"GET / HTTP/1.0\r\n\r\n"); c.settimeout(3)
                        try:
                            c.recv(10)
                        except Exception:
                            pass
                        c.close()
                    except Exception:
                        pass
            await pg.wait_for_timeout(1500)
            scr = core.tabs.get(tid).stream
            tinfo = core.tabs.get(tid).info()["tunnels"]
            toasts = await pg.evaluate("[...document.querySelectorAll('.toast')].map(t => t.innerText).join(' | ')")
            S(r, "forward refused by AllowTcpForwarding no is reported as a notification when used, not silent",
              "refuses port forwarding" in toasts, toasts[-300:])
            S(r, "nothing is written into the shell session", "refuses port forwarding" not in scr)
            S(r, "the tunnel shows the refusal as its error", any("refuses port forwarding" in (t.get("error") or "") for t in tinfo), tinfo)
            spec = core.tunnels.upsert({"name": "charlie-from-putty", "type": "L", "session": st.find_session("CHARLIE hardened")["id"],
                                        "listen_host": "127.0.0.1", "listen_port": P["hard_l"], "dest_host": "127.0.0.1", "dest_port": web})
            await W.js("refreshTunnels()")
            await pg.click("[data-side=tunnels]")
            await pg.wait_for_timeout(400)
            await pg.click(f"[data-ta=start][data-id='{spec['id']}']")
            await pg.wait_for_selector(".overlay >> text=Tunnel Doctor", timeout=20000)
            await pg.wait_for_function("!document.querySelector('.overlay .spinner')", timeout=30000)
            body = await pg.inner_text(".overlay .modal")
            S(r, "Tunnel Doctor opens and names AllowTcpForwarding as root cause", "AllowTcpForwarding" in body, body[:400])
            S(r, "Doctor offers a fix with an impact warning", "sshd" in body.lower() and ("restart" in body.lower() or "reload" in body.lower()))
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_tunnel_doctor.png"))
            await W.close_modal()
        await W.step("PuTTY session on hardened sshd: refused forward reported + Tunnel Doctor", s_hardened)

        async def s_saved_from_import(r):
            sid = st.find_session("ALPHA k8s1 bastion")["id"]
            lp = free()
            await pg.click("#btn-new-tunnel")
            await pg.fill("#tn-name", "web-via-imported-putty")
            await pg.select_option("#tn-sess", sid)
            await pg.fill("#tn-lp", str(lp)); await pg.fill("#tn-dh", "127.0.0.1"); await pg.fill("#tn-dp", str(web))
            await pg.click(".mf >> text=Save & start")
            await pg.wait_for_timeout(2500)
            t = next((x for x in core.tunnels.list() if x["name"] == "web-via-imported-putty"), {})
            S(r, "password saved at first connect is reused (no prompt)", t.get("running"), t)
            ok = False
            try:
                ok = TOKEN in http_via(lp, "/saved")
            except OSError as e:
                t["err"] = str(e)
            S(r, "saved tunnel on an imported session (own SSH connection) works", ok, t)
            await W.js("refreshTunnels()")
        await W.step("Saved tunnel (Tunnels panel) using an imported PuTTY session", s_saved_from_import)

        async def s_export(r):
            resp = await pg.request.get(W.base + "/api/export?fmt=ssh_config")
            cfg = await resp.text()
            S(r, "OpenSSH export contains LocalForward / DynamicForward / RemoteForward", all(x in cfg for x in (f"LocalForward 127.0.0.1:{P['sp_l']}", f"DynamicForward 127.0.0.1:{P['sp_d']}", f"RemoteForward {P['sp_r']}")) or
              all(x in cfg for x in ("LocalForward", "DynamicForward", "RemoteForward")), cfg[:600])
            (out / "exported_ssh_config").write_text(cfg, encoding="utf-8")
            from dvsynq import importers
            back = {s["name"]: s for s in importers.import_ssh_config(cfg)}
            k = next((n for n in back if "bravo-extraargs" in n), "")
            S(r, "re-import of exported config keeps the 3 forwards", k and len(back[k].get("tunnels", [])) == 3, back.get(k))
        await W.step("Export to OpenSSH config and re-import (round trip)", s_export, shot=False)

        async def s_ec2_keys(r):
            C = Path("/etc/ssh/e2e/client")
            if not (C / "ec2-ed25519.ppk").exists():
                r["note"] = "key-only sshd on 2225 / puttygen not set up on this machine"
                return "SKIP"
            reg = "Windows Registry Editor Version 5.00\n\n" + "".join(
                f'[HKEY_CURRENT_USER\\Software\\SimonTatham\\PuTTY\\Sessions\\{n.replace(" ", "%20")}]\n"HostName"="127.0.0.1"\n"UserName"="ec2-user"\n'
                f'"PortNumber"=dword:{2225:08x}\n"Protocol"="ssh"\n"PublicKeyFile"="{(C / k).as_posix()}"\n\n'
                for n, k in (("EC2 web ed25519", "ec2-ed25519.ppk"), ("EC2 legacy ppk v2", "ec2-rsa-v2.ppk"), ("EC2 protected key", "ec2-protected.ppk")))
            ep = out / "fixtures" / "ec2_sessions.reg"
            ep.write_bytes(b"\xff\xfe" + reg.replace("\n", "\r\n").encode("utf-16-le"))
            await W.js("tool('import')")
            await pg.wait_for_selector("#imp-file")
            await pg.set_input_files("#imp-file", [str(ep)])
            await pg.wait_for_function("document.querySelectorAll('#imp-res > div').length >= 1", timeout=15000)
            res = await pg.inner_text("#imp-res")
            S(r, "PuTTY sessions with .ppk keys imported", "ec2_sessions.reg: found 3, added 3" in res, res)
            await pg.click("#modal-root .overlay:last-child [data-close]")
            got = {x["name"]: x for x in st.sessions if x["name"].startswith("EC2 ")}
            S(r, "PublicKeyFile -> key file, user ec2-user, port 2225", got.get("EC2 web ed25519", {}).get("key_file", "").endswith("ec2-ed25519.ppk")
              and got["EC2 web ed25519"]["username"] == "ec2-user" and int(got["EC2 web ed25519"]["port"]) == 2225, got.get("EC2 web ed25519"))

            async def open_tab(name):
                await pg.click("[data-side=sessions]")
                await pg.evaluate("expandAllSessions()")
                await pg.dblclick(f"#sess-tree >> text={name}")
                await pg.wait_for_timeout(800)
                return await W.active()

            tid = await open_tab("EC2 web ed25519")
            S(r, "Ed25519 .ppk (v3): connected to the key-only server without any password", await W.wait_status(tid), W.lines(tid, 20)[-300:])
            S(r, "logged in as ec2-user", (await remote(tid, "id -un")).strip() == "ec2-user")
            await pg.wait_for_timeout(600)
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_ec2_ppk_connected.png"))
            tid2 = await open_tab("EC2 legacy ppk v2")
            S(r, "RSA .ppk (v2, older PuTTYgen): connected", await W.wait_status(tid2) and (await remote(tid2, "id -un")).strip() == "ec2-user")
            tid3 = await open_tab("EC2 protected key")
            prompt = ""
            for _ in range(40):
                await pg.wait_for_timeout(250)
                t = core.tabs.get(tid3)
                if t and "Passphrase for the private key" in t.stream:
                    prompt = t.stream.rstrip().splitlines()[-1]
                    break
            S(r, "passphrase-protected .ppk: terminal asks 'Passphrase for the private key'", "Passphrase for the private key" in prompt, prompt)
            await pg.keyboard.type("Ec2-Passphr4se")
            await pg.keyboard.press("Enter")
            S(r, "correct passphrase: connected", await W.wait_status(tid3) and (await remote(tid3, "id -un")).strip() == "ec2-user")

            # New session + Import key… with the .pem an EC2 key pair downloads
            await W.js("editSession({})")
            await pg.wait_for_selector("#f-host")
            await pg.fill("#f-host", "127.0.0.1")
            await pg.fill("#f-port", "2225")
            await pg.fill("#f-name", "EC2 from pem")
            await pg.click(".ptree [data-mt=data]")
            await pg.fill("#f-username", "ec2-user")
            await pg.click(".ptree [data-mt=auth]")
            async with pg.expect_file_chooser() as fc:
                await pg.click("[data-keyimport=f-key]")
            await (await fc.value).set_files(str(C / "ec2-keypair.pem"))
            await pg.wait_for_function("document.querySelector('#f-key').value.endsWith('ec2-keypair.pem')", timeout=10000)
            S(r, "Import key… copies the .pem into DVSynq and fills the path; method switches to key",
              (core.store.root / "keys" / "ec2-keypair.pem").exists() and await pg.input_value("#f-auth") in ("key", "auto"))
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}b_import_key.png"))
            await pg.click("#modal-root .overlay:last-child .mf .btn.primary")         # Open
            await pg.wait_for_timeout(800)
            tid4 = await W.active()
            S(r, "session with the imported .pem: connected as ec2-user", await W.wait_status(tid4) and (await remote(tid4, "id -un")).strip() == "ec2-user")

            st.upsert_session({"name": "EC2 password only", "host": "127.0.0.1", "port": 2225, "username": "ec2-user", "auth": "password"})
            core.broadcast_sessions()
            await pg.wait_for_timeout(600)
            tid5 = await open_tab("EC2 password only")
            for _ in range(40):
                await pg.wait_for_timeout(250)
                if "accepts only keys" in W.lines(tid5, 40):
                    break
            txt = W.lines(tid5, 40)
            S(r, "key-only server and no key: clear advice instead of a pointless password prompt",
              "accepts only keys" in txt and "password:" not in txt, txt[-300:])
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}c_key_only_advice.png"))
        await W.step("PuTTY .ppk keys and an EC2 .pem on a key-only server (EC2 style)", s_ec2_keys)

        async def s_final(r):
            await W.js(f"activate('{W.t_args}')")
            await pg.click("[data-side=tunnels]")
            await W.js("renderTunnels()")
            await pg.wait_for_timeout(400)
            S(r, "overview: saved + per-tab tunnels visible", "web-via-imported-putty" in await pg.inner_text("#tunnel-list"))
        await W.step("Tunnel overview after all imports", s_final)
        await b.close()
    stop()
    websrv.shutdown()
    res = {"title": f"DVSynq {__version__}: SuperPuTTY / PuTTY import + tunnelling on a real SSH server", "steps": W.steps, "page_errors": errors,
           "counts": {k: sum(1 for s in W.steps if s["status"] == k) for k in ("PASS", "FAIL", "SKIP")},
           "started": time.strftime("%Y-%m-%d %H:%M:%S"), "platform": sys.platform}
    await evidence_shots(W.steps, W.shots, res["title"])
    (out / "ui_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"\nTUNNEL+IMPORT: {res['counts']}  page errors: {len(errors)}")
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="tun_out")
    res = asyncio.run(run(Path(ap.parse_args().out)))
    sys.exit(1 if res['counts']['FAIL'] or res['page_errors'] else 0)   # CI fails on any failed step
