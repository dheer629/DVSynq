"""Windows that must not disturb each other, and a random user: thousands of clicks, keys, drags and difficult texts, always the same ones for a seed.

    sudo bash tests/e2e/setup_sshd.sh && python tests/e2e/random_sweep.py --out random_out [--seconds 200] [--seed 7]
"""
from __future__ import annotations

import argparse
import asyncio
import collections
import json
import logging
import os
import random
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for d in (ROOT / "tests", Path(__file__).resolve().parent, ROOT):
    sys.path.insert(0, str(d))

os.environ.setdefault("DVSYNQ_UI", "minimal")
os.environ["HOME"] = tempfile.mkdtemp(prefix="dt_random_home_")                      # a random user is not let near real files
os.environ["BROWSER"] = "true"
from ui_sweep import PW, Sweep, evidence_shots  # noqa: E402
from hold import held  # noqa: E402
from dvsynq import __version__  # noqa: E402
from dvsynq.__main__ import _free_port, start_server  # noqa: E402


TEXTS = ["", "a", "web", "ls -la", "kubectl get pods", "\u00fc \u00df \u6f22\u5b57 \U0001f642", "<img src=x onerror=alert(1)>", "'\"`;$(id)", "-1", "0", "99999999999", "1e9", "../../etc", "a" * 3000, "line1\nline2", "(", "[", "\\", "%s%n", "null", "22", "192.0.2.5", "http://x"]
KEYS = ["Escape", "Enter", "Tab", "ArrowDown", "ArrowUp", "ArrowRight", "ArrowLeft", "Delete", "F2", "F1", "F3", "F5", "F6", "Home", "End", "PageDown", "Space", "Backspace"]
COMBOS = [f"Control+Shift+{c}" for c in "ABDEFGHIJKLMNOPRSTUXYWZ"] + [f"Alt+{c}" for c in "0123456789ABCDEFGHIKLMNOPRSTUVY"] + ["Control+Tab", "Control+Shift+Tab", "Control+,", "Control+=", "Control+-", "Control+0", "Shift+F10", "Control+F", "Control+A"]
THINGS = "button,[role=button],[role=switch],[role=tab],a[href],input,select,textarea,summary,.item,.folder>.row,.tab,.dtab,#ctxmenu div,[data-act],tr,.xterm,.icc,.thc,label"
PICK = """([sel, a, b]) => { const m = [...document.querySelectorAll('.overlay')].pop(), c = document.querySelector('#ctxmenu:not(.hidden)'), root = c && a < .8 ? c : m || document;
  const l = [...root.querySelectorAll(sel)].filter(e => { const r = e.getBoundingClientRect(); return r.width > 2 && r.height > 2 && r.top < innerHeight && r.left < innerWidth && r.bottom > 0 && !/restart|quit|exit/i.test(e.textContent.slice(0, 30)); });
  if (!l.length) return null; const e = l[Math.floor(b * l.length)], r = e.getBoundingClientRect();
  return [Math.max(1, Math.min(innerWidth - 2, r.left + r.width / 2)), Math.max(1, Math.min(innerHeight - 2, r.top + r.height / 2)), (e.id || e.className || e.tagName).toString().slice(0, 30) + ':' + (e.textContent || e.title || '').trim().slice(0, 30)]; }"""
CHECK = """() => { const o = []; for (const e of document.querySelectorAll('body *')) { if (e.closest('.xterm,script,style,textarea,input,pre,code')) continue;
    for (const c of e.childNodes) if (c.nodeType === 3 && /\\bundefined\\b|\\bNaN\\b|\\[object |Invalid Date/.test(c.data)) o.push((e.className || e.tagName) + ': ' + c.data.trim().slice(0, 90)); }
  const ids = [...document.querySelectorAll('[id]')].map(e => e.id); return { text: o.slice(0, 4), left: document.querySelectorAll('.dghost').length, xss: document.querySelectorAll('img[src=x]').length, twice: ids.filter((x, i) => x && ids.indexOf(x) !== i).slice(0, 5) }; }"""


