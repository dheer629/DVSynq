"""Native authorization-code flows. No token or verifier is returned to the webview."""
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
import uuid
from contextlib import asynccontextmanager
from urllib.parse import urlencode

import aiohttp
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa

from ..config import IS_WINDOWS, PROVIDER_DEFAULT_URLS, _dpapi
from .llm import LLMError

AUTH = "https://auth.openai.com"
RESOURCE = "https://api.openai.com/v1"
PLAN = {"offline_access", "resource.invoke", "chatgpt.tokens.use.direct"}
PROVIDERS = ("openai", "gemini", "azure")
PORTALS = {
    "openai": "https://platform.openai.com/api-keys",
    "gemini": "https://aistudio.google.com/apikey",
    "azure": "https://portal.azure.com/",
    "anthropic": "https://platform.claude.com/settings/keys",
    "groq": "https://console.groq.com/keys",
    "deepseek": "https://platform.deepseek.com/api_keys",
    "mistral": "https://console.mistral.ai/api-keys/",
    "xai": "https://console.x.ai/",
    "together": "https://api.together.ai/settings/api-keys",
    "perplexity": "https://www.perplexity.ai/account/api/keys",
    "fireworks": "https://fireworks.ai/account/api-keys",
    "cerebras": "https://cloud.cerebras.ai/",
    "ollama": "https://docs.ollama.com/api/authentication",
    "lmstudio": "https://lmstudio.ai/docs/developer/core/authentication",
    "custom": "https://github.com/dheer629/DVSynq/blob/main/docs/BROWSER_SIGN_IN.md",
}
SETUP = {"gemini": "https://console.cloud.google.com/apis/credentials",
         "azure": "https://portal.azure.com/#view/Microsoft_AAD_RegisteredApps/ApplicationsListBlade"}


def read(store, provider):
    if provider not in PROVIDERS:
        return {}
    path = store.root / ("oauth-" + provider + ".bin")
    if not path.exists():
        return {}
    data = path.read_bytes()
    return json.loads(_dpapi(data, False) if IS_WINDOWS else data)


def write(store, provider, data):
    raw = json.dumps(data).encode()
    if IS_WINDOWS:
        raw = _dpapi(raw, True)  # Fail closed if Windows protection is unavailable.
    with tempfile.NamedTemporaryFile(dir=store.root, delete=False) as tmp:
        tmp.write(raw)
    os.replace(tmp.name, store.root / ("oauth-" + provider + ".bin"))


@asynccontextmanager
async def locked(store, provider):
    # Serialize rotating refresh tokens across CLI and GUI processes.
    with (store.root / ("oauth-" + provider + ".lock")).open("a+b") as f:
        if IS_WINDOWS:
            import msvcrt
        else:
            import fcntl
        for _ in range(600):
            try:
                f.seek(0)
                if IS_WINDOWS:
                    msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                await asyncio.sleep(.1)
        else:
            raise LLMError("Sign-in busy. Try again.")
        yield


def status(store, provider):
    try:
        db = read(store, provider)
    except Exception:
        return {"auth_error": True}
    active = db.get("active")
    choices = [{"id": k, "label": v["label"], "connected": bool(v.get("access_token"))}
               for k, v in db.get("accounts", {}).items()] if provider == "openai" else []
    return {"signed_in": bool(active), "account": active, "accounts": choices}


def host_urn(value: str) -> str:
    """A stable ext_agent_host_id in a form OpenAI accepts. Older builds stored a bare UUID, which OpenAI rejects
    ("Invalid authorize request", param ext_agent_host_id); keep the same UUID, add the urn:uuid: prefix."""
    value = (value or "").strip()
    if value.startswith(("urn:uuid:", "urn:ietf:params:oauth:jwk-thumbprint:", "did:key:")):
        return value
    try:
        return uuid.UUID(value).urn
    except ValueError:
        return uuid.uuid4().urn


def endpoint_ok(provider, url):
    if provider == "azure":
        return bool(re.fullmatch(r"https://[a-zA-Z0-9-]+\.(?:openai\.azure\.com|services\.ai\.azure\.com)/openai/v1", url))
    return url == PROVIDER_DEFAULT_URLS[provider]


def endpoints(provider, tenant="organizations"):
    if provider == "openai":
        return AUTH + "/api/accounts/authorize", AUTH + "/api/accounts/oauth/token"
    if provider == "gemini":
        return "https://accounts.google.com/o/oauth2/v2/auth", "https://oauth2.googleapis.com/token"
    if not re.fullmatch(r"[a-zA-Z0-9.-]+", tenant):
        raise LLMError("Enter a Microsoft tenant ID or domain.")
    prefix = f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/"
    return prefix + "authorize", prefix + "token"


