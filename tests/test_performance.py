"""Speed: what was made quick in 1.4 stays quick, and gives the same answers as the simple way."""
import asyncio
import json
import os
import random
import stat
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from dvsynq import transfer  # noqa: E402
from dvsynq.config import DEFAULT_SETTINGS, Store  # noqa: E402
from dvsynq.kb import KnowledgeBase  # noqa: E402
from dvsynq.outbox import PIECE, Outbox  # noqa: E402
from dvsynq.terminal_mgr import Highlighter, _clean_line  # noqa: E402


def simple_highlight(h, text):
    spans = []
    for rx, color in h.rules:
        for m in rx.finditer(text):
            if m.end() > m.start() and not any(a < m.end() and m.start() < b for a, b, _ in spans):
                spans.append((m.start(), m.end(), color))
    out, pos = [], 0
    for a, b, c in sorted(spans):
        out += [text[pos:a], f"\x1b[{c}m{text[a:b]}\x1b[22;39m"]
        pos = b
    return "".join(out) + text[pos:]


def test_highlighter_gives_the_same_colours_and_stays_quick():
    rnd = random.Random(4)
    words = ["error", "failed", "ok", "Running", "192.0.2.7:80", "warning", "x", "timed out", "10.0.0.1", "CrashLoopBackOff", "not ready"]
    for rules in (DEFAULT_SETTINGS["highlight_rules"],
                  [{"pattern": "ab+", "color": "1"}, {"pattern": "b+c", "color": "2"}, {"pattern": "a|c", "color": "3"}, {"pattern": "x*", "color": "4"}]):
        h = Highlighter(rules)
        for _ in range(400):
            t = " ".join(rnd.choice(words) for _ in range(rnd.randrange(12))) + "".join(rnd.choice("abcx ") for _ in range(20))
            assert h.apply(t) == (simple_highlight(h, t) if t.strip() else t)
    h = Highlighter(DEFAULT_SETTINGS["highlight_rules"])
    text = "ERROR checkout failed: connection refused by 192.0.2.7 (Running CrashLoopBackOff)\r\n" * 2000
    t0 = time.perf_counter()
    h.apply(text)
    assert time.perf_counter() - t0 < 1.0          # took 15 s when every match was compared with every other


def test_clean_line():
    assert _clean_line("a\tb\x07c\x00") == "a\tbc" and _clean_line("50%\r100%") == "100%" and _clean_line("ab\bc") == "ac" and _clean_line("äß€") == "äß€"


class Window:
    closed = False

    def __init__(self):
        self.got, self.go = [], asyncio.Event()
        self.go.set()

    async def send_str(self, x):
        await self.go.wait()
        self.got.append(json.loads(x))


