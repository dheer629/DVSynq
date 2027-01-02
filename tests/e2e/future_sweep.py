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
from hold import held  # noqa: E402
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
        ctx = await held(await b.new_context(viewport={"width": 1600, "height": 940}))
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
            S(r, "after installation: the info line without glow", not await js("document.documentElement.classList.contains('future')") and await pg.locator(".tw.active .hud").is_visible())
            S(r, "the line says Online and the session", await hud("state") == "Online" and await hud("name") == "LONDON", await hud("name"))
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
            await js("setFuture(true)")                      # the glow is off unless you want it: here it must not hide anything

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
            await js("runAction('futuristic'); 0")
            await pg.wait_for_timeout(600)
            S(r, "Futuristic look in the box turns the glow off, the info line stays", not await is_on() and await pg.locator(".tw.active .hud").is_visible())
            await pg.click("#menubar [data-menu=view]")
            await pg.locator("#ctxmenu > div").filter(has_text="Info line").click()
            await pg.wait_for_timeout(600)
            S(r, "View > Info line turns the line off: more lines", not await pg.locator(".tw.active .hud").is_visible() and await js("S.tabs.get(S.active).term.rows") > rows and st.settings["info_line"] is False)
            await pic("a_plain")
            await pg.reload()
            await pg.wait_for_selector(".tw.active .xterm")
            await pg.wait_for_timeout(800)
            S(r, "it stays off after a restart of the window", not await is_on() and not await pg.locator(".tw.active .hud").is_visible() and st.settings["futuristic"] is False)
            await js("settingsDlg()")
            await pg.check("#s-future")
            await pg.check("#s-info")
            await pg.click(".mf .btn.primary")
            await pg.wait_for_timeout(600)
            S(r, "Settings > General turns it on", await is_on() and st.settings["futuristic"] is True and st.settings["info_line"] is True and await pg.locator(".tw.active .hud").is_visible())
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
                S(r, f"{th}: the look uses the colours of the theme", await is_on() and await js("getComputedStyle(document.querySelector('.tw.active .hud-led')).backgroundColor === (() => { const e = document.createElement('i'); e.style.color = 'var(--ok)'; document.body.append(e); const c = getComputedStyle(e).color; e.remove(); return c; })()"))
            await js("setTheme('high-contrast', 'auto')")
            await pg.wait_for_timeout(400)
            S(r, "high contrast always gets the plain look, with the info line", not await is_on() and await pg.locator(".tw.active .hud").is_visible())
            await js("setTheme('dvsynq', 'auto')")
            await pg.wait_for_timeout(400)
        await W.step("Futuristic look: on, off, themes and high contrast", s_switch)

        # ------------------------------------------------------------ the info line (1.3)
        async def item(k):
            return await js(f"(e => !e || e.hidden || !e.offsetParent ? '' : e.textContent)(document.querySelector('.tw.active .hud [data-i={k}]'))")

        async def type_(text, wait=0.9):
            await term()
            await pg.keyboard.type(text + "\n")
            await pg.wait_for_timeout(int(wait * 1000) + 1100)

        async def s_prompts(r):
            want = {
                "opsuser@web-gw-1:~$ ": ("opsuser", "web-gw-1", "~", "", False), "root@web-gw-1:/var/log# ": ("root", "web-gw-1", "/var/log", "", True),
                "[opsuser@db-1 releases]$ ": ("opsuser", "db-1", "releases", "", False), "[root@db-1 ~]# ": ("root", "db-1", "~", "", True),
                "opsuser@lon-web-01:~/shop (main)$ ": ("opsuser", "lon-web-01", "~/shop", "main", False), "[opsuser@db-1 shop (feature/cart *)]$ ": ("opsuser", "db-1", "shop", "feature/cart", False),
                "(venv) opsuser@web-gw-1:/srv/app$ ": ("opsuser", "web-gw-1", "/srv/app", "", False), "➜  shop git:(main) ": ("", "", "shop", "main", False),
                "$ ": ("", "", "", "", False), "# ": ("", "", "", "", True), "shopdb=# ": ("", "", "", "", False), "shopdb=> ": ("", "", "", "", False),
                "PS C:\\Users\\ops> ": ("", "", "C:\\Users\\ops", "", False), "sh-5.1# ": ("", "", "", "", True), "lon-sw-1# ": ("", "", "", "", True),
                "➜  shop git:(feature/cart) ✗ ": ("", "", "shop", "feature/cart", False), "➜  ~ ": ("", "", "~", "", False), "┌──(opsuser㉿web-gw-1)-[~/shop] └─$ ": ("opsuser", "web-gw-1", "~/shop", "", False),
                "┌──(root㉿web-gw-1)-[/etc] └─# ": ("root", "web-gw-1", "/etc", "", True), " opsuser@web-gw-1 \ue0b0 ~/shop \ue0b0 \ue0a0 main \ue0b0 ": ("opsuser", "web-gw-1", "~/shop", "main", False),
                "web-gw-1 :: ~/shop ‹main*› » ": ("", "", "~/shop", "main", False), "[13:19:39] opsuser@web-gw-1:~/shop (main ✗) $ ": ("opsuser", "web-gw-1", "~/shop", "main", False),
            }
            bad = []
            for head, w in want.items():
                p = await js("h => readPrompt(h)", head)
                got = (p.get("user") or "", p.get("host") or "", p.get("dir") or "", p.get("git") or "", bool(p["root"]))
                if got != w:
                    bad.append((head, got, w))
            S(r, f"user, host, folder, branch and root are read right from {len(want)} kinds of prompts", not bad, bad)
            lines = {"➜  shop git:(main) ✗ ls -la": "ls -la", "➜  shop git:(main) kubectl get pods": "kubectl get pods", "➜  ~ ls": "ls", "└─$ nmap -h": "nmap -h", "╰─$ make": "make", "~/shop (main) $ git diff": "git diff", " a@b \ue0b0 ~ \ue0b0 top": "top",
                     "vm :: ~/shop » df -h": "df -h", "opsuser@web-gw-1:~$ echo a » b": "echo a » b", "[opsuser@db-1 shop]$ x=1; echo $x # y": "x=1; echo $x # y"}
            got = {k: await js("l => splitPrompt(l)?.cmd", k) for k in lines}
            S(r, "the command after a prompt is read right", got == lines, {k: v for k, v in got.items() if v != lines[k]})
            text = ["95% of the disk is full", "Price: 5 $ each", "a » b", "total 48", "50% done", "-> Running in 3f2a", "└── index.js", "├── src", "Done in 3s ✗ failed", "see [the docs](https://example.net) % x", "/var/log 95% used", "~ 30% faster"]
            wrong = [x for x in text if await js("l => !!splitPrompt(l)", x)]
            S(r, "ordinary output is not taken for a prompt", not wrong, wrong)
        await W.step("Info line: prompts of many systems", s_prompts)

        async def s_info(r):
            await type_("clear; cd /tmp && mkdir -p shop_x && cd shop_x")
            host = await js("S.tabs.get(S.active).where?.host")
            S(r, "user, host and folder come from the prompt", await item("who") == f"opsuser@{host}:/tmp/shop_x", await item("who"))
            await type_("printf 'ok one\\nERROR: disk is full\\nerror: no route\\nfine\\n'")
            S(r, "errors in the last output are counted", await item("errs") == "2 errors", await item("errs"))
            await type_("echo all good")
            S(r, "... and only in the last output", await item("errs") == "", await item("errs"))
            await term()
            await pg.keyboard.type("sleep 5\n")
            await pg.wait_for_timeout(3300)
            v = await item("cmd")
            S(r, "a running command is shown with its time", v.startswith("▶ sleep 5 ") and v.endswith(" s"), v)
            await pic("a_running")
            await pg.wait_for_timeout(3500)
            S(r, "then its result", (await item("cmd")).startswith("⏱ 5."), await item("cmd"))
            line = await js("DECK.find(d => d.title.startsWith('Show exit codes')).cmd")
            for _ in range(2):                       # run twice by mistake: the codes stay right
                await type_(line)
            await type_("ls /not_there")
            v = await js("document.querySelector('.tw.active .hud-cmd').title || document.querySelector('.tw.active .hud-cmd')._title")
            S(r, "with exit codes from the shell: ✖ and the code", (await item("cmd")).startswith("✖ 2 ") and "exit code 2 (wrong use)" in v, (await item("cmd"), v))
            await pic("b_exit_code")
            await type_("true")
            S(r, "... and ✔ for success", (await item("cmd")).startswith("✔ "), await item("cmd"))
            await type_("not_a_command_x")
            S(r, "... 127 is explained", "command not found" in await js("infoOf(S.tabs.get(S.active)).cmd[1]") and (await item("cmd")).startswith("✖ 127"), await item("cmd"))
            await type_("printf '\\033]7;file:///srv/very/long/folder/of/the/shop/application/release\\007'; PS1='$ '")
            S(r, "a folder reported by the shell does not invent a user", await item("who") in ("", "/srv/very/long/folder/of/the/shop/application/release", "…/folder/of/the/shop/application/release"[-34:]) or "@" not in await item("who"), await item("who"))
            await type_("PS1='root@web-gw-1:/etc# '")
            S(r, "root is marked, and that you went to another host", await pg.locator(".tw.active .hud-root").is_visible() and await item("who") == "↪ root@web-gw-1:/etc", await item("who"))
            S(r, "... and at the prompt of another system nothing counts as running", "▶" not in await item("cmd"), await item("cmd"))
            await type_("PS1='Prompt_'")
            await type_("sleep 3")
            S(r, "... nor at a prompt that is not known", "PS1" not in await item("cmd"), await item("cmd"))
            await pg.wait_for_timeout(1500)
            await pic("c_root")
            await type_("unset PROMPT_COMMAND; PS1='\\u@\\h:\\w\\$ '; clear; cd")
            S(r, "... and not any more afterwards", not await pg.locator(".tw.active .hud-root").is_visible() and "↪" not in await item("who"), await item("who"))
        await W.step("Info line: place, command, exit code and errors", s_info)

        async def s_click(r):
            await type_("printf 'NAME READY\\nweb-1 1/1\\nERROR: late\\n'; seq 1 80")
            sent = A.bytes_out
            await pg.click(".tw.active .hud-errs")
            await pg.wait_for_timeout(300)
            S(r, "a click on the errors goes to the last one", await js("(t => t.term.buffer.active.viewportY < t.term.buffer.active.baseY)(S.tabs.get(S.active))"))
            await pg.click(".tw.active .hud-who")
            txt = await pg.inner_text("#ctxmenu")
            S(r, "a click on the place offers folder commands", "Biggest folders" in txt and "Copy" in txt, txt[:200])
            await pic("a_menu")
            await pg.locator("#ctxmenu > div").filter(has_text="Biggest folders").click()
            await pg.wait_for_selector("#dk-prev")
            S(r, "... which only open filled in", "du " in await pg.inner_text("#dk-prev"), await pg.inner_text("#dk-prev"))
            await W.close_modal()
            await pg.click(".tw.active .hud-cmd")
            S(r, "a click on the command opens its output as a table", await until(lambda: js("!!document.querySelector('#modal-root .modal')"), 4))
            await W.close_modal()
            await pg.click(".tw.active .hud-name")
            S(r, "a click on the name opens the settings of the terminal", await until(lambda: js("!!document.querySelector('#modal-root .modal')"), 4))
            await W.close_modal()
            S(r, "none of these clicks sends anything to the server", A.bytes_out == sent, A.bytes_out - sent)
            await pg.click(".tw.active .hud-size", button="right")
            S(r, "right-click lists what the line can show", await pg.locator("#ctxmenu > div").count() >= 15, await pg.locator("#ctxmenu > div").count())
            await pic("b_choose")
            await pg.locator("#ctxmenu > div").filter(has_text="Time online").click()
            await pg.wait_for_timeout(500)
            S(r, "an item can be hidden and stays hidden", await item("up") == "" and st.settings["info_hide"] == ["up"], st.settings["info_hide"])
            await pg.click(".tw.active .hud-size", button="right")
            await pg.locator("#ctxmenu > div").filter(has_text="Show everything").click()
            await until(lambda: item("up"), 4)
            S(r, "Show everything brings it back", (await item("up")).startswith("Up ") and st.settings["info_hide"] == [])
            info = [k for k in ("logging", "recording") if (A.info() or {}).get(k)]
            await js("tabAction(S.active, 'log_start')")
            S(r, "a running log is shown", await until(lambda: item("rec"), 5) and await item("rec") == "▤ LOG" and not info, await item("rec"))
            await js("tabAction(S.active, 'log_stop')")
            S(r, "... until it is stopped", await until(lambda: js("document.querySelector('.tw.active .hud-rec').hidden"), 5))
        await W.step("Info line: a click leads to the next step", s_click)

        async def s_sizes(r):
            await type_("kubectl() { :; }; kubectl --context lab-oslo -n shop get pods; printf 'ERROR one\\n'")
            for w in (1600, 1150, 900, 720):
                await pg.set_viewport_size({"width": w, "height": 640})
                await pg.wait_for_timeout(700)
                v = await js("""(() => { const h = document.querySelector('.tw.active .hud'), box = h.getBoundingClientRect(), kids = [...h.children].filter(e => e.offsetParent && getComputedStyle(e).display !== 'none' && e.getBoundingClientRect().width > 0).map(e => [e.className, e.getBoundingClientRect()]);
                    return { out: kids.filter(([, r]) => r.right > box.right + 1).map(([c]) => c), over: kids.filter(([, r], i) => i && r.left < kids[i - 1][1].right - 1).map(([c]) => c), n: kids.length }; })()""")
                S(r, f"window {w} wide: {v['n']} facts, none cut off at the edge or on top of another", not v["out"] and not v["over"], v)
            await pic("a_narrow")
            await pg.set_viewport_size({"width": 1600, "height": 940})
            await js("setView('split-v')")
            await pg.wait_for_timeout(1500)
            x = await pg.inner_text(".tw.active .thx")
            S(r, "split view shows the most important facts in the header of each terminal", "lab-oslo / shop" in x and "opsuser@" in x, x)
            await pic("b_split")
            await js("setView('tabs')")
            await pg.hover(f"#tabbar .tab[data-tid='{A.id}']")
            await pg.wait_for_timeout(900)
            tip = await js(f"(e => e.title || e._title || '')(document.querySelector('#tabbar .tab[data-tid=\"{A.id}\"]'))")
            S(r, "the tooltip of a tab has them too", "lab-oslo / shop" in tip, tip)
        await W.step("Info line: narrow windows, split view and tab tooltip", s_sizes)

        async def s_new_themes(r):
            new = await js("Object.keys(APP_THEMES).filter(k => APP_THEMES[k][4])")
            S(r, "eleven themes with a style of their own", len(new) == 11, new)
            await js("runAction('theme')")
            await pg.wait_for_selector("#th-list")
            S(r, "View > Theme shows all 23 as pictures", await pg.locator(".thc").count() == 23)
            await pic("a_gallery")
            await pg.click("#th-kind [data-k=light]")
            light = await js("[...document.querySelectorAll('.thc')].filter(e => e.offsetParent).map(e => e.dataset.v)")
            S(r, "Light shows only light ones", {"paper", "arctic", "ink", "windows-light"} <= set(light) and not {"graphite", "ember", "dvsynq"} & set(light), light)
            await pg.click("#th-kind [data-k='']")
            looks = {}
            for th in new:
                await pg.click(f".thc[data-v={th}]")
                await pg.wait_for_timeout(350)
                ok = await js(f"document.body.classList.contains('theme-{th}') && document.querySelector('.thc.sel').dataset.v === '{th}'")
                looks[th] = await js("""(() => { const q = s => getComputedStyle(document.querySelector(s)), t = q('#tabbar .tab.active'), b = document.body.className.match(/st-(\\w+)/)[1]; return [b, q('#toolbar').backgroundColor, t.borderRadius, t.backgroundColor, S.tabs.get(S.active).term.options.theme.background].join(); })()""")
                S(r, f"{th}: one click applies it to window and terminal", ok and st.settings["theme"] == th)
            S(r, "no two of them look the same", len(set(looks.values())) == 11 and len({v.split(',')[0] for v in looks.values()}) == 6, looks)
            await pg.select_option("#th-term", "white")
            await pg.wait_for_timeout(400)
            S(r, "terminal colours can differ from the window", st.settings["term_theme"] == "white" and await js("S.tabs.get(S.active).term.options.theme.background") == "#ffffff")
            await pg.select_option("#th-term", "auto")
            await W.close_modal()
            lum = """(() => { const L = c => { const m = c.match(/[\\d.]+/g).map(Number).slice(0, 3).map(v => (c.startsWith('color(') ? v : v / 255)).map(v => v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4); return .2126 * m[0] + .7152 * m[1] + .0722 * m[2]; };
              const back = e => { for (; e; e = e.parentElement) { const c = getComputedStyle(e).backgroundColor; if (!/, 0\\)$|\\/ 0\\)$|transparent/.test(c)) return c; } return 'rgb(0,0,0)'; };
              const low = []; for (const e of document.querySelectorAll('#menubar button, #tabbar .tab .t-title, .tw.active .hud > *, #statusbar *, #dock-left button, #dock-left input')) {
                if (!e.offsetParent || !(e.textContent.trim() || e.placeholder) || e.children.length > 1) continue;
                const x = L(getComputedStyle(e).color), y = L(back(e)), c = (Math.max(x, y) + .05) / (Math.min(x, y) + .05); if (c < 4.5 && +getComputedStyle(e).opacity === 1) low.push([e.className || e.id || e.tagName, e.textContent.slice(0, 20), +c.toFixed(1)]); }
              return low; })()"""
            for th in new:
                await js(f"setTheme('{th}', 'auto')")
                await pg.wait_for_timeout(450)
                low = await js(lum)
                S(r, f"{th}: every text of the window has a contrast of at least 4.5", not low, low[:6])
                await pic(f"c_{th}")
            await js("setTheme('dvsynq', 'auto')")
        await W.step("Themes: ten new ones and the gallery", s_new_themes)

        async def s_states(r):
            await term()
            await pg.keyboard.type("exit\n")
            S(r, "a closed connection says Offline", await until(lambda: hud("state")) and await until(lambda: js("document.querySelector('.tw.active .hud-state').textContent === 'Offline'"), 10), await hud("state"))
            S(r, "... and no speed or time is shown", await hud("rate") == "" and await hud("up") == "")
            await pic("a_offline")
            await pg.keyboard.press("Control+Shift+R")
            S(r, "after reconnecting it says Online and the time starts again", await until(lambda: js("document.querySelector('.tw.active .hud-state').textContent === 'Online'"), 15) and (await hud("up")).startswith("Up 00:00:0"), await hud("up"))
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
