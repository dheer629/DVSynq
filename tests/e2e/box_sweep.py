"""The box at the top, 1.16: typing mistakes, habits, only hosts / commands / features, every setting, old commands, more to do with a result. Real browser, real SSH.

    sudo bash tests/e2e/setup_sshd.sh && python tests/e2e/box_sweep.py --out box_out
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

from hold import held  # noqa: E402
from ui_sweep import PW, Sweep, evidence_shots  # noqa: E402
os.environ["DVSYNQ_UI"] = "minimal"                          # the view of a new installation
from dvsynq import __version__  # noqa: E402
from dvsynq.__main__ import _free_port, start_server  # noqa: E402

CONTROLS = """() => [...document.querySelectorAll('button,select,input,a,textarea')].filter(e => { const r = e.getBoundingClientRect(); return r.width > 3 && r.height > 3 && r.top < innerHeight && r.left < innerWidth && !e.closest('.xterm') && e.checkVisibility({visibilityProperty: true}); }).length"""


async def run(out: Path):
    from playwright.async_api import async_playwright
    W, loop = Sweep(out), asyncio.get_running_loop()
    data = tempfile.mkdtemp(prefix="dt_box_")
    core, link, _, stop = await loop.run_in_executor(None, start_server, _free_port(), data)
    st, W.core, S = core.store, core, W.chk
    async with async_playwright() as p:
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        b = await (p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch())
        ctx = await held(await b.new_context(viewport={"width": 1366, "height": 768}))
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

        async def boxed(q):
            """Like a user: Ctrl+Shift+P and the text. Anything that was open is closed first."""
            await js("Omni.hide(); document.querySelector('#qc-target').value = ''")
            return await typed(q)

        async def foot():
            return await pg.locator("#pal-l .om-foot").inner_text()

        async def s_setup(r):
            for n, f in (("lon-web-01", "Shop/London"), ("lon-web-02", "Shop/London"), ("osl-db-01", "Shop/Oslo")):
                st.upsert_session({"name": n, "folder": f, "host": "127.0.0.1", "port": 2222, "username": "opsuser", "auth": "password", "save_password": True}, PW)
            core.broadcast_sessions()
            s = next(x for x in st.sessions if x["name"] == "lon-web-01")
            await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(core.tabs.open(dict(s), PW), core.tabs.loop))
            S(r, "one terminal is open", await until(lambda: len(core.tabs.tabs) == 1 and all(t.status == "connected" for t in core.tabs.tabs.values())))
            core.remember("systemctl status nginx --no-pager", "terminal", list(core.tabs.tabs.values())[0])
            core.remember("kubectl delete pod web-0 -n shop", "terminal", list(core.tabs.tabs.values())[0])
            core.remember("line one\nline two", "terminal")
            core.remember("sftp download /var/log/secret-name", "transfer")
            await pg.wait_for_timeout(1500)
            await js("window.__asked = []; askAgent = q => { window.__asked.push(q); }; 0")
        await W.step("Three hosts, one terminal, four old commands", s_setup)
        A = list(core.tabs.tabs.values())[0]

        async def s_typo(r):
            for q, want in (("kuberntes", "Action: Kubernetes"), ("screnshot", "Action: Screenshot of this terminal"), ("settigns", "Action: Settings"), ("tunels", "Action: Tunnels"), ("restart deploymnet", "Command: Restart a deployment"), ("certifcate", "ertificate")):
                got = await boxed(q)
                S(r, f"'{q}' still finds {want}", any(want in x for x in got[:5]), got[:5])
                if q == "kuberntes":
                    S(r, "it says that it guessed", "Did you mean" in await pg.locator("#pal-l").inner_text())
                    await pic("a_typo")
            S(r, "nonsense finds nothing", not await boxed("zzz qqq xxx"))
            got = await boxed("lon-wbe-01")
            S(r, "a mistyped host is offered, but Enter would not open another host by a guess", got[0].startswith("Connect: Connect to lon-wbe-01") and any("lon-web-01" in x for x in got[1:3]), got[:3])
            got = await boxed("lon-web-03")
            S(r, "another number is another host: 03 is not taken for 01 or 02", not any("lon-web-0" in x for x in got if not x.startswith("Connect")), got[:4])
            got = await boxed("lw2")
            S(r, "first letters: lw2 is lon-web-02", got[0] == "Session: lon-web-02", got[:3])
        await W.step("Typing mistakes and short forms", s_typo)

        async def s_habit(r):
            before = await boxed("log")
            await pg.keyboard.press("Escape")
            S(r, "the start of the test: Session logs is not the first", before[0] != "Action: Session logs", before[:3])
            for _ in range(3):
                await boxed("session logs")
                await pg.keyboard.press("Enter")
                await pg.wait_for_timeout(250)
                await close()
            now = await boxed("log")
            S(r, "what you use often moves up", now.index("Action: Session logs") < before.index("Action: Session logs"), (before[:5], now[:5]))
            await boxed("")
            text = await pg.locator("#pal-l").inner_text()
            S(r, "the empty box shows used last, sessions and where to start", all(h in text for h in ("Used last", "Sessions", "Start here")) and "Session logs" in text, text[:300])
            await pic("a_empty")
            f = Path(data) / "box.json"
            await boxed("opsuser@192.0.2.99")
            S(r, "it is kept on this PC, by name only", await until(lambda: f.exists() and "Action|logs" in f.read_text("utf-8")) and "192.0.2" not in f.read_text("utf-8") and "opsuser" not in f.read_text("utf-8"), f.read_text("utf-8") if f.exists() else "no file")
            p2 = await ctx.new_page()
            await p2.goto(link)
            await p2.wait_for_timeout(1500)
            S(r, "after a restart of the window it is still known", await p2.evaluate("Omni.find('').some(i => i.label === 'Session logs')"))
            await p2.close()
            await boxed("forget what the box")
            await pg.keyboard.press("Enter")
            S(r, "Forget empties the list", await until(lambda: "Action|logs" not in f.read_text("utf-8")) and not await js("Omni.find('').some(i => i.label === 'Session logs')"))
        await W.step("It learns what you use, and forgets it when you say so", s_habit)

        async def s_scope(r):
            for q, kinds in (("@lon", {"Session", "Open tab", "Folder"}), ("/pod", {"Command", "My command", "Used before"}), (">font", {"Action", "Setting", "Document", "Layout", "Theme", "Panel"})):
                got = await boxed(q)
                S(r, f"'{q}' finds only {' and '.join(sorted(kinds))[:40]}", got and {x.split(': ')[0] for x in got} <= kinds, got[:4])
            await pic("a_only")
            await boxed("log")
            await pg.click("#pal-l [data-only='/']")
            S(r, "a click on Commands does the same", await pg.input_value("#qc-target") == "/log" and {x.split(": ")[0] for x in await hits()} <= {"Command", "My command", "Used before"})
            await pg.click("#pal-l [data-only='']")
            S(r, "All shows everything again, the text stays", await pg.input_value("#qc-target") == "log" and await js("document.activeElement.id") == "qc-target")
            S(r, "the letters you typed are marked", await js("[...document.querySelectorAll('#pal-l mark')].some(x => x.textContent.toLowerCase() === 'log')"))
            await js("S.state.snippets.push({ id: 'evil', name: '<img src=x onerror=window.__bad=1>log', command: 'echo {{a:<b>x</b>|log}}', folder: '' })")
            await boxed("log")
            S(r, "a name made of code is shown as text", not await js("window.__bad") and not await js("!!document.querySelector('#pal-l .pi img, #pal-l .pi b b')"))
            await js("S.state.snippets.pop()")
        await W.step("Only hosts, only commands, only features", s_scope)

        async def s_settings(r):
            for q, field, page in (("scrollback", "s-sb", "Terminal"), ("font size", "s-fs", "Terminal"), ("fingerprint", "s-hostkeys", "General"), ("temperature", "a-temp", "AI agent"), ("keyword highlighting", "s-hl", "Highlighting")):
                got = await boxed(">" + q)
                S(r, f"'{q}' is found", got and got[0].startswith("Setting: "), got[:3])
                await pg.keyboard.press("Enter")
                S(r, f"Enter opens Settings on {page}, with the field selected", await until(lambda f=field: js(f"document.activeElement?.id === '{f}'"), 4) and await js("document.querySelector('.mtabs .active').textContent") == page and await pg.locator("#" + field).is_visible(),
                  await js("document.activeElement?.id"))
                if field == "s-sb":
                    await pic("a_setting")
                await close()
            bad = []
            for field, _name, page, _w in await js("SETTING_LIST"):
                await js("([f, p]) => settingAt(f, p)", [field, page])
                await pg.wait_for_timeout(130)
                if not await js("([f, p]) => { const e = document.getElementById(f), t = e?.closest('.mtab'); return !!e && t.dataset.mt === p && t.classList.contains('active') && !!document.querySelector('.om-here'); }", [field, page]):
                    bad.append(field)
                await close()
            S(r, "every setting of the list leads to its field", not bad, bad)
            await js("S.settings.ai.enabled = false; applySettings()")
            S(r, "with AI off there are no AI settings", await js("!Omni.find('>ai').some(i => i.kind === 'Setting' && i.more.includes('AI agent'))"))
            await js("S.settings.ai.enabled = true; applySettings()")
        await W.step("Every single setting is in the box", s_settings)

        async def s_past(r):
            await js(f"activate('{A.id}')")
            await pg.click(".tw.active .xterm")
            await boxed("nginx")
            S(r, "a command you sent before is found", await until(lambda: js("[...document.querySelectorAll('#pal-l .pi')].some(x => x.dataset.kind === 'Used before' && x.textContent.includes('systemctl status nginx'))")), await hits())
            got = await boxed("/")
            S(r, "several lines and transfers are left out", not any("line one" in x or "secret-name" in x for x in got), got[:8])
            await boxed("delete pod web-0")
            S(r, "with its colour: red for a command that deletes", await until(lambda: js("[...document.querySelectorAll('#pal-l .pi')].some(x => x.dataset.kind === 'Used before' && x.querySelector('.om-r').dataset.r === 'danger')"), 6))
            await boxed("/systemctl status nginx")
            S(r, "the line below says what Enter does, and where", "types it at the prompt of lon-web-01" in await foot() and "You run it" in await foot(), await foot())
            await pic("a_past")
            ran = len(core.history.search("nginx"))
            await pg.keyboard.press("Enter")
            await pg.wait_for_timeout(700)
            S(r, "it stands at the prompt and has not run", (await line(A)).endswith("systemctl status nginx --no-pager") and len(core.history.search("nginx")) == ran, await line(A))
            await pg.keyboard.press("Control+c")
            await pg.wait_for_timeout(300)
        await W.step("Commands you sent before", s_past)

        async def s_more(r):
            await boxed("lon-web-02")
            await pg.keyboard.press("ArrowRight")
            got = [x.split(": ", 1)[1] for x in await hits()]
            S(r, "right arrow on a session: what else you can do", got[0].startswith("Change the settings") and "Tunnels…" in got and "Copy as ssh command" in got, got)
            await pic("a_more")
            await pg.keyboard.press("ArrowLeft")
            S(r, "left arrow goes back to the same line", (await hits())[0] == "Session: lon-web-02" and await pg.input_value("#qc-target") == "lon-web-02")
            await pg.keyboard.press("ArrowRight")
            for _ in range(got.index("Copy as ssh command")):
                await pg.keyboard.press("ArrowDown")
            await pg.keyboard.press("Enter")
            await pg.wait_for_timeout(500)
            S(r, "Copy as ssh command", await js("clipRead()") == "ssh -p 2222 opsuser@127.0.0.1" and len(core.tabs.tabs) == 1, await js("clipRead()"))
            await boxed("lon-web-02")
            await pg.click("#pal-l .pi.sel [data-more]")
            S(r, "the small arrow does it with the mouse", (await hits())[0].endswith("Change the settings…"))
            await pg.keyboard.press("Escape")
            S(r, "Escape goes one step back, not out", await pg.locator("#pal-l").is_visible() and (await hits())[0] == "Session: lon-web-02")
            await boxed("lon-web-02")
            await pg.keyboard.press("ArrowLeft")
            await pg.keyboard.press("ArrowRight")
            S(r, "the arrows still move in the text", (await hits())[0] == "Session: lon-web-02")
            await boxed("/list pods")
            await pg.keyboard.press("ArrowRight")
            got = [x.split(": ", 1)[1] for x in await hits()]
            S(r, "a command without blanks can be typed at the prompt or copied", got == ["Type it at the prompt", "Copy"], got)
            await pg.keyboard.press("Enter")
            await pg.wait_for_timeout(600)
            S(r, "typed, not run", (await line(A)).endswith("get pods -o wide") or "get pods" in await line(A), await line(A))
            await pg.keyboard.press("Control+c")
        await W.step("More than one thing to do with a result", s_more)

        async def s_folder(r):
            got = await boxed("shop/london")
            S(r, "a folder is found", got[0] == "Folder: Shop/London", got[:3])
            await pg.keyboard.press("Enter")
            got = [x.split(": ", 1)[1] for x in await hits()]
            S(r, "Enter connects to nothing yet, it shows what is possible", len(core.tabs.tabs) == 1 and got[0] == "Connect all 2", got)
            await pic("a_folder")
            await pg.keyboard.press("Enter")
            S(r, "the second Enter opens both", await until(lambda: len(core.tabs.tabs) == 3))
            await close()
            for t in list(core.tabs.tabs.values()):
                if t.id != A.id:
                    core.tabs.loop.call_soon_threadsafe(core.tabs.close, t)
            await until(lambda: len(core.tabs.tabs) == 1)
        await W.step("All hosts of a folder", s_folder)

        async def s_words(r):
            st.snippets.append({"id": "ph1", "name": "Rollout of a site", "command": "kubectl -n {{namespace:shop|pay}} rollout {{what:status|restart}} deploy/{{name}}", "folder": ""})
            core.broadcast_state() if hasattr(core, "broadcast_state") else None
            await js("fetch('/api/state').then(r => r.json()).then(s => { S.state.snippets = s.snippets; })")
            await pg.wait_for_timeout(500)
            await boxed("rollout of a site")
            t = await pg.locator("#pal-l .pi.sel").inner_text() + await foot()
            S(r, "a saved command shows <namespace>, not {{namespace:shop|pay}}", "<namespace>" in t and "{{" not in t, t)
            S(r, "its colour is that of the worst choice: restart changes something", await until(lambda: js("['check', 'danger'].includes(document.querySelector('#pal-l .pi.sel .om-r').dataset.r)"), 5), await js("document.querySelector('#pal-l .pi.sel .om-r').dataset.r"))
            await boxed("disk usage")
            S(r, "the line below shows the whole command", "df -h" in await foot(), await foot())
        await W.step("Plain words instead of brackets", s_words)

        async def s_corner(r):
            ms = await js("""(() => { const keep = S.state.sessions.sessions; S.state.sessions.sessions = [...Array(5000)].map((_, i) => ({ id: 'n' + i, name: 'node-' + i, folder: 'F' + i % 90, host: 'h' + i + '.example.net', protocol: 'ssh' }));
                const out = {}; for (const q of ['node-4999', 'kuberntes', 'n4999', 'zzzz qqqq', '']) { const t = performance.now(); Omni.find(q); out[q] = Math.round(performance.now() - t); } S.state.sessions.sessions = keep; return out; })()""")
            S(r, "5,000 sessions: every kind of search in less than 0.3 s", max(ms.values()) < 300, ms)
            bad = await js("""(() => { const out = []; for (const q of ['@', '/', '>', '?', '@@', '//', '> ', '\\\\', '[', '(((', '*', '.+', 'a'.repeat(3000), '\u202e', '😀', '@ 01', '{{', '<b>', '$&', "$'"]) { try { if (!Array.isArray(Omni.find(q))) out.push(q); } catch (e) { out.push(q.slice(0, 20) + ' ' + e.message); } } return out; })()""")
            S(r, "strange input never breaks it", not bad, bad)
            for w, h in ((1024, 640), (1920, 1080)):
                await pg.set_viewport_size({"width": w, "height": h})
                await boxed("log")
                ok = await js("(() => { const r = document.querySelector('#pal-l').getBoundingClientRect(), f = document.querySelector('.om-foot').getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth && r.bottom <= innerHeight && f.bottom <= r.bottom + 1 && document.documentElement.scrollWidth <= innerWidth; })()")
                S(r, f"{w}x{h}: list and last line are inside the window", ok)
            await pg.set_viewport_size({"width": 1366, "height": 768})
            await js("Omni.hide()")
            await pg.click(".tw.active .xterm")
            for key in ("Enter", "Escape"):
                left = await js("""async key => { const box = document.querySelector('#qc-target'); Omni.open('info line');
                    for (let i = 0; i < (key === 'Escape' ? 2 : 1); i++) box.dispatchEvent(new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true }));
                    await new Promise(f => setTimeout(f, 300)); return [!document.querySelector('#pal-l').hidden, document.activeElement === box]; }""", key)
                S(r, f"{key} sooner than the box has settled, as on a busy PC: it stays closed", left == [False, False], left)
            (Path(data) / "box.json").write_text("{broken", "utf-8")
            p2 = await ctx.new_page()
            e2 = []
            p2.on("pageerror", lambda e: e2.append(str(e)))
            await p2.goto(link)
            await p2.wait_for_timeout(1300)
            S(r, "a damaged list of habits: the box works without it", not e2 and await p2.evaluate("Omni.find('settings')[0].label") == "Settings", e2)
            await p2.close()
            S(r, "nothing was asked from Brain, nothing ran", not await asked() and not [h for h in core.history.search("") if h["command"].startswith("kubectl -n")])
        await W.step("Corner cases of the better box", s_corner)
        await b.close()
    stop()
    c = {k: sum(1 for s in W.steps if s["status"] == k) for k in ("PASS", "FAIL", "SKIP")}
    await evidence_shots(W.steps, W.shots, f"DVSynq {__version__}: the box at the top")
    (out / "ui_results.json").write_text(json.dumps({"title": f"DVSynq {__version__}: the box at the top", "steps": W.steps, "page_errors": errors, "counts": c, "started": time.strftime("%Y-%m-%d %H:%M"),
                                                     "platform": sys.platform, "version": __version__}, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"BOX: {c}  page errors: {len(errors)} {errors[:3]}")
    return 1 if c["FAIL"] or errors else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="box_out")
    a = ap.parse_args()
    outp = Path(a.out)
    outp.mkdir(parents=True, exist_ok=True)
    sys.exit(asyncio.run(run(outp)))
