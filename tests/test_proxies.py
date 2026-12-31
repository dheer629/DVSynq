"""SSH through every kind of proxy, each with a small real proxy that follows the published protocol."""
import base64
import socket
import sys
import threading

import pytest

from dvsynq.config import Store
from dvsynq.testing import TestSSHServer
from dvsynq.transports import SSHTransport, TransportError, proxy_socket

USER, PW = "jörg", "pä€ss"


class Proxy:
    """SOCKS5 (RFC 1928, 1929), SOCKS4 and 4a, HTTP CONNECT, and a Telnet proxy that takes "connect HOST PORT"."""

    def __init__(self, kind, auth=False, refuse=False):
        self.kind, self.auth, self.refuse, self.asked = kind, auth, refuse, []
        self.srv = socket.create_server(("127.0.0.1", 0))
        self.port = self.srv.getsockname()[1]
        threading.Thread(target=self.run, daemon=True).start()

    def run(self):
        while True:
            try:
                c, _ = self.srv.accept()
            except OSError:
                return
            threading.Thread(target=self.one, args=(c,), daemon=True).start()

    def one(self, c):
        f = c.makefile("rb", 0)
        try:
            out = getattr(self, self.kind)(c, f)
        except (AssertionError, IndexError, OSError):              # the other side hung up on purpose
            out = None
        if out:
            pump_sockets(c, out)
        else:
            c.close()

    def dial(self, host, port):
        self.asked.append((host, port))
        return None if self.refuse else socket.create_connection(("127.0.0.1", port), 5)      # every name is this PC

    def socks5(self, c, f):
        assert f.read(1) == b"\x05"
        methods = f.read(f.read(1)[0])
        if self.auth:
            if 2 not in methods:
                c.sendall(b"\x05\xff")
                return None
            c.sendall(b"\x05\x02")
            assert f.read(1) == b"\x01"
            u, p = f.read(f.read(1)[0]).decode(), f.read(f.read(1)[0]).decode()
            good = (u, p) == (USER, PW)
            c.sendall(b"\x01" + (b"\x00" if good else b"\x01"))
            if not good:
                return None
        else:
            c.sendall(b"\x05\x00")
        assert f.read(3) == b"\x05\x01\x00" and f.read(1) == b"\x03"
        host = f.read(f.read(1)[0]).decode()
        out = self.dial(host, int.from_bytes(f.read(2), "big"))
        c.sendall(b"\x05\x05\x00\x01" + b"\0" * 6 if not out else b"\x05\x00\x00\x03\x04abcd\x00\x00")
        return out

    def socks4(self, c, f):
        assert f.read(2) == b"\x04\x01"
        port, ip, name = int.from_bytes(f.read(2), "big"), f.read(4), b""
        while f.read(1) != b"\0":
            pass
        if ip[:3] == b"\0\0\0":
            while (x := f.read(1)) != b"\0":
                name += x
        out = self.dial(name.decode() or socket.inet_ntoa(ip), port)
        c.sendall(b"\x00" + (b"\x5a" if out else b"\x5b") + b"\0" * 6)
        return out

    def http(self, c, f):
        lines = []
        while (x := f.readline()) not in (b"\r\n", b""):
            lines.append(x.decode().strip())
        if self.auth and f"Proxy-Authorization: Basic {base64.b64encode(f'{USER}:{PW}'.encode()).decode()}" not in lines:
            c.sendall(b"HTTP/1.1 407 Proxy Authentication Required\r\n\r\n")
            return None
        verb, to, _ = lines[0].split()
        assert verb == "CONNECT"
        out = self.dial(to.rsplit(":", 1)[0], int(to.rsplit(":", 1)[1]))
        first = out.recv(5) if out else b""                         # the first bytes of the server come in one piece with the answer
        c.sendall(b"HTTP/1.1 200 Connection established\r\nX: y\r\n\r\n" + first if out else b"HTTP/1.1 502 Bad Gateway\r\n\r\n")
        return out

    def telnet(self, c, f):
        verb, host, port = f.readline().decode().split()
        return self.dial(host, int(port))


def pump_sockets(a, b):
    def way(x, y):
        try:
            while (d := x.recv(65536)):
                y.sendall(d)
        except OSError:
            pass
        for s in (x, y):
            try:
                s.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
    threading.Thread(target=way, args=(a, b), daemon=True).start()
    way(b, a)


@pytest.fixture(scope="module")
def ssh():
    s = TestSSHServer()
    yield s
    s.close()


def connect(ssh, tmp_path, proxy, host="shop.example.net"):
    got, ended = bytearray(), []
    st = Store(tmp_path)
    t = SSHTransport({"host": host, "port": ssh.port, "username": "tester", "auth": "password", "proxy": proxy}, st, got.extend, ended.append, "secret")
    t.connect()
    t.start_reader()
    for _ in range(100):
        if b"login ok" in got:
            break
        threading.Event().wait(0.05)
    t.close()
    return b"login ok" in got


@pytest.mark.parametrize("kind", ["socks5", "socks4", "http", "telnet"])
def test_ssh_through_a_proxy(kind, ssh, tmp_path):
    p = Proxy(kind)
    assert connect(ssh, tmp_path, {"type": kind, "host": "127.0.0.1", "port": p.port})
    assert p.asked == [("shop.example.net", ssh.port)]          # the proxy resolves the name, not this PC


