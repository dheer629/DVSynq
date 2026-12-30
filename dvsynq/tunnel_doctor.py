"""Tunnel Doctor - deterministic root-cause analysis and guided fixes for SSH port
forwarding (L / R / D). Used by the UI ("Diagnose" button) and by the AI agent.

diagnose(spec) -> {
  status: ok|problems, summary, checks:[{name, ok, detail}],
  root_causes:[str], recommended:{listen_port,...},
  fixes:[{id, title, why, impact:[...], kind: spec_change|remote_command|local_command, patch|command, needs_sudo}]
}
Fixes are never applied by diagnose(); apply_fix() runs one after the user approved it.
"""
from __future__ import annotations

import fnmatch
import re
import socket
import time

from . import nettools
from .ai.policy import impact
from .config import IS_WINDOWS

WELL_KNOWN = {22: "SSH", 80: "HTTP", 443: "HTTPS", 3389: "RDP", 5900: "VNC", 6443: "kube-apiserver",
              2379: "etcd", 10250: "kubelet", 5432: "PostgreSQL", 3306: "MySQL", 6379: "Redis",
              9090: "Prometheus", 9093: "Alertmanager", 3000: "Grafana", 8080: "HTTP-alt", 8443: "HTTPS-alt",
              5601: "Kibana", 9200: "Elasticsearch", 8000: "HTTP-dev", 27017: "MongoDB", 1521: "Oracle",
              8089: "Splunk mgmt", 8088: "Splunk HEC", 9443: "webhook/HTTPS-alt", 30000: "NodePort range"}


_FREE_PORT = "for p in $(seq 20000 20200); do (ss -ltn 2>/dev/null || netstat -ltn) | grep -qE \":$p\\b\" || { echo $p; break; }; done"
_LISTENERS = "(ss -ltnH 2>/dev/null || netstat -ltn | tail -n +3) | awk '{print $4}' | sed 's/.*://' | sort -n | uniq | head -40"


def _resolve_cmd(host: str) -> str:
    return f"getent hosts {re.sub(r'[^A-Za-z0-9._:-]', '', host)} || echo NO_DNS"


def server_commands(spec: dict) -> list[str]:
    """Every read-only command the diagnosis may need on the SSH server, so that they can be shown and run in one go."""
    t = (spec.get("type") or "L").upper()[0]
    out = [nettools.REMOTE_SSHD_PROBE]
    if t == "R" and spec.get("listen_port"):
        out += [nettools.remote_listen_cmd(spec["listen_port"]), _FREE_PORT]
    elif t == "L" and spec.get("dest_host") and spec.get("dest_port"):
        dh, dp = spec["dest_host"], spec["dest_port"]
        out += [nettools.remote_reach_cmd(dh, dp), _resolve_cmd(dh), nettools.remote_listen_cmd(dp), _LISTENERS]
    return out


def server_script(spec: dict) -> str:
    return "; ".join(f"echo '== {i}'; {{ {c}; }}" for i, c in enumerate(server_commands(spec), 1))


class TabServer:
    """The SSH server as seen from an open tab: answers come from the output of server_script(), which ran in that tab."""

    def __init__(self, spec: dict, output: str, client):
        parts = re.split(r"(?m)^== (\d+)[ \t]*\r?$", output)
        got = {int(parts[i]): parts[i + 1].strip() for i in range(1, len(parts) - 1, 2)}
        self.answers = {c: got.get(i, "") for i, c in enumerate(server_commands(spec), 1)}
        self._client = client

    def get_transport(self):
        return self._client.get_transport()


def _exec(client, cmd: str) -> tuple[int | None, str]:
    """The answer to one of server_commands(). Nothing runs here: only what was approved and shown has an answer."""
    out = client.answers.get(cmd)
    return (None, "not checked") if out is None else (0, out)


