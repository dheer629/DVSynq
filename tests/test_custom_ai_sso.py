"""Custom AI APIs with company sign-in: browser SSO (OAuth 2.0 / OIDC + PKCE, fixed loopback redirect port, refresh)
and a token printed by a command. Runs a real identity provider and model server on 127.0.0.1 - nothing is mocked in
DVSynq. Generic by design: no product or company names."""
import asyncio
import base64
import hashlib
import json
import socket
import sys
import time
from urllib.parse import urlencode, urlparse

import aiohttp
import pytest
from aiohttp import web

from dvsynq.config import Store


def _port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close()
    return p


def _jwt(claims):
    enc = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).decode().rstrip("=")  # noqa: E731
    return enc({"alg": "none"}) + "." + enc(claims) + ".sig"


class IdP:
    """Minimal OpenID provider: discovery, authorize (the 'user' signs in at once), token (code + PKCE, refresh)."""

    def __init__(self, client_id="app-123", lifetime=3600):
        self.client_id, self.lifetime = client_id, lifetime
        self.codes, self.issued, self.refreshes, self.authorize_args = {}, [], 0, {}

    async def discovery(self, req):
        return web.json_response({"issuer": self.base, "authorization_endpoint": self.base + "/oauth2/authorize",
                                  "token_endpoint": self.base + "/oauth2/token"})

    async def authorize(self, req):
        q = dict(req.query)
        self.authorize_args = q
        if q.get("client_id") != self.client_id or q.get("code_challenge_method") != "S256":
            raise web.HTTPFound(q["redirect_uri"] + "?" + urlencode({"error": "unauthorized_client", "state": q.get("state", "")}))
        code = "code-" + str(len(self.codes))
        self.codes[code] = q
        raise web.HTTPFound(q["redirect_uri"] + "?" + urlencode({"code": code, "state": q["state"]}))

    def _tokens(self):
        n = len(self.issued)
        at = _jwt({"sub": "u1", "preferred_username": "ops.engineer@example.com", "exp": int(time.time()) + self.lifetime, "n": n})
        self.issued.append(at)
        return {"access_token": at, "id_token": _jwt({"sub": "u1", "preferred_username": "ops.engineer@example.com",
                                                      "exp": int(time.time()) + self.lifetime, "kind": "id"}),
                "refresh_token": f"rt-{n}", "token_type": "Bearer", "expires_in": self.lifetime}

    async def token(self, req):
        f = dict(await req.post())
        if f.get("grant_type") == "authorization_code":
            q = self.codes.pop(f.get("code"), None)
            ok = q and f.get("redirect_uri") == q["redirect_uri"] and f.get("client_id") == self.client_id and \
                base64.urlsafe_b64encode(hashlib.sha256(f.get("code_verifier", "").encode()).digest()).decode().rstrip("=") == q["code_challenge"]
            if not ok:
                return web.json_response({"error": "invalid_grant", "error_description": "PKCE or code mismatch"}, status=400)
            return web.json_response(self._tokens())
        if f.get("grant_type") == "refresh_token" and f.get("refresh_token", "").startswith("rt-"):
            self.refreshes += 1
            return web.json_response(self._tokens())
        return web.json_response({"error": "unsupported_grant_type"}, status=400)

    async def start(self):
        app = web.Application()
        app.router.add_get("/tenant/v2.0/.well-known/openid-configuration", self.discovery)
        app.router.add_get("/oauth2/authorize", self.authorize)
        app.router.add_post("/oauth2/token", self.token)
        self.runner = web.AppRunner(app)
        await self.runner.setup()
        port = _port()
        await web.TCPSite(self.runner, "127.0.0.1", port).start()
        self.base = f"http://127.0.0.1:{port}"
        self.issuer = self.base + "/tenant/v2.0"
        return self


class Model:
    """OpenAI-compatible model API that accepts only tokens from `valid()`."""

    def __init__(self, valid):
        self.valid, self.seen = valid, []

    async def chat(self, req):
        auth = req.headers.get("Authorization", "")
        self.seen.append(auth)
        if not auth.startswith("Bearer ") or auth[7:] not in self.valid():
            return web.json_response({"error": "unauthorized"}, status=401)
        b = await req.json()
        return web.json_response({"choices": [{"message": {"role": "assistant", "content": f"SSO-OK {b['model']}"}, "finish_reason": "stop"}]})

    async def start(self):
        app = web.Application()
        app.router.add_post("/v1/chat/completions", self.chat)
        self.runner = web.AppRunner(app)
        await self.runner.setup()
        port = _port()
        await web.TCPSite(self.runner, "127.0.0.1", port).start()
        self.url = f"http://127.0.0.1:{port}/v1"
        return self


async def browser(url):
    """A user's browser: follow the authorize redirect to the loopback callback DVSynq listens on."""
    async with aiohttp.ClientSession() as s:
        async with s.get(url, allow_redirects=False) as r:
            loc = r.headers["Location"]
        assert urlparse(loc).hostname in ("localhost", "127.0.0.1")
        async with s.get(loc.replace("://localhost:", "://127.0.0.1:")) as r:
            return await r.text()


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path / "data")


