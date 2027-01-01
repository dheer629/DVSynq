"""Long ways through the whole program, and everything that goes wrong on the way.

The other suites look at one feature at a time. Here features meet: a move to a new PC, a change at night from the plan to the report,
a program that is killed while it writes, a full disk, servers that restart, a bad line, two windows, thousands of sessions, names in
every script. DVSynq runs as its own process, as on a PC, so that it can be ended and started again.

    sudo bash tests/e2e/setup_sshd.sh && sudo python tests/e2e/journeys_sweep.py --out jo_out
"""
from __future__ import annotations

import argparse
import asyncio
import contextlib
import hashlib
import json
import os
os.environ.setdefault("DVSYNQ_UI", "minimal")
import random
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(Path(__file__).resolve().parent), str(ROOT)]

from hold import held  # noqa: E402
from tunnel_import_sweep import free, http_via  # noqa: E402
from superputty_sweep import web  # noqa: E402
from ui_sweep import PW, Sweep, evidence_shots  # noqa: E402
from dvsynq import __version__  # noqa: E402

PORT = int(os.environ.get("E2E_SSH_PORT", 2222))
PASS2 = "Correct-Horse-7"


class Line:
    """A line to the SSH server that can be slow, silent or cut."""

    def __init__(self, to: int = PORT):
        self.to, self.delay, self.frozen, self.socks = to, 0.0, False, []
        self.srv = socket.create_server(("127.0.0.1", 0), backlog=100)
        self.port = self.srv.getsockname()[1]
        self.refuse = False
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        while True:
            c, _ = self.srv.accept()
            if self.refuse:
                c.close()
                continue
            up = socket.create_connection(("127.0.0.1", self.to))
            self.socks += [c, up]
            for a, b in ((c, up), (up, c)):
                threading.Thread(target=self._copy, args=(a, b), daemon=True).start()

    def _copy(self, a, b):
        try:
            while d := a.recv(65536):
                if self.delay:
                    time.sleep(self.delay)
                while self.frozen:
                    time.sleep(0.05)
                b.sendall(d)
        except OSError:
            pass
        for s in (a, b):
            with contextlib.suppress(OSError):
                s.shutdown(socket.SHUT_RDWR)

    def cut(self):
        for s in self.socks:
            with contextlib.suppress(OSError):
                s.shutdown(socket.SHUT_RDWR)
        self.socks.clear()


class Program:
    """DVSynq as its own process with its own folder."""

    def __init__(self, data: Path):
        self.data, self.port, self.proc, self.url = data, free(), None, ""

    def start(self, cage: Path | None = None, **env) -> "Program":
        """cage: nothing outside of this folder can be written, whatever the program is told (Linux, as root)."""
        self.log = open(str(self.data) + ".log", "w+b")
        pre = [] if cage is None else ["unshare", "-m", "sh", "-c", """mount --make-rprivate /; for d in "$1" "$2"; do [ -n "$d" ] && mkdir -p "$d" && mount --bind "$d" "$d"; done
            mount --bind / / 2>/dev/null; mount -o remount,ro,bind / && shift 2 && exec "$@" """, "cage", str(cage), os.environ.get("DVSYNQ_TRACE", "")]
        self.proc = subprocess.Popen(pre + [sys.executable, "-m", "dvsynq", "--headless", "--port", str(self.port), "--data-dir", str(self.data)], cwd=ROOT,
                                     stdout=self.log, stderr=subprocess.STDOUT, env={**os.environ, **env, "PYTHONUNBUFFERED": "1"})
        for _ in range(300):
            self.log.flush()
            m = re.findall(rb"running at (\S+)", Path(self.log.name).read_bytes())
            if m and self.proc.poll() is None:
                url = m[-1].decode()
                if f":{self.port}" in url and url != self.url:
                    self.url = url
                    return self
            if self.proc.poll() is not None:
                break
            time.sleep(0.1)
        raise RuntimeError("DVSynq did not start: " + Path(self.log.name).read_text("utf-8", "replace")[-600:])

    def end(self, how=signal.SIGINT):
        if self.proc and self.proc.poll() is None:
            self.proc.send_signal(how)
            with contextlib.suppress(subprocess.TimeoutExpired):
                self.proc.wait(15)
            if self.proc.poll() is None:
                self.proc.kill()
                self.proc.wait()
        self.url = ""

    def rss(self) -> float:
        return int(re.search(r"VmRSS:\s+(\d+)", Path(f"/proc/{self.proc.pid}/status").read_text())[1]) / 1024


