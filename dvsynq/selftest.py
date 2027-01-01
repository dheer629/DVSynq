"""--smoke (installation checks) and --selftest (end-to-end against in-process SSH server + mock LLM)."""
from __future__ import annotations

import asyncio
import json
import os
import socket
import sys
import tempfile
import threading
import time
import traceback
from pathlib import Path

RESULTS: list[tuple[str, bool, str]] = []


def check(name):
    def deco(fn):
        def run(*a, **k):
            t0 = time.time()
            try:
                info = fn(*a, **k) or ""
                RESULTS.append((name, True, f"{info} ({time.time() - t0:.2f}s)"))
            except Exception as e:
                RESULTS.append((name, False, f"{type(e).__name__}: {e}"))
                if os.environ.get("DT_DEBUG"):
                    traceback.print_exc()
        return run
    return deco


def _smoke(tmp: Path):
    @check("python runtime")
    def _():
        assert sys.version_info >= (3, 10), sys.version
        return sys.version.split()[0]
    _()

    @check("core modules import")
    def _():
        import aiohttp
        import paramiko
        return f"aiohttp {aiohttp.__version__}, paramiko {paramiko.__version__}"
    _()

    @check("files of the installation")
    def _():
        from . import verify
        r = verify.check(verify.here())
        assert not r["missing"] and not r["changed"] and (r["checked"] or not getattr(sys, "frozen", False)), verify.sentence(r)
        return verify.sentence(r)
    _()

    @check("optional modules")
    def _():
        out = []
        for m in ("serial", "webview", "winpty"):
            try:
                __import__(m)
                out.append(f"{m}=yes")
            except Exception:
                out.append(f"{m}=no")
        return ", ".join(out)
    _()

    @check("local OCR engine (images / scanned PDFs, offline)")
    def _():
        import io
        from PIL import Image, ImageDraw, ImageFont
        from . import ocr
        assert ocr.available(), ocr.status()
        im = Image.new("RGB", (900, 120), "white")
        ImageDraw.Draw(im).text((20, 30), "OCR check 4321", fill="black", font=ImageFont.load_default(48))
        b = io.BytesIO()
        im.save(b, "PNG")
        t = ocr.image_text(b.getvalue())
        assert "4321" in t and "check" in t.lower(), t
        import pypdfium2
        assert pypdfium2.PdfDocument  # scanned-PDF rendering available
        return repr(t)
    _()

    @check("data dir + secrets roundtrip (DPAPI on Windows)")
    def _():
        from .config import Store
        st = Store(tmp / "data")
        st.secrets.set("t", "s3cr3t")
        assert st.secrets.get("t") == "s3cr3t"
        return str(st.root)
    _()

    @check("frontend assets")
    def _():
        s = Path(__file__).parent / "static"
        for f in ("index.html", "app.js", "app.css", "vendor/xterm.js", "vendor/xterm.css", "vendor/addon-fit.js"):
            assert (s / f).exists(), f
        return "ok"
    _()

    @check("loopback server + token auth")
    def _():
        import urllib.request
        from .__main__ import _free_port, start_server
        port = _free_port()
        core, url, loop, stop = start_server(port, str(tmp / "srv"))
        try:
            try:
                urllib.request.build_opener(urllib.request.ProxyHandler({})).open(f"http://127.0.0.1:{port}/api/state", timeout=5)
                raise AssertionError("no-token request was not rejected")
            except urllib.error.HTTPError as e:
                assert e.code == 403
            req = urllib.request.Request(f"http://127.0.0.1:{port}/api/state", headers={"X-DT-Token": core.token})
            d = json.loads(urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=5).read())
            assert d["version"]
        finally:
            stop()
        return f"port {port}"
    _()

    @check("local shell in a real terminal")
    def _():
        from .config import Store
        from .transports import LocalTransport
        got, ended = bytearray(), []
        t = LocalTransport({"protocol": "local", "shell": "cmd.exe" if os.name == "nt" else "/bin/sh"}, Store(tmp / "shell"), got.extend, ended.append)
        t.connect()
        t.start_reader()
        time.sleep(1)
        t.write(b"set /a 40+2\r" if os.name == "nt" else b"echo $((40+2))\r")
        end = time.time() + 15
        while time.time() < end and b"42" not in got and not ended:
            time.sleep(0.1)
        alive = not ended
        t.close()
        assert t.mode in ("winpty", "pty") and b"42" in got and alive, (t.mode, ended, bytes(got[-200:]))
        return t.mode
    _()

    @check("local command exec")
    def _():
        from .transports import run_local
        code, out, err, to = run_local("echo dvsynq", 20)
        assert code == 0 and b"dvsynq" in out, (code, out, err)
        return "ok"
    _()

    @check("risk policy")
    def _():
        from .ai.policy import classify
        assert classify("kubectl get pods -A") == "safe"
        assert classify("kubectl delete ns x") == "dangerous"
        assert classify("cat x > /tmp/y") == "normal"
        return "ok"
    _()

    @check("MOP export txt/pdf/html/md")
    def _():
        from . import mop
        files = mop.save({"title": "Smoke MOP", "steps": [{"title": "Check", "commands": ["kubectl get nodes"]}]}, tmp / "docs",
                         ("txt", "pdf", "html", "md"))
        pdf = (tmp / "docs" / [f for f in files if f.endswith(".pdf")][0]).read_bytes()
        assert pdf.startswith(b"%PDF") and pdf.rstrip().endswith(b"%%EOF")
        txt = (tmp / "docs" / files[0]).read_bytes()
        assert b"\r\n" in txt
        return f"{len(files)} files"
    _()

    @check("knowledge base search")
    def _():
        from .kb import KnowledgeBase
        kb = KnowledgeBase(tmp / "kbdata")
        hits = kb.search("tunnel port already in use")
        assert hits, "no hits"
        return f"{len(kb.chunks)} chunks, top: {hits[0]['heading']}"
    _()

    @check("masking + JWT decoder")
    def _():
        from .ai.privacy import Masker, decode_jwt
        m = Masker(b"k" * 32)
        out = m.mask("password=hunter2 imsi=404451234567890 Authorization: Bearer abc.def.ghi")
        assert "hunter2" not in out and "404451234567890" not in out and "40445" in out, out
        import base64
        enc = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).decode().rstrip("=")  # noqa: E731
        tok = enc({"alg": "RS256"}) + "." + enc({"preferred_username": "opsuser", "exp": int(time.time()) + 600}) + ".sig"
        assert decode_jwt(tok)["subject"] == "opsuser"
        return "ok"
    _()


