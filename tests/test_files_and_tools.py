"""Office files, archives, scripts, importers, the ChatGPT adapter and network helpers, with files and servers made for the test. All names are invented."""
import asyncio
import io
import json
import socket
import tarfile
import zipfile

import pytest

from dvsynq import importers, nettools, office
from dvsynq.ai import plan
from dvsynq.ai.llm import LLMError
from dvsynq.attachments import AttachmentStore
from dvsynq.config import Store
from dvsynq.testing import TestSSHServer
from tests.test_all import add_test_session, make_core


# ------------------------------------------------------------------ Office
def test_excel_values_as_a_person_sees_them():
    import datetime

    from openpyxl import Workbook
    from openpyxl.utils.datetime import CALENDAR_MAC_1904
    for mac in (False, True):
        w = Workbook()
        if mac:
            w.epoch = CALENDAR_MAC_1904
        s = w.active
        s.title = "Change plan"
        s.append(["host", "start", "day", "clock", "ok", "count", "price"])
        s.append(["web-01", datetime.datetime(2026, 12, 30, 22, 15), datetime.date(2027, 1, 2), datetime.time(6, 30), True, 45999, 12.5])
        s["G2"].number_format = '#,##0.00 "days"'                # the word in quotes is no date code
        s["J3"] = "far right"
        w.create_sheet("Empty")
        b = io.BytesIO()
        w.save(b)
        t = office.xlsx(b.getvalue())
        assert "--- sheet 1 --- Change plan" in t and "web-01\t2026-12-30 22:15\t2027-01-02\t06:30\tTRUE\t45999\t12.5" in t, t
        assert "\t" * 9 + "far right" in t


def test_powerpoint_with_notes_and_word_with_a_table():
    from docx import Document
    from pptx import Presentation
    p = Presentation()
    s = p.slides.add_slide(p.slide_layouts[1])
    s.shapes.title.text = "Rollback"
    s.placeholders[1].text = "Stop the job"
    s.notes_slide.notes_text_frame.text = "Call the shift first"
    b = io.BytesIO()
    p.save(b)
    t = office.pptx(b.getvalue())
    assert "Rollback" in t and "Stop the job" in t and "Notes: Call the shift first" in t, t
    d = Document()
    d.add_heading("Steps", 1)
    d.add_paragraph("one\ttwo")
    tb = d.add_table(1, 2)
    tb.cell(0, 0).text, tb.cell(0, 1).text = "host", "web-01"
    b = io.BytesIO()
    d.save(b)
    t = office.docx(b.getvalue())
    assert "Steps" in t and "one\ttwo" in t and "host" in t and "web-01" in t


@pytest.mark.parametrize("f", [office.docx, office.xlsx, office.pptx])
def test_damaged_office_files_say_so(f):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for n in ("word/document.xml", "xl/workbook.xml", "xl/worksheets/sheet1.xml", "ppt/presentation.xml", "ppt/slides/slide1.xml"):
            z.writestr(n, "<broken")
    with pytest.raises(ValueError, match="damaged"):
        f(b.getvalue())


def test_archives_pictures_and_encodings(tmp_path):
    st = AttachmentStore(tmp_path)
    b = io.BytesIO()
    with tarfile.open(fileobj=b, mode="w:gz") as t:
        for n, d in (("logs/app.log", b"ERROR checkout failed\n"), ("logs/core.bin", b"\0\1\2" * 50)):
            i = tarfile.TarInfo(n)
            i.size = len(d)
            t.addfile(i, io.BytesIO(d))
    m = st.add("logs.tar.gz", b.getvalue())
    got = json.dumps(st.read(m["id"]))
    assert "logs/core.bin" in got and "ERROR checkout failed" in got
    for enc in ("utf-16", "utf-16-be", "latin-1", "utf-8-sig"):
        m = st.add(f"{enc}.log", "ERROR größe\nzweite Zeile\n".encode(enc))
        assert "ERROR größe" in json.dumps(st.read(m["id"]), ensure_ascii=False), enc
    from PIL import Image
    p = io.BytesIO()
    Image.new("RGB", (5000, 3000), "white").save(p, "PNG")
    m = st.add("big.png", p.getvalue())
    url = st.data_url(m["id"], 1500) if st.data_url.__code__.co_argcount > 2 else st.data_url(m["id"])
    import base64
    im = Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[1])))
    assert max(im.size) <= 2048 and abs(im.size[0] / im.size[1] - 5 / 3) < 0.01


