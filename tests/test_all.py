"""DVSynq test suite: run with  python -m pytest -q tests"""
import asyncio
import json
import os
import socket
import struct
import sys
import threading
import time
from pathlib import Path

import pytest
from aiohttp import web

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dvsynq import importers, mop, nettools  # noqa: E402
from dvsynq.ai import logtools  # noqa: E402
from dvsynq.ai.policy import classify, decide, impact  # noqa: E402
from dvsynq.ai.privacy import Masker, decode_jwt  # noqa: E402
from dvsynq.config import Store  # noqa: E402
from dvsynq.kb import KnowledgeBase  # noqa: E402
from dvsynq.server import App, build_app  # noqa: E402
from dvsynq.terminal_mgr import Highlighter, strip_ansi  # noqa: E402
from dvsynq.testing import TestSSHServer  # noqa: E402
from dvsynq.tunnel_doctor import diagnose  # noqa: E402


posix_only = pytest.mark.skipif(os.name == "nt", reason="test server emulates a Linux host via /bin/sh")


@pytest.fixture(scope="module")
def sshd():
    s = TestSSHServer()
    yield s
    s.close()


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path / "data")


def run(coro):
    return asyncio.new_event_loop().run_until_complete(coro)


async def make_core(store):
    core = App(store)
    await core.startup()
    ev = []
    core.emit = lambda e: ev.append(e)
    core.tabs._emit = core.emit
    return core, ev


def add_test_session(store, sshd, **kw):
    d = {"name": "lab", "host": "127.0.0.1", "port": sshd.port, "username": "tester", "auth": "password",
         "save_password": True, "folder": "Lab/A"}
    d.update(kw)
    return store.upsert_session(d, "secret")


def echo_server():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    s.listen(10)

    def one(c):
        try:
            c.settimeout(10)
            d = c.recv(100)
            if d:
                c.sendall(b"ECHO:" + d)
        except OSError:
            pass
        finally:
            c.close()

    def loop():
        while True:
            try:
                c, _ = s.accept()
            except OSError:
                return
            threading.Thread(target=one, args=(c,), daemon=True).start()
    threading.Thread(target=loop, daemon=True).start()
    return s


# ---------------------------------------------------------------- unit: policy / privacy / logs / mop / kb
def test_policy():
    assert classify("kubectl --context alpha9-11-k8s2-oidc -n alpha9-prod-app-1152 get pods | grep -v Running") == "safe"
    assert classify("journalctl -u kubelet --since '1 hour ago' | tail -50") == "safe"
    assert classify("kubectl -n x delete pod y") == "dangerous"
    assert classify("helm upgrade x y") == "dangerous"
    assert classify("sudo systemctl reload sshd") == "normal"
    assert classify("find / -name x -delete") == "normal"
    assert classify("curl -X POST http://a") == "normal"
    assert classify("rm -rf /var/tmp/x") == "dangerous"
    assert decide("readonly", "normal") == "deny"
    assert decide("auto", "normal") == "allow"
    assert decide("auto", "dangerous") == "ask"
    assert decide("ask", "safe") == "allow"
    assert any("SSH daemon" in w for w in impact("sudo systemctl restart sshd"))


def test_masking_and_jwt():
    m = Masker(b"x" * 32)
    t = m.mask("imsi=404451234567890 msisdn: 919876543210 token=abcd1234 -----BEGIN RSA PRIVATE KEY-----\nAAA\n-----END RSA PRIVATE KEY-----")
    assert "404451234567890" not in t and "40445" in t
    assert "abcd1234" not in t and "PRIVATE-KEY-REDACTED" in t
    assert m.mask("imsi=404451234567890") == m.mask("imsi=404451234567890")  # consistent pseudonym
    import base64
    enc = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).decode().rstrip("=")  # noqa: E731
    tok = enc({"alg": "RS256", "kid": "k"}) + "." + enc({"preferred_username": "opsuser", "exp": 1, "realm_access": {"roles": ["admin"]}}) + ".s"
    d = decode_jwt("Bearer " + tok)
    assert d["subject"] == "opsuser" and d["status"].startswith("EXPIRED") and "admin" in d["roles"]


def test_log_digest():
    text = "\n".join([
        "2026-12-15T10:00:01Z ERROR connection refused to 10.1.2.3:5432 after 3000ms",
        "2026-12-15T10:00:02Z ERROR connection refused to 10.1.2.4:5432 after 2500ms",
        "2026-12-15T10:00:03Z WARN retrying",
        "2026-12-15T10:01:00Z INFO ok",
        "E1215 10:02:00.123 1 reflector.go:1 failed to list pods",
    ])
    d = logtools.digest(text)
    assert d["levels"]["ERROR"] == 3
    top = d["top_signatures"][0]
    assert top["count"] == 2 and "<ip>" in top["signature"]


def test_mop_all_formats(tmp_path):
    m = {"title": "Test MOP", "steps": [{"title": "A", "commands": ["kubectl get pods"], "impact": "none", "rollback": ["echo rb"]}],
         "pre_checks": [{"title": "pc", "commands": ["uptime"]}], "verification": ["ok"], "rollback": ["undo"]}
    files = mop.save(m, tmp_path, mop.FORMATS)
    assert len(files) == 6
    txt = (tmp_path / files[0]).read_bytes()
    assert b"\r\n" in txt and b"kubectl get pods" in txt and b"STEP 1: A" in txt
    pdf = (tmp_path / [f for f in files if f.endswith(".pdf")][0]).read_bytes()
    assert pdf.startswith(b"%PDF-1.4") and b"%%EOF" in pdf[-10:]
    try:
        import pypdf
        r = pypdf.PdfReader(str(tmp_path / [f for f in files if f.endswith(".pdf")][0]))
        assert "kubectl get pods" in r.pages[0].extract_text()
    except ImportError:
        pass


def test_kb(tmp_path):
    kb = KnowledgeBase(tmp_path)
    assert kb.search("administratively prohibited forwarding")[0]["doc"].startswith("builtin:")
    doc = kb.add("Fix X", "Symptom: foo\n\nroot cause bar zebra", learned=True)
    hits = kb.search("zebra")
    assert hits and hits[0]["doc"] == doc and hits[0]["source"] == "learned"
    kb.delete(doc)
    assert not kb.search("zebra")


def test_highlighter():
    from dvsynq.config import DEFAULT_SETTINGS
    h = Highlighter(DEFAULT_SETTINGS["highlight_rules"])
    out = h.apply("pod CrashLoopBackOff on 10.0.0.1 Running")
    assert "\x1b[1;31mCrashLoopBackOff" in out and "\x1b[36m10.0.0.1" in out and "\x1b[32mRunning" in out
    assert strip_ansi(out) == "pod CrashLoopBackOff on 10.0.0.1 Running"


