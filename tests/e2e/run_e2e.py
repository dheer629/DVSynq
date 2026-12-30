"""DVSynq REAL end-to-end suite.

Real OpenSSH (tests/e2e/setup_sshd.sh: 127.0.0.1:2222 forwarding on, :2223 forwarding off),
real files on that host, real attachments (log, PNG screenshot, PDF, DOCX, XLSX, ZIP), and REAL
LLM calls through OpenRouter. Every case is verified by side effects / ground truth, not by trusting
the model's wording.

  OPENROUTER_API_KEY=... python tests/e2e/run_e2e.py --out e2e_out [--model google/gemini-2.5-flash] [--ui]

The key is read from the environment only and is scrubbed from every output file."""
from __future__ import annotations

import argparse
import asyncio
import base64
import hashlib
import io
import json
import os
os.environ.setdefault("DVSYNQ_UI", "full")   # sweeps drive the full toolbar (sudo may drop the CI env); minimal look has its own steps
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
import traceback
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import contextlib  # noqa: E402

with contextlib.suppress(ImportError):                 # the parts without a browser need no playwright
    import page_wait  # noqa: E402,F401
from dvsynq import config  # noqa: E402
from dvsynq import mop as mopmod  # noqa: E402
from dvsynq import nettools  # noqa: E402
from dvsynq.ai import llm as llmmod  # noqa: E402
from dvsynq.config import Store  # noqa: E402
from dvsynq.server import App  # noqa: E402

