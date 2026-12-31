"""The movements of the window (static/motion.js): what they do, that they end, and that they can be switched off.

    sudo bash tests/e2e/setup_sshd.sh && python tests/e2e/motion_sweep.py --out motion_out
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
from ui_sweep import PW, Sweep, evidence_shots  # noqa: E402
from dvsynq import __version__  # noqa: E402
from dvsynq.__main__ import _free_port, start_server  # noqa: E402


async def run(out: Path):
    from playwright.async_api import async_playwright
    W, loop = Sweep(out), asyncio.get_running_loop()
    core, link, _, stop = await loop.run_in_executor(None, start_server, _free_port(), tempfile.mkdtemp(prefix="dt_motion_"))
    st, W.core, S = core.store, core, W.chk
    ids = [st.upsert_session({"name": n, "folder": "", "protocol": "ssh", "host": "127.0.0.1", "port": 2222, "username": "opsuser", "auth": "password", "save_password": True}, PW)["id"]
           for n in ("web-01", "orders-db", "shop-k8s")]
    st.settings["show_latency"] = False
    async with async_playwright() as p:
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        b = await (p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch())
        ctx = await b.new_context(viewport={"width": 1440, "height": 860})
        W.pg = pg = await ctx.new_page()
        js, errors = pg.evaluate, []
        pg.on("pageerror", lambda e: errors.append(str(e)))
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
        await js("i => openSession(i)", ids[0])
        await until(lambda: js("S.order.length === 1 && S.tabs.get(S.active).info.status === 'connected'"), 20)
        await js("i => openSession(i)", ids[1])
        await until(lambda: js("S.order.length === 2 && S.tabs.get(S.active).info.status === 'connected'"), 20)
        await pg.wait_for_timeout(900)
        pic = lambda n: pg.screenshot(path=str(W.shots / f"S{W.n:02d}{n}.png"))                  # noqa: E731

        async def s_glide(r):
            seen = await js("""async () => { activate(S.order[0]); const o = []; for (let i = 0; i < 40; i++) { await new Promise(requestAnimationFrame); const g = document.querySelector('#tabbar .glide'); o.push(g ? new DOMMatrix(getComputedStyle(g).transform).m41 : null); if (i > 8 && !g) break; } return o; }""")
            xs = [abs(x) for x in seen if x is not None]
            S(r, "the mark slides from the old tab to the new one", len(xs) >= 3 and xs[0] > xs[-1] and xs == sorted(xs, reverse=True), xs[:12])
            S(r, "it ends, and the tab has its own colour again", await until(lambda: js("!document.querySelector('.glide,.gliding')"), 3))
            await js("settingsDlg()")
            n = await js("""async () => { document.querySelector('.modal [data-mt=t]').click(); let n = 0; for (let i = 0; i < 12; i++) { await new Promise(requestAnimationFrame); n += !!document.querySelector('.modal .glide'); } return n; }""")
            S(r, "the pages of a window too", n > 1, n)
            await pg.keyboard.press("Escape")
            await js("showPanel('sessions')")
            n = await js("""async () => { showPanel('tunnels'); let n = 0; for (let i = 0; i < 12; i++) { await new Promise(requestAnimationFrame); n += !!document.querySelector('.dtabs .glide'); } return n; }""")
            S(r, "and the tabs of the panels", n > 1, n)
            await js("showPanel('sessions')")
        await W.step("The mark of the current tab glides", s_glide)

        async def s_menu(r):
            await pg.locator("#sess-tree .item").nth(1).click(button="right", position={"x": 60, "y": 8})
            o = await js("(() => { const m = document.querySelector('#ctxmenu'), r = m.getBoundingClientRect(); return [m.style.transformOrigin, r.left, r.top]; })()")
            S(r, "a menu grows from the point of the click", o[0].startswith("0px 0px"), o)
            await pg.keyboard.press("Escape")
            await js("menu({ clientX: innerWidth - 5, clientY: innerHeight - 5, stopPropagation() {} }, [['One', () => {}], ['Two', () => {}]])")
            o = await js("(() => { const m = document.querySelector('#ctxmenu'); return [m.style.transformOrigin.split(' ').map(parseFloat), m.offsetWidth, m.offsetHeight]; })()")
            S(r, "at the edge of the window from its other corner", o[0][0] > o[1] * .9 and o[0][1] > o[2] * .8, o)
            await js("document.querySelector('#ctxmenu').classList.add('hidden')")
            await pg.click("#qc-target")
            await pg.wait_for_timeout(450)
            wide = await js("document.querySelector('#qc-target').offsetWidth")
            await pic("a_search")
            await pg.keyboard.press("Escape")
            await js("document.activeElement.blur()")
            await pg.wait_for_timeout(450)
            slim = await js("document.querySelector('#qc-target').offsetWidth")
            S(r, "the box at the top grows when it is used, and shrinks again", wide > slim + 100, (slim, wide))
        await W.step("Menus open from the click, the box at the top grows", s_menu)

        async def s_buttons(r):
            was = st.settings.get("prod_guard")
            await pg.click("#safe-toggle")
            S(r, "a switch is squeezed while it moves", await js("document.querySelector('#safe-toggle').classList.contains('squash')"))
            S(r, "and it switches", await until(lambda: st.settings.get("prod_guard") is not was))
            await pg.click("#safe-toggle")
            await js("""() => { window.__go = null; modal('Test', '<p>x</p>', [['Start', 'primary', () => new Promise(r => window.__go = r)]]); }""")
            b_ = pg.locator(".modal .btn.primary")
            await pg.wait_for_timeout(300)
            await js("document.querySelectorAll('.toast').forEach(t => t.remove())")
            box = await b_.bounding_box()
            await pg.mouse.move(box["x"] + box["width"] - 3, box["y"] + box["height"] / 2)
            await pg.wait_for_timeout(250)
            pull = await js("document.querySelector('.modal .btn.primary').style.translate")
            S(r, "the main button leans towards the mouse, a few pixels only", 1 < float(pull.split("px")[0]) <= 4, pull)
            await pg.mouse.move(400, 700)
            S(r, "and goes back", await js("document.querySelector('.modal .btn.primary').style.translate") == "")
            await b_.click()
            S(r, "a button that works shows it", await until(lambda: js("document.querySelector('.modal .btn.primary').classList.contains('busy')"), 2))
            await js("workingAt(document.querySelector('.modal .btn.primary'), .6)")
            await pg.wait_for_timeout(300)
            part = await js("(() => { const b = document.querySelector('.modal .btn.primary'); return parseFloat(getComputedStyle(b, '::after').width) / b.clientWidth; })()")
            S(r, "and how far it is", .55 < part < .65, part)
            await pic("a_progress")
            await js("window.__go(true)")
            S(r, "when it is done the window closes", await until(lambda: js("!document.querySelector('.modal')"), 3))
        await W.step("Switches and buttons", s_buttons)

        async def s_hold(r):
            async def ask():
                await js("() => { window.__r = 'waiting'; holdAsk('Delete session \"web-01\"?\\nA second line').then(x => window.__r = x); }")
                await pg.wait_for_selector(".hold-win .hold")
                await pg.wait_for_timeout(250)
            res = lambda: js("window.__r")                     # noqa: E731
            await ask()
            await pg.click(".hold")
            await pg.click(".hold")
            await pg.wait_for_timeout(1000)
            S(r, "a click, also two, deletes nothing", await res() == "waiting")
            await pg.keyboard.press("Enter")
            await pg.wait_for_timeout(1000)
            S(r, "Enter, pressed once, neither", await res() == "waiting")
            box = await pg.locator(".hold").bounding_box()
            await pg.mouse.move(box["x"] + 20, box["y"] + 8)
            await pg.mouse.down()
            await pg.wait_for_timeout(450)
            await pic("a_hold")
            await pg.mouse.up()
            await pg.wait_for_timeout(700)
            S(r, "let go too early: nothing", await res() == "waiting")
            await pg.mouse.down()
            await pg.wait_for_timeout(300)
            await pg.mouse.move(300, 700)
            await pg.wait_for_timeout(900)
            await pg.mouse.up()
            S(r, "the mouse leaves the button: nothing", await res() == "waiting")
            await pg.mouse.move(box["x"] + 20, box["y"] + 8)
            await pg.mouse.down()
            S(r, "held: yes", await until(lambda: js("window.__r === true"), 3))
            await pg.mouse.up()
            await ask()
            await pg.keyboard.down("Enter")
            S(r, "Enter, held: yes", await until(lambda: js("window.__r === true"), 3))
            await pg.keyboard.up("Enter")
            await ask()
            await pg.keyboard.press("Escape")
            S(r, "Esc: no", await until(lambda: js("window.__r === false"), 3))
            await ask()
            await pg.mouse.move(box["x"] + 20, box["y"] + 8)
            await pg.mouse.down()
            await pg.wait_for_timeout(200)
            await pg.keyboard.press("Escape")
            await pg.wait_for_timeout(900)
            await pg.mouse.up()
            S(r, "Esc while it is held: no", await res() is False)
            await ask()
            low = await js("""async () => { const cv = document.createElement('canvas').getContext('2d', { willReadFrequently: true }), lum = s => { cv.clearRect(0, 0, 1, 1); cv.fillStyle = s; cv.fillRect(0, 0, 1, 1);
                const [r, g, b] = [...cv.getImageData(0, 0, 1, 1).data].map(v => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }); return .2126 * r + .7152 * g + .0722 * b; };
                const old = S.settings.theme, bad = [], b = document.querySelector('.hold');
                for (const t of Object.keys(APP_THEMES)) { S.settings.theme = t; applySettings(); await new Promise(requestAnimationFrame); const fg = lum(getComputedStyle(b).color);
                    for (const bg of [getComputedStyle(b).backgroundColor, getComputedStyle(b, '::before').backgroundColor]) { const x = lum(bg), c = (Math.max(fg, x) + .05) / (Math.min(fg, x) + .05); if (c < 4.5) bad.push([t, bg, +c.toFixed(1)]); } }
                S.settings.theme = old; applySettings(); return bad; }""")
            S(r, "the button can be read in every theme, empty and full", not low, low[:6])
            await pg.keyboard.press("Escape")
            sid = ids[2]
            await pg.locator(f"#sess-tree .item[data-sid='{sid}']").click()
            await pg.focus("#sess-tree")
            await pg.keyboard.press("Delete")
            await pg.wait_for_selector(".hold-win .hold")
            S(r, "Del in the session tree asks this way", bool(st.find_session(sid)))
            await pg.wait_for_timeout(250)
            await pg.keyboard.down("Enter")
            S(r, "and deletes when it is held", await until(lambda: not st.find_session(sid), 4))
            await pg.keyboard.up("Enter")
        await W.step("Press and hold to delete", s_hold)

        async def s_red(r):
            card = "(risk) => { showPanel('agent'); const m = { id: 'x' + risk, tool: 'run_command', args: { command: 'rm -rf /tmp/x' }, risk, impact: [] }; window.__sent = 0; const old = window.wsSendOk; approvalCard(m); return [...S.cards.get(m.id).el.querySelectorAll('[data-ok=\"1\"]')].map(b => b.classList.contains('hold')); }"
            S(r, "a NOT SAFE command of the AI is approved by holding", (await js(card, "dangerous")) and all(await js(card, "dangerous")))
            S(r, "an ordinary one with a click", not any(await js(card, "normal")))
            S(r, "Reject never has to be held", not await js("[...document.querySelectorAll('[data-ok=\"0\"]')].some(b => b.classList.contains('hold'))"))
            await pg.wait_for_timeout(300)
            await pic("a_red")
            await js("S.cards.forEach(c => c.el.remove()); S.cards.clear()")
        await W.step("Press and hold to approve a red command", s_red)

        async def s_wait(r):
            await js("""() => { const d = document.createElement('div'); d.id = 'sktest'; document.body.append(d); skeleton(d, 5); }""")
            S(r, "grey lines stand where the data will be, and a screen reader hears it", await js("document.querySelectorAll('#sktest .sk > div').length === 5 && document.querySelector('#sktest [role=status]').ariaLabel === 'Loading'"))
            await js("document.querySelector('#sktest').innerHTML = '<p>one</p><p>two</p>'")
            S(r, "the data takes over at once", await js("document.querySelector('#sktest').innerText.includes('one') && !document.querySelector('#sktest .sk')"))
            await js("document.querySelector('#sktest').remove()")
            seen = await js("async () => { showPanel('sftp'); S.sftp.tab = S.active; S.sftp.path = '.'; const p = renderSftp(), now = !!document.querySelector('#sftp-list .sk'); await p; return [now, !!document.querySelector('#sftp-list .sk'), document.querySelectorAll('#sftp-list tr').length]; }")
            S(r, "the file list of a server does this", seen[0] and not seen[1] and seen[2] > 0, seen)
            tab = await pg.locator(".dtab[data-pid=sftp]").bounding_box()
            await pg.mouse.move(tab["x"] + 20, tab["y"] + 10)
            await pg.mouse.down()
            top = 0
            for i in range(14):
                await pg.mouse.move(tab["x"] - i * 34, tab["y"] + 60 + i * 9)
                a = await js("parseFloat(document.querySelector('.dghost')?.style.rotate || 0)")
                top = a if abs(a) > abs(top) else top
            await pic("a_tilt")
            S(r, "a dragged panel tilts in the direction it is moved, 11 degrees at most", -11 <= top < -1, top)
            S(r, "and hangs straight when it rests", await until(lambda: js("!document.querySelector('.dghost').style.rotate"), 3))
            await pg.keyboard.press("Escape")
            await pg.mouse.up()
            S(r, "nothing is left of it", await until(lambda: js("!document.querySelector('.dghost')"), 3))
        await W.step("Waiting for data, and dragging", s_wait)

        async def s_pin(r):
            await js("showPanel('sessions'); S.expanded.add(''); renderSessions()")
            it = pg.locator(f"#sess-tree .item[data-sid='{ids[0]}']").first
            await it.hover()
            await it.locator("[data-pin]").click()
            S(r, "a click on the pin of a session pins it, and the pin fills up", await until(lambda: js("!!document.querySelector('#sess-tree .item[data-top] .pinm.pour')"), 3) and st.find_session(ids[0])["pinned"])
            await pg.wait_for_timeout(1000)
            await js("renderSessions()")
            S(r, "it fills once, not each time the tree is drawn", await js("!document.querySelector('.pour') && !!document.querySelector('.pinm.full')"))
            await pg.locator("#sess-tree .item[data-top] [data-pin]").first.click()
            S(r, "a second click takes it down", await until(lambda: not st.find_session(ids[0])["pinned"], 4))
            await js("S.state.snippets = [{ id: 'sn1', name: 'Uptime', command: 'uptime', folder: '' }]; saveSnippets(); showPanel('snippets')")
            await pg.click("#snip-list [data-pin]")
            S(r, "the pin of a snippet too, and nothing is run", await until(lambda: js("!!document.querySelector('#snip-list .pinm.full')"), 3) and any(x.get("pinned") for x in st.snippets), st.snippets)
            await js("showPanel('sessions')")
        await W.step("The pin fills up", s_pin)

        async def s_off(r):
            calm = "async () => { activate(S.order.find(x => x !== S.active)); await new Promise(requestAnimationFrame); const g = !!document.querySelector('.glide'); menu({ clientX: 300, clientY: 300, stopPropagation() {} }, [['One', () => {}]]); const a = document.querySelector('#ctxmenu').getAnimations().length; document.querySelector('#ctxmenu').classList.add('hidden'); return [g, a, Motion.on]; }"
            await js("post('/api/settings', { motion: 'off' }).then(s => { S.settings = s; applySettings(); })")
            await until(lambda: js("!Motion.on && !document.querySelector('.glide')"))
            got = await js(calm)
            S(r, "Off: nothing glides or grows", got == [False, 0, False], got)
            await js("() => { window.__r = 0; holdAsk('Delete x?').then(x => window.__r = x); }")
            await pg.wait_for_timeout(200)
            await pg.click(".hold-win .hold")
            await pg.wait_for_timeout(900)
            S(r, "but what cannot be undone must still be held", await js("window.__r === 0"))
            await pg.keyboard.press("Escape")
            await js("post('/api/settings', { motion: 'auto' }).then(s => { S.settings = s; applySettings(); })")
            await until(lambda: js("Motion.on"))
            await pg.emulate_media(reduced_motion="reduce")
            await pg.wait_for_timeout(200)
            S(r, "Automatic: when Windows shows no animations, DVSynq has none", not await js("Motion.on") and (await js(calm))[:2] == [False, 0])
            await pg.emulate_media(reduced_motion="no-preference")
            await pg.wait_for_timeout(200)
            S(r, "and moves again when Windows does", await js("Motion.on"))
            await js("activate(S.order[0])")
            await pg.wait_for_timeout(500)
            await pg.click(".tw.active .xterm", position={"x": 30, "y": 30})
            ms = await js("""async () => { const t = S.tabs.get(S.active), d = 'line of output 0123456789\\r\\n'.repeat(4000), t0 = performance.now(); await new Promise(r => t.term.write(d, r)); return [performance.now() - t0, document.querySelectorAll('.tw.active .glide,.tw.active .sk').length, document.querySelector('.tw.active .xterm').getAnimations({ subtree: true }).filter(a => !/blink/i.test(a.animationName || '')).map(a => a.animationName || 'move')]; }""")
            S(r, "the text of the terminal has no movement", ms[1] == 0 and not ms[2], ms)
        await W.step("Motion off, and as Windows says", s_off)
        await b.close()
    await loop.run_in_executor(None, stop)
    res = {"title": f"DVSynq {__version__}: the movements of the window", "steps": W.steps, "page_errors": errors,
           "counts": {k: sum(1 for s in W.steps if s["status"] == k) for k in ("PASS", "FAIL", "SKIP")},
           "started": time.strftime("%Y-%m-%d %H:%M:%S"), "platform": sys.platform}
    await evidence_shots(W.steps, W.shots, res["title"])
    (out / "ui_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"\nMOTION: {res['counts']}  page errors: {len(errors)} {errors[:3]}")
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="motion_out")
    res = asyncio.run(run(Path(ap.parse_args().out)))
    sys.exit(1 if res["counts"]["FAIL"] or res["page_errors"] else 0)
