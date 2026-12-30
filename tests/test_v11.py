"""v1.1 features: attachments, multimodal turns, view_image, conversations, regenerate, retries, web & local tools, PKCE."""
import asyncio
import io
import json
import sys
import zipfile
from pathlib import Path

import pytest
from aiohttp import web

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_all import make_core, run, start_mock  # noqa: E402
from dvsynq.attachments import AttachmentStore  # noqa: E402
from dvsynq.config import Store  # noqa: E402


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path / "data")


def _png(w=64, h=40):
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (w, h), (200, 30, 30)).save(buf, "PNG")
    return buf.getvalue()


def _docx(text):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("word/document.xml", f'<w:document xmlns:w="x"><w:body><w:p><w:r><w:t>{text}</w:t></w:r></w:p></w:body></w:document>')
    return buf.getvalue()


def _xlsx():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("xl/sharedStrings.xml", "<sst><si><t>pod</t></si><si><t>restarts</t></si><si><t>shop-files-abc</t></si></sst>")
        z.writestr("xl/worksheets/sheet1.xml", '<worksheet><sheetData><row><c t="s"><v>0</v></c><c t="s"><v>1</v></c></row>'
                                              '<row><c t="s"><v>2</v></c><c><v>17</v></c></row></sheetData></worksheet>')
    return buf.getvalue()


def test_attachment_extraction(tmp_path):
    st = AttachmentStore(tmp_path)
    log = st.add("app.log", b"2026-12-15T10:00:00Z ERROR db down\n2026-12-15T10:00:01Z INFO ok\n")
    assert log["kind"] == "text" and log["text_lines"] == 3
    assert st.read(log["id"], grep="ERROR")["matches"] == 1
    import gzip
    gz = st.add("messages.gz", gzip.compress(b"kernel: oom-killer invoked\n"))
    assert "oom-killer" in st.text(gz["id"])
    img = st.add("shot.png", _png())
    assert img["kind"] == "image" and img["width"] == 64 and st.data_url(img["id"]).startswith("data:image/png;base64,")
    d = st.add("runbook.docx", _docx("Restart shop-files carefully"))
    assert "Restart shop-files" in st.text(d["id"])
    x = st.add("pods.xlsx", _xlsx())
    assert "shop-files-abc\t17" in st.text(x["id"])
    zbuf = io.BytesIO()
    with zipfile.ZipFile(zbuf, "w") as z:
        z.writestr("logs/a.log", "zip member ERROR line")
        z.writestr("bin/x.bin", b"\x00\x01")
    zz = st.add("bundle.zip", zbuf.getvalue())
    assert zz["kind"] == "archive" and "logs/a.log" in st.text(zz["id"]) and "zip member ERROR" in st.text(zz["id"])
    from dvsynq import mop
    pdf = mop.render({"title": "PDF attach test", "steps": [{"title": "s", "commands": ["kubectl get pods -A"]}]}, "pdf")
    p = st.add("mop.pdf", pdf)
    assert p["kind"] == "pdf" and p["pages"] == 1 and "kubectl get pods -A" in st.text(p["id"])
    b = st.add("blob.bin", bytes(range(256)) * 4)
    assert b["kind"] == "binary" and "00000000" in st.text(b["id"])
    st2 = AttachmentStore(tmp_path)  # persisted index
    assert len(st2.list()) == 8
    st2.delete(b["id"])
    assert len(st2.list()) == 7


