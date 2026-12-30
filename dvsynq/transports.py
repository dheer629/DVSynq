"""Connection back-ends. All blocking I/O runs in worker threads; data is pushed
through callbacks (on_data(bytes), on_close(reason)).

Protocols: ssh (paramiko, keys/agent/password/keyboard-interactive, jump host),
telnet (RFC 854 with NAWS/TTYPE), raw TCP, serial (pyserial), local shell.
"""
from __future__ import annotations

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
        raise NotImplementedError

    def resize(self, cols: int, rows: int) -> None:
        self.cols, self.rows = cols, rows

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


def proxy_socket(proxy: dict, host: str, port: int, user: str = "", timeout: float = 15):
    """A socket to host:port through a SOCKS4/4a, SOCKS5, HTTP CONNECT or Telnet proxy, or a local proxy command."""
    import socket as _s
    typ = proxy.get("type")
    ph, pp = proxy.get("host") or "127.0.0.1", int(proxy.get("port") or 0)
    if typ == "cmd":
        import paramiko
        cmd = proxy.get("command") or ""
        if not cmd:
            raise TransportError("local proxy command is empty (PuTTY: Connection -> Proxy -> Telnet/Local command)")
        cmd = (cmd.replace("%host", host).replace("%port", str(port)).replace("%user", user or "")
               .replace("%proxyhost", ph).replace("%proxyport", str(pp)).replace("%pass", proxy.get("password") or "")
               .replace("%%", "%"))
        return paramiko.ProxyCommand(cmd)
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
                sock.sendall(b"\x01" + bytes([len(pu)]) + pu.encode() + bytes([len(pw)]) + pw.encode())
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
                d = sock.recv(4096)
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


def finish_password_auth(client, session: dict, store: Store, username: str, password: str):
    """Authenticate on a connection that is already open (it asked for a password). Wrong password: raises and the
    connection stays usable for the next try, as long as the server allows more attempts."""
    import paramiko
    tr = client.get_transport()
    if not tr or not tr.is_active():
        raise TransportError("connection closed")
    try:
        tr.auth_password(username, password)
    except paramiko.BadAuthenticationType as e:
        if "password" not in e.allowed_types and "keyboard-interactive" not in e.allowed_types:
            raise TransportError(_auth_hint(f"authentication failed: {e}", session.get("key_file"))) from None
        tr.auth_interactive(username, lambda t, i, prompts: [password for _ in prompts])
    except paramiko.AuthenticationException:
        try:     # some servers (PAM / RHEL) only take the password through keyboard-interactive
            tr.auth_interactive(username, lambda t, i, prompts: [password for _ in prompts])
        except Exception:
            if not tr.is_active():
                raise TransportError("authentication failed (the server closed the connection)")
            raise TransportError("authentication failed")
    if not tr.is_authenticated():
        raise TransportError("authentication failed")
    ka = int(session.get("keepalive") or store.settings.get("keepalive_seconds") or 0)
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


def open_ssh_client(session: dict, store: Store, password: str | None, depth: int = 0):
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
            jump_client = open_ssh_client(js, store, store.session_password(js["id"]) if js.get("id") else None, depth + 1)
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
        password=pw if auth in ("auto", "password") else None,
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
    except paramiko.AuthenticationException as e:
        tr = client.get_transport()
        if pw and tr and tr.is_active():
            try:  # keyboard-interactive fallback (common on RHEL / PAM)
                tr.auth_interactive(kw["username"], lambda t, i, prompts: [pw for _ in prompts])
            except Exception:
                client.close()
                raise TransportError(_auth_hint(f"authentication failed: {e}", key_file))
        elif not pw:
            # keep this connection open: the password typed next is tried on it (like PuTTY), instead of a whole
            # new TCP + key exchange (+ jump host / proxy) round - that made every password login slow
            client._dt_jump = jump_client if own_jump else None
            e2 = NeedPassword("password required")
            e2.client, e2.username = client, kw["username"]
            raise e2
        else:
            client.close()
            raise TransportError(_auth_hint(f"authentication failed: {e}", key_file))
    except paramiko.SSHException as e:
        tr0 = client.get_transport()
        if "No authentication methods available" in str(e) and not pw and tr0 and tr0.is_active():
            try:                                  # a key-only server (cloud VM): asking for a password cannot help
                tr0.auth_none(kw["username"])
            except paramiko.BadAuthenticationType as b:
                if b.allowed_types and all(t == "publickey" for t in b.allowed_types):
                    client.close()
                    raise TransportError(_auth_hint(f"authentication failed: {b}", key_file)) from None
            except Exception:
                pass
            client._dt_jump = jump_client if own_jump else None
            e2 = NeedPassword("password required")
            e2.client, e2.username = client, kw["username"]
            raise e2
        client.close()
        if "No authentication methods available" in str(e) and not pw:
            raise NeedPassword("password required")
        raise TransportError(str(e))
    tr = client.get_transport()
    ka = int(session.get("keepalive") or store.settings.get("keepalive_seconds") or 0)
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

    def connect(self) -> None:
        self._sftp = None
        self._sftp_lock = threading.Lock()
        pre = getattr(self, "preauth", None)
        if pre is not None and self.password:
            try:
                self.client = finish_password_auth(pre[0], self.session, self.store, pre[1], self.password)
            except TransportError as e:
                if "closed" in str(e):          # the server dropped it: fall back to a fresh connection
                    self.client = open_ssh_client(self.session, self.store, self.password)
                else:
                    raise
        else:
            self.client = open_ssh_client(self.session, self.store, self.password)
        if self.session.get("id"):
            LIVE_CLIENTS[self.session["id"]] = self.client      # other sessions may use this one as their jump host
        tr = self.client.get_transport()
        if self.session.get("tcp_nodelay", True):        # PuTTY "Disable Nagle's algorithm"
            try:
                import socket as _so
                tr.sock.setsockopt(_so.IPPROTO_TCP, _so.TCP_NODELAY, 1)
            except Exception:
                pass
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
        while True:
            data = self.chan.recv(65536)
            if not data:
                break
            self.on_data(data)
        self.chan.status_event.wait(3)                  # the server may send the exit code a moment after the end of the output
        code = self.chan.exit_status if self.chan.status_event.is_set() else -1
        self._fire_close(f"remote shell exited ({code})" if code >= 0 else "connection closed without an exit code")

    def write(self, data: bytes) -> None:
        if not self.closed:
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
                self._sftp = self.client.open_sftp()
            return self._sftp

    def close(self) -> None:
        super().close()
        for c in (getattr(self, "chan", None), getattr(self, "_sftp", None)):
            try:
                c and c.close()
            except Exception:
                pass
        try:
            if LIVE_CLIENTS.get(self.session.get("id", "")) is self.client:
                LIVE_CLIENTS.pop(self.session.get("id", ""), None)
            self.client.close()
            j = getattr(self.client, "_dt_jump", None)
            j and j.close()
        except Exception:
            pass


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
            self._send_raw(bytes([IAC, DO if opt in (OPT_ECHO, OPT_SGA) else DONT, opt]))
        elif cmd == DONT:
            self._send_raw(bytes([IAC, WONT, opt]))
        elif cmd == WONT:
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
        self._send_raw(data.replace(b"\xff", b"\xff\xff"))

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
        self._send_raw(data)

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
            stopbits=float(s.get("stop_bits") or 1), timeout=0.2)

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
