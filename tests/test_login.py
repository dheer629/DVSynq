"""Signing in: password, keyboard-interactive, a second factor, keys plus a code, jump hosts. Each server counts the attempts it saw."""
import asyncio

import paramiko
import pytest

from dvsynq import testing
from dvsynq.config import Store
from tests.test_all import make_core

KEY = paramiko.Ed25519Key if hasattr(paramiko.Ed25519Key, "generate") else paramiko.ECDSAKey


class Gate(testing._Server):
    """ways: what must succeed, one after another. "kbd": Password, then Verification code. "code": only the code. "off": offered, but switched off."""
    ways, code, log, key = ("password",), "123456", None, None

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.done = 0

    def get_allowed_auths(self, u):
        w = type(self).ways[min(self.done, len(type(self).ways) - 1)]
        return {"password": "password", "kbd": "publickey,keyboard-interactive", "code": "publickey,keyboard-interactive", "both": "publickey,password,keyboard-interactive",
                "off": "password,keyboard-interactive", "publickey": "publickey"}[w]

    def step(self, good):
        if not good:
            return paramiko.AUTH_FAILED
        self.done += 1
        return paramiko.AUTH_SUCCESSFUL if self.done >= len(type(self).ways) else paramiko.AUTH_PARTIALLY_SUCCESSFUL

    def check_auth_password(self, u, p):
        self.log.append(("password", p))
        return self.step(p == self.pw)

    def check_auth_publickey(self, u, key):
        self.log.append(("key", key.get_name()))
        return self.step(self.key is not None and key.asbytes() == self.key.asbytes() and type(self).ways[self.done] == "publickey")

    def check_auth_interactive(self, u, sub):
        w = type(self).ways[self.done]
        if w == "off":
            return paramiko.AUTH_FAILED
        self.stage = "code" if w == "code" else "pw"
        if w == "code":
            return paramiko.InteractiveQuery("Second factor", "Your phone has a code\x1b[2J", ("Verification code: ", True))
        return paramiko.InteractiveQuery("", "", ("Password: ", False))

    def check_auth_interactive_response(self, r):
        self.log.append((self.stage, *r))
        if self.stage == "pw":
            self.good = list(r) == [self.pw]
            if type(self).ways[self.done] == "both":
                return self.step(self.good)
            self.stage = "code"                              # a wrong password is not told before the code, as PAM does
            return paramiko.InteractiveQuery("", "", ("Verification code: ", True))
        return self.step(getattr(self, "good", True) and list(r) == [self.code])


@pytest.fixture
def gate(monkeypatch):
    """gate(ways...) starts a server that demands them."""
    up = []

    def start(*ways, key=None, name="Gate"):
        cls = type(name, (Gate,), {"ways": ways, "log": [], "key": key})
        s = testing.TestSSHServer(pw="right")
        handle = s._handle

        def with_cls(c):
            testing._Server, old = cls, testing._Server
            try:
                t = paramiko.Transport(c)
                t.add_server_key(testing.HOST_KEY)
                srv = cls(s.user, s.pw)
                srv.transport = t
                t.start_server(server=srv)
            finally:
                testing._Server = old
            while t.is_active():
                ch = t.accept(1)
                if ch is None:
                    continue
                sock = srv.direct.pop(ch.get_id(), None)
                if sock is not None:
                    sock.settimeout(None)
                    testing._bridge(ch, sock)
                else:
                    import threading
                    threading.Thread(target=s._session, args=(srv, ch), daemon=True).start()
        assert handle
        s._handle = with_cls
        s.log = cls.log
        up.append(s)
        return s
    yield start
    for s in up:
        s.close()


