"""Screenshots and chat export in a real browser with real SSH terminals. Saved pictures are read back with OCR.

    sudo bash tests/e2e/setup_sshd.sh && python tests/e2e/capture_sweep.py --out capture_out
"""
from __future__ import annotations

import argparse
import asyncio
import io
import json
import shutil
import sys
import tempfile
import time
import zipfile
from pathlib import Path

from aiohttp import web
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
for d in (ROOT / "tests", Path(__file__).resolve().parent, ROOT):
    sys.path.insert(0, str(d))

from hold import held  # noqa: E402
from test_agent_chat import Model  # noqa: E402
from ui_sweep import PW, Sweep  # noqa: E402
from dvsynq import __version__, ocr  # noqa: E402
from dvsynq.__main__ import _free_port, start_server  # noqa: E402


def read(p) -> str:
    im = Image.open(p).convert("RGB")                       # OCR mixes up O and 0, and skips very flat pictures
    big = Image.new("RGB", (im.width, max(im.height, 900)), im.getpixel((im.width - 5, im.height - 5)))
    big.paste(im, (0, 0))
    buf = io.BytesIO()
    big.save(buf, "PNG")
    return "".join(ocr.image_text(buf.getvalue()).split()).lower().replace("0", "o")


async def run(out: Path):
    from playwright.async_api import async_playwright
    model, started = Model([]), time.strftime("%Y-%m-%d %H:%M:%S")
    app = web.Application()
    app.router.add_post("/v1/chat/completions", model.chat)
    runner = web.AppRunner(app, shutdown_timeout=0.1)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    url = f"http://127.0.0.1:{site._server.sockets[0].getsockname()[1]}/v1"
    W = Sweep(out)
    core, link, _, stop = await asyncio.get_running_loop().run_in_executor(None, start_server, _free_port(), tempfile.mkdtemp(prefix="dt_cap_"))
    st, W.core, S = core.store, core, W.chk
    st.update_settings({"ai": {"provider": "custom", "base_url": url, "model": "m", "stream": False}})
    async with async_playwright() as p:
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        b = await (p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch())
        ctx = await held(await b.new_context(viewport={"width": 1500, "height": 900}))
        await ctx.grant_permissions(["clipboard-read", "clipboard-write"])
        W.pg = pg = await ctx.new_page()
        errors: list[str] = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.on("dialog", lambda d: asyncio.ensure_future(d.accept()))
        await pg.goto(link)
        await pg.wait_for_timeout(1000)
        tabs = []
        for n in ("ALPHA", "BRAVO"):
            s = st.upsert_session({"name": n, "host": "127.0.0.1", "port": 2222, "username": "opsuser", "auth": "password", "save_password": True}, PW)
            tabs.append(await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(core.tabs.open(dict(s), PW), core.tabs.loop)))
        await pg.wait_for_timeout(1500)
        A, B = tabs

        def type_in(t, c):
            core.tabs.loop.call_soon_threadsafe(core.tabs.write, t, c + "\n")
        type_in(A, "clear; seq 1 80; echo LONDON SERVER READY; echo address 10.20.30.40 user ops@london-web")
        type_in(B, r"clear; printf '\033[41;97m RED ALERT \033[0m\n'; echo OSLO SERVER READY")
        await pg.wait_for_timeout(1500)
        await W.js(f"activate('{A.id}')")

        async def saved():
            t = pg.locator(".toast", has_text="Saved").last
            await t.wait_for(timeout=15000)
            txt = await t.inner_text()
            await W.js("document.querySelectorAll('.toast').forEach(t => t.remove())")
            return Path(txt.split("Saved: ", 1)[1].rsplit(" open", 1)[0].strip()) if "Saved: " in txt else txt

        async def s_one(r):
            await pg.click(".tw.active .xterm")
            await pg.keyboard.press("Control+Shift+J")
            await pg.wait_for_selector(".shots figure")
            S(r, "Ctrl+Shift+J takes the current terminal and opens the gallery", await pg.locator(".shots figure.on").count() == 1)
            await pg.click(".mf >> text=Save to Downloads")
            f = await saved()
            t = read(f)
            S(r, "the picture has the terminal's text, name and address", all(x in t for x in ("londonserverready", "alpha", "opsuser@127.o.o.1", "1o.2o.3o.4o")), t[:300])
            S(r, "only the visible part: line 5 scrolled away", Image.open(f).height < 900 * 2.2)
            shutil.copy(f, W.shots / f"S{W.n:02d}a_saved.png")
            f.unlink()
        await W.step("Screenshot of the current terminal", s_one)

        async def s_mask(r):
            await pg.check("#sh-mask")
            await pg.wait_for_timeout(300)
            await pg.click(".mf >> text=Save to Downloads")
            f = await saved()
            t = read(f)
            S(r, "IP address and user@host are gone, the rest stays", "2o.3o" not in t and "ops@london" not in t and "opsuser@" not in t and "londonserverready" in t, t[-200:])
            shutil.copy(f, W.shots / f"S{W.n:02d}a_masked.png")
            f.unlink()
            await pg.uncheck("#sh-mask")
            await pg.click(".shots .pic")
            await pg.wait_for_selector(".shotedit canvas")
            bx = await pg.locator(".shotedit canvas").bounding_box()
            await pg.mouse.move(bx["x"] + 5, bx["y"] + 60)
            await pg.mouse.down()
            await pg.mouse.move(bx["x"] + 300, bx["y"] + 200)
            await pg.mouse.up()
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}b_blackout.png"))
            await pg.click(".shotedit .mf >> text=Done")
            await pg.click(".mf >> text=Save to Downloads")
            f = await saved()
            im = Image.open(f).convert("RGB")
            k = im.width / bx["width"]
            S(r, "blacked-out part is really black in the file", im.crop((int(12 * k), int(70 * k), int(290 * k), int(190 * k))).getextrema() == ((0, 0),) * 3)
            f.unlink()
            await pg.click("[data-clear]")
            await W.close_modal()
        await W.step("Hide addresses, black out a part", s_mask)

        async def s_all(r):
            await pg.click('#typebar [data-type="shot"]')
            await pg.wait_for_timeout(200)
            menu = await pg.inner_text("#ctxmenu")
            S(r, "camera menu: this terminal, earlier output, all tabs, window", all(x in menu for x in ("This terminal", "earlier output", "All tabs (2)", "whole DVSynq window")), menu)
            await pg.click("#ctxmenu >> text=All tabs")
            await pg.wait_for_selector(".shots figure >> nth=1")
            S(r, "one picture per tab, without switching tabs", await pg.locator(".shots figure").count() == 2 and await W.active() == A.id)
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_gallery.png"))
            before = set(Path.home().glob("**/Downloads/dvsynq_screen_*")) | set(Path.home().glob("dvsynq_screen_*"))
            await pg.click(".mf >> text=Save to Downloads")
            msg = await saved()
            new = sorted((set(Path.home().glob("**/Downloads/dvsynq_screen_*")) | set(Path.home().glob("dvsynq_screen_*"))) - before)
            S(r, "both are saved", len(new) == 2 and "2 pictures" in str(msg), [msg, new])
            t = {f.name.split("_")[2]: read(f) for f in new}
            S(r, "the background tab's own text is in its picture", "osloserverready" in t.get("BRAVO", "") and "londonserverready" in t.get("ALPHA", ""), t)
            br = next(f for f in new if "BRAVO" in f.name)
            shutil.copy(br, W.shots / f"S{W.n:02d}b_background_tab.png")
            px = Image.open(br).convert("RGB").getcolors(1 << 24)
            S(r, "terminal colours are kept (red background)", any(n > 500 and c[0] > 150 and c[1] < 110 and c[2] < 140 for n, c in px))
            [f.unlink() for f in new]
            await pg.click(".mf >> text=Save as PDF")
            f = await saved()
            from pypdf import PdfReader
            S(r, "one PDF with a page per tab", len(PdfReader(str(f)).pages) == 2)
            f.unlink()
            await pg.click(".mf >> text=Attach to Brain")
            await pg.wait_for_timeout(600)
            S(r, "Attach to Brain puts them in the message box, not sent", await W.js("S.pending.length") == 2 and not core.agent.busy)
            await W.js("S.pending.length = 0; renderPending(); SHOTS.length = 0")
        await W.step("Screenshots of all tabs: PNG, PDF, attach", s_all)

        async def s_earlier(r):
            await W.js("shoot('earlier')")
            await pg.wait_for_selector(".shots figure")
            h = await W.js("SHOTS[0].canvas.height / 2")
            S(r, "earlier output is in the picture (80 lines and more)", h > 80 * 14, h)
            await pg.locator(".mf button", has_text="Copy").click()
            await pg.wait_for_selector(".toast >> text=Picture copied")
            S(r, "Copy puts a picture on the clipboard", True)
            await W.js("SHOTS.length = 0")
            await W.close_modal()
        await W.step("Terminal with earlier output, copy", s_earlier)

        # ------------------------------------------------------------------ export
        async def ask(q, c, a):
            model.script = [{"calls": [("run_command", {"command": c, "tab": A.id, "summary": f"WHAT {c}", "reason": f"WHY {c}"})]}, {"content": a}]
            await pg.fill("#agent-input", q)
            await pg.press("#agent-input", "Enter")
            await pg.click(".approval [data-ok='1']:not([data-scope])")
            for _ in range(100):
                if not core.agent.busy:
                    break
                await asyncio.sleep(0.1)
            await pg.wait_for_timeout(400)

        async def s_export(r):
            await W.js("showPanel('agent')")
            await ask("First question", "echo CMD_ONE", "ANSWER_ONE")
            await ask("Follow up", "echo CMD_TWO", "ANSWER_TWO")
            await pg.click("#agent-reset")
            await pg.wait_for_timeout(500)
            await ask("Other chat", "echo CMD_THREE", "ANSWER_THREE")
            await pg.click("#agent-export")
            await pg.click("#ctxmenu >> text=Export…")
            await pg.wait_for_selector(".xp")
            S(r, "the window offers this chat, chosen chats and all chats", "All chats (2)" in await pg.inner_text(".xp"), await pg.inner_text(".xp"))
            await pg.check("[name=xs][value=all]")
            await pg.click("[data-pre=cmd]")
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_export.png"))
            await pg.click(".mf .btn.primary")
            f = await saved()
            t = f.read_text(encoding="utf-8")
            S(r, "all chats, only commands and summaries", all(x in t for x in ("echo CMD_ONE", "echo CMD_TWO", "echo CMD_THREE", "WHAT echo CMD_ONE", "WHY echo CMD_THREE", "Prints text")) and "ANSWER" not in t, f.name)
            f.unlink()
            pg2 = await ctx.new_page()
            await pg2.set_content(t)
            await pg2.screenshot(path=str(W.shots / f"S{W.n:02d}b_export_html.png"))
            await pg2.close()
            await W.js("exportChats('all')")
            await pg.wait_for_selector(".xp")
            S(r, "the chosen sections are remembered", not await pg.is_checked(".xp-p[value=messages]") and await pg.is_checked(".xp-p[value=steps]"))
            await pg.click("[data-pre=all]")
            await pg.select_option("#xp-f", "md")
            await pg.check("#xp-b")
            await pg.click(".mf .btn.primary")
            f = await saved()
            z = zipfile.ZipFile(f)
            S(r, "one file per chat in a ZIP", len(z.namelist()) == 2 and any("ANSWER_TWO" in z.read(n).decode() for n in z.namelist()), z.namelist())
            z.close()
            f.unlink()
        await W.step("Export all chats, chosen sections, ZIP", s_export)

        async def s_pick(r):
            await pg.click("#agent-history")
            await pg.click(".mf >> text=Export chats")
            await pg.wait_for_selector("#xp-list:not(.hidden)")
            for x in await pg.locator("#xp-list input").all():
                await x.uncheck()
            await pg.locator("#xp-list label", has_text="First question").locator("input").check()
            await pg.click(".mf .btn.primary")
            f = await saved()
            t = f.read_text(encoding="utf-8")
            S(r, "from Conversations: only the chosen chat", "First question" in t and "Other chat" not in t)
            f.unlink()
            await W.close_modal()
            await pg.locator(".msg.user").last.hover()
            await pg.locator(".msg.user [data-exp]").last.click()
            await pg.wait_for_selector("[name=xs][value=turn]")
            S(r, "⇩ on a message offers only this question", await pg.is_checked("[name=xs][value=turn]"))
            await pg.locator(".mf button", has_text="Copy").click()
            await pg.wait_for_selector(".toast >> text=Copied")
            await W.close_modal()
        await W.step("Export chosen chats and a single question", s_pick)
        # ------------------------------------------------------------------ terminal output
        D = Path(tempfile.mkdtemp(prefix="dt_logs_"))

        async def s_terminals(r):
            await pg.click('#typebar [data-type="textout"]')
            await pg.wait_for_selector("#xt-list")
            S(r, "every open terminal is listed and chosen", await pg.locator("#xt-list input:checked").count() == 2)
            await pg.click(".mf .btn.primary")
            f = await saved()
            t = f.read_bytes().decode("utf-8")
            S(r, "all terminals in one .log, each with a heading", f.suffix == ".log" and all(x in t for x in ("LONDON SERVER READY", "OSLO SERVER READY", "ALPHA · opsuser@127.0.0.1", "BRAVO · opsuser@127.0.0.1")))
            S(r, "earlier output is included (line 1 of 80)", "\r\n1\r\n2\r\n3\r\n" in t)
            f.unlink()
            await W.js("exportTerminals()")
            await pg.check("[name=xs2][value=each]")
            await pg.check("[name=xw][value=file]")
            S(r, "separate files ask for a folder", "folder" in await pg.inner_text(".xw") and not await pg.is_visible(".xw-a"))
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_terminals.png"))
            await pg.fill("#xw-path", str(D))
            await pg.check("#xt-m")
            await pg.click(".mf .btn.primary")
            await pg.wait_for_selector(".toast >> text=Saved 2 files")
            fs = {p.name.split("_")[1]: p.read_text(encoding="utf-8") for p in D.glob("*.log")}
            S(r, "one file per terminal, each with its own output", set(fs) == {"ALPHA", "BRAVO"} and "LONDON" in fs["ALPHA"] and "LONDON" not in fs["BRAVO"] and "OSLO" in fs["BRAVO"], list(fs))
            S(r, "addresses hidden", "10.20.30.40" not in fs["ALPHA"] and "opsuser@" not in "".join(fs.values()) and "address █" in fs["ALPHA"])
        await W.step("Terminal output: one file, separate files", s_terminals)

        async def s_log(r):
            log = D / "shift.log"
            log.write_text("08:00 shift started")
            await W.js("exportTerminals()")
            await pg.uncheck("#xt-m")
            await pg.check("[name=xs2][value=one]")
            await pg.click("[data-cur]")
            await pg.fill("#xt-n", "3")
            await pg.check("[name=xt][value=last]")
            await pg.check("[name=xw][value=append]")
            await pg.fill("#xw-path", str(log))
            await pg.click(".mf .btn.primary")
            await pg.wait_for_selector(".toast >> text=Added to")
            t = log.read_text(encoding="utf-8")
            S(r, "added to the end of a log file, only the current terminal, only the last lines", t.startswith("08:00 shift started\n") and "BRAVO" not in t and "ALPHA" in t and "\n70\n" not in t, t[-300:])
            await W.js("document.querySelectorAll('.toast').forEach(t => t.remove())")
            await pg.click("#agent-export")
            await pg.click("#ctxmenu >> text=Add this chat to a log file")
            await pg.wait_for_selector("#xw-path")
            S(r, "the last log file is offered again", await pg.input_value("#xw-path") == str(log))
            await pg.click("[data-pre=all]")
            await pg.click(".mf .btn.primary")
            await pg.wait_for_selector(".toast >> text=Added to")
            t2 = log.read_text(encoding="utf-8")
            S(r, "the chat follows as plain text", t2.startswith(t) and "ANSWER_THREE" in t2 and "echo CMD_THREE" in t2 and "<html" not in t2 and "**" not in t2)
            f = D / "chat.md"
            f.write_text("OLD")
            await W.js("exportChats('this')")
            await pg.check("[name=xw][value=file]")
            await pg.fill("#xw-path", str(f))
            await pg.click(".mf .btn.primary")                   # the test accepts the "Replace it?" question
            await pg.wait_for_selector(".toast >> text=chat.md")
            S(r, "a file of my choice, replaced after a question, format from its name", f.read_text(encoding="utf-8").startswith("# Other chat"))
            await W.js("document.querySelectorAll('.toast').forEach(t => t.remove())")
            await W.js("window.__c = ''; clipWrite = async t => { window.__c = t; }")
            await pg.click("#agent-export")
            await pg.click("#ctxmenu >> text=Copy whole chat to the clipboard")
            await pg.wait_for_selector(".toast >> text=Chat copied")
            S(r, "whole chat on the clipboard", "ANSWER_THREE" in await W.js("window.__c"))
            await W.js("exportTerminals()")
            await pg.click("[data-all]")
            await pg.check("[name=xt][value=all]")
            await pg.click(".mf >> text=Copy to clipboard")
            await pg.wait_for_selector(".toast >> text=output of 2 terminals")
            c = await W.js("window.__c")
            S(r, "output of all terminals on the clipboard", "LONDON SERVER READY" in c and "OSLO SERVER READY" in c)
            await W.close_modal()
        await W.step("Add to a log file, choose a file, copy", s_log)
        await b.close()
    stop()
    await runner.cleanup()
    tot = {k: sum(1 for s in W.steps if s["status"] == k) for k in ("PASS", "FAIL", "SKIP")}
    (out / "ui_results.json").write_text(json.dumps({"version": __version__, "started": started, "title": f"DVSynq {__version__}: screenshots and chat export", "platform": sys.platform, "steps": W.steps, "counts": tot, "page_errors": errors}, indent=1, default=str), encoding="utf-8")
    print("CAPTURE:", tot, " page errors:", len(errors), errors[:3])
    return 1 if tot["FAIL"] or errors else 0

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="capture_out")
    a = ap.parse_args()
    Path(a.out).mkdir(parents=True, exist_ok=True)
    sys.exit(asyncio.run(run(Path(a.out))))
