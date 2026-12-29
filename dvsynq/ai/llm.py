"""Provider-agnostic chat client with tool calling.

OpenAI-compatible: OpenRouter, OpenAI, Groq, DeepSeek, Mistral, Gemini (openai endpoint),
Ollama, LM Studio, any custom /v1 endpoint.  Native: Anthropic Messages API.
Internal message format = OpenAI chat format.
"""
from __future__ import annotations

import json
import re
import ssl
from typing import Any, Awaitable, Callable

import aiohttp

DeltaCb = Callable[[str, str], Awaitable[None] | None]  # (kind: "text"|"reasoning", chunk)


class LLMError(Exception):
    pass


class _Retry(Exception):
    def __init__(self, msg: str, wait: float = 0):
        super().__init__(msg)
        self.wait = wait


def _anthropic_parts(content):
    if not isinstance(content, list):
        return content
    out = []
    for p in content:
        t = p.get("type")
        if t == "text":
            out.append({"type": "text", "text": p["text"]})
        elif t == "image_url":
            url = p["image_url"]["url"]
            mime, _, data = url.partition(";base64,")
            out.append({"type": "image", "source": {"type": "base64", "media_type": mime.replace("data:", ""), "data": data}})
        elif t == "file":
            url = p["file"]["file_data"]
            out.append({"type": "document", "source": {"type": "base64", "media_type": "application/pdf",
                                                       "data": url.partition(";base64,")[2]}})
    return out


