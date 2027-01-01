"""Connection back-ends. All blocking I/O runs in worker threads; data is pushed
through callbacks (on_data(bytes), on_close(reason)).

Protocols: ssh (paramiko, keys/agent/password/keyboard-interactive, jump host),
telnet (RFC 854 with NAWS/TTYPE), raw TCP, serial (pyserial), local shell.
"""
from __future__ import annotations

import collections
import os
import re
import socket
import subprocess
import sys
import threading
from typing import Callable

from . import guard
from .config import IS_WINDOWS, Store, production

DataCb = Callable[[bytes], None]
CloseCb = Callable[[str], None]


class NeedPassword(Exception):
    """Raised when the server wants a password we do not have."""


class TransportError(Exception):
    pass


class Transport:
    protocol = "base"
    supports_exec = False
    supports_sftp = False

    def __init__(self, session: dict, store: Store, on_data: DataCb, on_close: CloseCb,
                 password: str | None = None, cols: int = 120, rows: int = 32):
        self.session = session
        self.store = store
        self.on_data = on_data
        self.on_close = on_close
        self.password = password
        self.cols, self.rows = cols, rows
        self.closed = False
        self._closed_once = threading.Lock()
        self._out: collections.deque = collections.deque()       # what was typed or pasted and is not sent yet
        self._out_new = threading.Condition()
        self._out_runs = False
        self._fit: tuple | None = None

    # lifecycle ------------------------------------------------------------
    def connect(self) -> None:  # blocking
        raise NotImplementedError

    def start_reader(self) -> None:
        threading.Thread(target=self._reader_guard, daemon=True, name=f"rd-{self.protocol}").start()

    def _reader_guard(self) -> None:
        reason = "closed"
        try:
            self._reader()
        except Exception as e:  # pragma: no cover - depends on network
            reason = f"error: {e}"
        self._fire_close(reason)

    def _reader(self) -> None:
        raise NotImplementedError

    def _fire_close(self, reason: str) -> None:
        if self._closed_once.acquire(blocking=False):
            self.closed = True
            try:
                self.on_close(reason)
            except Exception:
                pass

    def write(self, data: bytes) -> None:
        """Sends, and waits as long as the other side takes no more."""
        raise NotImplementedError

    def send(self, data: bytes) -> None:
        """Never waits: a thread of this terminal does the sending. A server that stops reading must not stop the other terminals."""
        with self._out_new:
            if data == b"\x03" and self._out:
                self._out.clear()                        # Ctrl+C: the rest of a paste is not wanted any more
            self._out.extend(data[i:i + 32768] for i in range(0, len(data), 32768))
            if self._out_runs:
                self._out_new.notify()
            else:
                self._out_runs = True
                threading.Thread(target=self._sender, daemon=True, name=f"wr-{self.protocol}").start()

    def _sender(self) -> None:
        while True:
            with self._out_new:
                if not self._out:
                    self._out_new.wait(30)
                if self.closed or not self._out:          # half a minute without a key: the next one starts a new thread
                    self._out.clear()
                    self._out_runs = False
                    return
                data = self._out.popleft()
            try:
                self.write(data)
            except Exception as e:                        # noqa: BLE001
                with self._out_new:
                    self._out.clear()
                    self._out_runs = False
                if not self.closed:
                    self._fire_close(f"write failed: {e}")
                return

    def resize(self, cols: int, rows: int) -> None:
        """Tells the other side. Can wait, as write does."""
        self.cols, self.rows = cols, rows

    def fit(self, cols: int, rows: int) -> None:
        """Never waits. Of several sizes only the last one matters."""
        with self._out_new:
            runs, self._fit = self._fit, (cols, rows)
        self.cols, self.rows = cols, rows
        if runs is None:
            threading.Thread(target=self._fitter, daemon=True).start()

    def _fitter(self) -> None:
        while not self.closed:
            want = self._fit
            try:
                self.resize(*want)
            except Exception:                             # noqa: BLE001
                pass
            with self._out_new:
                if self._fit == want:
                    self._fit = None
                    return

    def close(self) -> None:
        self.closed = True


# =========================================================================== SSH
class _NewKeyPolicy:
    """A server that was never seen: guard.unknown_key trusts and remembers it, or asks the user."""

    def __init__(self, store: Store, prod: bool):
        self.store, self.prod, self.said = store, prod, ""

    def missing_host_key(self, client, hostname, key):  # paramiko API
        def said(text):
            self.said = text
        st = self.store.settings
        mode = st.get("host_keys", "prod")
        if mode == "prod" and st.get("prod_guard") is False:      # the switch at the top says NORMAL
            mode = "show"
        guard.unknown_key(self.store.root / "known_hosts", hostname, key, mode, self.prod, said)


def _ssh_client(store: Store, prod: bool = False):
    import paramiko
    kh = store.root / "known_hosts"
    kh.touch(exist_ok=True)
    c = paramiko.SSHClient()
    c.load_host_keys(str(kh))
    c.set_missing_host_key_policy(_NewKeyPolicy(store, prod))  # type: ignore[arg-type]
    return c


# ---- connection sharing: an SSH connection that is already open in a tab is reused as a jump host
# (like PuTTY's "share SSH connections" / OpenSSH ControlMaster) - no second login, no second 2FA prompt.
LIVE_CLIENTS: dict[str, object] = {}


def _live_client(session_id: str):
    c = LIVE_CLIENTS.get(session_id)
    try:
        if c is not None and c.get_transport() and c.get_transport().is_active():
            return c
    except Exception:
        pass
    LIVE_CLIENTS.pop(session_id, None)
    return None


def _is_loopback(h: str) -> bool:
    return (h or "").lower() in ("localhost", "::1") or (h or "").startswith("127.")


