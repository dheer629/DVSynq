"""Loopback OAuth tests with synthetic credentials and local signatures."""
import asyncio
import base64
import json
import time
from urllib.parse import parse_qs, urlsplit

import pytest
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa

from dvsynq.ai import browser_auth as auth, plan
from dvsynq.ai.llm import LLMClient, LLMError
from dvsynq.config import Store, PROVIDER_DEFAULT_URLS, PROVIDERS


def test_browser_routes():
    assert set(auth.PORTALS) | {"openrouter"} == set(PROVIDERS)
    assert all(url.startswith("https://") for url in auth.PORTALS.values())
    assert auth.endpoint_ok("azure", "https://test.openai.azure.com/openai/v1")
    assert not auth.endpoint_ok("azure", "https://test.openai.azure.com.example.org/openai/v1")
    assert not auth.endpoint_ok("gemini", "https://example.org/")


@pytest.mark.parametrize("provider", ["azure", "gemini"])
def test_cloud_flow(tmp_path, monkeypatch, provider):
    st = Store(tmp_path)
    pending = {}
    client = "d.apps.googleusercontent.com" if provider == "gemini" else "00000000-0000-0000-0000-000000000001"
    url = auth.begin(st, pending, provider, 8765, dict(client=client, secret="local-only", project="example"))
    args = parse_qs(urlsplit(url).query)
    assert args["code_challenge_method"] == ["S256"] and "local-only" not in url
    state = args["state"][0]
    query = dict(state=state, code="demo")
    calls = []

    async def respond(store, url, data):
        calls.append(data)
        return dict(access_token="access-value", refresh_token="refresh-value", expires_in=1 if len(calls) == 1 else 3600)

    monkeypatch.setattr(auth, "request", respond)

    async def run():
        with pytest.raises(LLMError):
            await auth.complete(st, pending, "openai", query)
        await auth.complete(st, pending, provider, query)
        with pytest.raises(LLMError):
            await auth.complete(st, pending, provider, query)
        assert calls[0]["redirect_uri"] == args["redirect_uri"][0]
        assert calls[0]["code_verifier"] not in url
        assert "access-value" not in json.dumps(st.public_settings())
        base = PROVIDER_DEFAULT_URLS[provider] or "https://test.openai.azure.com/openai/v1"
        llm = LLMClient(provider, base, None, "demo", browser=(st, provider))
        await asyncio.gather(llm._authorize(), llm._authorize())
        assert len(calls) == 2 and calls[1]["grant_type"] == "refresh_token"
        headers = llm._oa_headers()
        assert headers["Authorization"] == "Bearer access-value" and "api-key" not in headers
        if provider == "gemini":
            assert headers["x-goog-user-project"] == "example"
        llm.base_url = "https://example.org"
        with pytest.raises(LLMError):
            await llm._authorize()
        await auth.disconnect(st, provider)
        assert not auth.status(st, provider)["signed_in"]
        with pytest.raises(LLMError):
            await auth.access(st, provider, provider)
    asyncio.run(run())


