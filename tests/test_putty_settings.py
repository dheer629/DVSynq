"""Settings of PuTTY and SuperPuTTY: what is taken over, and that a choice made in DVSynq stays."""
import socket
import sys
import time

import pytest

from dvsynq import importers as I  # noqa: E741,N812
from dvsynq.config import SESSION_FIELDS, Store
from dvsynq.terminal_mgr import TabManager
from dvsynq.tunnels import Tunnel, remote_unlisten


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path / "data")


def putty(**v):
    return I._putty_session("x", lambda k, d="": v.get(k, d))


@pytest.mark.parametrize("name,codec", [
    ("UTF-8", ""), ("", ""), ("ISO-8859-1:1998 (Latin-1, West Europe)", "latin-1"), ("ISO-8859-15:1999 (Latin-9, \"euro\")", "iso-8859-15"),
    ("Win1252 (Western)", "cp1252"), ("Win1251 (Cyrillic)", "cp1251"), ("CP437", "cp437"), ("CP850 (Western)", "cp850"), ("KOI8-R (Cyrillic)", "koi8-r"),
    ("KOI8-U (Ukrainian)", "koi8-u"), ("932", "cp932"), ("65001", ""), ("CP99999", ""), ("Use font encoding", "")])
def test_charset(name, codec):
    assert I.putty_charset(name) == codec


def test_list_with_escapes():
    assert I.putty_map(r"A=1,B=x\,y\=z,C=c:\\tmp,D=") == {"A": "1", "B": "x,y=z", "C": "c:\\tmp", "D": ""}
    assert I.putty_map("") == {}


def test_only_what_was_changed():
    s = putty(HostName="h", CloseOnExit=1, WarnOnClose=1, Beep=1, LocalEcho=2, ScrollbackLines=2000, BackspaceIsDelete=1, TCPNoDelay=1, CurType=0)
    assert not set(s) & (set(I.PUTTY_OPTIONS) - {"term_type"})
    for k in I.PUTTY_OPTIONS:
        assert k in SESSION_FIELDS, k


def test_values_that_make_no_sense_do_not_stop_the_import():
    s = putty(HostName="h", Beep="loud", CurType=77, LocalEcho=-3, CloseOnExit="", Protocol="serial", SerialParity=99, SerialStopHalfbits=0, SerialFlowControl=55)
    assert s["parity"] == "S" and s["flow_control"] == "" and "bell" not in s and "cursor_style" not in s


def test_close_on_exit_numbers():
    assert putty(CloseOnExit=2)["close_on_exit"] == "always"
    assert "close_on_exit" not in putty(CloseOnExit=0)               # never: what DVSynq does anyway


def test_what_the_user_chose_stays():
    p = putty(HostName="h", Compression=1, BackspaceIsDelete=0, Beep=2, WinTitle="old")
    s = {"bell": "none", "window_title": "mine", "backspace": ""}
    assert I.merge_putty_options(s, p)
    assert (s["bell"], s["window_title"], s["compression"], s["backspace"]) == ("none", "mine", True, "ctrl-h")


def test_one_local_port_one_forward():
    s = {"tunnels": [{"type": "D", "listen_port": 4400}, {"type": "R", "listen_port": 80}]}
    I.merge_putty_into(s, putty(HostName="h", PortForwardings="L4400=a:22,L80=b:80,R80=c:80,D81="))
    assert [(t["type"], t["listen_port"]) for t in s["tunnels"]] == [("D", 4400), ("R", 80), ("L", 80), ("D", 81)]


def test_host_of_the_saved_session():
    s = {"host": "", "port": 22}
    I.merge_putty_into(s, putty(HostName="web.example.net", PortNumber=2022))
    assert (s["host"], s["port"]) == ("web.example.net", 2022)


@pytest.mark.parametrize("args,want", [
    ("-C -N", {"compression": True, "no_shell": True}), ("-sercfg 9600,8,n,1,N", {"baud": 9600, "data_bits": 8, "parity": "N", "stop_bits": 1, "flow_control": ""}),
    ("-sercfg 115200,1.5,R", {"baud": 115200, "stop_bits": 1.5, "flow_control": "rtscts"}), ("-pw secret -A", {"agent_forward": True}),
    ("-sessionlog c:\\a.log -X", {"log_session": True, "x11": True}), ("-4 -ssh -noagent", {})])
def test_extra_args(args, want):
    assert I.parse_putty_args(args) == want


def test_no_password_in_the_notes():
    assert I._without_password('-L 1:a:2 -pw "two words" -C') == "-L 1:a:2 -C"
    assert I._without_password("-pw x") == "" and I._without_password("-pwfile c:\\p") == "-pwfile c:\\p"


def test_earlier_imports_get_the_options_once_and_no_tunnels_again(store, monkeypatch):
    p = putty(HostName="h", BackspaceIsDelete=0, PortForwardings="L4400=a:22")
    monkeypatch.setattr(I, "putty_all", lambda: {"old": p})
    s = store.upsert_session({"name": "old", "host": "h", "putty_session": "old", "putty_rev": 2, "tunnels": []})        # the user took the tunnel out
    m = TabManager.__new__(TabManager)
    m.store = store
    assert m._repair_from_putty(s)
    s = store.find_session(s["id"])
    assert s["backspace"] == "ctrl-h" and s["tunnels"] == [] and s["putty_rev"] == 3
    s = store.upsert_session(dict(s, backspace=""))
    assert not m._repair_from_putty(s) and s["backspace"] == ""


