"""dvsynq - the DVSynq AI command line.

  dvsynq                                   open the DVSynq window
  dvsynq connect web-01                      open a session tab (in the running window, or start one)
  dvsynq sessions [--json]                 list saved sessions
  dvsynq kube web-01 [-n NS] [--context C]   Kubernetes health sweep over SSH
  dvsynq monitor [web-01 ...] [--watch 30]   load / memory / disk / latency of hosts
  dvsynq sftp web-01 ls [PATH]               File transfer: ls | get REMOTE [LOCAL] | put LOCAL [REMOTE]  (--scp forces SCP)
  dvsynq ai [--session web-01]               interactive DVSynq Brain chat in this console
  dvsynq ask "Why are my pods restarting?" [--session web-01 ...] [--attach FILE] [--mode readonly|ask|auto]
  dvsynq history [QUERY] [--source agent]  command history (dvsynq.db)
  dvsynq kube web-01 blocker -n NS          what holds Flux and Helm up, and why
  dvsynq cert example.net[:443] [--via S]  certificate: expiry, name, chain; exit code 1 when something is wrong
  dvsynq check-yaml FILE... [--old FILE]    check YAML before a commit; runs nothing, exit code 1 when something must be fixed
  dvsynq check-mop FILE [--reference FILE]  check a procedure; runs nothing, exit code 1 when something must be fixed
  dvsynq config [--path]                   show dvsynq.yaml (settings) location / contents
  dvsynq version

Session names match the session name or Folder/Name, case-insensitively. Saved passwords, keys and
Vault identities are used; otherwise you are asked for the password (never echoed, never stored)."""
from __future__ import annotations

import argparse
import asyncio
import getpass
import json
import os
import sys
import time
from pathlib import Path

from . import APP_NAME, __version__, brand
from .config import AI_OFF
from .tasks import background

COMMANDS = ("connect", "sessions", "kube", "monitor", "sftp", "scp", "ai", "ask", "history", "config", "login", "check-mop", "check-yaml", "cert", "version", "help")
C = {"cyan": "\x1b[96m", "violet": "\x1b[95m", "dim": "\x1b[2m", "red": "\x1b[91m", "yellow": "\x1b[93m", "green": "\x1b[92m",
     "bold": "\x1b[1m", "off": "\x1b[0m"}


def _color_ok() -> bool:
    if os.environ.get("NO_COLOR"):
        return False
    try:
        if sys.platform.startswith("win"):
            import ctypes
            k = ctypes.windll.kernel32
            h = k.GetStdHandle(-11)
            mode = ctypes.c_uint32()
            if k.GetConsoleMode(h, ctypes.byref(mode)):
                k.SetConsoleMode(h, mode.value | 0x0004)
        return sys.stdout.isatty()
    except Exception:
        return False


COLOR = False


def c(name: str, s: str) -> str:
    return f"{C[name]}{s}{C['off']}" if COLOR else s


def out(*a, **k):
    print(*a, **k, flush=True)


def banner() -> None:
    out(c("cyan", "DVSynq") + " " + c("violet", "AI") + c("dim", f" {__version__} · {brand.TAGLINE} · by {brand.DEVELOPER}"))


# ====================================================================== running window (single instance)
def runtime_file(root: Path) -> Path:
    return root / "runtime.json"


def write_runtime(root: Path, port: int, token: str) -> None:
    p = runtime_file(root)
    p.write_text(json.dumps({"port": port, "token": token, "pid": os.getpid(), "version": __version__,
                             "started": time.time()}), encoding="utf-8")
    try:
        os.chmod(p, 0o600)
    except Exception:
        pass


def clear_runtime(root: Path) -> None:
    try:
        d = json.loads(runtime_file(root).read_text(encoding="utf-8"))
        if d.get("pid") == os.getpid():
            runtime_file(root).unlink()
    except Exception:
        pass


def running_gui(root: Path) -> dict | None:
    try:
        d = json.loads(runtime_file(root).read_text(encoding="utf-8"))
    except Exception:
        return None
    try:
        import psutil
        if not psutil.pid_exists(int(d["pid"])):
            return None
    except Exception:
        pass
    if _gui_call(d, "GET", "/api/brand", timeout=3) is None:     # a copy that does not answer in 3 s is not usable
        return None
    return d


def _gui_call(d: dict, method: str, path: str, body: dict | None = None, timeout: float = 40):
    import urllib.request
    req = urllib.request.Request(f"http://127.0.0.1:{d['port']}{path}", method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"X-DT-Token": d["token"], "Content-Type": "application/json"})
    try:
        # loopback only: never through the system / corporate proxy (WinINET settings would otherwise send 127.0.0.1
        # to the proxy and every start would wait for its timeout)
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(req, timeout=timeout) as r:
            return json.loads(r.read().decode() or "{}")
    except Exception:
        return None


# ====================================================================== headless core
RISK_COLOUR = {"safe": "green", "read": "green", "dangerous": "red"}          # anything else: yellow, check first
RISK_WORD = {"safe": "SAFE, only reads", "read": "SAFE, only reads", "dangerous": "NOT SAFE"}


