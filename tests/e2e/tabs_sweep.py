"""What the tabs show: the current Kubernetes context, running and failed commands, root, another host. Right, at once, and never more certain than it is.

    sudo bash tests/e2e/setup_sshd.sh && python tests/e2e/tabs_sweep.py --out tabs_out

"kubectl config" needs no cluster. With a real kubectl (GitHub) the real one is used, else a small stand-in with the same output.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for d in (ROOT / "tests", Path(__file__).resolve().parent, ROOT):
    sys.path.insert(0, str(d))

os.environ.setdefault("DVSYNQ_UI", "minimal")
from hold import held  # noqa: E402
from ui_sweep import PW, Sweep, evidence_shots  # noqa: E402
from dvsynq import __version__  # noqa: E402
from dvsynq.__main__ import _free_port, start_server  # noqa: E402

STAND_IN = r'''#!/usr/bin/env python3
import json, os, sys
a = sys.argv[1:]
f = os.environ.get("KUBECONFIG") or os.path.expanduser("~/.kube/config")
open("/tmp/dvkt/calls", "a").write(" ".join(a) + "\n")
c = json.load(open(f))
ctx = {x["name"]: x["context"] for x in c["contexts"]}
cur = c.get("current-context", "")
save = lambda: json.dump(c, open(f, "w"))
opt = next((x.split("=", 1)[1] for x in a if x.startswith("--namespace=")), "")
if a[:2] == ["config", "use-context"]:
    if a[2] not in ctx: sys.exit(f'error: no context exists with the name: "{a[2]}"')
    c["current-context"] = a[2]; save(); print(f'Switched to context "{a[2]}".')
elif a[:2] == ["config", "set-context"]:
    n = cur if "--current" in a else a[2]
    ctx[n]["namespace"] = opt; save(); print(f'Context "{n}" modified.')
elif a[:2] == ["config", "current-context"]: print(cur) if cur else sys.exit("error: current-context is not set")
elif a[:2] == ["config", "unset"]: c["current-context"] = ""; save(); print('Property "current-context" unset.')
elif a[:2] == ["config", "get-contexts"]:
    print("CURRENT   NAME         CLUSTER      AUTHINFO   NAMESPACE")
    for n, x in ctx.items(): print(f"{'*' if n == cur else ' '}         {n:<12} {x['cluster']:<12} {x['user']:<10} {x.get('namespace', '')}")
elif a[:2] == ["config", "view"]:
    if not cur: sys.exit("error: current-context must exist in order to minify")
    print(f"{cur};{ctx[cur].get('namespace', '')}", end="")
else: print("NAME    READY   STATUS    RESTARTS   AGE\nweb-0   1/1     Running   0          2d")
'''


def config():
    names = ("london-k8s", "oslo-k8s", "berlin-k8s")
    return json.dumps({"apiVersion": "v1", "kind": "Config", "current-context": "london-k8s", "users": [{"name": "ops", "user": {"token": "test"}}],
                       "clusters": [{"name": n, "cluster": {"server": "https://127.0.0.1:1"}} for n in names],
                       "contexts": [{"name": n, "context": {"cluster": n, "user": "ops", **({"namespace": "shop"} if n == "london-k8s" else {})}} for n in names]})


async def run(out: Path):
    from playwright.async_api import async_playwright
    W, loop = Sweep(out), asyncio.get_running_loop()
    box = Path("/tmp/dvkt")
    shutil.rmtree(box, ignore_errors=True)
    (box / "bin").mkdir(parents=True)
    box.chmod(0o777)
    real = shutil.which("kubectl") and "Client Version" in subprocess.run(["kubectl", "version", "--client"], capture_output=True, text=True).stdout
    if not real:
        (box / "bin/kubectl").write_text(STAND_IN)
        (box / "bin/kubectl").chmod(0o755)
    for n in ("one", "two"):
        (box / n).write_text(config())
        (box / n).chmod(0o666)
    (box / "calls").write_text("")
    (box / "calls").chmod(0o666)
    print("kubectl:", "real" if real else "stand-in")
    data = tempfile.mkdtemp(prefix="dt_tabs_")
    core, link, _, stop = await loop.run_in_executor(None, start_server, _free_port(), data)
    st, W.core, S = core.store, core, W.chk
    async with async_playwright() as p:
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        b = await (p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch())
        ctx = await held(await b.new_context(viewport={"width": 1600, "height": 900}))
        await ctx.grant_permissions(["clipboard-read", "clipboard-write"])
        W.pg = pg = await ctx.new_page()
        js = pg.evaluate
        errors: list[str] = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.on("dialog", lambda d: asyncio.ensure_future(d.accept()))
        await pg.goto(link)
        await pg.wait_for_timeout(1000)
        tabs = []
        for n in ("LONDON", "OSLO", "DUBLIN"):
            s = st.upsert_session({"name": n, "folder": "Shop", "host": "127.0.0.1", "port": 2222, "username": "opsuser", "auth": "password", "save_password": True}, PW)
            tabs.append(await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(core.tabs.open(dict(s), PW), core.tabs.loop)))
        A, B, C = tabs
        core.broadcast_sessions()

        async def until(fn, t=8):
            for _ in range(int(t / 0.1)):
                v = fn()
                if asyncio.iscoroutine(v):
                    v = await v
                if v:
                    return v
                await asyncio.sleep(0.1)
            return False
        assert await until(lambda: all(t.status == "connected" for t in tabs), 20)
        await pg.wait_for_timeout(1200)

        async def go(t):
            await js(f"activate('{t.id}')")
            await pg.click(".tw.active .xterm")

        async def type_(s, ms=700):
            await pg.keyboard.type(s + "\n")
            await pg.wait_for_timeout(ms)

        async def on(t):
            return (await js(f"(() => {{ const e = document.querySelector('.tab[data-tid=\"{t.id}\"] .tf-kube'); return e ? e.innerText.replace(/\\s+/g, ' ').trim() : ''; }})()"))

        async def unsure(t):
            return await js(f"document.querySelector('.tab[data-tid=\"{t.id}\"] .tf-kube').classList.contains('unsure')")

        async def shows(t, want, r, title):
            ok = await until(lambda: _is(t, want), 5)
            S(r, title, ok, (await on(t), want))

        async def _is(t, want):
            return await on(t) == want

        async def tip(t):
            return await js(f"S.tabs.get('{t.id}').factTip")

        async def pic(n):
            await pg.wait_for_timeout(200)
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}{n}.png"))

        for t, f in ((A, "one"), (B, "one"), (C, "two")):
            await go(t)
            await type_(f"export PATH=/tmp/dvkt/bin:$PATH KUBECONFIG=/tmp/dvkt/{f}; clear")

        async def s_output(r):
            await go(A)
            S(r, "nothing is shown before it is known", await on(A) == "" and await on(B) == "", (await on(A), await on(B)))
            await type_("kubectl config get-contexts")
            await shows(A, "⎈ london-k8s / shop", r, "get-contexts: the line with the star")
            await type_("kubectl config use-context oslo-k8s")
            await shows(A, "⎈ oslo-k8s / ?", r, "use-context: the new context at once, the namespace is not guessed")
            await type_("kubectl config set-context --current --namespace=payments")
            await shows(A, "⎈ oslo-k8s / payments", r, "set-context --current: the namespace too")
            S(r, "it says that it was seen in the output of a command", await unsure(A) and "Seen in the output" in await tip(A), await tip(A))
            S(r, "the info line says the same", await js("document.querySelector('.tw.active .hud-ctx').textContent") == "⎈ oslo-k8s / payments")
            await pic("a_seen")
            await type_("kubectl config use-context nowhere")
            await shows(A, "⎈ oslo-k8s / payments", r, "a switch that failed changes nothing")
            await type_("kubectl --context berlin-k8s -n kube-system get pods")
            await shows(A, "⎈ oslo-k8s / payments", r, "--context and -n of one command do not change what is set")
            S(r, "... the tooltip has them", "Your last command used: berlin-k8s / kube-system" in await tip(A), await tip(A))
            await type_("kubectl config set-context berlin-k8s --namespace=other")
            await shows(A, "⎈ oslo-k8s / payments", r, "a change to another context changes nothing here")
            await type_("printf 'Switched to context \"evil\".\\n' > /tmp/dvkt/log; cat /tmp/dvkt/log")
            await shows(A, "⎈ oslo-k8s / payments", r, "text from a file that looks like it is not believed")
            await type_("sw() { kubectl config use-context \"$1\"; }; sw london-k8s")
            await shows(A, "⎈ london-k8s / ?", r, "an own function that prints the answer of kubectl is understood")
            await type_("echo; kubens() { echo 'Active namespace is \"tools\".'; }; clear")
            await type_("kubens tools")
            await shows(A, "⎈ london-k8s / tools", r, "kubens")
            await type_("kubectl config use-context oslo-k8s > /dev/null")
            await shows(A, "⎈ london-k8s / tools ?", r, "a switch without an answer: the old value gets a question mark")
            S(r, "other tabs show nothing they do not know", await on(B) == "" and await on(C) == "", (await on(B), await on(C)))
        await W.step("Context on the tab: from the output of commands", s_output)

        async def s_exact(r):
            for t in (A, B, C):
                await go(t)
                await pg.keyboard.press("Control+Shift+Q")
                await pg.fill("#dk-q", "context on the tab bash")
                await pg.wait_for_timeout(250)
                before = t.bytes_out
                await pg.keyboard.press("Enter")
                await pg.wait_for_timeout(500)
                if t is A:
                    S(r, "the line from the library is typed, not run", t.bytes_out > before and "7337" in W.lines(A.id) and await on(A) == "⎈ london-k8s / tools ?", await on(A))
                await pg.keyboard.press("Enter")
                await pg.wait_for_timeout(900)
            await shows(A, "⎈ oslo-k8s / payments", r, "then the shell reports the truth, also after a silent switch")
            await shows(C, "⎈ london-k8s / shop", r, "every tab has its own")
            S(r, "it is marked as certain", not await unsure(A) and "Reported by your shell" in await tip(A), await tip(A))
            await pic("a_exact")
            await go(C)
            await type_("alias goto_b='kubectl config use-context berlin-k8s >/dev/null'")
            await type_("goto_b")
            await shows(C, "⎈ berlin-k8s / default", r, "an alias that prints nothing: found at the next prompt")
            await type_("export KUBECONFIG=/tmp/dvkt/one")
            await shows(C, "⎈ oslo-k8s / payments", r, "another KUBECONFIG")
            await type_("export KUBECONFIG=/tmp/dvkt/two; false")
            await shows(C, "⎈ berlin-k8s / default", r, "... and back")
            await go(B)
            await type_("true")
            await shows(B, "⎈ oslo-k8s / payments", r, "a tab with the same file shows the same")
            await type_("kubectl config use-context london-k8s")
            await shows(B, "⎈ london-k8s / shop", r, "a switch in this tab")
            await shows(A, "⎈ oslo-k8s / payments ?", r, "the other tab with the same user and host gets a question mark: it may have changed there too")
            await go(A)
            await type_("")
            await shows(A, "⎈ london-k8s / shop", r, "... and is right again after Enter")
            await pic("b_tabs")
            n = await js("[...document.querySelectorAll('.tab .t-facts')].map(e => { const k = e.getBoundingClientRect(), t = e.closest('.tab').getBoundingClientRect(); return k.top >= t.top && k.bottom <= t.bottom + .5 && k.right <= t.right; })")
            S(r, "the text is inside its tab", all(n) and len(n) == 3, n)
        await W.step("Context on the tab: reported by the shell", s_exact)

        async def s_shells(r):
            await go(A)
            sent = [t.bytes_out for t in tabs]
            (box / "calls").write_text("")
            await pg.wait_for_timeout(4000)
            S(r, "nothing is sent and kubectl is not called while you do nothing", [t.bytes_out for t in tabs] == sent and not (box / "calls").read_text(), (box / "calls").read_text())
            await type_("PROMPT_COMMAND='printf \"\\033]133;D;%s\\007\" \"$?\"'\"${PROMPT_COMMAND:+; $PROMPT_COMMAND}\"")
            await type_("(exit 3)")
            S(r, "exit codes and the context work together", (await js("document.querySelector('.tw.active .hud-cmd').textContent")).startswith("✖ 3") and await on(A) == "⎈ london-k8s / shop", await js("document.querySelector('.tw.active .hud-cmd').textContent"))
            await type_("kubectl config unset current-context")
            await shows(A, "", r, "no context set: nothing is shown")
            await type_("kubectl config use-context berlin-k8s")
            await shows(A, "⎈ berlin-k8s / other", r, "... and it comes back")
            await type_("unset PROMPT_COMMAND; PS1='(⎈|oslo-k8s:shop) \\u@\\h:\\w\\$ '; clear")
            await shows(A, "⎈ oslo-k8s / shop", r, "a prompt that shows the context (kube-ps1)")
            await type_("PS1='(⎈|arn:aws:eks:eu-west-1:1:cluster/shop:web) \\u@\\h:\\w\\$ '; clear")
            await shows(A, "⎈ arn:aws:eks:eu-west-1:1:cluster/shop / web", r, "a context with colons in its name")
            await type_("PS1='\\u@\\h:\\w\\$ '; printf '\\033]7337;<img src=x onerror=alert(1)>;x\\007'; printf '\\033]7337;%0999d;x\\007' 1")
            await shows(A, "⎈ arn:aws:eks:eu-west-1:1:cluster/shop / web", r, "names that cannot be names are ignored")
            S(r, "... and nothing of them is in the page", not await js("!!document.querySelector('#tabbar img')"))
            if shutil.which("zsh"):
                await type_("zsh -f", 900)
                await type_("PS1='opsuser@web-gw-1:%~%# '; clear")
                await pg.keyboard.press("Control+Shift+Q")
                await pg.fill("#dk-q", "context on the tab zsh")
                await pg.wait_for_timeout(250)
                await pg.keyboard.press("Enter")
                await pg.wait_for_timeout(500)
                await pg.keyboard.press("Enter")
                await shows(A, "⎈ berlin-k8s / other", r, "zsh, for another user and host: its own value")
                await type_("exit", 900)
                await shows(A, "⎈ arn:aws:eks:eu-west-1:1:cluster/shop / web", r, "... and back: the value of the first shell")
            await go(C)
            await type_("")
            await js("setSetting({ tab_hide: ['kube'] }).then(paintTabs)")
            S(r, "right-click → Shown on the tabs turns it off", await until(lambda: _is(C, "")))
            await js("setSetting({ tab_hide: [] }).then(paintTabs)")
            await shows(C, "⎈ berlin-k8s / default", r, "... and on")
            await pg.click(f'.tab[data-tid="{C.id}"]', button="right")
            await pg.click("#ctxmenu >> text=Kubernetes context…")
            await pg.wait_for_timeout(250)
            m = await pg.inner_text("#ctxmenu")
            S(r, "right-click: copy, switch and set, all through the library", all(x in m for x in ("berlin-k8s", "Switch the context", "Set the default namespace", "exactly (bash)")), m)
            await pic("a_menu")
            await pg.keyboard.press("Escape")
            await go(C)
            await type_("exit")
            await shows(C, "", r, "a closed connection shows nothing")
        await W.step("Context on the tab: other shells, prompts and odd cases", s_shells)

        async def facts(t):
            return (await js(f"[...document.querySelectorAll('.tab[data-tid=\"{t.id}\"] .tf')].map(e => [e.className.split(' ')[1].slice(3), e.innerText.replace(/\\s+/g, ' ').trim()])"))

        async def has(t, k, text):
            return [k, text] in await facts(t)

        async def lacks(t, k):
            return k not in [x[0] for x in await facts(t)]


        async def s_facts(r):
            await go(B)
            await type_("clear; cd /tmp/dvkt")
            await type_("sleep 6; true", 100)
            await go(A)
            ok = await until(lambda: has(B, "run", "▶ sleep 3 s"), 7)
            S(r, "a running command and its time, also in a tab in the background", ok, await facts(B))
            ok = await until(lambda: has(B, "run", "▶ sleep 5 s"), 4)
            S(r, "... and the time goes on", ok, await facts(B))
            S(r, "it goes when the command has ended", await until(lambda: lacks(B, "run"), 6), await facts(B))
            await go(B)
            await type_("PROMPT_COMMAND='printf \"\\033]133;D;%s\\007\" \"$?\"'")
            await type_("sudo -n false; bash -c 'exit 137' deploy")
            S(r, "a failed command with its exit code", await until(lambda: has(B, "fail", "✖ 137 bash")), await facts(B))
            S(r, "... the tooltip explains it", "killed, often out of memory" in await tip(B), await tip(B))
            await pic("a_failed")
            await type_("echo 'ERROR one'; echo 'ERROR two'")
            S(r, "errors in the output of a command that ended well", await until(lambda: has(B, "errs", "2 errors")) and await lacks(B, "fail"), await facts(B))
            await type_("true")
            S(r, "the next good command clears it", await until(lambda: lacks(B, "errs")), await facts(B))
            await type_("PS1='root@web-gw-1:~/shop (main)# '")
            f = await until(lambda: has(B, "root", "ROOT")) and await facts(B)
            S(r, "root, another host and the Git branch, from the prompt", f and {("root", "ROOT"), ("far", "↪ web-gw-1"), ("git", "⑂ main")} <= {tuple(x) for x in f}, f)
            S(r, "... and not the context of the first user and host", f and "kube" not in dict(f), f)
            await pic("b_root_far")
            await type_("PS1='opsuser@web-gw-1:/srv/shop$ '")
            await js("setSetting({ tab_hide: ['far'] }).then(paintTabs)")
            S(r, "nothing else to say: the folder", await until(lambda: has(B, "dir", "/srv/shop")), await facts(B))
            await js("setSetting({ tab_hide: [] }).then(paintTabs)")
            size = await js("[...document.querySelectorAll('.tab')].map(e => e.getBoundingClientRect().height)")
            S(r, "all tabs have the same height", len(set(size)) == 1 and size[0] >= 46, size)
        await W.step("Live tabs: running, failed, root and another host", s_facts)

        async def s_modes(r):
            await go(A)
            await type_("PS1='\\u@\\h:\\w\\$ '; clear")
            await type_("kubectl config get-contexts")
            await js("LineTimes.toggle()")
            S(r, "DevOps mode: facts on the tab, info line and times beside the lines", await until(lambda: facts(A)) and await until(lambda: js("!!document.querySelector('.tw.active .hud').offsetHeight && !!document.querySelector('.tw.active .lt')")), await facts(A))
            rows = await js("S.tabs.get(S.active).term.rows")
            one = await js("[...document.querySelectorAll('#toolbar [role=switch]')].map(e => e.id)")
            S(r, "there is one switch at the top", one == ["look-toggle"], one)
            lit = "[...document.querySelectorAll('#look-toggle span')].filter(e => getComputedStyle(e).backgroundColor !== 'rgba(0, 0, 0, 0)').map(e => e.innerText).join()"
            S(r, "it marks DevOps", await js(lit) == "DevOps" and await pg.get_attribute("#look-toggle", "aria-checked") == "true", await js(lit))
            await js(f"tabAction('{B.id}', 'production', {{ value: 'on' }})")
            await pg.click("#look-toggle")
            S(r, "one click: thin tabs, no info line", await until(lambda: js("document.querySelector('.tab').getBoundingClientRect().height <= 30 && !document.querySelector('.tw.active .hud').offsetHeight")), await js("document.querySelector('.tab').getBoundingClientRect().height"))
            await pg.wait_for_timeout(1400)
            now = await js("S.tabs.get(S.active).term.rows")
            S(r, "the terminal gets the room", now > rows, (rows, now))
            S(r, "the switch marks Normal", await js(lit) == "Normal" and await pg.get_attribute("#look-toggle", "aria-checked") == "false", await js(lit))
            S(r, "no facts on any tab, no times, no glow", not await facts(A) and not await facts(B) and await js("!document.querySelector('.lt') && !document.documentElement.classList.contains('future')"), (await facts(A), await facts(B)))
            words = await js("document.querySelector(`.tab[data-tid='" + A.id + "']`).innerText.split('\\n').map(s => s.trim()).filter(Boolean)")
            S(r, "a tab has its name and the cross, nothing else", words == [A.title, "✕"], words)
            bar = (await pg.inner_text("#st-tab")).strip()
            S(r, "the status bar says who, where and connected", bar.endswith("connected") and "KB" not in bar and "tab(s)" not in bar, bar)
            S(r, "the mark of a production system stays", await js("!!document.querySelector('.tab .prod-tag')?.offsetWidth"))
            await pic("a_normal")
            await go(B)
            await type_("(exit 2)")
            await type_("PS1='root@web-gw-1:~# '")
            await pg.hover(f'.tab[data-tid="{B.id}"]')
            await pg.wait_for_timeout(1300)
            S(r, "a failure and root put nothing on the tab", not await facts(B), await facts(B))
            t = await js(f"(e => e.title || e._title || '')(document.querySelector('.tab[data-tid=\"{B.id}\"]'))")
            S(r, "the tooltip still tells them", "You are root here" in t and "web-gw-1" in t, t)
            await pg.reload()
            await pg.wait_for_selector(".tw.active .xterm")
            await pg.wait_for_timeout(900)
            S(r, "the mode is kept after a restart of the window", await js("document.documentElement.classList.contains('clean')"))
            await pg.click(".tw.active .xterm")
            out = B.bytes_out
            await pg.keyboard.press("Control+Shift+F12")
            S(r, "Ctrl+Shift+F12 in a terminal brings everything back", await until(lambda: js("document.querySelector('.tab').getBoundingClientRect().height >= 46 && document.querySelector('.tw.active .hud').offsetHeight > 0 && !!document.querySelector('.tw.active .lt')")))
            S(r, "... and sends nothing to the server", B.bytes_out == out, B.bytes_out - out)
            for word in ("devops mode", "normal mode"):
                before = await js("cleanOn()")
                await pg.keyboard.press("Control+Shift+P")
                await pg.keyboard.type(word)
                await pg.wait_for_timeout(400)
                await pg.keyboard.press("Enter")
                S(r, f"the box finds it: {word}", await until(lambda b=before: js(f"cleanOn() === {str(not b).lower()}")))
            await js("setClean(true)")
            await js("LineTimes.toggle()")
            S(r, "who asks for times in Normal mode gets DevOps mode", await until(lambda: js("!cleanOn() && LineTimes.on()")))
            await js("LineTimes.toggle()")
            await pg.wait_for_timeout(300)
        await W.step("DevOps mode and Normal mode", s_modes)

        async def s_themes(r):
            await go(A)
            await type_("kubectl config get-contexts")
            await js("[...S.tabs.values()].forEach(t => { t.done = { cmd: 'helm upgrade web', ms: 100, code: 1, errs: 0 }; t.kube ||= { ctx: 'oslo-k8s', ns: 'shop' }; paintTab(t); })")
            low = []
            for plain in (False, True):
                await js(f"setClean({str(plain).lower()})")
                for th in await js("Object.keys(APP_THEMES)"):
                    await js(f"setTheme('{th}', 'auto')")
                    await pg.wait_for_timeout(120)
                    low += await js("""((th) => { const lum = c => { const v = c.map(x => { x /= 255; return x <= .03928 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4; }); return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]; };
                        const cv = document.createElement('canvas').getContext('2d', { willReadFrequently: true }), rgb = s => { cv.clearRect(0, 0, 1, 1); cv.fillStyle = s; cv.fillRect(0, 0, 1, 1); return [...cv.getImageData(0, 0, 1, 1).data]; };
                        return [...document.querySelectorAll('.tab .t-title, .tab .tf, .tab .tf b, .hud > *, .st-sw, #st-tab, .tab .prod-tag, #look-toggle span, #safe-toggle')].filter(t => t.checkVisibility() && t.innerText).map(t => { let e = t, bg; while (e && (bg = rgb(getComputedStyle(e).backgroundColor))[3] < 250) e = e.parentElement; const f = rgb(getComputedStyle(t).color); const a = lum(f), b = lum(bg);
                          return [th, t.className || t.tagName, +((Math.max(a, b) + .05) / (Math.min(a, b) + .05)).toFixed(2)]; }).filter(x => x[2] < 4.5); })""" + f"('{th}')")
            S(r, "the text can be read in every theme, in both modes", not low, low[:6])
            await js("setClean(false); setTheme('dvsynq', 'auto')")
        await W.step("Live tabs: readable in every theme", s_themes)
        await b.close()
    stop()
    res = {"title": f"DVSynq {__version__}: live tabs, DevOps mode and Normal mode", "steps": W.steps, "page_errors": errors,
           "counts": {k: sum(1 for s in W.steps if s["status"] == k) for k in ("PASS", "FAIL", "SKIP")},
           "started": time.strftime("%Y-%m-%d %H:%M:%S"), "platform": sys.platform}
    await evidence_shots(W.steps, W.shots, res["title"])
    (out / "ui_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"\nTABS: {res['counts']}  page errors: {len(errors)} {errors[:3]}")
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="tabs_out")
    res = asyncio.run(run(Path(ap.parse_args().out)))
    sys.exit(1 if res["counts"]["FAIL"] or res["page_errors"] else 0)
