"""Credentials for custom AI APIs that do not use a fixed API key.

* Browser sign-in (SSO): OAuth 2.0 authorization code + PKCE against any OpenID Connect / OAuth provider the user's
  organisation runs. The redirect listener runs on 127.0.0.1 at the port the app registration expects (e.g. 8400) only
  while the sign-in is open. Tokens are kept per API in sso-<id>.bin (DPAPI on Windows) and refreshed automatically.
* Command output: a local command the user configures (e.g. a company CLI) prints the token; cached until it expires.

Nothing here knows any particular company or product: every endpoint, client ID, scope and command comes from the user.
"""
from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import os
import re
import secrets
import ssl
import tempfile
import time
import webbrowser
from urllib.parse import urlencode, urlparse

import aiohttp
from aiohttp import web

from ..config import IS_WINDOWS, _dpapi
from .llm import LLMError

_signins: dict[str, dict] = {}            # api id -> {"state": running|ok|error, "message": str, "url": str}
_cmd_cache: dict[str, tuple[str, float]] = {}


# ---------------------------------------------------------------- storage
def _path(store, cid: str):
    return store.root / f"sso-{cid}.bin"


def read(store, cid: str) -> dict:
    p = _path(store, cid)
    if not p.exists():
        return {}
    raw = p.read_bytes()
    try:
        return json.loads(_dpapi(raw, False) if IS_WINDOWS else raw)
    except Exception:
        return {}


def write(store, cid: str, data: dict) -> None:
    raw = json.dumps(data).encode()
    if IS_WINDOWS:
        raw = _dpapi(raw, True)
    with tempfile.NamedTemporaryFile(dir=store.root, delete=False) as tmp:
        tmp.write(raw)
    os.replace(tmp.name, _path(store, cid))


def forget(store, cid: str) -> None:
    _path(store, cid).unlink(missing_ok=True)
    _cmd_cache.pop(cid, None)


def _claims(jwt: str) -> dict:
    try:
        part = jwt.split(".")[1]
        return json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)))
    except Exception:
        return {}


def status(store, c: dict) -> dict:
    src = c.get("key_source", "key")
    if src == "sso":
        rec = read(store, c["id"])
        live = _signins.get(c["id"], {})
        out = {"signed_in": bool(rec.get("access_token") or rec.get("id_token")), "user": rec.get("user", ""),
               "expires": rec.get("expires", 0), "refreshable": bool(rec.get("refresh_token"))}
        if live:
            out.update(signin=live.get("state"), message=live.get("message", ""))
        return out
    if src == "command":
        tok, exp = _cmd_cache.get(c["id"], ("", 0))
        return {"cached": bool(tok) and exp > time.time(), "expires": exp}
    return {}


# ---------------------------------------------------------------- network
def _ssl(c: dict):
    if c.get("ca_file"):
        ctx = ssl.create_default_context()
        ctx.load_verify_locations(c["ca_file"])
        return ctx
    return None if c.get("verify_tls", True) else False


async def _json(c: dict, url: str, data: dict | None = None, proxy: str | None = None) -> dict:
    if not re.match(r"^https?://", url or ""):
        raise LLMError("Sign-in endpoint must start with https:// (or http:// for a lab server).")
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=25), trust_env=True) as s:
            async with s.request("GET" if data is None else "POST", url, data=data, ssl=_ssl(c), proxy=proxy,
                                 allow_redirects=False, headers={"Accept": "application/json"}) as r:
                txt = await r.text()
                if r.status != 200:
                    err = ""
                    try:
                        j = json.loads(txt)
                        err = j.get("error_description") or j.get("error") or ""
                    except ValueError:
                        pass
                    raise LLMError(f"Sign-in service returned HTTP {r.status}{': ' + str(err)[:200] if err else ''}. "
                                   "Check the client ID, scopes and redirect URI of the app registration.")
                return json.loads(txt) if txt.strip() else {}
    except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as e:
        raise LLMError(f"Sign-in service unreachable ({type(e).__name__}). Check the URL, proxy and CA file.") from e