def test_importers(tmp_path):
    xml = '<ArrayOfSessionData><SessionData SessionId="PROD/ALPHA/dir1" SessionName="dir1" Host="10.0.0.5" Port="22" Proto="SSH" Username="opsuser"/></ArrayOfSessionData>'
    s = importers.import_superputty_xml(xml)
    assert s[0]["folder"] == "PROD/ALPHA" and s[0]["host"] == "10.0.0.5"
    moba = "[Bookmarks]\nSubRep=\nImgNum=42\n[Bookmarks_1]\nSubRep=Prod\\CHARLIE\nImgNum=41\ncharlie-dir=#109#0%10.9.9.9%2222%opsuser%%-1%-1%%%%%0%0%0%%%-1%0%0%0%%1080%%0%0%1#MobaFont%10\nrdp1=#91#4%10.1.1.1%3389%admin%0%-1"
    m = importers.import_mobaxterm(moba)
    assert m[0]["protocol"] == "ssh" and m[0]["port"] == 2222 and m[0]["folder"] == "Prod/CHARLIE" and m[1]["protocol"] == "rdp"
    crt = 'S:"Protocol Name"=SSH2\nS:"Hostname"=10.2.2.2\nS:"Username"=root\nD:"[SSH2] Port"=00000016\n'
    c = importers.detect_and_import("alpha-gds.ini", crt.encode())
    assert c[0]["host"] == "10.2.2.2" and c[0]["port"] == 22
    cfg = "Host bastion\n  HostName 1.1.1.1\n  User u\nHost dir\n  HostName 10.0.0.9\n  ProxyJump bastion\n  LocalForward 16443 127.0.0.1:6443\n  DynamicForward 1080\nHost *\n  ServerAliveInterval 30\n"
    sc = importers.import_ssh_config(cfg)
    assert len(sc) == 2 and sc[1]["jump_session"] == "bastion" and sc[1]["tunnels"][0]["dest_port"] == 6443 and sc[1]["tunnels"][1]["type"] == "D"
    assert "LocalForward 127.0.0.1:16443 127.0.0.1:6443" in importers.export_ssh_config([{**sc[1], "folder": "", "port": 22}])
    assert importers._putty_forwards("L8080=127.0.0.1:80,D1080")[1]["type"] == "D"


def test_nettools():
    e = echo_server()
    port = e.getsockname()[1]
    assert nettools.tcp_check("127.0.0.1", port)["open"]
    assert not nettools.local_port_free(port)
    fp = nettools.find_free_port(port)
    assert fp != port and nettools.local_port_free(fp)
    assert any(r.get("port") == port for r in nettools.port_scan("127.0.0.1", f"{port}"))
    e.close()


# ---------------------------------------------------------------- integration: SSH, tabs, tunnels
def test_ssh_tab_exec_sftp_logon_actions(sshd, store):
    add_test_session(store, sshd, logon_actions=[{"expect": r"login ok", "send": "echo LOGON_ACTION_DONE\\r"}],
                     startup_commands="echo STARTUP_DONE", log_session=True)

    async def go():
        core, ev = await make_core(store)
        tab = await core.open_session("lab")
        assert tab.status == "connected"
        await core.tabs.wait_for(tab, r"LOGON_ACTION_DONE\s*\r?\n", 10, since=0)
        await core.tabs.wait_for(tab, r"STARTUP_DONE\s*\r?\n", 10, since=0)
        r = await core.tabs.exec(tab, "printf 'a\\nb\\n'; echo err >&2; (exit 2)")
        assert r["exit_code"] == 2 and r["stdout"].startswith("a\nb") and r["via"] == "terminal"
        assert any("printf" in ln for ln in tab.tail_lines(50))              # the user sees what ran
        r = await core.tabs.exec(tab, "echo vis")
        assert r["stdout"].strip().endswith("vis") and r["exit_code"] == 0
        assert any("STARTUP_DONE" in ln for ln in tab.tail_lines(50))
        log = core.tabs.tabs[tab.id].log_fh.name
        core.tabs.close(tab)
        txt = Path(log).read_text()
        assert "STARTUP_DONE" in txt and txt.startswith("[")  # timestamped
        await core.shutdown()
    run(go())


def test_session_tunnel_port_in_use_is_explained(sshd, store):
    """A forward whose local port is taken does not dump a dict + WinError: one readable line names the owner."""
    busy = socket.socket()
    busy.bind(("127.0.0.1", 0))
    busy.listen(1)
    port = busy.getsockname()[1]
    free = nettools.find_free_port(43000)
    s = add_test_session(store, sshd, name="fw", tunnels=[
        {"type": "L", "listen_host": "127.0.0.1", "listen_port": port, "dest_host": "127.0.0.1", "dest_port": 22},
        {"type": "L", "listen_host": "127.0.0.1", "listen_port": free, "dest_host": "127.0.0.1", "dest_port": 22}])

    async def go():
        core, ev = await make_core(store)
        tab = await core.open_session(s["id"], wait=15)
        for _ in range(100):
            if "port forwards not started" in tab.stream:
                break
            await asyncio.sleep(0.1)
        out = tab.stream
        assert "1 of 2 port forwards not started (1 running)" in out, out[-600:]
        assert f"L 127.0.0.1:{port} -> 127.0.0.1:22" in out and f"port {port} is already in use" in out
        assert "{'type'" not in out                                     # no raw dicts
        assert len(tab.tunnels) == 1 and tab.tunnels[0].listen_port == free
        await core.shutdown()
    run(go())
    busy.close()


