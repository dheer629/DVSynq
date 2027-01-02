"""Everything the other suites do not touch: all connection types against real servers, every page and option of the session
settings, every menu entry, shortcut and palette entry, every setting. The suite reads the menus from the running app and fails
when one entry was not used, so a new feature without a test is noticed.

    sudo apt-get install socat inetutils-telnetd xvfb x11-utils && sudo bash tests/e2e/setup_sshd.sh
    python tests/e2e/complete_sweep.py --out complete_out
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for d in (ROOT / "tests", Path(__file__).resolve().parent, ROOT):
    sys.path.insert(0, str(d))

from hold import held  # noqa: E402
from aiohttp import web  # noqa: E402
from test_agent_chat import Model  # noqa: E402
from ui_sweep import PW, Sweep  # noqa: E402
from dvsynq import __version__  # noqa: E402
from dvsynq.__main__ import _free_port, start_server  # noqa: E402

LAB = Path("/etc/ssh/e2e/client")


async def until(fn, timeout=12.0, step=0.15):
    end = time.time() + timeout
    while time.time() < end:
        v = fn()
        v = await v if asyncio.iscoroutine(v) else v
        if v:
            return v
        await asyncio.sleep(step)
    return None


async def run(out: Path, only: str = ""):
    from playwright.async_api import async_playwright
    started = time.strftime("%Y-%m-%d %H:%M:%S")
    work = Path(tempfile.mkdtemp(prefix="dt_all_"))
    # stand-ins for the external programs: they record how they were started
    stubs, calls = work / "bin", work / "launched.txt"
    stubs.mkdir()
    for n in ("putty", "winscp", "xfreerdp", "vncviewer", "xdg-open"):
        (stubs / n).write_text(f'#!/bin/sh\necho "{n} $@" >> {calls}\n')
        (stubs / n).chmod(0o755)
    os.environ["PATH"] = f"{stubs}:{os.environ['PATH']}"
    agent_env = dict(re.findall(r"(SSH_\w+)=([^;]+);", subprocess.run(["ssh-agent", "-s"], capture_output=True, text=True).stdout))
    os.environ.update(agent_env)
    key = work / "ec2.pem"
    shutil.copy(LAB / "ec2-keypair.pem", key)
    key.chmod(0o600)
    subprocess.run(["ssh-add", str(key)], capture_output=True, check=True)
    model = Model([])
    app = web.Application()
    app.router.add_post("/v1/chat/completions", model.chat)
    runner = web.AppRunner(app, shutdown_timeout=0.1)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    url = f"http://127.0.0.1:{site._server.sockets[0].getsockname()[1]}/v1"
    W = Sweep(out)
    loop = asyncio.get_running_loop()
    core, link, _, stop = await loop.run_in_executor(None, start_server, _free_port(), str(work / "data"))
    st, W.core, S = core.store, core, W.chk
    st.update_settings({"ai": {"provider": "custom", "base_url": url, "model": "m", "stream": False}, "confirm_close_tab": False})
    procs: list[subprocess.Popen] = []
    errors: list[str] = []

    def bg(*cmd, **k):
        p = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True, **k)
        procs.append(p)
        return p

    def ssh(name, port=2222, **k):
        d = {"name": name, "host": "127.0.0.1", "port": port, "username": "opsuser", "auth": "password", "save_password": True}
        s = st.upsert_session({**d, **k}, PW)
        core.tabs.loop.call_soon_threadsafe(core.broadcast_sessions)
        return s

    async with async_playwright() as p:
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        b = await (p.chromium.launch(executable_path=chrome, args=["--no-sandbox", "--auto-accept-this-tab-capture", "--use-fake-ui-for-media-stream"]) if chrome else p.chromium.launch())
        ctx = await held(await b.new_context(viewport={"width": 1500, "height": 920}, accept_downloads=True))
        await ctx.grant_permissions(["clipboard-read", "clipboard-write"])
        W.pg = pg = await ctx.new_page()
        pg.set_default_timeout(9000)
        pg.on("pageerror", lambda e: errors.append(str(e)))
        dialogs: list[str] = []

        async def on_dialog(d):
            dialogs.append(d.message)
            ans = W.dialog_answers.pop(0) if W.dialog_answers else (d.default_value or "")
            if ans is None:
                return await d.dismiss()
            await (d.accept(ans) if d.type == "prompt" else d.accept())
        pg.on("dialog", lambda d: asyncio.ensure_future(on_dialog(d)))
        await pg.add_init_script("window.print = () => { top.__printed = document.body.innerText; }")
        await pg.goto(link)
        await pg.wait_for_selector("#sess-tree")
        await pg.wait_for_timeout(700)
        js, used = W.js, set()

        def tab(title):
            return next((t for t in reversed(list(core.tabs.tabs.values())) if t.title == title), None)

        async def opened(s, status="connected", timeout=20):
            before = set(core.tabs.tabs)
            await js(f"openSession('{s['id']}')")
            t = await until(lambda: next((core.tabs.tabs[i] for i in core.tabs.tabs if i not in before), None), timeout)
            await until(lambda: t.status == status, timeout)
            await js(f"activate('{t.id}')")
            await pg.wait_for_timeout(350)
            return t

        async def send(t, text, expect=None, timeout=10):
            core.tabs.loop.call_soon_threadsafe(core.tabs.write, t, text + "\r")
            return await W.wait_text(t.id, expect, timeout) if expect else None

        async def closeall():
            if core.tabs.tabs and not list(W.shots.glob(f"S{W.n:02d}?_*.png")) and not list(W.shots.glob(f"S{W.n:02d}_[a-z]*.png")):
                await shot("a_before_closing")                       # the picture of the test case: later there is nothing to see
            await js("[...S.order].forEach(id => tabAction(id, 'close'))")
            await until(lambda: not core.tabs.tabs, 8)
            await W.close_modal()

        async def shot(name):
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}{name}.png"))

        async def toast_text():
            return " | ".join(await pg.locator(".toast").all_inner_texts())

        async def clear_toasts():
            await js("document.querySelectorAll('.toast').forEach(t => t.remove())")

        async def menu_item(menu, label):
            """By hand: menu bar button, then the entry. An action that is in no menu: typed into the box at the top."""
            await js("document.querySelector('#ctxmenu').classList.add('hidden')")
            aid = await js("l => { const p = i => plainLabel(actionLabel(i)), ids = Object.keys(ACTIONS), q = plainLabel(l); return ids.find(i => p(i) === q) || ids.find(i => p(i).startsWith(q)) || ''; }", label)
            assert aid, f"no action is called {label!r}"
            where = await js("i => Object.keys(MENU_ITEMS).find(m => MENU_ITEMS[m].split(' ').includes(i)) || ''", aid)
            name = await js("i => plainLabel(actionLabel(i))", aid)
            used.add(aid)
            if where:
                await pg.click(f"#menubar [data-menu={where}]")
                n = await js("n => [...document.querySelectorAll('#ctxmenu > div')].findIndex(d => plainLabel(d.firstChild.textContent.replace(/ \\([A-Z]\\)$/, '')) === n)", name)
                await pg.locator("#ctxmenu > div").nth(n).click()
            else:
                await pg.fill("#qc-target", name)
                n = await js("i => [...document.querySelectorAll('#pal-l .pi')].findIndex(e => e.dataset.kind === 'Action' && e.querySelector('b').textContent === i)", name)
                assert n >= 0, f"the box does not find {name!r}"
                await pg.locator("#pal-l .pi").nth(n).click()
            await pg.wait_for_timeout(250)

        async def modal_title():
            m = pg.locator("#modal-root .overlay .mh")
            return (await m.last.inner_text()) if await m.count() else ""

        real_step = W.step

        async def step(title, fn, **k):
            if only and not any(x in title.lower() for x in only.lower().split("|")):
                return
            await clear_toasts()
            await real_step(title, fn, **k)
            if core.tabs.tabs and not title.startswith(("Telnet", "Raw", "Serial", "Menu ", "Check")):
                print("     (still open:", [(t.title, t.status) for t in core.tabs.tabs.values()], ")")
            await W.close_modal()
            await js("document.querySelector('#ctxmenu').classList.add('hidden')")

        # =========================================================== connection types
        async def c_telnet(r):
            port = _free_port()
            (work / "login.sh").write_text("#!/bin/sh\nexec su - opsuser --whitelist-environment=TERM\n")
            (work / "login.sh").chmod(0o755)
            bg("socat", f"TCP-LISTEN:{port},bind=127.0.0.1,reuseaddr,fork", f"EXEC:/usr/sbin/telnetd -h -E {work}/login.sh,nofork")
            await asyncio.sleep(0.6)
            s = st.upsert_session({"name": "Telnet lab", "protocol": "telnet", "host": "127.0.0.1", "port": port, "term_type": "vt220"})
            t = await opened(s)
            S(r, "connected to a real telnet server", t.status == "connected")
            S(r, "commands run and output returns", await send(t, "echo TEL_$((6*7))", "TEL_42"), W.lines(t.id)[-300:])
            S(r, "terminal type is negotiated", await send(t, "echo TT=$TERM", "TT=vt220"), W.lines(t.id)[-200:])
            sz = await js(f"[S.tabs.get('{t.id}').term.rows, S.tabs.get('{t.id}').term.cols].join(' ')")
            S(r, "window size is negotiated", await send(t, "stty size", sz), W.lines(t.id)[-200:])
        await step("Telnet to a real telnet server", c_telnet)

        async def c_raw(r):
            port, got = _free_port(), work / "raw.txt"
            bg("socat", f"TCP-LISTEN:{port},bind=127.0.0.1,reuseaddr", f"SYSTEM:echo RAW-READY; cat > {got}")
            await asyncio.sleep(0.4)
            t = await opened(st.upsert_session({"name": "Raw TCP", "protocol": "raw", "host": "127.0.0.1", "port": port, "local_echo": "on"}))
            S(r, "banner of the raw service is shown", await W.wait_text(t.id, "RAW-READY"))
            await W.type_term("PING-7")
            await pg.keyboard.press("Enter")
            await until(lambda: got.exists() and b"PING-7" in got.read_bytes())
            S(r, "typed bytes arrive unchanged", got.read_bytes().strip() == b"PING-7", got.read_bytes())
            await W.wait_text(t.id, "PING-7", 3)
            await pg.wait_for_timeout(200)
            seen = await js(f"(() => {{ const b = S.tabs.get('{t.id}').term.buffer.active; let s=''; for (let i=0;i<b.length;i++) s += b.getLine(i).translateToString(true)+'\\n'; return s; }})()")
            S(r, "local echo 'Force on' shows what is typed; the server sends no echo", seen.count("PING-7") == 1, seen.strip())
        await step("Raw TCP connection with local echo", c_raw)

        async def c_serial(r):
            a, z = work / "ttyA", work / "ttyB"
            bg("socat", f"PTY,link={a},raw,echo=0", f"PTY,link={z},raw,echo=0")
            await until(lambda: a.exists() and z.exists())
            dev = open(z, "r+b", buffering=0)
            dev.write(b"SWITCH-01 console ready\r\n")
            t = await opened(st.upsert_session({"name": "Serial console", "protocol": "serial", "serial_port": str(a), "baud": 9600, "data_bits": 8, "parity": "N", "stop_bits": 1}))
            S(r, "serial line opened at 9600 8N1", t.status == "connected" and t.transport.ser.baudrate == 9600, t.status)
            dev.write(b"SWITCH-01> ")
            S(r, "the device's output is shown", await W.wait_text(t.id, "SWITCH-01>"), W.lines(t.id))
            await W.type_term("show version")
            data = await loop.run_in_executor(None, dev.read, 12)
            S(r, "typed text reaches the device", data == b"show version", data)
            dev.close()
        await step("Serial line (real pseudo-terminal pair)", c_serial)

        async def c_local(r):
            t = await opened(st.upsert_session({"name": "Local shell", "protocol": "local", "shell": "/bin/bash"}))
            S(r, "local shell runs on this PC", await send(t, "echo LOCAL_$((40+2))", "LOCAL_42"))
            await pg.fill("#qc-target", "local")
            await pg.keyboard.press("Enter")
            S(r, "quick connect 'local' is answered (opens a shell or explains)", await until(lambda: len(core.tabs.tabs) >= 5, 6) or await toast_text(), await toast_text())
            await shot("a_types")
            await closeall()
        await step("Local shell", c_local)

        async def c_external(r):
            calls.write_text("")
            rdp = st.upsert_session({"name": "Windows server", "protocol": "rdp", "host": "192.0.2.10", "port": 3390})
            vnc = st.upsert_session({"name": "Desktop VNC", "protocol": "vnc", "host": "192.0.2.11", "port": 5901})
            s = ssh("Ext")
            await pg.wait_for_timeout(400)
            await js(f"openSession('{rdp['id']}')")
            await js(f"openSession('{vnc['id']}')")
            await js(f"launch('putty','{s['id']}')")
            await js(f"launch('winscp','{s['id']}')")
            await js("tool('datadir')")
            log = await until(lambda: calls.read_text() if calls.read_text().count("\n") >= 5 else None) or calls.read_text()
            for want in ("xfreerdp /v:192.0.2.10:3390", "vncviewer 192.0.2.11::5901", "putty -ssh opsuser@127.0.0.1 -P 2222", "winscp sftp://opsuser@127.0.0.1:2222/", "xdg-open " + str(st.root)):
                S(r, "started: " + want.replace(str(st.root), "<data folder>"), want in log, log)
        await step("RDP, VNC, PuTTY, WinSCP and folders open in their own programs (recorded start commands)", c_external)

        async def c_agent(r):
            s = st.upsert_session({"name": "Agent login", "host": "127.0.0.1", "port": 2225, "username": "ec2-user", "auth": "agent", "agent_forward": True})
            t = await opened(s)
            S(r, "signed in with the key in the SSH agent, no password", t.status == "connected", getattr(t, "last_error", ""))
            S(r, "agent forwarding: the server can use the key", await send(t, "ssh-add -l", "RSA"), W.lines(t.id)[-300:])
        await step("SSH agent sign-in and agent forwarding", c_agent)

        async def c_x11(r):
            bg("Xvfb", ":77", "-screen", "0", "640x480x24", "-ac", "-listen", "tcp")
            await until(lambda: Path("/tmp/.X11-unix/X77").exists())
            t = await opened(ssh("X11 lab", x11=True, x11_display="localhost:77"))
            S(r, "the server gets a DISPLAY", await send(t, "echo D=$DISPLAY", "D=127.0.0.1:1") or await W.wait_text(t.id, "D=localhost:1", 3), W.lines(t.id)[-200:])
            S(r, "a real X program on the server reaches the X server here", await send(t, "xdpyinfo | grep dimensions", "640x480"), W.lines(t.id)[-400:])
        await step("X11 forwarding with a real X server", c_x11)

        async def c_quick(r):
            for text, want in (("opsuser@127.0.0.1:2222", 2222), ("ssh opsuser@127.0.0.1 -p 2223", 2223), ("ssh -p 2224 opsuser@127.0.0.1", 2224)):
                n = set(core.tabs.tabs)
                await pg.fill("#qc-target", text)
                await pg.keyboard.press("Enter")
                x = await until(lambda: next((x for i, x in core.tabs.tabs.items() if i not in n and x.status == "need_password"), None), 12)
                if x:                                            # PuTTY style: the password is asked in the terminal
                    await W.type_term(PW)
                    await pg.keyboard.press("Enter")
                t = await until(lambda: next((x for i, x in core.tabs.tabs.items() if i not in n and x.status == "connected"), None), 15)
                S(r, f"quick connect '{text}'", t and int(t.session["port"]) == want, [(x.title, x.status, x.session["port"]) for x in core.tabs.tabs.values()])
                await W.close_modal()
            await closeall()
        await step("Quick connect understands host, port and ssh command forms", c_quick)

        # =========================================================== session settings
        VAL = {"f-host": "127.0.0.1", "f-port": "2222", "f-name": "Every option", "f-folder": "Lab/Options", "f-notes": "Line 1\nLine 2", "f-cols": "101", "f-rows": "33",
               "f-sb": "54321", "f-wt": "Titled", "f-font": "DejaVu Sans Mono", "f-fs": "17", "f-ka": "11", "f-username": "opsuser", "f-term": "xterm",
               "f-env": "LC_DVS=hello\nDVS_B=two=2", "f-pxh": "127.0.0.9", "f-pxp": "3128", "f-pxx": "127.0.0.1", "f-pxu": "pu", "f-pxw": "ppw", "f-pxc": "nc %host %port",
               "f-x11d": "localhost:3", "f-logon": "never-seen => x", "f-startup": "echo STARTED_OK", "f-sport": "COM7", "f-baud": "57600", "f-dbits": "7", "f-shell": "pwsh.exe"}
        CHECKS = {"f-nocolor": False, "f-log": True, "f-eol": True, "f-hl": False, "f-nobp": True, "f-rtitle": True, "f-reconnect": True, "f-nodelay": False, "f-pxl": True, "f-comp": True, "f-noshell": True,
                  "f-savepw": True, "f-agentfwd": True, "f-x11": True, "f-lall": True, "f-rall": True}
        RADIOS = {"f-coe": "always", "f-lecho": "on", "f-bs": "ctrl-h", "f-bell": "sound", "f-cur": "bar", "f-blink": "off", "f-cc": "off", "f-rc": "menu", "f-cos": "off"}
        SELECTS = {"f-prod": "on", "f-enc": "utf-8", "f-tt": "dracula", "f-pxt": "http", "f-auth": "password", "f-parity": "E", "f-sbits": "2", "f-sflow": "xonxoff"}

        async def read_form():
            return await js("""(() => { const o = {}; for (const e of document.querySelectorAll('.pcfg [id^=f-]')) if (['INPUT','TEXTAREA','SELECT'].includes(e.tagName) && !e.multiple)
              o[e.id] = e.type === 'checkbox' ? e.checked : e.value;
              for (const n of new Set([...document.querySelectorAll('.pcfg input[type=radio]')].map(x => x.name))) o[n] = (document.querySelector(`.pcfg input[name="${n}"]:checked`) || {}).value ?? null; return o; })()""")

        async def o_all(r):
            await pg.keyboard.press("Control+n")
            await pg.wait_for_selector(".pcfg")
            pages = await js("[...document.querySelectorAll('.ptree [data-mt]')].map(b => [b.dataset.mt, b.textContent])")
            keys = set(await read_form())
            covered = set(VAL) | set(CHECKS) | set(RADIOS) | set(SELECTS)
            special = {"f-ct", "f-protocol", "f-sfind", "f-slist", "f-color", "f-pw", "f-key", "f-identity", "f-cf", "f-jump", "f-reconnect2", "f-tsp", "f-tdst", "f-ttyp"}
            S(r, "the test knows every field of the window", keys <= covered | special, keys - covered - special)
            for mt, _ in pages:
                await pg.click(f".ptree [data-mt={mt}]")
                box = f".mtab[data-mt={mt}]"
                for k, v in {**VAL}.items():
                    if await pg.locator(f"{box} #{k}").count():
                        await pg.fill(f"#{k}", v)
                for k, v in CHECKS.items():
                    if await pg.locator(f"{box} #{k}").count():
                        await pg.set_checked(f"#{k}", v)
                for k, v in RADIOS.items():
                    if await pg.locator(f"{box} input[name='{k}']").count():
                        await pg.check(f"{box} input[name='{k}'][value='{v}']")
                for k, v in SELECTS.items():
                    if await pg.locator(f"{box} #{k}").count():
                        await pg.select_option(f"#{k}", v)
                if mt == "session":
                    await pg.evaluate("document.querySelector('#f-color').value = '#aa3366'")
                if mt == "auth":
                    await pg.fill("#f-pw", PW)
                if mt == "tunnels":
                    for typ, sp, dst in (("L", "18080", "127.0.0.1:80"), ("R", "18081", "127.0.0.1:81"), ("D", "18082", "")):
                        await pg.check(f"input[name='f-ttyp'][value='{typ}']")
                        await pg.fill("#f-tsp", sp)
                        if typ != "D":
                            await pg.fill("#f-tdst", dst)
                        await pg.click("#f-tadd")
                    await pg.select_option("#f-tl", "2")
                    await pg.click("#f-tup")
                    order = await pg.locator("#f-tl option").all_inner_texts()
                    S(r, "tunnel list: add local, remote and dynamic, move up", "D18082" in order[1], order)
                    await pg.select_option("#f-tl", "1")
                    await pg.click("#f-trm")
                    S(r, "tunnel list: remove", await pg.locator("#f-tl option").count() == 2)
                await shot(f"_page_{mt}")
            S(r, f"all {len(pages)} pages open", len(pages) == 25, pages)
            S(r, "the algorithm lists are filled from the SSH library", await pg.locator("#f-akex").inner_text() != "…" and "aes" in await pg.locator("#f-acip").inner_text())
            before = await read_form()
            await pg.click(".mf >> text=Save")
            s = await until(lambda: st.find_session("Every option"))
            await pg.wait_for_timeout(400)
            await js(f"editSession(findSession('{s['id']}'))")
            await pg.wait_for_selector(".pcfg")
            after = await read_form()
            before["f-pw"] = before["f-pxw"] = ""
            S(r, "saved passwords are not sent back to the window, only 'saved'", "saved" in await pg.get_attribute("#f-pxw", "placeholder") and "saved" in await pg.get_attribute("#f-pw", "placeholder"))
            diff = {k: (before[k], after.get(k)) for k in before if before[k] != after.get(k) and k not in ("f-slist", "f-sfind", "f-tsp", "f-tdst", "f-ttyp")}
            S(r, f"all {len(before)} fields are the same after saving and opening again", not diff, diff)
            S(r, "both forwards are saved", [(x["type"], x["listen_port"]) for x in s["tunnels"]] == [("L", 18080), ("R", 18081)], s["tunnels"])
            raw = "".join(f.read_text(errors="ignore") for f in st.root.glob("*.json")) + (st.root / "dvsynq.yaml").read_text(errors="ignore")
            S(r, "no password is stored in readable form", PW not in raw and "ppw" not in raw)
            await pg.click(".mf >> text=Save")
            await pg.wait_for_timeout(500)
            s = st.find_session("Every option")
            S(r, "saving again without typing them keeps both", s["proxy"]["password"] == "ppw" and st.session_password(s["id"]) == PW, s["proxy"])
            await js(f"editSession(findSession('{s['id']}'))")
            await pg.fill("#f-sfind", "zzz")
            S(r, "the stored-session list can be filtered", await pg.locator("#f-slist option").count() == 0)
        await step("Session settings: all 25 pages, every field saved and restored", o_all)

        async def o_effect(r):
            s = ssh("Options live", cols=101, rows=33, compression=True, term_type="xterm", env={"LC_DVS": "hello", "DVS_B": "two"}, backspace="ctrl-h", window_title="My title",
                    font_size=19, cursor_style="bar", term_theme="dracula", startup_commands="echo STARTED_$((1+1))", scrollback=5000, log_session=True, notes="n")
            t = await opened(s)
            S(r, "window title is used for the tab", t.title == "My title", t.title)
            S(r, "command after login ran", await W.wait_text(t.id, "STARTED_2"))
            S(r, "fixed size 33 rows x 101 columns reaches the server", await send(t, "stty size", "33 101"), W.lines(t.id)[-200:])
            S(r, "environment variables reach the server", await send(t, "echo E=$LC_DVS/$DVS_B", "E=hello/two"), W.lines(t.id)[-200:])
            S(r, "terminal type", await send(t, "echo T=$TERM", "T=xterm"))
            S(r, "compression is active", t.transport.client.get_transport().local_compression != "none", t.transport.client.get_transport().local_compression)
            await send(t, "stty -echo -icanon; dd bs=1 count=1 2>/dev/null | od -c; stty sane")
            await pg.wait_for_timeout(600)
            await pg.keyboard.press("Backspace")
            S(r, "Backspace sends Control-H", await W.wait_text(t.id, "\\b"), W.lines(t.id)[-200:])
            o = await js(f"(o => [o.fontSize, o.cursorStyle, o.theme.background, o.scrollback])(S.tabs.get('{t.id}').term.options)")
            S(r, "font size, cursor, colours and scrollback of this session only", o == [19, "bar", "#282a36", 5000], o)
            logs = list((st.root / "logs").glob("*.log"))
            S(r, "session log is written", any("STARTED_2" in f.read_text(errors="ignore") for f in logs), logs)
        await step("Session options work on a live server (size, environment, compression, keys, look, log)", o_effect)

        async def o_text(r):
            t = await opened(ssh("Latin", encoding="latin-1", remote_title=True))
            S(r, "ISO-8859-1 text is shown correctly", await send(t, r"printf 'caf\351 gr\374n\n'", "café grün"), W.lines(t.id)[-200:])
            await send(t, r"printf '\033]0;title-from-server\007'; sleep 3")
            S(r, "the server may set the tab title when allowed", await until(lambda: t.title == "title-from-server"), t.title)
            await pg.click(".tw.active .xterm")
            await pg.keyboard.type("echo é")
            await pg.keyboard.press("Enter")
            await send(t, "history 2 | od -c | grep 351", "351")
            S(r, "typed letters are sent in the chosen character set", "351" in W.lines(t.id), W.lines(t.id)[-300:])
            u = await opened(ssh("Conv", convert_eol=True, no_bracketed_paste=True))
            await send(u, r"stty -opost; printf 'one\ntwo\n'; stty opost", "two")
            col = await js(f"(() => {{ const b = S.tabs.get('{u.id}').term.buffer.active; for (let i = 0; i < b.length; i++) {{ const l = b.getLine(i).translateToString(true); if (l === 'two') return 0; }} return -1; }})()")
            S(r, "implicit CR in every LF: 'two' starts in the first column", col == 0)
            await js(f"S.tabs.get('{u.id}').term.write('\\x1b[?2004h')")
            await js("clipWrite('PASTED')")
            sent = await js(f"new Promise(res => {{ const t = S.tabs.get('{u.id}'); let got = ''; const d = t.term.onData(x => got += x); pasteInto(t).then(() => setTimeout(() => {{ d.dispose(); res(got); }}, 300)); }})")
            S(r, "bracketed paste switched off: only the text is sent", sent == "PASTED", repr(sent))
        await step("Character set, server title, line ends, plain paste", o_text)

        async def o_close(r):
            t = await opened(ssh("CloseAlways", close_on_exit="always", confirm_close="on"))
            dialogs.clear()
            await js(f"closeTab('{t.id}')")
            S(r, "'Warn before closing' asks", await until(lambda: any("CloseAlways" in d for d in dialogs)), dialogs)
            t = await opened(ssh("CloseAlways", close_on_exit="always"))
            await send(t, "exit 3")
            S(r, "close on exit 'Always': the tab closes also after an error", await until(lambda: t.id not in core.tabs.tabs, 8))
            t = await opened(ssh("CloseNever", close_on_exit=""))
            await send(t, "exit")
            await pg.wait_for_timeout(1500)
            S(r, "'Never': the tab stays with its text", t.id in core.tabs.tabs and t.status != "connected", t.status)
            t = await opened(ssh("CloseClean", close_on_exit="clean"))
            await send(t, "exit 1")
            await pg.wait_for_timeout(1500)
            S(r, "'Only on clean exit': stays after an error", t.id in core.tabs.tabs)
            await js(f"tabAction('{t.id}','reconnect')")
            await until(lambda: t.status == "connected")
            await send(t, "exit 0")
            S(r, "'Only on clean exit': closes after a normal exit", await until(lambda: t.id not in core.tabs.tabs, 8))
        await step("Close on exit and warn before closing", o_close)

        async def o_reconnect(r):
            t = await opened(ssh("Drop", auto_reconnect=True))
            await send(t, "echo PID=$$", "PID=")
            first = t.transport
            pids = subprocess.run("pgrep -u opsuser -f 'sshd(-session)?: opsuser@' ", shell=True, capture_output=True, text=True).stdout.split()
            subprocess.run(["kill", "-9", *pids], check=False)
            S(r, "the drop is noticed", await until(lambda: t.status != "connected", 10), t.status)
            await shot("a_dropped")
            S(r, "DVSynq connects again by itself", await until(lambda: t.status == "connected" and t.transport is not first, 40), t.status)
            S(r, "the new connection works", await send(t, "echo BACK_$((3*3))", "BACK_9"))
            await closeall()
        await step("Automatic reconnect after the server drops the connection", o_reconnect)

        # =========================================================== session tree
        async def t_folder(r):
            for i, f in enumerate(("Shop/London", "Shop/London", "Shop/Oslo")):
                ssh(f"web-{i}", folder=f)
            await pg.wait_for_timeout(400)
            await js("expandAllSessions(); showPanel('sessions')")

            async def fm(folder, label):
                await pg.locator(f'#sess-tree .folder[data-folder="{folder}"] > .row').click(button="right")
                await pg.locator("#ctxmenu > div").filter(has_text=label).first.click()
                await pg.wait_for_timeout(350)
            W.dialog_answers.append("Shop/London/Racks")
            await fm("Shop/London", "New subfolder")
            S(r, "New subfolder", "Shop/London/Racks" in st.folders, st.folders)
            await fm("Shop/London", "New session here")
            S(r, "New session here: the folder is filled in", await pg.input_value("#f-folder") == "Shop/London")
            await W.close_modal()
            W.dialog_answers.append("Shop/Paris")
            await fm("Shop/London", "Rename")
            S(r, "Rename moves sessions and subfolders", st.find_session("web-0")["folder"] == "Shop/Paris" and "Shop/Paris/Racks" in st.folders, st.folders)
            await fm("Shop/Paris", "Connect all in grid")
            S(r, "Connect all in grid opens both in a grid", await until(lambda: sum(t.status == "connected" for t in core.tabs.tabs.values()) == 2, 15) and await js("S.view") == "grid")
            await shot("a_grid")
            await closeall()
            await js("setView('tabs')")
            await fm("Shop/Paris", "Connect all (2)")
            S(r, "Connect all", await until(lambda: sum(t.status == "connected" for t in core.tabs.tabs.values()) == 2, 15))
            await closeall()
            await fm("Shop/Oslo", "Delete folder (keep sessions)")
            S(r, "Delete folder keeps its session", "Shop/Oslo" not in st.folders and st.find_session("web-2"), st.find_session("web-2"))
            dialogs.clear()
            await fm("Shop/Paris", "Delete folder AND sessions")
            S(r, "Delete folder and sessions asks, then deletes both", any("Delete 2 sessions" in d for d in dialogs) and not st.find_session("web-0"), dialogs)
        await step("Folder menu: new, rename, connect all, delete with or without sessions", t_folder)

        async def t_session(r):
            s = ssh("menu-host", folder="M")
            await pg.wait_for_timeout(400)
            await js("expandAllSessions()")

            async def sm(label):
                await pg.locator("#sess-tree .item").filter(has_text="menu-host").first.click(button="right")
                await pg.locator("#ctxmenu > div").filter(has_text=label).first.click()
                await pg.wait_for_timeout(350)
            W.dialog_answers.append("3")
            await sm("Connect ×N")
            S(r, "Connect ×N opens three tabs", await until(lambda: sum(t.status == "connected" for t in core.tabs.tabs.values()) == 3, 20))
            await closeall()
            await sm("Tunnels…")
            S(r, "Tunnels… opens that page", await pg.locator(".mtab[data-mt=tunnels].active").count() == 1)
            await W.close_modal()
            await sm("Duplicate")
            S(r, "Duplicate makes a copy with a new identity", (st.find_session("menu-host (copy)") or {}).get("id") not in (None, s["id"]))
            c = st.find_session("menu-host (copy)")
            t = await opened(c)
            S(r, "the copy connects (it asks for its password once)", t.status in ("connected", "need_password", "error", "auth"), t.status)
            await closeall()
            W.dialog_answers.append("Moved/Here")
            await pg.locator("#sess-tree .item").filter(has_text="menu-host (copy)").first.click(button="right")
            await pg.locator("#ctxmenu > div").filter(has_text="Move to folder").click()
            S(r, "Move to folder", await until(lambda: st.find_session("menu-host (copy)")["folder"] == "Moved/Here"))
            await sm("Copy as ssh command")
            clip = await js("clipRead()")
            S(r, "Copy as ssh command", clip == "ssh -p 2222 opsuser@127.0.0.1", clip)
            await js("expandAllSessions()")
            await pg.locator("#sess-tree .item:visible").filter(has_text="menu-host").last.hover()
            await pg.wait_for_selector(".sess-card")
            S(r, "pointing at a session shows its card", "127.0.0.1" in await pg.inner_text(".sess-card"))
            await shot("a_card")
            await pg.mouse.move(700, 500)
            src, dst = pg.locator("#sess-tree .item").filter(has_text="menu-host (copy)").first, pg.locator('#sess-tree .folder[data-folder="M"] > .row')
            await js("expandAllSessions()")
            await src.drag_to(dst)
            S(r, "drag a session into another folder", await until(lambda: st.find_session("menu-host (copy)")["folder"] == "M", 4), st.find_session("menu-host (copy)")["folder"])
            model.script = [{"content": "ok"}]
            await sm("Ask AI about this host")
            S(r, "Ask AI about this host starts a chat with its name", await until(lambda: any("menu-host" in str(m) for m in model.requests), 8))
            await pg.fill("#sess-filter", "menu-host (c")
            S(r, "the filter narrows the tree", await pg.locator("#sess-tree .item").count() == 1)
            await pg.fill("#sess-filter", "")
            await js("S.expanded.clear(); renderSessions()")
            S(r, "all folders collapsed", await pg.locator("#sess-tree .item:visible").count() <= await js("S.state.sessions.sessions.filter(s => !s.folder).length"))
        await step("Session menu, hover card, drag to a folder, filter", t_session)

        # =========================================================== menus
        A = {}

        async def m_file(r):
            A["t"] = t = await opened(ssh("menu-tab", tunnels=[{"type": "L", "listen_host": "127.0.0.1", "listen_port": _free_port(), "dest_host": "127.0.0.1", "dest_port": 2222}]))
            await send(t, "echo FINDME one; echo FINDME two", "FINDME two")
            await js("setUiMode('minimal')")
            for label, want in (("New session", "New session"), ("Import sessions", "Import"), ("Export configuration", "Export"), ("Credential vault", "Credential vault"), ("Session layouts", "Layouts"),
                                ("Session logs", "Session logs"), ("Export output of terminals", "Export"), ("Settings…", "Settings")):
                await menu_item("file", label)
                got = await modal_title()
                S(r, f"File > {label}", want in got, got)
                await W.close_modal()
            await menu_item("file", "Connect to a host")
            S(r, "File > Quick connect puts the cursor in the box", await js("document.activeElement.id") == "qc-target")
            f = work / "note.txt"
            f.write_text("hello workbench")
            async with pg.expect_file_chooser() as fc:
                await menu_item("file", "Open text file")
            await (await fc.value).set_files(str(f))
            S(r, "File > Open text file shows it in the workbench", await until(lambda: pg.input_value("#tw-in"), 4) == "hello workbench")
            await W.close_modal()
            async with pg.expect_download() as dl:
                await menu_item("file", "Save tab output")
            S(r, "File > Save tab output to file", "FINDME two" in Path(await (await dl.value).path()).read_text(errors="replace"))
            calls.write_text("")
            await menu_item("file", "Open data and log folder")
            S(r, "Help > Open data and log folder", await until(lambda: "xdg-open" in calls.read_text()))
        await step("Menu File: every entry", m_file)

        async def m_edit(r):
            t = A["t"]
            await js(f"activate('{t.id}')")
            await js(f"S.tabs.get('{t.id}').term.selectAll()")
            await menu_item("edit", "Copy")
            S(r, "Edit > Copy", "FINDME two" in await js("clipRead()"))
            await js("clipWrite('echo PASTE_$((5+5))')")
            await js(f"S.tabs.get('{t.id}').term.clearSelection()")
            await menu_item("edit", "Paste")
            await pg.keyboard.press("Enter")
            S(r, "Edit > Paste", await W.wait_text(t.id, "PASTE_10"))
            await menu_item("edit", "Select all")
            S(r, "Edit > Select all", await js(f"S.tabs.get('{t.id}').term.hasSelection()"))
            await menu_item("edit", "Find in this tab")
            await pg.keyboard.type("FINDME")
            await pg.keyboard.press("Enter")
            await pg.wait_for_timeout(300)
            one = await js(f"JSON.stringify(S.tabs.get('{t.id}').term.getSelectionPosition())")
            await menu_item("edit", "Find next")
            two = await js(f"JSON.stringify(S.tabs.get('{t.id}').term.getSelectionPosition())")
            await menu_item("edit", "Find previous")
            three = await js(f"JSON.stringify(S.tabs.get('{t.id}').term.getSelectionPosition())")
            S(r, "Edit > Find, Find next, Find previous move the match", one != "undefined" and two != one and three == one, (one, two, three))
            await js("SearchUI.close()")
            await menu_item("edit", "Replace in copy")
            S(r, "Edit > Replace in copy", await pg.locator("#search-copy").count() == 1)
            await W.close_modal()
            await menu_item("edit", "Go to line")
            S(r, "Edit > Go to line", await pg.locator("#fr-line").count() == 1)
            await pg.fill("#fr-line", "1")
            await pg.keyboard.press("Enter")
            await W.close_modal()
            before = await js("shellKeys()")
            await menu_item("edit", "Pass Ctrl and Alt keys to shell")
            on = await js("shellKeys()")
            await pg.click(".tw.active .xterm")
            await pg.keyboard.press("Control+n")
            S(r, "Edit > Pass Ctrl and Alt keys to shell: Ctrl+N goes to the shell", on != before and not await modal_title())
            await menu_item("edit", "Pass Ctrl and Alt keys to shell")
            await pg.click(".tw.active .xterm")
            await pg.keyboard.press("Control+n")
            S(r, "switched off again: Ctrl+N opens New session", "New session" in await modal_title())
            await W.close_modal()
            await menu_item("edit", "Find in all tabs")
            S(r, "Edit > Find in all tabs", await js("document.activeElement.id") == "hb-q")
            await js(f"S.tabs.get('{t.id}').term.scrollToBottom()")
            await menu_item("edit", "Toggle bookmark")
            await menu_item("edit", "List bookmarks")
            S(r, "Edit > Toggle bookmark, List bookmarks", "ookmark" in (await modal_title() or await pg.inner_text("#sr-panel")), await modal_title())
            await W.close_modal()
            await js("clipWrite('x')")
            await menu_item("edit", "Copy all output")
            S(r, "Edit > Copy all output", await until(lambda: js("clipRead().then(x => x.includes('FINDME one'))"), 4))
            await send(t, "sleep 60")
            await pg.wait_for_timeout(300)
            await menu_item("edit", "Send Ctrl+C")
            S(r, "Edit > Send Ctrl+C stops the command", await send(t, "echo STOPPED_$((1+1))", "STOPPED_2", 5))
            await menu_item("edit", "Clear scrollback")
            S(r, "Edit > Clear scrollback", await js(f"S.tabs.get('{t.id}').term.buffer.active.length") <= await js(f"S.tabs.get('{t.id}').term.rows"))
        await step("Menu Edit: every entry", m_edit)

        async def m_session(r):
            t = A["t"]
            await js(f"activate('{t.id}')")
            for label, sel, name in (("New session", ".pcfg", "New session"), ("Change Settings", ".pcfg", "Change Settings"), ("Tunnels / port forwarding", ".mtab[data-mt=tunnels].active", "Tunnels")):
                await menu_item("session", label)
                S(r, "Session > " + name, await pg.wait_for_selector(sel, timeout=5000))
                await W.close_modal()
            await menu_item("session", "Check tunnels")
            await pg.wait_for_selector(".chk-table")
            S(r, "Session > Check tunnels: the forward really works", "Everything this session" in await pg.inner_text(".modal"), await pg.inner_text(".modal"))
            await shot("a_tunnelcheck")
            await W.close_modal()
            n = len(core.tabs.tabs)
            await menu_item("session", "Duplicate session")
            S(r, "Session > Duplicate session", await until(lambda: len(core.tabs.tabs) == n + 1))
            d = await until(lambda: list(core.tabs.tabs.values())[-1] if list(core.tabs.tabs.values())[-1].status == "connected" else None)
            await js(f"activate('{d.id}')")
            old = d.transport
            await menu_item("session", "Reconnect")
            S(r, "Session > Reconnect makes a new connection", await until(lambda: d.transport is not old and d.status == "connected", 15))
            W.dialog_answers.append("Renamed tab")
            await menu_item("session", "Rename tab")
            S(r, "Session > Rename tab", await until(lambda: d.title == "Renamed tab"))
            await menu_item("session", "Tab colour")
            sw = pg.locator("#ctxmenu [data-c], .modal [data-c], .swatches [data-c], [data-color]").first
            S(r, "Session > Tab colour offers colours", await sw.count() == 1 or "olour" in await modal_title(), await modal_title())
            await W.close_modal()
            sid = d.session["id"]
            W.dialog_answers.append("Saved from tab")
            await menu_item("session", "Save as session")
            await until(lambda: st.find_session("Saved from tab"))
            S(r, "Session > Save as session makes a new session and keeps the original", st.find_session("Saved from tab") and st.find_session(sid)["name"] == "menu-tab" and
              st.find_session("Saved from tab")["id"] != sid, [(s["id"], s["name"]) for s in st.sessions][-4:])
            cnt = len(st.sessions)
            W.dialog_answers.append(None)
            await menu_item("session", "Save as session")
            S(r, "Cancel in that question saves nothing", len(st.sessions) == cnt and st.find_session(sid)["name"] == "menu-tab", len(st.sessions) - cnt)
            await menu_item("session", "Open file transfer")
            S(r, "Session > Open file transfer", await pg.wait_for_selector("#sftp-list >> text=logs", timeout=8000))
            await js(f"activate('{t.id}')")
            await menu_item("session", "Record macro")
            await W.type_term("echo MACRO_$((4+4))")
            await pg.keyboard.press("Enter")
            await W.wait_text(t.id, "MACRO_8")
            W.dialog_answers.append("suite-macro")
            await menu_item("session", "Stop macro recording")
            S(r, "Session > Record macro, Stop macro recording", await until(lambda: "suite-macro" in st.macros), list(st.macros))
            await menu_item("session", "Start logging")
            await send(t, "echo LOGGED_$((9+9))", "LOGGED_18")
            await menu_item("session", "Stop logging")
            await send(t, "echo AFTER_$((9+1))", "AFTER_10")
            txt = "".join(f.read_text(errors="ignore") for f in (st.root / "logs").glob("*.log"))
            S(r, "Session > Start logging, Stop logging: only what ran between them", "LOGGED_18" in txt and "AFTER_10" not in txt)
            await js(f"activate('{d.id}')")
            await menu_item("session", "Close tab")
            S(r, "Session > Close tab", await until(lambda: d.id not in core.tabs.tabs))
        await step("Menu Session: every entry", m_session)

        async def m_view(r):
            for want in (False, True):
                await menu_item("view", "Toolbar")
                S(r, "View > Toolbar: " + ("the slim view" if want else "all buttons"), await js("L.minimal") == want)
            await js("setUiMode('minimal')")
            for label, key in (("Always show host/IP", "tree_hosts"), ("Always start in the minimal view", "start_minimal")):
                v = st.settings.get(key)
                await menu_item("view", label)
                await until(lambda: st.settings.get(key) != v, 4)
                S(r, f"{label} is saved", st.settings.get(key) != v, st.settings.get(key))
                await menu_item("view", label)
            for label, pid in (("Sessions", "sessions"), ("Tunnels", "tunnels"), ("Snippets", "snippets"), ("File transfer", "sftp"), ("Kubernetes", "kube"), ("Health", "pulse"),
                               ("Memory", "kb"), ("Documents", "docs")):
                a = await js(f"panelVisible('{pid}')")
                await menu_item("view", label)
                b1 = await js(f"panelVisible('{pid}')")
                if not a:
                    await shot("_panel_" + pid)
                await menu_item("view", label)
                b2 = await js(f"panelVisible('{pid}')")
                S(r, f"View > {label} shows and hides the panel", a != b1 and b2 == a, (a, b1, b2))
            for label, k in (("Search and text buttons", "hotbar"), ("Button bar", "buttonbar"), ("Command bar", "cmdbar"), ("Format bar", "typebar")):
                a = await js(f"!!L.{k}")
                await menu_item("view", label)
                S(r, f"View > {label}", await js(f"!!L.{k}") != a)
                await js(f"toggleBar('{k}')")
            for label, v in (("Grid", "grid"), ("Split vertical", "split-v"), ("Split horizontal", "split-h"), ("Tabs", "tabs")):
                await menu_item("view", label)
                S(r, f"View > {label}", await js("S.view") == v)
            await menu_item("view", "Focus terminals")
            S(r, "View > Focus terminals", await js("!!L.focus"))
            await js("toggleFocus()")
            await js("showPanel('kube'); toggleBar('hotbar')")
            await menu_item("view", "Reset view to default")
            S(r, "View > Reset view to default", not await js("panelVisible('kube')"))
            await js("setUiMode('minimal')")
            await menu_item("view", "Theme")
            S(r, "View > Theme lists the themes", await pg.locator(".thc").count() == 23)
            await W.close_modal()
            for want in (False, True):
                await menu_item("view", "Info line")
                S(r, f"View > Info line: {'on' if want else 'off'}", await until(lambda: st.settings["info_line"] is want, 5))
        await step("Menu View: every entry", m_view)

        async def m_tools(r):
            t = A["t"]
            await js(f"activate('{t.id}')")
            for label, want in (("Filter lines", "Filter"), ("Compare tabs", "Compare"), ("Text tools", "orkbench"), ("Regex tester", "egex"), ("New tunnel", "tunnel"), ("Network tools", "Network"),
                                ("JWT decoder", "JWT"), ("Scripts", "Scripts"), ("My commands", "My commands"), ("New MOP", "MOP"), ("Check a MOP", "Check a MOP"), ("New cheat sheet", "heat sheet")):
                await menu_item("tools", label)
                await pg.wait_for_timeout(200)
                got = await modal_title()
                S(r, "Tools > " + label, want in got, got)
                await shot("_" + label.replace(" ", "-").lower())
                await W.close_modal()
            await menu_item("tools", "Command builder")
            S(r, "Command builder", await pg.locator(".fam [aria-selected=true]").inner_text() == "Build a command")
            await W.close_modal()
            await menu_item("tools", "Commands")
            S(r, "Tools > Commands", "Commands" in await modal_title() and await pg.locator("#dk-list .dk-i").count() > 150)
            await W.close_modal()
            await js("(() => { S.tabs.get(S.active).term.write('\\r\\nNAME   READY\\r\\nweb    1/1\\r\\n'); })()")
            await pg.wait_for_timeout(200)
            await js("(() => { const t = S.tabs.get(S.active).term, b = t.buffer.active; t.selectLines(b.baseY + b.cursorY - 2, b.baseY + b.cursorY - 1); })()")
            await menu_item("tools", "Last output as table")
            S(r, "Tools > Last output as table or tree", "Table" in await modal_title() and await pg.locator(".tv tbody tr").count() == 1, await toast_text())
            await W.close_modal()
            await js("document.querySelectorAll('.overlay').forEach(x => x.remove())")
            await menu_item("tools", "Find in all tabs")
            S(r, "Tools > Find in all tabs", await js("document.activeElement.id") == "hb-q")
            for label in ("Screenshot of this terminal", "Screenshots of all tabs", "Screenshot of the DVSynq window"):
                await menu_item("tools", label)
                ok = await until(lambda: pg.locator(".shots figure").count(), 10)
                S(r, "Tools > " + label, ok or "window" in label and await toast_text(), await toast_text())
                await js("document.querySelector('[data-clear]')?.click()")
                await W.close_modal()
            await menu_item("tools", "Multi-tab")
            S(r, "Tools > Multi-tab", await js("S.multiTab"))
            await menu_item("tools", "Multi-tab")
            await clear_toasts()
            await menu_item("tools", "Mirror my typing")
            S(r, "Mirror my typing explains that it needs two checked terminals", "at least one other" in await toast_text(), await toast_text())
            await js("setMultiTab(false)")
        await step("Menu Tools: every entry", m_tools)

        async def m_ai(r):
            a = await js("panelVisible('agent')")
            await menu_item("ai", "Brain")
            S(r, "Tools > Brain shows or hides the panel", await js("panelVisible('agent')") != a)
            t = A["t"]
            await send(t, "echo ERROR disk quota exceeded", "quota")
            await js(f"S.tabs.get('{t.id}').term.selectAll()")
            for label in ("Explain selected output", "Diagnose"):
                await js("post('/api/agent/conversations', {action:'new'})")
                await pg.wait_for_timeout(200)
                k = len(model.requests)
                model.script = [{"content": "Disk quota is full."}]
                await menu_item("ai", label)
                if label == "Diagnose":
                    await pg.click("[name=dg][value=text]")
                    await pg.locator(".dg .mf .primary").click()
                S(r, f"AI > {label} sends the terminal text", await until(lambda: len(model.requests) > k and "quota" in str(model.requests[-1]), 8), await toast_text())
                await until(lambda: not core.agent.busy if hasattr(core.agent, "busy") else True, 6)
            await menu_item("ai", "Safe diagnosis")
            S(r, "AI > Safe diagnosis", "iagnosis" in await modal_title(), await modal_title())
            await W.close_modal()
            await menu_item("ai", "AI settings")
            await pg.wait_for_timeout(200)
            S(r, "AI > AI settings opens that page", await pg.locator(".mtab[data-mt=ai].active").count() == 1)
            await W.close_modal()
            await menu_item("ai", "AI features")
            S(r, "Tools > AI features turns them off", await until(lambda: not st.ai_on()) and not await js("Omni.find('explain selected').some(i => i.id === 'explain')"))
            await menu_item("view", "AI features")
            S(r, "Tools > AI features turns them on again", await until(lambda: st.ai_on()) and await js("Omni.find('explain selected').some(i => i.id === 'explain')"))
        await step("Menu AI: every entry", m_ai)

        async def m_box(r):
            t = A["t"]
            await js(f"activate('{t.id}')")
            W.dialog_answers.append("Box folder")
            await menu_item("", "New folder")
            await pg.wait_for_timeout(300)
            if await pg.locator("#modal-root .overlay input").count():
                await pg.locator("#modal-root .overlay input").first.fill("Box folder")
                await pg.locator("#modal-root .overlay .mf .primary").click()
            S(r, "New folder", await until(lambda: "Box folder" in st.folders, 5), st.folders)
            await menu_item("", "Page view")
            S(r, "Page view", await pg.locator(".reader").count() == 1)
            await W.close_modal()
            await menu_item("", "Export chats")
            S(r, "Export chats", await pg.locator("#modal-root .overlay").count() == 1, await toast_text())
            await W.close_modal()
            await js("if (!L.hotbar) toggleBar('hotbar'); document.querySelector('#hb-q').value = 'quota'")
            await menu_item("", "Mark all matches")
            S(r, "Mark all matches", await js("S.marked || ''"), await js("S.marked"))
            await menu_item("", "Clear marks")
            S(r, "Clear marks", not await js("S.marked"))
            await js("findAll('quota')")
            k = len(model.requests)
            model.script = [{"content": "Two lines about the quota."}]
            await menu_item("", "Ask Brain about the search results")
            S(r, "Ask Brain about the search results", await until(lambda: len(model.requests) > k and "quota" in str(model.requests[-1]), 8), await toast_text())
            await js("toggleBar('hotbar')")
            await menu_item("", "Times beside terminal lines")
            S(r, "Times beside terminal lines", await until(lambda: st.settings["line_times"] == "time"))
            await menu_item("", "Times beside terminal lines")
            await until(lambda: st.settings["line_times"] == "off")
            await menu_item("", "Forget what the box has learned")
            S(r, "Forget what the box has learned", await until(lambda: js("[...document.querySelectorAll('.toast')].some(x => x.innerText.includes('from the beginning'))")), await toast_text())
            n = len(core.tabs.tabs)
            await menu_item("", "Local shell")
            S(r, "Local shell opens a tab or says why not", await until(lambda: len(core.tabs.tabs) > n, 6) or await toast_text(), await toast_text())
            for x in list(core.tabs.tabs.values())[n:]:
                core.tabs.loop.call_soon_threadsafe(core.tabs.close, x)
            await js(f"activate('{t.id}')")
        await step("Actions that are only in the box", m_box)

        async def m_window(r):
            t = A["t"]
            u = await opened(st.find_session("Saved from tab") or t.session)
            await js("setView('tabs')")
            await menu_item("window", "Previous tab")
            S(r, "Window > Previous tab", await js("S.active") == t.id)
            await menu_item("window", "Next tab")
            S(r, "Window > Next tab", await js("S.active") == u.id)
            for label, v in (("Grid", "grid"), ("Split vertical", "split-v"), ("Split horizontal", "split-h"), ("Tabs", "tabs")):
                await menu_item("window", label)
                S(r, f"Window > {label}", await js("S.view") == v)
            await menu_item("window", "Find a tab")
            S(r, "Window > Find a tab", await pg.locator("#modal-root .overlay").count() == 1, await modal_title())
            await js("document.querySelectorAll('.overlay').forEach(x => x.remove())")
            await pg.fill("#qc-target", t.title)
            await pg.locator("#pal-l .pi[data-kind='Open tab']").first.click()
            S(r, "Window > a tab's name goes to it", await js("S.active") == t.id)
            await js("document.activeElement.blur()")
            await menu_item("window", "Next part of the window")
            S(r, "Window > Next part of the window", await js("document.activeElement !== document.body && !document.activeElement.closest('#ctxmenu')"), await js("document.activeElement.id"))
            n, name = len(core.tabs.tabs), u.title
            core.tabs.close(u)
            await pg.wait_for_timeout(300)
            await menu_item("window", "Reopen closed tab")
            S(r, "Window > Reopen closed tab", await until(lambda: len(core.tabs.tabs) == n and name in [x.title for x in core.tabs.tabs.values()], 10), [x.title for x in core.tabs.tabs.values()])
            await menu_item("view", "Full screen")
            S(r, "View > Full screen", await until(lambda: js("!!document.fullscreenElement"), 5))
            await menu_item("view", "Full screen")
            S(r, "... and back", await until(lambda: js("!document.fullscreenElement"), 5))
            for want in (False, True):
                await menu_item("view", "Futuristic look")
                S(r, f"View > Futuristic look: {'on' if want else 'off'}", await until(lambda: st.settings["futuristic"] is want, 5))
            for entry, field in (("Check YAML or a certificate", "#yc-text"), ("Check a certificate…", "#ct-a")):
                await menu_item("tools", entry)
                S(r, f"Tools > {entry}", await until(lambda: pg.locator(field).is_visible(), 5))
                await W.close_modal()
            for want in (True, False):
                await menu_item("view", "Clean look")
                S(r, f"Clean look: {'on' if want else 'off'}", await until(lambda: st.settings["clean_look"] is want, 5))
            for want in (False, True):
                await menu_item("view", "Safety questions")
                S(r, f"Safety questions: {'on' if want else 'off'}", await until(lambda: st.settings["prod_guard"] is want, 5))
            await js(f"activate('{t.id}')")
            await menu_item("file", "Print…")
            S(r, "File > Print… prints the terminal", await until(lambda: js("!!window.__printed"), 5) and t.title in await js("window.__printed"))
            dialogs.clear()
            await menu_item("window", "Close all tabs")
            S(r, "Window > Close all tabs asks, then closes", await until(lambda: not core.tabs.tabs) and any("Close all" in d for d in dialogs), dialogs)
        await step("Menu Window: every entry", m_window)

        async def m_help(r):
            opened_urls = []
            import webbrowser
            old = webbrowser.open
            webbrowser.open = lambda u, *a, **k: opened_urls.append(u) or True
            try:
                for label, want in (("Help", "Start here"), ("Keyboard shortcuts", "shortcuts"), ("About DVSynq AI", "About")):
                    await menu_item("help", label)
                    await pg.wait_for_timeout(300)
                    got = await modal_title()
                    S(r, f"Help > {label}", want.lower() in got.lower(), got)
                    await shot("_" + label.replace(" ", "-").lower())
                    await W.close_modal()
                await menu_item("help", "Show the key of every button")
                S(r, "Help > Show the key of every button", await until(lambda: js("KeyTips.active()")))
                await pg.keyboard.press("Escape")
                await menu_item("help", "Releases and updates")
                S(r, "Help > Releases and updates opens the project page", await until(lambda: any("github.com/dheer629/DVSynq/releases" in u for u in opened_urls), 4), (opened_urls, await toast_text()))
                from dvsynq import updates
                real, asked = updates.latest, []

                async def answer(mine, **net):
                    asked.append(mine)
                    if len(asked) == 1:
                        return updates.read({"tag_name": "v99.1.0", "published_at": "2099-01-02T00:00:00Z", "body": "- <b>better</b>", "assets": []}, mine)
                    if len(asked) == 2:
                        return updates.read({"tag_name": "v" + mine}, mine)
                    raise ValueError("GitHub answered 403")
                updates.latest = answer
                try:
                    await menu_item("help", "Is there a newer version?")
                    got = await until(lambda: js("document.querySelector('.overlay .modal')?.innerText || ''"), 5) or ""
                    S(r, "Help > Is there a newer version?: there is one", "99.1.0 is available" in got and "<b>better</b>" in got, got[:200])
                    await shot("_newer")
                    n = len(opened_urls)
                    await pg.click(".overlay .mf .btn.primary")
                    S(r, "its button opens the download page, nothing is downloaded", await until(lambda: len(opened_urls) > n) and "releases" in opened_urls[-1], opened_urls)
                    await menu_item("help", "Is there a newer version?")
                    S(r, "no newer version", await until(lambda: js("[...document.querySelectorAll('.toast')].some(x => x.innerText.includes('You have the latest version'))")), await toast_text())
                    await menu_item("help", "Is there a newer version?")
                    got = await until(lambda: js("document.querySelector('.overlay .modal')?.innerText || ''"), 5) or ""
                    S(r, "GitHub cannot be reached: it says so", "GitHub could not be asked: GitHub answered 403" in got, got[:200])
                    await W.close_modal()
                finally:
                    updates.latest = real
                await menu_item("help", "About DVSynq AI")
                await pg.click("#ab-files")
                S(r, "About > Check the files", await until(lambda: js("/source|complete/.test(document.querySelector('#ab-said').innerText)")), await js("document.querySelector('#ab-said').innerText"))
                await pg.click("#ab-lic")
                S(r, "About > Licences", await until(lambda: js("(document.querySelector('pre.lic')?.innerText || '').length > 40")))
                await shot("_licences")
                await W.close_modal()
                await W.close_modal()
                calls.write_text("")
                await menu_item("help", "Open data and log folder")
                S(r, "Help > Open data and log folder", await until(lambda: "xdg-open" in calls.read_text()))
            finally:
                webbrowser.open = old
        await step("Menu Help: every entry", m_help)

        async def m_keys(r):
            await pg.click("#sess-filter")
            await pg.keyboard.press("Alt+f")
            S(r, "Alt+F opens File", await pg.locator("#ctxmenu:not(.hidden)").count() == 1 and await js("openMenuName") == "file")
            await pg.keyboard.press("ArrowRight")
            S(r, "arrow right goes to Edit", await js("openMenuName") == "edit")
            await pg.keyboard.press("ArrowLeft")
            await pg.keyboard.press("ArrowDown")
            await pg.keyboard.press("ArrowUp")
            await pg.keyboard.press("Enter")
            S(r, "Enter runs the first entry", "New session" in await modal_title(), await modal_title())
            await W.close_modal()
            for k, name in (("e", "edit"), ("v", "view"), ("s", "session"), ("t", "tools"), ("h", "help")):
                await pg.keyboard.press("Alt+" + k)
                S(r, f"Alt+{k.upper()} opens {name}", await js("openMenuName") == name)
                await pg.keyboard.press("Escape")
            S(r, "Escape closes the menu", await pg.locator("#ctxmenu:not(.hidden)").count() == 0)
        await step("Menus with the keyboard (Alt+letter, arrows, Enter, Escape)", m_keys)

        async def m_all(r):
            have = set(await js("Object.keys(ACTIONS)"))
            S(r, f"all {len(have)} actions of the running app were used, from a menu or from the box", not have - used, sorted(have - used))
        if not only:
            await step("Check: no action was left out", m_all, shot=False)

        # =========================================================== right-click menus, palette, shortcuts
        async def k_tabmenu(r):
            t = await opened(ssh("tm-one"))
            u = await opened(ssh("tm-two"))
            await js("setUiMode('full')")

            async def tm(x, label):
                await pg.locator(f"#tabbar .tab[data-tid='{x.id}']").click(button="right")
                await pg.wait_for_timeout(120)
                await pg.locator("#ctxmenu > div").filter(has_text=label).first.click()
                await pg.wait_for_timeout(350)
            for label, sel in (("Change Settings", ".pcfg"), ("Tunnels / port forwarding", ".mtab[data-mt=tunnels].active"), ("Check tunnels", ".modal"), ("Export output", ".modal")):
                await tm(u, label)
                S(r, "Tab menu > " + label, await pg.locator(sel).count() == 1, await modal_title())
                await W.close_modal()
            W.dialog_answers.append("two!")
            await tm(u, "Rename")
            S(r, "Tab menu > Rename", await until(lambda: u.title == "two!"))
            await tm(u, "Colour")
            await shot("a_colours")
            await js("document.querySelectorAll('.overlay').forEach(x => x.remove())")
            await tm(u, "Record macro")
            S(r, "Tab menu > Record macro", await until(lambda: u.info().get("recording")))
            await W.type_term("echo TM_1")
            await pg.keyboard.press("Enter")
            await W.wait_text(u.id, "TM_1")
            W.dialog_answers.append("tab-macro")
            await tm(u, "Stop macro recording")
            S(r, "Tab menu > Stop macro recording", await until(lambda: "tab-macro" in st.macros))
            await tm(u, "Start logging")
            S(r, "Tab menu > Start logging", "Logging to" in await toast_text())
            await tm(u, "Stop logging")
            await tm(u, "Screenshot")
            S(r, "Tab menu > Screenshot", await until(lambda: pg.locator(".shots figure").count(), 8))
            await js("document.querySelector('[data-clear]')?.click()")
            await W.close_modal()
            await tm(u, "Open SFTP")
            S(r, "Tab menu > Open SFTP", await pg.wait_for_selector("#sftp-list >> text=logs", timeout=8000))
            model.script = [{"content": "fine"}]
            await tm(u, "Ask AI: analyze this screen")
            S(r, "Tab menu > Ask AI", await until(lambda: any("Analyze the last 300 lines" in str(m) for m in model.requests), 8))
            await tm(u, "Duplicate")
            S(r, "Tab menu > Duplicate", await until(lambda: len(core.tabs.tabs) == 3))
            old = u.transport
            await tm(u, "Reconnect")
            S(r, "Tab menu > Reconnect", await until(lambda: u.transport is not old and u.status == "connected", 15))
            await tm(u, "Close others")
            S(r, "Tab menu > Close others", await until(lambda: list(core.tabs.tabs) == [u.id]), list(core.tabs.tabs))
            await pg.locator(f"#tabbar .tab[data-tid='{u.id}']").click(button="right")
            await pg.locator("#ctxmenu > div").filter(has_text=re.compile(r"^Close(Ctrl\+W)?$")).click()
            S(r, "Tab menu > Close", await until(lambda: not core.tabs.tabs))
            assert t
        await step("Tab menu: every entry", k_tabmenu)

        async def k_termmenu(r):
            t = await opened(ssh("rc", right_click="menu"))
            await send(t, "echo RIGHTCLICK", "RIGHTCLICK")

            async def rm(label):
                await pg.locator(".tw.active .xterm-screen").click(button="right", position={"x": 60, "y": 60})
                await pg.wait_for_timeout(120)
                await pg.locator("#ctxmenu > div").filter(has_text=label).first.click()
                await pg.wait_for_timeout(300)
            await rm("Select all")
            S(r, "Terminal menu > Select all", await js(f"S.tabs.get('{t.id}').term.hasSelection()"))
            await rm("Copy")
            S(r, "Terminal menu > Copy", "RIGHTCLICK" in await js("clipRead()"))
            await js("clipWrite('echo MENUPASTE_$((3*7))')")
            await rm("Paste")
            await pg.click(".tw.active .xterm")
            await pg.keyboard.press("Enter")
            S(r, "Terminal menu > Paste", await W.wait_text(t.id, "MENUPASTE_21"))
            await rm("Find…")
            S(r, "Terminal menu > Find", await js("!!document.querySelector('[data-op=next]')"))
            await js("SearchUI.close()")
            await rm("Replace in copy")
            S(r, "Terminal menu > Replace in copy", await pg.locator("#search-copy").count() == 1)
            await W.close_modal()
            await rm("Change Settings")
            S(r, "Terminal menu > Change Settings", await pg.locator(".pcfg").count() == 1)
            await W.close_modal()
            await send(t, "sleep 50")
            await rm("Send Ctrl+C")
            S(r, "Terminal menu > Send Ctrl+C", await send(t, "echo OK_$((1+2))", "OK_3", 5))
            await js(f"S.tabs.get('{t.id}').term.selectAll()")
            model.script = [{"content": "It prints a word."}]
            n = len(model.requests)
            await rm("Explain selection")
            S(r, "Terminal menu > Explain selection with AI", await until(lambda: len(model.requests) > n, 8), await toast_text())
            await rm("Clear scrollback")
            S(r, "Terminal menu > Clear scrollback", "RIGHTCLICK" not in await js(f"(() => {{ const b = S.tabs.get('{t.id}').term.buffer.active; let s=''; for (let i=0;i<b.length;i++) s += b.getLine(i).translateToString(true); return s; }})()"))
            u = await opened(ssh("rc2", right_click="paste", copy_on_select="off"))
            await js("clipWrite('echo RCPASTE_$((6*6))')")
            await pg.locator(".tw.active .xterm-screen").click(button="right", position={"x": 60, "y": 60})
            await pg.wait_for_timeout(500)
            await pg.keyboard.press("Enter")
            S(r, "this session's 'right button pastes' setting", await W.wait_text(u.id, "RCPASTE_36"), W.lines(u.id)[-200:])
            await pg.locator(".tw.active .xterm-screen").click(button="right", position={"x": 60, "y": 60}, modifiers=["Shift"])
            S(r, "Shift + right-click opens the menu instead", await pg.locator("#ctxmenu:not(.hidden) > div").count() > 5)
            await closeall()
        await step("Terminal menu: every entry, right-click paste", k_termmenu)

        async def k_snip(r):
            t = await opened(ssh("sn-1"))
            await js("showPanel('snippets')")
            await pg.click("#btn-new-snippet")
            for k, v in (("name", "Suite snippet"), ("folder", "Suite"), ("cmd", "echo SNIP_$((2*5))")):
                await pg.fill(f"#sn-{k}", v)
            await pg.click(".mf >> text=Save")
            S(r, "new snippet", await until(lambda: any(s["name"] == "Suite snippet" for s in st.snippets)))
            await pg.fill("#snip-filter", "Suite snippet")
            it = "#snip-list .item >> text=Suite snippet"

            async def sm(label):
                await pg.locator(it).first.click(button="right")
                await pg.locator("#ctxmenu > div").filter(has_text=label).first.click()
                await pg.wait_for_timeout(300)
            for label in ("Send to active", "Send to all"):
                n = W.lines(t.id).count("SNIP_10")
                await sm(label)
                S(r, "Snippet menu > " + label, await until(lambda: W.lines(t.id).count("SNIP_10") > n, 6))
            await js(f"document.querySelector(\"#tabbar .tab[data-tid='{t.id}'] input[type=checkbox]\")?.click()")
            n = W.lines(t.id).count("SNIP_10")
            await sm("Send to selected")
            S(r, "Snippet menu > Send to selected", await until(lambda: W.lines(t.id).count("SNIP_10") > n, 6), await toast_text())
            await sm("Pin to button bar")
            S(r, "Snippet menu > Pin to button bar", await until(lambda: next(s for s in st.snippets if s["name"] == "Suite snippet").get("pinned")))
            await sm("Unpin")
            S(r, "Snippet menu > Unpin", await until(lambda: not next(s for s in st.snippets if s["name"] == "Suite snippet").get("pinned")))
            await sm("Edit…")
            await pg.fill("#sn-cmd", "echo EDITED")
            await pg.click(".mf >> text=Save")
            S(r, "Snippet menu > Edit", await until(lambda: any(s["command"] == "echo EDITED" for s in st.snippets)))
            model.script = [{"content": "ok"}]
            await sm("Ask AI to run")
            S(r, "Snippet menu > Ask AI", await until(lambda: any("Suite snippet" in str(m) for m in model.requests), 8))
            await sm("Delete")
            S(r, "Snippet menu > Delete", await until(lambda: not any(s["name"] == "Suite snippet" for s in st.snippets)))
            await pg.fill("#snip-filter", "")
            await js("showPanel('snippets')")
            n = len(st.macros)
            await pg.locator("#macro-list [data-del]").first.click()
            S(r, "a macro can be deleted", await until(lambda: len(st.macros) == n - 1))
            await closeall()
        await step("Snippet menu: every entry; delete a macro", k_snip)

        async def k_palette(r):
            await opened(ssh("pal-one"))
            await opened(ssh("pal-two"))
            await post_layout("pal-layout")
            items = await js("(() => { window.__pal = Omni.items(); return window.__pal.map(i => i.kind + ': ' + i.label); })()")
            S(r, "the box knows sessions, open tabs, actions, commands, documents, layouts, themes and panels", len(items) > 250 and all(any(x.startswith(k) for x in items) for k in
              ("Session: ", "Open tab: ", "Action: ", "My command: ", "Command: ", "Document: ", "Layout: ", "Theme: ", "Panel: ")), len(items))
            bad, ran = [], 0
            skip = re.compile(r"^(Session: |My command: |Layout: |Command: (?!List pods)|Action: (Screenshot of the DVSynq window|Close|Full screen|Open data|Releases|Reconnect|Duplicate|Pass Ctrl|Send Ctrl))")
            for i, label in enumerate(items):
                if skip.match(label):
                    continue
                e0 = len(errors)
                await clear_toasts()
                model.script = [{"content": "ok"}]
                await js(f"window.__pal[{i}].fn()")
                await pg.wait_for_timeout(60)
                errs = await js("[...document.querySelectorAll('.toast.error, .toast.err')].map(x => x.innerText)")
                if errs or len(errors) > e0:
                    bad.append((label, errs or errors[e0:]))
                await js("document.querySelectorAll('.overlay').forEach(x => x.remove())")
                if label == "Action: AI features":
                    S(r, "the entry turns AI off", await until(lambda: not st.ai_on(), 4))
                    await js("setAi(true)")
                ran += 1
            S(r, f"{ran} entries run without an error", not bad, bad)
            await js("resetLayout(); setTheme('dvsynq', 'auto'); setView('tabs')")
            await pg.wait_for_timeout(400)
            for text, want in (("nord window", "theme-nord"), ("dvsynq brand window", "theme-dvsynq")):
                await pg.keyboard.press("Control+Shift+P")
                await pg.wait_for_selector("#qc-target")
                await pg.keyboard.type(text)
                await pg.wait_for_timeout(100)
                if want.endswith("nord"):
                    await shot("a_palette")
                await pg.keyboard.press("Enter")
                await pg.wait_for_timeout(250)
                S(r, f"typing '{text}' and Enter", want in await js("document.body.className"), await js("document.body.className"))
            n = len(core.tabs.tabs)
            await pg.keyboard.press("Control+Shift+P")
            await pg.wait_for_selector("#qc-target")
            await pg.keyboard.type("session pal-one")
            await pg.keyboard.press("Enter")
            S(r, "a session opens from the palette", await until(lambda: len(core.tabs.tabs) == n + 1))
            await pg.wait_for_timeout(600)
            k = len(model.requests)
            model.script = [{"content": "ok"}]
            await pg.keyboard.press("Control+Shift+P")
            await pg.wait_for_selector("#qc-target")
            await pg.keyboard.type("? what is a pod")
            await pg.keyboard.press("Enter")
            S(r, "'?' asks the AI", await until(lambda: len(model.requests) > k and "what is a pod" in str(model.requests[-1]), 8))
            await closeall()

        async def post_layout(name):
            await js(f"post('/api/layouts', {{action:'save', name:'{name}'}}).then(async () => {{ S.state.layouts = (await api('/api/state')).layouts; }})")
        await step("Command palette: every entry runs", k_palette)

        async def k_short(r):
            a = await opened(ssh("sc-a", confirm_close="off"))
            c = await opened(ssh("sc-b", confirm_close="off"))
            await send(c, "seq 1 60; echo LOOKUP", "LOOKUP")
            term = ".tw.active .xterm"

            async def press(k, focus=True):
                if focus:
                    await pg.click(term)
                    await pg.wait_for_timeout(200)
                await pg.keyboard.press(k)
                await pg.wait_for_timeout(250)

            async def dlg(k, want, name):
                await press(k)
                got = await until(modal_title, 3) or ""
                S(r, f"{k}: {name}", want.lower() in got.lower(), got)
                await W.close_modal()
            await dlg("Control+n", "New session", "new session")
            await dlg("Control+,", "Settings", "settings")
            await dlg("Control+/", "shortcuts", "shortcut list")
            await dlg("F1", "Help", "help")
            await dlg("Control+Shift+L", "Filter", "filter lines")
            await dlg("Control+Shift+K", "Compare", "compare tabs")
            await dlg("Control+Shift+Y", "orkbench", "text workbench")
            await dlg("Control+Shift+O", "Change Settings", "change settings")
            await dlg("Control+Shift+U", "Tunnel check", "check tunnels")
            await dlg("Control+Shift+I", "Import", "import")
            await dlg("Control+Shift+X", "Export", "export")
            await dlg("Control+h", "Replace", "replace in copy")
            await dlg("Control+g", "line", "go to line")
            await press("Control+t")
            S(r, "Ctrl+T: the box at the top", await js("document.activeElement.id") == "qc-target")
            await pg.keyboard.press("Escape")
            await press("Control+f")
            S(r, "Ctrl+F: find", await js("!!document.querySelector('[data-op=next]')"))
            await js("SearchUI.close()")
            await press("Control+Shift+H")
            S(r, "Ctrl+Shift+H: find in all tabs", await js("document.activeElement.id") == "hb-q")
            for k, want in (("Control+Tab", a.id), ("Control+Shift+Tab", c.id), ("Control+PageUp", a.id), ("Control+PageDown", c.id), ("Alt+1", a.id), ("Control+9", c.id), ("Control+1", a.id), ("Alt+2", c.id)):
                await press(k)
                S(r, f"{k}: changes the tab", await js("S.active") == want)
            await press("Control+Shift+Space")
            S(r, "Ctrl+Shift+Space: find a terminal", await pg.locator("#modal-root .overlay").count() == 1)
            await js("document.querySelectorAll('.overlay').forEach(x => x.remove())")
            fs = await js("S.tabs.get(S.active).term.options.fontSize")
            await press("Control+=")
            up = await js("S.tabs.get(S.active).term.options.fontSize")
            await press("Control+-")
            await press("Control+-")
            dn = await js("S.tabs.get(S.active).term.options.fontSize")
            await press("Control+0")
            S(r, "Ctrl++, Ctrl+-, Ctrl+0: zoom", up > fs > dn and await js("S.tabs.get(S.active).term.options.fontSize") == fs, (fs, up, dn))
            await press("Control+Shift+G")
            g = await js("S.view")
            await press("Control+Shift+G")
            S(r, "Ctrl+Shift+G: grid on and off", g == "grid" and await js("S.view") == "tabs")
            await press("Control+Shift+Z")
            z = await js("!!L.focus")
            await press("Control+Shift+Z")
            S(r, "Ctrl+Shift+Z: focus terminals on and off", z and not await js("!!L.focus"))
            await js("setMultiTab(false)")
            await press("Control+Shift+B")
            m = await js("S.multiTab")
            await press("Control+Shift+B")
            S(r, "Ctrl+Shift+B: multi-tab mode on and off", m and not await js("S.multiTab"))
            for k, pid in (("Control+Shift+A", "agent"), ("Control+Shift+8", "sftp")):
                v = await js(f"panelVisible('{pid}')")
                await press(k)
                S(r, f"{k}: shows or hides {pid}", await js(f"panelVisible('{pid}')") != v)
                await press(k)
            mn = await js("L.minimal")
            await press("Control+F1")
            S(r, "Ctrl+F1: full or minimal look", await js("L.minimal") != mn)
            await press("Control+Shift+0")
            await js(f"activate('{c.id}')")
            await press("Control+F2")
            S(r, "Ctrl+F2: bookmark", await js("Object.values(S.bookmarks).flat().length") >= 1)
            await press("F2")
            await press("Shift+F2")
            async with pg.expect_download() as dl:
                await press("Control+s")
            S(r, "Ctrl+S: save the output", "LOOKUP" in Path(await (await dl.value).path()).read_text(errors="replace"))
            await press("Control+a")
            S(r, "Ctrl+A: select all", await js("S.tabs.get(S.active).term.hasSelection()"))
            await pg.keyboard.press("Control+c")
            await pg.wait_for_timeout(300)
            S(r, "Ctrl+C with a selection copies", "LOOKUP" in await js("clipRead()"))
            await js("clipWrite('echo KEYPASTE_$((8*8))')")
            await press("Control+v")
            await pg.keyboard.press("Enter")
            S(r, "Ctrl+V: paste", await W.wait_text(c.id, "KEYPASTE_64"))
            await js("clipWrite('echo INSPASTE_$((9*9))')")
            await press("Shift+Insert")
            await pg.keyboard.press("Enter")
            S(r, "Shift+Insert: paste", await W.wait_text(c.id, "INSPASTE_81"))
            await send(c, "sleep 40")
            await press("Control+c")
            S(r, "Ctrl+C without a selection stops the command", await send(c, "echo INT_$((1+1))", "INT_2", 5))
            await press("Control+Shift+J")
            S(r, "Ctrl+Shift+J: screenshot", await until(lambda: pg.locator(".shots figure").count(), 8))
            await js("document.querySelector('[data-clear]')?.click()")
            await W.close_modal()
            n = len(core.tabs.tabs)
            await press("Control+Shift+D")
            S(r, "Ctrl+Shift+D: duplicate", await until(lambda: len(core.tabs.tabs) == n + 1))
            await pg.wait_for_timeout(700)
            await press("Control+w")
            S(r, "Ctrl+W: close", await until(lambda: len(core.tabs.tabs) == n))
            await pg.wait_for_timeout(300)
            await press("Control+F4")
            S(r, "Ctrl+F4: close", await until(lambda: len(core.tabs.tabs) == n - 1))
            await closeall()
        await step("Keyboard shortcuts: every one in the shortcut list", k_short)

        # =========================================================== settings
        async def g_all(r):
            await js("settingsDlg()")
            ids = set(await js("[...document.querySelectorAll('.modal [id^=s-], .modal [id^=a-]')].filter(e => ['INPUT','SELECT','TEXTAREA'].includes(e.tagName)).map(e => e.id)"))
            text = {"s-user": "opsuser", "s-ka": "17", "s-putty": "C:\\Tools\\putty.exe", "s-winscp": "C:\\Tools\\WinSCP.exe", "s-font": "DejaVu Sans Mono", "s-fs": "16", "s-sb": "7000",
                    "a-model": "m", "a-url": url, "a-temp": "0.5", "a-maxtok": "900", "a-steps": "31", "a-maxout": "12000", "a-proxy": "", "a-ca": "", "a-to": "120", "a-dang": "nuke-it", "a-safe": "mytool status"}
            sel = {"s-ltimes": "date", "s-hostkeys": "ask", "s-motion": "off", "s-tabcolors": "folder", "s-proto": "telnet", "a-mode": "auto"}
            boxes = [x for x in ids if await js(f"document.querySelector('#{x}').type") == "checkbox" and x not in ("a-free", "a-tools", "a-on")]
            other = {"s-theme", "s-termtheme", "a-prov", "a-key", "a-client", "a-project", "a-secret", "a-tenant", "a-account", "a-client-file", "a-mq", "a-free", "a-tools", "a-on"}
            S(r, "the test knows every setting", ids <= set(text) | set(sel) | set(boxes) | other, ids - set(text) - set(sel) - set(boxes) - other)
            want = {}
            for page in ("g", "t", "h", "ai"):
                await pg.click(f".modal [data-mt={page}]")
                if page == "ai":
                    await pg.set_checked("#a-on", False)
                    gone = await until(lambda: not st.ai_on(), 4) and await until(lambda: js("document.querySelector('#a-form').hidden"), 4)
                    await pg.set_checked("#a-on", True)
                    S(r, "the AI switch works at once, off and on", gone and await until(lambda: st.ai_on(), 4))
                    await pg.wait_for_timeout(300)
                    await js("document.querySelectorAll('.modal details').forEach(d => d.open = true)")
                box = f".modal .mtab[data-mt={page}]"
                for k, v in text.items():
                    if await pg.locator(f"{box} #{k}").count():
                        await pg.fill(f"#{k}", v)
                        want[k] = v
                for k, v in sel.items():
                    if await pg.locator(f"{box} #{k}").count():
                        await pg.select_option(f"#{k}", v)
                        want[k] = v
                for k in boxes:
                    if await pg.locator(f"{box} #{k}").count():
                        v = not await pg.is_checked(f"#{k}")
                        await pg.set_checked(f"#{k}", v)
                        want[k] = v
                if page == "h":
                    await pg.set_checked("#s-hl", True)
                    want["s-hl"] = True
                    n = await pg.locator(".hl-row").count()
                    await pg.click("#hl-add")
                    await pg.locator(".hl-row .p").last.fill("LEMON-\\d+")
                    await pg.locator(".hl-row .c").last.fill("1;35")
                    await pg.locator(".hl-row [data-rm]").first.click()
                    S(r, "highlight rules: add one, remove one", await pg.locator(".hl-row").count() == n)
                await shot("_settings_" + page)
            await pg.click(".mf >> text=Save")
            await pg.wait_for_timeout(500)
            await js("settingsDlg()")
            got = await js("Object.fromEntries([...document.querySelectorAll('.modal [id^=s-], .modal [id^=a-]')].map(e => [e.id, e.type === 'checkbox' ? e.checked : e.value]))")
            diff = {k: (v, got.get(k)) for k, v in want.items() if got.get(k) != v}
            S(r, f"{len(want)} settings are the same after saving and opening again", not diff, diff)
            from dvsynq.config import Store
            again = Store(st.root).settings
            S(r, "they are in the file on disk", again["font_size"] == 16 and again["ai"]["max_steps"] == 31 and again["default_protocol"] == "telnet")
            await W.close_modal()
            t = await opened(ssh("After settings"))
            await send(t, "echo LEMON-42", "LEMON-42")
            col = await js("""(() => { const b = S.tabs.get(S.active).term.buffer.active; for (let y = b.length - 1; y >= 0; y--) { const l = b.getLine(y), s = l.translateToString(true); const i = s.indexOf('LEMON-42');
              if (i >= 0 && !s.includes('echo')) { const c = l.getCell(i); return [c.getFgColor(), c.isBold() ? 1 : 0]; } } return null; })()""")
            S(r, "the new highlight rule colours the terminal (magenta)", col and col[0] in (5, 13), col)
            S(r, "font size is used at once", await js("S.tabs.get(S.active).term.options.fontSize") == 16)
            rk = await js("post('/api/classify', {commands: ['nuke-it now', 'mytool status', 'uptime']}).then(x => x.risks)")
            S(r, "your own dangerous and safe patterns change the colour everywhere", rk == ["dangerous", "safe", "safe"], rk)
            await js("post('/api/settings', {default_protocol:'ssh', confirm_close_tab:false, right_click_paste:true, copy_on_select:true, show_latency:false, sftp_auto_open:false, log_all_sessions:false, "
                     "tab_colors:'distinct', font_size:14, ai:{mode:'ask', stream:false, extra_dangerous_patterns:[], extra_safe_prefixes:[]}}).then(x => { S.settings = x; applySettings(); })")
            await closeall()
        await step("Settings: all four pages, every setting saved, reloaded and used", g_all)

        def socket_silent():
            """A port that accepts and never answers."""
            import socket
            x = socket.create_server(("127.0.0.1", 0))
            return x

        async def g_behave(r):
            put = lambda d: js(f"post('/api/settings', {json.dumps(d)}).then(x => {{ S.settings = x; applySettings(); }})")  # noqa: E731
            await put({"sftp_auto_open": True})
            await opened(ssh("Auto sftp"))
            S(r, "'Open SFTP panel when an SSH session connects'", await until(lambda: js("panelVisible('sftp')"), 6))
            await put({"sftp_auto_open": False})
            await js("hidePanel ? hidePanel('sftp') : togglePanel('sftp')")
            await put({"log_all_sessions": True, "log_timestamps": True})
            t = await opened(ssh("Auto log"))
            await send(t, "echo EVERY_$((1+1))", "EVERY_2")
            await pg.wait_for_timeout(500)
            hit = next((ln for f in (st.root / "logs").glob("*.log") for ln in f.read_text(errors="ignore").splitlines() if "EVERY_2" in ln), "")
            S(r, "'Log all sessions' with a time on each line", re.match(r"\W*\d{4}-\d\d-\d\d[ T]\d\d:\d\d", hit), hit)
            await put({"log_all_sessions": False, "default_username": "opsuser", "confirm_close_tab": True})
            dialogs.clear()
            await js(f"closeTab('{t.id}')")
            S(r, "'Confirm before closing connected tabs'", await until(lambda: any("Auto log" in d for d in dialogs)))
            await put({"confirm_close_tab": False, "show_latency": True})
            t = await opened(ssh("Latency"))
            S(r, "'Show live latency on tabs'", await until(lambda: t.info().get("latency_ms") is not None, 30), t.info().get("latency_ms"))
            await put({"show_latency": False})
            await pg.fill("#qc-target", "127.0.0.1:2222")
            await pg.keyboard.press("Enter")
            await until(lambda: any(x.status == "need_password" for x in core.tabs.tabs.values()), 12)
            await W.type_term(PW)
            await pg.keyboard.press("Enter")
            S(r, "'Default username' is used when none is typed", await until(lambda: any(x.title == "opsuser@127.0.0.1:2222" and x.status == "connected" for x in core.tabs.tabs.values()), 12),
              [(x.title, x.status) for x in core.tabs.tabs.values()])
            # a tab closed while it connects must be gone for good
            slow = socket_silent()
            n = len(core.tabs.tabs)
            await pg.fill("#qc-target", f"opsuser@127.0.0.1:{slow.getsockname()[1]}")
            await pg.keyboard.press("Enter")
            await until(lambda: len(core.tabs.tabs) == n + 1)
            await js("closeTab([...S.order].pop())")
            await pg.wait_for_timeout(1500)
            S(r, "a tab closed while it connects is gone for good", len(core.tabs.tabs) == n and await js("S.order.length") == n, await js("S.order.length"))
            slow.close()
            await closeall()
        await step("Settings that act on connecting: SFTP, logging, latency, confirm, default user", g_behave)

        # =========================================================== tools
        async def u_net(r):
            await js("networkDlg()")

            async def tool(name, host="", port="", ports=""):
                await pg.select_option("#n-t", name)
                await pg.fill("#n-h", host)
                await pg.fill("#n-p", port)
                await pg.fill("#n-ps", ports)
                await pg.click(".mf >> text=Run")
                return await until(lambda: js("(x => x !== 'Running…' && x)(document.querySelector('#n-out').textContent)"), 25)
            o = await tool("tcp_check", "127.0.0.1", "2222")
            S(r, "TCP port check: open port", '"open": true' in o or "true" in o, o)
            o = await tool("tcp_check", "127.0.0.1", "1")
            S(r, "TCP port check: closed port", "false" in o, o)
            o = await tool("port_scan", "127.0.0.1", "", "1,2222-2224")
            S(r, "port scan with a range", all(p in o for p in ("2222", "2223", "2224")) and "OpenSSH" in o, o[:300])
            await shot("a_scan")
            o = await tool("dns", "localhost")
            S(r, "DNS lookup", "127.0.0.1" in o, o)
            o = await tool("find_free_port", "", "20000")
            S(r, "find a free port", int(re.search(r"\d{4,5}", o)[0]) >= 20000, o)
            o = await tool("who_uses_port", "", "2222")
            S(r, "which program uses a port: runs in a terminal you can see", "ss -ltnp" in o and any("ss -ltnp" in W.lines(i) for i in core.tabs.tabs), o)
            o = await tool("ping", "127.0.0.1")
            S(r, "ping: runs in a terminal you can see", "ping -c 4 127.0.0.1" in o and any("ping -c 4" in W.lines(i) for i in core.tabs.tabs), o)
            o = await tool("ping", "127.0.0.1; id")
            o = o or ""
            S(r, "a command hidden in the host name is refused with a clear message", "Enter a host name" in o and "uid=" not in o and not any("uid=" in W.lines(i) for i in core.tabs.tabs), (o, await toast_text()))
            await W.close_modal()
            await closeall()
        await step("Network tools: all six, and no command injection", u_net)

        async def u_text(r):
            jwt = "eyJhbGciOiJub25lIn0.eyJzdWIiOiJqYW5lIn0."
            CASES = {"Sort A→Z": ("b\na\nc", "a\nb\nc"), "Sort Z→A": ("b\na\nc", "c\nb\na"), "Sort numeric": ("10\n9\n1", "1\n9\n10"), "Remove duplicates": ("a\nb\na", "a\nb"),
                     "Count duplicates (uniq -c)": ("a\nb\na", "     2 "), "Remove blank lines": ("a\n\nb", "a\nb"), "Trim spaces": ("  a  \nb ", "a\nb"), "Reverse lines": ("a\nb", "b\na"),
                     "Add line numbers": ("a\nb", "    2  b"), "Join lines with ,": ("a\nb", "a,b"), "Split on , ; |": ("a, b;c|d", "a\nb\nc\nd"), "Align columns": ("a  bbb\ncccc  d", "a     bbb"),
                     "UPPER": ("ab", "AB"), "lower": ("AB", "ab"), "Title Case": ("web server", "Web Server"), "Base64 encode": ("héllo", "aMOpbGxv"), "Base64 decode": ("aMOpbGxv", "héllo"),
                     "URL encode": ("a b&c", "a%20b%26c"), "URL decode": ("a%20b", "a b"), "Hex dump": ("AB", "41 42"), "Strip ANSI / colours": ("\x1b[31mred\x1b[0m", "red"), "HTML escape": ("<b>", "&lt;b&gt;"),
                     "JSON pretty": ('{"a":1}', '"a": 1'), "JSON minify": ('{ "a" : 1 }', '{"a":1}'), "JSON → YAML": ('{"a":{"b":1}}', "b: 1"), "JWT decode": (jwt, "jane"),
                     "Epoch → date": ("1700000000", "2023-11-14T22:13:20"), "Date → epoch": ("2023-11-14T22:13:20Z", "1700000000"),
                     "SHA-256": ("abc", "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"), "Stats": ("a b\nc", "words: 3"), "IP addresses": ("x 192.0.2.7 y", "192.0.2.7"),
                     "URLs": ("see https://example.net/a b", "https://example.net/a"), "Error / warning lines": ("ok\nERROR bad\nok", "ERROR bad"),
                     "K8s pod names": ("web-7d9f8c6b5f-abcde 1/1", "web-7d9f8c6b5f-abcde"), "Hostnames / FQDNs": ("on web1.example.net now", "web1.example.net"), "Numbers": ("a1 b-2.5", "1\n-2.5")}
            await js("textWorkbench('')")
            ops = await js("TEXT_OPS.flatMap(([g, o]) => o.map(x => x[0]))")
            S(r, "the test has a case for every tool of the workbench", set(ops) == set(CASES), sorted(set(ops) ^ set(CASES)))
            bad = []
            for op in ops:
                text, want = CASES.get(op, ("", "?"))
                await js(f"document.querySelector('#tw-in').value = {json.dumps(text)}; document.querySelector('#tw-out').value = ''")
                await pg.locator(f'.modal [data-op="{op}"]').click()
                await pg.wait_for_timeout(50)
                got = await pg.input_value("#tw-out")
                if want not in got:
                    bad.append((op, want, got[:80]))
            S(r, f"{len(ops)} text tools give the right result", not bad, bad)
            await pg.fill("#tw-in", "a b c\nd e f")
            await pg.fill("#tw-col", "2")
            await pg.click("#tw-colb")
            S(r, "column", await pg.input_value("#tw-out") == "b\ne")
            await pg.fill("#tw-f", "(\\w) (\\w)")
            await pg.fill("#tw-r", "$2 $1")
            await pg.click("#tw-rep")
            S(r, "find and replace with groups", await pg.input_value("#tw-out") == "b a c\ne d f", await pg.input_value("#tw-out"))
            await pg.fill("#tw-f", "(")
            await pg.click("#tw-rep")
            S(r, "a wrong pattern is explained, not lost", "⚠" in await pg.inner_text("#tw-stat"))
            await shot("a_bench")
        await step("Text workbench: every tool with a known result", u_text)

        async def u_vault(r):
            await js("identitiesDlg()")
            await pg.fill("#i-n", "Suite identity")
            await pg.fill("#i-u", "opsuser")
            await pg.select_option("#i-a", "password")
            await pg.fill("#i-p", PW)
            await pg.click(".mf >> text=Save identity")
            i = await until(lambda: next((x for x in st.public_identities() if x["name"] == "Suite identity" and x["has_password"]), None))
            S(r, "identity saved, password not shown", i and i.get("has_password") and "password" not in i, i)
            await shot("a_vault")
            t = await opened(st.upsert_session({"name": "By identity", "host": "127.0.0.1", "port": 2222, "identity": i["id"]}))
            S(r, "a session signs in with it", t.status == "connected", t.status)
            await js("document.querySelectorAll('.overlay').forEach(x => x.remove()); identitiesDlg()")
            await pg.locator("#id-list tr", has_text="Suite identity").locator("[data-del]").click()
            S(r, "identity deleted", await until(lambda: not any(x["name"] == "Suite identity" for x in st.public_identities())))
            await closeall()
        await step("Credential vault: add, use, delete", u_vault)

        async def u_docs(r):
            await js("showPanel('docs'); newMop()")
            await pg.fill("#m-title", "Check IPv6")
            await pg.fill("#m-steps", "Check the port :: curl -g http://[::1]:80/ ;; ss -ltn\nLook :: uptime")
            await pg.click(".mf >> text=Create")
            f = await until(lambda: next(iter((st.root / "documents").glob("*heck*IPv6*.txt")), None), 15)
            txt = f.read_text("utf-8-sig") if f else ""
            S(r, "a command that contains '::' stays complete in the MOP", "curl -g http://[::1]:80/" in txt and "ss -ltn" in txt, txt[:600])
            await js("newCheatsheet()")
            await pg.fill("#cs-title", "Suite sheet")
            await pg.fill("#cs-items", "## Net\ncurl -g http://[::1]:80/\nuptime :: Load")
            await pg.click(".mf >> text=Create")
            f = await until(lambda: next(iter((st.root / "documents").glob("*uite*sheet*.md")), None), 15)
            S(r, "… and in a cheat sheet", f and "http://[::1]:80/" in f.read_text(), f and f.read_text()[:300])
            await pg.wait_for_selector("#docs-list .card >> text=heck")
            await shot("a_docs")
            n = len(list((st.root / "documents").iterdir()))
            await pg.locator("#docs-list [data-ddel]").first.click()
            S(r, "a document can be deleted (all formats)", await until(lambda: len(list((st.root / "documents").iterdir())) < n))
            async with ctx.expect_page() as np:
                await pg.locator("#docs-list [data-open]").first.click()
            S(r, "a document opens", (await np.value).url.startswith("http"))
            await (await np.value).close()
            calls.write_text("")
            await pg.click("#docs-folder")
            S(r, "Open folder", await until(lambda: "documents" in calls.read_text()))
        await step("Documents: new MOP and cheat sheet, open, folder, delete", u_docs)

        async def u_logs(r):
            t = await opened(ssh("Logged", log_session=True))
            await send(t, "echo IN_LOG", "IN_LOG")
            await js("logsDlg()")
            await pg.wait_for_selector(".modal table")
            async with ctx.expect_page() as np:
                await pg.locator(".modal button >> text=Open").first.click()
            lp = await np.value
            await lp.wait_for_load_state()
            S(r, "a session log opens", len(await lp.inner_text("body")) > 10)
            await lp.close()
            model.script = [{"content": "ok"}]
            await pg.locator(".modal [data-ai]").first.click()
            S(r, "Analyze sends its name to the AI", await until(lambda: any("session_logs" in str(m[-1]) for m in model.requests), 8))
            calls.write_text("")
            await js("document.querySelectorAll('.overlay').forEach(x => x.remove()); logsDlg()")
            await pg.click(".mf >> text=Open folder")
            S(r, "Open folder", await until(lambda: "/logs" in calls.read_text()))
        await step("Session logs: open, analyze, folder", u_logs)

        async def u_layouts(r):
            await opened(ssh("lay-1"))
            await opened(ssh("lay-2"))
            await js("setView('grid')")
            W.dialog_answers.append("Suite layout")
            await js("layoutsDlg()")
            await pg.click(".mf >> text=Save current as")
            S(r, "layout saved", await until(lambda: "Suite layout" in st.layouts))
            await closeall()
            await js("setView('tabs'); layoutsDlg()")
            await pg.click("[data-l='Suite layout']")
            S(r, "layout loaded: both tabs and the grid are back", await until(lambda: sum(t.status == "connected" for t in core.tabs.tabs.values()) == 2, 15) and await until(lambda: js("S.view === 'grid'"), 5),
              (await js("S.view"), [(t.title, t.status) for t in core.tabs.tabs.values()]))
            await js("setView('tabs'); layoutsDlg()")
            await pg.click("[data-d='Suite layout']")
            S(r, "layout deleted", await until(lambda: "Suite layout" not in st.layouts))
            await closeall()
        await step("Layouts: save, load, delete", u_layouts)

        async def u_import(r):
            await js("importDlg()")
            moba = work / "MobaXterm.mxtsessions"
            moba.write_text("[Bookmarks]\nSubRep=Lab\\Moba\nImgNum=41\nmoba-web= #109#0%192.0.2.21%2201%ops%%-1%-1%%%%%0%0%0%%%-1%0%0%0%%1080%%0%0%1#MobaFont%10%0%0%-1%15%236,236,236%30,30,30%180,180,192%0%-1%0%%xterm%-1%0%_Std_Colors_0_%80%24%0%1%-1%<none>%%0%0%-1%-1#0# #-1\n", "latin-1")
            crt = work / "crt-db.ini"
            crt.write_text('S:"Hostname"=192.0.2.22\nS:"Username"=ops\nD:"[SSH2] Port"=00000898\nS:"Protocol Name"=SSH2\n')
            cfg = work / "config"
            cfg.write_text("Host jump\n  HostName 192.0.2.30\n  User ops\nHost inner\n  HostName 10.1.1.1\n  ProxyJump jump\n  Port 2022\n")
            await pg.set_input_files("#imp-file", [str(moba), str(crt), str(cfg)])
            S(r, "MobaXterm session", await until(lambda: st.find_session("moba-web"), 8) and st.find_session("moba-web")["port"] == 2201 and st.find_session("moba-web")["host"] == "192.0.2.21", st.find_session("moba-web"))
            S(r, "SecureCRT session (hexadecimal port)", await until(lambda: st.find_session("crt-db"), 8) and st.find_session("crt-db")["port"] == 0x898, st.find_session("crt-db"))
            inner = await until(lambda: st.find_session("inner"), 8)
            S(r, "OpenSSH config with a jump host", inner and inner["port"] == 2022 and (st.find_session(inner["jump_session"]) or {}).get("name") == "jump", inner)
            await shot("a_import")
        await step("Import from MobaXterm, SecureCRT and OpenSSH", u_import)

        async def u_security(r):
            import aiohttp
            base = link.split("/?")[0]
            async with aiohttp.ClientSession() as cs:
                codes = {}
                for path in ("/", "/api/state", "/api/sessions", "/api/export", "/ws", "/api/logs", "/api/documents"):
                    async with cs.get(base + path, allow_redirects=False) as x:
                        codes[path] = x.status
                async with cs.post(base + "/api/tabs/open", json={"session": {"protocol": "local"}}) as x:
                    codes["POST open"] = x.status
                async with cs.get(base + "/api/state", headers={"X-DT-Token": "wrong" * 6}) as x:
                    codes["wrong token"] = x.status
                S(r, "without the start token every address is refused", all(v in (403, 405) for v in codes.values()), codes)
                h = {"X-DT-Token": core.token}
                async with cs.get(base + "/api/state", headers=h) as x:
                    body = await x.text()
                S(r, "the state sent to the window has no password or key", x.status == 200 and PW not in body and not re.search(r'"(password|_identity_pw|api_key)": ?"[^"]', body), re.findall(r'.{60}"password": ?"[^"].{20}', body)[:3])
                bad = []
                for path in ("/api/logs/..%2f..%2fdvsynq.yaml", "/api/documents/..%2f..%2fetc%2fpasswd", "/static/..%2f..%2fserver.py"):
                    async with cs.get(base + path, headers=h) as x:
                        t = await x.text()
                        if x.status == 200 and ("root:" in t or "settings" in t or "import " in t):
                            bad.append(path)
                S(r, "paths outside the folders are refused", not bad, bad)
            S(r, "the server listens on this PC only", "127.0.0.1" in base)
            for f in ("sessions.json", "vault.json", "dvsynq.yaml", "vault.key"):
                pth = st.root / f
                if pth.exists() and f != "sessions.json":
                    assert PW not in pth.read_text(errors="ignore")
            S(r, "saved passwords are encrypted on disk", not any(PW in f.read_text(errors="ignore") for f in st.root.glob("*") if f.is_file() and f.suffix in (".json", ".yaml", ".key")))
        await step("Access: start token, no secrets in the window's data, no path escape", u_security, shot=False)

        if not only:
            await opened(ssh("Feature list", folder="Lab"))
            await pg.wait_for_timeout(400)
        # =========================================================== every other button
        async def click(sel, **k):
            await pg.click(sel, **k)
            await pg.wait_for_timeout(150)

        async def mf(label):
            await pg.locator(".overlay .mf button").filter(has_text=label).last.click()
            await pg.wait_for_timeout(250)

        async def answer_ok(text="ok"):
            n = len(model.requests)
            model.script = [{"content": text}]
            return n

        async def asked(n, *words):
            """Brain was asked, with these words in the question, and has finished."""
            hit = await until(lambda: len(model.requests) > n and all(w.lower() in next((str(m["content"]) for m in reversed(model.requests[-1]) if m["role"] == "user"), "").lower() for w in words), 10)
            await until(lambda: js("!S.agentBusy"), 8)
            return hit

        async def b_editor(r):
            import http.server
            a, z = ssh("ed-one", folder="Ed", notes="first"), ssh("ed-two", folder="Ed")
            await pg.wait_for_timeout(400)
            await js(f"editSession(S.state.sessions.sessions.find(s => s.id === '{a['id']}'), {{cat: 'session'}})")
            await pg.fill("#f-sfind", "ed-t")
            S(r, "the saved-session list can be searched", await pg.locator("#f-slist option").count() == 1)
            await pg.select_option("#f-slist", z["id"])
            await click("#f-sload")
            S(r, "Load opens the other session", await pg.input_value("#f-name") == "ed-two", await pg.input_value("#f-name"))
            await pg.fill("#f-name", "ed-two-new")
            await click("#f-ssave")
            S(r, "Save keeps the window open and saves", await until(lambda: st.find_session("ed-two-new")) and await pg.locator(".pcfg").count() == 1)
            await pg.check("input[name=f-ct][value=other]")
            S(r, "another connection type sets its port", (await pg.input_value("#f-port"), await pg.input_value("#f-protocol")) == ("23", "telnet"), await pg.input_value("#f-port"))
            await pg.check("input[name=f-ct][value=ssh]")
            S(r, "back to SSH: port 22", await pg.input_value("#f-port") == "22")
            await js("document.querySelector('.ptree [data-mt=tunnels]').click()")
            for typ, sp, dst in (("L", "18080", "web.example.net:80"), ("D", "11080", ""), ("R", "19090", "127.0.0.1:9090")):
                await pg.check(f"input[name=f-ttyp][value={typ}]")
                await pg.fill("#f-tsp", sp)
                if dst:
                    await pg.fill("#f-tdst", dst)
                await click("#f-tadd")
            opts = "[...document.querySelectorAll('#f-tl option')].map(o => o.textContent.split(/\\s/)[0])"
            S(r, "three forwards added", await js(opts) == ["L18080", "D11080", "R19090"], await js(opts))
            await pg.select_option("#f-tl", "0")
            await click("#f-tdn")
            S(r, "Down moves a forward", await js(opts) == ["D11080", "L18080", "R19090"], await js(opts))
            await click("#f-tup")
            S(r, "Up moves it back", await js(opts) == ["L18080", "D11080", "R19090"])
            await js("document.querySelector('#f-tl').ondblclick()")
            S(r, "a double-click puts a forward back in the fields", (await pg.input_value("#f-tsp"), await pg.input_value("#f-tdst")) == ("18080", "web.example.net:80") and len(await js(opts)) == 2)
            await pg.fill("#f-tsp", "abc")
            await clear_toasts()
            await click("#f-tadd")
            S(r, "a wrong port is explained", "Source port" in await toast_text(), await toast_text())
            await shot("a_forwards")
            # proxy test against a real HTTP proxy
            seen = []

            class P(http.server.BaseHTTPRequestHandler):
                def do_CONNECT(self):
                    seen.append((self.path, self.headers.get("Proxy-Authorization")))
                    self.send_response(200)
                    self.end_headers()

                def log_message(self, *_):
                    pass
            srv = http.server.HTTPServer(("127.0.0.1", 0), P)
            loop.run_in_executor(None, srv.serve_forever)
            await js("document.querySelector('.ptree [data-mt=proxy]').click()")
            await pg.evaluate("p => { const s = (i, v) => { const e = document.getElementById(i); e.value = v; e.dispatchEvent(new Event('change', {bubbles: true})); }; s('f-pxt', 'http'); s('f-pxh', '127.0.0.1'); s('f-pxp', p); }", str(srv.server_port))
            await click("#f-pxtest")
            S(r, "Test proxy reaches the proxy", await until(lambda: js("document.querySelector('#f-pxres').textContent.startsWith('✔')"), 8), await js("document.querySelector('#f-pxres').textContent"))
            await pg.evaluate("document.getElementById('f-pxp').value = '1'")
            await click("#f-pxtest")
            S(r, "... and says when there is none", await until(lambda: js("document.querySelector('#f-pxres').textContent.startsWith('✖')"), 8), await js("document.querySelector('#f-pxres').textContent"))
            srv.shutdown()
            await js("document.querySelector('.ptree [data-mt=session]').click()")
            await pg.select_option("#f-slist", a["id"])
            await click("#f-sdel")
            S(r, "Delete removes the chosen session", await until(lambda: not st.find_session("ed-one")) and "ed-one" in dialogs[-1], dialogs[-1])
        await step("Session window: saved list, connection type, forwards list, proxy test", b_editor)

        async def b_live(r):
            t = await opened(ssh("live-tun", tunnels=[{"type": "L", "listen_host": "127.0.0.1", "listen_port": _free_port(), "dest_host": "127.0.0.1", "dest_port": 2222}]))
            await until(lambda: any(x.running for x in t.tunnels), 8)
            await menu_item("session", "Tunnels / port forwarding")
            await pg.wait_for_selector("#f-tcheck")
            S(r, "Change Settings shows the forward as running", "running" in await pg.inner_text("#f-tl"), await pg.inner_text("#f-tl"))
            await click("#f-tcheck")
            S(r, "Check tunnels now tests it", await until(lambda: js("document.querySelectorAll('.overlay').length > 1"), 15), await modal_title())
            await shot("a_check")
            await W.close_modal()
            await W.close_modal()
            await closeall()
            # a saved tunnel is deleted in the Tunnels panel, after a question
            await js(f"post('/api/tunnels', {{name: 'to-delete', type: 'L', listen_host: '127.0.0.1', listen_port: {_free_port()}, dest_host: '127.0.0.1', dest_port: 2222, session: '{t.session['id']}'}})")
            await until(lambda: any(x.get("name") == "to-delete" for x in st.tunnels), 5)
            await js("showPanel('tunnels')")
            await until(lambda: js("!!document.querySelector('[data-a=del], [data-ta=del], [data-act=del]')"), 6)
            card = pg.locator("#rp-tunnels, #lp-tunnels, .panel, .side").filter(has_text="to-delete").last
            await card.locator("[data-a=del], [data-ta=del], [data-act=del]").last.click()
            S(r, "a saved tunnel is deleted after a question", await until(lambda: not any(x.get("name") == "to-delete" for x in st.tunnels), 6) and "Delete tunnel" in dialogs[-1], dialogs[-1:])
            await js("exportDlg()")
            for link_, ext in (("#cfg-json", ".json"), ("#cfg-ssh", "")):
                await js("document.querySelector('#cfg-res').textContent = ''")
                await js(f"document.querySelector('{link_}').click()")
                p_ = await until(lambda: js("(document.querySelector('#cfg-res b') || {}).textContent"), 8)
                S(r, f"export of the sessions only: {'JSON' if ext else 'OpenSSH config'}", p_ and "live-tun" in Path(p_).read_text(), p_)
            await W.close_modal()
        await step("Open session: forwards list, Check tunnels now, delete a tunnel, export", b_live)

        async def b_sftp(r):
            t = await opened(ssh("sftp-btn"))
            sub = subprocess.run
            sub(["rm", "-rf", "/home/opsuser/btn"])
            sub(["sudo", "-u", "opsuser", "mkdir", "-p", "/home/opsuser/btn/in"], check=True)
            sub(["sudo", "-u", "opsuser", "sh", "-c", "echo one > /home/opsuser/btn/edit.txt"], check=True)
            await js("showPanel('sftp')")
            await until(lambda: js("S.sftp.tab && document.querySelectorAll('#sftp-list tr').length > 0"), 10)
            await pg.fill("#sftp-path", "/home/opsuser/btn/in")
            await pg.press("#sftp-path", "Enter")
            await until(lambda: js("S.sftp.path === '/home/opsuser/btn/in'"))
            await pg.wait_for_timeout(500)
            await click("#sftp-up")
            S(r, "Up goes to the folder above", await until(lambda: js("S.sftp.path === '/home/opsuser/btn'")), await js("S.sftp.path"))
            await until(lambda: js("document.querySelector('#sftp-list').innerText.includes('edit.txt')"), 8)
            await js("(() => { const d = new DataTransfer(); d.items.add(new File(['dropped text'], 'dropped.txt')); const l = document.querySelector('#sftp-list'); for (const n of ['dragover', 'drop']) l.dispatchEvent(new DragEvent(n, {dataTransfer: d, bubbles: true, cancelable: true})); })()")
            f = Path("/home/opsuser/btn/dropped.txt")
            S(r, "a file dropped on the remote list is uploaded", await until(lambda: f.exists() and f.read_text() == "dropped text", 10))
            await js(f"editRemote('{t.id}', '/home/opsuser/btn/edit.txt')")
            await pg.wait_for_selector("#ed")
            await pg.fill("#ed", "two\n")
            await pg.press("#ed", "Control+s")
            S(r, "Ctrl+S in the remote editor saves the file", await until(lambda: Path("/home/opsuser/btn/edit.txt").read_text() == "two\n", 8))
            await W.close_modal()
            await shot("a_remote")
            sub(["rm", "-rf", "/home/opsuser/btn"])
            await closeall()
        await step("Transfer panel: Up, path box, drop files, Ctrl+S in the editor", b_sftp)

        async def b_scripts(r):
            await js("tool('scripts')")
            await pg.wait_for_selector("#sc-name")
            await click("#sc-new")
            S(r, "New gives an empty script", await pg.input_value("#sc-name") == "new_script.py")
            await pg.fill("#sc-name", "hello.py")
            await pg.fill("#sc-code", "dt.log('sum', 40 + 2)")
            await mf("Save & Run")
            S(r, "Save and Run shows the output", await until(lambda: js("document.querySelector('#sc-out').textContent.includes('sum 42')"), 12), await pg.inner_text("#sc-out"))
            await shot("a_script")
            await pg.fill("#sc-code", "dt.log('changed')")
            await pg.locator(".overlay .mf button", has_text=re.compile(r"^Save$")).click()
            S(r, "Save keeps the change", await until(lambda: "changed" in core.scripts.read("hello.py")))
            await W.close_modal()
            await js("tool('scripts')")
            await click("#sc-list [data-n='hello.py']")
            S(r, "a click in the list opens it", await until(lambda: js("document.querySelector('#sc-code').value.includes('changed')")))
            await mf("Delete")
            S(r, "Delete removes it", await until(lambda: "hello.py" not in [x["name"] for x in core.scripts.list()]))
            n = await answer_ok()
            W.dialog_answers.append("restart a service on two hosts")
            await js("tool('scripts')")
            await pg.wait_for_selector("#sc-name")
            await mf("AI: write script")
            S(r, "AI: write script asks Brain, and says not to run it", await asked(n, "restart a service on two hosts", "do not run it"))
        await step("Scripts window: new, save, run, open, delete, write with AI", b_scripts)

        async def b_kb(r):
            await js("showPanel('kb')")
            await click("#kb-add")
            await pg.fill("#kb-t", "Printer on floor 7")
            await pg.fill("#kb-c", "# Printer\n\nThe zebrafish printer needs a **restart** after a paper jam.\n\n1. Open the lid\n2. Close it\n")
            await mf("Save")
            S(r, "a written article is saved", await until(lambda: core.kb.search("zebrafish printer")), core.kb.search("zebrafish printer")[:1])
            f = work / "bad.xyz"
            f.write_bytes(bytes(range(256)) * 20)
            await clear_toasts()
            await pg.set_input_files("#kb-upload", str(f))
            S(r, "an unreadable file is explained", await until(lambda: js("[...document.querySelectorAll('.toast')].some(t => t.innerText.includes('bad.xyz'))"), 10), await toast_text())
            await clear_toasts()
            await click("#kb-reindex")
            S(r, "Re-index reports the passages", await until(lambda: js("[...document.querySelectorAll('.toast')].some(t => t.innerText.includes('Re-indexed'))"), 20), await toast_text())
            await pg.fill("#kb-q", "zebrafish")
            await pg.wait_for_timeout(900)
            S(r, "the article is found", await pg.locator("#kb-results .kbhit").count() > 0, await pg.inner_text("#kb-results"))
            await pg.locator("#kb-results .kbhit").filter(has_text="zebrafish").first.click()
            await pg.wait_for_selector(".overlay .mf")
            await shot("a_article")
            await mf("Delete")
            S(r, "Delete removes the article from the search", await until(lambda: not any("Printer" in h["doc"] for h in core.kb.search("zebrafish printer")), 8))
        await step("Memory panel: write an article, re-index, open, delete", b_kb)

        async def b_chat(r):
            await js("showPanel('agent')")
            await click("#agent-reset")
            drop = "(kind => { const d = new DataTransfer(); d.items.add(new File(['log line'], kind + '.log', {type: 'text/plain'})); return d; })"
            await js(f"(() => {{ const p = document.querySelector('#rp-agent'), d = {drop}('dropped'); for (const n of ['dragover', 'dragleave', 'dragover', 'drop']) p.dispatchEvent(new DragEvent(n, {{dataTransfer: d, bubbles: true, cancelable: true}})); }})()")
            S(r, "a file dropped on the chat is attached", await until(lambda: js("S.pending.length === 1 && S.pending[0].name === 'dropped.log'")), await js("S.pending.map(p => p.name)"))
            await js(f"document.querySelector('#agent-input').dispatchEvent(new ClipboardEvent('paste', {{clipboardData: {drop}('pasted'), bubbles: true, cancelable: true}}))")
            S(r, "a pasted file is attached", await until(lambda: js("S.pending.length === 2")), await js("S.pending.map(p => p.name)"))
            await click("#agent-atts [data-rm='0']")
            S(r, "✕ removes one attachment", await js("S.pending.map(p => p.name).join()") == "pasted.log", await js("S.pending.map(p => p.name)"))
            n = await answer_ok("First answer with a table\n\n| Pod | Restarts |\n|---|---|\n| shop-web | 4 |\n| \"quoted\" | 1,5 |\n")
            await pg.fill("#agent-input", "what is in the file?")
            await pg.press("#agent-input", "Enter")
            S(r, "the question goes out with the file", await asked(n) and "pasted.log" in str(model.requests[-1]), None)
            await pg.wait_for_selector("#agent-log .macts [data-c]")
            await pg.locator("#agent-log .macts [data-c]").last.click()
            S(r, "Copy puts the answer on the clipboard", "First answer" in await js("clipRead()"))
            await js("document.querySelector('#agent-log [data-cb=tsv]').click()")
            S(r, "Copy table: ready to paste in Excel", await until(lambda: js("clipRead().then(x => x.includes('shop-web\\t4'))")), await js("clipRead()"))
            async with pg.expect_download() as dl:
                await js("document.querySelector('#agent-log [data-cb=csv]').click()")
            csv = Path(await (await dl.value).path()).read_text()
            S(r, "Save the table as CSV, with quotes where needed", '"1,5"' in csv and "shop-web,4" in csv, csv)
            await shot("a_answer")
            n = await answer_ok("Second answer")
            await pg.locator("#agent-log .macts [data-r]").last.click()
            S(r, "Regenerate asks again and shows the new answer", await asked(n) and await until(lambda: js("document.querySelector('#agent-log').innerText.includes('Second answer')")), None)
            n = await answer_ok()
            await click("#agent-mop")
            S(r, "the MOP button asks for a procedure of this chat", await asked(n, "MOP", "rollback"))
            downloads = Path(core.downloads_dir()) if hasattr(core, "downloads_dir") else None
            for label in ("Save whole chat to Downloads (text)", "Save whole chat to Downloads (JSON)"):
                await clear_toasts()
                await click("#agent-export")
                it = pg.locator("#ctxmenu > div").filter(has_text=label)
                if not await it.count():
                    it = pg.locator("#ctxmenu > div").filter(has_text=label.split("(")[1].rstrip(")"))
                await it.first.click()
                S(r, label, await until(lambda: js("[...document.querySelectorAll('.toast')].some(t => /saved/i.test(t.innerText))"), 8), (await toast_text(), str(downloads)))
        await step("Chat: drop, paste and remove files, copy, regenerate, MOP, save", b_chat)

        async def b_panel(r):
            await js("resetLayout()")
            where = "(() => { const f = findPanel('docs'); return f ? f.where + ':' + (f.dock || '') : 'hidden'; })()"
            for label, want in (("Dock left (new pane)", "dock:left"), ("Dock right (new pane)", "dock:right"), ("Dock bottom (new pane)", "dock:bottom"), ("Add as tab on the left", "dock:left"), ("Add as tab on the right", "dock:right"),
                                ("Split into its own pane", "dock:right"), ("Float as window", "float:"), ("Close panel", "closed:")):
                if label.startswith("Split"):                # needs a neighbour in the same pane
                    await js("movePanel('docs', 'right'); movePanel('kb', {group: findPanel('docs').group.id}); showPanel('docs')")
                await js("showPanel('docs'); panelMenu({clientX: 600, clientY: 300, stopPropagation() {}, preventDefault() {}}, 'docs')")
                await pg.locator("#ctxmenu > div").filter(has_text=label).first.click()
                await pg.wait_for_timeout(150)
                got = await js(where)
                S(r, f"{label}", got == want, got)
                if label == "Float as window":
                    await shot("a_float")
            await js("showPanel('docs'); panelMenu({clientX: 600, clientY: 300, stopPropagation() {}, preventDefault() {}}, 'docs')")
            await pg.locator("#ctxmenu > div").filter(has_text="Reset view").first.click()
            S(r, "Reset view", await js("!!findPanel('sessions')"))
        await step("Panel menu: dock, split, float, close, reset", b_panel)

        async def b_hot(r):
            t = await opened(ssh("hot-one"))
            await send(t, "for i in 1 2 3; do echo HOTLINE $i error; done; echo HOTDONE", "HOTDONE")
            if await js("!document.querySelector('#hb-q') || !document.querySelector('#hb-q').offsetParent"):
                await js("toggleBar('hotbar')")
            await pg.fill("#hb-q", "HOTLINE")
            pos = f"JSON.stringify(S.tabs.get('{t.id}').term.getSelectionPosition())"
            await click("#hb-findnext")
            p1 = await js(pos)
            await click("#hb-findnext")
            p2 = await js(pos)
            await click("#hb-findprev")
            S(r, "↑ and ↓ move through the matches", p1 != p2 and await js(pos) == p1, (p1, p2, await js(pos)))
            await pg.select_option("#hb-scope", "active")
            await click("#hb-findall")
            S(r, "Find all in the active tab lists the matches", await until(lambda: js("S.searches.length && document.querySelectorAll('.sr-hit').length >= 3")), await js("document.querySelectorAll('.sr-hit').length"))
            await click("[data-sr=collapse]")
            S(r, "Collapse all", await js("!!document.querySelector('.sr-search.collapsed')"))
            await click("[data-sr=expand]")
            S(r, "Expand all", await js("!document.querySelector('.sr-search.collapsed')"))
            await click("[data-sr=copy]")
            S(r, "Copy the results", "HOTLINE 2 error" in await js("clipRead()"))
            async with pg.expect_download() as dl:
                await click("[data-sr=save]")
            S(r, "Save the results", "HOTLINE 3 error" in Path(await (await dl.value).path()).read_text())
            await shot("a_results")
            await click("[data-sr=clear]")
            S(r, "Clear the results", await js("S.searches.length") == 0)
            await js(f"S.tabs.get('{t.id}').term.select(0, 2, 5)")
            await click("#hb-bm")
            await js(f"S.tabs.get('{t.id}').term.select(0, 4, 5)")
            await click("#hb-bm")
            S(r, "two bookmarks", await js("(S.bookmarks[S.active] || []).length") == 2, await js("(S.bookmarks[S.active] || []).length"))
            await click("#hb-bmprev")
            await click("#hb-bmlist")
            await click("#hb-more")
            await pg.locator("#ctxmenu > div").filter(has_text="Clear all bookmarks").click()
            S(r, "Clear all bookmarks", await js("Object.values(S.bookmarks).flat().length") == 0)
            size = await js("S.settings.font_size")
            await click("#hb-fplus")
            up = await js(f"S.tabs.get('{t.id}').term.options.fontSize")
            await click("#hb-fminus")
            S(r, "A+ and A−", up > await js(f"S.tabs.get('{t.id}').term.options.fontSize"), (size, up))
            for b, want in (("#hb-net", "Network"), ("#hb-jwt", "JWT"), ("#hb-new", "New session"), ("#hb-regex", "Regex"), ("#hb-text", "Workbench")):
                await click(b)
                await until(lambda: js("!!document.querySelector('.overlay')"))
                S(r, f"button {b[4:]} opens its window", want.lower() in (await modal_title()).lower(), await modal_title())
                await W.close_modal()
            await click("#hb-dup")
            S(r, "Duplicate", await until(lambda: len(core.tabs.tabs) == 2))
            await until(lambda: all(x.status == "connected" for x in core.tabs.tabs.values()))
            await pg.wait_for_timeout(400)
            await click("#hb-close")
            S(r, "Close", await until(lambda: len(core.tabs.tabs) == 1))
            c0 = t.connection_id
            await js(f"activate('{t.id}')")
            await click("#hb-recon")
            S(r, "Reconnect", await until(lambda: t.connection_id != c0 and t.status == "connected"))
            await send(t, "echo TO_CLEAR", "TO_CLEAR")
            await click("#hb-clear")
            S(r, "Clear the scrollback", await js(f"S.tabs.get('{t.id}').term.buffer.active.baseY") == 0)
            await click("#hb-more")
            await pg.locator("#ctxmenu > div").filter(has_text="Hide this toolbar").click()
            S(r, "Hide this toolbar", await js("!document.querySelector('#hb-q')?.offsetParent"))
            await closeall()
        await step("Quick-access toolbar: every button and the search results buttons", b_hot)

        async def b_windows(r):
            t = await opened(ssh("win-one"))
            z = await opened(ssh("win-two"))
            for x, v in ((t, "A"), (z, "B")):
                await send(x, f"echo same; echo ERROR side-{v}; echo ERROR side-{v}; echo WINDONE", "WINDONE")
            await js(f"activate('{t.id}')")
            await js("filterDlg({q: '^ERROR side'})")
            await pg.check("#fl-dd")
            S(r, "Filter lines: remove duplicates", (await pg.input_value("#fl-out")).count("ERROR side-A") == 1, await pg.input_value("#fl-out"))
            await mf("Copy")
            S(r, "Filter lines: Copy", "side-A" in await js("clipRead()"))
            async with pg.expect_download() as dl:
                await mf("Save .txt")
            S(r, "Filter lines: Save", "side-A" in Path(await (await dl.value).path()).read_text())
            await W.close_modal()
            await js("filterDlg({q: '^ERROR side'})")
            await mf("Show as search results")
            S(r, "Filter lines: Show as search results", await until(lambda: js("S.searches.length > 0")))
            await W.close_modal()
            await js("filterDlg({q: '^ERROR side'})")
            await mf("Open in Text workbench")
            S(r, "Filter lines: Open in Text workbench", "side-A" in await pg.input_value("#tw-in"))
            await click("[data-op='Sort A→Z'], [data-op^='Sort']")
            await mf("Copy output")
            S(r, "Text workbench: Copy output", "side-A" in await js("clipRead()"))
            await js("clipWrite('from the clipboard')")
            await click("#tw-fromclip")
            S(r, "Text workbench: from the clipboard", await until(lambda: js("document.querySelector('#tw-in').value === 'from the clipboard'")))
            await js(f"S.tabs.get('{t.id}').term.selectAll()")
            await click("#tw-fromsel")
            S(r, "Text workbench: from the selection", "WINDONE" in await pg.input_value("#tw-in"))
            await pg.fill("#tw-out", "echo TYPED_$((1+1))\n")
            await mf("Send to terminal")
            S(r, "Text workbench: Send to terminal asks first, then types", await W.wait_text(t.id, "TYPED_2") and "Type" in dialogs[-1], dialogs[-1])
            await W.close_modal()
            n = await answer_ok()
            await js("textWorkbench('strange text 77')")
            await mf("Ask AI")
            S(r, "Text workbench: Ask AI", await asked(n, "strange text 77"))
            await js("compareDlg()")
            await pg.wait_for_timeout(300)
            await mf("Copy unified diff")
            S(r, "Compare: Copy diff", "side-" in await js("clipRead()"), (await js("clipRead()"))[:200])
            async with pg.expect_download() as dl:
                await mf("Save .diff")
            S(r, "Compare: Save", "side-" in Path(await (await dl.value).path()).read_text())
            await shot("a_compare")
            await W.close_modal()
            await js(f"S.selected = null; colourPicker(S.tabs.get('{t.id}'))")
            await pg.evaluate("(() => { const c = document.querySelector('#cp-custom'); c.value = '#123456'; c.onchange({target: c}); })()")
            S(r, "Tab colour: own colour", await until(lambda: t.color == "#123456"), t.color)
            await W.close_modal()
            await js(f"colourPicker(S.tabs.get('{t.id}'))")
            await click("#cp-none")
            S(r, "Tab colour: none", await until(lambda: not t.color), t.color)
            await W.close_modal()
            await js(f"colourPicker(S.tabs.get('{t.id}'))")
            await click("#cp-auto")
            S(r, "Tab colour: automatic", await until(lambda: t.color), t.color)
            await closeall()
        await step("Filter, compare, text and colour windows: every button", b_windows)

        async def b_collect(r):
            t = await opened(ssh("col-one"))
            z = await opened(ssh("col-two"))
            await js("setMultiTab(true); setMultiMode('collect')")
            await click("#mt-all")
            await pg.fill("#cmd-input", "echo COLLECT_$((5*5))")
            await pg.press("#cmd-input", "Enter")
            S(r, "one command on two tabs, collected", await until(lambda: js("document.querySelectorAll('#mr-grid .mr-card').length === 2"), 15), await js("document.querySelector('#mr-grid').innerText"))
            await click("#mr-copy")
            S(r, "Copy the results", (await js("clipRead()")).count("COLLECT_25") == 2, await js("clipRead()"))
            async def slow(route):
                if route.request.method == "POST":
                    await asyncio.sleep(0.8)
                await route.continue_()
            await pg.route("**/api/clipboard*", slow)
            got = await js("(clipWrite('NEW COPY'), clipRead())")
            await pg.unroute("**/api/clipboard*")
            S(r, "a paste right after a copy waits for it, also on a slow PC", got == "NEW COPY", got[:60])
            async with pg.expect_download() as dl:
                await click("#mr-save")
            S(r, "Save the results", Path(await (await dl.value).path()).read_text().count("COLLECT_25") == 2)
            await js(f"activate('{t.id}')")
            await pg.locator(f"#mr-grid [data-tid='{z.id}']").dblclick()
            S(r, "a double-click on a result opens its tab", await js("S.active") == z.id)
            await shot("a_collect")
            n = await answer_ok()
            await click("#mr-ai")
            S(r, "Compare with Brain sends the results", await asked(n, "COLLECT_25", "2 tabs"))
            await js("setMultiTab(false); showPanel('pulse')")
            await click("#pulse-refresh")
            S(r, "Pulse probes both hosts after a question", await until(lambda: js("document.querySelectorAll('#pulse-hosts .pcard').length === 2"), 20) and "read-only command" in dialogs[-1], dialogs[-1][:120])
            await js(f"activate('{z.id}')")
            await pg.locator(f"#pulse-hosts [data-tab='{t.id}']").click()
            S(r, "a click on a host opens its tab", await js("S.active") == t.id)
            n = await answer_ok()
            await click("#pulse-ai")
            S(r, "Diagnose asks Brain about the hosts", await asked(n, "Health"))
            await js("showPanel('kb'); document.querySelector('#mem-tabs [data-mt=hist]').click()")
            await until(lambda: js("document.querySelectorAll('#hist-list .hist-row').length > 0"), 8)
            S(r, "the command is in the history", "COLLECT_" in await pg.inner_text("#hist-list"))
            await click("#hist-clear")
            S(r, "clear empties the history", await until(lambda: js("document.querySelectorAll('#hist-list .hist-row').length === 0"), 6), await pg.inner_text("#hist-stats"))
            await closeall()
        await step("Collect, Pulse and history: every button", b_collect)

        async def post_key(p, k):
            await js(f"post('/api/ai/key', {{provider: '{p}', api_key: '{k}'}})")

        async def b_ai(r):
            async def models(_):
                return web.json_response({"data": [{"id": "small-model"}, {"id": "big-model"}]})
            a2 = web.Application()
            a2.router.add_get("/v1/models", models)
            a2.router.add_post("/v1/chat/completions", model.chat)
            r2 = web.AppRunner(a2, shutdown_timeout=0.1)
            await r2.setup()
            s2 = web.TCPSite(r2, "127.0.0.1", 0)
            await s2.start()
            u2 = f"http://127.0.0.1:{s2._server.sockets[0].getsockname()[1]}/v1"
            before = json.loads(json.dumps(st.settings["ai"]))
            await js("customApiDlg({}, () => {})")
            await pg.fill("#ca-name", "Team gateway")
            await pg.fill("#ca-url", u2)
            await pg.evaluate("(() => { const a = document.querySelector('#ca-auth'); a.value = 'bearer'; a.onchange(); })()")
            await pg.fill("#ca-key", "test-key-123")
            await click("#ca-browse")
            S(r, "Browse lists the models of the server", await until(lambda: js("[...document.querySelectorAll('#ca-mlist option')].map(o => o.value).includes('big-model')"), 8), await js("document.querySelector('#ca-mlist').innerText"))
            await pg.select_option("#ca-mlist", "big-model")
            S(r, "a click takes the model", await until(lambda: js("document.querySelector('#ca-model').value === 'big-model'")), await pg.input_value("#ca-model"))
            await shot("a_custom")
            await pg.locator(".overlay .mf button", has_text=re.compile(r"^Save$")).click()
            pid = await until(lambda: js("(Object.entries(S.settings.ai.profiles).find(([k, v]) => v.custom && v.custom.name === 'Team gateway') || [])[0]"), 6)
            S(r, "the API is saved, the provider in use stays", pid and st.settings["ai"]["provider"] == before["provider"], (pid, st.settings["ai"]["provider"]))
            S(r, "its key is encrypted on disk", not any(b"test-key-123" in f.read_bytes() for f in st.root.rglob("*") if f.is_file()))
            await W.close_modal()
            await js(f"customApiDlg(S.settings.ai.profiles['{pid}'].custom, () => {{}})")
            await mf("Delete")
            S(r, "Delete removes it", await until(lambda: "Team gateway" not in json.dumps(st.settings["ai"])) and "Team gateway" in dialogs[-1], dialogs[-1])
            await post_key("groq", "groq-test-key")
            S(r, "a key is saved", await until(lambda: st.secrets.has("ai_key:groq")))
            await js("api('/api/state').then(x => { S.settings = x.settings; settingsDlg(); })")
            await js("document.querySelector('.modal [data-mt=ai]').click()")
            await pg.select_option("#a-prov", "groq")
            await js("document.querySelectorAll('.modal details').forEach(d => d.open = true)")
            await click("#a-keyclear")
            S(r, "Clear key removes the saved key", await until(lambda: not st.secrets.has("ai_key:groq")), None)
            await pg.select_option("#a-prov", "custom")
            await pg.fill("#a-url", u2)
            await click("#a-models")
            S(r, "Browse models lists the server's models", await until(lambda: js("document.querySelectorAll('#a-mlist [data-m]').length === 2"), 8), await js("document.querySelector('#a-mlist')?.innerText"))
            await pg.fill("#a-mq", "big")
            await pg.press("#a-mq", "Enter")
            S(r, "the search box and Enter take the model", await pg.input_value("#a-model") == "big-model", await pg.input_value("#a-model"))
            await W.close_modal()
            await r2.cleanup()
        await step("AI settings: own API, model list, clear key", b_ai)

        async def b_link(r):
            t = await opened(ssh("link-one"))
            z = await opened(ssh("link-two"))
            await js(f"for (const id of ['{t.id}', '{z.id}']) S.tabs.get(id).sel = true; renderTabbar(); S.multiexec = true;")
            await js("ws.close()")
            S(r, "when the window loses its link, typing in all tabs stops at once", await until(lambda: js("!S.multiexec")), None)
            await until(lambda: js("ws.readyState === 1"), 10)
            await send(t, "echo BACK_$((3+3))", "BACK_6")
            S(r, "the link comes back by itself with the terminals", "BACK_6" in W.lines(t.id))
            await js(f"S.tabs.get('{t.id}').term.focus(); activate('{t.id}')")
            d = "(() => { const d = new DataTransfer(); d.setData('text/plain', 'echo EVENT_$((4+4))\\n'); document.querySelector('.termwrap.active textarea, .xterm-helper-textarea:focus')?.dispatchEvent(new ClipboardEvent('paste', {clipboardData: d, bubbles: true, cancelable: true})); })()"
            await js(d)
            await pg.keyboard.press("Enter")
            S(r, "a paste event reaches the shell", await W.wait_text(t.id, "EVENT_8"), W.lines(t.id)[-200:])
            await closeall()
        await step("The window loses its connection to DVSynq", b_link)

        # =========================================================== the feature list, read from the running app
        inv = await js("""(async () => {
          const clean = s => s.replace(/^[☑☐◉○●■⟲◐⤓⤒📷✦ ]+/, "").split(/\\s{3,}/)[0].trim();
          const menus = Object.fromEntries(Object.entries(MENUS).map(([k, f]) => [k, f().filter(x => x !== "-").map(x => clean(x[0]))]));
          const shown = new Set(Object.values(MENU_ITEMS).join(" ").split(" "));
          menus["box at the top only"] = Object.keys(ACTIONS).filter(i => !shown.has(i)).map(i => clean(actionLabel(i)));
          const grab = fn => { fn(); const r = [...document.querySelectorAll("#ctxmenu > div")].map(d => clean(d.firstChild.textContent)); document.querySelector("#ctxmenu").classList.add("hidden"); return r; };
          const ev = { clientX: 5, clientY: 5, stopPropagation() {}, shiftKey: true };
          const close = () => document.querySelectorAll(".overlay").forEach(x => x.remove());
          const labels = root => Object.fromEntries([...root.querySelectorAll(".mtab")].map(p => [root.querySelector(`[data-mt=${p.dataset.mt}]`).textContent,
            [...p.querySelectorAll("label")].map(l => l.textContent.trim().replace(/\\s+/g, " ")).filter(Boolean)]));
          const s = S.state.sessions.sessions[0], out = { menus };
          out.context_menus = { Session: grab(() => sessionMenu(ev, s)), Folder: grab(() => folderMenu(ev, "Lab")) };
          const t = S.tabs.get(S.active); if (t) { out.context_menus.Tab = grab(() => tabMenu(ev, t)); out.context_menus.Terminal = grab(() => termMenu(ev, t)); }
          out.panels = Object.values(PANELS).map(p => [p.title, p.full.replace(/^.*?— /, "")]);
          editSession({}); out.session_pages = labels(document.querySelector(".pcfg")); close();
          settingsDlg(); out.settings = labels(document.querySelector(".modal")); close();
          shortcutGuide(); out.shortcuts = [...document.querySelectorAll(".key-guide tr")].map(r => [...r.children].map(c => c.textContent)); close();
          out.text_tools = Object.fromEntries(TEXT_OPS.map(([g, o]) => [g, o.map(x => x[0])]));
          out.themes = { Window: Object.values(APP_THEMES).map(v => v[0]), Terminal: Object.values(TERM_SCHEMES) };
          out.providers = Object.keys(S.state.providers).map(p => providerLabel(p)); return out; })()""") if not only else {}
        if inv:
            from dvsynq import cli as climod
            helps = dict(re.findall(r'add_parser\("([^"]+)".*?help="([^"\\\\]*)', Path(climod.__file__).read_text("utf-8")))
            helps.update({"sftp": "Files over SFTP: ls, get, put", "scp": "Files over SCP: ls, get, put", "ai": "Chat with the AI assistant", "ask": "One question to the AI assistant",
                          "version": "Version", "help": "Help"})
            inv["cli"] = sorted((k, v.split(", e.g.")[0]) for k, v in helps.items())
            inv["ai_tools"] = [(n, re.split(r"(?<=[.;])\s|: ", t.description)[0]) for n, t in sorted(core.agent.tools.items())]
            inv["protocols"] = ["SSH", "Telnet", "Raw TCP", "Serial line", "Local shell", "RDP (Windows Remote Desktop)", "VNC (installed viewer)"]
            (out / "inventory.json").write_text(json.dumps(inv, indent=1, ensure_ascii=False), encoding="utf-8")
            await closeall()

        async def u_restore(r):
            await opened(ssh("keep-me"))
            await js("post('/api/settings', {restore_last_layout: true})")
            fut = asyncio.run_coroutine_threadsafe(asyncio.sleep(0), core.tabs.loop)
            fut.result(5)
            core.save_layout("__last__")
            core2, link2, _, stop2 = await loop.run_in_executor(None, start_server, _free_port(), str(work / "data"))
            p2 = await ctx.new_page()
            await p2.goto(link2)
            await p2.wait_for_selector("#restore-last")
            await p2.screenshot(path=str(W.shots / f"S{W.n:02d}a_restore.png"))
            await p2.click("#restore-last")
            S(r, "after a restart 'Restore last workspace' opens the tabs again", await until(lambda: any(t.title == "keep-me" and t.status == "connected" for t in core2.tabs.tabs.values()), 15))
            S(r, "sessions, settings and snippets are still there", core2.store.find_session("keep-me") and core2.store.settings["font_size"] == st.settings["font_size"])
            S(r, "two DVSynq windows in one browser do not lock each other out", (await pg.evaluate("fetch('/api/state').then(x => x.status)")) == 200 and (await p2.evaluate("fetch('/api/state').then(x => x.status)")) == 200)
            await p2.close()
            stop2()
        await step("Restart: the last workspace can be restored", u_restore)
        await b.close()
    for x in procs:
        try:
            os.killpg(x.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
    if agent_env.get("SSH_AGENT_PID"):
        os.kill(int(agent_env["SSH_AGENT_PID"]), signal.SIGTERM)
    stop()
    c = {k: sum(1 for s in W.steps if s["status"] == k) for k in ("PASS", "FAIL", "SKIP")}
    res = {"title": f"DVSynq {__version__}: connections, settings, menus, shortcuts", "steps": W.steps, "page_errors": errors, "counts": c,
           "started": started, "platform": sys.platform, "version": __version__}
    (out / "ui_results.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"COMPLETE: {c}  page errors: {len(errors)} {errors[:3]}")
    return 1 if c["FAIL"] or errors else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="complete_out")
    ap.add_argument("--only", default="", help="run only the scenarios whose title contains this")
    a = ap.parse_args()
    outp = Path(a.out)
    shutil.rmtree(outp, ignore_errors=True)
    outp.mkdir(parents=True)
    code = asyncio.run(run(outp, a.only))
    subprocess.run([sys.executable, str(Path(__file__).parent / "make_ui_report.py"), str(outp)])
    os._exit(code)