def probe_forwarding(client, t: str, dh: str, dp: int) -> dict:
    """Ask the real server: open a direct-tcpip channel (-L/-D) or a remote listener (-R).
    Returns {"allowed": bool|None, "dest_ok": bool|None, "detail": str} - ground truth regardless of config files."""
    import paramiko
    tr = client.get_transport()
    if t == "R":
        try:
            from .tunnels import remote_listen, remote_unlisten
            port = remote_listen(tr, "127.0.0.1", 0, lambda chan: chan.close())
            remote_unlisten(tr, "127.0.0.1", port)
            return {"allowed": True, "dest_ok": None, "detail": f"server accepted a test remote listener (port {port})"}
        except Exception as e:
            return {"allowed": False, "dest_ok": None, "detail": f"server refused remote forwarding: {e}"}
    target = (dh or "127.0.0.1", int(dp or 22))
    try:
        ch = tr.open_channel("direct-tcpip", target, ("127.0.0.1", 0), timeout=10)
        ch.close()
        return {"allowed": True, "dest_ok": True, "detail": f"test channel to {target[0]}:{target[1]} opened"}
    except paramiko.ChannelException as e:
        if e.code == 1:
            return {"allowed": False, "dest_ok": None, "detail": "server answered 'administratively prohibited' (AllowTcpForwarding / PermitOpen)"}
        return {"allowed": True, "dest_ok": False, "detail": f"forwarding allowed, but the server could not connect to {target[0]}:{target[1]} ({e.text})"}
    except Exception as e:
        return {"allowed": None, "dest_ok": None, "detail": f"probe inconclusive: {e}"}


def _permitted(rule: str, host: str, port: int) -> bool:
    """PermitOpen host:port ..., PermitListen [host:]port ..., with * for any."""
    for x in rule.lower().replace("[", "").replace("]", "").split():
        h, _, p = x.rpartition(":")
        if x == "any" or p in ("*", str(port)) and (not h or not host or fnmatch.fnmatch(host.lower(), h) or {h, host.lower()} <= {"localhost", "127.0.0.1", "::1"}):
            return True
    return False


def _check(checks, name, ok, detail):
    checks.append({"name": name, "ok": ok, "detail": detail})
    return ok


