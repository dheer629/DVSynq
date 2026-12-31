"""DevOps features: command deck, Ctrl + click on output, tables and JSON, production question, timing, Kubernetes context, jumping. Real browser, real SSH.

    sudo bash tests/e2e/setup_sshd.sh && python tests/e2e/devops_sweep.py --out devops_out
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for d in (ROOT / "tests", Path(__file__).resolve().parent, ROOT):
    sys.path.insert(0, str(d))

os.environ.setdefault("DVSYNQ_UI", "minimal")                # the view of a new installation
from hold import held  # noqa: E402
from ui_sweep import PW, Sweep, evidence_shots  # noqa: E402
from dvsynq import __version__  # noqa: E402
from dvsynq.__main__ import _free_port, start_server  # noqa: E402

async def run(out: Path):
    from playwright.async_api import async_playwright
    W, loop = Sweep(out), asyncio.get_running_loop()
    data = tempfile.mkdtemp(prefix="dt_devops_")
    core, link, _, stop = await loop.run_in_executor(None, start_server, _free_port(), data)
    st, W.core, S = core.store, core, W.chk
    async with async_playwright() as p:
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        b = await (p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch())
        ctx = await held(await b.new_context(viewport={"width": 1600, "height": 940}))
        await ctx.grant_permissions(["clipboard-read", "clipboard-write"])
        W.pg = pg = await ctx.new_page()
        js = pg.evaluate
        errors: list[str] = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        dialogs: list[str] = []
        accept = [True]

        async def on_dialog(d):
            dialogs.append(d.message)
            await (d.accept(*(["yes"] if d.type == "prompt" else [])) if accept[0] else d.dismiss())
        pg.on("dialog", lambda d: asyncio.ensure_future(on_dialog(d)))
        await pg.goto(link)
        await pg.wait_for_timeout(1000)
        tabs = []
        for n in ("LONDON", "OSLO"):
            s = st.upsert_session({"name": n, "folder": "Shop", "host": "127.0.0.1", "port": 2222, "username": "opsuser", "auth": "password", "save_password": True}, PW)
            tabs.append(await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(core.tabs.open(dict(s), PW), core.tabs.loop)))
        A, B = tabs
        core.broadcast_sessions()

        async def until(fn, t=15):
            for _ in range(int(t / 0.1)):
                v = fn()
                if asyncio.iscoroutine(v):
                    v = await v
                if v:
                    return v
                await asyncio.sleep(0.1)
            return False
        assert await until(lambda: all(t.status == "connected" for t in tabs))
        await pg.wait_for_timeout(1200)

        async def pic(n):
            await pg.wait_for_timeout(200)
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}{n}.png"))

        async def term(t=A):
            await js(f"activate('{t.id}')")
            await pg.click(".tw.active .xterm")

        async def clear():
            await term()
            await pg.keyboard.press("Control+c")
            await pg.keyboard.type("clear\n")
            await pg.wait_for_timeout(400)

        async def line():
            return (await js("cursorLine(S.tabs.get(S.active)).text")).strip()

        async def show(text, name):
            """Print a file with this text, as a command would."""
            f = Path("/tmp") / f"dvs_{name}.txt"
            f.write_text(text, encoding="utf-8")
            f.chmod(0o644)
            await clear()
            await pg.keyboard.type(f"cat {f}\n")
            await pg.wait_for_timeout(600)

        async def click_on(word, ctrl=True):
            box = await js("""w => { const r = [...document.querySelectorAll('.tw.active .xterm-rows > div')].find(d => d.textContent.includes(w)); if (!r) return null;
                const t = S.tabs.get(S.active).term, i = r.textContent.indexOf(w), b = document.querySelector('.tw.active .xterm-screen').getBoundingClientRect(), q = r.getBoundingClientRect(); return { x: b.left + (i + 2.5) * b.width / t.cols, y: q.top + q.height / 2 }; }""", word)
            await pg.mouse.move(box["x"] - 9, box["y"])
            await pg.mouse.move(box["x"], box["y"], steps=3)
            await pg.wait_for_timeout(250)
            if ctrl:
                await pg.keyboard.down("Control")
            await pg.mouse.click(box["x"], box["y"])
            if ctrl:
                await pg.keyboard.up("Control")
            await pg.wait_for_timeout(350)

        async def items():
            return await js("document.querySelector('#ctxmenu').classList.contains('hidden') ? [] : [...document.querySelectorAll('#ctxmenu > div')].map(x => x.textContent.trim())")

        async def toasts():
            return await js("[...document.querySelectorAll('.toast')].map(t => t.innerText).join(' | ')")

        PODS = """NAMESPACE     NAME                        READY   STATUS             RESTARTS        AGE