def _core(store):
    from dvsynq.ai.agent import Agent
    from dvsynq.server import App
    core = App(store)
    core.agent = Agent(core)
    return core


def test_sso_validation(store):
    with pytest.raises(ValueError, match="client ID"):
        store.save_custom_api({"name": "Corp", "base_url": "https://ai.example.com/v1", "key_source": "sso", "sso_issuer": "https://login.example.com"})
    with pytest.raises(ValueError, match="issuer"):
        store.save_custom_api({"name": "Corp", "base_url": "https://ai.example.com/v1", "key_source": "sso", "sso_client_id": "x"})
    with pytest.raises(ValueError, match="command"):
        store.save_custom_api({"name": "Corp", "base_url": "https://ai.example.com/v1", "key_source": "command"})
    api = store.save_custom_api({"name": "Corp", "base_url": "https://ai.example.com/v1", "key_source": "sso", "auth": "none",
                                 "sso_issuer": "https://login.example.com/t/v2.0", "sso_client_id": "abc"}, client_secret="s3")
    assert api["auth"] == "bearer" and api["sso_redirect_uri"] == "http://localhost:8400/callback"
    assert store.secrets.get("ai_sso_secret:custom:corp") == "s3" and "s3" not in json.dumps(store.public_settings())


def test_browser_sign_in_refresh_and_chat(store):
    from dvsynq.ai import sso
    from dvsynq.ai.llm import LLMError

    async def go():
        idp = await IdP().start()
        model = await Model(lambda: idp.issued).start()
        port = _port()                                         # "the port registered for the app", e.g. 8400
        api = store.save_custom_api({"name": "Company AI", "base_url": model.url, "local": False, "key_source": "sso",
                                     "sso_issuer": idp.issuer, "sso_client_id": "app-123", "model": "corp-gpt",
                                     "sso_scopes": "openid profile offline_access api://corp-ai/.default",
                                     "sso_redirect_uri": f"http://localhost:{port}/callback", "sso_params": "prompt=select_account"})
        core = _core(store)
        client = core.agent.client({"provider": "custom:" + api["id"]})
        with pytest.raises(LLMError, match="not signed in"):
            await client.chat([{"role": "user", "content": "hi"}])
        page = []
        st = await sso.sign_in(store, api, open_browser=lambda u: page.append(asyncio.ensure_future(browser(u))))
        assert "Signed in" in await page[0]
        assert st["signed_in"] and st["user"] == "ops.engineer@example.com" and st["refreshable"]
        a = idp.authorize_args
        assert a["redirect_uri"] == f"http://localhost:{port}/callback" and a["prompt"] == "select_account" and "api://corp-ai/.default" in a["scope"]
        assert (store.root / f"sso-{api['id']}.bin").exists() and "rt-0" not in (store.root / "dvsynq.yaml").read_text()
        r = await client.chat([{"role": "user", "content": "hi"}])
        assert r["content"] == "SSO-OK corp-gpt" and model.seen[-1] == "Bearer " + idp.issued[0]
        rec = sso.read(store, api["id"]); rec["expires"] = time.time() - 5; sso.write(store, api["id"], rec)   # token expired
        r = await core.agent.client({"provider": "custom:" + api["id"]}).chat([{"role": "user", "content": "hi"}])
        assert r["content"] == "SSO-OK corp-gpt" and idp.refreshes == 1 and model.seen[-1] == "Bearer " + idp.issued[1]
        idt = await sso.sso_token(store, {**api, "sso_token_use": "id"})                # gateways that want the ID token
        assert sso._claims(idt).get("kind") == "id"
        sso.forget(store, api["id"])
        assert not sso.status(store, store.settings["ai"]["custom_apis"][0])["signed_in"]
        # wrong client ID: the provider refuses, DVSynq reports it and stays signed out
        bad = store.save_custom_api({**api, "sso_client_id": "wrong"})
        with pytest.raises(LLMError, match="unauthorized_client"):
            await sso.sign_in(store, bad, open_browser=lambda u: asyncio.ensure_future(browser(u)))
        assert not sso.status(store, bad)["signed_in"]
        await idp.runner.cleanup(); await model.runner.cleanup()
    asyncio.run(go())


