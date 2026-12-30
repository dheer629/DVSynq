"""Network tools (MobaXterm-style) + tunnel diagnostics used by UI and AI agent."""
from __future__ import annotations

import concurrent.futures as cf
import re
import socket
import subprocess
import time

from .config import IS_WINDOWS


def tcp_check(host: str, port: int, timeout: float = 3) -> dict:
    t0 = time.time()
    try:
        with socket.create_connection((host, int(port)), timeout=timeout) as s:
            s.settimeout(0.6)
            banner = b""
            try:
                banner = s.recv(200)
            except Exception:
                pass
        return {"host": host, "port": int(port), "open": True, "ms": round((time.time() - t0) * 1000, 1),
                "banner": banner.decode("utf-8", "replace").strip()[:200]}
    except Exception as e:
        return {"host": host, "port": int(port), "open": False, "error": str(e), "ms": round((time.time() - t0) * 1000, 1)}


def port_scan(host: str, ports: str = "22,23,80,443,3389,5900,6443,8080,8443,9090", timeout: float = 1.0) -> list[dict]:
    plist: list[int] = []
    for part in str(ports).split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-", 1)
            plist += list(range(int(a), int(b) + 1))
        elif part:
            plist.append(int(part))
    plist = plist[:2048]
    with cf.ThreadPoolExecutor(64) as ex:
        res = list(ex.map(lambda p: tcp_check(host, p, timeout), plist))
    return [r for r in res if r["open"]] + [{"closed_count": sum(1 for r in res if not r["open"])}]


def shown_command(tool: str, host: str = "", port: int = 0, count: int = 4) -> str:
    """The literal command behind "Ping" and "Which process uses this port", to run in a visible local terminal."""
    if tool == "ping":
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,252}", host or ""):
            raise ValueError("Enter a host name or IP address.")
        return f"ping {'-n' if IS_WINDOWS else '-c'} {max(1, min(int(count), 20))} {host}"
    if not 0 < int(port) < 65536:
        raise ValueError("Enter a port from 1 to 65535.")
    if IS_WINDOWS:
        return f"netstat -ano -p TCP | findstr :{int(port)}"
    return f"ss -ltnp | grep ':{int(port)} '"


def dns_lookup(name: str) -> dict:
    try:
        infos = socket.getaddrinfo(name, None)
        return {"name": name, "addresses": sorted({i[4][0] for i in infos})}
    except Exception as e:
        return {"name": name, "error": str(e)}


def local_port_free(port: int, host: str = "127.0.0.1") -> bool:
    s = socket.socket(socket.AF_INET6 if ":" in host else socket.AF_INET, socket.SOCK_STREAM)
    try:
        if not IS_WINDOWS:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((host, int(port)))
        return True
    except OSError:
        return False
    finally:
        s.close()


def find_free_port(start: int = 10000, end: int = 60000, host: str = "127.0.0.1") -> int:
    for p in range(int(start), int(end)):
        if local_port_free(p, host):
            return p
    s = socket.socket()
    s.bind((host, 0))
    p = s.getsockname()[1]
    s.close()
    return p


_EXCL = None


def excluded_port_ranges() -> list[tuple[int, int]]:
    """TCP port ranges Windows reserves (Hyper-V, WSL, Docker, winnat) - binding inside them fails with WinError 10013."""
    global _EXCL
    if _EXCL is not None:
        return _EXCL
    _EXCL = []
    if IS_WINDOWS:
        try:
            out = subprocess.run(["netsh", "int", "ipv4", "show", "excludedportrange", "protocol=tcp"], stdin=subprocess.DEVNULL, capture_output=True,
                                 timeout=10, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout.decode("utf-8", "replace")
            _EXCL = [(int(a), int(b)) for a, b in re.findall(r"^\s*(\d+)\s+(\d+)", out, re.M)]
        except Exception:
            pass
    return _EXCL


def listeners() -> dict[int, dict]:
    """All listening TCP ports -> {pid, process}, from ONE netstat + tasklist call (Windows) or psutil."""
    res: dict[int, dict] = {}
    try:
        if IS_WINDOWS:
            nw = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            out = subprocess.run(["netstat", "-ano", "-p", "TCP"], stdin=subprocess.DEVNULL, capture_output=True, timeout=15, creationflags=nw).stdout.decode("utf-8", "replace")
            names = {}
            try:
                tl = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], stdin=subprocess.DEVNULL, capture_output=True, timeout=15, creationflags=nw).stdout.decode("utf-8", "replace")
                for row in tl.splitlines():
                    f = [x.strip('"') for x in row.split('","')]
                    if len(f) > 1:
                        names[f[1]] = f[0].strip('"')
            except Exception:
                pass
            for line in out.splitlines():
                p = line.split()
                if len(p) >= 5 and p[3].upper() == "LISTENING":
                    try:
                        port = int(p[1].rsplit(":", 1)[-1])
                    except ValueError:
                        continue
                    res.setdefault(port, {"pid": p[4], "process": names.get(p[4], ""), "local": p[1]})
        else:
            import psutil
            for c in psutil.net_connections("tcp"):
                if c.status == "LISTEN" and c.laddr:
                    try:
                        name = psutil.Process(c.pid).name() if c.pid else ""
                    except Exception:
                        name = ""
                    res.setdefault(c.laddr.port, {"pid": str(c.pid or ""), "process": name, "local": f"{c.laddr.ip}:{c.laddr.port}"})
    except Exception:
        pass
    return res


