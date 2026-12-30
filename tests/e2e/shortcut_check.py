"""Presses every key combination with the focus in a terminal and compares what happens with shortcuts_expected.json.

The list was recorded from version 1.1.56 and corrected only where a later version changed something on purpose, so no
shortcut can get lost or change its meaning unseen. Used by keys_sweep. Ctrl+O and F11 are in other tests: they open
windows of the system.
"""
from __future__ import annotations

import asyncio
import json
import re
import tempfile
from pathlib import Path

EXPECTED = Path(__file__).with_name("shortcuts_expected.json")
ONLY_FULL = {"Control+F1": {"min": True}, "F6": {"focus": "cmd-input"}}          # with the toolbar and the command bar on
SIG = """()=>{const m=[...document.querySelectorAll('#modal-root .overlay .mh')].map(x=>x.innerText.split('\\n')[0].trim()).join('|'),c=document.querySelector('#ctxmenu');
const a=document.activeElement;return {dialog:m,menu:c.classList.contains('hidden')?'':(typeof openMenuName!=='undefined'&&openMenuName||'menu'),focus:a.closest('.xterm')?'terminal':a.id||a.tagName,panels:Object.keys(PANELS).filter(panelVisible).join(),view:S.view,min:L.minimal,only:!!L.focus,multi:!!S.multiTab,active:S.order.indexOf(S.active),font:S.tabs.get(S.active)?.term.options.fontSize,tips:KeyTips.active(),find:!!document.querySelector('[data-op=next]'),full:!!document.fullscreenElement,sel:!!S.tabs.get(S.active)?.term.hasSelection(),marks:Object.values(S.bookmarks).flat().length,list:!!(document.querySelector('#pal-l')&&document.querySelector('#pal-l').offsetParent!==null||document.querySelector('.omni:not([hidden])'))}}"""
RESET = """m=>{document.querySelectorAll('#modal-root .overlay').forEach(o=>o.querySelector('[data-close]')?.click()??o.remove());document.querySelectorAll('.overlay,.toast').forEach(o=>o.remove());document.querySelector('#ctxmenu').classList.add('hidden');KeyTips.hide();SearchUI.close(false);typeof Omni!=='undefined'&&Omni.hide();if(S.multiTab)setMultiTab(false);L.focus=false;if(document.fullscreenElement)document.exitFullscreen();if(L.minimal!==(m==='minimal'))setUiMode(m);if(S.view!=='tabs')setView('tabs');for(const p of Object.keys(PANELS))if(PANELS[p].home!=='left'&&panelVisible(p))hidePanel(p);showPanel('sessions');S.bookmarks={};const t=S.order[1];activate(t);S.tabs.get(t).term.clearSelection();adjustTypography('zoomReset');S.tabs.get(t).term.scrollToBottom()}"""


async def check(browser, mode: str, password: str) -> tuple[int, list]:
    """(number of combinations that do something, differences)."""
    from dvsynq.__main__ import _free_port, start_server
    want = json.loads(EXPECTED.read_text(encoding="utf-8"))
    if mode == "full":
        want.update(ONLY_FULL)
    core, link, _, stop = await asyncio.get_running_loop().run_in_executor(None, start_server, _free_port(), tempfile.mkdtemp(prefix="dt_short_"))
    ctx = await browser.new_context(viewport={"width": 1600, "height": 900}, bypass_csp=True)
    await ctx.grant_permissions(["clipboard-read", "clipboard-write"])
    pg = await ctx.new_page()
    js, downloads, asked, got = pg.evaluate, [], [], {}
    pg.on("download", lambda d: downloads.append(1))
    pg.on("dialog", lambda d: (asked.append(re.sub(r"^Paste \d+", "Paste N", d.message)[:40]), asyncio.ensure_future(d.dismiss())))
    await pg.add_init_script("window.print = () => { top.__p = (top.__p || 0) + 1 }; window.open = () => null")
    await pg.goto(link)
    await pg.wait_for_timeout(1200)

    await js("m => { window.DVSYNQ_UI = m; }", mode)            # both views are checked at the same time in one process
    async def fresh():
        while len(core.tabs.tabs) < 3:
            s = core.store.upsert_session({"name": f"T{len(core.store.sessions)}", "host": "127.0.0.1", "port": 2222, "username": "opsuser", "auth": "password", "save_password": True}, password)
            await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(core.tabs.open(dict(s), password), core.tabs.loop))
            await pg.wait_for_timeout(500)
    await fresh()
    await pg.wait_for_timeout(800)
    core.tabs.loop.call_soon_threadsafe(core.tabs.write, list(core.tabs.tabs.values())[1], "clear; seq 1 90; echo error one; printf 'NAME   SIZE   STATE\\nweb-1  10     up\\nweb-2  20     up\\ndb-1   30     down\\n'\r")
    await pg.wait_for_timeout(900)

    async def press(k):
        await js(RESET, mode)
        await pg.wait_for_timeout(120)
        await pg.wait_for_function("S.tabs.get(S.active)?.info.status === 'connected'", timeout=30000)
        await js("S.tabs.get(S.active).term.focus()")
        await pg.wait_for_timeout(60)
        before, n = await js(SIG), len(core.tabs.tabs)
        t = list(core.tabs.tabs.values())[min(1, n - 1)]
        out, printed, link_ = t.bytes_out, await js("window.__p || 0"), t.transport
        downloads.clear(), asked.clear()
        await pg.keyboard.press(k)
        await pg.wait_for_timeout(330)
        after = await js(SIG)
        d = {x: after[x] for x in after if after[x] != before[x]}
        if len(core.tabs.tabs) != n:
            d["tabs"] = len(core.tabs.tabs) - n
        if t.bytes_out != out:
            d["shell"] = "gets it"
        if downloads:
            d["download"] = 1
        if asked:
            d["asks"] = asked[0]
        if await js("window.__p || 0") != printed:
            d["print"] = 1
        if t.transport is not link_:
            d["reconnect"] = 1
        await pg.keyboard.press("Escape")
        await fresh()
        return d
    try:
        for k in want:
            got[k] = await press(k)
            if got[k] != want[k]:                     # a slow machine: once more before it counts
                await pg.wait_for_timeout(700)
                got[k] = await press(k)
    finally:
        await ctx.close()
        stop()
    return sum(1 for v in want.values() if v), [(k, want[k], got.get(k)) for k in want if got.get(k) != want[k]]
