"""The slim window (1.2.0) as a new user sees it: default view, the box at the top, menus, windows with pages, Diagnose, Multi-tab. Real browser, real SSH.

    sudo bash tests/e2e/setup_sshd.sh && python tests/e2e/slim_sweep.py --out slim_out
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

from ui_sweep import PW, Sweep, evidence_shots  # noqa: E402
os.environ["DVSYNQ_UI"] = "minimal"                          # the view of a new installation
from dvsynq import __version__  # noqa: E402
from dvsynq.__main__ import _free_port, start_server  # noqa: E402

CONTROLS = """() => [...document.querySelectorAll('button,select,input,a,textarea')].filter(e => { const r = e.getBoundingClientRect(); return r.width > 3 && r.height > 3 && r.top < innerHeight && r.left < innerWidth && !e.closest('.xterm') && e.checkVisibility({visibilityProperty: true}); }).length"""


async def run(out: Path):
    from playwright.async_api import async_playwright
    W, loop = Sweep(out), asyncio.get_running_loop()
    data = tempfile.mkdtemp(prefix="dt_slim_")
    core, link, _, stop = await loop.run_in_executor(None, start_server, _free_port(), data)
    st, W.core, S = core.store, core, W.chk
    async with async_playwright() as p:
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        b = await (p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch())
        ctx = await b.new_context(viewport={"width": 1366, "height": 768})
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
        await pg.wait_for_timeout(1200)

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
            await pg.wait_for_timeout(250)
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}{n}.png"))

        async def asked():
            return await js("window.__asked.splice(0)")

        async def close():
            await js("document.querySelectorAll('.overlay').forEach(x => x.querySelector('[data-close]').click())")

        async def hits():
            return await js("[...document.querySelectorAll('#pal-l .pi')].map(x => x.dataset.kind + ': ' + x.querySelector('b').textContent)")

        async def typed(q):
            await pg.keyboard.press("Control+Shift+P")
            await pg.keyboard.type(q)
            await pg.wait_for_timeout(200)
            return await hits()

        async def line(t):
            return (await js(f"cursorLine(S.tabs.get('{t.id}')).text")).strip()

        async def s_first(r):
            await pic("a_first_start")
            n = await js(CONTROLS)
            S(r, "a new installation starts with at most 25 controls", n <= 25, n)
            S(r, "six menus", await js("[...document.querySelectorAll('#menubar button')].map(b => b.innerText).join(' ')") == "File Edit View Session Tools Help")
            for n in ("LONDON", "OSLO"):
                s = st.upsert_session({"name": n, "folder": "Shop", "host": "127.0.0.1", "port": 2222, "username": "opsuser", "auth": "password", "save_password": True}, PW)
                await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(core.tabs.open(dict(s), PW), core.tabs.loop))
            core.broadcast_sessions()
            S(r, "two sessions open", await until(lambda: len(core.tabs.tabs) == 2 and all(t.status == "connected" for t in core.tabs.tabs.values())))
            await pg.wait_for_timeout(1200)
            n = await js(CONTROLS)
            S(r, "with two sessions open at most 25 controls", n <= 25, n)
            S(r, "format bar, command bar, toolbar and check boxes are hidden", not await js("['#typebar','#cmdbar','#hotbar','#buttonbar','#btn-quickbar','#qc-proto','.tab input'].some(s => document.querySelector(s)?.checkVisibility())"))
            S(r, "the AI switch and the AI mark of each tab are there", await pg.locator("#ai-toggle").is_visible() and await pg.locator(".tab .ai-mark").count() == 2)
            await pic("b_two_sessions")
        await W.step("The default window has few controls", s_first)
        A, B = list(core.tabs.tabs.values())
        await js("window.__asked = []; askAgent = q => { window.__asked.push(q); }; 0")      # what Brain would be asked

        async def s_box(r):
            await js(f"activate('{A.id}')")
            await pg.click(".tw.active .xterm")
            for k in ("Control+Shift+P", "Control+t"):
                await pg.keyboard.press(k)
                await pg.wait_for_timeout(150)
                S(r, f"{k} opens the box from a terminal", await js("document.activeElement.id") == "qc-target" and await pg.locator("#pal-l").is_visible())
                if k.endswith("P"):
                    await pic("a_box")
                await pg.keyboard.press("Escape")
                await pg.wait_for_timeout(100)
                S(r, "Escape closes the list and returns to the terminal", not await pg.locator("#pal-l").is_visible() and await js("!!document.activeElement.closest('.xterm')"))
            for q, want in (("oslo", "Open tab: OSLO"), ("pod logs", "Pod logs"), ("restart deploy", "Command: Restart a deployment"), ("screenshot", "Action: Screenshot of this terminal"), ("sftp", "Action: File transfer"),
                            ("multiexec", "Action: Mirror my typing"), ("runbook", "Action: New MOP"), ("dark light", "Action: Theme"), ("base64", "Action: Text tools"), ("import", "Action: Import"), ("check a port", "Command: Is a port open"), ("nord", "Theme: Nord"),
                            ("why", "Action: Diagnose"), ("bold", "Action: Format bar")):
                got = await typed(q)
                S(r, f"'{q}' finds {want}", any(want in x for x in got[:4 if q != "check a port" else 14]), got[:5])
                await pg.keyboard.press("Escape")
                await pg.keyboard.press("Escape")
            S(r, "no result is said plainly", not [x for x in await typed("zzz qqq xxx") if x] and "Nothing found" in await pg.locator("#pal-l").inner_text())
            await pg.click("#terms", position={"x": 300, "y": 300})
            S(r, "a click elsewhere closes the list", not await pg.locator("#pal-l").is_visible())
            await js("Omni.hide(); document.querySelector('#qc-target').value = ''")
        await W.step("The box finds hosts, commands and actions", s_box)

        async def s_connect(r):
            n = len(core.tabs.tabs)
            got = await typed("opsuser@127.0.0.1:2222")
            S(r, "an address: connect first, then connect and save", got[0].startswith("Connect: Connect to opsuser@") and got[1].startswith("Connect: Connect and save"), got[:3])
            await pic("a_address")
            await pg.keyboard.press("Enter")
            S(r, "Enter opens a connection", await until(lambda: len(core.tabs.tabs) == n + 1))
            t = list(core.tabs.tabs.values())[-1]
            S(r, "it goes to the right address", (t.session["host"], int(t.session["port"]), t.session["username"]) == ("127.0.0.1", 2222, "opsuser"), t.session.get("host"))
            await close()
            core.tabs.loop.call_soon_threadsafe(core.tabs.close, t)
            await until(lambda: len(core.tabs.tabs) == n)
            for q, want in (("web.example.net", "Connect: Connect to web.example.net"), ("192.0.2.7", "Connect: Connect to 192.0.2.7"), ("telnet://192.0.2.7:23", "Connect: Connect to telnet"), ("ssh -p 2200 ops@192.0.2.7", "Connect: Connect to ssh -p 2200"), ("[2001:db8::5]:22", "Connect: Connect to [2001")):
                got = await typed(q)
                S(r, f"'{q}' is an address", got and got[0].startswith(want), got[:2])
                await pg.keyboard.press("Escape")
                await pg.keyboard.press("Escape")
            got = await typed("backup-host")
            S(r, "an unknown word offers a connection last", got[-1] == "Connect: Connect to backup-host", got[-2:])
            await pg.keyboard.press("Escape")
            await pg.keyboard.press("Escape")
            await js(f"activate('{B.id}')")
            await typed("london")
            await pg.keyboard.press("Enter")
            await pg.wait_for_timeout(300)
            S(r, "Enter on an open tab goes to it, no second connection", await js("S.active") == A.id and len(core.tabs.tabs) == n, len(core.tabs.tabs))
            before = {s["name"] for s in st.sessions}
            await typed("ops@")
            await pg.keyboard.press("Enter")
            await pg.wait_for_timeout(200)
            S(r, "half an address opens nothing", len(core.tabs.tabs) == n and {s["name"] for s in st.sessions} == before)
            await js("Omni.hide(); document.querySelector('#qc-target').value = ''")
        await W.step("The box connects", s_connect)

        async def s_safe(r):
            await js(f"activate('{A.id}')")
            await pg.click(".tw.active .xterm")
            await typed("disk usage")
            S(r, "a saved command is the first result", (await hits())[0] == "My command: Disk usage", (await hits())[:2])
            await pic("a_commands")
            await pg.keyboard.press("Enter")
            await pg.wait_for_timeout(700)
            S(r, "it stands at the prompt and has not run", (await line(A)).endswith("$ df -h"), await line(A))
            await pg.keyboard.press("Control+c")
            await pg.wait_for_timeout(300)
            await typed("restart a deployment")
            await pg.keyboard.press("Enter")
            await pg.wait_for_timeout(400)
            S(r, "a command of the library opens filled in, nothing is typed", await pg.locator("#dk-list .sel").inner_text() != "" and "rollout restart" in await pg.locator("#dk-prev").inner_text() and (await line(A)).endswith("$"), await line(A))
            S(r, "with its colour", await until(lambda: js("document.querySelector('#dk-risk').innerHTML.length > 0"), 5))
            await close()
            await typed("delete a pod")
            S(r, "colours in the list: red for a command that deletes", await until(lambda: js("[...document.querySelectorAll('#pal-l .pi')].some(x => /^Delete a pod/.test(x.querySelector('b').textContent) && x.querySelector('.om-r').dataset.r === 'danger')"), 5))
            await pg.keyboard.press("Escape")
            await pg.keyboard.press("Escape")
            q = await asked()
            S(r, "Brain is asked only with ?", not q, q)
            await typed("? why is the disk full")
            await pg.keyboard.press("Enter")
            S(r, "'?' asks Brain", await asked() == ["why is the disk full"])
            await pg.click(".tw.active .xterm")
            await pg.wait_for_timeout(200)
            was = await line(A)
            bad = await js("""async id => { const box = document.querySelector('#qc-target'), out = [];
                for (const how of ['mouse', 'opened', 'password']) {
                    if (how === 'mouse') document.querySelector('.tw.active').dispatchEvent(new MouseEvent('mousedown', { bubbles: true })); else activate(id, true);
                    Omni.open(''); await new Promise(f => setTimeout(f, 120));
                    if (document.activeElement !== box || document.querySelector('#pal-l').hidden) out.push(how); Omni.hide(); box.blur(); }
                const a = document.querySelector('#agent-input'); showPanel('agent'); a.value = 'half a senten'; a.focus(); activate(id, true); await new Promise(f => setTimeout(f, 120));
                if (document.activeElement !== a) out.push('chat'); a.value = ''; hidePanel('agent'); return out; }""", A.id)
            S(r, "a terminal that opens never takes the keys from a field somebody types in", not bad and await line(A) == was, (bad, await line(A)))
        await W.step("Nothing chosen in the box runs by itself", s_safe)

        async def s_menus(r):
            total = 0
            for k in "fevsth":
                await pg.keyboard.press("Alt+" + k)
                await pg.wait_for_timeout(120)
                n = await pg.locator("#ctxmenu:not(.hidden) > div").count()
                total += n
                S(r, f"Alt+{k.upper()} opens a menu that fits on the screen", n and await js("document.querySelector('#ctxmenu').getBoundingClientRect().bottom <= innerHeight"), n)
                if k in "vt":
                    await pic("_" + k)
                await pg.keyboard.press("Escape")
            S(r, "all menus together have at most 72 entries (120 before)", total <= 72, total)
            dup = await js("(() => { const x = Object.values(MENU_ITEMS).join(' ').split(' ').filter(i => i !== '-'); return x.filter((i, n) => x.indexOf(i) !== n); })()")
            S(r, "no entry is in two menus", not dup, dup)
            S(r, "every action has a name and an explanation", await js("Object.values(ACTIONS).every(a => a[1] && a[2] && typeof a[3] === 'function')"))
        await W.step("Short menus", s_menus)

        async def s_pages(r):
            for fam, first in (("commands", "deck()"), ("text", "textWorkbench('b\\na')"), ("mop", "newMop()")):
                await js(first)
                await pg.wait_for_selector(".fam")
                pages = await js("[...document.querySelectorAll('.fam button')].map(b => b.dataset.fam)")
                for x in pages[1:] + pages[:1]:
                    await pg.click(f".fam [data-fam={x}]")
                    ok = await until(lambda: js("x => { const b = document.querySelectorAll('.fam [aria-selected=true]'); return b.length === 1 && b[0].dataset.fam === x; }", x), 5)
                    S(r, f"{fam}: page {x} opens, one window at a time", ok and await pg.locator(".overlay").count() == 1)
                    await pic(f"_{fam}_{x}")
                await close()
            await js("newMop()")
            await pg.wait_for_selector("#m-steps")
            await pg.fill("#m-steps", "Step :: uptime")
            accept[0] = False
            await pg.click(".fam [data-fam=check]")
            await pg.wait_for_timeout(200)
            S(r, "typed text is not lost without a question", await pg.input_value("#m-steps") == "Step :: uptime" and "not saved" in dialogs[-1], dialogs[-1:])
            accept[0] = True
            await close()
            await js("myCommands()")
            await pg.fill("#mc-q", "memory")
            S(r, "My commands: search", await pg.locator("#mc-list tr[data-id]").count() >= 1)
            await pg.locator("#mc-list [data-do=type]").first.click()
            await pg.wait_for_timeout(500)
            S(r, "My commands types at the prompt, without Enter", (await line(A)).endswith("$ free -h"), await line(A))
            await pg.keyboard.press("Control+c")
        await W.step("One window for one job", s_pages)

        async def s_diag(r):
            await js("diagnoseDlg()")
            ways = await js("[...document.querySelectorAll('[name=dg]')].map(x => x.value)")
            S(r, "places to look", {"screen", "host", "cluster", "hosts", "tunnels", "certs", "trace"} <= set(ways), ways)
            await pic("a_diagnose")
            await close()
            for w in ways:
                await js("diagnoseDlg()")
                await pg.fill("#dg-q", "slow since noon")
                await pg.click(f"[name=dg][value={w}]")
                if w == "trace":
                    await pg.locator(".dg .mf .primary").click()
                    S(r, "a trace needs an ID", not await asked() and await pg.locator(".dg").count() == 1)
                    await pg.fill("#dg-trace", "req-42")
                await pg.locator(".dg .mf .primary").click()
                await pg.wait_for_timeout(100)
                q = await asked()
                S(r, f"{w}: one question to Brain with the problem", len(q) == 1 and "slow since noon" in q[0] and (w != "trace" or "req-42" in q[0]), q)
            await js("diagnoseDlg()")
            await pg.get_by_role("button", name="Check only the text").click()
            S(r, "'Check only the text' opens the window that runs nothing", await pg.locator("#rca-input").count() == 1 and not await asked())
            await close()
            await js("setAi(false)")
            await pg.wait_for_timeout(300)
            await js("runAction('diagnose')")
            S(r, "with AI off, Diagnose is the local check", await pg.locator("#rca-input").count() == 1 and await pg.locator(".dg").count() == 0)
            await close()
            S(r, "with AI off, the box has no AI entries", await js("Omni.find('brain').every(i => i.id !== 'brain') && Omni.find('? hello').every(i => i.kind !== 'Brain')"))
            await js("setAi(true)")
            await pg.wait_for_timeout(300)
        await W.step("Diagnose: one window", s_diag)

        async def s_multi(r):
            await js(f"activate('{A.id}')")
            await pg.click(".tw.active .xterm")
            await pg.keyboard.press("Control+Shift+B")
            now = [await pg.locator("#cmdbar").is_visible(), await pg.locator(".tab input").first.is_visible(), await js("document.activeElement.id || document.activeElement.className"), await js("S.multiTab")]
            S(r, "Multi-tab shows the command bar and the check boxes", now == [True, True, "cmd-input", True], now)
            await pg.click("#mt-all")
            await pic("a_multi")
            await pg.fill("#cmd-input", "echo BOTH_$((40+2))")
            await pg.press("#cmd-input", "Enter")
            S(r, "Type: the command runs on both", await until(lambda: all("BOTH_42" in W.lines(t.id) for t in (A, B)), 8))
            await pg.click("#mt-mode [data-m=mirror]")
            S(r, "Mirror my typing asks and turns on", await js("S.multiexec") and any("Mirror every keystroke" in d for d in dialogs), dialogs[-1:])
            await js(f"activate('{A.id}')")
            await pg.click(".tw.active .xterm")
            await pg.keyboard.type("echo KEYS_$((1+1))\n")
            S(r, "keys go to both terminals", await until(lambda: all("KEYS_2" in W.lines(t.id) for t in (A, B)), 8))
            S(r, "a large stop button is shown", await pg.locator("#broadcast-stop").is_visible())
            await pg.click("#broadcast-stop")
            S(r, "it stops", not await js("S.multiexec"))
            await js("setMultiTab(false); S.tabs.forEach(t => t.sel = false); renderTabbar()")
            S(r, "Multi-tab off: the bar is gone again", not await pg.locator("#cmdbar").is_visible() and not await pg.locator(".tab input").first.is_visible())
        await W.step("Multi-tab: type, collect or mirror", s_multi)

        async def s_view(r):
            for i, sel in (("cmdbar", "#cmdbar"), ("formatBar", "#typebar")):
                await js(f"runAction('{i}')")
                S(r, f"View shows {sel}", await pg.locator(sel).is_visible())
            await pic("a_bars")
            await pg.keyboard.press("Control+F1")
            await pg.wait_for_timeout(200)
            S(r, "Ctrl+F1: the toolbar with all buttons", await pg.locator("#btn-settings").is_visible() and await pg.locator("#hotbar").is_visible())
            await pic("b_toolbar")
            await pg.keyboard.press("Control+F1")
            await pg.wait_for_timeout(200)
            S(r, "back in the slim view, the chosen bars are still there", await pg.locator("#cmdbar").is_visible() and await pg.locator("#typebar").is_visible() and not await pg.locator("#hotbar").is_visible())
            await js("runAction('cmdbar'); runAction('formatBar')")
            await pg.click(".tw.active .xterm")
            await pg.keyboard.press("Control+Shift+H")
            await pg.wait_for_timeout(200)
            S(r, "Find in all tabs shows only the search field", await js("document.activeElement.id") == "hb-q" and not await pg.locator("#hb-jwt").is_visible())
            await pg.keyboard.type("BOTH_42")
            await pg.keyboard.press("Enter")
            S(r, "it finds text in both terminals", await until(lambda: js("[...document.querySelectorAll('#sr-list')].some(x => /LONDON/.test(x.textContent) && /OSLO/.test(x.textContent))"), 5))
            await pg.click("#hb-q")
            await pg.keyboard.press("Escape")
            S(r, "Esc closes it", not await pg.locator("#hotbar").is_visible())
            await js("hidePanel('search')")
            await pg.wait_for_timeout(700)
            old = {"v": 2, "docks": {"left": {"size": 300, "hidden": False, "groups": [{"id": "g1", "panels": ["sessions", "tunnels", "snippets", "tools"], "active": "tools", "w": 1}]}, "right": {"size": 440, "hidden": True, "groups": []},
                   "bottom": {"size": 260, "hidden": True, "groups": []}}, "floating": {}, "closed": ["agent", "sftp"], "last": {}, "buttonbar": False, "cmdbar": True, "hotbar": False, "focus": False, "minimal": True}
            got = await js("o => { const x = normalize(o); return [x.cmdbar, x.typebar, x.docks.left.groups[0].panels, x.docks.left.groups[0].active, x.closed.includes('tools'), x.docks.left.size]; }", old)
            S(r, "a layout of version 1.1 becomes slim once and keeps its sizes", got == [False, False, ["sessions", "tunnels", "snippets"], "sessions", True, 300], got)
            got = await js("o => normalize(o).cmdbar", {**old, "slim": 1})
            S(r, "a bar turned on later stays on", got is True, got)
        await W.step("Bars come back when wanted, old layouts are taken over", s_view)

        async def s_small(r):
            for w, h in ((1024, 640), (1920, 1080)):
                await pg.set_viewport_size({"width": w, "height": h})
                await pg.wait_for_timeout(300)
                await pg.keyboard.press("Control+Shift+P")
                await pg.wait_for_timeout(200)
                box = await js("(() => { const r = document.querySelector('#pal-l').getBoundingClientRect(); return [r.left >= 0, r.right <= innerWidth, r.bottom <= innerHeight, document.documentElement.scrollWidth <= innerWidth]; })()")
                S(r, f"{w}x{h}: the list is inside the window", all(box), box)
                await pic(f"_{w}")
                await pg.keyboard.press("Escape")
            await pg.set_viewport_size({"width": 1366, "height": 768})
        await W.step("Small and large windows", s_small)
        await b.close()
    stop()
    c = {k: sum(1 for s in W.steps if s["status"] == k) for k in ("PASS", "FAIL", "SKIP")}
    await evidence_shots(W.steps, W.shots, f"DVSynq {__version__}: slim window")
    (out / "ui_results.json").write_text(json.dumps({"title": f"DVSynq {__version__}: slim window", "steps": W.steps, "page_errors": errors, "counts": c, "started": time.strftime("%Y-%m-%d %H:%M"),
                                                     "platform": sys.platform, "version": __version__}, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"SLIM: {c}  page errors: {len(errors)} {errors[:3]}")
    return 1 if c["FAIL"] or errors else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="slim_out")
    a = ap.parse_args()
    outp = Path(a.out)
    outp.mkdir(parents=True, exist_ok=True)
    sys.exit(asyncio.run(run(outp)))