def proxy_applies(proxy: dict | None, host: str) -> bool:
    if not proxy or proxy.get("type") in (None, "", "none"):
        return False
    if _is_loopback(host) and not proxy.get("localhost"):
        return False                                   # PuTTY default: never proxy connections to this PC
    import fnmatch
    for pat in re.split(r"[,\s]+", proxy.get("exclude") or ""):
        if pat and (fnmatch.fnmatch(host.lower(), pat.lower()) or host.lower().endswith(pat.lower().lstrip("*"))):
            return False
    return True


def _recv_exact(sock, n: int) -> bytes:
    buf = b""
    while len(buf) < n:
        d = sock.recv(n - len(buf))
        if not d:
            raise TransportError("the proxy closed the connection")
        buf += d
    return buf


def command_socket(cmd: str):
    """A socket whose other end is the input and output of a program, for example plink -nc or nc -X.
    (paramiko.ProxyCommand waits with select(), which Windows has only for sockets, and it removes the backslashes of Windows paths.)"""
    import shlex
    try:
        p = subprocess.Popen(cmd if IS_WINDOWS else shlex.split(cmd), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, ValueError) as e:
        raise TransportError(f"the local proxy command did not start: {e}") from None
    ours, theirs = socket.socketpair()
    said = bytearray()

    def errors():
        while (d := p.stderr.read(4096)):
            del said[:-2000]
            said.extend(d)

    def to_program():
        try:
            while (d := theirs.recv(65536)):
                p.stdin.write(d)
        except OSError:
            pass
        finally:
            p.terminate()

    def from_program():
        try:
            while (d := p.stdout.read(65536)):
                theirs.sendall(d)
        except OSError:
            pass
        finally:
            try:
                theirs.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            theirs.close()
            p.wait()
    threads = [threading.Thread(target=f, daemon=True) for f in (errors, to_program, from_program)]
    for t in threads:
        t.start()
    try:
        code = p.wait(0.4)                                   # a wrong option or name: say what the program said
    except subprocess.TimeoutExpired:
        return ours
    threads[0].join(1)
    if code:
        ours.close()
        raise TransportError(f"the local proxy command ended with code {code}: {said.decode('utf-8', 'replace').strip()[-300:] or 'it said nothing'}")
    return ours


def proxy_socket(proxy: dict, host: str, port: int, user: str = "", timeout: float = 15):
    """A socket to host:port through a SOCKS4/4a, SOCKS5, HTTP CONNECT or Telnet proxy, or a local proxy command."""
    import socket as _s
    typ = proxy.get("type")
    ph, pp = proxy.get("host") or "127.0.0.1", int(proxy.get("port") or 0)
    if typ == "cmd":
        cmd = proxy.get("command") or ""
        if not cmd:
            raise TransportError("local proxy command is empty (PuTTY: Connection -> Proxy -> Telnet/Local command)")
        cmd = (cmd.replace("%host", host).replace("%port", str(port)).replace("%user", user or "")
               .replace("%proxyhost", ph).replace("%proxyport", str(pp)).replace("%pass", proxy.get("password") or "")
               .replace("%%", "%"))
        return command_socket(cmd)
    try:
        sock = _s.create_connection((ph, pp), timeout=timeout)
    except OSError as e:
        hint = (" It is normally provided by another session's tunnel (for example D" + str(pp) + ") - connect that session first."
                if _is_loopback(ph) else "")
        raise TransportError(f"the {typ.upper()} proxy {ph}:{pp} is not reachable ({e}).{hint}") from None
    sock.settimeout(timeout)
    pu, pw = proxy.get("username") or "", proxy.get("password") or ""
    try:
        if typ == "socks5":
            sock.sendall(b"\x05\x02\x00\x02" if pu else b"\x05\x01\x00")
            ver, meth = _recv_exact(sock, 2)
            if meth == 0x02:
                ub, wb = pu.encode(), pw.encode()                      # the length is in bytes: an umlaut has two
                if len(ub) > 255 or len(wb) > 255:
                    raise TransportError("SOCKS5 allows at most 255 bytes for the user name and the password")
                sock.sendall(b"\x01" + bytes([len(ub)]) + ub + bytes([len(wb)]) + wb)
                if _recv_exact(sock, 2)[1] != 0:
                    raise TransportError("SOCKS5 proxy rejected the user name / password")
            elif meth != 0x00:
                raise TransportError("SOCKS5 proxy wants an authentication method DVSynq does not support")
            hb = host.encode()
            sock.sendall(b"\x05\x01\x00\x03" + bytes([len(hb)]) + hb + int(port).to_bytes(2, "big"))
            rep = _recv_exact(sock, 4)
            if rep[1] != 0:
                why = {1: "general failure", 2: "not allowed by ruleset", 3: "network unreachable", 4: "host unreachable",
                       5: "connection refused", 6: "TTL expired", 7: "command not supported", 8: "address type not supported"}
                raise TransportError(f"SOCKS5 proxy {ph}:{pp} could not reach {host}:{port}: {why.get(rep[1], rep[1])}")
            alen = {1: 4, 4: 16}.get(rep[3]) or _recv_exact(sock, 1)[0]
            _recv_exact(sock, alen + 2)
        elif typ == "socks4":
            ip = b"\x00\x00\x00\x01"                                   # SOCKS4a: let the proxy resolve the name
            try:
                ip = _s.inet_aton(host)
                tail = b""
            except OSError:
                tail = host.encode() + b"\x00"
            sock.sendall(b"\x04\x01" + int(port).to_bytes(2, "big") + ip + pu.encode() + b"\x00" + tail)
            rep = _recv_exact(sock, 8)
            if rep[1] != 0x5A:
                raise TransportError(f"SOCKS4 proxy {ph}:{pp} refused the connection to {host}:{port}")
        elif typ == "http":
            import base64
            req = f"CONNECT {host}:{port} HTTP/1.1\r\nHost: {host}:{port}\r\n"
            if pu:
                req += "Proxy-Authorization: Basic " + base64.b64encode(f"{pu}:{pw}".encode()).decode() + "\r\n"
            sock.sendall((req + "\r\n").encode())
            head = b""
            while b"\r\n\r\n" not in head and len(head) < 65536:
                d = sock.recv(1)                       # not more than the answer of the proxy: the greeting of the SSH server can follow at once
                if not d:
                    break
                head += d
            line = head.split(b"\r\n", 1)[0].decode("latin-1")
            if " 200" not in line:
                raise TransportError(f"HTTP proxy {ph}:{pp} refused CONNECT {host}:{port}: {line}")
        elif typ == "telnet":
            cmd = (proxy.get("command") or "connect %host %port\\n").replace("%host", host).replace("%port", str(port))
            cmd = cmd.replace("\\n", "\n").replace("\\r", "\r").replace("%user", pu).replace("%pass", pw)
            sock.sendall(cmd.encode())
        else:
            raise TransportError(f"unknown proxy type {typ}")
    except TransportError:
        sock.close()
        raise
    except OSError as e:
        sock.close()
        raise TransportError(f"proxy {ph}:{pp} failed: {e}") from None
    sock.settimeout(None)
    return sock