def test_agent_multimodal_view_image_and_tools(store, tmp_path):
    async def go():
        script = [
            {"tool_calls": [{"name": "read_attachment", "arguments": {"id": "__LOG__", "grep": "CrashLoop"}},
                            {"name": "attachment_digest", "arguments": {"id": "__LOG__"}},
                            {"name": "view_image", "arguments": {"id": "__IMG__"}}]},
            {"tool_calls": [{"name": "find_files", "arguments": {"pattern": "*.cfg", "folder": str(tmp_path)}},
                            {"name": "read_local_file", "arguments": {"path": str(tmp_path / "router.cfg")}},
                            {"name": "inspect_path", "arguments": {"path": str(tmp_path)}},
                            {"name": "fetch_url", "arguments": {"url": "__URL__"}}]},
            {"content": "Root cause: CrashLoopBackOff on line 2."},
        ]
        mock, runner, url = await start_mock(script)
        page = web.Application()
        page.router.add_get("/doc", lambda r: web.Response(text="<html><head><title>Doc</title></head><body><nav>x</nav><p>AllowTcpForwarding default yes</p></body></html>", content_type="text/html"))
        pr = web.AppRunner(page)
        await pr.setup()
        site = web.TCPSite(pr, "127.0.0.1", 0)
        await site.start()
        purl = f"http://127.0.0.1:{site._server.sockets[0].getsockname()[1]}/doc"
        (tmp_path / "router.cfg").write_text("hostname r1\ninterface ge-0/0/0\n")
        store.update_settings({"ai": {"provider": "openrouter", "base_url": url, "model": "m", "mode": "ask", "stream": False}})
        core, ev = await make_core(store)
        log = core.attachments.add("pod.log", b"line1\n2026-12-15T10:00:00Z ERROR pod x CrashLoopBackOff imsi=404451234567890\n")
        img = core.attachments.add("err.png", _png())
        pdf = core.attachments.add("guide.pdf", __import__("dvsynq.mop", fromlist=["x"]).render({"title": "G", "steps": []}, "pdf"))
        for s in script:
            for c in s.get("tool_calls", []):
                for k, v in c["arguments"].items():
                    c["arguments"][k] = {"__LOG__": log["id"], "__IMG__": img["id"], "__URL__": purl}.get(v, v)
        core.agent.ask("why is the pod failing?", {}, [log["id"], img["id"], pdf["id"]])
        asked = []
        for _ in range(300):
            if core.agent.task.done():
                break
            for fut in list(core.agent.approvals.values()):
                asked.append(1)
                fut.done() or fut.set_result((True, None))
            await asyncio.sleep(0.1)
        assert asked and any(e.get("ev") == "approval" and e["tool"] == "fetch_url" and "network" in e["impact"][0] for e in core.agent.display)      # an address of this PC
        first = mock.requests[0]["messages"][-1]["content"]
        kinds = [p["type"] for p in first]
        assert kinds == ["text", "image_url", "file"], kinds
        assert "CrashLoopBackOff" in first[0]["text"] and "404451234567890" not in first[0]["text"]  # masked preview
        assert '"_att"' not in json.dumps(mock.requests[0]) and '"_text"' not in json.dumps(mock.requests[0])
        # step 2 request: view_image delivered pixels as a follow-up user message, original turn kept media
        req2 = mock.requests[1]["messages"]
        assert req2[-1]["role"] == "user" and req2[-1]["content"][1]["type"] == "image_url"
        tool_res = [json.loads(m["content"]) for m in req2 if m["role"] == "tool"]
        assert tool_res[0]["matches"] == 1 and tool_res[1]["levels"]["ERROR"] == 1
        req3 = mock.requests[2]["messages"]
        res3 = [m["content"] for m in req3 if m["role"] == "tool"][-4:]
        assert "router.cfg" in res3[0] and "interface ge-0/0/0" in res3[1] and "AllowTcpForwarding default yes" in res3[3] and "<nav>" not in res3[3]
        titles = [e.get("title") for e in ev if e.get("ev") == "tool_call"]
        assert "Looking at image" in " ".join(titles) and any(t.startswith("Reading http") for t in titles)
        done = [e for e in ev if e.get("ev") == "done"][-1]
        assert done["actions"] == 7
        # conversation persisted + export + regenerate
        convs = core.agent.list_conversations()
        assert convs and convs[0]["title"].startswith("why is the pod failing")
        md = core.agent.export("md")
        assert "## You" in md and "[attached: err.png]" in md and "Root cause" in md
        mock.script = [{"content": "Regenerated answer."}]
        core.agent.regenerate({}, "edited question")
        await asyncio.wait_for(core.agent.task, 30)
        last_user = [m for m in mock.requests[-1]["messages"] if m["role"] == "user"][-1]["content"]
        assert last_user[0]["text"].startswith("edited question") and len(last_user) == 3
        assert sum(1 for m in core.agent.history if m["role"] == "user" and not m.get("_synthetic")) == 1
        await core.shutdown()
        await runner.cleanup()
        await pr.cleanup()
    run(go())


def test_media_fallback_and_retry(store):
    """Provider rejects images -> agent retries without media; 429 -> client retries."""
    async def go():
        calls = {"n": 0}

        async def handler(req):
            body = await req.json()
            calls["n"] += 1
            if calls["n"] == 1:
                return web.json_response({"error": {"message": "rate limited"}}, status=429, headers={"Retry-After": "0.1"})
            has_img = any(isinstance(m.get("content"), list) and any(p["type"] == "image_url" for p in m["content"]) for m in body["messages"])
            if has_img:
                return web.json_response({"error": {"message": "This model does not support image input"}}, status=400)
            return web.json_response({"choices": [{"message": {"role": "assistant", "content": "text-only answer"}, "finish_reason": "stop"}]})
        app = web.Application()
        app.router.add_post("/v1/chat/completions", handler)
        r = web.AppRunner(app)
        await r.setup()
        site = web.TCPSite(r, "127.0.0.1", 0)
        await site.start()
        url = f"http://127.0.0.1:{site._server.sockets[0].getsockname()[1]}/v1"
        store.update_settings({"ai": {"provider": "groq", "base_url": url, "model": "m", "stream": False}})
        core, ev = await make_core(store)
        img = core.attachments.add("s.png", _png())
        core.agent.ask("what is this?", {}, [img["id"]])
        await asyncio.wait_for(core.agent.task, 30)
        assert any(e.get("ev") == "note" and "can't take images" in e["text"] for e in ev)
        assert [e for e in ev if e.get("ev") == "message"][-1]["text"] == "text-only answer"
        assert calls["n"] == 3
        await core.shutdown()
        await r.cleanup()
    run(go())


