"""Several remote (R) tunnels on one connection, and the tunnel doctor with answers as real servers give them."""
import asyncio
import socket
import threading
import time

import pytest

from dvsynq import tunnel_doctor as doc
from dvsynq.config import Store
from dvsynq.testing import TestSSHServer
from dvsynq.tunnels import Tunnel
from tests.test_all import add_test_session, make_core


def service(name: bytes):
    s = socket.create_server(("127.0.0.1", 0))

    def run():
        while True:
            try:
                c, _ = s.accept()
            except OSError:
                return
            c.sendall(name)
            c.close()
    threading.Thread(target=run, daemon=True).start()
    return s


def free_port():
    s = socket.create_server(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def ask(port, wait=5.0):
    try:
        with socket.create_connection(("127.0.0.1", port), wait) as c:
            c.settimeout(wait)
            return c.recv(100)
    except OSError as e:
        return repr(e).encode()


def test_each_remote_port_reaches_its_own_service(tmp_path):
    ssh, db, web = TestSSHServer(), service(b"database"), service(b"website")

    async def go():
        core, _ = await make_core(Store(tmp_path))
        a, b, dead = free_port(), free_port(), free_port()

        def r(p, to):
            return {"type": "R", "listen_host": "127.0.0.1", "listen_port": p, "dest_host": "127.0.0.1", "dest_port": to}
        add_test_session(core.store, ssh, tunnels=[r(a, db.getsockname()[1]), r(b, web.getsockname()[1])])
        tab = await core.open_session("lab")
        for _ in range(100):
            if len(tab.tunnels) == 2:
                break
            await asyncio.sleep(0.05)
        io = asyncio.get_running_loop().run_in_executor
        assert await io(None, ask, a) == b"database" and await io(None, ask, b) == b"website"
        # the doctor tries a remote port of its own on the same connection
        client = tab.transport.client
        assert (await io(None, doc.probe_forwarding, client, "R", "", 0))["allowed"]
        assert await io(None, ask, a) == b"database" and await io(None, ask, b) == b"website"
        # any free port of the server
        any_ = Tunnel(r(0, db.getsockname()[1]), client)
        await io(None, any_.start)
        assert any_.listen_port > 0 and await io(None, ask, any_.listen_port) == b"database"
        # a destination that does not answer must not stop the terminal: 192.0.2.1 is an address without a computer
        slow = Tunnel({**r(dead, 9), "dest_host": "192.0.2.1"}, client)
        await io(None, slow.start)
        c = socket.create_connection(("127.0.0.1", dead), 5)
        t0 = time.time()
        got = await core.tabs.exec(tab, "echo still-alive", 9)
        assert "still-alive" in got["stdout"] and time.time() - t0 < 3
        c.close()
        # stopping one leaves the others
        await io(None, any_.stop)
        await io(None, tab.tunnels[1].stop)
        assert await io(None, ask, a) == b"database"
        await core.shutdown()
    asyncio.run(go())
    ssh.close()


# ------------------------------------------------------------------ doctor
class Server:
    """The open connection, as far as the doctor uses it."""

    def __init__(self, allowed=True, dest=True):
        self.allowed, self.dest = allowed, dest

    def get_transport(self):
        return self

    def open_channel(self, *a, **k):
        import paramiko
        if not self.allowed:
            raise paramiko.ChannelException(1, "Administratively prohibited")
        if not self.dest:
            raise paramiko.ChannelException(2, "Connect failed")
        return self

    def close(self):
        pass


def diagnose(tmp_path, monkeypatch, spec, answers, server=None, running=None):
    monkeypatch.setattr(doc, "probe_forwarding", doc.probe_forwarding if spec["type"] != "R" else lambda *a: {"allowed": (server or Server()).allowed, "dest_ok": None, "detail": "x"})
    text = "\n".join(f"== {i}\n{a}" for i, a in enumerate(answers, 1))
    return doc.diagnose(spec, Store(tmp_path), doc.TabServer(spec, text, server or Server()), running)


def names(r):
    return {c["name"]: c["ok"] for c in r["checks"]}


L = {"type": "L", "dest_host": "db.example.net", "dest_port": 5432}
R = {"type": "R", "listen_host": "127.0.0.1"}


def test_doctor_local(tmp_path, monkeypatch):
    p = free_port()
    ok = diagnose(tmp_path, monkeypatch, {**L, "listen_port": p}, ["allowtcpforwarding yes"])
    assert ok["status"] == "ok", ok
    busy = socket.create_server(("127.0.0.1", 0))
    r = diagnose(tmp_path, monkeypatch, {**L, "listen_port": busy.getsockname()[1]}, ["allowtcpforwarding yes"])
    assert "already in use" in r["summary"] and {f["id"] for f in r["fixes"]} >= {"use-free-local-port"} and r["recommended"]["listen_port"] != busy.getsockname()[1]
    r = diagnose(tmp_path, monkeypatch, {**L, "listen_port": 70000}, ["allowtcpforwarding yes"])
    assert "out of range" in r["summary"] and 0 < r["fixes"][0]["patch"]["listen_port"] < 65536
    r = diagnose(tmp_path, monkeypatch, {"type": "L", "listen_port": p}, ["allowtcpforwarding yes"])
    assert "Destination host/port missing" in r["summary"]
    r = diagnose(tmp_path, monkeypatch, {**L, "listen_port": p}, ["allowtcpforwarding no"], Server(allowed=False))
    f = next(f for f in r["fixes"] if f["id"] == "enable-tcp-forwarding")
    assert "AllowTcpForwarding=no" in r["summary"] and f["kind"] == "remote_command" and f["needs_sudo"] and "sshd -t" in f["command"]


@pytest.mark.parametrize("permit, fine", [("permitopen db.example.net:5432", True), ("permitopen db.example.net:*", True), ("permitopen *:5432", True), ("permitopen any", True),
                                          ("permitopen web.example.net:80", False), ("permitopen db.example.net:54321", False), ("permitopen none", False)])
def test_doctor_permitopen(tmp_path, monkeypatch, permit, fine):
    r = diagnose(tmp_path, monkeypatch, {**L, "listen_port": free_port()}, ["allowtcpforwarding yes\n" + permit])
    assert (r["status"] == "ok") == fine and any("PermitOpen" in c for c in r["root_causes"]) != fine, r


@pytest.mark.parametrize("answers, says, fix", [
    (["REACH_FAIL", "NO_DNS", "NOT_LISTENING", ""], "cannot resolve", None),
    (["REACH_FAIL", "10.1.1.5 db.example.net", "LISTEN 0 128 127.0.0.1:5432 0.0.0.0:*", ""], "listens only on 127.0.0.1", "dest-loopback"),
    (["REACH_FAIL", "10.1.1.5 db.example.net", "NOT_LISTENING", ""], "not reachable from the SSH server", None),
])
def test_doctor_destination(tmp_path, monkeypatch, answers, says, fix):
    r = diagnose(tmp_path, monkeypatch, {**L, "listen_port": free_port()}, ["allowtcpforwarding yes", *answers], Server(dest=False))
    assert says in r["summary"] and (not fix or fix in [f["id"] for f in r["fixes"]]), r


def test_doctor_nothing_listens_on_the_server(tmp_path, monkeypatch):
    r = diagnose(tmp_path, monkeypatch, {"type": "L", "listen_port": free_port(), "dest_host": "localhost", "dest_port": 5433}, ["", "REACH_FAIL", "127.0.0.1 localhost", "NOT_LISTENING", "22\n5432\n9100"], Server(dest=False))
    assert "Nothing listens on port 5433" in r["summary"] and "5432=PostgreSQL" in r["summary"] and r["recommended"]["server_listening_ports"] == ["22", "5432", "9100"]


def test_doctor_remote(tmp_path, monkeypatch):
    s = service(b"x")
    spec = {**R, "listen_port": 9001, "dest_host": "127.0.0.1", "dest_port": s.getsockname()[1]}
    assert diagnose(tmp_path, monkeypatch, spec, ["allowtcpforwarding yes", "NOT_LISTENING", "20000"])["status"] == "ok"
    mine = "LISTEN 0 128 127.0.0.1:9001 0.0.0.0:*"
    r = diagnose(tmp_path, monkeypatch, spec, ["allowtcpforwarding yes", mine, "20003"])
    assert "Remote port 9001 already in use" in r["summary"] and r["fixes"][0]["patch"] == {"listen_port": 20003}
    t = Tunnel(spec)
    t.running = True
    assert diagnose(tmp_path, monkeypatch, spec, ["allowtcpforwarding yes", mine, "20003"], running=t)["status"] == "ok"      # its own port is not a conflict
    r = diagnose(tmp_path, monkeypatch, {**spec, "listen_host": "0.0.0.0"}, ["allowtcpforwarding yes\ngatewayports no", "NOT_LISTENING", "1"])
    assert "GatewayPorts" in r["summary"] and [f["id"] for f in r["fixes"]] == ["gatewayports", "bind-loopback"]
    assert diagnose(tmp_path, monkeypatch, {**spec, "listen_host": "0.0.0.0"}, ["gatewayports clientspecified", "NOT_LISTENING", "1"])["status"] == "ok"
    assert "requires logging in as root" in diagnose(tmp_path, monkeypatch, {**spec, "listen_port": 80}, ["", "NOT_LISTENING", "1"])["summary"]
    for permit, fine in (("localhost:9001", True), ("9001", True), ("*:9001", True), ("90010", False), ("none", False)):
        r = diagnose(tmp_path, monkeypatch, spec, [f"permitlisten {permit}", "NOT_LISTENING", "1"])
        assert (r["status"] == "ok") == fine and (fine or "PermitListen" in r["summary"]), (permit, r)
    s.close()
    assert "Nothing answers" in diagnose(tmp_path, monkeypatch, {**spec, "dest_port": free_port()}, ["", "NOT_LISTENING", "1"])["summary"]
