"""File transfer - SCP protocol over an SSH exec channel (for hosts without the SFTP subsystem).

Implements the classic rcp/scp sink/source protocol (`scp -t` / `scp -f`) that OpenSSH's scp binary speaks,
plus a directory listing via `ls`, so Transfer keeps working where `Subsystem sftp` is disabled."""
from __future__ import annotations

import posixpath
import shlex
import time


class SCPError(Exception):
    pass


def _q(p: str) -> str:
    if any(ord(c) < 32 or ord(c) == 127 for c in p):        # these commands are typed: Ctrl+C or Enter inside a name would act as a key
        raise SCPError(f"the name {p!r} has control characters. Use SFTP for this file")
    return shlex.quote(p)


def _ack(ch) -> None:
    b = ch.recv(1)
    if b == b"\x00":
        return
    if not b:
        raise SCPError("connection closed by remote scp")
    msg = b""
    while not msg.endswith(b"\n"):
        c = ch.recv(1)
        if not c:
            break
        msg += c
    raise SCPError(("remote scp: " + msg.decode("utf-8", "replace").strip()) or "scp error")


def _open(transport, command: str):
    tr = transport.client.get_transport()
    if not tr or not tr.is_active():
        raise SCPError("SSH transport is not active")
    note = getattr(transport, "note", None)       # the file's bytes need a channel of their own: say so in the terminal
    if note:
        note("File transfer: " + command)
    ch = tr.open_session(timeout=15)
    ch.settimeout(60)
    ch.exec_command(command)
    return ch


def put(transport, data_iter, size: int, remote_path: str, mode: int = 0o644) -> int:
    """Upload bytes (an iterable of chunks totalling size) to remote_path (a file path)."""
    d, name = posixpath.split(remote_path)
    if not name or "\n" in name or "/" in name:
        raise SCPError(f"bad remote file name: {remote_path!r}")
    ch = _open(transport, f"scp -t -- {_q(d or '.')}")
    try:
        _ack(ch)
        ch.sendall(f"C{mode:04o} {size} {name}\n".encode())
        _ack(ch)
        sent = 0
        for chunk in data_iter:
            ch.sendall(chunk)
            sent += len(chunk)
        if sent != size:
            raise SCPError(f"size mismatch: announced {size}, sent {sent}")
        ch.sendall(b"\x00")
        _ack(ch)
        return sent
    finally:
        ch.close()


def get(transport, remote_path: str, write) -> tuple[str, int]:
    """Download remote_path, calling write(chunk). Returns (file name, size)."""
    ch = _open(transport, f"scp -f -- {_q(remote_path)}")
    try:
        ch.sendall(b"\x00")
        while True:
            hdr = b""
            while not hdr.endswith(b"\n"):
                c = ch.recv(1)
                if not c:
                    raise SCPError("no such file or remote scp not available")
                hdr += c
            kind = hdr[:1]
            if kind in (b"\x01", b"\x02"):
                raise SCPError("remote scp: " + hdr[1:].decode("utf-8", "replace").strip())
            if kind == b"T":                       # timestamps: acknowledge and read the C line
                ch.sendall(b"\x00")
                continue
            if kind == b"D":
                raise SCPError("that is a directory - pick a file")
            if kind != b"C":
                raise SCPError(f"unexpected scp header {hdr[:40]!r}")
            _mode, size, name = hdr[1:].decode("utf-8", "replace").rstrip("\n").split(" ", 2)
            size = int(size)
            ch.sendall(b"\x00")
            left = size
            while left > 0:
                b = ch.recv(min(262144, left))
                if not b:
                    raise SCPError("connection closed mid-transfer")
                write(b)
                left -= len(b)
            _ack(ch)
            ch.sendall(b"\x00")
            return name, size
    finally:
        ch.close()


def listdir(transport, path: str) -> dict:
    """Directory listing without SFTP (ls, typed into the terminal). Returns {path, entries} like the SFTP listing."""
    p = path or "."
    code, out, err, _ = transport.exec(f"(cd -- {_q(p)} && pwd && LC_ALL=C command ls -la --time-style=+%s)", 30)
    if code != 0:
        raise SCPError((err or out).decode("utf-8", "replace").strip() or f"cannot list {p}")
    lines = out.decode("utf-8", "replace").splitlines()
    cwd, ents = lines[0].strip(), []
    for ln in lines[1:]:
        parts = ln.split(None, 6)
        if len(parts) < 7 or ln.startswith("total "):
            continue
        mode, _n, _u, _g, size, mtime, name = parts
        if " -> " in name and mode.startswith("l"):
            name = name.split(" -> ", 1)[0]
        if name in (".", ".."):
            continue
        try:
            size_i, mt = int(size), float(mtime)
        except ValueError:
            size_i, mt = 0, time.time()
        ents.append({"name": name, "dir": mode.startswith("d"), "link": mode.startswith("l"), "size": size_i,
                     "mtime": mt, "mode": mode[:10]})
    ents.sort(key=lambda x: (not x["dir"], x["name"].lower()))
    return {"path": cwd, "entries": ents, "via": "scp"}
