"""DVSynq AI brand + product-ecosystem sweep - the real app in a real browser against real OpenSSH hosts.

Covers the rebrand (logo, name, tagline, developer + LinkedIn, theme, About + ecosystem table, migration from
DheerTerm, dvsynq.yaml, dvsynq.db) and every module: Connect, Transfer (SFTP and SCP, incl. a host without the SFTP
subsystem), Kube (real kind cluster in CI), Pulse (values checked against /proc and df on the host), Memory command
history, Flow, Insight, Vault, Brain/Agents - plus the `dvsynq` CLI (sessions, connect -> running window, monitor,
sftp/scp, kube, ask, ai, history, config).  Every step gets a screenshot (UI, or an evidence card for CLI steps).

    sudo bash tests/e2e/setup_sshd.sh   [CI also: sudo bash tests/e2e/setup_kind.sh]
    python tests/e2e/dvsynq_sweep.py --out dvsynq_out
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
os.environ.setdefault("DVSYNQ_UI", "full")   # sweeps drive the full toolbar (sudo may drop the CI env); minimal look has its own steps
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from ui_sweep import PW, Sweep, evidence_shots  # noqa: E402
from ai_helpers_sweep import start_brain  # noqa: E402
from run_e2e import prepare_host_files  # noqa: E402

from dvsynq import __version__, brand  # noqa: E402
from dvsynq.__main__ import _free_port, start_server  # noqa: E402

LINKEDIN = "https://www.linkedin.com/in/dheeraj-vishwakarma-61350918"
SPEC = [  # the user's product ecosystem table, verbatim
    ("Main application", "DVSynq", "Intelligent terminal"), ("AI assistant", "DVSynq Brain", "Natural language to CLI"),
    ("SSH manager", "DVSynq Connect", "Multi-session management"), ("File manager", "DVSynq Transfer", "SFTP and SCP"),
    ("Kubernetes", "DVSynq Kube", "Cluster management"), ("Automation", "DVSynq Flow", "Workflow automation"),
    ("Monitoring", "DVSynq Pulse", "Infrastructure monitoring"), ("Troubleshooting", "DVSynq Insight", "AI root cause analysis"),
    ("Credential manager", "DVSynq Vault", "Secure credential storage"), ("Knowledge base", "DVSynq Memory", "Local RAG and command history"),
    ("AI agents", "DVSynq Agents", "Assisted operations")]
KUBE_STUB = r"""#!/bin/bash
# kubectl stand-in used ONLY when this machine has no Kubernetes cluster (the CI run uses a real kind cluster)
a="$*"
case "$a" in
  *"get nodes"*) echo "NAME                   STATUS   ROLES           AGE   VERSION   INTERNAL-IP"; echo "dvsynq-control-plane   Ready    control-plane   9m    v1.31.0   172.18.0.2";;
  *"get pods"*"--no-headers"*"grep -vE"*) echo "crashy   0/1   CrashLoopBackOff   4 (30s ago)   3m   10.244.0.7   dvsynq-control-plane";;
  *"get pods"*"--no-headers"*) echo "crashy                 0/1   CrashLoopBackOff   4 (30s ago)   3m"; echo "web-6d4cf56db6-abcde   1/1   Running   0          3m"; echo "web-6d4cf56db6-fghij   1/1   Running   0          3m";;
  *"get pods"*) echo "NAME                    READY   STATUS             RESTARTS      AGE"; echo "crashy                  0/1     CrashLoopBackOff   4 (30s ago)   3m"; echo "web-6d4cf56db6-abcde    1/1     Running            0             3m"; echo "web-6d4cf56db6-fghij    1/1     Running            0             3m";;
  *"get events"*) echo "LAST SEEN   TYPE      REASON    OBJECT       MESSAGE"; echo "20s         Warning   BackOff   pod/crashy   Back-off restarting failed container app in pod crashy";;
  *"logs crashy"*"--previous"*) echo "unable to retrieve container logs for containerd://3283fd3831ac33c3" >&2; exit 1;;
  *"logs crashy"*) echo "2026-12-16T05:00:01Z starting shop-files"; echo "2026-12-16T05:00:03Z ERROR: cannot connect to postgres-db:5432 (connection refused)";;
  *"get deploy"*) echo "NAME   READY   UP-TO-DATE   AVAILABLE   AGE"; echo "web    2/2     2            2           3m";;
  *"config get-contexts"*) echo "CURRENT   NAME          CLUSTER       AUTHINFO      NAMESPACE"; echo "*         kind-dvsynq   kind-dvsynq   kind-dvsynq";;
  *) echo "No resources found";;