@pytest.mark.parametrize("kind", ["socks5", "http"])
def test_user_and_password_with_umlauts(kind, ssh, tmp_path):
    p = Proxy(kind, auth=True)
    assert connect(ssh, tmp_path, {"type": kind, "host": "127.0.0.1", "port": p.port, "username": USER, "password": PW})
    with pytest.raises(TransportError, match="rejected the user name|407"):
        proxy_socket({"type": kind, "host": "127.0.0.1", "port": p.port, "username": USER, "password": "wrong"}, "x.example.net", 22)
    with pytest.raises(TransportError, match="does not support|407"):
        proxy_socket({"type": kind, "host": "127.0.0.1", "port": p.port}, "x.example.net", 22)
    with pytest.raises(TransportError, match="255"):
        proxy_socket({"type": "socks5", "host": "127.0.0.1", "port": Proxy("socks5", auth=True).port, "username": "ä" * 200, "password": "x"}, "x.example.net", 22)


@pytest.mark.parametrize("kind, says", [("socks5", "connection refused"), ("socks4", "refused the connection"), ("http", "502")])
def test_the_reason_of_the_proxy_is_shown(kind, says, ssh):
    p = Proxy(kind, refuse=True)
    with pytest.raises(TransportError, match=says):
        proxy_socket({"type": kind, "host": "127.0.0.1", "port": p.port}, "x.example.net", 22)


def test_socks4_with_an_address(ssh):
    p = Proxy("socks4")
    proxy_socket({"type": "socks4", "host": "127.0.0.1", "port": p.port}, "192.0.2.5", ssh.port).close()
    assert p.asked == [("192.0.2.5", ssh.port)]


RELAY = """import socket, sys, threading
s = socket.create_connection(("127.0.0.1", int(sys.argv[2])))
def up():
    while (d := sys.stdin.buffer.raw.read(65536)): s.sendall(d)
threading.Thread(target=up, daemon=True).start()
while (d := s.recv(65536)):
    sys.stdout.buffer.write(d); sys.stdout.buffer.flush()
"""


def test_local_proxy_command(ssh, tmp_path):
    d = tmp_path / "a folder"
    d.mkdir()
    (d / "relay.py").write_text(RELAY)
    cmd = f'"{sys.executable}" "{d / "relay.py"}" %host %port'
    assert connect(ssh, tmp_path, {"type": "cmd", "command": cmd})
    with pytest.raises(TransportError, match="ended with code 3: no such gateway"):
        proxy_socket({"type": "cmd", "command": f'"{sys.executable}" -c "import sys; sys.stderr.write(\'no such gateway\'); sys.exit(3)"'}, "h", 22)
    with pytest.raises(TransportError, match="did not start"):
        proxy_socket({"type": "cmd", "command": "no-such-program-here %host"}, "h", 22)
    with pytest.raises(TransportError, match="empty"):
        proxy_socket({"type": "cmd"}, "h", 22)


def test_our_own_socks_port(ssh, tmp_path):
    """A dynamic tunnel (D) of DVSynq speaks SOCKS5, 4 and 4a, with names, IPv4 and IPv6."""
    import asyncio

    from tests.test_all import add_test_session, make_core

    async def go():
        core, _ = await make_core(Store(tmp_path))
        free = socket.create_server(("127.0.0.1", 0))
        port = free.getsockname()[1]
        free.close()
        add_test_session(core.store, ssh, tunnels=[{"type": "D", "listen_host": "127.0.0.1", "listen_port": port}])
        tab = await core.open_session("lab")
        for _ in range(100):
            if tab.status == "connected" and tab.tunnels:
                break
            await asyncio.sleep(0.05)

        def ask():
            out = []
            for typ, host in (("socks5", "localhost"), ("socks4", "localhost"), ("socks4", "127.0.0.1"), ("socks5", "127.0.0.1")):
                s = proxy_socket({"type": typ, "host": "127.0.0.1", "port": port}, host, ssh.port)
                s.settimeout(5)
                out.append(s.recv(20))
                s.close()
            if socket.has_ipv6:
                s6 = None
                try:
                    s6 = socket.create_server(("::1", 0), family=socket.AF_INET6)
                except OSError:
                    pass
                if s6:
                    c = socket.create_connection(("127.0.0.1", port), 5)
                    c.sendall(b"\x05\x01\x00")
                    assert c.recv(2) == b"\x05\x00"
                    c.sendall(b"\x05\x01\x00\x04" + socket.inet_pton(socket.AF_INET6, "::1") + s6.getsockname()[1].to_bytes(2, "big"))
                    out.append(b"SSH-" if c.recv(10)[1] == 0 else b"no IPv6")
                    c.close()
            c = socket.create_connection(("127.0.0.1", port), 5)
            c.sendall(b"\x05\x01\x00")
            c.recv(2)
            c.sendall(b"\x05\x02\x00\x01" + b"\x7f\0\0\1" + b"\0\x16")           # BIND: not offered
            assert c.recv(10)[1] == 7 and c.recv(1) == b""                         # the reason arrives, then a proper end instead of a reset
            c.close()
            c = socket.create_connection(("127.0.0.1", port), 5)
            c.sendall(b"\x05\x01\x00")
            c.recv(2)
            c.sendall(b"\x05\x01\x00\x01" + b"\x7f\0\0\1" + b"\0\1" + b"early" * 2000)       # nobody listens there, and the program did not wait for the answer
            assert c.recv(10)[1] not in (0, 7) and c.recv(1) == b""
            c.close()
            return out
        got = await asyncio.get_running_loop().run_in_executor(None, ask)
        assert all(x.startswith(b"SSH-") for x in got) and len(got) >= 4, got
        await core.shutdown()
    asyncio.run(go())


