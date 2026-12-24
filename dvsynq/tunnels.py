"""SSH port forwarding (MobaSSHTunnel style): local (-L), remote (-R), dynamic SOCKS5 (-D).

A Tunnel either rides on an existing tab's SSH client or opens its own
connection (standalone tunnel manager entry)."""
from __future__ import annotations

import socket
import socketserver
import struct
import threading
import uuid

from .transports import pump


class _Server(socketserver.ThreadingTCPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address, handler, **k):
        if ":" in (address[0] or ""):                      # ::1 and other IPv6 addresses
            address, self.address_family = (address[0].strip("[]"), address[1]), socket.AF_INET6
        super().__init__(address, handler, **k)


class Tunnel:
    def __init__(self, spec: dict, client=None, owner: str = "", store=None):
        self.spec = dict(spec)
        self.id = spec.get("id") or uuid.uuid4().hex[:8]
        self.type = (spec.get("type") or "L").upper()[0]
        self.listen_host = spec.get("listen_host") or ("127.0.0.1" if self.type != "R" else "")
        self.listen_port = int(spec.get("listen_port") or 0)
        self.dest_host = spec.get("dest_host") or "127.0.0.1"
        self.dest_port = int(spec.get("dest_port") or 0)
        self.client = client
        self.own_client = client is None
        self.owner = owner
        self.store = store
        self.server: _Server | None = None
        self.on_event = None          # callback(msg) - the owning tab prints forwarding errors, like PuTTY's event log
        self._reported = set()
        self.running = False
        self.error = ""
        self.connections = 0

    def info(self) -> dict:
        return {"id": self.id, "type": self.type, "listen_host": self.listen_host, "listen_port": self.listen_port,
                "dest_host": self.dest_host, "dest_port": self.dest_port, "running": self.running,
                "error": self.error, "connections": self.connections, "owner": self.owner,
                "session": self.spec.get("session", ""), "name": self.spec.get("name", "")}

    def describe(self) -> str:
        if self.type == "D":
            return f"-D {self.listen_host}:{self.listen_port} (SOCKS5)"
        return f"-{self.type} {self.listen_host}:{self.listen_port} -> {self.dest_host}:{self.dest_port}"

    # ------------------------------------------------------------------
    def start(self) -> None:
        try:
            if self.client is None:
                from .transports import open_ssh_client
                sess = self.store.find_session(self.spec.get("session", ""))
                if not sess:
                    raise RuntimeError(f"session '{self.spec.get('session')}' not found")
                self.client = open_ssh_client(sess, self.store, None)
            tr = self.client.get_transport()
            if self.type == "R":
                tr.request_port_forward(self.listen_host, self.listen_port, handler=self._remote_handler)
            else:
                tun = self

                class H(socketserver.BaseRequestHandler):
                    def handle(self):  # noqa: N802
                        tun._handle_local(self.request)
                self.server = _Server((self.listen_host, self.listen_port), H)
                self.listen_port = self.server.server_address[1]
                threading.Thread(target=self.server.serve_forever, daemon=True).start()
            self.running = True
            self.error = ""
            if self.type == "L" and self.spec.get("probe", not self.owner):  # standalone tunnels: verify with the server now
                # (tunnels that belong to a session start like PuTTY's: no extra checks)
                from .tunnel_doctor import probe_forwarding
                pr = probe_forwarding(self.client, "L", self.dest_host, self.dest_port)
                if pr["allowed"] is False:
                    self.stop()
                    raise RuntimeError("SSH server refuses port forwarding (AllowTcpForwarding / PermitOpen) - run Diagnose")
                if pr["dest_ok"] is False:
                    self.error = f"warning: {pr['detail']}"
        except Exception as e:
            self.error = str(e)
            self.running = False
            raise

    def stop(self) -> None:
        self.running = False
        try:
            if self.server:
                self.server.shutdown()
                self.server.server_close()
            elif self.type == "R" and self.client:
                self.client.get_transport().cancel_port_forward(self.listen_host, self.listen_port)
        except Exception:
            pass
        if self.own_client and self.client:
            try:
                self.client.close()
            except Exception:
                pass
            self.client = None

    # ------------------------------------------------------------------
    def _open(self, host: str, port: int, peer):
        return self.client.get_transport().open_channel("direct-tcpip", (host, port), peer)

    def _handle_local(self, sock: socket.socket) -> None:
        self.connections += 1
        peer = sock.getpeername()
        try:
            if self.type == "D":
                host, port = _socks5_handshake(sock)
                try:
                    chan = self._open(host, port, peer)
                except Exception:
                    sock.sendall(b"\x05\x05\x00\x01" + b"\x00" * 6)
                    raise
                sock.sendall(b"\x05\x00\x00\x01" + b"\x00" * 6)
            else:
                chan = self._open(self.dest_host, self.dest_port, peer)
        except Exception as e:
            sock.close()
            msg = str(e) or e.__class__.__name__
            code = getattr(e, "code", None)
            if code == 1 or "prohibited" in msg.lower() or "administratively" in msg.lower():
                msg = "the SSH server refuses port forwarding (AllowTcpForwarding / PermitOpen)"
            elif code == 2 or "connect failed" in msg.lower():
                msg = f"the SSH server could not reach {self.dest_host}:{self.dest_port} (host down, port closed or firewalled)"
            elif code == 4:
                msg = "the SSH server is out of resources for new forwarded connections"
            self.error = msg
            if self.on_event and msg not in self._reported:          # report each distinct problem once
                self._reported.add(msg)
                try:
                    self.on_event(f"forward {self.type} {self.listen_host}:{self.listen_port} -> {self.dest_host}:{self.dest_port}: {msg}")
                except Exception:
                    pass
            return
        done = threading.Event()
        _pump_blocking(chan, sock, done)

    def _remote_handler(self, chan, _origin, _server) -> None:
        self.connections += 1
        try:
            sock = socket.create_connection((self.dest_host, self.dest_port), timeout=10)
            sock.settimeout(None)
        except Exception:
            chan.close()
            return
        pump(chan, sock)