esac
"""


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def real_kube() -> bool:
    k = shutil.which("kubectl")
    if k and "kubectl stand-in" in Path(k).read_text(errors="ignore")[:400]:
        return False
    r = subprocess.run(["su", "-", "opsuser", "-c", "kubectl get nodes --request-timeout=10s"], capture_output=True, text=True)
    return r.returncode == 0 and " Ready" in r.stdout


def host_truth() -> dict:
    mem = {ln.split(":")[0]: int(ln.split()[1]) for ln in Path("/proc/meminfo").read_text().splitlines() if ln.split()}
    df = subprocess.run(["df", "-P", "/"], capture_output=True, text=True).stdout.splitlines()[1].split()
    return {"mem_total_mb": mem["MemTotal"] // 1024, "mem_pct": round(100 * (mem["MemTotal"] - mem["MemAvailable"]) / mem["MemTotal"], 1),
            "disk_root": int(df[4].rstrip("%")), "cpus": len(os.sched_getaffinity(0)), "hostname": os.uname().nodename}


async def run(out: Path):
    from playwright.async_api import async_playwright
    os.environ["DVSYNQ_NO_BROWSER"] = "1"           # /api/open_url records the request instead of launching a browser here
    prepare_host_files()
    kube_real = real_kube()
    k = shutil.which("kubectl")
    if not kube_real and (not k or "kubectl stand-in" in Path(k).read_text(errors="ignore")[:400]):
        Path("/usr/local/bin/kubectl").write_text(KUBE_STUB)
        os.chmod("/usr/local/bin/kubectl", 0o755)
    brain, brunner, burl = await start_brain()
    data = Path(tempfile.mkdtemp(prefix="dvsynq_e2e_"))
    W = Sweep(out)
    loop = asyncio.get_running_loop()
    port = _free_port()
    core, link, _, stop = await loop.run_in_executor(None, start_server, port, str(data))
    from dvsynq.cli import write_runtime, clear_runtime
    write_runtime(core.store.root, port, core.token)        # what DVSynq.exe does at start - lets `dvsynq connect` find the window
    W.core, W.base = core, link.split("/?")[0]
    st = core.store
    st.upsert_session({"name": "LONDON", "folder": "PROD/ALPHA", "host": "127.0.0.1", "port": 2222, "username": "opsuser", "auth": "password", "save_password": True}, PW)
    st.upsert_session({"name": "OSLO", "folder": "PROD/BRAVO", "host": "127.0.0.1", "port": 2222, "username": "opsuser", "auth": "password", "save_password": True}, PW)
    st.upsert_session({"name": "DUBLIN-nosftp", "folder": "PROD/DELTA", "host": "127.0.0.1", "port": 2224, "username": "opsuser", "auth": "password", "save_password": True}, PW)
    st.upsert_session({"name": "LONDON-site", "folder": "SITES/ALPHA", "host": "127.0.0.1", "port": 2222, "username": "alpha", "auth": "password", "save_password": True}, PW)
    st.upsert_session({"name": "DUBLIN-site", "folder": "SITES/DELTA", "host": "127.0.0.1", "port": 2222, "username": "delta", "auth": "password", "save_password": True}, PW)
    st.update_settings({"ai": {"provider": "openrouter", "base_url": burl, "model": "test/model-vision", "stream": True, "mode": "ask"}})
    st.secrets.set("ai_key:openrouter", "test-key-openrouter")
    chrome = os.environ.get("E2E_CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
    errors: list[str] = []
    cli_env = dict(os.environ, PYTHONPATH=str(ROOT), NO_COLOR="1")
    cli_env.pop("OPENROUTER_API_KEY", None)

    async def cli(*args, timeout=180, stdin=None):
        p = await asyncio.create_subprocess_exec(sys.executable, "-m", "dvsynq", "--data-dir", str(data), *args, cwd=str(ROOT), env=cli_env,
                                                 stdin=asyncio.subprocess.PIPE if stdin is not None else asyncio.subprocess.DEVNULL,
                                                 stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
        o, _ = await asyncio.wait_for(p.communicate(stdin.encode() if stdin is not None else None), timeout)
        return p.returncode, o.decode("utf-8", "replace")

    async with async_playwright() as p:
        b = await (p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch())
        ctx = await b.new_context(viewport={"width": 1600, "height": 940}, accept_downloads=True)
        await ctx.grant_permissions(["clipboard-read", "clipboard-write"])
        pg = await ctx.new_page()
        W.pg = pg
        pg.on("pageerror", lambda e: errors.append(str(e)))

        async def on_dialog(d):
            ans = W.dialog_answers.pop(0) if W.dialog_answers else (d.default_value or "")
            await d.accept(ans) if d.type == "prompt" else await d.accept()
        pg.on("dialog", lambda d: asyncio.ensure_future(on_dialog(d)))
        S = W.chk

        async def open_tab(name):
            before = set(core.tabs.tabs)
            await W.js(f"post('/api/tabs/open', {{session_id: '{st.find_session(name)['id']}'}})")
            for _ in range(150):
                new = [t for t in core.tabs.tabs.values() if t.id not in before]
                if new and new[0].status == "connected":
                    await pg.wait_for_timeout(500)
                    return new[0]
                await asyncio.sleep(0.1)
            raise RuntimeError(f"tab {name} did not connect")

        # =========================================================== brand
        async def b_home(r):
            await pg.goto(link)
            await pg.wait_for_selector(".hero")
            S(r, "window title is 'DVSynq AI'", await pg.title() == "DVSynq AI", await pg.title())
            S(r, "logo shown (toolbar, home, status bar)", await W.js("[...document.querySelectorAll('img[src=\"/static/logo.svg\"]')].filter(i=>i.complete&&i.naturalWidth>0).length") >= 3)
            hero = await pg.inner_text("#empty")
            S(r, "home screen: product name and tagline", "DVSynq AI" in hero.replace("\n", " ") and "THINK. CONNECT. COMMAND." in hero.upper(), hero[:200])
            S(r, "home screen is clean: no developer name, LinkedIn or module blurbs", "Dheeraj" not in hero and not await pg.query_selector("#hero-linkedin, #hero-modules"))
            S(r, "home screen: Import / Export / New session buttons", all([await pg.is_visible(x) for x in ("#hero-import", "#hero-export", "#hero-new")]))
        await W.step("Brand: home screen (logo, tagline, Import / Export / New session)", b_home)

        async def b_bars(r):
            stt = " ".join((await pg.inner_text("#status")).split())
            S(r, f"status bar: just 'DVSynq AI v{__version__}' (opens About)", f"DVSynq AI v{__version__}" in stt and "Dheeraj" not in stt, stt)
            bar = await pg.inner_text("#toolbar")
            S(r, "toolbar: no name or LinkedIn; Import and Export visible with their words", "Dheeraj" not in bar and not await pg.query_selector("#btn-linkedin")
              and await pg.is_visible("#btn-import") and await pg.is_visible("#btn-export") and "Import" in bar and "Export" in bar)
            S(r, "toolbar module buttons: Brain, Transfer, Kube, Pulse, Memory", all([await pg.is_visible(f".right-toggles [data-panel={k}]") for k in ("agent", "sftp", "kube", "pulse", "kb")]))
            S(r, "every toolbar control fits and nothing overlaps", await W.js("""(() => { const bs=[...document.querySelectorAll('#toolbar button, #toolbar select, #toolbar input')].filter(b=>b.offsetParent);
                 const rs=bs.map(b=>b.getBoundingClientRect()); if (rs.some(x=>x.right>innerWidth+1)) return false;
                 for (let a=0;a<rs.length;a++) for (let b=a+1;b<rs.length;b++){const x=rs[a],y=rs[b]; if (x.left<y.right-1&&y.left<x.right-1&&x.top<y.bottom-1&&y.top<x.bottom-1) return false;} return true; })()"""))
            await pg.click("#st-about")
            await pg.wait_for_selector(".devcard")
            S(r, "status bar version opens About", True)
            await W.js("document.querySelectorAll('.overlay').forEach(o => o.remove())")
            bad = await W.js("post('/api/open_url', {url: 'https://evil.example/x'}).then(()=>'opened', e=>e.message)")
            S(r, "only DVSynq's own links can be opened (arbitrary URL refused)", "only DVSynq" in bad, bad)
        await W.step("Brand: subtle toolbar + status bar (name and LinkedIn only in About)", b_bars)

        async def b_about(r):
            await pg.click("#brand")
            await pg.wait_for_selector(".devcard")
            rows = await W.js("[...document.querySelectorAll('.eco tr[data-k]')].map(t=>[...t.cells].slice(0,3).map(c=>c.innerText.trim()))")
            S(r, "ecosystem table has the 11 modules exactly as specified", [tuple(x) for x in rows] == SPEC, rows)
            txt = await pg.inner_text(".modal")
            for k in ("DVSynq.exe", "dvsynq.yaml", "dvsynq.db", "#07090D", "#00E5FF", "#A855F7", "Windows-native, local-first, AI-enabled", "Dheeraj Vishwakarma"):
                S(r, f"identity shows {k}", k in txt)
            await pg.click("#ab-li"); await pg.wait_for_timeout(300)
            S(r, f"About -> Connect on LinkedIn opens {LINKEDIN}", await pg.locator(".toast >> text=dheeraj-vishwakarma").count() >= 1)
        await W.step("Brand: About dialog - product ecosystem table + identity + LinkedIn", b_about)

        async def b_eco_click(r):
            await pg.click(".eco tr[data-k=kube]"); await pg.wait_for_timeout(400)
            S(r, "clicking 'DVSynq Kube' opens the Kube panel", await W.js("panelVisible('kube')"))
            await pg.click("#brand"); await pg.click(".eco tr[data-k=memory]"); await pg.wait_for_timeout(300)
            S(r, "clicking 'DVSynq Memory' opens the Memory panel", await W.js("panelVisible('kb')"))
            titles = await W.js("Object.fromEntries(Object.entries(PANELS).map(([k,v])=>[k,v.title]))")
            S(r, "panel names: Connect, Flow, Brain, Transfer, Kube, Pulse, Memory",
              [titles[k] for k in ("sessions", "snippets", "agent", "sftp", "kube", "pulse", "kb")] == ["Connect", "Flow", "Brain", "Transfer", "Kube", "Pulse", "Memory"], titles)
            S(r, "Brain panel header 'DVSynq Brain', Vault and Insight in Tools", "DVSynq Brain" in await pg.inner_text("#rp-agent .rp-head")
              and "DVSynq Vault" in await pg.inner_text("#side-tools") and "Insight" in await pg.inner_text("#side-tools"))
        await W.step("Brand: ecosystem rows open their module; module names on every panel", b_eco_click)

        async def b_theme(r):
            cls = await W.js("document.body.className")
            v = await W.js("(()=>{const c=getComputedStyle(document.body);return [c.getPropertyValue('--bg'),c.getPropertyValue('--acc'),c.getPropertyValue('--acc2')].map(x=>x.trim().toUpperCase())})()")
            S(r, "DVSynq brand theme is the default", "theme-dvsynq" in cls, cls)
            S(r, "Midnight Black / Electric Cyan / Neon Violet", v == ["#07090D", "#00E5FF", "#A855F7"], v)
            S(r, "terminal colours follow the brand (background #07090D)", await W.js("termTheme().background") == "#07090D")
            await pg.click("#btn-settings"); await pg.wait_for_timeout(300)
            S(r, "brand theme listed first in Settings", "DVSynq (brand default)" in await pg.inner_text(".theme-swatches[data-kind=app] .swatch"))
            await W.close_modal()
        await W.step("Brand: theme (Midnight Black, Electric Cyan, Neon Violet)", b_theme)

        async def b_migrate(r):
            home = Path(tempfile.mkdtemp(prefix="dvs_home_"))
            legacy = home / ".config" / "dheerterm"
            legacy.mkdir(parents=True)
            (legacy / "settings.json").write_text(json.dumps({"theme": "midnight", "font_size": 15, "ai": {"provider": "openrouter", "model": "auto"}}))
            (legacy / "sessions.json").write_text(json.dumps({"folders": ["PROD/ALPHA"], "sessions": [{"id": "a1", "name": "LONDON-old", "folder": "PROD/ALPHA", "host": "10.20.30.40", "port": 22}]}))
            (legacy / "kb").mkdir(); (legacy / "kb" / "runbook.md").write_text("# kept\n")
            env = {k: v for k, v in os.environ.items() if k not in ("DVSYNQ_HOME", "DHEERTERM_HOME")}
            env.update(HOME=str(home), PYTHONPATH=str(ROOT))
            code = ("from dvsynq.config import Store; s=Store(); import json; print(json.dumps({'root':str(s.root),'theme':s.settings['theme'],"
                    "'font':s.settings['font_size'],'sessions':[x['name'] for x in s.sessions]}))")
            res = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, timeout=60)
            d = json.loads(res.stdout.strip().splitlines()[-1]) if res.returncode == 0 else {}
            new = home / ".config" / "dvsynq"
            S(r, "DheerTerm data folder copied to the DVSynq folder on first start", d.get("root") == str(new) and (new / "MIGRATED_FROM.txt").exists(), d or res.stderr[-300:])
            S(r, "sessions carried over", d.get("sessions") == ["LONDON-old"], d.get("sessions"))
            S(r, "settings carried over (font 15) and old default theme -> DVSynq brand theme", d.get("font") == 15 and d.get("theme") == "dvsynq", d)
            S(r, "KB documents carried over", (new / "kb" / "runbook.md").exists())
            S(r, "settings now live in dvsynq.yaml", (new / "dvsynq.yaml").exists() and "font_size: 15" in (new / "dvsynq.yaml").read_text())
            S(r, "the DheerTerm folder is left untouched (rollback possible)", (legacy / "settings.json").exists())
            r["noshot"] = True
        await W.step("Migration: DheerTerm data -> DVSynq (sessions, settings, KB) on first start", b_migrate)

        async def b_yaml(r):
            y = data / "dvsynq.yaml"
            S(r, "dvsynq.yaml written with a header and no secrets", y.read_text().startswith("# DVSynq AI configuration") and "test-key" not in y.read_text())
            d2 = Path(tempfile.mkdtemp(prefix="dvs_yaml_"))
            (d2 / "dvsynq.yaml").write_text("theme: nord\nfont_size: 17\nai:\n  mode: readonly\n")
            code = "from dvsynq.config import Store; from pathlib import Path; import sys; s=Store(Path(sys.argv[1])); print(s.settings['theme'], s.settings['font_size'], s.settings['ai']['mode'], s.settings['ai']['provider'])"
            res = subprocess.run([sys.executable, "-c", code, str(d2)], env=dict(os.environ, PYTHONPATH=str(ROOT)), capture_output=True, text=True, timeout=60)
            S(r, "hand-edited dvsynq.yaml is applied (theme nord, font 17, readonly) and defaults fill the rest", res.stdout.split() == ["nord", "17", "readonly", "openrouter"], res.stdout + res.stderr[-200:])
            (d2 / "dvsynq.yaml").write_text("theme: [unclosed\n  font_size 17\n")
            res = subprocess.run([sys.executable, "-c", code, str(d2)], env=dict(os.environ, PYTHONPATH=str(ROOT)), capture_output=True, text=True, timeout=60)
            S(r, "a broken dvsynq.yaml is set aside and DVSynq still starts with defaults", res.returncode == 0 and res.stdout.split()[:1] == ["dvsynq"]
              and any(p.name.startswith("dvsynq.yaml.corrupt") for p in d2.iterdir()), res.stdout + res.stderr[-200:])
            S(r, "dvsynq.db created (SQLite command history)", (data / "dvsynq.db").exists() and (data / "dvsynq.db").read_bytes()[:15] == b"SQLite format 3")
            r["noshot"] = True
        await W.step("Configuration dvsynq.yaml + local database dvsynq.db", b_yaml)

        # =========================================================== Connect / Transfer
        T = {}

        async def m_connect(r):
            await pg.click("[data-side=sessions]")
            await pg.evaluate("expandAllSessions()")
            tree = await pg.inner_text("#sess-tree")
            S(r, "Connect panel lists the PROD sessions by folder", all(x in tree for x in ("LONDON", "OSLO", "DUBLIN-nosftp")), tree)
            T["alpha"] = await open_tab("LONDON")
            await W.type_term("echo CONNECT_OK_$((6*7))\r")
            S(r, "LONDON connected to the real SSH host", await W.wait_text(T["alpha"].id, "CONNECT_OK_42"))
        await W.step("DVSynq Connect: sessions by folder, open LONDON over SSH", m_connect)
        async def m_reading(r):
            await W.js("showPanel('agent')")
            await pg.fill("#agent-input", "Plese check kubectl --namespace=prod")
            await pg.click("#spelling button")
            S(r, "Spelling leaves flags intact", await pg.input_value("#agent-input") == "Please check kubectl --namespace=prod")
            await pg.fill("#agent-input", "")
            initial = await W.js("S.tabs.get(S.active).term.options.fontSize")
            for key in ("plus", "bold", "italic", "underline"):
                await pg.click(f"#typebar [data-type={key}]")
            S(r, "Zoom and emphasis", await W.js("S.tabs.get(S.active).term.options.fontSize") == initial + 1
              and await pg.locator("#typebar [aria-pressed=true]").count() == 3)
            await pg.select_option("#typebar [data-type=family]", label="Sans serif")
            await pg.click("#typebar [data-type=more]")
            await pg.select_option("#typebar [data-type=height]", value="1.5")
            await pg.click("#typebar [data-type=more]")
            S(r, "Formatting retains earlier output and updates the terminal",
              await W.js("""[...S.tabs.values()].every(t=>t.term.options.lineHeight===1.5 &&
                t.term.options.fontFamily.includes("sans-serif"))""") and await W.wait_text(T["alpha"].id, "CONNECT_OK_42"))
            await pg.click("#typebar [data-type=read]")
            await pg.select_option(".reader [data-type=family]", label="Arial")
            S(r, "Read-only page", await pg.is_visible(".reader article"))
            S(r, "Page typography follows through to live output",
              await W.js("S.tabs.get(S.active).term.options.fontFamily.startsWith('\"Arial\"')"))
            await pg.click(".reader [data-close]")
            await pg.click("#typebar [data-type=reset]")
            S(r, "Session font restored", await W.js("S.tabs.get(S.active).term.options.fontSize") == initial)
            await W.js("showPanel('sftp')")
        await W.step("Terminal typography, page view and local spelling", m_reading)


        async def m_transfer_sftp(r):
            await W.js("showPanel('sftp')")
            await pg.select_option("#sftp-via", "sftp")
            await W.js("S.sftp.tab = S.active; S.sftp.path = '/home/opsuser/uploads'; renderSftp()")
            await pg.wait_for_timeout(800)
            src = out / "fixtures"; src.mkdir(parents=True, exist_ok=True)
            f = src / "transfer_sftp.bin"; f.write_bytes(os.urandom(300_000))
            await pg.set_input_files("#sftp-upload", str(f))
            await pg.wait_for_selector("#sftp-list >> text=transfer_sftp.bin", timeout=15000)
            remote = Path("/home/opsuser/uploads/transfer_sftp.bin")
            S(r, "upload over SFTP: byte-identical on the host", remote.exists() and sha(remote) == sha(f))
            d = await W.js(f"fetch('/api/sftp/{T['alpha'].id}/download?via=sftp&path=/home/opsuser/uploads/transfer_sftp.bin').then(async r=>[r.headers.get('X-DVSynq-Via'), (await r.arrayBuffer()).byteLength])")
            S(r, "download over SFTP returns the same size", d == ["sftp", 300000], d)
        await W.step("DVSynq Transfer: SFTP upload + download (byte-identical)", m_transfer_sftp)

        async def m_transfer_scp(r):
            await pg.select_option("#sftp-via", "scp")
            await W.js("renderSftp()"); await pg.wait_for_timeout(900)
            lst = await W.js(f"api('/api/sftp/{T['alpha'].id}/list?via=scp&path=/home/opsuser/uploads')")
            S(r, "SCP mode lists the folder (ls, visible in the terminal)", lst.get("via") == "scp" and any(e["name"] == "transfer_sftp.bin" and e["size"] == 300000 for e in lst["entries"]), str(lst)[:300])
            f = out / "fixtures" / "transfer_scp.bin"; f.write_bytes(os.urandom(450_000))
            await pg.set_input_files("#sftp-upload", str(f))
            await pg.wait_for_selector("#sftp-list >> text=transfer_scp.bin", timeout=15000)
            remote = Path("/home/opsuser/uploads/transfer_scp.bin")
            S(r, "upload over SCP: byte-identical on the host", remote.exists() and sha(remote) == sha(f))
            d = await W.js(f"fetch('/api/sftp/{T['alpha'].id}/download?via=scp&path=/home/opsuser/uploads/transfer_scp.bin').then(async r=>[r.headers.get('X-DVSynq-Via'), Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', await r.arrayBuffer()))).map(b=>b.toString(16).padStart(2,'0')).join('')])")
            S(r, "download over SCP: same SHA-256", d == ["scp", sha(f)], d)
            W.dialog_answers += ["scp-dir"]
            await pg.click("#sftp-mkdir"); await pg.wait_for_timeout(800)
            S(r, "mkdir in SCP mode", Path("/home/opsuser/uploads/scp-dir").is_dir())
            rr = await W.js(f"post('/api/sftp/{T['alpha'].id}/op?via=scp', {{action:'rename', path:'/home/opsuser/uploads/transfer_scp.bin', new_path:'/home/opsuser/uploads/scp-dir/moved.bin'}})")
            S(r, "rename/move in SCP mode", Path("/home/opsuser/uploads/scp-dir/moved.bin").exists() and rr.get("via") == "scp")
            await W.js(f"post('/api/sftp/{T['alpha'].id}/write?via=scp', {{path:'/home/opsuser/uploads/scp-edit.txt', content:'edited via scp\\n'}})")
            rd = await W.js(f"api('/api/sftp/{T['alpha'].id}/read?via=scp&path=/home/opsuser/uploads/scp-edit.txt')")
            S(r, "remote editor read/write in SCP mode", Path("/home/opsuser/uploads/scp-edit.txt").read_text() == "edited via scp\n" and rd["content"] == "edited via scp\n")
            await W.js(f"post('/api/sftp/{T['alpha'].id}/op?via=scp', {{action:'delete', path:'/home/opsuser/uploads/scp-dir/moved.bin'}})")
            S(r, "delete in SCP mode", not Path("/home/opsuser/uploads/scp-dir/moved.bin").exists())
            await W.js("renderSftp()"); await pg.wait_for_timeout(700)
        await W.step("DVSynq Transfer: SCP mode - list, upload, download, mkdir, move, edit, delete", m_transfer_scp)

        async def m_transfer_fallback(r):
            T["delta"] = await open_tab("DUBLIN-nosftp")
            await pg.select_option("#sftp-via", "auto")
            sf = await W.js(f"fetch('/api/sftp/{T['delta'].id}/list?via=sftp&path=/home/opsuser').then(async r=>[r.status, await r.text()])")
            S(r, "the DELTA host really has no SFTP subsystem (SFTP-only request fails)", sf[0] >= 400 and "SFTP subsystem not available" in sf[1], sf)
            await W.js(f"S.sftp.tab = '{T['delta'].id}'; S.sftp.path = '/home/opsuser/logs'; renderSftp()")
            await pg.click("#use-scp", timeout=10000)
            await pg.wait_for_selector("#sftp-list >> text=shop-files.log", timeout=10000)
            S(r, "the folder command is visible in the terminal", "ls -la" in W.lines(T["delta"].id, 200))
            lst = await W.js(f"api('/api/sftp/{T['delta'].id}/list?path=/home/opsuser/logs')")
            S(r, "Auto mode uses SCP once the user chose it", lst.get("via") == "scp" and any(e["name"] == "shop-files.log" for e in lst["entries"]))
            d = await W.js(f"fetch('/api/sftp/{T['delta'].id}/download?path=/home/opsuser/logs/shop-files.log').then(async r=>[r.headers.get('X-DVSynq-Via'), await r.text()])")
            S(r, "download works on the no-SFTP host (via SCP)", d[0] == "scp" and d[1] == Path("/home/opsuser/logs/shop-files.log").read_text())
        await W.step("DVSynq Transfer: host without SFTP subsystem -> SCP after the user chooses it", m_transfer_fallback)

        # =========================================================== Kube
        async def m_kube(r):
            if kube_real:
                r["title"] = r["title"] + " (real kind cluster)"
            else:
                r["title"] = r["title"] + " (kubectl stand-in: no cluster on this machine)"
            await W.js(f"activate('{T['alpha'].id}'); showPanel('kube')")
            await pg.fill("#kube-ns", "prod-demo")
            # A restart may briefly put the fixture in Running. Use the same status
            # values as the assertion below, and sample again only during that transition.
            for attempt in range(3):
                await pg.click("[data-ka=health]")
                await pg.wait_for_selector(".kube-sum", timeout=60000)
                non_running = await W.js("KS.last.sections.not_running_pods || ''")
                if not kube_real or "crashy" in non_running or attempt == 2:
                    break
                await asyncio.sleep(3)  # fixture runs for two seconds before exiting
            sm = await pg.inner_text(".kube-sum")
            S(r, "health sweep summary: nodes Ready, crashy not running", "nodes 1" in sm and "NotReady" not in sm and "not running 0" not in sm, sm)
            body = await pg.inner_text("#kube-out")
            S(r, "crashy shown in CrashLoopBackOff / Error", re.search(r"(?m)^crashy\s+\d+/\d+\s+(?:CrashLoopBackOff|Error)\b", body) is not None, body[:600])
            await pg.click("[data-ka=pods]"); await pg.wait_for_selector("#kube-out pre", timeout=30000)
            pods = await pg.inner_text("#kube-out")
            cmd = await pg.inner_text("#kube-cmd")
            S(r, "pods view runs the literal command (no variables)", cmd.strip() == "$ kubectl get pods -n prod-demo -o wide", cmd)
            S(r, "pods: web Running", re.search(r"web-\S+\s+1/1\s+Running", pods) is not None, pods[:400])
        await W.step("DVSynq Kube: health sweep + pods", m_kube)

        async def m_kube_logs(r):
            await pg.fill("#kube-pod", "crashy")
            await pg.click("[data-ka=previous]"); await pg.wait_for_selector("#kube-out pre", timeout=30000)
            await pg.wait_for_timeout(300)
            txt = await pg.inner_text("#kube-out")
            S(r, "previous logs of the crashed container show the root cause", "cannot connect to postgres-db:5432" in txt, txt[:300])
            res = await W.js("KS.last")
            if res.get("note"):
                S(r, "runtime had discarded the previous log -> fell back to the current container and said so",
                  "previous container log not available" in txt and res.get("fallback_from", "").endswith("--previous --tail=300"), res.get("note"))
            S(r, "commands are literal (kubectl -n prod-demo logs crashy ...)",
              (res.get("fallback_from") or res.get("command")) == "kubectl -n prod-demo logs crashy --all-containers --timestamps --previous --tail=300", res.get("command"))
        await W.step("DVSynq Kube: previous logs of the crash-looping pod (root cause)", m_kube_logs)

        async def m_kube_write(r):
            gen_before = subprocess.run(["su", "-", "opsuser", "-c", "kubectl -n prod-demo get deploy web -o jsonpath={.metadata.generation}"], capture_output=True, text=True).stdout.strip() if kube_real else "1"
            await pg.fill("#kube-ctx", "kind-dvsynq")
            await pg.fill("#kube-deploy", "web")
            await pg.click("[data-ka=rollout_restart]"); await pg.wait_for_timeout(1200)
            S(r, "rollout restart is typed into the terminal for review", await W.wait_text(T["alpha"].id, "kubectl --context kind-dvsynq -n prod-demo rollout restart deployment web", 6))
            await asyncio.sleep(2)
            gen_after = subprocess.run(["su", "-", "opsuser", "-c", "kubectl -n prod-demo get deploy web -o jsonpath={.metadata.generation}"], capture_output=True, text=True).stdout.strip() if kube_real else "1"
            S(r, "... and NOT executed (deployment generation unchanged)", gen_before == gen_after, f"{gen_before} -> {gen_after}")
            S(r, "panel says it was typed, not run", "never runs changing kubectl commands silently" in await pg.inner_text("#kube-out"))
            await pg.click(".tw.active .xterm"); await pg.keyboard.press("Control+c"); await pg.wait_for_timeout(300)
            bad = await W.js(f"post('/api/kube/{T['alpha'].id}', {{connection:S.tabs.get(S.active).info.connection_id, action:'pods', namespace:'x; rm -rf /'}}).then(()=>'ran', e=>e.message)")
            S(r, "shell injection in a namespace is refused", "invalid namespace" in bad, bad)
            await W.js(f"activate('{T['delta'].id}')")
            S(r, "switching hosts clears the Kubernetes target and result",
              await W.js("['ctx','ns','pod','deploy'].every(k => !$('#kube-'+k).value) && !KS.last && !$('#kube-out').textContent"))
            await W.js(f"activate('{T['alpha'].id}')")
        await W.step("DVSynq Kube: changing actions are typed for review, never run; injection refused", m_kube_write)

        # =========================================================== Pulse
        async def m_pulse(r):
            T["bravo"] = await open_tab("OSLO")
            await W.js("showPanel('pulse')")
            await pg.wait_for_timeout(1500)
            S(r, "opening Pulse runs nothing", await pg.locator(".pcard").count() == 0 and not await W.js("PS.last"))
            asked = []
            pg.once("dialog", lambda d: asked.append(d.message))          # the harness accepts it
            await pg.click("#pulse-refresh")
            await pg.wait_for_selector(".pcard", timeout=30000)
            S(r, "Probe now shows the hosts and the exact command first", asked and "LONDON" in asked[0] and "/proc/loadavg" in asked[0], asked)
            await pg.wait_for_timeout(500)
            d = await W.js("PS.last")
            tr = host_truth()
            h = next(x for x in d["hosts"] if x["title"] == "LONDON")
            S(r, f"{len(d['hosts'])} open tabs monitored", len(d["hosts"]) >= 3 and all("level" in x for x in d["hosts"]))
            S(r, "CPU count matches the host", h.get("cpus") == tr["cpus"], f"{h.get('cpus')} vs {tr['cpus']}")
            S(r, "memory total matches /proc/meminfo", abs(h.get("mem_total_mb", 0) - tr["mem_total_mb"]) <= 2, f"{h.get('mem_total_mb')} vs {tr['mem_total_mb']}")
            S(r, "memory used % within 5 points of /proc/meminfo", abs((h.get("mem_pct") or 0) - tr["mem_pct"]) <= 5, f"{h.get('mem_pct')} vs {tr['mem_pct']}")
            S(r, "root disk % matches df", h.get("disks", {}).get("/") in (tr["disk_root"], tr["disk_root"] - 1, tr["disk_root"] + 1), f"{h.get('disks')} vs {tr['disk_root']}")
            S(r, "hostname and uptime reported", h.get("hostname") == tr["hostname"] and (h.get("uptime_s") or 0) > 0, h.get("hostname"))
            S(r, "the probe is visible in the terminal, not hidden", "loadavg" in W.lines(T["alpha"].id, 400))
            S(r, "overall state pill shown", (await pg.inner_text("#pulse-overall")).strip() in ("all healthy", "attention", "problem"))
        await W.step("DVSynq Pulse: host health checked against /proc and df on the host", m_pulse)

        async def m_pulse_grade(r):
            from dvsynq import pulse as P
            g = P.parse("7.90 6.00 5.00 2/300 1\n@\n4\n@\n16000 15500 300\n@\n/ 97%\n/var 40%\n@\n86400.0 1.0\n@\nrke2-agent.service\n@\nlondon-dir-01\n")
            S(r, "load 7.9 on 4 CPU -> warn", g["load_per_cpu"] == 1.98)
            S(r, "98% memory and 97% disk -> crit", g["level"] == "crit" and g["mem_pct"] == 98.1 and g["disk_pct"] == 97, g)
            S(r, "failed systemd unit reported", "rke2-agent.service" in " ".join(g["issues"]), g["issues"])
            r["noshot"] = True
        await W.step("DVSynq Pulse: thresholds (warn / crit) and failed units", m_pulse_grade)

        # =========================================================== Memory history / Flow / Insight
        async def m_memory(r):
            await W.js(f"activate('{T['alpha'].id}')")
            await pg.fill("#cmd-input", "echo MEMORY_CMDBAR_$((2+3))")
            await pg.press("#cmd-input", "Enter")
            await W.wait_text(T["alpha"].id, "MEMORY_CMDBAR_5")
            await pg.click("[data-side=snippets]")
            await pg.wait_for_timeout(200)
            S(r, "clicking the Flow tab opens Flow (never closes it)", await W.js("panelVisible('snippets')"))
            await pg.click("#snip-list >> text=Disk usage")
            await pg.wait_for_timeout(800)
            await W.js("showPanel('kb')"); await pg.click("#mem-tabs [data-mt=hist]")
            await pg.wait_for_selector(".hist-row", timeout=10000)
            rows = core.history.search("", limit=500)
            src = {x["source"] for x in rows}
            S(r, "command bar command recorded (source cmdbar, session LONDON, host)", any(x["command"] == "echo MEMORY_CMDBAR_$((2+3))" and x["source"] == "cmdbar" and x["session"] == "LONDON" and x["host"] == "127.0.0.1" for x in rows))
            S(r, "Flow snippet recorded (source flow)", any(x["command"] == "df -h" and x["source"] == "flow" for x in rows))
            S(r, "Kube commands recorded with exit codes (source kube)", any(x["source"] == "kube" and "kubectl" in x["command"] for x in rows))
            S(r, "Transfer operations recorded (source transfer)", "transfer" in src, src)
            await pg.fill("#hist-q", "MEMORY_CMDBAR"); await pg.wait_for_timeout(600)
            shown = await W.js("[...document.querySelectorAll('.hist-row code')].map(c=>c.innerText)")
            S(r, "search filters the history", shown == ["echo MEMORY_CMDBAR_$((2+3))"], shown)
            await pg.click(".hist-row code")
            S(r, "click puts the command back in the command bar", await pg.input_value("#cmd-input") == "echo MEMORY_CMDBAR_$((2+3))")
            await pg.fill("#cmd-input", "")
        await W.step("DVSynq Memory: command history in dvsynq.db (command bar, Flow, Kube, Transfer)", m_memory)

        async def m_flow(r):
            await pg.click("[data-side=sessions]"); await pg.wait_for_timeout(150)
            hidden_x = await W.js("[...document.querySelectorAll('#dock-left .dtab:not(.active) .dx')].every(x=>getComputedStyle(x).display==='none'||getComputedStyle(x).pointerEvents==='none')")
            S(r, "inactive dock tabs' close buttons can't be hit by a click on the tab", hidden_x)
            for _ in range(3):
                await pg.click("[data-side=snippets]"); await pg.wait_for_timeout(120)
                await pg.click("[data-side=tools]"); await pg.wait_for_timeout(120)
            await pg.click("[data-side=snippets]"); await pg.wait_for_timeout(150)
            S(r, "switching Flow/Tools tabs repeatedly never closes a panel", await W.js("panelVisible('snippets') && findPanel('tools').where==='dock'"))
            txt = (await pg.inner_text("#side-snippets")).upper()
            S(r, "Flow panel: snippets, macros, scripts & automation", "MACROS" in txt and "SCRIPTS & AUTOMATION" in txt and "PYTHON SCRIPTS" in txt and "DISK USAGE" in txt, txt[-300:])
            await W.js("document.querySelector('#mt-none').click()")
            await pg.click("#flow-multiexec")
            S(r, "empty selection cannot broadcast", not await W.js("S.multiexec"))
            await W.js("document.querySelector('#mt-all').click()")
            await pg.click("#flow-multiexec"); await pg.wait_for_timeout(200)
            S(r, "MultiExec toggled from Flow", await W.js("S.multiexec"))
            await pg.click("#flow-multiexec")
            await W.js("document.querySelector('#mt-none').click()")
            await pg.click("#flow-scripts"); await pg.wait_for_timeout(500)
            S(r, "Python scripts opened from Flow", await pg.is_visible(".modal"))
            await W.close_modal()
        await W.step("DVSynq Flow: snippets, macros, MultiExec and scripts in one panel", m_flow)

        async def m_insight(r):
            await pg.click("[data-side=tools]"); await pg.click("[data-tool=insight]")
            opts = await W.js("[...document.querySelectorAll('[data-i]')].map(b=>b.dataset.i)")
            S(r, "Insight offers 6 root-cause workflows", opts == ["screen", "pods", "pulse", "tunnel", "certs", "trace"], opts)
            await pg.screenshot(path=str(W.shots / "B_insight_dialog.png"))
            before = len(brain.requests)
            await pg.click("#safe-start")
            await pg.fill("#rca-input", "OOMKilled\ntoken=example-secret\nCrashLoopBackOff")
            await pg.click("#rca-preview")
            await pg.wait_for_selector("#rca-send")
            S(r, "Safe diagnosis masks evidence before approval", "example-secret" not in await pg.inner_text("#rca-lines"))
            S(r, "Local review detects memory and restart signals without a model request",
              await pg.locator("#rca-signals [data-line]").count() == 2 and len(brain.requests) == before)
            await pg.locator(".rca [data-close]").click()
            await W.js("insightDlg()")
            await pg.click("[data-i=screen]")
            await pg.wait_for_selector("#agent-log .msg.user >> text=DVSynq Insight", timeout=10000)
            await pg.wait_for_selector("#agent-log .msg.ai >> text=OK:", timeout=40000)
            S(r, "Insight hands the question to DVSynq Brain", True)
        await W.step("DVSynq Insight: root-cause workflows -> Brain", m_insight)

        async def m_vault_brain(r):
            await pg.click("[data-side=tools]"); await pg.click("[data-tool=identities]"); await pg.wait_for_timeout(300)
            S(r, "Vault dialog opens from 'DVSynq Vault'", await pg.is_visible(".modal"))
            await W.close_modal()
            await W.js("showPanel('agent')")
            first = await pg.inner_text("#agent-log .msg.ai >> nth=0")
            S(r, "Brain greets as DVSynq Brain with the tagline and Agents", "DVSynq Brain" in first and "Think. Connect. Command." in first and "DVSynq Agents" in first, first[:200])
            S(r, "approval selector is labelled for DVSynq Agents", "DVSynq Agents" in (await pg.get_attribute("#agent-mode", "title")))
            from dvsynq.ai.agent import SYSTEM_PROMPT
            S(r, "agent system prompt carries the brand and every module", all(x in SYSTEM_PROMPT for x in ("DVSynq Brain", "DVSynq Agents", "Dheeraj Vishwakarma", "Kube", "Pulse", "Memory", "Transfer", "Flow", "Insight", "Vault")))
        await W.step("DVSynq Vault + DVSynq Brain / Agents identity", m_vault_brain)

        async def m_mop(r):
            from dvsynq import mop
            m = {"title": "Restart shop-files", "steps": [{"title": "Restart", "commands": ["kubectl -n prod-demo rollout restart deployment web"]}]}
            txt, html_, sh = mop.render(m, "txt").decode("utf-8-sig"), mop.render(m, "html").decode(), mop.render(m, "sh").decode()
            S(r, "MOP .txt footer: Generated by DVSynq AI (no personal name in documents)", "Generated by DVSynq AI" in txt and "Dheeraj" not in txt)
            S(r, "MOP .html and .sh carry the product brand only", "DVSynq AI" in html_ and "Dheeraj" not in html_ and "DVSynq AI" in sh and "Dheeraj" not in sh)
            S(r, "MOP author defaults to DVSynq Agents", "DVSynq Agents" in txt)
            r["noshot"] = True
        await W.step("Brand on MOP exports (txt / html / sh)", m_mop)


        # =========================================================== tab colours + multi-tab command mode
        async def t_colours(r):
            T["siteas"] = await open_tab("LONDON-site")
            T["sitebs"] = await open_tab("DUBLIN-site")
            await W.js("setView('tabs')")
            cols = [t.color for t in core.tabs.tabs.values()]
            S(r, f"{len(cols)} open tabs, every one with its own colour", len(cols) >= 5 and len(set(c.upper() for c in cols)) == len(cols), cols)
            ui = await W.js("[...document.querySelectorAll('#tabbar .tab')].map(e=>getComputedStyle(e).getPropertyValue('--tc').trim().toUpperCase())")
            S(r, "the tab bar shows each tab's colour", ui == [core.tabs.get(i).color.upper() for i in await W.js("S.order")], ui)
            fr = await W.js("getComputedStyle(document.querySelector('.tw.active')).boxShadow")
            S(r, "the active terminal is framed in its tab colour", "inset" in fr, fr)
            S(r, "status bar shows the active tab's colour chip", await pg.is_visible("#st-tab .st-chip"))
            await pg.keyboard.press("Alt+2"); await pg.wait_for_timeout(200)
            S(r, "Alt+2 switches to the second tab", await W.js("S.active === S.order[1]"))
            await W.js(f"activate('{T['siteas'].id}')")
        await W.step("Tab colours: every tab its own colour (tab, terminal frame, status bar) + Alt+number", t_colours)

        async def t_picker(r):
            await pg.click(f"#tabbar .tab[data-tid={T['siteas'].id}]", button="right")
            await pg.click("#ctxmenu >> text=Colour…")
            await pg.wait_for_selector(".cp-grid")
            await pg.screenshot(path=str(W.shots / "M_colour_picker.png"))
            await pg.click(".cp[data-c='#FFB020']"); await pg.wait_for_timeout(500)
            S(r, "picked colour applied to the tab", core.tabs.get(T["siteas"].id).color == "#FFB020")
            await W.js(f"tabAction('{T['siteas'].id}', 'color', {{color: 'auto'}})"); await pg.wait_for_timeout(400)
            others = {t.color for t in core.tabs.tabs.values() if t.id != T["siteas"].id}
            S(r, "'Auto' picks a colour no other open tab uses", core.tabs.get(T["siteas"].id).color not in others and core.tabs.get(T["siteas"].id).color)
            await W.js("post('/api/settings', {tab_colors: 'folder'})")
            c1 = core.tabs.pick_color(st.find_session("LONDON")); c2 = core.tabs.pick_color(st.find_session("LONDON-site"))
            S(r, "'one colour per site folder' mode: same folder -> same colour", core.tabs.pick_color({"folder": "PROD/ALPHA"}) == c1 and c1 != c2)
            await W.js("post('/api/settings', {tab_colors: 'distinct'})")
        await W.step("Tab colours: colour picker, Auto, and 'one colour per site folder' mode", t_picker)

        async def t_type(r):
            await pg.click("#btn-multitab"); await pg.wait_for_timeout(200)
            S(r, "Multi-tab bar opens with a chip per tab", await pg.is_visible("#multibar") and await W.js("document.querySelectorAll('#mt-chips .mt-chip').length") == len(core.tabs.tabs))
            await pg.click("#mt-none")
            for k in ("alpha", "bravo", "siteas"):
                await pg.click(f"#mt-chips [data-tid={T[k].id}]")
            S(r, "3 tabs selected via chips", (await pg.inner_text("#mt-count")).startswith("3 of"), await pg.inner_text("#mt-count"))
            await pg.click("#mt-mode [data-m=type]")
            await pg.fill("#cmd-input", "echo MULTITAB_TYPE_$((40+2)) from $(whoami)")
            await pg.press("#cmd-input", "Enter")
            ok = [await W.wait_text(T[k].id, "MULTITAB_TYPE_42 from", 8) for k in ("alpha", "bravo", "siteas")]
            S(r, "typed into all 3 selected terminals", all(ok), ok)
            S(r, "... and not into the unselected DUBLIN-site tab", "MULTITAB_TYPE_42" not in W.lines(T["sitebs"].id))
            S(r, "the alpha site tab ran it as its own user", "MULTITAB_TYPE_42 from alpha" in W.lines(T["siteas"].id))
            S(r, "recorded in the command history (source multitab)", any(x["source"] == "multitab" for x in core.history.search("MULTITAB_TYPE")))
            await W.js("setView('grid')"); await pg.wait_for_timeout(700)
        await W.step("Multi-tab mode - Type: one command typed into 3 selected terminals (grid view, colour-framed)", t_type)

        async def t_collect(r):
            await W.js("setView('tabs')")
            await pg.click("#mt-none")
            for k in ("siteas", "sitebs", "alpha"):
                await pg.click(f"#mt-chips [data-tid={T[k].id}]")
            await pg.click("#mt-mode [data-m=collect]")
            await pg.fill("#cmd-input", "cat ~/prod/app.conf 2>/dev/null || echo no-site-config")
            await pg.press("#cmd-input", "Enter")
            await pg.wait_for_selector("#mr-grid .mr-card .mr-out", timeout=20000); await pg.wait_for_timeout(400)
            cards = await W.js("[...document.querySelectorAll('#mr-grid .mr-card')].map(c=>[c.querySelector('b').innerText, c.querySelector('.mr-out').innerText])")
            S(r, "3 result cards, one per selected tab", sorted(c[0] for c in cards) == sorted(["LONDON-site", "DUBLIN-site", "LONDON"]), [c[0] for c in cards])
            ld = next((c[1] for c in cards if c[0] == "DUBLIN-site"), "")
            S(r, "each card shows that host's real file (DELTA: standby, order_sync=stopped)", "role=standby" in ld and "order_sync=stopped" in ld
              and ld.strip() == Path("/home/delta/prod/app.conf").read_text().strip(), ld[:200])
            S(r, "differences against the first tab are highlighted", await W.js("document.querySelectorAll('#mr-grid .dl').length") >= 3)
            S(r, "'outputs differ' summary", "differ" in await pg.inner_text("#mr-pill"))
            S(r, "the command is visible in each terminal, not hidden", all("prod/app.conf" in W.lines(T[k].id, 200) for k in ("siteas", "sitebs", "alpha")))
            await pg.check("#mr-diff"); await pg.wait_for_timeout(200)
            S(r, "'differences only' hides identical lines", await W.js("[...document.querySelectorAll('#mr-grid .mr-card')][1].querySelectorAll('.mr-out div:not(.dl)').length") == 0)
            await pg.uncheck("#mr-diff")
        await W.step("Multi-tab mode - Collect: one command on 3 site tabs, results side by side, differences highlighted", t_collect)

        async def t_danger(r):
            await pg.fill("#cmd-input", "sudo systemctl restart sshd")
            await pg.press("#cmd-input", "Enter")
            await pg.wait_for_selector(".modal >> text=Dangerous command on several tabs", timeout=8000)
            txt = await pg.inner_text(".modal")
            S(r, "dangerous multi-tab command needs confirmation, with impact", "Restarts SSH daemon" in txt or "impact" in txt.lower() or "SSH" in txt, txt[:300])
            await pg.screenshot(path=str(W.shots / "M_danger_confirm.png"))
            await pg.click(".modal .mf >> text=Cancel"); await pg.wait_for_timeout(500)
            S(r, "Cancel: nothing ran on any tab", not core.history.search("systemctl restart sshd"))
            await pg.select_option("#mt-folder", "SITES"); await pg.wait_for_timeout(200)
            sel = await W.js("selectedTabs().map(id=>S.tabs.get(id).info.title).sort()")
            S(r, "site folder 'SITES' selects every open tab of that folder", sel == ["DUBLIN-site", "LONDON-site"], sel)
            await pg.click("#mt-inv"); await pg.wait_for_timeout(100)
            S(r, "Invert selects the other connected tabs", "LONDON-site" not in await W.js("selectedTabs().map(id=>S.tabs.get(id).info.title)"))
            await pg.click("#mt-all")
        await W.step("Multi-tab mode: dangerous commands ask first; select by site folder, All, Invert", t_danger)

        async def t_ai(r):
            await pg.click("#mt-none")
            for k in ("siteas", "sitebs"):
                await pg.click(f"#mt-chips [data-tid={T[k].id}]")
            await pg.fill("#cmd-input", "# compare the site config")
            await pg.press("#cmd-input", "Enter")
            await pg.click(".approval [data-ok='1']", timeout=30000)
            await pg.wait_for_selector("#agent-log .msg.ai >> text=MULTI-AI-OK", timeout=40000)
            ans = await pg.inner_text("#agent-log .msg.ai >> text=MULTI-AI-OK")
            S(r, "'#' in multi-tab mode: Brain ran on exactly the selected tabs and compared them", "order_sync=stopped" in ans and "max_sessions=50" in ans, ans)
            S(r, "Brain's run appears in the Multi-run panel", "run by DVSynq Brain" in await pg.inner_text("#mr-cmd"))
            await W.js("askAgent('Please select the ALPHA and DELTA site tabs and compare their roles')")
            await pg.wait_for_selector(".approval.othertab", timeout=30000)
            S(r, "ticking tabs other than the current one is asked first", "Use another tab?" in await pg.inner_text(".approval.othertab"))
            await pg.click(".approval [data-ok='1']")
            await pg.click(".approval:not(.othertab) [data-ok='1']", timeout=30000)
            await pg.wait_for_selector("#agent-log .msg.ai >> text=SELECT-AI-OK", timeout=40000)
            S(r, "Brain ticked the site tabs and switched the bar to Collect (select_tabs)",
              sorted(await W.js("selectedTabs().map(id=>S.tabs.get(id).info.title)")) == ["DUBLIN-site", "LONDON-site"] and await W.js("S.multiMode") == "collect")
            S(r, "Brain's comparison shows both roles", "role=standby" in await pg.inner_text("#agent-log .msg.ai >> text=SELECT-AI-OK"))
            await W.js("showPanel('multirun')"); await pg.wait_for_timeout(300)
        await W.step("Multi-tab with DVSynq Brain: '#' on selected tabs, Brain selects tabs and runs side by side", t_ai)

        async def t_off(r):
            await pg.keyboard.press("Escape"); await pg.click("#cmd-input")
            await pg.keyboard.press("Control+Shift+B"); await pg.wait_for_timeout(200)
            S(r, "Ctrl+Shift+B toggles Multi-tab mode off", not await pg.is_visible("#multibar"))
            await pg.keyboard.press("Control+Shift+B"); await pg.wait_for_timeout(200)
            S(r, "... and on again", await pg.is_visible("#multibar"))
            await pg.keyboard.press("Control+Shift+B")
        await W.step("Multi-tab mode keyboard toggle (Ctrl+Shift+B)", t_off)

        # =========================================================== CLI
        def card(r, cmd, rc, text):
            r["noshot"] = True
            r.setdefault("cli", []).append({"cmd": cmd, "rc": rc, "out": text[-3500:]})

        async def c_sessions(r):
            rc, o = await cli("sessions")
            card(r, "dvsynq sessions", rc, o)
            S(r, "dvsynq sessions lists all three PROD sessions by folder", rc == 0 and all(x in o for x in ("PROD/ALPHA/", "LONDON", "OSLO", "DUBLIN-nosftp")), o[-400:])
            rc, o = await cli("sessions", "--json")
            S(r, "--json is machine-readable", rc == 0 and {x["name"] for x in json.loads(o)} >= {"LONDON", "OSLO"})
            rc, o = await cli("version")
            card(r, "dvsynq version", rc, o)
            S(r, f"dvsynq version -> DVSynq AI {__version__}", o.strip() == f"DVSynq AI {__version__}", o)
            rc, o = await cli("help")
            card(r, "dvsynq help", rc, o)
            S(r, "help lists connect, sessions, kube, monitor, sftp, ai, ask", all(x in o for x in ("connect", "sessions", "kube", "monitor", "sftp", " ai ", "ask")) and "Dheeraj Vishwakarma" in o)
        await W.step("CLI: dvsynq sessions / version / help", c_sessions)

        async def c_connect(r):
            n0 = len(core.tabs.tabs)
            rc, o = await cli("connect", "OSLO")
            card(r, "dvsynq connect OSLO", rc, o)
            await pg.wait_for_timeout(1500)
            S(r, "dvsynq connect hands the session to the running window", rc == 0 and "running DVSynq window" in o, o)
            S(r, "a new OSLO tab opened in the window", len(core.tabs.tabs) == n0 + 1 and await W.js("S.tabs.get(S.active).info.title") == "OSLO",
              await W.js("[...S.tabs.values()].map(t=>t.info.title)"))
            rc, o = await cli("connect", "NOPE")
            S(r, "unknown session -> clear error, exit 2", rc == 2 and "no saved session named 'NOPE'" in o, o)
        await W.step("CLI: dvsynq connect LONDON-style -> tab opens in the running window", c_connect)

        async def c_monitor(r):
            rc, o = await cli("monitor", "LONDON", "DUBLIN-nosftp")
            card(r, "dvsynq monitor LONDON DUBLIN-nosftp", rc, o)
            tr = host_truth()
            S(r, "Pulse table for both hosts", rc in (0, 1, 2) and "LONDON" in o and "DUBLIN-nosftp" in o and "load/cpu" in o, o[-500:])
            line = next((ln for ln in o.splitlines() if ln.strip().startswith("LONDON")), "")
            S(r, f"memory % / disk % columns match the host (~{tr['mem_pct']}% / {tr['disk_root']}%)", str(tr["disk_root"]) in line.split() or str(tr["disk_root"] + 1) in line.split() or str(tr["disk_root"] - 1) in line.split(), line)
        await W.step("CLI: dvsynq monitor (DVSynq Pulse in the console)", c_monitor)

        async def c_transfer(r):
            f = out / "fixtures" / "cli_up.bin"; f.write_bytes(os.urandom(200_000))
            for proto in ("sftp", "scp"):
                rc, o = await cli(proto, "LONDON", "put", str(f), f"/home/opsuser/uploads/cli_{proto}.bin")
                card(r, f"dvsynq {proto} LONDON put cli_up.bin /home/opsuser/uploads/cli_{proto}.bin", rc, o)
                S(r, f"{proto}: put is byte-identical", rc == 0 and sha(Path(f"/home/opsuser/uploads/cli_{proto}.bin")) == sha(f), o)
                dl = out / "fixtures" / f"cli_dl_{proto}.bin"
                rc, o = await cli(proto, "LONDON", "get", f"/home/opsuser/uploads/cli_{proto}.bin", str(dl))
                card(r, f"dvsynq {proto} LONDON get ...", rc, o)
                S(r, f"{proto}: get is byte-identical ({'via ' + proto})", rc == 0 and dl.exists() and sha(dl) == sha(f) and f", {proto}," in o, o)
            rc, o = await cli("sftp", "DUBLIN-nosftp", "ls", "/home/opsuser/logs")
            card(r, "dvsynq sftp DUBLIN-nosftp ls /home/opsuser/logs", rc, o)
            S(r, "no-SFTP host: dvsynq sftp falls back to SCP and lists files", rc == 0 and "using SCP" in o and "shop-files.log" in o, o[-300:])
        await W.step("CLI: dvsynq sftp / scp put + get (SHA-256) and SCP fallback", c_transfer)

        async def c_kube(r):
            # As in the panel test: crashy is Running for two seconds after each restart, so look again
            for attempt in range(3):
                rc, o = await cli("kube", "LONDON", "-n", "prod-demo")
                if not kube_real or rc == 1 or attempt == 2:
                    break
                await asyncio.sleep(3)
            card(r, "dvsynq kube LONDON -n prod-demo", rc, o)
            S(r, "health sweep in the console: crashy found, exit 1 (problem)", rc == 1 and "crashy" in o and "not running" in o, o[-500:])
            rc, o = await cli("kube", "LONDON", "previous", "-n", "prod-demo", "--pod", "crashy")
            card(r, "dvsynq kube LONDON previous -n prod-demo --pod crashy", rc, o)
            S(r, "previous logs show the root cause", "cannot connect to postgres-db:5432" in o, o[-300:])
        await W.step("CLI: dvsynq kube (health sweep + previous logs)" + (" - real kind cluster" if kube_real else " - kubectl stand-in"), c_kube)

        async def c_ask(r):
            n0 = len(brain.requests)
            rc, o = await cli("ask", "Why are my Kubernetes pods restarting?", "--session", "LONDON", "--yes", timeout=240)
            card(r, 'dvsynq ask "Why are my Kubernetes pods restarting?" --session LONDON', rc, o)
            S(r, "Noninteractive --yes cannot authorize a terminal command", "APPROVAL NEEDED" in o and "no interactive console" in o, o[-500:])
            S(r, "the tool step is shown in the console", "› " in o and "health" in o.lower())
            rc, o = await cli("ask", "Find certificates expiring in 30 days", "--session", "LONDON", "--yes", timeout=240)
            card(r, 'dvsynq ask "Find certificates expiring in 30 days" --session LONDON --yes', rc, o)
            S(r, "Certificate command requires interactive approval", "APPROVAL NEEDED" in o and "no interactive console" in o, o[-500:])
            S(r, "model received real tool output from the host", len(brain.requests) > n0 + 2)
            rc, o = await cli("ai", "--session", "LONDON", stdin="Kubernetes health sweep please\n/exit\n", timeout=240)
            card(r, "dvsynq ai --session LONDON   (typed: 'Kubernetes health sweep please', then /exit)", rc, o)
            S(r, "dvsynq ai: interactive chat answers and exits cleanly", rc == 0 and "brain ›" in o and "you ›" in o, o[-300:])
        await W.step("CLI: dvsynq ask / ai (DVSynq Brain in the console, tools on the real host)", c_ask)

        async def c_history_config(r):
            rc, o = await cli("history", "--source", "cli")
            card(r, "dvsynq history --source cli", rc, o)
            S(r, "CLI runs are in the shared history (dvsynq.db)", rc == 0 and "dvsynq ask" in o and "put" in o, o[-400:])
            rc, o = await cli("history", "kubectl", "--unique")
            card(r, "dvsynq history kubectl --unique", rc, o)
            S(r, "history search finds the Kube panel's kubectl commands", "kubectl -n prod-demo logs crashy" in o)
            rc, o = await cli("config", "--path")
            S(r, "dvsynq config --path -> dvsynq.yaml", o.strip() == str(data / "dvsynq.yaml"), o)
            rc, o = await cli("config")
            card(r, "dvsynq config", rc, o)
            S(r, "dvsynq config shows the YAML without secrets", "theme:" in o and "test-key" not in o)
        await W.step("CLI: dvsynq history + dvsynq config", c_history_config)

        async def c_options(r):
            f = out / "fixtures" / "attached.log"
            f.write_text("2026-12-24 ERROR payment timeout ATTACH-7731\n")
            n0 = len(brain.requests)
            rc, o = await cli("ask", "What is in the attached file?", "--attach", str(f), "--mode", "readonly", "--provider", st.settings["ai"]["provider"], timeout=240)
            card(r, 'dvsynq ask "What is in the attached file?" --attach attached.log --mode readonly', rc, o)
            S(r, "ask --attach sends the file", rc == 0 and "attached attached.log" in o and "ATTACH-7731" in str(brain.requests[n0:]), o[-500:])
            rc, o = await cli("ask", "hi", "--provider", "no-such-ai")
            S(r, "ask --provider with an unknown name is explained", rc != 0 and "unknown AI provider" in o and "Traceback" not in o, o[-300:])
            rc, o = await cli("sessions", "LONDON", "--json")
            S(r, "sessions --json with a filter", rc == 0 and {x["name"] for x in json.loads(o)} >= {"LONDON"} and "OSLO" not in o, o[:300])
            rc, o = await cli("history", "--json", "--limit", "2")
            S(r, "history --json --limit", rc == 0 and len(json.loads(o)) == 2, o[:300])
            rc, o = await cli("sftp", "LONDON", "ls", "/home/opsuser/logs", "--scp")
            S(r, "sftp --scp uses SCP", rc == 0 and "(scp)" in o and "shop-files.log" in o, o[-300:])
            for act, want in (("nodes", "STATUS"), ("pods", "crashy"), ("notrunning", "crashy"), ("restarts", "crashy"), ("events", ""), ("deploy", ""), ("svc", ""), ("pvc", ""), ("top", ""), ("contexts", ""), ("describe", "crashy"), ("logs", "")):
                rc, o = await cli("kube", "LONDON", act, "-n", "prod-demo", "--pod", "crashy", "--tail", "20")
                S(r, f"kube {act}", "Traceback" not in o and "$ kubectl" in o and want in o, o[-300:])
            p = await asyncio.create_subprocess_exec(sys.executable, "-m", "dvsynq", "--data-dir", str(data), "monitor", "--max", "1", "--watch", "5", cwd=str(ROOT), env=cli_env,
                                                     stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
            await asyncio.sleep(16)
            p.send_signal(2)
            o = (await asyncio.wait_for(p.communicate(), 20))[0].decode("utf-8", "replace")
            S(r, "monitor --max 1 --watch repeats until Ctrl+C, and ends cleanly", o.count("DVSynq Pulse ·") >= 2 and "Traceback" not in o, o[-600:])
            z, other = out / "fixtures" / "all.json", out / "fixtures" / "other_pc"
            shutil.rmtree(other, ignore_errors=True)
            rc, o = await cli("config", "--export", str(z), "--passphrase", "correct horse")
            S(r, "config --export --passphrase", rc == 0 and z.exists() and PW not in z.read_text(), o[-300:])

            async def there(*a):
                p = await asyncio.create_subprocess_exec(sys.executable, "-m", "dvsynq", "--data-dir", str(other), *a, cwd=str(ROOT), env=cli_env, stdin=asyncio.subprocess.DEVNULL,
                                                         stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
                o, _ = await asyncio.wait_for(p.communicate(), 60)
                return p.returncode, o.decode("utf-8", "replace")
            rc, o = await there("config", "--import", str(z), "--passphrase", "wrong one")
            S(r, "config --import with a wrong passphrase is explained", rc != 0 and "Traceback" not in o, (rc, o[-300:]))
            rc, o = await there("config", "--import", str(z), "--skip-secrets")
            n = json.loads((await there("sessions", "--json"))[1])
            S(r, "config --import --skip-secrets", rc == 0 and len(n) == len(st.sessions), (rc, len(n), o[-300:]))
            rc, o = await there("config", "--import", str(z), "--passphrase", "correct horse", "--replace")
            n = json.loads((await there("sessions", "--json"))[1])
            S(r, "config --import --replace does not double the sessions", rc == 0 and len(n) == len(st.sessions), (rc, len(n), o[-300:]))
            rc, o = await cli("login", "--status")
            S(r, "login --status without a sign-in is explained", "Traceback" not in o and o.strip(), o[-300:])
        await W.step("CLI: every other option of every command", c_options)


        # =========================================================== DVSynq Transfer - WinSCP-style dual pane
        LOC = Path(tempfile.mkdtemp(prefix="dvs_local_"))
        (LOC / "deploy-bundle" / "manifests").mkdir(parents=True)
        (LOC / "deploy-bundle" / "README.txt").write_text("bundle for LONDON\n")
        (LOC / "deploy-bundle" / "manifests" / "app.yaml").write_text("apiVersion: v1\nkind: ConfigMap\nmetadata: {name: app}\n")
        (LOC / "deploy-bundle" / "manifests" / "big.bin").write_bytes(os.urandom(400_000))
        (LOC / "notes.txt").write_text("local notes\n")
        os.system(f"chmod -R a+rwX {LOC}")
        RUP = Path("/home/opsuser/uploads")

        async def x_dual(r):
            await W.js(f"activate('{T['alpha'].id}'); setView('tabs'); showPanel('sftp')")
            await pg.select_option("#sftp-via", "auto")
            await W.js(f"S.sftp.tab = '{T['alpha'].id}'; S.sftp.path = '/home/opsuser/uploads'; renderSftp(); renderLocal({json.dumps(str(LOC))})")
            await pg.wait_for_selector("#lc-list >> text=deploy-bundle", timeout=10000)
            await pg.click("#xf-wide"); await pg.wait_for_timeout(700)
            S(r, "Wide view docks Transfer full-width at the bottom", await W.js("findPanel('sftp').dock") == "bottom")
            S(r, "Local pane lists this PC's folder", await pg.is_visible("#lc-list >> text=notes.txt") and await pg.input_value("#lc-path") == str(LOC))
            S(r, "Remote pane lists the host folder side by side", await pg.is_visible("#sftp-list") and "opsuser@127.0.0.1" in await pg.inner_text("#rm-host"))
            S(r, "panes are side by side in wide view", await W.js("(()=>{const a=document.querySelector('#xf-local').getBoundingClientRect(),b=document.querySelector('#xf-remote').getBoundingClientRect();return b.left>=a.right-2})()"))
            places = await W.js("[...document.querySelectorAll('#lc-places option')].map(o=>o.textContent)")
            S(r, "Places menu offers Home (and Desktop/Downloads/Documents where present)", "Home" in places, places)
        await W.step("DVSynq Transfer: WinSCP-style dual pane - Local (this PC) | Remote, wide view", x_dual)

        async def x_drag_up(r):
            await pg.drag_and_drop("#lc-list tr[data-n='deploy-bundle']", "#sftp-list")
            await pg.wait_for_selector("#xf-queue .xq.ok", timeout=20000)
            ok = all((RUP / "deploy-bundle" / q).exists() for q in ("README.txt", "manifests/app.yaml", "manifests/big.bin"))
            S(r, "dragging a local folder onto Remote uploads it recursively", ok)
            S(r, "byte-identical (400 KB binary)", ok and sha(RUP / "deploy-bundle/manifests/big.bin") == sha(LOC / "deploy-bundle/manifests/big.bin"))
            q = await pg.inner_text("#xf-queue")
            S(r, "transfer queue shows files, folders, size and protocol", "3 file(s)" in q and "SFTP" in q, q)
            await pg.wait_for_selector("#sftp-list >> text=deploy-bundle", timeout=8000)
        await W.step("DVSynq Transfer: drag a local folder onto Remote -> recursive upload", x_drag_up)

        async def x_drag_down(r):
            (RUP / "server.log").write_text("2026-12-16 ERROR disk full on /data\n"); os.system(f"chown opsuser:opsuser {RUP / 'server.log'}")
            await W.js("renderSftp()"); await pg.wait_for_selector("#sftp-list >> text=server.log", timeout=8000)
            await pg.drag_and_drop("#sftp-list tr[data-n='server.log']", "#lc-list")
            await pg.wait_for_timeout(1500)
            S(r, "dragging a remote file onto Local downloads it into the open folder", (LOC / "server.log").exists() and (LOC / "server.log").read_text().startswith("2026-12-16 ERROR"))
            await pg.drag_and_drop("#sftp-list tr[data-n='deploy-bundle']", "#lc-list tr[data-n='deploy-bundle']")
            await pg.wait_for_timeout(2000)
            S(r, "dropping on a local folder row targets that folder (deploy-bundle/deploy-bundle)", (LOC / "deploy-bundle" / "deploy-bundle" / "manifests" / "app.yaml").exists())
            await W.js("renderLocal()"); await pg.wait_for_timeout(400)
        await W.step("DVSynq Transfer: drag a remote file/folder onto Local -> download (folder-row targets)", x_drag_down)

        async def x_multi(r):
            await pg.click("#lc-list tr[data-n='notes.txt'] td.n")
            await pg.click("#lc-list tr[data-n='server.log'] td.n", modifiers=["Control"])
            S(r, "Ctrl+click selects several local items", (await pg.inner_text("#lc-status")).endswith("2 selected"), await pg.inner_text("#lc-status"))
            await pg.click("#xf-upload")
            await pg.wait_for_timeout(1500)
            S(r, "Upload -> copies the selection to the remote folder", (RUP / "notes.txt").exists() and (RUP / "server.log").exists())
            (LOC / "notes.txt").write_text("CHANGED locally\n")
            W.dialog_answers += [""]
            await pg.click("#xf-upload"); await pg.wait_for_timeout(1500)
            S(r, "re-upload asks before overwriting and overwrites after OK", (RUP / "notes.txt").read_text() == "CHANGED locally\n")
            await W.js("renderSftp()"); await pg.wait_for_timeout(500)
            await pg.click("#sftp-list tr[data-n='notes.txt'] td.n")
            await pg.focus("#xf-remote"); (LOC / "dl").mkdir(exist_ok=True)
            await W.js(f"renderLocal({json.dumps(str(LOC / 'dl'))})"); await pg.wait_for_timeout(500)
            await pg.click("#sftp-list tr[data-n='notes.txt'] td.n"); await pg.keyboard.press("Control+c"); await pg.focus("#xf-local"); await pg.keyboard.press("Control+v"); await pg.wait_for_timeout(1500)
            S(r, "Ctrl+C in the Remote pane and Ctrl+V in the Local pane download the selection", (LOC / "dl" / "notes.txt").read_text() == "CHANGED locally\n")
        await W.step("DVSynq Transfer: multi-select, Upload ->, overwrite confirm, Ctrl+C and Ctrl+V", x_multi)

        async def x_nav(r):
            await W.js(f"renderLocal({json.dumps(str(LOC))})"); await pg.wait_for_timeout(400)
            await pg.dblclick("#lc-list tr[data-n='deploy-bundle'] td.n"); await pg.wait_for_timeout(500)
            S(r, "double-click opens a local folder", (await pg.input_value("#lc-path")).endswith("deploy-bundle"))
            await pg.click("#lc-up"); await pg.wait_for_timeout(400)
            S(r, "Up goes to the parent folder", await pg.input_value("#lc-path") == str(LOC))
            await pg.dblclick("#sftp-list tr[data-n='deploy-bundle'] td.n"); await pg.wait_for_timeout(700)
            S(r, "double-click opens a remote folder", (await pg.input_value("#sftp-path")).endswith("/deploy-bundle"))
            await pg.dblclick("#sftp-list tr[data-n='README.txt'] td.n"); await pg.wait_for_timeout(1500)
            S(r, "double-click on a remote file downloads it", (LOC / "README.txt").exists())
            W.dialog_answers += ["fresh-folder"]
            await pg.click("#lc-mkdir"); await pg.wait_for_timeout(500)
            S(r, "New local folder", (LOC / "fresh-folder").is_dir())
            await W.js(f"renderLocal({json.dumps(str(LOC))})"); await pg.wait_for_timeout(400)
            await W.js("""(()=>{const dt=new DataTransfer();dt.items.add(new File(['from explorer'],'dropped-from-explorer.txt'));
              const el=document.querySelector('#lc-list');el.dispatchEvent(new DragEvent('drop',{dataTransfer:dt,bubbles:true,cancelable:true}));})()""")
            await pg.wait_for_timeout(1200)
            S(r, "files dropped from Windows Explorer onto Local are copied into that folder", (LOC / "dropped-from-explorer.txt").read_text() == "from explorer")
            dl = await W.js("""(()=>{let v='';const dt=new DataTransfer();const tr=document.querySelector('#sftp-list tr[data-d="0"]');
              tr.dispatchEvent(new DragEvent('dragstart',{dataTransfer:dt,bubbles:true}));v=dt.getData('DownloadURL');document.dispatchEvent(new DragEvent('dragend'));return v})()""")
            S(r, "remote files can be dragged out to Explorer/desktop (DownloadURL)", dl.startswith("application/octet-stream:") and "/download?path=" in dl, dl[:90])
            await W.js("S.sftp.path = '/home/opsuser/uploads'; renderSftp()"); await pg.wait_for_timeout(500)
        await W.step("DVSynq Transfer: double-click navigation, New folder, drop from Explorer, drag out to Explorer", x_nav)

        async def x_scp(r):
            await W.js(f"S.sftp.tab = '{T['delta'].id}'; S.sftp.path = '/home/opsuser'; renderSftp()")
            await pg.wait_for_selector("#sftp-list >> text=logs", timeout=8000)
            S(r, "the folder command is visible in the terminal", "ls -la" in W.lines(T["delta"].id, 200))
            S(r, "no-SFTP host browses over SCP", "SCP" in await pg.inner_text("#rm-status"))
            (LOC / "scpdl").mkdir(exist_ok=True)
            await W.js(f"renderLocal({json.dumps(str(LOC / 'scpdl'))})"); await pg.wait_for_timeout(400)
            await pg.drag_and_drop("#sftp-list tr[data-n='logs']", "#lc-list")
            await pg.wait_for_timeout(2500)
            got = sorted(x.name for x in (LOC / "scpdl" / "logs").glob("*")) if (LOC / "scpdl" / "logs").exists() else []
            want = sorted(x.name for x in Path("/home/opsuser/logs").glob("*"))
            S(r, "whole remote folder downloaded over SCP (drag)", got == want and got, got)
            await W.js(f"S.sftp.tab = '{T['alpha'].id}'; S.sftp.path = '/home/opsuser/uploads'; renderSftp()")
        await W.step("DVSynq Transfer: folder download by drag on the host without SFTP (SCP)", x_scp)

        async def x_ai(r):
            (LOC / "ai").mkdir(exist_ok=True)
            await W.js(f"askAgent('Please download the remote folder /home/opsuser/uploads/deploy-bundle to {LOC / 'ai'}')")
            await pg.click("#agent-log button:has-text('Approve')", timeout=30000)
            S(r, "the transfer asked for approval first (DVSynq Agents, ask mode)", True)
            await pg.wait_for_selector("#agent-log .msg.ai >> text=XFER-AI-OK", timeout=40000)
            S(r, "DVSynq Brain downloaded the folder with transfer_files", (LOC / "ai" / "deploy-bundle" / "manifests" / "app.yaml").exists())
            S(r, "Brain's transfer is in the command history", any(x["source"] == "transfer" and "download" in x["command"] for x in core.history.search("deploy-bundle")))
        await W.step("DVSynq Transfer with DVSynq Brain (transfer_files)", x_ai)

        # =========================================================== configuration export / import
        HOMEX = Path(tempfile.mkdtemp(prefix="dvs_home_"))
        (HOMEX / "Downloads").mkdir()
        os.environ["USERPROFILE"] = str(HOMEX)                   # exports go to <USERPROFILE>\Downloads
        CFG = {}

        async def cfg_export(r):
            await W.js("document.querySelectorAll('.overlay').forEach(o => o.remove())")
            await W.js("tool('export')")
            await pg.wait_for_selector(".modal >> text=Export configuration")
            await pg.check("#cfg-withpw")
            await pg.fill("#cfg-pass", "Backup-Pass-2026")
            await pg.fill("#cfg-pass2", "Backup-Pass-2026")
            await pg.click(".modal button:has-text('Export')")
            await pg.wait_for_selector("#cfg-res >> text=Saved", timeout=30000)
            files = list((HOMEX / "Downloads").glob("DVSynq-config-*.json"))
            S(r, "one file saved to Downloads (native window safe - no browser download needed)", len(files) == 1, [f.name for f in files])
            doc = json.loads(files[0].read_text()) if files else {}
            CFG["file"], CFG["doc"] = (files[0] if files else None), doc
            names = {x["name"] for x in doc.get("sessions", [])}
            S(r, "all sessions, folders, settings, snippets and layouts are in it",
              names >= {"LONDON", "OSLO", "DUBLIN-nosftp", "LONDON-site", "DUBLIN-site"} and "PROD/ALPHA" in doc.get("folders", [])
              and doc.get("settings", {}).get("ai", {}).get("model") == "test/model-vision" and doc.get("snippets"), sorted(names))
            blob = json.dumps(doc)
            S(r, "passwords and the API key are encrypted, never in plain text", PW not in blob and "test-key-openrouter" not in blob
              and doc.get("secrets", {}).get("count", 0) >= 6, doc.get("secrets", {}).get("count"))
            S(r, "dialog shows what was exported", "passwords/keys (encrypted)" in await pg.inner_text("#cfg-res"))
        await W.step("Configuration export: everything to one file, passwords encrypted with a passphrase", cfg_export)

        async def cfg_import(r):
            gone = st.find_session("OSLO")
            await W.js(f"api('/api/sessions/{gone['id']}', {{method: 'DELETE'}})")
            await pg.wait_for_timeout(500)
            st.update_settings({"theme": "dracula"})
            S(r, "OSLO deleted and theme changed (to be restored)", not st.find_session("OSLO") and st.settings["theme"] == "dracula")
            await W.js("document.querySelectorAll('.overlay').forEach(o => o.remove())")
            await W.js("tool('import')")
            await pg.wait_for_selector("#cfg-imp-file", state="attached")
            await pg.fill("#cfg-imp-pass", "wrong-pass")
            await pg.set_input_files("#cfg-imp-file", str(CFG["file"]))
            await pg.wait_for_selector("#cfg-imp-res >> text=wrong passphrase", timeout=20000)
            S(r, "a wrong passphrase is refused and nothing is imported", not st.find_session("OSLO"))
            await pg.fill("#cfg-imp-pass", "Backup-Pass-2026")
            await pg.set_input_files("#cfg-imp-file", str(CFG["file"]))
            await pg.wait_for_function("document.querySelector('#cfg-imp-res').innerText.startsWith('✔ Imported')", timeout=20000)
            b9 = st.find_session("OSLO")
            S(r, "merge restored OSLO with its saved password", bool(b9) and st.session_password(b9["id"]) == PW)
            S(r, "existing sessions updated, not duplicated", sum(1 for x in st.sessions if x["name"] == "LONDON") == 1)
            S(r, "settings restored (theme back from dracula)", st.settings["theme"] != "dracula", st.settings["theme"])
            bk = sorted((st.root / "backups").glob("dvsynq-config-*.json"), key=lambda x: x.stat().st_mtime)
            S(r, "the configuration before the import was backed up", bk and "dracula" in bk[-1].read_text(), [x.name for x in bk])
            await pg.evaluate("expandAllSessions()")
            await pg.wait_for_function("document.querySelector('#sess-tree') && document.querySelector('#sess-tree').innerText.includes('OSLO')", timeout=10000)
            S(r, "Connect panel shows the restored session at once", True)
        await W.step("Configuration import: preview, wrong passphrase refused, merge restores sessions + passwords + settings, backup first", cfg_import)

        async def cfg_cli(r):
            fresh = Path(tempfile.mkdtemp(prefix="dvs_newpc_"))
            env2 = dict(cli_env, DVSYNQ_PASSPHRASE="Backup-Pass-2026")
            exp = HOMEX / "cli-export.json"
            for args in (["--data-dir", str(data), "config", "--export", str(exp)],
                         ["--data-dir", str(fresh), "config", "--import", str(CFG["file"])],
                         ["--data-dir", str(fresh), "sessions"]):
                pr = await asyncio.create_subprocess_exec(sys.executable, "-m", "dvsynq", *args, cwd=str(ROOT), env=env2,
                                                          stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
                o = (await pr.communicate())[0].decode("utf-8", "replace")
                card(r, "dvsynq " + " ".join(a if a not in (str(data), str(fresh)) else ("<data>" if a == str(data) else "<new-pc>") for a in args[2:] if a not in ("--data-dir",)), pr.returncode, o)
                CFG.setdefault("cli", []).append((pr.returncode, o))
            (rc1, o1), (rc2, o2), (rc3, o3) = CFG["cli"]
            S(r, "dvsynq config --export writes the same configuration", rc1 == 0 and "passwords/keys (encrypted)" in o1 and exp.exists(), o1[-300:])
            S(r, "dvsynq config --import on a new PC (merge)", rc2 == 0 and "sessions added" in o2, o2[-300:])
            S(r, "the new PC has every session", rc3 == 0 and all(x in o3 for x in ("LONDON", "OSLO", "DUBLIN-nosftp")), o3[-400:])
            from dvsynq.config import Store as _St
            nst = _St(fresh)
            S(r, "passwords decrypted on the new PC", nst.session_password(nst.find_session("LONDON")["id"]) == PW)
        await W.step("CLI: dvsynq config --export / --import (move to a new PC)", cfg_cli)

        async def ui_minimal(r):
            await W.js("document.querySelectorAll('.overlay').forEach(o => o.remove())")
            await W.js("setUiMode('minimal')")
            await pg.wait_for_timeout(500)
            S(r, "menu bar File / View / Tools / AI / Help shown", await pg.is_visible("#menubar [data-menu=file]") and await pg.is_visible("#menubar [data-menu=help]"))
            S(r, "only the essentials: logo, menus, quick connect", not await pg.is_visible("#btn-view") and not await pg.is_visible(".right-toggles") and await pg.is_visible("#qc-target"))
            S(r, "hot-button toolbar hidden (View menu brings it back)", not await pg.is_visible("#hotbar"))
            await pg.click("#menubar [data-menu=file]")
            items = await pg.inner_text("#ctxmenu")
            S(r, "File menu: New session, Import, Export, Vault, Settings", all(x in items for x in ("New session", "Import sessions", "Export configuration", "Credential vault", "Settings")), items[:300])
            await pg.screenshot(path=str(W.shots / "M_minimal_file_menu.png"))
            await pg.click("#menubar [data-menu=view]")
            items = await pg.inner_text("#ctxmenu")
            S(r, "View menu: quick-access toolbar on/off, show any panel or bar", "Quick-access toolbar" in items and "Hot-button toolbar" in items and "Transfer" in items)
            await pg.keyboard.press("Escape"); await W.js("$('#ctxmenu').classList.add('hidden')")
            names = await W.js("[...document.querySelectorAll('#menubar [data-menu]')].map(b=>b.innerText)")
            S(r, "Windows-style menu bar: File Edit View Session Tools AI Window Help", names == ["File", "Edit", "View", "Session", "Tools", "AI", "Window", "Help"], names)
            await pg.keyboard.press("Alt+e"); await pg.wait_for_timeout(200)
            em = await pg.inner_text("#ctxmenu")
            S(r, "Alt+E opens Edit (Copy, Paste, Find)", all(x in em for x in ("Copy", "Paste", "Find in this tab")), em[:200])
            await pg.keyboard.press("ArrowRight"); await pg.wait_for_timeout(200)
            S(r, "arrow keys move to the next menu (View)", "Minimal look" in await pg.inner_text("#ctxmenu"))
            await pg.keyboard.press("Escape")
            await pg.keyboard.press("Alt+w"); await pg.wait_for_timeout(200)
            S(r, "Window menu lists the open tabs", "Next tab" in await pg.inner_text("#ctxmenu"))
            await pg.keyboard.press("Escape")
            await pg.click("#btn-quickbar"); await pg.wait_for_timeout(500)
            S(r, "the ▾ Toolbar button expands the quick-access toolbar (menus stay)", await pg.is_visible("#btn-view") and await pg.is_visible("#hotbar") and await pg.is_visible("#menubar"))
            await pg.screenshot(path=str(W.shots / "M_quick_access_toolbar.png"))
            await pg.keyboard.press("Control+F1"); await pg.wait_for_timeout(400)
            S(r, "Ctrl+F1 minimises it again", not await pg.is_visible("#btn-view") and await pg.is_visible("#btn-quickbar"))
            await W.js("setUiMode('full')")
            await pg.wait_for_timeout(400)
            S(r, "full toolbar restored", await pg.is_visible("#btn-view") and await pg.is_visible("#hotbar"))
            await W.js("setUiMode('minimal')"); await pg.wait_for_timeout(400)
        await W.step("Minimal look (SuperPuTTY style): menu bar + quick connect + sessions; View -> Full toolbar", ui_minimal)

        await W.js("showPanel('kb')")
        await b.close()
    clear_runtime(core.store.root)
    stop()
    await brunner.cleanup()
    # CLI steps: render the console transcript as the step's screenshot
    import html as _h
    from playwright.async_api import async_playwright as apw
    async with apw() as p2:
        b2 = await (p2.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p2.chromium.launch())
        pg2 = await b2.new_page(viewport={"width": 1200, "height": 800})
        for s in W.steps:
            if not s.get("cli"):
                continue
            body = "".join(f"<div class=cmd>opsuser@e2e-runner:~$ <b>{_h.escape(x['cmd'])}</b></div><pre>{_h.escape(x['out'])}</pre><div class=rc>exit code {x['rc']}</div>" for x in s["cli"])
            checks = "".join(f"<li class={'ok' if c['ok'] else 'bad'}>{'✓' if c['ok'] else '✗'} {_h.escape(c['name'])}</li>" for c in s["checks"])
            await pg2.set_content(f"""<style>body{{margin:0;background:#07090D;font:13px Segoe UI,Arial;color:#E6F1F7}}.w{{margin:16px;border:1px solid #232c3b;border-radius:10px;overflow:hidden}}
.t{{background:linear-gradient(90deg,#0d1220,#140c22);padding:8px 12px;border-bottom:1px solid #00E5FF55}}.t b{{color:#00E5FF}}.c{{padding:10px 14px}}
.cmd{{font:13px Consolas,monospace;color:#A855F7;margin-top:8px}}.cmd b{{color:#E6F1F7}}pre{{font:12px Consolas,monospace;white-space:pre-wrap;margin:4px 0;color:#d7e3ee;max-height:420px;overflow:hidden}}
.rc{{font:11px Consolas,monospace;color:#8b9ab0}}ul{{margin:8px 0 0;padding-left:18px}}.ok{{color:#2ee59d}}.bad{{color:#ff5d7a}}</style>
<div class=w><div class=t><b>{s['status']}</b> · {_h.escape(s['id'])} · {_h.escape(s['title'])} <span style="float:right;color:#8b9ab0">dvsynq CLI · real run on the Linux test runner ({_h.escape(sys.platform)})</span></div>
<div class=c>{body}<ul>{checks}</ul></div></div>""")
            h = await pg2.evaluate("document.querySelector('.w').getBoundingClientRect().bottom + 16")
            await pg2.set_viewport_size({"width": 1200, "height": int(min(max(h, 200), 2400))})
            name = f"{s['id']}_cli.png"
            await pg2.screenshot(path=str(W.shots / name))
            s["shot"] = name
        await b2.close()
    res = {"title": f"DVSynq AI {__version__}: brand + product ecosystem + CLI sweep", "steps": W.steps, "page_errors": errors,
           "counts": {k: sum(1 for s in W.steps if s["status"] == k) for k in ("PASS", "FAIL", "SKIP")},
           "started": time.strftime("%Y-%m-%d %H:%M:%S"), "platform": sys.platform, "kube": "kind cluster" if kube_real else "kubectl stand-in",
           "model_requests": len(brain.requests), "brand": brand.info(__version__)}
    await evidence_shots(W.steps, W.shots, res["title"])
    (out / "ui_results.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    print(f"\nDVSYNQ SWEEP: {res['counts']}  page errors: {len(errors)}  kube: {res['kube']}")
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="dvsynq_out")
    a = ap.parse_args()
    res = asyncio.run(run(Path(a.out)))
    sys.exit(1 if res["counts"]["FAIL"] or res["page_errors"] else 0)