def keepalive_of(session: dict, store) -> int:
    """Seconds, 0 = off. A session that was never changed (30) follows the general setting."""
    ka = session.get("keepalive")
    return int((store.settings.get("keepalive_seconds", 30) if ka in (None, "", 30) else ka) or 0)


class LoginCancelled(TransportError):
    pass


def _login_transport():
    """paramiko's transport, which also remembers which ways to sign in the server offers."""
    import paramiko

    class T(paramiko.Transport):
        offered: list | None = None

        def types(self, username: str) -> list:
            if self.offered is None:                          # the first question of a connection is free: servers do not count it as a failed attempt
                try:
                    self.offered = self.auth_none(username)
                except paramiko.BadAuthenticationType as e:
                    self.offered = list(e.allowed_types)
            return self.offered

        def auth_publickey(self, username, key, event=None):
            offered = self.types(username)
            if self.is_authenticated():
                return []
            if "publickey" not in offered:                    # every refused key would count as a failed attempt
                raise paramiko.BadAuthenticationType("this server takes no keys", offered)
            self.offered = super().auth_publickey(username, key, event) or self.offered
            return [] if self.is_authenticated() else self.offered

        def auth_interactive_dumb(self, username, handler=None, submethods=""):
            raise paramiko.AuthenticationException("the key was accepted, the server wants more")      # login() goes on from here
    return T


_PASSWORD = re.compile(r"pass ?(word|phrase)|passwor?t|kennwort|contrase|mot de passe|senha|mật khẩu|密码|密碼|パスワード|암호", re.I)


_ANOTHER = re.compile(r"\b(new|re-?type|re-?enter|repeat|again|verify|confirm|current|old|one.?time|otp|token|second|neues?|wiederhol\w*|nouveau|nueva)\b|\(current\)", re.I)      # not the password of the session


def login(tr, username: str, password: str | None, label: str, ask=None, say=None) -> None:
    """Signs in with a password and with whatever else the server asks (a code, a token, a new password), as PuTTY does.
    password: a saved or typed one. It answers the first question for a password and is never sent twice.
    ask(text, echo): shows a question of the server in the terminal and returns the answer, None when the user gives up. Without it (command line,
    jump hosts, tunnels) only the password can be given."""
    import paramiko
    box, stage = [password] if password else [], {"asked": 0, "stop": False, "unknown": ""}

    def answer(title, instructions, prompts):
        out = []
        text = "\n".join(guard.clean(x) for t in (title, instructions) for x in str(t or "").splitlines() if x.strip())
        if text and say:
            say(text)
        for p, echo in prompts:
            p = guard.clean(p)
            stage["asked"] += 1
            secret = not echo and bool(_PASSWORD.search(p)) and not _ANOTHER.search(p)
            if box and (secret or ask is None and stage["asked"] == 1 and not _ANOTHER.search(p)):
                out.append(box.pop())
            elif ask is None:
                stage["unknown"] = p.strip()
                out.append("")
            else:
                a = None if stage["stop"] else ask(label if secret else p if p.endswith(" ") else p + " ", echo)
                stage["stop"] = stage["stop"] or a is None
                out.append(a or "")
        return out
    before, tr.auth_timeout = tr.auth_timeout, 300                 # a code can take a while to arrive
    left, broken = 3 if ask else 1, set()
    try:
        while True:
            ways = [w for w in tr.types(username) if w not in broken]
            if tr.is_authenticated():
                return
            way = next((w for w in ("keyboard-interactive", "password") if w in ways), None)
            if way is None:
                raise TransportError(f"authentication failed: Bad authentication type; allowed types: {list(tr.offered or [])}")
            asked = stage["asked"]
            try:
                if way == "password":
                    pw = box.pop() if box else ask(label, False) if ask else None
                    if pw is None:
                        if ask:
                            raise LoginCancelled("cancelled")
                        raise TransportError(f"authentication failed: the server also asks for “{stage['unknown'] or 'a password'}”. Open the session in a tab to answer it")
                    more = tr.auth_password(username, pw, fallback=False)
                else:
                    more = tr.auth_interactive(username, answer)
                if tr.is_authenticated():
                    return
                tr.offered = more                                  # this step was right, the server wants another one
                continue
            except paramiko.BadAuthenticationType as e:
                tr.offered, wrong = list(e.allowed_types), False
                broken.add(way)
            except paramiko.SSHException as e:
                if stage["stop"]:
                    raise LoginCancelled("cancelled") from None
                if not tr.is_active():
                    raise TransportError("authentication failed (the server closed the connection)") from e
                wrong = way == "password" or stage["asked"] > asked
                if not wrong:                                      # it asked nothing and refused: this way is switched off, the password was not used
                    broken.add(way)
            if wrong:
                left -= 1
                if stage["unknown"]:
                    raise TransportError(f"authentication failed: the server also asks for “{stage['unknown']}”. Open the session in a tab to answer it")
                if left <= 0:
                    raise TransportError("authentication failed")
                if say:
                    say("Access denied")
    finally:
        tr.auth_timeout = before