def test_token_from_command(store, tmp_path):
    async def go():
        tok = _jwt({"sub": "u1", "exp": int(time.time()) + 600})
        model = await Model(lambda: [tok]).start()
        script = tmp_path / "corp_cli.py"
        script.write_text("import json,sys\nprint('Fetching token...', file=sys.stderr)\nprint(json.dumps({'accessToken': %r, 'expiresOn': 1}))\n" % tok)
        cmd = f'"{sys.executable}" "{script}"'
        api = store.save_custom_api({"name": "CLI token AI", "base_url": model.url, "local": False, "key_source": "command",
                                     "token_command": cmd, "token_json_field": "accessToken", "model": "m"})
        core = _core(store)
        r = await core.agent.client({"provider": "custom:" + api["id"]}).chat([{"role": "user", "content": "hi"}])
        assert r["content"] == "SSO-OK m" and model.seen[-1] == "Bearer " + tok
        from dvsynq.ai import sso
        from dvsynq.ai.llm import LLMError
        bad = store.save_custom_api({**api, "token_command": f'"{sys.executable}" -c "import sys; sys.exit(3)"'})
        sso._cmd_cache.clear()
        with pytest.raises(LLMError, match="exit 3"):
            await core.agent.client({"provider": "custom:" + bad["id"]}).chat([{"role": "user", "content": "hi"}])
        plain = store.save_custom_api({**api, "token_command": f'"{sys.executable}" -c "print(\'{tok}\')"', "token_json_field": ""})
        sso._cmd_cache.clear()
        r = await core.agent.client({"provider": "custom:" + plain["id"]}).chat([{"role": "user", "content": "hi"}])
        assert r["content"] == "SSO-OK m"
        await model.runner.cleanup()
    asyncio.run(go())


def test_http_sso_routes(store):
    from aiohttp.test_utils import TestClient, TestServer

    from dvsynq.server import App, build_app

    async def go():
        idp = await IdP().start()
        model = await Model(lambda: idp.issued).start()
        core = App(store)
        port = _port()
        async with TestClient(TestServer(build_app(core))) as cl:
            await cl.get(f"/?t={core.token}")
            r = await (await cl.post("/api/ai/custom", json={"action": "save", "use": True, "api": {
                "name": "Company AI", "base_url": model.url, "local": False, "key_source": "sso", "sso_issuer": idp.issuer,
                "sso_client_id": "app-123", "sso_redirect_uri": f"http://127.0.0.1:{port}/cb", "model": "corp-gpt"}})).json()
            pid = r["id"]
            s = await (await cl.post("/api/ai/sso", json={"id": pid, "action": "status"})).json()
            assert s["signed_in"] is False
            import webbrowser
            opened = []
            orig = webbrowser.open
            webbrowser.open = lambda u: opened.append(u) or True
            try:
                s = await (await cl.post("/api/ai/sso", json={"id": pid, "action": "start"})).json()
                assert s["url"].startswith(idp.base + "/oauth2/authorize?") and opened == [s["url"]]
                assert "Signed in" in await browser(s["url"])
                for _ in range(50):
                    s = await (await cl.post("/api/ai/sso", json={"id": pid, "action": "status"})).json()
                    if s.get("signed_in"):
                        break
                    await asyncio.sleep(0.1)
            finally:
                webbrowser.open = orig
            assert s["signed_in"] and s["user"] == "ops.engineer@example.com" and "access_token" not in json.dumps(s)
            t = await (await cl.post("/api/ai/test", json={"provider": pid})).json()
            assert t["ok"], t
            await cl.post("/api/ai/sso", json={"id": pid, "action": "signout"})
            assert not (await (await cl.post("/api/ai/sso", json={"id": pid, "action": "status"})).json())["signed_in"]
        await idp.runner.cleanup(); await model.runner.cleanup()
    asyncio.run(go())


def test_cli_login_status_logout(store, tmp_path):
    import os
    import subprocess
    import threading

    loop = asyncio.new_event_loop()
    idp = loop.run_until_complete(IdP().start())
    threading.Thread(target=loop.run_forever, daemon=True).start()
    try:
        port = _port()
        store.save_custom_api({"name": "Company AI", "base_url": "https://ai.example.com/v1", "key_source": "sso",
                               "sso_issuer": idp.issuer, "sso_client_id": "app-123", "sso_redirect_uri": f"http://localhost:{port}/callback"})
        env = dict(os.environ, DVSYNQ_HOME=str(store.root), PYTHONIOENCODING="utf-8", NO_COLOR="1")
        p = subprocess.Popen([sys.executable, "-m", "dvsynq", "login", "company ai", "--no-browser"], stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, text=True, env=env)
        url = ""
        for line in p.stdout:
            if line.startswith("http"):
                url = line.strip()
                break
        assert url.startswith(idp.base)
        asyncio.run_coroutine_threadsafe(browser(url), loop).result(20)
        out, err = p.communicate(timeout=60)
        assert p.returncode == 0 and "signed in as ops.engineer@example.com" in out, out + err
        st = subprocess.run([sys.executable, "-m", "dvsynq", "login", "Company AI", "--status"], capture_output=True, text=True, env=env, timeout=60)
        assert "signed in as ops.engineer@example.com" in st.stdout
        lo = subprocess.run([sys.executable, "-m", "dvsynq", "login", "Company AI", "--logout"], capture_output=True, text=True, env=env, timeout=60)
        assert "signed out" in lo.stdout
    finally:
        loop.call_soon_threadsafe(loop.stop)
