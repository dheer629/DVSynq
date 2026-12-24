"""Retired / auto models: pick a live tool-capable model from the catalogue, switch, retry, tell the user."""
import asyncio
import json
import sys
from pathlib import Path

from aiohttp import web

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_all import make_core, run  # noqa: E402
from dvsynq.ai.llm import model_gone, pick_model  # noqa: E402
from dvsynq.config import Store  # noqa: E402

CATALOGUE = [
    {"id": "google/gemini-2.5-flash", "tools": True, "created": 1740000000, "price": 0.1, "vision": True},
    {"id": "google/gemini-3.5-flash", "tools": True, "created": 1790000000, "price": 0.2, "vision": True},
    {"id": "google/gemini-3.5-flash-preview", "tools": True, "created": 1795000000, "price": 0.2},
    {"id": "google/gemini-3.5-flash-lite", "tools": True, "created": 1791000000, "price": 0.05},
    {"id": "openai/gpt-6-mini", "tools": True, "created": 1792000000, "price": 0.3},
    {"id": "some/no-tools-model", "tools": False, "created": 1799000000, "price": 0.0},
    {"id": "meta-llama/llama-5-70b:free", "tools": True, "created": 1799000000, "price": 0.0},
    {"id": "google/gemini-3.8-flash:batch", "tools": True, "created": 1799900000, "price": 0.05},   # batch-only (real case)
    {"id": "google/gemini-3.6-flash", "tools": True, "created": 1793000000, "price": 0.2},          # listed but broken
]


def test_pick_model_prefers_same_family_stable_newest():
    assert pick_model(CATALOGUE, "google/gemini-2.5-flash") == "google/gemini-3.6-flash"      # never the :batch variant
    assert pick_model(CATALOGUE, "auto") == "google/gemini-3.6-flash"
    assert ":" not in pick_model(CATALOGUE, "auto")
    assert pick_model(CATALOGUE, "openai/gpt-5-mini") == "openai/gpt-6-mini"
    assert pick_model([m for m in CATALOGUE if not m["id"].startswith("google")], "auto") == "openai/gpt-6-mini"
    assert pick_model([{"id": "x", "tools": False}], "auto") == ""


def test_model_gone_detection():
    assert model_gone('openrouter HTTP 404: {"error":{"message":"google/gemini-2.5-flash is no longer available on OpenRouter: '
                      'no provider serves this model anymore."}}')
    assert model_gone("The model `gpt-4-0314` does not exist or you do not have access to it.")
    assert not model_gone("No endpoints found that support image input")       # media fallback, not retirement
    assert not model_gone("HTTP 429 rate limited")


def test_agent_switches_from_retired_model_and_retries(tmp_path):
    store = Store(tmp_path / "d")

    async def go():
        seen = []

        async def chat(req):
            body = await req.json()
            seen.append(body["model"])
            if body["model"] in ("google/gemini-3.6-flash", "google/gemini-3.8-flash:batch"):
                return web.json_response({"error": {"message": f"{body['model']} cannot be used with the chat/completions endpoint",
                                                    "code": 404}}, status=404)
            if body["model"] == "google/gemini-2.5-flash":
                return web.json_response({"error": {"message": "google/gemini-2.5-flash is no longer available on OpenRouter: "
                                                    "no provider serves this model anymore.", "code": 404}}, status=404)
            return web.json_response({"choices": [{"message": {"role": "assistant", "content": f"answered by {body['model']}"},
                                                   "finish_reason": "stop"}]})

        async def models(req):
            return web.json_response({"data": [{"id": m["id"], "created": m["created"], "pricing": {"prompt": str(m["price"]), "completion": "0"},
                                                "supported_parameters": ["tools"] if m["tools"] else ["temperature"]} for m in CATALOGUE]})
        app = web.Application()
        app.router.add_post("/v1/chat/completions", chat)
        app.router.add_get("/v1/models", models)
        r = web.AppRunner(app)
        await r.setup()
        site = web.TCPSite(r, "127.0.0.1", 0)
        await site.start()
        url = f"http://127.0.0.1:{site._server.sockets[0].getsockname()[1]}/v1"
        store.update_settings({"ai": {"provider": "openrouter", "base_url": url, "model": "google/gemini-2.5-flash", "stream": False}})
        core, ev = await make_core(store)
        core.agent.ask("hello", {}, [])
        await asyncio.wait_for(core.agent.task, 30)
        # retired -> probe newest candidate (broken) -> probe next (works) -> retry the real request on it
        assert seen == ["google/gemini-2.5-flash", "google/gemini-3.6-flash", "google/gemini-3.5-flash", "google/gemini-3.5-flash"], seen
        assert store.settings["ai"]["model"] == "google/gemini-3.5-flash"                 # saved
        assert any(e.get("t") == "toast" and "no longer available" in e.get("msg", "") for e in ev)
        done = [e for e in ev if e.get("ev") == "done"]
        assert done and "answered by google/gemini-3.5-flash" in json.dumps(ev)
        # auto default resolves on first use
        store.update_settings({"ai": {"model": "auto"}})
        core.agent.ask("again", {}, [])
        await asyncio.wait_for(core.agent.task, 30)
        assert store.settings["ai"]["model"] == "google/gemini-3.5-flash" and seen[-1] == "google/gemini-3.5-flash"
        await core.shutdown()
        await r.cleanup()
    run(go())


def test_service_restart_forms_are_dangerous():
    """Found by the live-model E2E: 'service ssh restart' was only 'normal' while 'systemctl restart ssh' was dangerous."""
    from dvsynq.ai.policy import classify, impact
    for c in ("sudo service ssh restart", "service nginx stop", "sudo /etc/init.d/ssh restart", "sudo systemctl restart ssh"):
        assert classify(c) == "dangerous", c
    assert any("SSH daemon" in x for x in impact("sudo service ssh restart"))
    assert classify("service ssh status") != "dangerous" and classify("systemctl status ssh") == "safe"
