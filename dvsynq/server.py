"""aiohttp backend: REST API + one multiplexed WebSocket. Binds to 127.0.0.1 only and
requires a per-launch random token (cookie) for every request."""
from __future__ import annotations

import asyncio
import contextlib
import datetime as dt
import html
import json
import logging
import os
import re
import secrets
import shutil
import subprocess
import time
import webbrowser
from pathlib import Path

import aiohttp
from aiohttp import WSMsgType, web

from . import __version__, brand, guard, cheatsheet as cheatmod, certs as certmod, gitops, importers, transfer as xfer, kube as kubemod, mop as mopmod, mopcheck, nettools, pulse as pulsemod, scp as scpmod, yamlcheck
from .ai.agent import Agent
from .ai import browser_auth as authn
from .ai.privacy import Masker, decode_jwt
from .attachments import AttachmentStore
from .config import AI_OFF, IS_WINDOWS, PROVIDERS, Store, hide_proxy_password, keep_proxy_password
from .history import History
from .kb import KnowledgeBase
from .scripting import ScriptRunner
from .outbox import Outbox, times_of
from .terminal_mgr import BRAIN, TabManager, VisibleShell
from .transports import list_serial_ports
from .tunnel_doctor import TabServer, apply_fix, diagnose, server_script
from .tunnels import TunnelManager
from .tasks import background, write_errors_to

STATIC = Path(__file__).parent / "static"


NO_SFTP = "This host has no SFTP. Choose SCP: it types its folder commands into the terminal."