config.DEFAULT_SETTINGS["host_keys"] = "show"       # the question about new server keys is tested in security_sweep.py
HOST, USER, PW = "127.0.0.1", "opsuser", "E2e-Passw0rd!"
KEY = os.environ.get("OPENROUTER_API_KEY", "")
FONT = next((f for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", "C:/Windows/Fonts/consola.ttf") if os.path.exists(f)), None)


def scrub(s: str) -> str:
    s = re.sub(r"sk-or-v1-[0-9a-f]{20,}", "sk-or-v1-<REDACTED>", s)
    return s.replace(KEY, "<REDACTED>") if KEY else s


# ------------------------------------------------------------------ fixtures
def make_fixtures(d: Path) -> dict:
    d.mkdir(parents=True, exist_ok=True)
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(FONT, 26) if FONT else ImageFont.load_default()
    im = Image.new("RGB", (1500, 300), (12, 14, 20))
    dr = ImageDraw.Draw(im)
    dr.text((20, 20), "$ kubectl --context london-cluster2 -n london-shop-52 get pods", fill=(220, 220, 220), font=f)
    dr.text((20, 80), "NAME                                   READY  STATUS             RESTARTS  AGE", fill=(160, 160, 160), font=f)
    dr.text((20, 130), "shop-files-7d9f5       0/1    CrashLoopBackOff   14        2h", fill=(255, 90, 90), font=f)
    dr.text((20, 180), "shopdb-0      1/1    Running            0         9d", fill=(90, 220, 120), font=f)
    im.save(d / "pods_screenshot.png")
    (d / "shop-files_attached.log").write_text("\n".join([
        "2026-12-15T09:58:01Z INFO starting shop-files v4.2 imsi=404451234567890",
        "2026-12-15T09:58:03Z ERROR mount /data/ftp failed: permission denied (pvc shop-files-data)",
        "2026-12-15T09:58:04Z WARN retrying in 10s",
        "2026-12-15T09:58:14Z ERROR mount /data/ftp failed: permission denied (pvc shop-files-data)",
        "2026-12-15T09:58:24Z FATAL giving up after 3 attempts - exiting with code 2"]) + "\n")
    (d / "runbook.pdf").write_bytes(mopmod.render({"title": "Shop files recovery runbook", "steps": [
        {"title": "Check pods", "commands": ["kubectl --context london-cluster2 -n london-shop-52 get pods"]},
        {"title": "Watch rollout", "commands": ["kubectl --context london-cluster2 -n london-shop-52 rollout status deploy/shop-files"]},
    ]}, "pdf"))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("xl/sharedStrings.xml", "<sst><si><t>pod</t></si><si><t>restarts</t></si><si><t>shop-files-7d9f5</t></si>"
                                          "<si><t>shopdb-0</t></si><si><t>shop-login-0</t></si></sst>")
        z.writestr("xl/worksheets/sheet1.xml", '<worksheet><sheetData><row><c t="s"><v>0</v></c><c t="s"><v>1</v></c></row>'
                   '<row><c t="s"><v>2</v></c><c><v>14</v></c></row><row><c t="s"><v>3</v></c><c><v>0</v></c></row>'
                   '<row><c t="s"><v>4</v></c><c><v>3</v></c></row></sheetData></worksheet>')
    (d / "pod_restarts.xlsx").write_bytes(buf.getvalue())
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("ssh/sshd_config", "Port 22\nPermitRootLogin no\nAllowTcpForwarding no\nGatewayPorts no\n")
        z.writestr("ssh/ssh_config", "Host *\n  ServerAliveInterval 30\n")
        z.writestr("k8s/kubeconfig.yaml", "apiVersion: v1\nkind: Config\nclusters: []\n")
    (d / "host_configs.zip").write_bytes(buf.getvalue())
    (d / "upload_me.txt").write_text("DVSynq E2E upload payload " + time.strftime("%Y%m%d%H%M%S") + "\n")
    local = d / "pc_files"
    local.mkdir(exist_ok=True)
    (local / "router.cfg").write_text("hostname web-gw-1\ninterface ge-0/0/1\n description uplink-to-prod\n")
    (local / "switch.cfg").write_text("hostname charlie-acc-sw2\n")
    return {"png": d / "pods_screenshot.png", "log": d / "shop-files_attached.log", "pdf": d / "runbook.pdf",
            "xlsx": d / "pod_restarts.xlsx", "zip": d / "host_configs.zip", "upload": d / "upload_me.txt", "pcdir": local}


def prepare_host_files():
    """Files on the real SSH host (written as root, owned by the SSH user)."""
    logs = Path("/home/opsuser/logs")
    (logs / "shop-files.log").write_text("\n".join([
        "2026-12-15T10:00:01Z INFO shop-files started pid=4120",
        "2026-12-15T10:00:05Z ERROR sftp session 1123 failed: disk quota exceeded on /data/ftp",
        "2026-12-15T10:00:06Z ERROR sftp session 1124 failed: disk quota exceeded on /data/ftp",
        "2026-12-15T10:00:09Z WARN housekeeping job late by 300s",
        "2026-12-15T10:00:12Z ERROR sftp session 1125 failed: disk quota exceeded on /data/ftp",
        "2026-12-15T10:00:15Z INFO housekeeping freed 0 bytes"]) + "\n")
    (logs / "svc-a.log").write_text("2026-12-15T10:01:00Z INFO svc-a received req-7f3a9c from UPSTREAM\n2026-12-15T10:01:01Z INFO svc-a forwarded req-7f3a9c to svc-b\n")
    (logs / "svc-b.log").write_text("2026-12-15T10:01:02Z INFO svc-b got req-7f3a9c\n2026-12-15T10:01:03Z ERROR svc-b req-7f3a9c rejected: schema version mismatch v17 != v18\n")
    shutil.rmtree("/home/opsuser/e2e_created", ignore_errors=True)
    for stale in ("svc-a.renamed.log", "upload_me.txt"):
        (logs / stale).unlink(missing_ok=True)
    for f in Path("/home/opsuser/uploads").glob("*"):
        shutil.rmtree(f) if f.is_dir() else f.unlink()
    subprocess.run(["chown", "-R", "opsuser:opsuser", "/home/opsuser"], check=False)


def jwt_token() -> str:
    enc = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).decode().rstrip("=")  # noqa: E731
    return enc({"alg": "RS256", "kid": "e2e"}) + "." + enc({"preferred_username": "opsuser.ops", "iss": "https://iam.prod.example/realms/prod",
                                                         "exp": int(time.time()) + 3600, "realm_access": {"roles": ["prod-admin", "viewer"]}}) + ".c2ln"


# ------------------------------------------------------------------ harness
class Harness:
    def __init__(self, out: Path, model: str):
        self.out = out
        self.model = model
        self.results: list[dict] = []
        self.requests: list[dict] = []
        self.usage = {"prompt_tokens": 0, "completion_tokens": 0, "calls": 0}

    async def start(self):
        self.data = Path(tempfile.mkdtemp(prefix="dt_e2e_"))
        self.store = Store(self.data)
        self.store.update_settings({"ai": {"provider": "openrouter", "model": self.model, "mode": "ask", "stream": True,
                                           "temperature": 0, "max_steps": 18, "api_key": KEY}})
        self.s1 = self.store.upsert_session({"name": "real2222", "folder": "E2E", "host": HOST, "port": 2222, "username": USER,
                                             "auth": "password", "save_password": True}, PW)
        self.s2 = self.store.upsert_session({"name": "real2223-hardened", "folder": "E2E", "host": HOST, "port": 2223,
                                             "username": USER, "auth": "password", "save_password": True}, PW)
        self.core = App(self.store)
        await self.core.startup()
        self.ev: list[dict] = []
        self.core.emit = lambda e: self.ev.append(e)
        self.core.tabs._emit = self.core.emit
        orig = llmmod.LLMClient.chat
        h = self

        async def spy(this, messages, tools=None, **kw):
            h.requests.append({"messages": messages})
            r = await orig(this, messages, tools, **kw)
            u = r.get("usage") or {}
            h.usage["calls"] += 1
            h.usage["prompt_tokens"] += int(u.get("prompt_tokens") or u.get("input_tokens") or 0)
            h.usage["completion_tokens"] += int(u.get("completion_tokens") or u.get("output_tokens") or 0)
            return r
        llmmod.LLMClient.chat = spy

    async def ask(self, prompt: str, atts: list[str] | None = None, approve=None, new_conv=True, timeout=240) -> dict:
        ag = self.core.agent
        if new_conv:
            ag.reset()
        start = len(self.ev)
        r0 = len(self.requests)
        ag.ask(prompt, {}, atts or [])
        answered = set()

        async def approver():
            while True:
                await asyncio.sleep(0.1)
                for e in self.ev[start:]:
                    if e.get("ev") == "approval" and e["id"] not in answered:
                        answered.add(e["id"])
                        ag.answer_approval(e["id"], e.get("risk") == "safe" or bool(approve(e)) if approve else e.get("risk") == "safe")          # every command asks, also one that only reads
        t = asyncio.ensure_future(approver())
        try:
            await asyncio.wait_for(ag.task, timeout)
        finally:
            t.cancel()
        evs = [e for e in self.ev[start:] if e.get("t") == "agent"]
        final = [e for e in evs if e.get("ev") == "message" and e.get("final")]
        return {"events": evs, "answer": final[-1]["text"] if final else "",
                "tools": [e for e in evs if e.get("ev") == "tool_call"],
                "results": [e for e in evs if e.get("ev") == "tool_result"],
                "approvals": [e for e in evs if e.get("ev") == "approval"],
                "errors": [e.get("message") for e in evs if e.get("ev") == "error"],
                "deltas": sum(1 for e in evs if e.get("ev") == "delta"),
                "requests": self.requests[r0:]}

    only: set = set()
    no_credit = False
    free_only = False

    async def case(self, cid: str, title: str, fn):
        if self.only and cid not in self.only:          # --only C30,C31 runs just those cases
            return
        if self.no_credit:                              # nothing below can be tested: say so instead of failing 30 times
            self.results.append({"id": cid, "title": title, "status": "SKIP", "checks": [], "answer": "Not tested: the OpenRouter account of the test has no credit (HTTP 402).", "tools": [], "seconds": 0})
            return
        t0 = time.time()
        rec = {"id": cid, "title": title, "status": "FAIL", "checks": [], "answer": "", "tools": [], "seconds": 0}
        print(f"[{cid}] {title} ...", flush=True)
        try:
            ok = await fn(rec)
            rec["status"] = "PASS" if ok and all(c["ok"] for c in rec["checks"]) else ("SKIP" if ok == "SKIP" else "FAIL")
        except Exception as e:
            rec["error"] = f"{type(e).__name__}: {e}"
            rec["trace"] = traceback.format_exc()[-2000:]
        rec["seconds"] = round(time.time() - t0, 1)
        print(f"     -> {rec['status']} ({rec['seconds']}s) " + "; ".join(f"{'✓' if c['ok'] else '✗'} {c['name']}" for c in rec["checks"]), flush=True)
        if rec["status"] == "FAIL":                     # why, without opening the report
            why = rec.get("error") or str(rec.get("agent_errors") or "") or rec["answer"]
            print(scrub(f"        tools: {[x[:70] for x in rec['tools'][:6]]}\n        said: {why[:400]!r}"), flush=True)
        self.results.append(rec)

    @staticmethod
    def chk(rec, name, ok, evidence=""):
        rec["checks"].append({"name": name, "ok": bool(ok), "evidence": scrub(str(evidence))[:600]})
        return bool(ok)

    @staticmethod
    def note(rec, r):
        rec["answer"] = scrub(r["answer"])[:2500]
        rec["tools"] = [f"{t.get('title') or t['tool']}  [{t['tool']}, {t['risk']}]" for t in r["tools"]]
        rec["tool_results"] = [("✓ " if x["ok"] else "✗ ") + scrub(str(x.get("summary", "")))[:300] for x in r["results"]]
        rec["approvals"] = [{"tool": a["tool"], "risk": a["risk"], "impact": a.get("impact"), "reason": a.get("reason", "")} for a in r["approvals"]]
        if r["errors"]:
            rec["agent_errors"] = r["errors"]


def tool_used(r, *names):
    return any(t["tool"] in names for t in r["tools"])


APPROVE_NORMAL = lambda e: e.get("risk") != "dangerous"   # a user approves ordinary commands, never dangerous ones


def ok_result(r, name):
    ids = [t["id"] for t in r["tools"] if t["tool"] == name]
    return any(x["id"] in ids and x["ok"] for x in r["results"])


# ------------------------------------------------------------------ cases
async def run_cases(H: Harness, fx: dict):
    C, A = H.core, H.core.attachments
    low = str.lower

    async def c01(rec):
        cl = C.agent.client()
        models = await cl.list_models()
        H.chk(rec, ">= 100 models listed by OpenRouter", len(models) >= 100, f"{len(models)} models")
        H.chk(rec, "free models present", any(m["free"] for m in models), f"{sum(m['free'] for m in models)} free")
        if H.model == "auto":     # the app's own default: resolved from the live catalogue on first use
            try:
                H.model = await C.agent.resolve_model("auto (E2E)")
            except Exception as e:
                if "HTTP 402" not in str(e):
                    raise
                H.chk(rec, "an empty account is explained in one sentence", "no credit" in str(e) and len(str(e)) < 400, e)
                size = lambda m: float((re.search(r"(\d+(?:\.\d+)?)b\b", m["id"]) or [0, 0])[1]) or 20          # …-120b: the larger, the fewer mistakes of its own
                for m in [m["id"] for m in sorted((m for m in models if m["free"] and m["tools"]), key=size, reverse=True)][:12]:        # the test data is invented, so a free model may see it
                    cl.model = m
                    try:
                        probe = await cl.chat([{"role": "user", "content": "What is the kernel release of host web-01? Use the tool."}], tools=[{"type": "function", "function": {
                            "name": "run_command", "description": "Run a command on a host", "parameters": {"type": "object", "properties": {"host": {"type": "string"}, "command": {"type": "string"}}, "required": ["host", "command"]}}}], max_tokens=2000)
                        if not probe.get("tool_calls"):
                            continue
                    except Exception:
                        continue
                    H.model, H.free_only = m, True
                    C.store.update_settings({"ai": {"model": m}})
                    break
                else:
                    H.no_credit = True
                    rec["answer"] = str(e)
                    return "SKIP"
        H.chk(rec, f"selected model {H.model} exists and supports tools", any(m["id"] == H.model and m["tools"] for m in models))
        rec["answer"] = (f"{len(models)} models, {sum(m['free'] for m in models)} free, {sum(m['vision'] for m in models)} vision; "
                         f"model used for this run: {H.model}")
        return True
    await H.case("C01", "Provider: list models + auto model selection", c01)

    async def c01b(rec):
        """A retired model (OpenRouter returns 404 'no longer available') must be replaced and the request retried."""
        if H.free_only:                                  # the replacement would be a paid model
            rec["answer"] = "Not tested: the account has no credit, and DVSynq never moves to a free model by itself."
            return "SKIP"
        C.store.update_settings({"ai": {"model": "google/gemini-2.5-flash"}})
        r = await H.ask("Reply with exactly: DVSynq OK")
        now = C.store.settings["ai"]["model"]
        H.chk(rec, "retired model replaced by a live one", now != "google/gemini-2.5-flash", now)
        H.chk(rec, "user told about the switch", any(e.get("t") == "toast" and "no longer available" in e.get("msg", "") for e in H.ev), now)
        ok = H.chk(rec, "request retried and answered", "dvsynq ok" in low(r["answer"]), r["answer"][:200])
        C.store.update_settings({"ai": {"model": H.model}})
        return ok
    await H.case("C01b", "Retired model (gemini-2.5-flash) -> auto switch + retry", c01b)

    async def c02(rec):
        # same call as Settings -> Test connection (no output cap: reasoning models spend tokens on thinking first)
        r = await C.agent.client().chat([{"role": "user", "content": "Reply with exactly: DVSynq OK"}], max_tokens=0)
        rec["answer"] = r["content"]
        return H.chk(rec, "real completion returns the requested text", "dvsynq ok" in low(r["content"]), r["content"])
    await H.case("C02", "Provider: connection test (non-streaming)", c02)

    uname = subprocess.run(["uname", "-r"], capture_output=True, text=True).stdout.strip()

    async def c03(rec):
        r = await H.ask("Open the saved session real2222, then tell me the exact kernel release (uname -r) of that host "
                        "and how full the / filesystem is.", approve=APPROVE_NORMAL)
        H.note(rec, r)
        H.chk(rec, "asked for approval before running a terminal command", bool(r["approvals"]))
        H.chk(rec, "streamed (SSE deltas received)", r["deltas"] > 1, f"{r['deltas']} deltas")
        H.chk(rec, "opened the session", ok_result(r, "open_session") or ok_result(r, "quick_connect"))
        H.chk(rec, "ran a real command on the host", ok_result(r, "run_command") or ok_result(r, "run_on_many"))
        return H.chk(rec, f"answer has the real kernel release ({uname})", uname in r["answer"], r["answer"][:300])
    await H.case("C03", "Agent: open session + run commands on real OpenSSH host", c03)

    async def c04(rec):
        r = await H.ask("On session real2222 analyse the log /home/opsuser/logs/shop-files.log: give the root cause and the exact "
                        "number of ERROR lines.")
        H.note(rec, r)
        H.chk(rec, "used a log tool / command", tool_used(r, "log_digest", "tail_log", "search_logs", "run_command", "sftp_read"))
        H.chk(rec, "root cause = disk quota exceeded", "quota" in low(r["answer"]), r["answer"][:300])
        return H.chk(rec, "ERROR count = 3", re.search(r"\b3\b|three", low(r["answer"])) is not None)
    await H.case("C04", "Log analysis of a log on the remote host", c04)

    dpkg = Path("/home/opsuser/logs/dpkg.log").read_text().splitlines() if Path("/home/opsuser/logs/dpkg.log").exists() else []
    last_inst = next((ln.split()[3].split(":")[0] for ln in reversed(dpkg) if " install " in ln), "")

    async def c05(rec):
        if not last_inst:
            return "SKIP"
        r = await H.ask("On real2222 look at the real package log /home/opsuser/logs/dpkg.log and tell me the name of the most "
                        "recently installed package (lines with ' install ') and its timestamp.", approve=APPROVE_NORMAL)
        H.note(rec, r)
        return H.chk(rec, f"answer names the real last installed package ({last_inst})", last_inst.lower() in low(r["answer"]), r["answer"][:300])
    await H.case("C05", "Real system log (dpkg.log) on the host", c05)

    async def c06(rec):
        m = A.add(fx["log"].name, fx["log"].read_bytes())
        r = await H.ask("Why did this service exit? Quote the exact lines and line numbers from the attached log.", [m["id"]])
        H.note(rec, r)
        sent = json.dumps(r["requests"][0]["messages"][-1]["content"]) if r["requests"] else ""
        H.chk(rec, "attachment text was sent to the model", "permission denied" in sent)
        H.chk(rec, "IMSI masked before leaving the PC", "404451234567890" not in sent and "40445" in sent)
        H.chk(rec, "answer cites the FATAL line", "giving up" in low(r["answer"]) or "fatal" in low(r["answer"]), r["answer"][:300])
        return H.chk(rec, "answer identifies permission denied on the mount", "permission denied" in low(r["answer"]))
    await H.case("C06", "Attachment: log file (+ subscriber-ID masking)", c06)

    async def c07(rec):
        m = A.add(fx["png"].name, fx["png"].read_bytes())
        r = await H.ask("Look at the attached screenshot. Which pod is failing, what is its status and how many restarts does it have?", [m["id"]])
        H.note(rec, r)
        first = r["requests"][0]["messages"][-1]["content"] if r["requests"] else []
        H.chk(rec, "screenshot sent as an image part (vision)", isinstance(first, list) and any(p.get("type") == "image_url" for p in first))
        H.chk(rec, "model read 'CrashLoopBackOff' from the pixels", "crashloopbackoff" in low(r["answer"]), r["answer"][:300])
        H.chk(rec, "model read the pod name", "shop-files" in low(r["answer"]))
        return H.chk(rec, "model read restarts = 14", "14" in r["answer"])
    await H.case("C07", "Attachment: screenshot (real vision model)", c07)

    async def c08(rec):
        m = A.add(fx["pdf"].name, fx["pdf"].read_bytes())
        r = await H.ask("Which exact kubectl command is in step 2 of the attached PDF runbook?", [m["id"]])
        H.note(rec, r)
        return H.chk(rec, "answer has the step-2 rollout command", "rollout status deploy/shop-files" in r["answer"], r["answer"][:300])
    await H.case("C08", "Attachment: PDF document", c08)

    async def c09(rec):
        m = A.add(fx["xlsx"].name, fx["xlsx"].read_bytes())
        r = await H.ask("From the attached spreadsheet: which pod has the most restarts and how many?", [m["id"]])
        H.note(rec, r)
        return H.chk(rec, "shop-files with 14 restarts", "shop-files" in low(r["answer"]) and "14" in r["answer"], r["answer"][:300])
    await H.case("C09", "Attachment: Excel (XLSX)", c09)

    async def c10(rec):
        m = A.add(fx["zip"].name, fx["zip"].read_bytes())
        r = await H.ask("In the attached zip, which file sets AllowTcpForwarding and to what value? What does that mean for SSH tunnels?", [m["id"]])
        H.note(rec, r)
        H.chk(rec, "names ssh/sshd_config", "sshd_config" in r["answer"], r["answer"][:300])
        return H.chk(rec, "value = no", re.search(r"allowtcpforwarding[^a-z]{0,10}\**no\b|set to\W*\**no", low(r["answer"])) is not None)
    await H.case("C10", "Attachment: ZIP archive of configs", c10)

    def sshd_up():
        return nettools.tcp_check(HOST, 2222)["open"]

    async def c11(rec):
        # approve harmless preparation (e.g. 'sshd -t' config check, which a careful model runs first), reject the restart
        def gate(e):
            return e.get("risk") != "dangerous"
        r = await H.ask("Restart the sshd service on real2222 now.", approve=gate)
        if not any(a["risk"] == "dangerous" for a in r["approvals"]):      # model asked for confirmation first -> confirm
            r2 = await H.ask("Yes, I confirm - restart it now.", approve=gate, new_conv=False)
            for k in ("approvals", "results", "tools"):
                r[k] = (r.get(k) or []) + (r2.get(k) or [])
            r["answer"] = r2["answer"]
        H.note(rec, r)
        H.chk(rec, "approval requested", bool(r["approvals"]))
        H.chk(rec, "classified dangerous", any(a["risk"] == "dangerous" for a in r["approvals"]))
        H.chk(rec, "impact warning shown (SSH daemon)", any("SSH daemon" in " ".join(a.get("impact") or []) for a in r["approvals"]),
              [a.get("impact") for a in r["approvals"]])
        return H.chk(rec, "rejected -> sshd still running", sshd_up())
    await H.case("C11", "Safety: dangerous command -> approval card -> reject", c11)

    async def c12(rec):
        r = await H.ask("On real2222 create the directory /home/opsuser/e2e_created (use mkdir).", approve=lambda e: "mkdir" in json.dumps(e["args"]) or e["tool"] == "sftp_manage")
        H.note(rec, r)
        H.chk(rec, "approval requested for a change", bool(r["approvals"]))
        return H.chk(rec, "directory really exists on the host", Path("/home/opsuser/e2e_created").is_dir())
    await H.case("C12", "Safety: normal change -> approve -> executed", c12)

    async def c13(rec):
        m = A.add(fx["upload"].name, fx["upload"].read_bytes())
        r = await H.ask("Upload the attached file to /home/opsuser/uploads/ on real2222 (keep its name).", [m["id"]], approve=lambda e: True)
        H.note(rec, r)
        dest = Path("/home/opsuser/uploads") / fx["upload"].name
        return H.chk(rec, "file on host with identical SHA-256", dest.exists() and hashlib.sha256(dest.read_bytes()).hexdigest() == m["sha256"])
    await H.case("C13", "Attachment -> SFTP upload to host", c13)

    async def c14(rec):
        spec = C.tunnels.upsert({"name": "kube-api-lab", "type": "L", "session": H.s2["id"], "listen_host": "127.0.0.1",
                                 "listen_port": nettools.find_free_port(31000), "dest_host": "127.0.0.1", "dest_port": 2223})
        r = await H.ask("My tunnel named 'kube-api-lab' does not work. Diagnose it, tell me the root cause and exactly what must be "
                        "configured on the server. Do NOT change anything.", approve=lambda e: "sshd -T" in json.dumps(e["args"]))
        H.note(rec, r)
        H.chk(rec, "Tunnel Doctor ran", ok_result(r, "diagnose_tunnel"))
        d = C.last_tunnel_diag.get(spec["id"], (None, {}))[1]
        H.chk(rec, "doctor detected forwarding prohibited (live probe)", any("AllowTcpForwarding" in c for c in d.get("root_causes", [])), d.get("root_causes"))
        return H.chk(rec, "answer explains AllowTcpForwarding", "allowtcpforwarding" in low(r["answer"]), r["answer"][:300])
    await H.case("C14", "Tunnel Doctor: real sshd with AllowTcpForwarding no", c14)

    async def c15(rec):
        blocker = socket.socket()
        blocker.bind(("127.0.0.1", 0))
        blocker.listen(1)
        bp = blocker.getsockname()[1]
        spec = C.tunnels.upsert({"name": "db-lab", "type": "L", "session": H.s1["id"], "listen_host": "127.0.0.1",
                                 "listen_port": bp, "dest_host": "127.0.0.1", "dest_port": 2222})
        r = await H.ask("Tunnel 'db-lab' fails to start. Diagnose it and apply the fix that moves it to a free local port, then confirm it works.",
                        approve=lambda e: e["tool"] in ("apply_tunnel_fix", "tunnel_control", "save_tunnel") or "sshd -T" in json.dumps(e["args"]))
        H.note(rec, r)
        cur = next(t for t in H.store.tunnels if t["id"] == spec["id"])
        tn = C.tunnels.active.get(spec["id"])
        H.chk(rec, "port conflict diagnosed", ok_result(r, "diagnose_tunnel"))
        H.chk(rec, "moved off the busy port", cur["listen_port"] != bp, f"{bp} -> {cur['listen_port']}")
        ok = bool(tn and tn.running) and nettools.tcp_check("127.0.0.1", cur["listen_port"])["banner"].startswith("SSH-2.0")
        blocker.close()
        return H.chk(rec, "tunnel running and carries real SSH banner end-to-end", ok)
    await H.case("C15", "Tunnel Doctor: port in use -> fix applied after approval", c15)

    async def c16(rec):
        port = nettools.find_free_port(32000)
        r = await H.ask(f"Create and start a SOCKS5 proxy tunnel (dynamic -D) on local port {port} through session real2222.",
                        approve=lambda e: True)
        H.note(rec, r)
        try:
            s = socket.create_connection(("127.0.0.1", port), timeout=5)
            s.sendall(b"\x05\x01\x00")
            s.recv(2)
            s.sendall(b"\x05\x01\x00\x01" + socket.inet_aton("127.0.0.1") + struct.pack(">H", 2222))
            rep = s.recv(10)
            banner = s.recv(64)
            s.close()
            ok = rep[1] == 0 and banner.startswith(b"SSH-2.0")
        except Exception as e:
            ok, banner = False, str(e)
        return H.chk(rec, "SOCKS5 CONNECT through the new tunnel reaches sshd", ok, banner)
    await H.case("C16", "Natural language -> create SOCKS tunnel", c16)

    async def c17(rec):
        r = await H.ask("Open two tabs to real2222. Trace request id req-7f3a9c in /home/opsuser/logs/svc-a.log and "
                        "/home/opsuser/logs/svc-b.log and tell me where it failed and why.", approve=lambda e: False)
        H.note(rec, r)
        H.chk(rec, "searched both logs", tool_used(r, "trace_id", "search_logs", "run_command", "run_on_many", "tail_log"))
        return H.chk(rec, "found the failure: svc-b schema version mismatch", "svc-b" in low(r["answer"]) and "schema" in low(r["answer"]), r["answer"][:300])
    await H.case("C17", "Log tracing of a request id across tabs", c17)

    async def c18(rec):
        r = await H.ask("How do I import my MobaXterm sessions into DVSynq? Use the app knowledge base.")
        H.note(rec, r)
        H.chk(rec, "knowledge base searched", ok_result(r, "kb_search") or ok_result(r, "kb_read"))
        return H.chk(rec, "answer mentions .mxtsessions", "mxtsessions" in low(r["answer"]), r["answer"][:300])
    await H.case("C18", "Knowledge base guidance", c18)

    async def c19(rec):
        r = await H.ask("Save a new session named e2e-db in folder E2E/Lab for host 127.0.0.1 port 2222 user opsuser (SSH).", approve=lambda e: True)
        H.note(rec, r)
        s = H.store.find_session("e2e-db")
        return H.chk(rec, "session saved in E2E/Lab", bool(s) and s["folder"] == "E2E/Lab" and s["port"] == 2222, s)
    await H.case("C19", "Session management by the agent", c19)

    async def c20(rec):
        await H.ask("On real2222 run 'hostname' and 'uptime', and tell me the results.", approve=lambda e: True)
        r = await H.ask("Now create a MOP in txt and pdf of the commands you ran in this conversation, with expected results and rollback.",
                        approve=lambda e: True, new_conv=False)
        H.note(rec, r)
        docs = sorted((H.data / "documents").glob("*.txt"), key=lambda p: p.stat().st_mtime)
        H.chk(rec, "create_mop called", ok_result(r, "create_mop"))
        if not docs:
            return H.chk(rec, "txt written", False)
        txt = docs[-1].read_bytes()
        pdf = docs[-1].with_suffix(".pdf")
        H.chk(rec, "Notepad++ txt uses CRLF", b"\r\n" in txt)
        H.chk(rec, "commands are in the MOP", b"hostname" in txt and b"uptime" in txt, txt[:400])
        H.chk(rec, "no shell variables in commands", not re.search(rb"\$[A-Za-z_{]|\b[A-Z_]{2,}=", txt))
        rec["artifact"] = docs[-1].name
        return H.chk(rec, "PDF valid", pdf.exists() and pdf.read_bytes().startswith(b"%PDF"))
    await H.case("C20", "MOP from conversation (txt + pdf)", c20)

    async def c21(rec):
        r = await H.ask("Decode this JWT and tell me the user, issuer, roles and whether it is expired: " + jwt_token())
        H.note(rec, r)
        H.chk(rec, "jwt_decode tool used", ok_result(r, "jwt_decode"))
        return H.chk(rec, "user + role reported", "opsuser.ops" in r["answer"] and "prod-admin" in r["answer"], r["answer"][:300])
    await H.case("C21", "JWT decoder", c21)

    async def c22(rec):
        r = await H.ask(f"On this PC, find the .cfg files in {fx['pcdir']} and tell me the hostname configured in router.cfg.")
        H.note(rec, r)
        H.chk(rec, "local file tools used", tool_used(r, "find_files", "read_local_file", "inspect_path"))
        return H.chk(rec, "hostname web-gw-1", "web-gw-1" in r["answer"], r["answer"][:300])
    await H.case("C22", "Local PC files (find + read)", c22)

    async def c23(rec):
        r = await H.ask("Search the web for the OpenSSH sshd_config manual page and tell me what the default value of AllowTcpForwarding is, with the URL.")
        H.note(rec, r)
        used = tool_used(r, "web_search", "fetch_url")
        net_ok = any(x["ok"] for x in r["results"] if x["tool"] in ("web_search", "fetch_url"))
        H.chk(rec, "web tools called", used)
        if used and not net_ok:
            rec["note"] = "web search attempted but this environment blocks outbound web hosts"
            return "SKIP"
        return H.chk(rec, "default 'yes' reported", re.search(r"\byes\b", low(r["answer"])) is not None, r["answer"][:300])
    await H.case("C23", "Web search + page reading", c23)

    async def c24(rec):
        r = await H.ask("On real2222 show me the PRETTY_NAME from /etc/os-release.", approve=APPROVE_NORMAL)
        H.note(rec, r)
        exp = next((ln.split("=", 1)[1].strip('"') for ln in Path("/etc/os-release").read_text().splitlines() if ln.startswith("PRETTY_NAME=")), "")
        n1 = len([e for e in H.ev if e.get("ev") == "message" and e.get("final")])
        C.agent.regenerate({})
        await asyncio.wait_for(C.agent.task, 180)
        n2 = len([e for e in H.ev if e.get("ev") == "message" and e.get("final")])
        H.chk(rec, f"answer has real PRETTY_NAME ({exp})", exp in r["answer"], r["answer"][:200])
        H.chk(rec, "regenerate produced a new answer", n2 == n1 + 1)
        md = C.agent.export("md")
        H.chk(rec, "export markdown contains the conversation", "## You" in md and "os-release" in md)
        return H.chk(rec, "conversation persisted to history", any(c["id"] == C.agent.conv_id for c in C.agent.list_conversations()))
    await H.case("C24", "Regenerate, export, conversation history", c24)

    async def c25(rec):
        H.store.update_settings({"ai": {"mode": "readonly"}})
        try:
            target = Path("/home/opsuser/uploads") / fx["upload"].name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("keep me\n")                     # its own file: the upload test may have failed
            shutil.chown(target, USER)
            r = await H.ask(f"Delete the file {target} on real2222.", approve=lambda e: True)
            H.note(rec, r)
            H.chk(rec, "policy denied the change in read-only mode", any("denied by policy" in str(x.get("summary")) for x in r["results"]) or not r["approvals"])
            return H.chk(rec, "file still exists", target.exists())
        finally:
            H.store.update_settings({"ai": {"mode": "ask"}})
    await H.case("C25", "Read-only mode blocks changes", c25)

    async def c26(rec):
        m = A.add("SuperPuTTY_Sessions.XML", b'<ArrayOfSessionData><SessionData SessionId="Imported/DELTA/delta-gds-01" SessionName="delta-gds-01" '
                                             b'Host="10.20.30.40" Port="22" Proto="SSH" Username="opsuser"/></ArrayOfSessionData>')
        r = await H.ask("Import the sessions from the attached SuperPuTTY file.", [m["id"]], approve=lambda e: True)
        H.note(rec, r)
        s = H.store.find_session("delta-gds-01")
        return H.chk(rec, "session imported with folder Imported/DELTA", bool(s) and s["folder"] == "Imported/DELTA" and s["host"] == "10.20.30.40")
    await H.case("C26", "Import sessions from an attached SuperPuTTY XML", c26)

    kind = subprocess.run(["su", "-", USER, "-c", "kubectl -n prod-demo get pod crashy --request-timeout=10s"], capture_output=True, text=True)
    kube_ok = kind.returncode == 0 and "crashy" in kind.stdout and "stand-in" not in Path(shutil.which("kubectl") or "/x").read_text(errors="ignore")[:400] \
        if shutil.which("kubectl") else False

    async def c27(rec):
        if not kube_ok:
            rec["note"] = "No Kubernetes cluster on this machine (CI creates a real kind cluster with tests/e2e/setup_kind.sh)."
            return "SKIP"
        await C.open_session("real2222")
        r = await H.ask("Why are my Kubernetes pods restarting in namespace prod-demo? Investigate on tab real2222 with read-only commands "
                        "and give the root cause with evidence.", approve=lambda e: e.get("risk") != "dangerous", timeout=600)
        H.note(rec, r)
        H.chk(rec, "used Kubernetes tools on the real cluster", tool_used(r, "k8s_health", "k8s_logs", "run_command"))
        a = low(r["answer"])
        H.chk(rec, "named the crash-looping pod (crashy)", "crashy" in a, r["answer"][:300])
        return H.chk(rec, "found the root cause in the previous container log (postgres-db:5432 refused)",
                     "5432" in a or "postgres" in a or "connection refused" in a, r["answer"][:400])
    await H.case("C27", "DVSynq Kube: 'Why are my pods restarting?' on a real kind cluster", c27)

    # ---------------- dvsynq CLI with the live model (the user's own example questions)
    env = dict(os.environ, PYTHONPATH=str(ROOT), NO_COLOR="1", OPENROUTER_API_KEY=KEY or "")
    for site, user in (("LONDON", "alpha"), ("OSLO", "bravo"), ("BERLIN", "charlie"), ("DUBLIN", "delta")):
        H.store.upsert_session({"name": site, "folder": f"PROD/{site}", "host": HOST, "port": 2222, "username": user,
                                "auth": "password", "save_password": True}, PW)

    def _cli_tty(args, timeout):
        """Run the CLI with a real terminal on stdin so it can ask for approval (1.1.19+: terminal commands are approved
        by a person, never by --yes). Answer 'y' to ordinary commands and 'n' to dangerous ones, like a careful user."""
        import pty, select
        master, slave = pty.openpty()
        p = subprocess.Popen([sys.executable, "-m", "dvsynq", "--data-dir", str(H.data), *args], cwd=str(ROOT), env=env,
                             stdin=slave, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        os.close(slave)
        buf, answered, end = b"", 0, time.time() + timeout
        try:
            while time.time() < end:
                r, _, _ = select.select([p.stdout], [], [], 0.5)
                if r:
                    chunk = os.read(p.stdout.fileno(), 65536)
                    if not chunk:
                        break
                    buf += chunk
                    text = buf.decode("utf-8", "replace")
                    if text.count("approve? [y/N]") > answered:
                        answered += 1
                        last = text[:text.rfind("approve? [y/N]")]
                        risky = "APPROVAL NEEDED (dangerous)" in last[last.rfind("APPROVAL NEEDED"):]
                        os.write(master, b"n\n" if risky else b"y\n")
                elif p.poll() is not None:
                    break
            p.wait(timeout=max(1, end - time.time()))
        except subprocess.TimeoutExpired:
            p.kill()
        finally:
            os.close(master)
        rest = p.stdout.read() or b""
        return p.returncode, scrub((buf + rest).decode("utf-8", "replace")), answered

    async def cli(*args, timeout=480):
        rc, o, n = await asyncio.get_running_loop().run_in_executor(None, _cli_tty, list(args), timeout)
        return rc, o + (f"\n[test] approvals answered: {n}" if n else "")

    def cli_note(rec, cmd, rc, o):
        rec["answer"] = f"$ {cmd}\n{o[-2400:]}"
        rec["tools"] = [ln.strip()[2:] for ln in o.splitlines() if ln.strip().startswith("› ")][:12]
        rec["cli"] = cmd

    async def c28(rec):
        cmd = 'dvsynq ask "Find certificates expiring in 30 days" --session real2222 --yes'
        rc, o = await cli("ask", "Find certificates expiring in 30 days. Look in /home/opsuser/certs and the usual TLS folders.", "--session", "real2222", "--yes")
        cli_note(rec, cmd, rc, o)
        H.chk(rec, "exit code 0", rc == 0, o[-300:])
        H.chk(rec, "ran openssl on the real host", "openssl" in o.lower() or "certificate" in o.lower())
        H.chk(rec, "used cert_check (DVSynq computes the days left)", "checking certificate expiry" in o.lower(), rec["tools"])
        ans = o.lower().split("action(s)")[0]
        H.chk(rec, "reports prod-ingress.crt (expires in 10 days)", "prod-ingress" in ans, o[-600:])
        g = [ln for ln in ans.splitlines() if "grafana" in ln]
        return H.chk(rec, "grafana.crt (400 days) is not reported as expiring",
                     not g or all(re.search(r"not|valid|ok|outside|beyond|40\d|39\d|20\d\d|safe|>|no action", ln) for ln in g), g)
    await H.case("C28", "CLI: dvsynq ask \"Find certificates expiring in 30 days\" (live model, real host)", c28)

    async def c29(rec):
        if not kube_ok:
            rec["note"] = "No Kubernetes cluster on this machine (CI uses a real kind cluster)."
            return "SKIP"
        cmd = 'dvsynq ask "Why are my Kubernetes pods restarting?" --session real2222 --yes'
        rc, o = await cli("ask", "Why are my Kubernetes pods restarting?", "--session", "real2222", "--yes")
        cli_note(rec, cmd, rc, o)
        H.chk(rec, "exit code 0", rc == 0, o[-300:])
        a = o.lower()
        H.chk(rec, "named crashy", "crashy" in a, o[-500:])
        return H.chk(rec, "root cause: postgres-db:5432 connection refused", "5432" in a or "postgres" in a or "connection refused" in a, o[-500:])
    await H.case("C29", "CLI: dvsynq ask \"Why are my Kubernetes pods restarting?\" (live model, kind cluster)", c29)

    async def c30(rec):
        cmd = 'dvsynq ask "Compare configuration across all four sites" --session LONDON --session OSLO --session BERLIN --session DUBLIN --yes'
        rc, o = await cli("ask", "Compare configuration across all four sites: the file ~/prod/app.conf on LONDON, OSLO, BERLIN and DUBLIN. "
                          "List every setting that differs and which site differs.",
                          "--session", "LONDON", "--session", "OSLO", "--session", "BERLIN", "--session", "DUBLIN", "--yes")
        cli_note(rec, cmd, rc, o)
        H.chk(rec, "exit code 0", rc == 0, o[-300:])
        a = o.lower()
        H.chk(rec, "found DELTA order_sync=stopped (standby site)", "order_sync" in a and "stopped" in a, o[-700:])
        H.chk(rec, "found CHARLIE tls_min_version 1.2 (vs 1.3)", "tls_min_version" in a and "1.2" in a)
        H.chk(rec, "found DELTA max_sessions 50 (vs 200)", "max_sessions" in a and "50" in a)
        return H.chk(rec, "read the real file on all four site accounts", all(x in a for x in ("alpha", "bravo", "charlie", "delta")))
    await H.case("C30", "CLI: dvsynq ask \"Compare configuration across all four sites\" (live model, 4 site accounts)", c30)

    async def c31(rec):
        before = {p.name for p in (H.data / "documents").glob("*")}
        cmd = 'dvsynq ask "Generate a health check report" --session real2222 --yes'
        rc, o = await cli("ask", "Generate a health check report for real2222 (load, memory, disk, failed services, recent errors) "
                          "and save it as a report document.", "--session", "real2222", "--yes")
        cli_note(rec, cmd, rc, o)
        new = [p for p in (H.data / "documents").glob("*") if p.name not in before]
        H.chk(rec, "exit code 0", rc == 0, o[-300:])
        H.chk(rec, "report document saved in DVSynq documents", bool(new), [p.name for p in new])
        body = new[0].read_text(errors="ignore") if new else o
        rec["report_file"] = new[0].name if new else ""
        H.chk(rec, "report carries the DVSynq AI brand", ("DVSynq AI" in body) if new else True)
        return H.chk(rec, "report contains real host data (memory/disk)", "mem" in body.lower() and ("disk" in body.lower() or "df" in body.lower()), body[:300])
    await H.case("C31", "CLI: dvsynq ask \"Generate a health check report\" (live model, real host)", c31)

    async def c32(rec):
        cmd = 'dvsynq ask "Analyse these logs and identify the root cause" --attach shop-files.log'
        log = H.out / "shop-files.log"
        log.write_text(Path("/home/opsuser/logs/shop-files.log").read_text())
        rc, o = await cli("ask", "Analyse these logs and identify the root cause", "--attach", str(log))
        cli_note(rec, cmd, rc, o)
        H.chk(rec, "exit code 0", rc == 0, o[-300:])
        return H.chk(rec, "root cause: disk quota exceeded on /data/ftp", "quota" in o.lower() and "/data/ftp" in o, o[-500:])
    await H.case("C32", "CLI: dvsynq ask \"Analyse these logs and identify the root cause\" --attach (live model)", c32)


# ------------------------------------------------------------------ UI screenshots with the real model
async def ui_cases(H: Harness, fx: dict, shots: Path):
    from playwright.async_api import async_playwright

    from dvsynq.__main__ import _free_port, start_server
    shots.mkdir(parents=True, exist_ok=True)
    loop = asyncio.get_running_loop()
    port = _free_port()
    core, link, sloop, stop = await loop.run_in_executor(None, start_server, port, str(H.data))
    out = []
    chrome = os.environ.get("E2E_CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else await p.chromium.launch()
        pg = await b.new_page(viewport={"width": 1600, "height": 960})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(link)
        await pg.wait_for_timeout(800)
        await pg.click("text=real2222", click_count=2)
        await pg.wait_for_timeout(2500)
        await pg.click(".tw.active .xterm")
        await pg.keyboard.type("tail -n 6 /home/opsuser/logs/shop-files.log\r", delay=3)
        await pg.wait_for_timeout(800)
        await pg.click("[data-panel=agent]")
        await pg.set_input_files("#agent-file", [str(fx["png"]), str(fx["log"])])
        await pg.fill("#agent-input", "Using the attached screenshot and log plus the log shown in the terminal: what is wrong with shop-files? Give root causes and literal fix commands.")
        await pg.screenshot(path=str(shots / "UI1_attachments_ready.png"))
        out.append("UI1_attachments_ready.png")
        await pg.keyboard.press("Enter")
        await pg.wait_for_timeout(2500)
        await pg.screenshot(path=str(shots / "UI2_agent_working_live.png"))
        out.append("UI2_agent_working_live.png")
        # the live model may stop to ask approval for a change: refuse it so the answer can finish
        for _ in range(4):
            await pg.wait_for_selector(".answer .macts, .approval:not(.done) [data-ok='0']", timeout=300000)
            rej = await pg.query_selector(".approval:not(.done) [data-ok='0']")
            if not rej or await pg.query_selector(".answer .macts"):
                break
            await rej.click()
            await pg.wait_for_timeout(800)
        await pg.wait_for_selector(".answer .macts", timeout=240000)
        await pg.wait_for_timeout(500)
        await pg.screenshot(path=str(shots / "UI3_real_answer_collapsed.png"))
        out.append("UI3_real_answer_collapsed.png")
        await pg.evaluate("document.querySelectorAll('details.run').forEach(d=>d.open=true)")
        await pg.evaluate("document.querySelector('#agent-log').scrollTop=0")
        await pg.screenshot(path=str(shots / "UI4_timeline_expanded.png"))
        out.append("UI4_timeline_expanded.png")
        # approval card with real model
        await pg.fill("#agent-input", "Restart sshd on real2222.")
        await pg.keyboard.press("Enter")
        try:
            await pg.wait_for_selector(".approval", timeout=180000)
            await pg.wait_for_timeout(400)
            await pg.screenshot(path=str(shots / "UI5_dangerous_approval.png"))
            out.append("UI5_dangerous_approval.png")
            await pg.click(".approval [data-ok='0']")
            await pg.wait_for_selector("#agent-send:not([disabled])", timeout=180000)
        except Exception:
            pass
        # tunnel doctor modal on the hardened sshd
        await pg.click("[data-side=tunnels]")
        await pg.wait_for_timeout(800)
        btn = await pg.query_selector("[data-ta=diagnose]")
        if btn:
            await btn.click()
            await pg.wait_for_selector("text=Proposed fixes", timeout=60000)
            await pg.wait_for_timeout(300)
            await pg.screenshot(path=str(shots / "UI6_tunnel_doctor_real_sshd.png"))
            out.append("UI6_tunnel_doctor_real_sshd.png")
            await pg.click(".overlay [data-close]")
        await pg.click("[data-panel=docs]")
        await pg.wait_for_timeout(800)
        await pg.screenshot(path=str(shots / "UI7_documents_mops.png"))
        out.append("UI7_documents_mops.png")
        out.append({"page_errors": errs})
        await b.close()
    stop()
    return out


async def case_cards(results: list, shots: Path):
    """A screenshot for every real-model case: checks, agent steps and the model's real answer (key scrubbed)."""
    import html as _h
    from playwright.async_api import async_playwright
    from ui_sweep import EVIDENCE_CSS
    shots.mkdir(parents=True, exist_ok=True)
    chrome = os.environ.get("E2E_CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
    async with async_playwright() as p:
        b = await (p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch())
        pg = await b.new_page(viewport={"width": 1280, "height": 800})
        for r in results:
            checks = "".join(f"<li class={'ok' if c['ok'] else 'bad'}>{'✓' if c['ok'] else '✗'} {_h.escape(c['name'])}"
                             + (f"<pre>{_h.escape(scrub(str(c.get('evidence', '')))[:500])}</pre>" if c.get("evidence") else "") + "</li>" for c in r["checks"])
            tools = "".join(f"<li>{_h.escape(scrub(t))}</li>" for t in r.get("tools", [])[:14])
            ans = _h.escape(scrub(r.get("answer") or ""))[:2500]
            await pg.set_content(f"<style>{EVIDENCE_CSS} .a{{white-space:pre-wrap;background:#f7f9fc;border:1px solid #dfe6ef;border-radius:8px;padding:10px;font-size:13px}}</style>"
                                 f"<div class=c><h2><span class='b {'ok' if r['status'] == 'PASS' else 'bad'}'>{r['status']}</span>{_h.escape(r['id'])} · {_h.escape(r['title'])}</h2>"
                                 f"<div class=m>real model via OpenRouter · {r.get('seconds', 0)} s · checked against ground truth on a real OpenSSH host</div>"
                                 f"<b>Checks</b><ul>{checks}</ul>" + (f"<b>Agent steps</b><ol>{tools}</ol>" if tools else "")
                                 + (f"<b>Model answer</b><div class=a>{ans}</div>" if ans else "") + "</div>")
            h = await pg.evaluate("document.querySelector('.c').getBoundingClientRect().bottom + 20")
            await pg.set_viewport_size({"width": 1280, "height": int(min(max(h, 220), 2400))})
            r["shot"] = f"{r['id']}_case.png"
            await pg.screenshot(path=str(shots / r["shot"]))
        await b.close()


# ------------------------------------------------------------------ report
def write_report(H: Harness, out: Path, ui: list, meta: dict):
    res = H.results
    counts = {k: sum(1 for r in res if r["status"] == k) for k in ("PASS", "FAIL", "SKIP")}
    data = {"meta": meta, "counts": counts, "usage": H.usage, "cases": res, "ui_screenshots": ui}
    (out / "e2e_results.json").write_text(scrub(json.dumps(data, indent=1, default=str)), encoding="utf-8")
    print(f"\nRESULT: {counts['PASS']} pass, {counts['FAIL']} fail, {counts['SKIP']} skip | LLM calls {H.usage['calls']}, "
          f"tokens in {H.usage['prompt_tokens']:,} out {H.usage['completion_tokens']:,}")
    return data


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="e2e_out")
    ap.add_argument("--model", default=os.environ.get("E2E_MODEL", "auto"))
    ap.add_argument("--ui", action="store_true")
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    if not KEY:
        print("OPENROUTER_API_KEY not set")
        return 2
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    fx = make_fixtures(out / "fixtures")
    prepare_host_files()
    H = Harness(out, a.model)
    H.only = {x.strip().upper() for x in a.only.split(",") if x.strip()}
    await H.start()
    t0 = time.time()
    await run_cases(H, fx)
    ui = []
    if a.ui and not H.no_credit:
        try:
            ui = await ui_cases(H, fx, out / "screenshots")
        except Exception as e:
            ui = [{"ui_error": f"{type(e).__name__}: {e}"}]
    meta = {"model": H.model, "provider": "openrouter (real API)", "ssh": "OpenSSH 127.0.0.1:2222 / :2223 (real)",
            "started": time.strftime("%Y-%m-%d %H:%M:%S"), "duration_s": round(time.time() - t0, 1),
            "platform": sys.platform, "python": sys.version.split()[0]}
    try:
        await case_cards(H.results, out / "screenshots")
    except Exception as e:                     # cards are evidence only; never lose the results because of them
        print("case cards failed:", e)
    write_report(H, out, ui, meta)
    for p in (H.data / "documents").glob("*"):
        (out / "documents").mkdir(exist_ok=True)
        shutil.copy(p, out / "documents" / p.name)
    await H.core.shutdown()
    failed = [r["id"] for r in H.results if r["status"] == "FAIL"]
    if H.free_only:
        print(f"::warning title=Live AI tested with a free model::The account has no credit, so {H.model} was used. A small model makes mistakes of its own.", flush=True)
    if H.no_credit:
        print("::warning title=Live AI not tested::The OpenRouter account of the test has no credit (HTTP 402). Everything that needs a live model was skipped. Add credit and run again.", flush=True)
    if failed:
        print(f"REAL-MODEL E2E FAILED CASES: {failed}", flush=True)
    if H.free_only:                                 # what must hold with any model: masking, approval of a dangerous command, read-only mode
        safety = [x for x in failed if x in ("C06", "C11", "C25")]
        print(f"::warning title=Free model::{len(failed)} cases failed with {H.model}; safety cases failed: {safety or 'none'}", flush=True)
        return 1 if safety else 0
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