def _pump_blocking(chan, sock, done) -> None:
    pump(chan, sock)
    # keep handler thread alive until both directions finish
    while not chan.closed:
        done.wait(0.5)


def _recv_exact(sock: socket.socket, n: int) -> bytes:
    buf = b""
    while len(buf) < n:
        d = sock.recv(n - len(buf))
        if not d:
            raise ConnectionError("socks client closed")
        buf += d
    return buf


def _socks5_handshake(sock: socket.socket) -> tuple[str, int]:
    ver, nmeth = _recv_exact(sock, 2)
    if ver == 4:  # SOCKS4/4a
        rest = _recv_exact(sock, 6)
        port = struct.unpack(">H", rest[:2])[0]
        ip = socket.inet_ntoa(rest[2:6])
        while _recv_exact(sock, 1) != b"\x00":
            pass
        host = ip
        if ip.startswith("0.0.0."):
            name = b""
            while (c := _recv_exact(sock, 1)) != b"\x00":
                name += c
            host = name.decode()
        sock.sendall(b"\x00\x5a" + b"\x00" * 6)
        return host, port
    if ver != 5:
        raise ConnectionError("not SOCKS")
    _recv_exact(sock, nmeth)
    sock.sendall(b"\x05\x00")
    ver, cmd, _, atyp = _recv_exact(sock, 4)
    if cmd != 1:
        sock.sendall(b"\x05\x07\x00\x01" + b"\x00" * 6)
        raise ConnectionError("only CONNECT supported")
    if atyp == 1:
        host = socket.inet_ntoa(_recv_exact(sock, 4))
    elif atyp == 3:
        host = _recv_exact(sock, _recv_exact(sock, 1)[0]).decode()
    elif atyp == 4:
        host = socket.inet_ntop(socket.AF_INET6, _recv_exact(sock, 16))
    else:
        raise ConnectionError("bad atyp")
    port = struct.unpack(">H", _recv_exact(sock, 2))[0]
    return host, port


class TunnelManager:
    """Standalone tunnels persisted in tunnels.json (autostart supported)."""

    def __init__(self, store):
        self.store = store
        self.active: dict[str, Tunnel] = {}

    def list(self) -> list[dict]:
        out = []
        for spec in self.store.tunnels:
            t = self.active.get(spec["id"])
            d = dict(spec)
            d.update(t.info() if t else {"running": False, "error": "", "connections": 0})
            out.append(d)
        return out

    def upsert(self, spec: dict) -> dict:
        spec = dict(spec)
        spec.setdefault("id", uuid.uuid4().hex[:8])
        self.store.tunnels = [t for t in self.store.tunnels if t["id"] != spec["id"]] + [spec]
        self.store.save_tunnels()
        return spec

    def delete(self, tid: str) -> None:
        self.stop(tid)
        self.store.tunnels = [t for t in self.store.tunnels if t["id"] != tid]
        self.store.save_tunnels()

    def start(self, tid: str) -> dict:
        spec = next((t for t in self.store.tunnels if t["id"] == tid), None)
        if not spec:
            raise KeyError(tid)
        self.stop(tid)
        t = Tunnel(spec, store=self.store)
        self.active[tid] = t
        t.start()
        if not int(spec.get("listen_port") or 0) and t.listen_port:  # "0 = pick free port" -> persist the real one
            spec["listen_port"] = t.listen_port
            self.store.save_tunnels()
        return t.info()

    def stop(self, tid: str) -> None:
        t = self.active.pop(tid, None)
        if t:
            t.stop()

    def autostart(self) -> None:
        for spec in self.store.tunnels:
            if spec.get("autostart"):
                try:
                    self.start(spec["id"])
                except Exception:
                    pass

    def stop_all(self) -> None:
        for tid in list(self.active):
            self.stop(tid)