def finish_password_auth(client, session: dict, store: Store, username: str, password: str, ask=None, say=None):
    """Authenticate on a connection that is already open (it asked for a password). Wrong password: raises and the
    connection stays usable for the next try, as long as the server allows more attempts."""
    tr = client.get_transport()
    if not tr or not tr.is_active():
        raise TransportError("connection closed")
    login(tr, username, password, f"{username}@{session.get('host')}'s password: ", ask, say)
    ka = keepalive_of(session, store)
    if ka > 0:
        tr.set_keepalive(ka)
    return client


def _auth_hint(msg: str, key_file: str | None) -> str:
    """Say what to do when a server only takes keys (cloud VMs such as AWS EC2) or refuses the key given."""
    if "['publickey']" in msg and not key_file:
        return (msg + " - this server accepts only keys (like a cloud VM). Set Private key file in the session's "
                "Authentication settings: the key pair's .pem, a PuTTY .ppk or an OpenSSH key (Import key… copies it in).")
    if "['publickey']" in msg and key_file:
        return (msg + f" - the server did not accept {os.path.basename(key_file)}. Check the user name (cloud images use "
                "ec2-user, ubuntu, admin, centos or rocky) and that this is the key pair the server was created with.")
    return msg


def open_ssh_client(session: dict, store: Store, password: str | None, depth: int = 0, ask=None, say=None):
    """Return a connected paramiko.SSHClient (honours jump_session recursively)."""
    import paramiko
    if depth > 4:
        raise TransportError("jump host chain too deep")
    sock = None
    jump_client = None
    own_jump = True
    if session.get("jump_session"):
        js = store.find_session(session["jump_session"])
        if not js and session.get("jump"):              # PuTTY "SSH proxy" names a host, not a saved session
            j = session["jump"]
            js = next((x for x in store.sessions if x.get("host") == j.get("host") and int(x.get("port") or 22) == int(j.get("port") or 22)), None) \
                or {"id": "", "name": j.get("host"), "host": j.get("host"), "port": j.get("port") or 22,
                    "username": j.get("username") or session.get("username"), "protocol": "ssh", "auth": "auto"}
        if not js:
            raise TransportError(f"jump session '{session['jump_session']}' not found")
        live = _live_client(js.get("id", "")) if js.get("id") else None
        if live is not None:                             # the jump host is already open in a tab: share it
            jump_client, own_jump = live, False
        else:
            # A question for the password of the jump host must never leave this function as NeedPassword: the terminal would then
            # sign in to the jump host and show its shell as the shell of the target.
            jn, jpw = js.get("name") or js.get("host"), store.session_password(js["id"]) if js.get("id") else None
            for once in (True, False):
                try:
                    jump_client = open_ssh_client(js, store, jpw, depth + 1, ask, say)
                    break
                except NeedPassword as e:
                    if getattr(e, "client", None) is not None:
                        e.client.close()
                    if not ask or not once:
                        raise TransportError(f"the jump host '{jn}' was not opened: {e}. Open it in its own tab first, or save its password") from None
                    jpw = ask(f"Passphrase for the private key of the jump host '{jn}': ", False)
                    if not jpw:
                        raise LoginCancelled("cancelled") from None
        try:
            sock = jump_client.get_transport().open_channel(
                "direct-tcpip", (session["host"], int(session["port"] or 22)), ("127.0.0.1", 0), timeout=15)
        except Exception as e:
            raise TransportError(f"jump host {js.get('name') or js.get('host')} could not reach "
                                 f"{session['host']}:{session['port'] or 22}: {e}") from None
    elif proxy_applies(session.get("proxy"), session.get("host", "")):
        guard.check_program(session, store)
        sock = proxy_socket(session["proxy"], session["host"], int(session["port"] or 22), session.get("username") or "")

    session = store.resolve_credentials(session)
    client = _ssh_client(store, production(session))
    auth = session.get("auth", "auto")
    pw = password or store.session_password(session["id"]) or session.get("_identity_pw")
    key_file = os.path.expandvars(os.path.expanduser(session.get("key_file") or "")) or None
    kw = dict(
        hostname=session["host"], port=int(session["port"] or 22),
        username=session.get("username") or store.settings.get("default_username") or None,
        timeout=15, banner_timeout=20, auth_timeout=25, sock=sock,
        allow_agent=auth in ("auto", "agent"),
        look_for_keys=auth in ("auto", "key") and not key_file,
        key_filename=key_file if auth in ("auto", "key") else None,
        password=None,                                # login() gives it, once, to the question that asks for it
        passphrase=pw if auth in ("auto", "key") else None,
        transport_factory=_login_transport(),
        compress=bool(session.get("compression")),
    )
    if not kw["username"]:
        raise TransportError("username is required for SSH")
    if key_file and auth in ("auto", "key"):
        from . import ppk
        if not os.path.isfile(key_file):
            raise TransportError(f"private key file not found: {key_file}")
        if ppk.is_ppk(key_file):                      # PuTTY .ppk: paramiko reads only OpenSSH/PEM keys
            try:
                kw["pkey"] = ppk.load(key_file, pw)
                kw["key_filename"] = None
            except ppk.PPKPassphraseRequired as e:
                if auth == "key" or not pw:
                    raise NeedPassword(str(e)) from None
                kw["key_filename"] = None             # the saved password is the account's, not the key's: use it
            except ppk.PPKError as e:
                raise TransportError(f"PuTTY key {os.path.basename(key_file)}: {e}") from None
    try:
        client.connect(**kw)
    except paramiko.BadHostKeyException as e:
        port = int(session["port"] or 22)
        name = session["host"] if port == 22 else f"[{session['host']}]:{port}"
        raise guard.changed_key(store.root / "known_hosts", name, e.expected_key, e.key) from None
    except paramiko.PasswordRequiredException:
        raise NeedPassword("private key passphrase required")
    except paramiko.SSHException as e:
        tr = client.get_transport()
        denied = isinstance(e, paramiko.AuthenticationException)
        if not tr or not tr.is_active():
            client.close()
            if denied and auth == "auto":                 # too many keys in the agent: the server hung up before the password had its turn
                return open_ssh_client(dict(session, auth="password"), store, password, depth, ask, say)
            raise TransportError(_auth_hint(f"authentication failed: {e}", key_file) if denied else str(e))
        client._dt_jump = jump_client if own_jump else None
        if not denied and "No authentication methods available" not in str(e):
            client.close()
            raise TransportError(str(e))
        try:
            ways = tr.types(kw["username"])
            if not pw and not tr.is_authenticated() and not (ask and ("keyboard-interactive" in ways or depth)) and {"password", "keyboard-interactive"} & set(ways):
                # keep this connection open: the password typed next is tried on it (like PuTTY), instead of a whole
                # new TCP + key exchange (+ jump host / proxy) round - that made every password login slow
                e2 = NeedPassword("password required")
                e2.client, e2.username = client, kw["username"]
                raise e2
            login(tr, kw["username"], pw, f"{kw['username']}@{session['host']}'s password: ", ask, say)
        except TransportError as e3:
            client.close()
            if own_jump and jump_client:
                jump_client.close()
            if isinstance(e3, LoginCancelled) or depth:
                raise
            raise TransportError(_auth_hint(str(e3), key_file)) from None
    tr = client.get_transport()
    ka = keepalive_of(session, store)
    if tr and ka > 0:
        tr.set_keepalive(ka)
    client._dt_jump = jump_client if own_jump else None  # keep our own bastion alive (a shared one belongs to its tab)
    return client


