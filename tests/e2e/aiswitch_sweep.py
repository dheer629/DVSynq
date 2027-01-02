"""AI features off and on again: nothing AI is left in the window, no request leaves, and everything else works. Real browser, real SSH.

    sudo bash tests/e2e/setup_sshd.sh && python tests/e2e/aiswitch_sweep.py --out aiswitch_out
"""
from __future__ import annotations

import argparse
import asyncio
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from aiohttp import web

ROOT = Path(__file__).resolve().parents[2]
for d in (ROOT / "tests", Path(__file__).resolve().parent, ROOT):
    sys.path.insert(0, str(d))

from hold import held  # noqa: E402
from test_agent_chat import Model  # noqa: E402
from ui_sweep import PW, Sweep, evidence_shots  # noqa: E402
from dvsynq import __version__  # noqa: E402
from dvsynq.__main__ import _free_port, start_server  # noqa: E402

# Everything that can be read now: visible text, tooltips and hints. The switch itself is the only place that may say AI.
SEEN = r"""() => {
  const rx = /\bAI\b|\bBrain\b|\bInsight\b|✦|\bLLM\b|\bagent for\b|\bAgents\b/, ok = /AI\s+(features|eatures)/, out = new Set();
  const vis = e => { const r = e.getBoundingClientRect(), c = getComputedStyle(e); return r.width > 0 && r.height > 0 && c.visibility !== 'hidden'; };
  for (const e of document.querySelectorAll('body *')) {
    if (e.closest('#ai-toggle,.ai-mark,.xterm,#kb-results,script,style,.toast,.ai-switch') || !vis(e)) continue;
    const name = s => s.replace(/DVSynq AI|About DVSynq AI/g, '');
    const own = [...e.childNodes].filter(n => n.nodeType === 3).map(n => n.nodeValue).join(' ');
    for (const s of [own, e.title, e._title, e.placeholder, e.getAttribute('aria-label')]) if (s && rx.test(name(s)) && !ok.test(s)) out.add(s.trim().slice(0, 90));
  }
  return [...out];
}"""