def test_outbox_joins_a_flood_and_keeps_the_order():
    async def main():
        w = Window()
        b = Outbox(w)
        w.go.clear()                                   # the window is busy
        b.put(json.dumps({"t": "first"}))
        for i in range(500):
            b.out("a", f"a{i};")
            b.out("b", f"b{i};")
        b.put(json.dumps({"t": "closed"}))
        b.out("a", "after")
        await asyncio.sleep(0.01)
        w.go.set()
        await b.task
        kinds = [x["t"] for x in w.got]
        assert kinds == ["first", "out", "out", "closed", "out"], kinds
        assert w.got[1]["d"] == "".join(f"a{i};" for i in range(500)) and w.got[2]["d"] == "".join(f"b{i};" for i in range(500)) and w.got[4]["d"] == "after"
        assert b.waiting["a"] == len(w.got[1]["d"]) + 5
        b.ack("a", 10 ** 9)
        assert b.waiting["a"] == 0 and b.flow
        w.go.clear()
        for _ in range(5):
            b.out("a", "x" * (PIECE // 2 + 1))
        w.go.set()
        await b.task
        assert max(len(x.get("d", "")) for x in w.got) <= PIECE and sum(x.get("d", "").count("x") for x in w.got) == 5 * (PIECE // 2 + 1)
    asyncio.run(main())


def test_reading_waits_for_a_slow_window_but_never_for_ever(tmp_path):
    from dvsynq.terminal_mgr import Tab, TabManager

    async def main():
        m = TabManager(Store(tmp_path), asyncio.get_running_loop(), lambda ev: None)
        t = Tab(m, {"name": "x", "protocol": "local"})
        m.tabs[t.id] = t
        behind = {"n": 0}
        m.behind = lambda tid: behind["n"]
        m.flow(t.id)
        assert t.gate.is_set()
        behind["n"] = 10 ** 6
        m.flow(t.id)
        assert not t.gate.is_set()
        behind["n"] = 150_000                          # between the two limits: stays as it is
        m.flow(t.id)
        assert not t.gate.is_set()
        behind["n"] = 0
        m.flow(t.id)
        assert t.gate.is_set()
    asyncio.run(main())


def test_import_writes_once(tmp_path, monkeypatch):
    st = Store(tmp_path)
    writes = []
    real = os.replace
    monkeypatch.setattr(os, "replace", lambda a, b: (writes.append(Path(b).relative_to(tmp_path).as_posix()), real(a, b))[1])
    with st.together():
        for i in range(300):
            st.upsert_session({"name": f"w{i}", "folder": f"A/{i % 7}", "host": f"192.0.2.{i % 250}"})
        assert "sessions.json" not in writes
    assert writes.count("sessions.json") == 1
    again = Store(tmp_path)
    assert len(again.sessions) == 300 and again.sessions[7]["name"] == "w7" and "A/3" in again.folders
    with pytest.raises(ZeroDivisionError), st.together():
        st.upsert_session({"name": "kept", "host": "192.0.2.1"})
        1 / 0
    assert Store(tmp_path).find_session("kept")            # an error in the middle loses nothing


def test_proxy_password_is_never_written_plain(tmp_path):
    st = Store(tmp_path)
    s = st.upsert_session({"name": "p", "host": "192.0.2.1", "proxy": {"type": "socks5", "host": "192.0.2.9", "port": 1080, "username": "u", "password": "Secr3t-Value"}})
    assert "Secr3t-Value" not in (tmp_path / "sessions.json").read_text(encoding="utf-8")
    assert "Secr3t-Value" not in json.dumps(st.public_sessions()) and st.public_sessions()["sessions"][0]["proxy"]["has_password"]
    assert st.find_session(s["id"])["proxy"]["password"] == "Secr3t-Value" and Store(tmp_path).sessions[0]["proxy"]["password"] == "Secr3t-Value"


def test_documents_are_read_once_and_in_the_background(tmp_path, monkeypatch):
    kb = KnowledgeBase(tmp_path, later=True)
    assert kb.search("tunnel port already in use")         # waits for the first reading by itself
    for i in range(5):
        (tmp_path / "kb" / f"d{i}.md").write_text(f"# Doc {i}\n\nrestart checkout number{i}\n", encoding="utf-8")
    kb.reindex()
    read = []
    real = KnowledgeBase._read_one
    monkeypatch.setattr(KnowledgeBase, "_read_one", lambda self, src, p, doc: (read.append(p.name), real(self, src, p, doc))[1])
    kb.add_file("new.md", b"# New\n\nzebra crossing\n")
    assert read == ["new.md"]
    assert kb.search("zebra crossing")[0]["doc"] == "user:new.md" and kb.search("number3")[0]["doc"] == "user:d3.md"
    (tmp_path / "kb" / "d3.md").write_text("# Doc 3\n\ngiraffe\n", encoding="utf-8")
    kb.delete("user:d1.md")
    assert "d3.md" in read and not kb.search("number1") and not kb.search("number3") and kb.search("giraffe")
    fresh = KnowledgeBase(tmp_path)                         # the same as reading everything
    key = lambda k: [(c["doc"], c["line"], c["text"]) for c in k.chunks]                       # noqa: E731
    assert key(fresh) == key(kb) and fresh.idf == kb.idf and fresh.avgdl == kb.avgdl
    read.clear()
    kb.reindex(True)
    assert len(read) > 5


class Sftp:
    """A folder on this PC as an SFTP server."""
    lock, open_now, most = threading.Lock(), 0, 0

    def __init__(self, root):
        self.root, self.asked = root, []

    def _p(self, p):
        return str(self.root) + p

    def stat(self, p):
        self.asked.append(p)
        return os.stat(self._p(p))

    def listdir_attr(self, p):
        self.asked.append(p)
        return [SimpleNamespace(filename=n, st_mode=os.lstat(self._p(p) + "/" + n).st_mode, st_size=1) for n in os.listdir(self._p(p))]

    def mkdir(self, p):
        os.mkdir(self._p(p))

    def put(self, a, b, callback=None):
        with Sftp.lock:
            Sftp.open_now += 1
            Sftp.most = max(Sftp.most, Sftp.open_now)
        time.sleep(0.01)
        if "bad" in a:
            Sftp.open_now -= 1
            raise IOError("disk full")
        Path(self._p(b)).write_bytes(Path(a).read_bytes())
        with Sftp.lock:
            Sftp.open_now -= 1

    def close(self):
        pass


def test_many_files_use_more_channels_and_one_look_at_a_folder(tmp_path):
    if sys.platform.startswith("win"):
        pytest.skip("uses POSIX paths")
    src, srv = tmp_path / "src", tmp_path / "srv"
    (src / "sub" / "deep").mkdir(parents=True)
    srv.mkdir()
    for i in range(40):
        (src / f"f{i}").write_text(str(i))
        (src / "sub" / "deep" / f"g{i}").write_text(str(i))
    sf = Sftp(srv)
    r = transfer.Remote(SimpleNamespace(client=SimpleNamespace(open_sftp=lambda: Sftp(srv))), sf)
    jobs = transfer.plan("upload", r, [str(src)], "/up")
    assert transfer.conflicts("upload", r, jobs) == []
    seen = []
    res = transfer.run("upload", r, jobs, seen.append)
    assert res["files"] == 80 and 1 < Sftp.most <= transfer.WORKERS and seen[-1]["status"] == "done" and seen[-1]["done"] == 80
    assert {p.relative_to(srv / "up" / "src").as_posix(): p.read_text() for p in (srv / "up").rglob("*") if p.is_file()} == {p.relative_to(src).as_posix(): p.read_text() for p in src.rglob("*") if p.is_file()}
    (srv / "up" / "src" / "f3").unlink()
    (srv / "up" / "src" / "f3").mkdir()                    # a folder of the same name is not a file that would be replaced
    (srv / "up" / "src" / "f4").unlink()
    os.symlink(str(srv), srv / "up" / "src" / "f4")
    sf.asked.clear()
    hits = transfer.conflicts("upload", r, jobs)
    assert len(hits) == 78 and "/up/src/f3" not in hits and "/up/src/f4" not in hits and len(sf.asked) <= 3
    (src / "bad").write_text("x")
    with pytest.raises(IOError, match="disk full"):
        transfer.run("upload", r, transfer.plan("upload", r, [str(src)], "/up2"))
    alone = transfer.Remote(SimpleNamespace(), Sftp(srv))   # a server without further channels: one after the other
    (src / "bad").unlink()
    assert transfer.run("upload", alone, transfer.plan("upload", alone, [str(src)], "/up3"))["files"] == 80
    assert stat.S_ISDIR((srv / "up3" / "src" / "sub").stat().st_mode)