def test_agent_forwarding_never_hangs(store):
    """Agent forwarding on with no local agent (no Pageant): the server's ssh-add / next-hop ssh gets an immediate
    'no identities' answer instead of hanging (what made 'ssh nexthop' on a jump gateway freeze)."""
    import shutil as _sh
    if not _sh.which("ssh-add") or nettools.local_port_free(2222):
        pytest.skip("needs ssh-add and the real OpenSSH test server on 127.0.0.1:2222 (tests/e2e/setup_sshd.sh)")
    s = store.upsert_session({"name": "agentfwd", "host": "127.0.0.1", "port": 2222, "username": "opsuser", "auth": "password",
                              "save_password": True, "agent_forward": True}, "E2e-Passw0rd!")

    async def go():
        import os as _os
        old = _os.environ.pop("SSH_AUTH_SOCK", None)
        core, ev = await make_core(store)
        try:
            tab = await core.open_session(s["id"], wait=15)
            assert tab.status == "connected"
            await asyncio.sleep(0.8)
            core.tabs.write(tab, "echo SOCK=$SSH_AUTH_SOCK; timeout 10 ssh-add -l; echo AGENT_RC=$?\r")
            for _ in range(120):
                if "AGENT_RC=" in tab.stream.replace("echo AGENT_RC", ""):
                    break
                await asyncio.sleep(0.1)
            out = tab.stream
            assert "SOCK=/" in out, out[-400:]                          # the forwarded agent socket exists
            assert "AGENT_RC=1" in out and "no identities" in out.lower(), out[-400:]   # answered at once, not 124 (timeout)
        finally:
            if old:
                _os.environ["SSH_AUTH_SOCK"] = old
            await core.shutdown()
    run(go())


def test_interdependent_sessions_socks_proxy_and_shared_jump(sshd, store):
    """SuperPuTTY habit: B reaches its host through A's SOCKS tunnel (A has D<port>, B uses proxy 127.0.0.1:<port>),
    C uses A as SSH jump host. Opening B or C first connects A automatically; C shares A's open connection."""
    dport = nettools.find_free_port(46000)
    a = add_test_session(store, sshd, name="A-gateway", tunnels=[{"type": "D", "listen_host": "127.0.0.1", "listen_port": dport}])
    b = add_test_session(store, sshd, name="B-via-socks",
                         proxy={"type": "socks5", "host": "127.0.0.1", "port": dport, "localhost": True})
    c = add_test_session(store, sshd, name="C-via-jump", jump_session=a["id"])

    async def go():
        core, ev = await make_core(store)
        tb = await core.open_session(b["id"], wait=30)
        for _ in range(150):
            if tb.status == "connected":
                break
            await asyncio.sleep(0.2)
        assert tb.status == "connected", (tb.status, tb.reason, tb.stream[-500:])
        assert "needs SOCKS5 proxy 127.0.0.1:%d from session 'A-gateway'" % dport in tb.stream
        ta = next(t for t in core.tabs.tabs.values() if t.session.get("id") == a["id"])
        assert ta.status == "connected"                                  # A was connected automatically, first
        from dvsynq.transports import LIVE_CLIENTS
        assert a["id"] in LIVE_CLIENTS
        tc = await core.open_session(c["id"], wait=30)
        for _ in range(100):
            if tc.status == "connected":
                break
            await asyncio.sleep(0.2)
        assert tc.status == "connected", (tc.status, tc.reason)
        assert getattr(tc.transport.client, "_dt_jump", None) is None    # shared A's connection, did not log in again
        assert len([t for t in core.tabs.tabs.values() if t.session.get("id") == a["id"]]) == 1
        await core.shutdown()
    run(go())


def test_putty_dynamic_forward_missed_by_old_import_is_found(sshd, store, monkeypatch):
    """Older imports dropped PuTTY's "D1080=" forwards. The provider is found from the PuTTY saved session
    (registry) of the same name, repaired once, connected first - and B connects through it."""
    from dvsynq import importers
    dport = nettools.find_free_port(46500)
    a = add_test_session(store, sshd, name="Hendrix-gw", tunnels=[])
    b = add_test_session(store, sshd, name="siteA-ui", proxy={"type": "socks5", "host": "localhost", "port": dport, "localhost": True})
    reg = {"Hendrix-gw": {"name": "Hendrix-gw", "host": "127.0.0.1", "port": sshd.port, "protocol": "ssh",
                          "tunnels": importers._putty_forwards("D%d=" % dport)}}
    monkeypatch.setattr(importers, "putty_all", lambda: reg)

    async def go():
        core, ev = await make_core(store)
        tb = await core.open_session(b["id"], wait=30)
        for _ in range(150):
            if tb.status == "connected":
                break
            await asyncio.sleep(0.2)
        assert tb.status == "connected", (tb.status, tb.reason, tb.stream[-600:])
        assert "from session 'Hendrix-gw'" in tb.stream
        fixed = store.find_session(a["id"])
        assert any(t["type"] == "D" and t["listen_port"] == dport for t in fixed["tunnels"]) and fixed["putty_rev"] == 2
        await core.shutdown()
    run(go())


def test_provider_tab_already_open_without_the_forward_gets_it_live(sshd, store):
    dport = nettools.find_free_port(46700)
    a = add_test_session(store, sshd, name="A-open", tunnels=[])
    b = add_test_session(store, sshd, name="B-needs", proxy={"type": "socks5", "host": "127.0.0.1", "port": dport, "localhost": True})

    async def go():
        core, ev = await make_core(store)
        ta = await core.open_session(a["id"], wait=30)
        for _ in range(100):
            if ta.status == "connected":
                break
            await asyncio.sleep(0.1)
        store.upsert_session(dict(store.find_session(a["id"]), tunnels=[{"type": "D", "listen_host": "127.0.0.1", "listen_port": dport}]))
        tb = await core.open_session(b["id"], wait=30)
        for _ in range(150):
            if tb.status == "connected":
                break
            await asyncio.sleep(0.2)
        assert tb.status == "connected", (tb.status, tb.reason, tb.stream[-600:])
        assert any(t.listen_port == dport and t.running for t in ta.tunnels)        # added to the open tab, no 2nd tab
        assert len([t for t in core.tabs.tabs.values() if t.session.get("id") == a["id"]]) == 1
        await core.shutdown()
    run(go())