async def endpoints(c: dict, proxy: str | None = None) -> tuple[str, str]:
    """(authorize_url, token_url), from the OpenID discovery document when an issuer URL is given."""
    auth, tok = c.get("sso_authorize_url", ""), c.get("sso_token_url", "")
    issuer = (c.get("sso_issuer") or "").rstrip("/")
    if issuer and not (auth and tok):
        url = issuer if issuer.endswith("/.well-known/openid-configuration") else issuer + "/.well-known/openid-configuration"
        d = await _json(c, url, proxy=proxy)
        auth, tok = auth or d.get("authorization_endpoint", ""), tok or d.get("token_endpoint", "")
    if not (auth and tok):
        raise LLMError("Set the issuer (discovery) URL, or both the authorize and token URLs, for browser sign-in.")
    return auth, tok


def redirect_uri(c: dict) -> tuple[str, int, str]:
    """The registered redirect URI -> (uri, port, path). Loopback only."""
    uri = (c.get("sso_redirect_uri") or "http://localhost:8400/callback").strip()
    u = urlparse(uri)
    if u.scheme != "http" or u.hostname not in ("localhost", "127.0.0.1") or not u.port:
        raise LLMError("Redirect URI must be http://localhost:<port>/<path> (or 127.0.0.1) as registered for the app.")
    return uri, u.port, u.path or "/"


def _merge(rec: dict, tokens: dict, c: dict) -> None:
    if not (tokens.get("access_token") or tokens.get("id_token")):
        raise LLMError("The sign-in service returned no token.")
    for k in ("access_token", "refresh_token", "id_token"):
        if tokens.get(k):
            rec[k] = tokens[k]
    use = rec.get("id_token") if c.get("sso_token_use") == "id" else rec.get("access_token")
    exp = _claims(use or "").get("exp")
    rec["expires"] = float(exp) if exp else time.time() + int(tokens.get("expires_in") or 3600)
    who = _claims(rec.get("id_token") or rec.get("access_token") or "")
    rec["user"] = who.get("preferred_username") or who.get("email") or who.get("upn") or who.get("name") or rec.get("user", "")


# ---------------------------------------------------------------- browser sign-in
async def sign_in(store, c: dict, open_browser=None, proxy: str | None = None, timeout: float = 300) -> dict:
    """Authorization code + PKCE with a temporary loopback listener on the registered redirect port."""
    cid = c["id"]
    client_id = (c.get("sso_client_id") or "").strip()
    if not client_id:
        raise LLMError("Enter the client ID of your organisation's app registration.")
    auth_url, token_url = await endpoints(c, proxy)
    uri, port, path = redirect_uri(c)
    state, verifier = secrets.token_urlsafe(32), secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    args = {"response_type": "code", "client_id": client_id, "redirect_uri": uri, "state": state,
            "code_challenge": challenge, "code_challenge_method": "S256",
            "scope": (c.get("sso_scopes") or "openid profile offline_access").strip()}
    for line in (c.get("sso_params") or "").splitlines():          # e.g. audience=..., resource=..., prompt=select_account
        k, _, v = line.partition("=")
        if k.strip() and k.strip() not in args:
            args[k.strip()] = v.strip()
    url = auth_url + ("&" if "?" in auth_url else "?") + urlencode(args)
    got: asyncio.Future = asyncio.get_running_loop().create_future()

    async def callback(req: web.Request):
        q = dict(req.query)
        if q.get("state") != state:
            return web.Response(status=400, text="Unknown sign-in. Start again from DVSynq.")
        if not got.done():
            got.set_result(q)
        ok = bool(q.get("code")) and not q.get("error")
        return web.Response(content_type="text/html", text=(
            "<!doctype html><meta charset=utf-8><title>DVSynq</title><body style='font:15px Segoe UI,Arial;margin:40px'>"
            + ("<h2>Signed in</h2><p>You can close this tab and return to DVSynq.</p>" if ok else
               "<h2>Sign-in was not completed</h2><p>Return to DVSynq and try again.</p>") + "</body>"))

    app = web.Application()
    app.router.add_get(path, callback)
    runner = web.AppRunner(app, access_log=None)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", port)
    try:
        await site.start()
    except OSError as e:
        await runner.cleanup()
        raise LLMError(f"Port {port} for the sign-in redirect is in use. Close the program using it and try again.") from e
    _signins[cid] = {"state": "running", "message": "Waiting for the browser…", "url": url}
    try:
        opener = open_browser or (lambda u: webbrowser.open(u))
        res = opener(url)
        if asyncio.iscoroutine(res):
            await res
        try:
            q = await asyncio.wait_for(got, timeout)
        except asyncio.TimeoutError as e:
            raise LLMError("Sign-in timed out. Start again.") from e
        if q.get("error") or not q.get("code"):
            raise LLMError("Sign-in cancelled or denied: " + (q.get("error_description") or q.get("error") or "no code")[:200])
        data = {"grant_type": "authorization_code", "code": q["code"], "redirect_uri": uri, "client_id": client_id,
                "code_verifier": verifier}
        secret = store.secrets.get(f"ai_sso_secret:custom:{cid}")
        if secret:
            data["client_secret"] = secret
        tokens = await _json(c, token_url, data, proxy)
        rec = {"token_url": token_url, "client_id": client_id}
        _merge(rec, tokens, c)
        write(store, cid, rec)
        _signins[cid] = {"state": "ok", "message": "Signed in" + (f" as {rec['user']}" if rec.get("user") else "")}
        return status(store, c)
    except LLMError as e:
        _signins[cid] = {"state": "error", "message": str(e)}
        raise
    finally:
        await runner.cleanup()


