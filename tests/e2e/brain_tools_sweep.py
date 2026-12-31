"""Every tool of DVSynq Brain, called through the chat window with a scripted model, approved on the real card, and checked by its
effect on real servers and files. The suite ends with a check that no registered tool was left out.

    sudo bash tests/e2e/setup_sshd.sh && python tests/e2e/brain_tools_sweep.py --out tools_out
"""
from __future__ import annotations

import argparse
import asyncio
import gzip
import json
import os
import re
import shutil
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
os.environ.setdefault("DVSYNQ_UI", "minimal")                # the view of a new installation
from dvsynq_sweep import KUBE_STUB, real_kube  # noqa: E402
from run_e2e import jwt_token, prepare_host_files  # noqa: E402
from test_agent_chat import Model  # noqa: E402
from ui_sweep import PW, Sweep  # noqa: E402
from dvsynq import __version__  # noqa: E402
from dvsynq.__main__ import _free_port, start_server  # noqa: E402

HOME = Path("/home/opsuser")
SEARCH_PAGE = ('<html><body><a rel="nofollow" class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.net%2Fdocs">Example docs</a>'
               '<a class="result__snippet" href="#">How to fix it</a></body></html>')


async def until(fn, timeout=12.0, step=0.1):
    end = time.time() + timeout
    while time.time() < end:
        v = fn()
        v = await v if asyncio.iscoroutine(v) else v
        if v:
            return v
        await asyncio.sleep(step)
    return None