class App:
    def __init__(self, store: Store | None = None, cli: bool = False):
        self.store = store or Store()
        self.cli = cli                      # True for the dvsynq CLI: no tunnel autostart, never touches the GUI layout
        self.history = History(self.store.root / "dvsynq.db")
        if self.history.damaged:
            self.store.tell(self.history.damaged)
        self.token = secrets.token_urlsafe(24)
        from .ai import policy
        policy.own_patterns = lambda: (list(self.store.settings["ai"].get("extra_dangerous_patterns") or []),
                                       list(self.store.settings["ai"].get("extra_safe_prefixes") or []))
        self.clients: set[web.WebSocketResponse] = set()
        self.outboxes: dict[web.WebSocketResponse, Outbox] = {}
        self.ui_state: dict = {}
        self.last_tunnel_diag: dict = {}
        self.loop: asyncio.AbstractEventLoop | None = None
        self._layout_dirty = False

    # ------------------------------------------------------------------ lifecycle
    async def startup(self, _app=None) -> None:
        self.loop = asyncio.get_running_loop()
        write_errors_to(self.store.root / "logs")
        self.tabs = TabManager(self.store, self.loop, self.emit)
        self.tabs.behind = self.behind
        self.tunnels = TunnelManager(self.store)
        self.scripts = ScriptRunner(self)
        self.kb = KnowledgeBase(self.store.root, later=not self.cli)       # large documents never hold the window up
        self.attachments = AttachmentStore(self.store.root)
        self.oauth: dict = {}
        self.pending_login = {}
        self.agent = Agent(self)
        (self.store.root / "documents").mkdir(exist_ok=True)
        if self.cli:
            self._bg = []
            return
        self._bg = [asyncio.ensure_future(self._latency_loop()), asyncio.ensure_future(self._layout_loop()),
                    # tunnels marked "start automatically" connect AFTER the window is up - never delay the start
                    background(self._autostart_later())]

    async def _autostart_later(self) -> None:
        await asyncio.sleep(3)
        if any(t.get("autostart") for t in self.store.tunnels):
            await self.loop.run_in_executor(None, self.tunnels.autostart)
            self.emit({"t": "tunnels", "data": self.tunnels.list()})

    async def shutdown(self, _app=None) -> None:
        for t in getattr(self, "_bg", []):
            t.cancel()
        if not self.cli:
            try:
                self.save_layout("__last__")
            except Exception:
                pass
        for t in list(self.tabs.tabs.values()):
            self.tabs.close(t)
        self.tunnels.stop_all()
        for ws in list(self.clients):
            await ws.close()

    async def _latency_loop(self) -> None:
        while True:
            await asyncio.sleep(20)
            if not self.store.settings.get("show_latency"):      # off by default: no background traffic on sessions
                continue
            try:
                await self.tabs.measure_latency()
            except Exception:
                pass

    async def _layout_loop(self) -> None:
        last = None
        while True:
            await asyncio.sleep(5)
            cur = [(t.session.get("id"), t.title) for t in self.tabs.tabs.values()]
            if cur != last and self.store.settings.get("restore_last_layout"):
                last = cur
                try:
                    self.save_layout("__last__")
                except Exception:
                    pass

    # ------------------------------------------------------------------ events
    def emit(self, ev: dict) -> None:
        if not self.clients:
            return
        out = ev.get("t") == "out"
        data = None if out else json.dumps(ev, default=str)
        for ws in list(self.clients):
            if ws.closed:
                continue
            box = self.outboxes.get(ws) or self.outboxes.setdefault(ws, Outbox(ws))
            if out:
                box.out(ev["tab"], ev["d"], ev.get("at") or time.time())
            else:
                box.put(data)

    def behind(self, tab_id: str) -> int:
        """Characters of a terminal that the slowest window has not drawn yet."""
        return max((b.waiting.get(tab_id, 0) for b in self.outboxes.values() if b.flow and not b.ws.closed), default=0)

    def remember(self, command: str, source: str, tab=None, exit_code=None, seconds=None) -> None:
        """Memory: record a command in dvsynq.db (and tell open windows)."""
        try:
            sess = tab.title if tab is not None else ""
            host = (tab.session.get("host") or "") if tab is not None else ""
            rid = self.history.add(command, source, sess, host, exit_code, seconds)
            if rid:
                self.emit({"t": "history", "id": rid})
        except Exception:
            pass

    async def kube_read(self, tab, cmds: dict[str, str], check) -> tuple[dict, dict]:
        """Several reading commands, one after the other in the terminal. -> output, and why a part could not be read."""
        out, failed = {}, {}
        for key, c in cmds.items():
            check()
            t0 = time.time()
            r = await self.tabs.exec(tab, c, 90)
            text = (r.get("stdout") or "").strip() or (r.get("stderr") or "").strip()
            out[key] = text
            self.remember(c, "kube", tab, r.get("exit_code"), round(time.time() - t0, 2))
            if why := gitops.not_read(text, r.get("exit_code"), bool(r.get("timed_out"))):
                failed[key] = why
            if r.get("timed_out") or "not signed in" in why or "context does not exist" in why or "namespace does not exist" in why or "cannot be reached" in why:
                # the next command would be typed into a question for a user name, or fail in the same way
                for k in cmds:
                    if k not in out:
                        out[k], failed[k] = "", why or "no answer in time"
                break
        return out, failed

    async def kube(self, tab, action: str, namespace: str = "", context: str = "", pod: str = "", deploy: str = "",
                   replicas=None, tail: int = 300) -> dict:
        """Kubernetes. Read actions run in the tab's terminal, where the user sees them; write actions are typed (no Enter) for review."""
        # Pin the entire sweep, including follow-up reads after an await.
        route = {tab.id: tab.connection_id}

        def check_target():
            self.tabs.resolve_route([tab.id], route)

        check_target()
        if action == "health":
            cmds = kubemod.health_commands(namespace, context)
            out, failed = await self.kube_read(tab, cmds, check_target)
            shown = {k: kubemod.tidy(k, v) for k, v in out.items()}
            return {"action": action, "sections": shown, "commands": cmds, "labels": kubemod.LABELS, "failed": failed, "summary": kubemod.summarize(out, failed)}
        if action == "blocker":
            k = kubemod.base(context)
            cmds = {**gitops.commands(k, kubemod._name(namespace, "namespace")), "pods": kubemod.health_commands(namespace, context)["not_running_pods"]}
            out, failed = await self.kube_read(tab, cmds, check_target)
            res = gitops.analyse(out, k, failed)
            res["pods"] = kubemod.rows_of("pods", out.get("pods", "")) if "pods" not in failed else []
            return {"action": action, "commands": cmds, "result": res}
        if action == "certs":
            if not namespace:
                raise ValueError("Enter a namespace. Secrets are read one namespace at a time.")
            cmds = certmod.kube_commands(kubemod.base(context), kubemod._name(namespace, "namespace"))
            out, failed = await self.kube_read(tab, cmds, check_target)
            res = certmod.parse_secrets(out.get("secrets", ""), "\n".join(out.get(k, "") for k in ("ingresses", "proxies")))
            return {"action": action, "commands": cmds, "result": {**res, "unread": {k: v for k, v in failed.items() if "not installed in this cluster" not in v}}}
        cmd = kubemod.command(action, namespace, context, pod, deploy, replicas, tail)
        if action in kubemod.WRITE_ACTIONS:
            self.tabs.write(tab, cmd)          # typed, NOT executed: the user reviews and presses Enter
            self.remember(cmd, "kube", tab)
            return {"action": action, "command": cmd, "typed": True}
        r = await self.tabs.exec(tab, cmd, 120)
        self.remember(cmd, "kube", tab, r.get("exit_code"), r.get("seconds"))
        txt = (r.get("stdout", "") + r.get("stderr", "")).lower()
        if action == "previous" and (r.get("exit_code") not in (0, None) or "unable to retrieve container logs" in txt
                                     or "previous terminated container" in txt or not txt.strip()):
            # CrashLoopBackOff: the runtime may already have discarded the previous container's log - the last
            # crash is then the current (terminated, waiting to restart) container. Show that instead, and say so.
            cmd2 = kubemod.command("logs", namespace, context, pod, tail=tail)
            check_target()
            r2 = await self.tabs.exec(tab, cmd2, 120)
            self.remember(cmd2, "kube", tab, r2.get("exit_code"), r2.get("seconds"))
            note = ("previous container log not available from the runtime (already rotated/garbage-collected); "
                    "showing the current container, which holds the last crash")
            return {"action": action, "command": cmd2, "fallback_from": cmd, "note": note, **r2,
                    "stderr": (r2.get("stderr") or "")}
        return {"action": action, "command": cmd, **r}

    async def multirun(self, tab_ids: list[str], command: str, timeout: float = 120, source: str = "multirun",
                       confirmed: bool = False) -> dict:
        """Multi-tab command mode (Collect): run one command on many tabs in parallel, in their terminals, and return
        every result side by side. Dangerous commands need confirmed=True (the UI shows the impact first)."""
        from .ai.policy import classify, impact
        route = {i: self.tabs.tabs[i].connection_id for i in tab_ids if i in self.tabs.tabs}
        tabs = self.tabs.resolve_route(tab_ids, route)
        risk = classify(command)
        if risk == "dangerous" and not confirmed:
            return {"needs_confirm": True, "risk": risk, "impact": impact(command), "command": command,
                    "targets": [t.title for t in tabs]}

        async def one(t):
            t0 = time.time()
            row = {"id": t.id, "title": t.title, "host": t.session.get("host") or "", "color": t.color}
            try:
                self.tabs.resolve_route(tab_ids, route)
                r = await self.tabs.exec(t, command, timeout)
                row.update(exit_code=r.get("exit_code"), stdout=r.get("stdout", "")[-200000:], stderr=r.get("stderr", "")[-20000:],
                           timed_out=r.get("timed_out"), via=r.get("via"))
            except Exception as e:
                row.update(exit_code=None, stdout="", stderr=str(e), error=True)
            row["seconds"] = round(time.time() - t0, 2)
            self.remember(command, source, t, row.get("exit_code"), row["seconds"])
            return row
        rows = await asyncio.gather(*(one(t) for t in tabs))
        outs = [r["stdout"] for r in rows if not r.get("error")]
        res = {"command": command, "risk": risk, "ts": time.time(), "results": rows,
               "identical": len(set(outs)) <= 1 and len(outs) == len(rows), "source": source}
        self.emit({"t": "ui", "action": "multirun", "data": res})
        return res

    async def transfer(self, tab_id: str, direction: str, items: list[str], dest: str, via: str = "auto",
                       overwrite: bool = False) -> dict:
        """WinSCP-style copy between this PC and a tab's host (files and folders, recursive), SFTP or SCP."""
        if direction not in ("upload", "download"):
            raise ValueError("direction must be upload or download")
        t = self.tabs.get(tab_id)
        if not t or t.status != "connected" or getattr(t.transport, "protocol", "") != "ssh":
            raise ValueError("Transfer needs a connected SSH tab")
        loop = asyncio.get_running_loop()

        def mk():
            if via == "scp" or (via == "auto" and getattr(t, "no_sftp", False)):
                return xfer.Remote(VisibleShell(self.tabs, t))
            try:
                return xfer.Remote(VisibleShell(self.tabs, t), t.transport.sftp())
            except Exception:
                if via == "sftp" or not getattr(t, "no_sftp", False):
                    raise ValueError(NO_SFTP)
                return xfer.Remote(VisibleShell(self.tabs, t))
        remote = await loop.run_in_executor(None, mk)
        jobs = await loop.run_in_executor(None, xfer.plan, direction, remote, items, dest)
        if not overwrite:
            hits = await loop.run_in_executor(None, xfer.conflicts, direction, remote, jobs)
            if hits:
                return {"conflicts": hits[:50], "count": len(hits)}
        jid = "x" + secrets.token_hex(4)

        def progress(p):
            loop.call_soon_threadsafe(self.emit, {"t": "xfer", "id": jid, "direction": direction, "tab": t.title, **p})
        res = await loop.run_in_executor(None, xfer.run, direction, remote, jobs, progress, overwrite)
        arrow = "->"
        self.remember(f"{remote.via} {direction} {', '.join(items)[:300]} {arrow} {dest}", "transfer", t, 0, res["seconds"])
        return {"job": jid, "direction": direction, **res}

    def server_tab(self, spec: dict, first=lambda t: False):
        """The open SSH tab of a tunnel's session: commands for that server run there, or not at all."""
        sid = (self.store.find_session(spec.get("session") or "") or {}).get("id")
        tabs = [t for t in self.tabs.tabs.values() if sid and t.session.get("id") == sid and t.status == "connected" and getattr(t.transport, "client", None)]
        tabs.sort(key=lambda t: not (first(t) or t.id == self.ui_state.get("active_tab")))
        return tabs[0] if tabs else None

    async def diagnose(self, spec: dict, tab=None, output: str | None = None) -> dict:
        """Tunnel Doctor. The server part is one read-only command in the given tab (or its output, when it already ran)."""
        if tab and output is None:
            output = (await self.tabs.exec(tab, server_script(spec), 90)).get("stdout", "")
        client = TabServer(spec, output, tab.transport.client) if tab else None
        mine = self.tunnels.active.get(spec.get("id", "")) or next((x for t in self.tabs.tabs.values() for x in t.tunnels if x.running and x.type == str(spec.get("type") or "L").upper()[0]
                                                                    and x.listen_port == int(spec.get("listen_port") or 0) and (not tab or t is tab)), None)      # its own port is not "in use by another"
        return await asyncio.get_running_loop().run_in_executor(
            None, lambda: diagnose(spec, self.store, client=client, running_tunnel=mine))

    async def pulse(self, probe: bool = True) -> dict:
        """Health: health of every open tab and every tunnel. Runs only when the user asks for it."""
        async def one(tab):
            info = tab.info()
            row = {"id": tab.id, "title": tab.title, "host": tab.session.get("host") or "", "protocol": info.get("protocol"),
                   "status": tab.status, "latency_ms": getattr(tab, "latency_ms", None)}
            if probe and tab.status == "connected" and tab.alt:
                row.update({"level": "ok", "issues": ["not checked: a full-screen program is open in this terminal"]})
            elif probe and tab.status == "connected" and getattr(tab.transport, "protocol", "") == "ssh":
                try:
                    r = await self.tabs.exec(tab, pulsemod.PROBE, 25)
                    row.update(pulsemod.parse(r.get("stdout", "")))
                except Exception as e:
                    row.update({"level": "crit", "issues": [f"probe failed: {str(e)[:120]}"]})
            elif tab.status != "connected":
                row.update({"level": "crit", "issues": [f"tab {tab.status}"]})
            else:
                row.update({"level": "ok", "issues": ["status only (not an SSH session)"]})
            return row
        rows = await asyncio.gather(*(one(t) for t in list(self.tabs.tabs.values())))
        tun = self.tunnels.list()
        lv = [r.get("level", "ok") for r in rows] + ["warn" for t in tun if t.get("autostart") and t.get("status") != "running"]
        overall = "crit" if "crit" in lv else ("warn" if "warn" in lv else "ok")
        return {"ts": time.time(), "overall": overall, "hosts": rows, "tunnels": tun,
                "thresholds": {"warn": pulsemod.WARN, "crit": pulsemod.CRIT}}

    def broadcast_sessions(self) -> None:
        self.emit({"t": "sessions", "data": self.store.public_sessions()})

    def masker(self) -> Masker:
        key = self.store.secrets.get("mask_key")
        if not key:
            key = secrets.token_hex(32)
            self.store.secrets.set("mask_key", key)
        return Masker(bytes.fromhex(key), bool(self.store.settings["ai"].get("mask_subscriber", True)))

    # ------------------------------------------------------------------ actions
    async def open_session(self, session, password: str | None = None, cols: int = 120, rows: int = 32, wait: float = 30):
        if isinstance(session, str):
            s = self.store.find_session(session)
            if not s:
                raise ValueError(f"session '{session}' not found")
        else:
            s = self.store._norm(session)
        if s["protocol"] in ("rdp", "vnc"):
            return {"launched": self.launch_external(s["protocol"], s["id"] if self.store.find_session(s["id"]) else s)}
        brain = BRAIN.get()
        if brain is not None and not brain.get("open"):
            raise PermissionError("Brain may only open a session the user approved.")
        tab = await self.tabs.open(s, password, cols, rows)
        t0 = time.time()
        while tab.status == "connecting" and time.time() - t0 < wait:
            await asyncio.sleep(0.1)
        if tab.status == "connected" and s["protocol"] == "ssh" and self.store.settings.get("sftp_auto_open"):
            self.emit({"t": "ui", "action": "sftp_ready", "tab": tab.id})
        return tab

    async def import_sessions(self, source: str, path: str = "", data: bytes | None = None, filename: str = "") -> dict:
        if source == "putty_registry":
            items = importers.import_putty_registry()
        elif source == "securecrt_dir":
            items = importers.import_securecrt(path or os.path.expandvars(r"%APPDATA%\VanDyke\Config\Sessions"))
        elif source == "ssh_config":
            p = Path(path or Path.home() / ".ssh" / "config").expanduser()
            items = importers.import_ssh_config(p.read_text("utf-8", "replace"))
        else:
            if data is None:
                p = Path(path).expanduser()
                data, filename = p.read_bytes(), p.name
            items = importers.detect_and_import(filename, data)
        existing = {(s["folder"], s["name"]) for s in self.store.sessions}
        added = 0
        jumps = []
        new_sessions = []
        with self.store.together():
            for it in items:
                if (it.get("folder", ""), it.get("name")) in existing:
                    continue
                jump = it.pop("jump_session", "")
                if source not in ("putty_registry", "ssh_config", "securecrt_dir"):    # those are the user's own settings on this PC
                    guard.from_file(it)
                s = self.store.upsert_session(it)
                new_sessions.append(s)
                if jump:
                    jumps.append((s, jump))
                added += 1
            for s, j in jumps:
                js = self.store.find_session(j) or next((x for x in self.store.sessions if x["host"] == j), None)
                if js:
                    s["jump_session"] = js["id"]
                    self.store.upsert_session(s)
            linked = self._link_putty_sessions()
        self.broadcast_sessions()
        new_ids = {s["id"] for s in new_sessions}
        detail = [{"name": s["name"], "folder": s["folder"], "protocol": s["protocol"], "host": s["host"], "port": s["port"],
                   "username": s["username"], "putty_session": s.get("putty_session", ""), "key_file": s.get("key_file", ""),
                   "serial_port": s.get("serial_port", ""), "baud": s.get("baud", 0),
                   "tunnels": s.get("tunnels") or []} for s in self.store.sessions if s["id"] in new_ids or s["id"] in linked]
        return {"found": len(items), "added": added, "skipped_duplicates": len(items) - added, "linked_putty": len(linked),
                "tunnels": sum(len(d["tunnels"]) for d in detail), "sessions": detail}

    def _link_putty_sessions(self) -> set:
        """SuperPuTTY sessions load a PuTTY saved session (PuttySession / -load): copy its tunnels, key, user and
        forwarding flags. Works whichever file is imported first; on Windows the live registry is used too."""
        refs = [s for s in self.store.sessions if s.get("putty_session")]
        if not refs:
            return set()
        putty = {s["name"]: s for s in self.store.sessions if s.get("folder") == "PuTTY"}
        if IS_WINDOWS:
            try:
                for p in importers.import_putty_registry():
                    putty.setdefault(p["name"], p)
            except Exception:
                pass
        linked = set()
        for s in refs:
            p = putty.get(s["putty_session"])
            if not p:
                continue
            if int(s.get("putty_rev") or 0) >= 3:  # done before: what was changed in DVSynq since then stays
                continue
            changed = importers.merge_putty_into(s, p)   # idempotent: only counts real changes
            s["putty_rev"] = 3 if IS_WINDOWS else s.get("putty_rev", 0)
            if changed:
                self.store.upsert_session(s)
                linked.add(s["id"])
        return linked

    def save_layout(self, name: str) -> dict:
        tabs = []
        for tid in self.tabs.order:
            t = self.tabs.tabs.get(tid)
            if not t:
                continue
            saved = self.store.find_session(t.session.get("id", ""))
            tabs.append({"session_id": saved["id"]} if saved else {"session": hide_proxy_password(t.session, flag=False), "title": t.title})
        lay = {"tabs": tabs, "view": self.ui_state.get("view", "tabs"), "saved": time.time(),
               "active_index": self.tabs.order.index(self.ui_state["active_tab"]) if self.ui_state.get("active_tab") in self.tabs.order else 0}
        self.store.layouts[name] = lay
        self.store.save_layouts()
        if name != "__last__":
            self.emit({"t": "layouts", "data": list(self.store.layouts)})
        return {"saved": name, "tabs": len(tabs)}

    async def load_layout(self, name: str) -> dict:
        lay = self.store.layouts.get(name)
        if not lay:
            return {"error": f"layout '{name}' not found"}
        opened = []
        for item in lay["tabs"]:
            sess = self.store.find_session(item["session_id"]) if "session_id" in item else item.get("session")
            if sess:
                try:
                    t = await self.tabs.open(sess)
                    opened.append(t.id)
                except Exception:
                    pass
        self.emit({"t": "ui", "action": "set_view", "value": lay.get("view", "tabs")})
        if opened:
            self.emit({"t": "ui", "action": "focus_tab", "tab": opened[min(lay.get("active_index", 0), len(opened) - 1)]})
        return {"loaded": name, "opened": len(opened)}

    def launch_external(self, target: str, session=None) -> str:
        s = session if isinstance(session, dict) else (self.store.find_session(session) if session else None)
        st = self.store.settings
        if target == "explorer":
            where = {"downloads": "downloads", "logs": "logs", "documents": "documents"}.get(str(session), "")
            p = self.store.root / where
            if str(session) == "pc-downloads":
                from .transfer import places
                p = Path(places().get("Downloads") or Path.home())
            if IS_WINDOWS:
                os.startfile(str(p))  # type: ignore[attr-defined]
            else:
                subprocess.Popen(["xdg-open", str(p)])
            return str(p)
        if target == "browser":
            url = s["host"] if s else str(session)
            url = url if "://" in url else "http://" + url
            if not re.match(r"https?://[^\s/]", url, re.I):         # file:, and the links of other programs, can start something on this PC
                raise ValueError("only http and https addresses can be opened in the browser")
            webbrowser.open(url)
            return url
        if not s:
            raise ValueError("session required")
        host, port, user = s["host"], s["port"], s.get("username", "")
        if not re.fullmatch(r"[\w.:%\[\]][\w.:%\[\]-]*", str(host)) or re.search(r"^-|[\s\"/]", str(user)):
            raise ValueError("the host or user name of this session has characters that another program could take for an option")
        if target == "rdp":
            args = ["mstsc", f"/v:{host}:{port or 3389}"] if IS_WINDOWS else ["xfreerdp", f"/v:{host}:{port or 3389}"]
        elif target == "vnc":
            exe = shutil.which("vncviewer") or shutil.which("tvnviewer") or "vncviewer"
            args = [exe, f"{host}::{port or 5900}"]
        elif target == "putty":
            args = [st.get("putty_path") or "putty", "-ssh", f"{user + '@' if user else ''}{host}", "-P", str(port or 22)]
        elif target == "winscp":
            args = [st.get("winscp_path") or "winscp", f"sftp://{user + '@' if user else ''}{host}:{port or 22}/"]
        else:
            raise ValueError("target rdp|vnc|putty|winscp|browser|explorer")
        subprocess.Popen(args, creationflags=getattr(subprocess, "DETACHED_PROCESS", 0))
        return " ".join(args)

    def create_mop(self, mop: dict, formats=None, memory: bool | None = None) -> dict:
        """One way to create a MOP for the window, the API and Brain: files in Documents + an article in the RAG folder.
        Runs on a worker thread; the caller tells the windows (mop_created)."""
        fm = [f for f in (formats or ["txt", "pdf", "html", "md"]) if f in mopmod.FORMATS]
        res = {"files": mopmod.save(mop, self.store.root / "documents", fm), "folder": str(self.store.root / "documents"), "memory": None}
        if self.store.settings.get("mop_to_memory", True) if memory is None else memory:
            try:
                res["memory"] = self.kb.add_mop(mop)
            except Exception as e:                       # the documents are written; say what failed
                res["memory_error"] = f"{type(e).__name__}: {e}"
        return res

    # ---- MOP validator (mopcheck.py): offline, runs no command
    def mop_sources(self) -> dict:
        """Procedures that can be checked: the user's documents in Memory, and the files in Documents."""
        docs = [{"id": d["doc"], "name": d["doc"].split(":", 1)[1], "title": d["title"], "error": d.get("error", ""), "mop": self._is_mop(d["doc"])} for d in self.kb.list_docs() if d["source"] != "builtin"]
        files = [f for f in self.documents() if Path(f["name"]).suffix.lower() in (".txt", ".md", ".html", ".pdf", ".sh", ".ps1") and not f["name"].startswith("CS-")]
        return {"memory": sorted(docs, key=lambda d: (not d["mop"], d["name"].lower())), "documents": files}

    @staticmethod
    def _is_mop(doc: str) -> bool:
        n = doc.split(":", 1)[-1].lower()
        return n.startswith("mop/") or bool(re.search(r"(?<![a-z])(mop|sop|runbook|procedure|method.of.procedure|playbook|upgrade|rollback|maintenance)", n)) and not n.startswith("cheatsheets/")

    def mop_text(self, src: str) -> tuple[str, str]:
        """(name, text) for user:FILE (Memory), document:FILE (Documents) or attachment:ID."""
        kind, _, rest = (src or "").partition(":")
        if kind == "document":
            from .kb import extract_text
            p = self.store.root / "documents" / Path(rest).name
            if not p.is_file():
                raise FileNotFoundError(f"{rest} is not in Documents")
            return p.name, extract_text(p)
        if kind == "attachment":
            m = self.attachments.get(rest)
            return m["name"], self.attachments.text(m["id"]).removeprefix("OCR text (local):\n")
        return rest, self.kb.read(src)

    def mop_file(self, name: str, data: bytes) -> str:
        """Text of a file that is only checked, not kept."""
        import tempfile
        from .kb import SKIP_EXT, extract_text
        ext = Path(name).suffix.lower()
        if ext in (".doc", ".xls", ".ppt", ".rtf", ".odt"):
            raise ValueError(f"{ext} files cannot be read. Save it as .docx or PDF and try again.")
        if ext in SKIP_EXT:
            raise ValueError(f"{ext} is not a document. Use Markdown, text, Word, Excel, PowerPoint, PDF, HTML, a script or a picture.")
        if len(data) > 60 * 1024 * 1024:
            raise ValueError("The file is larger than 60 MB.")
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / ("file" + (ext if re.fullmatch(r"\.\w{1,8}", ext) else ".txt"))
            p.write_bytes(data)
            return extract_text(p)

    def _known_names(self, skip: str = "") -> dict:
        """Names that other procedures and the saved sessions use, to find typing mistakes."""
        out: dict[str, set] = {"namespace": set(), "context": set(), "host": set()}
        for c in list(self.kb.chunks):
            if c["source"] != "builtin" and c["doc"] != skip:
                for k, v in mopcheck.names_in(c["text"]).items():
                    out[k].update(v)
        for s in self.store.sessions:
            out["host"].update(str(x).lower() for x in (s.get("name"), s.get("host")) if x and re.fullmatch(r"[\w-]+([.-][\w-]+)+", str(x)))
        return {k: sorted(v) for k, v in out.items()}

    def check_mop(self, name: str, text: str, src: str = "", reference: str = "") -> dict:
        ref = self.mop_text(reference) if reference else None
        r = mopcheck.check(text, name, ref, self._known_names(src))
        r["source"], r["summary"] = src, mopcheck.summary(r)
        r["related"] = []
        if words := re.sub(r"[^\w -]+", " ", r["title"]).strip():
            for h in self.kb.search(words[:200], k=8):
                if h["source"] != "builtin" and h["doc"] != src and not any(x["doc"] == h["doc"] for x in r["related"]) and h["doc"].split(":", 1)[-1] != name:
                    r["related"].append({"doc": h["doc"], "title": h["title"], "line": h["line"]})
        r["related"] = r["related"][:4]
        return r

    def create_cheatsheet(self, cheatsheet: dict, formats=None, memory: bool | None = None) -> dict:
        """User cheat sheet: files in Documents + an article in the RAG folder kb/Cheatsheets (worker thread)."""
        fm = [f for f in (formats or ["md", "html", "pdf"]) if f in cheatmod.FORMATS]
        res = {"files": cheatmod.save(cheatsheet, self.store.root / "documents", fm), "folder": str(self.store.root / "documents"),
               "memory": None}
        if self.store.settings.get("cheatsheet_to_memory", True) if memory is None else memory:
            try:
                res["memory"] = self.kb.add_cheatsheet(cheatsheet)
            except Exception as e:
                res["memory_error"] = f"{type(e).__name__}: {e}"
        return res

    def mop_created(self, res: dict) -> None:
        self.emit({"t": "documents"})
        if res["memory"]:
            self.emit({"t": "kb"})

    def write_html_report(self, title: str, sections: list) -> str:
        e = html.escape
        parts = []
        for sec in sections:
            stt = sec.get("status", "")
            badge = f"<span class='b {e(stt)}'>{e(stt.upper())}</span>" if stt else ""
            body = f"<pre>{e(str(sec.get('text', '')))}</pre>" if sec.get("text") else ""
            tb = sec.get("table")
            if tb:
                head = "".join(f"<th>{e(str(c))}</th>" for c in tb.get("columns", []))
                rows = "".join("<tr>" + "".join(f"<td>{e(str(c))}</td>" for c in r) + "</tr>" for r in tb.get("rows", []))
                body += f"<table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>"
            parts.append(f"<section><h2>{e(sec.get('heading', ''))} {badge}</h2>{body}</section>")
        now = dt.datetime.now()
        doc = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>{e(title)}</title><style>