async def run(out: Path, seconds=200, seed=7):
    from playwright.async_api import async_playwright
    W, loop = Sweep(out), asyncio.get_running_loop()
    core, link, _, stop = await loop.run_in_executor(None, start_server, _free_port(), tempfile.mkdtemp(prefix="dt_random_"))
    st, W.core, S = core.store, core, W.chk
    st.settings["show_latency"] = False

    def add(name, folder="Shop", **k):
        return st.upsert_session({"name": name, "folder": folder, "protocol": "ssh", "host": "127.0.0.1", "port": 2222, "username": "opsuser", "auth": "password", "save_password": True, **k}, PW)["id"]
    ids = [add("web-01"), add("orders-db", "Shop/Production"), add("gw", "")]
    add("switch", "Lab", protocol="telnet", port=9)
    async with async_playwright() as p:
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        b = await (p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch())
        ctx = await held(await b.new_context(viewport={"width": 1300, "height": 820}, permissions=["clipboard-read", "clipboard-write"]))
        W.pg = pg = await ctx.new_page()
        js, errors = pg.evaluate, []
        pg.on("pageerror", lambda e: errors.append(f"{e} {(e.stack or '')[:300]}"))
        rnd = random.Random(seed)

        async def answer(d):
            try:
                await (d.accept(rnd.choice(TEXTS[:12]) if d.type == "prompt" else "") if rnd.random() < 0.55 else d.dismiss())
            except Exception:                              # noqa: BLE001 - the window was closed meanwhile
                pass
        pg.on("dialog", lambda d: asyncio.ensure_future(answer(d)))
        await pg.goto(link)
        await pg.wait_for_timeout(900)

        async def until(fn, t=8):
            for _ in range(int(t / 0.1)):
                v = fn()
                if asyncio.iscoroutine(v):
                    v = await v
                if v:
                    return v
                await asyncio.sleep(0.1)
            return False
        for i in ids[:2]:
            await js("i => openSession(i)", i)
        await until(lambda: js("S.order.length === 2 && S.order.every(i => S.tabs.get(i).info.status === 'connected')"), 25)

        async def s_two(r):
            edit = "i => { void editSession(findSession(i)); }"
            await js(edit, ids[2])
            for key in ("Control+Shift+N", "Control+Shift+O"):
                await pg.keyboard.press(key)
                await pg.wait_for_timeout(300)
                S(r, f"{key} does not open a second session window over the first", await js("document.querySelectorAll('.overlay').length === 1"))
            said = await js("i => { try { void editSession(findSession(i)); return 'opened'; } catch (e) { return e.message; } }", ids[0])
            S(r, "nothing else can either, and it says which window is in the way", said.startswith('Close "Session settings') and await js("document.querySelectorAll('.overlay').length === 1"), said)
            await pg.fill("#f-host", "192.0.2.77")
            await pg.locator(".overlay .mf .btn").first.click()
            await until(lambda: st.find_session(ids[2])["host"] == "192.0.2.77")
            S(r, "Save changes the session of this window, and no other", (st.find_session(ids[2])["host"], st.find_session(ids[0])["host"], st.find_session(ids[0])["name"]) == ("192.0.2.77", "127.0.0.1", "web-01"))
            await js("exportTerminals()")
            await until(lambda: js("!!document.querySelector('.overlay')"))
            said = await js("() => { try { exportTerminals(); return 'opened'; } catch (e) { return e.message; } }")
            S(r, "the export window is open once too", said.startswith("Close "), said)
            await pg.keyboard.press("Escape")
        await W.step("Two windows never share their fields", s_two)

        async def s_behind(r):
            await until(lambda: js("!document.querySelector('.overlay')"))
            state = "JSON.stringify([S.order, S.active, S.view, S.multiTab, document.body.className, S.sfind?.open])"
            await js("settingsDlg()")
            await pg.wait_for_timeout(500)
            before, moved = await js(state), []
            for key in [f"Control+Shift+{c}" for c in "WDGZBMAFTN"] + ["Alt+1", "Alt+2"]:
                await pg.keyboard.press(key)
                await pg.wait_for_timeout(120)
                if await js(state) != before or not await js("document.querySelector('.overlay').contains(document.activeElement)"):
                    moved.append(key)
                    before = await js(state)
            S(r, "with a window open, no shortcut closes, copies or changes the terminals behind it, or takes the keyboard away", not moved, moved)
            await pg.keyboard.press("Escape")
            await until(lambda: js("!document.querySelector('.overlay')"))
            await js("document.activeElement.blur()")
            await pg.keyboard.press("Control+Shift+G")
            S(r, "without a window they work", await until(lambda: js("S.view === 'grid'")))
            await pg.keyboard.press("Control+Shift+G")
        await W.step("An open window has the keyboard", s_behind)

        async def s_numbers(r):
            for k, want in (({"cols": 99999999999, "rows": 99999999999}, [1000, 200]), ({"cols": 1, "rows": 1}, [10, 3])):
                i = add("wide", "Lab", **k)
                await until(lambda i=i: js("i => !!findSession(i)", i))
                await js("i => openSession(i)", i)
                ok = await until(lambda i=i: js("i => [...S.tabs.values()].some(t => t.info.session_id === i && t.info.status === 'connected')", i), 25)
                got = await js("i => { const t = [...S.tabs.values()].find(t => t.info.session_id === i); return [t.term.cols, t.term.rows]; }", i)
                S(r, f"a terminal of {k['cols']} x {k['rows']} becomes {want[0]} x {want[1]} and the window lives", ok and got == want, got)
                await js("closeTab(S.active, true)")
            i = add("odd-port", "Lab", port=99999)
            await until(lambda: js("i => !!findSession(i)", i))
            await js("i => openSession(i)", i)
            said = "(() => { const b = S.tabs.get(S.active).term.buffer.active; return [0, 1, 2, 3, 4].map(n => b.getLine(n)?.translateToString(true)).join(' '); })()"
            S(r, "a port that does not exist is explained in plain words", await until(lambda: js(said + ".includes('there is no port 99999')"), 10), await js(said))
            await js("closeTab(S.active, true)")
            await until(lambda: js("S.order.length === 2"))
            from dvsynq import terminal_mgr
            real = terminal_mgr.TRANSPORTS["raw"]
            terminal_mgr.TRANSPORTS["raw"] = lambda *a, **k: 1 / 0
            i = add("broken", "Lab", protocol="raw")
            await until(lambda: js("i => !!findSession(i)", i))
            await js("i => { void openSession(i); }", i)
            S(r, "an error inside DVSynq while it connects is shown, the tab does not say connecting for ever", await until(lambda: js("S.tabs.get(S.active).info.status === 'error'"), 10) and await until(lambda: js(said + ".includes('division by zero')"), 5), await js(said))
            terminal_mgr.TRANSPORTS["raw"] = real
            await js("closeTab(S.active, true)")
            await until(lambda: js("S.order.length === 2"))
            for x in [x["id"] for x in st.sessions if x["folder"] == "Lab" and x["name"] != "switch"]:
                st.delete_session(x)
            core.broadcast_sessions()
            n = len(errors)
            got = await js("""async () => { const t = S.tabs.get(S.active), was = t.term.options.scrollback, put = d => new Promise(r => t.term.write(d, r)), o = [];
                await put('\\r\\n' + '{\\"pod\\": 1}, '.repeat(120000) + 'needle-end\\r\\n'); o.push(t.search.findNext('needle-end'));             // one line of 1.4 million characters
                t.term.options.scrollback = 1000; await put('x'.repeat(400000)); o.push(t.search.findNext('needle-none') === false, t.search.findPrevious('needle-none') === false);        // its start has left
                await put('\\r\\nneedle-last'); o.push(t.search.findNext('needle-last')); t.term.options.scrollback = was; t.search.clearDecorations(); t.term.clear(); return o; }""")
            S(r, "searching works in a line of more than a million characters", got == [True] * 4 and len(errors) == n, (got, errors[n:][:2]))
            await js("""() => { document.querySelectorAll('.toast').forEach(t => t.remove()); const was = findOpts.regex; findOpts.regex = true; document.querySelector('#hb-q').value = 'web('; findStep(1); markAll(); findOpts.regex = was; document.querySelector('#hb-q').value = ''; }""")
            S(r, "an unfinished regular expression in the search gets a hint", await js("[...document.querySelectorAll('.toast')].some(t => t.innerText.includes('not complete'))") and len(errors) == n, errors[n:][:2])
            await js("commandBuilder('logs of a pod')")
            await pg.locator(".bd-hits [data-b]").first.click()
            await pg.locator(".overlay [data-do=back]").click()
            S(r, "All tasks in the command window goes back to the list", await until(lambda: js("document.querySelector('.overlay .bd-form').hidden && document.querySelector('#cb-q').value === ''")))
            await pg.keyboard.press("Escape")
        await W.step("Impossible numbers", s_numbers)

        async def s_random(r):
            os.chdir(os.environ["HOME"])
            await ctx.route("**/api/local/op", lambda x: x.fulfill(status=403, content_type="application/json", body='{"error": "not in this test"}'))
            found, trail, n, logs = {}, collections.deque(maxlen=8), 0, []

            class Log(logging.Handler):
                def emit(self, rec):
                    if "open FAILED" not in rec.getMessage():
                        logs.append(rec.getMessage()[:300])
            lh = Log(logging.ERROR)
            logging.getLogger().addHandler(lh)

            def bug(kind, text):
                found.setdefault(f"{kind}: {re.sub(r'[0-9a-f]{8,}|[0-9]{3,}', '#', str(text))[:200]}", list(trail)[-5:])
            pg.on("response", lambda x: x.status >= 500 and bug("SERVER", f"{x.status} {x.url.split('?')[0].split('/', 3)[-1]}"))
            pg.on("console", lambda m: m.type == "error" and "TypeError" in m.text and "not granted" not in m.text and "Failed to fetch" not in m.text and bug("ERROR", m.text))
            pg.set_default_timeout(1500)
            t0 = time.time()
            while time.time() - t0 < seconds:
                n += 1
                x = rnd.random()
                try:
                    if x < 0.55:
                        at = await asyncio.wait_for(js(PICK, [THINGS, rnd.random(), rnd.random()]), 8)
                        if at:
                            how = rnd.choices(["left", "right", "double"], [80, 12, 8])[0]
                            trail.append(f"{how} {at[2]}")
                            await (pg.mouse.dblclick(at[0], at[1]) if how == "double" else pg.mouse.click(at[0], at[1], button=how))
                    elif x < 0.67:
                        trail.append("text")
                        await pg.keyboard.insert_text(rnd.choice(TEXTS))
                    elif x < 0.9:
                        key = rnd.choice(KEYS if x < 0.8 else COMBOS)
                        trail.append(key)
                        await pg.keyboard.press(key)
                    elif x < 0.94:
                        a = [rnd.randint(5, 1200) for _ in range(4)]
                        trail.append(f"drag {a}")
                        await pg.mouse.move(a[0], a[1] % 800)
                        await pg.mouse.down()
                        await pg.mouse.move(a[2], a[3] % 800, steps=4)
                        await pg.mouse.up()
                    elif x < 0.96:
                        w, hh = rnd.choice([(1300, 820), (700, 500), (1700, 950), (1000, 650)])
                        trail.append(f"window {w} x {hh}")
                        await pg.set_viewport_size({"width": w, "height": hh})
                    else:
                        trail.append("open a session")
                        await js("i => { if (S.order.length < 8 && !document.querySelector('.overlay')) openSession(i); }", rnd.choice(ids))
                except asyncio.TimeoutError:
                    bug("FROZEN", "the window did not answer for 8 seconds")
                except Exception as e:                          # noqa: BLE001 - a thing that is gone when it is clicked
                    if "crash" in str(e).lower():
                        bug("CRASH", e)
                        break
                if n % 25 == 0:
                    try:
                        c = await asyncio.wait_for(js(CHECK), 8)
                        for k, v in c.items():
                            if v:
                                bug({"text": "WRONG TEXT", "left": "LEFT OVER", "xss": "TEXT BECAME A PICTURE", "twice": "SAME FIELD TWICE"}[k], v)
                    except Exception:                           # noqa: BLE001
                        pass
            logging.getLogger().removeHandler(lh)
            for x in logs:
                bug("LOG", x)
            pg.set_default_timeout(20000)
            S(r, f"{'thousands' if n > 2000 else 'hundreds'} of random clicks, keys, drags and difficult texts: no error in the window, the server or its log", not found and not errors, (n, found, errors[:3]))
            await pg.set_viewport_size({"width": 1300, "height": 820})
            await pg.reload()
            await pg.wait_for_timeout(1500)
            S(r, "afterwards the window starts as always", await until(lambda: js("!!S.state && !!document.querySelector('#sess-tree')")))
            again = add("after-all")
            await until(lambda: js("i => !!findSession(i)", again))
            await js("i => openSession(i)", again)
            S(r, "and a session still connects", await until(lambda: js("i => [...S.tabs.values()].some(t => t.info.session_id === i && t.info.status === 'connected')", again), 25))
            print(f"    {n} steps, seed {seed}")
        await W.step("A random user", s_random)
        await b.close()
    await loop.run_in_executor(None, stop)
    res = {"title": f"DVSynq {__version__}: windows and the random user", "steps": W.steps, "page_errors": errors,
           "counts": {k: sum(1 for s in W.steps if s["status"] == k) for k in ("PASS", "FAIL", "SKIP")},
           "started": time.strftime("%Y-%m-%d %H:%M:%S"), "platform": sys.platform}
    await evidence_shots(W.steps, W.shots, res["title"])
    (out / "ui_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"\nRANDOM: {res['counts']}  page errors: {len(errors)} {errors[:3]}")
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="random_out")
    ap.add_argument("--seconds", type=int, default=200)
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    res = asyncio.run(run(Path(a.out).resolve(), a.seconds, a.seed))
    sys.exit(1 if res["counts"]["FAIL"] or res["page_errors"] else 0)
