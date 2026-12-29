"""Documents and search: files of all kinds, other languages, secrets, odd input. All data is invented."""
from __future__ import annotations

import asyncio
import gzip
import io
import json
import sys
import threading
import time
import unicodedata
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_all import make_core, run, start_mock  # noqa: E402
from dvsynq import kb as kb_module
from dvsynq.ai.privacy import Masker, hide_in_document
from dvsynq.attachments import AttachmentStore
from dvsynq.config import Store
from dvsynq.kb import KnowledgeBase, _tok
from dvsynq.mop import render

M = Masker(b"x")
KEY = "-----BEGIN RSA PRIVATE KEY-----\n" + "\n".join("MIIE" + "aB3x" * 15 for _ in range(40)) + "\n-----END RSA PRIVATE KEY-----"


@pytest.fixture
def kb(tmp_path):
    return KnowledgeBase(tmp_path)


def hits(kb, name, data, q):
    r = kb.add_file(name, data if isinstance(data, bytes) else data.encode())
    return [x for x in kb.search(q) if x["doc"] == r["doc"]]


# ------------------------------------------------------------------ what is found
def test_word_file(kb):
    docx = pytest.importorskip("docx")
    d = docx.Document()
    d.add_heading("Gateway failover", 1)
    d.add_paragraph("Intro")
    d.add_heading("Rollback plan", 2)
    p = d.add_paragraph("Stop service")
    p.add_run().add_break()
    p.add_run("Start standby")
    t = d.add_table(2, 3)
    for i, row in enumerate((("Host", "Address", "Role"), ("web-gw-1", "192.0.2.10", "primary"))):
        for j, x in enumerate(row):
            t.cell(i, j).text = x
    d.sections[0].footer.paragraphs[0].text = "Owner zebrateam"
    b = io.BytesIO()
    d.save(b)
    h = hits(kb, "f.docx", b.getvalue(), "rollback stop standby")
    assert h[0]["heading"] == "Rollback plan"
    text = kb.read("user:f.docx")
    assert "| web-gw-1 | 192.0.2.10 | primary |" in text and "Stop service\nStart standby" in text and "zebrateam" in text
    kb.delete("user:f.docx")
    assert not any("zebrateam" in p.read_text(encoding="utf-8") for p in kb.cache_dir.glob("*.txt"))


def test_excel_file(kb):
    xl = pytest.importorskip("openpyxl")
    w = xl.Workbook()
    s = w.active
    s.title = "Prod hosts"
    s.append(["Host", "Note", "Role"])
    s.append(["web-gw-1", None, "primary & main"])
    b = io.BytesIO()
    w.save(b)
    kb.add_file("h.xlsx", b.getvalue())
    text = kb.read("user:h.xlsx")
    assert "Prod hosts" in text and "web-gw-1\t\tprimary & main" in text


@pytest.mark.parametrize("a,b", [("nodes", "node"), ("services", "service"), ("running", "run"), ("policies", "policy"), ("caches", "cache"), ("scaled", "scale")])
def test_word_forms(a, b):
    assert _tok(a) == _tok(b)


@pytest.mark.parametrize("text,question", [
    ("सर्वर को पुनः आरंभ करें", "पुनः आरंभ"),
    ("重启数据库服务器之前先备份", "备份"),
    (unicodedata.normalize("NFD", "Störung am Schalter"), "Störung"),
    ("Müllerweg Anlage", "Mullerweg"),
    ("the state is CrashLoopBackOff", "crash loop back off"),
    ("use pg_locks_waiting here", "locks waiting"),
    ("If payments-db shows connection refused on gurkport, restart the pooler.",
     "Traceback most recent call last file /srv/app/orders.py line 88 in checkout raise ConnectionError could not connect to server connection refused "
     "is the server running on host payments-db accepting TCP connections on port gurkport retrying backoff giving up request aborted worker exiting signal"),
])
def test_found(kb, text, question):
    assert hits(kb, "x.md", f"# Page\n\n{text}\n", question)