class Headless:
    """An in-process DVSynq engine (no window, no tunnel autostart) for CLI commands."""

    def __init__(self, data_dir: str | None):
        from .config import Store
        from .server import App
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        self.store = Store(Path(data_dir)) if data_dir else Store()
        self.core = App(self.store, cli=True)
        self.loop.run_until_complete(self.core.startup())

    def run(self, coro):
        return self.loop.run_until_complete(coro)

    async def open(self, name: str, quiet: bool = False):
        s = self.store.find_session(name)
        if not s:
            raise SystemExit(f"dvsynq: no saved session named '{name}' (see: dvsynq sessions)")
        if not quiet:
            out(c("dim", f"connecting to {s['name']} ({s.get('username') or ''}@{s['host']}:{s['port']}) ..."))
        tab = await self.core.open_session(s["id"])
        for _ in range(10):
            if tab.status != "need_answer":
                break
            q = tab.question
            if not sys.stdin or not sys.stdin.isatty():
                raise SystemExit(f"dvsynq: {s['name']}: {q.refused}. Connect once in the window, or run this command in a terminal, and answer the question.\n{q.text}")
            ans = await self.loop.run_in_executor(None, input, q.text)
            if tab.prompt_fut and not tab.prompt_fut.done():
                tab.prompt_fut.set_result(ans)
            t0 = time.time()
            await asyncio.sleep(0.2)
            while (tab.status == "connecting" or (tab.status == "need_answer" and tab.question is q)) and time.time() - t0 < 30:
                await asyncio.sleep(0.1)
        for _ in range(2):
            if tab.status == "need_password":
                if not sys.stdin or not sys.stdin.isatty():
                    raise SystemExit(f"dvsynq: {s['name']} needs a password - save it in the session or run interactively")
                pw = await self.loop.run_in_executor(None, getpass.getpass, f"password for {s.get('username') or ''}@{s['host']}: ")
                await self.core.tabs.reconnect(tab, pw)
                t0 = time.time()
                while tab.status == "connecting" and time.time() - t0 < 30:
                    await asyncio.sleep(0.1)
        if tab.status != "connected":
            raise SystemExit(f"dvsynq: {s['name']}: {tab.status} {getattr(tab, 'reason', '')}".strip())
        return tab

    def close(self):
        if getattr(self, "restore_ai", None):              # --provider was for this run only: put the saved choice back
            try:
                ai = self.store.settings["ai"]
                if any(ai.get(k) != v for k, v in self.restore_ai.items()):
                    ai.update(self.restore_ai)
                    self.store.save_settings()
            except Exception:
                pass
            self.restore_ai = None
        try:
            self.run(self.core.shutdown())
        except Exception:
            pass
        try:
            self.core.history.close()
        except Exception:
            pass


# ====================================================================== commands
def cmd_sessions(a) -> int:
    from .config import Store
    st = Store(Path(a.data_dir)) if a.data_dir else Store()
    rows = sorted(st.sessions, key=lambda s: ((s.get("folder") or "").lower(), s["name"].lower()))
    if a.filter:
        f = a.filter.lower()
        rows = [s for s in rows if f in (s.get("folder", "") + "/" + s["name"] + " " + s.get("host", "")).lower()]
    if a.json:
        out(json.dumps([{k: s.get(k) for k in ("id", "name", "folder", "protocol", "host", "port", "username")} for s in rows], indent=2))
        return 0
    banner()
    out(c("bold", f"Sessions · {len(rows)} session(s)"))
    cur = None
    for s in rows:
        if s.get("folder") != cur:
            cur = s.get("folder")
            out(c("violet", f"\n  {cur or '(root)'}/"))
        tun = f"  ⇄{len(s['tunnels'])}" if s.get("tunnels") else ""
        out(f"    {c('cyan', s['name']):<40} {s['protocol']:<6} {(s.get('username') + '@') if s.get('username') else ''}{s['host']}:{s['port']}{tun}")
    return 0


def cmd_connect(a) -> int:
    from .config import Store
    st = Store(Path(a.data_dir)) if a.data_dir else Store()
    s = st.find_session(a.session)
    if not s:
        out(f"dvsynq: no saved session named '{a.session}' (see: dvsynq sessions)")
        return 2
    gui = running_gui(st.root)
    if gui:
        r = _gui_call(gui, "POST", "/api/focus", {"session": s["id"]}, timeout=60)
        if r is not None:
            out(f"opened {s['name']} in the running DVSynq window")
            return 0
    out(f"starting DVSynq with {s['name']} ...")
    _spawn_gui(["--open", s["id"]] + (["--data-dir", a.data_dir] if a.data_dir else []))
    return 0


def _spawn_gui(extra: list[str]) -> None:
    import subprocess
    if getattr(sys, "frozen", False):
        args = [sys.executable, "--gui"] + extra
    else:
        args = [sys.executable, "-m", "dvsynq", "--gui"] + extra
    flags = 0
    if sys.platform.startswith("win"):
        flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    subprocess.Popen(args, creationflags=flags, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     close_fds=True, start_new_session=not sys.platform.startswith("win"))