def test_change_settings_on_open_tab_starts_and_stops_forwards(sshd, store):
    """PuTTY 'Change Settings' -> Tunnels -> Add / Remove -> Apply, on a live connection."""
    s = add_test_session(store, sshd, name="live-cfg", tunnels=[])
    lport = nettools.find_free_port(46900)

    async def go():
        core, ev = await make_core(store)
        t = await core.open_session(s["id"], wait=30)
        for _ in range(100):
            if t.status == "connected":
                break
            await asyncio.sleep(0.1)
        spec = {"type": "L", "listen_host": "127.0.0.1", "listen_port": lport, "dest_host": "127.0.0.1", "dest_port": sshd.port}
        r = await core.tabs.apply_settings(t, dict(t.session, tunnels=[spec], font_size=15, backspace="ctrl-h"))
        assert r["started"] == 1 and not r["errors"]
        import socket as so
        with so.create_connection(("127.0.0.1", lport), timeout=5) as c:
            c.settimeout(5)
            assert c.recv(64).startswith(b"SSH-")                      # through the new forward to the server
        assert t.info()["view"]["font_size"] == 15 and t.info()["view"]["backspace"] == "ctrl-h"
        chk = await core.tabs.check_tunnels(t)
        assert chk["connected"] and chk["tunnels"][0]["ok"] and chk["tunnels"][0]["running"], chk
        await core.tabs.apply_settings(t, dict(t.session, tunnels=[spec, dict(spec, listen_port=lport + 1, dest_port=1)]))
        chk = await core.tabs.check_tunnels(t)
        assert [x["ok"] for x in chk["tunnels"]] == [True, False] and "could not connect" in chk["tunnels"][1]["detail"], chk
        await core.tabs.apply_settings(t, dict(t.session, tunnels=[spec]))
        r = await core.tabs.apply_settings(t, dict(t.session, tunnels=[]))
        assert r["stopped"] == 1
        await asyncio.sleep(0.3)
        assert not core.tabs._port_open(lport)
        await core.shutdown()
    run(go())


def test_socks_proxy_not_running_is_explained(sshd, store):
    port = nettools.find_free_port(47000)
    s = add_test_session(store, sshd, name="lonely", proxy={"type": "socks5", "host": "127.0.0.1", "port": port, "localhost": True})

    async def go():
        core, ev = await make_core(store)
        tab = await core.open_session(s["id"], wait=20)
        for _ in range(100):
            if tab.status in ("error", "closed"):
                break
            await asyncio.sleep(0.1)
        assert "SOCKS5 proxy 127.0.0.1:%d is not reachable" % port in (tab.reason or "") + tab.stream
        await core.shutdown()
    run(go())


def test_putty_style_login_prompts(sshd, store):
    """No user name saved (e.g. imported from SuperPuTTY): "login as:" and "password:" are asked in the terminal,
    a wrong password says "Access denied" and asks again - no dialog, no background work."""
    store.update_settings({"default_username": ""})
    store.upsert_session({"name": "nouser", "host": "127.0.0.1", "port": sshd.port, "username": "", "auth": "password"})

    async def go():
        core, ev = await make_core(store)
        conns0 = getattr(sshd, "accepted", 0)
        tab = await core.open_session("nouser", wait=10)
        out = lambda: tab.stream
        for _ in range(50):
            if "login as:" in out():
                break
            await asyncio.sleep(0.1)
        assert "login as:" in out() and tab.prompt_fut is not None
        core.tabs.write(tab, "tes"); core.tabs.write(tab, "x\x7f"); core.tabs.write(tab, "ter\r")
        for _ in range(100):
            if "tester@127.0.0.1's password:" in out():
                break
            await asyncio.sleep(0.1)
        assert "tester@127.0.0.1's password:" in out() and tab.status == "need_password"
        core.tabs.write(tab, "wrong\r")
        for _ in range(100):
            if "Access denied" in out() and out().count("password:") >= 2:
                break
            await asyncio.sleep(0.1)
        assert "Access denied" in out() and "wrong" not in out()          # password never echoed
        core.tabs.write(tab, "secret\r")
        for _ in range(100):
            if tab.status == "connected":
                break
            await asyncio.sleep(0.1)
        assert tab.status == "connected" and tab.session["username"] == "tester"
        # PuTTY-like: the password (even after a wrong one) is tried on the SAME connection - one TCP + key exchange
        assert getattr(sshd, "accepted", 0) - conns0 == 1, getattr(sshd, "accepted", 0) - conns0
        assert not store.find_session("nouser")["username"]               # the saved session is unchanged
        assert not any(e.get("action") == "sftp_ready" for e in ev if e.get("t") == "ui")   # nothing opened in the background
        await core.shutdown()
    run(go())


def test_need_password(sshd, store):
    store.upsert_session({"name": "nopw", "host": "127.0.0.1", "port": sshd.port, "username": "tester", "auth": "password"})

    async def go():
        core, ev = await make_core(store)
        tab = await core.open_session("nopw", wait=10)
        assert tab.status == "need_password"
        assert any(e["t"] == "need_password" for e in ev)
        await core.tabs.reconnect(tab, "secret")
        assert tab.status == "connected"
        await core.shutdown()
    run(go())


def test_tunnels_L_D_R(sshd, store):
    s = add_test_session(store, sshd)
    e = echo_server()
    ep = e.getsockname()[1]

    async def go():
        core, _ = await make_core(store)
        loop = asyncio.get_running_loop()
        # -L
        spec = core.tunnels.upsert({"type": "L", "session": s["id"], "listen_port": 0, "dest_host": "127.0.0.1", "dest_port": ep})
        info = await loop.run_in_executor(None, core.tunnels.start, spec["id"])
        c = socket.create_connection(("127.0.0.1", info["listen_port"]))
        c.sendall(b"L")
        assert c.recv(20) == b"ECHO:L"
        c.close()
        # -D SOCKS5
        spec = core.tunnels.upsert({"type": "D", "session": s["id"], "listen_port": 0})
        info = await loop.run_in_executor(None, core.tunnels.start, spec["id"])

        def socks():
            c = socket.create_connection(("127.0.0.1", info["listen_port"]))
            c.sendall(b"\x05\x01\x00")
            assert c.recv(2) == b"\x05\x00"
            c.sendall(b"\x05\x01\x00\x01" + socket.inet_aton("127.0.0.1") + struct.pack(">H", ep))
            assert c.recv(10)[1] == 0
            c.sendall(b"D")
            return c.recv(20)
        for attempt in range(3):                # a loaded CI runner can drop the very first SOCKS stream - retry
            got = await loop.run_in_executor(None, socks)
            if got == b"ECHO:D":
                break
            await asyncio.sleep(0.5)
        assert got == b"ECHO:D"
        # -R : server listens, comes back to our echo
        rport = nettools.find_free_port(30000)
        spec = core.tunnels.upsert({"type": "R", "session": s["id"], "listen_host": "127.0.0.1", "listen_port": rport,
                                    "dest_host": "127.0.0.1", "dest_port": ep})
        await loop.run_in_executor(None, core.tunnels.start, spec["id"])
        await asyncio.sleep(0.3)

        def rtest():
            for i in range(5):
                payload = f"R{i}".encode()
                expected = b"ECHO:" + payload
                with socket.create_connection(("127.0.0.1", rport), timeout=5) as c:
                    c.sendall(payload)
                    reply = bytearray()
                    while len(reply) < len(expected):
                        chunk = c.recv(20)
                        assert chunk, f"reverse stream {i} ended early"
                        reply.extend(chunk)
                    assert reply == expected

        await loop.run_in_executor(None, rtest)
        core.tunnels.stop_all()
        await core.shutdown()
    run(go())
    e.close()


