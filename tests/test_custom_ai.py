"""Custom AI APIs and locally running AI, against a real HTTP model server started in the test (no mocks of DVSynq)."""
import asyncio
import socket

import pytest
from aiohttp import web

from dvsynq.config import Store, clean_custom_api


def _port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close()
    return p


class FakeModelServer:
    """OpenAI-compatible (/v1/models, /v1/chat/completions) and Anthropic (/v1/messages) model server, like Ollama or a
    company gateway. Records every request's headers."""

    def __init__(self, need_header=None):
        self.seen: list[dict] = []
        self.need_header = need_header           # (name, value) the server insists on, else 401

    def _auth(self, req):
        self.seen.append({"path": req.path, "headers": dict(req.headers)})
        if self.need_header and req.headers.get(self.need_header[0]) != self.need_header[1]:
            raise web.HTTPUnauthorized(text='{"error":"bad key"}')

    async def models(self, req):
        self._auth(req)
        return web.json_response({"data": [{"id": "llama3.2:3b"}, {"id": "qwen2.5-coder:7b"}]})

    async def chat(self, req):
        self._auth(req)
        b = await req.json()
        return web.json_response({"choices": [{"message": {"role": "assistant", "content": f"DVSynq OK from {b['model']}"},
                                               "finish_reason": "stop"}], "usage": {"prompt_tokens": 5, "completion_tokens": 3}})

    async def messages(self, req):
        self._auth(req)
        b = await req.json()
        return web.json_response({"content": [{"type": "text", "text": f"DVSynq OK via messages {b['model']}"}],
                                  "stop_reason": "end_turn", "usage": {}})

    async def start(self):
        app = web.Application()
        app.router.add_get("/v1/models", self.models)
        app.router.add_post("/v1/chat/completions", self.chat)
        app.router.add_post("/v1/messages", self.messages)
        self.runner = web.AppRunner(app)
        await self.runner.setup()
        self.port = _port()
        await web.TCPSite(self.runner, "127.0.0.1", self.port).start()
        return self

    async def stop(self):
        await self.runner.cleanup()


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path / "data")


def test_clean_custom_api_validates_and_marks_local():
    c = clean_custom_api({"name": "My Ollama", "base_url": "http://127.0.0.1:11434/v1/", "auth": "none"})
    assert c["id"] == "my-ollama" and c["base_url"] == "http://127.0.0.1:11434/v1" and c["local"] and c["protocol"] == "openai"
    assert not clean_custom_api({"name": "GW", "base_url": "https://ai.example.com/v1"})["local"]
    for bad in ({"name": "", "base_url": "http://x/v1"}, {"name": "x", "base_url": "ftp://x"}, {"name": "x", "base_url": "javascript:alert(1)"}):
        with pytest.raises(ValueError):
            clean_custom_api(bad)
    c = clean_custom_api({"name": "x", "base_url": "http://h/v1", "headers": {"X-Tenant": "ops", "Bad Header": "v", "X-Inj": "a\r\nb"}})
    assert c["headers"] == {"X-Tenant": "ops"}


def test_settings_custom_provider_lifecycle(store):
    api = store.save_custom_api({"name": "Company gateway", "base_url": "https://gw.example.com/v1", "auth": "header",
                                 "header_name": "X-Gateway-Key", "headers": {"X-Tenant": "secret-tenant"}}, "k-123")
    pid = "custom:" + api["id"]
    store.update_settings({"ai": {"provider": pid}})
    pub = store.public_settings()["ai"]
    assert pub["provider"] == pid and pid in pub["providers"] and pub["profiles"][pid]["custom"]["name"] == "Company gateway"
    assert pub["custom_apis"][0]["headers"] == {"X-Tenant": "••••"}                 # header values never go to the window
    assert store.ai_api_key(pid) == "k-123" and store.ai_base_url() == "https://gw.example.com/v1"
    again = store.save_custom_api({**pub["custom_apis"][0], "name": "Company gateway EU"})   # masked header keeps its value
    assert again["headers"] == {"X-Tenant": "secret-tenant"} and again["name"] == "Company gateway EU"
    second = store.save_custom_api({"name": "Company gateway", "base_url": "https://gw2.example.com/v1"})
    assert second["id"] != api["id"]                                                  # same name never overwrites
    with pytest.raises(ValueError):
        store.update_settings({"ai": {"provider": "custom:nope"}})
    store.delete_custom_api(api["id"])
    assert store.settings["ai"]["provider"] == "openrouter" and store.ai_api_key(pid) is None


def test_discover_and_chat_with_local_server(store):
    from dvsynq.server import App, discover_local_ai

    async def go():
        srv = await FakeModelServer().start()
        try:
            found = await discover_local_ai("127.0.0.1", [srv.port, _port()])
            assert len(found) == 1 and found[0]["base_url"] == f"http://127.0.0.1:{srv.port}/v1"
            assert found[0]["models"] == ["llama3.2:3b", "qwen2.5-coder:7b"] and not found[0]["needs_key"]
            with pytest.raises(ValueError):
                await discover_local_ai("10.0.0.0/8")
            api = store.save_custom_api({"name": "Ollama (this PC)", "base_url": found[0]["base_url"], "auth": "none",
                                         "model": "qwen2.5-coder:7b"})
            store.update_settings({"ai": {"provider": "custom:" + api["id"], "proxy": "http://127.0.0.1:9"}})
            core = App(store)
            from dvsynq.ai.agent import Agent
            core.agent = Agent(core)
            c = core.agent.client()
            assert c.proxy is None                        # a local server is reached directly, never via the proxy
            r = await c.chat([{"role": "user", "content": "hi"}])
            assert r["content"] == "DVSynq OK from qwen2.5-coder:7b"
            assert "Authorization" not in srv.seen[-1]["headers"]
            assert [m["id"] for m in await c.list_models()] == ["llama3.2:3b", "qwen2.5-coder:7b"]
        finally:
            await srv.stop()
    asyncio.run(go())


