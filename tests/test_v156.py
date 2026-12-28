"""1.1.56: every API address with wrong input, page calls against server addresses, Brain tools against their functions, deleting, other pages, AI models."""
import asyncio
import inspect
import re
import shutil
from pathlib import Path

import aiohttp
import pytest
from aiohttp import web

from dvsynq import server, transfer
from dvsynq.ai.llm import LLMClient, model_gone, rank_models
from dvsynq.config import FAST_MODEL, PROVIDERS, Store
from test_all import make_core

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "dvsynq" / "static"


@pytest.fixture()
def away(tmp_path, monkeypatch):
    """Everything in a throwaway folder: the current folder, the home folder and DVSynq's data."""
    for d in ("home", "cwd/sub", "data"):
        (tmp_path / d).mkdir(parents=True)
    (tmp_path / "cwd" / "keep.txt").write_text("x")
    (tmp_path / "home" / "keep.txt").write_text("x")
    monkeypatch.chdir(tmp_path / "cwd")
    for k in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(k, str(tmp_path / "home"))
    monkeypatch.setenv("DVSYNQ_HOME", str(tmp_path / "data"))
    return tmp_path


def serve(tmp, go):
    async def run():
        core = (await make_core(Store(tmp / "data")))[0]
        app = server.build_app(core)
        r = web.AppRunner(app)
        await r.setup()
        s = web.TCPSite(r, "127.0.0.1", 0)
        await s.start()
        base = f"http://127.0.0.1:{s._server.sockets[0].getsockname()[1]}"
        try:
            async with aiohttp.ClientSession(headers={"X-DT-Token": core.token}, timeout=aiohttp.ClientTimeout(total=20)) as c:
                await go(core, app, base, c)
        finally:
            await r.cleanup()
    asyncio.run(run())


# ---------------------------------------------------------------- deleting on this PC
@pytest.mark.parametrize("path", ["", " ", ".", "..", "sub", "./sub", None, 5])
def test_an_incomplete_path_is_never_deleted(away, path):
    with pytest.raises(ValueError):
        transfer.local_op("delete", path)
    assert (away / "cwd" / "sub").is_dir()


def test_folders_that_are_needed_are_never_deleted(away, monkeypatch):
    gone = []
    monkeypatch.setattr(shutil, "rmtree", lambda p, *a, **k: gone.append(p))
    monkeypatch.setattr(Path, "unlink", lambda p, *a, **k: gone.append(p))
    monkeypatch.setattr(Path, "rename", lambda p, *a, **k: gone.append(p))
    home, link = away / "home", away / "link"
    link.symlink_to(home, target_is_directory=True) if hasattr(link, "symlink_to") and not transfer.IS_WINDOWS else None
    for p in (Path(home.anchor), home, home.parent, away / "cwd", away / "data", Path(transfer.__file__).parent):
        for act in ("delete", "rename"):
            with pytest.raises(ValueError):
                transfer.local_op(act, str(p), "other")
    with pytest.raises(ValueError):
        transfer.local_op("delete", str(away / "cwd" / "sub" / ".." / ".." / "home"))
    assert gone == []
    if not transfer.IS_WINDOWS:
        transfer.local_op("delete", str(link))                       # a link goes, not what it points to
        assert gone == [link]


def test_normal_files_and_folders_can_still_be_deleted(away):
    d = away / "home" / "old" / "x"
    d.mkdir(parents=True)
    (away / "home" / "a.txt").write_text("1")
    transfer.local_op("rename", str(away / "home" / "a.txt"), "b.txt")
    transfer.local_op("delete", str(away / "home" / "b.txt"))
    transfer.local_op("delete", str(away / "home" / "old"))
    assert sorted(p.name for p in (away / "home").iterdir()) == ["keep.txt"]


# ---------------------------------------------------------------- every address
# opens a window, a program, a browser or a connection to somewhere else
NOT_HERE = {"/api/window/fullscreen", "/api/open_url", "/api/launch", "/api/focus", "/api/ai/browser", "/api/pick", "/api/ai/oauth/openrouter/start", "/api/clipboard",
            "/api/screenshot/window", "/ws", "/api/ai/test", "/api/ai/models", "/api/ai/discover", "/api/ai/sso"}
WRONG = [None, {}, {"action": "nope"}, {"action": "delete"}, {"action": "delete", "id": "none", "name": "none", "path": ""}, {"action": "delete", "delete_sessions": True, "path": "/"},
         {"action": "list"}, {"text": 5}, [1, 2], "str", {"path": "../../x"}, {"sources": ["user:none.md"], "items": [], "commands": [1]}]


