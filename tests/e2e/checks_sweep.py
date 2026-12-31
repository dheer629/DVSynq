"""Checks before and after a change: health sweep that hides nothing, the blocker of Flux and Helm, certificates, YAML.

    sudo bash tests/e2e/setup_sshd.sh && python tests/e2e/checks_sweep.py --out checks_out

On GitHub "kube_fixture.py setup" has put the objects into a real cluster (kind), and the real kubectl reads them. Elsewhere a stand-in prints the same.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import shutil
import ssl
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for d in (ROOT / "tests", Path(__file__).resolve().parent, ROOT):
    sys.path.insert(0, str(d))

os.environ.setdefault("DVSYNQ_UI", "minimal")
from hold import held  # noqa: E402
import kube_fixture  # noqa: E402
from test_yamlcheck import DEPLOY, JOB  # noqa: E402
from ui_sweep import PW, Sweep, evidence_shots  # noqa: E402
from dvsynq import __version__  # noqa: E402
from dvsynq.__main__ import _free_port, start_server  # noqa: E402

BOX = Path("/tmp/dvck")
VALUES = "apiVersion: v1\nkind: ConfigMap\nmetadata: {name: web-values, namespace: shop}\ndata:\n  values.yaml: |\n    web:\n      nodeSelector: {}\n        disk: ssd\n"


def tls_server(names):
    crt, key = kube_fixture.tls()[names]
    f = BOX / "server.pem"
    f.write_bytes(crt + key)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(f)
    f.unlink()
    import socket
    srv = socket.create_server(("127.0.0.1", 0))

    def serve():
        while True:
            try:
                s, _ = srv.accept()
                s.settimeout(3)
                with ctx.wrap_socket(s, server_side=True) as t:
                    t.recv(1)
            except (OSError, ValueError):
                if srv.fileno() < 0:
                    return
    threading.Thread(target=serve, daemon=True).start()
    return srv, srv.getsockname()[1]


async def run(out: Path):
    from playwright.async_api import async_playwright
    W, loop = Sweep(out), asyncio.get_running_loop()
    real = (BOX / "real").exists()
    if not real:
        shutil.rmtree(BOX, ignore_errors=True)
        BOX.mkdir()
        BOX.chmod(0o755)
        kube_fixture.write_stand_in(BOX)
    print("cluster:", "real" if real else "stand-in")
    data = tempfile.mkdtemp(prefix="dt_checks_")
    core, link, _, stop = await loop.run_in_executor(None, start_server, _free_port(), data)
    st, W.core, S = core.store, core, W.chk
    async with async_playwright() as p:
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        b = await (p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch())
        ctx = await held(await b.new_context(viewport={"width": 1700, "height": 1000}))
        await ctx.grant_permissions(["clipboard-read", "clipboard-write"])
        W.pg = pg = await ctx.new_page()
        js = pg.evaluate
        errors: list[str] = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.on("dialog", lambda d: asyncio.ensure_future(d.accept()))
        await pg.goto(link)
        await pg.wait_for_timeout(1000)
        s = st.upsert_session({"name": "LONDON", "folder": "Shop", "host": "127.0.0.1", "port": 2222, "username": "opsuser", "auth": "password", "save_password": True}, PW)
        A = await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(core.tabs.open(dict(s), PW), core.tabs.loop))
        core.broadcast_sessions()

        async def until(fn, t=60):
            for _ in range(int(t / 0.1)):
                v = fn()
                if asyncio.iscoroutine(v):
                    v = await v
                if v:
                    return v
                await asyncio.sleep(0.1)
            return False
        assert await until(lambda: A.status == "connected")
        await pg.wait_for_timeout(1000)
        await pg.click(".tw.active .xterm")
        await pg.keyboard.type(f"export PATH={BOX}:$PATH" + (f" KUBECONFIG={BOX}/config" if real else "") + "; clear\n")
        await pg.wait_for_timeout(600)
        await js("showPanel('kube')")

        async def pic(n):
            await pg.wait_for_timeout(250)
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}{n}.png"))

        async def act(name, context="london-k8s", ns="shop"):
            await pg.fill("#kube-ctx", context)
            await pg.fill("#kube-ns", ns)
            await pg.click(f"#kube-acts [data-ka={name}]")
            await until(lambda: js("!document.querySelector('#kube-out .spinner') && document.querySelector('#kube-out').innerText.length > 5"), 150)
            return await pg.inner_text("#kube-out")

        async def s_health(r):
            t = await act("health")
            pills = await js("[...document.querySelectorAll('#kube-out .pill')].map(x => x.innerText)")
            S(r, "a pod that is running but only half ready is counted", "half-0" in t and "not ready 1" in pills, pills)
            S(r, "Flux objects that are not ready are counted, in the cluster that was asked for", "Flux 4" in pills and "alerts" in t, pills)
            S(r, "a program that is missing on the host is 'not checked', not a fault", shutil.which("helm") or "Helm ?" in pills, pills)
            S(r, "the ones that are ready are not listed", "UpgradeFailed" in t and "reports" not in t.split("Flux Kustom")[-1], t[-900:])
            S(r, "no pill says 0 for a part that was not read", all(x.endswith("?") or any(c.isdigit() for c in x) for x in pills), pills)
            await pic("a_health")
            t = await act("health", "london-reader")
            pills = await js("[...document.querySelectorAll('#kube-out .pill')].map(x => x.innerText)")
            S(r, "nodes that the account may not read: 'nodes ?', and why", "nodes ?" in pills and "your account may not read this here" in t, (pills, t[:300]))
            S(r, "... the rest is still checked", "not ready 1" in pills and "Flux 4" in pills, pills)
            await pic("b_denied")
            n = len(W.lines(A.id))
            t0 = time.time()
            t = await act("health", "gone-k8s" if real else "gone")
            S(r, "a cluster that does not answer is never healthy", "cannot be reached" in t and not await js("document.querySelector('#kube-out .pill.ok')"), t[:400])
            S(r, "... and the sweep stops instead of trying nine times", time.time() - t0 < 40 and len(W.lines(A.id)) >= n, round(time.time() - t0, 1))
        await W.step("Health sweep: nothing looks healthy that was not checked", s_health)

        async def s_blocker(r):
            t = await act("blocker")
            cards = await js("[...document.querySelectorAll('.kb-card b')].map(x => x.innerText).filter(x => /^(Helm|Kust)/.test(x))")
            S(r, "one object is named: the one at the start", cards == ["HelmRelease alerts"], cards)
            S(r, "what waits for it", "3 others wait" in t and all(x in t for x in ("common", "apps", "supervisor")), t[:700])
            S(r, "the reason in plain words", "Job alerts-setup" in t and "does not let anybody change" in t and "given up" in t, t[:900])
            S(r, "since when", "months" in t or "weeks" in t, t[:300])
            S(r, "what Flux said is there too", "field is immutable" in await js("document.querySelector('.kb-card pre').textContent"))
            S(r, "the half ready pod is listed", "half-0" in t)
            S(r, "the suspended but ready one is no blocker", "Suspended, but ready: reports" in t)
            await pic("a_blocker")
            colours = await until(lambda: js("(x => x.length && x.every(e => e.dataset.rk || e.className || e.closest('.kb-step').innerHTML.includes('risk')) && x.map(e => e.innerText))([...document.querySelectorAll('.kb-step code')])"), 8)
            S(r, "next steps with their colour", colours and any("delete job alerts-setup" in x for x in colours), colours)
            before = W.lines(A.id)
            await js("[...document.querySelectorAll('.kb-step')].find(x => x.innerText.includes('delete job')).querySelector('[data-type]').click()")
            await pg.wait_for_timeout(700)
            line = await js("cursorLine(S.tabs.get(S.active)).text")
            S(r, "a step is typed at the prompt and does not run", line.rstrip().endswith("delete job alerts-setup") and "deleted" not in W.lines(A.id)[len(before):], line)
            await pg.keyboard.press("Control+c")
            t = await act("blocker", "london-reader")
            S(r, "the same with an account for this namespace only", "HelmRelease alerts" in t and "Not checked" not in t.replace("Not checked\nHelm releases", ""), t[-500:])
            t = await act("blocker", ns="nowhere")
            S(r, "an empty namespace: no blocker, and no praise", "No Flux objects here" in t or "No answer" in t, t[:300])
        await W.step("Find the blocker of Flux and Helm", s_blocker)

        async def s_secrets(r):
            await pg.fill("#kube-ns", "")
            await pg.click("#kube-acts [data-ka=certs]")
            await pg.wait_for_timeout(400)
            S(r, "it asks for a namespace first", await js("[...document.querySelectorAll('.toast')].some(t => /namespace/.test(t.innerText))"))
            t = await act("certs")
            S(r, "the expired certificate", "expired 3 days ago" in t and "old-tls" in t, t[:500])
            S(r, "a certificate used for a name that is not in it", "berlin.example.net" in t and "web uses it for" in t, t[:900])
            S(r, "a secret that is used and does not exist", "HTTPProxy pay uses the secret gone-tls for pay.example.net" in t, t[:400])
            everything = W.lines(A.id)
            S(r, "no key and no secret value is on the screen", "PRIVATE KEY" not in everything and "Zx-Secr3t" not in everything and "BEGIN" not in everything and "LS0tLS1" not in everything)
            await pic("a_secrets")
            t = await act("certs", "london-reader")
            S(r, "the same with an account for this namespace only", "old-tls" in t, t[:300])
        await W.step("Certificates in the secrets of a namespace", s_secrets)

        async def s_cert(r):
            srv, port = tls_server("web-tls")
            old, port2 = tls_server("old-tls")
            await js("certCheck()")

            async def ask(address, name="", via=""):
                await pg.fill("#ct-a", address)
                await pg.fill("#ct-n", name)
                await pg.select_option("#ct-v", via)
                await pg.press("#ct-a", "Enter")
                await until(lambda: js("!document.querySelector('#ct-out .spinner') && !/^Expiry/.test(document.querySelector('#ct-out').innerText)"), 40)
                return await pg.inner_text("#ct-out")
            t = await ask(f"https://127.0.0.1:{port}/login", "shop.example.net")
            S(r, "the chain, and the authority that is missing", "Shop Issuing" in t and "Shop Root is not known on this PC" in t, t[:500])
            await pic("a_chain")
            t = await ask(f"127.0.0.1:{port}", "berlin.example.net")
            S(r, "the wrong name", "not made for berlin.example.net" in t and "shop.example.net" in t, t[:400])
            t = await ask(f"127.0.0.1:{port2}", "old.example.net", A.id)
            S(r, "an expired one, seen from the host", "expired 3 days ago" in t and "seen from LONDON" in t, t[:400])
            S(r, "... with the command in its terminal", "openssl s_client -connect 127.0.0.1:" in W.lines(A.id))
            t = await ask("127.0.0.1:9", "", A.id)
            S(r, "nothing listens there", "nothing listens there" in t, t[:200])
            t = await ask("127.0.0.1:2222")
            S(r, "a port that speaks something else", "not with TLS" in t, t[:200])
            t = await ask("x; rm -rf ~")
            S(r, "text that is no address is refused", "Enter a host name" in t and "rm -rf" not in W.lines(A.id), t[:200])
            srv.close()
            old.close()
            await W.close_modal()
        await W.step("Certificate of an address", s_cert)

        async def s_yaml(r):
            await pg.keyboard.press("Control+Shift+P")
            await pg.keyboard.type("yaml certificate")
            await pg.wait_for_timeout(300)
            await pg.keyboard.press("Enter")
            await pg.wait_for_selector("#yc-text")

            async def check(text, old=""):
                await pg.fill("#yc-text", text)
                await pg.fill("#yc-before", old)
                await pg.click(".yamlcheck .mf .btn.primary")
                await until(lambda: js("!!document.querySelector('#yc-out .mc-verdict, #yc-out .mc-list')"), 15)
                await pg.wait_for_timeout(150)
                return await pg.inner_text("#yc-out")
            t = await check(VALUES)
            S(r, "broken YAML inside a ConfigMap, with the line of the file", "Do not commit this yet" in t and "Line 7 already has the empty value {}" in t and "line 8" in t, t[:600])
            await pic("a_inside")
            await pg.click("#yc-out .mc-line >> nth=0")
            S(r, "a click shows the line in the file", "disk: ssd" in await js("document.querySelector('#yc-out .kbdoc .hl').innerText"))
            new = JOB.replace("      restartPolicy: Never\n", "      restartPolicy: Never\n      nodeSelector: {pool: shop}\n")
            t = await check(new, JOB)
            S(r, "a change of a Job that Kubernetes refuses", "does not allow a change of spec.template" in t and "upgrade.force" in t and "nodeSelector.pool" in t, t[:700])
            await pic("b_frozen")
            t = await check(DEPLOY.replace("web:1.4", "web:1.5"), DEPLOY)
            S(r, "an allowed change: only shown", "No problem found" in t and "web:1.5" in t and "1 change" in t, t[:400])
            f = Path(tempfile.mkdtemp())
            for n, x in (("good.yaml", DEPLOY), ("values.yaml", VALUES), ("photo.yaml", "")):
                (f / n).write_text(x)
            (f / "photo.yaml").write_bytes(b"\x89PNG\r\n\x00\x00\x00")
            await pg.set_input_files("#yc-file", [str(f / n) for n in ("good.yaml", "values.yaml", "photo.yaml")])
            await until(lambda: js("!!document.querySelector('#yc-out .mc-list')"), 15)
            t = await pg.inner_text("#yc-out")
            S(r, "several files, the bad ones first", t.index("photo.yaml") < t.index("good.yaml") and t.index("values.yaml") < t.index("good.yaml") and "no text file" in t, t[:400])
            n = len(W.lines(A.id))
            await pg.click(".yamlcheck .mf .btn >> text=Copy report")
            await pg.wait_for_timeout(400)
            S(r, "the report can be copied", "# YAML check" in await js("navigator.clipboard.readText()"))
            S(r, "nothing ran in the terminal for it", len(W.lines(A.id)) == n)
            await W.close_modal()
            env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(ROOT), os.environ.get("PYTHONPATH", "")])}
            x = subprocess.run([sys.executable, "-m", "dvsynq", "check-yaml", str(f / "values.yaml"), str(f / "good.yaml")], capture_output=True, text=True, env=env, cwd=ROOT)
            S(r, "dvsynq check-yaml: exit code 1", x.returncode == 1 and "nodeSelector" not in x.stderr and "line 8" in x.stdout, (x.returncode, x.stdout[:300], x.stderr[:200]))
            x = subprocess.run([sys.executable, "-m", "dvsynq", "check-yaml", str(f / "good.yaml")], capture_output=True, text=True, env=env, cwd=ROOT)
            S(r, "... and 0 for a good file", x.returncode == 0, x.stdout[:300])
        await W.step("Check YAML before a commit", s_yaml)

        async def s_fill(r):
            await js("(() => { const t = S.tabs.get(S.active); setKube(t, { ctx: 'london-k8s', ns: 'shop' }, 'shell', false); document.querySelector('#kube-ctx').value = document.querySelector('#kube-ns').value = ''; KS.auto = null; kubeTab(); })()")
            S(r, "context and namespace of the tab are filled in", await pg.input_value("#kube-ctx") == "london-k8s" and await pg.input_value("#kube-ns") == "shop")
            await pg.fill("#kube-ns", "payments")
            await js("(() => { setKube(S.tabs.get(S.active), { ctx: 'oslo-k8s', ns: 'shop' }, 'shell', false); kubeTab(); })()")
            S(r, "what you wrote yourself stays", await pg.input_value("#kube-ns") == "payments" and await pg.input_value("#kube-ctx") == "london-k8s")
        await W.step("The Kubernetes panel follows the tab", s_fill)
        await b.close()
    stop()
    res = {"title": f"DVSynq {__version__}: checks before and after a change", "steps": W.steps, "page_errors": errors,
           "counts": {k: sum(1 for s in W.steps if s["status"] == k) for k in ("PASS", "FAIL", "SKIP")},
           "started": time.strftime("%Y-%m-%d %H:%M:%S"), "platform": sys.platform}
    await evidence_shots(W.steps, W.shots, res["title"])
    (out / "ui_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"\nCHECKS: {res['counts']}  page errors: {len(errors)} {errors[:3]}")
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="checks_out")
    res = asyncio.run(run(Path(ap.parse_args().out)))
    sys.exit(1 if res["counts"]["FAIL"] or res["page_errors"] else 0)