shop          checkout-6f7c9d5b8-q4x2n    0/1     CrashLoopBackOff   17 (2m11s ago)   14m
shop          web-5b8d7f9c46-hx6rp        1/1     Running            0               3d4h
payments      ledger-0                    1/1     Running            2 (5h ago)      21d
kube-system   coredns-66bc5c9577-8fpzv    1/1     Running            0               90m
"""

        async def s_deck(r):
            await show(PODS, "pods")
            await pg.keyboard.press("Control+Shift+Q")
            S(r, "Ctrl+Shift+Q opens the deck with more than 150 commands", await pg.locator("#dk-list .dk-i").count() >= 150, await pg.locator("#dk-list .dk-i").count())
            await pg.keyboard.type("previous restart log")
            await pg.wait_for_timeout(300)
            S(r, "typing words finds the command", "before the restart" in await pg.inner_text(".dk-i.sel"), await pg.inner_text(".dk-i.sel"))
            opts = await js("[...document.querySelectorAll('#dk-l-pod option')].map(o => o.value)")
            S(r, "the pods on the screen are offered, also one without a hash in its name", {"checkout-6f7c9d5b8-q4x2n", "ledger-0", "web-5b8d7f9c46-hx6rp"} <= set(opts), opts)
            S(r, "... and the namespaces", {"shop", "payments", "kube-system"} <= set(await js("[...document.querySelectorAll('#dk-l-ns option')].map(o => o.value)")))
            await pg.fill("[data-f=pod]", "checkout-6f7c9d5b8-q4x2n")
            await pg.fill("[data-f=ns]", "shop")
            await pg.wait_for_timeout(300)
            want = "kubectl -n shop logs checkout-6f7c9d5b8-q4x2n --previous --tail=200"
            S(r, "the exact command is shown, with its colour", await pg.inner_text("#dk-prev") == want and "SAFE" in await pg.inner_text("#dk-risk"), await pg.inner_text("#dk-prev"))
            await pic("a_deck")
            sent = A.bytes_out
            await pg.press("[data-f=ns]", "Enter")
            await pg.wait_for_timeout(500)
            S(r, "Enter types it at the prompt ...", (await line()).endswith(want), await line())
            S(r, "... and does not run it", A.bytes_out - sent == len(want), A.bytes_out - sent)
            await js("typeCommand('echo SECOND')")
            await pg.wait_for_timeout(200)
            S(r, "with text at the prompt a second command is copied, not mixed in", "copied" in await toasts() and "SECOND" not in await line() and await js("navigator.clipboard.readText()") == "echo SECOND")
            await clear()
            await js("typeCommand('echo a\\nrm -rf x\\r')")
            await pg.wait_for_timeout(300)
            S(r, "line breaks never get through", (await line()).endswith("echo a rm -rf x"), await line())
            await clear()
            await pg.keyboard.press("Control+Shift+Q")
            await pg.fill("#dk-q", "delete a pod")
            await pg.wait_for_timeout(300)
            S(r, "a command that destroys is red", "NOT SAFE" in await pg.inner_text("#dk-risk"))
            await pg.fill("#dk-q", "search in all files")
            await pg.fill("[data-f=path]", "/tmp/my dir; reboot")
            await pg.fill("[data-f=text]", "it's $(id)")
            got = await pg.inner_text("#dk-prev")
            p = await loop.run_in_executor(None, lambda: subprocess.run(["bash", "-c", "f() { printf '%s|' \"$@\"; }; " + got.replace("grep", "f", 1)], capture_output=True, text=True).stdout)
            S(r, "odd characters stay text for the shell", p == "-rn|it's $(id)|/tmp/my dir; reboot|", (got, p))
            await js("S.state.snippets.push({ id: 'mine', name: 'My own', command: 'uptime', folder: '' }); saveSnippets()")
            await until(lambda: asyncio.sleep(0, bool(st.snippets)), 5)
            before = [x["name"] for x in st.snippets]
            await pg.click(".mf >> text=Save as snippet")
            S(r, "Save as snippet adds one and keeps all others", before and await until(lambda: asyncio.sleep(0, [x["name"] for x in st.snippets] == before + ["Search in all files of a folder"]), 5), (before, st.snippets[-1:]))
            await pg.keyboard.press("Control+Shift+Q")
            await pg.click("#dk-areas [data-a=Network]")
            S(r, "the area buttons narrow the list", 10 <= await pg.locator("#dk-list .dk-i").count() <= 20)
            await W.close_modal()
        await W.step("Command deck", s_deck)

        async def s_click(r):
            await show(PODS, "pods")
            await click_on("ledger-0")
            m = await items()
            S(r, "Ctrl + click on a pod: commands for it", m[:1] == ["Copy ledger-0"] and any("Describe a pod" in x for x in m) and any(x.startswith("🔴") and "Delete" in x for x in m), m)
            await pic("a_menu")
            await pg.locator("#ctxmenu > div").filter(has_text="Describe a pod").click()
            await pg.wait_for_timeout(400)
            S(r, "the namespace of its line is used", (await line()).endswith("kubectl -n payments describe pod ledger-0"), await line())
            await show(PODS, "pods")
            await click_on("ledger-0", ctrl=False)
            S(r, "a normal click opens nothing", not await items())
            await show("nginx.service loaded failed\nconnect to 192.0.2.44:8443 failed\nsee /var/log/nginx/error.log for more\nimage registry.example.net/shop/web:4.12.0 pulled\nhttps://example.net/a/b\n", "mix")
            for word, copy, has in (("nginx.service", "nginx.service", "Status of a service"), ("192.0.2.44", "192.0.2.44", "Is a port open"), ("/var/log/nginx", "/var/log/nginx/error.log", "Follow a system log file"), ("registry.example", "registry.example.net/shop/web:4.12.0", "Layers of an image")):
                await click_on(word)
                m = await items()
                S(r, f"{copy}: {has}", m[:1] == ["Copy " + copy] and any(has in x for x in m), m)
                await pg.keyboard.press("Escape")
            await click_on("192.0.2.44")
            await pg.locator("#ctxmenu > div").filter(has_text="Is a port open").click()
            await pg.wait_for_timeout(400)
            S(r, "address and port go into the command", (await line()).endswith("nc -zv -w 3 192.0.2.44 8443"), await line())
            await pg.set_viewport_size({"width": 700, "height": 700})
            await show("x " + "/srv/" + "/".join(f"folder{i}" for i in range(12)) + "\n", "long")
            await click_on("/srv/folder0")
            S(r, "a path over two screen lines is taken as a whole", (await items())[:1] == ["Copy /srv/" + "/".join(f"folder{i}" for i in range(12))], (await items())[:1])
            await pg.keyboard.press("Escape")
            await pg.set_viewport_size({"width": 1600, "height": 940})
        await W.step("Ctrl + click on what the output shows", s_click)

        async def s_table(r):
            await show(PODS, "pods")
            await pg.keyboard.press("Control+Shift+9")
            await pg.wait_for_selector(".tv table")

            async def col(n):
                return await js(f"[...document.querySelectorAll('.tv tbody tr')].map(r => r.children[{n}].textContent)")
            S(r, "the last output becomes a table", await js("[...document.querySelectorAll('.tv th')].map(x => x.textContent.trim())") == ["NAMESPACE", "NAME", "READY", "STATUS", "RESTARTS", "AGE"] and len(await col(0)) == 4)
            await pg.click(".tv th >> nth=5")
            S(r, "AGE sorts by time, not by letters", await col(5) == ["14m", "90m", "3d4h", "21d"], await col(5))
            await pg.click(".tv th >> nth=4")
            await pg.click(".tv th >> nth=4")
            S(r, "RESTARTS sorts by number, highest first", await col(4) == ["17 (2m11s ago)", "2 (5h ago)", "0", "0"], await col(4))
            await pic("a_table")
            await pg.fill("#tv-q", "running -shop")
            S(r, "filter with words and -words", await col(1) == ["ledger-0", "coredns-66bc5c9577-8fpzv"], await col(1))
            await pg.click(".mf >> text=Copy as JSON")
            await pg.wait_for_timeout(300)
            j = json.loads(await js("navigator.clipboard.readText()"))
            S(r, "Copy as JSON takes the rows you see", [x["NAME"] for x in j] == ["ledger-0", "coredns-66bc5c9577-8fpzv"], j)
            await W.close_modal()
            await show("NAME                  READY   UP-TO-DATE   AVAILABLE   AGE\ndeployment.apps/web   2/2     2            2           90d\n\nNAME          TYPE        CLUSTER-IP   EXTERNAL-IP   PORT(S)   AGE\nservice/web   ClusterIP   10.96.0.12   <none>        80/TCP    90d\nservice/db    ClusterIP   10.96.0.13   <none>        5432/TCP  90d\n", "two")
            await pg.keyboard.press("Control+Shift+9")
            await pg.wait_for_selector("#tv-t")
            S(r, "several tables in one output: a button for each, the longest first", await pg.locator("#tv-t button").count() == 2 and await pg.locator(".tv tbody tr").count() == 2 and "TYPE" in await pg.inner_text(".tv thead"))
            await pg.click("#tv-t button >> nth=0")
            S(r, "... and a click shows the other one", await pg.locator(".tv tbody tr").count() == 1 and "UP-TO-DATE" in await pg.inner_text(".tv thead"))
            await pic("c_two_tables")
            await W.close_modal()
            for cmd, head, least in (("df -h", "Filesystem", 2), ("ps aux | head -20", "USER", 15), ("ls -l /etc >/dev/null; mount | head -0; free -m", "total", 0)):
                await clear()
                await pg.keyboard.type(cmd + "\n")
                await pg.wait_for_timeout(900)
                await js("outputView()")
                await pg.wait_for_timeout(300)
                n = await pg.locator(".tv tbody tr").count()
                S(r, f"real output of {cmd.split()[0]}: {'a table' if least else 'a table or a clear message'}", n >= least and (n or "neither" in await toasts()), n)
                if n and least:
                    S(r, f"{cmd.split()[0]}: every row has all columns", await js("(() => { const n = document.querySelectorAll('.tv th').length; return [...document.querySelectorAll('.tv tbody tr')].every(r => r.children.length === n && r.children[0].textContent && r.children[n - 1].textContent); })()"))
                await W.close_modal()
            await show(json.dumps({"items": [{"metadata": {"name": "web", "labels": {"app.kubernetes.io/name": "web"}}, "status": {"phase": "Running", "ready": True, "restarts": 3}}, {"metadata": {"name": "db"}, "status": {"phase": "Failed"}}]}, indent=2) + "\n", "json")
            await pg.keyboard.press("Control+Shift+9")
            await pg.wait_for_selector("#jv")
            await pg.fill("#jv-q", "app.kubernetes")
            await pg.click("#jv .jl b")
            await pg.wait_for_timeout(300)
            path = await js("navigator.clipboard.readText()")
            real = await loop.run_in_executor(None, lambda: subprocess.run(["jq", "-r", path, "/tmp/dvs_json.txt"], capture_output=True, text=True).stdout.strip())
            S(r, "JSON opens as a tree, and a copied path works in the real jq", real == "web", (path, real))
            await pg.fill("#jv-q", "")
            await pic("b_json")
            await W.close_modal()
        await W.step("Output as a table and as a JSON tree", s_table)

        async def s_prod(r):
            await clear()
            Path("/tmp/dvs_keep").write_text("x")
            Path("/tmp/dvs_keep").chmod(0o666)
            await pg.keyboard.type("rm -f ~/none_a; echo NOT_ASKED\n")
            S(r, "a normal system: no question", await W.wait_text(A.id, "NOT_ASKED") and not dialogs, dialogs)
            await pg.click(f"#tabbar .tab[data-tid='{A.id}'] .t-title", button="right")
            await pg.locator("#ctxmenu > div").filter(has_text="Production system").click()
            await pg.wait_for_timeout(500)
            S(r, "right-click on the tab marks it: red PROD", await pg.locator(f"#tabbar .tab[data-tid='{A.id}'] .prod-tag").is_visible() and await pg.locator(".tw.active .hud-prod").is_visible())
            S(r, "the mark is saved with the session, and only there", st.find_session("LONDON")["production"] == "on" and not await pg.locator(f"#tabbar .tab[data-tid='{B.id}'] .prod-tag").count())
            await pic("a_prod")
            await term()
            await pg.keyboard.type("echo READ_ONLY\n")
            S(r, "a command that only reads runs without a question", await W.wait_text(A.id, "READ_ONLY") and not dialogs)
            accept[0] = False
            await pg.keyboard.type("touch ~/guard_a; rm -f ~/guard_a; echo RAN_$((1+1))\n")
            await pg.wait_for_timeout(700)
            S(r, "a red command asks and names the system and the command", len(dialogs) == 1 and "PRODUCTION: LONDON" in dialogs[0] and "rm -f ~/guard_a" in dialogs[0], dialogs)
            S(r, "No: it is not run and stays at the prompt", "RAN_2" not in W.lines(A.id) and "rm -f" in await line(), await line())
            accept[0] = True
            await pg.keyboard.press("Enter")
            S(r, "Yes: it runs", await W.wait_text(A.id, "RAN_2") and len(dialogs) == 2)
            await pg.wait_for_timeout(300)
            dialogs.clear()
            accept[0] = False
            await pg.keyboard.press("ArrowUp")
            await pg.wait_for_timeout(400)
            await pg.keyboard.press("Enter")
            await pg.wait_for_timeout(500)
            S(r, "also for a command from the history of the shell (↑)", len(dialogs) == 1, dialogs)
            await pg.keyboard.press("Control+c")
            dialogs.clear()
            await pg.keyboard.type("rm -f ~/fast_x\n", delay=0)
            await pg.wait_for_timeout(500)
            S(r, "also when Enter comes before the server has echoed the text", len(dialogs) == 1, dialogs)
            half = await js(f"(() => {{ const c = window.prompt; let m = ''; window.prompt = x => {{ m = x; return ''; }}; try {{ prodQuestion(S.tabs.get('{A.id}'), ['touch ~/a; rm -f ~', 'touch ~/a; rm -f ~/guard_a']); }} finally {{ window.prompt = c; }} return m; }})()")
            S(r, "... and the whole command is shown, not the part on the screen", "rm -f ~/guard_a" in half, half)
            await pg.keyboard.press("Control+c")
            await pg.wait_for_timeout(300)
            dialogs.clear()
            await js("clipWrite('echo one\\nrm -f ~/pasted_x\\n')")
            accept[0] = True
            await js("(async () => { const t = S.tabs.get(S.active); const c = window.confirm; window.__n = []; window.confirm = m => { window.__n.push(m); return true; }; window.prompt = m => { window.__n.push(m); return ''; }; await pasteInto(t); await new Promise(r => setTimeout(r, 300)); })()")
            await pg.keyboard.press("Enter")
            await pg.wait_for_timeout(500)
            asked = await js("window.__n")
            S(r, "also for pasted lines", any(x.startswith("PRODUCTION") and "pasted_x" in x for x in asked), asked)
            await pg.keyboard.press("Control+c")
            await js("window.confirm = m => { window.__n.push(m); return false; }; window.prompt = m => { window.__n.push(m); return ''; }; window.__n = []")
            await js("L.cmdbar || toggleBar('cmdbar')")
            await pg.fill("#cmd-input", "sudo systemctl stop nginx")
            await pg.press("#cmd-input", "Enter")
            await pg.wait_for_timeout(500)
            S(r, "also from the command bar", any("systemctl stop nginx" in x for x in await js("window.__n")) and "systemctl stop" not in W.lines(A.id), await js("window.__n"))
            await pg.fill("#cmd-input", "")
            t0 = await js("(() => { riskSeen.clear(); const a = performance.now(); riskNow(['echo speed_test_1']); return performance.now() - a; })()")
            S(r, f"the check takes {t0:.0f} ms", t0 < 150, t0)
            await js("window.__n = []; post('/api/settings', { prod_guard: false }).then(s => { S.settings = s; })")
            await clear()
            await pg.keyboard.type("rm -f ~/none_b; echo GUARD_OFF\n")
            S(r, "the question can be turned off in Settings", await W.wait_text(A.id, "GUARD_OFF") and not await js("window.__n"))
            await js("post('/api/settings', { prod_guard: true }).then(s => { S.settings = s; })")
            await js(f"tabAction('{A.id}', 'production', {{ value: 'off' }})")
            await pg.wait_for_timeout(400)
            S(r, "the mark can be removed", not await pg.locator(".prod-tag:visible").count() and st.find_session("LONDON")["production"] == "off")
            await pg.reload()
            await pg.wait_for_selector(".tw.active .xterm")
            await pg.wait_for_timeout(900)
        await W.step("Question before a red command on production", s_prod)

        async def s_time(r):
            async def h(c):
                return await js(f"document.querySelector('.tw.active .hud-{c}').textContent")
            await clear()
            await pg.keyboard.type("sleep 2.2; echo SLEPT_$((1+1))\n")
            await W.wait_text(A.id, "SLEPT_2")
            await pg.wait_for_timeout(1300)
            v = await h("cmd")
            S(r, "the header shows how long the last command took", v.startswith("⏱ 2.") and v.endswith(" s"), v)
            await pg.keyboard.type("kubectl --context lab-oslo -n shop get pods >/dev/null 2>&1\n")
            await pg.wait_for_timeout(1600)
            S(r, "... and the context and namespace of the last kubectl", await h("ctx") == "⎈ lab-oslo / shop", await h("ctx"))
            await pic("a_header")
            await pg.keyboard.press("Control+Shift+Q")
            await pg.fill("#dk-q", "deployments")
            await pg.wait_for_timeout(300)
            S(r, "the deck uses them too", (await pg.inner_text("#dk-prev")).startswith("kubectl --context lab-oslo -n shop get deployments"), await pg.inner_text("#dk-prev"))
            await W.close_modal()
            await js("(() => { const t = S.tabs.get(S.active); t.run = { cmd: 'long job', key: promptKey(splitPrompt(cursorLine(t).text).head), from: performance.now() - 65000 }; })()")
            await js(f"activate('{B.id}')")
            core.tabs.loop.call_soon_threadsafe(core.tabs.write, A, "\n")
            S(r, "a long command that ends in another tab is announced", await until(lambda: js("[...document.querySelectorAll('.toast')].some(t => /LONDON: finished after 1 m \\d+ s/.test(t.innerText))"), 6), await toasts())
        await W.step("Time of a command and Kubernetes context", s_time)

        async def s_jump(r):
            await clear()
            for c in ("echo FIRST_CMD", "seq 1 200", "echo MIDDLE_CMD", "for i in $(seq 1 90); do echo line $i; done; echo 'ERROR: disk refused'; seq 1 80", "echo LAST_CMD"):
                await pg.keyboard.type(c + "\n")
                await pg.wait_for_timeout(500)

            async def top():
                return await js("(() => { const b = S.tabs.get(S.active).term.buffer.active; return b.getLine(b.viewportY).translateToString(true); })()")
            for _ in range(2):
                await pg.keyboard.press("Control+Alt+ArrowUp")
                await pg.wait_for_timeout(150)
            S(r, "Ctrl+Alt+↑ goes to the command before", "for i in" in await top(), await top())
            await pg.keyboard.press("Control+Alt+ArrowUp")
            await pg.wait_for_timeout(150)
            S(r, "... and to the one before that", "MIDDLE_CMD" in await top(), await top())
            await pg.keyboard.press("Control+Alt+ArrowDown")
            await pg.wait_for_timeout(150)
            S(r, "Ctrl+Alt+↓ goes forward", "for i in" in await top(), await top())
            await pg.keyboard.press("Control+Alt+PageDown")
            await pg.wait_for_timeout(200)
            S(r, "Ctrl+Alt+PgDn goes to the next error", "ERROR: disk refused" in await js("[...document.querySelectorAll('.tw.active .xterm-rows > div')].slice(0, 6).map(x => x.textContent).join('|')"))
            await pic("a_error")
            await term()
            await pg.keyboard.type("less /etc/services\n")
            await pg.wait_for_timeout(500)
            keys = await js("(() => { let hit = 0; const j = window.jump; return S.tabs.get(S.active).term.buffer.active.type; })()")
            await pg.keyboard.press("Control+Alt+ArrowUp")
            await pg.keyboard.type("q")
            S(r, "a full-screen program keeps its keys", keys == "alternate" and await until(lambda: js("S.tabs.get(S.active).term.buffer.active.type === 'normal'"), 5))
        await W.step("Jump between commands and errors", s_jump)

        async def s_quiet(r):
            await clear()
            await pg.wait_for_timeout(500)
            sent = A.bytes_out
            await js("harvest(S.tabs.get(S.active)); screenCommands(S.tabs.get(S.active)); lastOutput(S.tabs.get(S.active))")
            await pg.wait_for_timeout(3000)
            S(r, "nothing is sent to the server by itself", A.bytes_out == sent, A.bytes_out - sent)
            t0 = time.time()
            await pg.keyboard.type("seq 1 60000; echo DONE_BIG_$((1+1))\n")
            await W.wait_text(A.id, "DONE_BIG_2", 40)
            ms = await js("(() => { const t = S.tabs.get(S.active), a = performance.now(); harvest(t); tokensAt(t, t.term.buffer.active.baseY); return performance.now() - a; })()")
            S(r, f"60,000 lines in {time.time() - t0:.1f} s, and reading the screen takes {ms:.0f} ms", ms < 600, ms)
        await W.step("DevOps features: quiet and quick", s_quiet)

        async def s_flood(r):
            await clear()
            await pg.keyboard.type("seq 1 300000; echo ALL''DONE\n")
            end = "(m => { const b = S.tabs.get(S.active).term.buffer.active; for (let y = b.length - 1; y >= Math.max(0, b.length - 60); y--) if (b.getLine(y)?.translateToString(true) === m) return y; return 0; })"
            S(r, "300,000 lines arrive", await until(lambda: js(end + "('ALLDONE')"), 60))
            v = await js("(() => { const l = logicalLines(S.tabs.get(S.active)).map(x => x.text).filter(x => /^[0-9]+$/.test(x)).map(Number); return [l.length, l[0], l.at(-1), l.every((n, i) => !i || n === l[i - 1] + 1)]; })()")
            S(r, "no line is missing, twice or out of order", v[0] > 15000 and v[2] == 300000 and v[3], v)
            S(r, "the engine keeps the same lines", [x for x in list(A.lines)[-9000:] if x.isdigit()][-8000:] == [str(n) for n in range(292001, 300001)], list(A.lines)[-3:])
            bad = "2026-12-24 08:14:38 ERROR checkout failed: connection refused by 192.0.2.7 (Running 0/1 CrashLoopBackOff)"
            await clear()
            await pg.keyboard.type(f"yes '{bad}'\n")
            await pg.wait_for_timeout(4000)
            t0 = time.perf_counter()
            await pg.keyboard.press("Control+c")
            ok = await until(lambda: js("!!splitPrompt(cursorLine(S.tabs.get(S.active)).text)"), 30)
            took = time.perf_counter() - t0
            S(r, f"Ctrl+C stops an endless log within 5 s ({took:.1f} s)", ok and took < 5, took)
            S(r, "the reader goes on afterwards", A.gate.is_set() and core.behind(A.id) < 80_000, core.behind(A.id))
            await clear()
            await pg.keyboard.type("echo still''here\n")
            S(r, "and the terminal answers", await until(lambda: js(end + "('stillhere')"), 5))
            await js("Object.defineProperty(document, 'hidden', { value: true, configurable: true })")
            await pg.keyboard.type("seq 1 200000 > /dev/null; seq 1 200000 | tail -c 3000000; echo HID''DEN\n")
            S(r, "a minimized window does not hold the server up", await until(lambda: any(x == "HIDDEN" for x in list(A.lines)[-5:]), 15))
            await js("delete document.hidden")
            S(r, "... and shows everything afterwards", await until(lambda: js(end + "('HIDDEN')"), 40))
        await W.step("Large output: complete, and Ctrl+C works at once", s_flood)
        await b.close()
    stop()
    res = {"title": f"DVSynq {__version__}: DevOps features", "steps": W.steps, "page_errors": errors,
           "counts": {k: sum(1 for s in W.steps if s["status"] == k) for k in ("PASS", "FAIL", "SKIP")},
           "started": time.strftime("%Y-%m-%d %H:%M:%S"), "platform": sys.platform}
    await evidence_shots(W.steps, W.shots, res["title"])
    (out / "ui_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"\nDEVOPS: {res['counts']}  page errors: {len(errors)} {errors[:3]}")
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="devops_out")
    res = asyncio.run(run(Path(ap.parse_args().out)))
    sys.exit(1 if res["counts"]["FAIL"] or res["page_errors"] else 0)