def _selftest(tmp: Path):
    from .testing import TestSSHServer
    os.environ["DVSYNQ_HOME"] = str(tmp / "e2e")
    srv = TestSSHServer()

    async def scenario():
        from .config import Store
        from .server import App
        core = App(Store(tmp / "e2e"))
        await core.startup()
        events = []
        core.emit = lambda ev: events.append(ev)  # type: ignore[assignment]
        core.tabs._emit = core.emit
        s = core.store.upsert_session({"name": "test", "host": "127.0.0.1", "port": srv.port, "username": "tester",
                                       "auth": "password", "save_password": True, "folder": "Lab"}, "secret")
        tab = await core.open_session("test")
        assert tab.status == "connected", (tab.status, tab.reason)
        r = await core.tabs.exec(tab, "echo hello-exec; (exit 3)", 20)
        assert r["exit_code"] == 3 and "hello-exec" in r["stdout"], r
        core.tabs.write(tab, "echo typed-in\r")
        m, _, _ = await core.tabs.wait_for(tab, r"typed-in\s*\r?\n", 10)
        r2 = await core.tabs.exec(tab, "echo visible-cmd", 20)
        assert r2["exit_code"] == 0 and "visible-cmd" in r2["stdout"], r2
        sf = tab.transport.sftp()
        p = tmp / "sftp_test.txt"
        p.write_text("sftp works")
        assert sf.open(str(p)).read() == b"sftp works"
        # tunnel L to a local echo server
        echo = socket.socket()
        echo.bind(("127.0.0.1", 0))
        echo.listen(5)
        eport = echo.getsockname()[1]

        def echo_one(c):
            try:
                c.settimeout(10)
                d = c.recv(100)
                if d:
                    c.sendall(b"ECHO:" + d)
            except OSError:
                pass
            finally:
                c.close()

        def echo_srv():
            while True:
                try:
                    c, _ = echo.accept()
                except OSError:
                    return
                threading.Thread(target=echo_one, args=(c,), daemon=True).start()
        threading.Thread(target=echo_srv, daemon=True).start()
        spec = core.tunnels.upsert({"type": "L", "session": s["id"], "listen_port": 0, "dest_host": "127.0.0.1", "dest_port": eport})
        info = await asyncio.get_running_loop().run_in_executor(None, core.tunnels.start, spec["id"])
        c = socket.create_connection(("127.0.0.1", info["listen_port"]), timeout=5)
        c.sendall(b"ping")
        got = c.recv(100)
        assert got == b"ECHO:ping", got
        core.tunnels.stop(spec["id"])
        core.tabs.close(tab)
        await core.shutdown()
        echo.close()
        return f"exec/typed/visible/sftp/tunnel ok, {len(events)} events"

    @check("end-to-end SSH/SFTP/tunnel")
    def _():
        return asyncio.run(scenario())
    _()
    srv.close()


def run(full: bool = False) -> int:
    tmp = Path(tempfile.mkdtemp(prefix="dvsynq_selftest_"))
    _smoke(tmp)
    if full:
        try:
            _selftest(tmp)
        except Exception as e:
            RESULTS.append(("selftest bootstrap", False, str(e)))
    w = max(len(n) for n, _, _ in RESULTS)
    fails = 0
    for n, ok, info in RESULTS:
        fails += not ok
        print(f"[{'PASS' if ok else 'FAIL'}] {n.ljust(w)}  {info}")
    print(f"\nRESULT: {len(RESULTS) - fails}/{len(RESULTS)} passed")
    try:
        with open(os.path.join(tempfile.gettempdir(), "dvsynq_selftest.txt"), "w", encoding="utf-8") as f:
            for n, ok, info in RESULTS:
                f.write(f"[{'PASS' if ok else 'FAIL'}] {n}  {info}\n")
            f.write(f"RESULT: {len(RESULTS) - fails}/{len(RESULTS)} passed\n")
    except Exception:
        pass
    return 1 if fails else 0
