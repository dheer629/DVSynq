"""Take every screenshot of the documentation from the running app, with one invented demo company.

    sudo bash tests/e2e/setup_sshd.sh && sudo python tools/make_screenshots.py [name ...]

Writes docs/images/<name>.webp. Needs a disposable Linux machine and root: it creates demo accounts, host names under
example.net that point to 127.0.0.1, and a kubectl stand-in. SSH sessions, files and tunnels are real; cluster data
and AI answers are scripted. Give names to retake only those pictures.
"""
from __future__ import annotations

import asyncio
import base64
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

os.environ["DVSYNQ_UI"] = "minimal"
os.environ["DVSYNQ_NO_BROWSER"] = "1"
from aiohttp import web  # noqa: E402
from PIL import Image  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests" / "e2e")]
from hold import held  # noqa: E402
from dvsynq.__main__ import _free_port, start_server  # noqa: E402

OUT = ROOT / "docs" / "images"
PW = "Demo-Passw0rd!"
SIZE = {"width": 1440, "height": 780}
SITES = {"lon": "London", "osl": "Oslo", "dub": "Dublin"}

KUBECTL = r"""#!/bin/bash
# kubectl stand-in with demo data for the documentation screenshots
a="$*"
pods() { cat <<'T'
checkout-6f7c9d5b8-q4x2n    0/1     CrashLoopBackOff   7 (2m11s ago)   14m
orders-api-7d9f8b6c5-2lkzv  1/1     Running            0               3d4h
orders-api-7d9f8b6c5-9wq7m  1/1     Running            0               3d4h
redis-0                     1/1     Running            0               21d
web-5b8d7f9c46-hx6rp        1/1     Running            0               3d4h
web-5b8d7f9c46-tn8vd        1/1     Running            0               3d4h
T
}
case "$a" in
  *"get nodes"*) cat <<'T'
NAME            STATUS   ROLES           AGE    VERSION   INTERNAL-IP
lon-k8s-cp-01   Ready    control-plane   212d   v1.33.4   10.0.10.11
lon-k8s-wk-01   Ready    worker          212d   v1.33.4   10.0.10.21
lon-k8s-wk-02   Ready    worker          212d   v1.33.4   10.0.10.22
T
  ;;
  *"get pod checkout"*"-o json"*) cat <<'T'
{"kind": "Pod", "metadata": {"name": "checkout-6f7c9d5b8-q4x2n", "namespace": "shop", "labels": {"app.kubernetes.io/name": "checkout"}},
 "spec": {"nodeName": "lon-k8s-wk-02", "containers": [{"name": "app", "image": "registry.example.net/shop/checkout:4.12.0", "resources": {"limits": {"memory": "256Mi"}}}]},
 "status": {"phase": "Running", "containerStatuses": [{"name": "app", "ready": false, "restartCount": 7, "state": {"waiting": {"reason": "CrashLoopBackOff"}}, "lastState": {"terminated": {"reason": "Error", "exitCode": 1}}}]}}
T
  ;;
  *"get pods"*"--no-headers"*) pods;;
  *"get pods"*) echo "NAME                        READY   STATUS             RESTARTS        AGE"; pods;;
  *"get events"*) cat <<'T'
LAST SEEN   TYPE      REASON      OBJECT                         MESSAGE
2m11s       Warning   BackOff     pod/checkout-6f7c9d5b8-q4x2n   Back-off restarting failed container app
4m02s       Warning   Unhealthy   pod/checkout-6f7c9d5b8-q4x2n   Readiness probe failed: connection refused
T
  ;;
  *"top pods"*) cat <<'T'
NAME                        CPU(cores)   MEMORY(bytes)
orders-api-7d9f8b6c5-2lkzv  182m         412Mi
web-5b8d7f9c46-hx6rp        96m          188Mi
redis-0                     41m          96Mi
T
  ;;
  *logs*) cat <<'T'
2026-12-24T08:14:02Z INFO  checkout 4.12.0 starting
2026-12-24T08:14:02Z INFO  loading configuration from /etc/checkout/app.yaml
2026-12-24T08:14:03Z INFO  connecting to payments-db:5432
2026-12-24T08:14:08Z ERROR payments-db:5432 connection refused (attempt 5 of 5)
2026-12-24T08:14:08Z FATAL cannot start without the payments database, exiting with code 1
T
  ;;
  *"get deploy,svc"*) cat <<'T'
NAME                         READY   UP-TO-DATE   AVAILABLE   AGE
deployment.apps/checkout     0/1     1            0           14m
deployment.apps/orders-api   2/2     2            2           90d
deployment.apps/web          2/2     2            2           90d

NAME                 TYPE        CLUSTER-IP    EXTERNAL-IP   PORT(S)    AGE
service/checkout     ClusterIP   10.96.12.40   <none>        8080/TCP   90d
service/orders-api   ClusterIP   10.96.12.41   <none>        8080/TCP   90d
service/redis        ClusterIP   10.96.12.42   <none>        6379/TCP   90d
service/web          NodePort    10.96.12.43   <none>        80:30080/TCP   90d
T
  ;;
  *"get deploy"*) cat <<'T'
NAME         READY   UP-TO-DATE   AVAILABLE   AGE
checkout     0/1     1            0           14m
orders-api   2/2     2            2           90d
web          2/2     2            2           90d
T
  ;;
  *"get endpoints"*) echo "NAME          ENDPOINTS   AGE"; echo "payments-db   <none>      90d";;
  *"get kustomizations"*) cat /usr/local/share/dvsynq_demo/kustomizations;;
  *"get helmreleases"*) cat /usr/local/share/dvsynq_demo/helmreleases;;
  *"get gitrepositories"*) cat /usr/local/share/dvsynq_demo/sources;;
  *"get secrets"*) cat /usr/local/share/dvsynq_demo/secrets;;
  *"get ingresses"*) cat /usr/local/share/dvsynq_demo/ingresses;;
  *"get httpproxies"*) cat /usr/local/share/dvsynq_demo/httpproxies;;
  *"config get-contexts"*) echo "CURRENT   NAME         CLUSTER      AUTHINFO     NAMESPACE"; echo "*         london-k8s   london-k8s   london-k8s   shop";;
  *"rollout restart"*) echo "deployment.apps/web restarted";;
  *) echo "No resources found";;
esac
"""


def sh(*a, **k):
    return subprocess.run(a, check=k.pop("check", True), capture_output=True, text=True, **k)


