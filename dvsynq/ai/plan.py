"""Responses adapter for authorized ChatGPT plan sessions."""
import json
from .llm import LLMError


def payload(model, messages, tools):
    items, instructions = [], []
    for m in messages:
        role, content = m["role"], m.get("content")
        if role == "system":
            instructions.append(content)
        elif role == "tool":
            items.append(dict(type="function_call_output", call_id=m["tool_call_id"], output=content))
        else:
            if isinstance(content, list):
                parts = []
                for part in content:
                    if part["type"] == "text":
                        parts.append(dict(type="input_text", text=part["text"]))
                    elif part["type"] == "image_url":
                        parts.append(dict(type="input_image", image_url=part["image_url"]["url"]))
                    elif part["type"] == "file":
                        parts.append(dict(type="input_file", **part["file"]))
                content = parts
            if content:
                items.append(dict(role=role, content=content))
            for call in m.get("tool_calls", []):
                items.append(dict(type="function_call", call_id=call["id"], namespace="dvsynq", **call["function"]))
    body = dict(model=model, store=False, stream=True, input=items)
    if instructions:
        body["instructions"] = "\n".join(instructions)
    if tools:
        body["tools"] = [dict(type="namespace", name="dvsynq", description="DVSynq terminal tools",
                              tools=[dict(type="function", strict=False, **spec) for spec in tools])]
    return body


async def consume(lines, delta, stop):
    async for line in lines:
        if stop and stop():
            raise LLMError("Stopped.")
        if not line.startswith(b"data:"):
            continue
        data = line[5:].strip()
        if data == b"[DONE]":
            break
        event = json.loads(data)
        kind = event.get("type")
        if kind == "response.output_text.delta" and delta:
            result = delta("text", event["delta"])
            if hasattr(result, "__await__"):
                await result
        elif kind in ("response.failed", "response.incomplete", "error"):
            error = event.get("response", {}).get("error") or event.get("error") or event
            raise LLMError("ChatGPT: " + str(error.get("code") or kind) + ". Check plan limits and model access.")
        elif kind == "response.completed":
            response = event["response"]
            text, calls = [], []
            for item in response["output"]:
                if item["type"] == "message":
                    text.extend(p.get("text") or p.get("refusal", "") for p in item["content"])
                elif item["type"] == "function_call":
                    if item.get("namespace", "dvsynq") != "dvsynq":
                        raise LLMError("Unexpected tool namespace.")
                    calls.append(dict(id=item["call_id"], name=item["name"], arguments=json.loads(item["arguments"])))
            return dict(content="".join(text), tool_calls=calls, usage=response.get("usage", {}), finish_reason="stop")
    raise LLMError("ChatGPT stream ended before completion. No tools were dispatched.")


async def chat(client, messages, tools, delta, stop):
    async with client._session() as session:
        async with session.post(client.base_url + "/responses", json=payload(client.model, messages, tools),
                                headers=client._oa_headers(), allow_redirects=False,
                                proxy=client.proxy, ssl=client.ssl) as r:
            if r.status != 200:
                raise LLMError(f"ChatGPT HTTP {r.status}. Check plan access, session and selected model.")
            return await consume(r.content, delta, stop)
