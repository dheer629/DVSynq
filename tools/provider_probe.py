"""Explicit, tool-free inference checks. Only provider names and status go into evidence."""
import argparse
import asyncio
import json
import platform
import time
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlsplit

from dvsynq import __version__
from dvsynq.ai.agent import Agent
from dvsynq.ai.browser_auth import endpoint_ok
from dvsynq.config import PROVIDERS, Store


def permitted(provider, url):
    if provider not in ("custom", "lmstudio", "ollama"):
        return endpoint_ok(provider, url)
    parsed = urlsplit(url)
    return bool(parsed.hostname and not parsed.username and not parsed.password and
                not parsed.query and not parsed.fragment and
                (parsed.scheme == "https" or (parsed.scheme == "http" and
                 parsed.hostname in ("localhost", "127.0.0.1", "::1"))))


async def check(store, provider, live):
    profile = store.ai_profile(provider)
    url = (profile.get("base_url") or PROVIDERS[provider]).rstrip("/")
    if not permitted(provider, url):
        return "endpoint-required"
    if profile.get("auth_error"):
        return "credential-error"
    if provider not in ("custom", "lmstudio", "ollama") and not (profile.get("signed_in") or store.ai_api_key(provider)):
        return "credential-required"
    if not profile.get("model") or profile["model"] == "auto":
        return "select-model"
    if not live:
        return "configured-only"
    agent = Agent(SimpleNamespace(store=store))
    client = agent.client({"provider": provider, "model": profile["model"], "timeout": 45})
    result = await asyncio.wait_for(client.chat([{"role": "user", "content": "Reply with exactly: DVSynq OK"}]), 60)
    return "passed" if (result.get("content") or "").strip() == "DVSynq OK" else "unexpected-reply"


async def run(args):
    if args.output and args.output.exists():
        raise FileExistsError("Choose a new output filename before sending probes")
    store = Store(args.data_dir)
    results = {}
    for name in dict.fromkeys(args.providers):
        try:
            status = await check(store, name, args.live)
        except Exception as exc:
            status = "error-" + type(exc).__name__
        results[name] = status
        print(name, status, flush=True)
    browser = [p for p in results if store.ai_profile(p).get("signed_in")]
    evidence = {"browser_accounts": browser, "explicit_proxy": bool(store.settings["ai"].get("proxy")),
                "additional_ca": bool(store.settings["ai"].get("ca_file")), "version": __version__, "platform": platform.system(), "time": time.time(),
                "live": args.live, "results": results}
    if args.output:
        with args.output.open("x", encoding="utf-8") as f:
            json.dump(evidence, f, indent=2)
    return 0 if all(s == ("passed" if args.live else "configured-only") for s in results.values()) else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, help="DVSynq test profile directory")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--live", action="store_true", help="Send one fixed test prompt per selected provider. Charges may apply.")
    parser.add_argument("providers", nargs="+", choices=tuple(PROVIDERS))
    raise SystemExit(asyncio.run(run(parser.parse_args())))
