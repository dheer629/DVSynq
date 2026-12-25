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

from ui_sweep import PW, Sweep  # noqa: E402
from dvsynq import __version__  # noqa: E402
from dvsynq.__main__ import _free_port, start_server  # noqa: E402

# Menus are read from the running app. A spy replaces what each entry does, so that pressing its letter shows which entry ran.
SPY = """(() => {
  const real = menu; window.__ran = null; window.__spy = false;
  menu = (e, items, keys) => real(e, window.__spy ? items.map(i => i === '-' ? i : [i[0], () => { window.__ran = i[0]; }]) : items, keys);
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
        ctx = await b.new_context(viewport={"width": 1500, "height": 900})
        await ctx.grant_permissions(["clipboard-read", "clipboard-write"])
        W.pg = pg = await ctx.new_page()
        errors: list[str] = []
        dialogs: list[str] = []
        accept = [True]
        pg.on("pageerror", lambda e: errors.append(str(e)))

        async def on_dialog(d):
            dialogs.append(d.message)
            await (d.accept() if accept[0] else d.dismiss())
        pg.on("dialog", lambda d: asyncio.ensure_future(on_dialog(d)))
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
            for name, k in (("file", "f"), ("edit", "e"), ("view", "v"), ("session", "s"), ("tools", "t"), ("ai", "a"), ("window", "w"), ("help", "h")):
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
            for name, call in (("Session in the tree", f"sessionMenu({ev}, S.state.sessions.sessions[0])"), ("Folder", f"folderMenu({ev}, 'Shop')"), ("Tab", f"tabMenu({ev}, S.tabs.get(S.active))"),
                               ("Terminal", f"termMenu({ev}, S.tabs.get(S.active))"), ("Panel", f"panelMenu({ev}, 'agent')"), ("View button", f"viewMenu({ev})"), ("Theme", f"themeMenu({ev})"),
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
            S(r, "→ opens the next menu", await js("openMenuName") == "ai")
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
                box = await js(f"(() => {{ const r = window.__h[{i}].getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }})()")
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
            for n, pn in enumerate(("sessions", "tunnels", "snippets", "kube", "pulse", "kb", "docs"), 1):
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
            await key("Control+F9", 500)
            rec = A.info().get("recording")
            await pg.keyboard.type("echo MACRO\n")
            await key("Control+F9", 700)
            S(r, "Ctrl+F9 starts and stops a macro", rec and not A.info().get("recording"), dialogs[-1:])
            await js("SHOTS.length = 0")
            await key("Control+F10", 100)
            S(r, "Ctrl+F10: screenshots of all tabs", await until("document.querySelectorAll('.shots figure').length === 2", 8), await js("SHOTS.length"))
            await js("SHOTS.length = 0")
            await W.close_modal()
            await key("Control+F12", 400)
            S(r, "Ctrl+F12: export output of terminals", await pg.locator("#xt-list").count() == 1)
            await W.close_modal()
            await key("Control+Shift+p", 300)
            await pg.fill("#pal-q", "reconnect")
            await pg.fill("#pal-q", "screenshot")
            k = await js("[...document.querySelectorAll('.palette .pi kbd')].map(k => k.textContent)")
            S(r, "the command palette shows the keys", {"Ctrl+Shift+J", "Ctrl+F10", "Ctrl+F11"} <= set(k), k)
            await pic("a_palette")
            await key("Escape")
            S(r, "Esc closes the palette", await pg.locator(".overlay").count() == 0)
            await W.close_modal()
            await key("Control+/", 300)
            g = await pg.inner_text(".key-guide")
            S(r, "the keyboard guide explains Alt and lists the new keys", all(x in g for x in ("Show a key on every button", "Ctrl+Shift+R", "Ctrl+F12", "Ctrl+Shift+1")), g[:300])
            await W.close_modal()
        await W.step("New direct shortcuts", s_direct)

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
            S(r, "keys and the marked entry are readable in all 12 themes", not low, low)
            await js("setTheme('windows-light')")
            await pg.wait_for_timeout(300)
            await key("Alt+f", 150)
            await pic("a_light")
            await key("Escape")
            await js("setTheme('dvsynq')")
        await W.step("Keys are readable in every theme", s_themes)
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
