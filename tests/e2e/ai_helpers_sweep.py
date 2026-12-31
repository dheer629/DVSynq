"""AI helper validation in the real UI (Playwright + real OpenSSH host), against a local model server that speaks the
OpenAI chat-completions protocol (SSE streaming and JSON) and the Anthropic Messages protocol.

The server's answers are derived from the data DVSynq actually sends it (prompt text, attachments, tool results),
so every check proves the full path: UI helper -> agent -> provider protocol -> tool calls executed on the real host /
UI -> results fed back -> answer rendered. Only the cloud model itself is replaced (openrouter.ai is not reachable
from the CI sandbox); the real-model run is tests/e2e/run_e2e.py.

    python tests/e2e/ai_helpers_sweep.py --out ai_out      (needs tests/e2e/setup_sshd.sh first)
"""
from __future__ import annotations

import argparse
import asyncio
import io
import json
import os
os.environ.setdefault("DVSYNQ_UI", "full")   # sweeps drive the full toolbar (sudo may drop the CI env); minimal look has its own steps
import re
import shutil
import socket
import sys
import tempfile
import time
from pathlib import Path

from aiohttp import web

RUN_ID = __import__('uuid').uuid4().hex[:8]   # marker files unique per run (files left by another test user cannot be removed)
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from hold import held  # noqa: E402
from ui_sweep import PW, Sweep, evidence_shots  # noqa: E402
from dvsynq import __version__  # noqa: E402
from dvsynq.__main__ import _free_port, start_server  # noqa: E402
from dvsynq.config import CONFIG_NAME  # noqa: E402
from dvsynq.config import PROVIDER_DEFAULT_URLS  # noqa: E402

IMSI = "404451234567890"


# ====================================================================== model server ("brain")
def _text_of(content) -> str:
    if isinstance(content, str):
        return content
    out = []
    for p in content or []:
        if p.get("type") == "text":
            out.append(p.get("text", ""))
        elif p.get("type") == "tool_result":
            c = p.get("content")
            out.append(c if isinstance(c, str) else json.dumps(c))
    return "\n".join(out)


def _media(content) -> int:
    if isinstance(content, str):
        return 0
    return sum(1 for p in content or [] if p.get("type") in ("image_url", "image", "file", "document", "input_image"))


