"""Every menu entry, button and option shows a key, and every key that is shown works. Real browser, real SSH terminals.

    sudo bash tests/e2e/setup_sshd.sh && python tests/e2e/keys_sweep.py --out keys_out
"""
from __future__ import annotations

import argparse
import asyncio
import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for d in (ROOT / "tests", Path(__file__).resolve().parent, ROOT):
    sys.path.insert(0, str(d))

from hold import held  # noqa: E402
from ui_sweep import PW, Sweep  # noqa: E402
from dvsynq import __version__  # noqa: E402
from dvsynq.__main__ import _free_port, start_server  # noqa: E402

# Menus are read from the running app. A spy replaces what each entry does, so that pressing its letter shows which entry ran.
SPY = """(() => {
  const real = menu; window.__ran = null; window.__spy = false;
  menu = (e, items, keys) => real(e, window.__spy ? items.map(i => i === '-' ? i : [i[0], () => { window.__ran = i[0]; }, i[2]]) : items, keys);
  window.__items = () => [...document.querySelectorAll('#ctxmenu > div')].map(d => ({ label: d.firstChild.textContent, key: d.dataset.key || '', u: d.querySelector('u')?.textContent || '', direct: d.querySelector('.mk')?.textContent || '' }));
  window.__open = () => !document.querySelector('#ctxmenu').classList.contains('hidden');
})()"""