def cmd_kube(a) -> int:
    h = Headless(a.data_dir)
    try:
        tab = h.run(h.open(a.session))
        banner()
        if a.action == "blocker":
            return show_blocker(h.run(h.core.kube(tab, "blocker", a.namespace, a.context))["result"])
        if a.action == "certs":
            return show_secrets(h.run(h.core.kube(tab, "certs", a.namespace, a.context))["result"])
        if a.action and a.action != "health":
            r = h.run(h.core.kube(tab, a.action, a.namespace, a.context, a.pod, "", None, a.tail))
            if r.get("note"):
                out(c("yellow", f"note: {r['note']} (tried: {r['fallback_from']})"))
            out(c("dim", "$ " + r["command"]))
            out((r.get("stdout") or "") + (r.get("stderr") or ""))
            return 0 if r.get("exit_code") in (0, 1) else int(r.get("exit_code") or 1)
        r = h.run(h.core.kube(tab, "health", a.namespace, a.context))
        s = r["summary"]
        lvl = "red" if (s["not_running"] or s["nodes_not_ready"] or s["flux"] or s["helm"]) else ("yellow" if (s["high_restarts"] or s["warnings"] or s["volumes"] or s["unread"]) else "green")
        out(c("bold", f"Kubernetes · {tab.title}") + "  " + c(lvl, ("nodes not checked" if "nodes" in s["unread"] else f"nodes {s['nodes']} (NotReady {s['nodes_not_ready']})") + f" · not ready {s['not_running']} "
                                                              f"· restarts>3 {s['high_restarts']} · warnings {s['warnings']} · Helm {s['helm']} · Flux {s['flux']}"))
        for k, why in s["unread"].items():
            out(c("yellow", f"NOT CHECKED: {r['labels'][k]}: {why}"))
        for k, v in r["sections"].items():
            out(c("cyan", f"\n## {r['labels'][k]}") + c("dim", f"   $ {r['commands'][k][:200]}"))
            out(v)
        return 1 if lvl == "red" else 3 if s["unread"] else 0
    finally:
        h.close()


def show_blocker(r: dict) -> int:
    for b in r["blockers"]:
        out(c("red" if b["state"] == "failed" else "yellow", f"{b['kind']} {b['ns']}/{b['name']}") + f"  {b['state']}" + (f" for {b['age']}" if b["age"] else "") + (f", holds up {len(b['holds'])}: " + ", ".join(x["name"] for x in b["holds"][:12]) if b["holds"] else ""))
        for t in [b["cause"], *b["notes"]]:
            out("  " + t)
        if b["message"]:
            out(c("dim", "  " + b["message"].replace("\n", "\n  ")[:900]))
        for x in b["steps"]:
            out("  $ " + x)
        out("")
    for x in r["helm"]:
        out(c("red", f"Helm release {x['ns']}/{x['name']}") + f"  {x['status']}, revision {x['revision']}")
    for x in r["pods"][:40]:
        out(c("yellow", "pod  ") + x)
    for k, why in r["unread"].items():
        out(c("yellow", f"NOT CHECKED: {k}: {why}"))
    if not (r["blockers"] or r["helm"]):
        out(c("green", f"Nothing holds up Flux or Helm. {r['ready']} of {r['total']} objects are ready.") if r["total"] or not r["unread"] else "No answer about Flux or Helm.")
    return 1 if r["blockers"] or r["helm"] else 3 if any("not installed in this cluster" not in w for w in r["unread"].values()) else 0


def show_secrets(r: dict) -> int:
    for x in r["missing"]:
        out(c("red", f"{x['kind']} {x['name']}") + f" uses the secret {x['secret']} for {x['host']}, but it has no certificate or does not exist")
    for x in r["certs"]:
        out(c({"error": "red", "warn": "yellow", "ok": "green"}[x["level"]], f"{x['life'] or 'not readable':<26}") + f"{x['secret']} {x['key']}  {x['subject']}  {x['until'][:10]}")
        for f in x["findings"]:
            if f["text"].lower() != x["life"]:
                out("    " + f["text"])
    for k, why in r["unread"].items():
        out(c("yellow", f"NOT CHECKED: {k}: {why}"))
    if not r["certs"] and not r["unread"]:
        out("No certificates in the secrets of this namespace.")
    return 1 if r["missing"] or any(x["level"] == "error" for x in r["certs"]) else 3 if r["unread"] else 0


def cmd_cert(a) -> int:
    from . import certs
    try:
        host, port = certs.address(a.address)
        name = certs.address(a.name)[0] if a.name else ""
        where = "this PC"
        if a.via:
            h = Headless(a.data_dir)
            try:
                tab = h.run(h.open(a.via))
                where, cmd = tab.title, certs.host_command(host, port, name)
                out(c("dim", "$ " + cmd))
                pem, trust = certs.from_host(h.run(h.core.tabs.exec(tab, cmd, 30))["stdout"])
            finally:
                h.close()
        else:
            pem, trust = certs.fetch(host, port, name)
        r = certs.inspect(pem, name or host, trust, None, where)
    except ValueError as e:
        print(f"dvsynq: {e}", file=sys.stderr)
        return 2
    if a.json:
        out(json.dumps(r, indent=1, ensure_ascii=False))
    else:
        out(c("bold", f"{host}:{port}") + c("dim", f"  seen from {where}"))
        for f in r["findings"]:
            out(c({"error": "red", "warn": "yellow"}[f["level"]], "  " + f["text"]) + (c("dim", f"  → {f['fix']}") if f["fix"] else ""))
        for i, x in enumerate(r["chain"]):
            out(f"  {i + 1}. {x['subject']}  {x['life']} ({x['until'][:10]})  signed by {x['issuer']}")
        if not r["findings"]:
            out(c("green", "  No problem found."))
    return 1 if r["level"] == "error" else 0


