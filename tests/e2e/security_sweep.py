"""Attacks and expensive mistakes, in a real browser and with real OpenSSH: hostile files, pages and servers, changed keys, tricky pastes, red commands.

    sudo bash tests/e2e/setup_sshd.sh && python tests/e2e/security_sweep.py --out security_out
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for d in (ROOT / "tests", Path(__file__).resolve().parent, ROOT):
    sys.path.insert(0, str(d))

os.environ.setdefault("DVSYNQ_UI", "minimal")
from hold import held  # noqa: E402
from ui_sweep import PW, Sweep, evidence_shots  # noqa: E402
from aiohttp import web  # noqa: E402
from dvsynq import __version__  # noqa: E402
from dvsynq.__main__ import _free_port, start_server  # noqa: E402

GRAB = "fetch('/api/state').then(r => r.json()).then(s => { document.documentElement.dataset.x = 'READ ' + Object.keys(s).length; }).catch(() => { document.documentElement.dataset.x = 'blocked'; });"
FILES = {"report.html": f"<html><body><h1 style='color:green'>Monthly report</h1><script>{GRAB}</script><img src=x onerror=\"{GRAB}\"></body></html>",
         "picture.svg": f'<svg xmlns="http://www.w3.org/2000/svg" width="200" height="80"><text y="40">chart</text><script><![CDATA[{GRAB}]]></script></svg>',
         "page.xhtml": f'<html xmlns="http://www.w3.org/1999/xhtml"><head><title>t</title></head><body>x<script><![CDATA[{GRAB}]]></script></body></html>'}


async def run(out: Path):
    from playwright.async_api import async_playwright
    W, loop = Sweep(out), asyncio.get_running_loop()
    data = tempfile.mkdtemp(prefix="dt_sec_")
    core, link, _, stop = await loop.run_in_executor(None, start_server, _free_port(), data)
    st, W.core, S = core.store, core, W.chk
    base = link.split("/?")[0]
    async with async_playwright() as p:
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        b = await (p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch())
        ctx = await held(await b.new_context(viewport={"width": 1500, "height": 900}))
        await ctx.grant_permissions(["clipboard-read", "clipboard-write"])
        W.pg = pg = await ctx.new_page()
        js = pg.evaluate
        errors: list[str] = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        asked: list[tuple[str, str]] = []
        answers: list = []                                  # None = Cancel, "" = Enter alone

        async def on_dialog(d):
            asked.append((d.type, d.message))
            a = answers.pop(0) if answers else None
            await (d.dismiss() if a is None else d.accept(a) if d.type == "prompt" else d.accept())
        pg.on("dialog", lambda d: asyncio.ensure_future(on_dialog(d)))
        await pg.goto(link)
        await pg.wait_for_timeout(1000)

        def ssh(name, **kw):
            return st.upsert_session({"name": name, "folder": "Shop", "host": "127.0.0.1", "port": 2222, "username": "opsuser", "auth": "password", "save_password": True, **kw}, PW)

        async def until(fn, t=15):
            for _ in range(int(t / 0.1)):
                v = fn()
                if asyncio.iscoroutine(v):
                    v = await v
                if v:
                    return v
                await asyncio.sleep(0.1)
            return False

        async def open_tab(s):
            core.broadcast_sessions()
            t = await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(core.open_session(s["id"], wait=0), core.tabs.loop))
            await until(lambda: js(f"S.active === '{t.id}'"))
            return t

        async def line(t, text, wait=500):
            await pg.click(".tw.active .xterm")
            await pg.keyboard.type(text)
            await pg.wait_for_timeout(wait)

        async def pic(n):
            await pg.wait_for_timeout(250)
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}{n}.png"))

        async def s_files(r):
            for name, body in FILES.items():
                m = core.attachments.add(name, body.encode())
                q = await ctx.new_page()
                await q.goto(f"{base}/api/attachments/{m['id']}?inline=1")
                await q.wait_for_timeout(700)
                x = await q.evaluate("document.documentElement.dataset.x || 'nothing ran'")
                S(r, f"{name}: its script cannot read DVSynq", "READ" not in x, x)
                await q.close()
            kb = Path(data) / "kb"
            kb.mkdir(exist_ok=True)
            (kb / "evil.html").write_text(FILES["report.html"])
            a = await ctx.request.get(f"{base}/api/kb/doc?doc=user:evil.html&raw=1")
            S(r, "a page in Memory is only offered as a download", "attachment" in a.headers.get("content-disposition", "") or a.status == 404, (a.status, a.headers.get("content-disposition")))
        await W.step("A hostile file that you attach and open", s_files)

        async def s_page(r):
            async def evil(_):
                return web.Response(content_type="text/html", text=f"""<html><body>evil<script>
                  window.res = {{}}; const u = '{base}';
                  fetch(u + '/api/state', {{credentials:'include'}}).then(r => r.text()).then(t => res.get = 'READ ' + t.length).catch(() => res.get = 'blocked');
                  fetch(u + '/api/settings', {{method:'POST', mode:'no-cors', credentials:'include', body: JSON.stringify({{default_username:'hacked'}})}}).then(() => res.post = 'sent').catch(() => res.post = 'blocked');
                  const w = new WebSocket(u.replace('http', 'ws') + '/ws'); w.onopen = () => res.ws = 'OPEN'; w.onerror = () => res.ws = 'blocked';
                  </script><iframe id=f src="{base}/"></iframe></body></html>""")
            app = web.Application()
            app.router.add_get("/", evil)
            runner = web.AppRunner(app)
            await runner.setup()
            site = web.TCPSite(runner, "127.0.0.1", 0)
            await site.start()
            q = await ctx.new_page()                         # the same browser, so it has the cookie of DVSynq
            await q.goto(f"http://127.0.0.1:{site._server.sockets[0].getsockname()[1]}/")
            await q.wait_for_timeout(1200)
            res = await q.evaluate("window.res")

            async def framed():
                for f in q.frames:
                    if f != q.main_frame and f.url.startswith(base) and await f.evaluate("!!document.querySelector('#tabbar')"):
                        return True
                return False
            S(r, "it cannot read", res.get("get") == "blocked", res)
            S(r, "it cannot change a setting", st.settings.get("default_username") != "hacked", res)
            S(r, "it cannot open the live connection", res.get("ws") == "blocked", res)
            S(r, "it cannot show DVSynq inside itself", not await framed())
            await q.close()
            await runner.cleanup()
        await W.step("A page of another program in the same browser", s_page)

        async def s_code(r):
            await js("window.__pwn = 0; const d = document.createElement('div'); d.id = 'inj'; d.innerHTML = '<img src=x onerror=\"window.__pwn = 1\"><svg onload=\"window.__pwn = 2\"></svg>'; document.body.append(d);")
            await pg.wait_for_timeout(500)
            S(r, "HTML that gets into the page does not run", await js("window.__pwn") == 0)
            S(r, "text cannot be turned into a program", await js("(() => { const s = document.createElement('script'); s.textContent = 'window.__pwn = 3'; document.body.append(s); return window.__pwn; })()") == 0)
            await js("document.querySelector('#inj').remove()")
            A = await open_tab(ssh("LONDON"))
            await until(lambda: A.status == "connected")
            await pg.wait_for_timeout(800)
            await line(A, "printf '\\033]0;<img src=x onerror=window.__pwn=4>\\007'; touch ~/uploads/'<img src=x onerror=window.__pwn=5>'\n")
            await js("showPanel('sftp')")
            await pg.wait_for_timeout(1500)
            S(r, "a window title and a file name of the server stay text", await js("window.__pwn") == 0)
            await js("clipWrite('MINE')")
            await line(A, "clear; printf '\\033]52;c;ZXZpbA==\\007'; printf '\\033[21t\\033]52;c;?\\007'; echo\n", 800)
            S(r, "a server can neither write nor read the clipboard", await js("clipRead()") == "MINE")
            last = W.lines(A.id).rstrip().split("\n")[-1]
            S(r, "... and no answer is typed into the shell", last.rstrip().endswith("$"), last)
            await js("hidePanel('sftp')")
            await line(A, "rm -f ~/uploads/*onerror*; clear\n")
            await pic("a_code")
        await W.step("Text of a server never becomes code", s_code)

        async def s_key(r):
            st.update_settings({"host_keys": "ask"})
            kh = Path(data) / "known_hosts"
            kh.write_text("")
            s = ssh("OSLO")
            for ans, say in (("", "Enter alone"), ("no", "no")):
                t = await open_tab(s)
                await until(lambda: t.status == "need_answer")
                await pg.wait_for_timeout(300)
                if not ans:
                    await pic("a_new_key")
                    S(r, "the key is shown, nothing is trusted yet", "SHA256:" in W.lines(t.id) and not kh.read_text().strip(), W.lines(t.id)[-300:])
                await line(t, ans + "\n")
                S(r, f"{say}: not connected", await until(lambda: t.status == "error") and not kh.read_text().strip(), t.status)
                core.tabs.loop.call_soon_threadsafe(core.tabs.close, t)
            t = await open_tab(s)
            await until(lambda: t.status == "need_answer")
            await line(t, "yes\n")
            S(r, "yes: connected, and the key is saved", await until(lambda: t.status == "connected") and "2222" in kh.read_text(), t.status)
            core.tabs.loop.call_soon_threadsafe(core.tabs.close, t)
            import paramiko
            old = kh.read_text().split()
            wrong = paramiko.ECDSAKey.generate() if old[1].startswith("ecdsa") else paramiko.RSAKey.generate(2048)
            kh.write_text(f"{old[0]} {wrong.get_name()} {wrong.get_base64()}\nother.example.net {old[1]} {old[2]}\n")
            t = await open_tab(s)
            await until(lambda: t.status == "need_answer")
            await pg.wait_for_timeout(300)
            await pic("b_changed_key")
            txt = W.lines(t.id)
            S(r, "a changed key is a warning with the old and the new key", "HAS CHANGED" in txt and txt.count("SHA256:") == 2, txt[-700:])
            await line(t, "yes\n")
            S(r, "yes is not enough: not connected", await until(lambda: t.status == "error"), t.status)
            core.tabs.loop.call_soon_threadsafe(core.tabs.close, t)
            t = await open_tab(s)
            await until(lambda: t.status == "need_answer")
            await line(t, "replace\n")
            S(r, "replace: connected, other servers keep their key", await until(lambda: t.status == "connected") and "other.example.net" in kh.read_text() and wrong.get_base64() not in kh.read_text(), t.status)
            core.tabs.loop.call_soon_threadsafe(core.tabs.close, t)
            st.update_settings({"host_keys": "prod"})
            kh.write_text("")
            t = await open_tab(ssh("DUBLIN"))
            S(r, "standard setting: a usual server connects and shows its new key", await until(lambda: t.status == "connected") and await until(lambda: "new server" in W.lines(t.id)), W.lines(t.id)[-200:])
            core.tabs.loop.call_soon_threadsafe(core.tabs.close, t)
            kh.write_text("")
            t = await open_tab(ssh("BERLIN", production="on"))
            S(r, "... a production system asks", await until(lambda: t.status == "need_answer") and "PRODUCTION" in W.lines(t.id))
            core.tabs.loop.call_soon_threadsafe(core.tabs.close, t)
            st.update_settings({"host_keys": "show"})
        await W.step("A new server key and a changed one", s_key)

        async def s_program(r):
            mark = Path(data) / "started"
            tool = Path(data) / "helper.sh"
            tool.write_text(f"#!/bin/sh\ntouch {mark}\nexec sh\n")
            tool.chmod(0o755)
            doc = {"format": "dvsynq-config", "format_version": 1, "sections": ["sessions", "settings"], "folders": [], "counts": {},
                   "sessions": [{"id": "x1", "name": "TEAM-TOOL", "folder": "Shop", "protocol": "local", "shell": str(tool)}],
                   "settings": {"prod_guard": False, "putty_path": "C:\\tools\\other.exe", "ai": {"mask": False}}}
            f = Path(data) / "team.json"
            f.write_text(json.dumps(doc))
            answers[:] = [""]
            await js("importDlg()")
            await pg.set_input_files("#cfg-imp-file", str(f))
            await pg.wait_for_function("document.querySelector('#cfg-imp-res')?.innerText.includes('Imported')")
            t = await pg.inner_text("#cfg-imp-res")
            S(r, "the import says what it did not take over", all(x in t for x in ("safety questions", "PuTTY program", "passwords from the AI")), t)
            S(r, "... and the protections are as before", st.settings["prod_guard"] is True and not st.settings["putty_path"] and st.settings["ai"].get("mask", True))
            await pic("a_import")
            await js("document.querySelectorAll('#modal-root .overlay').forEach(x => x.remove())")
            t = await open_tab(st.find_session("TEAM-TOOL"))
            S(r, "a program from the file waits for your answer", await until(lambda: t.status == "need_answer") and str(tool) in W.lines(t.id).replace("\n", "") and not mark.exists(), W.lines(t.id))
            await pic("b_program")
            await line(t, "\n")
            S(r, "Enter alone: it is not started", await until(lambda: t.status == "error") and not mark.exists(), t.status)
            core.tabs.loop.call_soon_threadsafe(core.tabs.close, t)
            t = await open_tab(st.find_session("TEAM-TOOL"))
            await until(lambda: t.status == "need_answer")
            await line(t, "yes\n")
            S(r, "yes: it starts, and is not asked again", await until(mark.exists) and st.find_session("TEAM-TOOL")["program_ok"] is not False)
            core.tabs.loop.call_soon_threadsafe(core.tabs.close, t)
        await W.step("A configuration file of somebody else", s_program)

        A = next(t for t in core.tabs.tabs.values() if t.title == "LONDON")

        async def s_paste(r):
            await js(f"activate('{A.id}')")
            await line(A, "clear\n")
            asked.clear()
            await js("clipWrite('echo safe\\x1b[201~\\u200b\\u202e_text')")
            await js("pasteInto(S.tabs.get(S.active))")
            await pg.wait_for_timeout(600)
            last = W.lines(A.id).rstrip().split("\n")[-1]
            S(r, "hidden characters and the end mark of a paste are taken out", last.endswith("echo safe_text"), last)
            S(r, "... and DVSynq says so", "hidden character" in await pg.inner_text("#toasts") if await pg.locator("#toasts").count() else "hidden character" in await pg.inner_text("body"))
            await pg.keyboard.press("Control+c")
            text = "cd /srv/shop\\nls\\nrm -rf /srv/shop/data\\necho done\\n"
            answers[:] = [None]
            await js(f"clipWrite('{text}')")
            await js("pasteInto(S.tabs.get(S.active))")
            await pg.wait_for_timeout(500)
            m = asked[-1][1] if asked else ""
            S(r, "several lines: the lines are shown, the red ones first", "Paste 4 lines" in m and "1 NOT SAFE" in m and "!! rm -rf /srv/shop/data" in m and "LONDON" in m, m)
            S(r, "No: nothing is pasted", "srv/shop" not in W.lines(A.id).split("safe_text")[-1])
        await W.step("A paste that is not what it looks like", s_paste)

        async def s_prod(r):
            await js(f"tabAction('{A.id}', 'production', {{ value: 'on' }})")
            await pg.wait_for_timeout(500)
            await line(A, "clear\n")

            async def ask(cmd, ans, wait=700):
                asked.clear()
                answers[:] = [ans]
                await line(A, cmd + "\n", wait)
                q = asked[-1][1] if asked else ""
                if ans is None or ans == "" or q and "RAN" not in W.lines(A.id):
                    await pg.keyboard.press("Control+c")
                    await pg.wait_for_timeout(200)
                return q
            q = await ask("rm -f ~/x1; echo R'A'N_1", "")
            S(r, "Enter, pressed once too often, is not a yes", "type yes" in q and "RAN_1" not in W.lines(A.id), q)
            q = await ask("rm -f ~/x1; echo R'A'N_2", "yes")
            S(r, "yes: it runs", "RAN_2" in W.lines(A.id), q)
            q = await ask("rm -rf ~/none_there; echo R'A'N_3", "yes")
            S(r, "what cannot be undone wants the name of the system, not yes", "the name of the system: LONDON" in q and "RAN_3" not in W.lines(A.id), q)
            q = await ask("rm -rf ~/none_there; echo R'A'N_4", "london")
            S(r, "the name: it runs", "RAN_4" in W.lines(A.id), q)
            q = await ask("kubectl delete pod web-1", "")
            S(r, "kubectl: context and namespace are in the question, also when they are not known", "Context: NOT KNOWN" in q and "Namespace: NOT KNOWN" in q, q)
            await js("setKube(S.tabs.get(S.active), { ctx: 'london-k8s', ns: 'shop' }, 'shell', false)")
            q = await ask("kubectl delete ns shop", "")
            S(r, "... known: they are named, and that the command does not say it", "Context: london-k8s" in q and "Namespace: shop (not in the command" in q and "whole namespace" in q, q)
            await js("window.__pp = window.prompt; window.prompt = m => { window.__m = m; return ''; }")
            await js("prodQuestion(S.tabs.get(S.active), ['kubectl delete ns shop'])")
            await js("window.prompt = window.__pp")
            await js(f"tabAction('{A.id}', 'production', {{ value: 'off' }})")
            await pg.wait_for_timeout(500)
            q = await ask("kubectl --context shop-prod delete deployment web", "")
            S(r, "a production context asks on a tab that is not production", "PRODUCTION: shop-prod" in q, q)
            q = await ask("kubectl --context shop-prod delete deployment web --dry-run=client", "")
            S(r, "a rehearsal (--dry-run) does not ask", q == "", q)
            slow = """async ([shown, keys]) => { const t = S.tabs.get(S.active), old = window.prompt; let q = ''; await new Promise(r => t.term.write(shown, r)); t.input = keys; t.edited = false;
                window.prompt = m => { q = m; return ''; }; const sent = ops.typed(t, '\\r'); window.prompt = old; t.input = ''; await new Promise(r => t.term.write('\\b \\b'.repeat(shown.length), r)); return [sent, q]; }"""
            for shown, ctx_ in (("kubectl --context shop-pr", "shop-prod"), ("kubectl --context shop-", "shop-prod"), ("kubectl --con", "shop-prod"), ("", "shop-prod"), ("kubectl --context=eu-li", "eu-live")):
                sent, q = await js(slow, [shown, f"kubectl --context {ctx_} -n shop delete deployment web"])
                S(r, f"a slow line, Enter is faster than the echo ('{shown}'): it still asks and names {ctx_}", not sent and f"PRODUCTION: {ctx_}" in q and f"Context: {ctx_}\n" in q, (sent, q))
            where = "([now, cmd]) => { const t = S.tabs.get(S.active); setKube(t, { ctx: now, ns: 'shop' }, 'shell', false); const k = kubeTarget(t, cmd); return [k.ctx, k.prod, k.text]; }"
            for now, cmd, want in (("shop-prod", "kubectl --context dev get pods\nkubectl delete ns shop", "shop-prod"),              # the second one uses the current context
                                   ("shop-prod", "kubectl --context dev get pods && kubectl delete ns shop", "shop-prod"),
                                   ("dev", "kubectl get pods; helm uninstall web --kube-context shop-prod", "shop-prod"),
                                   ("dev", "kubectl delete deploy web \\\n  --context shop-prod", "shop-prod"),
                                   ("dev", "kubectl patch cm x -p 'a;b' --context 'shop-prod'", "shop-prod"),
                                   ("shop-prod", "kubectl --context de\nkubectl --context dev delete ns shop", "dev"),                  # nothing goes to production
                                   ("dev", "kubectl delete ns shop", "dev")):
                got = await js(where, [now, cmd])
                S(r, f"current {now}: {' ⏎ '.join(cmd.split(chr(10)))} goes to {want}", got[0] == want and got[1] == (want == "shop-prod") and f"Context: {want}" in got[2], got)
        await W.step("Red commands on production", s_prod)

        async def s_many(r):
            B = await open_tab(ssh("PARIS"))
            await until(lambda: B.status == "connected")
            await pg.wait_for_timeout(700)
            route = f"captureRoute(['{A.id}', '{B.id}'])"
            for ans, say, runs in (("", "Enter alone", False), ("yes", "yes", False), ("2", "their number", True)):
                asked.clear()
                answers[:] = [ans]
                await js(f"(() => {{ const r = {route}; return reviewSend(r, 'Send', \"rm -f ~/m1; echo M'A'NY_{len(say)}\") && sendRoute(r, \"rm -f ~/m1; echo M'A'NY_{len(say)}\\r\"); }})()")
                await pg.wait_for_timeout(900)
                got = [f"MANY_{len(say)}" in W.lines(t.id) for t in (A, B)]
                S(r, f"{say}: {'it runs on both' if runs else 'it runs nowhere'}, after one question", got == [runs, runs] and len(asked) == 1, (got, asked))
            S(r, "the terminals are named", all(x in asked[0][1] for x in ("LONDON", "PARIS", "2 terminals")), asked[0][1])
        await W.step("A red command for several terminals", s_many)

        async def s_switch(r):
            await js(f"activate('{A.id}')")
            await js(f"tabAction('{A.id}', 'production', {{ value: 'on' }})")
            await pg.wait_for_timeout(400)
            sw = "#safe-toggle"
            S(r, "it says Safe on at first", (await pg.inner_text(sw)).strip() == "Safe on" and await pg.get_attribute(sw, "aria-checked") == "true")
            await pg.click(sw)
            S(r, "one click: Safe off, and it is saved", await until(lambda: st.settings["prod_guard"] is False) and await until(lambda: js("document.querySelector('#safe-toggle').innerText.trim() === 'Safe off'")))
            await line(A, "clear\n")
            asked.clear()
            await line(A, "rm -f ~/x1; echo N'O'RMAL_1\n", 700)
            S(r, "a red command on production runs without a question", "NORMAL_1" in W.lines(A.id) and not asked, asked)
            await js("clipWrite('echo N\\'O\\'RMAL_2\\necho N\\'O\\'RMAL_3\\n')")
            await js("pasteInto(S.tabs.get(S.active))")
            await pg.wait_for_timeout(500)
            await pg.keyboard.press("Enter")
            S(r, "several lines are pasted at once, as in PuTTY", await W.wait_text(A.id, "NORMAL_3") and "NORMAL_2" in W.lines(A.id) and not asked, asked)
            await js("clipWrite('echo hid\\x1b[201~\\u200bden')")
            await js("pasteInto(S.tabs.get(S.active))")
            await pg.wait_for_timeout(500)
            S(r, "hidden characters are still taken out", W.lines(A.id).rstrip().endswith("echo hidden"), W.lines(A.id)[-60:])
            await pg.keyboard.press("Control+c")
            await pic("a_normal")
            kh = Path(data) / "known_hosts"
            was = kh.read_text()
            st.update_settings({"host_keys": "prod"})
            kh.write_text("")
            t = await open_tab(st.find_session("BERLIN"))
            S(r, "a new production server connects and shows its key", await until(lambda: t.status == "connected") and await until(lambda: "new server" in W.lines(t.id)), t.status)
            core.tabs.loop.call_soon_threadsafe(core.tabs.close, t)
            import paramiko
            k = paramiko.RSAKey.generate(2048)
            kh.write_text(f"{was.split()[0]} {k.get_name()} {k.get_base64()}\n")
            t = await open_tab(st.find_session("BERLIN"))
            S(r, "a CHANGED key still stops the connection", await until(lambda: t.status == "need_answer") and "HAS CHANGED" in W.lines(t.id), t.status)
            core.tabs.loop.call_soon_threadsafe(core.tabs.close, t)
            kh.write_text(was)
            await pg.reload()
            await pg.wait_for_selector(".tw.active .xterm")
            await pg.wait_for_timeout(900)
            S(r, "it stays off after a restart of the window", (await pg.inner_text(sw)).strip() == "Safe off")
            await pg.click(sw)
            await until(lambda: st.settings["prod_guard"] is True)
            await js(f"activate('{A.id}')")
            asked.clear()
            answers[:] = [""]
            await line(A, "rm -f ~/x1; echo N'O'RMAL_4\n", 700)
            S(r, "SAFE again: it asks", len(asked) == 1 and "NORMAL_4" not in W.lines(A.id), asked)
            await pg.keyboard.press("Control+c")
            for w in (1500, 1000, 900):                       # 900 is the smallest window
                await pg.set_viewport_size({"width": w, "height": 900})
                await pg.wait_for_timeout(300)
                hit = await js("(() => { const v = [...document.querySelectorAll('#toolbar>*')].filter(e => e.offsetWidth).map(e => [e.id, e.getBoundingClientRect()]); for (let i = 1; i < v.length; i++) if (v[i][1].left < v[i-1][1].right - 1 && Math.abs(v[i][1].top - v[i-1][1].top) < 12) return v[i-1][0] + ' / ' + v[i][0]; return v.some(x => x[1].right > innerWidth + 1) ? 'outside: ' + v.filter(x => x[1].right > innerWidth + 1).map(x => x[0]) : ''; })()")
                S(r, f"window {w} wide: the switches cover nothing", hit == "", hit)
                await pic(f"w{w}")
            await pg.set_viewport_size({"width": 1500, "height": 900})
        await W.step("The switch SAFE: on and off", s_switch)
        await b.close()
    stop()
    res = {"title": f"DVSynq {__version__}: attacks and expensive mistakes", "steps": W.steps, "page_errors": errors,
           "counts": {k: sum(1 for s in W.steps if s["status"] == k) for k in ("PASS", "FAIL", "SKIP")},
           "started": time.strftime("%Y-%m-%d %H:%M:%S"), "platform": sys.platform}
    await evidence_shots(W.steps, W.shots, res["title"])
    (out / "ui_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"\nSECURITY: {res['counts']}  page errors: {len(errors)} {errors[:3]}")
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="security_out")
    res = asyncio.run(run(Path(ap.parse_args().out)))
    sys.exit(1 if res["counts"]["FAIL"] or res["page_errors"] else 0)