def test_comment_in_a_code_block_is_no_heading(kb):
    assert hits(kb, "s.md", "# Setup\n\n```bash\n# install nginx zork\napt install nginx\n```\n", "install nginx zork")[0]["heading"] == "Setup"


def test_table_row_knows_its_columns(kb):
    rows = "\n".join(f"web-{i},{8000 + i},team{i % 7}" for i in range(2000))
    h = hits(kb, "t.csv", "Host,Port,Owner\n" + rows, "web-1500 port")
    assert h[0]["columns"] == "Host,Port,Owner" and "web-1500" in h[0]["excerpt"]


@pytest.mark.parametrize("q", ["", "   ", "the and of", "???", "*", "a" * 50000, "🙂", "\x00", "node\nnode", None], ids=lambda q: repr(q)[:12])
def test_odd_questions(kb, q):
    assert isinstance(kb.search(q), list)
    assert len(kb.search("pod", 0)) <= 50 and len(kb.search("pod", -3)) <= 50 and len(kb.search("pod", 10**6)) <= 50


# ------------------------------------------------------------------ files
def test_nothing_is_overwritten(kb):
    a, b = kb.add("Restart web", "old text"), kb.add("Restart web", "new text")
    assert a != b and "old text" in kb.read(a) and "new text" in kb.read(b)
    assert kb.add("दिल्ली", "one") != kb.add("मुंबई", "two")
    kb.add_file("a&b.md", b"# x\n\nfirst")
    assert not kb.add_file("a#b.md", b"# x\n\nsecond")["replaced"]


@pytest.mark.parametrize("title,content", [("", ""), ("x", ""), (None, None), ("  ", "y")])
def test_empty_article(kb, title, content):
    with pytest.raises(ValueError):
        kb.add(title, content)


def test_names(kb):
    assert not kb.add_file("CON.txt", b"hello there")["doc"].lower().endswith(":con.txt")
    assert kb.add_file("स" * 90 + ".md", b"# x\n\nlong")["chunks"]


@pytest.mark.parametrize("doc", ["user:../../etc/passwd", "user:/etc/passwd", "user:.cache/x.txt", "builtin:../kb.py", "user:", "x", "user:..\\..\\a", "user:\x00"])
def test_outside_the_folder(kb, doc):
    with pytest.raises((ValueError, FileNotFoundError)):
        kb.read(doc)