def sign_in(tmp_path, server, typed, saved=None, **sess):
    """Opens a tab, types the answers one after another, and returns (status, text, reason)."""
    async def go():
        core, _ = await make_core(Store(tmp_path))
        s = core.store.upsert_session({"name": "gw", "host": "127.0.0.1", "port": server.port, "username": "tester", "auth": "auto", **sess, **({"save_password": True} if saved else {})}, saved)
        if saved:
            core.store.secrets.set(f"session:{s['id']}", saved)
        task = asyncio.ensure_future(core.tabs.open(core.store.find_session(s["id"]), saved))
        todo, prompts, tab = list(typed), 0, None
        for _ in range(400):
            await asyncio.sleep(0.03)
            tab = next(iter(core.tabs.tabs.values()), None)
            if not tab:
                continue
            if tab.prompt_fut is not None and not tab.prompt_fut.done() and todo:
                prompts += 1
                core.tabs.write(tab, todo.pop(0))
            elif tab.status in ("connected", "error", "closed") and tab.prompt_fut is None:
                break
            elif not todo and tab.prompt_fut is not None and not tab.prompt_fut.done():
                break
        await asyncio.sleep(0.3)
        r = (tab.status, tab.stream, tab.reason or "", prompts)
        await task
        await core.shutdown()
        return r
    return asyncio.run(go())


def test_password_then_code(gate, tmp_path):
    s = gate("kbd")
    st, text, _, n = sign_in(tmp_path, s, ["right\r", "123456\r"])
    assert st == "connected" and n == 2 and "tester@127.0.0.1's password: " in text and "Verification code: 123456" in text and "right" not in text.replace("password", ""), text
    assert s.log == [("pw", "right"), ("code", "123456")]


def test_saved_password_and_only_the_code_is_asked(gate, tmp_path):
    s = gate("kbd")
    st, text, _, n = sign_in(tmp_path, s, ["123456\r"], saved="right")
    assert st == "connected" and n == 1 and "password" not in text.lower() and s.log == [("pw", "right"), ("code", "123456")], (text, s.log)


def test_wrong_code_can_be_tried_again(gate, tmp_path):
    s = gate("kbd")
    st, text, _, n = sign_in(tmp_path, s, ["right\r", "000000\r", "right\r", "123456\r"])
    assert st == "connected" and n == 4 and text.count("Access denied") == 1


def test_key_and_code(gate, tmp_path):
    k = paramiko.ECDSAKey.generate()
    k.write_private_key_file(str(tmp_path / "id"))
    s = gate("publickey", "code", key=k)
    st, text, _, n = sign_in(tmp_path, s, ["123456\r"], key_file=str(tmp_path / "id"))
    assert st == "connected" and n == 1 and "Your phone has a code" in text and "\x1b[2J" not in text, text
    assert s.log == [("key", k.get_name()), ("code", "123456")]


def test_password_and_then_a_code_as_two_steps(gate, tmp_path):
    s = gate("password", "code")
    st, _, _, n = sign_in(tmp_path, s, ["right\r", "123456\r"])
    assert st == "connected" and s.log == [("password", "right"), ("code", "123456")] and n == 2


@pytest.mark.parametrize("ways", [("password",), ("both",)])
def test_a_wrong_password_is_sent_once(gate, tmp_path, ways):
    s = gate(*ways)
    st, text, _, _ = sign_in(tmp_path, s, ["wrong\r", "right\r"])
    assert st == "connected" and [x[1] for x in s.log] == ["wrong", "right"] and text.count("Access denied") == 1, (s.log, text)


def test_a_saved_wrong_password_is_sent_once(gate, tmp_path):
    s = gate("both")
    st, _, _, n = sign_in(tmp_path, s, ["right\r"], saved="old")
    assert st == "connected" and n == 1 and [x[1] for x in s.log] == ["old", "right"], s.log


def test_keyboard_interactive_offered_but_switched_off(gate, tmp_path):
    s = gate("off")
    st, _, _, n = sign_in(tmp_path, s, ["right\r"])
    assert st == "connected" and s.log == [("password", "right")], s.log


def test_ctrl_c_and_three_wrong_answers(gate, tmp_path):
    st, text, why, _ = sign_in(tmp_path, gate("kbd"), ["right\r", "\x03"])
    assert st == "closed" and why == "cancelled", (st, why, text)
    s = gate("both")
    st, text, _, n = sign_in(tmp_path, s, ["a\r", "b\r", "c\r", "d\r", "e\r"])
    assert st == "error" and "authentication failed" in text and len(s.log) == n <= 4, (st, text, s.log)