def _server(spec, store):
    """What the engine does with an open tab: run the one read-only script there and hand its output to the doctor."""
    from dvsynq.transports import open_ssh_client
    from dvsynq.tunnel_doctor import TabServer, server_script
    client = open_ssh_client(store.find_session(spec["session"]), store, None)
    _, out, _ = client.exec_command(server_script(spec))
    return TabServer(spec, out.read().decode(), client)



@posix_only
def test_tunnel_doctor_port_in_use_and_fix(sshd, store):
    s = add_test_session(store, sshd)
    blocker = socket.socket()
    blocker.bind(("127.0.0.1", 0))
    blocker.listen(1)
    bp = blocker.getsockname()[1]
    e = echo_server()
    spec = {"id": "t1", "type": "L", "session": s["id"], "listen_host": "127.0.0.1", "listen_port": bp,
            "dest_host": "127.0.0.1", "dest_port": e.getsockname()[1]}
    store.tunnels.append(spec)
    d = diagnose(spec, store, _server(spec, store))
    assert d["status"] == "problems"
    assert any("already in use" in c for c in d["root_causes"])
    fix = next(f for f in d["fixes"] if f["id"] == "use-free-local-port")
    assert fix["patch"]["listen_port"] != bp and d["recommended"]["listen_port"] == fix["patch"]["listen_port"]
    from dvsynq.tunnel_doctor import apply_fix
    from dvsynq.tunnels import TunnelManager
    tm = TunnelManager(store)
    res = apply_fix(fix, spec, store, tm)
    assert res["tunnel"]["running"] and res["tunnel"]["listen_port"] == fix["patch"]["listen_port"]
    spec2 = next(t for t in store.tunnels if t["id"] == "t1")
    d2 = diagnose(spec2, store, _server(spec2, store), running_tunnel=tm.active["t1"])
    assert d2["status"] == "ok", d2
    tm.stop_all()
    blocker.close()
    e.close()


@posix_only
def test_tunnel_doctor_dest_unreachable(sshd, store):
    s = add_test_session(store, sshd)
    dead = nettools.find_free_port(40000)
    spec = {"type": "L", "session": s["id"], "listen_port": nettools.find_free_port(41000), "dest_host": "127.0.0.1", "dest_port": dead}
    only_pc = diagnose(spec, store)
    assert only_pc["server_unchecked"] and "not open in a tab" in str(only_pc["checks"])          # never signs in by itself
    d = diagnose(spec, store, _server(spec, store))
    chk = {c["name"]: c for c in d["checks"]}
    assert not chk["destination reachable from SSH server"]["ok"]
    assert any("Nothing listens" in c or "not reachable" in c for c in d["root_causes"])


def test_tunnel_doctor_bad_ssh(store):
    s = store.upsert_session({"name": "dead", "host": "127.0.0.1", "port": nettools.find_free_port(42000), "username": "x"})
    d = diagnose({"type": "L", "session": s["id"], "listen_port": 1, "dest_host": "a", "dest_port": 1}, store)
    assert any("not reachable" in c for c in d["root_causes"])


def test_telnet_transport(store):
    """Minimal telnet server that negotiates NAWS and echoes lines."""
    srv = socket.socket()
    srv.bind(("127.0.0.1", 0))
    srv.listen(1)
    got = {}

    def serve():
        c, _ = srv.accept()
        c.sendall(bytes([255, 253, 31, 255, 251, 1]) + b"login: ")  # DO NAWS, WILL ECHO
        buf = b""
        while True:
            d = c.recv(1024)
            if not d:
                break
            buf += d
            if b"\xff\xfa\x1f" in buf and "naws" not in got:
                i = buf.index(b"\xff\xfa\x1f")
                got["naws"] = struct.unpack(">HH", buf[i + 3:i + 7])
            if b"\r" in buf.split(b"\xff\xf0")[-1]:
                line = buf.split(b"\xff\xf0")[-1].strip()
                c.sendall(b"\r\nhello " + line + b"\r\n")
                break
        time.sleep(0.5)
        c.close()
    threading.Thread(target=serve, daemon=True).start()
    store.upsert_session({"name": "tel", "protocol": "telnet", "host": "127.0.0.1", "port": srv.getsockname()[1]})

    async def go():
        core, _ = await make_core(store)
        tab = await core.open_session("tel")
        await core.tabs.wait_for(tab, "login: ", 5, since=0)
        core.tabs.write(tab, "opsuser\r")
        await core.tabs.wait_for(tab, "hello opsuser", 5, since=0)
        assert got["naws"] == (120, 32)
        await core.shutdown()
    run(go())


def test_local_shell(store):
    store.upsert_session({"name": "loc", "protocol": "local", "shell": os.environ.get("COMSPEC", "/bin/sh")})

    async def go():
        core, _ = await make_core(store)
        tab = await core.open_session("loc")
        start = tab.stream_end
        cmd = "set /a NUM=40+2\recho LOCAL_%NUM%" if os.name == "nt" else "echo LOCAL_$((40+2))"
        core.tabs.write(tab, cmd + "\r")
        await core.tabs.wait_for(tab, "LOCAL_42", 15, since=start)
        r = await core.tabs.exec(tab, "echo x; exit 4" if os.name == "nt" else "echo x; (exit 4)")
        assert r["exit_code"] == 4
        core.tabs.close(tab)
        await core.shutdown()
    run(go())


def test_cli_session_binding_and_noninteractive_rejection(sshd, store, monkeypatch, capsys):
    from types import SimpleNamespace
    from dvsynq import cli

    add_test_session(store, sshd)
    store.update_settings({"ai": {"provider": "ollama"}})
    monkeypatch.setattr(sys, "stdin", None)
    args = SimpleNamespace(session=["lab"], data_dir=store.root, attach=[], yes=True, mode="auto")
    h, brain, _ = cli._brain(args)
    try:
        target = h.core.ui_state["active_tab"]
        h.run(h.open("lab"))
        assert h.core.agent._tab().id == target
        result = h.run(h.core.agent._call_tool({"id": "check", "name": "run_command",
                                                "arguments": {"command": "echo never_sent"}}, None))
        text = capsys.readouterr().out
        assert "APPROVAL NEEDED" in text and "no interactive console" in text and target in text
        assert "error" in result and not any("never_sent" in t.stream for t in h.core.tabs.tabs.values())
    finally:
        h.close()