def diagnose(spec: dict, store, client=None, running_tunnel=None) -> dict:
    """client: the server as TabServer. None: only this PC is checked, nothing signs in."""
    t = (spec.get("type") or "L").upper()[0]
    lh = spec.get("listen_host") or ("127.0.0.1" if t != "R" else "")
    lp = int(spec.get("listen_port") or 0)
    dh = spec.get("dest_host") or ""
    dp = int(spec.get("dest_port") or 0)
    checks: list[dict] = []
    causes: list[str] = []
    fixes: list[dict] = []
    rec: dict = {}

    # 1. spec validation ---------------------------------------------------------
    if lp == 0:
        _check(checks, "listen port valid", True, f"{lh or '*'}:0 = a free port is picked when the tunnel starts")
    elif not (0 < lp < 65536):
        _check(checks, "listen port valid", False, f"listen_port={lp}")
        causes.append("Listen port is missing or out of range.")
        free = nettools.find_free_port(10000)
        rec["listen_port"] = lp = free                          # the other checks go on with this one
        fixes.append(_spec_fix("set-listen-port", f"Use free local port {free}", {"listen_port": free},
                               "A valid free port is required for the tunnel listener."))
    else:
        _check(checks, "listen port valid", True, f"{lh or '*'}:{lp}")
    if t in ("L", "R") and (not dh or not (0 < dp < 65536)):
        _check(checks, "destination valid", False, f"dest={dh}:{dp}")
        causes.append("Destination host/port missing - for -L/-R both are required (for SOCKS use type D).")
    elif t in ("L", "R"):
        svc = WELL_KNOWN.get(dp, "")
        _check(checks, "destination valid", True, f"{dh}:{dp}" + (f" ({svc})" if svc else ""))

    # 2. SSH server reachability + auth -------------------------------------------
    sess = store.find_session(spec.get("session", "")) if spec.get("session") else None
    if client is None:
        if not sess:
            _check(checks, "ssh session", False, f"session '{spec.get('session')}' not found")
            causes.append("The tunnel is not bound to an existing saved SSH session.")
            return _result(checks, causes, fixes, rec)
        if not sess.get("jump_session"):
            r = nettools.tcp_check(sess["host"], sess["port"], 5)
            if not _check(checks, "ssh port reachable", r["open"],
                          f"{sess['host']}:{sess['port']} " + (f"{r['ms']} ms {r.get('banner', '')}" if r["open"] else r.get("error", ""))):
                d = nettools.dns_lookup(sess["host"])
                if d.get("error"):
                    causes.append(f"DNS cannot resolve '{sess['host']}' ({d['error']}). Use the IP or fix DNS/hosts file.")
                else:
                    causes.append(f"SSH server {sess['host']}:{sess['port']} not reachable from this PC "
                                  f"({r.get('error')}). Check VPN, corporate firewall, or configure a jump host.")
                return _result(checks, causes, fixes, rec)
        _check(checks, "SSH server side", False, f"not checked: '{sess['name']}' is not open in a tab")
        res = _result(checks, causes, fixes, rec)
        return dict(res, server_unchecked=True,
                    summary=causes[0] if causes else f"Checked on this PC only. Open '{sess['name']}' to check the server side.")
    _check(checks, "ssh login", True, "using the open tab's SSH connection")

    # 3. server-side forwarding policy --------------------------------------
    _, cfg = _exec(client, nettools.REMOTE_SSHD_PROBE)
    low = cfg.lower()
    atf = re.search(r"allowtcpforwarding\s+(\w+)", low)
    gwp = re.search(r"gatewayports\s+(\w+)", low)
    permitopen = re.search(r"permitopen\s+(.+)", low)
    permitlisten = re.search(r"permitlisten\s+(.+)", low)
    atf_v = atf.group(1) if atf else "yes(default)"
    need = "local" if t in ("L", "D") else "remote"
    allowed = atf_v.startswith("yes") or atf_v == "all" or atf_v == need
    probe = probe_forwarding(client, t, dh if t == "L" else "", dp if t == "L" else 0)
    cfg_known = bool(atf) and "not readable" not in low
    if probe["allowed"] is not None:
        allowed = probe["allowed"]
        if not allowed and not cfg_known:
            atf_v = "no (detected by live probe - sshd config not readable as this user)"
    _check(checks, "sshd AllowTcpForwarding", allowed, f"AllowTcpForwarding={atf_v}; live probe: {probe['detail']}")
    if not allowed:
        causes.append(f"sshd on the server has AllowTcpForwarding={atf_v}; {need} forwarding is blocked by the server.")
        fixes.append(_remote_fix(
            "enable-tcp-forwarding", "Enable AllowTcpForwarding on the SSH server",
            "sudo cp -a /etc/ssh/sshd_config /etc/ssh/sshd_config.bak." + time.strftime("%Y%m%d-%H%M%S") + " && "
            "(grep -qiE '^\\s*AllowTcpForwarding' /etc/ssh/sshd_config && "
            "sudo sed -i -E 's/^\\s*AllowTcpForwarding.*/AllowTcpForwarding yes/I' /etc/ssh/sshd_config || "
            "echo 'AllowTcpForwarding yes' | sudo tee -a /etc/ssh/sshd_config >/dev/null) && "
            "sudo sshd -t && sudo systemctl reload sshd",
            "Server policy blocks port forwarding. Only do this if your security policy allows it - on "
            "hardened/telco hosts ask the platform owner instead."))
    if permitopen and t in ("L", "D") and not re.match(r"any\b", permitopen.group(1)):
        ok = t == "L" and _permitted(permitopen.group(1), dh, dp)
        _check(checks, "sshd PermitOpen", ok, f"PermitOpen {permitopen.group(1)}")
        if not ok:
            causes.append(f"sshd PermitOpen restricts destinations to: {permitopen.group(1)}. "
                          + (f"Pick one of those destinations or ask the admin to add {dh}:{dp}." if t == "L" else "The SOCKS port reaches only these."))
    if permitlisten and t == "R" and not re.match(r"any\b", permitlisten.group(1)):
        if not _check(checks, "sshd PermitListen", _permitted(permitlisten.group(1), lh, lp), f"PermitListen {permitlisten.group(1)}"):
            causes.append(f"sshd PermitListen allows only these remote ports: {permitlisten.group(1)}. Pick one of them or ask the admin to add {lp}.")

    # 4. per-type checks ------------------------------------------------------
    if t in ("L", "D"):
        mine = running_tunnel is not None and running_tunnel.running
        free = mine or nettools.local_port_free(lp, lh or "127.0.0.1")
        owners = [] if free else nettools.who_uses_port(lp)
        _check(checks, "local port free", free,
               "held by this tunnel" if mine else (f"{lh}:{lp} free" if free else "in use by " + ", ".join(
                   f"{o.get('process') or '?'}" + (f" (PID {o['pid']})" if o.get("pid") else "") for o in owners)))
        if not free:
            alt = nettools.find_free_port(lp + 1 if lp < 65000 else 10000)
            rec["listen_port"] = alt
            who = ", ".join(f"{o.get('process') or '?'}" + (f" (PID {o['pid']})" if o.get("pid") else "") for o in owners) or "another process"
            causes.append(f"Local port {lp} is already in use by {who}.")
            fixes.append(_spec_fix("use-free-local-port", f"Move the tunnel to free local port {alt}",
                                   {"listen_port": alt}, f"Port {lp} is taken; {alt} is free on this PC. "
                                   f"Update any client/kubeconfig/browser URL to use {alt}."))
            pid = next((o.get("pid") for o in owners if o.get("pid")), None)
            if pid:
                kill = f"taskkill /PID {pid} /F" if IS_WINDOWS else f"kill {pid}"
                fixes.append({"id": "kill-port-owner", "title": f"Stop process {who} holding port {lp}",
                              "why": "Frees the original port; only if that process is not needed.",
                              "impact": impact(kill), "kind": "local_command", "command": kill})
        if lp < 1024 and not IS_WINDOWS:
            causes.append(f"Port {lp} is privileged (<1024) and needs root on Linux/macOS.")
        if lh in ("0.0.0.0", "", "*"):
            _check(checks, "bind address", True, "listening on all interfaces - other machines can use this tunnel")
            if IS_WINDOWS:
                cmd = (f'netsh advfirewall firewall add rule name="DVSynq tunnel {lp}" dir=in action=allow '
                       f'protocol=TCP localport={lp}')
                fixes.append({"id": "windows-firewall", "title": f"Allow inbound TCP {lp} in Windows Firewall",
                              "why": "Needed only if other machines must reach this tunnel (requires admin).",
                              "impact": impact(cmd), "kind": "local_command", "command": cmd, "optional": True})
        if t == "L" and probe.get("dest_ok") is True:
            _check(checks, "destination reachable from SSH server", True, f"{dh}:{dp} -> open (live SSH channel)")
        elif t == "L" and allowed:
            _dest_from_server(client, dh, dp, checks, causes, fixes, rec, spec)
    else:  # R
        code, out = _exec(client, nettools.remote_listen_cmd(lp))
        mine = running_tunnel is not None and running_tunnel.running
        busy = "NOT_LISTENING" not in out and code is not None and not mine
        _check(checks, "remote listen port free", not busy, "held by this tunnel" if mine else out[:300] if busy else f"{lp} free on server" if code is not None else "not checked")
        if busy:
            code2, freep = _exec(client, _FREE_PORT)
            if freep.strip().isdigit():
                rec["listen_port"] = int(freep.strip())
                causes.append(f"Remote port {lp} already in use on the SSH server.")
                fixes.append(_spec_fix("use-free-remote-port", f"Use free remote port {freep.strip()}",
                                       {"listen_port": int(freep.strip())}, "The current remote port is taken."))
        if lh not in ("", "127.0.0.1", "localhost") and not (gwp and gwp.group(1) in ("yes", "clientspecified")):
            _check(checks, "GatewayPorts", False, f"GatewayPorts={gwp.group(1) if gwp else 'no(default)'}")
            causes.append("Remote bind to a non-loopback address needs 'GatewayPorts clientspecified' on the server; "
                          "otherwise sshd silently binds 127.0.0.1 only.")
            fixes.append(_remote_fix(
                "gatewayports", "Set GatewayPorts clientspecified on the server",
                "sudo cp -a /etc/ssh/sshd_config /etc/ssh/sshd_config.bak." + time.strftime("%Y%m%d-%H%M%S") + " && "
                "(grep -qiE '^\\s*GatewayPorts' /etc/ssh/sshd_config && "
                "sudo sed -i -E 's/^\\s*GatewayPorts.*/GatewayPorts clientspecified/I' /etc/ssh/sshd_config || "
                "echo 'GatewayPorts clientspecified' | sudo tee -a /etc/ssh/sshd_config >/dev/null) && "
                "sudo sshd -t && sudo systemctl reload sshd",
                "Lets remote forwards listen on external interfaces."))
            fixes.append(_spec_fix("bind-loopback", "Bind the remote end to 127.0.0.1 instead",
                                   {"listen_host": "127.0.0.1"}, "No server change needed; only usable from the server itself."))
        if lp < 1024:
            causes.append(f"Remote port {lp} < 1024 requires logging in as root on the server.")
            rec.setdefault("listen_port", 10000 + lp)
        r = nettools.tcp_check(dh, dp, 3)
        if not _check(checks, "destination reachable from this PC", r["open"], f"{dh}:{dp} " + (f"{r['ms']} ms" if r["open"] else r.get("error", ""))):
            causes.append(f"Nothing answers on {dh}:{dp} on this PC - start the local service or correct dest_port.")

    # 5. live end-to-end test ----------------------------------------------------
    if running_tunnel is not None and running_tunnel.running and t in ("L", "D"):
        _live_test(running_tunnel, checks, causes, sess or {})
    return _result(checks, causes, fixes, rec)


