"""The futuristic look of the terminals: what it shows is true, it hides nothing, slows nothing down and runs nothing on the server.

    sudo bash tests/e2e/setup_sshd.sh && python tests/e2e/future_sweep.py --out future_out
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
from ui_sweep import PW, Sweep, evidence_shots  # noqa: E402
from dvsynq import __version__  # noqa: E402
from dvsynq.__main__ import _free_port, start_server  # noqa: E402

async def run(out: Path):
    from playwright.async_api import async_playwright
    W, loop = Sweep(out), asyncio.get_running_loop()
    data = tempfile.mkdtemp(prefix="dt_future_")
    core, link, _, stop = await loop.run_in_executor(None, start_server, _free_port(), data)
    st, W.core, S = core.store, core, W.chk
    async with async_playwright() as p:
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        b = await (p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch())
        ctx = await b.new_context(viewport={"width": 1600, "height": 940})
        await ctx.grant_permissions(["clipboard-read", "clipboard-write"])
        W.pg = pg = await ctx.new_page()
        js = pg.evaluate
        errors: list[str] = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.on("dialog", lambda d: asyncio.ensure_future(d.accept()))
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

        async def hud(c):
            return await js(f"document.querySelector('.tw.active .hud-{c}').textContent")

        async def cat(t, kb):
            await term(t)
            t0 = time.time()
            tag = f"END_{int(t0 * 1000) % 10 ** 7}"
            await pg.keyboard.type(f"head -c {kb * 1024} /dev/zero | tr '\\0' 'x' | fold -w 100; echo; echo {tag[:4]}''{tag[4:]}\n")
            await until(lambda: js(f"(() => {{ const u = S.tabs.get('{t.id}').term.buffer.active; for (let i = Math.max(0, u.length - 8); i < u.length; i++) if (u.getLine(i)?.translateToString(true).startsWith('{tag}')) return true; return false; }})()"), 60)
            return time.time() - t0

        async def s_true(r):
            await js("setUiMode('minimal')")
            await term()
            S(r, "the futuristic look is on after installation", await js("document.documentElement.classList.contains('future')") and await pg.locator(".tw.active .hud").is_visible())
            S(r, "the header says ONLINE, the session and the protocol", await hud("state") == "ONLINE" and await hud("name") == "LONDON // SSH", await hud("name"))
            a = await hud("up")
            await pg.wait_for_timeout(2100)
            z = await hud("up")
            sec = [sum(int(x) * k for x, k in zip(v[3:].split(":"), (3600, 60, 1))) for v in (a, z)]
            real = time.time() - A.connected_at
            S(r, "the time online is the time since the sign-in", 2 <= sec[1] - sec[0] <= 3 and abs(sec[1] - real) < 2.5, (a, z, round(real, 1)))
            S(r, "the size is the size of the terminal", await hud("size") == await js("(() => { const t = S.tabs.get(S.active).term; return `${t.cols}×${t.rows}`; })()"))
            io0 = await pg.inner_text("#st-io")
            await cat(A, 900)
            await until(lambda: js("S.tabs.get(S.active).hud.secs.reduce((a, b) => a + b, 0) >= 900 * 1024"), 8)
            q = await js("S.tabs.get(S.active).hud.secs")
            S(r, "the graph counts what the server sent", 900 * 1024 <= sum(q) <= 1100 * 1024, sum(q))
            S(r, "the status bar counts too", await pg.inner_text("#st-io") != io0 and "0.0 KB" not in (await pg.inner_text("#st-io")).split()[0], (io0, await pg.inner_text("#st-io")))
            await pic("a_header")
            sent, got = A.bytes_out, A.bytes_in
            await pg.wait_for_timeout(4000)
            S(r, "nothing is sent to the server for it", (A.bytes_out, A.bytes_in) == (sent, got), (A.bytes_out - sent, A.bytes_in - got))
        await W.step("Futuristic look: every value in the header is true", s_true)

        async def s_nothing_hidden(r):
            async def last_row():
                return await js("""(() => { const w = document.querySelector('.tw.active'), rows = [...w.querySelectorAll('.xterm-rows > div')], x = rows.at(-1).getBoundingClientRect(), box = w.querySelector('.tx').getBoundingClientRect(), bar = document.querySelector('#cmdbar').getBoundingClientRect(), hud = w.querySelector('.hud').getBoundingClientRect();
                    return { below: x.bottom <= box.bottom + 0.5 && (!bar.height || x.bottom <= bar.top + 0.5), above: rows[0].getBoundingClientRect().top >= hud.bottom - 0.5 }; })()""")
            await term()
            for size in ((1600, 940), (1100, 640), (820, 520)):
                await pg.set_viewport_size({"width": size[0], "height": size[1]})
                await pg.wait_for_timeout(500)
                v = await last_row()
                S(r, f"window {size[0]}×{size[1]}: the first and the last line are fully visible", v["below"] and v["above"], v)
            await pg.set_viewport_size({"width": 1600, "height": 940})
            await pg.wait_for_timeout(500)
            await pg.keyboard.type("clear; echo SELECT_ME_HERE\n")
            await pg.wait_for_timeout(600)
            x = await js("(() => { const r = [...document.querySelectorAll('.tw.active .xterm-rows > div')].find(d => d.textContent.trim().startsWith('SELECT_ME')).getBoundingClientRect(); return { x: r.left, y: r.top + r.height / 2 }; })()")
            await pg.mouse.dblclick(x["x"] + 20, x["y"])
            S(r, "text at the glowing corner can be selected with the mouse", await js("S.tabs.get(S.active).term.getSelection()") == "SELECT_ME_HERE", await js("S.tabs.get(S.active).term.getSelection()"))
            await js("setView('split-v')")
            await pg.wait_for_timeout(500)
            S(r, "split view keeps one header for each terminal", await pg.locator(".tw .hud:visible").count() == 0 and await pg.locator(".tw .th:visible").count() == 2)
            await pic("a_split")
            await js("setView('tabs')")
        await W.step("Futuristic look: no line, click or text is hidden", s_nothing_hidden)

        async def s_speed(r):
            await cat(B, 1500)
            on = min([await cat(B, 3000) for _ in range(3)])
            await js("setFuture(false)")
            await pg.wait_for_timeout(500)
            off = min([await cat(B, 3000) for _ in range(3)])
            await js("setFuture(true)")
            S(r, f"3 MB of output: {on:.2f} s with the look, {off:.2f} s without", on < off * 1.35 + 0.3, (on, off))
        await W.step("Futuristic look: large output is as quick as before", s_speed)

        async def s_switch(r):
            await term()
            rows = await js("S.tabs.get(S.active).term.rows")

            async def is_on():
                return await js("document.documentElement.classList.contains('future')")
            await pg.click("#menubar [data-menu=view]")
            await pg.locator("#ctxmenu > div").filter(has_text="Futuristic look").click()
            await pg.wait_for_timeout(600)
            S(r, "View > Futuristic look turns it off: no header, more lines", not await is_on() and not await pg.locator(".tw.active .hud").is_visible() and await js("S.tabs.get(S.active).term.rows") >= rows)
            await pic("a_plain")
            await pg.reload()
            await pg.wait_for_selector(".tw.active .xterm")
            await pg.wait_for_timeout(800)
            S(r, "it stays off after a restart of the window", not await is_on() and st.settings["futuristic"] is False)
            await js("settingsDlg()")
            await pg.check("#s-future")
            await pg.click(".mf .btn.primary")
            await pg.wait_for_timeout(600)
            S(r, "Settings > General turns it on", await is_on() and st.settings["futuristic"] is True)
            for _ in range(2):
                await pg.keyboard.press("Control+Shift+P")
                await pg.fill("#qc-target", "futuristic")
                await pg.press("#qc-target", "Enter")
                await pg.wait_for_timeout(400)
            S(r, "the command palette switches it twice", await is_on())
            for th in ("windows-light", "dracula", "dvsynq"):
                await js(f"setTheme('{th}', 'auto')")
                await pg.wait_for_timeout(400)
                await pic(f"b_{th}")
                S(r, f"{th}: the look uses the colours of the theme", await is_on() and await js("getComputedStyle(document.querySelector('.tw.active .hud-rate')).color === (() => { const e = document.createElement('i'); e.style.color = 'var(--acc)'; document.body.append(e); const c = getComputedStyle(e).color; e.remove(); return c; })()"))
            await js("setTheme('high-contrast', 'auto')")
            await pg.wait_for_timeout(400)
            S(r, "high contrast always gets the plain look", not await is_on())
            await js("setTheme('dvsynq', 'auto')")
            await pg.wait_for_timeout(400)
        await W.step("Futuristic look: on, off, themes and high contrast", s_switch)

        async def s_states(r):
            await term()
            await pg.keyboard.type("exit\n")
            S(r, "a closed connection says OFFLINE", await until(lambda: hud("state")) and await until(lambda: js("document.querySelector('.tw.active .hud-state').textContent === 'OFFLINE'"), 10), await hud("state"))
            S(r, "... and no speed or time is shown", await hud("rate") == "" and await hud("up") == "")
            await pic("a_offline")
            await pg.keyboard.press("Control+Shift+R")
            S(r, "after reconnecting it says ONLINE and the time starts again", await until(lambda: js("document.querySelector('.tw.active .hud-state').textContent === 'ONLINE'"), 15) and (await hud("up")).startswith("UP 00:00:0"), await hud("up"))
            await pg.emulate_media(reduced_motion="reduce")
            S(r, "with 'reduce motion' in Windows nothing moves", await js("getComputedStyle(document.querySelector('.tw.active .hud-led')).animationName") == "none")
        await W.step("Futuristic look: connection states", s_states)
        await b.close()
    stop()
    res = {"title": f"DVSynq {__version__}: futuristic look", "steps": W.steps, "page_errors": errors,
           "counts": {k: sum(1 for s in W.steps if s["status"] == k) for k in ("PASS", "FAIL", "SKIP")},
           "started": time.strftime("%Y-%m-%d %H:%M:%S"), "platform": sys.platform}
    await evidence_shots(W.steps, W.shots, res["title"])
    (out / "ui_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"\nFUTURE: {res['counts']}  page errors: {len(errors)} {errors[:3]}")
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="future_out")
    res = asyncio.run(run(Path(ap.parse_args().out)))
    sys.exit(1 if res["counts"]["FAIL"] or res["page_errors"] else 0)