def test_command_destinations_fail_closed(sshd, store):
    add_test_session(store, sshd)

    async def go():
        core, _ = await make_core(store)
        try:
            one = await core.open_session("lab")
            two = await core.open_session("lab")
            two.session["folder"] = "Lab/AB"
            ids = [one.id, two.id]
            route = {t.id: t.connection_id for t in (one, two)}
            assert core.tabs.resolve_route(ids, route) == [one, two]
            for group in ([], [one.id, one.id], ["lab"], ["1"], ["missing"]):
                with pytest.raises(ValueError):
                    core.tabs.resolve_route(group, {k: one.connection_id for k in group})
            assert core.agent._targets(folder="Lab/A") == [one]
            assert core.agent._targets(folder="Lab") == [one, two]
            assert not core.agent._targets()
            with pytest.raises(ValueError):
                core.agent._targets(["lab"])
            with pytest.raises(ValueError):
                core.agent._targets([one.id, "missing"])
            core.ui_state["active_tab"] = "closed"
            with pytest.raises(ValueError):
                core.agent._tab()
            await core.tabs.reconnect(two)
            with pytest.raises(ValueError):
                core.tabs.resolve_route(ids, route)
            assert one.connection_id == route[one.id]
            assert two.connection_id != route[two.id]
        finally:
            await core.shutdown()

    run(go())


def test_macro_and_layout(sshd, store):
    add_test_session(store, sshd)

    async def go():
        core, _ = await make_core(store)
        tab = await core.open_session("lab")
        core.tabs.start_recording(tab)
        core.tabs.write(tab, "echo MAC")
        core.tabs.write(tab, "RO\r")
        core.tabs.stop_recording(tab, "m1")
        await core.tabs.play_macro(tab, "m1", speed=10)
        await core.tabs.wait_for(tab, r"MACRO\s*\r?\n\$", 5, since=0)
        core.ui_state["active_tab"] = tab.id
        assert core.save_layout("L1")["tabs"] == 1
        core.tabs.close(tab)
        r = await core.load_layout("L1")
        assert r["opened"] == 1
        await core.shutdown()
    run(go())


def test_script_runner(sshd, store):
    add_test_session(store, sshd)

    async def go():
        core, ev = await make_core(store)
        core.scripts.write("t1.py", "tab = dt.open('lab')\nr = dt.run(tab, 'echo SCRIPTED')\ndt.log(r['stdout'].strip())\nprint('done')")
        rid = core.scripts.start("t1.py")
        res = await core.scripts.wait(rid, 30)
        assert res["status"] == "finished", res
        await asyncio.sleep(0.1)
        assert any(e.get("t") == "script_log" and e["msg"] == "SCRIPTED" for e in ev)
        await core.shutdown()
    run(go())


# ---------------------------------------------------------------- AI agent with mock OpenAI-compatible provider
class MockLLM:
    """Scripted OpenAI-compatible server. Each request pops the next scripted reply; supports SSE streaming."""

    def __init__(self, script):
        self.script = list(script)
        self.requests = []

    async def handler(self, req):
        body = await req.json()
        self.requests.append(body)
        step = self.script.pop(0) if self.script else {"content": "done"}
        if body.get("stream"):
            resp = web.StreamResponse(headers={"Content-Type": "text/event-stream"})
            await resp.prepare(req)
            if step.get("reasoning"):
                await resp.write(b"data: " + json.dumps({"choices": [{"delta": {"reasoning": step["reasoning"]}}]}).encode() + b"\n\n")
            for ch in (step.get("content") or "").split(" "):
                await resp.write(b"data: " + json.dumps({"choices": [{"delta": {"content": ch + " "}}]}).encode() + b"\n\n")
            for i, tc in enumerate(step.get("tool_calls", [])):
                args = json.dumps(tc["arguments"])
                half = len(args) // 2
                for j, part in enumerate((args[:half], args[half:])):
                    await resp.write(b"data: " + json.dumps({"choices": [{"delta": {"tool_calls": [
                        {"index": i, "id": f"c{i}" if j == 0 else None,
                         "function": {"name": tc["name"] if j == 0 else "", "arguments": part}}]}}]}).encode() + b"\n\n")
            await resp.write(b"data: " + json.dumps({"choices": [{"delta": {}, "finish_reason": step.get("finish", "stop")}]}).encode() + b"\n\n")
            await resp.write(b"data: [DONE]\n\n")
            return resp
        msg = {"role": "assistant", "content": step.get("content", "")}
        if step.get("tool_calls"):
            msg["tool_calls"] = [{"id": f"c{i}", "type": "function", "function": {"name": t["name"], "arguments": json.dumps(t["arguments"])}}
                                 for i, t in enumerate(step["tool_calls"])]
        return web.json_response({"choices": [{"message": msg, "finish_reason": step.get("finish", "stop")}]})


async def start_mock(script):
    m = MockLLM(script)
    app = web.Application()
    app.router.add_post("/v1/chat/completions", m.handler)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    port = site._server.sockets[0].getsockname()[1]
    return m, runner, f"http://127.0.0.1:{port}/v1"


