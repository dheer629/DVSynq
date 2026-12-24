"""Offline acceptance checks. No external service or account is required."""
import asyncio
import ssl
from pathlib import Path

import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer

from dvsynq.ai import browser_auth
from dvsynq.ai.llm import LLMError
from dvsynq.config import PROVIDERS, Store


def test_login_via_saved_proxy(tmp_path):
    async def exercise():
        seen = []

        async def proxy(request):
            seen.append((request.raw_path, request.method))
            if request.raw_path.endswith("/redirect"):
                raise web.HTTPFound("/unexpected")
            return web.json_response({"ok": True})

        app = web.Application()
        app.router.add_route("*", "/{path:.*}", proxy)
        store = Store(tmp_path)
        async with TestServer(app) as server:
            store.update_settings({"ai": {"proxy": str(server.make_url("/"))}})
            url = "http://identity.invalid"
            assert await browser_auth.request(store, url + "/token", {"code": "test"}) == {"ok": True}
            with pytest.raises(LLMError, match="302"):
                await browser_auth.request(store, url + "/redirect")
            assert seen == [(url + "/token", "POST"), (url + "/redirect", "GET")]
            store.settings["ai"]["ca_file"] = str(tmp_path / "missing.pem")
            with pytest.raises(LLMError, match="CA certificate"):
                browser_auth.auth_network(store)
            roots = ssl.create_default_context().get_ca_certs(binary_form=True)
            assert roots
            pem = tmp_path / "root.pem"
            pem.write_text(ssl.DER_cert_to_PEM_cert(roots[0]), encoding="ascii")
            store.settings["ai"]["ca_file"] = str(pem)
            ctx = browser_auth.auth_network(store)["ssl"]
            assert ctx.check_hostname and ctx.verify_mode == ssl.CERT_REQUIRED
            assert roots[0] in ctx.get_ca_certs(binary_form=True)
    asyncio.run(exercise())


def test_embedded_help_tracks_approval_and_provider_rules():
    kb = Path(__file__).resolve().parents[1] / "dvsynq" / "kb"
    agent = (kb / "04_ai_agent.md").read_text(encoding="utf-8").lower()
    guide = (kb / "01_user_guide.md").read_text(encoding="utf-8")
    for article in kb.glob("*.md"):
        text = article.read_text(encoding="utf-8").lower()
        assert "only for dangerous operations" not in text
        assert "nothing is uploaded anywhere" not in text
    assert all(name in agent.replace(" ", "") for name in PROVIDERS)
    assert "require approval in every mode" in agent and "only dangerous operations ask" not in agent
    assert all(key in guide for key in ("Ctrl+H", "Ctrl+Shift+H", "Ctrl+N", "Ctrl+T", "Ctrl+W", "Ctrl+0"))


def test_provider_probe_dry_run_and_inference(tmp_path):
    from tools.provider_probe import check, permitted
    assert not permitted("openai", "https://example.invalid/v1")
    assert not permitted("custom", "http://example.invalid/v1")
    assert not permitted("custom", "https://name:password@example.invalid/v1")
    assert permitted("azure", "https://test.openai.azure.com/openai/v1")

    async def exercise():
        seen = []

        async def chat(request):
            body = await request.json()
            seen.append(body)
            return web.json_response({"choices": [{"message": {"role": "assistant", "content": "DVSynq OK"}}]})

        app = web.Application()
        app.router.add_post("/v1/chat/completions", chat)
        store = Store(tmp_path)
        async with TestServer(app) as server:
            store.update_settings({"ai": {"provider": "custom", "model": "lab",
                                          "base_url": str(server.make_url("/v1"))}})
            assert await check(store, "custom", False) == "configured-only"
            assert not seen
            assert await check(store, "custom", True) == "passed"
            assert len(seen) == 1 and "tools" not in seen[0]
            assert seen[0]["messages"] == [{"role": "user", "content": "Reply with exactly: DVSynq OK"}]
    asyncio.run(exercise())


def test_ssh_lab_releases_listener_after_every_run():
    from dvsynq.testing import TestSSHServer
    for _ in range(3):
        server = TestSSHServer()
        server.close()
        assert not server._listener.is_alive()
