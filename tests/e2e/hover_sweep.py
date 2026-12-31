"""Hover help: every button, field and option of every window explains itself, menus too. Fails when a new option has no help.

    sudo bash tests/e2e/setup_sshd.sh && python tests/e2e/hover_sweep.py --out hover_out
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
from dvsynq import __version__  # noqa: E402
from dvsynq.__main__ import _free_port, start_server  # noqa: E402

# every window, and what has to be open for it
WINDOWS = ["themeDlg()", "askPassword({session:'x',tab:S.active})", "editSession({})", "tabSettings(S.tabs.get(S.active))", "editSnippet({})", "editTunnel({})", "newCheatsheet()", "newMop()", "importDlg()", "exportDlg()",
           "identitiesDlg()", "networkDlg()", "jwtDlg()", "scriptsDlg()", "logsDlg()", "layoutsDlg()", "settingsDlg()", "yamlCheck()", "certCheck()", "customApiDlg()",
           "customApiDlg({key_source:'sso'})", "customApiDlg({key_source:'command'})", "localAiDlg()", "deck()", "outputView({cmd:'x',text:'NAME  SIZE\\nweb   10\\ndb   20'})",
           "outputView({cmd:'x',text:'{\"a\":1}'})", "safeDiagnosis()", "brandAbout()", "mopCheck()", "colourPicker(S.tabs.get(S.active))", "findTerminal()", "pageView(S.tabs.get(S.active))",
           "SearchUI.open(true,S.tabs.get(S.active))", "SearchUI.goToLine()", "shotGallery()", "filterDlg()", "compareDlg()", "textWorkbench('a')", "regexDlg()", "commandBuilder()", "myCommands()", "diagnoseDlg()",
           "exportTerminals()", "$('#agent-model').click()"]
# what a person can use and what has neither a title nor a help text. Rows of lists that show their own text do not count
NO_HELP = """scope => { const root = scope === 'window' ? document.body : [...document.querySelectorAll('.overlay')].at(-1); if (!root) return null;
  const all = [...root.querySelectorAll('button,select,input:not([type=hidden]),textarea,summary')].filter(e => e.offsetWidth && !e.closest('.xterm,.help-win,.tab') && (scope !== 'window' || !e.closest('.overlay')));
  return [all.length, all.filter(e => !e.title && !e._title && !e.matches('[data-close]') && !hintFor(e) && !hintTarget(e)?.title && !(e.closest('label[title]'))).map(e => (e.id || e.name || JSON.stringify(e.dataset)) + ' ' + (e.innerText || e.placeholder || '').slice(0, 40))]; }"""


async def run(out: Path):
    from playwright.async_api import async_playwright
    W, loop = Sweep(out), asyncio.get_running_loop()
    core, link, _, stop = await loop.run_in_executor(None, start_server, _free_port(), tempfile.mkdtemp(prefix="dt_hover_"))
    st, W.core, S = core.store, core, W.chk
    async with async_playwright() as p:
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        b = await (p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch())
        ctx = await held(await b.new_context(viewport={"width": 1600, "height": 950}))
        await ctx.grant_permissions(["clipboard-read", "clipboard-write"])
        W.pg = pg = await ctx.new_page()
        js = pg.evaluate
        errors: list[str] = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.on("dialog", lambda d: asyncio.ensure_future(d.dismiss()))
        await pg.goto(link)
        await pg.wait_for_timeout(1000)
        for n in ("LONDON", "OSLO"):
            s = st.upsert_session({"name": n, "folder": "Shop", "host": "127.0.0.1", "port": 2222, "username": "opsuser", "auth": "password", "save_password": True}, PW)
            await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(core.tabs.open(dict(s), PW), core.tabs.loop))
        st.snippets = [{"id": "s1", "name": "pods", "command": "kubectl get pods", "folder": "K8s", "pinned": True}]
        st.layouts = {"Morning": {"tabs": []}}
        st.upsert_identity({"name": "ops", "username": "opsuser", "auth": "password"}, "x")
        await pg.reload()
        await pg.wait_for_selector(".tw.active .xterm")
        await pg.wait_for_timeout(1000)
        close = "document.querySelectorAll('.overlay').forEach(x => x.remove())"
        tip = "(() => { const t = document.querySelector('#tip'); return t.hidden ? '' : t.innerText; })()"

        async def rest(sel, wait=700):
            await pg.mouse.move(3, 940)
            await pg.wait_for_timeout(500)
            await pg.hover(sel)
            await pg.wait_for_timeout(wait)
            return await js(tip)

        async def pic(n):
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}{n}.png"))

        async def s_windows(r):
            total, bad = 0, {}
            for d in WINDOWS:
                await js("(async () => { " + d + "; })()")
                await pg.wait_for_timeout(500)
                pages = await js("document.querySelectorAll('.overlay .mtabs button, .overlay .ptree button').length")
                for i in range(pages or 1):
                    if pages:
                        await js(f"document.querySelectorAll('.overlay .mtabs button, .overlay .ptree button')[{i}].click()")
                    await js("document.querySelectorAll('.overlay details').forEach(x => x.open = true)")
                    await pg.wait_for_timeout(80)
                    got = await js(NO_HELP, "dialog")
                    if got is None:
                        bad[d] = ["the window did not open"]
                        continue
                    total += got[0]
                    if got[1]:
                        bad.setdefault(d, []).extend(got[1])
                await js(close)
            S(r, f"{total} controls in {len(WINDOWS)} windows, all with help", total > 900 and not bad, json.dumps(bad)[:1500])
            await js("commandBuilder()")
            await pg.wait_for_timeout(400)
            await pg.click("[data-b='2']")
            await js("document.querySelectorAll('.overlay details').forEach(x => x.open = true)")
            got = await js(NO_HELP, "dialog")
            S(r, "the second step of the command builder too", got[0] > 8 and not got[1], got)
            await js(close)
        await W.step("Every option of every window has a help text", s_windows)

        async def s_main(r):
            for mode in ("full", "minimal"):
                await js(f"setUiMode('{mode}')")
                await pg.wait_for_timeout(500)
                bad = set()
                for pn in ("sessions", "tunnels", "snippets", "agent", "sftp", "kube", "pulse", "kb", "docs", "multirun"):
                    await js(f"showPanel('{pn}')")
                    await pg.wait_for_timeout(250)
                    bad |= set((await js(NO_HELP, "window"))[1])
                S(r, f"{mode} view: every button and field of the bars and panels", not bad, sorted(bad))
            bad = []
            for m in ("file", "edit", "view", "session", "tools", "help"):
                await js(f"openMenu('{m}')")
                bad += await js("[...document.querySelectorAll('#ctxmenu > div')].filter(e => !hintFor(e)).map(e => e.innerText)")
            S(r, "every entry of the menus", not bad, bad)
            bad = []
            for f in ("sessionMenu(ev, S.state.sessions.sessions[0])", "folderMenu(ev, 'Shop')", "tabMenu(ev, S.tabs.get(S.active))", "termMenu(ev, S.tabs.get(S.active))"):
                await js("(() => { const ev = { clientX: 300, clientY: 200, shiftKey: true, preventDefault() {}, stopPropagation() {} }; " + f + "; })()")
                bad += await js("[...document.querySelectorAll('#ctxmenu > div')].filter(e => !hintFor(e)).map(e => e.innerText)")
            S(r, "every entry of the right-click menus of sessions, folders, tabs and terminals", not bad, bad)
            await pg.keyboard.press("Escape")
            await js("document.querySelector('#ctxmenu').classList.add('hidden')")
        await W.step("Bars, panels and menus", s_main)

        async def s_show(r):
            await js("editSession({}, { cat: 'proxy' })")
            await pg.wait_for_timeout(500)
            t = await rest("#f-pxt")
            S(r, "resting on a field explains it", "proxy" in t and "SOCKS 5" in t, t)
            hit = await js("(() => { const a = document.querySelector('#tip').getBoundingClientRect(), f = document.querySelector('#f-pxt').getBoundingClientRect(); return !(a.right <= f.left || a.left >= f.right || a.bottom <= f.top || a.top >= f.bottom); })()")
            S(r, "the box does not cover the field", not hit)
            await pic("a_field")
            await js("document.querySelector('.ptree [data-mt=tunnels]').click()")
            await rest("#f-tdst")
            hit = await js("(() => { const a = document.querySelector('#tip').getBoundingClientRect(); return ['#f-tdst', '#f-tadd', '#f-tsp'].filter(s => { const f = document.querySelector(s).getBoundingClientRect(); return !(a.right <= f.left || a.left >= f.right || a.bottom <= f.top || a.top >= f.bottom); }); })()")
            S(r, "nor the fields and buttons beside it", not hit, hit)
            await js("document.querySelector('.ptree [data-mt=proxy]').click()")
            t = await rest(".mtab[data-mt=proxy] label:text-is('SSH jump host')")
            S(r, "resting on the words beside a field explains it too", "ssh -J" in t, t)
            await pg.mouse.move(3, 940)
            await pg.wait_for_timeout(300)
            S(r, "it goes away with the mouse", not await js(tip))
            await pg.focus("#f-pxh")
            await pg.keyboard.press("Shift+F1")
            t = await js(tip)
            S(r, "Shift+F1 explains the field with the cursor", "Address of the proxy" in t, t)
            await pg.keyboard.type("gw")
            S(r, "typing removes the box, and the text arrives", not await js(tip) and await pg.input_value("#f-pxh") == "gw")
            await js(close)
            await js("openMenu('session')")
            await pg.wait_for_timeout(200)
            t = await rest("#ctxmenu > div:nth-of-type(3)")
            S(r, "a menu entry says what it does, beside the menu", "Test the proxy" in t and await js("(() => { const a = document.querySelector('#tip').getBoundingClientRect(), m = document.querySelector('#ctxmenu').getBoundingClientRect(); return a.left >= m.right || a.right <= m.left; })()"), t)
            await pic("b_menu")
            await js("document.querySelector('#ctxmenu').classList.add('hidden'); document.querySelector('#tip').hidden = true")
        await W.step("How the help appears", s_show)

        async def s_off(r):
            await js("settingsDlg()")
            await pg.wait_for_timeout(400)
            t = await rest("#s-prodguard")
            S(r, "the settings are explained", "SAFE" in t and "NORMAL" in t, t)
            await pic("a_settings")
            await pg.uncheck("#s-hover")
            await pg.click(".modal .mf >> text=Save")
            await pg.wait_for_timeout(700)
            S(r, "it can be turned off", st.settings["hover_help"] is False)
            S(r, "... then no box appears", not await rest("#safe-toggle"))
            await js("showPanel('sessions')")
            await pg.wait_for_timeout(300)
            await pg.focus("#sess-filter")
            await pg.keyboard.press("Shift+F1")
            S(r, "... only when you ask with Shift+F1", "Part of a name" in await js(tip), await js("[document.querySelector('#tip').innerText, document.activeElement.id, document.querySelector('#sess-filter').offsetWidth]"))
            await js("post('/api/settings', { hover_help: true }).then(s => { S.settings = s; })")
            await pg.wait_for_timeout(400)
            S(r, "on again", "SAFE" in (await rest("#safe-toggle")).upper())
            await pg.mouse.move(3, 940)
        await W.step("Settings: turn it off and on", s_off)

        async def s_texts(r):
            src = "".join((ROOT / "dvsynq/static" / f).read_text() for f in os.listdir(ROOT / "dvsynq/static") if f.endswith((".js", ".html")) and f != "hover.js")
            hints = await js("HINTS")
            gone = [k for k in hints if k[0] == "#" and not any(x in src for x in (f'id="{k[1:]}"', f'sel("{k[1:]}"', f"id='{k[1:]}'"))]
            S(r, "no text for an option that is gone", not gone, gone)
            long = {k: len(v) for k, v in hints.items() if len(v) > 240}
            S(r, f"{len(hints)} texts, all short enough to read at a glance", not long, long)
            bad = {k: v for k, v in hints.items() if not v or v.endswith(".") and ". " not in v and "\n" not in v or "  " in v or "TODO" in v}
            S(r, "written alike: no final full stop in a single sentence, no double spaces", not bad, bad)
            await js("setAi(false)")
            await pg.wait_for_timeout(500)
            await js("settingsDlg()")
            await pg.wait_for_timeout(300)
            seen = await js("[...document.querySelectorAll('.overlay .mtab[data-mt=g] :is(input,select,button), #toolbar button')].filter(e => e.offsetWidth).map(e => hintFor(e)).filter(t => /\\bBrain\\b/.test(t))")
            S(r, "with AI off no help text speaks of Brain", not seen, seen)
            await js(close)
            await js("setAi(true)")
        await W.step("The texts", s_texts)
        await b.close()
    stop()
    res = {"title": f"DVSynq {__version__}: hover help", "steps": W.steps, "page_errors": errors,
           "counts": {k: sum(1 for s in W.steps if s["status"] == k) for k in ("PASS", "FAIL", "SKIP")},
           "started": time.strftime("%Y-%m-%d %H:%M:%S"), "platform": sys.platform}
    await evidence_shots(W.steps, W.shots, res["title"])
    (out / "ui_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"\nHOVER: {res['counts']}  page errors: {len(errors)} {errors[:3]}")
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="hover_out")
    res = asyncio.run(run(Path(ap.parse_args().out)))
    sys.exit(1 if res["counts"]["FAIL"] or res["page_errors"] else 0)