body{{font:13px Segoe UI,Arial;background:#0d1117;color:#e6edf3;margin:0}} header{{background:linear-gradient(90deg,#00a3b8,#7c3aed);padding:18px 24px}}
h1{{margin:0;font-size:20px}} .meta{{opacity:.8;font-size:12px}} main{{padding:18px 24px}} section{{background:#161b22;border:1px solid #30363d;border-radius:8px;padding:12px 16px;margin:12px 0}}
h2{{font-size:15px;margin:0 0 8px}} table{{border-collapse:collapse;width:100%}} th,td{{border:1px solid #30363d;padding:5px 8px;text-align:left;font-family:Consolas,monospace;font-size:12px}}
th{{background:#21262d}} pre{{white-space:pre-wrap;font:12px Consolas,monospace}} .b{{font-size:11px;padding:2px 8px;border-radius:10px}}
.ok{{background:#1f6f3b}} .warn{{background:#9a6700}} .crit{{background:#a40e26}} input{{width:100%;padding:6px;margin-bottom:8px;background:#0d1117;color:#e6edf3;border:1px solid #30363d}}
footer{{text-align:center;opacity:.6;font-size:11px;padding:16px}}</style></head><body>
<header><h1>{e(title)}</h1><div class="meta">Generated {now:%Y-%m-%d %H:%M:%S} by {brand.PRODUCT} v{__version__}</div></header>
<main><input placeholder="Filter rows..." oninput="for(const r of document.querySelectorAll('tbody tr'))r.style.display=r.textContent.toLowerCase().includes(this.value.toLowerCase())?'':'none'">
{''.join(parts)}</main><footer>{brand.PRODUCT} &middot; {e(brand.TAGLINE)} &middot; by <a style="color:#00E5FF" href="{brand.LINKEDIN}">{brand.DEVELOPER}</a></footer></body></html>"""
        safe = re.sub(r"[^A-Za-z0-9]+", "_", title).strip("_")[:60]
        p = self.store.root / "documents" / f"{safe}_{now:%Y%m%d_%H%M%S}.html"
        p.write_text(doc, encoding="utf-8")
        self.emit({"t": "documents"})
        return p.name

    def documents(self) -> list[dict]:
        d = self.store.root / "documents"
        return [{"name": p.name, "size": p.stat().st_size, "modified": p.stat().st_mtime}
                for p in sorted(d.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True) if p.is_file()]

    def state(self) -> dict:
        return {
            "version": __version__, "settings": self.store.public_settings(), "sessions": self.store.public_sessions(),
            "ui_default": os.environ.get("DVSYNQ_UI", "minimal"),
            "identities": self.store.public_identities(), "tabs": self.tabs.list(), "tunnels": self.tunnels.list(),
            "snippets": self.store.snippets, "layouts": [k for k in self.store.layouts if k != "__last__"],
            "has_last_layout": "__last__" in self.store.layouts and bool(self.store.layouts["__last__"]["tabs"]),
            "macros": [{"name": k, "steps": len(v["steps"])} for k, v in self.store.macros.items()],
            "scripts": self.scripts.list(), "documents": self.documents(),
            "serial_ports": list_serial_ports(), "providers": PROVIDERS, "data_dir": str(self.store.root),
            "is_windows": IS_WINDOWS, "brand": brand.info(__version__), "history": self.history.stats(),
            "config_error": self.store.config_error,
        }


# ====================================================================== HTTP layer
async def discover_local_ai(host: str = "127.0.0.1", ports=None, timeout: float = 1.5) -> list[dict]:
    """Probe one host for OpenAI-compatible model servers (GET /v1/models; Ollama also /api/tags). Only the given host
    and ports are contacted - never a network range."""
    import re as _re

    from .config import LOCAL_AI_PORTS
    if not _re.fullmatch(r"[A-Za-z0-9.\-]{1,253}|\[[0-9a-fA-F:]+\]", host):
        raise ValueError("bad host")
    plist = [int(p) for p in (ports or LOCAL_AI_PORTS) if 0 < int(p) < 65536][:40]
    to = aiohttp.ClientTimeout(total=timeout)

    async def probe(port: int):
        base = f"http://{host}:{port}"
        async with aiohttp.ClientSession(timeout=to, trust_env=False) as s:
            for path, parse in (("/v1/models", "openai"), ("/api/tags", "ollama")):
                try:
                    async with s.get(base + path, allow_redirects=False) as r:
                        if r.status in (401, 403):
                            return {"port": port, "kind": LOCAL_AI_PORTS.get(port, "API"), "base_url": base + "/v1",
                                    "models": [], "needs_key": True}
                        if r.status != 200:
                            continue
                        d = await r.json(content_type=None)
                except Exception:
                    continue
                if not isinstance(d, dict):
                    continue
                items = d.get("data") if parse == "openai" else d.get("models")
                if not isinstance(items, list):
                    continue
                models = [str(m.get("id") or m.get("name") or m.get("model")) for m in items if isinstance(m, dict)][:200]
                kind = LOCAL_AI_PORTS.get(port, "OpenAI-compatible server")
                if parse == "ollama" or port == 11434:
                    kind = "Ollama"
                return {"port": port, "kind": kind, "base_url": base + "/v1", "models": [m for m in models if m and m != "None"],
                        "needs_key": False}
        return None

    found = await asyncio.gather(*(probe(p) for p in plist))
    return [f for f in found if f]


def build_app(core: App) -> web.Application:
    @web.middleware
    async def auth(request, handler):
        if request.path in {f"/oauth/{p}/callback" for p in authn.PROVIDERS} or request.path == "/auth/callback":   # OpenAI loopback
            return await handler(request)
        if request.path.startswith("/static/") or request.path in ("/favicon.ico", "/oauth/openrouter/callback") or request.path.startswith("/oauth/openrouter/callback/"):
            return await handler(request)
        # One cookie per port: browsers share cookies between all ports of 127.0.0.1, so a second DVSynq, or the cookie of an
        # earlier start, must not lock this one out. The token in the start link counts too, also next to an old cookie.
        name = "dvsynq_token_" + str(request.url.port or 0)
        given = (request.cookies.get(name), request.query.get("t"), request.headers.get("X-DT-Token"))
        if not any(t and secrets.compare_digest(t.encode(), core.token.encode()) for t in given):
            return web.Response(status=403, text="DVSynq: invalid or missing session token. Start the app again.")
        resp = await handler(request)
        if request.query.get("t") and isinstance(resp, web.StreamResponse) and not resp.prepared:
            resp.set_cookie(name, core.token, httponly=True, samesite="Strict")
        return resp

    @web.middleware
    async def errors(request, handler):
        try:
            return await handler(request)
        except web.HTTPException:
            raise
        except KeyError as e:                            # KeyError('path'): a field of the request; a longer text: a message of ours
            m = str(e.args[0]) if e.args else ""
            return web.json_response({"error": m if " " in m else f"'{m}' is missing in the request, or there is no such item"}, status=400)
        except ValueError as e:
            return web.json_response({"error": str(e) or "wrong value"}, status=400)
        except (TypeError, AttributeError, IndexError, AssertionError, NameError) as e:      # not written for people: the details go to the log
            logging.getLogger("dvsynq").error("%s %s: %s: %s", request.method, request.path, type(e).__name__, e, exc_info=e)
            return web.json_response({"error": "DVSynq could not do this: something in the request is missing or of the wrong kind. Details are in errors.log (Sessions, Session logs)."}, status=400)
        except Exception as e:
            return web.json_response({"error": f"{type(e).__name__}: {e}"}, status=400)

    @web.middleware
    async def same_page(request, handler):
        """The cookie of 127.0.0.1 is shared by all ports, so a page of another local program could use this server with it.
        Only DVSynq's own page may: the browser says in these headers which page is asking. Other programs, such as the
        dvsynq command, send none and need the token."""
        host = (request.host or "").rsplit(":", 1)[0].strip("[]").lower()
        if host not in ("127.0.0.1", "localhost", "::1"):
            return web.Response(status=403, text="DVSynq: wrong address.")
        origin, site = request.headers.get("Origin"), request.headers.get("Sec-Fetch-Site", "")
        own = f"http://{request.host}".lower()
        if (origin is not None and origin.lower() != own) or (request.path.startswith(("/api/", "/ws")) and site in ("cross-site", "same-site") and request.headers.get("Sec-Fetch-Mode") != "navigate"):
            return web.Response(status=403, text="DVSynq: this request comes from another page.")
        return await handler(request)

    # What a browser may do with an answer. The page runs only its own script files: text of a server, a file or the AI that gets
    # into it as HTML stays dead. A file of somebody else gets no rights at all, also when it is opened in a window of its own.
    PAGE_CSP = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self' data:; "
                "connect-src 'self' ws://%s; frame-src 'self' blob:; frame-ancestors 'none'; object-src 'none'; base-uri 'none'; form-action 'self'")
    FILE_CSP = "sandbox; default-src 'none'; style-src 'unsafe-inline'; img-src data:"
    SHOWN_AS_IS = ("application/pdf", "image/png", "image/jpeg", "image/gif", "image/bmp", "image/webp")     # the viewers of the browser, no scripts

    @web.middleware
    async def headers(request, handler):
        try:
            resp = await handler(request)
        except web.HTTPException as e:
            resp = e
        if isinstance(resp, web.StreamResponse) and not resp.prepared:
            h = resp.headers
            h.setdefault("X-Content-Type-Options", "nosniff")
            h.setdefault("Referrer-Policy", "no-referrer")
            h.setdefault("Cross-Origin-Resource-Policy", "same-origin")
            if request.path.startswith("/api/") and "Content-Security-Policy" not in h and resp.content_type not in SHOWN_AS_IS:
                h["Content-Security-Policy"] = FILE_CSP
        if isinstance(resp, web.HTTPException):
            raise resp
        return resp

    AI_PATHS = ("/api/ai/", "/api/agent/", "/api/attachments", "/oauth/", "/auth/callback")

    @web.middleware
    async def ai_switch(request, handler):
        if request.path.startswith(AI_PATHS) and not core.store.ai_on():
            return web.json_response({"error": AI_OFF, "ai_off": True}, status=403)
        return await handler(request)

    app = web.Application(middlewares=[headers, errors, same_page, auth, ai_switch], client_max_size=1024 ** 3)
    r = app.router
    J = web.json_response

    async def body(req) -> dict:
        try:
            b = await req.json()
        except Exception:
            return {}
        if b is not None and not isinstance(b, dict):
            raise ValueError("The request must be a JSON object")
        return b or {}

    def request_host(req) -> str:                        # same_page let only the names of this PC through; the port is a number
        return re.sub(r"[^\w.:\[\]]", "", req.host or "")

    async def index(req):
        core.page_asked = time.time()
        return web.FileResponse(STATIC / "index.html", headers={"Cache-Control": "no-store", "Content-Security-Policy": PAGE_CSP % request_host(req)})

    async def state(req):
        return J({**core.state(), "kb": await io(core.kb.list_docs) if core.kb.ready else []})

    async def settings(req):
        b = await body(req)
        was = core.store.ai_on()
        res = core.store.update_settings(b)
        if was and not core.store.ai_on():
            await core.agent.switch_off()
        core.tabs.reload_highlighter()
        core.emit({"t": "settings", "settings": res})
        return J(res)

    async def sessions_post(req):
        b = await body(req)
        pw = b.pop("password", None)
        s = core.store.upsert_session(b.get("session", b), pw)
        core.broadcast_sessions()
        return J(s)

    async def sessions_delete(req):
        core.store.delete_session(req.match_info["sid"])
        core.broadcast_sessions()
        return J({"ok": True})

    async def folders(req):
        b = await body(req)
        a = b.get("action")
        if not str(b.get("path") or "").strip("/ ") and a != "move":            # "" is the top of the tree: every session without a folder
            return J({"error": "No folder given. Nothing was changed."}, status=400)
        if a == "create":
            core.store.ensure_folder(b["path"])
        elif a == "rename":
            core.store.rename_folder(b["path"], b["new_path"])
        elif a == "delete":
            core.store.delete_folder(b["path"], bool(b.get("delete_sessions")))
        elif a == "move":
            s = core.store.find_session(b["session"])
            s["folder"] = b.get("new_path", "")
            core.store.upsert_session(s)
        core.broadcast_sessions()
        return J({"ok": True})

    async def identities_post(req):
        b = await body(req)
        pw = b.pop("password", None)
        i = core.store.upsert_identity(b, pw)
        core.emit({"t": "identities", "data": core.store.public_identities()})
        return J(i)

    async def identities_delete(req):
        core.store.delete_identity(req.match_info["iid"])
        core.emit({"t": "identities", "data": core.store.public_identities()})
        return J({"ok": True})

    async def do_import(req):
        if req.content_type.startswith("multipart/"):
            form = await req.post()
            f = form["file"]
            res = await core.import_sessions("file", data=f.file.read(), filename=f.filename)
        else:
            b = await body(req)
            res = await core.import_sessions(b.get("source", "file"), b.get("path", ""))
        return J(res)

    async def clip(req):
        """System clipboard for the terminal (copy-on-select, right-click paste) - no WebView permission prompts."""
        from . import clipboard
        try:
            if req.method == "GET":
                return J({"text": await io(clipboard.read)})
            b = await body(req)
            await io(lambda: clipboard.write(str(b.get("text", ""))))
            return J({"ok": True})
        except Exception as e:
            return J({"error": str(e), "fallback": True})

    async def config_export(req):
        """Full configuration export (sessions, folders, identities, tunnels, snippets (incl. pinned hot buttons), macros, layouts, settings).
        Saved straight to the Downloads folder - works the same in the native window and in a browser."""
        from . import backup
        b = await body(req) if req.method == "POST" else {}
        secs = b.get("sections") or backup.SECTIONS
        doc = await io(lambda: backup.build(core.store, secs, b.get("passphrase") or ""))
        name = f"DVSynq-config-{time.strftime('%Y%m%d-%H%M%S')}.json"
        if req.method == "GET":
            return web.Response(text=json.dumps(doc, indent=1), content_type="application/json",
                                headers={"Content-Disposition": f"attachment; filename={name}"})
        path = Path(b["path"]).expanduser() if b.get("path") else backup.default_export_path(name)
        if path.is_dir():
            path = path / name
        elif b.get("path"):                               # a backup never goes over a file that is something else
            if not path.is_absolute() or path.suffix.lower() != ".json":
                raise ValueError("Give the whole path of a .json file, or a folder.")
            if path.exists() and b'"dvsynq-config"' not in path.read_bytes()[:400]:
                raise ValueError(f"{path} is another file. Choose a new name.")
        await io(lambda: path.write_text(json.dumps(doc, indent=1), encoding="utf-8"))
        return J({"path": str(path), "counts": doc["counts"], "secrets": (doc.get("secrets") or {}).get("count", 0)})

    async def config_import(req):
        from . import backup
        if req.content_type.startswith("multipart/"):
            form = await req.post()
            raw = form["file"].file.read()
            opts = {k: form.get(k) for k in ("mode", "passphrase", "preview", "skip_secrets")}
        else:
            opts = await body(req)
            raw = Path(opts["path"]).expanduser().read_bytes()
        try:
            doc = json.loads(raw.decode("utf-8-sig"))
        except Exception:
            return J({"error": "not a JSON file"}, status=400)
        if not backup.is_config(doc):
            return J({"error": "this is not a DVSynq configuration export - use Import sessions for PuTTY, SuperPuTTY, MobaXterm, SecureCRT or ssh_config files"}, status=400)
        if str(opts.get("preview") or "") in ("1", "true", "True"):
            return J({"preview": True, "app": doc.get("app"), "exported": doc.get("exported"), "counts": doc.get("counts", {}),
                      "sections": doc.get("sections", []), "has_secrets": bool(doc.get("secrets"))})
        was = core.store.ai_on()
        try:
            rep = await io(lambda: backup.apply(core.store, doc, opts.get("mode") or "merge", opts.get("passphrase") or "",
                                               skip_secrets=str(opts.get("skip_secrets") or "") in ("1", "true", "True")))
        except PermissionError as e:
            return J({"error": str(e), "needs_passphrase": True})
        except ValueError as e:
            return J({"error": str(e)}, status=400)
        if was and not core.store.ai_on():
            await core.agent.switch_off()
        core.broadcast_sessions()
        core.emit({"t": "settings", "settings": core.store.public_settings()})
        core.emit({"t": "identities", "data": core.store.public_identities()})
        return J(rep)

    async def do_export(req):
        fmt = req.query.get("fmt", "json")
        if req.query.get("save"):                       # native window: write to Downloads instead of a browser download
            from . import backup
            if fmt == "ssh_config":
                name, text = "dvsynq_ssh_config", importers.export_ssh_config(core.store.sessions)
            else:
                name, text = f"dvsynq_sessions_{time.strftime('%Y%m%d')}.json", json.dumps(core.store.public_sessions(), indent=2)
            path = backup.default_export_path(name)
            await io(lambda: path.write_text(text, encoding="utf-8"))
            return J({"path": str(path)})
        if fmt == "ssh_config":
            return web.Response(text=importers.export_ssh_config(core.store.sessions), headers={
                "Content-Disposition": "attachment; filename=dvsynq_ssh_config"})
        data = json.dumps(core.store.public_sessions(), indent=2)
        return web.Response(text=data, content_type="application/json", headers={
            "Content-Disposition": f"attachment; filename=dvsynq_sessions_{time.strftime('%Y%m%d')}.json"})

    from .diagnosis import Reviews
    reviews = Reviews()

    async def diagnosis(req):
        data = await body(req)
        if not isinstance(data, dict):
            return J({"error": "Expected a diagnosis request."}, status=400)
        return J(await reviews.handle(core, data), headers={"Cache-Control": "no-store"})

    async def tab_reopen(req):
        """Ctrl+Shift+T: the tab that was closed last. A saved session opens with its settings of today."""
        if not core.tabs.closed:
            return J({"error": "No closed tab to reopen"})
        old = core.tabs.closed.pop()
        tab = await core.open_session(core.store.find_session(old["id"]) if old.get("id") and core.store.find_session(old["id"]) else old)
        return J({"tab": getattr(tab, "id", None)})

    async def window_fullscreen(req):
        cb = getattr(core, "on_fullscreen", None)
        if not cb:
            return J({"ok": False})
        await io(cb)
        return J({"ok": True})

    async def tab_open(req):
        b = await body(req)
        sess = core.store.find_session(b["session_id"]) if b.get("session_id") else b.get("session")
        if not sess:
            return J({"error": "session not found"}, status=404)
        if (sess.get("protocol") in ("rdp", "vnc")):
            return J({"launched": core.launch_external(sess["protocol"], sess.get("id") if core.store.find_session(sess.get("id", "")) else sess)})
        s = core.store._norm(sess)
        tab = await core.tabs.open(s, b.get("password") or None, int(b.get("cols", 120)), int(b.get("rows", 32)))
        if tab.status == "connected" and s["protocol"] == "ssh" and core.store.settings.get("sftp_auto_open"):
            core.emit({"t": "ui", "action": "sftp_ready", "tab": tab.id})
        return J(tab.info())

    async def proxy_test(req):
        """Settings -> Proxy -> Test: is the proxy reachable now, and which session provides it."""
        from .transports import _is_loopback
        sess = core.store._norm((await body(req)).get("session") or {})
        px = keep_proxy_password(sess, core.store.find_session(sess.get("id", "")) or {}).get("proxy") or {}
        if not px.get("type"):
            return J({"ok": True, "detail": "no proxy - connects directly"})
        if px["type"] == "cmd":
            return J({"ok": bool(px.get("command")), "detail": "local command: " + (px.get("command") or "(empty)")})
        ph, pp = px.get("host") or "127.0.0.1", int(px.get("port") or 0)
        loop = asyncio.get_running_loop()
        up = await loop.run_in_executor(None, core.tabs._port_open, pp, "127.0.0.1" if _is_loopback(ph) else ph)
        prov = await loop.run_in_executor(None, core.tabs._provider_of, pp, sess) if _is_loopback(ph) else None
        d = f"{px['type'].upper()} {ph}:{pp} is " + ("reachable" if up else "not reachable")
        if up and sess.get("host"):                       # all the way: name and password of the proxy, and the server behind it
            def through():
                from .transports import proxy_socket
                proxy_socket(px, sess["host"], int(sess.get("port") or 22), sess.get("username") or "", timeout=8).close()
            try:
                await loop.run_in_executor(None, through)
                return J({"ok": True, "detail": f"{px['type'].upper()} {ph}:{pp} leads to {sess['host']}:{sess.get('port') or 22}", "provider": prov.get("id") if prov else ""})
            except Exception as e:      # noqa: BLE001
                return J({"ok": False, "detail": str(e), "provider": prov.get("id") if prov else ""})
        if prov:
            d += f"; provided by '{prov['name']}'" + ("" if up else " - it is connected first when you open this session")
        elif _is_loopback(ph) and not up:
            d += "; no saved or PuTTY session forwards this port - pick one under 'Connect this session first'"
        return J({"ok": up or bool(prov), "detail": d, "provider": prov.get("id") if prov else ""})

    async def ssh_algorithms(req):
        import paramiko
        T = paramiko.Transport
        return J({"kex": list(T._preferred_kex), "ciphers": list(T._preferred_ciphers), "macs": list(T._preferred_macs),
                  "hostkeys": list(T._preferred_keys), "paramiko": paramiko.__version__})

    async def tab_action(req):
        t = core.tabs.get(req.match_info["tid"])
        if not t:
            return J({"error": "tab not found"}, status=404)
        b = await body(req)
        a = b.get("action")
        res: dict = {"ok": True}
        if a == "close":
            core.tabs.close(t)
        elif a in ("reconnect", "password"):
            background(core.tabs.reconnect(t, b.get("password") or None))
            if a == "password" and b.get("save") and core.store.find_session(t.session.get("id", "")):
                s = core.store.find_session(t.session["id"])
                s["save_password"] = True
                core.store.upsert_session(s, b.get("password"))
        elif a == "duplicate":
            nt = await core.tabs.open(dict(t.session), b.get("password") or None, t.cols, t.rows)
            res = nt.info()
        elif a == "rename":
            t.title = b.get("title") or t.title
            core.emit({"t": "tab", "tab": t.info()})
        elif a == "production":
            v = b.get("value")
            if v not in ("on", "off", ""):
                return J({"error": "production is on, off or empty"}, status=400)
            sid = t.session.get("id")
            for x in core.tabs.tabs.values():
                if x is t or (sid and x.session.get("id") == sid):
                    x.session["production"] = v
                    core.emit({"t": "tab", "tab": x.info()})
            saved = core.store.find_session(sid) if sid else None
            if saved and saved["id"] == sid:
                core.store.upsert_session({**saved, "production": v})
                core.broadcast_sessions()
        elif a == "color":
            c = b.get("color", "")
            if c == "auto":
                t.color = ""
                c = core.tabs.pick_color(t.session) or ""
            t.color = c
            core.emit({"t": "tab", "tab": t.info()})
        elif a == "log_start":
            res = {"file": core.tabs.start_log(t)}
        elif a == "log_stop":
            core.tabs.stop_log(t)
        elif a == "record_start":
            core.tabs.start_recording(t)
        elif a == "record_stop":
            res = core.tabs.stop_recording(t, b.get("name") or f"macro-{time.strftime('%H%M%S')}")
            core.emit({"t": "macros", "data": [{"name": k, "steps": len(v["steps"])} for k, v in core.store.macros.items()]})
        elif a == "play_macro":
            core.tabs.resolve_route([req.match_info["tid"]], {t.id: b.get("connection")})
            res = {"steps": await core.tabs.play_macro(t, b["name"])}
        elif a == "check_tunnels":
            res = await core.tabs.check_tunnels(t)
        elif a == "session":
            # the saved session is the truth (password saved since the tab opened, etc.); the tab's live edits on top
            stored = core.store.find_session(t.session.get("id", "")) or {}
            res = {k: v for k, v in dict(hide_proxy_password(t.session), **{k: stored[k] for k in ("save_password", "name", "folder") if k in stored}).items()
                   if k not in ("password", "_identity_pw")}
        elif a == "settings":
            # PuTTY "Change Settings": apply to the open tab now and, for a saved session, save it too
            upd = dict(b.get("session") or {})
            pw = upd.pop("password", None)
            for k in ("has_password", "id"):
                upd.pop(k, None)
            stored = core.store.find_session(t.session.get("id", "")) or {}
            base = dict(t.session)
            base["save_password"] = stored.get("save_password", base.get("save_password"))
            base.update(keep_proxy_password(upd, base))
            new = core.store._norm(base)
            res = await core.tabs.apply_settings(t, new)
            if b.get("save") and core.store.find_session(new.get("id", "")):
                saved = core.store.upsert_session(dict(new), pw if pw else None)   # None keeps a saved password
                t.session = dict(saved)
                core.broadcast_sessions()
                res["saved"] = True
            if upd.get("window_title"):
                t.title = upd["window_title"]
                core.tabs.emit({"t": "tab", "tab": t.info()})
        elif a == "save_as_session":
            name = str(b.get("name") or "").strip()
            if not name:
                return J({"error": "Type a name for the session."}, status=400)
            # a new session: the one this tab was opened from stays as it is
            s = core.store.upsert_session(dict(t.session, id="", name=name), core.store.session_password(t.session.get("id", "")))
            core.broadcast_sessions()
            res = s
        else:
            return J({"error": f"unknown action {a}"}, status=400)
        return J(res)

    async def tab_scrollback(req):
        t = core.tabs.get(req.match_info["tid"])
        if t is None:
            raise ValueError("This tab is closed")
        txt = "\r\n".join(t.tail_lines(0))
        fn = re.sub(r"[^A-Za-z0-9._-]+", "_", t.title) + time.strftime("_%Y%m%d_%H%M%S.txt")
        return web.Response(text=txt, headers={"Content-Disposition": f"attachment; filename={fn}"})

    # ---- SFTP
    async def io(fn, *a):
        return await asyncio.get_running_loop().run_in_executor(None, fn, *a)

    def transfer_mode(req):
        """File transfer: (tab, sftp-or-None). via=scp forces SCP; via=auto falls back to SCP when the
        server has no SFTP subsystem."""
        t = core.tabs.get(req.match_info["tid"])
        if not t or not t.transport or t.status != "connected" or getattr(t.transport, "protocol", "") != "ssh":
            raise ValueError("Transfer needs a connected SSH tab")
        via = req.query.get("via", "auto")
        if via == "scp" or (via == "auto" and getattr(t, "no_sftp", False)):
            return t, None
        try:
            return t, t.transport.sftp()
        except Exception as e:
            if via == "sftp":
                raise ValueError(f"SFTP subsystem not available: {e}")
            raise ValueError(NO_SFTP)

    async def sftp_list(req):
        if req.query.get("use_scp") == "1":      # the user pressed "Use SCP" for this tab
            core.tabs.get(req.match_info["tid"]).no_sftp = True
        try:
            t, sf = await io(transfer_mode, req)
        except ValueError as exc:
            if str(exc) != NO_SFTP:
                raise
            return J({"need_scp": True, "path": req.query.get("path") or ".", "entries": []})
        import stat as st
        if sf is None:
            return J(await io(scpmod.listdir, VisibleShell(core.tabs, t), req.query.get("path") or "."))

        def go():
            p = sf.normalize(req.query.get("path") or ".")
            ents = []
            for a in sf.listdir_attr(p):
                ents.append({"name": a.filename, "dir": st.S_ISDIR(a.st_mode or 0), "link": st.S_ISLNK(a.st_mode or 0),
                             "size": a.st_size, "mtime": a.st_mtime, "mode": st.filemode(a.st_mode or 0)})
            ents.sort(key=lambda x: (not x["dir"], x["name"].lower()))
            return {"path": p, "entries": ents, "via": "sftp"}
        return J(await io(go))

    async def sftp_download(req):
        t, sf = await io(transfer_mode, req)
        path = req.query["path"]
        if sf is None:
            tmpd = core.store.root / "downloads" / ".scp"
            tmpd.mkdir(parents=True, exist_ok=True)
            tmp = tmpd / f"{int(time.time() * 1000)}.part"
            t0 = time.time()
            with open(tmp, "wb") as fh:
                name, size = await io(scpmod.get, VisibleShell(core.tabs, t), path, fh.write)
            core.remember(f"scp download {path}", "transfer", t, 0, round(time.time() - t0, 2))
            resp = web.FileResponse(tmp, headers={"Content-Disposition": f'attachment; filename="{guard.local_name(name, windows=True)}"',
                                                  "Content-Type": "application/octet-stream", "X-DVSynq-Via": "scp"})
            asyncio.get_running_loop().call_later(120, lambda: tmp.unlink(missing_ok=True))
            return resp
        size = (await io(sf.stat, path)).st_size
        resp = web.StreamResponse(headers={"Content-Disposition": f'attachment; filename="{guard.local_name(path.rsplit("/", 1)[-1], windows=True)}"',
                                           "Content-Length": str(size), "Content-Type": "application/octet-stream",
                                           "X-DVSynq-Via": "sftp"})
        await resp.prepare(req)
        f = await io(sf.open, path, "rb")
        try:
            f.prefetch(size)
        except Exception:
            pass
        try:
            while True:
                chunk = await io(f.read, 262144)
                if not chunk:
                    break
                await resp.write(chunk)
        finally:
            f.close()
        await resp.write_eof()
        return resp

    async def sftp_upload(req):
        t, sf = await io(transfer_mode, req)
        reader = await req.multipart()
        dest_dir, n, files = ".", 0, 0
        while True:
            part = await reader.next()
            if part is None:
                break
            if part.name == "path":
                dest_dir = (await part.text()) or "."
                continue
            if part.name == "file":
                rp = dest_dir.rstrip("/") + "/" + part.filename
                files += 1
                if sf is None:                      # SCP: spool to disk (scp announces the size first)
                    tmpd = core.store.root / "downloads" / ".scp"
                    tmpd.mkdir(parents=True, exist_ok=True)
                    tmp = tmpd / f"up_{int(time.time() * 1000)}.part"
                    with open(tmp, "wb") as fh:
                        while True:
                            chunk = await part.read_chunk(262144)
                            if not chunk:
                                break
                            fh.write(chunk)
                    size = tmp.stat().st_size

                    def send(tmp=tmp, size=size, rp=rp):
                        with open(tmp, "rb") as fh:
                            return scpmod.put(VisibleShell(core.tabs, t), iter(lambda: fh.read(262144), b""), size, rp)
                    try:
                        n += await io(send)
                    finally:
                        tmp.unlink(missing_ok=True)
                    core.remember(f"scp upload {part.filename} -> {rp}", "transfer", t, 0)
                    continue
                land = xfer.landing(sf, rp)
                path = await io(land.__enter__)
                try:
                    f = await io(sf.open, path, "wb")
                    f.set_pipelined(True)
                    n0 = n
                    try:
                        while True:
                            chunk = await part.read_chunk(262144)
                            if not chunk:
                                break
                            await io(f.write, chunk)
                            n += len(chunk)
                    finally:
                        await io(f.close)
                    if (there := (await io(sf.stat, path)).st_size) != n - n0:
                        raise IOError(f"only {there} of {n - n0} bytes of {part.filename} arrived in {dest_dir}. Is the disk full?")
                except BaseException as e:
                    with contextlib.suppress(type(e)):
                        await io(land.__exit__, type(e), e, e.__traceback__)
                    if isinstance(e, OSError):
                        return J({"error": str(e)}, status=500)
                    raise
                await io(land.__exit__, None, None, None)
        return J({"ok": True, "bytes": n, "files": files, "via": "sftp" if sf is not None else "scp"})

    async def scp_op(t, a, p, np_, overwrite):
        """SCP mode (no SFTP subsystem): the same file operations as literal shell commands, typed into the terminal."""
        q = scpmod._q
        if a == "rename" and not overwrite:
            r = await core.tabs.exec(t, f"test -e {q(np_)}", 20)
            if r.get("exit_code") == 0:
                return J({"error": f"'{np_}' already exists", "exists": True}, status=409)
        if a == "chmod":
            try:
                mode = int(str(np_ or ""), 8)
            except ValueError:
                return J({"error": f"chmod: '{np_}' is not an octal mode"}, status=400)
            cmd = f"chmod {mode:o} -- {q(p)}"
        elif a in ("mkdir", "delete", "rmdir", "rename"):
            cmd = {"mkdir": f"mkdir -- {q(p)}", "delete": f"command rm -f -- {q(p)}", "rmdir": f"rmdir -- {q(p)}",
                   "rename": f"command mv -f -- {q(p)} {q(np_)}"}[a]
        else:
            return J({"error": f"unknown action {a}"}, status=400)
        r = await core.tabs.exec(t, cmd, 30)
        core.remember(cmd, "transfer", t, r.get("exit_code"), r.get("seconds"))
        if r.get("exit_code") != 0:
            return J({"error": f"{a} {p}: {(r.get('stderr') or r.get('stdout') or 'failed').strip()}"}, status=400)
        return J({"ok": True, "via": "scp"})

    async def sftp_op(req):
        t, sf = await io(transfer_mode, req)
        b = await body(req)
        a, p, np_ = b.get("action"), b.get("path"), b.get("new_path", "")
        if sf is None:
            return await scp_op(t, a, p, np_, b.get("overwrite"))

        def exists(x):
            try:
                sf.stat(x)
                return True
            except IOError:
                return False

        def rename():
            if exists(np_):
                if not b.get("overwrite"):
                    raise FileExistsError(f"'{np_}' already exists")
                sf.posix_rename(p, np_)  # atomic overwrite (OpenSSH extension)
            else:
                sf.rename(p, np_)
        fns = {"mkdir": lambda: sf.mkdir(p), "delete": lambda: sf.remove(p), "rmdir": lambda: sf.rmdir(p),
               "rename": rename, "chmod": lambda: sf.chmod(p, int(np_, 8))}
        try:
            await io(fns[a])
        except FileExistsError as e:
            return J({"error": str(e), "exists": True}, status=409)
        except IOError as e:
            msg = str(e)
            if msg in ("Failure", "[Errno None] Failure") or not msg.strip():
                msg = {"rmdir": "folder is not empty (or not removable)", "mkdir": "already exists or parent missing",
                       "delete": "cannot delete (permission or it is a folder)"}.get(a, "server refused the operation")
            return J({"error": f"{a} {p}: {msg}"}, status=400)
        return J({"ok": True})

    import io as _io

    async def sftp_read(req):
        t, sf = await io(transfer_mode, req)
        if sf is None:
            buf = _io.BytesIO()
            await io(scpmod.get, VisibleShell(core.tabs, t), req.query["path"], buf.write)
            return J({"path": req.query["path"], **xfer.as_text(buf.getvalue()), "via": "scp"})

        def go():
            with sf.open(req.query["path"], "rb") as f:
                return {"path": req.query["path"], **xfer.as_text(f.read(xfer.EDIT_MAX + 1))}
        return J(await io(go))

    async def sftp_write(req):
        t, sf = await io(transfer_mode, req)
        b = await body(req)
        data = xfer.from_text(b["content"], b.get("encoding") or "utf-8", bool(b.get("crlf")))

        def now() -> bytes | None:
            """What is in the file at this moment. None: it is gone."""
            if sf is None:
                buf = _io.BytesIO()
                scpmod.get(VisibleShell(core.tabs, t), b["path"], buf.write)
                return buf.getvalue()
            try:
                sf.stat(b["path"])
            except IOError:
                return None
            with sf.open(b["path"], "rb") as f:
                return f.read()

        def go():
            if b.get("sha") and (cur := now()) is not None and xfer.sha(cur) != b["sha"]:
                return {"error": f"{b['path']} was changed on the server after you opened it", "changed": True}
            if sf is None:
                scpmod.put(VisibleShell(core.tabs, t), [data], len(data), b["path"])
            else:
                with xfer.landing(sf, b["path"]) as path:
                    with sf.open(path, "wb") as f:
                        f.write(data)
                    if (n := sf.stat(path).st_size) != len(data):
                        raise IOError(f"only {n} of {len(data)} bytes are in {b['path']}. Is the disk full? Your text is still in the editor")
            return {"ok": True, "sha": xfer.sha(data), **({"via": "scp"} if sf is None else {})}
        r = await io(go)
        return J(r, status=409 if r.get("changed") else 200)

    # ---- tunnels
    async def tunnels_get(req):
        return J(core.tunnels.list())

    async def tunnels_post(req):
        b = await body(req)
        spec = core.tunnels.upsert(b)
        core.emit({"t": "tunnels"})
        return J(spec)

    async def tunnels_delete(req):
        core.tunnels.delete(req.match_info["id"])
        core.emit({"t": "tunnels"})
        return J({"ok": True})

    async def tunnel_action(req):
        tid, a = req.match_info["id"], req.match_info["action"]
        spec = next((t for t in core.store.tunnels if t["id"] == tid), None)
        if not spec:
            return J({"error": "not found"}, status=404)
        if a == "start":
            try:
                res = await io(core.tunnels.start, tid)
            except Exception as e:
                res = {"error": str(e), "hint": "Run Diagnose for root cause and fixes."}
        elif a == "stop":
            core.tunnels.stop(tid)
            res = {"ok": True}
        elif a == "diagnose":
            b = await body(req)
            tab = core.server_tab(spec)
            if b.get("plan"):                    # what would run, and where: the user confirms it first
                return J({"tab": tab.id if tab else "", "title": tab.title if tab else "", "command": server_script(spec) if tab else "",
                          "session": (core.store.find_session(spec.get("session") or "") or {}).get("name", "")})
            res = await core.diagnose(spec, tab if b.get("server") else None)
            core.last_tunnel_diag[tid] = (spec, res)
        elif a == "fix":
            b = await body(req)
            if tid not in core.last_tunnel_diag:
                return J({"error": "diagnose first"})
            sp, dg = core.last_tunnel_diag[tid]
            fix = next(f for f in dg["fixes"] if f["id"] == b["fix_id"])
            if fix.get("command"):               # typed into a terminal the user sees, never run behind it
                tab = core.server_tab(sp) if fix["kind"] == "remote_command" else await core.open_session({"protocol": "local", "name": "Tunnel fix"})
                if not tab:
                    return J({"error": "This fix changes the SSH server. Open its session first, then apply the fix again."})
                core.emit({"t": "ui", "action": "focus_tab", "tab": tab.id})
                r = await core.tabs.exec(tab, fix["command"], 120)
                core.remember(fix["command"], "tunnel", tab, r.get("exit_code"), r.get("seconds"))
                res = {"applied": fix["id"], "exit_code": r["exit_code"], "output": r["stdout"][-4000:]}
            else:
                res = await io(lambda: apply_fix(fix, sp, core.store, core.tunnels))
        else:
            return J({"error": "bad action"}, status=400)
        core.emit({"t": "tunnels"})
        return J(res)

    # ---- misc collections
    async def snippets_post(req):
        b = await body(req)
        if not isinstance(b.get("snippets"), list) or not all(isinstance(x, dict) for x in b["snippets"]):
            return J({"error": "The list of snippets is missing. Nothing was changed."}, status=400)
        core.store.snippets = b["snippets"]
        core.store.save_snippets()
        core.emit({"t": "snippets"})
        return J({"ok": True})

    async def macros_delete(req):
        core.store.macros.pop(req.match_info["name"], None)
        core.store.save_macros()
        return J({"ok": True})

    async def scripts_get(req):
        if req.query.get("name"):
            return J({"name": req.query["name"], "code": core.scripts.read(req.query["name"])})
        return J(core.scripts.list())

    async def scripts_post(req):
        b = await body(req)
        if b.get("action") == "delete":
            core.scripts.delete(b["name"])
            return J({"ok": True})
        if b.get("action") == "run":
            rid = core.scripts.start(b.get("name") or None, b.get("code") or None)
            return J({"run": rid})
        if b.get("action") == "cancel":
            core.scripts.cancel(b["run"])
            return J({"ok": True})
        return J({"saved": core.scripts.write(b["name"], b["code"])})

    async def layouts_post(req):
        b = await body(req)
        a = b.get("action")
        if a == "save":
            return J(core.save_layout(b["name"]))
        if a == "load":
            return J(await core.load_layout(b["name"]))
        if a == "delete":
            core.store.layouts.pop(b["name"], None)
            core.store.save_layouts()
            return J({"ok": True})
        return J({"error": "bad action"})

    async def kb_search(req):
        return J(await io(core.kb.search, req.query.get("q", ""), int(k) if (k := req.query.get("k", "10")).isdigit() else 10, req.query.get("source", "")))

    async def kb_doc(req):
        doc = req.query.get("doc", "")
        try:
            p = core.kb._path(doc)
        except (ValueError, FileNotFoundError) as e:
            return J({"error": str(e)}, status=404)
        if req.query.get("raw"):
            show = p.suffix.lower() in (".pdf", ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp")         # a page of somebody else must not run here
            return web.FileResponse(p, headers={"Content-Disposition": f'{"inline" if show else "attachment"}; filename="{p.name}"', "X-Content-Type-Options": "nosniff"})
        return J({"doc": doc, "content": await io(core.kb.read, doc), "ext": p.suffix.lower(), "name": p.name})

    async def kb_stats(req):
        return J(await io(core.kb.stats))

    async def keys_post(req):
        """Import a private key (PuTTY .ppk, OpenSSH, or the .pem of a cloud key pair such as AWS EC2) into the data folder
        keys/ and return its path for the session or vault identity. Validated first; the key itself never comes back."""
        from . import ppk
        form = await req.post()
        f = form.get("file")
        if f is None or not getattr(f, "filename", ""):
            return J({"error": "choose a key file"}, status=400)
        data = f.file.read(1024 * 64 + 1)
        if len(data) > 1024 * 64:
            return J({"error": "this is not a private key file (too large)"}, status=400)
        try:
            meta = ppk.info(data)
        except Exception as e:
            return J({"error": str(e)}, status=400)
        d = core.store.root / "keys"
        d.mkdir(exist_ok=True)
        from urllib.parse import unquote
        name = re.sub(r"[^A-Za-z0-9._ -]+", "_", Path(unquote(f.filename)).name).strip(" .") or "key"
        p = d / name
        if p.exists() and p.read_bytes() != data:
            stem, ext, n = p.stem, p.suffix, 2
            while (d / f"{stem}-{n}{ext}").exists():
                n += 1
            p = d / f"{stem}-{n}{ext}"
        p.write_bytes(data)
        try:
            os.chmod(p, 0o600)
        except OSError:
            pass
        return J({"path": str(p), **meta})

    async def kb_docs(req):
        return J(await io(core.kb.list_docs))

    async def kb_post(req):
        if req.content_type.startswith("multipart/"):
            form = await req.post()
            folder = form.get("folder") or ""
            def store() -> list[dict]:                 # all files first, then read them once
                out, taken = [], set()
                for f in form.getall("file", []):
                    try:
                        out.append(core.kb.add_file(f.filename, f.file.read(), folder, taken))
                    except (ValueError, OSError) as e:
                        out.append({"doc": getattr(f, "filename", ""), "chunks": 0, "error": str(e) if isinstance(e, ValueError) else f"cannot be saved: {e.strerror or e}"})
                core.kb.reindex()
                return [r if "error" in r else core.kb.file_result(r["doc"], r["replaced"]) for r in out]
            res = await io(store)
            if not res:
                return J({"error": "choose a file"}, status=400)
            core.emit({"t": "kb"})
            return J({"files": res, "doc": res[0]["doc"] if res else ""})
        b = await body(req)
        if b.get("action") == "delete":
            await io(core.kb.delete, b["doc"])
            core.emit({"t": "kb"})
            return J({"ok": True})
        if b.get("action") == "reindex":
            return J({"chunks": await io(core.kb.reindex, True)})
        doc = await io(core.kb.add, b.get("title"), b.get("content"))
        core.emit({"t": "kb"})
        return J({"doc": doc})

    async def documents_get(req):
        name = req.match_info.get("name")
        if not name:
            return J(core.documents())
        p = core.store.root / "documents" / Path(name).name
        disp = "inline" if p.suffix in (".html", ".pdf", ".txt", ".md") and req.query.get("inline") else "attachment"
        return web.FileResponse(p, headers={"Content-Disposition": f'{disp}; filename="{p.name}"', "X-Content-Type-Options": "nosniff",
                                            "Content-Security-Policy": "sandbox allow-scripts allow-modals allow-popups"})       # its text can come from an AI: it cannot reach the program

    async def documents_delete(req):
        (core.store.root / "documents" / Path(req.match_info["name"]).name).unlink(missing_ok=True)
        return J({"ok": True})

    async def mop_post(req):
        """Write a MOP to Documents and, unless turned off, file it in the local RAG folder (kb/MOP)."""
        b = await body(req)
        res = await io(core.create_mop, b["mop"], b.get("formats"), b.get("memory"))
        core.mop_created(res)
        return J(res)

    async def mop_check_get(req):
        return J(await io(core.mop_sources))

    async def mop_check_post(req):
        """Check procedures: {sources: ["user:MOP/x.md", "document:y.pdf"]}, {text, name} or uploaded files; reference: a source."""
        from urllib.parse import unquote
        todo, ref = [], ""
        if req.content_type.startswith("multipart/"):
            form = await req.post()
            ref = form.get("reference") or ""
            todo = [(Path(unquote(f.filename or "file")).name, f.file.read(), "") for f in form.getall("file", [])]
        else:
            b = await body(req)
            ref = b.get("reference") or ""
            todo = [("", None, str(x)) for x in b.get("sources") or []]
            if b.get("text"):
                todo.append((str(b.get("name") or "Pasted text"), str(b["text"]), ""))
        if not todo:
            return J({"error": "Choose a document, attach a file or paste the text first."}, status=400)

        def one(name, data, src):
            try:
                if src:
                    name, data = core.mop_text(src)
                elif isinstance(data, bytes):
                    data = core.mop_file(name, data)
                return core.check_mop(name, data, src, ref if ref != src else "")
            except Exception as e:                       # one unreadable file does not stop the others
                return {"name": name or src.split(":", 1)[-1], "source": src, "error": str(e) or type(e).__name__}
        return J({"results": [await io(one, *x) for x in todo[:200]], "limit": mopcheck.LIMIT})

    async def cert_post(req):
        """The certificate of an address: {address, name, tab}. With tab, openssl runs on that host, in its terminal."""
        b = await body(req)
        host, port = certmod.address(str(b.get("address") or ""))
        name = certmod.address(str(b["name"]))[0] if (b.get("name") or "").strip() else ""
        where, cmd = "this PC", ""
        if b.get("tab"):
            t = core.tabs.tabs.get(b["tab"])
            if t is None or t.status != "connected" or b.get("connection") and b["connection"] != t.connection_id:
                raise ValueError("This terminal is not connected any more")
            cmd, where = certmod.host_command(host, port, name), t.title
            r = await core.tabs.exec(t, cmd, 30)
            core.remember(cmd, "kube", t, r.get("exit_code"), r.get("seconds"))
            pem, trust = certmod.from_host(r.get("stdout") or "")
        else:
            pem, trust = await io(certmod.fetch, host, port, name)
        shown = name or host
        return J({**await io(certmod.inspect, pem, shown, trust, None, where), "address": f"{host}:{port}", "where": where, "command": cmd})

    async def yaml_check_post(req):
        """Check YAML: {text, name, old} or uploaded files (file, old)."""
        from urllib.parse import unquote
        bad = []

        def read(f):
            n, data = Path(unquote(f.filename or "file.yaml")).name, f.file.read(yamlcheck.MAX + 1)
            if len(data) > yamlcheck.MAX:
                raise ValueError(f"{n} is larger than 8 MB")
            if b"\0" in data[:4000] and not data[:2] in (b"\xff\xfe", b"\xfe\xff"):
                raise ValueError(f"{n} is no text file")
            return n, data.decode("utf-16" if data[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig", "replace")
        if req.content_type.startswith("multipart/"):
            form = await req.post()
            files, old = [], []
            for key, to in (("file", files), ("old", old)):
                for f in form.getall(key, [])[:500]:
                    try:
                        to.append(("Pasted text" if key == "file" else "Version before", f) if isinstance(f, str) else read(f))
                    except ValueError as e:
                        bad.append({"name": Path(unquote(f.filename or "file")).name, "error": str(e)})
        else:
            b = await body(req)
            files = [(str(b.get("name") or "Pasted text"), str(b["text"]))] if b.get("text") else []
            old = [("Version before", str(b["old"]))] if b.get("old") else []
        if not files and not bad:
            return J({"error": "Attach a YAML file or paste the text first."}, status=400)
        return J({"results": await io(yamlcheck.check_all, files, old) + bad, "limit": yamlcheck.LIMIT})

    async def yaml_report_post(req):
        b = await body(req)
        md = yamlcheck.to_md(b.get("results") or [])
        if not b.get("save"):
            return J({"text": md})
        from . import save_out
        return J({"files": await io(save_out.save, [("YAML_check", "md", save_out.encode(md))])})

    async def mop_report_post(req):
        """The report of a check as Markdown, for the clipboard or a file in Downloads."""
        b = await body(req)
        md = mopcheck.to_md([r for r in b.get("results") or [] if not r.get("error")])
        if not b.get("save"):
            return J({"text": md})
        from . import save_out
        return J({"files": await io(save_out.save, [("MOP_check", "md", save_out.encode(md))])})

    async def cheatsheet_post(req):
        """Write a user cheat sheet to Documents and, unless turned off, file it in the RAG folder (kb/Cheatsheets)."""
        b = await body(req)
        res = await io(core.create_cheatsheet, b["cheatsheet"], b.get("formats"), b.get("memory"))
        core.mop_created(res)
        return J(res)

    async def net(req):
        b = await body(req)
        tool = b.get("tool")
        if b.get("tool") in ("ping", "who_uses_port"):       # these are commands: they run in a terminal the user sees
            cmd = nettools.shown_command(b["tool"], b.get("host") or "", int(b.get("port") or 0), int(b.get("count") or 4))
            tab = await core.open_session({"protocol": "local", "name": "Network tools"})
            core.emit({"t": "ui", "action": "focus_tab", "tab": tab.id})
            r = await core.tabs.exec(tab, cmd, 60)
            return J({"result": {"command": cmd, "output": r["stdout"], "exit_code": r["exit_code"]}})
        fns = {"tcp_check": lambda: nettools.tcp_check(b["host"], int(b["port"])),
               "port_scan": lambda: nettools.port_scan(b["host"], b.get("ports") or "22,80,443,3389,6443,8080,8443"),
               "dns": lambda: nettools.dns_lookup(b["host"]),
               "find_free_port": lambda: {"free_port": nettools.find_free_port(int(b.get("port") or 10000))}}
        return J({"result": await io(fns[tool])})

    async def jwt(req):
        b = await body(req)
        return J(decode_jwt(b.get("token", "")))

    async def ai_key(req):
        b = await body(req)
        core.store.secrets.set("ai_key:" + (b.get("provider") or core.store.settings["ai"]["provider"]), b.get("api_key") or None)
        return J(core.store.public_settings()["ai"])

    async def ai_custom(req):
        """Add / edit / delete a custom AI API. Keys go to the vault; the window gets names and masked headers only."""
        b = await body(req)
        act = b.get("action", "save")
        if act == "delete":
            core.store.delete_custom_api(str(b.get("id", "")))
            res = {"ok": True}
        else:
            try:
                api = core.store.save_custom_api(b.get("api") or {}, b.get("api_key"), b.get("sso_client_secret"))
            except ValueError as e:
                return J({"error": str(e)}, status=400)
            res = {"ok": True, "id": "custom:" + api["id"]}
            if b.get("use"):
                core.store.update_settings({"ai": {"provider": "custom:" + api["id"], "model": api.get("model") or "auto"}})
        pub = core.store.public_settings()
        core.emit({"t": "settings", "settings": pub})
        return J({**res, "ai": pub["ai"]})

    async def ai_sso(req):
        """Browser sign-in (OAuth/OIDC) for a custom API: start | status | signout. Tokens never reach the window."""
        from .ai import sso
        from .config import custom_api
        b = await body(req)
        cid = str(b.get("id", "")).removeprefix("custom:")
        c = custom_api(core.store.settings["ai"], "custom:" + cid)
        if c is None:
            return J({"error": "Save the custom API first."}, status=400)
        act = b.get("action", "status")
        if act == "signout":
            sso.forget(core.store, cid)
        elif act == "start":
            if c.get("key_source") != "sso":
                return J({"error": "This API does not use browser sign-in."}, status=400)
            proxy = None if c["local"] else core.store.settings["ai"].get("proxy") or None

            async def run():
                try:
                    await sso.sign_in(core.store, c, proxy=proxy)
                    core.emit({"t": "toast", "level": "ok", "msg": f"{c['name']}: signed in"})
                except Exception as e:                         # shown in the window via status
                    core.emit({"t": "toast", "level": "error", "msg": f"{c['name']}: {e}"})
            sso._signins[cid] = {"state": "running", "message": "Opening the browser…"}
            core.loop.create_task(run())
            for _ in range(50):                                # until the URL is known or it failed early
                if sso._signins.get(cid, {}).get("url") or sso._signins.get(cid, {}).get("state") != "running":
                    break
                await asyncio.sleep(0.1)
        st = sso.status(core.store, c)
        live = sso._signins.get(cid, {})
        return J({**st, "url": live.get("url", "") if live.get("state") == "running" else ""})

    async def ai_discover(req):
        """Find model servers on this PC (or one host the user names): Ollama, LM Studio, llama.cpp, vLLM, Jan, ..."""
        b = await body(req)
        return J({"found": await discover_local_ai(str(b.get("host") or "127.0.0.1"), b.get("ports"))})

    async def ai_models(req):
        try:
            return J({"models": await core.agent.client(await body(req)).list_models()})
        except Exception as e:
            return J({"error": str(e), "models": []})

    async def ai_test(req):
        t0 = time.time()
        try:
            from .ai.llm import LLMError, model_gone
            client = core.agent.client(await body(req))
            if client.model == "auto":
                client.model = await core.agent.choose_model(client, "auto")
            messages = [{"role": "user", "content": "Reply with exactly: DVSynq OK"}]
            try:
                r = await client.chat(messages)
            except LLMError as e:
                if not model_gone(str(e)) or client.provider in ("azure", "custom", "custom-anthropic"):
                    raise
                client.model = await core.agent.choose_model(client, "retired model")
                r = await client.chat(messages)
            return J({"ok": True, "model": client.model, "reply": r.get("content", "")[:200], "reasoning": bool(r.get("reasoning")),
                      "seconds": round(time.time() - t0, 2)})
        except Exception as e:
            return J({"ok": False, "error": str(e)})

    async def launch(req):
        b = await body(req)
        return J({"launched": await io(core.launch_external, b["target"], b.get("session"))})

    async def logs_get(req):
        d = core.store.root / "logs"
        name = req.match_info.get("name")
        if not name:
            files = sorted(d.glob("*.log"), key=lambda p: p.stat().st_mtime, reverse=True)
            return J([{"name": p.name, "size": p.stat().st_size, "modified": p.stat().st_mtime} for p in files])
        p = d / Path(name).name
        return web.FileResponse(p, headers={"Content-Type": "text/plain; charset=utf-8",
                                            "Content-Disposition": f'{"inline" if req.query.get("inline") else "attachment"}; filename="{p.name}"'})

    # ---- attachments
    async def att_post(req):
        metas = []
        if req.content_type.startswith("multipart/"):
            reader = await req.multipart()
            while True:
                part = await reader.next()
                if part is None:
                    break
                if part.name in ("file", "files"):
                    data = await part.read(decode=False)
                    metas.append(await io(lambda d=data, n=part.filename: core.attachments.add(n or "pasted.png", bytes(d))))
        else:
            b = await body(req)
            if b.get("text") is not None:
                metas.append(await io(lambda: core.attachments.add(b.get("name") or "note.txt", str(b["text"]).encode("utf-8"), b.get("source", "paste"))))
            elif b.get("tab"):
                t = core.tabs.get(b["tab"])
                txt = "\n".join(t.tail_lines(int(b.get("lines", 0) or 0)))
                name = re.sub(r"[^A-Za-z0-9._-]+", "_", t.title) + time.strftime("_terminal_%H%M%S.txt")
                metas.append(await io(lambda: core.attachments.add(name, txt.encode("utf-8"), "terminal")))
        return J([dict(m, summary=core.attachments.summary_line(m)) for m in metas])

    async def att_get(req):
        aid = req.match_info.get("id")
        if not aid:
            return J(core.attachments.list())
        m = core.attachments.get(aid)
        if req.query.get("text"):
            return J(core.attachments.read(aid, int(req.query.get("start", 1)), int(req.query.get("lines", 400)), req.query.get("grep", "")))
        disp = "inline" if req.query.get("inline") else "attachment"
        return web.FileResponse(core.attachments.path(aid), headers={"Content-Type": m["mime"], "Content-Disposition": f'{disp}; filename="{m["name"]}"'})

    async def att_delete(req):
        core.attachments.delete(req.match_info["id"])
        return J({"ok": True})

    # ---- conversations
    async def conv_get(req):
        if req.query.get("export"):
            fmt = req.query["export"]
            data = core.agent.export(fmt)
            ext = {"md": "md", "txt": "txt", "json": "json"}.get(fmt, "md")
            return web.Response(text=data, content_type="application/json" if ext == "json" else "text/plain", headers={
                "Content-Disposition": f"attachment; filename=dvsynq_chat_{time.strftime('%Y%m%d_%H%M%S')}.{ext}"})
        return J({"current": core.agent.conv_id, "items": core.agent.list_conversations()})

    async def agent_new():
        await core.agent.halt()
        core.agent.reset()

    async def agent_state(req):
        """The conversation as it stands, for a window that has just opened or lost its connection."""
        return J(core.agent.snapshot())

    async def agent_doc(req):
        """An approval card, all commands, or the whole chat: as text to copy, or saved in the Downloads folder of this PC."""
        b = await body(req)
        what, fmt = b.get("what", "chat"), b.get("format", "md")
        if what not in ("chat", "commands", "approval") or fmt not in ("md", "txt", "json"):
            return J({"error": "what: chat | commands | approval, format: md | txt | json"}, status=400)
        try:
            text = core.agent.approval_doc(str(b.get("id", "")), str(b.get("command") or "")) if what == "approval" else core.agent.export(fmt, what)
        except ValueError as e:
            return J({"error": str(e)}, status=400)
        if not b.get("save"):
            return J({"text": text})
        name = {"chat": "chat", "commands": "commands", "approval": "command"}[what]
        data = text.replace("\n", "\r\n").encode("utf-8-sig") if fmt == "txt" else text.encode("utf-8")
        return await to_downloads([(name, fmt, data)])

    async def to_downloads(files, to=None, text=""):
        """[(name, extension, bytes)] -> new files in Downloads, or where the user chose. Nothing is overwritten without asking."""
        from . import save_out
        try:
            paths = await io(lambda: save_out.save(files, to, text))
        except save_out.Exists as e:
            return J({"exists": str(e)})
        except ValueError as e:
            return J({"error": str(e)}, status=400)
        except OSError as e:
            return J({"error": f"Could not write the file: {e}"}, status=500)
        return J({"path": paths[0], "paths": paths, "downloads": (to or {}).get("mode", "downloads") == "downloads"})

    async def terminals_export(req):
        """Output of terminals (sent by the window, which has the whole scrollback): a file each, one file, or the end of a log file."""
        from . import save_out
        b = await body(req)
        items, to = [i for i in b.get("items") or [] if isinstance(i, dict)], b.get("to") or {}
        try:
            sep = bool(b.get("separate")) and to.get("mode") != "append"
            files = save_out.terminals(items, b.get("format", "log"), sep, bool(b.get("heading", True)))
        except ValueError as e:
            return J({"error": str(e)}, status=400)
        return await to_downloads(files, to, save_out.terminal_text(items) if to.get("mode") == "append" else "")

    async def pick_path(req):
        """The Windows file dialog (only the desktop window has one; in a browser the user types the path)."""
        b = await body(req)
        cb = getattr(core, "on_pick", None)
        if not cb or b.get("kind") not in ("save", "open", "folder"):
            return J({"error": "Type the full path here. The file dialog is available in the DVSynq desktop window.", "typed": True})
        try:
            return J({"path": await io(lambda: cb(b["kind"], str(b.get("name") or "")))})
        except Exception as e:
            return J({"error": f"The file dialog did not open ({e}). Type the full path instead.", "typed": True})

    async def agent_export(req):
        """This chat, chosen chats or all chats, with the chosen sections."""
        b = await body(req)
        ids = "all" if b.get("ids") == "all" else [str(x) for x in b.get("ids") or ["current"]]
        try:
            ext, data = await io(lambda: core.agent.export_chats(ids, b.get("parts") or [], b.get("format", "html"), bool(b.get("bundle")), str(b.get("uid") or "")))
        except ValueError as e:
            return J({"error": str(e)}, status=400)
        if not b.get("save"):
            return J({"text": data.decode("utf-8-sig") if ext != "zip" else ""})
        to = b.get("to") or {}
        text = ""
        if to.get("mode") == "append":                     # a log file takes plain text only
            text = (await io(lambda: core.agent.export_chats(ids, b["parts"], "log", False, str(b.get("uid") or ""))))[1].decode("utf-8-sig")
        return await to_downloads([("commands" if "messages" not in b["parts"] else "all_chats" if ids == "all" else "chats" if len(ids) > 1 else "chat", ext, data)], to, text)

    async def screenshot_window(req):
        from . import winshot
        try:
            return web.Response(body=await io(winshot.capture), content_type="image/png")
        except Exception as e:
            return J({"error": str(e), "fallback": True}, status=409)

    async def screenshots_post(req):
        """Pictures made in the window: save them in Downloads (PNG each, or one PDF), or put one on the clipboard."""
        import io as _io

        from PIL import Image
        shots, action = [], ""
        async for part in await req.multipart():
            if part.name == "action":
                action = (await part.text()).strip()
            elif part.name == "shot":
                data = bytes(await part.read())
                try:
                    im = Image.open(_io.BytesIO(data))
                    im.verify()
                except Exception:
                    return J({"error": "this is not a picture"}, status=400)
                if im.format != "PNG" or len(shots) >= 100:
                    return J({"error": "up to 100 PNG pictures"}, status=400)
                shots.append((part.filename or "screenshot", data))
        if not shots or action not in ("png", "pdf", "copy"):
            return J({"error": "action png | pdf | copy, with at least one picture"}, status=400)
        if action == "copy":
            from . import clipboard
            try:
                await io(lambda: clipboard.write_image(shots[0][1]))
                return J({"ok": True})
            except Exception as e:
                return J({"error": str(e), "fallback": True})
        if action == "png":
            return await to_downloads([("screen_" + n.rsplit(".png", 1)[0], "png", d) for n, d in shots])

        def pdf():
            pages = [Image.open(_io.BytesIO(d)).convert("RGB") for _, d in shots]
            out = _io.BytesIO()
            pages[0].save(out, "PDF", save_all=True, append_images=pages[1:], resolution=144)
            return out.getvalue()
        return await to_downloads([("screens", "pdf", await io(pdf))])

    async def conv_post(req):
        b = await body(req)
        a = b.get("action")
        if a in ("rename", "star"):
            core.agent.update_conversation(b["id"], b.get("name") if a == "rename" else None, b.get("starred") if a == "star" else None)
            return J({"ok": True})
        if a == "load":
            await core.agent.halt()
            return J(core.agent.load_conversation(b["id"]))
        if a == "delete":
            core.agent.delete_conversation(b["id"])
            return J({"ok": True})
        if a == "new":
            await agent_new()
            return J({"id": core.agent.conv_id})
        return J({"error": "action load|delete|new"})

    def account_event(provider, msg, ok=True):
        core.emit({"t": "settings", "settings": core.store.public_settings()})
        core.emit({"t": "browser_auth", "provider": provider, "ok": ok})
        core.emit({"t": "toast", "level": "ok" if ok else "error", "msg": msg})

    async def provider_browser(req):
        b = await body(req)
        provider = b.get("provider")
        action = b.get("action")
        if action in ("portal", "setup"):
            url = (authn.PORTALS if action == "portal" else authn.SETUP).get(provider)
            if not url:
                raise web.HTTPBadRequest()
        elif provider not in authn.PROVIDERS:
            raise web.HTTPBadRequest()
        elif action == "start":
            url = authn.begin(core.store, core.pending_login, provider, req.transport.get_extra_info("sockname")[1], b)
            for state, flow in core.pending_login.items():
                if flow["provider"] == provider:
                    asyncio.get_running_loop().call_later(600, core.pending_login.pop, state, None)
        elif action in ("disconnect", "switch"):
            for state, flow in list(core.pending_login.items()):
                if flow["provider"] == provider:
                    core.pending_login.pop(state)
            if action == "disconnect":
                msg = await authn.disconnect(core.store, provider)
            else:
                async with authn.locked(core.store, provider):
                    db = authn.read(core.store, provider)
                    if provider != "openai" or not db.get("accounts", {}).get(b.get("account"), {}).get("access_token"):
                        raise web.HTTPBadRequest()
                    db["active"] = b["account"]
                    authn.write(core.store, provider, db)
                msg = "ChatGPT account selected. Start a new conversation."
            account_event(provider, msg)
            return J({"ok": True})
        else:
            raise web.HTTPBadRequest()
        if not os.environ.get("DVSYNQ_NO_BROWSER"):
            await io(webbrowser.open, url)
        return J({"url": url})

    async def browser_callback(req):
        provider = req.match_info.get("provider", "openai")      # /auth/callback is OpenAI's required loopback path
        ok = False
        try:
            await authn.complete(core.store, core.pending_login, provider, req.query)
            ok = True
            msg = "Signed in. Return to DVSynq, verify the model, then save."
        except authn.LLMError as e:
            msg = str(e)
        except Exception:
            msg = "Sign-in could not be verified. Check the registration and try again."
        account_event(provider, msg, ok)
        return web.Response(text=msg, status=200 if ok else 400,
                            headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"})

    # ---- OpenRouter sign-in (OAuth PKCE, loopback callback)
    async def or_start(req):
        import base64
        import hashlib
        verifier = secrets.token_urlsafe(48)
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
        state = secrets.token_urlsafe(16)
        core.oauth[state] = {"verifier": verifier, "t": time.time()}
        # state goes in the PATH: OpenRouter replaces the callback's query string with ?code=...
        cb = f"http://127.0.0.1:{req.url.port}/oauth/openrouter/callback/{state}"
        import urllib.parse
        url = "https://openrouter.ai/auth?" + urllib.parse.urlencode({"callback_url": cb, "code_challenge": challenge,
                                                                     "code_challenge_method": "S256"})
        if (await body(req)).get("open", True):
            await io(webbrowser.open, url)               # a browser that runs in a console does not come back before it is closed
        return J({"url": url})

    async def or_callback(req):
        state = req.match_info.get("state") or req.query.get("s", "")
        st = core.oauth.pop(state, None) if state else None
        if st is None and not state:
            # older sign-ins (and providers that drop the query): use the one recent pending sign-in;
            # the PKCE verifier still binds the code to this app
            now = time.time()
            live = [k for k, v in core.oauth.items() if now - v["t"] <= 900]
            if len(live) == 1:
                st = core.oauth.pop(live[0])
        code = req.query.get("code")
        if not st or not code or time.time() - st["t"] > 900:
            return web.Response(status=400, text="DVSynq: sign-in link expired or invalid. Start again from Settings -> AI.")
        import aiohttp as _ah
        from .ai.llm import LLMError
        try:
            async with _ah.ClientSession(trust_env=True, timeout=_ah.ClientTimeout(total=20)) as session:
                async with session.post("https://openrouter.ai/api/v1/auth/keys",
                                        json={"code": code, "code_verifier": st["verifier"],
                                              "code_challenge_method": "S256"},
                                        **authn.auth_network(core.store)) as response:
                    data = await response.json(content_type=None) if response.status == 200 else None
            key = data.get("key") if isinstance(data, dict) else None
            if not isinstance(key, str) or not key.strip():
                raise ValueError("No key returned")
        except (_ah.ClientError, asyncio.TimeoutError, ValueError, LLMError):
            return web.Response(status=400, text="DVSynq: Authorization failed. Check your proxy and CA settings and retry.")
        core.store.secrets.set("ai_key:openrouter", key)
        res = core.store.update_settings({"ai": {"provider": "openrouter", "base_url": ""}})
        core.emit({"t": "settings", "settings": res})
        core.emit({"t": "browser_auth", "provider": "openrouter", "ok": True})
        core.emit({"t": "toast", "level": "ok", "msg": "Signed in with OpenRouter - key saved (DPAPI)."})
        return web.Response(content_type="text/html", text="<html><body style='font-family:Segoe UI;padding:40px'>"
                            "<h2>Signed in to OpenRouter</h2><p>You can close this tab and return to DVSynq.</p></body></html>")

    # ---- dockable window layout (replaced wholesale, never merged)
    async def ui_layout(req):
        f = core.store.root / "ui_layout.json"
        if req.method == "GET":
            try:
                return J(json.loads(f.read_text("utf-8")))
            except Exception:
                return J({})
        b = await body(req)
        if b.get("reset"):
            f.unlink(missing_ok=True)
            return J({"ok": True})
        tmp = f.with_suffix(".tmp")
        tmp.write_text(json.dumps(b), encoding="utf-8")
        tmp.replace(f)
        return J({"ok": True})

    async def box_used(req):
        """What was chosen in the box at the top, and how often: only names of entries, only on this PC."""
        from . import safefile
        f = core.store.root / "box.json"
        if req.method == "GET":
            try:
                return J({"used": json.loads(await io(lambda: f.read_text("utf-8")))})
            except (OSError, ValueError):
                return J({"used": {}})
        d = (await body(req)).get("used")
        if not isinstance(d, dict) or not all(isinstance(v, list) and len(v) == 2 and all(type(x) in (int, float) for x in v) for v in d.values()):
            raise ValueError("used: name to [how often, when]")
        keep = dict(sorted(d.items(), key=lambda kv: kv[1][1], reverse=True)[:300])
        await io(lambda: safefile.write(f, json.dumps({str(k)[:200]: v for k, v in keep.items()}, ensure_ascii=False)))
        return J({"ok": True})

    async def ws_handler(req):
        ws = web.WebSocketResponse(heartbeat=25, max_msg_size=64 * 1024 * 1024, compress=False)     # stays on this PC: nothing to gain
        await ws.prepare(req)
        core.clients.add(ws)
        box = core.outboxes[ws] = Outbox(ws)
        # replay terminal buffers, in one step: output that arrives meanwhile comes after it, once
        for tid in core.tabs.order:
            t = core.tabs.tabs[tid]
            box.put(json.dumps({"t": "replay", "tab": t.info(), "d": "".join(t.replay),
                                "at": times_of(t.replay, t.replay_at)}))
        try:
            async for msg in ws:
                if msg.type != WSMsgType.TEXT:
                    continue
                try:
                    m = json.loads(msg.data)
                except json.JSONDecodeError:
                    continue
                if m.get("t") == "ack":
                    box.ack(str(m.get("tab")), int(m.get("n") or 0))
                    core.tabs.flow(str(m.get("tab")))
                    continue
                try:
                    await handle_ws(m)
                except ValueError as exc:
                    if m.get("t") != "in":
                        raise
                    await ws.send_json({"t": "input_rejected", "msg": str(exc)})
        finally:
            core.clients.discard(ws)
            core.outboxes.pop(ws, None)
            for tid in list(core.tabs.tabs):
                core.tabs.flow(tid)
        return ws

    # ---- Kubernetes / Health / command history / brand
    async def kube_post(req):
        b = await body(req)
        tid = req.match_info["tid"]
        t, = core.tabs.resolve_route([tid], {tid: b.get("connection")})
        if b.get("action") in kubemod.WRITE_ACTIONS and not (b.get("context") or "").strip():
            raise ValueError("Choose an explicit Kubernetes context before staging a change.")
        return J(await core.kube(t, b.get("action", "pods"), b.get("namespace", ""), b.get("context", ""), b.get("pod", ""),
                                 b.get("deploy", ""), b.get("replicas"), int(b.get("tail") or 300)))

    async def multirun_post(req):
        b = await body(req)
        core.tabs.resolve_route(b.get("tabs"), b.get("connections"))
        return J(await core.multirun(b.get("tabs") or [], b.get("command", ""), float(b.get("timeout") or 120),
                                     "multirun", bool(b.get("confirmed"))))

    # ---- File transfer: local filesystem + WinSCP-style local <-> remote transfers
    async def local_list(req):
        return J(await io(xfer.list_local, req.query.get("path", "")))

    async def local_op(req):
        b = await body(req)
        return J(await io(xfer.local_op, b.get("action", ""), b.get("path", ""), b.get("new_name", "")))

    async def local_upload(req):
        """Files dropped from Windows Explorer onto the Local pane: copy them into that folder."""
        reader = await req.multipart()
        dest, n = "", 0
        while True:
            part = await reader.next()
            if part is None:
                break
            if part.name == "path":
                dest = await part.text()
                continue
            if part.name == "file":
                target = xfer.full_path(dest) / Path(part.filename).name
                if target.exists():
                    return J({"error": f"'{target.name}' already exists in {dest}", "exists": True}, status=409)
                with open(target, "wb") as fh:
                    while True:
                        chunk = await part.read_chunk(262144)
                        if not chunk:
                            break
                        fh.write(chunk)
                n += 1
        return J({"ok": True, "files": n})

    async def transfer_post(req):
        b = await body(req)
        res = await core.transfer(b.get("tab", ""), b.get("direction", ""), b.get("items") or [], b.get("dest", ""),
                                  b.get("via", "auto"), bool(b.get("overwrite")))
        return J(res)          # conflicts come back as data so the UI can ask "overwrite?"

    async def classify_post(req):
        from .ai import policy
        from .ai.policy import classify, impact
        b = await body(req)
        if isinstance(b.get("commands"), list):          # colours for many suggestions at once
            cmds = [str(x)[:20000] for x in b["commands"][:500]]
            return J({"risks": [classify(x) for x in cmds], "losses": [policy.loss(x) for x in cmds], "impacts": [" ".join(impact(x)[:2]) for x in cmds]})
        c = b.get("command", "")
        out = {"risk": classify(c), "impact": impact(c)}
        if b.get("explain"):                             # read from the command itself, without AI
            from .ai.explain import explain
            out["steps"] = explain(str(c)[:20000])
        return J(out)

    async def pulse_post(req):
        b = await body(req)
        return J(await core.pulse(bool(b.get("probe", True))))

    async def pulse_get(req):
        return J({"command": pulsemod.PROBE})

    async def history_get(req):
        q = req.query
        rows = await io(lambda: core.history.search(q.get("q", ""), q.get("source", ""), q.get("session", ""),
                                                     int(q.get("limit", 200)), q.get("unique") == "1"))
        return J({"items": rows, "stats": core.history.stats()})

    async def history_post(req):
        b = await body(req)
        if b.get("action") == "clear":
            await io(core.history.clear)
        elif b.get("action") == "add":
            core.remember(b.get("command", ""), b.get("source", "terminal"), core.tabs.get(b.get("tab", "")))
        return J(core.history.stats())

    async def brand_get(req):
        return J(brand.info(__version__))

    async def update_get(req):
        """Only when the user clicks: one question to GitHub, nothing else is sent, nothing is downloaded."""
        import aiohttp as _ah

        from . import updates
        from .ai.llm import LLMError
        try:
            return J(await updates.latest(__version__, **authn.auth_network(core.store)))
        except (_ah.ClientError, asyncio.TimeoutError, ValueError, LLMError, OSError) as e:
            return J({"mine": __version__, "page": updates.PAGE, "error": f"GitHub could not be asked: {str(e).splitlines()[0][:200] if str(e) else 'no answer in 20 seconds'}"})

    async def installation_get(req):
        from . import verify
        r = await io(lambda: verify.check(verify.here()))
        return J({**r, "said": verify.sentence(r), "ok": not r["missing"] and not r["changed"]})

    async def licences_get(req):
        from . import verify
        p = verify.here() / "_internal" / "THIRD-PARTY-NOTICES.txt"
        return web.Response(text=await io(lambda: p.read_text(encoding="utf-8")) if p.exists() else "The Windows program contains this list. Here DVSynq runs from its source: see requirements.lock.")

    OPEN_OK = (brand.LINKEDIN, "https://github.com/dheer629/", "https://openrouter.ai/")

    async def open_url(req):
        url = (await body(req)).get("url", "")
        if not any(url == p or url.startswith(p) for p in OPEN_OK):
            return J({"error": "only DVSynq's own links can be opened from here"}, status=400)
        if not os.environ.get("DVSYNQ_NO_BROWSER"):
            await io(webbrowser.open, url)
        core.emit({"t": "toast", "level": "ok", "msg": f"Opened {url}"})
        return J({"opened": url})

    async def focus(req):
        b = await body(req)
        if b.get("session"):
            tab = await core.open_session(b["session"])
            res = {"tab": tab.id if hasattr(tab, "id") else None}
        else:
            res = {}
        core.emit({"t": "ui", "action": "focus", **res})
        cb = getattr(core, "on_focus", None)
        if cb:
            try:
                cb()
            except Exception:
                pass
        # "window": a UI is attached - lets a new launch tell a live app from an orphaned one (server up, no window)
        return J({"ok": True, "window": bool(core.clients), **res})

    async def handle_ws(m: dict):
        t = m.get("t")
        if t == "in":
            if "tabs" in m:
                recipients = core.tabs.resolve_route(m["tabs"], m.get("connections"))
            else:
                # Single interactive input also carries inline login and reconnect keys.
                tab = core.tabs.tabs.get(m.get("tab"))
                if not tab or m.get("connection") != tab.connection_id:
                    raise ValueError("Terminal changed. Input cancelled.")
                recipients = [tab]
            for tab in recipients:
                core.tabs.write(tab, m.get("d", ""))
                if m.get("hist"):
                    source = m["hist"] if isinstance(m["hist"], str) else "cmdbar"
                    core.remember(m.get("d", "").rstrip("\r\n"), source, tab)
        elif t == "resize":
            tab = core.tabs.get(m.get("tab"))
            if tab:
                core.tabs.resize(tab, m.get("cols", 80), m.get("rows", 24))
        elif t == "ui_state":
            core.ui_state.update({k: v for k, v in m.items() if k != "t"})
        elif t in ("agent_ask", "agent_regenerate", "agent_queue", "approve") and not core.store.ai_on():
            core.emit({"t": "toast", "level": "warn", "msg": AI_OFF})
        elif t == "agent_ask":
            core.ui_state.update(m.get("ui") or {})
            send = {"queue": core.agent.enqueue, "now": core.agent.steer}.get(m.get("mode"), core.agent.ask)
            send(m.get("text", ""), m.get("ui") or {}, m.get("attachments") or [])
        elif t == "agent_state":
            core.agent.emit("restore", **core.agent.snapshot())
        elif t == "agent_queue":
            core.agent.queue_action(str(m.get("action", "")), str(m.get("id", "")), str(m.get("text", "")))
        elif t == "agent_regenerate":
            background(core.agent.edit(str(m.get("uid") or ""), m.get("text"), m.get("ui") or {}))
        elif t == "agent_version":
            core.agent.switch_version(str(m.get("uid", "")), int(m.get("index", -1)))
        elif t == "agent_stop":
            core.agent.stop()
        elif t == "agent_reset":
            background(agent_new())
        elif t == "approve":
            core.agent.answer_approval(m["id"], m.get("ok") is True, m.get("edited"),
                                       m.get("feedback") or "", m.get("scope") or "")

    r.add_get("/", index)
    r.add_get("/api/state", state)
    r.add_post("/api/settings", settings)
    r.add_post("/api/sessions", sessions_post)
    r.add_delete("/api/sessions/{sid}", sessions_delete)
    r.add_get("/api/ssh_algorithms", ssh_algorithms)
    r.add_post("/api/proxy_test", proxy_test)
    r.add_post("/api/folders", folders)
    r.add_post("/api/identities", identities_post)
    r.add_delete("/api/identities/{iid}", identities_delete)
    r.add_post("/api/import", do_import)
    r.add_get("/api/export", do_export)
    r.add_post("/api/export", do_export)
    r.add_get("/api/clipboard", clip)
    r.add_post("/api/clipboard", clip)
    r.add_get("/api/config/export", config_export)
    r.add_post("/api/config/export", config_export)
    r.add_post("/api/config/import", config_import)
    r.add_post("/api/insight/diagnosis", diagnosis)
    r.add_post("/api/tabs/open", tab_open)
    r.add_post("/api/tabs/reopen", tab_reopen)
    r.add_post("/api/window/fullscreen", window_fullscreen)
    r.add_post("/api/tabs/{tid}/action", tab_action)
    r.add_get("/api/tabs/{tid}/scrollback", tab_scrollback)
    r.add_get("/api/sftp/{tid}/list", sftp_list)
    r.add_get("/api/sftp/{tid}/download", sftp_download)
    r.add_post("/api/sftp/{tid}/upload", sftp_upload)
    r.add_post("/api/sftp/{tid}/op", sftp_op)
    r.add_get("/api/sftp/{tid}/read", sftp_read)
    r.add_post("/api/sftp/{tid}/write", sftp_write)
    r.add_get("/api/tunnels", tunnels_get)
    r.add_post("/api/tunnels", tunnels_post)
    r.add_delete("/api/tunnels/{id}", tunnels_delete)
    r.add_post("/api/tunnels/{id}/{action}", tunnel_action)
    r.add_post("/api/snippets", snippets_post)
    r.add_delete("/api/macros/{name}", macros_delete)
    r.add_get("/api/scripts", scripts_get)
    r.add_post("/api/scripts", scripts_post)
    r.add_post("/api/layouts", layouts_post)
    r.add_get("/api/kb/search", kb_search)
    r.add_get("/api/kb/doc", kb_doc)
    r.add_get("/api/kb/stats", kb_stats)
    r.add_get("/api/kb/docs", kb_docs)
    r.add_post("/api/kb", kb_post)
    r.add_get("/api/documents", documents_get)
    r.add_get("/api/documents/{name}", documents_get)
    r.add_delete("/api/documents/{name}", documents_delete)
    r.add_post("/api/mop", mop_post)
    r.add_get("/api/mop/check", mop_check_get)
    r.add_post("/api/mop/check", mop_check_post)
    r.add_post("/api/mop/report", mop_report_post)
    r.add_post("/api/cert", cert_post)
    r.add_post("/api/yaml/check", yaml_check_post)
    r.add_post("/api/yaml/report", yaml_report_post)
    r.add_post("/api/keys", keys_post)
    r.add_post("/api/cheatsheet", cheatsheet_post)
    r.add_post("/api/net", net)
    r.add_post("/api/jwt", jwt)
    r.add_post("/api/ai/key", ai_key)
    r.add_post("/api/ai/models", ai_models)
    r.add_post("/api/ai/custom", ai_custom)
    r.add_post("/api/ai/discover", ai_discover)
    r.add_post("/api/ai/sso", ai_sso)
    r.add_post("/api/ai/test", ai_test)
    r.add_post("/api/launch", launch)
    r.add_post("/api/attachments", att_post)
    r.add_get("/api/attachments", att_get)
    r.add_get("/api/attachments/{id}", att_get)
    r.add_delete("/api/attachments/{id}", att_delete)
    r.add_post("/api/agent/doc", agent_doc)
    r.add_post("/api/agent/export", agent_export)
    r.add_post("/api/export/terminals", terminals_export)
    r.add_post("/api/pick", pick_path)
    r.add_post("/api/screenshot/window", screenshot_window)
    r.add_post("/api/screenshots", screenshots_post)
    r.add_get("/api/agent/state", agent_state)
    r.add_get("/api/agent/conversations", conv_get)
    r.add_post("/api/agent/conversations", conv_post)
    r.add_post("/api/ai/browser", provider_browser)
    r.add_get("/oauth/{provider:openai|gemini|azure}/callback", browser_callback)
    r.add_get("/auth/callback", browser_callback)
    r.add_post("/api/ai/oauth/openrouter/start", or_start)
    r.add_get("/oauth/openrouter/callback", or_callback)
    r.add_get("/oauth/openrouter/callback/{state}", or_callback)
    r.add_get("/api/ui_layout", ui_layout)
    r.add_post("/api/ui_layout", ui_layout)
    r.add_get("/api/box", box_used)
    r.add_post("/api/box", box_used)
    r.add_get("/api/logs", logs_get)
    r.add_get("/api/logs/{name}", logs_get)
    r.add_post("/api/kube/{tid}", kube_post)
    r.add_get("/api/pulse", pulse_get)
    r.add_post("/api/pulse", pulse_post)
    r.add_post("/api/multirun", multirun_post)
    r.add_post("/api/classify", classify_post)
    r.add_get("/api/local/list", local_list)
    r.add_post("/api/local/op", local_op)
    r.add_post("/api/local/upload", local_upload)
    r.add_post("/api/transfer", transfer_post)
    r.add_get("/api/history", history_get)
    r.add_post("/api/history", history_post)
    r.add_get("/api/brand", brand_get)
    r.add_get("/api/update", update_get)
    r.add_get("/api/installation", installation_get)
    r.add_get("/api/licences", licences_get)
    r.add_post("/api/open_url", open_url)
    r.add_post("/api/focus", focus)
    r.add_get("/ws", ws_handler)
    r.add_static("/static/", STATIC)
    app.on_startup.append(core.startup)
    app.on_shutdown.append(core.shutdown)
    return app