def _dest_from_server(client, dh, dp, checks, causes, fixes, rec, spec):
    _, out = _exec(client, nettools.remote_reach_cmd(dh, dp))
    ok = "REACH_OK" in out
    _check(checks, "destination reachable from SSH server", ok, f"{dh}:{dp} -> {'open' if ok else 'unreachable'}")
    if ok:
        return
    _, res = _exec(client, _resolve_cmd(dh))
    if "NO_DNS" in res and not re.fullmatch(r"[\d.:]+", dh):
        causes.append(f"The SSH server cannot resolve '{dh}'. Use an IP or a name resolvable ON THE SERVER "
                      f"(tunnel destinations are resolved remotely, not on your PC).")
        return
    _, listen = _exec(client, nettools.remote_listen_cmd(dp))
    if "NOT_LISTENING" not in listen and dh not in ("localhost", "127.0.0.1"):
        m = re.search(r"(127\.0\.0\.1|\[::1\]):%d\b" % dp, listen)
        if m:
            causes.append(f"Port {dp} listens only on {m.group(1)} on the server - use dest_host=127.0.0.1.")
            fixes.append(_spec_fix("dest-loopback", "Change destination to 127.0.0.1", {"dest_host": "127.0.0.1"},
                                   "The service is bound to loopback on the SSH server."))
            return
    if dh in ("localhost", "127.0.0.1") and "NOT_LISTENING" in listen:
        # suggest real listeners
        _, lst = _exec(client, _LISTENERS)
        ports = [p for p in lst.split() if p.isdigit()]
        near = [p for p in ports if WELL_KNOWN.get(int(p))]
        causes.append(f"Nothing listens on port {dp} on the SSH server. Listening ports there: {', '.join(ports[:25]) or 'none'}"
                      + (f" (well-known: {', '.join(f'{p}={WELL_KNOWN[int(p)]}' for p in near)})" if near else ""))
        rec["server_listening_ports"] = ports[:40]
        return
    causes.append(f"{dh}:{dp} is not reachable from the SSH server (firewall/security group/NetworkPolicy, service down, "
                  f"or wrong port). Test from the server with: nc -zv {dh} {dp}")