async def run(out: Path):
    from playwright.async_api import async_playwright
    started = time.strftime("%Y-%m-%d %H:%M:%S")
    prepare_host_files()
    if not real_kube():
        Path("/usr/local/bin/kubectl").write_text(KUBE_STUB)
        os.chmod("/usr/local/bin/kubectl", 0o755)
    with gzip.open(HOME / "logs/old.log.gz", "wt") as g:
        g.write("2026-12-01 ERROR archived problem\n")
    subprocess.run(["chown", "-R", "opsuser:opsuser", str(HOME)], check=False)
    work = Path(tempfile.mkdtemp(prefix="dt_tools_"))
    stub = work / "bin"
    stub.mkdir()
    for n in ("putty", "xdg-open"):
        (stub / n).write_text(f'#!/bin/sh\necho "{n} $@" >> {work}/launched.txt\n')
        (stub / n).chmod(0o755)
    xvfb = subprocess.Popen(["Xvfb", ":78", "-screen", "0", "800x600x24", "-ac"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    os.environ.update(PATH=f"{stub}:{os.environ['PATH']}", DISPLAY=":78")
    pc = work / "pc"
    pc.mkdir()
    (pc / "app.log").write_text("2026-12-20T10:00:00Z ERROR db timeout\n2026-12-20T10:00:01Z ERROR db timeout\n2026-12-20T10:00:02Z INFO ok\n")
    model = Model([])
    app = web.Application()
    app.router.add_post("/v1/chat/completions", model.chat)

    async def page(_):
        return web.Response(text="<html><title>Release notes</title><body><h1>Fix 7</h1><p>Port 8443</p></body></html>", content_type="text/html")
    app.router.add_get("/notes", page)

    async def ddg(_):
        return web.Response(text=SEARCH_PAGE, content_type="text/html")
    app.router.add_get("/ddg", ddg)
    runner = web.AppRunner(app, shutdown_timeout=0.1)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    base = f"http://127.0.0.1:{site._server.sockets[0].getsockname()[1]}"
    # the search engine is not reachable from a test machine: answer its address with a page in its format
    import aiohttp
    real_get = aiohttp.ClientSession.get

    def get(self, u, **k):
        return real_get(self, base + "/ddg" if "duckduckgo" in str(u) else u, **k)
    aiohttp.ClientSession.get = get
    W = Sweep(out)
    core, link, _, stop = await asyncio.get_running_loop().run_in_executor(None, start_server, _free_port(), str(work / "data"))
    st, W.core, S = core.store, core, W.chk
    st.update_settings({"confirm_close_tab": False, "ai": {"provider": "custom", "base_url": base + "/v1", "model": "m", "stream": False, "mask": True}})

    def ssh(name, **k):
        return st.upsert_session({**{"name": name, "folder": "Lab", "host": "127.0.0.1", "port": 2222, "username": "opsuser", "auth": "password", "save_password": True}, **k}, PW)
    errors: list[str] = []
    ok_tools: dict[str, int] = {}
    async with async_playwright() as p:
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        b = await (p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch())
        ctx = await held(await b.new_context(viewport={"width": 1500, "height": 920}))
        await ctx.grant_permissions(["clipboard-read", "clipboard-write"])
        W.pg = pg = await ctx.new_page()
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.on("dialog", lambda d: asyncio.ensure_future(d.accept()))
        await pg.goto(link)
        await pg.wait_for_selector("#agent-input", state="attached")
        await pg.wait_for_timeout(600)
        await W.js("showPanel('agent')")
        for n in ("ALPHA", "BRAVO"):
            s = ssh(n)
            await W.js(f"openSession('{s['id']}')")
            await until(lambda: any(t.title == n and t.status == "connected" for t in core.tabs.tabs.values()), 15)
        T = {t.title: t for t in core.tabs.tabs.values()}
        await W.js(f"activate('{T['ALPHA'].id}')")
        cards: list[str] = []

        async def tool(tool_, approve=True, **args):
            """One call through the chat; approves every card by clicking it. Returns the tool's result as the model sees it."""
            model.script = [{"calls": [(tool_, {**args, **({"reason": "test", "summary": "test"} if "command" in args else {})})]}, {"content": "done"}]
            n = len(model.requests)
            cards.clear()
            await W.js("panelVisible('agent') || showPanel('agent')")
            await pg.fill("#agent-input", f"use {tool_}")
            await pg.keyboard.press("Enter")
            end = time.time() + 90
            while time.time() < end:
                c = pg.locator(".approval:has([data-ok='1'])")
                if await c.count():
                    cards.append(await c.first.inner_text())
                    await pg.wait_for_timeout(60)
                    await c.first.locator(f"[data-ok='{1 if approve else 0}']:not([data-scope])").first.click()
                    await pg.wait_for_timeout(150)
                if len(model.requests) >= n + 2 and not core.agent.busy:
                    break
                await asyncio.sleep(0.08)
            m = next((x for x in reversed(model.requests[-1]) if x["role"] == "tool"), {"content": "{}"})
            txt = m["content"] if isinstance(m["content"], str) else json.dumps(m["content"])
            try:
                res = json.loads(txt)
            except ValueError:
                res = {"text": txt}
            if approve and not (isinstance(res, dict) and res.get("error")):
                ok_tools[tool_] = ok_tools.get(tool_, 0) + 1
            return res

        def dump(x):
            return x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)

        # ================================================================ sessions
        async def a_sessions(r):
            x = await tool("save_session", session={"name": "made-by-brain", "folder": "Lab/AI", "host": "192.0.2.50", "port": 2022, "username": "ops", "proxy": {"type": "http", "host": "px", "port": 3128, "username": "u", "password": "Pr0xy-Secret-9"}})
            S(r, "save_session creates it after approval", st.find_session("made-by-brain") and cards, dump(x)[:200])
            x = await tool("get_session", session="made-by-brain")
            S(r, "get_session returns the settings", x.get("port") == 2022, dump(x)[:200])
            S(r, "… without the proxy password", "Pr0xy-Secret-9" not in dump(x) and x["proxy"].get("has_password"), dump(x.get("proxy")))
            x = await tool("list_sessions", search="made-by")
            S(r, "list_sessions finds it", [s["name"] for s in x["sessions"]] == ["made-by-brain"], dump(x)[:200])
            await tool("create_folder", path="Lab/New")
            S(r, "create_folder", "Lab/New" in st.folders)
            core.store.upsert_identity({"name": "ops-id", "username": "ops", "auth": "password"}, "Id-Secret-1") if hasattr(core.store, "upsert_identity") else await W.js(
                "post('/api/identities', {name:'ops-id', username:'ops', auth:'password', password:'Id-Secret-1'})")
            x = await tool("list_identities")
            S(r, "list_identities: names, no secrets", "ops-id" in dump(x) and "Id-Secret-1" not in str(model.requests[-1]), dump(x)[:200])
            f = work / "ssh_config"
            f.write_text("Host imported-one\n  HostName 192.0.2.60\n  User ops\n")
            x = await tool("import_sessions", source="file", path=str(f))
            S(r, "import_sessions", st.find_session("imported-one"), dump(x)[:200])
            x = await tool("delete_session", approve=False, session="imported-one")
            S(r, "delete_session rejected: nothing is deleted", st.find_session("imported-one"))
            await tool("delete_session", session="imported-one")
            S(r, "delete_session after approval, on a red card", not st.find_session("imported-one") and "NOT SAFE" in cards[0], cards)
        await W.step("Tools: sessions, folders, vault list, import", a_sessions)

        async def a_tabs(r):
            x = await tool("list_tabs")
            S(r, "list_tabs", {"ALPHA", "BRAVO"} <= {t["title"] for t in x}, dump(x)[:200])
            n = len(core.tabs.tabs)
            await tool("open_session", session="BRAVO", reason="t")
            S(r, "open_session asks and opens", len(core.tabs.tabs) == n + 1 and cards)
            await tool("open_sessions", sessions=["ALPHA", "BRAVO"], reason="t")
            S(r, "open_sessions asks once and opens two", len(core.tabs.tabs) == n + 3 and len(cards) == 1)
            x = await tool("quick_connect", host="127.0.0.1", port=2222, username="opsuser", password=PW, reason="t")
            S(r, "quick_connect; the password is not on the card", len(core.tabs.tabs) == n + 4 and PW not in "".join(cards), dump(x)[:200])
            await tool("duplicate_tab", tab=T["ALPHA"].id)
            S(r, "duplicate_tab", len(core.tabs.tabs) == n + 5)
            extra = [i for i in core.tabs.tabs if i not in (T["ALPHA"].id, T["BRAVO"].id)]
            old = core.tabs.tabs[extra[0]].transport
            x = await tool("reconnect_tab", tab=extra[0])
            S(r, "reconnect_tab", await until(lambda: core.tabs.tabs[extra[0]].transport is not old and core.tabs.tabs[extra[0]].status == "connected"), dump(x)[:200])
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_tabs.png"))
            for i in extra:
                await tool("close_tab", tab=i)
            S(r, "close_tab", len(core.tabs.tabs) == n)
            await W.js(f"activate('{T['ALPHA'].id}')")
        await W.step("Tools: open, connect, duplicate, reconnect, close tabs", a_tabs)

        async def a_ui(r):
            b1 = T["BRAVO"]
            await tool("ui_action", action="rename_tab", tab=b1.id, value="BRAVO-x")
            S(r, "rename_tab", b1.title == "BRAVO-x")
            await tool("ui_action", action="rename_tab", tab=b1.id, value="BRAVO")
            await tool("ui_action", action="color_tab", tab=b1.id, value="#ff8800")
            S(r, "color_tab", b1.color == "#ff8800")
            for v in ("grid", "split-v", "split-h", "tabs"):
                await tool("ui_action", action="set_view", value=v)
                S(r, "set_view " + v, await until(lambda: W.js(f"S.view === '{v}'"), 3))
            await tool("ui_action", action="show_panel", value="tunnels")
            S(r, "show_panel", await until(lambda: W.js("panelVisible('tunnels')"), 3))
            await tool("ui_action", action="dock_panel", value="tunnels:float")
            S(r, "dock_panel float", await until(lambda: W.js("!!document.querySelector('.fwin[data-pid=tunnels], #floats [data-pid=tunnels]')"), 3))
            await tool("ui_action", action="hide_panel", value="tunnels")
            S(r, "hide_panel", await until(lambda: W.js("!panelVisible('tunnels')"), 3))
            await tool("ui_action", action="focus_mode")
            S(r, "focus_mode", await until(lambda: W.js("!!L.focus"), 3))
            await W.js("L.focus && toggleFocus()")
            await tool("ui_action", action="open_sftp", tab=T["ALPHA"].id)
            S(r, "open_sftp", await until(lambda: W.js("panelVisible('sftp')"), 5))
            await tool("ui_action", action="find_all", value="opsuser")
            S(r, "find_all opens the result list", await until(lambda: W.js("panelVisible('search')"), 5))
            await tool("ui_action", action="focus_tab", tab=b1.id)
            S(r, "focus_tab", await until(lambda: W.js(f"S.active === '{b1.id}'"), 3))
            await tool("ui_action", action="reset_layout")
            await pg.wait_for_timeout(400)
            S(r, "reset_layout", not await W.js("panelVisible('search')"))
            await W.js(f"showPanel('agent'); activate('{T['ALPHA'].id}')")
            await tool("notify", message="Hello from the test", level="ok")
            for _ in range(30):                              # the message comes over the event channel, a moment after the tool has answered
                if await pg.locator(".toast", has_text="Hello from the test").count():
                    break
                await pg.wait_for_timeout(100)
            S(r, "notify shows a message", "Hello from the test" in " ".join(await pg.locator(".toast").all_inner_texts()))
        await W.step("Tools: drive the window (views, panels, tabs, notification)", a_ui)

        # ================================================================ commands
        async def a_cmd(r):
            a1, b1 = T["ALPHA"], T["BRAVO"]
            x = await tool("run_command", command="echo RUN_$((20+3))")
            S(r, "run_command: approved, visible in the terminal, output returned", "RUN_23" in dump(x) and "RUN_23" in W.lines(a1.id) and cards, dump(x)[:200])
            x = await tool("run_command", approve=False, command="touch /tmp/never-made")
            S(r, "rejected command does not run", not Path("/tmp/never-made").exists() and "touch" not in W.lines(a1.id))
            x = await tool("run_on_many", command="hostname", tabs=[a1.id, b1.id])
            S(r, "run_on_many: both tabs on the card, both results", all(n in cards[0] for n in ("ALPHA", "BRAVO")) and "hostname" in W.lines(b1.id), dump(x)[:200])
            await tool("select_tabs", tabs=[a1.id, b1.id], mode="type")
            S(r, "select_tabs switches multi-tab mode on", await until(lambda: W.js("S.multiTab"), 3))
            await tool("select_tabs", none=True, mode="off")
            await tool("send_keys", text="echo KEYS_$((30+3))")
            S(r, "send_keys types into the terminal", await W.wait_text(a1.id, "KEYS_33"))
            await tool("send_keys", text="echo NOENTER", enter=False)
            S(r, "send_keys without Enter only types", "NOENTER" in W.lines(a1.id) and cards)
            await tool("send_keys", text="\\x03", enter=False)
            core.tabs.loop.call_soon_threadsafe(core.tabs.write, a1, "\x03")
            x = await tool("read_terminal", grep="KEYS_33")
            S(r, "read_terminal with a filter", "KEYS_33" in dump(x), dump(x)[:200])
            core.tabs.loop.call_soon_threadsafe(core.tabs.write, a1, "sleep 2; echo LATER_$((40+4))\r")
            x = await tool("wait_for_output", pattern="LATER_44", timeout=15)
            S(r, "wait_for_output", "LATER_44" in W.lines(a1.id) and not x.get("timed_out"), dump(x)[:200])
            x = await tool("search_tabs", pattern="RUN_\\d+")
            S(r, "search_tabs", "RUN_23" in dump(x), dump(x)[:200])
            core.tabs.loop.call_soon_threadsafe(core.tabs.write, b1, "echo ONLY-BRAVO\r")
            await W.wait_text(b1.id, "ONLY-BRAVO")
            x = await tool("compare_tabs", tab_a=a1.id, tab_b=b1.id)
            S(r, "compare_tabs shows the difference", "ONLY-BRAVO" in dump(x), dump(x)[:300])
            x = await tool("run_local_command", command="echo PC_$((50+5))")
            loc = next((t for t in core.tabs.tabs.values() if t.session["protocol"] == "local"), None)
            S(r, "run_local_command opens a visible local terminal", "PC_55" in dump(x) and loc and "PC_55" in W.lines(loc.id), dump(x)[:200])
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_local.png"))
            if loc:
                await W.js(f"tabAction('{loc.id}','close')")
            await W.js(f"activate('{a1.id}')")
        await W.step("Tools: commands, keys, reading, waiting, comparing", a_cmd)

        async def a_text(r):
            jwt = "eyJhbGciOiJub25lIn0.eyJzdWIiOiJqYW5lIn0."
            CASES = [("sort", "b\na\nc", "", "a\nb\nc"), ("sort_desc", "b\na\nc", "", "c\nb\na"), ("sort_numeric", "10\n9\n1", "", "1\n9\n10"), ("unique", "a\nb\na", "", "a\nb"), ("count_dupes", "a\nb\na", "", "2"),
                     ("remove_blank", "a\n\nb", "", "a\nb"), ("trim", "  a  \nb ", "", "a\nb"), ("reverse", "a\nb", "", "b\na"), ("number_lines", "a\nb", "", "1"), ("upper", "ab", "", "AB"), ("lower", "AB", "", "ab"),
                     ("b64encode", "hello", "", "aGVsbG8="), ("b64decode", "aGVsbG8=", "", "hello"), ("urlencode", "a b&c", "", "a%20b%26c"), ("urldecode", "a%20b", "", "a b"), ("json_pretty", '{"a":1}', "", '"a": 1'),
                     ("json_minify", '{ "a" : 1 }', "", '{"a":1}'), ("jwt_decode", jwt, "", "jane"), ("epoch_to_date", "1700000000", "", "2023-11-14"), ("sha256", "abc", "", "ba7816bf"), ("strip_ansi", "\x1b[31mred\x1b[0m", "", "red"),
                     ("extract_ips", "x 192.0.2.7 y", "", "192.0.2.7"), ("extract_urls", "see https://example.net/a b", "", "https://example.net/a"), ("extract_errors", "ok\nERROR bad\nok", "", "ERROR bad"),
                     ("extract_pods", "shop   web-7d9f8c6b5-abcde   1/1   Running", "", "web-7d9f8c6b5-abcde"), ("column", "a b c\nd e f", "2", "b\ne"), ("grep", "one\ntwo", "tw", "two"), ("grep_v", "one\ntwo", "tw", "one"),
                     ("replace", "aXa", "X=>Y", "aYa"), ("stats", "a b\nc", "", "2")]
            bad = []
            for i, (op, text, arg, want) in enumerate(CASES):
                x = await tool("text_transform", op=op, text=text, arg=arg)
                if want not in dump(x).replace("\\n", "\n").replace('\\"', '"'):
                    bad.append((op, want, dump(x)[:120]))
            S(r, f"text_transform: {len(CASES)} operations with known results", not bad, bad)
            x = await tool("jwt_decode", token=jwt_token())
            S(r, "jwt_decode", "opsuser.ops" in dump(x) and "prod-admin" in dump(x), dump(x)[:300])
        await W.step("Tools: text operations and token decoder", a_text)

        # ================================================================ logs, Kubernetes, network
        async def a_logs(r):
            x = await tool("find_logs", directory=str(HOME / "logs"))
            S(r, "find_logs", "shop-files.log" in dump(x), dump(x)[:200])
            x = await tool("tail_log", path=str(HOME / "logs/shop-files.log"), grep="ERROR")
            S(r, "tail_log with a filter", dump(x).count("disk quota") >= 3 and "housekeeping job" not in dump(x), dump(x)[:300])
            x = await tool("tail_log", path=str(HOME / "logs/old.log.gz"))
            S(r, "tail_log reads .gz", "archived problem" in dump(x), dump(x)[:200])
            x = await tool("search_logs", pattern="schema version", paths=str(HOME / "logs"))
            S(r, "search_logs", "svc-b.log" in dump(x), dump(x)[:200])
            x = await tool("log_digest", path=str(HOME / "logs/shop-files.log"))
            S(r, "log_digest counts levels and finds the top error", "disk quota" in dump(x) and re.search(r'"ERROR": ?3', dump(x)), dump(x)[:300])
            x = await tool("cert_check", paths=str(HOME / "certs"), days=30)
            S(r, "cert_check: one certificate is due", "prod-ingress" in dump(x) and re.search(r'"days_left": ?(9|10)\b', dump(x)), dump(x)[:400])
            x = await tool("trace_id", value="req-7f3a9c", paths=str(HOME / "logs"))
            d = dump(x)
            S(r, "trace_id: one timeline over two services", d.find("received") < d.find("forwarded") < d.find("rejected") and "svc-a" in d, d[:300])
            await tool("settings", patch={"log_all_sessions": False})
            core.tabs.loop.call_soon_threadsafe(core.tabs.start_log, T["ALPHA"])
            await tool("run_command", command="echo TRANSCRIPT_1")
            core.tabs.loop.call_soon_threadsafe(core.tabs.stop_log, T["ALPHA"])
            await asyncio.sleep(0.3)
            x = await tool("session_logs")
            n = re.search(r'"file": ?"([^"]+\.log)"', dump(x))
            x = await tool("session_logs", name=n[1] if n else "", grep="TRANSCRIPT")
            S(r, "session_logs lists and reads DVSynq's own logs", n and "TRANSCRIPT_1" in dump(x), dump(x)[:200])
        await W.step("Tools: logs, digest, certificates, request tracing", a_logs)

        async def a_k8s(r):
            x = await tool("k8s_health", namespace="prod-demo")
            S(r, "k8s_health finds the failing pod", "crashy" in dump(x), dump(x)[:300])
            S(r, "the kubectl command was shown on a card first", cards and "kubectl" in cards[0])
            x = await tool("k8s_logs", namespace="prod-demo", pod="crashy", previous=True)
            S(r, "k8s_logs --previous shows the cause", "postgres-db" in dump(x), dump(x)[:300])
        await W.step("Tools: Kubernetes health and pod logs", a_k8s)

        async def a_net(r):
            x = await tool("net_tool", tool="tcp_check", host="127.0.0.1", port=2222)
            S(r, "tcp_check, after approval", "true" in dump(x).lower() and cards, dump(x)[:200])
            x = await tool("net_tool", tool="port_scan", host="127.0.0.1", ports="2222-2224")
            S(r, "port_scan", "2224" in dump(x), dump(x)[:200])
            x = await tool("net_tool", tool="dns", host="localhost")
            S(r, "dns", "127.0.0.1" in dump(x), dump(x)[:200])
            x = await tool("net_tool", tool="find_free_port", port=30000)
            S(r, "find_free_port", re.search(r"\b3\d{4}\b", dump(x)), dump(x)[:200])
            port = _free_port()
            x = await tool("save_tunnel", type="L", session="ALPHA", listen_port=port, dest_host="127.0.0.1", dest_port=2222, name="ai-tunnel")
            t = next((t for t in st.tunnels if t.get("name") == "ai-tunnel"), None)

            async def banner():
                try:
                    rd, wr = await asyncio.open_connection("127.0.0.1", port)
                    data = await asyncio.wait_for(rd.read(20), 5)
                    wr.close()
                    return data
                except (OSError, asyncio.TimeoutError):
                    return b""
            S(r, "save_tunnel: real traffic goes through it", t and (await banner()).startswith(b"SSH-2.0"), dump(x)[:200])
            x = await tool("list_tunnels")
            S(r, "list_tunnels", "ai-tunnel" in dump(x))
            await tool("tunnel_control", id=t["id"], action="stop")
            S(r, "tunnel_control stop", await banner() == b"")
            import socket
            blocker = socket.create_server(("127.0.0.1", port))
            x = await tool("tunnel_control", id=t["id"], action="start")
            x = await tool("diagnose_tunnel", id=t["id"])
            S(r, "diagnose_tunnel: the port is in use", str(port) in dump(x) and "use" in dump(x), dump(x)[:300])
            fix = next((f for f in x.get("fixes", []) if f.get("patch") or not f.get("command")), None)
            x = await tool("apply_tunnel_fix", id=t["id"], fix_id=fix["id"] if fix else "")
            t = next(t for t in st.tunnels if t.get("name") == "ai-tunnel")
            port2, port = t["listen_port"], t["listen_port"]
            S(r, "apply_tunnel_fix: another port, traffic works again", port2 != blocker.getsockname()[1] and (await banner()).startswith(b"SSH-2.0"), dump(x)[:300])
            blocker.close()
            await tool("tunnel_control", id=t["id"], action="delete")
            S(r, "tunnel_control delete", not any(t.get("name") == "ai-tunnel" for t in st.tunnels))
        await W.step("Tools: network checks, tunnels, Tunnel Doctor and fix", a_net)

        # ================================================================ files
        async def a_files(r):
            x = await tool("sftp_list", path=str(HOME / "logs"))
            S(r, "sftp_list, after approval", "shop-files.log" in dump(x) and cards, dump(x)[:200])
            x = await tool("sftp_read", path=str(HOME / "logs/svc-a.log"))
            S(r, "sftp_read", "req-7f3a9c" in dump(x))
            f = HOME / "uploads/ai.conf"
            await tool("sftp_write", path=str(f), content="v=1\n")
            await tool("sftp_write", path=str(f), content="v=2\n")
            S(r, "sftp_write keeps a backup of the old file", f.read_text() == "v=2\n" and any(p.read_text() == "v=1\n" for p in f.parent.glob("ai.conf*") if p != f), [p.name for p in f.parent.iterdir()])
            up = pc / "tree"
            (up / "sub").mkdir(parents=True)
            (up / "a.txt").write_text("A")
            (up / "sub/b.txt").write_text("B")
            x = await tool("transfer_files", direction="upload", paths=[str(up)], dest=str(HOME / "uploads"))
            S(r, "transfer_files uploads a folder", (HOME / "uploads/tree/sub/b.txt").read_text() == "B", dump(x)[:200])
            dn = work / "dn"
            dn.mkdir()
            x = await tool("transfer_files", direction="download", paths=[str(HOME / "uploads/tree")], dest=str(dn))
            S(r, "transfer_files downloads a folder", (dn / "tree/a.txt").read_text() == "A", dump(x)[:200])
            x = await tool("sftp_transfer", direction="download", remote=str(HOME / "logs/svc-a.log"), local=str(dn))
            S(r, "sftp_transfer download", any("req-7f3a9c" in p.read_text() for p in dn.rglob("svc-a.log*")) or "svc-a.log" in dump(x), dump(x)[:200])
            x = await tool("sftp_transfer", direction="upload", local=str(up / "a.txt"), remote=str(HOME / "uploads/a-up.txt"))
            S(r, "sftp_transfer upload", (HOME / "uploads/a-up.txt").exists(), dump(x)[:200])
            d1 = HOME / "uploads/aidir"
            await tool("sftp_manage", action="mkdir", path=str(d1))
            S(r, "sftp_manage mkdir", d1.is_dir())
            await tool("sftp_manage", action="rename", path=str(HOME / "uploads/a-up.txt"), new_path=str(d1 / "moved.txt"))
            S(r, "sftp_manage rename", (d1 / "moved.txt").exists())
            await tool("sftp_manage", action="chmod", path=str(d1 / "moved.txt"), new_path="600")
            S(r, "sftp_manage chmod", oct((d1 / "moved.txt").stat().st_mode)[-3:] == "600")
            await tool("sftp_manage", action="delete", path=str(d1 / "moved.txt"))
            await tool("sftp_manage", action="rmdir", path=str(d1))
            S(r, "sftp_manage delete and rmdir, on red cards", not d1.exists() and "NOT SAFE" in cards[0], cards)
        await W.step("Tools: files on the server (SFTP) and copies both ways", a_files)

        async def a_pc(r):
            x = await tool("known_folders")
            S(r, "known_folders", "ownloads" in dump(x), dump(x)[:200])
            x = await tool("find_files", pattern="*.log", folder=str(pc))
            S(r, "find_files", "app.log" in dump(x), dump(x)[:200])
            x = await tool("inspect_path", path=str(pc / "app.log"))
            S(r, "inspect_path", "size" in dump(x), dump(x)[:200])
            x = await tool("read_local_file", path=str(pc / "app.log"), grep="ERROR")
            S(r, "read_local_file with a filter", dump(x).count("db timeout") == 2 and "INFO" not in dump(x), dump(x)[:200])
            f = pc / "new.txt"
            await tool("write_local_file", path=str(f), content="one")
            x = await tool("write_local_file", path=str(f), content="two")
            S(r, "write_local_file does not overwrite by itself", f.read_text() == "one" and "exists" in dump(x), dump(x))
            await tool("write_local_file", path=str(f), content="two", overwrite=True)
            S(r, "… and keeps a copy when it may", f.read_text() == "two" and any(".bak" in p.name for p in pc.iterdir()))
        await W.step("Tools: files on this PC", a_pc)

        async def a_att(r):
            from PIL import Image
            Image.new("RGB", (40, 30), (200, 30, 30)).save(pc / "red.png")
            await pg.set_input_files("#agent-file", [str(pc / "app.log"), str(pc / "red.png")])
            await pg.wait_for_selector("#agent-atts >> text=red.png")
            x = await tool("list_attachments")
            items = x if isinstance(x, list) else next((v for v in x.values() if isinstance(v, list)), [])
            by = {i["name"]: i["id"] for i in items}
            S(r, "list_attachments", {"app.log", "red.png"} <= set(by), dump(x)[:200])
            x = await tool("read_attachment", id=by["app.log"], grep="ERROR")
            S(r, "read_attachment", "db timeout" in dump(x))
            x = await tool("attachment_digest", id=by["app.log"])
            S(r, "attachment_digest", re.search(r'"ERROR": ?2', dump(x)), dump(x)[:200])
            x = await tool("view_image", id=by["red.png"])
            S(r, "view_image gives the picture to the model", "image_url" in str(model.requests[-1]) or "data:image" in str(model.requests[-1]) or x.get("ocr") is not None, dump(x)[:200])
            x = await tool("upload_attachment", id=by["app.log"], remote_path=str(HOME / "uploads") + "/")
            S(r, "upload_attachment", (HOME / "uploads/app.log").exists(), dump(x)[:200])
            sv = work / "saved"
            sv.mkdir()
            x = await tool("save_attachment", id=by["app.log"], path=str(sv))
            S(r, "save_attachment", any(p.name.startswith("app") for p in sv.iterdir()), dump(x)[:200])
            x = await tool("screen_capture", view=False)
            S(r, "screen_capture, after approval", x.get("size") == [800, 600] and cards, dump(x)[:200])
        await W.step("Tools: attachments, pictures, screen", a_att)

        # ================================================================ automation, knowledge
        async def a_flow(r):
            await tool("snippets", action="save", name="AI snip", command="echo SN_{{n}}", folder="AI")
            S(r, "snippets save and list", "AI snip" in dump(await tool("snippets", action="list")))
            await tool("snippets", action="run", name="AI snip", values={"n": "77"})
            S(r, "snippets run with a value", await W.wait_text(T["ALPHA"].id, "SN_77"), cards)
            await tool("macros", action="record")
            core.tabs.loop.call_soon_threadsafe(core.tabs.write, T["ALPHA"], "echo MC_$((60+6))\r")
            await W.wait_text(T["ALPHA"].id, "MC_66")
            await tool("macros", action="stop", name="ai-mac")
            S(r, "macros record, stop, list", "ai-mac" in dump(await tool("macros", action="list")))
            n = W.lines(T["ALPHA"].id).count("MC_66")
            x = await tool("macros", action="play", name="ai-mac")
            S(r, "macros play", await until(lambda: W.lines(T["ALPHA"].id).count("MC_66") > n), dump(x)[:200])
            code = "dt.log('SCRIPT-SAYS ' + str(6*7))\n"
            await tool("scripts", action="write", name="ai.py", code=code)
            S(r, "scripts write, list, read", "ai.py" in dump(await tool("scripts", action="list")) and "SCRIPT-SAYS" in dump(await tool("scripts", action="read", name="ai.py")))
            x = await tool("scripts", action="run", name="ai.py")
            S(r, "scripts run", "SCRIPT-SAYS 42" in dump(x), dump(x)[:200])
            await tool("layouts", action="save", name="ai-layout")
            S(r, "layouts save, list", "ai-layout" in dump(await tool("layouts", action="list")))
            n = len(core.tabs.tabs)
            x = await tool("layouts", action="load", name="ai-layout")
            S(r, "layouts load asks before it opens the tabs", cards and await until(lambda: len(core.tabs.tabs) > n), dump(x)[:200])
            for i in [i for i in core.tabs.tabs if i not in (T["ALPHA"].id, T["BRAVO"].id)]:
                await W.js(f"tabAction('{i}','close')")
            await until(lambda: len(core.tabs.tabs) == 2)
            await W.js(f"setView('tabs'); activate('{T['ALPHA'].id}')")
            await tool("settings", patch={"font_size": 15})
            S(r, "settings change", st.settings["font_size"] == 15)
            x = await tool("settings", patch={"ai": {"mode": "auto", "mask": False}})
            S(r, "settings: the AI cannot change its own permissions", st.settings["ai"]["mode"] == "ask" and st.settings["ai"].get("mask") is True, dump(x)[:200])
            x = await tool("settings")
            S(r, "settings read, no key", "font_size" in dump(x) and "api_key\": \"" not in dump(x), dump(x)[:100])
            await tool("launch_external", target="putty", session="ALPHA")
            S(r, "launch_external, after approval", cards and await until(lambda: "putty -ssh" in (work / "launched.txt").read_text() if (work / "launched.txt").exists() else False))
        await W.step("Tools: snippets, macros, scripts, layouts, settings, programs", a_flow)

        async def a_kb(r):
            x = await tool("kb_save", title="Quota full on the file server", content="Symptom: disk quota exceeded. Fix: `sudo setquota -u ftp 0 0 0 0 /data`", tags=["quota"])
            S(r, "kb_save", not x.get("error"), dump(x)[:200])
            x = await tool("kb_search", query="disk quota exceeded")
            S(r, "kb_search finds the saved fix", "setquota" in dump(x), dump(x)[:300])
            doc = re.search(r'"doc": ?"([^"]+)"', dump(x))
            x = await tool("kb_read", doc=doc[1] if doc else "")
            S(r, "kb_read", "setquota" in dump(x) or not x.get("error"), dump(x)[:200])
            x = await tool("create_mop", mop={"title": "AI MOP", "steps": [{"title": "Look", "commands": ["uptime"]}]}, formats=["txt", "md"])
            S(r, "create_mop writes the files and files it in Memory", list((st.root / "documents").glob("*AI*MOP*")) and "memory" in dump(x), dump(x)[:200])
            x = await tool("validate_mop", text="# AI MOP\n\n## Steps\n```bash\nsystemctl restart nginx\n```\n")
            S(r, "validate_mop finds the missing rollback", "no-rollback" in dump(x), dump(x)[:200])
            x = await tool("create_cheatsheet", cheatsheet={"title": "AI Sheet", "sections": [{"title": "A", "items": [{"command": "uptime", "description": "load"}]}]}, formats=["md"])
            S(r, "create_cheatsheet", list((st.root / "documents").glob("*AI*heet*")), dump(x)[:200])
            x = await tool("html_report", title="AI Report", sections=[{"heading": "Pods", "table": {"columns": ["pod"], "rows": [["<script>x</script>"]]}, "status": "crit"}])
            f = next(iter((st.root / "documents").glob("*AI*eport*.html")), None)
            S(r, "html_report; text cannot become code", f and "<script>x" not in f.read_text(), dump(x)[:200])
            x = await tool("command_history", query="RUN_")
            S(r, "command_history searches the saved history", "RUN_" in dump(x), dump(x)[:300])
            x = await tool("commands_run", limit=50)
            S(r, "commands_run lists this chat's commands for a MOP", "hostname" in dump(x), dump(x)[:300])
        await W.step("Tools: knowledge base, documents, history", a_kb)

        async def a_web(r):
            x = await tool("fetch_url", url=base + "/notes")
            S(r, "... after a question: the address is in the own network and was not named by the user", cards and "in your network" in cards[0], cards)
            S(r, "fetch_url reads a page as text", x.get("title") == "Release notes" and "Port 8443" in x.get("text", ""), dump(x)[:200])
            x = await tool("web_search", query="error 7")
            S(r, "web_search reads the result list (recorded page; the search site is not reachable here)", "https://example.net/docs" in dump(x), dump(x)[:200])
        await W.step("Tools: read a web page, web search", a_web)

        async def a_all(r):
            names = set(core.agent.tools)
            missing = names - set(ok_tools)
            S(r, f"all {len(names)} tools of the running app were used with success", not missing, sorted(missing))
        await W.step("Check: no tool was left out", a_all, shot=False)
        await b.close()
    xvfb.terminate()
    aiohttp.ClientSession.get = real_get
    stop()
    c = {k: sum(1 for s in W.steps if s["status"] == k) for k in ("PASS", "FAIL", "SKIP")}
    res = {"title": f"DVSynq {__version__}: every tool of the AI assistant", "steps": W.steps, "page_errors": errors, "counts": c, "started": started, "platform": sys.platform, "version": __version__}
    (out / "ui_results.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"TOOLS: {c}  page errors: {len(errors)} {errors[:3]}")
    return 1 if c["FAIL"] or errors else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="tools_out")
    outp = Path(ap.parse_args().out)
    shutil.rmtree(outp, ignore_errors=True)
    outp.mkdir(parents=True)
    code = asyncio.run(run(outp))
    subprocess.run([sys.executable, str(Path(__file__).parent / "make_ui_report.py"), str(outp)])
    os._exit(code)
