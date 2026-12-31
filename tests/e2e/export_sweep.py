"""Every kind of screenshot and export, in every configured type and to every place. Each file is opened and read back.

    sudo bash tests/e2e/setup_sshd.sh && python tests/e2e/export_sweep.py --out export_out
"""
from __future__ import annotations

import argparse
import asyncio
import io
import itertools
import json
import re
import shutil
import subprocess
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
from capture_sweep import read  # noqa: E402
from test_agent_chat import Model  # noqa: E402
from ui_sweep import PW, Sweep  # noqa: E402
from dvsynq import __version__  # noqa: E402
from dvsynq.__main__ import _free_port, start_server  # noqa: E402

SECTIONS = {"messages": "ANSWER_ONE", "commands": "echo CMD_ONE", "summaries": "WHY_ONE", "steps": "Prints text", "results": "RESULT_2_ONE"}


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
    core, link, _, stop = await asyncio.get_running_loop().run_in_executor(None, start_server, _free_port(), tempfile.mkdtemp(prefix="dt_exp_"))
    st, W.core, S = core.store, core, W.chk
    st.update_settings({"ai": {"provider": "custom", "base_url": url, "model": "m", "stream": False}})
    async with async_playwright() as p:
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        flags = ["--no-sandbox", "--auto-accept-this-tab-capture", "--auto-select-tab-capture-source-by-title=DVSynq"]
        b = await (p.chromium.launch(executable_path=chrome, args=flags) if chrome else p.chromium.launch(args=flags))
        ctx = await held(await b.new_context(viewport={"width": 1500, "height": 900}, accept_downloads=True))
        await ctx.grant_permissions(["clipboard-read", "clipboard-write"])
        W.pg = pg = await ctx.new_page()
        errors: list[str] = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.on("dialog", lambda d: asyncio.ensure_future(d.accept()))
        await pg.goto(link)
        await pg.wait_for_timeout(1000)
        js, tabs = pg.evaluate, []
        for n in ("LONDON", "OSLO", "DUBLIN"):
            s = st.upsert_session({"name": n, "folder": "Shop", "host": "127.0.0.1", "port": 2222, "username": "opsuser", "auth": "password", "save_password": True}, PW)
            tabs.append(await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(core.tabs.open(dict(s), PW), core.tabs.loop)))
        await pg.wait_for_timeout(1500)
        for t, name in zip(tabs, ("LONDON", "OSLO", "DUBLIN")):
            core.tabs.loop.call_soon_threadsafe(core.tabs.write, t, f"clear; for i in $(seq 101 180); do echo {name} LINE $i; done; echo {name} address 10.20.30.40 END{name}\n")
        await pg.wait_for_timeout(1800)
        A, B, C = tabs
        await js(f"activate('{A.id}')")
        D = Path(tempfile.mkdtemp(prefix="dt_expfiles_"))

        async def clear_toasts():
            await js("document.querySelectorAll('.toast').forEach(t => t.remove())")

        async def saved(many=False):
            t = pg.locator(".toast", has_text="Saved").last
            await t.wait_for(timeout=20000)
            txt = await t.inner_text()
            await clear_toasts()
            return txt if many else Path(txt.split("Saved: ", 1)[1].rsplit(" open", 1)[0].strip())

        from dvsynq.transfer import places
        DL = Path(places().get("Downloads") or Path.home())

        def new_since(t0, ext):
            return sorted(f for f in DL.glob(f"dvsynq_*.{ext}") if f.stat().st_mtime >= t0)

        async def pic(name):
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}{name}.png"))

        # =============================================================== screenshots
        async def take(kind):
            await js("SHOTS.length = 0")
            await js("document.querySelectorAll('.overlay [data-close]').forEach(b => b.click())")
            await pg.click(".tw.active .xterm")
            if kind == "tab":
                await pg.keyboard.press("Control+Shift+J")
            elif kind == "all":
                await pg.keyboard.press("Control+Shift+F10")
            elif kind == "window":
                await pg.keyboard.press("Control+Shift+F11")
            else:
                if kind == "checked":
                    await js(f"S.tabs.forEach((t, id) => {{ t.sel = id !== '{C.id}'; }}); renderTabbar()")
                await pg.click('#typebar [data-type="shot"]')
                await pg.click(f"#ctxmenu >> text={'Checked tabs (2)' if kind == 'checked' else 'This terminal with earlier output'}")
            await pg.wait_for_selector(".shots figure", timeout=15000)

        WANT = {"tab": ["LONDON"], "earlier": ["LONDON"], "all": ["LONDON", "OSLO", "DUBLIN"], "checked": ["LONDON", "OSLO"], "window": ["window"]}

        def right(kind, texts):
            """Does the text that was read from the pictures belong to this kind of screenshot?"""
            names = [n.lower().replace("0", "o") for n in WANT[kind]]
            if len(texts) != len(names):
                return f"{len(texts)} pictures"
            for n, t in zip(names, texts):
                if kind == "window":                         # of the short words File and Edit, side by side, the text recognition sometimes misses one
                    if not ("file" in t or "edit" in t) or not all(x in t for x in ("session", "help", "layouts", "memory", "endlondon", "londonline")):
                        return t[:300]
                    continue
                n = n.replace("0", "o")
                if f"end{n}" not in t:
                    return f"{n}: {t[-200:]}"
                if (f"{n}line1o1" in t) != (kind == "earlier"):
                    return f"{n}: earlier output wrong"
            return ""

        async def s_shots(r):
            for kind in WANT:
                await take(kind)
                if kind == "all":
                    await pic("a_gallery")
                t0 = time.time() - 1
                await pg.click(".mf >> text=Save to Downloads")
                await saved(many=True)
                fs = new_since(t0, "png")
                order = sorted(fs, key=lambda f: next((i for i, n in enumerate(WANT[kind]) if n in f.name), 9))
                why = right(kind, [read(f) for f in order])
                S(r, f"{kind}: PNG, {len(fs)} file(s), read back", not why and all(f.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n" for f in fs), why)
                [f.unlink() for f in fs]
                t0 = time.time() - 1
                await pg.click(".mf >> text=Save as PDF")
                await saved()
                f = new_since(t0, "pdf")[-1]
                pages = D / f"pdf_{kind}"
                pages.mkdir()
                subprocess.run(["pdftoppm", "-r", "144", "-png", str(f), str(pages / "p")], check=True)
                why = right(kind, [read(x) for x in sorted(pages.iterdir())])
                S(r, f"{kind}: PDF with one page per picture, read back", not why, why)
                f.unlink()
                if len(WANT[kind]) == 1:
                    await js("navigator.clipboard.writeText('old')")
                    await pg.locator(".mf button", has_text=re.compile("^Copy$")).click()
                    await pg.wait_for_selector(".toast >> text=Picture copied")
                    data = await js("""navigator.clipboard.read().then(async i => { const t = i[0].types.find(x => x === 'image/png'); if (!t) return null;
                        const b = new Uint8Array(await (await i[0].getType(t)).arrayBuffer()); let s = ''; for (let k = 0; k < b.length; k += 32768) s += String.fromCharCode(...b.subarray(k, k + 32768)); return btoa(s); })""")
                    import base64
                    f = D / f"clip_{kind}.png"
                    f.write_bytes(base64.b64decode(data or ""))
                    why = right(kind, [read(f)]) if data else "no picture on the clipboard"
                    S(r, f"{kind}: the picture is really on the clipboard", not why, why)
                    await clear_toasts()
                else:
                    await pg.locator(".mf button", has_text=re.compile("^Copy$")).click()
                    S(r, f"{kind}: Copy asks for one picture", await pg.locator(".toast >> text=Choose one picture").count() == 1)
                    await clear_toasts()
                await js("S.pending = []")
                await pg.click(".mf >> text=Attach to Brain")
                for _ in range(50):
                    if await js("S.pending.length") == len(WANT[kind]):
                        break
                    await asyncio.sleep(0.1)
                S(r, f"{kind}: attached to the chat, not sent", await js("S.pending.length") == len(WANT[kind]) and not core.agent.busy, await js("S.pending.map(p => p.name)"))
                await js("S.pending = []; typeof renderAtts === 'function' && renderAtts()")
            await js("S.tabs.forEach(t => { t.sel = false; }); renderTabbar()")
        await W.step("Screenshots: 5 kinds x PNG, PDF, clipboard, chat", s_shots)

        async def s_shotopts(r):
            for names, mask in itertools.product((True, False), (True, False)):
                await take("tab")
                await pg.set_checked("#sh-names", names)
                await pg.set_checked("#sh-mask", mask)
                await pg.wait_for_timeout(300)
                await pg.click(".mf >> text=Save to Downloads")
                f = await saved()
                t = read(f)
                S(r, f"name and time {'on' if names else 'off'}, addresses {'hidden' if mask else 'visible'}", ("opsuser@127" in t) == (names and not mask) and ("1o.2o.3o.4o" in t) == (not mask) and "endlondon" in t, t[-250:])
                f.unlink()
            await pg.set_checked("#sh-names", True)
            await pg.set_checked("#sh-mask", False)
            await js("document.querySelectorAll('.overlay [data-close]').forEach(b => b.click())")
            for th in ("windows-light", "dvsynq"):
                await js(f"setTheme('{th}')")
                await pg.wait_for_timeout(500)
                await take("tab")
                await pg.click(".mf >> text=Save to Downloads")
                f = await saved()
                im = Image.open(f).convert("L")
                light = im.getpixel((im.width - 6, im.height - 6)) > 128
                S(r, f"theme {th}: the picture has its colours and is readable", light == (th == "windows-light") and "endlondon" in read(f))
                f.unlink()
                await js("document.querySelectorAll('.overlay [data-close]').forEach(b => b.click())")
        await W.step("Screenshot options: name, hidden addresses, light and dark", s_shotopts)

        # =============================================================== terminal output
        async def s_term(r):
            bad, n = [], 0
            fixed = D / "fixed.txt"
            for much, files, fmt, heading, mask in itertools.product(("all", "last", "screen"), ("one", "each"), ("log", "txt"), (True, False), (True, False)):
                await js("exportTerminals()")
                await pg.wait_for_selector("#xt-list")
                await pg.click("[data-all]")
                if much == "last":
                    await pg.fill("#xt-n", "5")
                await pg.check(f"[name=xt][value={much}]")
                await pg.check(f"[name=xs2][value={files}]")
                await pg.select_option("#xt-f", fmt)
                await pg.set_checked("#xt-h", heading)
                await pg.set_checked("#xt-m", mask)
                if n == 0:
                    await pic("a_dialog")
                t0 = time.time() - 1
                await pg.click(".mf .btn.primary")
                await saved(many=True)
                fs = new_since(t0, fmt)
                raw = [f.read_bytes() for f in fs]
                ts = [x.decode("utf-8") for x in raw]
                t = "\n".join(ts)
                n += 1
                ok = {"files": len(fs) == (3 if files == "each" else 1), "all terminals": all(f"END{x}" in t for x in ("LONDON", "OSLO", "DUBLIN")), "Windows line ends": all(b"\r\n" in x and not re.search(rb"(?<!\r)\n", x) for x in raw),
                      "how much": (("LONDON LINE 101" in t), ("LONDON LINE 178" in t), ("LONDON LINE 150" in t)) == {"all": (True, True, True), "last": (False, True, False), "screen": (False, True, True)}[much],
                      "heading": ("=" * 78 in t) == (heading or files == "one"), "hidden": ("10.20.30.40" in t) == (not mask) and (not mask or "opsuser@" not in t)}
                if files == "each":
                    ok["own output"] = all(sum(f"END{x}" in y for x in ("LONDON", "OSLO", "DUBLIN")) == 1 for y in ts)
                if not all(ok.values()):
                    bad.append(((much, files, fmt, heading, mask), [k for k, v in ok.items() if not v]))
                [f.unlink() for f in fs]
                await clear_toasts()
            S(r, f"{n} combinations of amount, files, type, heading and hidden addresses", n == 48 and not bad, bad)
            # places
            for place, files in (("file", "one"), ("folder", "each"), ("append", "one"), ("clipboard", "one")):
                await js("exportTerminals()")
                await pg.wait_for_selector("#xt-list")
                await pg.check(f"[name=xs2][value={files}]")
                await pg.check("[name=xt][value=all]")
                await pg.set_checked("#xt-m", False)
                if place == "clipboard":
                    await pg.click(".mf >> text=Copy to clipboard")
                    await pg.wait_for_selector(".toast >> text=Copied the output of 3")
                    t = await js("clipRead()")
                    S(r, "to the clipboard", all(f"END{x}" in t for x in ("LONDON", "OSLO", "DUBLIN")) and "LONDON LINE 101" in t, t[:200])
                    await W.close_modal()
                    continue
                folder = D / "each"
                folder.mkdir(exist_ok=True)
                target = {"file": fixed, "folder": folder, "append": D / "shift.log"}[place]
                if place == "append":
                    target.write_bytes("08:00 début\r\n".encode("utf-16"))
                await pg.check(f"[name=xw][value={'append' if place == 'append' else 'file'}]")
                await pg.fill("#xw-path", str(target))
                await pg.click(".mf .btn.primary")
                await pg.wait_for_selector(".toast >> text=/Saved|Added/")
                await clear_toasts()
                if place == "file":
                    S(r, "to a file I choose", "ENDOSLO" in fixed.read_text(encoding="utf-8"))
                elif place == "folder":
                    S(r, "to a folder I choose, one file each", len(list(folder.iterdir())) == 3)
                else:
                    t = target.read_bytes().decode("utf-16")
                    S(r, "to the end of a UTF-16 log file, in the same encoding", t.startswith("08:00 début") and "ENDDUBLIN" in t, t[:200])
            await pg.click(".tw.active .xterm")
            t0 = time.time()
            async with pg.expect_download() as dl:
                await pg.keyboard.press("Control+s")
            f = Path(await (await dl.value).path())
            S(r, "Ctrl+S: output of this tab", "ENDLONDON" in f.read_text(encoding="utf-8") and "ENDOSLO" not in f.read_text(encoding="utf-8") and time.time() > t0)
            await clear_toasts()
            for path, why in (("relative.log", "full path"), (str(D / "x.exe"), "not written"), (str(D / "no" / "x.log"), "does not exist")):
                await js("exportTerminals()")
                await pg.check("[name=xs2][value=one]")
                await pg.check("[name=xw][value=file]")
                await pg.fill("#xw-path", path)
                await pg.click(".mf .btn.primary")
                await pg.wait_for_selector(".toast")
                m = await pg.inner_text(".toast >> nth=-1")
                S(r, f"a wrong place is explained: {why}", why in m, m)
                await clear_toasts()
                await W.close_modal()
        await W.step("Terminal output: 48 combinations and every place", s_term)

        # =============================================================== chats
        async def ask(q, n):
            model.script = [{"calls": [("run_command", {"command": f"echo CMD_{n}; echo RESULT_$((1+1))_{n}", "tab": A.id, "summary": f"WHAT_{n}", "reason": f"WHY_{n}"})]}, {"content": f"ANSWER_{n} | a <b> & \"c\""}]
            await pg.fill("#agent-input", q)
            await pg.press("#agent-input", "Enter")
            await pg.click(".approval [data-ok='1']:not([data-scope])")
            for _ in range(100):
                if not core.agent.busy:
                    break
                await asyncio.sleep(0.1)
            await pg.wait_for_timeout(400)

        def plain(ext, data):
            """Open the file as its type, and return its text."""
            t = data.decode("utf-8-sig")
            if ext == "json":
                return json.dumps(json.loads(t), ensure_ascii=False)
            if ext == "html":
                from html.parser import HTMLParser

                class P(HTMLParser):
                    out: list = []

                    def handle_data(self, d):
                        self.out.append(d)
                assert t.lstrip().lower().startswith("<!doctype html") and "<script" not in t
                x = P()
                x.out = []
                x.feed(t)
                return " ".join(x.out)
            return t

        async def s_chats(r):
            await js("showPanel('agent')")
            await ask("Question one", "ONE")
            await ask("Question two", "TWO")
            await pg.click("#agent-reset")
            await pg.wait_for_timeout(500)
            await ask("Question three", "THREE")
            uid = await js("[...document.querySelectorAll('.msg.user')].at(-1).dataset.uid")

            async def export(scope, fmt, parts=None, bundle=False):
                await js(f"exportChats('{scope}', '{uid if scope == 'turn' else ''}')")
                await pg.wait_for_selector(".xp")
                if scope == "pick":
                    for x in await pg.locator("#xp-list input").all():
                        await x.uncheck()
                    await pg.locator("#xp-list label", has_text="Question one").locator("input").check()
                for x in await pg.locator(".xp-p").all():
                    await x.set_checked(parts is None or await x.get_attribute("value") in parts)
                await pg.select_option("#xp-f", fmt)
                if scope in ("pick", "all"):
                    await pg.set_checked("#xp-b", bundle)
                await pg.click(".mf .btn.primary")
                f = await saved()
                data = f.read_bytes()
                f.unlink()
                return f.suffix[1:], data
            bad = []
            for scope, fmt in itertools.product(("turn", "this", "pick", "all"), ("html", "md", "log", "txt", "json")):
                ext, data = await export(scope, fmt)
                t = plain(ext, data)
                have = {n for n in ("ONE", "TWO", "THREE") if f"ANSWER_{n}" in t and f"echo CMD_{n}" in t}
                want = {"turn": {"THREE"}, "this": {"THREE"}, "pick": {"ONE", "TWO"}, "all": {"ONE", "TWO", "THREE"}}[scope]
                if ext != fmt or have != want or '<b> & "c"' not in t.replace('\\"', '"').replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&"):
                    bad.append((scope, fmt, ext, sorted(have), t[-300:]))
            S(r, "4 choices of chats x 5 types: the right chats, and each file opens as its type", not bad, bad)
            bad = []
            for fmt, part in itertools.product(("html", "md", "log", "txt", "json"), SECTIONS):
                ext, data = await export("all", fmt, [part])
                t = plain(ext, data)
                # a command and its output share words, so each section is recognised by something only it has
                have = {k for k, v in SECTIONS.items() if v in t}
                if part not in have or have - {part} - ({"commands"} if part in ("summaries", "steps", "results") else set()):
                    bad.append((fmt, part, sorted(have)))
            S(r, "5 sections x 5 types: only the chosen section is in the file", not bad, bad)
            bad = []
            for fmt in ("html", "md", "log", "txt", "json"):
                ext, data = await export("all", fmt, bundle=True)
                z = zipfile.ZipFile(io.BytesIO(data))
                ns = z.namelist()
                if ext != "zip" or len(ns) != 2 or not all(n.endswith("." + fmt) for n in ns) or z.testzip() or sum("ANSWER_THREE" in plain(fmt, z.read(n)) for n in ns) != 1:
                    bad.append((fmt, ext, ns))
            S(r, "ZIP with one file per chat, 5 types", not bad, bad)
            await js("exportChats('all')")
            await pg.wait_for_selector(".xp")
            await pic("a_dialog")
            await pg.locator(".mf button", has_text="Copy").click()
            await pg.wait_for_selector(".toast >> text=Copied")
            t = await js("clipRead()")
            S(r, "copied to the clipboard", "ANSWER_ONE" in t and "ANSWER_THREE" in t, t[:200])
            await W.close_modal()
            await clear_toasts()
        await W.step("Chats: 4 choices x 5 types, 5 sections, ZIP, clipboard", s_chats)

        # =============================================================== configuration
        async def s_config(r):
            st.upsert_session({"name": "GATEWAY", "folder": "Shop/Edge", "host": "gw.example.net", "username": "ops", "save_password": True, "proxy": {"type": "http", "host": "px", "port": 3128, "username": "u", "password": "PROXYSECRET"},
                               "tunnels": [{"type": "L", "listen_host": "127.0.0.1", "listen_port": 8443, "dest_host": "web", "dest_port": 443}]}, "SESSIONSECRET")

            async def export(sections=None, phrase=""):
                await js("exportDlg()")
                await pg.wait_for_selector(".cfg-secs")
                for x in await pg.locator("[data-sec]").all():
                    await x.set_checked(sections is None or await x.get_attribute("data-sec") in sections)
                if phrase:
                    await pg.check("#cfg-withpw")
                    await pg.fill("#cfg-pass", phrase)
                    await pg.fill("#cfg-pass2", phrase)
                await pg.click(".mf .btn.primary")
                await pg.wait_for_selector("#cfg-res b")
                f = Path(await pg.inner_text("#cfg-res b"))
                await W.close_modal()
                await clear_toasts()
                return f
            secs = await js("CFG_SECTIONS.map(x => x[0])")
            f = await export()
            t = f.read_text(encoding="utf-8")
            S(r, "everything: a JSON file without any password", "GATEWAY" in json.dumps(json.loads(t)) and not any(x in t for x in ("PROXYSECRET", "SESSIONSECRET", PW)), t[:300])
            f.unlink()
            bad = []
            for s in secs:
                f = await export([s])
                d = json.loads(f.read_text(encoding="utf-8"))
                if d.get("sections") != [s]:
                    bad.append((s, d.get("sections"), list(d)))
                f.unlink()
            S(r, f"each of the {len(secs)} parts alone", secs and not bad, bad)
            f = await export(phrase="correct horse")
            await pg.wait_for_timeout(200)
            t = f.read_text(encoding="utf-8")
            from dvsynq import backup
            from dvsynq.config import Store
            new = Store(Path(tempfile.mkdtemp(prefix="dt_other_")))
            backup.apply(new, json.loads(t), passphrase="correct horse")
            s = new.find_session("GATEWAY")
            S(r, "with a passphrase: encrypted in the file, complete on another PC", not any(x in t for x in ("PROXYSECRET", "SESSIONSECRET")) and new.session_password(s["id"]) == "SESSIONSECRET" and s["proxy"]["password"] == "PROXYSECRET" and s["tunnels"][0]["listen_port"] == 8443, s)
            f.unlink()
            for sel, ok in (("#cfg-json", lambda t: "GATEWAY" in json.dumps(json.loads(t))), ("#cfg-ssh", None)):
                await js("exportDlg()")
                await pg.click(sel)
                await pg.wait_for_selector("#cfg-res b")
                f = Path(await pg.inner_text("#cfg-res b"))
                t = f.read_text(encoding="utf-8")
                if ok:
                    S(r, "sessions only, JSON", ok(t) and "SECRET" not in t)
                else:
                    g = subprocess.run(["ssh", "-G", "-F", str(f), "Shop-Edge-GATEWAY"], capture_output=True, text=True).stdout
                    S(r, "OpenSSH config: ssh itself reads host, user, forward and proxy", "hostname gw.example.net" in g and "user ops" in g and "localforward" in g and "8443" in g and "nc -X connect -x px:3128 -P u" in g and "SECRET" not in t, g[-900:])
                f.unlink()
                await W.close_modal()
                await clear_toasts()
        await W.step("Configuration: all parts, each part, passphrase, JSON, OpenSSH", s_config)

        # =============================================================== documents and texts
        async def s_docs(r):
            from dvsynq import cheatsheet, mop
            m = {"title": "Restart the web shop", "environment": "London", "purpose": "PURPOSE_TEXT", "steps": [{"title": "Check", "command": "ss -ltn '[::1]:443'", "expected": "LISTEN"}, {"title": "Restart", "command": "systemctl restart shop-web && echo \"done\"", "expected": "done"}]}
            await js("newMop()")
            await pg.wait_for_selector(".m-fmt")
            fmts = await js("[...document.querySelectorAll('.m-fmt')].map(x => x.value)")
            await pic("a_mop_types")
            await W.close_modal()
            bad = []
            for f in fmts:
                data = mop.render(m, f)
                p = D / f"mop.{f}"
                p.write_bytes(data)
                t = subprocess.run(["pdftotext", "-layout", str(p), "-"], capture_output=True, text=True).stdout if f == "pdf" else data.decode("utf-8-sig")
                import html as h
                t = h.unescape(t)
                if "restart the web shop" not in t.lower() or not all(x in t for x in ("[::1]:443", "systemctl restart shop-web && echo \"done\"")):
                    bad.append((f, t[:200]))
                if f == "sh" and subprocess.run(["bash", "-n", str(p)]).returncode:
                    bad.append((f, "bash cannot read it"))
            S(r, f"procedure in {len(fmts)} types ({', '.join(fmts)}): title and commands unchanged", len(fmts) == 6 and not bad, bad)
            await js("newCheatsheet()")
            await pg.wait_for_selector(".cs-fmt")
            await pg.fill("#cs-title", "Shop commands")
            for x in await pg.locator(".cs-fmt").all():
                await x.check()
            box = pg.locator(".overlay textarea").last
            await box.fill("## Web\nsystemctl status shop-web :: State of the shop\nping -6 ::1 :: Loopback")
            await pg.locator(".mf .btn.primary").click()
            await pg.wait_for_timeout(1500)
            fs = [p for p in (st.root).rglob("*Shop*ommands*") if p.is_file()]
            byext = {p.suffix[1:]: p for p in fs}
            bad = []
            for e in ("md", "txt", "html", "pdf"):
                if e not in byext:
                    bad.append((e, "missing"))
                    continue
                t = subprocess.run(["pdftotext", "-layout", str(byext[e]), "-"], capture_output=True, text=True).stdout if e == "pdf" else byext[e].read_text(encoding="utf-8-sig")
                if "systemctl status shop-web" not in t or "ping -6 ::1" not in t:
                    bad.append((e, t[:200]))
            S(r, "cheat sheet in 4 types, commands unchanged", not bad and cheatsheet, bad)
            await W.close_modal()
            await js("textWorkbench('Grüße\\nline two')")
            await pg.wait_for_selector("#tw-save")
            modes, bad = await js("[...document.querySelectorAll('#tw-save option')].map(o => o.value)"), []
            for v in modes:
                await pg.select_option("#tw-save", v)
                async with pg.expect_download() as dl:
                    await pg.click(".mf >> text=Save .txt")
                raw = Path(await (await dl.value).path()).read_bytes()
                bom, eol = v.startswith("utf8bom"), b"\r\n" if v.endswith("crlf") else b"\n"
                if raw != (b"\xef\xbb\xbf" if bom else b"") + "Grüße".encode() + eol + b"line two":
                    bad.append((v, raw))
            S(r, f"text workbench: {len(modes)} encodings and line ends, byte for byte", len(modes) >= 4 and not bad, bad)
            await W.close_modal()
        await W.step("Documents and texts: MOP, cheat sheet, encodings", s_docs)
        await b.close()
    stop()
    await runner.cleanup()
    tot = {k: sum(1 for s in W.steps if s["status"] == k) for k in ("PASS", "FAIL", "SKIP")}
    (out / "ui_results.json").write_text(json.dumps({"version": __version__, "started": started, "title": f"DVSynq {__version__}: every export", "platform": sys.platform, "steps": W.steps, "counts": tot, "page_errors": errors}, indent=1, default=str), encoding="utf-8")
    print("EXPORT:", tot, " page errors:", len(errors), errors[:3])
    return 1 if tot["FAIL"] or errors else 0

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="export_out")
    a = ap.parse_args()
    Path(a.out).mkdir(parents=True, exist_ok=True)
    sys.exit(asyncio.run(run(Path(a.out))))