def test_continuation_on_length(store):
    async def go():
        mock, runner, url = await start_mock([{"content": "part one", "finish": "length"}, {"content": "part two"}])
        store.update_settings({"ai": {"provider": "custom", "base_url": url, "model": "m", "stream": False}})
        core, ev = await make_core(store)
        core.agent.ask("long answer please")
        await asyncio.wait_for(core.agent.task, 30)
        msgs = [e for e in ev if e.get("ev") == "message"]
        assert len(msgs) == 2 and msgs[0]["final"] is False and msgs[1]["text"].startswith("part two")
        assert mock.requests[1]["messages"][-1]["content"] == "Continue exactly where you stopped."
        await core.shutdown()
        await runner.cleanup()
    run(go())


def test_http_attachments_conversations_pkce(store):
    from aiohttp import FormData
    from aiohttp.test_utils import TestClient, TestServer

    from dvsynq.server import App, build_app

    async def go():
        core = App(store)
        async with TestClient(TestServer(build_app(core))) as cl:
            await cl.get(f"/?t={core.token}")
            fd = FormData()
            fd.add_field("files", b"ERROR one\nok\n", filename="a.log")
            fd.add_field("files", _png(), filename="paste.png", content_type="image/png")
            r = await cl.post("/api/attachments", data=fd)
            metas = await r.json()
            assert [m["kind"] for m in metas] == ["text", "image"] and "summary" in metas[0]
            r = await cl.get(f"/api/attachments/{metas[1]['id']}", params={"inline": "1"})
            assert r.headers["Content-Type"] == "image/png" and (await r.read())[:4] == b"\x89PNG"
            r = await cl.get(f"/api/attachments/{metas[0]['id']}", params={"text": "1", "grep": "ERROR"})
            assert (await r.json())["matches"] == 1
            r = await cl.post("/api/attachments", json={"text": "selected terminal text", "name": "sel.txt"})
            assert (await r.json())[0]["name"] == "sel.txt"
            r = await cl.get("/api/agent/conversations")
            assert "items" in await r.json()
            r = await cl.post("/api/ai/oauth/openrouter/start", json={"open": False})
            u = (await r.json())["url"]
            assert u.startswith("https://openrouter.ai/auth?") and "code_challenge_method=S256" in u and "oauth%2Fopenrouter%2Fcallback" in u
            r = await cl.get("/oauth/openrouter/callback", params={"s": "bogus", "code": "x"})  # no token cookie needed, but state checked
            assert r.status == 400
            r = await cl.delete(f"/api/attachments/{metas[0]['id']}")
            assert (await r.json())["ok"]
        await core.shutdown()
    run(go())


def test_openrouter_signin_callback_without_query(store, monkeypatch):
    """OpenRouter replaces the callback's query string with ?code=..., so the state must survive in the path."""
    import urllib.parse

    import aiohttp
    from aiohttp.test_utils import TestClient, TestServer

    from dvsynq.server import App, build_app
    seen = {}

    class FakeResp:
        status = 200

        async def json(self, content_type=None):
            return {"key": "sk-or-v1-test-from-oauth"}

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

    class FakeSession:
        def __init__(self, *a, **k):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        def post(self, url, json=None, proxy=None, ssl=None, allow_redirects=True):
            assert allow_redirects is False and ssl is None and proxy == "http://127.0.0.1:9040"
            seen["url"], seen["body"] = url, json
            return FakeResp()

    async def go():
        core = App(store)
        async with TestClient(TestServer(build_app(core))) as cl:
            await cl.get(f"/?t={core.token}")
            r = await cl.post("/api/ai/oauth/openrouter/start", json={"open": False})
            cb = urllib.parse.parse_qs(urllib.parse.urlparse((await r.json())["url"]).query)["callback_url"][0]
            assert "?" not in cb and "/oauth/openrouter/callback/" in cb        # state in the path
            path = urllib.parse.urlparse(cb).path
            store.update_settings({"ai": {"proxy": "http://127.0.0.1:9040"}})
            monkeypatch.setattr(aiohttp, "ClientSession", FakeSession)
            r = await cl.get(path, params={"code": "abc"})                     # exactly what OpenRouter sends back
            assert r.status == 200 and "Signed in" in await r.text()
            assert seen["body"]["code"] == "abc" and seen["body"]["code_verifier"]
            assert store.secrets.get("ai_key:openrouter") == "sk-or-v1-test-from-oauth"
            # older sign-in links (state lost in the query): the single pending sign-in is used
            r = await cl.post("/api/ai/oauth/openrouter/start", json={"open": False})
            r = await cl.get("/oauth/openrouter/callback", params={"code": "def"})
            assert r.status == 200 and seen["body"]["code"] == "def"
            r = await cl.get("/oauth/openrouter/callback", params={"code": "ghi"})   # nothing pending any more
            assert r.status == 400
        await core.shutdown()
    run(go())
