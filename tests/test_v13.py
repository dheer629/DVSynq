"""v1.3: dockable layout API, Notepad++-style text tools, agent search_tabs / compare_tabs / text_transform."""
import asyncio
import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_all import make_core, run, start_mock  # noqa: E402
from dvsynq import texttools  # noqa: E402
from dvsynq.config import Store  # noqa: E402


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path / "data")


def test_texttools_ops():
    t = "b\na\na\n\n  c  "
    assert texttools.apply("sort", "b\nA\nc") == "A\nb\nc"
    assert texttools.apply("unique", t).split("\n")[:2] == ["b", "a"]
    assert texttools.apply("count_dupes", "x\ny\nx").splitlines()[0].split() == ["2", "x"]
    assert "" not in texttools.apply("remove_blank", t).split("\n")
    assert texttools.apply("b64decode", texttools.apply("b64encode", "london-k8s1 ✓")) == "london-k8s1 ✓"
    assert texttools.apply("urldecode", texttools.apply("urlencode", "a b/c?d")) == "a b/c?d"
    assert json.loads(texttools.apply("json_pretty", '{"a":[1,2]}')) == {"a": [1, 2]}
    jwt = "eyJhbGciOiJIUzI1NiJ9." + texttools.apply("b64encode", '{"sub":"opsuser","exp":1000}').rstrip("=") + ".sig"
    d = json.loads(texttools.apply("jwt_decode", jwt))
    assert d["payload"]["sub"] == "opsuser" and d["payload"]["expired"] is True
    assert "2025-12-16" in texttools.apply("epoch_to_date", "1765862590")
    assert texttools.apply("extract_ips", "a 10.1.2.3:8443 b 999.1.1.1 10.1.2.3:8443") == "10.1.2.3:8443"
    assert texttools.apply("extract_pods", "shop-web-7d9f8b6c5d-x2k4q 0/1") == "shop-web-7d9f8b6c5d-x2k4q"
    assert texttools.apply("extract_errors", "ok\nERROR x\nwarn y") == "ERROR x\nwarn y"
    assert texttools.apply("column", "a b c\nd e f", "2") == "b\ne"
    assert texttools.apply("grep_v", "a\nb\nab", "a") == "b"
    assert texttools.apply("replace", "pod-1 pod-2", r"pod-(\d)=>node-$1") == "node-1 node-2"
    assert texttools.apply("strip_ansi", "\x1b[31mred\x1b[0m") == "red"
    with pytest.raises(ValueError):
        texttools.apply("nope", "x")


def test_agent_search_compare_transform(store):
    store.upsert_session({"name": "alpha", "protocol": "local", "shell": os.environ.get("COMSPEC", "/bin/sh")})
    store.upsert_session({"name": "bravo", "protocol": "local", "shell": os.environ.get("COMSPEC", "/bin/sh")})

    async def go():
        core, ev = await make_core(store)
        a = await core.open_session("alpha")
        b = await core.open_session("bravo")
        sa, sb = a.stream_end, b.stream_end
        if os.name == "nt":
            for tab, state, label in ((a, "0/1 CrashLoopBackOff", "A"), (b, "1/1 Running", "B")):
                core.tabs.write(tab, f"echo podA 1/1 Running\recho podB {state}\rset LABEL={label}\recho DONE_%LABEL%\r")
        else:
            core.tabs.write(a, "printf 'podA 1/1 Running\\npodB 0/1 CrashLoopBackOff\\nDONE_%s\\n' A\r")
            core.tabs.write(b, "printf 'podA 1/1 Running\\npodB 1/1 Running\\nDONE_%s\\n' B\r")
        await core.tabs.wait_for(a, "DONE_A", 5, since=sa)
        await core.tabs.wait_for(b, "DONE_B", 5, since=sb)
        script = [
            {"tool_calls": [{"name": "search_tabs", "arguments": {"pattern": "CrashLoop|Error", "tabs": [a.id, b.id]}},
                            {"name": "compare_tabs", "arguments": {"tab_a": a.id, "tab_b": b.id}},
                            {"name": "text_transform", "arguments": {"op": "extract_errors", "tab": a.id}},
                            {"name": "ui_action", "arguments": {"action": "dock_panel", "value": "search:bottom"}},
                            {"name": "ui_action", "arguments": {"action": "reset_layout"}}]},
            {"content": "podB is crash-looping on alpha only."},
        ]
        mock, runner, url = await start_mock(script)
        store.update_settings({"ai": {"provider": "openrouter", "base_url": url, "model": "m", "mode": "ask", "stream": False}})
        (store.root / "ui_layout.json").write_text('{"v":2}')
        core.agent.ask("which site has a failing pod? check all tabs", {}, [])
        await asyncio.wait_for(core.agent.task, 30)
        res = [json.loads(m["content"]) for m in mock.requests[1]["messages"] if m["role"] == "tool"]
        s = res[0]
        assert s["tabs_with_hits"] == 1 and s["results"][0]["tab_id"] == a.id and "CrashLoopBackOff" in s["results"][0]["hits"][-1]["text"]
        assert res[1]["identical"] is False and "CrashLoopBackOff" in res[1]["unified_diff"]
        assert "CrashLoopBackOff" in res[2]["result"]
        ui = [e for e in ev if e.get("t") == "ui"]
        assert any(e["action"] == "find_all" and e["value"] == "CrashLoop|Error" for e in ui)
        assert any(e["action"] == "dock_panel" and e["value"] == "search:bottom" for e in ui)
        assert not (store.root / "ui_layout.json").exists()        # reset_layout removed the saved layout
        core.tabs.close(a)
        core.tabs.close(b)
        await core.shutdown()
        await runner.cleanup()
    run(go())


