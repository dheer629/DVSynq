"""The MOP validator window: Memory (RAG), Documents, Word and other files, pasted text, a reference, reports, Brain. Real browser, real SSH.

    sudo bash tests/e2e/setup_sshd.sh && python tests/e2e/mopcheck_sweep.py --out mopcheck_out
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

from hold import held  # noqa: E402
from test_v155 import GOOD, WORD, cut, docx, with_step  # noqa: E402
os.environ.setdefault("DVSYNQ_UI", "minimal")                # the view of a new installation
from ui_sweep import PW, Sweep, evidence_shots  # noqa: E402
from dvsynq import __version__  # noqa: E402
from dvsynq.__main__ import _free_port, start_server  # noqa: E402

async def run(out: Path):
    from playwright.async_api import async_playwright
    W, loop = Sweep(out), asyncio.get_running_loop()
    data = tempfile.mkdtemp(prefix="dt_mopcheck_")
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
        dialogs: list[str] = []
        accept = [True]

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

        async def out_text():
            return await pg.inner_text(".mopcheck #mc-out")

        async def ready():
            return await until(lambda: js("!!document.querySelector('.mc-verdict,.mc-list,.mopcheck .fail-t') && !document.querySelector('.mopcheck .spinner')"))
        fx = out / "fixtures"
        fx.mkdir(parents=True, exist_ok=True)
        (fx / "Web restart.docx").write_bytes(docx(WORD))
        (fx / "upgrade & rollback.md").write_text(cut("Rollback"), "utf-8")
        (fx / "old.doc").write_bytes(b"\xd0\xcf\x11\xe0" + b"\0" * 600)
        core.kb.add_file("Upgrade web.md", GOOD.encode(), "MOP")
        core.kb.add_file("Restart web.md", with_step("kubectl –n shop delete pod <pod>\nrm -rf $DIR/").replace("Upgrade the web shop", "Restart the web shop").encode(), "MOP")
        core.kb.add_file("notes.txt", b"Notes about the shop\nuptime -p\n")
        (st.root / "documents").mkdir(exist_ok=True)
        (st.root / "documents" / "MOP-1_Move.md").write_text(cut("Verification"), "utf-8")
        ran = A.bytes_out + B.bytes_out

        async def s_memory(r):
            await js("mopCheck()")
            await pg.wait_for_selector("#mc-doc")
            o = await js("[...document.querySelectorAll('#mc-doc optgroup')].map(g => [g.label, g.children.length])")
            S(r, "Memory, Documents and other files can be chosen", o == [["Procedures in Memory", 2], ["Documents", 1], ["Other files in Memory", 1]], o)
            S(r, "without a result the buttons wait", await js("[...document.querySelectorAll('.mopcheck .mf button')].every(b => b.disabled)"))
            await pic("a_start")
            await pg.select_option("#mc-doc", "user:MOP/Restart web.md")
            await ready()
            t = await out_text()
            S(r, "a bad procedure from Memory: not ready", "Not ready" in t and all(x in t for x in ("Characters that a shell does not understand", "Value still to be filled in", "Variable that is never set", "Can delete the whole system")), t[:600])
            S(r, "the corrected characters are offered", "kubectl -n shop delete pod <pod>" in t)
            await pic("b_bad")
            await pg.select_option("#mc-doc", "user:MOP/Upgrade web.md")
            await until(lambda: js("document.querySelector('.mc-verdict.ok') !== null"))
            S(r, "a good procedure: no problem found, all 8 parts present", "No problem found" in await out_text() and await pg.locator(".mc-secs .has").count() == 8, await out_text())
            S(r, "similar procedures of Memory are named", "Similar in Memory" in await out_text() and "Restart the web shop" in await out_text())
            await pic("c_good")
            await pg.select_option("#mc-doc", "*")
            await until(lambda: js("document.querySelectorAll('.mc-list tr[data-i]').length === 2"))
            S(r, "all procedures at once, each with its result", "Not ready" in await out_text() and "No problem found" in await out_text(), await out_text())
            await pic("d_all")
            await pg.locator(".mc-list tr[data-i]").filter(has_text="Restart the web shop").click()
            S(r, "one click opens the details, and back again", "Not ready" in await pg.inner_text(".mc-verdict"))
            await pg.click("[data-back]")
            S(r, "the list is back", await pg.locator(".mc-list").count() == 1)
        await W.step("Check a MOP: from Memory (RAG)", s_memory)

        async def s_details(r):
            await pg.select_option("#mc-doc", "user:MOP/Restart web.md")
            await until(lambda: js("document.querySelector('.mc-verdict.error') !== null"))
            n = await pg.locator(".mc-f").count()
            await pg.click("button.mc-n.error")
            m = await pg.locator(".mc-f").count()
            S(r, "only the points to fix", 0 < m < n and await pg.locator(".mc-f.warn").count() == 0, (m, n))
            await pg.click("button.mc-n.error")
            line = await pg.locator(".mc-f .mc-line").first.get_attribute("data-line")
            await pg.locator(".mc-f .mc-line").first.click()
            hl = await js("[document.querySelector('.mc-doc .hl')?.dataset.n, document.querySelector('.mc-doc').open]")
            S(r, "the line number shows the line in the document", hl == [line, True], hl)
            await pic("a_line")
            await pg.click(".mc-cmds summary")
            t = await pg.inner_text(".mc-cmds table")
            S(r, "all commands in order with their colour", "NOT SAFE" in t and "SAFE" in t and "DELETES" in t, t[:300])
            await pic("b_commands")
            await pg.locator(".mc-fix [data-copy]").first.click()
            S(r, "the correction is on the clipboard", await until(lambda: js("navigator.clipboard.readText().then(t => t.startsWith('kubectl -n shop'))"), 5), await js("navigator.clipboard.readText()"))
            await pg.click(".mopcheck .mf button:has-text('Copy report')")
            await until(lambda: js("navigator.clipboard.readText().then(t => t.startsWith('# MOP check'))"))
            rep = await js("navigator.clipboard.readText()")
            S(r, "the report is Markdown with findings and commands", "### Must be fixed" in rep and "### Commands in order" in rep, rep[:300])
            await pg.click(".mopcheck .mf button:has-text('Save report')")
            await until(lambda: js("[...document.querySelectorAll('.toast')].some(t => t.textContent.includes('MOP_check'))"))
            path = await js("[...document.querySelectorAll('.toast')].map(t => t.textContent.match(/Saved (.*?\\.md)/)?.[1]).find(Boolean)")
            S(r, "the report is saved in Downloads", Path(path).is_file() and "MOP check" in Path(path).read_text("utf-8-sig"), path)
            Path(path).unlink()
        await W.step("Check a MOP: details, lines, commands, report", s_details)

        async def s_files(r):
            async with pg.expect_file_chooser() as fc:
                await pg.click("#mc-attach")
            await (await fc.value).set_files([str(fx / "Web restart.docx"), str(fx / "upgrade & rollback.md"), str(fx / "old.doc")])
            await until(lambda: js("document.querySelectorAll('.mc-list tr[data-i]').length === 3"))
            t = await out_text()
            S(r, "three attached files, one that cannot be read says what to do", "Restart of the web service" in t and "Upgrade the web shop" in t and "Save it as .docx" in t, t)
            await pic("a_files")
            await pg.locator(".mc-list tr[data-i]").filter(has_text="Restart of the web service").click()
            t = await out_text()
            S(r, "Word: sections and commands without any markup", "step 3 comes after step 1" in t and "Rollback without a command" in t, t[:500])
            await pic("b_word")
            await pg.click("[data-back]")
            await pg.locator(".mc-list tr[data-i]").filter(has_text="Upgrade the web shop").click()
            S(r, "Markdown: the missing rollback", "No rollback" in await out_text())
            (fx / "upgrade & rollback.md").write_text(GOOD, "utf-8")
            await js("(() => { const d = new DataTransfer(); d.items.add(new File([%s], 'dropped.md')); const b = document.querySelector('.mopcheck'); for (const t of ['dragover', 'drop']) b.dispatchEvent(new DragEvent(t, { bubbles: true, cancelable: true, dataTransfer: d })); })()" % json.dumps(GOOD))
            await until(lambda: js("document.querySelector('.mc-verdict.ok') !== null"))
            S(r, "a dropped file", "No problem found" in await out_text(), await out_text())
            await pg.click("#mc-paste")
            await pg.fill("#mc-text", cut("Verification"))
            await pg.click("#mc-go")
            await until(lambda: js("document.querySelector('.mc-verdict.error') !== null"))
            S(r, "pasted text", "No check after the change" in await out_text())
            S(r, "nothing of these files is kept", not [f for f in core.kb.list_docs() if "restart.docx" in f["doc"].lower() or "dropped" in f["doc"]] and not core.attachments.index)
        await W.step("Check a MOP: attached, dropped and pasted", s_files)

        async def s_ref(r):
            await pg.select_option("#mc-ref", "user:MOP/Upgrade web.md")
            await until(lambda: js("document.querySelector('.mopcheck').innerText.includes('Compared with')"))
            t = await out_text()
            S(r, "compared with an approved procedure: its command is missing here", "4 of 5 commands the same" in t and "Command of the reference is missing" in t and "rollout status" in t, t[:700])
            await pic("a_reference")
            await W.close_modal()
            await js("showPanel('docs')")
            await pg.wait_for_selector("[data-check]")
            await pg.click("[data-check]")
            await until(lambda: js("document.querySelector('.mc-verdict.error') !== null"))
            S(r, "the button of a document checks it", "No check after the change" in await out_text())
            await W.close_modal()
            await js("showPanel('kb')")
            await pg.fill("#kb-q", "Restart the web shop")
            await pg.locator(".kbhit").filter(has_text="Restart").first.click()
            await pg.click(".mf button:has-text('Check as MOP')")
            await until(lambda: js("document.querySelector('.mopcheck .mc-verdict') !== null"))
            S(r, "the same from a file open in Memory", "Not ready" in await out_text())
            await W.close_modal()
        await W.step("Check a MOP: reference, Documents and Memory panels", s_ref)

        async def s_brain(r):
            await js("window.__asked = []; window.__real = askAgent; askAgent = async (t) => { __asked.push([t, S.pending.map(p => p.name)]); S.pending = []; return true; }; 0")
            await js("mopCheck('user:MOP/Restart web.md')")
            await until(lambda: js("document.querySelector('.mc-verdict') !== null"))
            await pg.click(".mopcheck .mf button:has-text('Review with Brain')")
            await until(lambda: js("__asked.length === 1"))
            a = (await js("__asked"))[0]
            S(r, "Brain gets the document by name, and is told to run nothing", 'doc "user:MOP/Restart web.md"' in a[0] and "Do not run any command" in a[0] and a[1] == [], a)
            await js("mopCheck()")
            await pg.click("#mc-paste")
            await pg.fill("#mc-text", GOOD)
            await pg.click("#mc-go")
            await until(lambda: js("document.querySelector('.mc-verdict') !== null"))
            await pg.click(".mopcheck .mf button:has-text('Review with Brain')")
            await until(lambda: js("__asked.length === 2"))
            a = (await js("__asked"))[1]
            S(r, "pasted text goes along as an attachment", "the attached file" in a[0] and a[1] == ["pasted_mop.txt"], a)
            await js("askAgent = __real; setAi(false)")
            await pg.wait_for_timeout(600)
            await js("mopCheck('user:MOP/Restart web.md')")
            await until(lambda: js("document.querySelector('.mc-verdict') !== null"))
            S(r, "with AI off everything works, only the Brain button is gone", "Not ready" in await out_text() and await pg.locator(".mopcheck .mf button:has-text('Brain')").count() == 0)
            await pg.set_viewport_size({"width": 760, "height": 600})
            await js("setTheme('windows-light', 'auto')")
            S(r, "it fits a small window", await js("(() => { const x = document.querySelector('.mopcheck').getBoundingClientRect(), m = document.querySelector('.mopcheck .mb'); return x.left >= 0 && x.right <= innerWidth && x.bottom <= innerHeight && m.scrollWidth <= m.clientWidth + 1; })()"))
            await pic("a_small")
            await pg.set_viewport_size({"width": 1600, "height": 940})
            await js("setTheme('dvsynq', 'auto'); setAi(true)")
            await W.close_modal()
            S(r, "no command was sent to a terminal in the whole test", A.bytes_out + B.bytes_out == ran)
        await W.step("Check a MOP: Brain review, without AI, small window", s_brain)
        await b.close()
    stop()
    res = {"title": f"DVSynq {__version__}: MOP validator", "steps": W.steps, "page_errors": errors,
           "counts": {k: sum(1 for s in W.steps if s["status"] == k) for k in ("PASS", "FAIL", "SKIP")},
           "started": time.strftime("%Y-%m-%d %H:%M:%S"), "platform": sys.platform}
    await evidence_shots(W.steps, W.shots, res["title"])
    (out / "ui_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"\nMOPCHECK: {res['counts']}  page errors: {len(errors)} {errors[:3]}")
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="mopcheck_out")
    res = asyncio.run(run(Path(ap.parse_args().out)))
    sys.exit(1 if res["counts"]["FAIL"] or res["page_errors"] else 0)