class Brain:
    def __init__(self):
        self.requests: list[dict] = []

    def normalise(self, proto: str, body: dict) -> list[dict]:
        """-> [{role, text, media}] with tool results as role 'tool' (both protocols)."""
        msgs = []
        for m in body.get("messages", []):
            if proto == "anthropic" and m["role"] == "user" and isinstance(m["content"], list) and \
                    any(p.get("type") == "tool_result" for p in m["content"]):
                for p in m["content"]:
                    if p.get("type") == "tool_result":
                        msgs.append({"role": "tool", "text": _text_of([p]), "media": 0})
                rest = [p for p in m["content"] if p.get("type") != "tool_result"]
                if rest:
                    msgs.append({"role": "user", "text": _text_of(rest), "media": _media(rest), "synthetic": True})
                continue
            msgs.append({"role": m["role"], "text": _text_of(m.get("content")), "media": _media(m.get("content"))})
        return msgs

    def decide(self, msgs: list[dict], model: str) -> dict:
        users = [i for i, m in enumerate(msgs) if m["role"] == "user" and not m.get("synthetic")
                 and not m["text"].startswith("[Image") and not m["text"].startswith("(continue")]
        qi = users[-1] if users else 0
        q = msgs[qi]["text"] if msgs else ""
        after = msgs[qi + 1:]
        k = sum(1 for m in after if m["role"] == "assistant")
        tools_txt = "\n".join(m["text"] for m in after if m["role"] == "tool")

        def steps(*seq):
            return seq[k] if k < len(seq) else {"content": "Done."}

        if "Reply with exactly: DVSynq OK" in q:
            return {"content": "DVSynq OK"}
        if "Which model server answers" in q:
            return {"content": f"LOCAL-AI-OK model={model}"}
        if q.startswith("Diagnose tab"):
            return steps({"content": "Reading the tab first.", "tool_calls": [
                {"name": "read_terminal", "arguments": {"lines": 80}},
                {"name": "search_tabs", "arguments": {"pattern": "CrashLoopBackOff|ERROR"}}]},
                {"content": "## Diagnosis\n\n| Pod | Status | Evidence |\n|---|---|---|\n| shop-web-7d9f8b6c5d-x2k4q | CrashLoopBackOff | "
                 + ("seen in read_terminal + search_tabs" if "CrashLoopBackOff" in tools_txt else "NOT FOUND in tool output") + " |\n\n"
                 "**Root cause:** the container keeps exiting - check `kubectl logs --previous`.\n\n```bash\nkubectl --context london-cluster1 -n london-shop-31 logs shop-web-7d9f8b6c5d-x2k4q --previous --tail=200\n```"})
        if q.startswith("Explain this output"):
            return {"content": "This output shows " + ("a pod in **CrashLoopBackOff**" if "CrashLoopBackOff" in q else "nothing abnormal")
                    + " and a refused connection to 10.20.30.40:8443 (EXPLAIN-OK)."}
        if "these search results" in q:
            n = len(re.findall(r"Line \d+:", q))
            return {"content": f"Analysed {n} search hits (SEARCH-AI-OK): one root cause - pod CrashLoopBackOff on ALPHA only."}
        if "filtered terminal lines" in q:
            return {"content": "Filtered lines reviewed (FILTER-AI-OK): " + ("CrashLoopBackOff present." if "CrashLoopBackOff" in q else "no problem lines.")}
        if "differences between these two terminal outputs" in q:
            return {"content": "Diff explained (DIFF-AI-OK): ALPHA pod is 0/1 CrashLoopBackOff while BRAVO is 1/1 Running."
                    if "CrashLoopBackOff" in q else "Diff explained (DIFF-AI-OK): no material differences."}
        if q.startswith("Write ONE shell command"):
            return {"content": "```bash\nkubectl --context london-cluster1 get pods -A --field-selector=status.phase!=Running\n```"}
        m = re.search(r"create marker (\w+)", q)
        if m:
            return steps({"content": "", "tool_calls": [{"name": "run_command", "arguments": {
                "command": f"touch /tmp/dt_ai_marker_{RUN_ID}_{m.group(1)} && echo MARKER_CREATED", "reason": "test marker requested by user"}}]},
                {"content": "Result: " + ("created" if "MARKER_CREATED" in tools_txt else "not created - " + tools_txt[:160])})
        if "dangerous cleanup" in q:
            return steps({"content": "", "tool_calls": [{"name": "run_command", "arguments": {
                "command": "rm -rf /tmp/dt_ai_danger_dir", "reason": "user asked for cleanup"}}]},
                {"content": "Cleanup finished: " + tools_txt[:120]})
        if "what does my screenshot say" in q:
            hits = [ln.strip() for ln in q.splitlines() if "marker" in ln.lower() or "shop-files" in ln.lower()]
            media = sum(m["media"] for m in msgs if m["role"] == "user")
            return {"content": (f"SCREENSHOT-OCR-OK (media parts: {media}): " + " | ".join(hits[:3])) if hits else "I could not read any text in the image."}
        if "attached" in q and "image" in q:
            imgs = sum(m["media"] for m in msgs if m["role"] == "user")
            return {"content": f"I received {imgs} media part(s) (MEDIA-OK). "
                    + ("The log mentions CrashLoopBackOff." if "CrashLoopBackOff" in q else "")}
        if "subscriber" in q:
            return {"content": "Masked subscriber ids arrive as pseudonyms (MASK-OK)."}
        if "move the search panel" in q:
            return steps({"content": "", "tool_calls": [{"name": "ui_action", "arguments": {"action": "dock_panel", "value": "search:right"}}]},
                         {"content": "Search results panel moved to the right dock (DOCK-AI-OK)."})
        if "reset my layout" in q:
            return steps({"content": "", "tool_calls": [{"name": "ui_action", "arguments": {"action": "reset_layout"}}]},
                         {"content": "Layout reset to default (RESET-AI-OK)."})
        if "find crash loops" in q:
            return steps({"content": "", "tool_calls": [{"name": "search_tabs", "arguments": {"pattern": "CrashLoopBackOff"}},
                                                        {"name": "text_transform", "arguments": {"op": "extract_pods", "tab": ""}}]},
                         {"content": "Crash-looping pods (FINDALL-AI-OK): " + ", ".join(sorted(set(re.findall(r"shop-[a-z-]+-[a-z0-9]{10}-[a-z0-9]{5}", tools_txt))))})
        if q.startswith("List my tunnels, diagnose"):
            ids = re.findall(r'"id":\s*"([0-9a-f]{8})"[^{}]*?"running":\s*false', tools_txt)
            if k == 0:
                return {"content": "", "tool_calls": [{"name": "list_tunnels", "arguments": {}}]}
            if k == 1:
                return {"content": "", "tool_calls": [{"name": "diagnose_tunnel", "arguments": {"id": i}} for i in ids[:2]] or []} if ids else {"content": "All tunnels are running."}
            causes = sorted(set(re.findall(r"AllowTcpForwarding|already in use|in use by", tools_txt)))
            return {"content": "Tunnel doctor (TUNNEL-AI-OK): root causes found: " + (", ".join(causes) or "none")}
        m = re.search(r"open a local tunnel on port (\d+) to (\d+) via (\S+)", q)
        if m:
            return steps({"content": "", "tool_calls": [{"name": "save_tunnel", "arguments": {
                "type": "L", "session": m.group(3), "listen_port": int(m.group(1)), "dest_host": "127.0.0.1", "dest_port": int(m.group(2)),
                "name": "ai-made-tunnel", "reason": "user asked for a local forward"}}]},
                {"content": "Tunnel " + ("started (CREATE-TUNNEL-OK)" if '"started"' in tools_txt and "error" not in tools_txt[:200].lower() else "failed: " + tools_txt[:200])})
        m = re.search(r"fix the tunnel (\w+)", q)
        if m:
            tid = m.group(1)
            if k == 0:
                return {"content": "", "tool_calls": [{"name": "diagnose_tunnel", "arguments": {"id": tid}}]}
            if k == 1:
                fx = re.search(r'"id":\s*"(use-free-local-port|set-listen-port)"', tools_txt)
                return {"content": "", "tool_calls": [{"name": "apply_tunnel_fix", "arguments": {"fix_id": fx.group(1), "id": tid,
                        "reason": "port is taken by another process; move to the free port the doctor found"}}]} if fx else {"content": "no port fix offered: " + tools_txt[:300]}
            if k == 2:
                return {"content": "", "tool_calls": [{"name": "tunnel_control", "arguments": {"id": tid, "action": "start"}}]}
            return {"content": "Fixed (FIX-AI-OK): " + tools_txt[-200:]}
        if q.startswith("Answer from my local knowledge base"):
            question = q.split("]):", 1)[1].strip() if "]):" in q else q.split(":", 1)[-1].strip()
            qw = {w for w in re.findall(r"[a-z0-9][a-z0-9._\-/]+", question.lower()) if len(w) > 2}
            if k == 0:
                return {"content": "", "tool_calls": [{"name": "kb_search", "arguments": {"query": question, "k": 4}}]}
            res = [m["text"] for m in after if m["role"] == "tool"]
            first = json.loads(res[0]) if res else {}
            hits = first.get("hits") or []
            if not hits:
                return {"content": "That is not in your local knowledge base (KB-EMPTY) - I won't guess; add the runbook and ask again."}
            if k == 1:
                return {"content": "", "tool_calls": [{"name": "kb_read", "arguments": {"doc": hits[0]["doc"], "start_line": max(1, hits[0]["line"] - 2), "lines": 14}}]}
            body = json.loads(res[-1]).get("content", "")
            lines = [ln.strip() for ln in body.splitlines() if ln.strip()]
            best = max(lines, key=lambda ln: len(qw & set(re.findall(r"[a-z0-9][a-z0-9._\-/]+", ln.lower())))) if lines else ""
            return {"content": f"From your runbook: `{best}` [{hits[0]['cite']}] (KB-RAG-OK)"}
        if "Kubernetes health sweep" in q:
            return steps({"content": "", "tool_calls": [{"name": "read_terminal", "arguments": {"lines": 60, "grep": "Running|CrashLoop|Error"}}]},
                         {"content": "| Check | Result |\n|---|---|\n| Pods not Running | " + ("1 (CrashLoopBackOff)" if "CrashLoop" in tools_txt else "0") + " |\n\n(K8S-CHIP-OK)"})
        m = re.search(r"download the remote folder (\S+) to (\S+)", q)
        if m:
            return steps({"content": "", "tool_calls": [{"name": "transfer_files", "arguments": {"direction": "download", "paths": [m.group(1)], "dest": m.group(2)}}]},
                         {"content": "Downloaded (XFER-AI-OK): " + tools_txt[:200]})
        if q.startswith("Multi-tab request for tabs"):          # DVSynq multi-tab '#' from the command bar
            ids = re.findall(r'"(t[0-9a-f]{8})"', q.split("tabs=[", 1)[1]) if "tabs=[" in q else []
            if k == 0:
                return {"content": "", "tool_calls": [{"name": "run_on_many", "arguments": {"command": "cat ~/prod/app.conf", "tabs": ids}}]}
            diff = sorted(set(re.findall(r"(order_sync=\w+|max_sessions=\d+|tls_min_version=[\d.]+)", tools_txt)))
            return {"content": f"Compared {len(ids)} tabs (MULTI-AI-OK): " + ", ".join(diff)}
        if "select the ALPHA and DELTA site tabs" in q:
            if k == 0:
                return {"content": "", "tool_calls": [{"name": "select_tabs", "arguments": {"folder": "SITES", "mode": "collect"}}]}
            if k == 1:
                return {"content": "", "tool_calls": [{"name": "run_on_many", "arguments": {"command": "grep -E 'role|order_sync' ~/prod/app.conf", "selected": True}}]}
            return {"content": "Selected and compared (SELECT-AI-OK): " + ", ".join(sorted(set(re.findall(r"role=[\w-]+", tools_txt))))}
        if "Why are my Kubernetes pods restarting" in q:      # dvsynq ask (CLI): answer derived from the real k8s_health output
            if k == 0:
                return {"content": "", "tool_calls": [{"name": "k8s_health", "arguments": {"namespace": "prod-demo"}}]}
            pods = sorted(set(re.findall(r"(?:\\n|^|\")\s*([a-z0-9][a-z0-9.-]*)\s+\d+/\d+\s+(?:CrashLoopBackOff|Error)", tools_txt)))
            return {"content": "Restarting pods (CLI-ASK-OK): " + (", ".join(pods) or "none found in k8s_health output")}
        if "Find certificates expiring in 30 days" in q:
            if k == 0:
                return {"content": "", "tool_calls": [{"name": "run_command", "arguments": {"command":
                        "for f in /home/opsuser/certs/*.crt; do echo \"$f $(openssl x509 -enddate -noout -in $f | cut -d= -f2) "
                        "$(openssl x509 -checkend 2592000 -noout -in $f >/dev/null && echo OK || echo EXPIRING)\"; done", "reason": "read-only certificate check"}}]}
            exp = [m for m, st in re.findall(r"(/home/opsuser/certs/[\w.-]+\.crt)[^\\\n]*?(OK|EXPIRING)", tools_txt) if st == "EXPIRING"]
            return {"content": "Certificates expiring within 30 days (CERTS-OK): " + (", ".join(exp) or "none")}
        if "slow essay" in q:
            return {"content": " ".join(f"word{i}" for i in range(400)), "slow": True}
        return {"content": "OK: " + q[:80]}

    # ---------------------------------------------------------------- HTTP handlers
    async def openai(self, req: web.Request):
        body = await req.json()
        self.requests.append({"proto": "openai", "path": req.path, "headers": dict(req.headers), "body": body})
        msgs = self.normalise("openai", body)
        if "noimg" in body.get("model", "") and any(m["media"] for m in msgs):
            return web.json_response({"error": {"message": "No endpoints found that support image input"}}, status=404)
        step = self.decide(msgs, body.get("model", ""))
        if body.get("stream"):
            resp = web.StreamResponse(headers={"Content-Type": "text/event-stream"})
            await resp.prepare(req)
            for w in re.findall(r"\S+\s*", step.get("content") or ""):
                await resp.write(b"data: " + json.dumps({"choices": [{"delta": {"content": w}}]}).encode() + b"\n\n")
                if step.get("slow"):
                    await asyncio.sleep(0.05)
            for i, tc in enumerate(step.get("tool_calls", [])):
                await resp.write(b"data: " + json.dumps({"choices": [{"delta": {"tool_calls": [
                    {"index": i, "id": f"call_{len(self.requests)}_{i}", "function": {"name": tc["name"], "arguments": json.dumps(tc["arguments"])}}]}}]}).encode() + b"\n\n")
            await resp.write(b"data: " + json.dumps({"choices": [{"delta": {}, "finish_reason": "tool_calls" if step.get("tool_calls") else "stop"}],
                                                     "usage": {"prompt_tokens": 100, "completion_tokens": 20}}).encode() + b"\n\n")
            await resp.write(b"data: [DONE]\n\n")
            return resp
        msg = {"role": "assistant", "content": step.get("content", "")}
        if step.get("tool_calls"):
            msg["tool_calls"] = [{"id": f"call_{len(self.requests)}_{i}", "type": "function",
                                  "function": {"name": t["name"], "arguments": json.dumps(t["arguments"])}} for i, t in enumerate(step["tool_calls"])]
        return web.json_response({"choices": [{"message": msg, "finish_reason": "tool_calls" if step.get("tool_calls") else "stop"}],
                                  "usage": {"prompt_tokens": 100, "completion_tokens": 20}})

    async def anthropic(self, req: web.Request):
        body = await req.json()
        self.requests.append({"proto": "anthropic", "path": req.path, "headers": dict(req.headers), "body": body})
        step = self.decide(self.normalise("anthropic", body), body.get("model", ""))
        content = [{"type": "text", "text": step["content"]}] if step.get("content") else []
        for i, tc in enumerate(step.get("tool_calls", [])):
            content.append({"type": "tool_use", "id": f"toolu_{len(self.requests)}_{i}", "name": tc["name"], "input": tc["arguments"]})
        return web.json_response({"id": "msg", "type": "message", "role": "assistant", "content": content,
                                  "stop_reason": "tool_use" if step.get("tool_calls") else "end_turn", "usage": {"input_tokens": 100, "output_tokens": 20}})

    async def models(self, req):
        return web.json_response({"data": [{"id": "test/model-vision", "architecture": {"input_modalities": ["text", "image"]}},
                                           {"id": "test/model-noimg:free"}]})