def cmd_check_yaml(a) -> int:
    from . import yamlcheck
    failed, files, old = False, [], []
    for paths, to in ((a.files, files), (a.old, old)):
        for f in paths or []:
            p = Path(f)
            for q in sorted(x for x in p.rglob("*") if x.suffix.lower() in (".yaml", ".yml") and x.is_file()) if p.is_dir() else [p]:
                try:
                    to.append((str(q), q.read_text(encoding="utf-8-sig")))
                except (OSError, UnicodeDecodeError) as e:
                    failed = True
                    print(f"dvsynq: {q}: {e}", file=sys.stderr)
    res = yamlcheck.check_all(files, old)
    if a.json:
        out(json.dumps([{k: v for k, v in r.items() if k != "text"} for r in res], indent=1, ensure_ascii=False))
    else:
        for r in res:
            if r.get("error"):
                failed = True
                out(c("red", r["name"]) + f": {r['error']}")
            elif r["findings"] or r["changes"] or len(res) == 1:
                out(c({"error": "red", "warn": "yellow", "ok": "green"}[r["verdict"]], r["name"]) + {"error": "  do not commit yet", "warn": "  look at the remarks", "ok": "  no problem found"}[r["verdict"]])
                for f in r["findings"]:
                    out("  " + c({"error": "red", "warn": "yellow", "info": "dim"}[f["level"]], f"{f['level']:<6}") + (f"line {f['line']}: " if f["line"] else "") + f["title"] + (f". {f['note']}" if f["note"] else "") + (c("dim", f"  → {f['fix']}") if f["fix"] else ""))
                for x in (r["changes"] or [])[:60]:
                    out(c("dim", f"  change {x['object']} {x['path']}: {x['old'] or '(new)'} → {x['new'] or '(gone)'}"))
        out(c("dim", yamlcheck.LIMIT))
    bad = any(r.get("verdict") == "error" or a.strict and r.get("verdict") == "warn" for r in res)
    return 2 if failed else 1 if bad else 0


def cmd_monitor(a) -> int:
    from . import pulse as pulsemod
    from .config import Store
    st = Store(Path(a.data_dir)) if a.data_dir else Store()
    names = a.sessions or [s["name"] for s in st.sessions if s["protocol"] in ("ssh", "local")][: a.max]
    if not names:
        out("dvsynq: no sessions to monitor")
        return 2
    h = Headless(a.data_dir)
    try:
        for n in names:
            try:
                h.run(h.open(n, quiet=True))
            except SystemExit as e:
                out(c("red", str(e)))
        while True:
            h.run(h.core.tabs.measure_latency())
            d = h.run(h.core.pulse(True))
            banner()
            out(c("bold", f"Health · {time.strftime('%H:%M:%S')} · overall {d['overall'].upper()}"))
            out(f"  {'host':<24} {'state':<6} {'lat ms':>7} {'load/cpu':>9} {'mem%':>6} {'disk%':>6} {'uptime':>9}  issues")
            for r in d["hosts"]:
                col = {"ok": "green", "warn": "yellow", "crit": "red"}.get(r.get("level", "ok"), "dim")
                lpc = f"{r['load1']}/{r.get('cpus') or '?'}" if r.get("load1") is not None else "-"
                lvl_s = (r.get("level") or "ok").ljust(6)
                lat = str(r.get("latency_ms") if r.get("latency_ms") is not None else "-")
                out(f"  {r['title'][:24]:<24} {c(col, lvl_s)} {lat:>7} "
                    f"{lpc:>9} {str(r.get('mem_pct', '-')):>6} {str(r.get('disk_pct', '-')):>6} {pulsemod.fmt_uptime(r.get('uptime_s')):>9}  "
                    f"{'; '.join(r.get('issues') or [])}")
            if not a.watch:
                return {"ok": 0, "warn": 1, "crit": 2}[d["overall"]]
            time.sleep(max(5, a.watch))
    except KeyboardInterrupt:
        return 0
    finally:
        h.close()


def cmd_sftp(a) -> int:
    from . import scp as scpmod
    from .terminal_mgr import VisibleShell
    h = Headless(a.data_dir)
    try:
        tab = h.run(h.open(a.session, quiet=True))
        tr = tab.transport

        class Shell(VisibleShell):                          # no window here: print what is typed on the host
            def exec(self, command, timeout=60, **_):
                out(c("dim", f"  $ {command}"))
                return super().exec(command, timeout)

            def note(self, text):
                out(c("dim", f"  {text}"))
        sh = Shell(h.core.tabs, tab)

        async def in_thread(fn, *args):                     # the terminal is read by the loop, so the copy waits beside it
            return await asyncio.get_running_loop().run_in_executor(None, fn, *args)
        use_scp = a.scp or a.cmd_name == "scp"
        sf = None
        if not use_scp:
            try:
                sf = tr.sftp()
            except Exception as e:
                out(c("yellow", f"SFTP subsystem unavailable ({e}) - using SCP"))
        via = "sftp" if sf else "scp"
        t0 = time.time()
        if a.op == "ls":
            p = a.args[0] if a.args else "."
            if sf:
                import stat as stt
                rp = sf.normalize(p)
                ents = [{"name": x.filename, "dir": stt.S_ISDIR(x.st_mode or 0), "size": x.st_size, "mtime": x.st_mtime,
                         "mode": stt.filemode(x.st_mode or 0)} for x in sf.listdir_attr(rp)]
                ents.sort(key=lambda x: (not x["dir"], x["name"].lower()))
            else:
                d = h.run(in_thread(scpmod.listdir, sh, p))
                rp, ents = d["path"], d["entries"]
            out(c("bold", f"File transfer · {tab.title}:{rp}") + c("dim", f"  ({via})"))
            for e in ents:
                out(f"  {e['mode']:<11} {e['size']:>12}  {time.strftime('%Y-%m-%d %H:%M', time.localtime(e['mtime']))}  "
                    f"{c('cyan', e['name'] + '/') if e['dir'] else e['name']}")
            return 0
        if a.op == "get":
            if not a.args:
                raise SystemExit("usage: dvsynq sftp SESSION get REMOTE [LOCAL]")
            from .guard import local_name
            remote = a.args[0]
            local = Path(a.args[1]) if len(a.args) > 1 else Path(local_name(remote.rsplit("/", 1)[-1]))
            if local.is_dir():
                local = local / local_name(remote.rsplit("/", 1)[-1])
            if sf:
                sf.get(remote, str(local))
                n = local.stat().st_size
            else:
                with open(local, "wb") as fh:
                    _, n = h.run(in_thread(scpmod.get, sh, remote, fh.write))
            h.core.remember(f"{via} get {remote} -> {local}", "cli", tab, 0, round(time.time() - t0, 2))
            out(f"downloaded {remote} -> {local} ({n} bytes, {via}, {time.time() - t0:.1f}s)")
            return 0
        if a.op == "put":
            if not a.args:
                raise SystemExit("usage: dvsynq sftp SESSION put LOCAL [REMOTE]")
            local = Path(a.args[0])
            remote = a.args[1] if len(a.args) > 1 else local.name
            if remote.endswith("/"):
                remote += local.name
            if sf:
                from .transfer import landing
                with landing(sf, remote, local.stat().st_size) as path:
                    sf.put(str(local), path)
            else:
                with open(local, "rb") as fh:
                    h.run(in_thread(scpmod.put, sh, iter(lambda: fh.read(262144), b""), local.stat().st_size, remote))
            h.core.remember(f"{via} put {local} -> {remote}", "cli", tab, 0, round(time.time() - t0, 2))
            out(f"uploaded {local} -> {remote} ({local.stat().st_size} bytes, {via}, {time.time() - t0:.1f}s)")
            return 0
        raise SystemExit("dvsynq sftp: op must be ls | get | put")
    finally:
        h.close()


