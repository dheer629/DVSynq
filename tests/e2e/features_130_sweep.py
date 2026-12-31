"""1.1.19-1.1.30 features in the real UI (Playwright + real OpenSSH), checked through the controls a user clicks.

Covers: format bar (zoom, fonts, emphasis, spacing, colours, save), Page view, Brain spelling, terminal switcher,
Find and Replace, command-bar recipients, MultiExec group rules, AI command review in the target terminal,
connection pinning, Safe diagnosis, keyboard guide and the AI provider / browser sign-in settings.
Only the cloud model is replaced by the local protocol server from ai_helpers_sweep.

    python tests/e2e/features_130_sweep.py --out f130_out      (needs tests/e2e/setup_sshd.sh first)
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
os.environ.setdefault("DVSYNQ_UI", "full")
import shutil
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from hold import held  # noqa: E402
from ui_sweep import PW, Sweep, evidence_shots  # noqa: E402
from ai_helpers_sweep import RUN_ID, start_brain  # noqa: E402
from dvsynq import __version__  # noqa: E402
from dvsynq.__main__ import _free_port, start_server  # noqa: E402
from dvsynq.config import PROVIDER_DEFAULT_URLS  # noqa: E402

IMSI = "404451234567890"


async def run(out: Path):
    from playwright.async_api import async_playwright
    brain, brunner, burl = await start_brain()
    data = Path(tempfile.mkdtemp(prefix="dt_f130_"))
    W = Sweep(out)
    loop = asyncio.get_running_loop()
    core, link, _, stop = await loop.run_in_executor(None, start_server, _free_port(), str(data))
    W.core, W.base = core, link.split("/?")[0]
    st = core.store
    for n, folder in (("ALPHA-gw", "SITE/ALPHA"), ("BRAVO-gw", "SITE/BRAVO")):
        st.upsert_session({"name": n, "folder": folder, "host": "127.0.0.1", "port": 2222, "username": "opsuser",
                           "auth": "password", "save_password": True}, PW)
    st.update_settings({"ai": {"provider": "openrouter", "base_url": burl, "model": "test/model-vision", "stream": True, "mode": "ask"}})
    st.secrets.set("ai_key:openrouter", "test-key-openrouter")

    async def on_core(coro):
        return await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(coro, core.tabs.loop))

    async def term_opt(tid, opt):
        return await W.js(f"S.tabs.get('{tid}').term.options.{opt}")

    async def shot(r, name):
        await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_{name}.png"))

    async def bar(key):
        await pg.click(f'#typebar [data-type="{key}"]')
        await pg.wait_for_timeout(250)

    chrome = os.environ.get("E2E_CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
    errors: list[str] = []
    S = W.chk
    async with async_playwright() as p:
        b = await (p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch())
        ctx = await held(await b.new_context(viewport={"width": 1600, "height": 940}, accept_downloads=True))
        pg = await ctx.new_page()
        W.pg = pg
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.on("dialog", lambda d: asyncio.ensure_future(d.accept()))

        # ------------------------------------------------------------------ boot
        async def s_boot(r):
            await pg.goto(link)
            await pg.wait_for_timeout(1000)
            tabs = []
            for n in ("ALPHA-gw", "BRAVO-gw"):
                await pg.evaluate("expandAllSessions()")
                await pg.dblclick(f"#sess-tree >> text={n}")
                await pg.wait_for_timeout(500)
                tid = await W.active()
                ok = await W.wait_status(tid)
                await W.type_term(f"printf 'pod shop-web-7d9f 0/1 CrashLoopBackOff 12\\n2026-12-22 ERROR imsi={IMSI} connection refused to 10.20.30.40:8443\\nREADY_%s\\n' {n[:5]}\r")
                await W.wait_text(tid, f"READY_{n[:5]}")
                tabs.append(tid)
                S(r, f"{n}: real SSH tab connected with sample output", ok)
            W.t1, W.t2 = tabs
            await W.js(f"activate('{W.t1}')")
            S(r, "format bar is visible above the terminal", await pg.is_visible("#typebar [data-type='plus']"))
        await W.step("Two real SSH tabs with output", s_boot)

        # ------------------------------------------------------------------ format bar: zoom
        async def s_zoom(r):
            base = await term_opt(W.t1, "fontSize")
            await bar("plus"); await bar("plus")
            a, b2 = await term_opt(W.t1, "fontSize"), await term_opt(W.t2, "fontSize")
            S(r, f"+ twice: {base} -> {a} px on the active tab", a == base + 2, a)
            S(r, "zoom applies to every open tab (All tabs)", b2 == a, b2)
            S(r, "size field shows the new size", await pg.input_value('#typebar [data-type="size"]') == str(a))
            await bar("minus")
            S(r, "− shrinks by 1 px", await term_opt(W.t1, "fontSize") == a - 1)
            await pg.fill('#typebar [data-type="size"]', "20"); await pg.press('#typebar [data-type="size"]', "Enter")
            await pg.wait_for_timeout(250)
            S(r, "typing 20 in the size box sets 20 px", await term_opt(W.t1, "fontSize") == 20)
            await pg.click(f'.tw[data-tid="{W.t1}"] .tx') if await pg.locator(f'.tw[data-tid="{W.t1}"] .tx').count() else await pg.click(".tw.active .tx")
            await pg.keyboard.press("Control+Equal"); await pg.wait_for_timeout(250)
            S(r, "Ctrl + zooms in from the keyboard", await term_opt(W.t1, "fontSize") == 21, await term_opt(W.t1, "fontSize"))
            await pg.keyboard.press("Control+Minus"); await pg.wait_for_timeout(250)
            S(r, "Ctrl − zooms out from the keyboard", await term_opt(W.t1, "fontSize") == 20)
            box = await pg.locator(".tw.active .tx").bounding_box()
            await pg.mouse.move(box["x"] + 100, box["y"] + 100)
            await pg.keyboard.down("Control"); await pg.mouse.wheel(0, -120); await pg.keyboard.up("Control")
            await pg.wait_for_timeout(300)
            S(r, "Ctrl + mouse wheel zooms", await term_opt(W.t1, "fontSize") == 21, await term_opt(W.t1, "fontSize"))
            m = await W.js("""(() => { const t=document.querySelector('.tw.active'); const s=t.querySelector('.xterm-screen').getBoundingClientRect();
                return {screen:s.bottom, bar:document.querySelector('#cmdbar').getBoundingClientRect().top}; })()""")
            S(r, "zoomed terminal still ends above the command bar", m["screen"] <= m["bar"], m)
            await bar("reset")
            S(r, "Reset restores the session size", await term_opt(W.t1, "fontSize") == base, await term_opt(W.t1, "fontSize"))
        await W.step("Format bar: − / + / size box / Ctrl± / Ctrl+wheel / Reset", s_zoom)

        # ------------------------------------------------------------------ format bar: emphasis, font, spacing, colours
        async def s_style(r):
            await bar("bold")
            S(r, "B makes the terminal text bold", await term_opt(W.t1, "fontWeight") == "bold")
            S(r, "B button shows pressed", await pg.get_attribute('#typebar [data-type="bold"]', "aria-pressed") == "true")
            await bar("italic")
            it = await W.js(f"""(() => {{ const w=document.querySelector('.tw[data-tid="{W.t1}"]') || document.querySelector('.tw.active');
                const row=[...w.querySelectorAll('.xterm-rows span')].find(x=>x.textContent.trim()); return {{cls:w.classList.contains('term-italic'), style: row ? getComputedStyle(row).fontStyle : ''}}; }})()""")
            S(r, "I renders the text in italics", it["cls"] and it["style"] == "italic", it)
            await bar("underline"); await bar("strike")
            dec = await W.js("(() => { const w=document.querySelector('.tw.active'); return [w.classList.contains('term-under'), w.classList.contains('term-strike')]; })()")
            S(r, "U and S add underline and strikethrough", dec == [True, True], dec)
            await pg.select_option('#typebar [data-type="family"]', "Consolas")
            await pg.wait_for_timeout(250)
            ff = await term_opt(W.t2, "fontFamily")
            S(r, "font choice applies to the other tab too", "Consolas" in ff, ff)
            await pg.select_option('#typebar [data-type="family"]', "Segoe UI")
            await pg.wait_for_timeout(250)
            S(r, "sans-serif fonts are offered for the terminal", "Segoe UI" in await term_opt(W.t1, "fontFamily"))
            await bar("more")
            S(r, "Format ▾ opens spacing and colour options", await pg.is_visible('#typebar [data-type="height"]'))
            await pg.select_option('#typebar [data-type="height"]', "1.5"); await pg.wait_for_timeout(250)
            S(r, "line spacing 1.5×", await term_opt(W.t1, "lineHeight") == 1.5)
            await pg.select_option('#typebar [data-type="spacing"]', "2"); await pg.wait_for_timeout(250)
            S(r, "tracking +2 px", await term_opt(W.t1, "letterSpacing") == 2)
            before = await W.js(f"S.tabs.get('{W.t1}').term.options.theme.background")
            await pg.select_option('#typebar [data-type="scheme"]', index=2); await pg.wait_for_timeout(300)
            after = await W.js(f"S.tabs.get('{W.t1}').term.options.theme.background")
            S(r, "colour scheme changes the terminal colours", before != after, [before, after])
            await pg.locator('#typebar [data-type="background"]').evaluate("(e)=>{e.value='#102030'; e.dispatchEvent(new Event('input',{bubbles:true}))}")
            await pg.wait_for_timeout(250)
            S(r, "custom background colour applied", (await W.js(f"S.tabs.get('{W.t1}').term.options.theme.background")).lower() == "#102030")
            await shot(r, "format_bar_styled")
            await bar("save"); await pg.wait_for_timeout(400)
            saved = st.settings.get("terminal_format") or {}
            S(r, "Save default stores the formatting for future launches", saved.get("bold") is True and saved.get("italic") is True and saved.get("height") == 1.5, saved)
            await pg.reload(); await pg.wait_for_timeout(2000)
            S(r, "after reloading the window the saved formatting is back", await W.js(f"S.tabs.get('{W.t1}') && S.tabs.get('{W.t1}').term.options.fontWeight") == "bold")
            await W.js(f"activate('{W.t1}')"); await pg.wait_for_timeout(300)
            await bar("reset")
            S(r, "Reset clears emphasis on all tabs", await term_opt(W.t2, "fontWeight") == "normal" and not await W.js("document.querySelector('.tw.term-italic') !== null"))
        await W.step("Format bar: bold, italic, underline, strike, fonts, spacing, colours, Save default", s_style)

        # ------------------------------------------------------------------ Page view
        async def s_page(r):
            await W.js(f"activate('{W.t1}')"); await pg.wait_for_timeout(200)
            await bar("read")
            await pg.wait_for_selector(".reader article", timeout=5000)
            txt = await pg.inner_text(".reader article")
            S(r, "Page view shows the terminal's real output", "READY_ALPHA" in txt and "CrashLoopBackOff" in txt, txt[-200:])
            await pg.select_option('.reader .typebar [data-type="family"]', "Georgia"); await pg.wait_for_timeout(250)
            S(r, "Page view uses a reading font (Georgia, Word-style)", "Georgia" in await pg.evaluate("getComputedStyle(document.querySelector('.reader article')).fontFamily"))
            await pg.click('.reader .typebar [data-type="bold"]'); await pg.wait_for_timeout(200)
            S(r, "Page view bold", await pg.evaluate("getComputedStyle(document.querySelector('.reader article')).fontWeight") in ("700", "bold"))
            await pg.click('.reader .typebar [data-type="plus"]'); await pg.wait_for_timeout(200)
            S(r, "Page view zoom follows the terminal", await pg.evaluate("parseInt(getComputedStyle(document.querySelector('.reader article')).fontSize)") == await term_opt(W.t1, "fontSize"))
            await shot(r, "page_view")
            await pg.keyboard.press("Escape"); await pg.wait_for_timeout(300)
            S(r, "closing Page view returns to the live terminal", not await pg.is_visible(".reader article"))
            await bar("reset")
            S(r, "Page view never wrote anything to the shell", "Georgia" not in W.lines(W.t1))
        await W.step("Page view: snapshot with reading fonts and formatting", s_page)

        # ------------------------------------------------------------------ spelling
        async def s_spell(r):
            await W.js("showPanel('agent')"); await pg.wait_for_timeout(300)
            await pg.fill("#agent-input", "")
            await pg.type("#agent-input", "plese chek why the enviroment pods fail: kubectl get pods -n prod ")
            await pg.wait_for_timeout(1200)
            chips = await pg.locator("#spelling button").all_inner_texts()
            S(r, "spelling suggestions appear under the AI box", len(chips) >= 2, chips)
            S(r, "suggestions are correct (plese → please, chek → check)", any("please" in c for c in chips) and any("check" in c for c in chips), chips)
            S(r, "commands and DevOps words are not flagged", not any(w in " ".join(chips) for w in ("kubectl", "pods", "prod")), chips)
            await pg.click("#spelling button >> nth=0"); await pg.wait_for_timeout(300)
            v = await pg.input_value("#agent-input")
            S(r, "clicking a suggestion fixes that word only", v.startswith("please chek") or v.startswith("plese check") or "please" in v.split()[0], v)
            await pg.fill("#agent-input", ""); await pg.type("#agent-input", "the deploymnet is stuck ")
            await pg.wait_for_timeout(1200)
            chips = await pg.locator("#spelling button").all_inner_texts()
            S(r, "dictionary catches words outside the common-typo list (deploymnet → deployment)", any("deployment" in c for c in chips), chips)
            await shot(r, "spelling")
            await pg.fill("#agent-input", "")
        await W.step("Brain spelling: offline suggestions, DevOps words ignored", s_spell)

        # ------------------------------------------------------------------ terminal switcher
        async def s_switch(r):
            await W.js(f"activate('{W.t1}')"); await pg.click(".tw.active .tx")
            await pg.keyboard.press("Control+Shift+Space")
            await pg.wait_for_selector("#tab-query", timeout=4000)
            await pg.fill("#tab-query", "bravo")
            await pg.wait_for_timeout(200)
            n = await pg.locator("#tab-results button").count()
            S(r, "Ctrl+Shift+Space opens the switcher and filters by name", n == 1, n)
            await pg.keyboard.press("Enter"); await pg.wait_for_timeout(400)
            if await pg.is_visible("#tab-query"):
                await pg.click("#tab-results button >> nth=0"); await pg.wait_for_timeout(300)
            S(r, "choosing it makes BRAVO the current terminal", await W.active() == W.t2)
            await W.js(f"activate('{W.t1}')")
        await W.step("Switch terminal with Ctrl+Shift+Space", s_switch)

        # ------------------------------------------------------------------ find and replace
        async def s_replace(r):
            await W.js("textWorkbench('ERROR one\\nok two\\nERROR three')"); await pg.wait_for_timeout(500)
            await pg.click("#tw-in"); await pg.keyboard.press("Control+h")
            await pg.wait_for_selector("#fr-with", timeout=4000)
            await pg.fill(".search-box input:not(#fr-with)", "ERROR")
            await pg.fill("#fr-with", "WARN")
            await pg.click('.search-box [data-op="replaceAll"]'); await pg.wait_for_timeout(300)
            v = await pg.input_value("#tw-in")
            S(r, "Ctrl+H Replace all changes every match in the editor", v.count("WARN") == 2 and "ERROR" not in v, v)
            await shot(r, "replace")
            await pg.keyboard.press("Escape"); await W.close_modal()
            S(r, "the terminal's own output was not changed", any("ERROR" in ln for ln in W.lines(W.t1).splitlines()))
        await W.step("Find and Replace in editable text", s_replace)

        # ------------------------------------------------------------------ recipients
        async def s_recipients(r):
            await W.js(f"activate('{W.t1}')"); await pg.wait_for_timeout(200)
            dot = await pg.inner_text("#cmd-tabdot")
            S(r, "command bar names its recipient before sending", "ALPHA" in dot, dot)
            await W.js("S.order.forEach(id => S.tabs.get(id).sel = false)")
            await pg.select_option("#cmd-target", "selected"); await pg.wait_for_timeout(300)
            S(r, "no checked tab -> 'No target'", "No target" in await pg.inner_text("#cmd-tabdot"))
            await pg.fill("#cmd-input", f"echo NOTARGET_{RUN_ID}"); await pg.press("#cmd-input", "Enter"); await pg.wait_for_timeout(600)
            S(r, "with no recipient the command stays in the bar", await pg.input_value("#cmd-input") == f"echo NOTARGET_{RUN_ID}")
            S(r, "and nothing was sent to any terminal", not any(f"NOTARGET_{RUN_ID}" in ln for t in (W.t1, W.t2) for ln in W.lines(t).splitlines()))
            await pg.fill("#cmd-input", ""); await pg.select_option("#cmd-target", "active")
        await W.step("Command bar shows recipients and keeps the command when none is connected", s_recipients)

        # ------------------------------------------------------------------ MultiExec
        async def s_multiexec(r):
            await W.js("S.order.forEach(id => S.tabs.get(id).sel = false); renderTabbar()")
            await W.js(f"activate('{W.t1}')"); await pg.click(".tw.active .tx")
            await pg.keyboard.press("Control+Shift+M"); await pg.wait_for_timeout(500)
            if await pg.is_visible(".overlay"):
                await W.close_modal()
            S(r, "MultiExec will not start without a checked group", not await W.js("S.multiexec"))
            await W.js("S.order.forEach(id => S.tabs.get(id).sel = true); renderTabbar(); renderMultibar && renderMultibar()")
            await pg.click(".tw.active .tx"); await pg.keyboard.press("Control+Shift+M"); await pg.wait_for_timeout(500)
            if await pg.is_visible(".overlay .mf button.primary, .overlay .mf button.danger"):
                await pg.click(".overlay .mf button.primary, .overlay .mf button.danger"); await pg.wait_for_timeout(400)
            on = await W.js("S.multiexec")
            S(r, "with both tabs checked and confirmed, MultiExec turns on", on)
            stop = await pg.inner_text("#broadcast-stop") if on else ""
            S(r, "the stop button lists both recipients", "ALPHA" in stop and "BRAVO" in stop, stop)
            await pg.click(".tw.active .tx")
            await pg.keyboard.type(f"echo MIRROR_{RUN_ID}"); await pg.keyboard.press("Enter")
            got = [await W.wait_text(t, f"MIRROR_{RUN_ID}", 8) for t in (W.t1, W.t2)]
            S(r, "typing is mirrored to both real terminals", all(got), got)
            await shot(r, "multiexec")
            await W.js(f"S.tabs.get('{W.t2}').sel = false; renderTabbar(); renderMultibar && renderMultibar(); renderDestinations && renderDestinations()")
            await pg.wait_for_timeout(500)
            S(r, "changing the group turns MultiExec off", not await W.js("S.multiexec"))
            await W.js("S.order.forEach(id => S.tabs.get(id).sel = false); renderTabbar()")
        await W.step("MultiExec needs a checked, confirmed group and stops when it changes", s_multiexec)

        # ------------------------------------------------------------------ AI command review in the terminal
        async def s_review(r):
            await W.js(f"activate('{W.t1}')"); await W.js("showPanel('agent')")
            await on_core(core.tabs.exec(core.tabs.get(W.t1), f"rm -f /tmp/dt_ai_marker_{RUN_ID}_*"))
            for mode in ("auto", "ask"):
                st.update_settings({"ai": dict(st.settings["ai"], mode=mode)})
                await W.js("reloadState && reloadState()"); await pg.wait_for_timeout(300)
                name = "rv" + mode
                await pg.fill("#agent-input", f"create marker {name}"); await pg.click("#agent-send")
                try:
                    await pg.wait_for_selector(".approval [data-ok='1']", timeout=20000)
                    card = await pg.inner_text(".approval")
                except Exception:
                    card = ""
                exists = (await on_core(core.tabs.exec(core.tabs.get(W.t1), f"test -e /tmp/dt_ai_marker_{RUN_ID}_{name} && echo YES || echo NO")))["stdout"].strip()
                S(r, f"{mode}: the command waits for approval and has not run", bool(card) and exists == "NO", [exists, card[:160]])
                S(r, f"{mode}: the approval card names the target terminal", "ALPHA" in card, card[:300])
                if mode == "ask":
                    await shot(r, "approval")
                await pg.click(".approval [data-ok='1']")
                ok = await W.wait_text(W.t1, "MARKER_CREATED", 20)
                S(r, f"{mode}: after approval it runs in the visible terminal", ok)
                await pg.wait_for_timeout(800)
                S(r, f"{mode}: it ran once, only in ALPHA", sum(f"marker_{RUN_ID}_{name}" in ln and "touch" in ln for ln in W.lines(W.t1).splitlines()) >= 1
                  and not any(f"marker_{RUN_ID}_{name}" in ln for ln in W.lines(W.t2).splitlines()))
                for _ in range(60):
                    if not core.agent.task or core.agent.task.done():
                        break
                    await asyncio.sleep(0.25)
            st.update_settings({"ai": dict(st.settings["ai"], mode="ask")})
            await W.js("reloadState && reloadState()")
        await W.step("AI commands are shown in the target terminal and run only after approval (auto and ask)", s_review)

        # ------------------------------------------------------------------ connection pinning
        async def s_pinning(r):
            old = await W.js(f"S.tabs.get('{W.t2}').info.connection_id")
            await W.js(f"tabAction('{W.t2}','reconnect')")
            new = old
            for _ in range(80):                       # the tab still says "connected" until the reconnect begins
                await pg.wait_for_timeout(250)
                new = await W.js(f"S.tabs.get('{W.t2}').info.connection_id")
                if new and new != old:
                    break
            ok = await W.wait_status(W.t2)
            S(r, "reconnect gives the tab a new connection id", ok and old and new and old != new, [old, new])
            res = await W.js(f"post('/api/multirun',{{tabs:['{W.t2}'],command:'echo STALE_{RUN_ID}',connections:{{'{W.t2}':'{old}'}},confirmed:true}}).then(()=>200).catch(e=>400)")
            await pg.wait_for_timeout(1500)
            S(r, "a command addressed to the old connection is rejected", res >= 400 and not any(f"STALE_{RUN_ID}" in ln for ln in W.lines(W.t2).splitlines() if "echo" not in ln), res)
        await W.step("Commands stay pinned to the connection they were sent to", s_pinning)

        # ------------------------------------------------------------------ Safe diagnosis
        async def s_diag(r):
            await W.js(f"activate('{W.t1}')"); await W.js("safeDiagnosis()")
            await pg.wait_for_selector("#rca-snapshot", timeout=4000)
            await pg.click("#rca-snapshot"); await pg.wait_for_timeout(300)
            S(r, "'Use last 300 lines' loads the terminal output", "CrashLoopBackOff" in await pg.input_value("#rca-input"))
            await pg.fill("#rca-question", "Why does shop-web crash?")
            await pg.click("#rca-preview")
            await pg.wait_for_selector("#rca-review:not([hidden])", timeout=8000)
            masked = await pg.inner_text("#rca-lines")
            S(r, "Review locally masks the IMSI before anything is shared", IMSI not in masked and len(masked) > 20, masked[:300])
            sig = await pg.inner_text("#rca-signals")
            S(r, "local signals find the error and the crash loop", "ERROR" in sig.upper() or "refused" in sig or "CrashLoop" in sig, sig[:300])
            S(r, "nothing was sent to the AI before approval", not any("shop-web crash" in json.dumps(q.get("body", "")) for q in brain.requests))
            await shot(r, "safe_diagnosis")
            async with pg.expect_download() as dl:
                await pg.click("#rca-save")
            f = await (await dl.value).path()
            rep = Path(f).read_text(encoding="utf-8", errors="replace") if f else ""
            S(r, "Save report writes a plain-text incident report", len(rep) > 50 and IMSI not in rep, rep[:200])
            await W.close_modal()
        await W.step("Safe diagnosis: local review, masking, signals and report", s_diag)

        # ------------------------------------------------------------------ keyboard guide
        async def s_guide(r):
            await W.js("shortcutGuide()"); await pg.wait_for_timeout(400)
            txt = await pg.inner_text(".overlay")
            S(r, "keyboard guide lists Windows shortcuts", all(k in txt for k in ("Ctrl+H", "Ctrl+Shift+Space", "Ctrl+F")), txt[:200])
            await W.close_modal()
        await W.step("Searchable keyboard guide", s_guide)

        # ------------------------------------------------------------------ AI settings
        async def s_ai_settings(r):
            await W.js("settingsDlg()"); await pg.wait_for_timeout(600)
            if await pg.locator(".overlay [data-mt='ai'], .overlay .mtabs >> text=AI").count():
                await pg.locator(".overlay [data-mt='ai'], .overlay .mtabs >> text=AI").first.click()
            await pg.wait_for_selector("#a-prov", timeout=5000)
            n = await pg.locator("#a-prov option").count()
            S(r, f"provider list has {len(PROVIDER_DEFAULT_URLS)} providers", n == len(PROVIDER_DEFAULT_URLS), n)
            await pg.select_option("#a-prov", "openrouter"); await pg.wait_for_timeout(300)
            S(r, "OpenRouter offers browser sign-in", await pg.is_visible("#a-orsign") or "Sign in with OpenRouter" in await pg.inner_text(".overlay"))
            await shot(r, "ai_settings")
            await W.close_modal()
        await W.step("AI settings: provider list and browser sign-in", s_ai_settings)

        await b.close()
    stop()
    await brunner.cleanup()
    res = {"title": f"DVSynq {__version__}: 1.1.19-1.1.30 features in the real UI", "steps": W.steps, "page_errors": errors,
           "counts": {k: sum(1 for s in W.steps if s["status"] == k) for k in ("PASS", "FAIL", "SKIP")},
           "started": time.strftime("%Y-%m-%d %H:%M:%S"), "platform": sys.platform, "model_requests": len(brain.requests)}
    await evidence_shots(W.steps, W.shots, res["title"])
    (out / "ui_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"\nFEATURES 1.1.30: {res['counts']}  page errors: {len(errors)}")
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="f130_out")
    res = asyncio.run(run(Path(ap.parse_args().out)))
    sys.exit(1 if res['counts']['FAIL'] or res['page_errors'] else 0)
