"""Icons and pins in the session tree, and the Linen theme.

    sudo bash tests/e2e/setup_sshd.sh && python tests/e2e/icons_sweep.py --out icons_out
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


async def run(out: Path):
    from playwright.async_api import async_playwright
    W, loop = Sweep(out), asyncio.get_running_loop()
    core, link, _, stop = await loop.run_in_executor(None, start_server, _free_port(), tempfile.mkdtemp(prefix="dt_icons_"))
    st, W.core, S = core.store, core, W.chk

    def add(name, folder="Shop", proto="ssh", **k):
        return st.upsert_session({"name": name, "folder": folder, "protocol": proto, "host": "127.0.0.1", "port": 2222, "username": "opsuser", "auth": "password", "save_password": True, **k}, PW)
    want = {"web-01": "globe", "orders-db": "database", "shop-k8s": "cluster", "gateway": "gateway", "grafana": "chart", "build-runner": "hammer", "mail-01": "mail", "backup-nas": "archive", "app-07": "server"}
    ids = {n: add(n)["id"] for n in want}
    for n, p, k in (("console", "serial", {"serial_port": "COM3"}), ("PowerShell", "local", {}), ("desktop", "rdp", {}), ("old-switch", "telnet", {})):
        ids[n] = add(n, "Lab", p, **k)["id"]
    want |= {"console": "plug", "PowerShell": "terminal", "desktop": "monitor", "old-switch": "antenna"}
    st.ensure_folder("Shop/Production")
    st.ensure_folder("Shop/Racks")
    async with async_playwright() as p:
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        b = await (p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch())
        W.pg = pg = await (await held(await b.new_context(viewport={"width": 1440, "height": 860}))).new_page()
        js, errors = pg.evaluate, []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.on("dialog", lambda d: asyncio.ensure_future(d.accept()))
        await pg.goto(link)
        await pg.wait_for_timeout(900)
        await js("setTheme('linen', 'auto')")
        await js("i => openSession(i)", ids["web-01"])
        await js("['Shop', 'Lab'].forEach(f => S.expanded.add(f)); renderSessions()")

        async def until(fn, t=8):
            for _ in range(int(t / 0.1)):
                v = fn()
                if asyncio.iscoroutine(v):
                    v = await v
                if v:
                    return v
                await asyncio.sleep(0.1)
            return False
        shown = "(() => Object.fromEntries([...document.querySelectorAll('#sess-tree .item')].map(x => [x.querySelector('.nm').textContent, x.querySelector('svg').innerHTML])))()"
        same = "([a, n]) => { const d = document.createElement('div'); d.innerHTML = icon(n); return d.firstChild.innerHTML === a; }"

        async def s_auto(r):
            got = await js(shown)
            bad = [n for n, i in want.items() if not await js(same, [got.get(n, ""), i])]
            S(r, f"{len(want)} sessions: each has the icon of its name or protocol", not bad, bad)
            S(r, "folders too: Production has its own icon, Racks the folder", await js("autoFolderIcon('Shop/Production') === 'production' && autoFolderIcon('Shop/Racks') === 'folder'"))
            S(r, "all drawings are different and none is empty", await js("(() => { const d = [...Object.values(ICONS), ...Object.values(UI_ICONS)].map(x => x[2]); return d.every(x => x.length > 30) && new Set(d).size >= d.length - 1; })()"))
            S(r, "a strange icon or colour in a file is harmless", await js("(() => { const h = sessionIcon({ protocol: 'ssh', name: 'x', icon: '\"><img src=x onerror=1>', color: 'red;background:url(x)' }); return !h.includes('img') && !h.includes('url'); })()"))
        await W.step("Every session shows the icon of its kind", s_auto)

        async def s_choose(r):
            await js("sessionIconDlg(findSession(" + json.dumps(ids["app-07"]) + "))")
            await pg.wait_for_selector(".icc")
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_picker.png"))
            await pg.click(".icc[data-i=bank]")
            S(r, "the chosen icon is saved and shown", await until(lambda: st.find_session(ids["app-07"]).get("icon") == "bank") and await until(lambda: js(shown + "['app-07'] === ICONS.bank[2].trim() || " + "(" + same + ")([" + shown + "['app-07'], 'bank'])")))
            await js("folderIconDlg('Shop/Racks')")
            await pg.wait_for_selector(".icc")
            await pg.click(".icc[data-i=layers]")
            S(r, "a folder too", await until(lambda: st.settings["folder_icons"].get("Shop/Racks") == "layers"), st.settings["folder_icons"])
            await js("post('/api/folders', { action: 'rename', path: 'Shop', new_path: 'Store' })")
            S(r, "renaming the folder above keeps it", await until(lambda: st.settings["folder_icons"] == {"Store/Racks": "layers"}), st.settings["folder_icons"])
            await js("post('/api/folders', { action: 'rename', path: 'Store', new_path: 'Shop' })")
            await until(lambda: "Shop/Racks" in st.settings["folder_icons"])
            await js("sessionIconDlg(findSession(" + json.dumps(ids["app-07"]) + "))")
            await pg.click(".icc[data-i='']")
            S(r, "Automatic brings the found one back", await until(lambda: st.find_session(ids["app-07"]).get("icon") == ""))
        await W.step("Choose an icon", s_choose)

        async def s_pin(r):
            for n in ("orders-db", "web-01"):
                await js("pinSession(findSession(" + json.dumps(ids[n]) + "))")
            names = "[...document.querySelectorAll('#sess-tree .item[data-top]')].map(x => x.querySelector('.nm').textContent)"
            S(r, "two pinned sessions are at the top, in order", await until(lambda: js(f"JSON.stringify({names}) === '[\"orders-db\",\"web-01\"]'")), await js(names))
            S(r, "they stay in their folder, and the current one is marked in both places", await js("document.querySelectorAll('#sess-tree .item.current').length === 2"))
            await pg.focus("#sess-tree")
            keys = []
            for _ in range(6):
                await pg.keyboard.press("ArrowDown")
                keys.append(await js("(document.querySelector('#sess-tree .kcur .nm') || document.querySelector('#sess-tree .kcur b')).textContent"))
            S(r, "the arrow keys go through the pinned ones and on into the folders", len(set(keys)) >= 5, keys)
            await pg.fill("#sess-filter", "orders")
            S(r, "while you filter, each session is there once", await until(lambda: js("document.querySelectorAll('#sess-tree .item').length === 1")))
            await pg.fill("#sess-filter", "")
            await pg.wait_for_timeout(300)
            await js("document.activeElement.blur()")
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_linen.png"))
            await js("pinSession(findSession(" + json.dumps(ids["orders-db"]) + "))")
            S(r, "Unpin removes it from the top", await until(lambda: js(f"JSON.stringify({names}) === '[\"web-01\"]'")))
        await W.step("Pin sessions to the top", s_pin)

        async def s_big(r):
            with st.together():
                for i in range(3000):
                    st.upsert_session({"name": f"node-{i:04d}", "folder": f"Big/Site{i % 30:02d}", "host": "192.0.2.9"})
            core.broadcast_sessions()
            await until(lambda: js("S.state.sessions.sessions.length > 3000"))
            ms = await js("(() => { const a = []; for (let i = 0; i < 9; i++) { const t = performance.now(); renderSessions(); document.querySelector('#sess-tree').offsetHeight; a.push(performance.now() - t); } return a.sort((x, y) => x - y)[4]; })()")
            S(r, "3000 more sessions in closed folders: the tree is drawn in a moment", ms < 60, f"{ms:.0f} ms")
            await js("['Big', 'Big/Site07'].forEach(f => S.expanded.add(f)); renderSessions()")
            S(r, "an open folder shows all its sessions, a closed one still shows how many it has", await js("(() => { const q = f => document.querySelector(`#sess-tree [data-folder=\"${f}\"]`); return q('Big/Site07').querySelectorAll('.item').length === 100 && q('Big/Site08').querySelector('.muted').textContent === '100'; })()"))
            await js("(() => { window.__p = window.prompt; window.prompt = () => 'Large'; })()")
            await pg.locator('#sess-tree [data-folder="Big"] > .row').click()
            await pg.keyboard.press("F2")
            done = await until(lambda: js("S.state.sessions.folders.includes('Large/Site07')"))
            S(r, "a renamed folder keeps its open folders open", done and await until(lambda: js("S.expanded.has('Large/Site07') && !S.expanded.has('Big/Site07')")))
            await js("window.prompt = window.__p")
            await pg.fill("#sess-filter", "node-2999")
            S(r, "the filter finds a session in a closed folder", await until(lambda: js("[...document.querySelectorAll('#sess-tree .item .nm')].map(x => x.textContent).join() === 'node-2999'")))
            await pg.fill("#sess-filter", "")
        await W.step("Thousands of sessions", s_big)

        async def s_themes(r):
            low = []
            for th in await js("Object.keys(APP_THEMES)"):
                await js(f"setTheme('{th}', 'auto')")
                await pg.wait_for_timeout(120)
                low += await js("""(th => { const cv = document.createElement('canvas').getContext('2d', { willReadFrequently: true }), rgb = s => { cv.clearRect(0, 0, 1, 1); cv.fillStyle = s; cv.fillRect(0, 0, 1, 1); return [...cv.getImageData(0, 0, 1, 1).data]; };
                    const lum = c => { const [r, g, b] = c.slice(0, 3).map(v => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }); return .2126 * r + .7152 * g + .0722 * b; };
                    const cs = getComputedStyle(document.body), bg = rgb(cs.getPropertyValue('--bg2').trim() || '#fff');
                    return ['ink', 'clay', 'rose', 'violet', 'blue', 'green', 'teal', 'amber'].map(t => { const c = rgb(cs.getPropertyValue('--i-' + t).trim()), a = lum(c), b = lum(bg); return [th, t, +((Math.max(a, b) + .05) / (Math.min(a, b) + .05)).toFixed(2)]; }).filter(x => x[2] < 3); })""" + f"('{th}')")
            S(r, "every icon colour can be seen in every theme (3:1 or more)", not low, low[:8])
            await js("setTheme('dvsynq', 'auto')")
            await pg.wait_for_timeout(300)
        await W.step("The icons in every theme", s_themes)
        await b.close()
    await loop.run_in_executor(None, stop)
    res = {"title": f"DVSynq {__version__}: icons, pins and the Linen theme", "steps": W.steps, "page_errors": errors,
           "counts": {k: sum(1 for s in W.steps if s["status"] == k) for k in ("PASS", "FAIL", "SKIP")},
           "started": time.strftime("%Y-%m-%d %H:%M:%S"), "platform": sys.platform}
    await evidence_shots(W.steps, W.shots, res["title"])
    (out / "ui_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"\nICONS: {res['counts']}  page errors: {len(errors)} {errors[:3]}")
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="icons_out")
    res = asyncio.run(run(Path(ap.parse_args().out)))
    sys.exit(1 if res["counts"]["FAIL"] or res["page_errors"] else 0)