def test_ui_layout_api(store):
    from aiohttp.test_utils import TestClient, TestServer
    from dvsynq.server import App, build_app

    async def go():
        core = App(store)
        await core.startup()
        app = build_app(core)
        async with TestClient(TestServer(app)) as cl:
            h = {"X-DT-Token": core.token}
            assert await (await cl.get("/api/ui_layout", headers=h)).json() == {}
            lay = {"v": 2, "docks": {"left": {"size": 333, "groups": []}}, "floating": {"sftp": {"x": 5, "y": 50, "w": 400, "h": 300}}}
            assert (await cl.post("/api/ui_layout", json=lay, headers=h)).status == 200
            assert (await (await cl.get("/api/ui_layout", headers=h)).json())["docks"]["left"]["size"] == 333
            await cl.post("/api/ui_layout", json={"reset": True}, headers=h)
            assert await (await cl.get("/api/ui_layout", headers=h)).json() == {}
        await core.shutdown()
    run(go())


PUTTY_REG = r'''Windows Registry Editor Version 5.00

[HKEY_CURRENT_USER\Software\SimonTatham\PuTTY\Sessions]

[HKEY_CURRENT_USER\Software\SimonTatham\PuTTY\Sessions\Default%20Settings]
"HostName"=""

[HKEY_CURRENT_USER\Software\SimonTatham\PuTTY\Sessions\ALPHA%20k8s1%20bastion]
"HostName"="opsuser@10.20.30.40"
"PortNumber"=dword:000008ae
"Protocol"="ssh"
"PublicKeyFile"="C:\\Users\\opsuser\\keys\\alpha.ppk"
"PortForwardings"="L16443=127.0.0.1:6443,4D1080,R9000=localhost:3000"
"LocalPortAcceptAll"=dword:00000000
"PingIntervalSecs"=dword:00000014
"AgentFwd"=dword:00000001
"TerminalType"="xterm-256color"

[HKEY_CURRENT_USER\Software\SimonTatham\PuTTY\Sessions\via-proxy]
"HostName"="10.9.9.9"
"PortNumber"=dword:00000016
"ProxyMethod"=dword:00000006
"ProxyHost"="ALPHA k8s1 bastion"

[HKEY_CURRENT_USER\Software\SimonTatham\PuTTY\Sessions\COM3]
"Protocol"="serial"
"SerialLine"="COM3"
"SerialSpeed"=dword:00002580
'''

SUPERPUTTY_XML = '''<?xml version="1.0" encoding="utf-8"?>
<ArrayOfSessionData xmlns:xsd="http://www.w3.org/2001/XMLSchema">
  <SessionData SessionId="PROD/ALPHA/alpha-dir" SessionName="alpha-dir" ImageKey="computer" Host="10.20.30.40" Port="2222" Proto="SSH" PuttySession="ALPHA k8s1 bastion" Username="opsuser" ExtraArgs="" SPSLFileName="" />
  <SessionData SessionId="PROD/BRAVO/bravo-dir" SessionName="bravo-dir" Host="10.1.1.1" Port="22" Proto="SSH" PuttySession="Default Settings" Username="" ExtraArgs="-l ops -L 18443:127.0.0.1:8443 -D1081 -R 0.0.0.0:9001:localhost:3001 -i &quot;C:\\k\\bravo.ppk&quot; -A" />
  <SessionData SessionId="PROD/DELTA/delta-tel" SessionName="delta-tel" Host="10.3.3.3" Port="23" Proto="Telnet" PuttySession="Default Settings" ExtraArgs="" />
</ArrayOfSessionData>'''


