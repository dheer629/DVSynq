"""The Help window: every tab, the search, every button in it, all menu entries explained, with and without AI. Real browser, real SSH.

    sudo bash tests/e2e/setup_sshd.sh && python tests/e2e/help_sweep.py --out help_out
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

os.environ.setdefault("DVSYNQ_UI", "minimal")                # the view of a new installation
from hold import held  # noqa: E402
from ui_sweep import PW, Sweep, evidence_shots  # noqa: E402
from dvsynq import __version__  # noqa: E402
from dvsynq.__main__ import _free_port, start_server  # noqa: E402

async def run(out: Path):
    from playwright.async_api import async_playwright
    W, loop = Sweep(out), asyncio.get_running_loop()
    data = tempfile.mkdtemp(prefix="dt_help_")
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
            await (d.accept() if accept[0] else d.dismiss())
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

        async def rows(tab):
            return await js(f"[...document.querySelectorAll('.help-win .mtab[data-mt={tab}] section:not([hidden]):not(.bd-top)')].filter(s => !s.classList.contains('bd-hits') || !s.hidden).reduce((n, s) => n + (s.querySelectorAll('tr:not([hidden]),[data-b]:not([hidden])').length || 1), 0)")

        async def name():
            return (await pg.inner_text(".help-win .mh")).replace("\n", " ")

        TABS = {"start": 15, "keys": 60, "cmds": 160, "build": 40, "tricks": 40, "menus": 95, "marks": 20, "brain": 20, "cli": 30, "fix": 20, "guide": 40}

        async def s_tabs(r):
            await clear()
            sent = A.bytes_out
            await pg.keyboard.press("F1")
            await pg.wait_for_selector(".help-win")
            S(r, "F1 opens Help on Start here", "Start here" in await name(), await name())
            await pg.evaluate("Promise.all(document.querySelector('.overlay').getAnimations({subtree: true}).map(a => a.finished.catch(() => 0)))")       # it opens with a movement: measured when it stands still
            box = await js("(() => { const r = document.querySelector('.help-win').getBoundingClientRect(); return [r.width / innerWidth, r.height / innerHeight]; })()")
            S(r, "the window is large", box[0] > .8 and box[1] > .85, box)
            await until(lambda: js("!document.querySelector('.help-win').textContent.includes('Loading …')"), 8)
            S(r, "there are eleven tabs", await js("[...document.querySelectorAll('.help-win .mtabs button')].map(b => b.dataset.mt)") == list(TABS))
            for tab, least in TABS.items():
                await pg.click(f".help-win .mtabs [data-mt={tab}]")
                n = await rows(tab)
                S(r, f"{tab}: at least {least} entries, only this tab is shown", n >= least and await js("[...document.querySelectorAll('.help-win .mtab')].filter(p => p.offsetParent).map(p => p.dataset.mt).join()") == tab, n)
                await pic("a_" + tab)
            wide = await js("[...document.querySelectorAll('.help-win .mtabs button')].flatMap(b => { b.click(); const m = document.querySelector('.help-win .mb'); return m.scrollWidth > m.clientWidth + 1 ? [b.dataset.mt] : []; })")
            S(r, "no tab is wider than the window", not wide, wide)
            await pg.keyboard.press("Control+Tab")
            S(r, "Ctrl+Tab goes to the next tab", "Start here" in await name(), await name())
            await pg.click(".help-win .mtabs [data-mt=guide]")
            await pg.locator(".help-win .mtab.active .hp-chips .btn").filter(has_text="Macros").click()
            await pg.wait_for_timeout(200)
            S(r, "the index of the guide jumps to its part", await js("(() => { const h = [...document.querySelectorAll('.mtab.active section h3')].find(x => x.textContent === 'Macros').getBoundingClientRect(), t = document.querySelector('.help-win .mtabs').getBoundingClientRect(); return h.top >= t.bottom - 2 && h.top < t.bottom + 120; })()"))
            S(r, "the guide shows formatted text, not marks", not await js("/\\*\\*|^#|```/m.test([...document.querySelectorAll('.hp-doc')].map(x => x.innerText).join('\\n'))"))
            await pg.keyboard.press("Escape")
            S(r, "Esc closes it, and nothing was sent to the server", not await pg.locator(".help-win").count() and A.bytes_out == sent)
        await W.step("Help: every tab", s_tabs)

        async def s_search(r):
            await term()
            await pg.keyboard.press("Control+/")
            await pg.wait_for_timeout(700)
            S(r, "Ctrl+/ opens the shortcuts", "Keyboard shortcuts" in await name())
            await pg.keyboard.type("roll back deployment")
            await pg.wait_for_timeout(300)
            S(r, "no shortcut has these words: Help goes to a tab that has them", "DevOps commands" not in await js("document.querySelector('.mtabs [data-mt=keys]').className") and await rows(await js("document.querySelector('.help-win .mtabs .active').dataset.mt")) >= 1, await name())
            for q, tab, want in (("tunnel", "fix", "Tunnel port already in use"), ("ctrl+shift+j", "keys", "Screenshot of this terminal"), ("certificate expiry", "cmds", "openssl"), ("uniq", "tricks", "Count repeated lines"), ("Vault", "menus", "Credential vault")):
                await pg.fill("#hp-q", q)
                await pg.wait_for_timeout(300)
                n = await js(f"document.querySelector('.help-win .mtabs [data-mt={tab}] i').textContent")
                await pg.click(f".help-win .mtabs [data-mt={tab}]")
                S(r, f"\"{q}\": {tab} shows only matches, and the number on the tab is right", want.lower() in (await pg.inner_text(".help-win .mtab.active")).lower() and int(n) == await rows(tab), n)
            await pic("a_search")
            await pg.fill("#hp-q", "<img src=x onerror=alert(1)>")
            await pg.wait_for_timeout(300)
            S(r, "nothing found is said, and the text is not run as HTML", "Nothing here" in await pg.inner_text(".help-win .mtab.active") and not dialogs)
            await pg.fill("#hp-q", "")
            await pg.wait_for_timeout(300)
            S(r, "an empty search shows everything again", await rows("cmds") >= 160)
            await W.close_modal()
        await W.step("Help: one search for all tabs", s_search)

        async def s_menus(r):
            none = await js("Object.entries(menuHelp()).flatMap(([m, rows]) => rows.filter(x => !x[1]).map(x => m + ' > ' + x[5]))")
            S(r, "every menu entry has an explanation", not none, none)
            have = await js("Object.values(menuHelp()).flat().map(x => x[5])")
            allm = await js("Object.entries(MENUS).flatMap(([k, f]) => f().filter(x => x !== '-').map(x => plainLabel(x[0].split('   ')[0])).slice(0, k === 'window' ? 10 : 99))")
            S(r, "and none is missing", not [x for x in allm if x and x != "Help" and x not in have and x not in ("LONDON", "OSLO")], [x for x in allm if x not in have])
            keys = await js("Object.fromEntries(shortcutGroups()['Editing and view'].concat(shortcutGroups()['Files and tabs']))")
            S(r, "the keys in the list are the keys in the menus", keys.get("Ctrl+Shift+Q", "").startswith("Commands") and "Ctrl+Shift+G" in keys and "Ctrl+Shift+M" in keys)
        await W.step("Help: all features are explained", s_menus)

        async def s_buttons(r):
            bad = []
            total = 0
            await js("window.print = () => {}; window.prompt = () => null; HTMLInputElement.prototype.showPicker = () => {}")
            for tab in ("start", "tricks", "brain"):
                await js(f"helpCenter('{tab}')")
                n = await pg.locator(".help-win .mtab.active [data-act]").count()
                await W.close_modal()
                for i in range(n):
                    before = len(errors)
                    await js(f"helpCenter('{tab}')")
                    b = pg.locator(".help-win .mtab.active [data-act]").nth(i)
                    label = await js(f"document.querySelectorAll('.help-win .mtab.active [data-act]')[{i}].closest('tr').children[0].textContent")
                    if label in ("Your data stays here",):
                        await W.close_modal()
                        continue
                    await b.click()
                    await pg.wait_for_timeout(350)
                    total += 1
                    if (await pg.locator(".help-win").count() and "Command builder" not in await name()) or len(errors) > before:
                        bad.append((tab, label, errors[before:]))
                    await js("KeyTips.active() && document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true })); document.querySelectorAll('.overlay').forEach(x => x.remove()); setMultiTab(false); if (L.focus) toggleFocus()")
            S(r, f"{total} buttons in the tabs do their work without an error", total > 25 and not bad, bad)
            await js("resetLayout()")
            await js("helpCenter('brain')")
            await pg.locator(".help-win .mtab.active [data-act]").first.click()
            await pg.wait_for_timeout(400)
            S(r, "Put in Brain writes the question and does not send it", await js("document.activeElement.value") == "Why does this pod keep restarting?", await js("document.activeElement.value"))
            await js("document.activeElement.value = ''; resetLayout()")
            await clear()
            await js("helpCenter('cmds')")
            row = pg.locator(".help-win .mtab.active tr").filter(has_text="Roll back a deployment")
            await pg.wait_for_timeout(500)
            S(r, "every command has its colour", await js("[...document.querySelectorAll('.hp-r')].every(x => /🟢|🟠|🔴/u.test(x.textContent))") and "🔴" in await row.inner_text())
            await row.locator("text=Copy").click()
            await pg.wait_for_timeout(200)
            S(r, "Copy leaves Help open", await js("navigator.clipboard.readText()") == "kubectl rollout undo deployment/<deployment>" and await pg.locator(".help-win").count() == 1, await js("navigator.clipboard.readText()"))
            await row.locator("text=Fill in").click()
            await pg.wait_for_timeout(400)
            S(r, "Fill in opens the command deck with this command", await pg.inner_text(".dk-i.sel b") == "Roll back a deployment" and not await pg.locator(".help-win").count())
            await pg.fill("[data-f=deploy]", "web")
            await pg.click(".mf .btn.primary")
            await pg.wait_for_timeout(400)
            S(r, "it is typed at the prompt and not run", (await line()).endswith("kubectl rollout undo deployment/web"), await line())
            await clear()
            await js("helpCenter('menus')")
            await pg.locator(".help-win .mtab.active tr").filter(has_text="Regex tester").locator("text=Open").click()
            await pg.wait_for_timeout(400)
            S(r, "Open starts the feature", await pg.locator("#rx-p").count() == 1)
            await W.close_modal()
        await W.step("Help: every button", s_buttons)

        async def s_build(r):
            f = Path("/tmp/dvs_pods.txt")
            f.write_text("NAMESPACE   NAME                        READY   STATUS    RESTARTS   AGE\nshop        web-5b8d7f9c46-hx6rp        1/1     Running   0          3d4h\npayments    ledger-0                    1/1     Running   0          21d\n")
            f.chmod(0o644)
            await clear()
            await pg.keyboard.type(f"cat {f}\n")
            await pg.wait_for_timeout(600)
            await js("localStorage.removeItem('dvsynq_builder'); helpCenter('build')")
            await pg.wait_for_timeout(600)

            async def out():
                return await pg.inner_text(".bd-out pre")

            async def task(n):
                if await pg.locator(".bd-form").is_visible():
                    await pg.click("[data-do=back]")
                    await pg.wait_for_timeout(200)
                await pg.locator(".bd-pick section:not(.bd-top):not(.bd-hits) .bd-t").filter(has=pg.locator("b", has_text=n)).first.click()

            def opt(n):
                return pg.locator(".bd-opts .bd-f,.bd-opts .chk").filter(has_text=n).first.locator("input,select").first
            S(r, "step 1 is only a choice of tasks, the most used first", await pg.locator(".bd-pick").is_visible() and not await pg.locator(".bd-form").is_visible() and await pg.locator(".bd-top .bd-t").count() == 8)
            await pic("a_choose")
            for q, want in (("logs of a pod", "Read the logs of a pod"), ("how do I find big files", "Find files"), ("restart a service", "Start, stop or restart a service"), ("shell in a container", "Open a shell in a container"), ("unzip", "Unpack an archive"),
                            ("who uses port", "See open ports"), ("disk full", "See what uses the disk space"), ("Find all files larger than 100MB in /var", "Find files"), ("Why did my pod crash, show the log before the restart", "Read the logs of a pod"), ("compress a directory", "Pack a folder"), ("certificate expiry", "Check a certificate"), ("port-forward", "Reach a pod or service from here"), ("restart deployment", "Restart or roll back a deployment")):
                await pg.fill("#hp-q", q)
                await pg.wait_for_timeout(250)
                got = await js("[...document.querySelectorAll('.bd-hits .bd-t b')].map(b => b.textContent)")
                S(r, f"\"{q}\" finds: {want}", got[:1] == [want], got)
            await pg.fill("#hp-q", "logs of a pod")
            await pg.press("#hp-q", "Enter")
            await pg.wait_for_timeout(300)
            S(r, "Enter opens the first one", await pg.inner_text(".bd-form h2") == "Read the logs of a pod")
            S(r, "step 2 shows only a few fields, the rest is folded", await js("[...document.querySelectorAll('.bd-opts [data-o]')].filter(x => !x.closest('details:not([open])')).length") <= 7 and await pg.locator(".bd-opts summary").count() == 2)
            S(r, "the cursor is in the field that is needed, and it is named", await js("document.activeElement.closest('.need') !== null") and "Still needed: Pod" in await pg.inner_text(".bd-hint"), await pg.inner_text(".bd-hint"))
            sent = A.bytes_out
            await pg.click("[data-do=type]")
            await pg.wait_for_timeout(200)
            S(r, "nothing is typed before it is filled in", A.bytes_out == sent and await pg.locator(".help-win").count() == 1)
            await pg.locator(".bd-c button").filter(has_text="ledger-0").click()
            S(r, "one click on a pod from the screen fills pod and namespace", await out() == "kubectl -n payments logs ledger-0 --tail=200", await out())
            await pg.locator(".bd-c button").filter(has_text="web-5b8d7f9c46-hx6rp").click()
            await opt("Before the last restart").check()
            await pg.wait_for_timeout(300)
            await pic("a_fill")
            S(r, "the command is ready, with its colour in plain words", await out() == "kubectl -n shop logs web-5b8d7f9c46-hx6rp --previous --tail=200" and "Only reads" in await pg.inner_text(".bd-why") and "SAFE" in await pg.inner_text(".bd-risk"), await out())
            S(r, "fields, command and button fit without scrolling", await js("(() => { const m = document.querySelector('.help-win .mb'); return m.scrollHeight <= m.clientHeight + 1; })()"))
            await pg.locator(".bd-opts summary").last.click()
            await opt("Only lines with").fill("error|time out")
            await opt("Count the lines").check()
            await pg.locator(".bd-out summary").click()
            await until(lambda: js("document.querySelectorAll('.bd-steps li').length === 3"), 4)
            S(r, "What does it do? explains every step, without AI", "Keeps only lines" in await pg.inner_text(".bd-steps") and (await out()).endswith("| grep -iE 'error|time out' | wc -l"), await out())
            await opt("Follow").check()
            await pg.wait_for_timeout(300)
            S(r, "it warns when a command can never finish", "never ends" in await pg.inner_text(".bd-why"))
            await pg.click("[data-do=back]")
            await pg.wait_for_timeout(250)
            S(r, "All tasks shows all tasks again, not the last search", await rows("build") == 43 and await js("document.activeElement.id") == "hp-q", await rows("build"))
            await task("Delete a pod or resource")
            await pg.wait_for_timeout(300)
            S(r, "a task that deletes starts as a test only, which is not red", "NOT SAFE" not in await pg.inner_text(".bd-risk") and "--dry-run=server" in await out(), await out())
            await pg.locator(".bd-f").filter(has_text="Only test").locator("button", has_text="no, do it").click()
            await pg.wait_for_timeout(300)
            S(r, "one click makes it real, and red", "--dry-run" not in await out() and "NOT SAFE" in await pg.inner_text(".bd-risk"), await out())
            await task("Search text in files")
            await opt("Text").fill("it's $(id)")
            await opt("File or folder").fill("~/my logs/*.log")
            got = await out()
            S(r, "text is quoted, but ~ and * in a path still work", got.endswith("""-e 'it'\\''s $(id)' ~/'my logs/'*.log"""), got)
            await pg.click("[data-do=copy]")
            await pg.wait_for_timeout(200)
            S(r, "Copy", await js("navigator.clipboard.readText()") == got)
            n = len(st.snippets)
            await pg.click("[data-do=snip]")
            S(r, "Save as snippet adds one", await until(lambda: asyncio.sleep(0, len(st.snippets) == n + 1 and st.snippets[-1]["folder"] == "Builder"), 5), st.snippets[-1:])
            await pg.fill("#hp-q", "tcpdump")
            await pg.wait_for_timeout(300)
            S(r, "typing in the search box goes back to the tasks", await pg.locator(".bd-pick").is_visible() and await js("document.querySelector('.bd-hits b').textContent") == "Capture network traffic", await rows("build"))
            await pg.fill("#hp-q", "")
            await pg.wait_for_timeout(200)
            every = await js("""(async () => { const bad = []; const p = document.querySelector('.help-win .bd'); for (const b of [...p.querySelectorAll('section:not(.bd-top):not(.bd-hits) [data-b]')]) { b.click(); await new Promise(x => setTimeout(x, 30));
                const m = document.querySelector('.help-win .mb'), n = [...p.querySelectorAll('.bd-opts [data-o]')].filter(x => !x.closest('details:not([open])')).length; if (!n || n > 8 || m.scrollWidth > m.clientWidth + 1 || m.scrollHeight > m.clientHeight + 1) bad.push([b.textContent.slice(0, 40), n, m.scrollHeight - m.clientHeight]); } return bad; })()""")
            S(r, "every task has at most 8 fields to look at and needs no scrolling", not every, every)
            real = Path("/tmp/dvs_log dir")
            real.mkdir(exist_ok=True)
            (real / "a.log").write_text("one\nERROR two\nerror three\n")
            for p in (real, real / "a.log"):
                p.chmod(0o755)
            await task("Search text in files")
            await opt("Text").fill("error")
            await opt("Ignore upper").check()
            await opt("File or folder").fill("/tmp/dvs_log dir/*.log")
            cmd = await out()
            sent = A.bytes_out
            await pg.press(".bd-f.need input", "Enter")
            await pg.wait_for_timeout(500)
            S(r, "Enter in a field types it at the prompt and does not run it", (await line()).endswith(cmd) and A.bytes_out - sent == len(cmd) and not await pg.locator(".help-win").count(), await line())
            await pg.keyboard.press("Enter")
            S(r, "the command works on the server", await W.wait_text(A.id, "error three"))
            await js("helpCenter('build')")
            S(r, "what you used last is first the next time", await js("document.querySelector('.bd-top .bd-t b').textContent") == "Search text in files")
            await W.close_modal()
        await W.step("Help: command builder", s_build)

        async def s_ai(r):
            await js("setAi(false)")
            await pg.wait_for_timeout(600)
            await js("helpCenter()")
            await pg.wait_for_timeout(900)
            got = await js("[...document.querySelectorAll('.help-win .mtabs button')].map(b => b.dataset.mt)")
            S(r, "AI off: no Brain tab", got == [x for x in TABS if x != "brain"], got)
            offers = await js("[...document.querySelectorAll('.help-win [data-act]')].map(b => b.closest('tr').innerText).filter(t => /Brain|Explain selected|AI settings/.test(t))")
            S(r, "... and no button that needs AI", not offers, offers)
            await W.close_modal()
            await js("setAi(true)")
            await pg.wait_for_timeout(600)
            await js("setTheme('windows-light', 'auto')")
            await pg.set_viewport_size({"width": 760, "height": 600})
            await js("helpCenter('cmds')")
            await pg.wait_for_timeout(700)
            S(r, "it also fits a small window and a light theme", await js("(() => { const r = document.querySelector('.help-win').getBoundingClientRect(), m = document.querySelector('.help-win .mb'); return r.left >= 0 && r.right <= innerWidth && r.bottom <= innerHeight && m.scrollWidth <= m.clientWidth + 1; })()"))
            await pic("a_small")
            await js("helpCenter('tricks')")
            S(r, "asked again, the open window changes its tab", await pg.locator(".help-win").count() == 1 and "Tips" in await name())
            await W.close_modal()
            await pg.set_viewport_size({"width": 1600, "height": 940})
            await js("setTheme('dvsynq', 'auto')")
        await W.step("Help: without AI, small window, light theme", s_ai)
        await b.close()
    stop()
    res = {"title": f"DVSynq {__version__}: Help window", "steps": W.steps, "page_errors": errors,
           "counts": {k: sum(1 for s in W.steps if s["status"] == k) for k in ("PASS", "FAIL", "SKIP")},
           "started": time.strftime("%Y-%m-%d %H:%M:%S"), "platform": sys.platform}
    await evidence_shots(W.steps, W.shots, res["title"])
    (out / "ui_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"\nHELP: {res['counts']}  page errors: {len(errors)} {errors[:3]}")
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="help_out")
    res = asyncio.run(run(Path(ap.parse_args().out)))
    sys.exit(1 if res["counts"]["FAIL"] or res["page_errors"] else 0)