def banner_port_busy(port: int) -> bool:
    x = socket.socket()
    try:
        x.bind(("127.0.0.1", port))
        return False
    except OSError:
        return True
    finally:
        x.close()


async def start_brain():
    b = Brain()
    app = web.Application(client_max_size=64 * 1024 * 1024)
    app.router.add_post("/v1/chat/completions", b.openai)
    app.router.add_post("/v1/messages", b.anthropic)
    app.router.add_get("/v1/models", b.models)
    r = web.AppRunner(app)
    await r.setup()
    site = web.TCPSite(r, "127.0.0.1", 0)
    await site.start()
    return b, r, f"http://127.0.0.1:{site._server.sockets[0].getsockname()[1]}/v1"


# ====================================================================== sweep
async def run(out: Path):
    from playwright.async_api import async_playwright
    brain, brunner, burl = await start_brain()
    data = Path(tempfile.mkdtemp(prefix="dt_ai_"))
    W = Sweep(out)
    loop = asyncio.get_running_loop()
    core, link, _, stop = await loop.run_in_executor(None, start_server, _free_port(), str(data))
    W.core, W.base = core, link.split("/?")[0]
    st = core.store
    for n in ("ALPHA-k8s1", "BRAVO-k8s1"):
        st.upsert_session({"name": n, "host": "127.0.0.1", "port": 2222, "username": "opsuser", "auth": "password", "save_password": True}, PW)

    def set_ai(provider, model="test/model-vision", **kw):
        ai = {"provider": provider, "base_url": burl, "model": model, "stream": kw.pop("stream", True)}
        ai.update(kw)
        st.update_settings({"ai": ai})
        if provider not in ("ollama", "lmstudio", "custom"):
            st.secrets.set("ai_key:" + provider, f"test-key-{provider}")

    async def reload_settings():
        await W.js("reloadState && reloadState()")
        await pg.wait_for_timeout(300)

    async def n_answers():
        return await W.js("document.querySelectorAll('#agent-log .answer, #agent-log .approval').length")

    async def ask_ui(text, timeout=60):
        before = await n_answers()
        await pg.fill("#agent-input", text)
        await pg.click("#agent-send")
        return await wait_done(timeout, before)

    async def wait_done(timeout=60, before=None):
        """Wait until a NEW answer/approval card exists (attachments are uploaded + OCR'd before the agent starts)
        and the agent run is finished."""
        end = time.time() + timeout
        await pg.wait_for_timeout(300)
        while time.time() < end:
            fresh = before is None or await n_answers() > before
            if fresh and (not core.agent.task or core.agent.task.done()):
                await pg.wait_for_timeout(400)
                return True
            await asyncio.sleep(0.2)
        return False

    async def ask_ui_noWait(text):
        await pg.fill("#agent-input", text)
        await pg.click("#agent-send")

    def free_port():
        x = socket.socket(); x.bind(("127.0.0.1", 0)); n = x.getsockname()[1]; x.close()
        return n

    async def last_answer():
        return await W.js("(()=>{const a=[...document.querySelectorAll('#agent-log .msg.ai, #agent-log .answer')];return a.length?a[a.length-1].innerText:''})()")

    def last_req(proto=None):
        rs = [r for r in brain.requests if not proto or r["proto"] == proto]
        return rs[-1] if rs else {}

    chrome = os.environ.get("E2E_CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
    errors: list[str] = []
    S = W.chk
    async with async_playwright() as p:
        b = await (p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch())
        ctx = await held(await b.new_context(viewport={"width": 1600, "height": 940}, accept_downloads=True))
        await ctx.grant_permissions(["clipboard-read", "clipboard-write"])
        pg = await ctx.new_page()
        W.pg = pg
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.on("dialog", lambda d: asyncio.ensure_future(d.accept()))
        set_ai("openrouter", mode="ask")

        async def s_boot(r):
            await pg.goto(link)
            await pg.wait_for_timeout(1000)
            tabs = []
            for n, pod in (("ALPHA-k8s1", "shop-web-7d9f8b6c5d-x2k4q 0/1 CrashLoopBackOff 12 3h"), ("BRAVO-k8s1", "shop-web-5c6b7d8e9f-p9z8y 1/1 Running 0 3h")):
                await pg.evaluate("expandAllSessions()")
                await pg.dblclick(f"#sess-tree >> text={n}")
                await pg.wait_for_timeout(500)
                tid = await W.active()
                ok = await W.wait_status(tid)
                tabs.append(tid)
                await W.type_term(f"printf 'NAME READY STATUS RESTARTS AGE\\nshop-metrics-0 2/2 Running 0 5d\\n{pod}\\n2026-12-16 ERROR connection refused to 10.20.30.40:8443\\nAI_%s\\n' READY\r")
                await W.wait_text(tid, "AI_READY")
                S(r, f"{n}: real SSH tab connected with sample output", ok)
            W.t1, W.t2 = tabs
            await W.js(f"activate('{W.t1}')")
            await W.js("showPanel('agent')")
        await W.step("Two real SSH tabs (ALPHA / BRAVO) with pod output", s_boot)

        # ------------------------------------------------------------ provider matrix
        provs = [p for p in PROVIDER_DEFAULT_URLS]

        async def s_matrix(r):
            res = {}
            for prov in provs:
                brain.requests.clear()
                set_ai(prov, stream=False)
                rr = await (await pg.request.post(W.base + "/api/ai/test", headers={"X-DT-Token": core.token})).json()
                q = last_req()
                h = {k.lower(): v for k, v in q.get("headers", {}).items()}
                if prov == "anthropic":
                    auth = h.get("x-api-key") == "test-key-anthropic" and h.get("anthropic-version") == "2023-06-01" and q.get("path") == "/v1/messages"
                elif prov == "azure":
                    auth = h.get("api-key") == "test-key-azure" and "authorization" not in h
                elif prov in ("ollama", "lmstudio", "custom"):
                    auth = "authorization" not in h
                else:
                    auth = h.get("authorization") == f"Bearer test-key-{prov}"
                extra = (h.get("x-title") == "DVSynq" and "http-referer" in h) if prov == "openrouter" else True
                res[prov] = bool(rr.get("ok") and rr.get("reply") == "DVSynq OK" and auth and extra)
                S(r, f"{prov}: Test connection OK, correct protocol + auth header", res[prov], {"reply": rr, "path": q.get("path"), "auth_keys": [k for k in h if k in ("authorization", "api-key", "x-api-key")]})
            set_ai("openrouter", mode="ask")
            await reload_settings()
            await W.js("settingsDlg()")
            await pg.wait_for_timeout(400)
            await pg.click(".mtabs [data-mt=ai]")
            S(r, f"all {len(provs)} providers listed in Settings", await W.js("document.querySelectorAll('#a-prov option').length") >= len(provs))
        await W.step(f"Provider matrix: {len(PROVIDER_DEFAULT_URLS)} providers, Test connection + auth headers", s_matrix)
        await W.close_modal()

        # ------------------------------------------------------------ helpers wired to the UI
        async def s_diagnose(r):
            brain.requests.clear()
            set_ai("openrouter", stream=True, mode="ask")
            await reload_settings()
            await W.js(f"activate('{W.t1}')")
            await pg.click("#hb-aidiag")
            S(r, "agent run finished", await wait_done(40))
            ans = await last_answer()
            S(r, "tools ran on the real tab (read_terminal + search_tabs)", "seen in read_terminal + search_tabs" in ans, ans[:300])
            tc = [t.get("function", {}).get("name") for q in brain.requests for m in q["body"]["messages"] if m["role"] == "assistant" for t in (m.get("tool_calls") or [])]
            S(r, "streaming (SSE) requests used", all(q["body"].get("stream") for q in brain.requests), len(brain.requests))
            S(r, "tool calls round-tripped to the model", "read_terminal" in tc and "search_tabs" in tc, tc)
            S(r, "search_tabs opened the Search results panel", await W.js("panelVisible('search') && S.searches.length > 0"))
            S(r, "answer rendered as table + code block with Run/Copy", await W.js("!!document.querySelector('#agent-log table') && !!document.querySelector('#agent-log pre [data-cb=run], #agent-log [data-cb=run]')"))
        await W.step("AI helper ✦🩺 Diagnose tab (OpenRouter, streaming, ask mode)", s_diagnose)

        async def s_explain(r):
            set_ai("openai", stream=False, mode="ask")
            await reload_settings()
            await W.js(f"activate('{W.t1}')")
            await W.js("(()=>{const t=S.tabs.get(S.active);t.term.selectAll()})()")
            await pg.click("#hb-explain")
            S(r, "run finished", await wait_done())
            S(r, "selection sent and explained", "CrashLoopBackOff" in await last_answer() and "EXPLAIN-OK" in await last_answer(), await last_answer())
            S(r, "non-streaming JSON request (OpenAI)", last_req()["body"].get("stream") in (None, False) and last_req()["path"] == "/v1/chat/completions")
        await W.step("AI helper ✦? Explain selection (OpenAI, JSON mode)", s_explain)

        async def s_results_ai(r):
            set_ai("anthropic", model="claude-test", mode="ask")
            await reload_settings()
            await pg.fill("#hb-q", "CrashLoopBackOff|ERROR")
            await W.js("findOpts.regex=true; findOpts.scope='all'")
            await pg.click("#hb-findall")
            await pg.wait_for_timeout(300)
            await pg.click("#hb-aifind")
            S(r, "run finished", await wait_done())
            q = last_req("anthropic")
            S(r, "Anthropic Messages protocol used", q.get("path") == "/v1/messages" and "system" in q["body"])
            S(r, "search hits sent and analysed", "SEARCH-AI-OK" in await last_answer() and "Analysed 0" not in await last_answer(), await last_answer())
        await W.step("AI helper ✦🔎 Analyse search results (Anthropic)", s_results_ai)

        async def s_filter_cmp_ai(r):
            set_ai("azure", mode="ask", stream=False)
            await reload_settings()
            m = await W.js("(filterDlg({q:'CrashLoop|ERROR'}), 1)")
            await pg.wait_for_timeout(300)
            await pg.click(".overlay .mf >> text=Ask AI")
            S(r, "Filter -> Ask AI finished", await wait_done())
            S(r, "filtered lines analysed", "FILTER-AI-OK" in await last_answer() and "CrashLoopBackOff present" in await last_answer(), await last_answer())
            S(r, "Azure api-key header", {k.lower(): v for k, v in last_req()["headers"].items()}.get("api-key") == "test-key-azure", m)
            await W.js("compareDlg()")
            await pg.wait_for_timeout(300)
            await pg.select_option("#cp-a", W.t1)
            await pg.select_option("#cp-b", W.t2)
            await pg.click(".overlay .mf >> text=Ask AI to explain")
            S(r, "Compare -> Ask AI finished", await wait_done())
            S(r, "diff explained", "DIFF-AI-OK" in await last_answer() and "0/1 CrashLoopBackOff" in await last_answer(), await last_answer())
        await W.step("AI helpers in Filter lines + Compare tabs (Azure OpenAI)", s_filter_cmp_ai)

        async def s_nl2cmd(r):
            set_ai("ollama", model="llama3.1", mode="ask")
            await reload_settings()
            await pg.fill("#cmd-input", "# list pods that are not running on alpha k8s1")
            await pg.press("#cmd-input", "Enter")
            S(r, "run finished", await wait_done())
            await pg.wait_for_timeout(400)
            v = await pg.input_value("#cmd-input")
            S(r, "command bar filled with the generated literal command (not executed)", v.startswith("kubectl --context london-cluster1 get pods"), v)
            S(r, "local provider (Ollama) needs no API key", "authorization" not in {k.lower() for k in last_req()["headers"]})
            await pg.fill("#cmd-input", "")
        await W.step("AI helper # natural language -> command (Ollama, no key)", s_nl2cmd)

        # ------------------------------------------------------------ approval modes
        async def on_core(coro):   # the app runs its own event loop in a thread
            return await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(coro, core.tabs.loop))

        async def marker_exists(name):
            return (await on_core(core.tabs.exec(core.tabs.get(W.t1), f"test -e /tmp/dt_ai_marker_{RUN_ID}_{name} && echo YES || echo NO")))["stdout"].strip() == "YES"

        async def s_modes(r):
            set_ai("openrouter", stream=True)
            await reload_settings()
            await W.js(f"activate('{W.t1}')")
            await on_core(core.tabs.exec(core.tabs.get(W.t1), f"rm -f /tmp/dt_ai_marker_{RUN_ID}_*"))
            # readonly
            await pg.select_option("#agent-mode", "readonly"); await pg.wait_for_timeout(300)
            await ask_ui("create marker ro")
            S(r, "readonly: write command denied, nothing changed", not await marker_exists("ro") and "not created" in await last_answer(), await last_answer())
            # ask -> reject
            await pg.select_option("#agent-mode", "ask"); await pg.wait_for_timeout(300)
            await pg.fill("#agent-input", "create marker rej"); await pg.click("#agent-send")
            await pg.wait_for_selector(".approval [data-ok='0']", timeout=15000)
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_approval_card.png"))
            S(r, "ask: approval card shows command + reason", f"touch /tmp/dt_ai_marker_{RUN_ID}_rej" in await pg.inner_text(".approval") and "test marker" in await pg.inner_text(".approval"))
            await pg.click(".approval [data-ok='0']")
            await wait_done()
            S(r, "ask + Reject: command not run", not await marker_exists("rej"))
            # ask -> approve
            await pg.fill("#agent-input", "create marker app"); await pg.click("#agent-send")
            await pg.wait_for_selector(".approval [data-ok='1']", timeout=15000)
            await pg.click(".approval [data-ok='1']")
            await wait_done()
            S(r, "ask + Approve: command ran on the real host", await marker_exists("app") and "created" in await last_answer())
            # auto
            await pg.select_option("#agent-mode", "auto"); await pg.wait_for_timeout(300)
            await ask_ui_noWait("create marker auto")
            await pg.wait_for_selector(".approval [data-ok='1']", timeout=15000)
            S(r, "auto: command waits for approval", not await marker_exists("auto"))
            await pg.click(".approval [data-ok='1']")
            await wait_done()
            S(r, "auto: approved command ran", await marker_exists("auto"))
            # dangerous still asks in auto
            await pg.fill("#agent-input", "do the dangerous cleanup"); await pg.click("#agent-send")
            await pg.wait_for_selector(".approval.dangerous [data-ok='0']", timeout=15000)
            S(r, "auto: dangerous command (rm -rf) STILL needs approval + impact warning", "Dangerous" in await pg.inner_text(".approval.dangerous"))
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}b_dangerous_card.png"))
            await pg.click(".approval [data-ok='0']")
            await wait_done()
            await pg.select_option("#agent-mode", "ask")
        await W.step("Approval modes: readonly / ask (reject + approve) / auto / dangerous", s_modes)

        # ------------------------------------------------------------ attachments + media fallback + masking
        async def s_attach(r):
            from PIL import Image
            set_ai("openrouter", stream=True, mode="ask")
            await reload_settings()
            buf = io.BytesIO(); Image.new("RGB", (120, 60), (200, 30, 30)).save(buf, "PNG")
            att = out / "fixtures_ai"; att.mkdir(exist_ok=True)
            (att / "error.png").write_bytes(buf.getvalue())
            (att / "pod.log").write_text("2026-12-16T05:00:00Z ERROR pod CrashLoopBackOff\n", encoding="utf-8")
            await pg.set_input_files("#agent-file", [str(att / "error.png"), str(att / "pod.log")])
            await pg.wait_for_timeout(300)
            await ask_ui("I attached an image and a log - what do you see?")
            S(r, "image + log sent as multimodal parts", "MEDIA-OK" in await last_answer() and "received 0" not in await last_answer(), await last_answer())
            parts = [p.get("type") for p in brain.requests[-1]["body"]["messages"][-1]["content"]] if isinstance(brain.requests[-1]["body"]["messages"][-1]["content"], list) else []
            S(r, "request carried image_url part", "image_url" in parts, parts)
            # model without vision -> automatic retry without media
            set_ai("openrouter", model="test/model-noimg:free", stream=True)
            await reload_settings()
            await pg.set_input_files("#agent-file", [str(att / "error.png")])
            await pg.wait_for_timeout(300)
            await ask_ui("I attached an image again - what do you see?")
            S(r, "text-only model: auto-retried without the image, still answered", "MEDIA-OK" in await last_answer(), await last_answer())
        await W.step("Attachments (image + log) and text-only model fallback", s_attach)

        async def s_mask(r):
            set_ai("openrouter", stream=True, mode="ask", mask=True)
            await reload_settings()
            await ask_ui(f"subscriber imsi={IMSI} keeps failing attach (log: 2026-12-16 attach reject IMSI: {IMSI})")
            sent = json.dumps(brain.requests[-1]["body"])
            S(r, "privacy ON: IMSI never leaves the PC (pseudonymised)", IMSI not in sent)
            set_ai("openrouter", mask=False)
            await reload_settings()
            await ask_ui(f"subscriber imsi={IMSI} keeps failing attach (masking off)")
            S(r, "privacy OFF: sent as typed", IMSI in json.dumps(brain.requests[-1]["body"]))
            set_ai("openrouter", mask=True)
        await W.step("Privacy masking on / off", s_mask)

        # ------------------------------------------------------------ agent drives the UI + tool belt
        async def s_ui_driving(r):
            await reload_settings()
            await ask_ui("please find crash loops in all my tabs")
            S(r, "search_tabs + text_transform tools answer from real tab data", "shop-web-7d9f8b6c5d-x2k4q" in await last_answer() and "FINDALL-AI-OK" in await last_answer(), await last_answer())
            S(r, "agent opened Find-all results for the user", await W.js("S.searches[0] && S.searches[0].q") == "CrashLoopBackOff")
            await ask_ui("move the search panel to the right")
            await pg.wait_for_timeout(400)
            S(r, "agent docked Search results on the right", await W.js("findPanel('search').dock") == "right")
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_agent_docked_panel.png"))
            await ask_ui("reset my layout please")
            await pg.wait_for_timeout(500)
            S(r, "agent reset the window layout", await W.js("findPanel('search').where") == "closed" and "RESET-AI-OK" in await last_answer())
            await W.js("showPanel('agent')")
        await W.step("Agent drives the UI: find in all tabs, dock panel, reset layout", s_ui_driving)

        async def s_chips(r):
            await pg.click("#agent-quick >> text=K8s health")
            S(r, "K8s health chip runs a sweep and renders a table", await wait_done() and "K8S-CHIP-OK" in await last_answer())
            await W.js("document.querySelector('#agent-reset').click()")
            await pg.wait_for_timeout(300)
            S(r, "New conversation clears the chat", await W.js("document.querySelectorAll('#agent-log .msg.user').length") == 0)
        await W.step("Quick chips + new conversation", s_chips)

        async def s_conv(r):
            await ask_ui("hello history test")
            await pg.click("#agent-history"); await pg.wait_for_timeout(500)
            S(r, "conversation history lists past chats", await pg.is_visible(".overlay >> text=hello history test"))
            await W.close_modal()
            await pg.click("#agent-export"); await pg.wait_for_timeout(200)
            await pg.click("#ctxmenu >> text=Markdown")
            t = await pg.wait_for_selector(".toast:has-text('Saved:')", timeout=10000)
            p2 = Path((await t.inner_text()).split("Saved: ", 1)[1].rsplit(" open", 1)[0].strip())
            S(r, "chat saved straight to the Downloads folder", "hello history test" in p2.read_text(encoding="utf-8"), p2)
            p2.unlink()
            # Stop mid-stream
            await pg.fill("#agent-input", "write me a slow essay"); await pg.click("#agent-send")
            await pg.wait_for_timeout(1200)
            await pg.click("#agent-stop")
            done = await wait_done(10)
            words = len(re.findall(r"word\d+", await last_answer()))
            S(r, "Stop interrupts streaming", done and words < 400, words)
        await W.step("Conversation history, export, Stop", s_conv)

        # ------------------------------------------------------------ AI tunnel helpers
        def banner(port):
            try:
                c = socket.create_connection(("127.0.0.1", port), timeout=4)
                d = c.recv(64)
                c.close()
                return d.decode("latin-1")
            except OSError as e:
                return str(e)

        async def s_tunnel_ai(r):
            set_ai("openrouter", stream=True, mode="ask")
            await reload_settings()
            st.upsert_session({"name": "CHARLIE-hardened", "host": "127.0.0.1", "port": 2223, "username": "opsuser", "auth": "password", "save_password": True}, PW)
            hard = core.tunnels.upsert({"name": "charlie-kube-api", "type": "L", "session": st.find_session("CHARLIE-hardened")["id"],
                                        "listen_host": "127.0.0.1", "listen_port": free_port(), "dest_host": "127.0.0.1", "dest_port": 22})
            W.busy = socket.socket(); W.busy.bind(("127.0.0.1", 0)); W.busy.listen(1)
            clash = core.tunnels.upsert({"name": "alpha-db-clash", "type": "L", "session": st.find_session("ALPHA-k8s1")["id"],
                                         "listen_host": "127.0.0.1", "listen_port": W.busy.getsockname()[1], "dest_host": "127.0.0.1", "dest_port": 2222})
            W.clash_id = clash["id"]
            await W.js("refreshTunnels()")
            await W.js(f"openSession('{st.find_session('CHARLIE-hardened')['id']}')")
            for _ in range(60):
                if any(t.title == "CHARLIE-hardened" and t.status == "connected" for t in core.tabs.tabs.values()):
                    break
                await asyncio.sleep(0.25)
            await pg.click("#agent-quick >> text=Tunnel doctor")
            asked = []
            for _ in range(2):
                await pg.wait_for_selector(".approval [data-ok='1']", timeout=30000)
                asked.append(await pg.inner_text(".approval"))
                await pg.screenshot(path=str(W.shots / f"S{W.n:02d}_doctor_card{len(asked)}.png"))
                await pg.click(".approval [data-ok='1']:not([data-scope])")
                await pg.wait_for_timeout(700)
            S(r, "the server checks are shown on a card with their tab before they run", any("CHARLIE-hardened" in x for x in asked) and all("Will run in" in x for x in asked), asked)
            S(r, "Tunnel doctor chip: run finished", await wait_done(60))
            ans = await last_answer()
            S(r, "agent listed tunnels and ran the Tunnel Doctor on the failing ones", "TUNNEL-AI-OK" in ans, ans)
            S(r, "root cause AllowTcpForwarding found on the hardened sshd (real probe)", "AllowTcpForwarding" in ans, ans)
            S(r, "port conflict found for the clashing tunnel", "in use" in ans, ans)
            calls = [t.get("function", {}).get("name") for q in brain.requests for m in q["body"]["messages"] if m["role"] == "assistant" for t in (m.get("tool_calls") or [])]
            S(r, "tool chain list_tunnels -> diagnose_tunnel", "list_tunnels" in calls and "diagnose_tunnel" in calls, calls)
            assert hard
        await W.step("AI helper: Tunnel doctor chip (real sshd probe, port conflict)", s_tunnel_ai)

        async def s_tunnel_fix_ai(r):
            await ask_ui_noWait(f"please fix the tunnel {W.clash_id}")
            await pg.wait_for_selector(".approval [data-ok='1']", timeout=30000)
            await pg.click(".approval [data-ok='1']")                    # the read-only server checks
            await pg.wait_for_selector(".approval :text('fix')", timeout=30000)
            card = await pg.inner_text(".approval")
            S(r, "fix needs approval and shows what it changes", "apply_tunnel_fix" in card or "fix" in card.lower(), card[:300])
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_fix_approval.png"))
            await pg.click(".approval [data-ok='1']")
            for _ in range(3):   # tunnel_control start is a write too
                try:
                    await pg.wait_for_selector(".approval [data-ok='1']", timeout=6000)
                    await pg.click(".approval [data-ok='1']")
                except Exception:
                    break
            S(r, "run finished", await wait_done(60))
            t = next(x for x in core.tunnels.list() if x["id"] == W.clash_id)
            S(r, "tunnel moved to a free port and running", t["running"] and t["listen_port"] != W.busy.getsockname()[1], t)
            S(r, "real traffic through the fixed tunnel (sshd banner)", banner(t["listen_port"]).startswith("SSH-2.0"), banner(t["listen_port"]))
            W.busy.close()
        await W.step("AI helper: apply the Tunnel Doctor fix after approval", s_tunnel_fix_ai)

        async def s_tunnel_create_ai(r):
            lp = free_port()
            await ask_ui_noWait(f"open a local tunnel on port {lp} to 2222 via ALPHA-k8s1")
            await pg.wait_for_selector(".approval [data-ok='1']", timeout=30000)
            S(r, "creating a tunnel asks first (ask mode)", "save_tunnel" in await pg.inner_text(".approval") or "tunnel" in (await pg.inner_text(".approval")).lower())
            await pg.click(".approval [data-ok='1']")
            S(r, "run finished", await wait_done(60))
            S(r, "agent created + started the tunnel", "CREATE-TUNNEL-OK" in await last_answer(), await last_answer())
            S(r, "real sshd banner through the AI-made tunnel", banner(lp).startswith("SSH-2.0"), banner(lp))
            await pg.click("[data-side=tunnels]")
            await W.js("refreshTunnels()")
            await pg.wait_for_timeout(500)
            S(r, "Tunnels panel shows it running", "ai-made-tunnel" in await pg.inner_text("#tunnel-list"))
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_tunnels_panel.png"))
            await W.js("showPanel('agent')")
        await W.step("AI helper: create a tunnel from a sentence", s_tunnel_create_ai)

        async def s_local_and_custom_ai(r):
            from dvsynq.config import LOCAL_AI_PORTS
            port = next((p for p in (4891, 9997, 1337, 5001) if not banner_port_busy(p)), None)
            if port is None:
                r["note"] = "no free local-AI port"
                return
            site = web.TCPSite(brunner, "127.0.0.1", port)       # the same scripted model, as a server "running on this PC"
            await site.start()
            try:
                await W.js("settingsDlg()")
                await pg.wait_for_timeout(300)
                await pg.click(".modal [data-mt=ai]")
                await pg.click("#a-local")
                await pg.wait_for_selector("#la-res .card", timeout=15000)
                card = await pg.inner_text("#la-res")
                S(r, f"Find local AI: {LOCAL_AI_PORTS[port]} on port {port} found with its models", LOCAL_AI_PORTS[port] in card and "2 model(s)" in card, card)
                await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_find_local_ai.png"))
                await pg.select_option("#la-res select", "test/model-vision")
                await pg.click("#la-res [data-add='0']")
                await pg.wait_for_timeout(600)
                pv = await pg.input_value("#a-prov")
                S(r, "Use this: the local server is saved and selected as the provider", pv.startswith("custom:") and st.settings["ai"]["provider"] == pv, pv)
                S(r, "shown as a local model server, URL from the custom API", "Local model server" in await pg.inner_text("#a-hint")
                  and await pg.input_value("#a-url") == f"http://127.0.0.1:{port}/v1")
                await pg.click("#a-test")
                await pg.wait_for_function("(t => t.length > 3 && !t.startsWith('Testing'))(document.querySelector('#a-testres').textContent)", timeout=20000)
                S(r, "Test connection works against the local server", "Connected" in await pg.inner_text("#a-testres"), await pg.inner_text("#a-testres"))
                await pg.screenshot(path=str(W.shots / f"S{W.n:02d}b_local_ai_selected.png"))
                await pg.click(".modal .mf .btn.primary")
                await pg.wait_for_timeout(500)
                n0 = len(brain.requests)
                S(r, "run finished", await ask_ui("Which model server answers?"))
                ans = await last_answer()
                req = brain.requests[-1] if len(brain.requests) > n0 else {}
                S(r, "Brain answered through the local server", "LOCAL-AI-OK model=test/model-vision" in ans, ans)
                S(r, "request went to the local port without any key", f":{port}" in req.get("headers", {}).get("Host", "")
                  and "Authorization" not in req.get("headers", {}), req.get("headers", {}).get("Host"))
                S(r, "status bar names the local server", "🖥" in await pg.inner_text("#st-ai"), await pg.inner_text("#st-ai"))

                await W.js("settingsDlg()")
                await pg.wait_for_timeout(300)
                await pg.click(".modal [data-mt=ai]")
                await pg.click("#a-cadd")
                await pg.fill("#ca-name", "Company AI gateway")
                await pg.fill("#ca-url", burl)
                await pg.select_option("#ca-auth", "header")
                await pg.fill("#ca-hname", "X-Gateway-Key")
                await pg.fill("#ca-key", "gw-key-123")
                await pg.fill("#ca-headers", "X-Tenant: ops-team")
                await pg.fill("#ca-model", "test/model-vision")
                await pg.click("#ca-test")
                await pg.wait_for_function("(t => t.length > 3 && !t.startsWith('Testing'))(document.querySelector('#ca-res').textContent)", timeout=20000)
                S(r, "custom API: Test connection with a named key header", "Connected" in await pg.inner_text("#ca-res"), await pg.inner_text("#ca-res"))
                hdr = brain.requests[-1]["headers"]
                S(r, "key sent in X-Gateway-Key, extra header X-Tenant, no Bearer", hdr.get("X-Gateway-Key") == "gw-key-123"
                  and hdr.get("X-Tenant") == "ops-team" and "Authorization" not in hdr)
                await pg.screenshot(path=str(W.shots / f"S{W.n:02d}c_custom_api.png"))
                await pg.click("#modal-root .overlay:last-child .mf .btn.primary")
                await pg.wait_for_timeout(600)
                pv = await pg.input_value("#a-prov")
                opts = await W.js("[...document.querySelectorAll('#a-prov option')].map(o=>o.textContent)")
                S(r, "Save and use: gateway selected; both custom APIs listed with the built-in providers",
                  st.settings["ai"]["provider"] == pv and any("Company AI gateway" in o for o in opts) and any("GPT4All" in o for o in opts) and "openrouter" in opts, opts)
                S(r, "key kept in the vault, not in settings.json", st.ai_api_key(pv) == "gw-key-123"
                  and all("gw-key-123" not in f.read_text(encoding="utf-8", errors="ignore") for f in [core.store.root / CONFIG_NAME]))
                await pg.click(".modal .mf .btn.primary")
                await pg.wait_for_timeout(400)
                S(r, "run finished", await ask_ui("Which model server answers?"))
                S(r, "Brain answered through the gateway", "LOCAL-AI-OK" in await last_answer() and brain.requests[-1]["headers"].get("X-Gateway-Key") == "gw-key-123")
            finally:
                await site.stop()
                set_ai("openrouter", stream=True)
        await W.step("Custom AI APIs and locally running AI (find, test, use)", s_local_and_custom_ai)

        async def s_company_sso_ai(r):
            sys.path.insert(0, str(ROOT / "tests"))
            import webbrowser

            from test_custom_ai_sso import IdP, browser as user_browser
            idp = await IdP().start()
            rport = free_port()
            orig = webbrowser.open
            webbrowser.open = lambda u: asyncio.run_coroutine_threadsafe(user_browser(u), core.loop) and True   # the user's browser
            try:
                await W.js("settingsDlg()")
                await pg.wait_for_timeout(300)
                await pg.click(".modal [data-mt=ai]")
                await pg.click("#a-cadd")
                await pg.fill("#ca-name", "Company AI")
                await pg.fill("#ca-url", burl)
                await pg.select_option("#ca-src", "sso")
                S(r, "Credentials: browser sign-in shows the SSO fields and hides the API key",
                  await pg.is_visible("#ca-iss") and not await pg.is_visible("#ca-key"))
                await pg.fill("#ca-iss", idp.issuer)
                await pg.fill("#ca-cid", "app-123")
                await pg.fill("#ca-scopes", "openid profile offline_access api://company-ai/.default")
                await pg.fill("#ca-redir", f"http://localhost:{rport}/callback")
                await pg.fill("#ca-model", "test/model-vision")
                await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_company_sso_form.png"))
                await pg.click("#modal-root .overlay:last-child .mf .btn.primary")         # Save and use -> straight to Sign in
                await pg.wait_for_function("(e => e && /Signed in as/.test(e.textContent))(document.querySelector('#ca-ssost'))", timeout=30000)
                S(r, "Sign in: browser round trip with PKCE on the registered redirect port", idp.authorize_args.get("redirect_uri") == f"http://localhost:{rport}/callback"
                  and idp.authorize_args.get("code_challenge_method") == "S256" and "api://company-ai/.default" in idp.authorize_args.get("scope", ""))
                S(r, "dialog shows the signed-in user", "ops.engineer@example.com" in await pg.inner_text("#ca-ssost"), await pg.inner_text("#ca-ssost"))
                await pg.screenshot(path=str(W.shots / f"S{W.n:02d}b_company_sso_signed_in.png"))
                await pg.click("#modal-root .overlay:last-child [data-close]")
                await pg.wait_for_timeout(300)
                pv = await pg.input_value("#a-prov")
                S(r, "Company AI selected; key box explains browser sign-in", pv.startswith("custom:company-ai")
                  and "Browser sign-in" in await pg.get_attribute("#a-key", "placeholder"))
                await pg.click(".modal .mf .btn.primary")
                await pg.wait_for_timeout(400)
                n0 = len(brain.requests)
                S(r, "run finished", await ask_ui("Which model server answers?"))
                hdr = brain.requests[-1]["headers"] if len(brain.requests) > n0 else {}
                S(r, "Brain answered with the signed-in token as Bearer", "LOCAL-AI-OK" in await last_answer()
                  and hdr.get("Authorization") == "Bearer " + idp.issued[-1], hdr.get("Authorization", "")[:20])
                S(r, "tokens kept out of the settings file", "rt-0" not in (core.store.root / CONFIG_NAME).read_text(encoding="utf-8")
                  and idp.issued[-1] not in (core.store.root / CONFIG_NAME).read_text(encoding="utf-8"))
            finally:
                webbrowser.open = orig
                await idp.runner.cleanup()
                set_ai("openrouter", stream=True)
        await W.step("Custom AI API with company browser sign-in (SSO)", s_company_sso_ai)

        await pg.wait_for_timeout(300)
        await b.close()
    stop()
    await brunner.cleanup()
    res = {"title": f"DVSynq {__version__}: AI helper validation (all providers, modes, helpers)", "steps": W.steps, "page_errors": errors,
           "counts": {k: sum(1 for s in W.steps if s["status"] == k) for k in ("PASS", "FAIL", "SKIP")},
           "started": time.strftime("%Y-%m-%d %H:%M:%S"), "platform": sys.platform, "model_requests": len(brain.requests)}
    await evidence_shots(W.steps, W.shots, res["title"])
    (out / "ui_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"\nAI HELPERS: {res['counts']}  page errors: {len(errors)}")
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="ai_out")
    res = asyncio.run(run(Path(ap.parse_args().out)))
    sys.exit(1 if res['counts']['FAIL'] or res['page_errors'] else 0)   # CI fails on any failed step