async def run(out: Path):
    from playwright.async_api import async_playwright
    started = time.strftime("%Y-%m-%d %H:%M:%S")
    W = Sweep(out)
    core, link, _, stop = await asyncio.get_running_loop().run_in_executor(None, start_server, _free_port(), tempfile.mkdtemp(prefix="dt_keys_"))
    st, W.core, S = core.store, core, W.chk
    async with async_playwright() as p:
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        b = await (p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch())
        ctx = await held(await b.new_context(viewport={"width": 1500, "height": 900}))
        await ctx.grant_permissions(["clipboard-read", "clipboard-write"])
        W.pg = pg = await ctx.new_page()
        errors: list[str] = []
        dialogs: list[str] = []
        accept = [True]
        answers: list[str] = []
        pg.on("pageerror", lambda e: errors.append(str(e)))

        async def on_dialog(d):
            dialogs.append(d.message)
            await ((d.accept(answers.pop(0)) if d.type == "prompt" and answers else d.accept()) if accept[0] else d.dismiss())
        pg.on("dialog", lambda d: asyncio.ensure_future(on_dialog(d)))
        await pg.add_init_script("window.print = () => { top.__printed = document.body.innerText; }")
        await pg.goto(link)
        await pg.wait_for_timeout(1000)
        tabs = []
        for n in ("LONDON", "OSLO"):
            s = st.upsert_session({"name": n, "folder": "Shop", "host": "127.0.0.1", "port": 2222, "username": "opsuser", "auth": "password", "save_password": True}, PW)
            tabs.append(await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(core.tabs.open(dict(s), PW), core.tabs.loop)))
        await pg.wait_for_timeout(1500)
        A, B = tabs
        js = pg.evaluate
        await js(SPY)

        async def key(k, wait=120):
            await pg.keyboard.press(k)
            await pg.wait_for_timeout(wait)

        async def pic(name, **k):
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}{name}.png"), **k)

        async def term():
            await js(f"activate('{A.id}')")
            await pg.click(".tw.active .xterm")

        async def until(expr, secs=5.0):
            for _ in range(int(secs * 10)):
                if await js(expr):
                    return True
                await asyncio.sleep(0.1)
            return False

        async def letters(r, name, opener):
            """Open a menu, press the letter of each entry in turn, and see that exactly this entry ran."""
            await js("window.__spy = true")
            await opener()
            items = await js("window.__items()")
            keys = [i["key"] for i in items]
            S(r, f"{name}: each of {len(items)} entries has its own underlined letter", items and all(i["key"] and i["u"].lower() == i["key"] for i in items) and len(set(keys)) == len(keys), items)
            bad = []
            for it in items:
                if not await js("window.__open()"):
                    await opener()
                await js("window.__ran = null")
                await pg.keyboard.press(it["key"])
                ran = await js("window.__ran")
                if ran is None or it["label"].replace(f" ({it['u']})", "").strip() not in ran or await js("window.__open()"):
                    bad.append((it["label"], it["key"], ran))
            S(r, f"{name}: every letter runs its own entry", not bad, bad)
            S(r, f"{name}: the letter is part of the name", len(items) > 24 or not [i["label"] for i in items if i["label"].endswith(f" ({i['u']})")], [i["label"] for i in items])
            await js("window.__spy = false")
            return items

        async def s_menus(r):
            S(r, "the menu names show their letter", await js("[...document.querySelectorAll('#menubar [data-menu]')].every(b => b.querySelector('u'))"))
            direct = {}
            for name, k in (("file", "f"), ("edit", "e"), ("view", "v"), ("session", "s"), ("tools", "t"), ("help", "h")):
                await term()

                async def opener(k=k):
                    await key(f"Alt+{k}", 40)
                for it in await letters(r, f"Alt+{k.upper()}, {name}", opener):
                    if it["direct"]:
                        direct[it["label"]] = it["direct"]
                await opener()
                await pic(f"{k}_{name}")
                await key("Escape")
            r["direct"] = direct
        await W.step("Menus: an underlined letter on every entry", s_menus)

        async def s_context(r):
            async def ctxmenu(call):
                await js(call)
                await pg.wait_for_timeout(40)
            ev = "{clientX: 500, clientY: 200, shiftKey: true, stopPropagation() {}, preventDefault() {}}"
            await js("showPanel('sessions'); S.expanded.add('Shop'); renderSessions(); showPanel('agent')")
            for name, call in (("Session in the tree", f"sessionMenu({ev}, S.state.sessions.sessions[0] || {{ id: 'x', name: 'x', protocol: 'ssh' }})"), ("Folder", f"folderMenu({ev}, 'Shop')"), ("Tab", f"tabMenu({ev}, S.tabs.get(S.active))"),
                               ("Terminal", f"termMenu({ev}, S.tabs.get(S.active))"), ("Panel", f"panelMenu({ev}, 'agent')"), ("View button", f"viewMenu({ev})"),
                               ("Screenshots", f"shotMenu({ev})"), ("Chat export", "document.querySelector('#agent-export').click()")):
                await letters(r, name, lambda call=call: ctxmenu(call))
            await ctxmenu(f"tabMenu({ev}, S.tabs.get(S.active))")
            await pic("a_tab_menu")
            S(r, "the tab menu shows the direct shortcuts", {i["label"]: i["direct"] for i in await js("window.__items()")}.get("Reconnect") == "Ctrl+Shift+R")
            other = f"S.tabs.get('{A.id}' === S.active ? '{B.id}' : '{A.id}')"
            await ctxmenu(f"tabMenu({ev}, {other})")
            S(r, "the menu of another tab does not, because shortcuts act on the current tab", not any(i["direct"] for i in await js("window.__items()")))
            await key("Escape")
            S(r, "Esc closes it", not await js("window.__open()"))
        await W.step("Right-click menus: an underlined letter on every entry", s_context)

        async def s_shell(r):
            await term()
            before = W.lines(A.id)
            await key("Alt+t")
            await key("ArrowDown")
            await key("ArrowDown")
            S(r, "arrow keys move the bar", await js("[...document.querySelectorAll('#ctxmenu > div')].findIndex(x => x.classList.contains('hl'))") == 2)
            await key("End")
            await key("ArrowDown")
            S(r, "from the last entry to the first", await js("[...document.querySelectorAll('#ctxmenu > div')].findIndex(x => x.classList.contains('hl'))") == 0)
            await key("ArrowRight")
            S(r, "→ opens the next menu", await js("openMenuName") == "help")
            for c in "zq9":
                await key(c, 20)
            await key("Escape")
            await key("Alt", 100)
            await key("q")
            await key("Escape")
            await key("Escape")
            S(r, "letters typed for menus and key tips never reach the shell", W.lines(A.id) == before, W.lines(A.id)[-200:])
            await key("Alt", 100)
            on = await js("KeyTips.active()")
            await key("Alt", 100)
            S(r, "Alt shows the keys, Alt again hides them", on and not await js("KeyTips.active()"))
            await key("Alt", 100)
            await pg.keyboard.press("Control+f")
            S(r, "another shortcut still works while the keys are shown", not await js("KeyTips.active()"))
            await js("SearchUI.close && SearchUI.close()")
            await term()
            await pg.keyboard.type("echo STILL_$((4*4))\n")
            S(r, "typing works as before afterwards", await W.wait_text(A.id, "STILL_16"))
            await pg.keyboard.down("Alt")
            await pg.keyboard.press("Tab")
            await pg.keyboard.up("Alt")
            S(r, "Alt+Tab does not show them", not await js("KeyTips.active()"))
            await js("toggleShellKeys()")
            await term()
            await pg.keyboard.type("echo one two")
            await key("Alt+b", 60)
            await key("Alt+f", 60)
            S(r, "with 'Pass Ctrl and Alt keys to shell' Alt+F goes to the shell", not await js("window.__open()"))
            await key("Control+u")
            await js("toggleShellKeys()")
        await W.step("Menus and key tips never type into the terminal", s_shell)

        async def tips(r, area):
            """Every shown code, typed on the keyboard, presses exactly its own button. The press itself is caught, so nothing changes."""
            await js("""(() => { window.__hit = null; if (window.__catch) return; window.__catch = e => { if (!window.__on) return; e.preventDefault(); e.stopImmediatePropagation();
                window.__hit = e.target; }; window.addEventListener('click', window.__catch, true); window.addEventListener('focusin', e => { if (window.__on) window.__hit = e.target; }, true); })()""")
            data = await js("KeyTips.collect().map(t => ({code: t.code, name: KeyTips.nameOf(t.el).slice(0, 40), menu: !!t.run}))")
            codes = [d["code"] for d in data]
            S(r, f"{area}: {len(data)} buttons and fields, each with its own key", data and all(codes) and len(set(codes)) == len(codes) and not [1 for a in codes for z in codes if a != z and z.startswith(a)], codes)
            bad = []
            for d in data:
                if d["menu"]:
                    continue
                await js(f"document.activeElement?.blur?.(); window.__on = false; window.__want = KeyTips.collect().find(t => t.code === '{d['code']}')?.el; window.__hit = null; window.__on = true")
                await pg.keyboard.press("Alt")
                for c in d["code"]:
                    await pg.keyboard.press(c)
                ok = await js("(() => { window.__on = false; const w = window.__want, h = window.__hit; return !!w && !!h && (w === h || w.contains(h)) && !KeyTips.active(); })()")
                if not ok:
                    bad.append((d["code"], d["name"], await js("window.__hit?.id || window.__hit?.tagName || ''")))
            S(r, f"{area}: every key presses its own button", not bad, bad)

        async def s_tips(r):
            await js("setUiMode('full'); if (!L.hotbar) toggleBar('hotbar'); showPanel('agent')")
            await js("document.querySelectorAll('.toast').forEach(t => t.remove())")
            await pg.wait_for_timeout(500)
            await term()
            await key("Alt", 200)
            await pic("a_keytips")
            await key("q", 150)
            await pic("b_after_q")
            S(r, "after the first letter only the matching keys stay", await js("[...document.querySelectorAll('#keytips kbd')].every(k => k.dataset.code[0] === 'q')"))
            await key("Escape")
            await key("Escape")
            await tips(r, "Main window with all toolbars")
            for pn in ("tunnels", "snippets", "tools", "sftp", "kube", "pulse", "kb", "docs"):
                await js(f"showPanel('{pn}')")
                await pg.wait_for_timeout(300)
                miss = await js("""(() => { const have = new Set(KeyTips.collect().map(t => t.el)); return [...document.querySelectorAll('.dock .panel button, .dock .panel select, .dock .panel input')]
                    .filter(e => e.offsetParent && !e.disabled && e.getBoundingClientRect().bottom < innerHeight && !e.closest('label.icon,label.btn') && !have.has(e) && !e.closest('[hidden]') && document.elementFromPoint(...(r => [r.left + r.width / 2, r.top + r.height / 2])(e.getBoundingClientRect())) === e)
                    .map(e => e.id || e.title || e.textContent.trim()); })()""")
                S(r, f"panel {pn}: no visible button without a key", not miss, miss)
        await W.step("Alt: a key on every button and field", s_tips)

        async def s_dialogs(r):
            for name, call, page in (("Settings", "settingsDlg()", None), ("Session window", "editSession({})", None), ("Screenshots", "shoot('tab')", None), ("Export terminal output", "exportTerminals()", None),
                                     ("Export configuration", "exportDlg()", None), ("Import", "importDlg()", None), ("New MOP", "newMop()", None), ("Cheat sheet", "newCheatsheet()", None), ("Text workbench", "textWorkbench('b\\na')", None),
                                     ("Network tools", "networkDlg()", None), ("Vault", "identitiesDlg()", None), ("New tunnel", "editTunnel({})", None), ("Regex tester", "regexDlg()", None), ("JWT decoder", "jwtDlg()", None)):
                await js(call)
                await pg.wait_for_selector(".overlay")
                await pg.wait_for_timeout(350)
                await tips(r, name)
                if name in ("Settings", "Export terminal output", "Session window"):
                    await key("Alt", 150)
                    await pic("_" + name.lower().replace(" ", "-"))
                    await key("Escape")
                    S(r, f"{name}: Esc hides the keys, the dialog stays open", await pg.locator(".overlay").count() == 1)
                await W.close_modal()
        await W.step("Alt in dialogs: a key on every option", s_dialogs)

        async def s_hover(r):
            await js("setUiMode('full'); document.querySelectorAll('.toast').forEach(t => t.remove())")
            await pg.wait_for_timeout(300)
            sel = "#toolbar button, #toolbar select, #typebar button, #typebar select, #hotbar button, #hotbar select, #cmdbar button, #cmdbar select, #buttonbar button, #dock-left button, #dock-right button, #session-strip button"
            n = await js("sel => { window.__h = [...document.querySelectorAll(sel)].filter(e => KeyTips.codeOf(e) || e.closest('#menubar')); return window.__h.length; }", sel)
            bad, seen = [], 0
            for i in range(n):
                box = await js(f"(() => {{ window.__h[{i}].scrollIntoView({{ block: 'nearest', inline: 'nearest' }}); const r = window.__h[{i}].getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }})()")
                await pg.mouse.move(*box)
                await pg.wait_for_timeout(90 if i else 550)
                tip = await js("(() => { const t = document.querySelector('#tip'); return t.hidden ? null : {text: t.querySelector('.tip-t').textContent, keys: [...t.querySelectorAll('kbd')].map(k => k.textContent)}; })()")
                if not tip:
                    await pg.wait_for_timeout(500)
                    tip = await js("(() => { const t = document.querySelector('#tip'); return t.hidden ? null : {text: t.querySelector('.tip-t').textContent, keys: [...t.querySelectorAll('kbd')].map(k => k.textContent)}; })()")
                if tip and tip["text"] and tip["keys"]:
                    seen += 1
                else:
                    bad.append((await js(f"window.__h[{i}].id || window.__h[{i}].textContent.trim()"), tip))
            S(r, f"hovering shows the name and the keys for each of {n} buttons", n > 60 and not bad, bad)
            await pg.mouse.move(700, 600)
            await pg.wait_for_timeout(500)
            S(r, "the tooltip goes away", await js("document.querySelector('#tip').hidden"))
            for s, want in (("#btn-settings", "Ctrl+,"), ("#hb-recon", "Ctrl+Shift+R"), ("[data-panel=kube]", "Ctrl+Shift+4"), ("#hb-save", "Ctrl+S"), ("#btn-palette", "Ctrl+Shift+P"), ("#menubar [data-menu=file]", "Alt+F")):
                await pg.mouse.move(700, 600)
                await pg.hover(s)
                await pg.wait_for_timeout(650)
                k = await js("[...document.querySelectorAll('#tip kbd')].map(k => k.textContent)")
                S(r, f"{s}: {want}", k and k[0] == want, k)
            await pg.mouse.move(700, 600)
            await pg.hover("#hb-recon")
            await pg.wait_for_timeout(650)
            await pic("a_tooltip", clip={"x": 0, "y": 0, "width": 1000, "height": 330})
            S(r, "no second tooltip from the browser, and the title is back afterwards", not await js("document.querySelector('#hb-recon').title") and (await pg.mouse.move(700, 600) or True) and await js("document.querySelector('#hb-recon').title.startsWith('Reconnect')"))
        await W.step("Hovering: name and keys of every button", s_hover)

        async def s_direct(r):
            await js("resetLayout()")
            await term()
            for n, pn in enumerate(("sessions", "tunnels", "snippets", "kube", "pulse", "kb", "docs", "sftp"), 1):
                a = await js(f"panelVisible('{pn}')")
                await key(f"Control+Shift+{n}")
                z = await js(f"panelVisible('{pn}')")
                await key(f"Control+Shift+{n}")
                S(r, f"Ctrl+Shift+{n}: {pn}", a != z and await js(f"panelVisible('{pn}')") == a, (a, z))
            await js("resetLayout()")
            await term()
            c0 = A.connection_id
            accept[0] = False
            await key("Control+Shift+R", 500)
            S(r, "Ctrl+Shift+R asks before it ends a live connection", dialogs and "Reconnect" in dialogs[-1] and A.connection_id == c0, dialogs[-1:])
            accept[0] = True
            await key("Control+Shift+R", 300)
            for _ in range(60):
                if A.connection_id != c0 and A.status == "connected":
                    break
                await asyncio.sleep(0.1)
            S(r, "... and reconnects", A.connection_id != c0 and A.status == "connected")
            await pg.wait_for_timeout(500)
            await term()
            await key("Control+Shift+F9", 500)
            rec = A.info().get("recording")
            await pg.keyboard.type("echo MACRO\n")
            await key("Control+Shift+F9", 700)
            S(r, "Ctrl+Shift+F9 starts and stops a macro", rec and not A.info().get("recording"), dialogs[-1:])
            await js("SHOTS.length = 0")
            await key("Control+Shift+F10", 100)
            S(r, "Ctrl+Shift+F10: screenshots of all tabs", await until("document.querySelectorAll('.shots figure').length === 2", 8), await js("SHOTS.length"))
            await js("SHOTS.length = 0")
            await W.close_modal()
            await key("Control+Shift+p", 300)
            await pg.fill("#qc-target", "reconnect")
            await pg.fill("#qc-target", "screenshot")
            k = await js("[...document.querySelectorAll('#pal-l .pi kbd')].map(k => k.textContent)")
            S(r, "the command palette shows the keys", {"Ctrl+Shift+J", "Ctrl+Shift+F10", "Ctrl+Shift+F11"} <= set(k), k)
            await pic("a_palette")
            await key("Escape")
            S(r, "Esc closes the palette", await pg.locator(".overlay").count() == 0)
            await W.close_modal()
            await key("Control+/", 300)
            g = await pg.inner_text(".key-guide")
            S(r, "the keyboard guide explains Alt and lists the new keys", all(x in g for x in ("Show a key on every button", "Ctrl+Shift+R", "Ctrl+Shift+T", "Ctrl+Shift+1", "Shift+F10", "Alt+Enter")), g[:300])
            await W.close_modal()
        await W.step("New direct shortcuts", s_direct)

        async def term_of(t):
            await js(f"activate('{t.id}')")
            await pg.click(".tw.active .xterm")

        async def s_tree(r):
            await js("resetLayout(); setUiMode('minimal')")
            for n, f in (("Paris", "Shop"), ("Berlin", "Shop/Edge"), ("Alone", "")):
                st.upsert_session({"name": n, "folder": f, "host": "127.0.0.1", "port": 2222, "username": "opsuser", "auth": "password", "save_password": True, "notes": "keep me"}, PW)
            await js("S.expanded.clear(); document.querySelector('#sess-tree').focus()")
            await key("F5", 500)
            cur = "(() => { const x = document.querySelector('#sess-tree .kcur'); return x ? (x.querySelector('.nm,b')?.textContent || '') : ''; })()"
            S(r, "F5 refreshes the list", await js("document.querySelectorAll('#sess-tree .item, #sess-tree .folder').length") >= 2)
            await key("Home")
            S(r, "Home: the first entry", await js(cur) == "Shop", await js(cur))
            await key("ArrowRight")
            S(r, "→ opens a folder", await js("S.expanded.has('Shop')"))
            await key("ArrowRight")
            S(r, "→ again goes into it", await js(cur) == "Edge", await js(cur))
            await key("Enter")
            await key("ArrowDown")
            S(r, "Enter opens a folder, ↓ goes on", await js(cur) == "Berlin", await js(cur))
            await key("ArrowLeft")
            S(r, "← goes to the folder", await js(cur) == "Edge", await js(cur))
            await key("ArrowLeft")
            S(r, "← closes it", not await js("S.expanded.has('Shop/Edge')"))
            await key("End")
            S(r, "End: the last entry", await js(cur) == "Alone", await js(cur))
            await pg.keyboard.type("par")
            S(r, "typing a name goes to it", await js(cur) == "Paris", await js(cur))
            await pic("a_tree")
            answers.append("Paris-2")
            await key("F2", 600)
            s = st.find_session("Paris-2")
            S(r, "F2 renames a session and keeps the rest", s and s["notes"] == "keep me" and st.session_password(s["id"]) == PW and not st.find_session("Paris"), s)
            S(r, "the renamed session stays chosen", await js(cur) == "Paris-2", await js(cur))
            await key("Alt+Enter", 500)
            S(r, "Alt+Enter: its settings", await pg.locator(".pcfg").count() == 1 and await pg.input_value("#f-name") == "Paris-2")
            await key("Escape")
            S(r, "Esc closes, and the focus is back in the list", await js("document.activeElement.id") == "sess-tree", await js("document.activeElement.id"))
            await key("Shift+F10", 200)
            S(r, "Shift+F10: its right-click menu", "Rename…" in [i["label"] for i in await js("window.__items()")] and await js("window.__open()"))
            await key("Escape")
            await key("ContextMenu", 200)
            S(r, "the menu key does the same", await js("window.__open()"))
            await key("Escape")
            accept[0] = False
            await key("Delete", 400)
            S(r, "Del asks first", "Paris-2" in dialogs[-1] and st.find_session("Paris-2"), dialogs[-1])
            accept[0] = True
            await key("Delete", 600)
            S(r, "... and deletes", not st.find_session("Paris-2"))
            await key("Home")
            answers.append("Shops")
            await key("F2", 700)
            S(r, "F2 renames a folder, with everything in it", {x["folder"] for x in st.sessions} == {"Shops", "Shops/Edge", ""}, [x["folder"] for x in st.sessions])
            await pg.focus("#sess-filter")
            await pg.fill("#sess-filter", "alone")
            await key("ArrowDown")
            S(r, "↓ goes from the filter to the first session", await js(cur) == "Alone", await js(cur))
            n = len(core.tabs.tabs)
            await key("Enter", 300)
            for _ in range(80):
                if len(core.tabs.tabs) == n + 1 and all(t.status == "connected" for t in core.tabs.tabs.values()):
                    break
                await asyncio.sleep(0.1)
            S(r, "Enter connects", len(core.tabs.tabs) == n + 1)
            await pg.focus("#sess-filter")
            await key("Escape")
            S(r, "Esc empties the filter", await pg.input_value("#sess-filter") == "")
            await key("Escape")
            S(r, "Esc again goes to the terminal", await js("!!document.activeElement.closest('.xterm')"))
        await W.step("Session list with the standard keys", s_tree)

        async def s_files(r):
            import subprocess
            loc = Path(tempfile.mkdtemp(prefix="dt_keyfiles_"))
            for n in ("alpha.txt", "beta.txt", "gamma.txt"):
                (loc / n).write_text(n)
            (loc / "sub").mkdir()
            subprocess.run(["rm", "-rf", "/home/opsuser/keys"], check=True)
            subprocess.run(["sudo", "-u", "opsuser", "mkdir", "-p", "/home/opsuser/keys"], check=True)
            rem = Path("/home/opsuser/keys")
            t = next(iter(core.tabs.tabs.values()))
            await js(f"activate('{t.id}')")
            await key("Control+Shift+8", 600)
            S(r, "Ctrl+Shift+8 opens Transfer", await js("panelVisible('sftp')"))
            await js(f"S.sftp.tab = '{t.id}'; S.sftp.path = '/home/opsuser/keys'; renderSftp(); renderLocal({json.dumps(str(loc))})")
            await pg.wait_for_selector("#lc-list >> text=gamma.txt")
            await pg.focus("#xf-local")
            sel = "[...S.xsel.local].sort().join()"
            await key("Home")
            await key("ArrowDown")
            S(r, "arrow keys choose a file", await js(sel) == "alpha.txt", await js(sel))
            await key("Shift+ArrowDown")
            S(r, "Shift+↓ chooses more", await js(sel) == "alpha.txt,beta.txt", await js(sel))
            await key("Control+c")
            await pg.focus("#xf-remote")
            await key("Control+v", 200)
            for _ in range(60):
                if (rem / "beta.txt").exists():
                    break
                await asyncio.sleep(0.1)
            await pg.wait_for_selector("#sftp-list >> text=beta.txt")
            S(r, "Ctrl+C here and Ctrl+V on the server side upload both files", (rem / "alpha.txt").read_text() == "alpha.txt" and (rem / "beta.txt").exists())
            await pic("a_files")
            await pg.focus("#xf-remote")
            await pg.keyboard.type("b")
            answers.append("delta.txt")
            await key("F2", 900)
            S(r, "typing a letter chooses, F2 renames on the server", (rem / "delta.txt").read_text() == "beta.txt" and not (rem / "beta.txt").exists())
            await pg.focus("#xf-remote")
            await pg.keyboard.type("d")
            await key("Control+c")
            await pg.focus("#xf-local")
            await key("Control+v", 1500)
            S(r, "... and back to this PC", (loc / "delta.txt").exists())
            (loc / "new.txt").write_text("x")
            await pg.focus("#xf-local")
            await key("F5", 600)
            S(r, "F5 refreshes the list", await pg.locator("#lc-list >> text=new.txt").count() == 1)
            S(r, "... and copies nothing", not (rem / "new.txt").exists())
            await pg.focus("#xf-remote")
            await key("Control+a")
            accept[0] = False
            await key("Delete", 400)
            S(r, "Del on several files asks once and names them", "2 files" in dialogs[-1] and "alpha.txt" in dialogs[-1] and len(list(rem.iterdir())) == 2, dialogs[-1])
            accept[0] = True
            await key("Delete", 1500)
            S(r, "... and deletes them", not list(rem.iterdir()), list(rem.iterdir()))
            answers.append("made")
            await pg.focus("#xf-remote")
            await key("Control+Shift+N", 900)
            S(r, "Ctrl+Shift+N: new folder", (rem / "made").is_dir())
            await pg.focus("#xf-remote")
            await key("Home")
            await key("Enter", 900)
            S(r, "Enter opens a folder", await js("S.sftp.path") == "/home/opsuser/keys/made", await js("S.sftp.path"))
            await pg.focus("#xf-remote")
            await key("Alt+ArrowUp", 900)
            S(r, "Alt+↑ goes up", await js("S.sftp.path") == "/home/opsuser/keys", await js("S.sftp.path"))
            await key("Control+Shift+8")
            subprocess.run(["rm", "-rf", "/home/opsuser/keys"], check=True)
        await W.step("File lists with the keys of Windows Explorer", s_files)

        async def s_dlgkeys(r):
            await term()
            await key("Control+,", 400)
            page = "document.querySelector('.modal .mtab.active').dataset.mt"
            a = await js(page)
            await key("Control+Tab")
            z = await js(page)
            await key("Control+Shift+Tab")
            S(r, "Ctrl+Tab and Ctrl+Shift+Tab change the page", a != z and await js(page) == a, (a, z))
            tab0 = await js("S.active")
            await key("Control+PageDown")
            S(r, "Ctrl+PgDn too, and the terminal tab stays", await js(page) == z and await js("S.active") == tab0)
            out_ = False
            for _ in range(60):
                await pg.keyboard.press("Tab")
                out_ = out_ or not await js("document.querySelector('.overlay').contains(document.activeElement)")
            S(r, "Tab stays inside the dialog", not out_)
            await js("document.activeElement.blur()")
            await key("Escape", 200)
            S(r, "Esc closes it, also when nothing has the focus", await pg.locator(".overlay").count() == 0)
            S(r, "the focus is back in the terminal", await js("!!document.activeElement.closest('.xterm')"), await js("document.activeElement.className"))
            await js("editSnippet({})")
            await pg.fill("#sn-name", "By Enter")
            await pg.fill("#sn-cmd", "uptime")
            await pg.press("#sn-cmd", "Enter")
            S(r, "Enter in a text box of several lines makes a new line", await pg.input_value("#sn-cmd") == "uptime\n")
            await pg.press("#sn-name", "Enter")
            await pg.wait_for_timeout(500)
            S(r, "Enter in a field presses the main button", await pg.locator(".overlay").count() == 0 and "By Enter" in json.dumps(st.snippets), st.snippets[-1:])
            await js("editSession({}, {cat: 'tunnels'})")
            await pg.fill("#f-tsp", "18099")
            await pg.fill("#f-tdst", "web:80")
            await pg.press("#f-tdst", "Enter")
            S(r, "in the list of forwards Enter adds the forward", "18099" in await pg.inner_text("#f-tl") and await pg.locator(".overlay").count() == 1)
            await W.close_modal()
        await W.step("Dialogs with the standard keys", s_dlgkeys)

        async def s_fkeys(r):
            await js("resetLayout(); showPanel('agent')")
            await term()
            where = "(() => { const a = document.activeElement; return a.closest('.xterm') ? 'terminal' : a.id; })()"
            seen = []
            for _ in range(5):
                await key("F6", 60)
                seen.append(await js(where))
            S(r, "F6 goes through the parts of the window", {"terminal", "sess-tree", "agent-input", "cmd-input"} <= set(seen), seen)
            await term()
            await pg.wait_for_timeout(300)
            await key("F6")
            await key("Shift+F6")
            S(r, "Shift+F6 goes back", await js(where) == "terminal", await js(where))
            a = await js("S.active")
            await key("Control+F6")
            b_ = await js("S.active")
            await key("Control+Shift+F6")
            S(r, "Ctrl+F6 and Ctrl+Shift+F6: next and previous tab", a != b_ and await js("S.active") == a)
            await term()
            await key("F10")
            on = await js("KeyTips.active()")
            await key("F10")
            S(r, "F10 is the same as Alt", on and not await js("KeyTips.active()"))
            await js("clipWrite('echo MUST_NOT_BE_PASTED')")
            await key("Shift+F10", 300)
            S(r, "Shift+F10 opens the menu of the terminal", await js("window.__open()") and "Paste" in [i["label"] for i in await js("window.__items()")])
            await key("Escape")
            await key("ContextMenu", 800)
            S(r, "the menu key too, and it pastes nothing", await js("window.__open()") and "MUST_NOT" not in W.lines(A.id) + "".join(W.lines(x) for x in core.tabs.tabs))
            await key("Escape")
            await key("F11", 600)
            fs = await js("!!document.fullscreenElement")
            await key("F11", 600)
            S(r, "F11: full screen on and off", fs and not await js("!!document.fullscreenElement"))
            t = core.tabs.tabs[await js("S.active")]
            await term_of(t)
            await pg.keyboard.type("for i in $(seq 1 200); do echo ROW $i; done\n")
            await W.wait_text(t.id, "ROW 200")
            await pg.wait_for_timeout(600)
            y = f"S.tabs.get('{t.id}').term.buffer.active.viewportY"
            bottom = await js(y)
            await key("Control+Shift+Home")
            top = await js(y)
            await key("Control+Shift+ArrowDown")
            one = await js(y)
            await key("Shift+PageDown")
            pg_ = await js(y)
            await key("Control+Shift+End")
            S(r, "Ctrl+Shift+Home, End, ↓ and Shift+PgDn scroll", (top, one) == (0, 1) and pg_ > 5 and await js(y) == bottom, (bottom, top, one, pg_))
            await pg.keyboard.type("printf '\\033[?1049h'; cat -v\n")
            await pg.wait_for_timeout(400)
            for k in ("F10", "F6", "F11"):
                await key(k, 60)
            alt = not await js("KeyTips.active()") and not await js("!!document.fullscreenElement")
            await pg.keyboard.press("Enter")
            await pg.wait_for_timeout(300)
            got = W.lines(t.id)
            S(r, "a full-screen program gets F6, F10 and F11 itself", alt and all(x in got for x in ("^[[21~", "^[[17~", "^[[23~")), got[-200:])
            await key("Control+c")
            await pg.keyboard.type("printf '\\033[?1049l'\n")
            await pg.wait_for_timeout(300)
            # reload is off
            await js("window.__same = 1; document.querySelector('#cmd-input').focus()")
            for k in ("F5", "Control+r", "Control+F5"):
                await key(k, 300)
            S(r, "F5 and Ctrl+R never reload the window under the terminals", await js("window.__same") == 1)
        await W.step("F5, F6, F10, F11, Shift+F10, menu key, scrolling", s_fkeys)

        async def s_file(r):
            t = core.tabs.tabs[await js("S.active")]
            await term_of(t)
            await js("S.tabs.get(S.active).term.clearSelection(); window.__printed = ''")
            await key("Control+p", 500)
            pr = await js("window.__printed")
            S(r, "Ctrl+P prints the output of this tab", "ROW 1\n" in pr and "ROW 200" in pr and t.title in pr, pr[:200])
            await js("(() => { const t = S.tabs.get(S.active).term, b = t.buffer.active; let y = 0; while (y < b.length && !b.getLine(y).translateToString(true).startsWith('ROW 1')) y++; t.select(0, y, 5); window.__printed = ''; })()")
            await key("Control+p", 500)
            S(r, "... or only the selection", 0 < len(await js("window.__printed.split('\\n').slice(1).join('')")) < 20, await js("window.__printed"))
            await key("Control+Shift+S", 400)
            S(r, "Ctrl+Shift+S: save as, with type and place", await pg.locator("#xt-list").count() == 1)
            await key("Escape")
            t = list(core.tabs.tabs.values())[-1]
            n, title = len(core.tabs.tabs), t.title
            await term_of(t)
            await key("Control+w", 700)
            S(r, "Ctrl+W closes", len(core.tabs.tabs) == n - 1)
            await key("Control+Shift+T", 400)
            for _ in range(80):
                if len(core.tabs.tabs) == n and all(x.status == "connected" for x in core.tabs.tabs.values()):
                    break
                await asyncio.sleep(0.1)
            S(r, "Ctrl+Shift+T opens the closed tab again", title in [x.title for x in core.tabs.tabs.values()] and len(core.tabs.tabs) == n, [x.title for x in core.tabs.tabs.values()])
            await js("showPanel('sessions'); document.querySelector('#btn-new-session').focus()")
            await key("Alt+Enter", 500)
            S(r, "Alt+Enter: the settings of the current session", await pg.locator(".pcfg").count() == 1)
            await key("Escape")
            core.tabs.closed.clear()
            await term_of(next(iter(core.tabs.tabs.values())))
            await key("Control+Shift+T", 400)
            S(r, "nothing to reopen is explained", await js("[...document.querySelectorAll('.toast')].some(t => t.innerText.includes('No closed tab'))"))
        await W.step("Print, save as, close and reopen", s_file)

        async def s_themes(r):
            low = []
            lum = """(() => { const L = c => { const m = c.match(/[\\d.]+/g).map(Number).slice(0, 3).map(v => (v /= 255) <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4); return .2126 * m[0] + .7152 * m[1] + .0722 * m[2]; };
              const R = (a, b) => { const x = L(a), y = L(b); return (Math.max(x, y) + .05) / (Math.min(x, y) + .05); };
              const hl = document.querySelector('#ctxmenu > .hl'), k = getComputedStyle(document.querySelector('#tip kbd') || document.querySelector('#tip').appendChild(document.createElement('kbd'))), h = getComputedStyle(hl);
              return [R(k.color, k.backgroundColor), R(h.color, h.backgroundColor)]; })()"""
            for th in await js("Object.keys(APP_THEMES)"):
                await js(f"setTheme('{th}')")
                await pg.wait_for_timeout(250)
                await key("Alt+t", 100)
                if not await js("window.__open()"):
                    low.append((th, "the menu did not open"))
                    continue
                c = await js(lum)
                await key("Escape")
                if min(c) < 3:
                    low.append((th, [round(x, 1) for x in c]))
            S(r, "keys and the marked entry are readable in all 23 themes", not low, low)
            await js("setTheme('windows-light')")
            await pg.wait_for_timeout(300)
            await key("Alt+f", 150)
            await pic("a_light")
            await key("Escape")
            await js("setTheme('dvsynq')")
        await W.step("Keys are readable in every theme", s_themes)

        async def s_all(r):
            import shortcut_check
            for (mode, name), (n, diff) in zip((("minimal", "slim view"), ("full", "all toolbars")), await asyncio.gather(*(shortcut_check.check(b, m, PW) for m in ("minimal", "full")))):
                S(r, f"{name}: {n} of 179 key combinations do something, each as recorded", n > 130 and not diff, diff)
        await W.step("Every shortcut does what it did before", s_all)

        async def s_hidden_menus(r):
            await js("setUiMode('minimal')")
            await pg.click(".tw.active .xterm")
            for k, want in (("a", "Explain"), ("w", "Next tab")):
                await key(f"Alt+{k}", 200)
                txt = await pg.inner_text("#ctxmenu")
                S(r, f"Alt+{k.upper()} opens its menu although it has no button", await js("window.__open()") and want in txt, txt[:200])
                await pic(f"a_alt_{k}")
                await key("Escape")
            await key("Alt+w", 200)
            S(r, "Alt+W also lists the open tabs", (lambda txt: all(t.title in txt for t in core.tabs.tabs.values()))(await pg.inner_text("#ctxmenu")))
            await key("Escape")
            sent = [t.bytes_out for t in core.tabs.tabs.values()]
            await js("post('/api/settings', { ai: { enabled: false } }).then(s => { S.settings = s; applySettings(); })")
            await pg.wait_for_timeout(300)
            await key("Alt+a", 200)
            S(r, "with AI off there is no Brain menu", not await js("window.__open()"))
            await key("Alt+w", 200)
            S(r, "... and the other one still works", await js("window.__open()"))
            await key("Escape")
            await js("post('/api/settings', { ai: { enabled: true } }).then(s => { S.settings = s; applySettings(); })")
            S(r, "the menus write nothing in the terminal", sum(t.bytes_out for t in core.tabs.tabs.values()) - sum(sent) <= 8)
        await W.step("Alt+A and Alt+W open their menus", s_hidden_menus)
        await b.close()
    stop()
    for s in W.steps:
        s.pop("direct", None)
    c = {k: sum(s["status"] == k for s in W.steps) for k in ("PASS", "FAIL", "SKIP")}
    (out / "ui_results.json").write_text(json.dumps({"product": "DVSynq AI", "version": __version__, "started": started, "finished": time.strftime("%Y-%m-%d %H:%M:%S"),
                                                     "steps": W.steps, "page_errors": errors, "counts": c}, indent=1, default=str))
    print(f"KEYS SWEEP: {c}  page errors: {len(errors)}")
    print(*errors, sep="\n")
    return 1 if c["FAIL"] or errors else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="keys_out")
    raise SystemExit(asyncio.run(run(Path(ap.parse_args().out).resolve())))