def begin(store, pending, provider, port, options):
    if provider not in PROVIDERS:
        raise LLMError("Unsupported sign-in provider.")
    db = read(store, provider)
    project = ""
    state = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    host = "localhost" if provider == "azure" else "127.0.0.1"
    # OpenAI accepts only http://127.0.0.1:<port>/auth/callback (only the port may vary)
    redirect = f"http://127.0.0.1:{port}/auth/callback" if provider == "openai" else f"http://{host}:{port}/oauth/{provider}/callback"
    args = dict(response_type="code", redirect_uri=redirect, state=state, code_challenge=challenge,
                code_challenge_method="S256")
    config = {}
    if provider == "openai":
        host_id = host_urn(db.get("host", ""))
        if host_id != db.get("host"):
            db["host"] = host_id          # OpenAI requires urn:uuid:, a JWK-thumbprint URN or did:key - not a bare UUID
            write(store, provider, db)
        account = options.get("account") or ""
        previous = db.get("accounts", {}).get(account)
        if account and not previous:
            raise LLMError("Unknown ChatGPT registration.")
        args.update(client_id=account or "dynamic_agent_client", nonce=secrets.token_urlsafe(32),
                    ext_agent_host_id=db["host"], resource=RESOURCE,
                    scope="openid profile email " + " ".join(sorted(PLAN)))
        if not previous:
            args["agent_name_hint"] = "DVSynq AI"
        config["resource"] = RESOURCE
    elif provider == "gemini":
        config["client_secret"] = options.get("secret", "").strip() or os.getenv("DVSYNQ_GOOGLE_CLIENT_SECRET", "")
        project = options.get("project", "").strip() or os.getenv("DVSYNQ_GOOGLE_PROJECT", "")
        client = options.get("client", "").strip() or os.getenv("DVSYNQ_GOOGLE_CLIENT_ID", "")
        if not client.endswith(".apps.googleusercontent.com") or not config["client_secret"] or not re.fullmatch(r"[a-z0-9-]+", project):
            raise LLMError("Supply a Google Desktop client ID, client secret and project ID.")
        args.update(client_id=client, scope="https://www.googleapis.com/auth/cloud-platform",
                    access_type="offline", prompt="consent")
    else:
        client = options.get("client", "").strip() or os.getenv("DVSYNQ_AZURE_CLIENT_ID", "")
        if not re.fullmatch(r"[a-fA-F0-9-]{36}", client):
            raise LLMError("Supply an Entra desktop application client ID.")
        args.update(client_id=client, scope="offline_access https://ai.azure.com/.default", prompt="select_account")
    tenant = (options.get("tenant", "").strip() or os.getenv("DVSYNQ_AZURE_TENANT", "organizations")) if provider == "azure" else "organizations"
    auth, _ = endpoints(provider, tenant)
    for old, item in list(pending.items()):
        if item["provider"] == provider or time.time() - item["time"] > 600:
            pending.pop(old)
    pending[state] = dict(provider=provider, time=time.time(), verifier=verifier, args=args, config=config,
                          tenant=tenant, project=project)
    return auth + "?" + urlencode(args)


def auth_network(store):
    """Use the same saved proxy and additional trusted roots as chat."""
    ai = store.settings["ai"]
    context = None
    if ai.get("ca_file"):
        context = ssl.create_default_context()
        try:
            context.load_verify_locations(ai["ca_file"])
        except (OSError, ValueError) as exc:
            raise LLMError("Check the saved CA certificate file in AI settings.") from exc
    return {"proxy": ai.get("proxy") or None, "ssl": context, "allow_redirects": False}


async def request(store, url, data=None):
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20), trust_env=True) as session:
            async with session.request("GET" if data is None else "POST", url, data=data, **auth_network(store)) as r:
                if r.status != 200:
                    raise LLMError(f"Authorization service returned HTTP {r.status}. Check the registration and sign in again.")
                raw = await r.read()
                return json.loads(raw) if raw else {}
    except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as exc:
        raise LLMError("Authorization service unavailable. Check network access.") from exc