def test_gateway_auth_styles_and_anthropic_protocol(store):
    from dvsynq.ai.llm import LLMError
    from dvsynq.server import App

    async def go():
        srv = await FakeModelServer(need_header=("X-Gateway-Key", "gw-secret")).start()
        try:
            core = App(store)
            from dvsynq.ai.agent import Agent
            core.agent = Agent(core)
            api = store.save_custom_api({"name": "Gateway", "base_url": f"http://127.0.0.1:{srv.port}/v1", "local": False,
                                         "auth": "header", "header_name": "X-Gateway-Key", "headers": {"X-Tenant": "ops"},
                                         "model": "gpt-gw"}, "gw-secret")
            pid = "custom:" + api["id"]
            r = await core.agent.client({"provider": pid}).chat([{"role": "user", "content": "hi"}])
            assert r["content"] == "DVSynq OK from gpt-gw" and srv.seen[-1]["headers"]["X-Tenant"] == "ops"
            bad = core.agent.client({"provider": pid, "api_key": "wrong"})
            with pytest.raises(LLMError, match=r"Gateway HTTP 401"):
                await bad.chat([{"role": "user", "content": "hi"}])
            srv.need_header = ("x-api-key", "ant-key")
            store.save_custom_api({**api, "protocol": "anthropic", "auth": "x-api-key", "model": "claude-gw"}, "ant-key")
            r = await core.agent.client({"provider": pid}).chat([{"role": "user", "content": "hi"}])
            assert r["content"] == "DVSynq OK via messages claude-gw" and srv.seen[-1]["path"] == "/v1/messages"
            srv.need_header = ("Authorization", "Bearer t0k")         # an unsaved draft from the window (Test before Save)
            draft = {"provider": "custom:draft", "api_key": "t0k", "custom": {"name": "Draft", "base_url": f"http://127.0.0.1:{srv.port}/v1", "auth": "bearer"},
                     "model": "m1"}
            r = await core.agent.client(draft).chat([{"role": "user", "content": "hi"}])
            assert r["content"] == "DVSynq OK from m1"
        finally:
            await srv.stop()
    asyncio.run(go())


def test_http_routes(store):
    from aiohttp.test_utils import TestClient, TestServer

    from dvsynq.server import App, build_app

    async def go():
        srv = await FakeModelServer().start()
        core = App(store)
        try:
            async with TestClient(TestServer(build_app(core))) as cl:
                await cl.get(f"/?t={core.token}")
                d = await (await cl.post("/api/ai/discover", json={"host": "127.0.0.1", "ports": [srv.port]})).json()
                assert d["found"][0]["kind"] and d["found"][0]["models"]
                bad = await cl.post("/api/ai/custom", json={"action": "save", "api": {"name": "x", "base_url": "nope"}})
                assert bad.status == 400 and "http" in (await bad.json())["error"]
                r = await (await cl.post("/api/ai/custom", json={"action": "save", "use": True, "api": {
                    "name": "LM Studio (this PC)", "base_url": f"http://127.0.0.1:{srv.port}/v1", "auth": "none", "model": "llama3.2:3b"}})).json()
                assert r["ai"]["provider"] == r["id"] and r["ai"]["profiles"][r["id"]]["custom"]["local"]
                t = await (await cl.post("/api/ai/test", json={"provider": r["id"]})).json()
                assert t["ok"], t
                m = await (await cl.post("/api/ai/models", json={"provider": r["id"]})).json()
                assert [x["id"] for x in m["models"]] == ["llama3.2:3b", "qwen2.5-coder:7b"]
                gone = await (await cl.post("/api/ai/custom", json={"action": "delete", "id": r["id"].split(":", 1)[1]})).json()
                assert r["id"] not in gone["ai"]["providers"]
        finally:
            await srv.stop()
    asyncio.run(go())


def test_cli_provider_uses_local_ai_for_one_run(tmp_path):
    """`dvsynq ask --provider "<custom name>"` answers through that server and leaves the saved provider unchanged."""
    import os
    import subprocess
    import sys
    import threading

    from dvsynq.config import CONFIG_NAME

    loop = asyncio.new_event_loop()
    srv = FakeModelServer()
    loop.run_until_complete(srv.start())
    t = threading.Thread(target=loop.run_forever, daemon=True)
    t.start()
    try:
        data = tmp_path / "data"
        st = Store(data)
        st.save_custom_api({"name": "Ollama this PC", "base_url": f"http://127.0.0.1:{srv.port}/v1", "auth": "none", "model": "llama3.2:3b"})
        env = dict(os.environ, DVSYNQ_HOME=str(data), PYTHONIOENCODING="utf-8")
        r = subprocess.run([sys.executable, "-m", "dvsynq", "ask", "say hi", "--provider", "ollama this pc", "--mode", "readonly"],
                           capture_output=True, text=True, timeout=120, env=env, stdin=subprocess.DEVNULL)
        assert "DVSynq OK from llama3.2:3b" in r.stdout, r.stdout[-800:] + r.stderr[-800:]
        assert "provider: openrouter" in (data / CONFIG_NAME).read_text(encoding="utf-8")
        bad = subprocess.run([sys.executable, "-m", "dvsynq", "ask", "x", "--provider", "nope"], capture_output=True, text=True,
                             timeout=60, env=env, stdin=subprocess.DEVNULL)
        assert bad.returncode != 0 and "Ollama this PC" in bad.stderr
    finally:
        loop.call_soon_threadsafe(loop.stop)