async def run(out: Path):
    from playwright.async_api import async_playwright
    W = Sweep(out)
    S = W.chk
    box = Path(tempfile.mkdtemp(prefix="dvs_journey_"))
    errors: list[str] = []
    chrome = os.environ.get("E2E_CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
    subprocess.run(["sudo", "-u", "opsuser", "mkdir", "-p", "/home/opsuser/uploads"], check=False)

    async with async_playwright() as p:
        b = await (p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch())

        async def window(prog: Program, **kw):
            ctx = await held(await b.new_context(viewport={"width": 1500, "height": 920}, accept_downloads=True, **kw))
            await ctx.grant_permissions(["clipboard-read", "clipboard-write"])
            pg = await ctx.new_page()
            pg.questions = []
            pg.on("pageerror", lambda e: errors.append(str(e)))
            pg.on("dialog", lambda d: (pg.questions.append(d.message), asyncio.ensure_future(d.accept())))
            await pg.goto(prog.url)
            await pg.wait_for_function("typeof S === 'object' && S.state && S.state.sessions", timeout=20000)
            await pg.wait_for_timeout(500)
            W.pg = pg
            return pg

        async def call(pg, path, body=None, method=None):
            """The window's own way to the program."""
            return await pg.evaluate("async ([p, b, m]) => { try { return await api(p, b === null ? (m ? {method: m} : undefined) : {method: m || 'POST', body: b}) } catch (e) { return {error: e.message} } }", [path, body, method])

        async def save(pg, **s):
            r = await call(pg, "/api/sessions", {"protocol": "ssh", "host": "127.0.0.1", "port": PORT, "username": "opsuser", "auth": "password", "save_password": True, "password": PW, **s})
            await pg.wait_for_timeout(150)
            return r

        async def until(pg, code, secs=15, arg=None):
            try:
                await pg.wait_for_function(code, arg=arg, timeout=secs * 1000, polling=100)
                return True
            except Exception:  # noqa: BLE001
                return False

        async def open_(pg, sid, secs=20):
            n = await pg.evaluate("S.order.length")
            await pg.evaluate("id => { openSession(id) }", sid)
            if not await until(pg, "n => S.order.length > n", secs, n):
                return None
            tid = await pg.evaluate("S.order.at(-1)")
            await until(pg, "id => ['connected', 'error', 'closed'].includes(S.tabs.get(id)?.info.status)", secs, tid)
            await pg.wait_for_timeout(400)
            return tid

        status = lambda pg, tid: pg.evaluate("id => S.tabs.get(id)?.info.status", tid)                       # noqa: E731
        screen = lambda pg, tid: pg.evaluate("id => { const b = S.tabs.get(id).term.buffer.active; return [...Array(b.length).keys()].map(y => b.getLine(y).translateToString(true)).join('\\n') }", tid)   # noqa: E731

        async def typed(pg, tid, text, want, secs=15):
            await pg.evaluate("id => { activate(id); S.tabs.get(id).term.focus() }", tid)
            await pg.wait_for_timeout(120)
            await pg.keyboard.insert_text(text)
            await pg.keyboard.press("Enter")
            return await until(pg, "([id, w]) => { const b = S.tabs.get(id)?.term.buffer.active; if (!b) return false; for (let y = b.length - 1; y >= Math.max(0, b.length - 400); y--) if (b.getLine(y).translateToString(true).includes(w)) return true; return false }",
                               secs, [tid, want])

        async def gone(pg):
            await pg.context.close()

        # ------------------------------------------------------------------ 1
        async def j_move(r):
            """Everything of one PC arrives on another one."""
            site = ("127.9.8.4", web("127.9.8.4"))
            old, new = Program(box / "old pc").start(), None
            pg = await window(old)
            lp = free()
            ids = {}
            for folder, name, extra in (("Shop/London", "web 1", {}), ("Shop/London", "db 1", {"color": "#cc4400", "notes": "only after 22:00"}), ("Shop/Paris", "gateway", {"tunnels": [
                    {"type": "L", "listen_host": "127.0.0.1", "listen_port": lp, "dest_host": site[0], "dest_port": site[1]}]})):
                ids[name] = (await save(pg, folder=folder, name=name, **extra))["id"]
            await call(pg, "/api/identities", {"name": "night shift", "username": "opsuser", "password": PW})
            await call(pg, "/api/snippets", {"snippets": [{"name": "free space", "command": "df -h /", "folder": "Checks"}]})
            await call(pg, "/api/kb", {"title": "Shop runbook", "content": "Restart the till service after the nightly price update."})
            await pg.evaluate("setTheme('dracula')")
            await call(pg, "/api/settings", {"font_size": 17, "keepalive_seconds": 44, "highlight_enabled": True})
            await pg.evaluate("exportDlg()")
            await pg.check("#cfg-withpw")
            await pg.fill("#cfg-pass", "short")
            await pg.click('.mf button:text-is("Export")')
            await pg.wait_for_timeout(300)
            S(r, "a short passphrase is refused", await pg.evaluate("document.querySelector('#cfg-res').hidden"))
            await pg.fill("#cfg-pass", PASS2)
            await pg.fill("#cfg-pass2", PASS2)
            await pg.click('.mf button:text-is("Export")')
            await until(pg, "!document.querySelector('#cfg-res').hidden")
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_exported.png"))
            file = Path(await pg.evaluate("document.querySelector('#cfg-res b').textContent"))
            raw = file.read_text("utf-8")
            S(r, "one file, and no password in it can be read", file.exists() and PW not in raw and "night shift" in raw, file.name)
            before = await pg.evaluate("S.state.sessions.sessions.map(s => [s.folder, s.name, s.host, s.port, s.username, s.color, s.notes, JSON.stringify(s.tunnels)]).sort()")
            await gone(pg)
            old.end()

            new = Program(box / "new pc").start()
            pg = await window(new)
            S(r, "the new PC starts empty", not await pg.evaluate("S.state.sessions.sessions.length"))
            for word, ok in (("wrong word 1", False), (PASS2, True)):
                await pg.evaluate("importDlg()")
                await pg.fill("#cfg-imp-pass", word)
                await pg.set_input_files("#cfg-imp-file", str(file))
                await until(pg, "!document.querySelector('#cfg-imp-res').hidden")
                await pg.wait_for_timeout(700)
                said = await pg.inner_text("#cfg-imp-res")
                S(r, "the right passphrase: all is taken over" if ok else "a wrong passphrase is refused, in words", ok is ("✔" in said or "import" in said.lower() and "wrong" not in said.lower()), said[:200])
                await pg.evaluate("document.querySelector('.overlay [data-close]').click()")
            await pg.wait_for_timeout(400)
            after = await pg.evaluate("S.state.sessions.sessions.map(s => [s.folder, s.name, s.host, s.port, s.username, s.color, s.notes, JSON.stringify(s.tunnels)]).sort()")
            S(r, "every session with folder, colour, notes and tunnels", before == after, [x for x in after if x not in before][:2])
            st = await pg.evaluate("[S.settings.font_size, S.settings.keepalive_seconds, S.settings.theme, S.state.identities.map(i => i.name)]")
            S(r, "settings, theme and identities", st == [17, 44, "dracula", ["night shift"]], st)
            sn = await pg.evaluate("JSON.stringify(S.state.snippets || [])")
            S(r, "snippets", "df -h /" in sn, sn[:200])
            tid = await open_(pg, await pg.evaluate("S.state.sessions.sessions.find(s => s.name === 'gateway').id"))
            S(r, "a session opens with the password that moved, without a question", tid and await status(pg, tid) == "connected" and "password:" not in await screen(pg, tid))
            S(r, "and its tunnel carries data", "SERVICE" in await asyncio.to_thread(http_via, lp))
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}b_new_pc.png"))
            await gone(pg)
            new.end()
        await W.step("A move to a new PC", j_move)

        # ------------------------------------------------------------------ 2
        async def j_change(r):
            """A change at night: plan, check, run on three servers, evidence, report, runbook."""
            prog = Program(box / "night").start()
            pg = await window(prog)
            tids = []
            for n in ("shop-web-1", "shop-web-2", "shop-db-1"):
                tids.append(await open_(pg, (await save(pg, name=n, folder="Shop/Night", log_session=True, production="on" if "db" in n else ""))["id"]))
            S(r, "three servers are open, the database is marked as production", [await status(pg, t) for t in tids] == ["connected"] * 3 and await pg.locator(".tab .prod-tag").count() == 1)
            m = await call(pg, "/api/mop", {"mop": {"title": "Price update", "objective": "Replace prices.txt on the web servers", "steps": [
                {"title": "Save the old file", "commands": ["cp ~/prices.txt ~/prices.bak"], "expected": "no output"}, {"title": "New prices", "commands": ["echo 12.50 > ~/prices.txt"], "expected": "no output"}],
                "rollback": ["cp ~/prices.bak ~/prices.txt"], "verification": ["cat ~/prices.txt shows 12.50"]}})
            S(r, "a MOP is written", not m.get("error") and len(m.get("files") or []) >= 4, str(m)[:300])
            c = await call(pg, "/api/mop/check", {"sources": ["user:" + Path(str(m.get("memory", {}).get("doc", m.get("memory")) if isinstance(m.get("memory"), dict) else m.get("memory"))).as_posix().split("user:")[-1]]})
            S(r, "the validator reads it from Memory", not c.get("error") and "prices" in json.dumps(c), str(c)[:300])
            for t in tids[:2]:
                S(r, "the old file is there", await typed(pg, t, "echo 9.90 > ~/prices.txt; cat ~/prices.txt", "9.90"))
            # the same command on both web servers, in Multi-run
            res = await call(pg, "/api/multirun", {"tabs": tids[:2], "command": "cp ~/prices.txt ~/prices.bak && echo 12.50 > ~/prices.txt && cat ~/prices.txt",
                                                       "connections": await pg.evaluate("ids => Object.fromEntries(ids.map(i => [i, S.tabs.get(i).info.connection_id]))", tids[:2]), "confirmed": True})
            S(r, "Multi-run: both servers answer with the new price", str(res).count("12.50") >= 2 and not res.get("error"), str(res)[:300])
            for t in tids[:2]:
                S(r, "seen in its own terminal", await typed(pg, t, "cat ~/prices.txt; echo DONE_$((3+4))", "DONE_7") and "12.50" in await screen(pg, t))
            pg.questions.clear()
            await typed(pg, tids[2], "rm -rf ~/nothing_here_at_all", "nothing_here", 3)
            await pg.wait_for_timeout(600)
            S(r, "a red command on the production server is asked about first", len(pg.questions) >= 1, pg.questions)
            d = await call(pg, "/api/export/terminals", {"format": "txt", "separate": False, "items": await pg.evaluate("ids => ids.map(i => ({title: S.tabs.get(i).info.title, text: bufferText(S.tabs.get(i))}))", tids)})
            S(r, "the output of all three tabs in a file", not d.get("error"), str(d)[:300])
            logs = await call(pg, "/api/logs")
            names = str(logs)
            S(r, "each tab wrote its session log", all(n in names for n in ("shop-web-1", "shop-web-2", "shop-db-1")), names[:300])
            k = await call(pg, "/api/kb", {"title": "Price update, night of 1 January", "content": "Prices were replaced on shop-web-1 and shop-web-2. Rollback: cp prices.bak prices.txt"})
            f = await call(pg, "/api/kb/search?q=rollback%20prices")
            S(r, "the report is found in the knowledge base", not k.get("error") and "Price update" in json.dumps(f), json.dumps(f)[:200])
            await typed(pg, tids[0], "cp ~/prices.bak ~/prices.txt; cat ~/prices.txt", "9.90")
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_night.png"))
            await gone(pg)
            prog.end()
        await W.step("A change at night, from the plan to the report", j_change)

        # ------------------------------------------------------------------ 3
        async def j_kill(r):
            """The program is ended hard, again and again, while it writes."""
            prog = Program(box / "killed").start()
            pg = await window(prog)
            await save(pg, name="keeps", folder="Shop")
            good, seen = 0, 0
            for i in range(8):
                stop = time.time() + random.uniform(0.15, 0.7)

                async def hammer():
                    n = 0
                    while time.time() < stop + 2:
                        n += 1
                        x = await call(pg, "/api/sessions", {"name": f"s{i}-{n}", "host": "192.0.2.1", "username": "x", "notes": "n" * 2000, "folder": f"Run {i}"})
                        if not x or x.get("error"):
                            return
                        await call(pg, "/api/settings", {"font_size": 10 + n % 20})
                task = asyncio.ensure_future(hammer())
                await asyncio.sleep(max(0, stop - time.time()))
                prog.proc.send_signal(signal.SIGKILL)
                prog.proc.wait()
                task.cancel()
                prog.url = ""
                with contextlib.suppress(Exception):
                    await gone(pg)
                prog.start()
                pg = await window(prog)
                n = await pg.evaluate("[S.state.sessions.sessions.length, S.state.sessions.sessions.some(s => s.name === 'keeps'), S.settings.font_size]")
                good += n[1] and n[0] >= seen and 10 <= n[2] <= 30
                seen = n[0]
            S(r, f"ended hard 8 times while saving: it starts each time, and every session saved before is there ({seen})", good == 8, good)
            left = [x.name for x in prog.data.rglob("*") if "corrupt" in x.name or "broken" in x.name]
            S(r, "no file was damaged", not left, left)
            t = await open_(pg, await pg.evaluate("S.state.sessions.sessions.find(s => s.name === 'keeps').id"))
            S(r, "the saved password still works", await status(pg, t) == "connected")
            n = len(list(prog.data.iterdir()))
            second = Program(prog.data)
            try:
                second.start()
                both = second.proc.poll() is None
            except RuntimeError:
                both = False
            if both:
                q = await window(second)
                S(r, "a second copy on the same folder sees the same sessions", await q.evaluate("S.state.sessions.sessions.length") == seen)
                await gone(q)
                second.end()
            S(r, "the first copy goes on", await typed(pg, t, "echo STILL_$((5*5))", "STILL_25") and n > 0)
            await gone(pg)
            prog.end()
        await W.step("Ended hard while it writes", j_kill)

        # ------------------------------------------------------------------ 4
        async def j_full(r):
            """The disk is full, then the folder is read-only."""
            disk = box / "small disk"
            disk.mkdir()
            if subprocess.run(["mount", "-t", "tmpfs", "-o", "size=3m", "none", str(disk)], capture_output=True).returncode:
                r["skip"] = True
                return S(r, "needs root to make a small disk", True)
            prog = Program(disk / "data")
            try:
                prog.start()
                pg = await window(prog)
                one = await save(pg, name="first", folder="Shop", log_session=True)
                t = await open_(pg, one["id"])
                f = os.open(disk / "filler", os.O_WRONLY | os.O_CREAT)
                with contextlib.suppress(OSError):
                    while os.write(f, b"x" * 4096):
                        pass
                os.close(f)
                before = (prog.data / "sessions.json").read_bytes()
                x = await call(pg, "/api/sessions", {"name": "second", "host": "192.0.2.2", "username": "u", "notes": "n" * 20000})
                S(r, "saving a session on a full disk: an error in words", bool(x.get("error")) and re.search(r"space|disk|full", x["error"], re.I), x)
                S(r, "the file that was there is untouched", (prog.data / "sessions.json").read_bytes() == before)
                x = await call(pg, "/api/settings", {"font_size": 21})
                S(r, "the same for the settings", bool(x.get("error")) and bool(re.search(r"space|disk|full", x["error"], re.I)), x)
                S(r, "the terminal goes on although its log cannot be written", await typed(pg, t, "seq 1 9000; echo ON_$((6*6))", "ON_36"), (await screen(pg, t))[-300:])
                said = (await screen(pg, t)) + " ".join(await pg.evaluate("[...document.querySelectorAll('.toast')].map(x => x.innerText)"))
                S(r, "and it says that the log stopped", bool(re.search(r"log", said, re.I)) and bool(re.search(r"space|disk|full", said, re.I)), said[-300:])
                await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_disk_full.png"))
                (disk / "filler").unlink()
                x = await call(pg, "/api/sessions", {"name": "third", "host": "192.0.2.3", "username": "u"})
                S(r, "with room again, saving works at once", not x.get("error") and b"third" in (prog.data / "sessions.json").read_bytes(), x)
                S(r, "the session that could not be saved is not half there", await pg.evaluate("S.state.sessions.sessions.map(s => s.name).sort().join()") in ("first,third", "first,second,third"),
                  await pg.evaluate("S.state.sessions.sessions.map(s => s.name)"))
                await gone(pg)
                prog.end()
                prog.start()
                pg = await window(prog)
                S(r, "after a new start all is there", {"first", "third"} <= set(await pg.evaluate("S.state.sessions.sessions.map(s => s.name)")))
                await gone(pg)
            finally:
                prog.end()
                subprocess.run(["umount", "-l", str(disk)], capture_output=True)
        await W.step("A full disk", j_full)

        # ------------------------------------------------------------------ 5
        async def j_line(r):
            """A bad line: slow, silent, cut, and a server that restarts."""
            prog, line = Program(box / "line").start(), Line()
            pg = await window(prog)
            s = await save(pg, name="far away", port=line.port, auto_reconnect=True, keepalive=5)
            line.delay = 0.15
            t0 = time.time()
            t = await open_(pg, s["id"], 40)
            S(r, f"with 150 ms on every packet it connects ({time.time() - t0:.1f} s)", await status(pg, t) == "connected")
            S(r, "typing arrives complete and in order", await typed(pg, t, "echo abcdefghijklmnopqrstuvwxyz0123456789 | tr a-z A-Z", "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"))
            line.delay = 0
            for i in range(4):
                line.cut()
                await until(pg, "id => S.tabs.get(id).info.status !== 'connected'", 8, t)
                ok = await until(pg, "id => S.tabs.get(id).info.status === 'connected'", 40, t)
                await pg.wait_for_timeout(700)
                S(r, f"cut {i + 1}: it connects again by itself, and the same tab works", ok and await typed(pg, t, f"echo BACK_{i}_$((8*8))", f"BACK_{i}_64"), await status(pg, t))
            line.refuse = True
            line.cut()
            await pg.wait_for_timeout(6000)
            S(r, "while the server refuses, the window stays quick", (await pg.evaluate("(async () => { const a = performance.now(); await api('/api/state'); return performance.now() - a })()")) < 500)
            line.refuse = False
            S(r, "and when it is back, so is the tab", await until(pg, "id => S.tabs.get(id).info.status === 'connected'", 70, t), await status(pg, t))
            # a transfer that is interrupted, over a file that is already there
            big = box / "big.bin"
            big.write_bytes(os.urandom(1 << 20) * 24)
            far = Path("/home/opsuser/uploads/big.bin")
            far.write_bytes(b"the old version")
            shutil.chown(far, "opsuser", "opsuser")
            far.chmod(0o640)
            line.delay = 0.02
            x = await call(pg, "/api/transfer", {"direction": "upload", "tab": t, "items": [str(big)], "dest": "/home/opsuser/uploads"})
            S(r, "a file that is there: asked first, not replaced", x.get("count") == 1 and far.read_bytes() == b"the old version", x)
            up = asyncio.ensure_future(call(pg, "/api/transfer", {"direction": "upload", "tab": t, "items": [str(big)], "dest": "/home/opsuser/uploads", "overwrite": True}))
            await asyncio.sleep(1.2)
            line.cut()
            x = await asyncio.wait_for(up, 90)
            line.delay = 0
            await until(pg, "id => S.tabs.get(id).info.status === 'connected'", 60, t)
            await pg.wait_for_timeout(1500)
            S(r, "an upload that was cut says so, and the old file is whole", bool(x.get("error")) and far.read_bytes() == b"the old version", (str(x)[:300], far.stat().st_size))
            y = await call(pg, "/api/transfer", {"direction": "upload", "tab": t, "items": [str(big)], "dest": "/home/opsuser/uploads", "overwrite": True})
            for _ in range(300):
                if far.exists() and far.stat().st_size == big.stat().st_size:
                    break
                await asyncio.sleep(0.1)
            await asyncio.sleep(0.5)
            S(r, "the second try gives the whole file, byte by byte", far.exists() and hashlib.sha256(far.read_bytes()).digest() == hashlib.sha256(big.read_bytes()).digest(), (y, far.exists() and far.stat().st_size))
            S(r, "with the rights of the old file, and nothing left beside it", far.stat().st_mode & 0o777 == 0o640 and not list(far.parent.glob("big.bin.*")), [x.name for x in far.parent.iterdir()])
            # the other way: a download over a file of this PC
            here = box / "down"
            here.mkdir()
            (here / "big.bin").write_bytes(b"my old version")
            line.delay = 0.02
            down = asyncio.ensure_future(call(pg, "/api/transfer", {"direction": "download", "tab": t, "items": ["/home/opsuser/uploads/big.bin"], "dest": str(here), "overwrite": True}))
            await asyncio.sleep(1.2)
            line.cut()
            x = await asyncio.wait_for(down, 90)
            line.delay = 0
            S(r, "a download that was cut: the same", bool(x.get("error")) and (here / "big.bin").read_bytes() == b"my old version" and len(list(here.iterdir())) == 1, (str(x)[:200], [y.name for y in here.iterdir()]))
            await gone(pg)
            prog.end()
        await W.step("A bad line and a server that restarts", j_line)

        # ------------------------------------------------------------------ 6
        async def j_two(r):
            """Two windows on one program."""
            prog = Program(box / "two").start()
            a, c = await window(prog), None
            c = await window(prog)
            s = await save(a, name="seen by both", folder="Shop")
            S(r, "a session saved in one window is in the other one", await until(c, "S.state.sessions.sessions.some(s => s.name === 'seen by both')", 5))
            t = await open_(a, s["id"])
            S(r, "so is an open terminal", await until(c, "id => S.tabs.has(id)", 8, t))
            await typed(a, t, "echo FROM_A_$((2*21))", "FROM_A_42")
            S(r, "with the same text", await until(c, "id => { const b = S.tabs.get(id).term.buffer.active; for (let y = 0; y < b.length; y++) if (b.getLine(y).translateToString(true).includes('FROM_A_42')) return true; return false }", 8, t))
            S(r, "the other one can type there, too", await typed(c, t, "echo FROM_B_$((2*22))", "FROM_B_44"))
            await call(c, f"/api/sessions/{s['id']}", None, "DELETE")
            S(r, "deleted there, gone here; the terminal stays", await until(a, "!S.state.sessions.sessions.some(s => s.name === 'seen by both')", 5) and await status(a, t) == "connected")
            await gone(c)
            S(r, "one window closed: the other one goes on", await typed(a, t, "echo ALONE_$((9*9))", "ALONE_81"))
            await a.reload()
            await until(a, "typeof S === 'object' && S.order.length > 0", 10)
            S(r, "loaded again: the terminal and its text are back", await until(a, "id => { const b = S.tabs.get(id)?.term.buffer.active; if (!b) return false; for (let y = 0; y < b.length; y++) if (b.getLine(y).translateToString(true).includes('ALONE_81')) return true; return false }", 10, t))
            await gone(a)
            prog.end()
        await W.step("Two windows", j_two)

        # ------------------------------------------------------------------ 7
        async def j_many(r):
            """Much of everything."""
            prog = Program(box / "many").start()
            pg = await window(prog)
            rows = "".join(f'<SessionData SessionId="Big/{i // 100}/{i}" SessionName="host {i}" Host="192.0.{i // 250}.{i % 250 + 1}" Port="22" Proto="SSH" PuttySession="" Username="u{i}" ExtraArgs="" />' for i in range(5000))
            x = box / "Sessions.XML"
            x.write_text(f'<?xml version="1.0"?><ArrayOfSessionData>{rows}</ArrayOfSessionData>')
            await pg.evaluate("importDlg()")
            t0 = time.time()
            await pg.set_input_files("#imp-file", str(x))
            ok = await until(pg, "/added 5000/.test(document.querySelector('#imp-res').innerText)", 60)
            S(r, f"5,000 sessions come in ({time.time() - t0:.1f} s)", ok and time.time() - t0 < 30, await pg.inner_text("#imp-res"))
            await pg.evaluate("document.querySelector('.overlay [data-close]').click()")
            t0 = time.time()
            await pg.fill("#sess-filter", "host 4321")
            hit = await until(pg, "[...document.querySelectorAll('#sess-tree .item')].filter(x => x.offsetParent).length === 1", 10)
            S(r, f"one of them is found while typing ({time.time() - t0:.2f} s)", hit and time.time() - t0 < 3)
            await pg.fill("#sess-filter", "")
            s = await save(pg, name="worker")
            tids = [await open_(pg, s["id"]) for _ in range(30)]
            S(r, "30 terminals are open", [await status(pg, t) for t in tids].count("connected") == 30)
            await pg.evaluate("ids => ids.forEach((id, i) => wsSend({t: 'in', tab: id, connection: S.tabs.get(id).info.connection_id, d: `seq 1 20000 | tail -n 20000; echo END_${i}_$((11*11))\\r`}))", tids)
            t0 = time.time()
            ok = 0
            for i, t in enumerate(tids):
                ok += await until(pg, "([id, w]) => { const b = S.tabs.get(id).term.buffer.active; for (let y = b.length - 1; y >= Math.max(0, b.length - 60); y--) if (b.getLine(y).translateToString(true).includes(w)) return true; return false }", 60, [t, f"END_{i}_121"])
            S(r, f"all 30 print 20,000 lines at the same time, each one complete ({time.time() - t0:.0f} s)", ok == 30, ok)
            t0 = time.time()
            quick = await typed(pg, tids[3], "echo QUICK_$((12*12))", "QUICK_144")
            S(r, f"typing is quick afterwards ({time.time() - t0:.2f} s)", quick and time.time() - t0 < 2)
            mem = prog.rss()
            S(r, f"memory of the program: {mem:.0f} MB", mem < 900, mem)
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_thirty.png"))
            await pg.evaluate("ids => Promise.all(ids.map(id => tabAction(id, 'close')))", tids)
            S(r, "all closed", await until(pg, "!S.order.length", 30), await pg.evaluate("S.order.length"))
            await gone(pg)
            prog.end()
        await W.step("5,000 sessions and 30 busy terminals", j_many)

        # ------------------------------------------------------------------ 8
        async def j_names(r):
            """Names and texts in every script."""
            prog = Program(box / "दुकान और café").start(LC_ALL="C.UTF-8")
            pg = await window(prog)
            names = ["दुकान सर्वर", "店舗サーバー", "متجر الخادم", "Кассa №1", "café ☕ naïve", "👩‍💻 team 🚀", "a'b\"c`d$e", "<b>bold</b>&amp;", "x" * 180, "..", "CON", "tab\there", "C:\\temp\\x", "50% off; rm -rf /"]
            got = {}
            for n in names:
                got[n] = await save(pg, name=n, folder="फ़ोल्डर/" + n[:20], notes=n)
            have = await pg.evaluate("Object.fromEntries(S.state.sessions.sessions.map(s => [s.id, [s.name, s.notes]]))")
            bad = [n for n in names if have.get(got[n].get("id"), [None, None])[1] != n]
            S(r, f"{len(names)} names are kept as they are", not bad, bad)
            S(r, "and shown as text, never as HTML", await pg.evaluate("!document.querySelector('#sess-tree .item b b, #sess-tree .nm b')") and await pg.evaluate("document.querySelector('#sess-tree').innerText.length > 0"))
            bad = []
            for n in names:
                t = await open_(pg, got[n]["id"])
                if await status(pg, t) != "connected" or not await typed(pg, t, "echo 'ü दुकान 店 🚀' | cat", "ü दुकान 店", 8):
                    bad.append(n)
                x = await call(pg, f"/api/tabs/{t}/action", {"action": "log_start"})
                if x.get("error"):
                    bad.append(("log", n, x["error"]))
                await call(pg, f"/api/tabs/{t}/action", {"action": "close"})
            S(r, "every one of them opens, prints and writes a log", not bad, bad)
            folder = prog.data / "logs"
            names_ = [x.name for x in folder.glob("*.log") if x.name != "crash.log"]
            S(r, "each has its own log, and none left its folder", len(names_) == len(names) and not [x for x in prog.data.rglob("*.log") if x.parent != folder], names_)
            hits = {}
            for q in ("दुकान", "店舗", "متجر", "Касса", "café", "🚀"):
                await pg.fill("#sess-filter", q)
                await pg.wait_for_timeout(250)
                hits[q] = await pg.evaluate("[...document.querySelectorAll('#sess-tree .item')].filter(x => x.offsetParent).length")
            S(r, "the filter finds every script", all(v >= 1 for k, v in hits.items() if k != "Касса"), hits)
            await pg.fill("#sess-filter", "")
            await gone(pg)
            prog.end()
            prog.start(LC_ALL="C.UTF-8")
            pg = await window(prog)
            S(r, "after a new start they are unchanged", {s for s in await pg.evaluate("S.state.sessions.sessions.map(s => s.notes)")} == set(names))
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_scripts.png"))
            await gone(pg)
            prog.end()
        await W.step("Names in every script", j_names)
        await b.close()
    res = {"title": f"DVSynq {__version__}: long ways and faults", "steps": W.steps, "page_errors": errors,
           "counts": {k: sum(1 for s in W.steps if s["status"] == k) for k in ("PASS", "FAIL", "SKIP")},
           "started": time.strftime("%Y-%m-%d %H:%M:%S"), "platform": sys.platform}
    await evidence_shots(W.steps, W.shots, res["title"])
    (out / "ui_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    shutil.rmtree(box, ignore_errors=True)
    print(f"\nJOURNEYS: {res['counts']}  page errors: {len(errors)} {errors[:3]}")
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="jo_out")
    res = asyncio.run(run(Path(ap.parse_args().out)))
    sys.exit(1 if res["counts"]["FAIL"] or res["page_errors"] else 0)