def test_wrong_input_gives_a_clear_answer_and_changes_nothing(away):
    async def go(core, app, base, c):
        core.store.upsert_session({"name": "web-1", "host": "web-1.example.net", "folder": ""})
        core.store.upsert_session({"name": "web-2", "host": "web-2.example.net", "folder": "London"})
        core.store.snippets = [{"name": "a", "command": "ls", "folder": ""}]
        bad, n = [], 0
        for m, p in sorted({(r.method, r.resource.canonical) for r in app.router.routes() if r.method in ("GET", "POST", "DELETE") and r.resource}):
            if p in NOT_HERE or p.startswith("/static"):
                continue
            for b in WRONG if m == "POST" else [None]:
                async with c.request(m, base + re.sub(r"\{[^}]*\}", "none", p), json=b) as r:
                    t, n = await r.text(), n + 1
                if r.status >= 500 or (r.status >= 400 and re.search(r"(Key|Name|UnboundLocal|Index)Error|NoneType|object has no attribute|Traceback|indices must be", t)):
                    bad.append((m, p, b, r.status, t[:160]))
        assert n > 400 and not bad, bad[:12]
        assert {s["name"] for s in core.store.sessions} >= {"web-1", "web-2"} and [s["name"] for s in core.store.snippets] == ["a"]
        assert (away / "cwd" / "keep.txt").exists() and (away / "cwd" / "sub").is_dir() and (away / "home" / "keep.txt").exists()
    serve(away, go)


def test_every_call_of_the_page_has_an_address_on_the_server(away):
    """The page's calls are read from its source: an address that does not exist, or with the wrong method, is found here and not by a user."""
    async def go(core, app, base, c):
        rx = [(r.method, re.compile("^" + re.sub(r"\\\{[^}]*\\\}", "[^/]+", re.escape(r.resource.canonical)) + "$")) for r in app.router.routes() if r.resource]
        bad, n = [], 0
        for f in STATIC.glob("*.js"):
            s = f.read_text("utf-8")
            for m in re.finditer(r"\b(api|post)\(\s*([`\"'])(/[^`\"'\s]*)", s):
                p = re.sub(r"\$\{(?:via|encodeURIComponent)?\(?[^{}]*(?:\{[^{}]*\}[^{}]*)*\}?$", "", m.group(3)) if "${via(" in m.group(3) else m.group(3)
                p = re.sub(r"\$\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", "X", p).split("?")[0]
                want = "POST" if m.group(1) == "post" else None
                got = {meth for meth, x in rx if x.match(p)}
                n += 1
                if not got or (want and want not in got):
                    bad.append((f.name, s[:m.start()].count("\n") + 1, m.group(3)[:70], got))
        assert n > 100 and not bad, bad
    serve(away, go)


def test_every_brain_tool_fits_its_description(away):
    async def go(core, app, base, c):
        shown_only = {"reason", "summary"}                          # for the question to the user, taken out before the call
        bad = []
        for name, t in core.agent.tools.items():
            sch, sig = t.parameters or {}, inspect.signature(t.fn).parameters
            props, any_kw = sch.get("properties", {}), any(x.kind == x.VAR_KEYWORD for x in sig.values())
            for p in props:
                if p not in sig and not any_kw and p not in shown_only:
                    bad.append((name, "does not take", p))
            for p, x in sig.items():
                if x.default is x.empty and x.kind not in (x.VAR_KEYWORD, x.VAR_POSITIONAL) and p not in sch.get("required", []):
                    bad.append((name, "needs, but does not say so", p))
            bad += [(name, "requires unknown", p) for p in sch.get("required", []) if p not in props]
        assert len(core.agent.tools) > 70 and not bad, bad
    serve(away, go)