# ---------------------------------------------------------------------- Brain in the console
class ConsoleBrain:
    def __init__(self, h: Headless, auto_yes: bool, mode: str | None):
        self.h, self.auto_yes = h, auto_yes
        self.streamed: set = set()
        self.done = None
        self.answer = ""
        if mode:
            h.store.settings["ai"]["mode"] = mode      # this run only (not saved)
        h.core.emit = self.on_event                    # print agent events instead of sending them to a window

    def on_event(self, ev: dict) -> None:
        if ev.get("t") == "toast":
            out(c("yellow", "  · " + ev.get("msg", "")))
            return
        if ev.get("t") != "agent":
            return
        e = ev.get("ev")
        if e == "delta" and ev.get("kind", "content") == "content":
            self.streamed.add(ev.get("id"))
            sys.stdout.write(ev.get("text", ""))
            sys.stdout.flush()
        elif e == "message":
            if ev.get("id") not in self.streamed and ev.get("text"):
                out(ev["text"])
            elif ev.get("id") in self.streamed:
                out("")
            if ev.get("final") or ev.get("text"):
                self.answer = ev.get("text") or self.answer
        elif e == "tool_call":
            risk = ev.get("risk", "")
            col = {"dangerous": "red", "normal": "yellow", "safe": "green"}.get(risk, "dim")
            out(c(col, f"  › {ev.get('title') or ev.get('tool')}  [{risk or 'read'}]"))
        elif e == "tool_result" and not ev.get("ok"):
            out(c("yellow", f"    ✗ {str(ev.get('summary', ''))[:200]}"))
        elif e == "note":
            out(c("yellow", "  · " + ev.get("text", "")))
        elif e == "approval":
            background(self.approve(ev))
        elif e == "error":
            out(c("red", "error: " + ev.get("message", "")))
            self.finish(False)
        elif e == "done":
            out(c("dim", f"  ({ev.get('seconds')} s · {ev.get('actions', 0)} action(s))"))
            self.finish(True)

    def finish(self, ok: bool) -> None:
        if self.done and not self.done.done():
            self.done.set_result(ok)

    async def approve(self, ev: dict) -> None:
        cmd = (ev.get("args") or {}).get("command") or json.dumps(ev.get("args") or {})
        risk = ev.get("risk", "")
        out(c(RISK_COLOUR.get(risk, "yellow"), f"\n  APPROVAL NEEDED [{RISK_WORD.get(risk, 'CHECK FIRST')}]: {ev.get('title') or ev.get('tool')}"))
        for w in ev.get("where") or []:
            out(f"    Runs in: {w['title']} {w['host']}" + (f" [{w['id']}]" if w["id"] else "") + (("  [CURRENT TAB]" if w["current"] else "  [OTHER TAB]") if w["id"] else "") + ("  [PRODUCTION]" if w["prod"] else ""))
        if ev.get("other"):
            out(c("yellow", f"    ! NOT the current tab ({ev.get('home') or 'none'}): this uses {', '.join(ev['other'])}"))
        if ev.get("sessions"):
            for r in ev["sessions"]:
                out(f"    - {r['name']}  {r['address']}" + ("  [PRODUCTION]" if r["prod"] else "") + (f"  runs: {'; '.join(r['runs'])}" if r["runs"] else ""))
        else:
            out(c(RISK_COLOUR.get(risk, "yellow"), f"    $ {cmd}"))
        for w in ev.get("impact") or []:
            out(c("yellow", f"    ! {w}"))
        if ev.get("summary"):
            out(c("dim", f"    what: {ev['summary']}"))
        if ev.get("reason"):
            out(c("dim", f"    why: {ev['reason']}"))
        for n, st in enumerate(ev.get("steps") or [], 1):
            out(c("dim", f"    step {n}: {st['text']}"))
        if self.auto_yes and risk != "dangerous" and not ev.get("terminal"):
            out(c("dim", "    approved (--yes)"))
            self.h.core.agent.answer_approval(ev["id"], True)
            return
        if not sys.stdin or not sys.stdin.isatty():
            out(c("dim", "    rejected (no interactive console to ask - use the window)"))
            self.h.core.agent.answer_approval(ev["id"], False)
            return
        ans = await asyncio.get_running_loop().run_in_executor(None, input, "    approve? [y/N] ")
        self.h.core.agent.answer_approval(ev["id"], ans.strip().lower() in ("y", "yes"))

    async def ask(self, text: str, atts: list[str]) -> bool:
        self.done = asyncio.get_running_loop().create_future()
        self.streamed.clear()
        ui = {}
        active = self.h.core.ui_state.get("active_tab")
        if active in self.h.core.tabs.tabs:
            ui["active_tab"] = active
        self.h.core.agent.ask(text, ui, atts)
        return await self.done