def prepare() -> None:
    hosts = Path("/etc/hosts").read_text()
    names = [f"{s}-{r}.example.net" for s in SITES for r in ("web-01", "db-01")] + ["gateway.example.net", "build-01.example.net", "bastion.example.net"]
    add = [n for n in names if n not in hosts]
    if add:
        with open("/etc/hosts", "a") as f:
            f.write("127.0.0.1 " + " ".join(add) + "\n")
    Path("/usr/local/bin/kubectl").write_text(KUBECTL)
    import tempfile
    sys.path[:0] = [str(ROOT / "tests/e2e"), str(ROOT / "tests")]
    import kube_fixture
    demo, tmp = Path("/usr/local/share/dvsynq_demo"), Path(tempfile.mkdtemp())
    demo.mkdir(exist_ok=True)
    kube_fixture.write_stand_in(tmp)
    for k, v in json.loads((tmp / "data.json").read_text()).items():
        (demo / k).write_text(v + "\n")
        (demo / k).chmod(0o644)
    os.chmod("/usr/local/bin/kubectl", 0o755)
    for s, city in SITES.items():
        u = f"{s}-ops"
        if sh("id", u, check=False).returncode:
            sh("useradd", "-m", "-s", "/bin/bash", u)
        sh("chpasswd", input=f"{u}:{PW}\n")
        h = Path("/home") / u
        for d in ("releases/4.12.0", "logs", "backup"):
            (h / d).mkdir(parents=True, exist_ok=True)
        old = {"replicas": 2, "tls": "1.2"} if s == "osl" else {"replicas": 3, "tls": "1.3"}
        (h / "app.conf").write_text(f"site={city.lower()}\nrole=production\nversion=4.12.0\nreplicas={old['replicas']}\ntls_min_version={old['tls']}\nsession_timeout=900\nmaintenance=off\n")
        (h / "orders.log").write_text("".join(
            f"2026-12-24 08:{m:02d}:{(m * 7) % 60:02d} {lv} {t}\n" for m, lv, t in (
                (2, "INFO ", "orders-api started, version 4.12.0"), (3, "INFO ", "connected to redis-0:6379"),
                (7, "INFO ", "GET /orders 200 12ms"), (9, "WARN ", "checkout slow response 1840ms"),
                (11, "INFO ", "POST /orders 201 31ms"), (14, "ERROR", "checkout unavailable: connection refused"),
                (14, "ERROR", "POST /orders 502 5003ms"), (15, "WARN ", "retrying checkout in 5s"), (16, "INFO ", "GET /health 200 1ms"))))
        for n, size in (("release-notes.md", 2400), ("web.tar.gz", 1_840_000), ("checksums.txt", 190)):
            p = h / "releases/4.12.0" / n
            if not p.exists():
                p.write_bytes(os.urandom(size) if n.endswith("gz") else b"release 4.12.0\n" * (size // 15))
        (h / ".hushlogin").touch()
        (h / ".bashrc").write_text(f"PS1='\\[\\e[1;32m\\]ops@${{SITE_HOST:-{s}-web-01}}\\[\\e[0m\\]:\\[\\e[1;34m\\]\\w\\[\\e[0m\\]$ '\nalias ls='ls --color=auto'\n")
        sh("chown", "-R", f"{u}:{u}", str(h))


class Model:
    """Scripted OpenAI-compatible model."""

    def __init__(self):
        self.script, self.n = [], 0

    async def chat(self, req):
        await req.json()
        st = self.script.pop(0) if self.script else {"content": "Ready."}
        if st.get("hold"):
            await st["hold"].wait()
        self.n += 1
        m = {"role": "assistant", "content": st.get("content", "")}
        if st.get("calls"):
            m["tool_calls"] = [{"id": f"c{self.n}_{i}", "type": "function", "function": {"name": n, "arguments": json.dumps(a)}} for i, (n, a) in enumerate(st["calls"])]
        return web.json_response({"choices": [{"message": m, "finish_reason": "tool_calls" if st.get("calls") else "stop"}], "usage": {}})

    async def start(self, models, port=0):
        app = web.Application(client_max_size=1 << 26)
        app.router.add_post("/v1/chat/completions", self.chat)

        async def lst(_):
            return web.json_response({"object": "list", "data": [{"id": x} for x in models]})
        app.router.add_get("/v1/models", lst)
        r = web.AppRunner(app, shutdown_timeout=0.1)
        await r.setup()
        s = web.TCPSite(r, "127.0.0.1", port)
        await s.start()
        return f"http://127.0.0.1:{s._server.sockets[0].getsockname()[1]}/v1"


async def run(only: set[str]) -> int:
    from playwright.async_api import async_playwright
    prepare()
    OUT.mkdir(parents=True, exist_ok=True)
    model = Model()
    url = await model.start(["demo-model"])
    await Model().start(["qwen3:8b", "llama3.1:8b"], 11434)
    data = Path(tempfile.mkdtemp(prefix="dvsynq_shots_"))
    core, link, _, stop = await asyncio.get_running_loop().run_in_executor(None, start_server, _free_port(), str(data))
    st = core.store
    st.update_settings({"ai": {"provider": "custom", "base_url": url, "model": "demo-model", "stream": False, "mode": "ask"}, "host_keys": "show"})
    socks, web_l = 1080, 8443
    st.upsert_identity({"name": "Shop operators", "username": "lon-ops", "auth": "password", "notes": "Shared by the London sessions"}, PW)
    st.upsert_identity({"name": "Cloud key", "username": "ec2-user", "auth": "key", "key_file": r"C:\Keys\bastion.ppk"})
    st.snippets = [dict(id=n.lower().replace(" ", "-"), name=n, command=c, folder=f, pinned=pin) for n, c, f, pin in (
        ("Disk usage", "df -h", "Linux", True), ("Listening ports", "ss -ltnp", "Linux", False), ("Last errors", "grep -Ei 'error|fail' ~/orders.log | tail -20", "Linux", False),
        ("Unhealthy pods", "kubectl get pods -A | grep -vE 'Running|Completed'", "Kubernetes", True),
        ("Pod logs", "kubectl --context {{context:london-k8s|oslo-k8s|dublin-k8s}} -n {{namespace:shop}} logs {{pod}} --tail=200", "Kubernetes", False),
        ("Pods with nodes", "kubectl -n shop get pods -o wide", "Kubernetes", False))]
    st.save_snippets()

    def sess(name, folder, user, host, **k):
        port = k.pop("port", 2222)
        return st.upsert_session({"name": name, "folder": folder, "host": host, "port": port, "username": user, "auth": "password", "save_password": True, **k}, PW)
    gw = sess("gateway", "Shop/Gateway", "lon-ops", "gateway.example.net", startup_commands="export SITE_HOST=gateway; clear", tunnels=[
        {"type": "D", "listen_host": "127.0.0.1", "listen_port": socks},
        {"type": "L", "listen_host": "127.0.0.1", "listen_port": web_l, "dest_host": "127.0.0.1", "dest_port": 2222}])
    for s, city in SITES.items():
        sess(f"{s}-web-01", f"Shop/{city}", f"{s}-ops", f"{s}-web-01.example.net")
        sess(f"{s}-db-01", f"Shop/{city}", f"{s}-ops", f"{s}-db-01.example.net", startup_commands=f"export SITE_HOST={s}-db-01; clear",
             **({"proxy": {"type": "socks5", "host": "127.0.0.1", "port": socks, "localhost": True}, "connect_first": gw["id"], "notes": "Reached through the gateway"} if s == "osl" else {}))
    sess("shop-prod-01", "Shop/Production", "dub-ops", "dub-web-01.example.net", startup_commands="export SITE_HOST=shop-prod-01; clear")
    sess("build-01", "Lab", "lon-ops", "build-01.example.net", port=2224, startup_commands="export SITE_HOST=build-01; clear")
    st.upsert_session({"name": "bastion", "folder": "Cloud", "host": "bastion.example.net", "port": 2225, "username": "ec2-user", "auth": "key",
                       "key_file": r"C:\Keys\bastion.ppk"})
    st.upsert_session({"name": "Local shell", "protocol": "local", "folder": "Lab"})
    done, failed, errors = [], [], []
    chrome = os.environ.get("E2E_CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
    async with async_playwright() as p:
        b = await (p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch())
        ctx = await held(await b.new_context(viewport=SIZE, device_scale_factor=1.5))
        await ctx.grant_permissions(["clipboard-read", "clipboard-write"])
        pg = await ctx.new_page()
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.on("dialog", lambda d: asyncio.ensure_future(d.accept()))
        js = pg.evaluate

        async def nap(s=0.4):
            await pg.wait_for_timeout(int(s * 1000))

        async def save(name, clip=None, pad=0, maxh=0):
            await js("document.querySelectorAll('.toast').forEach(t => t.remove())")
            box = None
            if clip:
                r = await pg.locator(clip).last.bounding_box()
                x, y = max(0, r["x"] - pad), max(0, r["y"] - pad)
                box = {"x": x, "y": y, "width": min(SIZE["width"] - x, r["width"] + 2 * pad), "height": min(pg.viewport_size["height"] - y, maxh or r["height"] + 2 * pad)}
            await js("show => { const t = document.querySelector('#tip'); if (t) t.style.visibility = show ? '' : 'hidden'; }", name == "session-tree")     # a hint under the resting mouse covers what the picture is about
            raw = await pg.screenshot(**({"clip": box} if box else {}))
            await js("() => { const t = document.querySelector('#tip'); if (t) t.style.visibility = ''; }")
            if not only or name in only:
                Image.open(io.BytesIO(raw)).convert("RGB").save(OUT / f"{name}.webp", quality=88, method=6)
                done.append(name)

        async def part(title, fn):
            try:
                await fn()
            except Exception as e:
                failed.append(f"{title}: {type(e).__name__}: {str(e)[:300]}")
                await pg.screenshot(path=f"/tmp/shot_fail_{len(failed)}.png")
            await js("document.querySelectorAll('#modal-root .overlay').forEach(o => o.querySelector('[data-close]')?.click() ?? o.remove()); document.querySelector('#ctxmenu')?.classList.add('hidden')")
            await nap(0.2)

        async def open_tab(name):
            t = await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(core.tabs.open(dict(st.find_session(name)), st.find_session(name).get("protocol") != "local" and PW or ""), core.tabs.loop))
            for _ in range(100):
                if t.status == "connected":
                    break
                await asyncio.sleep(0.1)
            await nap(1.2)
            return t.id

        async def type_in(tid, *cmds, clear=True):
            await js(f"activate('{tid}')")
            for c in (["clear"] if clear else []) + list(cmds):
                core.tabs.loop.call_soon_threadsafe(core.tabs.write, core.tabs.get(tid), c + "\n")
                await nap(0.5)

        async def panels(*names, w=430):
            await js("(async () => { ['agent','sftp','kube','pulse','kb','docs','multirun','search'].forEach(p => { try { if (panelVisible(p)) hidePanel(p) } catch (e) {} }) })()")
            for n in names:
                await js(f"showPanel('{n}')")
            await js(f"L.docks.right.size = {w}; renderLayout(); fitTerms()")
            await nap(0.5)
        await pg.goto(link)
        await nap(1.5)
        # ------------------------------------------------------------ sessions
        async def home():
            await save("start-screen")
        await part("home", home)
        await js("expandAllSessions()")

        async def sessions():
            nonlocal osl_db, gate
            await pg.dblclick("#sess-tree >> text=osl-db-01")
            for _ in range(80):
                if sum(t.status == "connected" for t in core.tabs.tabs.values()) >= 2:
                    break
                await asyncio.sleep(0.25)
            await nap(1.5)
            osl_db = await js("S.order.find(i => S.tabs.get(i).info.title === 'osl-db-01')")
            gate = await js("S.order.find(i => S.tabs.get(i).info.title === 'gateway')")
            await js(f"activate('{osl_db}')")
            await pg.hover("#sess-tree >> text=osl-db-01")
            await nap(1.2)
            await save("session-tree")
            await pg.mouse.move(900, 500)
        osl_db = gate = ""
        await part("sessions", sessions)

        async def settings_pages():
            for cat, name in (("session", "session-settings"), ("proxy", "session-proxy")):
                await js(f"tabSettings(S.tabs.get('{osl_db}'), '{cat}')")
                await pg.wait_for_selector(".overlay .ptree")
                await nap()
                if cat == "proxy":
                    await pg.click("#f-pxtest")
                    await nap(1.5)
                await save(name, ".modal")
                await pg.click(".overlay [data-close]")
            await js(f"tabSettings(S.tabs.get('{gate}'), 'tunnels')")
            await nap(0.6)
            await save("session-tunnels", ".modal")
            await pg.click(".overlay [data-close]")
            await js("editSession(S.state.sessions.sessions.find(s => s.name === 'bastion'), 'auth')")
            await nap(0.5)
            if await pg.locator(".ptree >> text=Auth").count():
                await pg.locator(".ptree >> text=Auth").first.click()
            await nap()
            await save("session-key", ".modal")
        await part("settings pages", settings_pages)

        async def checks():
            await js(f"activate('{gate}')")
            await js("checkTunnels(S.tabs.get(S.active))")
            await pg.wait_for_selector(".chk-table", timeout=15000)
            await nap()
            await save("check-tunnels", ".modal")
        await part("check tunnels", checks)

        async def dialogs():
            for fn, name in (("importDlg()", "import"), ("exportDlg()", "export"), ("identitiesDlg()", "vault"), ("shortcutGuide()", "keyboard-guide")):
                await js(fn)
                await nap(0.6)
                await save(name, ".modal")
                await js("document.querySelectorAll('#modal-root .overlay').forEach(o => o.querySelector('[data-close]')?.click() ?? o.remove())")
                await nap(0.2)
        await part("dialogs", dialogs)

        async def server_key():
            import paramiko
            kh = data / "known_hosts"
            was, wrong = kh.read_text(), paramiko.RSAKey.generate(2048)
            kh.write_text(f"[lon-db-01.example.net]:2222 {wrong.get_name()} {wrong.get_base64()}\n")
            t = await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(core.open_session(st.find_session("lon-db-01")["id"], wait=0), core.tabs.loop))
            for _ in range(100):
                if t.status == "need_answer":
                    break
                await asyncio.sleep(0.1)
            await nap(0.8)
            await save("server-key", ".tw.active", maxh=250)
            core.tabs.loop.call_soon_threadsafe(core.tabs.close, t)
            kh.write_text(was)
            await nap(0.6)
        await part("server key", server_key)

        async def hover_help():
            await js("editSession({}, { cat: 'tunnels' })")
            await nap(0.6)
            await pg.hover("#f-tdst")
            await nap(0.9)
            a, t = await pg.locator(".modal").last.bounding_box(), await pg.locator("#tip").bounding_box()
            x = a["x"] + 150
            raw = await pg.screenshot(clip={"x": x, "y": a["y"], "width": min(SIZE["width"], max(a["x"] + a["width"], t["x"] + t["width"]) + 12) - x, "height": min(420, a["height"])})
            if not only or "hover-help" in only:
                Image.open(io.BytesIO(raw)).convert("RGB").save(OUT / "hover-help.webp", quality=90, method=6)
            await pg.mouse.move(5, 5)
        await part("hover help", hover_help)
        async def help_window():
            await js("helpCenter('menus')")
            await nap(1.0)
            await save("help-window", ".modal")
            await pg.fill("#hp-q", "tunnel")
            await js("document.querySelector('.help-win .mtabs [data-mt=tricks]').click()")
            await nap(0.5)
            await save("help-search", ".modal")
            await js("document.querySelector('#modal-root [data-close]').click()")
        async def builder():
            await js("helpCenter('build')")
            await nap(0.6)
            await pg.mouse.move(5, 5)
            await save("command-builder", ".modal")
            await js("document.querySelector('#modal-root [data-close]').click()")

        async def builder_fill():
            await type_in(lon, "kubectl -n shop get pods")
            await js("helpCenter('build')")
            await pg.fill("#hp-q", "logs of a pod")
            await pg.press("#hp-q", "Enter")
            await pg.locator(".bd-c button").filter(has_text="checkout-").click()
            await pg.locator(".bd-chk label").filter(has_text="Before the last restart").click()
            await pg.fill("#hp-q", "")
            await pg.evaluate("document.querySelector('.bd-pick').hidden = true; document.querySelector('.bd-form').hidden = false; document.activeElement.blur()")
            await pg.mouse.move(5, 5)
            await nap(0.8)
            await save("command-builder-fill", ".modal")
            await js("document.querySelector('#modal-root [data-close]').click()")
        await part("help", help_window)
        await part("builder", builder)
        for t in (osl_db, gate):
            if t:
                await js(f"post('/api/tabs/{t}/action', {{action: 'close'}})")
        await nap(0.8)

        # ------------------------------------------------------------ terminal
        lon, osl, dub = [await open_tab(f"{x}-web-01") for x in SITES]
        await type_in(lon, "kubectl -n shop get pods", "tail -n 6 orders.log")
        await type_in(osl, "cat app.conf", "ls releases/4.12.0")
        await type_in(dub, "uptime", "df -h / | tail -n 1", "tail -n 3 orders.log")
        await js(f"activate('{lon}')")

        async def views():
            await save("workspace")
            await type_in(lon, clear=True)                 # typed with the keyboard: the header shows context and time
            await js("S.tabs.get(S.active).term.focus()")
            await pg.keyboard.type("kubectl --context london-k8s -n shop get pods\n", delay=5)
            await nap(1.0)
            await pg.keyboard.type("tail -n 6 orders.log\n", delay=5)
            await nap(1.6)
            box = await js("(() => { const r = document.querySelector('.tw.active').getBoundingClientRect(); return { x: r.x, y: r.y, width: r.width, height: Math.min(330, r.height) }; })()")
            Image.open(io.BytesIO(await pg.screenshot(clip=box))).convert("RGB").save(OUT / "futuristic.webp", quality=90, method=6)
            await type_in(lon, "kubectl -n shop get pods")
            await nap(0.6)
            await builder_fill()
            await js("deck()")
            await pg.fill("#dk-q", "log")
            await pg.locator(".dk-i").filter(has_text="Log of the container before the restart").click()
            await pg.evaluate("(() => { const i = document.querySelector('[data-f=pod]'), o = [...document.querySelectorAll('#dk-l-pod option')].map(x => x.value).find(x => /checkout/.test(x)); if (o) i.value = o; i.oninput(); const n = document.querySelector('[data-f=ns]'); n.value = 'shop'; n.oninput(); })()")
            await nap(0.6)
            await save("command-deck", ".modal")
            await js("document.querySelector('#modal-root [data-close]').click()")
            pos = await js("(() => { const r = [...document.querySelectorAll('.tw.active .xterm-rows > div')].find(d => /^checkout-/.test(d.textContent)), t = S.tabs.get(S.active).term, b = document.querySelector('.tw.active .xterm-screen').getBoundingClientRect(), q = r.getBoundingClientRect(); return { x: b.left + 3.5 * b.width / t.cols, y: q.top + q.height / 2 }; })()")
            await pg.mouse.move(pos["x"] + 9, pos["y"])
            await pg.mouse.move(pos["x"], pos["y"], steps=3)
            await nap(0.3)
            await pg.keyboard.down("Control")
            await pg.mouse.click(pos["x"], pos["y"])
            await pg.keyboard.up("Control")
            await nap(0.6)
            box = await js("(() => { const r = document.querySelector('.tw.active').getBoundingClientRect(); return { x: r.x, y: r.y, width: Math.min(900, r.width), height: Math.min(400, r.height) }; })()")
            Image.open(io.BytesIO(await pg.screenshot(clip=box))).convert("RGB").save(OUT / "ctrl-click.webp", quality=90, method=6)
            await pg.keyboard.press("Escape")
            await js("outputView()")
            await pg.locator(".tv th").filter(has_text="RESTARTS").click()
            await pg.locator(".tv th").filter(has_text="RESTARTS").click()
            await nap()
            await save("output-table", ".modal")
            await js("document.querySelector('#modal-root [data-close]').click()")
            await type_in(lon, "kubectl -n shop get pod checkout-6f7c9d5b8-q4x2n -o json")
            await js("outputView()")
            await pg.fill("#jv-q", "reason")
            await nap()
            await save("output-json", ".modal")
            await js("document.querySelector('#modal-root [data-close]').click()")
            await js(f"tabAction('{dub}', 'production', {{ value: 'on' }}); activate('{dub}')")
            await nap(1.0)
            top = await js("document.querySelector('#tabbar').getBoundingClientRect().y")
            box = await js("(() => { const r = document.querySelector('.tw.active').getBoundingClientRect(); return { x: r.x, y: r.y, width: Math.min(900, r.width), height: Math.min(300, r.height) }; })()")
            box["height"] += box["y"] - top
            box["y"] = top
            Image.open(io.BytesIO(await pg.screenshot(clip=box))).convert("RGB").save(OUT / "production.webp", quality=90, method=6)
            await pg.click(f"#tabbar .tab[data-tid='{dub}'] .t-title", button="right")
            await nap()
            m = await pg.locator("#ctxmenu").bounding_box()
            box = {"x": max(0, m["x"] - 330), "y": top, "width": m["width"] + 370, "height": min(SIZE["height"] - top, m["y"] + m["height"] + 14 - top)}
            Image.open(io.BytesIO(await pg.screenshot(clip=box))).convert("RGB").save(OUT / "tab-menu.webp", quality=90, method=6)
            await pg.keyboard.press("Escape")
            await js(f"tabAction('{dub}', 'production', {{ value: '' }}); activate('{lon}')")
            await js("setUiMode('full'); showPanel('agent')")
            await nap(1.2)
            await js("document.querySelectorAll('.toast').forEach(t => t.remove()); KeyTips.show()")
            await nap()
            await save("key-tips")
            await js("KeyTips.hide(); setUiMode('minimal')")
            await nap(1.0)
            await js("setView('grid')")
            await nap(0.8)
            await save("grid-view")
            await js("setView('tabs')")
            await js(f"activate('{lon}')")
            await js("findTerminal()")
            await nap()
            await save("switch-terminal", ".modal")
        await part("views", views)

        async def shots():
            await js("shoot('all')")
            await pg.wait_for_selector(".shots figure >> nth=2")
            await nap(0.5)
            await save("screenshots", ".modal")
            await js("SHOTS.length = 0")
            await js("document.querySelectorAll('.overlay').forEach(o => o.querySelector('[data-close]').click()); exportTerminals()")
            await nap(0.5)
            await pg.check("[name=xs2][value=each]")
            await pg.set_viewport_size({"width": 1440, "height": 1000})
            await nap(0.3)
            await save("export-terminals", ".modal")
            await pg.set_viewport_size(SIZE)
        await part("screenshots", shots)

        async def tab_facts():
            await home()
            await js("""(() => { const T = [...S.tabs.values()], w = (u, h, d, g) => ({ user: u, host: h, dir: d, git: g || '', root: u === 'root', far: false });
              paintTab = (o => (t, el) => { const f = t.demo; if (f) { t.kset = f.kset; t.kube = null; t.where = f.where; t.run = f.run; t.done = f.done; } return o(t, el); })(paintTab);
              const now = Date.now(), k = (c, n) => ({ ctx: c, ns: n, how: 'shell', at: now, old: false });
              const D = [{ kset: k('london-k8s', 'shop'), where: w('lon-ops', 'lon-web-01', '~') }, { kset: k('oslo-k8s', 'shop'), where: w('osl-ops', 'osl-web-01', '~'), run: { cmd: 'helm upgrade checkout ./chart', from: performance.now() - 72000, key: '$' } }, { kset: k('dublin-k8s', 'payments'), where: w('dub-ops', 'dub-web-01', '~'), done: { cmd: 'flux reconcile helmrelease ledger', ms: 4100, code: 1, errs: 1 } }];
              T.forEach((t, i) => { t.demo = D[i % 3]; if (t.demo.run) t.demo.run.key = promptKey(splitPrompt(cursorLine(t).text)?.head || ''); paintTab(t); }); })()""")
            await nap(0.6)
            for n, on in (("tabs-details", False), ("tabs-clean", True)):
                await js(f"setClean({str(on).lower()})")
                await nap(1.3)
                box = await js("(() => { const a = document.querySelector('#tabbar').getBoundingClientRect(), z = document.querySelector('.tw.active').getBoundingClientRect(); return { x: 0, y: 0, width: innerWidth, height: Math.min(innerHeight, z.top + 150) }; })()")
                if not only or n in only:
                    Image.open(io.BytesIO(await pg.screenshot(clip=box))).convert("RGB").save(OUT / f"{n}.webp", quality=90, method=6)
                    done.append(n)
            await js("setClean(false)")
            await js("[...S.tabs.values()].forEach(t => { t.demo = null; t.run = t.done = t.kset = null; paintTab(t); })")
        await part("tab facts", tab_facts)

        async def multi():
            await pg.mouse.move(900, 400)                    # no session card over the picture
            await js("setMultiTab(true); S.order.forEach(i => S.tabs.get(i).sel = true); renderTabbar(); renderMultibar(); setMultiMode('collect')")
            await pg.fill("#cmd-input", "cat app.conf")
            await pg.press("#cmd-input", "Enter")
            await nap(0.8)
            if await pg.locator(".overlay .mf .btn.primary, .overlay .mf .btn.danger").count():
                await pg.locator(".overlay .mf .btn.primary, .overlay .mf .btn.danger").last.click()
            await pg.wait_for_selector("#mr-grid .mr-card", timeout=15000)
            await js("L.docks.bottom.size = 330; renderLayout(); fitTerms()")
            await nap(0.8)
            await save("multi-run")
            await js("hidePanel('multirun'); setMultiMode('type')")
            await pg.fill("#cmd-input", "uptime")
            await nap(0.4)
            await save("multi-tab")
            await pg.fill("#cmd-input", "")
            await js("setMultiTab(false); S.order.forEach(i => S.tabs.get(i).sel = false); renderTabbar(); renderMultibar()")
        await part("multi", multi)

        async def reading():
            await js(f"activate('{lon}')")
            await js("pageView(S.tabs.get(S.active))")
            await pg.wait_for_selector(".reader article")
            await nap(0.5)
            await save("page-view")
            await pg.keyboard.press("Escape")
            await nap()
            await pg.click(".tw.active .xterm")
            await pg.keyboard.press("Control+f")
            await nap()
            await pg.fill("#fr-query", "checkout")
            await pg.press("#fr-query", "Enter")
            await nap(0.5)
            await save("find")
            await pg.keyboard.press("Escape")
            await js("findAll('ERROR')")
            await nap(0.8)
            await js("L.docks.bottom.size = 260; renderLayout(); fitTerms()")
            await nap(0.6)
            await save("find-all-tabs")
            await js("hidePanel('search')")
            await js("clearMarks(); S.tabs.forEach(t => t.term.clearSelection())")
        await part("reading", reading)

        async def tools():
            await js(f"activate('{lon}'); filterDlg()")
            await nap()
            await pg.click(".overlay [data-fp] >> text=/error/i")
            await nap()
            await save("filter-lines", ".modal")
            await js("document.querySelectorAll('.overlay').forEach(o => o.querySelector('[data-close]').click())")
            await type_in(lon, "cat app.conf")
            await type_in(osl, "cat app.conf")
            await js(f"activate('{lon}'); compareDlg()")
            await nap()
            await pg.select_option("#cp-a", lon)
            await pg.select_option("#cp-b", osl)
            await nap(0.5)
            await save("compare-tabs", ".modal")
            await js("document.querySelectorAll('.overlay').forEach(o => o.querySelector('[data-close]').click())")
            await js("textWorkbench('{\"service\":\"checkout\",\"restarts\":7,\"nodes\":[\"lon-k8s-wk-01\",\"lon-k8s-wk-02\"]}')")
            await nap()
            await pg.click("[data-op='JSON pretty']")
            await nap()
            await save("text-workbench", ".modal")
            await js("document.querySelectorAll('.overlay').forEach(o => o.querySelector('[data-close]').click())")
            await js("regexDlg('(\\\\w+)=(\\\\d+)', 'replicas=3\\nsession_timeout=900\\nmaintenance=off')")
            await nap(0.5)
            await save("regex-tester", ".modal")
        await part("tools", tools)

        async def ai_off():
            await js("document.querySelectorAll('.overlay').forEach(o => o.querySelector('[data-close]').click())")
            await js("setAi(false)")
            await nap(0.5)
            await js("document.querySelectorAll('.toast').forEach(t => t.remove())")
            await nap(0.3)
            area = {"x": 0, "y": 0, "width": 900, "height": round(await js("document.querySelector('#tabbar').getBoundingClientRect().bottom + 6"))}
            off_png = await pg.screenshot(clip=area)
            await js("setAi(true)")
            await nap(0.5)
            await js("document.querySelectorAll('.toast').forEach(t => t.remove()); hidePanel('agent')")
            await nap(0.3)
            on_png = await pg.screenshot(clip=area)
            a, z = (Image.open(io.BytesIO(x)).convert("RGB") for x in (on_png, off_png))
            both = Image.new("RGB", (a.width, a.height * 2 + 24), "#ffffff")
            both.paste(a, (0, 0))
            both.paste(z, (0, a.height + 24))
            both.save(OUT / "ai-button.webp", quality=90, method=6)
            await js("setSafe(false)")
            await nap(0.6)
            await js("document.querySelectorAll('.toast').forEach(t => t.remove())")
            await nap(0.3)
            z = Image.open(io.BytesIO(await pg.screenshot(clip=area))).convert("RGB")
            both.paste(z, (0, a.height + 24))
            both.save(OUT / "safe-switch.webp", quality=90, method=6)
            await js("setSafe(true)")
            await nap(0.4)
            await js("setAi(false)")
            await nap(0.5)
            await js("document.querySelectorAll('.toast').forEach(t => t.remove()); settingsDlg()")
            await pg.click(".mtabs [data-mt=ai]")
            await nap(0.3)
            await save("ai-off", ".modal")
            await js("document.querySelectorAll('.overlay').forEach(o => o.querySelector('[data-close]').click())")
            await js("setAi(true)")
            await nap(0.5)
            await js("document.querySelectorAll('.toast').forEach(t => t.remove())")
        await part("ai off", ai_off)

        # ------------------------------------------------------------ files, clusters, hosts
        async def font(px):
            await js(f"adjustTypography('size', {px})")
            await nap(0.4)
        async def transfer():
            loc = Path("/tmp/deploy")
            (loc / "manifests").mkdir(parents=True, exist_ok=True)
            for n, k in (("checkout.yaml", 1800), ("web.yaml", 2100), ("runbook.md", 5200), ("web.tar.gz", 1_840_000)):
                (loc / n).write_bytes(b"x" * k)
            await js(f"activate('{lon}'); showPanel('sftp')")
            await js(f"S.sftp.tab = '{lon}'; S.sftp.path = '/home/lon-ops/releases/4.12.0'; renderSftp(); renderLocal({json.dumps(str(loc))})")
            await nap(1)
            await pg.click("#xf-wide")
            await js("L.docks.bottom.size = 400; renderLayout(); fitTerms()")
            await nap(1)
            await pg.click("#lc-list >> text=checkout.yaml")
            await pg.click("#xf-upload")
            await nap(1.5)
            await save("transfer")
            await js(f"editRemote('{lon}', '/home/lon-ops/app.conf')")
            await nap(1)
            await save("remote-editor", ".modal")
        await part("transfer", transfer)
        await js("hidePanel('sftp')")

        async def kube():
            await font(12)
            await panels("kube", w=600)
            await js(f"activate('{lon}')")
            await type_in(lon, "kubectl config get-contexts")
            await pg.fill("#kube-ctx", "london-k8s")
            await pg.fill("#kube-ns", "shop")
            await pg.click("[data-ka=health]") if await pg.locator("[data-ka=health]").count() else await pg.locator("#kube-acts button").first.click()
            await nap(4)
            await save("kube-health")
            for act, name in (("blocker", "kube-blocker"), ("certs", "kube-certificates")):
                await pg.click(f"[data-ka={act}]")
                await nap(3)
                await save(name, "#rp-kube", 0, 640)
            await pg.fill("#kube-pod", "checkout-6f7c9d5b8-q4x2n")
            await pg.click("[data-ka=previous]")
            await nap(2)
            await save("kube-logs", "#rp-kube", 0, 375)
        await part("kube", kube)

        async def yaml_check():
            from test_yamlcheck import JOB
            await js("yamlCheck()")
            old = JOB.replace("notify-setup", "alerts-setup")
            new = old.replace("      restartPolicy: Never\n", "      restartPolicy: Never\n      nodeSelector: {pool: shop}\n")
            await pg.fill("#yc-text", new)
            await pg.fill("#yc-before", old)
            await pg.click(".yamlcheck .mf .btn.primary")
            await nap(1)
            await save("yaml-check", ".modal")
            await pg.fill("#yc-before", "")
            await pg.fill("#yc-text", "apiVersion: v1\nkind: ConfigMap\nmetadata:\n  name: web-values\n  namespace: shop\ndata:\n  values.yaml: |\n    web:\n      replicas: 2\n      nodeSelector: {}\n        disk: ssd\n")
            await pg.click(".yamlcheck .mf .btn.primary")
            await nap(1)
            await save("yaml-check-inside", ".modal")
            await js("document.querySelector('#modal-root [data-close]').click()")
            from checks_sweep import tls_server
            Path("/tmp/dvck").mkdir(exist_ok=True)
            srv, port = tls_server("web-tls")
            await js("certCheck()")
            await pg.fill("#ct-a", f"127.0.0.1:{port}")
            await pg.fill("#ct-n", "berlin.example.net")
            await pg.press("#ct-n", "Enter")
            await nap(1.5)
            await save("certificate-check", ".modal")
            srv.close()
            await js("document.querySelector('#modal-root [data-close]').click()")
        await part("yaml check", yaml_check)

        async def pulse():
            await panels("pulse", w=460)
            await js("PS.ok = true")
            await pg.click("#pulse-refresh")
            await pg.wait_for_selector(".pcard", timeout=30000)
            await nap(1)
            await save("pulse")
        await part("pulse", pulse)

        # ------------------------------------------------------------ Brain
        def cmd(c, what, why, tab=None):
            return ("run_command", {"command": c, "summary": what, "reason": why, **({"tab": tab} if tab else {})})
        logs = cmd("kubectl -n shop logs checkout-6f7c9d5b8-q4x2n --previous --tail=50 | grep -E 'ERROR|FATAL'",
                   "Reads the last 50 log lines of the crashed checkout container and keeps the errors. Changes nothing.",
                   "The pod restarted 7 times. Its previous log shows why it stopped.")
        ep = cmd("kubectl -n shop get endpoints payments-db", "Shows which pods answer for the payments-db service. Changes nothing.",
                 "checkout could not connect to payments-db. This shows whether the database service has a healthy pod.")
        answer = ("**checkout keeps restarting because it cannot reach its database.**\n\n| Evidence | Source |\n|---|---|\n"
                  "| `payments-db:5432 connection refused` (5 attempts) | previous container log |\n| `payments-db` has no endpoints | service endpoints |\n\n"
                  "**Next step:** check why no `payments-db` pod is ready. Restarting checkout will not help until the database answers.")
        card = ".approval [data-ok='1']:not([data-scope])"

        async def ask(text, tab):
            await js(f"activate('{tab}')")
            await pg.fill("#agent-input", text)
            await pg.press("#agent-input", "Enter")

        async def idle():
            for _ in range(150):
                if not core.agent.busy:
                    break
                await asyncio.sleep(0.1)
            await nap(0.6)

        async def brain():
            await panels("agent", w=480)
            await type_in(lon, "kubectl -n shop get pods")
            model.script = [{"calls": [logs]}, {"calls": [ep]}, {"content": answer}]
            await ask("Why does checkout keep restarting?", lon)
            await pg.wait_for_selector(card)
            await nap(0.6)
            await pg.set_viewport_size({"width": 1440, "height": 1200})
            await nap(0.5)
            await js("document.querySelector('.approval').scrollIntoView({block: 'center'})")
            await nap(0.3)
            await save("brain-card", ".approval")
            await pg.set_viewport_size(SIZE)
            await nap(0.5)
            await pg.click(card)
            await pg.wait_for_selector(f"{card}")
            await nap(0.5)
            await pg.fill("#agent-input", "Check the payments-db pods as well")
            await nap()
            await save("brain-send-now", "#rp-agent", 0)
            await pg.fill("#agent-input", "")
            await pg.click(card)
            await idle()
            await save("brain-answer")
        await part("brain", brain)

        async def brain_queue():
            hold = asyncio.Event()
            model.script = [{"hold": hold, "content": "Both sites run version 4.12.0."}, {"content": "Done."}, {"content": "Done."}]
            await ask("Which version runs in London and Oslo?", lon)
            await nap(0.6)
            for t in ("Compare the replica counts", "Write a short handover note"):
                await pg.fill("#agent-input", t)
                await pg.press("#agent-input", "Enter")
                await nap()
            await save("brain-queue", "#rp-agent", 0)
            hold.set()
            await idle()
            await nap(1)
        await part("brain queue", brain_queue)

        async def brain_other():
            prod = await open_tab("shop-prod-01")
            await type_in(prod, "cat app.conf")
            model.script = [{"calls": [cmd("cat ~/app.conf", "Prints the application settings file. Changes nothing.", "To compare the production settings with London.", prod)]}, {"content": "The files are identical."}]
            await ask("Compare app.conf here with production", lon)
            await pg.wait_for_selector(card)
            await nap(0.6)
            await pg.set_viewport_size({"width": 1440, "height": 1200})
            await nap(0.5)
            await js("document.querySelector('.approval').scrollIntoView({block: 'center'})")
            await nap(0.3)
            await save("brain-other-tab", ".approval")
            await pg.set_viewport_size(SIZE)
            await pg.click(".approval [data-ok='0']:not([data-scope])")
            await idle()
            await js(f"post('/api/tabs/{prod}/action', {{action: 'close'}})")
        await part("brain other tab", brain_other)

        async def brain_colours():
            model.script = [{"content": "First look, then make room. Every line has its own colour:\n\n```bash\ndf -h /srv\ndu -sh /srv/shop/cache\nmkdir /srv/shop/cache-old\nsystemctl restart checkout\n```"}]
            await ask("How do I free space on /srv?", lon)
            await idle()
            await nap(0.8)
            await js("document.querySelector('#agent-log').scrollTop = 1e9")
            await nap(0.3)
            await save("brain-colours", "#agent-log .run:last-of-type, #agent-log .msg.ai:last-of-type")
        await part("brain colours", brain_colours)

        async def brain_open():
            names = ["osl-web-01", "dub-web-01", "shop-prod-01"]
            model.script = [{"calls": [("open_sessions", {"sessions": names, "reason": "To compare the settings on every site, as you asked."})]}, {"content": "OK."}]
            await ask("Open the other web servers and compare app.conf", lon)
            await pg.wait_for_selector(".seslist")
            await nap(0.5)
            await save("brain-open-sessions", ".approval")
            await pg.click(".approval [data-ok='0']:not([data-scope])")
            await idle()
        await part("brain open sessions", brain_open)

        async def export_chats():
            await js("exportChats('all')")
            await nap(0.6)
            await pg.set_viewport_size({"width": 1440, "height": 1050})
            await nap(0.3)
            await save("export-chats", ".modal")
            await pg.set_viewport_size(SIZE)
        await part("export chats", export_chats)

        async def ai_settings():
            await js(f"activate('{lon}'); settingsDlg(); setTimeout(() => $('.mtabs [data-mt=ai]').click(), 50)")
            await nap(0.6)
            await pg.select_option("#a-prov", "openrouter") if await pg.locator("#a-prov").count() else await pg.locator(".mtab.active select").first.select_option("openrouter")
            await nap(0.6)
            await save("ai-settings", ".modal")
            await js("localAiDlg()")
            await nap(3)
            if not await pg.locator(".modal >> text=qwen3").count():
                await pg.locator(".modal").last.locator("button", has_text="Scan").or_(pg.locator(".modal").last.locator("button", has_text="Find")).first.click()
                await nap(3)
            await save("ai-local", ".modal")
            await pg.locator(".overlay [data-close]").last.click()
            await js("customApiDlg({name: 'Company AI gateway', base_url: 'https://ai.example.com/v1', model: 'auto', key_source: 'sso', sso_issuer: 'https://login.example.com/company', sso_client_id: 'dvsynq-desktop'})")
            await nap(0.6)
            await save("ai-custom", ".modal")
        await part("ai settings", ai_settings)

        async def diagnosis():
            await type_in(lon, "tail -n 8 orders.log", "kubectl -n shop get events")
            await js("safeDiagnosis()")
            await pg.click("#rca-snapshot")
            await pg.fill("#rca-question", "Why did orders return 502?")
            await pg.click("#rca-preview")
            await pg.wait_for_selector("#rca-review:not([hidden])")
            await nap(0.5)
            await save("safe-diagnosis", ".modal")
        await part("safe diagnosis", diagnosis)

        # ------------------------------------------------------------ knowledge and documents
        async def docs():
            await panels("docs", w=520)
            await js("newMop()")
            await nap()
            for k, v in {"title": "Restart checkout in London", "env": "London production, context london-k8s, namespace shop", "purpose": "Bring checkout back after the payments database is available again.",
                         "impact": "Orders wait for up to one minute", "pre": "payments-db has at least one endpoint\nChange approved",
                         "steps": "Check the database :: kubectl --context london-k8s -n shop get endpoints payments-db\nRestart checkout :: kubectl --context london-k8s -n shop rollout restart deploy/checkout\nWatch the rollout :: kubectl --context london-k8s -n shop rollout status deploy/checkout",
                         "ver": "kubectl --context london-k8s -n shop get pods", "rb": "kubectl --context london-k8s -n shop rollout undo deploy/checkout"}.items():
                await pg.fill(f"#m-{k}", v)
            await save("mop", ".modal")
            await pg.click(".modal .btn.primary")
            await nap(1.5)
            core.kb.add_file("Restart payments.md", """# Restart payments in London

Version 3, 2026-11-20

## Purpose
Free the connections of the payments service.

## Environment
London production

## Service impact
Payments wait for up to two minutes.

## Pre-checks
```bash
kubectl --context london-k8s -n shop get pods
```

## Procedure
### Step 1: Save the settings
```bash
kubectl --context london-k8s -n shop get configmap payments -o yaml > payments.yaml
```
### Step 2: Restart
```bash
kubectl --context london-k8s –n shop rollout restart deploy/payments
kubectl --context london-k8s -n shpo delete pod <old-pod>
```
Expected output: deployment.apps/payments restarted

## Verification
Check that payments work.
""".encode(), "MOP")
            await js("document.querySelectorAll('.overlay').forEach(o => o.querySelector('[data-close]').click()); mopCheck('user:MOP/Restart payments.md')")
            await pg.wait_for_selector(".mc-verdict")
            await nap(0.6)
            await save("mop-check", ".modal")
            await pg.select_option("#mc-doc", "*")
            await pg.wait_for_selector(".mc-list")
            await nap(0.6)
            await save("mop-check-all", ".modal")
            core.kb.delete("user:MOP/Restart payments.md")
            await js("document.querySelectorAll('.overlay').forEach(o => o.querySelector('[data-close]').click()); newCheatsheet()")
            await nap()
            for k, v in {"title": "Shop on Kubernetes", "env": "London production, context london-k8s", "aud": "On-call engineers", "intro": "Everyday read-only checks.",
                         "items": "## Pods\nkubectl --context london-k8s -n shop get pods -o wide :: List pods and their nodes\nkubectl --context london-k8s -n shop top pods :: CPU and memory of every pod\n## Logs\nkubectl --context london-k8s -n shop logs deploy/checkout --tail=200 :: Last 200 log lines\nkubectl --context london-k8s -n shop logs deploy/checkout --previous :: Log of the crashed container\n## Events\nkubectl --context london-k8s -n shop get events --sort-by=.lastTimestamp :: Newest events last",
                         "tips": "Check the context before every change"}.items():
                await pg.fill(f"#cs-{k}", v)
            await save("cheat-sheet", ".modal")
            await pg.click(".modal .btn.primary")
            await nap(1.5)
            await js("document.querySelectorAll('.overlay').forEach(o => o.querySelector('[data-close]').click())")
            f = next(d["name"] for d in core.documents() if "Shop_on" in d["name"] and d["name"].endswith(".html"))
            p2 = await ctx.new_page()
            await p2.set_viewport_size({"width": 1100, "height": 560})
            await p2.goto(link.split("/?")[0] + f"/api/documents/{f}?inline=1&t={core.token}")
            raw = await p2.screenshot()
            if not only or "cheat-sheet-page" in only:
                Image.open(io.BytesIO(raw)).convert("RGB").save(OUT / "cheat-sheet-page.webp", quality=88, method=6)
                done.append("cheat-sheet-page")
            await p2.close()
            await panels("kb", w=520)
            await pg.fill("#kb-q", "restart checkout")
            await pg.press("#kb-q", "Enter")
            await nap(1)
            await save("memory-search")
            await pg.click("#kb-results .kbhit >> nth=0")
            await pg.wait_for_selector(".overlay .kbdoc, .overlay .kb-here")
            await nap(0.5)
            await save("memory-source")
            await pg.keyboard.press("Escape")
            await nap(0.4)
            await pg.click("#mem-tabs [data-mt=hist]")
            await nap(0.8)
            await save("command-history", "#rp-kb", 0, 408)
        await part("documents", docs)

        async def flow():
            await font(14)
            await panels()
            await js(f"activate('{lon}')")
            await pg.click("[data-side=snippets]")
            await nap(0.5)
            await pg.click("#snip-list >> text=Pod logs")
            await nap(0.6)
            await save("snippets", ".modal")
        await part("flow", flow)
        await pg.click("[data-side=sessions]")

        # ------------------------------------------------------------ look
        async def look():
            await js("Omni.open()")
            await nap()
            await pg.keyboard.type("pod logs", delay=20)
            await nap(0.8)
            await save("box")
            await pg.keyboard.press("Escape")
            for name, q, keys in (("box-more", "osl-db-01", ["ArrowRight"]), ("box-typo", "kuberntes", []), ("box-setting", ">font", [])):
                await pg.keyboard.press("Control+A")
                await pg.keyboard.type(q, delay=20)
                for k in keys:
                    await pg.keyboard.press(k)
                await nap(0.8)
                await save(name, ".omni", 46)
            await js("Omni.hide()")
            await js("Omni.open('')")
            await nap(0.3)
            await pg.keyboard.press("Escape")
            await js("settingsDlg()")
            await nap(0.5)
            await save("settings-general", ".modal")
            await js("document.querySelectorAll('.overlay').forEach(o => o.querySelector('[data-close]').click())")
            await type_in(lon, "kubectl -n shop get pods", "tail -n 6 orders.log")
            await js("setUiMode('full')")
            await pg.mouse.move(900, 600)
            await nap(0.9)
            await save("toolbar")
            await js("setUiMode('minimal')")
            await nap(0.4)
            await js("setTheme('light')")
            await nap(0.8)
            await save("theme-light")
        await part("look", look)

        # ------------------------------------------------------------ everything else that has a window of its own
        shut = "document.querySelectorAll('#modal-root .overlay').forEach(o => o.querySelector('[data-close]')?.click() ?? o.remove()); document.querySelector('#ctxmenu').classList.add('hidden')"

        def sheet(name, pics, cols, gap=18, back=(9, 12, 18)):
            """Several pictures on one sheet, in rows."""
            rows = [pics[i:i + cols] for i in range(0, len(pics), cols)]
            w = max(sum(p.width for p in r) + gap * (len(r) + 1) for r in rows)
            h = sum(max(p.height for p in r) + gap for r in rows) + gap
            im, y = Image.new("RGB", (w, h), back), gap
            for r in rows:
                x = gap
                for p in r:
                    im.paste(p, (x, y))
                    x += p.width + gap
                y += max(p.height for p in r) + gap
            if not only or name in only:
                im.save(OUT / f"{name}.webp", quality=88, method=6)
                done.append(name)

        async def grab(box):
            return Image.open(io.BytesIO(await pg.screenshot(clip=box))).convert("RGB")

        async def help_tabs():
            await js("setTheme('dvsynq'); setUiMode('minimal')")
            await nap(0.8)
            await pg.mouse.move(5, 5)
            for tab, name in (("start", "help-start"), ("cmds", "help-commands"), ("tricks", "help-tips"), ("marks", "help-marks"), ("brain", "help-brain"), ("cli", "help-command-line"), ("fix", "help-troubleshooting"), ("guide", "help-guide")):
                await js(f"helpCenter('{tab}')")
                await nap(1.0)
                await js("document.activeElement.blur()")
                await save(name, ".modal")
                await js(shut)
        await part("help tabs", help_tabs)

        async def menus():
            pics = []
            await pg.set_viewport_size({"width": SIZE["width"], "height": 1000})
            await nap(0.6)
            for m in ("file", "edit", "view", "session", "tools", "help"):
                await js(f"openMenu('{m}')")
                await nap(0.3)
                r = await pg.locator("#ctxmenu").bounding_box()
                pics.append(await grab({"x": r["x"], "y": max(0, r["y"] - 32), "width": r["width"], "height": min(1000 - max(0, r["y"] - 32), r["height"] + 32)}))
                await js(shut)
            sheet("menus", pics, 3)
            await pg.set_viewport_size(SIZE)
            await nap(0.6)
            await js("document.querySelectorAll('#sess-tree .folder.collapsed > .row').forEach(r => r.click())")
            await nap()
            await pg.locator("#sess-tree .item").filter(has_text="lon-web-01").click(button="right")
            await nap()
            r = await pg.locator("#ctxmenu").bounding_box()
            await save_box("session-menu", {"x": 0, "y": 0, "width": 900, "height": SIZE["height"] - 30})
            await js(shut)

        async def save_box(name, box):
            im = await grab(box)
            if not only or name in only:
                im.save(OUT / f"{name}.webp", quality=88, method=6)
                done.append(name)
        await part("menus", menus)

        async def settings_pages():
            for tab, name in (("t", "settings-terminal"), ("h", "settings-highlighting")):
                await js("settingsDlg()")
                await js(f"document.querySelector('.modal .mtabs [data-mt={tab}]').click()")
                await nap(0.5)
                await save(name, ".modal")
                await js(shut)
        await part("settings", settings_pages)

        async def tools():
            await js("networkDlg()")
            await pg.fill("#n-h", "lon-web-01.example.net")
            await pg.fill("#n-p", "2222")
            await pg.click(".modal .btn.primary")
            await nap(1.2)
            await save("network-tools", ".modal")
            await js(shut)
            b64 = lambda o: base64.urlsafe_b64encode(json.dumps(o).encode()).decode().rstrip("=")
            now = int(time.time())
            await js("jwtDlg()")
            await pg.fill("#j-t", b64({"alg": "RS256", "typ": "JWT", "kid": "demo-key"}) + "." + b64({"iss": "https://login.example.net/shop", "sub": "anna", "aud": "orders-api", "azp": "shop-web", "iat": now - 600, "exp": now + 3000, "scope": "openid orders.read",
                          "realm_access": {"roles": ["operator"]}, "groups": ["/shop/london"]}) + ".c2lnbmF0dXJl")
            await pg.click(".modal .btn.primary")
            await nap(0.8)
            await save("jwt-decoder", ".modal")
            await js(shut)
            await js("scriptsDlg()")
            await nap(0.6)
            await pg.fill("#sc-name", "uptime_of_the_web_servers.py")
            await pg.fill("#sc-code", "for name in ('lon-web-01', 'osl-web-01', 'dub-web-01'):\n    tab = next(t for t in dt.tabs() if t['title'] == name)['id']\n    result = dt.run(tab, 'uptime -p')\n    dt.log(name, result['stdout'].strip())\n")
            await pg.locator(".modal .btn.primary").click()
            await nap(6)
            await save("scripts", ".modal")
            await js(shut)
            await js(f"editTunnel({{ name: 'kube-api-london', type: 'L', listen_host: '127.0.0.1', listen_port: 6443, dest_host: '10.0.10.11', dest_port: 6443, session: S.tabs.get('{lon}').info.session_id }})")
            await nap()
            await save("new-tunnel", ".modal")
            await js(shut)
            await js("post('/api/layouts', { action: 'save', name: 'Web servers, all sites' }).then(() => post('/api/layouts', { action: 'save', name: 'London incident' })).then(async () => { S.state.layouts = (await api('/api/state')).layouts; layoutsDlg(); })")
            await nap(1.0)
            await save("layouts", ".modal")
            await js(shut)
            await js(f"tabAction('{lon}', 'log_start')")
            await type_in(lon, "uptime")
            await nap(0.8)
            await js("logsDlg()")
            await nap(0.6)
            await save("session-logs", ".modal")
            await js(shut)
            await js("activate('%s')" % lon)
            await js("curTab().term.clear()")
            await type_in(lon, "clear; for s in checkout payment search; do echo \"rolling out $s\"; sleep 0.8; echo \"$s: 1 of 2 updated\"; [ $s = payment ] && sleep 6.2 || sleep 1.3; echo \"$s: 2 of 2 updated\"; done; echo finished")
            await nap(14)
            await js("setSetting({line_times: 'time'})")
            await nap(0.8)
            await save("line-times", ".tw.active")
            await js("setSetting({line_times: 'gap'})")
            await nap(0.8)
            await save("line-times-gap", ".tw.active")
            await js("setSetting({line_times: 'off'})")
            for name in ("line-times", "line-times-gap"):              # the empty rows below say nothing
                if not only or name in only:
                    im = Image.open(OUT / f"{name}.webp").convert("RGB")
                    im.crop((0, 0, im.width * 2 // 3, im.height // 3)).save(OUT / f"{name}.webp", quality=90, method=6)
            await js(shut)
            await js(f"tabAction('{lon}', 'log_stop')")
            await js("diagnoseDlg()")
            await pg.fill("#dg-q", "The checkout pods restart every few minutes since the upgrade")
            await nap(0.5)
            await save("diagnose", ".modal")
            await js(shut)
            await js("myCommands()")
            await nap(0.8)
            await save("my-commands", ".modal")
        await part("tools", tools)

        async def views2():
            await type_in(lon, "kubectl -n shop get deploy,svc")
            await nap(0.6)
            await js("outputView()")
            await nap()
            await save("output-two-tables", ".modal")
            await js(shut)
            await type_in(osl, "cat app.conf", "ls releases/4.12.0")
            await type_in(lon, "cat app.conf", "tail -n 6 orders.log")
            await js("setView('split-v')")
            await nap(0.8)
            await save("split-view")
            await js("setView('tabs')")
            await js(f"activate('{lon}')")
            await type_in(lon, "kubectl -n shop get pods", "tail -n 6 orders.log")
            pics = []
            for th in ("dvsynq", "windows-light", "windows-dark", "light", "midnight", "solarized-light", "solarized-dark", "dracula", "nord", "high-contrast", "matrix", "system",
                       "graphite", "paper", "arctic", "deep-sea", "pine", "ember", "aurora", "ink", "blueprint", "clear-sight", "linen"):
                await js(f"setTheme('{th}', 'auto')")
                await nap(0.9)
                await js("document.querySelectorAll('.toast').forEach(t => t.remove())")
                im = await grab({"x": 0, "y": 0, "width": 1100, "height": 420})
                pics.append(im.resize((im.width // 2, im.height // 2), Image.LANCZOS))
            sheet("themes", pics, 3)
            await js("(async () => { for (const s of S.state.sessions.sessions.filter(s => s.protocol === 'ssh').slice(0, 2)) await pinSession(s); const top = S.state.sessions.sessions[0].folder.split('/')[0]; S.expanded.add(top); renderSessions(); })()")
            await nap(1)
            await js("document.querySelectorAll('.toast').forEach(t => t.remove())")
            await save("linen")
            await js("""() => { window.__leaveHold = 1; window.__h = holdAsk('Delete session "' + S.state.sessions.sessions[0].name + '"?\\nThe folder and its other sessions stay.'); }""")
            await nap(0.6)
            await js("document.querySelector('.hold-win .hold').classList.add('holding')")
            await nap(0.5)
            await save("hold-to-delete", ".modal")
            await js("document.querySelector('.hold-win .mf .btn').click()")
            await js("""() => { modal('⬆ Upload 12 files', '<p>release-2.4.1.tar.gz and 11 more → /srv/app/releases</p>', [['Cancel', '', () => true], ['Upload', 'primary', () => new Promise(r => window.__u = r)]]); document.querySelector('.modal .btn.primary').click(); }""")
            await nap(0.6)
            await js("workingAt(document.querySelector('.modal .btn.primary'), .6)")
            await nap(0.5)
            await save("motion-progress", ".modal")
            await js("window.__u(true)")
            await nap(0.4)
            await js("sessionIconDlg(S.state.sessions.sessions.find(s => s.protocol === 'ssh'))")
            await nap(0.6)
            await save("icon-picker", ".modal")
            await js(shut)
            await js("Promise.all(S.state.sessions.sessions.filter(s => s.pinned).map(pinSession))")
            await js("setTheme('dvsynq', 'auto').then(() => themeDlg())")
            await nap(0.8)
            await save("theme-gallery", ".modal")
            await js(shut)
            await js("setTheme('dvsynq', 'auto')")
        await part("views and themes", views2)

        # ------------------------------------------------------------ what 1.15.0 brought
        async def safety():
            from dvsynq import __version__, updates
            real = updates.latest

            async def sample(mine, **net):           # an invented answer of GitHub: the next version does not exist yet
                major, minor, _ = updates.number(__version__)
                return updates.read({"tag_name": f"v{major}.{minor + 1}.0", "published_at": "2027-02-01T09:00:00Z", "assets": [],
                                     "body": "An example. Here you read what is new, before you download anything."}, mine)
            updates.latest = sample
            try:
                await js("checkNewer()")
                await pg.wait_for_selector(".overlay pre.lic")
                await nap(0.5)
                await save("newer-version", ".modal", 24)
                await js(shut)
            finally:
                updates.latest = real
            # a second DVSynq whose list of sessions was damaged, as after a power cut
            from dvsynq.config import Store
            box = Path(tempfile.mkdtemp(prefix="dv_damaged_"))
            st2 = Store(box)
            for n in ("lon-web-01", "lon-web-02", "lon-db-01"):
                st2.upsert_session({"name": n, "folder": "London", "host": f"{n}.example.net"})
            (box / "sessions.json").write_bytes(b"\0" * 900)
            _core2, link2, _loop2, stop2 = start_server(_free_port(), str(box))
            p2 = await ctx.new_page()
            try:
                await p2.set_viewport_size({"width": 1100, "height": 560})
                await p2.goto(link2)
                await p2.wait_for_selector(".toast")
                await p2.evaluate("document.querySelectorAll('#sess-tree .folder.collapsed > .row').forEach(r => r.click())")
                await p2.wait_for_timeout(700)
                raw = await p2.screenshot()
                if not only or "restored-copy" in only:
                    Image.open(io.BytesIO(raw)).convert("RGB").save(OUT / "restored-copy.webp", quality=88, method=6)
                    done.append("restored-copy")
            finally:
                await p2.close()
                stop2()
                shutil.rmtree(box, ignore_errors=True)
        await part("newer version and restored copy", safety)
        await b.close()
    stop()
    print(f"SCREENSHOTS: {len(done)} saved, {len(failed)} failed, page errors: {len(errors)}")
    for x in failed + errors[:5]:
        print("  FAILED", x)
    return 1 if failed or errors else 0

if __name__ == "__main__":
    sys.exit(asyncio.run(run(set(sys.argv[1:]))))
