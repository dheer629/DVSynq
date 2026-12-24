"""OpenRouter HTTP 402 'can only afford N tokens': DVSynq sends a sane answer budget and retries within the credit."""
import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from aiohttp import web  # noqa: E402
from aiohttp.test_utils import TestServer  # noqa: E402

from dvsynq.ai.llm import LLMClient as LLM  # noqa: E402


def test_402_retries_with_affordable_max_tokens():
    seen = []

    async def chat(req):
        body = await req.json()
        seen.append(body.get("max_tokens"))
        if len(seen) == 1:
            return web.json_response({"error": {"message": "This request requires more credits, or fewer max_tokens. "
                                                "You requested up to 8192 tokens, but can only afford 3000.", "code": 402}}, status=402)
        return web.json_response({"choices": [{"message": {"role": "assistant", "content": "ok"}, "finish_reason": "stop"}]})

    async def go():
        app = web.Application()
        app.router.add_post("/api/v1/chat/completions", chat)
        async with TestServer(app) as srv:
            llm = LLM(provider="openrouter", base_url=f"http://127.0.0.1:{srv.port}/api/v1", api_key="k", model="m")
            res = await llm.chat([{"role": "user", "content": "hi"}])
            assert res.get("content") == "ok" or "ok" in json.dumps(res)
    asyncio.run(go())
    assert seen[0] == 8192                    # never "unlimited" (OpenRouter would reserve the model maximum)
    assert seen[1] <= 2800                    # retried inside the remaining credit