def test_scanned_pdf_is_read_with_ocr(tmp_path):
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB", (1200, 500), "white")
    ImageDraw.Draw(im).text((60, 180), "CHANGE WINDOW 22:00", font=ImageFont.load_default(72), fill="black")
    b = io.BytesIO()
    im.save(b, "PDF", resolution=100)
    st = AttachmentStore(tmp_path)
    m = st.add("scan.pdf", b.getvalue())
    t = json.dumps(st.read(m["id"]))
    assert "CHANGE" in t and "WINDOW" in t, t[:400]


# ------------------------------------------------------------------ sessions of other programs
def test_securecrt_folder_and_zip(tmp_path):
    ini = 'S:"Protocol Name"=SSH2\nS:"Hostname"=web-01.example.net\nD:"[SSH2] Port"=000008ae\nS:"Username"=ops\nS:"Identity Filename V2"=C:\\keys\\id.pem::rawkey\n'
    files = {"Sessions/Shop/web 01.ini": ini, "Sessions/console.ini": 'S:"Protocol Name"=Serial\nS:"Com Port"=COM3\nD:"Baud Rate"=00002580\n',
             "Sessions/Default.ini": ini, "Sessions/__FolderData__.ini": "x", "Sessions/tapi.ini": 'S:"Protocol Name"=TAPI\n', "readme.txt": "x"}
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        for n, d in files.items():
            z.writestr(n, "\ufeff" + d)
            f = tmp_path / n
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text("\ufeff" + d, encoding="utf-8")
    for got in (importers.import_securecrt(b.getvalue()), importers.import_securecrt(str(tmp_path / "Sessions"))):
        by = {s["name"]: s for s in got}
        assert set(by) == {"web 01", "console"}
        w, c = by["web 01"], by["console"]
        assert (w["folder"], w["host"], int(w["port"]), w["username"], w["key_file"]) == ("Shop", "web-01.example.net", 2222, "ops", "C:\\keys\\id.pem")
        assert (c["protocol"], c["serial_port"], c["baud"]) == ("serial", "COM3", 9600)


def test_mobaxterm_kinds():
    t = ("[Bookmarks]\nSubRep=Shop\\Web\nImgNum=41\n"
         "web-01= #109#0%web-01.example.net%2222%ops%%-1%-1%%gw.example.net%22%%0%0%0%%_ProfileDir_\\.ssh\\id_ed25519%%-1\n"
         "console= #131#8%COM4%9600%0\nshell= #100#0%\nwin= #91#4%win-01.example.net%3389%admin%\nunknown= #140#0%x%\n")
    by = {s["name"]: s for s in importers.import_mobaxterm(t)}
    assert set(by) == {"web-01", "console", "shell", "win"}
    assert by["web-01"]["folder"] == "Shop/Web" and int(by["web-01"]["port"]) == 2222 and "gw.example.net" in by["web-01"]["notes"]
    assert (by["console"]["protocol"], by["console"]["serial_port"], by["console"]["baud"]) == ("serial", "COM4", 9600)
    assert by["shell"]["protocol"] == "local" and by["win"]["protocol"] == "rdp"


@pytest.mark.parametrize("args, want", [
    ("-P 2222 -l ops -i C:\\keys\\a.ppk", {"port": 2222, "username": "ops", "key_file": "C:\\keys\\a.ppk"}),
    ("-load base -A -X", {"putty_session": "base", "agent_forward": True, "x11": True}),
    ("-telnet", {"protocol": "telnet"}), ("-raw -pw secret", {"protocol": "raw"}),
    ("-L 8080:web.example.net:80 -D1080", {"tunnels": [{"type": "L", "listen_host": "127.0.0.1", "listen_port": 8080, "dest_host": "web.example.net", "dest_port": 80}, {"type": "D", "listen_host": "127.0.0.1", "listen_port": 1080}]}),
    ("-L [::1]:8080:[2001:db8::5]:80", {"tunnels": [{"type": "L", "listen_host": "::1", "listen_port": 8080, "dest_host": "2001:db8::5", "dest_port": 80}]}),
    ("-L nonsense -R 1:x", {}), ('-l "unclosed', {"username": "unclosed"}), ("", {}),
])
def test_putty_options(args, want):
    assert importers.parse_putty_args(args) == want


