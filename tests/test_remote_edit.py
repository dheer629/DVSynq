"""Editing a file on a host: only what you change is changed."""
import json
import os
import urllib.error
import urllib.request

import pytest

from dvsynq import transfer
from dvsynq.__main__ import _free_port, start_server
from dvsynq.testing import TestSSHServer

FILES = {
    "utf8.txt": "größe = 1\nzweite\n".encode(), "latin1.conf": "größe = 1\n".encode("latin-1"), "windows.ini": b"[a]\r\nb=1\r\n", "blank-first.txt": b"\n\nthird\n",
    "bom.csv": b"\xef\xbb\xbfa;b\r\n", "no-end.txt": b"last line without end", "empty.txt": b"", "tabs.mk": b"all:\n\techo x\n", "japanese.txt": "東京\n".encode(), "cp1252.txt": b"\x80 100 \x96 x\n",
}


@pytest.mark.parametrize("name", FILES)
def test_open_and_save_keeps_every_byte(name):
    d = transfer.as_text(FILES[name])
    assert not d["binary"] and not d["mixed"] and not d["truncated"] and "\r" not in d["content"]
    assert transfer.from_text(d["content"], d["encoding"], d["crlf"]) == FILES[name]


def test_what_cannot_be_saved_is_said():
    assert transfer.as_text(b"\x7fELF\0\0")["binary"]
    assert transfer.as_text(b"a\r\nb\n")["mixed"] and transfer.as_text(b"10%\r20%\n")["mixed"]
    big = transfer.as_text("ä".encode() * 3_000_000)
    assert big["truncated"] and big["encoding"] == "utf-8"
    with pytest.raises(ValueError, match="no “€”"):
        transfer.from_text("5 €\n", "latin-1", False)
    with pytest.raises(ValueError, match="no “東”"):
        transfer.from_text("a\nb 東\n", "latin-1", True)


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    d = tmp_path_factory.mktemp("edit")
    ssh = TestSSHServer()
    core, url, loop, stop = start_server(_free_port(), str(d / "data"))
    base = url.split("/?")[0]

    def call(path, body=None, method=None):
        req = urllib.request.Request(base + path, None if body is None else json.dumps(body).encode(), {"X-DT-Token": core.token, "Content-Type": "application/json"}, method=method)
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=60) as r:
                raw, code = r.read(), r.status
        except urllib.error.HTTPError as e:
            raw, code = e.read(), e.code
        try:
            return code, json.loads(raw)
        except ValueError:
            return code, raw.decode("utf-8", "replace")
    code, t = call("/api/tabs/open", {"session": {"name": "h", "host": "127.0.0.1", "port": ssh.port, "username": "tester", "auth": "password"}, "password": "secret"})
    import time
    for _ in range(100):
        if core.tabs.tabs[t["id"]].status == "connected":
            break
        time.sleep(0.05)
    yield call, t["id"], d, core, ssh
    stop()
    ssh.close()


def test_over_sftp(app):
    call, tab, d, core, _ = app
    for name, data in FILES.items():
        p = d / name
        p.write_bytes(data)
        r = call(f"/api/sftp/{tab}/read?path={p}")[1]
        code, w = call(f"/api/sftp/{tab}/write", {"path": str(p), **{k: r[k] for k in ("content", "encoding", "crlf", "sha")}})
        assert code == 200 and p.read_bytes() == data and w["sha"] == r["sha"], (name, w)


def test_the_change_of_somebody_else_is_not_overwritten(app):
    call, tab, d, _, _ = app
    p = d / "shared.conf"
    p.write_text("a=1\n")
    r = call(f"/api/sftp/{tab}/read?path={p}")[1]
    p.write_text("a=2  # by somebody else\n")
    code, w = call(f"/api/sftp/{tab}/write", {"path": str(p), "content": "a=3\n", "sha": r["sha"]})
    assert code == 409 and w["changed"] and "changed on the server" in w["error"] and p.read_text().startswith("a=2")
    assert call(f"/api/sftp/{tab}/write", {"path": str(p), "content": "a=3\n", "sha": ""})[0] == 200 and p.read_text() == "a=3\n"
    os.remove(p)                                       # deleted meanwhile: saving makes it again
    assert call(f"/api/sftp/{tab}/write", {"path": str(p), "content": "a=4\n", "sha": r["sha"]})[0] == 200 and p.read_text() == "a=4\n"


def test_file_operations_and_their_messages(app):
    call, tab, d, _, _ = app
    a, b = d / "one", d / "two"
    a.write_text("1")
    b.write_text("2")

    def op(action, path, new="", **k):
        return call(f"/api/sftp/{tab}/op", {"action": action, "path": str(path), "new_path": str(new), **k})
    code, r = op("rename", a, b)
    assert code == 409 and r["exists"] and b.read_text() == "2"
    assert op("rename", a, d / "three")[0] == 200 and (d / "three").read_text() == "1"
    assert op("mkdir", d / "dir")[0] == 200
    (d / "dir" / "x").write_text("x")
    code, r = op("rmdir", d / "dir")
    assert code == 400 and "rmdir" in r["error"]
    want = 0o666 if os.name == "nt" else 0o640          # Windows keeps only "read only"
    assert op("chmod", b, "640")[0] == 200 and b.stat().st_mode & 0o777 == want
    code, r = op("chmod", b, "rwx")
    assert code >= 400 and b.stat().st_mode & 0o777 == want and "error" in r
    code, r = op("format-disk", b)
    assert code >= 400 and "error" in r
    code, r = op("delete", d / "is-not-there")
    assert code == 400 and "delete" in r["error"]