def _brain(a) -> tuple[Headless, ConsoleBrain, list[str]]:
    h = Headless(a.data_dir)
    if not h.store.ai_on():
        h.close()
        raise SystemExit("dvsynq: " + AI_OFF)
    if getattr(a, "provider", None):
        from .config import PROVIDERS
        ai = h.store.settings["ai"]
        want = a.provider.strip()
        hit = want if want in PROVIDERS else ("custom:" + _find_custom(ai, want)["id"] if _find_custom(ai, want) else None)
        if not hit:
            names = ", ".join(c["name"] for c in ai.get("custom_apis") or []) or "none saved"
            h.close()
            raise SystemExit(f"dvsynq: unknown AI provider {want!r} (custom APIs: {names})")
        prof = h.store.ai_profile(hit)
        h.restore_ai = {k: ai.get(k) for k in ("provider", "model", "base_url")}
        h.core.agent.cfg.update(provider=hit, model=prof["model"], base_url=prof["base_url"])   # this run only; not saved
    prov = h.core.agent.cfg["provider"]
    from .config import custom_api
    own = custom_api(h.store.settings["ai"], prov)
    keyless = prov in ("ollama", "lmstudio", "custom") or (own is not None and (own["auth"] == "none" or own["local"]
                                                                              or own.get("key_source") in ("sso", "command")))
    if not keyless and not h.store.ai_api_key(prov) and not h.store.public_settings()["ai"]["has_key"]:
        h.close()
        raise SystemExit("dvsynq: sign in or add an API key in Settings -> AI agent")
    # Match the console context to its explicit session, never the last tab opened.
    opened = [h.run(h.open(n)) for n in a.session or []]
    if len(opened) == 1:
        h.core.ui_state["active_tab"] = opened[0].id
    atts = []
    for f in a.attach or []:
        p = Path(f)
        meta = h.core.attachments.add(p.name, p.read_bytes())
        atts.append(meta["id"])
        out(c("dim", f"attached {p.name} ({meta.get('kind')})"))
    return h, ConsoleBrain(h, a.yes, a.mode), atts


def cmd_ask(a) -> int:
    h, b, atts = _brain(a)
    try:
        h.core.remember(f'dvsynq ask "{a.question}"', "cli")
        ok = h.run(b.ask(a.question, atts))
        return 0 if ok else 1
    finally:
        h.close()


def cmd_ai(a) -> int:
    h, b, atts = _brain(a)
    banner()
    out(c("dim", "DVSynq Brain · type a question; /reset new conversation, /exit to quit"))
    try:
        while True:
            try:
                q = input(c("cyan", "\nyou › "))
            except (EOFError, KeyboardInterrupt):
                out("")
                return 0
            q = q.strip()
            if not q:
                continue
            if q in ("/exit", "/quit", "exit", "quit"):
                return 0
            if q == "/reset":
                h.core.agent.reset()
                out(c("dim", "new conversation"))
                continue
            out(c("violet", "brain › "), end="")
            h.run(b.ask(q, atts))
            atts = []
    finally:
        h.close()


def _find_custom(ai: dict, want: str) -> dict | None:
    want = (want or "").strip().lower()
    return next((c for c in ai.get("custom_apis") or [] if want in (c["id"], c["name"].lower(), "custom:" + c["id"])), None)


def cmd_login(a) -> int:
    """Browser sign-in (SSO) for a custom AI API saved in Settings -> AI agent, or sign out / show status."""
    import asyncio as _a

    from .ai import sso
    from .config import Store
    st = Store(Path(a.data_dir)) if a.data_dir else Store()
    if not a.logout and not st.ai_on():
        raise SystemExit("dvsynq: " + AI_OFF)
    ai = st.settings["ai"]
    api = _find_custom(ai, a.name) if a.name else next((x for x in ai.get("custom_apis") or [] if x.get("key_source") == "sso"), None)
    if api is None:
        names = ", ".join(x["name"] for x in ai.get("custom_apis") or [] if x.get("key_source") == "sso") or "none"
        raise SystemExit(f"dvsynq: no custom AI API {a.name!r} with browser sign-in (saved: {names})")
    if a.logout:
        sso.forget(st, api["id"])
        out(f"{api['name']}: signed out")
        return 0
    if a.status:
        s = sso.status(st, api)
        out(f"{api['name']}: " + (f"signed in{' as ' + s['user'] if s.get('user') else ''}, token valid until "
                                + time.strftime('%Y-%m-%d %H:%M', time.localtime(s['expires'])) if s.get("signed_in") else "not signed in"))
        return 0
    if api.get("key_source") != "sso":
        raise SystemExit(f"dvsynq: {api['name']} does not use browser sign-in")

    def show(url):
        out(c("cyan", f"Opening your browser to sign in to {api['name']}. If it does not open, visit:\n{url}"))
        if not a.no_browser:
            import webbrowser
            webbrowser.open(url)
    s = _a.run(sso.sign_in(st, api, open_browser=show, proxy=None if api["local"] else ai.get("proxy") or None))
    out(c("green", f"{api['name']}: signed in{' as ' + s['user'] if s.get('user') else ''}"))
    return 0