def _live_test(tn, checks, causes, sess):
    host = "127.0.0.1" if tn.listen_host in ("0.0.0.0", "", "*") else tn.listen_host
    if tn.type == "L":
        r = nettools.tcp_check(host, tn.listen_port, 4)
        _check(checks, "end-to-end connect", r["open"], f"{host}:{tn.listen_port} {r.get('banner') or ''} {r.get('error', '')}")
        if not r["open"]:
            causes.append("Tunnel listener does not accept connections - restart the tunnel.")
        return
    try:
        s = socket.create_connection((host, tn.listen_port), timeout=4)
        s.sendall(b"\x05\x01\x00")
        s.recv(2)
        target = sess.get("host") or "127.0.0.1"
        tb = target.encode()
        s.sendall(b"\x05\x01\x00\x03" + bytes([len(tb)]) + tb + int(sess.get("port") or 22).to_bytes(2, "big"))
        rep = s.recv(10)
        s.close()
        ok = len(rep) >= 2 and rep[1] == 0
        _check(checks, "SOCKS5 end-to-end", ok, f"CONNECT {target} via SOCKS -> {'ok' if ok else rep[:2]!r}")
    except Exception as e:
        _check(checks, "SOCKS5 end-to-end", False, str(e))
        causes.append("SOCKS proxy did not complete a CONNECT - restart the tunnel.")


