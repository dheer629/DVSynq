"""In-process SSH test server (paramiko) used by --selftest and the pytest suite.
Supports password auth, PTY shell (a tiny line-echo shell), exec, SFTP, direct-tcpip, tcpip-forward."""
from __future__ import annotations

import os
import re
import socket
import subprocess
import threading

import paramiko

HOST_KEY = paramiko.RSAKey.generate(2048)


class _Server(paramiko.ServerInterface):
    def __init__(self, user, pw, allow_forward=True):
        self.user, self.pw, self.allow_forward = user, pw, allow_forward
        self.event = threading.Event()
        self.exec_cmd = None
        self.shell = False
        self.transport = None
        self.direct: dict = {}
        self.kinds: dict = {}

    def check_auth_password(self, u, p):
        return paramiko.AUTH_SUCCESSFUL if (u, p) == (self.user, self.pw) else paramiko.AUTH_FAILED

    def get_allowed_auths(self, u):
        return "password"

    def check_channel_request(self, kind, chanid):
        return paramiko.OPEN_SUCCEEDED if kind == "session" else paramiko.OPEN_FAILED_ADMINISTRATIVELY_PROHIBITED

    def check_channel_direct_tcpip_request(self, chanid, origin, destination):
        if not self.allow_forward:
            return paramiko.OPEN_FAILED_ADMINISTRATIVELY_PROHIBITED
        try:  # like OpenSSH: connect first, fail the channel open if the target is unreachable
            sock = socket.create_connection(destination, timeout=5)
        except OSError:
            return paramiko.OPEN_FAILED_CONNECT_FAILED
        self.direct[chanid] = sock
        return paramiko.OPEN_SUCCEEDED

    def check_port_forward_request(self, address, port):
        if not self.allow_forward:
            return False
        srv = socket.socket()
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind((address or "127.0.0.1", port))
        srv.listen(5)
        port = srv.getsockname()[1]

        def acc():
            with srv:
                srv.settimeout(0.25)
                while self.transport.is_active():
                    try:
                        c, addr = srv.accept()
                    except socket.timeout:
                        continue
                    except OSError:
                        return
                    try:
                        ch = self.transport.open_forwarded_tcpip_channel(addr, (address, port))
                    except (EOFError, OSError, paramiko.SSHException):
                        c.close()
                        return
                    _bridge(ch, c)
        threading.Thread(target=acc, daemon=True).start()
        return port

    def check_channel_pty_request(self, *a):
        return True

    def check_channel_shell_request(self, ch):
        self.kinds[ch.get_id()] = ("shell", None)
        return True

    def check_channel_exec_request(self, ch, cmd):
        self.kinds[ch.get_id()] = ("exec", cmd.decode())
        return True

    def check_channel_window_change_request(self, *a):
        return True

    def check_channel_env_request(self, *a):
        return True

    def check_channel_x11_request(self, *a):
        return True


def _bridge(ch, sock):
    # The peer may finish writing while it is still waiting for the response.
    # Closing a socket during the other thread's recv can reset it on Windows.
    from .transports import pump
    pump(ch, sock)


def mini_sh(cmdline: str) -> tuple[bytes, bytes, int]:
    """Tiny portable POSIX-like interpreter so the self test runs on Windows too.
    Handles echo/printf/exit/true/false/touch/sleep, ';' sequences, $?, '>&2'; anything else goes
    to the platform shell (/bin/sh, or PowerShell on Windows)."""
    import shlex
    import time as _t
    out, err, last = b"", b"", 0
    for seg in [x for x in cmdline.split(";")]:
        seg = seg.strip().replace("$?", str(last))
        if not seg:
            continue
        if (sub := re.fullmatch(r"\(exit (\d+)\)", seg)):       # a subshell: sets $? and the shell stays open
            last = int(sub[1])
            continue
        to_err = seg.endswith(">&2")
        if to_err:
            seg = seg[:-3].strip()
        try:
            tok = shlex.split(seg)
        except ValueError:
            tok = seg.split()
        res, code = b"", 0
        head = tok[0] if tok else ""
        if head == "echo":
            res = (" ".join(tok[1:]) + "\n").encode()
        elif head == "printf":
            res = (tok[1] if len(tok) > 1 else "").encode().decode("unicode_escape").encode()
        elif head == "exit":
            return out, err, int(tok[1]) if len(tok) > 1 else last
        elif head in ("true", ":"):
            code = 0
        elif head == "false":
            code = 1
        elif head == "touch":
            for f in tok[1:]:
                os.makedirs(os.path.dirname(os.path.abspath(f)), exist_ok=True)
                open(f, "a").close()
        elif head == "sleep":
            _t.sleep(float(tok[1]))
        else:
            if os.name == "nt":
                p = subprocess.run(["powershell.exe", "-NoProfile", "-Command", seg], capture_output=True, timeout=60)
            else:
                p = subprocess.run(["/bin/sh", "-c", seg], capture_output=True, timeout=60)
            out, err = out + p.stdout, err + p.stderr
            last = p.returncode
            continue
        if to_err:
            err += res
        else:
            out += res
        last = code
    return out, err, last