class LLMClient:
    def __init__(self, provider: str, base_url: str, api_key: str | None, model: str, temperature: float = 0.2,
                 proxy: str = "", ca_file: str = "", timeout: float = 300, max_tokens: int = 0, browser=None,
                 protocol: str = "", auth: str = "", header_name: str = "", extra_headers: dict | None = None,
                 verify_tls: bool = True, label: str = "", token_fn=None):
        self.browser = browser
        self.token_fn = token_fn          # async () -> token, for browser sign-in (SSO) or a token command
        # Custom APIs: wire protocol (openai | anthropic), how the key is sent, extra headers, TLS checking.
        self.protocol = "anthropic" if provider == "anthropic" or protocol == "anthropic" else "openai"
        self.auth = auth or ("api-key" if provider == "azure" else "x-api-key" if self.protocol == "anthropic" else "bearer")
        self.header_name = header_name
        self.extra_headers = dict(extra_headers or {})
        self.label = label or provider
        self.project = ""
        self.provider = provider
        self.base_url = base_url.rstrip("/")
        self.api_key = (api_key or "").strip() or None
        self.model = model
        self.temperature = temperature
        self.proxy = proxy or None
        self.timeout = timeout
        self.max_tokens = int(max_tokens or 0)
        self.ssl: Any = None
        if ca_file:
            ctx = ssl.create_default_context()
            ctx.load_verify_locations(ca_file)
            self.ssl = ctx
        elif not verify_tls:
            self.ssl = False          # the user chose it for a self-signed company or lab endpoint

    async def _authorize(self):
        if self.token_fn:
            self.api_key = await self.token_fn()
            return
        if self.browser:
            from .browser_auth import access, endpoint_ok
            if not endpoint_ok(self.provider, self.base_url):
                raise LLMError("Browser credentials require an official endpoint.")
            store, account = self.browser
            self.api_key, self.project = await access(store, self.provider, account)

    def _session(self) -> aiohttp.ClientSession:
        return aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=self.timeout), trust_env=True)

    async def chat(self, messages: list[dict], tools: list[dict] | None = None, max_tokens: int | None = None,
                   on_delta: DeltaCb | None = None, stop: Callable[[], bool] | None = None) -> dict:
        await self._authorize()
        if self.browser and self.provider == "openai":
            from .plan import chat
            return await chat(self, messages, tools, on_delta, stop)
        if not self.base_url:
            raise LLMError("No base URL configured for the AI provider (Settings → AI).")
        # an explicit answer budget: with none, OpenRouter reserves the model's maximum (e.g. 65,536 tokens) and refuses
        # the request with HTTP 402 on accounts that have only a little credit left
        mt = max_tokens or self.max_tokens or (8192 if self.protocol == "anthropic" or self.provider == "openrouter" else 0)
        for attempt in range(3):
            try:
                if self.protocol == "anthropic":
                    return await self._anthropic(messages, tools, mt or 8192)
                if on_delta is not None:
                    return await self._openai_stream(messages, tools, mt, on_delta, stop or (lambda: False))
                return await self._openai(messages, tools, mt)
            except LLMError as e:
                m = re.search(r"can only afford (\d+)", str(e))
                if attempt == 2 or " 402" not in str(e) or not m or int(m.group(1)) < 300:
                    raise
                mt = max(256, min(int(m.group(1)) - 200, (mt or 8192) // 2))     # fit the remaining credit and retry
        raise LLMError("request failed")

    RETRY_STATUS = {408, 409, 425, 429, 500, 502, 503, 504, 520, 522, 524, 529}

    async def _post(self, url: str, headers: dict, body: dict) -> dict:
        import asyncio as _a
        last = None
        for attempt in range(4):
            try:
                async with self._session() as s:
                    async with s.post(url, headers=headers, json=body, allow_redirects=False, proxy=self.proxy, ssl=self.ssl) as r:
                        txt = await r.text()
                        if r.status in self.RETRY_STATUS and attempt < 3:
                            last = LLMError(f"{self.provider} HTTP {r.status}: {txt[:300]}")
                            await _a.sleep(float(r.headers.get("Retry-After", 0) or 0) or 1.5 * 2 ** attempt)
                            continue
                        return self._check(r.status, txt)
            except (aiohttp.ClientConnectionError, _a.TimeoutError) as e:
                last = LLMError(f"{self.label} network error: {e}" + (
                    f" - is the model server running at {self.base_url}?" if re.match(r"https?://(127\.0\.0\.1|localhost|\[::1\])[:/]", self.base_url) else ""))
                if attempt < 3:
                    await _a.sleep(1.5 * 2 ** attempt)
                    continue
        raise last or LLMError("request failed")

    def _check(self, status: int, txt: str) -> dict:
        if status in (401, 403):
            hint = "sign in again" if self.browser else "check the API key"
            if status == 403:
                hint = "check project, model and endpoint permissions"
            raise LLMError(f"{self.label} HTTP {status}: {hint} for this provider.")
        if self.api_key and status >= 400:
            txt = txt.replace(self.api_key, "[redacted]")
        if status == 402:
            hint = ("Add credit at https://openrouter.ai/settings/credits or pick a :free model."
                    if self.provider == "openrouter" else "Check this provider's billing settings.")
            raise LLMError(f"{self.label} HTTP 402: {'not enough credit: ' + why.group(1) if (why := re.search(r'"message"\s*:\s*"([^"]*afford[^"]*)"', txt)) else 'this account has no credit left'}. {hint}")
        if status >= 400:
            raise LLMError(f"{self.label} HTTP {status}: {txt[:800]}")
        try:
            return json.loads(txt)
        except json.JSONDecodeError:
            raise LLMError(f"Invalid JSON from {self.label}. Check the API base URL.")

    # ------------------------------------------------------------------ OpenAI-compatible
    def _key_headers(self) -> dict:
        """How the key is sent: Authorization: Bearer, api-key (Azure, many gateways), x-api-key, a named header, none."""
        if not self.api_key or self.auth == "none":
            return {}
        if self.browser:
            return {"Authorization": f"Bearer {self.api_key}"}
        if self.auth == "api-key":
            return {"api-key": self.api_key}
        if self.auth == "x-api-key":
            return {"x-api-key": self.api_key}
        if self.auth == "header" and self.header_name:
            return {self.header_name: self.api_key}
        return {"Authorization": f"Bearer {self.api_key}"}

    def _oa_headers(self) -> dict:
        headers = {"Content-Type": "application/json", **self.extra_headers, **self._key_headers()}
        if self.browser and self.provider == "gemini":
            headers["x-goog-user-project"] = self.project
        if self.provider == "openrouter":
            headers["HTTP-Referer"] = "https://github.com/dheer629/DVSynq"
            headers["X-Title"] = "DVSynq"
        return headers

    def _oa_body(self, messages, tools, max_tokens) -> dict:
        body: dict[str, Any] = {"model": self.model, "messages": messages, "temperature": self.temperature}
        if self.provider in ("openai", "azure") and re.match(r"^(gpt-[5-9]|o[1-9])", self.model, re.I):
            body.pop("temperature")
        if max_tokens:
            body["max_completion_tokens" if self.provider in ("openai", "azure") else "max_tokens"] = max_tokens
        if tools:
            body["tools"] = [{"type": "function", "function": {"name": t["name"], "description": t["description"],
                                                               "parameters": t["parameters"]}} for t in tools]
            body["tool_choice"] = "auto"
            v = re.match(r"gpt-(\d+)(?:\.(\d+))?", self.model, re.I)
            if self.provider in ("openai", "azure") and v and (int(v.group(1)), int(v.group(2) or 0)) >= (5, 4):
                body["reasoning_effort"] = "none"        # from GPT-5.4 on, OpenAI accepts tools in Chat Completions only like this
        return body

    async def _openai_stream(self, messages, tools, max_tokens, on_delta, stop) -> dict:
        body = self._oa_body(messages, tools, max_tokens)
        body["stream"] = True
        if self.provider in ("openai", "openrouter"):
            body["stream_options"] = {"include_usage": True}
        import asyncio as _a
        for attempt in range(4):
            try:
                return await self._stream_once(body, on_delta, stop)
            except _Retry as e:
                if attempt == 3:
                    raise LLMError(str(e))
                await _a.sleep(e.wait or 1.5 * 2 ** attempt)
        raise LLMError("stream failed")

    async def _stream_once(self, body, on_delta, stop) -> dict:
        text, reasoning, calls, usage = [], [], {}, {}
        finish = ""
        async with self._session() as s:
            try:
                ctx = s.post(self.base_url + "/chat/completions", headers=self._oa_headers(), json=body, allow_redirects=False,
                             proxy=self.proxy, ssl=self.ssl)
                r = await ctx.__aenter__()
            except aiohttp.ClientConnectionError as e:
                raise _Retry(f"{self.provider} network error: {e}")
            try:
                if r.status in self.RETRY_STATUS:
                    raise _Retry(f"{self.provider} HTTP {r.status}: {(await r.text())[:300]}",
                                 float(r.headers.get("Retry-After", 0) or 0))
                if r.status >= 400:
                    self._check(r.status, await r.text())          # raises with a clear message (402 = credit)
                if "text/event-stream" not in r.headers.get("Content-Type", ""):
                    data = json.loads(await r.text())
                    return self._parse_oa(data)
                buf = b""
                async for chunk in r.content.iter_any():
                    if stop():
                        finish = "stopped"
                        break
                    buf += chunk
                    while b"\n" in buf:
                        line, buf = buf.split(b"\n", 1)
                        line = line.strip()
                        if not line.startswith(b"data:"):
                            continue
                        payload = line[5:].strip()
                        if payload == b"[DONE]":
                            continue
                        try:
                            ev = json.loads(payload)
                        except json.JSONDecodeError:
                            continue
                        if ev.get("error"):
                            raise LLMError(str(ev["error"])[:600])
                        if ev.get("usage"):
                            usage = ev["usage"]
                        for ch in ev.get("choices") or []:
                            d = ch.get("delta") or {}
                            finish = ch.get("finish_reason") or finish
                            rz = d.get("reasoning") or d.get("reasoning_content") or ""
                            if not rz and d.get("reasoning_details"):
                                rz = "".join(x.get("text", "") for x in d["reasoning_details"] if isinstance(x, dict))
                            if rz:
                                reasoning.append(rz)
                                res = on_delta("reasoning", rz)
                                if hasattr(res, "__await__"):
                                    await res
                            c = d.get("content")
                            if isinstance(c, list):
                                c = "".join(p.get("text", "") for p in c if isinstance(p, dict))
                            if c:
                                text.append(c)
                                res = on_delta("text", c)
                                if hasattr(res, "__await__"):
                                    await res
                            for tc in d.get("tool_calls") or []:
                                i = tc.get("index", 0)
                                cur = calls.setdefault(i, {"id": "", "name": "", "args": ""})
                                cur["id"] = tc.get("id") or cur["id"]
                                fn = tc.get("function") or {}
                                cur["name"] += fn.get("name") or ""
                                a = fn.get("arguments")
                                cur["args"] += a if isinstance(a, str) else (json.dumps(a) if a else "")
            finally:
                await ctx.__aexit__(None, None, None)
        out_calls = []
        for i in sorted(calls):
            c = calls[i]
            try:
                args = json.loads(c["args"] or "{}")
            except json.JSONDecodeError:
                args = {"_raw": c["args"]}
            out_calls.append({"id": c["id"] or f"call_{i}", "name": c["name"], "arguments": args})
        return {"content": "".join(text), "reasoning": "".join(reasoning), "tool_calls": out_calls,
                "usage": usage, "finish_reason": finish}

    def _parse_oa(self, data: dict) -> dict:
        if "error" in data and not data.get("choices"):
            raise LLMError(str(data["error"])[:800])
        try:
            msg = data["choices"][0]["message"]
        except (KeyError, IndexError):
            raise LLMError(f"unexpected response: {str(data)[:400]}")
        calls = []
        for tc in msg.get("tool_calls") or []:
            fn = tc.get("function", {})
            args = fn.get("arguments") or "{}"
            try:
                parsed = json.loads(args) if isinstance(args, str) else dict(args)
            except json.JSONDecodeError:
                parsed = {"_raw": args}
            calls.append({"id": tc.get("id") or f"call_{len(calls)}", "name": fn.get("name", ""), "arguments": parsed})
        content = msg.get("content") or ""
        if isinstance(content, list):
            content = "".join(p.get("text", "") for p in content if isinstance(p, dict))
        return {"content": content, "reasoning": msg.get("reasoning") or msg.get("reasoning_content") or "",
                "tool_calls": calls, "usage": data.get("usage", {}),
                "finish_reason": data["choices"][0].get("finish_reason", "")}

    async def _openai(self, messages, tools, max_tokens) -> dict:
        data = await self._post(self.base_url + "/chat/completions", self._oa_headers(),
                                self._oa_body(messages, tools, max_tokens))
        return self._parse_oa(data)

    # ------------------------------------------------------------------ Anthropic
    async def _anthropic(self, messages, tools, max_tokens) -> dict:
        system = "\n\n".join(m["content"] for m in messages if m["role"] == "system")
        conv: list[dict] = []
        for m in messages:
            role = m["role"]
            if role == "system":
                continue
            if role == "tool":
                block = {"type": "tool_result", "tool_use_id": m["tool_call_id"], "content": m["content"]}
                if conv and conv[-1]["role"] == "user" and isinstance(conv[-1]["content"], list):
                    conv[-1]["content"].append(block)
                else:
                    conv.append({"role": "user", "content": [block]})
            elif role == "assistant":
                blocks: list[dict] = []
                if m.get("content"):
                    blocks.append({"type": "text", "text": m["content"]})
                for tc in m.get("tool_calls") or []:
                    args = tc["function"]["arguments"]
                    blocks.append({"type": "tool_use", "id": tc["id"], "name": tc["function"]["name"],
                                   "input": json.loads(args) if isinstance(args, str) else args})
                conv.append({"role": "assistant", "content": blocks or [{"type": "text", "text": "…"}]})
            else:
                conv.append({"role": "user", "content": _anthropic_parts(m["content"])})
        body: dict[str, Any] = {"model": self.model, "max_tokens": max_tokens, "system": system,
                                "messages": conv, "temperature": self.temperature}
        if tools:
            body["tools"] = [{"name": t["name"], "description": t["description"], "input_schema": t["parameters"]}
                             for t in tools]
        headers = {"Content-Type": "application/json", "anthropic-version": "2023-06-01", **self.extra_headers,
                   **self._key_headers()}
        data = await self._post(self.base_url + "/messages", headers, body)
        text, calls, thinking = [], [], []
        for b in data.get("content", []):
            if b.get("type") == "thinking":
                thinking.append(b.get("thinking", ""))
            if b.get("type") == "text":
                text.append(b["text"])
            elif b.get("type") == "tool_use":
                calls.append({"id": b["id"], "name": b["name"], "arguments": b.get("input") or {}})
        return {"content": "\n".join(text), "reasoning": "\n".join(thinking), "tool_calls": calls,
                "usage": data.get("usage", {}), "finish_reason": data.get("stop_reason", "")}

    async def list_models(self) -> list[dict]:
        await self._authorize()
        headers = self._oa_headers()
        if self.protocol == "anthropic":
            headers = {"anthropic-version": "2023-06-01", **self.extra_headers, **self._key_headers()}
        url = self.base_url + "/models"
        async with self._session() as s:
            async with s.get(url, headers=headers, allow_redirects=False, proxy=self.proxy, ssl=self.ssl) as r:
                if r.status >= 400:
                    self._check(r.status, await r.text())
                d = await r.json(content_type=None)
        if self.browser and self.provider == "openai":
            return [dict(id=m["slug"], name=m.get("display_name") or m["slug"], tools=True)
                    for m in d.get("models", []) if m.get("visibility") == "list" and m.get("slug")]
        items = d.get("data") or d.get("models") or []
        out = []
        for i in items:
            if not isinstance(i, dict):
                continue
            mid = i.get("id") or i.get("name") or ""
            if not mid:
                continue
            if self.provider == "gemini":
                mid = mid.removeprefix("models/")
            pr = i.get("pricing") or {}
            if not isinstance(pr, dict):
                pr = {}
            free = mid.endswith(":free") or (str(pr.get("prompt", "x")) in ("0", "0.0") and str(pr.get("completion", "x")) in ("0", "0.0"))
            mods = (i.get("architecture") or {}).get("input_modalities") or []
            tools_ok = "tools" in (i.get("supported_parameters") or ["tools"])
            try:
                price = float(pr.get("prompt") or 0) + float(pr.get("completion") or 0)
            except (TypeError, ValueError):
                price = 0.0
            out.append({"id": mid, "name": i.get("name") or mid, "free": free, "vision": "image" in mods,
                        "tools": tools_ok, "context": i.get("context_length") or 0, "created": int(i["created"]) if str(i.get("created")).isdigit() else 0,
                        "price": price})
        return sorted(out, key=lambda x: x["id"])


# ---------------------------------------------------------------------- model retirement / auto selection
MODEL_GONE = re.compile(r"no longer available|no provider serves this model|not a valid model|model[_ ]not[_ ](?:found|exist)|"
                        r"does not exist|unknown model|invalid model|has been deprecated|model .* (?:was|is) removed|"
                        r"decommission|model .*no longer supported|models?/[\w.:-]+ is not found|supported api model names are|"       # Groq, Gemini, DeepSeek
                        r"access non-serverless model|not_found_error.{0,40}model:|model: claude-[\w.-]+", re.I | re.S)                  # Together, Anthropic
# preferred families for an ops agent: fast, cheap, reliable tool calling (first match wins, newest first inside a tier)
MODEL_TIERS = [r"(^|/)gemini-[\d.]+-flash(?!-lite)", r"(^|/)gpt-[\d.]+-(mini|luna)", r"(^|/)claude-[\w.-]*(haiku|sonnet)",
               r"(^|/)gpt-oss-120b", r"(^|/)deepseek-(flash|v[\w.]*flash)", r"(^|/)gemini-[\d.]+-pro", r"(^|/)gpt-[\d.]+", r"(^|/)deepseek-(chat|v\d)",
               r"(^|/)(minimax|glm|qwen)[\w.]*-", r"(^|/)(mistral|ministral|devstral)", r"(^|/)llama", r"(^|/)grok-\d", r"."]
UNSTABLE = re.compile(r"preview|-exp|experimental|beta|alpha|:free|:extended|-thinking|online|search|audio|image|realtime|embed", re.I)
# listed by a provider, but not made for a conversation with tools
NOT_CHAT = re.compile(r"(?:^|[/_.:-])(?:whisper|tts|embed\w*|\w*moderation|\w*guard|safeguard|dall-e|dalle|\w*image\w*|imagen|veo|sora|lyria|audio|realtime|transcri\w+|orpheus|"
                      r"rerank\w*|\w*ocr|live|robotics|translate|speech|diarize|computer-use|deep-research|instruct-fp8|base|vision-exp|aqa)(?:[/_.:-]|$)", re.I)


def _version(mid: str) -> tuple:
    m = re.search(r"(?:^|[-a-z])(\d+(?:[.p]\d+)?)(?![\d]*b\b)", mid.rsplit("/", 1)[-1], re.I)
    return tuple(-int(x) for x in re.split(r"[.p]", m.group(1))) if m and len(m.group(1)) < 5 else (0,)


def model_gone(err: str) -> bool:
    return bool(MODEL_GONE.search(err or ""))


def rank_models(models: list[dict], current: str = "", need_vision: bool = False, provider: str = "openrouter") -> list[str]:
    """Live tool-capable models, best replacement first: same family as `current` (e.g. gemini ... flash), plain chat ids
    (no ':batch' / ':nitro' / ':free' ... routing variants - ':batch' cannot serve chat/completions), stable releases,
    preferred family tier, newest, cheapest."""
    cand = [m for m in models if m.get("tools") and m.get("id") != current and not NOT_CHAT.search(m.get("id", "")) and (provider != "openrouter" or ":" not in m.get("id", ""))
            and (m.get("vision") or not need_vision)]
    fam = [t for t in re.split(r"[/\-:.\d]+", (current.split("/", 1)[-1] if current and current != "auto" else "")) if len(t) > 2]

    def rank(m):
        mid = m["id"]
        tier = next(i for i, rx in enumerate(MODEL_TIERS) if re.search(rx, mid))
        if provider != "openrouter":                    # these lists have no price and often no date: the small, quick family first, then the newest version
            return (UNSTABLE.search(mid) is not None, tier, _version(mid), -(m.get("created") or 0), len(mid))
        return (-sum(1 for t in fam if t in mid), UNSTABLE.search(mid) is not None, tier, -(m.get("created") or 0), m.get("price") or 0)
    return [m["id"] for m in sorted(cand, key=rank)]


def pick_model(models: list[dict], current: str = "", need_vision: bool = False) -> str:
    r = rank_models(models, current, need_vision)
    return r[0] if r else ""