def test_key_only_server_is_explained(gate, tmp_path):
    s = gate("publickey", key=paramiko.ECDSAKey.generate())
    st, text, _, n = sign_in(tmp_path, s, ["x\r"])
    assert st == "error" and n == 0 and "accepts only keys" in text


def test_command_line_says_what_is_missing(gate, tmp_path):
    from dvsynq.transports import TransportError, open_ssh_client
    s = gate("kbd")
    with pytest.raises(TransportError, match="also asks for “Verification code:”"):
        open_ssh_client({"id": "", "name": "x", "host": "127.0.0.1", "port": s.port, "username": "tester", "auth": "password"}, Store(tmp_path), "right")


def test_jump_host_with_a_password_is_never_taken_for_the_target(gate, tmp_path):
    """The gateway asks for its password: its shell must not appear as the shell of the target."""
    for i, ways in enumerate((("password",), ("kbd",))):
        gw, target = gate(*ways, name="Gw"), gate("password", name="Target")
        typed = ["right\r"] + (["123456\r"] if ways == ("kbd",) else []) + ["right\r"]
        st, text, _, n = sign_in(tmp_path / str(i), target, typed, jump_session="not-saved", jump={"host": "localhost", "port": gw.port, "username": "tester"})
        assert st == "connected" and "tester@localhost's password: " in text and "tester@127.0.0.1's password: " in text, (st, text)
        assert ("password", "right") in target.log and n == len(typed)


def test_jump_host_without_a_question(gate, tmp_path):
    """Command line and tunnels have nobody to ask: the message names the jump host."""
    from dvsynq.transports import TransportError, open_ssh_client
    gw, target = gate("password", name="Gw"), gate("password", name="Target")
    with pytest.raises(TransportError, match="the jump host 'localhost' was not opened"):
        open_ssh_client({"id": "", "name": "x", "host": "127.0.0.1", "port": target.port, "username": "tester", "auth": "password", "jump_session": "no", "jump": {"host": "localhost", "port": gw.port, "username": "tester"}}, Store(tmp_path), "right")
    assert not target.log and not gw.log


@pytest.mark.parametrize("text, ours", [("Password: ", True), ("tester's Password:", True), ("LDAP password for tester:", True), ("Passwort: ", True), ("Enter passphrase:", True),
                                        ("New password: ", False), ("Retype new password: ", False), ("(current) UNIX password: ", False), ("One-time password: ", False), ("Verification code: ", False), ("PASSCODE: ", False)])
def test_which_question_gets_the_saved_password(text, ours):
    from dvsynq.transports import login
    asked = []

    class Server:
        auth_timeout, offered, inside = 30, ["keyboard-interactive"], False

        def types(self, u):
            return self.offered

        def is_authenticated(self):
            return self.inside

        def is_active(self):
            return True

        def auth_interactive(self, u, answer):
            self.got = answer("", "", [(text, False)])
            self.inside = True
            return []
    s = Server()
    login(s, "tester", "saved", "tester@host's password: ", lambda t, echo: asked.append((t, echo)) or "typed", None)
    assert (s.got == ["saved"] and not asked) if ours else (s.got == ["typed"] and asked == [(text if text.endswith(" ") else text + " ", False)])


def test_dvsynq_ends_while_a_server_is_asking(gate, tmp_path):
    """The window is closed at the question for the code: no hidden program may stay behind."""
    import subprocess
    import sys
    from pathlib import Path
    s = gate("kbd")
    code = f"""import asyncio, time
from dvsynq.__main__ import start_server, _free_port
core, url, loop, stop = start_server(_free_port(), {str(tmp_path / 'd')!r})
t = asyncio.run_coroutine_threadsafe(core.tabs.open({{'name': 'x', 'protocol': 'ssh', 'host': '127.0.0.1', 'port': {s.port}, 'username': 'tester', 'auth': 'password', 'id': 'q'}}, None), loop).result(20)
for _ in range(100):
    if 'password: ' in t.stream: break
    time.sleep(0.05)
print(t.status); stop()"""
    r = subprocess.run([sys.executable, "-c", code], cwd=Path(__file__).parents[1], capture_output=True, text=True, timeout=25)
    assert r.stdout.strip() == "need_password" and r.returncode == 0, r.stderr[-500:]
