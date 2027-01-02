"""Times beside terminal lines and in log files, 1.17: the same clock for both, width changes, clear, full-screen programs, reload, flood, copy, export. Real browser, real SSH.

    sudo bash tests/e2e/setup_sshd.sh && python tests/e2e/times_sweep.py --out times_out
"""
from __future__ import annotations

import argparse
import asyncio
import datetime as dt
import json
import os
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for d in (ROOT / "tests", Path(__file__).resolve().parent, ROOT):
    sys.path.insert(0, str(d))

from hold import held  # noqa: E402
from ui_sweep import PW, Sweep, evidence_shots  # noqa: E402
os.environ["DVSYNQ_UI"] = "minimal"                          # the view of a new installation
from dvsynq import __version__  # noqa: E402
from dvsynq.__main__ import _free_port, start_server  # noqa: E402

async def run(out: Path):
    from playwright.async_api import async_playwright
    W, loop = Sweep(out), asyncio.get_running_loop()
    data = tempfile.mkdtemp(prefix="dt_times_")
    core, link, _, stop = await loop.run_in_executor(None, start_server, _free_port(), data)
    st, W.core, S = core.store, core, W.chk
    async with async_playwright() as p:
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        b = await (p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch())
        ctx = await held(await b.new_context(viewport={"width": 1366, "height": 768}))
        await ctx.grant_permissions(["clipboard-read", "clipboard-write"])
        W.pg = pg = await ctx.new_page()
        js = pg.evaluate
        errors: list[str] = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        dialogs: list[str] = []
        accept = [True]

        async def on_dialog(d):
            dialogs.append(d.message)
            await (d.accept() if accept[0] else d.dismiss())
        pg.on("dialog", lambda d: asyncio.ensure_future(on_dialog(d)))
        await pg.goto(link)
        await pg.wait_for_timeout(1200)

        async def until(fn, t=15):
            for _ in range(int(t / 0.1)):
                v = fn()
                if asyncio.iscoroutine(v):
                    v = await v
                if v:
                    return v
                await asyncio.sleep(0.1)
            return False

        async def pic(n):
            await pg.wait_for_timeout(250)
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}{n}.png"))

        async def asked():
            return await js("window.__asked.splice(0)")

        async def close():
            await js("document.querySelectorAll('.overlay').forEach(x => x.querySelector('[data-close]').click())")

        async def hits():
            return await js("[...document.querySelectorAll('#pal-l .pi')].map(x => x.dataset.kind + ': ' + x.querySelector('b').textContent)")

        async def typed(q):
            await pg.keyboard.press("Control+Shift+P")
            await pg.keyboard.type(q)
            await pg.wait_for_timeout(200)
            return await hits()

        async def line(t):
            return (await js(f"cursorLine(S.tabs.get('{t.id}')).text")).strip()

        async def margin():
            """What stands beside the lines now: [time, text] for each row that is visible."""
            await pg.wait_for_timeout(180)
            return await js("""(() => { const t = curTab(), b = t.term.buffer.active, l = (document.querySelector('.tw.active .lt')?.innerText || '').split('\\n');
                return [...Array(t.term.rows)].map((_, i) => [(l[i] || '').trim(), b.getLine(b.viewportY + i)?.translateToString(true).trimEnd() || '']); })()""")

        async def at(text):
            return next((m[0] for m in reversed(await margin()) if m[1].endswith(text)), None)

        async def put(d):
            await js(f"setSetting({json.dumps(d)})")
            await pg.wait_for_timeout(350)

        async def send(text, until_text=""):
            core.tabs.loop.call_soon_threadsafe(core.tabs.write, A, text)
            if until_text:
                await until(lambda: any(until_text in x for x in A.tail_lines(60)), 15)
            await pg.wait_for_timeout(350)

        def sec(s):
            h, m, x = s.split(":")
            return int(h) * 3600 + int(m) * 60 + float(x)

        st.upsert_session({"name": "lon-web-01", "folder": "Shop", "host": "127.0.0.1", "port": 2222, "username": "opsuser", "auth": "password", "save_password": True}, PW)
        core.broadcast_sessions()
        await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(core.tabs.open(dict(st.sessions[0]), PW), core.tabs.loop))
        await until(lambda: len(core.tabs.tabs) == 1 and all(t.status == "connected" for t in core.tabs.tabs.values()))
        A = list(core.tabs.tabs.values())[0]
        await pg.wait_for_timeout(1500)
        logf = core.tabs.start_log(A)

        def logged():
            return Path(logf).read_text("utf-8").splitlines()

        async def s_on(r):
            await send("echo EARLIER_$((40+2))\r", "EARLIER_42")
            S(r, "off at first: no margin, the terminal has its full width", not await pg.locator(".lt").count())
            cols = await js("curTab().term.cols")
            await pg.click(".tw.active .xterm")
            await pg.keyboard.press("Control+Shift+P")
            await pg.keyboard.type("times beside")
            await pg.wait_for_timeout(200)
            await pg.keyboard.press("Enter")
            await until(lambda: js("!!document.querySelector('.tw.active .lt i')"))
            t = await at("EARLIER_42")
            S(r, "turned on in the box: lines that were there already have their time", bool(t) and re.fullmatch(r"\d\d:\d\d:\d\d", t), await margin())
            S(r, "the text has moved to the right, the server knows the new width", await js("curTab().term.cols") < cols and await until(lambda: A.cols < cols), (cols, A.cols))
            await send("stty size\r", " ")
            S(r, "stty on the server says the same", await until(lambda: any(x.strip().endswith(f" {A.cols}") for x in A.tail_lines(5))), A.tail_lines(4))
            m = await margin()
            S(r, "the prompt that waits has no time, nor have empty rows below it", not any(x[0] for x in m[max(i for i, x in enumerate(m) if x[1]):]), m[:12])
            await pic("a_time")
        await W.step("Turn it on: earlier lines have a time too", s_on)

        async def s_enter(r):
            await put({"line_times": "ms"})
            await send("echo SL0W", "SL0W")
            await pg.wait_for_timeout(1700)
            t0 = time.time()
            await send("\r")
            t = await at("$ echo SL0W")
            d = dt.datetime.fromtimestamp(t0)
            S(r, "a command has the time of Enter, not of its prompt", t and abs(sec(t) - (d.hour * 3600 + d.minute * 60 + d.second + d.microsecond / 1e6)) < 0.4, (t, str(d)))
            await put({"log_exact": True})
            await send("sleep 1.2; echo AFTER_$((1+1)); sleep 1.2; echo THEN_$((2+2))\r", "THEN_4")
            a, b2 = await at("AFTER_2"), await at("THEN_4")
            S(r, "two lines with 1.2 seconds between them", 1.0 < sec(b2) - sec(a) < 1.6, (a, b2))
            line_ = next(x for x in logged() if x.endswith("] AFTER_2"))
            S(r, "the log has exactly the same time, with milliseconds and zone", re.match(r"\[\d{4}-\d\d-\d\dT" + re.escape(a) + r"[+-]\d\d:\d\d\] AFTER_2$", line_), (a, line_))
            await put({"line_times": "gap"})
            g = await at("THEN_4")
            S(r, "seconds since the line before", re.fullmatch(r"\+1\.[12]s", g or ""), g)
            await send("sleep 5.3; echo LATE_$((3+3))\r", "LATE_6")
            S(r, "a pause of 5 seconds or more is marked", await js("[...document.querySelectorAll('.tw.active .lt i.slow')].some(x => /^\\+5\\.[3-6]s$/.test(x.textContent))"), await at("LATE_6"))
            await pic("a_gap")
        await W.step("The time of Enter, and the same time in the log", s_enter)

        async def s_kinds(r):
            await put({"line_times": "date"})
            S(r, "with the date", re.fullmatch(r"\d\d-\d\d \d\d:\d\d:\d\d", await at("LATE_6") or ""), await at("LATE_6"))
            await put({"line_times": "time", "times_utc": False, "log_exact": False})
            a = await at("LATE_6")
            await put({"times_utc": True})
            b2 = await at("LATE_6")
            off = dt.datetime.now().astimezone().utcoffset().total_seconds()
            S(r, "UTC: the same moment in the other zone", (sec(a) - sec(b2) - off) % 86400 == 0, (a, b2, off))
            await send("echo UTC_$((7*7))\r", "UTC_49")
            S(r, "the log too, marked with Z", any(re.match(r"\[\d{4}-\d\d-\d\d \d\d:\d\d:\d\dZ\] UTC_49$", x) for x in logged()), logged()[-3:])
            await put({"times_utc": False})
            box = await pg.locator(".tw.active .lt").bounding_box()
            await pg.mouse.move(box["x"] + 20, box["y"] + 30)
            await pg.wait_for_timeout(200)
            S(r, "the mouse on a time: the whole date and the zone", str(dt.date.today().year) in (tip := await js("document.querySelector('.tw.active .lt').title || document.querySelector('.tw.active .lt').dataset.title || document.querySelector('#tip')?.innerText || ''")) and "UTC" in tip, tip)
            await pg.mouse.click(box["x"] + 20, box["y"] + 30)
            S(r, "a click offers the other kinds", "Seconds since the line before" in await pg.locator("#ctxmenu").inner_text())
            await pic("a_menu")
            await pg.locator("#ctxmenu >> text=Time with milliseconds").click()
            S(r, "and the choice is saved", await until(lambda: st.settings["line_times"] == "ms"))
            await pg.wait_for_timeout(400)
            await js("settingsDlg()")
            await pg.click(".mtabs [data-mt=t]")
            S(r, "Settings > Terminal shows it", await pg.input_value("#s-ltimes") == "ms")
            await pg.select_option("#s-ltimes", "time")
            await pg.click(".mtabs [data-mt=g]")
            await pg.check("#s-logms")
            await pg.locator(".overlay .mf .btn.primary").click()
            S(r, "Save writes all of them", await until(lambda: st.settings["line_times"] == "time" and st.settings["log_exact"] is True and st.settings["times_utc"] is False), {k: st.settings[k] for k in ("line_times", "log_exact", "times_utc")})
            await close()
            await put({"log_exact": False})
        await W.step("Milliseconds, date, pause, UTC", s_kinds)

        async def s_width(r):
            await put({"line_times": "ms"})
            await send("for i in 1 2 3; do printf 'L%s ' $i; printf 'word%.0s ' $(seq 1 60); echo END$i; sleep .25; done\r", "END3")
            want = await js("logicalLines(curTab()).map(l => [l.text.slice(0, 12), LineTimes.of(curTab(), l.row)])")
            bad = []
            for w in (900, 1500, 700, 1366):
                await pg.set_viewport_size({"width": w, "height": 768})
                await pg.wait_for_timeout(500)
                now = await js("logicalLines(curTab()).map(l => [l.text.slice(0, 12), LineTimes.of(curTab(), l.row)])")
                if now[-25:-1] != want[-25:-1]:
                    bad.append((w, [x for x in zip(want[-25:-1], now[-25:-1]) if x[0] != x[1]][:3]))
            S(r, "the window becomes narrow and wide: each long line keeps its own time", not bad and len({x[1] for x in want if re.match(r"L\d ", x[0])}) == 3, (bad, want[-6:]))
            m = await margin()
            wrapped = [x for x in m if x[1] and not x[1].startswith("L") and "word" in x[1] and "printf" not in x[1]]
            S(r, "only the first row of a long line has a time", wrapped and not any(x[0] for x in wrapped), m[-9:])
        await W.step("Long lines in windows of other widths", s_width)

        async def s_clear(r):
            await send("echo BEFORE_$((5+5))\r", "BEFORE_10")
            old = await at("BEFORE_10")
            await send("vi /etc/hostname\r")
            await pg.wait_for_timeout(700)
            S(r, "a full-screen program has no times", not any(x[0] for x in await margin()))
            await send("\x1b")
            await send(":q!\r")
            S(r, "afterwards the earlier times are back", await at("BEFORE_10") == old, (old, await at("BEFORE_10")))
            S(r, "the log says that it was there, without its pictures", any("used the whole screen for" in x for x in logged()) and not any(x.endswith("~") for x in logged()), logged()[-4:])
            await js("curTab().term.clear()")
            await send("echo CLEAR_$((6+6))\r", "CLEAR_12")
            t = await at("CLEAR_12")
            n = dt.datetime.now()
            S(r, "after Clear scrollback the times go on and are right", t and abs(sec(t) - (n.hour * 3600 + n.minute * 60 + n.second)) < 4 and not (await margin())[-1][0], (t, await margin()))
            await send("clear\r")
            await send("echo AGAIN_$((8+8))\r", "AGAIN_16")
            m = [x for x in await margin() if x[1]]
            S(r, "after clear on the server too", sec(next(x[0] for x in m if x[1] == "AGAIN_16")) >= sec(t), m)
            await send("printf 'P1\\nP2\\nP3\\n'; sleep 1; printf '\\033[3Aq1\\n\\033[2B'\r")
            await pg.wait_for_timeout(1300)
            m = {x[1]: x[0] for x in await margin()}
            S(r, "a line that is written again gets the new time, the others keep theirs", m.get("q1") and 0.8 < sec(m["q1"]) - sec(m["P2"]) < 1.6, m)
        await W.step("Clear, full-screen programs, lines written twice", s_clear)

        async def s_reload(r):
            await put({"line_times": "ms"})
            await send("echo STAYS_$((9+9)) \xe9\U0001f600\r", "STAYS_18")
            await send("sleep .5; echo NEXT_$((9+1))\r", "NEXT_10")
            want = {k: await at(k) for k in ("NEXT_10",)} | {"STAYS": next(x[0] for x in await margin() if x[1].startswith("STAYS_18"))}
            await pg.reload()
            await until(lambda: js("typeof curTab === 'function' && !!curTab() && !!document.querySelector('.tw.active .lt i')"), 15)
            await pg.wait_for_timeout(600)
            got = {"NEXT_10": await at("NEXT_10"), "STAYS": next((x[0] for x in await margin() if x[1].startswith("STAYS_18")), None)}
            S(r, "after a reload of the window every line still has its real time", got == want, (want, got))
            await send("vi /etc/hostname\r")
            await pg.wait_for_timeout(700)
            await send("\x1b")
            await send(":q!\r")
            await send("\x03")
            await pg.wait_for_timeout(500)
            before = A.partial
            await pg.reload()
            await until(lambda: js("typeof curTab === 'function' && !!curTab() && !!document.querySelector('.tw.active .lt i')"), 15)
            await pg.wait_for_timeout(1200)
            S(r, "and the terminal does not answer old questions of vi again: nothing new stands at the prompt", A.partial == before and before.rstrip().endswith("$"), (before, A.partial))
            await put({"line_times": "time"})
        await W.step("A new window knows the old times", s_reload)

        async def s_copy(r):
            n = await js("(() => { const l = logicalLines(curTab()).findLast(x => x.text === 'NEXT_10'); curTab().term.select(0, l.row - 1, curTab().term.cols + 7); return l.row; })()")
            S(r, "selected text has no times in it", "NEXT_10" in await js("curTab().term.getSelection()") and not re.search(r"\d\d:\d\d:\d\d", await js("curTab().term.getSelection()")), n)
            await pg.wait_for_timeout(600)                     # copying on selection comes first
            await js("LineTimes.copy(curTab())")
            await pg.wait_for_timeout(300)
            c = (await js("clipRead()")).splitlines()
            S(r, "Copy with times: whole lines, as in a log", len(c) == 2 and all(re.match(r"\[\d{4}-\d\d-\d\d \d\d:\d\d:\d\d\] ", x) for x in c) and c[1].endswith("] NEXT_10"), c)
            S(r, "the same as the line in the log file", c[1] in logged(), (c[1], [x for x in logged() if "NEXT_10" in x]))
            await js("curTab().term.clearSelection()")
            plain, timed = await js("[terminalText(curTab(), 'last', 5), terminalText(curTab(), 'last', 5, true)]")
            S(r, "export with times: the same lines with a time in front", [x[22:] for x in timed.split("\n")] == plain.split("\n"), (plain, timed))
            await js("exportTerminals('this')")
            S(r, "the export window offers it, and has it on while times are shown", await pg.is_checked("#xt-t"))
            await pic("a_export")
            await close()
            a, b2 = await js("[drawTerminal(curTab()).width, (() => { const o = S.settings.line_times; S.settings.line_times = 'off'; const w = drawTerminal(curTab()).width; S.settings.line_times = o; return w; })()]")
            S(r, "a screenshot of the terminal shows the times too", a > b2 + 100, (a, b2))
            await js("window.__u = drawTerminal(curTab()).toDataURL('image/png')")
            (Path(data) / "shot.png").write_bytes(__import__("base64").b64decode((await js("window.__u")).split(",")[1]))
            shutil.copy(Path(data) / "shot.png", out / "canvas.png")
        await W.step("Copy, export, screenshot", s_copy)

        async def s_log(r):
            await send("echo helo\x7fllo\r", "helllo")
            await send("for i in 10 50 100; do printf 'Loading %s%%\\r' $i; sleep .1; done; echo\r", "Loading")
            await send("echo " + "longword " * 30 + "FIN\r", "FIN")
            await pg.wait_for_timeout(500)
            t = [x[22:] for x in logged()]
            S(r, "a typing mistake is not in the log, only what was sent", any(x.endswith("$ echo helllo") for x in t) and not any("\b" in x for x in t), [x for x in t if "hel" in x])
            S(r, "a progress bar is one line: how it ended", "Loading 100%" in t and not any("10%Loading" in x for x in t), t[-6:])
            S(r, "a long command is whole", any(x.endswith("$ echo " + "longword " * 30 + "FIN") for x in t), t[-3:])
            S(r, "the first line names the host and the time zone", t[0].startswith("--- log of lon-web-01") and "Times are UTC" in t[0], t[0])
            await put({"log_timestamps": False})
            await send("echo PLAIN_$((1+2))\r", "PLAIN_3")
            S(r, "without times: only the text", "PLAIN_3" in logged(), logged()[-3:])
            await put({"log_timestamps": True})
            core.tabs.loop.call_soon_threadsafe(core.tabs.stop_log, A)
            await pg.wait_for_timeout(400)
            S(r, "the end: the prompt that was waiting, and when the log stopped", logged()[-1].endswith("--- end of the log ---") and logged()[-2].rstrip().endswith("$"), logged()[-3:])
        await W.step("The log file reads like the screen", s_log)

        async def s_flood(r):
            async def flood():
                t0 = time.time()
                k = await js("curTab().floods = (curTab().floods || 0) + 1")
                core.tabs.loop.call_soon_threadsafe(core.tabs.write, A, f"seq 1 120000; echo FLOOD_$((40+{k}))\r")
                await until(lambda: js(f"logicalLines(curTab()).some(l => l.text === 'FLOOD_{40 + k}')"), 60)
                return round(time.time() - t0, 2)
            await put({"line_times": "off"})
            off = min(await flood(), await flood())
            await put({"line_times": "time"})
            on = min(await flood(), await flood())
            S(r, "120,000 lines: not noticeably slower with times", on < off * 1.6 + 0.5, (off, on))
            m = [x for x in await margin() if x[1]]
            S(r, "the times are right although most lines have left the buffer", all(x[0] for x in m[:-1]) and [sec(x[0]) for x in m[:-1]] == sorted(sec(x[0]) for x in m[:-1]), m[-4:])
            await js("curTab().term.scrollToTop()")
            m = await margin()
            S(r, "also at the very top", all(x[0] for x in m if x[1]), m[:3])
            ms = await js("(() => { const t = curTab(), c = t.term.cols, a = performance.now(); t.term.resize(c - 9, t.term.rows); const x = performance.now() - a; t.term.resize(c, t.term.rows); return [Math.round(x), t.term.buffer.active.length, t.tm.arr.length]; })()")
            S(r, "another width with a full buffer stays quick, and memory is bounded", ms[0] < 900 and ms[2] < ms[1] * 1.7 + 4000, ms)
            await js("curTab().term.scrollToBottom()")
        await W.step("A flood of output", s_flood)

        async def s_views(r):
            await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(core.tabs.open(dict(st.sessions[0]), PW), core.tabs.loop))
            await until(lambda: len(core.tabs.tabs) == 2 and all(t.status == "connected" for t in core.tabs.tabs.values()))
            await js("setView('grid')")
            await pg.wait_for_timeout(900)
            S(r, "side by side: each terminal has its own times, nothing is cut off", await js("[...document.querySelectorAll('.tw')].filter(w => w.offsetParent).every(w => w.querySelector('.lt') && w.querySelector('.xterm-screen').getBoundingClientRect().right <= w.getBoundingClientRect().right + 1)"))
            await pic("a_grid")
            await js("setView('tabs')")
            await put({"theme": "windows-light", "font_size": 20})
            m = await js("(() => { const l = document.querySelector('.tw.active .lt').getBoundingClientRect(), s = document.querySelector('.tw.active .xterm-screen').getBoundingClientRect(); return [Math.abs(l.top - s.top), Math.abs(l.height - s.height), s.left - l.right, document.querySelector('.tw.active .lt').scrollWidth <= document.querySelector('.tw.active .lt').clientWidth]; })()")
            S(r, "a larger font: each time stands beside its line and fits", m[0] < 1.5 and m[1] < 1.5 and 0 <= m[2] < 20 and m[3], m)
            await pic("a_light")
            await put({"theme": "dvsynq", "font_size": 14, "line_times": "off"})
            S(r, "off again: the margin is gone and the width is back", not await pg.locator(".tw.active .lt").count() and await js("getComputedStyle(document.querySelector('.tw.active .xterm')).paddingLeft") == "6px")
            await put({"line_times": "nonsense"})
            S(r, "a wrong word in the settings file means off", not await pg.locator(".tw.active .lt").count() and not await js("LineTimes.on()"))
        await W.step("Side by side, other fonts and themes, and off again", s_views)
        await b.close()
    stop()
    c = {k: sum(1 for s in W.steps if s["status"] == k) for k in ("PASS", "FAIL", "SKIP")}
    await evidence_shots(W.steps, W.shots, f"DVSynq {__version__}: times")
    (out / "ui_results.json").write_text(json.dumps({"title": f"DVSynq {__version__}: times", "steps": W.steps, "page_errors": errors, "counts": c, "started": time.strftime("%Y-%m-%d %H:%M"),
                                                     "platform": sys.platform, "version": __version__}, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"TIMES: {c}  page errors: {len(errors)} {errors[:3]}")
    return 1 if c["FAIL"] or errors else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="times_out")
    a = ap.parse_args()
    outp = Path(a.out)
    outp.mkdir(parents=True, exist_ok=True)
    sys.exit(asyncio.run(run(outp)))