@pytest.mark.parametrize("stream", [True, False])
def test_agent_loop_tools_and_approvals(sshd, store, stream):
    add_test_session(store, sshd)

    async def go():
        script = [
            {"reasoning": "need a tab", "tool_calls": [{"name": "open_session", "arguments": {"session": "lab"}}]},
            {"tool_calls": [{"name": "run_command", "arguments": {"command": "echo AGENT_OK imsi=404451234567890"}}]},
            {"tool_calls": [{"name": "run_command", "arguments": {"command": "rm -rf /tmp/dvsynq-never", "reason": "cleanup"}}]},
            {"tool_calls": [{"name": "run_command", "arguments": {"command": "touch /tmp/dt_approved_marker", "reason": "test"}}]},
            {"tool_calls": [{"name": "create_mop", "arguments": {"mop": {"title": "Agent MOP", "steps": [{"title": "s", "commands": ["uptime"]}]}, "formats": ["txt", "pdf"]}}]},
            {"content": "All done. **Result** ok"},
        ]
        mock, runner, url = await start_mock(script)
        store.update_settings({"ai": {"provider": "custom", "base_url": url, "model": "mock", "mode": "ask", "stream": stream}})
        core, ev = await make_core(store)

        async def approver():
            answered = set()
            while True:
                await asyncio.sleep(0.05)
                for e in list(ev):
                    if e.get("ev") == "approval" and e["id"] not in answered:
                        answered.add(e["id"])
                        ok = e["tool"] == "open_session" or e["args"].get("command", "").startswith(("touch", "echo AGENT_OK"))
                        core.agent.answer_approval(e["id"], ok)
        ap = asyncio.ensure_future(approver())
        if os.path.exists("/tmp/dt_approved_marker"):
            os.remove("/tmp/dt_approved_marker")
        core.agent.ask("check host")
        await asyncio.wait_for(core.agent.task, 60)
        ap.cancel()
        kinds = [e.get("ev") for e in ev if e.get("t") == "agent"]
        assert "done" in kinds and "error" not in kinds, [e for e in ev if e.get("ev") == "error"]
        approvals = [e for e in ev if e.get("ev") == "approval"]
        assert len(approvals) == 4 and approvals[0]["kind"] == "sessions" and approvals[0]["sessions"][0]["name"] == "lab"      # opening a session asks, too
        approvals = approvals[1:]
        assert approvals[0]["args"]["visible"] is True
        assert approvals[0]["targets"]
        approvals = approvals[1:]
        assert approvals[0]["risk"] == "dangerous" and any("Deletes files" in w for w in approvals[0]["impact"])
        assert approvals[0]["reason"] == "cleanup"
        assert os.path.exists("/tmp/dt_approved_marker")
        # tool result sent back to the model is masked
        tool_msgs = [m for m in mock.requests[2]["messages"] if m["role"] == "tool"]
        assert "AGENT_OK" in tool_msgs[-1]["content"] and "404451234567890" not in tool_msgs[-1]["content"]
        # rejection propagated
        rej = [m for m in mock.requests[3]["messages"] if m["role"] == "tool"][-1]["content"]
        assert "REJECTED" in rej
        assert any(f.endswith(".pdf") for f in os.listdir(store.root / "documents"))
        final = [e for e in ev if e.get("ev") == "message" and e.get("final")]
        assert "All done" in final[-1]["text"]
        if stream:
            assert any(e.get("ev") == "delta" and e["kind"] == "reasoning" for e in ev)
        assert core.agent.run_log and core.agent.run_log[0]["command"].startswith("echo AGENT_OK")
        await core.shutdown()
        await runner.cleanup()
    run(go())


def test_agent_readonly_denies(sshd, store):
    add_test_session(store, sshd)

    async def go():
        mock, runner, url = await start_mock([
            {"tool_calls": [{"name": "open_session", "arguments": {"session": "lab"}}]},
            {"tool_calls": [{"name": "run_command", "arguments": {"command": "touch /tmp/x_never"}}]},
            {"content": "ok"}])
        store.update_settings({"ai": {"provider": "custom", "base_url": url, "model": "m", "mode": "readonly", "stream": False}})
        core, ev = await make_core(store)
        core.agent.ask("go")
        for _ in range(200):                               # opening a session asks also in read-only mode
            card = next((e for e in ev if e.get("ev") == "approval"), None)
            if card:
                break
            await asyncio.sleep(0.05)
        core.agent.answer_approval(card["id"], True)
        await asyncio.wait_for(core.agent.task, 30)
        res = [e for e in ev if e.get("ev") == "tool_result"]
        assert res[-1]["ok"] is False and "denied by policy" in res[-1]["summary"]
        await core.shutdown()
        await runner.cleanup()
    run(go())


def test_agent_cannot_escalate_mode(store):
    async def go():
        core, _ = await make_core(store)
        await core.agent.tools["settings"].fn(patch={"ai": {"mode": "auto", "api_key": "x"}, "font_size": 15})
        assert store.settings["ai"]["mode"] == "ask" and store.settings["font_size"] == 15
        await core.shutdown()
    run(go())


