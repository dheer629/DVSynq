"""Screenshots for the user guide that the test suites do not take: session tree (collapsed folders, hover card,
open-now markers), PuTTY-style Change Settings pages, Test proxy, Check tunnels with an interdependent session,
command bar hidden, scrollback Max, switch terminal and keyboard guide. Real OpenSSH on 127.0.0.1:2222.

    python tests/e2e/docs_captures.py --out docs_out
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
os.environ.setdefault("DVSYNQ_UI", "minimal")
import shutil
import socket
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from ui_sweep import PW  # noqa: E402
from dvsynq.__main__ import _free_port, start_server  # noqa: E402


def free_port() -> int:
    s = socket.socket(); s.bind(("127.0.0.1", 0)); n = s.getsockname()[1]; s.close()
    return n


async def run(out: Path):
    from playwright.async_api import async_playwright
    out.mkdir(parents=True, exist_ok=True)
    data = Path(tempfile.mkdtemp(prefix="dt_docs_"))
    loop = asyncio.get_running_loop()
    core, link, _, stop = await loop.run_in_executor(None, start_server, _free_port(), str(data))
    st = core.store
    socks = free_port()
    common = {"host": "127.0.0.1", "port": 2222, "username": "opsuser", "auth": "password", "save_password": True}
    gw = st.upsert_session(dict(common, name="Jump gateway", folder="Production/Gateways", color="#2f81f7",
                                tunnels=[{"type": "D", "listen_host": "127.0.0.1", "listen_port": socks},
                                         {"type": "L", "listen_host": "127.0.0.1", "listen_port": free_port(), "dest_host": "127.0.0.1", "dest_port": 22}]), PW)
    st.upsert_session(dict(common, name="Site A GitOps UI", folder="Production/Site A", notes="Reached through the gateway's SOCKS tunnel",
                           proxy={"type": "socks5", "host": "localhost", "port": socks, "localhost": True}, connect_first=gw["id"]), PW)
    st.upsert_session(dict(common, name="Site B director 01", folder="Production/Site B"), PW)
    st.upsert_session(dict(common, name="Site C director 01", folder="Production/Site C"), PW)
    st.upsert_session(dict(common, name="Lab bastion", folder="Lab"), PW)
    st.upsert_session({"name": "Local shell", "protocol": "local", "folder": "Lab"})
    shots: list[dict] = []
    chrome = os.environ.get("E2E_CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
    async with async_playwright() as p:
        b = await (p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch())
        pg = await (await b.new_context(viewport={"width": 1600, "height": 940})).new_page()
        errors: list[str] = []
        pg.on("pageerror", lambda e: errors.append(str(e) + " @ " + (getattr(e, "stack", "") or "")[:400]))
        pg.on("dialog", lambda d: asyncio.ensure_future(d.accept()))

        async def clean():
            await pg.evaluate("[...document.querySelectorAll('#modal-root .overlay')].reverse().forEach(o => o.querySelector('[data-close]')?.click()); "
                              "document.querySelector('#ctxmenu')?.classList.add('hidden')")
            await pg.wait_for_timeout(150)

        async def shot(name, caption):
            await pg.mouse.move(1500, 900) if name != "tree-hover" else None
            await pg.evaluate("document.querySelectorAll('.toast').forEach(t => t.remove())")
            await pg.screenshot(path=str(out / f"{name}.png"))
            shots.append({"file": f"{name}.png", "caption": caption})

        async def wait_connected(n=1, timeout=30):
            for _ in range(timeout * 4):
                if sum(1 for t in core.tabs.tabs.values() if t.status == "connected") >= n:
                    return True
                await asyncio.sleep(0.25)
            return False

        await pg.goto(link); await pg.wait_for_timeout(1500)
        await shot("tree-collapsed", "The session tree starts with every folder collapsed.")
        await pg.evaluate("expandAllSessions()"); await pg.wait_for_timeout(300)
        await pg.click("#sess-tree", button="right", position={"x": 60, "y": 520})
        await pg.wait_for_timeout(300)
        await shot("tree-menu", "Right-click empty space for Expand all folders and Collapse all folders.")
        await clean()
        # open the interdependent session: DVSynq connects the gateway first
        await pg.dblclick("#sess-tree >> text=Site A GitOps UI")
        ok = await wait_connected(2, 40)
        await pg.wait_for_timeout(1500)
        site = await pg.evaluate("S.order.find(id => S.tabs.get(id).info.title.startsWith('Site A'))")
        gwt = await pg.evaluate("S.order.find(id => S.tabs.get(id).info.title.startsWith('Jump'))")
        await pg.evaluate(f"activate('{site}')"); await pg.wait_for_timeout(400)
        await shot("interdependent", "Opening the site session connects its gateway first, then connects through the gateway's SOCKS tunnel." + ("" if ok else " (not connected)"))
        await pg.hover("#sess-tree >> text=Site A GitOps UI"); await pg.wait_for_timeout(900)
        await shot("tree-hover", "Hover a session to see its host, user, proxy and the session that provides it, tunnels and open tabs.")
        await pg.mouse.move(900, 500)
        await pg.evaluate("checkTunnels(S.tabs.get(S.active))"); await pg.wait_for_selector(".chk-table", timeout=15000)
        await pg.wait_for_timeout(300)
        await shot("check-tunnels-proxy", "Check tunnels on the site session: its SOCKS proxy is reachable and provided by the gateway session.")
        await clean()
        await pg.evaluate(f"activate('{gwt}')"); await pg.wait_for_timeout(300)
        await pg.evaluate("checkTunnels(S.tabs.get(S.active))"); await pg.wait_for_selector(".chk-table", timeout=15000)
        await pg.wait_for_timeout(300)
        await shot("check-tunnels-gateway", "Check tunnels on the gateway: the SOCKS listener and the -L forward, each tested through the server.")
        await clean()
        await pg.evaluate(f"activate('{site}')"); await pg.wait_for_timeout(300)
        # Change Settings pages
        for cat, name, caption in (("session", "settings-session", "Change Settings, Session page: host, connection type, the Saved Sessions list with Load / Save / Delete, and close-on-exit."),
                                   ("window", "settings-window", "Window page: fixed columns and rows, scrollback with a Max button, and the tab title."),
                                   ("appearance", "settings-appearance", "Appearance page: font, size and cursor for this session."),
                                   ("proxy", "settings-proxy", "Proxy page: the SOCKS proxy, Test proxy now, and Connect this session first."),
                                   ("tunnels", "settings-tunnels", "Tunnels page on the gateway's open tab: its forwards are marked running; Add / Remove and Apply change them live.")):
            if cat == "tunnels":
                await pg.evaluate(f"activate('{gwt}')"); await pg.wait_for_timeout(300)
            await pg.evaluate(f"tabSettings(S.tabs.get(S.active), '{cat}')"); await pg.wait_for_selector(".overlay .ptree", timeout=8000)
            await pg.wait_for_timeout(400)
            if cat == "proxy":
                await pg.click("#f-pxtest"); await pg.wait_for_timeout(1500)
            await shot(name, caption)
            await clean()
        await pg.evaluate(f"activate('{site}')"); await pg.wait_for_timeout(300)
        # PuTTY Change Settings for a saved session (not open): Saved Sessions box with Load
        await pg.evaluate("editSession(S.state.sessions.sessions.find(s => s.name === 'Site B director 01'))")
        await pg.wait_for_selector(".overlay .ptree"); await pg.wait_for_timeout(300)
        await pg.fill("#f-sfind", "director"); await pg.wait_for_timeout(200)
        await shot("settings-saved-sessions", "A saved session's settings: filter the Saved Sessions list, then Load, Save, Delete or Open.")
        await clean()
        # command bar off + view menu
        await pg.click("#menubar >> text=View"); await pg.wait_for_timeout(300)
        await shot("view-menu", "View menu: Always show host/IP in the session tree, Command bar, and the minimal view.")
        await pg.keyboard.press("Escape"); await clean()
        await pg.evaluate("post('/api/settings',{show_cmdbar:false}).then(r=>{S.settings=r.settings||r;applySettings();})"); await pg.wait_for_timeout(600)
        await pg.evaluate("S.tabs.forEach(fitTab)"); await pg.wait_for_timeout(300)
        await shot("cmdbar-hidden", "Command bar hidden: the terminal uses the full height. Multi-tab (Ctrl+Shift+B) brings it back.")
        await pg.evaluate("post('/api/settings',{show_cmdbar:true, tree_hosts:true}).then(r=>{S.settings=r.settings||r;applySettings();renderSessions();})"); await pg.wait_for_timeout(600)
        await shot("tree-hosts", "View → Always show host/IP adds the address column to the session tree.")
        await pg.evaluate("post('/api/settings',{tree_hosts:false}).then(r=>{S.settings=r.settings||r;applySettings();renderSessions();})")
        await pg.evaluate("findTerminal()"); await pg.wait_for_selector("#tab-query"); await pg.wait_for_timeout(300)
        await shot("switch-terminal", "Ctrl+Shift+Space: find an open terminal by name, host or status.")
        await clean()
        await pg.evaluate("shortcutGuide()"); await pg.wait_for_timeout(500)
        await shot("keyboard-guide", "Help → Keyboard shortcuts: the searchable list of Windows shortcuts.")
        await pg.keyboard.press("Escape")
        await b.close()
    stop()
    (out / "captures.json").write_text(json.dumps({"shots": shots, "page_errors": errors}, indent=1), encoding="utf-8")
    print(f"DOCS CAPTURES: {len(shots)} screenshots, page errors: {len(errors)}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="docs_out")
    asyncio.run(run(Path(ap.parse_args().out)))