def _run_shell(ch):
    ch.sendall(b"Welcome to DT test host\r\nlogin ok\r\n$ ")
    buf = b""
    while True:
        d = ch.recv(1024)
        if not d:
            break
        for byte in d:
            c = bytes([byte])
            if c in (b"\r", b"\n"):
                ch.sendall(b"\r\n")
                line = buf.decode(errors="replace")
                buf = b""
                if line.strip() == "exit":
                    ch.send_exit_status(0)
                    ch.close()
                    return
                if line.strip():
                    try:
                        o, e2, _ = mini_sh(line)
                        res = o + e2
                    except Exception as e:
                        res = str(e).encode()
                    ch.sendall(res.replace(b"\n", b"\r\n"))
                ch.sendall(b"$ ")
            elif c == b"\x7f":
                buf = buf[:-1]
            else:
                buf += c
                ch.sendall(c)


class TestSSHServer:
    __test__ = False
    def __init__(self, user="tester", pw="secret", allow_forward=True, sftp_root=None):
        self.user, self.pw, self.allow_forward = user, pw, allow_forward
        self.sock = socket.socket()
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(20)
        self.port = self.sock.getsockname()[1]
        self.sftp_root = sftp_root
        self.sock.settimeout(0.25)
        self._stopping = threading.Event()
        self._listener = threading.Thread(target=self._accept, daemon=True)
        self._listener.start()

    def _accept(self):
        while not self._stopping.is_set():
            try:
                c, _ = self.sock.accept()
                c.settimeout(None)
                self.accepted = getattr(self, "accepted", 0) + 1
            except socket.timeout:
                continue
            except OSError:
                return
            threading.Thread(target=self._handle, args=(c,), daemon=True).start()

    def _handle(self, c):
        t = paramiko.Transport(c)
        t.add_server_key(HOST_KEY)
        from paramiko.sftp_server import SFTPServer
        t.set_subsystem_handler("sftp", SFTPServer, _LocalSFTP)
        srv = _Server(self.user, self.pw, self.allow_forward)
        srv.transport = t
        try:
            t.start_server(server=srv)
        except Exception:
            return
        while t.is_active():
            ch = t.accept(1)
            if ch is None:
                continue
            sock = srv.direct.pop(ch.get_id(), None)
            if sock is not None:
                sock.settimeout(None)
                _bridge(ch, sock)
                continue
            threading.Thread(target=self._session, args=(srv, ch), daemon=True).start()

    def _session(self, srv, ch):
        import time as _t
        for _ in range(100):
            if ch.get_id() in srv.kinds:
                break
            _t.sleep(0.05)
        kind, cmd = srv.kinds.pop(ch.get_id(), (None, None))
        if kind == "exec":
            # complex shell syntax (pipes, $(...), redirects) needs a real POSIX shell
            if os.name != "nt" and any(x in cmd for x in ("|", "$(", "`", "&&", "||", ">/", "2>")):
                p = subprocess.run(["/bin/sh", "-c", cmd], capture_output=True, timeout=60)
                o, e, code = p.stdout, p.stderr, p.returncode
            else:
                o, e, code = mini_sh(cmd)
            ch.sendall(o)
            ch.sendall_stderr(e)
            ch.send_exit_status(code)
            ch.close()
        elif kind == "shell":
            try:
                _run_shell(ch)
            except (EOFError, OSError):
                # A reconnect can close the channel before the greeting is written.
                if not ch.closed and ch.get_transport().is_active():
                    raise

    def close(self):
        self._stopping.set()
        try:
            self.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass  # Windows may already have released the listener.
        self.sock.close()
        self._listener.join(timeout=2)


class _LocalSFTP(paramiko.SFTPServerInterface):
    """Maps SFTP to the real local filesystem (test only)."""

    def _p(self, path):
        return path if os.path.isabs(path) else os.path.join(os.getcwd(), path)

    def list_folder(self, path):
        out = []
        for n in os.listdir(self._p(path)):
            a = paramiko.SFTPAttributes.from_stat(os.lstat(os.path.join(self._p(path), n)))
            a.filename = n
            out.append(a)
        return out

    def stat(self, path):
        return paramiko.SFTPAttributes.from_stat(os.stat(self._p(path)))

    lstat = stat

    def canonicalize(self, path):
        return os.path.realpath(self._p(path))

    def open(self, path, flags, attr):
        fl = flags & (os.O_RDONLY | os.O_WRONLY | os.O_RDWR)
        mode = "rb" if fl == os.O_RDONLY else "wb" if flags & os.O_TRUNC or flags & os.O_CREAT else "r+b"
        if fl == os.O_RDWR and flags & os.O_CREAT:
            mode = "w+b"
        f = open(self._p(path), mode)
        h = paramiko.SFTPHandle(flags)
        h.readfile = f
        h.writefile = f
        h.filename = self._p(path)
        return h

    def remove(self, path):
        os.remove(self._p(path))
        return paramiko.SFTP_OK

    def rename(self, a, b):
        os.rename(self._p(a), self._p(b))
        return paramiko.SFTP_OK

    def mkdir(self, path, attr):
        os.mkdir(self._p(path))
        return paramiko.SFTP_OK

    def rmdir(self, path):
        os.rmdir(self._p(path))
        return paramiko.SFTP_OK

    def chattr(self, path, attr):
        if attr.st_mode is not None:
            os.chmod(self._p(path), attr.st_mode)
        return paramiko.SFTP_OK