# ---- SSH agent forwarding, like PuTTY: requests from the server (e.g. "ssh nexthop" on a jump gateway) go to Pageant
# or the Windows OpenSSH agent. With no agent running, answer at once with "no keys" so the next hop asks for a
# password instead of waiting forever (paramiko's stock handler can hang there).
def _recv_n(rd, n: int) -> bytes:
    buf = b""
    while len(buf) < n:
        d = rd(n - len(buf))
        if not d:
            raise EOFError
        buf += d
    return buf


def _agent_forward_handler(channel) -> None:
    def serve():
        conn = None
        try:
            import paramiko.agent
            conn = paramiko.agent.get_agent_connection()
        except Exception:
            conn = None
        try:
            while True:
                head = _recv_n(channel.recv, 4)
                msg = _recv_n(channel.recv, int.from_bytes(head, "big"))
                reply = None
                if conn is not None:
                    try:
                        conn.send(head + msg)
                        rh = _recv_n(conn.recv, 4)
                        reply = rh + _recv_n(conn.recv, int.from_bytes(rh, "big"))
                    except Exception:
                        conn = None
                if reply is None:
                    if msg[:1] == b"\x0b":                       # REQUEST_IDENTITIES -> IDENTITIES_ANSWER with 0 keys
                        body = b"\x0c" + (0).to_bytes(4, "big")
                    else:                                        # anything else -> SSH_AGENT_FAILURE
                        body = b"\x05"
                    reply = len(body).to_bytes(4, "big") + body
                channel.sendall(reply)
        except Exception:
            pass
        finally:
            try:
                channel.close()
            except Exception:
                pass
            try:
                conn and conn.close()
            except Exception:
                pass
    threading.Thread(target=serve, daemon=True, name="agent-forward").start()