async def sso_token(store, c: dict, proxy: str | None = None) -> str:
    rec = read(store, c["id"])
    if not rec:
        raise LLMError(f"{c['name']}: not signed in. Settings -> AI agent -> Edit this API… -> Sign in.")
    if rec.get("expires", 0) <= time.time() + 90:
        if not rec.get("refresh_token"):
            raise LLMError(f"{c['name']}: sign-in expired. Sign in again (Settings -> AI agent -> Edit this API…).")
        data = {"grant_type": "refresh_token", "refresh_token": rec["refresh_token"], "client_id": rec["client_id"]}
        secret = store.secrets.get(f"ai_sso_secret:custom:{c['id']}")
        if secret:
            data["client_secret"] = secret
        if c.get("sso_scopes"):
            data["scope"] = c["sso_scopes"]
        try:
            tokens = await _json(c, rec["token_url"], data, proxy)
        except LLMError as e:
            raise LLMError(f"{c['name']}: sign-in expired and could not be renewed ({e}). Sign in again.") from e
        _merge(rec, tokens, c)
        write(store, c["id"], rec)
    tok = rec.get("id_token") if c.get("sso_token_use") == "id" else rec.get("access_token")
    if not tok:
        raise LLMError(f"{c['name']}: the sign-in returned no {'ID' if c.get('sso_token_use') == 'id' else 'access'} token.")
    return tok


# ---------------------------------------------------------------- command output
async def command_token(c: dict) -> str:
    cid = c["id"]
    tok, exp = _cmd_cache.get(cid, ("", 0))
    if tok and exp > time.time() + 30:
        return tok
    cmd = (c.get("token_command") or "").strip()
    if not cmd:
        raise LLMError(f"{c['name']}: set the command that prints the token.")
    try:
        p = await asyncio.create_subprocess_shell(cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
                                                  stdin=asyncio.subprocess.DEVNULL)
        out, err = await asyncio.wait_for(p.communicate(), 120)
    except asyncio.TimeoutError as e:
        raise LLMError(f"{c['name']}: the token command did not finish within 120 s.") from e
    if p.returncode != 0:
        raise LLMError(f"{c['name']}: the token command failed (exit {p.returncode}): "
                       + err.decode(errors="replace").strip()[-300:])
    text = out.decode(errors="replace").strip()
    field = (c.get("token_json_field") or "").strip()
    exp = 0.0
    if field or text.startswith("{"):
        try:
            d = json.loads(text)
        except ValueError as e:
            raise LLMError(f"{c['name']}: the token command did not print JSON.") from e
        cur = d
        for part in (field or "access_token").split("."):
            cur = cur.get(part) if isinstance(cur, dict) else None
        text = str(cur or "").strip()
        for k in ("expires_on", "expiresOn", "expires_at", "exp"):
            v = d.get(k) if isinstance(d, dict) else None
            if isinstance(v, (int, float)) or (isinstance(v, str) and v.isdigit()):
                exp = float(v)
                break
    text = text.splitlines()[-1].strip() if text else ""
    if not text or len(text) < 8:
        raise LLMError(f"{c['name']}: the token command printed no token.")
    exp = exp or float(_claims(text).get("exp") or 0) or time.time() + int(c.get("token_ttl") or 300)
    _cmd_cache[cid] = (text, exp)
    return text


async def token_for(store, c: dict, proxy: str | None = None) -> str | None:
    src = c.get("key_source", "key")
    if src == "sso":
        return await sso_token(store, c, proxy)
    if src == "command":
        return await command_token(c)
    return None