def cmd_history(a) -> int:
    from .config import Store
    from .history import History
    st = Store(Path(a.data_dir)) if a.data_dir else Store()
    hist = History(st.root / brand.DATABASE)
    rows = hist.search(" ".join(a.query), a.source or "", "", a.limit, a.unique)
    if a.json:
        out(json.dumps(rows, indent=2))
        return 0
    for r in reversed(rows):
        ts = time.strftime("%Y-%m-%d %H:%M", time.localtime(r["ts"]))
        out(f"{c('dim', ts)} {c('violet', r['source']):<10} {c('cyan', (r['session'] or '-')[:18]):<18} {r['command']}"
            + (c("dim", f"  [exit {r['exit_code']}]") if r["exit_code"] not in (None, 0) else ""))
    out(c("dim", f"{len(rows)} shown · {hist.stats()['count']} in {hist.path}"))
    return 0


def cmd_config(a) -> int:
    from .config import CONFIG_NAME, Store
    st = Store(Path(a.data_dir)) if a.data_dir else Store()
    p = st.root / CONFIG_NAME
    pp = a.passphrase if a.passphrase is not None else os.environ.get("DVSYNQ_PASSPHRASE", "")
    if a.export:
        from . import backup
        doc = backup.build(st, passphrase=pp)
        dst = Path(a.export).expanduser()
        dst.write_text(json.dumps(doc, indent=1), encoding="utf-8")
        cnt = doc["counts"]
        out(f"exported {cnt['sessions']} sessions, {cnt['folders']} folders, {cnt['identities']} identities, {cnt['tunnels']} tunnels, "
            f"{cnt['snippets']} snippets, {cnt['macros']} macros, {cnt['layouts']} layouts, settings"
            + (f", {doc['secrets']['count']} passwords/keys (encrypted)" if doc.get("secrets") else "") + f" -> {dst}")
        return 0
    if a.import_:
        from . import backup
        try:
            doc = json.loads(Path(a.import_).expanduser().read_text(encoding="utf-8-sig"))
            r = backup.apply(st, doc, "replace" if a.replace else "merge", pp, skip_secrets=a.skip_secrets)
        except (OSError, ValueError, PermissionError) as e:
            out(f"dvsynq: import failed: {e}", file=sys.stderr)
            return 2
        out(f"imported ({r['mode']}): {r['sessions_added']} sessions added, {r['sessions_updated']} updated, {r['folders']} folders, "
            f"{r['identities']} identities, {r['tunnels']} tunnels, {r['snippets']} snippets, {r['macros']} macros, "
            f"{r['layouts']} layouts{', settings' if r['settings'] else ''}{', %d passwords/keys' % r['passwords'] if r['passwords'] else ''}")
        out(f"previous configuration saved to {r['backup']}")
        return 0
    if a.path:
        out(str(p))
        return 0
    banner()
    out(c("dim", f"# {p}"))
    out(p.read_text(encoding="utf-8") if p.exists() else "(not written yet)")
    out(c("dim", f"# data folder: {st.root}\n# database:    {st.root / brand.DATABASE}"))
    return 0


def cmd_check_mop(a) -> int:
    from . import mopcheck
    from .kb import extract_text
    ref = (Path(a.reference).name, extract_text(Path(a.reference))) if a.reference else None
    res, failed = [], False
    for f in a.files:
        try:
            res.append(mopcheck.check(extract_text(Path(f)), Path(f).name, ref))
        except Exception as e:
            failed = True
            print(f"dvsynq: {f}: {e}", file=sys.stderr)
    if a.report:
        Path(a.report).write_text(mopcheck.to_md(res), encoding="utf-8")
    if a.json:
        out(json.dumps([{k: v for k, v in r.items() if k != "text"} for r in res], indent=1, ensure_ascii=False))
    else:
        for r in res:
            out(c("bold", r["title"]) + c("dim", f"  {r['name']}"))
            out(c({"error": "red", "warn": "yellow", "ok": "green"}[r["verdict"]], mopcheck.summary(r)))
            for x in r["findings"]:
                out("  " + c({"error": "red", "warn": "yellow", "info": "dim"}[x["level"]], f"{mopcheck.LEVEL_NAMES[x['level']]:<13}") + f" {x['title']}")
                for p in x["places"][:8]:
                    if t := " · ".join(z for z in (f"line {p['line']}" if p["line"] else "", p["quote"][:110], p["note"]) if z):
                        out(c("dim", f"                 {t}"))
                if len(x["places"]) > 8:
                    out(c("dim", f"                 and {len(x['places']) - 8} more"))
            out("")
        out(c("dim", mopcheck.LIMIT))
    bad = any(r["verdict"] == "error" or a.strict and r["verdict"] == "warn" for r in res)
    return 2 if failed else 1 if bad else 0


