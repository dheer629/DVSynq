"""SecureCRT-style automation scripts in Python.

Scripts live in <data>/scripts/*.py and get a ready `dt` object:

    tab = dt.open("web-01")          # open saved session -> tab id
    dt.send(tab, "kubectl get nodes\\r")
    dt.wait_for(tab, r"\\$ $", timeout=20)
    r = dt.run(tab, "uptime")               # {'exit_code', 'stdout', ...}
    dt.log(r["stdout"])
    dt.broadcast("df -h")                   # to all connected tabs
    lines = dt.screen(tab, 50)
    dt.prompt("Continue?")                  # not available headless -> returns ''
"""
from __future__ import annotations

import asyncio
import io
import threading
import time
import traceback
import uuid
from contextlib import redirect_stdout
from typing import Any


class ScriptAPI:
    def __init__(self, app, run_id: str, review=False):
        self.review = review
        self._app = app
        self._loop = app.loop
        self._run_id = run_id
        self.cancelled = False
        self.lines: list[str] = []
        self._from: dict[str, int] = {}          # per tab: where wait_for looks from, so that an answer which came quickly is not missed

    def _call(self, coro, timeout: float | None = None):
        fut = asyncio.run_coroutine_threadsafe(coro, self._loop)
        return fut.result(timeout)

    def _check(self):
        if self.cancelled:
            raise SystemExit("script cancelled")

    def log(self, *a: Any) -> None:
        msg = " ".join(str(x) for x in a)
        self.lines.append(msg)
        self._loop.call_soon_threadsafe(self._app.emit, {"t": "script_log", "run": self._run_id, "msg": msg})

    def tabs(self) -> list[dict]:
        return self._app.tabs.list()

    def open(self, session: str, password: str | None = None) -> str:
        self._check()
        if self.review:                                    # started by Brain: every session it opens has its own question
            res = self._call(self._app.agent._call_tool(
                {"id": self._run_id, "name": "open_session", "arguments": {
                    "session": session, "reason": "The approved script opens this session.", **({"password": password} if password else {})}},
                self._app.masker()))
            if res.get("error"):
                raise RuntimeError(res["error"])
            if res.get("status") != "connected":
                raise RuntimeError(f"connect failed: {res.get('status')} {res.get('reason') or ''}")
            return res["id"]

        async def go():
            s = self._app.store.find_session(session)
            if not s:
                raise KeyError(f"session '{session}' not found")
            t = await self._app.tabs.open(s, password)
            for _ in range(150):
                if t.status != "connecting":
                    break
                await asyncio.sleep(0.1)
            if t.status != "connected":
                raise RuntimeError(f"connect failed: {t.status} {t.reason}")
            return t.id
        return self._call(go(), 60)

    def _tab(self, tab: str):
        t = self._app.tabs.get(tab)
        if not t:
            raise KeyError(f"tab '{tab}' not found")
        return t

    def send(self, tab: str, text: str) -> None:
        self._check()
        t = self._tab(tab)
        if self.review:
            result = self._call(self._app.agent._call_tool(
                {"id": self._run_id, "name": "send_keys", "arguments": {"tab": t.id, "text": text, "enter": False}},
                self._app.masker()))
            if result.get("error"):
                raise RuntimeError(result["error"])
            return
        self._from[t.id] = t.stream_end
        self._loop.call_soon_threadsafe(self._app.tabs.write, t, text)

    def sendline(self, tab: str, text: str) -> None:
        self.send(tab, text + "\r")

    def wait_for(self, tab: str, pattern: str, timeout: float = 30) -> str:
        self._check()
        t = self._tab(tab)

        async def go():
            m, _, end = await self._app.tabs.wait_for(t, pattern, timeout, since=self._from.get(t.id))
            self._from[t.id] = end
            return m.group(0)
        try:
            return self._call(go(), timeout + 5)
        except Exception:
            return ""

    def run(self, tab: str, command: str, timeout: float = 60) -> dict:
        self._check()
        if self.review:
            return self._call(self._app.agent._exec(self._tab(tab).id, command, timeout))
        return self._call(self._app.tabs.exec(self._tab(tab), command, timeout), timeout + 10)

    def screen(self, tab: str, lines: int = 100) -> list[str]:
        return self._tab(tab).tail_lines(lines)

    def broadcast(self, text: str, enter: bool = True) -> int:
        n = 0
        for t in list(self._app.tabs.tabs.values()):
            if t.status == "connected":
                self.send(t.id, text + ("\r" if enter else ""))
                n += 1
        return n

    def sleep(self, s: float) -> None:
        end = time.time() + s
        while time.time() < end:
            self._check()
            time.sleep(max(0.0, min(0.2, end - time.time())))

    def prompt(self, _msg: str) -> str:
        return ""