class SSHTransport(Transport):
    protocol = "ssh"
    supports_exec = True
    supports_sftp = True
    ask = say = None                                 # questions of the server while signing in: set by the terminal (see login())

    def connect(self) -> None:
        self._sftp = None
        self._sftp_lock = threading.Lock()
        pre = getattr(self, "preauth", None)
        if pre is not None and self.password:
            try:
                self.client = finish_password_auth(pre[0], self.session, self.store, pre[1], self.password, self.ask, self.say)
            except TransportError as e:
                if "closed" in str(e):          # the server dropped it: fall back to a fresh connection
                    self.client = open_ssh_client(self.session, self.store, self.password, 0, self.ask, self.say)
                else:
                    raise
        else:
            self.client = open_ssh_client(self.session, self.store, self.password, 0, self.ask, self.say)
        if self.session.get("id"):
            LIVE_CLIENTS[self.session["id"]] = self.client      # other sessions may use this one as their jump host
        tr = self.client.get_transport()
        if self.session.get("tcp_nodelay", True):        # PuTTY "Disable Nagle's algorithm"
            try:
                import socket as _so
                tr.sock.setsockopt(_so.IPPROTO_TCP, _so.TCP_NODELAY, 1)
            except Exception:
                pass
        if self.session.get("no_shell"):                 # PuTTY "Don't start a shell or command at all"
            self.chan = None
            self.on_data(b"\x1b[36m[DVSynq] connected without a command line: this session is only for its tunnels and files\x1b[0m\r\n")
            return
        chan = tr.open_session(window_size=512 * 1024, timeout=15)      # what the server may send ahead: enough for a far server, little enough for Ctrl+C
        if self.session.get("agent_forward"):
            try:
                chan.request_forward_agent(_agent_forward_handler)
            except Exception:
                self.on_data(b"\r\n[DVSynq] agent forwarding was refused by the server\r\n")
        if self.session.get("env"):
            try:
                chan.update_environment(self.session["env"])
            except Exception:
                pass
        chan.get_pty(term=self.session.get("term_type") or "xterm-256color", width=self.cols, height=self.rows)
        if self.session.get("x11"):
            try:
                chan.request_x11(handler=self._x11_handler)
            except Exception:
                self.on_data(b"\r\n[DVSynq] X11 forwarding request rejected by server\r\n")
        chan.invoke_shell()
        chan.settimeout(None)
        self.chan = chan

    def _x11_handler(self, channel, _origin) -> None:
        disp = (self.session.get("x11_display") or "localhost:0").strip()
        host, _, num = disp.rpartition(":")
        num = num.split(".")[0] or "0"
        try:
            if not host and not IS_WINDOWS and os.path.exists(f"/tmp/.X11-unix/X{num}"):
                sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                sock.connect(f"/tmp/.X11-unix/X{num}")
            else:
                sock = socket.create_connection((host or "127.0.0.1", 6000 + int(num)), timeout=5)
                sock.settimeout(None)
        except Exception:
            channel.close()
            return
        pump(channel, sock)

    def _reader(self) -> None:
        if self.chan is None:
            tr = self.client.get_transport()
            while tr is not None and tr.is_active() and not self.closed:
                tr.join(0.5)
            self._fire_close("connection closed")
            return
        while True:
            data = self.chan.recv(65536)
            if not data:
                break
            self.on_data(data)
        self.chan.status_event.wait(3)                  # the server may send the exit code a moment after the end of the output
        code = self.chan.exit_status if self.chan.status_event.is_set() else -1
        self._fire_close(f"remote shell exited ({code})" if code >= 0 else "connection closed without an exit code")

    def write(self, data: bytes) -> None:
        if not self.closed and self.chan is not None:
            self.chan.sendall(data)

    def resize(self, cols: int, rows: int) -> None:
        super().resize(cols, rows)
        try:
            self.chan.resize_pty(width=cols, height=rows)
        except Exception:
            pass

    def sftp(self):
        with self._sftp_lock:
            if self._sftp is None or self._sftp.sock.closed:
                from .sftp import SharedSFTP
                self._sftp = SharedSFTP.from_transport(self.client.get_transport())
            return self._sftp

    def close(self) -> None:
        super().close()
        client = getattr(self, "client", None)
        if LIVE_CLIENTS.get(self.session.get("id", "")) is client:
            LIVE_CLIENTS.pop(self.session.get("id", ""), None)

        def goodbye() -> None:
            for c in (getattr(self, "chan", None), getattr(self, "_sftp", None), client, getattr(client, "_dt_jump", None)):
                hang_up(c)

        def hang_up(c) -> None:
            try:
                c and c.close()
            except Exception:
                pass
        t = threading.Thread(target=goodbye, daemon=True)
        t.start()
        t.join(0.3)                                      # nearly always done by then
        if t.is_alive():                                 # a dead line: no polite end, cut it. That also frees the thread that is still sending
            for c in (client, getattr(client, "_dt_jump", None)):
                threading.Thread(target=hang_up, args=(c,), daemon=True).start()


def pump(chan, sock, on_done=None) -> None:
    """Bidirectionally copy between a paramiko channel and a socket (two threads).

    End-of-stream is forwarded as a half-close in each direction (socket EOF -> channel EOF, channel EOF ->
    socket shutdown(SHUT_WR)), so request/response protocols that close after replying (HTTP/1.0,
    Connection: close, nc, health probes) finish immediately. Both ends are closed only when both directions are
    done. shutdown() is used instead of a bare close() because closing a socket another thread is blocked in
    recv() on does not send FIN on Linux."""
    state = {"left": 2}
    lock = threading.Lock()

    def finish():
        with lock:
            state["left"] -= 1
            last = state["left"] == 0
        if last:
            for f in (lambda: sock.shutdown(socket.SHUT_RDWR), sock.close, chan.close):
                try:
                    f()
                except Exception:
                    pass
            if on_done:
                on_done()

    def a():   # socket -> channel
        try:
            while True:
                d = sock.recv(32768)
                if not d:
                    break
                chan.sendall(d)
        except Exception:
            pass
        try:
            chan.shutdown_write()
        except Exception:
            pass
        finish()

    def b():   # channel -> socket
        try:
            while True:
                d = chan.recv(32768)
                if not d:
                    break
                sock.sendall(d)
        except Exception:
            pass
        try:
            sock.shutdown(socket.SHUT_WR)
        except Exception:
            pass
        if chan.closed:   # remote end fully gone: don't wait forever for a local client that never closes
            def reap():
                if state["left"] > 0:
                    try:
                        sock.shutdown(socket.SHUT_RDWR)
                    except Exception:
                        pass
            t = threading.Timer(30, reap)
            t.daemon = True
            t.start()
        finish()
    threading.Thread(target=a, daemon=True).start()
    threading.Thread(target=b, daemon=True).start()


# ======================================================================== TELNET
IAC, DONT, DO, WONT, WILL, SB, SE = 255, 254, 253, 252, 251, 250, 240
OPT_ECHO, OPT_SGA, OPT_TTYPE, OPT_NAWS = 1, 3, 24, 31