async def run(out: Path):
    from playwright.async_api import async_playwright
    model = Model([])
    app = web.Application(client_max_size=1 << 26)
    app.router.add_post("/v1/chat/completions", model.chat)
    runner = web.AppRunner(app, shutdown_timeout=0.1)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    url = f"http://127.0.0.1:{site._server.sockets[0].getsockname()[1]}/v1"
    W, loop = Sweep(out), asyncio.get_running_loop()
    data = tempfile.mkdtemp(prefix="dt_aisw_")
    core, link, _, stop = await loop.run_in_executor(None, start_server, _free_port(), data)
    st, W.core, S, a = core.store, core, W.chk, core.agent
    st.update_settings({"ai": {"provider": "custom", "base_url": url, "model": "test/one", "stream": False}})
    async with async_playwright() as p:
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        b = await (p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch())
        ctx = await held(await b.new_context(viewport={"width": 1600, "height": 940}))
        await ctx.grant_permissions(["clipboard-read", "clipboard-write"])
        W.pg = pg = await ctx.new_page()
        js = pg.evaluate
        errors: list[str] = []
        dialogs: list[str] = []
        accept = [True]
        pg.on("pageerror", lambda e: errors.append(str(e)))

        async def on_dialog(d):
            dialogs.append(d.message)
            await (d.accept("x") if accept[0] else d.dismiss())
        pg.on("dialog", lambda d: asyncio.ensure_future(on_dialog(d)))
        await pg.goto(link)
        await pg.wait_for_timeout(1000)
        tabs = []
        for n in ("LONDON", "OSLO"):
            s = st.upsert_session({"name": n, "folder": "Shop", "host": "127.0.0.1", "port": 2222, "username": "opsuser", "auth": "password", "save_password": True}, PW)
            tabs.append(await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(core.tabs.open(dict(s), PW), core.tabs.loop)))
        core.broadcast_sessions()
        await pg.wait_for_timeout(1500)
        A, B = tabs
        kept: dict = {}

        async def until(fn, t=15):
            for _ in range(int(t / 0.1)):
                v = fn()
                if asyncio.iscoroutine(v):
                    v = await v
                if v:
                    return v
                await asyncio.sleep(0.1)
            return False

        async def pic(n):
            await pg.wait_for_timeout(200)
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}{n}.png"))

        async def pick(name, label):
            await pg.click(f"#menubar [data-menu={name}]")
            await pg.locator("#ctxmenu > div").filter(has_text=label).first.click()
            await pg.wait_for_timeout(400)

        async def toasts():
            return await js("[...document.querySelectorAll('.toast')].map(t => t.innerText).join(' | ')")

        async def term(t=A):
            await js(f"activate('{t.id}')")
            await pg.click(".tw.active .xterm")

        async def s_off(r):
            await js("setUiMode('full'); showPanel('agent')")
            model.script = [{"content": "The disk is fine."}]
            await pg.fill("#agent-input", "is the disk fine?")
            await pg.press("#agent-input", "Enter")
            await until(lambda: not a.busy and len(model.requests) == 1)
            model.script = [{"calls": [("run_command", {"command": "echo NEVER_RUN", "tab": A.id, "summary": "s", "reason": "r"})]}, {"content": "never"}]
            await pg.fill("#agent-input", "run it")
            await pg.press("#agent-input", "Enter")
            await until(lambda: pg.locator(".approval button[data-ok='1']").count())
            await pg.fill("#agent-input", "a draft that stays")
            kept.update(ai=json.loads(json.dumps(st.settings["ai"])), chat=len(a.history), requests=len(model.requests))
            await pic("a_before")
            accept[0] = False
            await pick("tools", "AI features")
            S(r, "while Brain works DVSynq asks first, and No changes nothing", "Stop it" in dialogs[-1] and a.busy and st.ai_on(), dialogs[-1:])
            accept[0] = True
            await pick("tools", "AI features")
            S(r, "Yes: the task stops", await until(lambda: not a.busy) and not st.ai_on())
            S(r, "the command that waited for approval did not run", "NEVER_RUN" not in W.lines(A.id))
            S(r, "the Brain panel and the AI entries are gone", not await js("panelVisible('agent')") and not await js("Omni.find('explain selected').some(i => i.id === 'explain')"))
            S(r, "a message says where to turn them on again", "AI off, at the bottom right" in await toasts(), await toasts())
            await pic("b_off")
        await W.step("Turn AI features off while Brain waits for an approval", s_off)

        async def s_clean(r):
            async def look(where):
                left = [x for x in await js(SEEN) if x != "Insight RCA"]           # search word of Safe diagnosis, whose local part stays
                S(r, f"no AI in: {where}", not left, left)
            await js("document.querySelectorAll('.toast').forEach(t => t.remove())")
            await js("if (!L.hotbar) toggleBar('hotbar'); setMultiTab(true)")
            await look("main window with all toolbars")
            await js("setMultiTab(false)")
            for m in ("file", "edit", "view", "session", "tools", "help"):
                await pg.click(f"#menubar [data-menu={m}]")
                S(r, f"menu {m}: no line at the start, at the end or twice", await js("(() => { const k = [...document.querySelector('#ctxmenu').children].map(x => x.tagName); return k[0] !== 'HR' && k.at(-1) !== 'HR' && !k.some((t, i) => t === 'HR' && k[i + 1] === 'HR'); })()"))
                left = await js(SEEN)
                S(r, f"no AI in: menu {m}", not left, left)
                await pg.keyboard.press("Escape")
            await pg.click("#btn-palette")
            for q in ("ai", "brain", "?why", "explain"):
                await pg.fill("#qc-target", q)
                got = await js("[...document.querySelectorAll('#pal-l .pi')].map(x => x.innerText)")
                S(r, f"palette, '{q}': only the switch", all("AI features" in x or not re.search(r"\b(AI|Brain|Explain sel\w*)\b", x.replace("DVSynq AI", "")) for x in got), got)
            await pg.fill("#qc-target", "")
            await look("command palette")
            await js("document.querySelectorAll('.overlay').forEach(x => x.remove())")
            for pn in ("sessions", "tunnels", "snippets", "tools", "sftp", "kube", "pulse", "kb", "docs", "search", "multirun"):
                await js(f"showPanel('{pn}')")
                await pg.wait_for_timeout(250)
                await look(f"panel {pn}")
            await js("showPanel('kb')")
            await pg.fill("#kb-q", "tunnel")
            await pg.press("#kb-q", "Enter")
            await pg.wait_for_timeout(700)
            S(r, "no AI button below the search results of Memory", not await pg.locator("#kb-ask").is_visible())
            for what, call in (("menu of a tab", f"tabMenu({{clientX:300,clientY:200}}, S.tabs.get('{A.id}'))"), ("menu of the terminal", f"termMenu({{clientX:300,clientY:200,shiftKey:true,stopPropagation(){{}},preventDefault(){{}}}}, S.tabs.get('{A.id}'))"),
                               ("menu of a session", "sessionMenu({clientX:100,clientY:200,stopPropagation(){},preventDefault(){}}, S.state.sessions.sessions[0])"),
                               ("menu of the view button", "viewMenu({clientX:300,clientY:60})")):
                await js(call)
                await look(what)
                await pg.keyboard.press("Escape")
                await js("document.querySelector('#ctxmenu').classList.add('hidden')")
            await js("shots.length || shoot('tab')") if await js("typeof shots !== 'undefined'") else await js("shoot('tab')")
            await pg.wait_for_timeout(900)
            await look("screenshots")
            await W.close_modal()
            for what, call in (("text workbench", "textWorkbench('b\\na')"), ("filter lines", "filterDlg()"), ("compare", "compareDlg()"), ("new MOP", "newMop()"), ("cheat sheet", "newCheatsheet()"),
                               ("network tools", "networkDlg()"), ("scripts", "scriptsDlg()"), ("session logs", "logsDlg()"), ("export terminals", "exportTerminals()"), ("new tunnel", "editTunnel({})"),
                               ("session window", "editSession({})"), ("vault", "identitiesDlg()"), ("shortcuts", "shortcutGuide()"), ("safe diagnosis", "safeDiagnosis()")):
                await js(call)
                await pg.wait_for_selector(".overlay")
                await pg.wait_for_timeout(250)
                S(r, f"{what} is open", bool(await pg.locator(".overlay").inner_text()))
                left = [x for x in await js(SEEN) if not (what == "safe diagnosis" and x == "Safe diagnosis · evidence only")]
                S(r, f"no AI in: {what}", not left, left)
                await W.close_modal()
            await js("brandAbout()")
            S(r, "About is open", await pg.locator("#ab-li").count() == 1)
            await W.close_modal()
            await js("settingsDlg()")
            await pg.click(".mtabs [data-mt=ai]")
            S(r, "Settings, AI agent: only the switch", await pg.locator("#a-on").is_visible() and not await pg.locator("#a-prov").is_visible())
            await pic("c_settings")
            await W.close_modal()
        await W.step("Off: no AI in any menu, panel, dialog or tooltip", s_clean)

        async def s_none(r):
            n = len(model.requests)
            await term()
            for k in ("Control+Shift+A", "Control+Shift+E"):
                await js("document.querySelectorAll('.toast').forEach(t => t.remove())")
                await js("S.tabs.get(S.active).term.selectAll()")
                await pg.keyboard.press(k)
                await pg.wait_for_timeout(250)
                S(r, f"{k} only says that AI is off", "AI features are off" in await toasts() and not await js("panelVisible('agent')"), await toasts())
            await js("S.tabs.get(S.active).term.clearSelection()")
            await js("for (const m of ['send', 'queue', 'now']) wsSend({t: 'agent_ask', mode: m, text: 'hello', ui: uiCtx()}); wsSend({t: 'agent_regenerate', uid: ''}); showPanel('agent'); movePanel('agent', 'left'); askAgent('x')")
            await pg.wait_for_timeout(600)
            S(r, "messages sent past the window are refused by the engine", not a.busy and not a.queue and not await js("panelVisible('agent')"))
            codes = await js("""Promise.all([['/api/ai/test','POST'],['/api/ai/models','POST'],['/api/ai/discover','POST'],['/api/ai/browser','POST'],['/api/agent/conversations','GET'],['/api/agent/export','POST'],['/api/attachments','GET']]
                .map(([u, m]) => fetch(u, {method: m, body: m === 'GET' ? undefined : '{}'}).then(x => x.status)))""")
            S(r, "every AI address answers 403", set(codes) == {403}, codes)
            await js("setMultiTab(false)")
            await pg.fill("#cmd-input", "# just a comment")
            await pg.press("#cmd-input", "Enter")
            S(r, "a line with # goes to the shell as it is", await W.wait_text(A.id, "# just a comment"))
            S(r, "nothing was sent to the provider", len(model.requests) == n, len(model.requests))
            q = await loop.run_in_executor(None, lambda: subprocess.run([sys.executable, "-m", "dvsynq", "--data-dir", data, "ask", "hi"], cwd=ROOT, capture_output=True, text=True, timeout=60))
            S(r, "dvsynq ask in the console says that AI is off", q.returncode and "turned off" in q.stderr + q.stdout, (q.returncode, q.stderr[-200:]))
            await js("document.querySelectorAll('.toast').forEach(t => t.remove()); setTimeout(() => api('/api/agent/conversations')); 1")
            await pg.wait_for_timeout(900)
            S(r, "a request that was on its way when AI was turned off gets a message, not an error", "AI features are turned off" in await toasts() and not errors, (await toasts(), errors))
        await W.step("Off: no request leaves, whatever is pressed or sent", s_none)

        async def s_rest(r):
            await term()
            await pg.keyboard.type("echo WORKS_$((6*7))\n")
            S(r, "terminal", await W.wait_text(A.id, "WORKS_42"))
            await js(f"S.sftp.tab = '{A.id}'; S.sftp.path = '/etc'; showPanel('sftp'); renderSftp()")
            S(r, "Transfer lists files", await until(lambda: pg.locator("#sftp-list >> text=hostname").count()))
            rr = await js(f"post('/api/multirun', {{tabs: ['{A.id}', '{B.id}'], connections: Object.fromEntries(['{A.id}', '{B.id}'].map(i => [i, S.tabs.get(i).info.connection_id])), command: 'echo MR_$((1+1))', confirmed: true}})")
            S(r, "one command on two tabs", [x["stdout"].strip()[-4:] for x in rr["results"]] == ["MR_2", "MR_2"], rr)
            S(r, "Memory search", (await js("api('/api/kb/search?q=tunnel')")) and not await js("!!document.querySelector('#kb-results .err')"))
            await js("newMop()")
            await pg.fill("#m-title", "Check without AI")
            await pg.click(".mf .btn.primary")
            S(r, "New MOP", await until(lambda: any("Check" in f.name for f in (Path(data) / "documents").iterdir())), [f.name for f in (Path(data) / "documents").iterdir()])
            await W.close_modal()
            await pick("tools", "Diagnose")
            await pg.fill("#rca-input", "ERROR: No space left on device")
            await pg.click("#rca-preview")
            await until(lambda: pg.locator("#rca-review").is_visible())
            S(r, "Safe diagnosis checks the evidence on this PC", "L1" in await pg.inner_text("#rca-signals") and not await pg.locator("#rca-share").is_visible(), await pg.inner_text("#rca-signals"))
            await pic("d_local")
            await W.close_modal()
            colour = await js("post('/api/classify', {command: 'rm -rf /data'})")
            S(r, "the colours for safe and dangerous commands", "danger" in json.dumps(colour), colour)
            await pg.reload()
            await pg.wait_for_selector("#sess-tree .folder", state="attached")
            await pg.wait_for_timeout(700)
            S(r, "after a reload AI is still off", await js("document.documentElement.classList.contains('ai-off')") and not await js(SEEN), await js(SEEN))
            await js("settingsDlg()")
            await pg.click(".mf .btn.primary")
            await pg.wait_for_timeout(500)
            S(r, "Save in Settings does not turn it on", not st.ai_on())
        await W.step("Off: everything else works", s_rest)

        async def s_on(r):
            await js("setUiMode('full')")
            now = json.loads(json.dumps(st.settings["ai"]))
            S(r, "provider, model, mode and limits are untouched", {k: v for k, v in now.items() if k != "enabled" and k in kept["ai"] and k not in ("ca_file", "proxy", "timeout")} == {k: v for k, v in kept["ai"].items() if k not in ("enabled", "ca_file", "proxy", "timeout")}, now)
            await js("settingsDlg()")
            await pg.click(".mtabs [data-mt=ai]")
            await pg.check("#a-on")
            await pg.wait_for_timeout(500)
            S(r, "the switch in Settings works at once and shows the options", st.ai_on() and await pg.locator("#a-prov").is_visible())
            await pic("e_settings_on")
            await W.close_modal()
            S(r, "the Brain panel is back where it was", await js("panelVisible('agent')") and await js("findPanel('agent').dock") == "right")
            S(r, "the chat is still there", "The disk is fine." in await pg.text_content("#agent-log"))
            S(r, "the AI entries are back", await js("Omni.find('explain selected').some(i => i.id === 'explain')"))
            model.script = [{"content": "Back again."}]
            await term()
            await pg.fill("#agent-input", "still there?")
            await pg.press("#agent-input", "Enter")
            S(r, "Brain answers and still knows the chat", await until(lambda: pg.locator("#agent-log >> text=Back again.").count()) and "is the disk fine?" in json.dumps(model.requests[-1]))
            async def looks():
                await pg.mouse.move(700, 400)                    # a button under the mouse has another colour
                return await js("""(() => { const b = document.querySelector('#ai-toggle'), c = e => getComputedStyle(e).backgroundColor, m = [...document.querySelectorAll('#tabbar .ai-mark')], words = [...new Set(m.filter(e => e.offsetWidth).map(e => e.innerText))].join();
                    return { text: b.innerText.trim(), checked: b.getAttribute('aria-checked'), button: c(b), tabs: m.length, mark: [...new Set(m.map(c))], tip: m[0].title, words, wide: b.getBoundingClientRect().width > 40 }; })()""")
            for mode in ("full", "minimal"):
                await js(f"setUiMode('{mode}')")
                green = await looks()
                await pg.click("#ai-toggle")
                await until(lambda: not st.ai_on(), 4)
                await pg.wait_for_timeout(400)
                grey = await looks()
                await pic(f"g_button_off_{mode}")
                await pg.focus("#ai-toggle")
                await pg.keyboard.press("Space")
                await until(lambda: st.ai_on(), 4)
                await pg.wait_for_timeout(400)
                S(r, f"{mode} look: the switch in the status bar says AI on or AI off and changes colour", (green["text"], green["checked"], grey["text"], grey["checked"]) == ("AI on", "true", "AI off", "false") and green["button"] != grey["button"] and green["wide"], (green, grey))
                S(r, f"{mode} look: with AI off every open tab says NO AI", green["tabs"] == grey["tabs"] == 2 and len(grey["mark"]) == 1 and (green["words"], grey["words"]) == ("", "NO AI") and "on" in green["tip"] and "off" in grey["tip"], (green, grey))
                S(r, f"{mode} look: the space bar turns it on again", await looks() == green)
            for th in ("windows-light", "windows-dark", "high-contrast", "dvsynq"):
                await js(f"setTheme('{th}', 'auto')")
                await pg.wait_for_timeout(200)
                await pic(f"h_{th}_on")
                await js("setAi(false)")
                await pg.wait_for_timeout(300)
                await pic(f"i_{th}_off")
                await js("setAi(true)")
            await pick("tools", "AI features")
            off_ = not st.ai_on()
            await pick("tools", "AI features")
            S(r, "Tools > AI features switches off and on", off_ and st.ai_on())
            await pg.keyboard.press("Control+Shift+P")
            await pg.fill("#qc-target", "turn off ai")
            await pg.press("#qc-target", "Enter")
            await pg.wait_for_timeout(400)
            off_ = not st.ai_on()
            await pg.keyboard.press("Control+Shift+P")
            await pg.fill("#qc-target", "turn on ai")
            await pg.press("#qc-target", "Enter")
            await pg.wait_for_timeout(400)
            S(r, "the command palette too", off_ and st.ai_on())
            await pic("f_on")
        await W.step("On again: chat, settings and panel as before", s_on)
        await b.close()
    stop()
    await runner.cleanup()
    res = {"title": f"DVSynq {__version__}: AI features off and on", "steps": W.steps, "page_errors": errors,
           "counts": {k: sum(1 for s in W.steps if s["status"] == k) for k in ("PASS", "FAIL", "SKIP")},
           "started": time.strftime("%Y-%m-%d %H:%M:%S"), "platform": sys.platform}
    await evidence_shots(W.steps, W.shots, res["title"])
    (out / "ui_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"\nAISWITCH: {res['counts']}  page errors: {len(errors)} {errors[:3]}")
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="aiswitch_out")
    res = asyncio.run(run(Path(ap.parse_args().out)))
    sys.exit(1 if res["counts"]["FAIL"] or res["page_errors"] else 0)