def decode(value):
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def verify_identity(token, keys, client, nonce):
    head, payload, sig = token.split(".")
    hdr = json.loads(decode(head))
    if hdr["alg"] != "RS256":
        raise ValueError("Invalid signature algorithm")
    key = next(k for k in keys["keys"] if k["kid"] == hdr["kid"] and k["kty"] == "RSA")
    rsa.RSAPublicNumbers(int.from_bytes(decode(key["e"]), "big"), int.from_bytes(decode(key["n"]), "big")).public_key().verify(
        decode(sig), (head + "." + payload).encode(), padding.PKCS1v15(), hashes.SHA256())
    claims = json.loads(decode(payload))
    aud = claims["aud"]
    if (claims["iss"] != AUTH or client not in (aud if isinstance(aud, list) else [aud])
            or claims.get("azp", client) != client or claims["exp"] <= time.time()
            or claims.get("nbf", 0) > time.time() or claims["nonce"] != nonce or not claims["sub"]):
        raise ValueError("Invalid sign-in claims")
    return claims


def merge_tokens(provider, record, tokens):
    scopes = tokens.get("scope", record.get("scope", ""))
    if provider == "openai" and not PLAN.issubset(scopes.split()):
        raise LLMError("ChatGPT plan access was not granted.")
    if not tokens.get("access_token") or tokens.get("token_type", "Bearer").lower() != "bearer":
        raise LLMError("No bearer credential received.")
    for name in ("access_token", "refresh_token", "id_token"):
        if tokens.get(name):
            record[name] = tokens[name]
    record.update(scope=scopes, expires=time.time() + int(tokens.get("expires_in", 3600)))


async def complete(store, pending, provider, query):
    state = query.get("state", "")
    flow = pending.get(state)
    if not flow or flow["provider"] != provider or time.time() - flow["time"] > 600:
        raise LLMError("Sign-in expired or invalid. Start again.")
    del pending[state]
    if query.get("error") or not query.get("code"):
        raise LLMError("Sign-in cancelled or denied.")
    args = flow["args"]
    client = args["client_id"]
    if provider == "openai":
        if client == "dynamic_agent_client":
            client = query.get("client_id", "")
        if not client or client == "dynamic_agent_client" or query.get("client_id", client) != client:
            raise LLMError("ChatGPT registration mismatch.")
    config = dict(flow["config"], client_id=client)
    tokens = await request(store, endpoints(provider, flow["tenant"])[1], dict(config, grant_type="authorization_code", code=query["code"],
                                               redirect_uri=args["redirect_uri"], code_verifier=flow["verifier"]))
    record = dict(config=config, tenant=flow["tenant"], project=flow["project"])
    merge_tokens(provider, record, tokens)
    if provider == "openai":
        claims = verify_identity(tokens["id_token"], await request(store, AUTH + "/.well-known/jwks.json"), client, args["nonce"])
        record.update(sub=claims["sub"], label=(claims.get("email") or "ChatGPT") + " · " + client[-8:])
    async with locked(store, provider):
        db = read(store, provider)
        accounts = db.setdefault("accounts", {})
        key = client if provider == "openai" else provider
        if key in accounts and accounts[key].get("sub") != record.get("sub"):
            raise LLMError("ChatGPT identity mismatch.")
        accounts[key] = record
        db["active"] = key
        write(store, provider, db)


async def access(store, provider, expected):
    async with locked(store, provider):
        db = read(store, provider)
        if not expected or expected != db.get("active"):
            raise LLMError("Account changed. Start a new conversation.")
        record = db["accounts"][expected]
        if record["expires"] <= time.time() + 90:
            if not record.get("refresh_token"):
                raise LLMError("Session expired. Sign in again.")
            tokens = await request(store, endpoints(provider, record["tenant"])[1], dict(record["config"], grant_type="refresh_token",
                                                             refresh_token=record["refresh_token"]))
            merge_tokens(provider, record, tokens)
            write(store, provider, db)
        return record["access_token"], record["project"]


async def disconnect(store, provider):
    async with locked(store, provider):
        db = read(store, provider)
        active = db.pop("active", None)
        if not active:
            return "Already signed out."
        record = db["accounts"].pop(active)
        if provider == "openai":
            db["accounts"][active] = {k: record[k] for k in ("label", "sub")}
        write(store, provider, db)
        if provider == "openai" and record.get("refresh_token"):
            for delay in (0, 1):
                await asyncio.sleep(delay)
                try:
                    discovery = await request(store, AUTH + "/.well-known/openid-configuration")
                    url = discovery["revocation_endpoint"]
                    if not url.startswith(AUTH + "/"):
                        break
                    await request(store, url, dict(token=record["refresh_token"], token_type_hint="refresh_token", client_id=active))
                    return "Signed out of ChatGPT."
                except (KeyError, LLMError):
                    continue
            return "Signed out locally. Remote revocation unconfirmed. Check ChatGPT Settings."
        return "Signed out locally. Manage consent with your provider."