class ScriptRunner:
    def __init__(self, app):
        self.app = app
        self.dir = app.store.root / "scripts"
        self.dir.mkdir(exist_ok=True)
        ex = self.dir / "example_health_check.py"
        if not ex.exists():
            ex.write_text(
                '# DVSynq script example. `dt` is injected.\n'
                'for t in dt.tabs():\n'
                '    if t["status"] == "connected" and t["supports_exec"]:\n'
                '        r = dt.run(t["id"], "hostname; uptime; df -h / | tail -1")\n'
                '        dt.log(f"== {t[\'title\']} ==\\n{r[\'stdout\']}")\n', encoding="utf-8")
        self.runs: dict[str, dict] = {}

    def list(self) -> list[dict]:
        return [{"name": p.name, "size": p.stat().st_size, "modified": p.stat().st_mtime}
                for p in sorted(self.dir.glob("*.py"))]

    def read(self, name: str) -> str:
        return (self.dir / _safe(name)).read_text(encoding="utf-8")

    def write(self, name: str, code: str) -> str:
        p = self.dir / _safe(name)
        compile(code, p.name, "exec")  # syntax check before saving
        p.write_text(code, encoding="utf-8")
        return p.name

    def delete(self, name: str) -> None:
        (self.dir / _safe(name)).unlink(missing_ok=True)

    def start(self, name: str | None = None, code: str | None = None, timeout: float = 600, review: bool = False) -> str:
        if code is None:
            code = self.read(name or "")
        run_id = "r" + uuid.uuid4().hex[:6]
        api = ScriptAPI(self.app, run_id, review)
        rec = {"id": run_id, "name": name or "<inline>", "status": "running", "output": "", "api": api,
               "started": time.time()}
        self.runs[run_id] = rec
        done = threading.Event()
        rec["done"] = done

        def target():
            buf = io.StringIO()
            try:
                with redirect_stdout(buf):
                    exec(compile(code, rec["name"], "exec"), {"dt": api, "__name__": "__dvsynq__"})
                rec["status"] = "finished"
            except SystemExit as e:
                rec["status"] = "cancelled" if api.cancelled else f"exited {e}"
            except Exception:
                rec["status"] = "error"
                buf.write(traceback.format_exc())
            rec["output"] = buf.getvalue()[-20000:]
            rec["log"] = "\n".join(api.lines)[-20000:]        # dt.log(): shown live in the window, and returned to Brain
            done.set()
            self.app.loop.call_soon_threadsafe(self.app.emit, {"t": "script_done", "run": run_id,
                                                               "status": rec["status"], "output": rec["output"]})
        threading.Thread(target=target, daemon=True, name=f"script-{run_id}").start()
        return run_id

    async def wait(self, run_id: str, timeout: float = 120) -> dict:
        rec = self.runs[run_id]
        await asyncio.get_running_loop().run_in_executor(None, rec["done"].wait, timeout)
        return {k: v for k, v in rec.items() if k not in ("api", "done")}

    def cancel(self, run_id: str) -> None:
        rec = self.runs.get(run_id)
        if rec:
            rec["api"].cancelled = True


def _safe(name: str) -> str:
    import re
    n = re.sub(r"[^A-Za-z0-9._-]", "_", name or "script")
    return n if n.endswith(".py") else n + ".py"