def explain_bind_failure(port: int, err: str, owners: dict | None = None) -> str:
    """Plain reason why a local port could not be opened (in use by X / reserved by Windows / needs admin)."""
    port = int(port)
    owners = listeners() if owners is None else owners
    o = owners.get(port)
    if o:
        who = o.get("process") or "another program"
        return f"port {port} is already in use by {who}" + (f" (pid {o['pid']})" if o.get("pid") else "")
    for a, b in excluded_port_ranges():
        if a <= port <= b:
            return f"port {port} is reserved by Windows (excluded range {a}-{b}, Hyper-V/WSL/Docker) - use another local port"
    if "10013" in err or "permission" in err.lower() or "forbidden" in err.lower():
        return f"port {port} is blocked (used by another program or a Windows/antivirus policy)"
    if "10048" in err or "in use" in err.lower():
        return f"port {port} is already in use"
    return err


def who_uses_port(port: int) -> list[dict]:
    """Which local process listens on a TCP port (netstat on Windows, ss/lsof elsewhere)."""
    port = int(port)
    res = []
    try:
        if IS_WINDOWS:
            out = subprocess.run(["netstat", "-ano", "-p", "TCP"], stdin=subprocess.DEVNULL, capture_output=True, timeout=15,
                                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout.decode("utf-8", "replace")
            for line in out.splitlines():
                parts = line.split()
                if len(parts) >= 5 and parts[3].upper() == "LISTENING" and parts[1].rsplit(":", 1)[-1] == str(port):
                    pid = parts[4]
                    name = ""
                    try:
                        t = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"], stdin=subprocess.DEVNULL, capture_output=True,
                                           timeout=10, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                        name = t.stdout.decode("utf-8", "replace").split(",")[0].strip('"')
                    except Exception:
                        pass
                    res.append({"local": parts[1], "pid": pid, "process": name})
        else:
            import shutil
            if shutil.which("ss"):
                out = subprocess.run(["ss", "-ltnpH", f"sport = :{port}"], stdin=subprocess.DEVNULL, capture_output=True, timeout=10).stdout.decode()
                for line in out.splitlines():
                    m = re.search(r'users:\(\("([^"]+)",pid=(\d+)', line)
                    res.append({"local": line.split()[3] if len(line.split()) > 3 else line,
                                "pid": m.group(2) if m else "", "process": m.group(1) if m else ""})
            elif shutil.which("lsof"):
                out = subprocess.run(["lsof", "-nP", f"-iTCP:{port}", "-sTCP:LISTEN"], stdin=subprocess.DEVNULL, capture_output=True, timeout=10).stdout.decode()
                for line in out.splitlines()[1:]:
                    f = line.split()
                    res.append({"local": f[8] if len(f) > 8 else "", "pid": f[1], "process": f[0]})
            else:
                try:
                    import psutil  # optional
                    for c in psutil.net_connections("tcp"):
                        if c.status == "LISTEN" and c.laddr and c.laddr.port == port:
                            name = psutil.Process(c.pid).name() if c.pid else ""
                            res.append({"local": f"{c.laddr.ip}:{port}", "pid": str(c.pid or ""), "process": name})
                except Exception:
                    pass
    except Exception:
        pass
    if not res and not local_port_free(port):
        res.append({"local": f":{port}", "pid": "", "process": "unknown process (run as admin to see owner)"})
    return res


REMOTE_SSHD_PROBE = (
    "(sshd -T 2>/dev/null || sudo -n sshd -T 2>/dev/null) | "
    "grep -Ei '^(allowtcpforwarding|gatewayports|permitopen|permitlisten|allowstreamlocalforwarding|x11forwarding) ' "
    "|| grep -Ei '^[[:space:]]*(AllowTcpForwarding|GatewayPorts|PermitOpen|PermitListen|X11Forwarding)' "
    "/etc/ssh/sshd_config /etc/ssh/sshd_config.d/*.conf 2>/dev/null || echo 'sshd config not readable (defaults: AllowTcpForwarding yes, GatewayPorts no)'"
)


def remote_reach_cmd(host: str, port: int) -> str:
    h = re.sub(r"[^A-Za-z0-9._:-]", "", host)
    p = int(port)
    return (f"(command -v nc >/dev/null && nc -z -w3 {h} {p} && echo REACH_OK) || "
            f"(timeout 3 bash -c '</dev/tcp/{h}/{p}' 2>/dev/null && echo REACH_OK) || echo REACH_FAIL")


def remote_listen_cmd(port: int) -> str:
    p = int(port)
    return f"(ss -ltnp 2>/dev/null || netstat -ltnp 2>/dev/null) | grep -E ':{p}\\b' || echo NOT_LISTENING"