# ------------------------------------------------------------------ ChatGPT adapter
def test_chatgpt_messages_and_stream():
    msgs = [{"role": "system", "content": "be exact"}, {"role": "user", "content": [{"type": "text", "text": "look"}, {"type": "image_url", "image_url": {"url": "data:image/png;base64,AA"}}, {"type": "file", "file": {"filename": "a.pdf", "file_data": "data:x"}}]},
            {"role": "assistant", "content": "", "tool_calls": [{"id": "c1", "type": "function", "function": {"name": "run_command", "arguments": "{}"}}]}, {"role": "tool", "tool_call_id": "c1", "content": "ok"}]
    b = plan.payload("m", msgs, [{"name": "run_command", "description": "d", "parameters": {}}])
    assert b["instructions"] == "be exact" and [i.get("type") for i in b["input"]] == [None, "function_call", "function_call_output"]
    assert [p["type"] for p in b["input"][0]["content"]] == ["input_text", "input_image", "input_file"]

    async def lines(*ev):
        yield b": comment\n"
        for e in ev:
            yield b"data: " + (e if isinstance(e, bytes) else json.dumps(e).encode()) + b"\n"
    done = {"type": "response.completed", "response": {"output": [{"type": "message", "content": [{"text": "hel"}, {"refusal": "lo"}]}, {"type": "function_call", "call_id": "c", "name": "run_command", "arguments": '{"command": "uptime"}'}], "usage": {"total_tokens": 5}}}
    said = []

    async def delta(kind, t):
        said.append((kind, t))

    async def go():
        r = await plan.consume(lines({"type": "response.output_text.delta", "delta": "hello"}, done), delta, None)
        assert r["content"] == "hello" and r["tool_calls"] == [{"id": "c", "name": "run_command", "arguments": {"command": "uptime"}}] and said == [("text", "hello")]
        for ev, stop, says in ((({"type": "response.failed", "response": {"error": {"code": "usage_limit"}}},), None, "usage_limit"), ((b"[DONE]",), None, "ended before completion"), ((), None, "ended before completion"),
                               ((done,), lambda: True, "Stopped"), (({"type": "response.completed", "response": {"output": [{"type": "function_call", "namespace": "other", "call_id": "c", "name": "x", "arguments": "{}"}]}},), None, "namespace")):
            with pytest.raises(LLMError, match=says):
                await plan.consume(lines(*ev), delta, stop)
    asyncio.run(go())


# ------------------------------------------------------------------ scripts
SCRIPT = """
t = dt.open("lab")
dt.sendline(t, "echo first; echo READY-$((40+1))")
dt.sleep(0.6)
dt.log("saw", dt.wait_for(t, r"READY-41|login ok", 5))
dt.log("run", dt.run(t, "echo from-run")["stdout"])
dt.log("typed into", dt.broadcast("echo all"))
dt.log("missing", repr(dt.wait_for(t, "never-there", 0.3)))
dt.log("screen", any("from-run" in x for x in dt.screen(t)))
dt.log("tabs", len(dt.tabs()))
for bad in (lambda: dt.open("nobody"), lambda: dt.send("t-none", "x")):
    try: bad()
    except KeyError as e: dt.log("refused", e)
"""