def _spec_fix(fid, title, patch, why):
    return {"id": fid, "title": title, "why": why, "impact": ["Restarts this tunnel (open connections through it drop)."],
            "kind": "spec_change", "patch": patch}


def _remote_fix(fid, title, cmd, why):
    return {"id": fid, "title": title, "why": why, "impact": impact(cmd), "kind": "remote_command",
            "command": cmd, "needs_sudo": "sudo" in cmd}


def _result(checks, causes, fixes, rec):
    ok = all(c["ok"] for c in checks) and not causes
    return {"status": "ok" if ok else "problems",
            "summary": "Tunnel path looks healthy." if ok else causes[0] if causes else "Some checks failed.",
            "checks": checks, "root_causes": causes, "recommended": rec, "fixes": fixes,
            "checked_at": time.strftime("%Y-%m-%d %H:%M:%S")}


def apply_fix(fix: dict, spec: dict, store, tunnel_mgr=None, client=None) -> dict:
    kind = fix.get("kind")
    if kind == "spec_change":
        new = dict(spec)
        new.update(fix.get("patch") or {})
        res = {"applied": fix["id"], "new_spec": new}
        if tunnel_mgr and new.get("id") and any(t["id"] == new["id"] for t in store.tunnels):
            tunnel_mgr.upsert(new)
            try:
                res["tunnel"] = tunnel_mgr.start(new["id"])
            except Exception as e:
                res["restart_error"] = str(e)
        return res
    if kind in ("local_command", "remote_command"):
        raise ValueError("a command fix runs in a visible terminal (App), not here")
    raise ValueError(f"unknown fix kind {kind}")