# ====================================================================== entry
def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="dvsynq", description=f"{brand.PRODUCT} {__version__} - {brand.TAGLINE}",
                                 epilog=f"by {brand.DEVELOPER} · {brand.LINKEDIN}")
    ap.add_argument("--data-dir", default=None, help=argparse.SUPPRESS)
    sub = ap.add_subparsers(dest="cmd_name")
    p = sub.add_parser("connect", help="open a session tab in DVSynq")
    p.add_argument("session")
    p = sub.add_parser("sessions", help="list saved sessions")
    p.add_argument("filter", nargs="?", default="")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("kube", help="Kubernetes health sweep / kubectl view over SSH")
    p.add_argument("session")
    p.add_argument("action", nargs="?", default="health", help="health | blocker | certs | nodes | pods | notrunning | restarts | events | top | deploy | svc | pvc | logs | previous | describe | contexts")
    p.add_argument("-n", "--namespace", default="")
    p.add_argument("--context", default="")
    p.add_argument("--pod", default="")
    p.add_argument("--tail", type=int, default=300)
    p = sub.add_parser("monitor", help="Health: host health")
    p.add_argument("sessions", nargs="*")
    p.add_argument("--watch", type=int, default=0, help="refresh every N seconds")
    p.add_argument("--max", type=int, default=10, help="with no sessions named: monitor the first N SSH sessions")
    for name in ("sftp", "scp"):
        p = sub.add_parser(name, help="File transfer: ls | get | put" + (" (SCP)" if name == "scp" else ""))
        p.add_argument("session")
        p.add_argument("op", choices=["ls", "get", "put"])
        p.add_argument("args", nargs="*")
        p.add_argument("--scp", action="store_true", help="force SCP")
    for name in ("ai", "ask"):
        p = sub.add_parser(name, help="DVSynq Brain " + ("chat" if name == "ai" else "one question"))
        if name == "ask":
            p.add_argument("question")
        p.add_argument("-s", "--session", action="append", help="open this session first (repeatable)")
        p.add_argument("-a", "--attach", action="append", help="attach a file (log, screenshot, PDF ...)")
        p.add_argument("--mode", choices=["readonly", "ask", "auto"], default=None)
        p.add_argument("-y", "--yes", action="store_true", help="approve non-dangerous non-terminal changes without asking")
        p.add_argument("--provider", help="AI for this run only: a built-in provider (ollama, openai ...) or the name of a "
                                          "custom / local AI saved in Settings -> AI agent")
    p = sub.add_parser("login", help="browser sign-in (SSO) for a custom AI API, e.g. dvsynq login \"Company AI\"")
    p.add_argument("name", nargs="?", help="custom AI API name (default: the first one with browser sign-in)")
    p.add_argument("--logout", action="store_true", help="forget the saved sign-in")
    p.add_argument("--status", action="store_true", help="show whether you are signed in")
    p.add_argument("--no-browser", action="store_true", help="print the sign-in link only")
    p = sub.add_parser("cert", help="certificate of an address: expiry, name, chain; exit code 1 when something is wrong")
    p.add_argument("address", help="example.net, example.net:8443 or a web address")
    p.add_argument("--name", default="", help="ask for this host name (SNI), for example behind an ingress address")
    p.add_argument("--via", metavar="SESSION", default="", help="look from this host instead of this PC (needs openssl there)")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("check-yaml", help="check YAML before a commit, without running anything; exit code 1 when something must be fixed")
    p.add_argument("files", nargs="+", metavar="FILE", help="YAML files or folders")
    p.add_argument("--old", metavar="FILE", action="append", default=[], help="the version before: shows changes that Kubernetes refuses")
    p.add_argument("--strict", action="store_true", help="exit code 1 also for points to look at")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("check-mop", help="check a procedure (MOP, runbook) without running anything; exit code 1 when something must be fixed")
    p.add_argument("files", nargs="+", metavar="FILE", help="Markdown, text, Word, PDF, HTML or a script")
    p.add_argument("--reference", metavar="FILE", default="", help="a template or approved procedure to compare with")
    p.add_argument("--report", metavar="FILE", default="", help="also write the report as Markdown")
    p.add_argument("--strict", action="store_true", help="exit code 1 also for points to check")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("history", help="Command history")
    p.add_argument("query", nargs="*")
    p.add_argument("--source", default="")
    p.add_argument("--limit", type=int, default=50)
    p.add_argument("--unique", action="store_true")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("config", help="show dvsynq.yaml, or export / import the whole configuration")
    p.add_argument("--path", action="store_true")
    p.add_argument("--export", metavar="FILE", default=None, help="write sessions, folders, vault, tunnels, snippets (incl. pinned hot buttons), macros, layouts and settings to FILE")
    p.add_argument("--import", dest="import_", metavar="FILE", default=None, help="import a configuration file written by --export / the app")
    p.add_argument("--replace", action="store_true", help="with --import: replace instead of merge")
    p.add_argument("--passphrase", default=None, help="encrypt (export) / decrypt (import) saved passwords and API keys; env DVSYNQ_PASSPHRASE also works")
    p.add_argument("--skip-secrets", action="store_true", help="with --import: import without the encrypted passwords")
    sub.add_parser("version")
    sub.add_parser("help")
    return ap


def run(argv: list[str]) -> int:
    global COLOR
    COLOR = _color_ok()
    ap = parser()
    a = ap.parse_args(argv)
    if a.data_dir:
        os.environ["DVSYNQ_HOME"] = a.data_dir
    fn = {"connect": cmd_connect, "sessions": cmd_sessions, "kube": cmd_kube, "monitor": cmd_monitor, "sftp": cmd_sftp,
          "scp": cmd_sftp, "ai": cmd_ai, "ask": cmd_ask, "history": cmd_history, "config": cmd_config,
          "login": cmd_login, "check-mop": cmd_check_mop, "check-yaml": cmd_check_yaml, "cert": cmd_cert}.get(a.cmd_name)
    if a.cmd_name in ("version",):
        out(f"{APP_NAME} {__version__}")
        return 0
    if not fn:
        banner()
        ap.print_help()
        return 0
    try:
        return int(fn(a) or 0)
    except KeyboardInterrupt:
        return 130
