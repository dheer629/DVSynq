"""Measures how quick DVSynq is: start, connect, output, typing, tabs, every menu entry and the local API.

    sudo bash tests/e2e/setup_sshd.sh
    python3 tools/benchmark.py out.json [--sessions 400] [--slow 4]      # --slow N: the page gets 1/N of the processor
    python3 tools/benchmark.py --compare before.json after.json

Uses a temporary data folder, the test SSH server on 127.0.0.1:2222 and invented sessions.
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(os.environ.get("BENCH_ROOT") or Path(__file__).resolve().parent.parent)
sys.path.insert(0, str(ROOT))
PW = "E2e-Passw0rd!"
SKIP = {"exit", "exitApp", "quit", "fullScreen", "print", "printOut", "screenshot"}


def compare(a, b):
    a, b = (json.loads(Path(x).read_text()) for x in (a, b))
    for k in a:
        if k in b:
            x, y = a[k], b[k]
            print(f"{k:58} {x:10.1f} {y:10.1f}   {'' if not x else f'{(y - x) / x * 100:+.0f} %'}")


async def main(out, sessions, slow, menus=True):
    R = {}
    env = dict(os.environ, PYTHONPATH=str(ROOT))
    t = [0.0] * 5
    for i in range(5):
        s = time.perf_counter()
        subprocess.run([sys.executable, "-c", "import dvsynq.server"], env=env, check=True, cwd=tempfile.gettempdir())
        t[i] = (time.perf_counter() - s) * 1000
    R["start: load the program, ms"] = statistics.median(t)

    from playwright.async_api import async_playwright
    from dvsynq.__main__ import _free_port, start_server
    from dvsynq.config import Store  # noqa: F401
    data = tempfile.mkdtemp(prefix="dv_bench_")
    loop = asyncio.get_running_loop()
    s = time.perf_counter()
    core, link, _, stop = await loop.run_in_executor(None, start_server, _free_port(), data)
    R["start: server ready, ms"] = (time.perf_counter() - s) * 1000
    st = core.store
    for i in range(sessions):
        st.upsert_session({"name": f"web-{i:03}", "folder": f"Shop/Region {i % 12}/Group {i % 5}", "host": f"192.0.2.{i % 250}", "port": 22, "username": "ops"})
    s = time.perf_counter()
    real = [st.upsert_session({"name": n, "folder": "Live", "host": "127.0.0.1", "port": 2222, "username": "opsuser", "auth": "password", "save_password": True}, PW) for n in ("one", "two", "three", "four", "five", "six")]
    R["server: save one session, ms"] = (time.perf_counter() - s) * 1000 / 6

    async with async_playwright() as p:
        b = await p.chromium.launch(args=["--no-sandbox"])
        pg = await b.new_page(viewport={"width": 1500, "height": 900}, bypass_csp=True)
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("dialog", lambda d: asyncio.ensure_future(d.dismiss()))
        cdp = await pg.context.new_cdp_session(pg)
        await cdp.send("Emulation.setCPUThrottlingRate", {"rate": slow})
        js = pg.evaluate
        ts = []
        for i in range(4):
            s = time.perf_counter()
            await pg.goto(link if i == 0 else pg.url)
            await pg.wait_for_function("typeof S !== 'undefined' && S.settings && document.querySelectorAll('#sess-tree *').length > 3")
            ts.append((time.perf_counter() - s) * 1000)
        R["start: window ready, first time, ms"] = ts[0]
        R["start: window ready, again, ms"] = statistics.median(ts[1:])
        await pg.wait_for_timeout(1500)

        async def lat(name, body, n=5):
            v = await js("""async ([body, n]) => { const f = new Function('return (async()=>{' + body + '})()'), r = []; for (let i = 0; i < n; i++) { const a = performance.now(); await f(); await new Promise(q => requestAnimationFrame(() => setTimeout(q, 0))); r.push(performance.now() - a); await new Promise(q => setTimeout(q, 60)); } return r.sort((x, y) => x - y)[n >> 1]; }""", [body, n])
            R[name] = v

        cn = []
        for x in real:
            s = time.perf_counter()
            tab = await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(core.tabs.open(dict(x), PW), core.tabs.loop))
            while tab.status != "connected":
                await asyncio.sleep(0.01)
            while not tab.bytes_in:
                await asyncio.sleep(0.01)
            cn.append((time.perf_counter() - s) * 1000)
        R["terminal: sign in to a server, ms"] = statistics.median(cn)
        await pg.wait_for_timeout(1500)
        await lat(f"sessions: draw the tree of {sessions}, ms", "renderSessions()")
        await lat("sessions: filter, one key, ms", "const e=document.querySelector('#sess-filter'); e.value = e.value ? '' : 'web-1'; e.dispatchEvent(new Event('input',{bubbles:true}))", 7)
        await lat("tabs: switch, ms", "const o=S.order; activate(o[(o.indexOf(S.active)+1)%o.length])", 9)
        await lat("tabs: draw the bar, ms", "renderTabbar()", 7)

        # typing: from the key to the character on the screen
        await pg.click(".tw.active .xterm")
        await pg.wait_for_timeout(400)
        echo = []
        await js("""() => { const t = S.tabs.get(S.active).term; window.__e = 0; t.onRender(() => { window.__e = performance.now(); }); addEventListener('keydown', () => { window.__k = performance.now(); }, true); }""")
        for i in range(30):
            await pg.keyboard.press("abcdefgh"[i % 8])
            await pg.wait_for_function("window.__e > window.__k", polling=5)
            echo.append(await js("window.__e - window.__k"))
            await pg.wait_for_timeout(40)
        R["terminal: key to character, middle, ms"] = statistics.median(echo)
        R["terminal: key to character, slowest of 30, ms"] = max(echo)
        await pg.keyboard.press("Control+u")

        await js("""() => { window.__long = 0; new PerformanceObserver(l => l.getEntries().forEach(e => { window.__long = Math.max(window.__long, e.duration); })).observe({ type: 'longtask' }); }""")
        for name, cmd in (("20 MB of text", "yes '2026-12-24 08:14:38 INFO  POST /orders 201 31ms request-id=77aa' | head -c 20000000; echo; echo B''DONE1"),
                          ("5 MB of log with errors", "yes '2026-12-24 08:14:38 ERROR checkout failed: connection refused by 192.0.2.7 (Running 0/1 CrashLoopBackOff)' | head -c 5000000; echo; echo B''DONE2")):
            await js("window.__long = 0")
            s = time.perf_counter()
            await pg.keyboard.type("clear; " + cmd + "\n")
            mark = "BDONE" + cmd[-1]
            await pg.wait_for_function("m => { const b = S.tabs.get(S.active).term.buffer.active; for (let y = b.length - 1; y >= Math.max(0, b.length - 60); y--) if (b.getLine(y)?.translateToString(true) === m) return true; return false; }", arg=mark, polling=20, timeout=180000)
            R[f"terminal: {name}, ms"] = (time.perf_counter() - s) * 1000
            R[f"terminal: {name}, longest freeze, ms"] = await js("window.__long")
            await pg.wait_for_timeout(1500)
        await lat("terminal: find in the full scrollback, ms", "S.tabs.get(S.active).search.findPrevious('ERROR',{decorations:{matchOverviewRuler:'#ff0',activeMatchColorOverviewRuler:'#f00'}})", 3) if await js("!!S.tabs.get(S.active).search") else None

        # every entry of the menus
        ids = await js("Object.keys(ACTIONS)") if menus else []
        for i in ids:
            if i in SKIP or re.search("close|exit|quit|delete|disconnect|reconnect|restart|clone|dup|newTab|local|print|shot|capture|record|log|export|import|full|dataDir", i, re.I):
                continue
            try:
                v = await js("""async i => { const r = []; for (let n = 0; n < 3; n++) {
                    const a = performance.now(); let calm = performance.now(), last = calm; const mo = new MutationObserver(() => { last = performance.now(); }); mo.observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: ['class', 'hidden'] });
                    let threw = null; try { const x = runAction(i); if (x && x.then) await Promise.race([x, new Promise(q => setTimeout(q, 400))]); } catch (e) { threw = e; }
                    await new Promise(q => requestAnimationFrame(() => setTimeout(q, 0))); const drawn = performance.now();
                    await new Promise(q => setTimeout(q, 350)); mo.disconnect(); const had = !!document.querySelector('#modal-root .modal');
                    r.push([drawn - a, Math.max(drawn, Math.min(last, a + 340)) - a, had]);
                    for (let k = 0; k < 3; k++) { document.querySelector('#modal-root .modal-x, #modal-root .x, #modal-root [data-close]')?.click(); document.body.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true })); }
                    document.querySelector('#modal-root').replaceChildren(); document.querySelector('#ctxmenu').classList.add('hidden'); await new Promise(q => setTimeout(q, 80)); }
                    r.sort((x, y) => x[0] - y[0]); return r[1]; }""", i)
                R[f"menu: {i}, ms"] = v[0]
            except Exception as e:                       # noqa: BLE001
                print("  !", i, str(e)[:120])
        # the slowest calls to the local server
        calls = await js("""async () => { const seen = {}; for (const e of performance.getEntriesByType('resource')) if (e.name.includes('/api/')) { const k = new URL(e.name).pathname.replace(/[0-9a-f]{8,}/g, '*'); (seen[k] ||= []).push(e.duration); } return seen; }""")
        for k, v in sorted(calls.items(), key=lambda x: -max(x[1]))[:25]:
            R[f"api: {k}, ms"] = statistics.median(v)
        # nothing to do: how busy is it?
        await cdp.send("Emulation.setCPUThrottlingRate", {"rate": 1})
        await cdp.send("Performance.enable")
        await pg.wait_for_timeout(2500)

        async def met():
            return {m["name"]: m["value"] for m in (await cdp.send("Performance.getMetrics"))["metrics"]}
        m1, c1 = await met(), time.process_time()
        await pg.wait_for_timeout(10000)
        m2, c2 = await met(), time.process_time()
        R["idle: work of the page in 10 s, ms"] = (m2["TaskDuration"] - m1["TaskDuration"]) * 1000
        R["idle: work of the program in 10 s, ms"] = (c2 - c1) * 1000
        R["memory of the page, MB"] = m2["JSHeapUsedSize"] / 1e6
        await js("setView('tabs')")
        await cdp.send("Emulation.setCPUThrottlingRate", {"rate": slow})
        await pg.click(".tw.active .xterm")
        await pg.keyboard.type("clear; yes '2026-12-24 08:14:38 ERROR checkout failed: connection refused by 192.0.2.7'\n")
        await pg.wait_for_timeout(3000)
        s = time.perf_counter()
        await pg.keyboard.press("Control+c")
        try:
            await pg.wait_for_function("() => { const b = S.tabs.get(S.active).term.buffer.active, l = b.getLine(b.baseY + b.cursorY)?.translateToString(true) || ''; return /[$] ?$/.test(l); }", polling=20, timeout=60000)
        except Exception:                 # noqa: BLE001 - not back after a minute: that is the result
            await js("closeTab(S.active)")
            await pg.wait_for_timeout(3000)
        R["terminal: Ctrl+C in a flood until the prompt, ms"] = (time.perf_counter() - s) * 1000
        if errs:
            print("page errors:", errs[:5])
        await b.close()
    Path(out).write_text(json.dumps(R, indent=1))
    for k, v in R.items():
        print(f"{k:58} {v:10.1f}")
    os._exit(0)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--compare"]:
        compare(*a[1:3])
    else:
        opt = lambda n, d: int(a[a.index(n) + 1]) if n in a else d       # noqa: E731
        asyncio.run(main(a[0], opt("--sessions", 400), opt("--slow", 4), "--no-menus" not in a))