class TelnetTransport(Transport):
    protocol = "telnet"

    def connect(self) -> None:
        self.sock = socket.create_connection((self.session["host"], int(self.session["port"] or 23)), timeout=15)
        self.sock.settimeout(None)
        self._naws = False
        self._state = 0
        self._sb: bytearray = bytearray()
        self._cmd = 0
        self._wlock = threading.Lock()
        self.remote_echo = False                 # the server says so (WILL ECHO), also while it reads a password
        self._line = ""

    def _typed(self, data: bytes) -> bytes:
        """PuTTY's "Local echo: Auto": a side that does not echo gets whole lines, and what you type is shown and can be corrected here.
        Returns what goes out now."""
        choice = self.session.get("local_echo") or ""
        echo = choice == "on" or (choice != "off" and not self.remote_echo)
        enc = self.session.get("encoding") or "utf-8"
        text, out, show = data.decode(enc, "replace"), "", ""
        if self.remote_echo:                     # that side edits the line itself
            if echo:
                self.on_data(text.replace("\r", "\r\n").encode(enc, "replace"))
            out, self._line = self._line, ""
            return out.encode(enc, "replace") + data
        text = text.replace("\r\n", "\r")
        for ch in text:
            if ch in "\x7f\b":
                if self._line:
                    self._line = self._line[:-1]
                    show += "\b \b"
            elif ch == "\r":
                out, self._line, show = out + self._line + "\r\n", "", show + "\r\n"
            elif ch < " " and ch != "\t":         # Ctrl+C, Esc and the like go at once
                out, self._line = out + self._line + ch, ""
            else:
                self._line += ch
                show += ch
        if echo and show:
            self.on_data(show.encode(enc, "replace"))
        return out.encode(enc, "replace")

    def _send_raw(self, b: bytes) -> None:
        with self._wlock:
            self.sock.sendall(b)

    def _send_naws(self) -> None:
        w, h = self.cols, self.rows
        payload = bytes([w >> 8, w & 255, h >> 8, h & 255]).replace(b"\xff", b"\xff\xff")
        self._send_raw(bytes([IAC, SB, OPT_NAWS]) + payload + bytes([IAC, SE]))

    def _negotiate(self, cmd: int, opt: int) -> None:
        if cmd == DO:
            if opt == OPT_NAWS:
                self._naws = True
                self._send_raw(bytes([IAC, WILL, opt]))
                self._send_naws()
            elif opt in (OPT_TTYPE, OPT_SGA):
                self._send_raw(bytes([IAC, WILL, opt]))
            else:
                self._send_raw(bytes([IAC, WONT, opt]))
        elif cmd == WILL:
            if opt == OPT_ECHO:
                self.remote_echo = True
            self._send_raw(bytes([IAC, DO if opt in (OPT_ECHO, OPT_SGA) else DONT, opt]))
        elif cmd == DONT:
            self._send_raw(bytes([IAC, WONT, opt]))
        elif cmd == WONT:
            if opt == OPT_ECHO:
                self.remote_echo = False
            self._send_raw(bytes([IAC, DONT, opt]))

    def _subneg(self, data: bytes) -> None:
        if len(data) >= 2 and data[0] == OPT_TTYPE and data[1] == 1:  # SEND
            tt = (self.session.get("term_type") or "xterm").upper().encode()
            self._send_raw(bytes([IAC, SB, OPT_TTYPE, 0]) + tt + bytes([IAC, SE]))

    def _filter(self, data: bytes) -> bytes:
        out = bytearray()
        for b in data:
            st = self._state
            if st == 0:
                if b == IAC:
                    self._state = 1
                else:
                    out.append(b)
            elif st == 1:
                if b == IAC:
                    out.append(IAC)
                    self._state = 0
                elif b in (DO, DONT, WILL, WONT):
                    self._cmd = b
                    self._state = 2
                elif b == SB:
                    self._sb = bytearray()
                    self._state = 3
                else:
                    self._state = 0
            elif st == 2:
                self._negotiate(self._cmd, b)
                self._state = 0
            elif st == 3:
                if b == IAC:
                    self._state = 4
                else:
                    self._sb.append(b)
            elif st == 4:
                if b == SE:
                    self._subneg(bytes(self._sb))
                    self._state = 0
                else:
                    self._sb.append(b)
                    self._state = 3
        return bytes(out)

    def _reader(self) -> None:
        while True:
            data = self.sock.recv(65536)
            if not data:
                break
            clean = self._filter(data)
            if clean:
                self.on_data(clean)

    def write(self, data: bytes) -> None:
        data = self._typed(data)
        data and self._send_raw(data.replace(b"\xff", b"\xff\xff"))

    def resize(self, cols: int, rows: int) -> None:
        super().resize(cols, rows)
        if getattr(self, "_naws", False):
            try:
                self._send_naws()
            except Exception:
                pass

    def close(self) -> None:
        super().close()
        try:
            self.sock.shutdown(socket.SHUT_RDWR)
        except Exception:
            pass
        try:
            self.sock.close()
        except Exception:
            pass


class RawTransport(TelnetTransport):
    protocol = "raw"

    def _filter(self, data: bytes) -> bytes:
        return data

    def write(self, data: bytes) -> None:
        data = self._typed(data)
        data and self._send_raw(data)

    def resize(self, cols: int, rows: int) -> None:
        Transport.resize(self, cols, rows)


# ======================================================================== SERIAL
class SerialTransport(Transport):
    protocol = "serial"

    def connect(self) -> None:
        try:
            import serial  # pyserial
        except ImportError:
            raise TransportError("pyserial is not installed (pip install pyserial)")
        s = self.session
        self.ser = serial.Serial(
            port=s.get("serial_port") or "COM1", baudrate=int(s.get("baud") or 115200),
            bytesize=int(s.get("data_bits") or 8), parity=(s.get("parity") or "N")[0].upper(),
            stopbits=float(s.get("stop_bits") or 1), timeout=0.2, **{s["flow_control"]: True} if s.get("flow_control") in ("xonxoff", "rtscts", "dsrdtr") else {})

    def _reader(self) -> None:
        while not self.closed:
            data = self.ser.read(4096)
            if data:
                self.on_data(data)

    def write(self, data: bytes) -> None:
        self.ser.write(data)

    def close(self) -> None:
        super().close()
        try:
            self.ser.close()
        except Exception:
            pass


# ========================================================================= LOCAL
def default_local_shell() -> str:
    if IS_WINDOWS:
        for cand in ("pwsh.exe", "powershell.exe"):
            from shutil import which
            if which(cand):
                return cand
        return os.environ.get("COMSPEC", "cmd.exe")
    return os.environ.get("SHELL", "/bin/bash")