def test_putty_reg_and_superputty_tunnels():
    from dvsynq import importers
    reg = importers.detect_and_import("putty.reg", b"\xff\xfe" + PUTTY_REG.replace("\n", "\r\n").encode("utf-16-le"))
    by = {s["name"]: s for s in reg}
    assert set(by) == {"ALPHA k8s1 bastion", "via-proxy", "COM3"}               # Default Settings skipped, %20 decoded
    p = by["ALPHA k8s1 bastion"]
    assert (p["host"], p["port"], p["username"], p["folder"]) == ("10.20.30.40", 2222, "opsuser", "PuTTY")
    assert p["key_file"] == r"C:\Users\opsuser\keys\alpha.ppk" and p["keepalive"] == 20 and p["agent_forward"] is True
    assert [(t["type"], t["listen_port"]) for t in p["tunnels"]] == [("L", 16443), ("D", 1080), ("R", 9000)]
    assert p["tunnels"][0]["dest_port"] == 6443 and p["tunnels"][2]["dest_host"] == "localhost"
    assert by["via-proxy"]["jump_session"] == "ALPHA k8s1 bastion"
    assert by["COM3"]["protocol"] == "serial" and by["COM3"]["baud"] == 9600
    sp = {s["name"]: s for s in importers.detect_and_import("Sessions.XML", SUPERPUTTY_XML.encode())}
    assert sp["alpha-dir"]["putty_session"] == "ALPHA k8s1 bastion" and sp["alpha-dir"]["folder"] == "PROD/ALPHA"
    c = sp["bravo-dir"]
    assert c["username"] == "ops" and c["key_file"] == r"C:\k\bravo.ppk" and c["agent_forward"] is True
    assert [(t["type"], t["listen_port"], t.get("dest_port")) for t in c["tunnels"]] == [("L", 18443, 8443), ("D", 1081, None), ("R", 9001, 3001)]
    assert c["tunnels"][2]["listen_host"] == "0.0.0.0"
    assert sp["delta-tel"]["protocol"] == "telnet" and "putty_session" not in sp["delta-tel"]


@pytest.mark.parametrize("order", ["xml_first", "reg_first"])
def test_import_links_superputty_to_putty(store, order):
    async def go():
        core, _ = await make_core(store)
        files = [("Sessions.XML", SUPERPUTTY_XML.encode()), ("putty.reg", PUTTY_REG.encode())]
        if order == "reg_first":
            files.reverse()
        results = [await core.import_sessions("file", data=d, filename=n) for n, d in files]
        s = store.find_session("alpha-dir")
        assert [(t["type"], t["listen_port"]) for t in s["tunnels"]] == [("L", 16443), ("D", 1080), ("R", 9000)]
        assert s["key_file"].endswith("alpha.ppk") and s["agent_forward"] is True and s["keepalive"] == 20
        assert sum(r["linked_putty"] for r in results) == 1
        assert store.find_session("via-proxy")["jump_session"] == store.find_session("ALPHA k8s1 bastion")["id"]
        again = await core.import_sessions("file", data=SUPERPUTTY_XML.encode(), filename="Sessions.XML")
        assert again["added"] == 0 and again["linked_putty"] == 0                       # idempotent
        assert len(store.find_session("alpha-dir")["tunnels"]) == 3
        await core.shutdown()
    run(go())


def test_tunnel_propagates_close_http10():
    """Regression: server closes after replying -> local client must see EOF (was a hang: close() without shutdown)."""
    import socket
    import threading
    import paramiko
    from dvsynq.transports import pump

    srv = socket.socket()
    srv.bind(("127.0.0.1", 0))
    srv.listen(5)

    def http10():
        c, _ = srv.accept()
        c.recv(1024)
        c.sendall(b"HTTP/1.0 200 OK\r\n\r\nBODY")
        c.close()                                   # close after reply, like HTTP/1.0
    threading.Thread(target=http10, daemon=True).start()

    class FakeChan:
        """paramiko-like channel backed by a socketpair: what pump() sees on the SSH side."""
        def __init__(self, s):
            self.s, self.closed = s, False
        def recv(self, n): return self.s.recv(n)
        def sendall(self, d): self.s.sendall(d)
        def shutdown_write(self): self.s.shutdown(socket.SHUT_WR)
        def close(self): self.closed = True; self.s.close()

    # local client <-> [pump] <-> "channel" <-> [pump] <-> http server
    cl_a, cl_b = socket.socketpair()
    ch_a, ch_b = socket.socketpair()
    up = socket.create_connection(srv.getsockname())
    pump(FakeChan(ch_a), cl_b)
    pump(FakeChan(ch_b), up)
    cl_a.settimeout(5)
    cl_a.sendall(b"GET / HTTP/1.0\r\n\r\n")
    data = b""
    while True:
        d = cl_a.recv(4096)                          # raises socket.timeout on the old behaviour
        if not d:
            break
        data += d
    assert data.endswith(b"BODY")
    assert paramiko  # paramiko importable (pump is used with real channels in tunnels.py)