# ---------------------------------------------------------------- other pages
def test_only_dvsynqs_own_page_is_served(away):
    async def go(core, app, base, c):
        async def status(path="/api/state", method="GET", **h):
            async with c.request(method, base + path, headers={k.replace("_", "-"): v for k, v in h.items()}, json={"commands": ["ls"]} if method == "POST" else None) as r:
                return r.status
        assert await status() == 200 and await status(Origin=base) == 200 and await status("/api/classify", "POST", Origin=base, Sec_Fetch_Site="same-origin") == 200
        for h in ({"Origin": "http://127.0.0.1:9"}, {"Origin": "https://example.net"}, {"Origin": "null"}, {"Sec_Fetch_Site": "same-site"}, {"Sec_Fetch_Site": "cross-site"}, {"Host": "evil.example.net"}):
            assert await status("/api/classify", "POST", **h) == 403, h
        with pytest.raises(aiohttp.WSServerHandshakeError):
            await c.ws_connect(base + "/ws", headers={"Origin": "http://127.0.0.1:9"})
        async with c.ws_connect(base + "/ws", headers={"Origin": base}) as w:
            assert not w.closed
        async with c.get(base + "/", headers={"Sec-Fetch-Site": "cross-site", "Sec-Fetch-Mode": "navigate"}) as r:       # coming back from a sign-in page
            assert r.status == 200 and "frame-ancestors 'none'" in r.headers["Content-Security-Policy"]
    serve(away, go)


# ---------------------------------------------------------------- AI models
@pytest.mark.parametrize("msg", [
    "deepseek HTTP 400: Model Not Exist", "The supported API model names are deepseek-flash or deepseek-v4-pro, but you passed deepseek-chat.",
    "The model `llama-3.3-70b-versatile` has been decommissioned and is no longer supported.", '{"error":{"code":"model_decommissioned"}}',
    "models/gemini-2.5-flash is not found for API version v1main, or is not supported for generateContent", "Unable to access non-serverless model meta-llama/Llama-3.3-70B-Instruct-Turbo.",
    '{"type":"error","error":{"type":"not_found_error","message":"model: claude-haiku-4-5"}}', "Model not found, inaccessible, and/or not deployed", "The model `gpt-4.1-mini` does not exist"])
def test_a_retired_model_is_recognised(msg):
    assert model_gone(msg) and model_gone(msg.lower())


@pytest.mark.parametrize("msg", ["Incorrect API key provided", "HTTP 429 rate limited", "No endpoints found that support image input", "HTTP 402: this account has no credit left", "maximum context length is 131072 tokens"])
def test_other_errors_do_not_change_the_model(msg):
    assert not model_gone(msg)


def first(provider, *ids):
    return rank_models([{"id": i, "tools": True} for i in ids], "gone", provider=provider)


def test_the_replacement_can_hold_a_conversation():
    assert first("openai", "gpt-4o", "gpt-5", "gpt-5.6-luna", "gpt-6-luna", "gpt-6-sol", "whisper-1", "tts-1", "text-embedding-3-small", "dall-e-3", "gpt-image-2.5-flare", "omni-moderation-latest")[0] == "gpt-6-luna"
    g = first("groq", "openai/gpt-oss-120b", "openai/gpt-oss-20b", "whisper-large-v3-turbo", "canopylabs/orpheus-v1-english", "openai/gpt-oss-safeguard-20b", "meta-llama/llama-prompt-guard-2-86m")
    assert g == ["openai/gpt-oss-120b", "openai/gpt-oss-20b"]
    m = first("gemini", "gemini-3.5-flash", "gemini-3.8-flash", "gemini-3.8-flash-tts", "gemini-3.8-live", "gemini-embedding-2", "imagen-4", "gemini-3.1-flash-image")
    assert m == ["gemini-3.8-flash", "gemini-3.5-flash"]
    assert first("anthropic", "claude-opus-5-6", "claude-haiku-4-5", "claude-haiku-5-5")[0] == "claude-haiku-5-5"


def test_defaults_and_the_setting_that_new_openai_models_need():
    assert set(FAST_MODEL) == set(PROVIDERS) - {"azure", "custom"}
    old = {"gpt-4.1-mini", "gemini-2.5-flash", "llama-3.3-70b-versatile", "llama-3.3-70b", "deepseek-chat", "grok-3-mini", "claude-haiku-4-5"}
    assert not old & set(FAST_MODEL.values())
    tool = [{"name": "t", "description": "d", "parameters": {"type": "object"}}]

    def effort(model, provider="openai", tools=tool):
        return LLMClient(provider, "https://api.example.net/v1", "k", model)._oa_body([], tools, 0).get("reasoning_effort")
    assert effort("gpt-6-luna") == effort("gpt-5.4") == effort("gpt-5.6-luna", "azure") == "none"
    assert effort("gpt-6-luna", tools=None) is None and effort("gpt-5") is None and effort("gpt-4.1") is None and effort("openai/gpt-6-luna", "openrouter") is None