def shell_argv(shell: str) -> list[str]:
    """The program and its options. The folder of the program may have spaces, with or without quotes: C:\\Program Files\\Git\\bin\\bash.exe -l"""
    shell = shell.strip()
    if shell.startswith('"') and '"' in shell[1:]:
        prog, rest = shell[1:].split('"', 1)
    else:
        words = shell.split(" ")
        n = next((i for i in range(len(words), 1, -1) if os.path.isfile(" ".join(words[:i])) or IS_WINDOWS and os.path.isfile(" ".join(words[:i]) + ".exe")), 1)
        prog, rest = " ".join(words[:n]), " ".join(words[n:])
    if not IS_WINDOWS:
        import shlex
        return [prog, *shlex.split(rest)]
    return [prog, *[a or b for a, b in re.findall(r'"([^"]*)"|(\S+)', rest)]]


def shell_family(argv: list[str]) -> str:
    """Which language the shell speaks: cmd, ps (PowerShell) or sh (bash, zsh, wsl, Git Bash ...)."""
    name = re.split(r"[\\/]", argv[0].lower())[-1].removesuffix(".exe")
    return "cmd" if name == "cmd" else "ps" if name in ("powershell", "pwsh", "powershell_ise") else "sh"


class LocalTransport(Transport):
    protocol = "local"
    supports_exec = True
    family = "sh"

    def connect(self) -> None:
        guard.check_program(self.session, self.store)
        shell = self.session.get("shell") or default_local_shell()
        argv = shell_argv(shell)
        self.family = shell_family(argv)
        env = dict(os.environ)
        env.update(self.session.get("env") or {})
        env["TERM"] = "xterm-256color"
        self.mode = "pipe"
        if IS_WINDOWS:
            try:
                from winpty import PtyProcess  # pywinpty
                self.proc = PtyProcess.spawn(argv, dimensions=(self.rows, self.cols), env=env)
                self.mode = "winpty"
                return
            except Exception:
                pass
            self.proc = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                         stderr=subprocess.STDOUT, env=env, bufsize=0,
                                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            return
        import pty
        master, slave = pty.openpty()
        self._set_winsize(slave)
        self.proc = subprocess.Popen(argv + ["-l"] if shell.endswith(("bash", "zsh")) else argv,
                                     stdin=slave, stdout=slave, stderr=slave, env=env,
                                     start_new_session=True, close_fds=True)
        os.close(slave)
        self.master = master
        self.mode = "pty"

    def _set_winsize(self, fd: int) -> None:
        if IS_WINDOWS:
            return
        import fcntl
        import struct
        import termios
        fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", self.rows, self.cols, 0, 0))

    def _reader(self) -> None:
        if self.mode == "pty":
            while True:
                try:
                    data = os.read(self.master, 65536)
                except OSError:
                    break
                if not data:
                    break
                self.on_data(data)
        elif self.mode == "winpty":
            while True:                                  # until the terminal is closed, not until the program ends: its last lines may still be on the way
                try:
                    s = self.proc.read(65536)
                except (EOFError, OSError):
                    break
                s = s.replace("0011Ignore", "") if isinstance(s, str) else s      # what pywinpty sends when there was nothing to read
                if s:
                    self.on_data(s.encode("utf-8", "replace") if isinstance(s, str) else s)
        else:
            while True:
                data = self.proc.stdout.read1(65536) if hasattr(self.proc.stdout, "read1") else self.proc.stdout.read(1)
                if not data:
                    break
                self.on_data(data.replace(b"\n", b"\r\n") if b"\r\n" not in data else data)

    def write(self, data: bytes) -> None:
        if self.mode == "pty":
            os.write(self.master, data)
        elif self.mode == "winpty":
            self.proc.write(data.decode("utf-8", "replace"))
        else:
            self.on_data(data.replace(b"\r", b"\r\n"))  # local echo for pipe mode
            self.proc.stdin.write(data.replace(b"\r", b"\r\n"))
            self.proc.stdin.flush()

    def resize(self, cols: int, rows: int) -> None:
        super().resize(cols, rows)
        try:
            if self.mode == "pty":
                self._set_winsize(self.master)
            elif self.mode == "winpty":
                self.proc.setwinsize(rows, cols)
        except Exception:
            pass

    def close(self) -> None:
        super().close()
        try:
            if self.mode == "pty":
                os.close(self.master)
            if self.mode == "winpty":
                self.proc.terminate(force=True)
            else:
                self.proc.terminate()
        except Exception:
            pass


def run_local(command: str, timeout: float = 60, max_bytes: int = 4_000_000,
              stdin: bytes | None = None) -> tuple[int | None, bytes, bytes, bool]:
    given = {"stdin": subprocess.DEVNULL} if stdin is None else {"input": stdin}       # never the input of DVSynq: a window has none, and Windows then refuses to start the program
    try:
        if IS_WINDOWS:
            args = ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command]
            p = subprocess.run(args, **given, capture_output=True, timeout=timeout,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        else:
            p = subprocess.run(["/bin/sh", "-c", command], **given, capture_output=True, timeout=timeout)
        return p.returncode, p.stdout[:max_bytes], p.stderr[:max_bytes], False
    except subprocess.TimeoutExpired as e:
        return None, (e.stdout or b"")[:max_bytes], (e.stderr or b"")[:max_bytes], True


TRANSPORTS = {
    "ssh": SSHTransport, "telnet": TelnetTransport, "raw": RawTransport,
    "serial": SerialTransport, "local": LocalTransport,
}


def list_serial_ports() -> list[str]:
    try:
        from serial.tools import list_ports
        return [p.device for p in list_ports.comports()]
    except Exception:
        return []


_ = sys  # keep import for platform checks in callers
