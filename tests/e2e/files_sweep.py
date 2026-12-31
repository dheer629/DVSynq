"""Files and tunnels without surprises: editing, renaming and dropping files never destroys anything unasked, and every remote port reaches its own service.

    sudo bash tests/e2e/setup_sshd.sh && python tests/e2e/files_sweep.py --out files_out
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for d in (ROOT / "tests", Path(__file__).resolve().parent, ROOT):
    sys.path.insert(0, str(d))

os.environ.setdefault("DVSYNQ_UI", "minimal")
os.environ["BROWSER"] = "true"                                    # and "open this folder"
webbrowser.open = lambda *a, **k: True                       # links of the Help menu
from hold import held  # noqa: E402
from ui_sweep import PW, Sweep, evidence_shots  # noqa: E402
from dvsynq import __version__  # noqa: E402
from dvsynq.__main__ import _free_port, start_server  # noqa: E402


async def run(out: Path):
    from playwright.async_api import async_playwright
    W, loop = Sweep(out), asyncio.get_running_loop()
    data, pc = tempfile.mkdtemp(prefix="dt_files_"), Path(tempfile.mkdtemp(prefix="dvs_pc_"))
    home = Path("/home/opsuser/keep")
    subprocess.run(["sudo", "rm", "-rf", str(home)], check=True)
    subprocess.run(["sudo", "-u", "opsuser", "mkdir", "-p", str(home / "one"), str(home / "two")], check=True)

    def put(p, d: bytes):
        subprocess.run(["sudo", "-u", "opsuser", "tee", str(p)], input=d, stdout=subprocess.DEVNULL, check=True)

    def cat(p) -> bytes | None:
        r = subprocess.run(["sudo", "cat", str(p)], capture_output=True)
        return r.stdout if r.returncode == 0 else None
    core, link, _, stop = await loop.run_in_executor(None, start_server, _free_port(), data)
    st, W.core, S = core.store, core, W.chk
    async with async_playwright() as p:
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        b = await (p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch())
        ctx = await held(await b.new_context(viewport={"width": 1600, "height": 900}))
        W.pg = pg = await ctx.new_page()
        js, errors, asked, answers = pg.evaluate, [], [], []
        pg.on("pageerror", lambda e: errors.append(str(e)))

        async def on_dialog(d):
            asked.append(d.message)
            a = answers.pop(0) if answers else False
            await (d.accept(a if isinstance(a, str) else None) if a else d.dismiss())
        pg.on("dialog", lambda d: asyncio.ensure_future(on_dialog(d)))
        await pg.goto(link)
        await pg.wait_for_timeout(1000)

        (pc / "notes.txt").write_text("x")
        await js(f"renderLocal({json.dumps(str(pc))})")                  # the panel shows a folder of this test, not the home folder of the PC

        async def until(fn, t=8):
            for _ in range(int(t / 0.1)):
                v = fn()
                if asyncio.iscoroutine(v):
                    v = await v
                if v:
                    return v
                await asyncio.sleep(0.1)
            return False
        tabs = []
        for n in ("LONDON", "OSLO"):
            s = st.upsert_session({"name": n, "folder": "Shop", "host": "127.0.0.1", "port": 2222, "username": "opsuser", "auth": "password", "save_password": True}, PW)
            tabs.append(await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(core.tabs.open(dict(s), PW), core.tabs.loop)))
        core.broadcast_sessions()
        A, B = tabs
        assert await until(lambda: all(t.status == "connected" for t in tabs), 20)
        await pg.wait_for_timeout(800)

        async def panel(t, path):
            await js(f"activate('{t.id}'); showPanel('sftp'); S.sftp.tab = '{t.id}'; S.sftp.path = '{path}'; renderSftp()")
            await until(lambda: js("!document.querySelector('#sftp-list .spinner')"))
            await pg.wait_for_timeout(200)

        async def edit(p):
            await js(f"editRemote('{A.id}', '{p}')")
            await pg.wait_for_selector("#ed")
            await pg.wait_for_timeout(200)

        async def pic(n):
            box = await pg.locator("#modal-root .modal").last.bounding_box()
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}{n}.png"), clip=box)

        async def s_edit(r):
            cp = "# Größe der Zone\r\nzone = süd\r\nport = 8080\r\n".encode("latin-1")
            f = home / "app.ini"
            put(f, cp)
            await edit(f)
            t = await pg.inner_text("#modal-root .modal")
            S(r, "an old file is shown right, and its encoding and line ends are named", "Größe der Zone" in await pg.input_value("#ed") and "not UTF-8" in t and "Windows line ends" in t, t)
            await pg.fill("#ed", (await pg.input_value("#ed")).replace("8080", "8081"))
            await pic("a_editor")
            await pg.keyboard.press("Control+s")
            S(r, "after saving only the changed number is different, byte for byte", await until(lambda: cat(f) == cp.replace(b"8080", b"8081")), cat(f))
            put(f, cp.replace(b"8080", b"9999"))
            asked.clear()
            await pg.fill("#ed", (await pg.input_value("#ed")).replace("8081", "8082"))
            await pg.keyboard.press("Control+s")
            await until(lambda: asked)
            S(r, "somebody changed the file meanwhile: DVSynq asks, and No keeps the other change", asked and "changed on the server" in asked[0] and cat(f) == cp.replace(b"8080", b"9999"), (asked, cat(f)))
            answers.append(True)
            await pg.wait_for_timeout(300)
            await pg.click("#modal-root .mf .primary")
            S(r, "Yes writes your text", await until(lambda: cat(f) == cp.replace(b"8080", b"8082")), cat(f))
            await pg.fill("#ed", "something else")
            asked.clear()
            await pg.keyboard.press("Escape")
            await pg.wait_for_timeout(300)
            S(r, "closing with unsaved text asks first", asked and "without saving" in asked[0] and await pg.is_visible("#ed"), asked)
            answers.append(True)
            await pg.keyboard.press("Escape")
            S(r, "and closes after Yes", await until(lambda: js("!document.querySelector('#ed')")), asked)
            put(home / "blank", b"\n\nthird\n")
            await edit(home / "blank")
            await pg.click("#modal-root .mf .primary")
            await pg.wait_for_timeout(600)
            S(r, "empty first lines stay", cat(home / "blank") == b"\n\nthird\n", cat(home / "blank"))
            await pg.keyboard.press("Escape")
            await js("document.querySelectorAll('#modal-root .overlay').forEach(o => o.remove())")
            put(home / "prog", b"\x7fELF\0\0\1\2")
            await edit(home / "prog")
            S(r, "a program can be looked at, not saved", await js("$$('#modal-root .mf .primary').length === 0 && $('#ed').readOnly") and "not a text file" in await pg.inner_text("#modal-root .modal"))
            await js("document.querySelectorAll('#modal-root .overlay').forEach(o => o.remove())")
        await W.step("Editing a file on a server changes only what you change", s_edit)

        async def s_rename(r):
            put(home / "one/a.conf", b"A")
            put(home / "one/b.conf", b"B")
            await panel(A, home / "one")

            async def rename(*say):
                answers[:] = ["b.conf", *say]
                asked.clear()
                await pg.hover("#sftp-list tr[data-n='a.conf']")
                await js("document.querySelector('#sftp-list tr[data-n=\"a.conf\"] [data-fa=ren]').click()")
                await until(lambda: len(asked) >= 2, 4)
                await pg.wait_for_timeout(500)
            await rename(False)
            S(r, "a new name that is taken: DVSynq asks", len(asked) == 2 and "already exists" in asked[1], asked)
            S(r, "No: both files are as before", (cat(home / "one/a.conf"), cat(home / "one/b.conf")) == (b"A", b"B"))
            await rename(True)
            S(r, "Yes: the file is replaced", await until(lambda: cat(home / "one/b.conf") == b"A") and cat(home / "one/a.conf") is None, asked)
        await W.step("A new name that is taken", s_rename)

        DROP = """([sel, files]) => { const dt = new DataTransfer(); for (const [n, text, size] of files) dt.items.add(new File([size ? new Uint8Array(size).fill(65) : text], n));
            document.querySelector(sel).dispatchEvent(new DragEvent('drop', { bubbles: true, cancelable: true, dataTransfer: dt })); }"""

        async def s_drop(r):
            put(home / "two/prod.conf", b"the real one")
            await panel(A, home / "two")
            asked.clear()
            await js(DROP, ["#sftp-list", [["prod.conf", "from my PC", 0], ["new.txt", "new", 0]]])
            await until(lambda: asked)
            await pg.wait_for_timeout(600)
            S(r, "a file of the same name is on the server: DVSynq asks and names it", asked and "prod.conf" in asked[0] and "LONDON" in asked[0], asked)
            S(r, "No: nothing is copied and nothing overwritten", cat(home / "two/prod.conf") == b"the real one" and cat(home / "two/new.txt") is None)
            answers[:] = [True]
            await js(DROP, ["#sftp-list", [["prod.conf", "from my PC", 0], ["new.txt", "new", 0]]])
            S(r, "Yes: both are there", await until(lambda: cat(home / "two/new.txt") == b"new") and cat(home / "two/prod.conf") == b"from my PC")
            await pg.wait_for_timeout(500)
            # another tab in front while files are on their way
            await panel(A, home / "two")
            await js(DROP, ["#sftp-list", [[f"big{i}.bin", "", 6_000_000] for i in range(5)]])
            await pg.wait_for_timeout(120)
            await js(f"activate('{B.id}'); S.sftp.tab = '{B.id}'; S.sftp.path = '{home / 'one'}'; renderSftp()")
            ok = await until(lambda: len(cat(home / "two/big4.bin") or b"") == 6_000_000, 30)
            there = subprocess.run(["sudo", "ls", str(home / "one"), str(home / "two")], capture_output=True, text=True).stdout.split()
            S(r, "you switch to another tab during the upload: every file still goes where you dropped it", ok and [x for x in there if x.startswith("big")] == [f"big{i}.bin" for i in range(5)], there)
            (pc / "mine.txt").write_text("mine")
            await js(f"renderLocal({json.dumps(str(pc))})")
            await pg.wait_for_timeout(500)
            await js(DROP, ["#lc-list", [["mine.txt", "other", 0], ["second.txt", "2", 0]]])
            await until(lambda: (pc / "second.txt").exists())
            await pg.wait_for_timeout(300)
            t = await js("[...document.querySelectorAll('.toast')].map(x => x.innerText).join(' | ')")
            S(r, "on this PC: the existing file stays, and the message counts only what was copied", (pc / "mine.txt").read_text() == "mine" and "Copied 1 file" in t and "already exists" in t, t)
        await W.step("Files dropped from Explorer", s_drop)

        async def s_remote(r):
            servers, ports = [], []
            for name in (b"database", b"website"):
                srv = socket.create_server(("127.0.0.1", 0))
                servers.append(srv)

                def serve(srv=srv, name=name):
                    while True:
                        try:
                            c, _ = srv.accept()
                        except OSError:
                            return
                        c.sendall(name)
                        c.close()
                threading.Thread(target=serve, daemon=True).start()
                ports.append(srv.getsockname()[1])
            on = [_free_port(), _free_port()]
            s = st.upsert_session({"name": "GATE", "folder": "Shop", "host": "127.0.0.1", "port": 2222, "username": "opsuser", "auth": "password", "save_password": True,
                                   "tunnels": [{"type": "R", "listen_host": "127.0.0.1", "listen_port": a, "dest_host": "127.0.0.1", "dest_port": d} for a, d in zip(on, ports)]}, PW)
            t = await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(core.tabs.open(dict(s), PW), core.tabs.loop))
            await until(lambda: t.status == "connected" and len(t.tunnels) == 2, 20)

            def ask(port):
                """from the server, through its port, to the service on this PC"""
                x = subprocess.run(["sudo", "-u", "opsuser", "timeout", "5", "bash", "-c", f"cat < /dev/tcp/127.0.0.1/{port}"], capture_output=True)
                return x.stdout or x.stderr
            both = lambda: [ask(x) for x in on]  # noqa: E731
            S(r, "each port of the server reaches its own service", (got := await loop.run_in_executor(None, both)) == [b"database", b"website"], got)
            d = await js("s => post('/api/tunnels/x/diagnose', { spec: s, server: false }).catch(e => ({ error: e.message }))", {"type": "R"})
            from dvsynq.tunnel_doctor import probe_forwarding
            pr = await loop.run_in_executor(None, probe_forwarding, t.transport.client, "R", "", 0)
            S(r, "the test of the tunnel doctor on the same connection is answered, and both go on", pr["allowed"] and (got := await loop.run_in_executor(None, both)) == [b"database", b"website"], (pr, got, d))
            await loop.run_in_executor(None, t.tunnels[1].stop)
            got = await loop.run_in_executor(None, both)
            S(r, "one is stopped: the other goes on", got[0] == b"database" and got[1] != b"website", got)
            for x in servers:
                x.close()
        await W.step("Two remote tunnels in one session", s_remote)

        async def s_names(r):
            evil = "x'; touch HACKED; echo '.log"
            put(home / "one" / evil, b"line of the log\n")
            await panel(A, home / "one")
            await js(f"wsSend({{ t: 'in', tab: '{A.id}', connection: S.tabs.get('{A.id}').info.connection_id, d: 'cd {home}/one; clear\\r' }})")
            await pg.wait_for_timeout(600)
            await js("n => [...document.querySelectorAll('#sftp-list tr')].find(t => t.dataset.n === n).querySelector('[data-fa=tail]').click()", evil)
            ok = await until(lambda: "line of the log" in "\n".join(A.tail_lines(30)))
            S(r, "tail of a file whose name is a command: the file is shown and the command does not run", ok and cat(home / "one/HACKED") is None, A.tail_lines(20))
            await js(f"wsSend({{ t: 'in', tab: '{A.id}', connection: S.tabs.get('{A.id}').info.connection_id, d: '\\x03' }})")
            answers[:] = ["640"]
            await js("n => [...document.querySelectorAll('#sftp-list tr')].find(t => t.dataset.n === n).querySelector('[data-fa=chmod]').click()", evil)
            await pg.wait_for_timeout(800)
            mode = subprocess.run(["sudo", "stat", "-c", "%a", str(home / "one" / evil)], capture_output=True, text=True).stdout.strip()
            answers[:] = [True]
            await js("n => [...document.querySelectorAll('#sftp-list tr')].find(t => t.dataset.n === n).querySelector('[data-fa=del]').click()", evil)
            S(r, "its rights change, and it can be deleted", mode == "640" and await until(lambda: cat(home / "one" / evil) is None), mode)
        await W.step("A file whose name is a command", s_names)

        async def s_all(r):
            skip = {"closeTab", "ctrlC", "print", "openText", "aiOn", "shotTab", "shotAll", "shotWindow", "fullscreen", "macro", "closeAll", "closeOthers"}
            ids = [i for i in await js("Object.keys(ACTIONS)") if i not in skip]
            for with_tab in (True, False):
                bad = []
                if not with_tab:
                    answers[:] = [True] * 50
                    for t in list(core.tabs.tabs.values()):
                        core.tabs.loop.call_soon_threadsafe(core.tabs.close, t)
                    await until(lambda: js("S.order.length === 0"))
                for i in ids:
                    n = len(errors)
                    await js("i => { try { const r = ACTIONS[i][3](S.tabs.get(S.active)); r?.catch?.(e => setTimeout(() => { throw e; })); } catch (e) { setTimeout(() => { throw e; }); } }" if with_tab else
                             "i => { runAction(i); }", i)
                    await pg.wait_for_timeout(110)
                    if len(errors) > n:
                        bad.append((i, errors[n:n + 1]))
                        del errors[n:]
                    await js("document.querySelectorAll('#modal-root .overlay').forEach(o => o.remove()); document.querySelector('#ctxmenu').classList.add('hidden')")
                S(r, f"{len(ids)} actions {'with' if with_tab else 'without'} a terminal: none fails", not bad, bad)
        await W.step("Every action of the menus, with and without a terminal", s_all)
        await b.close()
    await loop.run_in_executor(None, stop)
    shutil.rmtree(pc, ignore_errors=True)
    subprocess.run(["sudo", "rm", "-rf", str(home)])
    res = {"title": f"DVSynq {__version__}: files and tunnels without surprises", "steps": W.steps, "page_errors": errors,
           "counts": {k: sum(1 for s in W.steps if s["status"] == k) for k in ("PASS", "FAIL", "SKIP")},
           "started": time.strftime("%Y-%m-%d %H:%M:%S"), "platform": sys.platform}
    await evidence_shots(W.steps, W.shots, res["title"])
    (out / "ui_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"\nFILES: {res['counts']}  page errors: {len(errors)} {errors[:3]}")
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="files_out")
    res = asyncio.run(run(Path(ap.parse_args().out)))
    sys.exit(1 if res["counts"]["FAIL"] or res["page_errors"] else 0)