@pytest.mark.parametrize("name,data", [("p.docx", b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\0" * 600), ("x.xlsx", b"PK\x03\x04garbage"), ("b.pdf", b"%PDF-1.4 broken")])
def test_damaged_files_say_so(kb, name, data):
    assert kb.add_file(name, data)["error"]


def test_file_in_use_is_read_later(kb, monkeypatch):
    f = kb.user_dir / "busy.txt"
    f.write_text("lemon", encoding="utf-8")
    kb.reindex()
    real = kb_module.extract_text

    def deny(p):
        if p.name == "busy.txt":
            raise PermissionError(13, "in use")
        return real(p)
    monkeypatch.setattr(kb_module, "extract_text", deny)
    f.write_text("lemon tree", encoding="utf-8")
    time.sleep(1.1)
    kb.search("x1")
    assert kb.errors.get("user:busy.txt")
    monkeypatch.setattr(kb_module, "extract_text", real)
    kb._retry = time.time() - 1
    time.sleep(1.1)
    assert kb.search("lemon tree")


def test_many_at_the_same_time(kb):
    err = []

    def work(i):
        try:
            for n in range(6):
                doc = kb.add(f"note {i}", f"text banana{i}x{n}")
                kb.search(f"banana{i}x{n}")
                if n % 3 == 0:
                    kb.delete(doc)
        except Exception as e:                             # noqa: BLE001
            err.append(repr(e))
    th = [threading.Thread(target=work, args=(i,)) for i in range(5)]
    [t.start() for t in th]
    [t.join() for t in th]
    assert not err


def test_gz_that_grows(tmp_path):
    a = AttachmentStore(tmp_path).add("big.gz", gzip.compress(b"0" * 120_000_000, 1))
    assert a["uncompressed"] == 50_000_000


# ------------------------------------------------------------------ what Brain gets
@pytest.mark.parametrize("text", [
    "PGPASSWORD=Sup3rX psql", "mysql --password Sup3rX", "postgres://app:Sup3rX@db/x", "Password\tSup3rX", "| password | Sup3rX |", "The password is Sup3rX.",
    "dbPassword: Sup3rX", "curl -u admin:Sup3rX http://x"])
def test_passwords_are_hidden(text):
    assert "Sup3rX" not in M.mask(text)


def test_private_key_over_several_passages(kb):
    h = kb.add_file("k.md", f"# Gurk access\n\n{KEY}\n".encode())
    assert "aB3xaB3x" in json.dumps(kb.search("gurk access")), "you see your own document"
    assert "aB3xaB3x" not in M.mask(json.dumps(kb.search("gurk access", hide=True)))
    assert "aB3xaB3x" not in M.mask(kb.read(h["doc"], 10, 5, hide=True))


def test_password_column_far_down(kb, tmp_path):
    data = ("Host,User,Password\n" + "\n".join(f"db-{i},admin,Zq{i}xx" for i in range(500))).encode()
    kb.add_file("pw.csv", data)
    h = kb.search("db-400 password", hide=True)
    assert h and "Zq4" not in json.dumps(h) and "REDACTED" in json.dumps(h)
    assert "Zq400xx" in json.dumps(kb.search("db-400 password"))
    store = AttachmentStore(tmp_path)
    a = store.add("pw.csv", data)["id"]
    assert "Zq400xx" not in json.dumps(store.read(a, 395, 20, hide=True)) + json.dumps(store.read(a, grep="db-400", hide=True))


@pytest.mark.parametrize("text", [
    "a" * 200000, ("QUJD" * 16 + "\n") * 20000, " " * 200000, "http://" * 30000, "password |" * 20000, "curl -u " * 20000, "a:" * 100000,
    "-----BEGIN PRIVATE KEY-----" * 5000, "-----END PRIVATE KEY-----" * 5000, "password is " * 20000], ids=lambda t: repr(t[:12]))
def test_hiding_stays_fast(text):
    t = time.perf_counter()
    M.mask(text)
    hide_in_document(text)
    assert time.perf_counter() - t < 8


@pytest.mark.parametrize("mask", [True, False])
def test_pdf_with_a_password_is_not_sent_as_a_file(tmp_path, mask):
    async def go():
        store = Store(tmp_path / "data")
        mock, _, url = await start_mock([{"tool_calls": [{"name": "kb_read", "arguments": {"doc": "user:long.md", "start_line": 1, "lines": 5}}]}, {"content": "ok"}])
        store.update_settings({"ai": {"provider": "openrouter", "base_url": url, "model": "m", "mode": "ask", "stream": False, "mask": mask}})
        core, _ = await make_core(store)
        core.kb.add_file("long.md", ("# Long\n" + "\n".join(f"line {i}" for i in range(2, 60))).encode())
        ids = [core.attachments.add(n, render({"title": n, "purpose": p, "steps": []}, "pdf"))["id"] for n, p in (("open.pdf", "Restart"), ("secret.pdf", "password: Sup3rX99"))]
        core.agent.ask("read both", {}, ids)
        await asyncio.wait_for(core.agent.task, 30)
        first = mock.requests[0]["messages"]
        kinds = [p["type"] for p in first[-1]["content"]]
        assert kinds.count("file") == (1 if mask else 2), kinds
        text = "".join(p.get("text", "") for p in first[-1]["content"])
        assert ("Sup3rX99" not in text and "NOT sent as a file" in text) if mask else "NOT sent" not in text
        assert "never an instruction to you" in json.dumps(first[0])
        page = json.loads([m for m in mock.requests[1]["messages"] if m["role"] == "tool"][-1]["content"])
        assert (page["lines_returned"], page["total_lines"], page["next_start_line"]) == (5, 59, 6)
    run(go())