def test_a_socks_port_is_no_way_to_a_server(store, monkeypatch):
    monkeypatch.setattr(I, "putty_all", lambda: {})
    m = TabManager.__new__(TabManager)
    m.store, m.tabs = store, {}
    d = store.upsert_session({"name": "a socks", "host": "h", "tunnels": [{"type": "D", "listen_port": 4400}]})
    me = {"id": "me", "host": "localhost", "port": 4400}
    assert m._provider_of(4400, me, "L") is None and m._provider_of(4400, me)["id"] == d["id"]
    z = store.upsert_session({"name": "z forward", "host": "h", "tunnels": [{"type": "L", "listen_port": 4400, "dest_host": "x", "dest_port": 22}]})
    assert m._provider_of(4400, me, "L")["id"] == z["id"]


def test_ports_are_free_at_once():
    class Client:
        def get_transport(self):
            return self
    ts = [Tunnel({"type": "L", "listen_port": 0, "dest_host": "x", "dest_port": 1}, Client(), owner="t") for _ in range(10)]
    for t in ts:
        t.start()
    a = time.time()
    for t in ts:
        t.stop()
    assert time.time() - a < 0.4
    for t in ts:
        with socket.socket() as s:
            assert s.connect_ex(("127.0.0.1", t.listen_port)) != 0


def test_no_answer_is_awaited_on_a_dead_line():
    said = []

    class Tr:
        _dvs_remote_ports = {("", 80): print}

        def is_active(self):
            return True

        def global_request(self, kind, data, wait):
            said.append((kind, data, wait))
    tr = Tr()
    tr.__dict__["_dvs_remote_ports"] = {("", 80): print}
    remote_unlisten(tr, "", 80)
    assert said == [("cancel-tcpip-forward", ("", 80), False)]


@pytest.mark.skipif(sys.platform != "win32", reason="the registry of Windows")
def test_real_registry():
    """PuTTY's own place in the registry. Only the two sessions made here are touched."""
    import winreg
    root = I.PUTTY_KEY + "\\"
    names = {"dvsynq%20test%20till": {"HostName": "till.example.net", "PortNumber": 2022, "BackspaceIsDelete": 0, "Compression": 1, "WinTitle": "Till", "PortForwardings": "L4400=a:22,D4401="},
             "dvsynq%20test%20scale": {"Protocol": "serial", "SerialLine": "COM7", "SerialSpeed": 4800, "SerialParity": 2, "SerialFlowControl": 2}}
    try:
        for n, v in names.items():
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, root + n) as k:
                for a, b in v.items():
                    winreg.SetValueEx(k, a, 0, winreg.REG_DWORD if isinstance(b, int) else winreg.REG_SZ, b)
        I.putty_refresh()
        till, scale = I.putty_all()["dvsynq test till"], I.putty_all()["dvsynq test scale"]
    finally:
        for n in names:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, root + n)
        I.putty_refresh()
    assert (till["port"], till["backspace"], till["compression"], till["window_title"]) == (2022, "ctrl-h", True, "Till")
    assert [(t["type"], t["listen_port"]) for t in till["tunnels"]] == [("L", 4400), ("D", 4401)]
    assert (scale["serial_port"], scale["baud"], scale["parity"], scale["flow_control"]) == ("COM7", 4800, "E", "rtscts")


def test_keepalive_off_and_general_setting(store):
    from dvsynq.transports import keepalive_of
    store.settings["keepalive_seconds"] = 75
    assert [keepalive_of({"keepalive": k}, store) for k in (0, 30, 12, None)] == [0, 75, 12, 75]
    store.settings["keepalive_seconds"] = 0
    assert keepalive_of({"keepalive": 30}, store) == 0


@pytest.mark.parametrize("choice,far_echo,typed,shown,sent", [
    ("", False, "ab\x7fc\r", "ab\b \bc\r\n", "ac\r\n"), ("on", False, "x\r", "x\r\n", "x\r\n"), ("off", False, "x\r", "", "x\r\n"),
    ("", True, "ab\x7f\r", "", "ab\x7f\r"), ("on", True, "x\r", "x\r\n", "x\r"), ("", False, "ab\x03", "ab", "ab\x03"), ("", False, "é\r", "é\r\n", "é\r\n"),
    ("", False, "one\rtwo\r", "one\r\ntwo\r\n", "one\r\ntwo\r\n")])
def test_local_echo_and_line_editing(choice, far_echo, typed, shown, sent):
    from dvsynq.transports import RawTransport
    out = []
    t = RawTransport({"local_echo": choice}, None, out.append, None)
    t.remote_echo, t._line = far_echo, ""
    assert b"".join(t._typed(c.encode()) for c in typed).decode() == sent
    assert b"".join(out).decode() == shown
