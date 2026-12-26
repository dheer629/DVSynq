"""AI features on or off (1.1.44)."""
import argparse
import asyncio
import json

import pytest
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

from dvsynq import backup, cli
from dvsynq.ai.llm import LLMError
from dvsynq.config import Store
from dvsynq.server import App, build_app


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path / "data")


def off(st):
    return st.update_settings({"ai": {"enabled": False}})


def test_on_by_default_and_for_older_settings(tmp_path):
    root = tmp_path / "old"
    root.mkdir()
    (root / "settings.json").write_text(json.dumps({"ai": {"provider": "openai", "model": "gpt-x"}}))
    st = Store(root)
    assert st.ai_on() and st.public_settings()["ai"]["enabled"] is True


def test_the_switch_keeps_every_other_setting_and_survives_a_restart(store):
    store.update_settings({"ai": {"provider": "openai", "model": "gpt-x", "api_key": "k-123", "mode": "readonly"}, "font_size": 17})
    before = store.public_settings()
    after = off(store)
    before["ai"]["enabled"] = False
    assert after == before
    again = Store(store.root)
    assert not again.ai_on() and again.ai_api_key("openai") == "k-123"
    again.update_settings({"font_size": 18})
    assert not again.ai_on()


@pytest.mark.parametrize("bad", ["false", 0, None])
def test_only_on_or_off(store, bad):
    with pytest.raises(ValueError):
        store.update_settings({"ai": {"enabled": bad}})
    assert store.ai_on()


def test_off_stops_the_task_and_refuses_every_ai_request(store):
    calls = []

    async def t():
        async def slow(req):
            calls.append(await req.json())
            await asyncio.sleep(30)
        fake = web.Application()
        fake.router.add_route("*", "/{x:.*}", slow)
        async with TestServer(fake) as srv:
            store.update_settings({"ai": {"provider": "custom", "base_url": str(srv.make_url("/v1")), "model": "m", "stream": False}})
            core = App(store)
            async with TestClient(TestServer(build_app(core)), headers={"X-DT-Token": core.token}) as c:
                core.agent.ask("hello")
                core.agent.enqueue("later")
                for _ in range(100):
                    if calls:
                        break
                    await asyncio.sleep(0.05)
                assert calls and core.agent.busy
                r = await c.post("/api/settings", json={"ai": {"enabled": False}})
                assert r.status == 200 and not core.agent.busy and not core.agent.queue
                n = len(calls)
                routes = {(m.method, m.resource.canonical) for m in c.server.app.router.routes()}
                ai = [(m, p) for m, p in routes if p.startswith(("/api/ai/", "/api/agent/", "/api/attachments", "/oauth/", "/auth/")) and m != "HEAD"]
                assert len(ai) > 15
                for m, p in ai:
                    r = await c.request(m, p.replace("{id}", "x").replace("{state}", "x").replace("{provider}", "openai"), json={})
                    assert r.status == 403 and (await r.json())["ai_off"], (m, p, r.status)
                ws = await c.ws_connect("/ws")
                for msg in ({"t": "agent_ask", "text": "hi"}, {"t": "agent_ask", "mode": "queue", "text": "hi"}, {"t": "agent_regenerate", "uid": ""}, {"t": "agent_queue", "action": "resume"}):
                    await ws.send_json(msg)
                await asyncio.sleep(0.3)
                assert not core.agent.busy and not core.agent.queue
                with pytest.raises(LLMError):
                    core.agent.client()
                # what is not AI still answers
                for p in ("/api/state", "/api/kb/stats", "/api/documents", "/api/history", "/api/tunnels", "/api/logs", "/api/pulse"):
                    assert (await c.get(p)).status == 200, p
                r = await (await c.post("/api/insight/diagnosis", json={"action": "preview", "text": "ERROR disk full"})).json()
                assert r["review"]
                r = await c.post("/api/insight/diagnosis", json={"action": "analyze", "review": r["review"], "approved": True})
                assert r.status == 400 and "turned off" in (await r.json())["error"]
                assert len(calls) == n
                await c.post("/api/settings", json={"ai": {"enabled": True}})
                assert (await c.get("/api/agent/conversations")).status == 200
                await ws.close()
    asyncio.run(t())


def test_a_restored_backup_never_turns_ai_on(tmp_path, store):
    other = Store(tmp_path / "other")
    doc = backup.build(other) if hasattr(backup, "build") else backup.export(other)
    off(store)
    backup.apply(store, doc, "merge", "")
    assert not store.ai_on()
    off(other)
    doc = backup.build(other) if hasattr(backup, "build") else backup.export(other)
    store.update_settings({"ai": {"enabled": True}})
    backup.apply(store, doc, "merge", "")
    assert not store.ai_on()


@pytest.mark.parametrize("run", [cli._brain, cli.cmd_login])
def test_the_console_says_that_ai_is_off(store, run):
    off(store)
    with pytest.raises(SystemExit, match="turned off"):
        run(argparse.Namespace(data_dir=str(store.root), provider=None, session=None, attach=None, yes=False, mode=None, name="", logout=False))