def test_scripts_drive_terminals(tmp_path):
    sshd = TestSSHServer()

    async def go():
        core, _ = await make_core(Store(tmp_path))
        add_test_session(core.store, sshd)
        rid = core.scripts.start(code=SCRIPT)
        for _ in range(300):
            if core.scripts.runs[rid]["status"] != "running":
                break
            await asyncio.sleep(0.05)
        rec, out = core.scripts.runs[rid], "\n".join(core.scripts.runs[rid]["api"].lines)
        assert "saw" in out and "saw \n" not in out + "\n" and "run from-run" in out and "typed into 1" in out and "missing ''" in out and "screen True" in out and "tabs 1" in out and out.count("refused") == 2, (rec["status"], out, rec["output"])
        rid = core.scripts.start(code="dt.log('begin')\ndt.sleep(60)")
        await asyncio.sleep(0.3)
        core.scripts.cancel(rid)
        for _ in range(60):
            if core.scripts.runs[rid]["status"] != "running":
                break
            await asyncio.sleep(0.05)
        assert core.scripts.runs[rid]["status"] == "cancelled"
        await core.shutdown()
    asyncio.run(go())
    sshd.close()


# ------------------------------------------------------------------ network helpers
def test_ports_and_names():
    s = socket.create_server(("127.0.0.1", 0))
    p = s.getsockname()[1]
    assert not nettools.local_port_free(p) and nettools.find_free_port(p, p + 50) != p
    assert nettools.find_free_port(p, p + 1) not in (0, p)                       # the range is full: any free one
    assert "in use" in nettools.explain_bind_failure(p, "x")
    assert "in use" in nettools.explain_bind_failure(p, "[Errno 98] Address already in use", {}) and "blocked" in nettools.explain_bind_failure(p, "[WinError 10013] forbidden", {})
    assert nettools.explain_bind_failure(p, "strange", {}) == "strange"
    assert any(str(p) in x["local"] for x in nettools.who_uses_port(p))
    s.close()
    assert "error" in nettools.dns_lookup("no-such-name.invalid") and "127.0.0.1" in nettools.dns_lookup("localhost")["addresses"]
    for bad in (0, 70000):
        with pytest.raises(ValueError):
            nettools.shown_command("port", port=bad)
    for bad in ("", "a b", "x;reboot", "-f"):
        with pytest.raises(ValueError):
            nettools.shown_command("ping", bad)


def test_windows_port_lists(monkeypatch):
    """The answers of netstat, tasklist and netsh, as Windows prints them."""
    import subprocess
    said = {"netstat": "\r\nActive Connections\r\n\r\n  Proto  Local Address          Foreign Address        State           PID\r\n  TCP    0.0.0.0:135            0.0.0.0:0              LISTENING       1012\r\n  TCP    127.0.0.1:8080         0.0.0.0:0              LISTENING       4711\r\n"
                       "  TCP    [::1]:8081             [::]:0                 LISTENING       4712\r\n  TCP    192.0.2.4:50122        192.0.2.9:443          ESTABLISHED     900\r\n",
            "tasklist": '"svchost.exe","1012","Services","0","9,000 K"\r\n"java.exe","4711","Console","1","900,000 K"\r\n',
            "netsh": "\r\nProtocol tcp Port Exclusion Ranges\r\n\r\nStart Port    End Port\r\n----------    --------\r\n      5357        5357\r\n     50000       50059     *\r\n"}

    def run(cmd, **k):
        assert k["stdin"] == subprocess.DEVNULL
        out = said[cmd[0]]
        if "/FI" in cmd:
            out = "".join(x + "\r\n" for x in out.splitlines() if f'"{cmd[2].split()[-1]}"' in x)
        return subprocess.CompletedProcess(cmd, 0, out.encode(), b"")
    monkeypatch.setattr(nettools, "IS_WINDOWS", True)
    monkeypatch.setattr(nettools, "_EXCL", None)
    monkeypatch.setattr(nettools.subprocess, "run", run)
    got = nettools.listeners()
    assert got[8080]["process"] == "java.exe" and got[8080]["pid"] == "4711" and 8081 in got and 50122 not in got
    assert nettools.who_uses_port(8080) == [{"local": "127.0.0.1:8080", "pid": "4711", "process": "java.exe"}]
    assert "java.exe" in nettools.explain_bind_failure(8080, "x") and "reserved by Windows" in nettools.explain_bind_failure(50010, "x", {})