# ---------------------------------------------------------------- HTTP API + websocket
@posix_only
def test_http_api_and_ws(sshd, store, tmp_path):
    from aiohttp.test_utils import TestClient, TestServer
    s = add_test_session(store, sshd)

    async def go():
        core = App(store)
        app = build_app(core)
        async with TestClient(TestServer(app)) as cl:
            r = await cl.get("/api/state")
            assert r.status == 403
            r = await cl.get(f"/?t={core.token}")
            assert r.status == 200 and "DVSynq" in await r.text()
            r = await cl.get("/api/state")  # cookie now set
            st = await r.json()
            assert st["sessions"]["sessions"][0]["has_password"] is True
            ws = await cl.ws_connect("/ws")
            r = await cl.post("/api/tabs/open", json={"session_id": s["id"]})
            tab = await r.json()
            for _ in range(100):
                if core.tabs.tabs[tab["id"]].status == "connected":
                    break
                await asyncio.sleep(0.05)
            first = core.tabs.tabs[tab["id"]]
            original_bytes = first.bytes_out
            for extra in ({}, {"connection": "stale"}):
                await ws.send_json({"t": "in", "tab": first.id, "d": "echo WRONG_SITE\r", **extra})
                while (await ws.receive_json(timeout=5))["t"] != "input_rejected":
                    pass
                assert first.bytes_out == original_bytes
            await ws.send_json({"t": "in", "tab": first.id, "connection": first.connection_id, "d": "echo WS_IN\r"})
            seen = ""
            t0 = time.time()
            while "WS_IN" not in seen.split("echo WS_IN")[-1] and time.time() - t0 < 10:
                m = await ws.receive_json(timeout=10)
                if m["t"] == "out":
                    seen += m["d"]
            assert "WS_IN" in seen.split("echo WS_IN")[-1]

            # The last destination reconnects. Even the first, still-valid recipient
            # must receive no bytes from the old batch over either API.
            first = core.tabs.tabs[tab["id"]]
            second = await core.open_session(s["id"])
            pair = [first, second]
            route = {"tabs": [t.id for t in pair],
                     "connections": {t.id: t.connection_id for t in pair}}
            await core.tabs.reconnect(second)
            assert second.connection_id != route["connections"][second.id]
            before = [t.bytes_out for t in pair]
            change = {"action": "delete_pod", "namespace": "lab", "context": "alpha", "pod": "fixture"}
            for tid, patch in [(second.id, {}), (second.id, {"connection": route["connections"][second.id]}),
                               (second.id, {"connection": first.connection_id}),
                               (second.id, {"connection": second.connection_id, "context": " "}),
                               (second.title, {"connection": second.connection_id})]:
                blocked = await cl.post(f"/api/kube/{tid}", json={**change, **patch})
                assert blocked.status in (400, 404)
                assert before == [t.bytes_out for t in pair]
            await ws.send_json(dict(route, t="in", d="echo OLD_BATCH\r"))
            for _ in range(100):
                message = await ws.receive_json(timeout=5)
                if message["t"] == "input_rejected":
                    break
            assert message["t"] == "input_rejected"
            rejected = await cl.post("/api/multirun", json=dict(route, command="echo OLD_BATCH", confirmed=True))
            assert rejected.status == 400 and "connection changed" in (await rejected.json())["error"]
            assert before == [t.bytes_out for t in pair]
            route["connections"][second.id] = second.connection_id
            fresh = await cl.post("/api/multirun", json=dict(route, command="echo NEW_BATCH", confirmed=True))
            assert fresh.status == 200
            results = (await fresh.json())["results"]
            assert {r["id"]: r["stdout"].strip() for r in results} == {t.id: "NEW_BATCH" for t in pair}
            core.tabs.close(second)
            # sftp
            (tmp_path / "f.txt").write_text("hello sftp")
            r = await cl.get(f"/api/sftp/{tab['id']}/list", params={"path": str(tmp_path)})
            assert any(e["name"] == "f.txt" for e in (await r.json())["entries"])
            r = await cl.get(f"/api/sftp/{tab['id']}/download", params={"path": str(tmp_path / 'f.txt')})
            assert await r.read() == b"hello sftp"
            from aiohttp import FormData
            fd = FormData()
            fd.add_field("path", str(tmp_path))
            fd.add_field("file", b"uploaded!", filename="up.txt")
            r = await cl.post(f"/api/sftp/{tab['id']}/upload", data=fd)
            assert (tmp_path / "up.txt").read_bytes() == b"uploaded!"
            r = await cl.post(f"/api/sftp/{tab['id']}/write", json={"path": str(tmp_path / "e.txt"), "content": "edited"})
            assert (tmp_path / "e.txt").read_text() == "edited"
            # tunnels + doctor via API
            e = echo_server()
            r = await cl.post("/api/tunnels", json={"type": "L", "session": s["id"], "listen_port": 0, "dest_host": "127.0.0.1",
                                                    "dest_port": e.getsockname()[1], "name": "t"})
            tid = (await r.json())["id"]
            assert (await (await cl.post(f"/api/tunnels/{tid}/start")).json())["running"]
            d = await (await cl.post(f"/api/tunnels/{tid}/diagnose", json={"server": True})).json()
            assert d["status"] == "ok", d
            # misc
            assert (await (await cl.post("/api/net", json={"tool": "find_free_port", "port": 20000})).json())["result"]["free_port"]
            r = await cl.post("/api/mop", json={"mop": {"title": "API MOP", "steps": []}, "formats": ["txt"]})
            assert (await r.json())["files"][0].endswith(".txt")
            assert (await (await cl.get("/api/kb/search", params={"q": "socks"})).json())
            r = await cl.get("/api/export", params={"fmt": "ssh_config"})
            assert "Host" in await r.text()
            fd = FormData()
            fd.add_field("file", b"Host x\n HostName 9.9.9.9\n", filename="config")
            r = await cl.post("/api/import", data=fd)
            assert (await r.json())["added"] == 1
            r = await cl.post(f"/api/tabs/{tab['id']}/action", json={"action": "log_start"})
            assert (await r.json())["file"].endswith(".log")
            r = await cl.get("/api/logs")
            assert len(await r.json()) == 1
            await ws.close()
            core.tunnels.stop_all()
            e.close()
    run(go())


def test_terminal_approval_pins_targets_and_rechecks_edits(sshd, store):
    add_test_session(store, sshd)
    store.update_settings({"ai": {"mode": "auto"}})

    async def go():
        core, events = await make_core(store)
        try:
            one = await core.open_session("lab")
            two = await core.open_session("lab")
            core.ui_state["active_tab"] = one.id
            writes = []
            orig = core.tabs.write

            def record(t, data):
                writes.append((t.id, data))
                return orig(t, data)
            core.tabs.write = record

            async def review():
                for _ in range(100):
                    await asyncio.sleep(.01)
                    if core.agent.approvals:
                        return next(e for e in reversed(events) if e.get("ev") == "approval")
                pytest.fail("expected approval card")

            def start(tool, **args):
                return asyncio.create_task(core.agent._call_tool(
                    {"name": tool, "arguments": args, "id": "test"}, None))

            task = start("run_command", command="echo test", visible=False)
            card = await review()
            assert not writes and one.id in card["targets"][0]
            core.ui_state["active_tab"] = two.id
            core.agent.answer_approval(card["id"], True, {"command": "echo edited"})
            new = await review()
            assert new["id"] != card["id"] and not writes and new["args"]["command"] == "echo edited"
            for _ in range(2):
                core.agent.answer_approval(new["id"], True)
            r = await asyncio.wait_for(task, 5)
            assert r["via"] == "terminal" and r["stdout"] == "edited"
            assert len(writes) == 1 and writes[0][0] == one.id
            writes.clear()
            task = start("run_on_many", tabs=[one.id, one.id, two.id], command="echo multi")
            card = await review()
            assert len(card["targets"]) == 2 and not writes
            core.agent.answer_approval(card["id"], True)
            result = await asyncio.wait_for(task, 5)
            assert len(result["results"]) == 2 and sorted(i for i, _ in writes) == sorted([one.id, two.id])
            writes.clear()
            for tool, args in [("send_keys", {"text": "echo keys"}), ("tail_log", {"path": "/tmp/test"}),
                               ("log_digest", {"command": "echo logs"}), ("run_local_command", {"command": "echo local"})]:
                task = start(tool, **args)
                card = await review()
                assert card["terminal"] and not writes
                core.agent.answer_approval(card["id"], False)
                assert "error" in await asyncio.wait_for(task, 3)
                assert not writes
            task = start("run_command", command="echo stale", tab=one.id)
            card = await review()
            core.tabs.close(one)
            core.agent.answer_approval(card["id"], True)
            assert "error" in await asyncio.wait_for(task, 3) and not writes
        finally:
            await core.shutdown()
    run(go())


def test_there_is_no_hidden_command_channel():
    """Every command goes through TabManager.exec, which types it. The one exception is the byte stream of an scp copy."""
    import re as _re
    root = Path(__file__).resolve().parents[1] / "dvsynq"
    hits = {p.relative_to(root).as_posix() for p in root.rglob("*.py") if _re.search(r"\.exec_command\(", p.read_text("utf-8"))}
    assert hits == {"scp.py"}
    from dvsynq import transports
    assert not any(hasattr(c, "exec") for c in vars(transports).values() if isinstance(c, type))