def encode(raw):
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def test_chatgpt_identity_and_session(tmp_path, monkeypatch):
    st, pending = Store(tmp_path), {}
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pub = key.public_key().public_numbers()
    jwks = {"keys": [dict(kid="fixture", kty="RSA", n=encode(pub.n.to_bytes(256, "big")), e="AQAB")]}
    args = parse_qs(urlsplit(auth.begin(st, pending, "openai", 7654, {})).query)
    assert args["client_id"] == ["dynamic_agent_client"]
    # OpenAI's documented requirements (developers.openai.com/siwc/token-sharing-open-source/sign-in)
    assert args["ext_agent_host_id"][0].startswith("urn:uuid:")
    assert args["redirect_uri"] == ["http://127.0.0.1:7654/auth/callback"]
    assert set(args["scope"][0].split()) == {"openid", "profile", "email", "offline_access", "resource.invoke", "chatgpt.tokens.use.direct"}
    assert args["resource"] == ["https://api.openai.com/v1"] and args["agent_name_hint"] == ["DVSynq AI"]
    claims = dict(sub="a", iss=auth.AUTH, aud="issued", exp=time.time()+500, nonce=args["nonce"][0])
    payload = encode(b'{"alg":"RS256","kid":"fixture"}') + "." + encode(json.dumps(claims).encode())
    token = payload + "." + encode(key.sign(payload.encode(), padding.PKCS1v15(), hashes.SHA256()))
    with pytest.raises(ValueError):
        auth.verify_identity(token, jwks, "issued", "wrong")
    with pytest.raises(ValueError):
        auth.verify_identity(token, jwks, "wrong", claims["nonce"])

    async def respond(store, url, data=None):
        if "jwks" in url:
            return jwks
        if "openid-configuration" in url:
            return {"revocation_endpoint": auth.AUTH + "/revoke"}
        if url.endswith("/revoke"):
            assert data["token"] == "refresh-value"
            return {}
        assert data["client_id"] == "issued"
        return dict(id_token=token, access_token="access-value", refresh_token="refresh-value", scope=args["scope"][0])

    monkeypatch.setattr(auth, "request", respond)

    async def run():
        await auth.complete(st, pending, "openai", dict(state=args["state"][0], client_id="issued", code="demo"))
        assert auth.status(st, "openai")["account"] == "issued"
        assert "access-value" not in json.dumps(st.public_settings())
        await auth.disconnect(st, "openai")
        assert not auth.status(st, "openai")["signed_in"]
        new = parse_qs(urlsplit(auth.begin(st, pending, "openai", 8765, {"account": "issued"})).query)
        assert new["client_id"] == ["issued"] and new["ext_agent_host_id"] == args["ext_agent_host_id"]
        with pytest.raises(LLMError):
            await auth.complete(st, pending, "openai", dict(state=new["state"][0], client_id="other", code="demo"))
    asyncio.run(run())


def test_plan_adapter():
    body = plan.payload("lab", [dict(role="system", content="Instructions"), dict(role="user", content="Hello")],
                        [dict(name="demo", description="test", parameters={"type": "object"})])
    assert body["stream"] and not body["store"] and body["instructions"] == "Instructions"
    assert body["tools"][0]["type"] == "namespace"

    async def lines(complete):
        yield b'data: {"type":"response.output_text.delta","delta":"OK"}'
        if complete:
            response = {"output": [{"type": "function_call", "name": "demo", "arguments": "{}", "call_id": "x"}]}
            yield b"data: " + json.dumps({"type": "response.completed", "response": response}).encode()

    with pytest.raises(LLMError):
        asyncio.run(plan.consume(lines(False), None, None))
    assert asyncio.run(plan.consume(lines(True), None, None))["tool_calls"][0]["name"] == "demo"


def test_openai_host_id_from_older_builds_is_upgraded(tmp_path):
    """1.1.24-1.1.30 stored a bare UUID; OpenAI rejected it (invalid_authorize_request, ext_agent_host_id)."""
    st, pending = Store(tmp_path), {}
    auth.write(st, "openai", {"host": "3f2a6c1e-8d4b-4c2a-9e1f-0a1b2c3d4e5f"})
    args = parse_qs(urlsplit(auth.begin(st, pending, "openai", 7654, {})).query)
    assert args["ext_agent_host_id"] == ["urn:uuid:3f2a6c1e-8d4b-4c2a-9e1f-0a1b2c3d4e5f"]
    assert auth.read(st, "openai")["host"] == "urn:uuid:3f2a6c1e-8d4b-4c2a-9e1f-0a1b2c3d4e5f"
    again = parse_qs(urlsplit(auth.begin(st, pending, "openai", 7655, {})).query)
    assert again["ext_agent_host_id"] == args["ext_agent_host_id"]            # stable for this host
    assert auth.host_urn("did:key:z6Mk") == "did:key:z6Mk" and auth.host_urn("junk").startswith("urn:uuid:")
