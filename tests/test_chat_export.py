"""Exporting chats: the chosen sections only, all chats, awkward text, and pictures from the screenshot tool."""
import io
import json
import struct
import sys
import zipfile
import zlib

import pytest

from dvsynq.ai import chat_export as X
import test_agent_chat

go, store = test_agent_chat.go, test_agent_chat.store

CMD = "awk '{print $1}' f | sort   # ``` <b>&"


def conv(title="Why slow?", **k):
    ap = {"ev": "approval", "id": "a1", "call_id": "c1", "title": "Running", "args": {"command": CMD}, "risk": "safe", "targets": ["web-01"], "time": "2026-12-24 10:00:00", "summary": "WHAT_TEXT",
          "reason": "WHY_TEXT", "steps": [{"cmd": "sort", "text": "STEP_TEXT", "then": ""}], "impact": ["IMPACT_TEXT"]}
    return {"id": k.get("id", "x"), "title": title, "updated": 1766550000, "display": [
        {"ev": "user", "uid": "u1", "text": title}, {"ev": "tool_call", "id": "c1", "title": "Running"}, ap, {"ev": "approval_done", "id": "a1", "ok": True},
        {"ev": "tool_result", "id": "c1", "ok": True, "seconds": 0.2, "summary": json.dumps({"stdout": "RESULT_TEXT", "stderr": "", "exit_code": 0})}, {"ev": "message", "text": "ANSWER_TEXT"},
        {"ev": "user", "uid": "u2", "text": "second <script>alert(1)</script>"}, {"ev": "approval", "kind": "tab", "id": "t"}, dict(ap, id="a2", call_id="c2", args={"command": "rm -rf /x"}, risk="dangerous", prod=True),
        {"ev": "approval_done", "id": "a2", "ok": False, "how": "rejected"}, {"ev": "message", "text": "ok"}]}


@pytest.mark.parametrize("fmt", X.FORMATS)
def test_only_the_chosen_sections(fmt):
    text = {"messages": "ANSWER_TEXT", "commands": "awk", "summaries": "WHAT_TEXT", "steps": "STEP_TEXT", "results": "RESULT_TEXT"}
    for part, marker in text.items():
        out = X.export([conv()], [part], fmt)[1].decode("utf-8-sig")
        assert marker in out
        assert not [m for p, m in text.items() if p != part and m in out], (fmt, part)
    full = X.export([conv()], list(X.PARTS), fmt)[1].decode("utf-8-sig")
    assert all(m in full for m in (*text.values(), "WHY_TEXT", "IMPACT_TEXT", "rejected", "approved, finished in 0.2 s"))
    assert "PRODUCTION" in full or fmt == "json"


def test_html_is_safe_and_commands_are_exact():
    h = X.export([conv()], list(X.PARTS), "html")[1].decode()
    assert "<script>" not in h and "&lt;script&gt;" in h and "&lt;b&gt;&amp;" in h
    assert CMD in X.export([conv()], ["commands"], "md")[1].decode() and "````bash" in X.export([conv()], ["commands"], "md")[1].decode()
    assert json.loads(X.export([conv()], ["commands"], "json")[1])["chats"][0]["turns"][0]["items"][0]["command"] == CMD


def test_one_question_zip_and_errors():
    out = X.export([conv()], list(X.PARTS), "md", uid="u2")[1].decode()
    assert "rm -rf /x" in out and "ANSWER_TEXT" not in out
    ext, data = X.export([conv("Same"), conv("Same"), conv("Ünï/..\\x")], ["messages"], "txt", bundle=True)
    names = zipfile.ZipFile(io.BytesIO(data)).namelist()
    assert ext == "zip" and len(set(names)) == 3 and not [n for n in names if "/" in n or "\\" in n or ".." in n]
    assert b"\r\n" in zipfile.ZipFile(io.BytesIO(data)).read(names[0])
    for parts, fmt in (([], "md"), (["x"], "md"), (["messages"], "exe")):
        with pytest.raises(ValueError):
            X.export([conv()], parts, fmt)
    with pytest.raises(ValueError):
        X.export([], ["messages"])


def png(w=4, h=3):
    raw = b"".join(b"\0" + b"\x10\x80\xf0" * w for _ in range(h))

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


def test_routes(store, tmp_path, monkeypatch):
    from aiohttp import FormData
    from aiohttp.test_utils import TestClient, TestServer

    from dvsynq.server import App, build_app
    (tmp_path / "Downloads").mkdir()
    monkeypatch.setattr("dvsynq.transfer.places", lambda: {"Downloads": str(tmp_path / "Downloads")})
    d = store.root / "agent" / "conversations"
    d.mkdir(parents=True, exist_ok=True)
    for i in ("one", "two"):
        (d / f"{i}.json").write_text(json.dumps(conv("Chat " + i, id=i)))
    (d / "broken.json").write_text("{")

    def form(action, *shots):
        f = FormData()
        f.add_field("action", action)
        for n, b in shots:
            f.add_field("shot", b, filename=n, content_type="image/png")
        return f

    async def t():
        core = App(store)
        async with TestClient(TestServer(build_app(core))) as cl:
            await cl.get(f"/?t={core.token}")
            r = await (await cl.post("/api/agent/export", json={"ids": "all", "parts": ["messages"], "format": "md"})).json()
            assert "Chat one" in r["text"] and "Chat two" in r["text"]
            r = await (await cl.post("/api/agent/export", json={"ids": ["two", "../../dvsynq"], "parts": ["commands"], "format": "html", "save": True})).json()
            saved = open(r["path"], encoding="utf-8").read()
            assert "Chat two" in saved and "Chat one" not in saved and "ANSWER_TEXT" not in saved
            assert (await cl.post("/api/agent/export", json={"ids": "all", "parts": []})).status == 400
            r = await (await cl.post("/api/screenshots", data=form("png", ("a b.png", png()), ("../x.png", png())))).json()
            assert len(r["paths"]) == 2 and all(p.startswith(str(tmp_path / "Downloads")) and p.endswith(".png") for p in r["paths"])
            r = await (await cl.post("/api/screenshots", data=form("pdf", ("a.png", png()), ("b.png", png())))).json()
            assert open(r["path"], "rb").read(5) == b"%PDF-"
            assert (await cl.post("/api/screenshots", data=form("png", ("a.png", b"not a picture")))).status == 400
            assert (await cl.post("/api/screenshots", data=form("run", ("a.png", png())))).status == 400
            if not sys.platform.startswith("win"):
                r = await cl.post("/api/screenshot/window")
                assert r.status == 409 and (await r.json())["fallback"]
    go(t())


@pytest.mark.skipif(not sys.platform.startswith("win"), reason="Windows clipboard")
def test_picture_on_the_windows_clipboard():
    from PIL import ImageGrab

    from dvsynq import clipboard
    clipboard.write_image(png(8, 6))
    im = ImageGrab.grabclipboard()
    assert im is not None and im.size == (8, 6) and im.convert("RGB").getpixel((2, 2)) == (16, 128, 240)
