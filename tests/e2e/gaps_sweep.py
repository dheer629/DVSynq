"""What the other suites never reached, found by tests/kit.py (which records every address, function and line that runs), and every
address of the program with everything that is wrong to send.

    sudo bash tests/e2e/setup_sshd.sh && python tests/e2e/gaps_sweep.py --out ga_out
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
os.environ.setdefault("DVSYNQ_UI", "minimal")
import re
import shutil
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(Path(__file__).resolve().parent), str(ROOT)]

from hold import held  # noqa: E402
from journeys_sweep import PORT, Program  # noqa: E402
from ui_sweep import PW, Sweep, evidence_shots  # noqa: E402
from dvsynq import __version__  # noqa: E402

LONG = "x" * 200_000
WRONG = [None, {}, [], "", "text", 7, {"action": "nothing like this"}, {"id": None, "name": None, "path": None, "text": None}, {"path": "\0", "name": "\0", "id": "\0"},
         {"path": "../../../../etc/passwd", "name": "../../x", "title": "../../x", "doc": "../../etc/passwd"}, {"items": "text", "tabs": "text", "snippets": "text", "sessions": "text", "sections": "text"},
         {"items": [None, 1, "a"], "tabs": [None, 1], "commands": [None, 5], "sources": [None, 5]}, {"port": "abc", "host": ["a"], "timeout": "soon", "lines": -1}, {"content": LONG, "text": LONG, "command": LONG, "name": LONG},
         {"mop": "text", "steps": 5, "formats": "exe"}, {"session": "text", "tab": 5, "connection": {}}, {"settings": 5, "ai": "text", "theme": 9}]


async def run(out: Path):
    from playwright.async_api import async_playwright
    W = Sweep(out)
    S = W.chk
    box = Path(tempfile.mkdtemp(prefix="dvs_gaps_"))
    errors: list[str] = []
    chrome = os.environ.get("E2E_CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
    prog = Program(box / "data").start(HOME=str(box), BROWSER="true")               # for the windows; the nonsense goes to another one, in a cage
    token = re.search(r"[?&]t=([^&]+)", prog.url)[1]
    base = f"http://127.0.0.1:{prog.port}"

    def ask(*a, **h):
        return send(base, token, *a, **h)

    def send(base, token, method, path, body=None, raw=None, kind="application/json", secs=20, **headers):
        """(status, text, seconds). 0 = no answer."""
        data = raw if raw is not None else (None if method == "GET" else json.dumps(body).encode())
        q = urllib.request.Request(base + path, data=data, method=method, headers={"X-DT-Token": token, "Content-Type": kind, **headers})
        t0 = time.time()
        try:
            with urllib.request.urlopen(q, timeout=secs) as a:
                return a.status, a.read(400_000).decode("utf-8", "replace"), time.time() - t0
        except urllib.error.HTTPError as e:
            return e.code, e.read(400_000).decode("utf-8", "replace"), time.time() - t0
        except Exception as e:      # noqa: BLE001
            return 0, f"{type(e).__name__}: {e}", time.time() - t0
    off = asyncio.to_thread

    async with async_playwright() as p:
        b = await (p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch())
        ctx = await held(await b.new_context(viewport={"width": 1500, "height": 920}, accept_downloads=True))
        await ctx.grant_permissions(["clipboard-read", "clipboard-write"])
        pg = await ctx.new_page()
        W.pg, js = pg, pg.evaluate
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.on("dialog", lambda d: asyncio.ensure_future(d.accept()))
        await pg.goto(prog.url)
        await pg.wait_for_function("typeof S === 'object' && S.state && S.state.sessions")
        await pg.wait_for_timeout(600)

        async def terminal(name="gap"):
            sid = await js("async s => (await api('/api/sessions', {body: s})).id", {"name": name, "protocol": "ssh", "host": "127.0.0.1", "port": PORT, "username": "opsuser", "auth": "password", "save_password": True, "password": PW})
            n = await js("S.order.length")
            await js("id => { openSession(id) }", sid)
            await pg.wait_for_function("n => S.order.length > n && S.tabs.get(S.order.at(-1)).info.status === 'connected'", arg=n, timeout=20000)
            await pg.wait_for_timeout(600)
            return await js("S.order.at(-1)")

        async def typed(text, want):
            await js("S.tabs.get(S.active).term.focus()")
            await pg.keyboard.insert_text(text)
            await pg.keyboard.press("Enter")
            try:
                await pg.wait_for_function("w => { const b = S.tabs.get(S.active).term.buffer.active; for (let y = 0; y < b.length; y++) if (b.getLine(y).translateToString(true).startsWith(w)) return true; return false }", arg=want, timeout=8000)
                return True
            except Exception:       # noqa: BLE001
                return False
        clip = lambda: js("navigator.clipboard.readText()")                     # noqa: E731
        shut = lambda: js("document.querySelectorAll('.overlay [data-close]').forEach(x => x.click())")         # noqa: E731
        pick = lambda text: js("t => { const x = [...document.querySelectorAll('#ctxmenu > div')].find(d => d.innerText.replace(/\\s+/g, ' ').includes(t)); if (!x) return false; x.click(); return true }", text)    # noqa: E731
        fake = "{clientX: 300, clientY: 200, stopPropagation() {}, preventDefault() {}}"

        async def s_wrong(r):
            """Each address, each kind of nonsense. Right is: a short answer in words. Wrong is: no answer, a crash, Python's own error names."""
            if os.name == "nt" or os.geteuid():
                r["skip"] = True
                return S(r, "needs root on Linux: the program must not be able to write anywhere else", True)
            caged = Program(box / "cage" / "data")
            caged.data.parent.mkdir()
            guard_ = {f: Path(f).read_bytes() for f in ("/etc/passwd", "/etc/hosts")}
            caged.start(cage=box / "cage", HOME=str(box / "cage"), BROWSER="true")
            key = re.search(r"[?&]t=([^&]+)", caged.url)[1]

            def ask(*a, **h):
                return send(f"http://127.0.0.1:{caged.port}", key, *a, **h)
            routes = re.findall(r'add_(get|post|delete)\("([^"]+)"', (ROOT / "dvsynq" / "server.py").read_text("utf-8"))
            skip = {"/ws", "/api/window/fullscreen", "/api/pick"}
            n, dead, slow, raw, broke, wrote = 0, [], [], {}, [], []
            for m, path in routes:
                if path in skip:
                    continue
                real = re.sub(r"\{provider[^}]*\}", "openai", path)
                for value in ("nothing", "..%2f..%2fetc%2fpasswd"):
                    addr = re.sub(r"\{[^}]+\}", value, real)
                    bodies = [None] if m != "post" else WRONG
                    for bd in bodies:
                        code, text, secs = await off(ask, m.upper(), addr, bd)
                        n += 1
                        if "ead-only file system" in text:
                            wrote.append((addr, text[:120]))
                        if code == 0:
                            dead.append((m, addr, str(bd)[:50], text[:80]))
                        if secs > 2:
                            print("SLOW", m, addr, str(bd)[:60], round(secs, 1), flush=True)
                        if secs > 12:
                            slow.append((m, addr, round(secs)))
                        if code >= 500:
                            broke.append((m, addr, code, text[:80]))
                        if (k := re.search(r"\b(TypeError|AttributeError|KeyError|IndexError|NameError|UnboundLocalError|AssertionError|RecursionError|Traceback)\b", text)) and code >= 400:
                            raw.setdefault(f"{path}: {k[1]}", (str(bd)[:70], text[:140]))
                        if "root:x:0" in text:
                            broke.append((m, addr, "gives /etc/passwd"))
                    if m == "post":
                        for kind, rb in (("application/json", b"{broken"), ("application/json", b"\xff\xfe\x00"), ("text/plain", b"a=b"), ("multipart/form-data; boundary=x", b"--x--"), ("multipart/form-data; boundary=x", b"no parts")):
                            code, text, secs = await off(ask, "POST", addr, None, rb, kind)
                            n += 1
                            if code == 0 or code >= 500:
                                broke.append((m, addr, kind, code, text[:80]))
                            if (k := re.search(r"\b(TypeError|AttributeError|KeyError|IndexError|AssertionError|Traceback)\b", text)) and code >= 400:
                                raw.setdefault(f"{path}: {k[1]}", (kind, text[:140]))
                    if "{" not in path:
                        break
            S(r, f"{len(routes) - len(skip)} addresses, {n} wrong requests: each one is answered", not dead, dead[:5])
            S(r, "none takes longer than 12 s", not slow, slow[:5])
            S(r, "none breaks the program or gives a file away", not broke, broke[:6])
            S(r, "none makes it write outside of its folders", not wrote and all(Path(f).read_bytes() == x for f, x in guard_.items()), sorted(set(wrote))[:6])
            S(r, "the answers are words for people, not names of Python errors", not raw, json.dumps(raw)[:3000])
            print("RAW", json.dumps(raw, indent=1))
            S(r, "what was sent does not stop the next start", bool(caged.end() or caged.start(HOME=str(box / "cage"), BROWSER="true").url))
            key = re.search(r"[?&]t=([^&]+)", caged.url)[1]
            S(r, "afterwards the program still works", caged.proc.poll() is None and (await off(ask, "GET", "/api/state"))[0] == 200)
            n = 0
            for m, path in routes:
                if path.startswith("/api/"):
                    code, _, _ = await off(ask, m.upper(), re.sub(r"\{[^}]+\}", "x", path), {}, None, "application/json", 20, **{"X-DT-Token": "wrong"})
                    n += code != 403
            caged.end()
            S(r, "without the token every address of the program is closed", n == 0, n)
        await W.step("Every address, every kind of nonsense", s_wrong)

        async def s_doors(r):
            t = await terminal()
            await typed("echo SCROLL_$((6*7))", "SCROLL_42")
            code, text, _ = await off(ask, "GET", f"/api/tabs/{t}/scrollback")
            S(r, "the whole text of a terminal as a file", code == 200 and "SCROLL_42" in text, text[-80:])
            code, text, _ = await off(ask, "GET", "/api/config/export")
            S(r, "the configuration, without a password", code == 200 and "gap" in text and PW not in text, text[:100])
            code, text, _ = await off(ask, "GET", "/api/agent/state")
            S(r, "the state of the chat", code == 200 and text.startswith("{"), text[:80])
            a = json.loads((await off(ask, "POST", "/api/attachments", None, b'--b\r\nContent-Disposition: form-data; name="file"; filename="a.txt"\r\nContent-Type: text/plain\r\n\r\nhello\r\n--b--\r\n', "multipart/form-data; boundary=b"))[1])
            aid = (a.get("files") or a.get("items") or [a])[0].get("id") if isinstance(a, dict) else a[0]["id"]
            code, text, _ = await off(ask, "DELETE", f"/api/attachments/{aid}")
            S(r, "an attachment is deleted", code == 200 and aid not in (await off(ask, "GET", "/api/attachments"))[1], (aid, text))
            for path in ("/auth/callback?code=stolen&state=guess", "/oauth/openai/callback?code=stolen&state=guess", "/oauth/openrouter/callback?code=stolen", "/oauth/openrouter/callback/guess?code=stolen"):
                code, text, _ = await off(ask, "GET", path, None, None, "text/html", 20, **{"X-DT-Token": ""})
                S(r, f"{path.split('?')[0]}: a sign-in that nobody started is refused, in words", code == 400 and "stolen" not in text and len(text) > 20, (code, text[:120]))
            code, text, _ = await off(ask, "POST", "/api/ai/oauth/openrouter/start", {"open": False})
            S(r, "the sign-in of OpenRouter: an address with a challenge, no secret in it", code == 200 and "code_challenge=" in text and "verifier" not in text, text[:160])
            code, text, _ = await off(ask, "POST", "/api/pick", {"kind": "open"})
            S(r, "the Windows file window on another system: said in words", code < 500 and "error" in text, (code, text[:100]))
        await W.step("Addresses that only scripts and browsers use", s_doors)

        async def s_docks(r):
            for side in ("left", "right", "bottom"):
                vis = f"!L.docks.{side}.hidden"
                was = await js(vis)
                await js(f"viewMenu({fake})")
                S(r, f"view menu: {side} dock", await pick(f"{side.capitalize()} dock") and await js(vis) is not was)
                await js(f"viewMenu({fake})")
                await pick(f"{side.capitalize()} dock")
                S(r, "... and back", await js(vis) is was)
            for name, mode in (("Toolbar (all buttons)", False), ("Slim view", True)):
                await js(f"viewMenu({fake})")
                S(r, f"view menu: {name}", await pick(name) and await js("L.minimal") is mode)
            await js("showPanel('sessions'); showPanel('kube')")
            await js("L.docks.left.size = 420; renderLayout && renderLayout()")
            await js("document.querySelectorAll('.dsplit, .gsplit').forEach(x => x.dispatchEvent(new MouseEvent('dblclick', {bubbles: true})))")
            await pg.wait_for_timeout(300)
            S(r, "a double click on a divider: the default size again", await js("L.docks.left.size") != 420, await js("L.docks.left.size"))
            await js(f"menu({fake}, tabFactMenu(), false)")
            first = await js("Object.keys(TAB_FACTS)[0]")
            await js("document.querySelector('#ctxmenu > div').click()")
            await pg.wait_for_timeout(300)
            S(r, "a fact is taken off the tabs", first in await js("S.settings.tab_hide || []"))
            await js(f"menu({fake}, tabFactMenu(), false)")
            await pick("Show everything")
            await pg.wait_for_timeout(300)
            S(r, "Show everything", not await js("(S.settings.tab_hide || []).length"))
        await W.step("Docks, dividers and the facts on the tabs", s_docks)

        async def s_library(r):
            await js("deck()")
            await pg.fill("#dk-q", "disk")
            await pg.wait_for_timeout(200)
            await pg.click("#dk-list .dk-i >> nth=0")
            await pg.click('.mf button:text-is("Copy")')
            await pg.wait_for_timeout(200)
            c = await clip()
            S(r, "a command of the library is copied", len(c) > 2, c)
            if await js("!document.querySelector('.overlay')"):
                await js("deck()")
                await pg.fill("#dk-q", "disk")
                await pg.wait_for_timeout(200)
            await pg.dblclick("#dk-list .dk-i >> nth=0")
            await pg.wait_for_timeout(500)
            line = await js("(() => { const t = S.tabs.get(S.active).term, b = t.buffer.active; return b.getLine(b.baseY + b.cursorY).translateToString(true) })()")
            S(r, "a double click types it at the prompt, without Enter", c.split("\n")[0][:12] in line, (line, c))
            await js("S.tabs.get(S.active).term.focus()")
            await pg.keyboard.press("Control+u")
            await shut()
            await typed("clear; printf 'NAME   CPU\\nweb-1  90m\\nweb-2  5m\\n'; echo", "web-2")
            await pg.keyboard.press("Control+Shift+Digit9")
            await pg.wait_for_selector("#tv-q")
            for button, want in (("Copy as Markdown", "| web-1 | 90m |"), ("Copy as JSON", '"web-1"')):
                await pg.click(f'.mf button:has-text("{button}")')
                await pg.wait_for_timeout(200)
                S(r, f"table: {button}", want in await clip(), (await clip())[:120])
            async with pg.expect_download() as dl:
                await pg.click('.mf button:has-text("Save as CSV")')
            csv_ = Path(await (await dl.value).path()).read_bytes()
            S(r, "table: Save as CSV, readable by Excel", csv_.startswith(b"\xef\xbb\xbf") and b"web-1,90m\r\n" in csv_, csv_[:80])
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_table.png"))
            await shut()
        await W.step("Command library and the table of an output", s_library)

        async def s_drop(r):
            drop = """([sel, files]) => { const d = new DataTransfer(); for (const [n, t] of files) d.items.add(new File([t], n)); const x = document.querySelector(sel);
                for (const k of ['dragenter', 'dragover', 'dragleave', 'dragover', 'drop']) x.dispatchEvent(new DragEvent(k, {bubbles: true, cancelable: true, dataTransfer: d})) }"""
            await js("yamlCheck()")
            await js(drop, [".overlay .modal", [["a.yaml", "apiVersion: v1\nkind: Service\nmetadata:\n  name: web\n  name: web2\nspec: {}\n"]]])
            await pg.wait_for_timeout(1200)
            S(r, "a manifest dropped on the window is checked", bool(re.search(r"twice|double|duplicate", await pg.inner_text("#yc-out"), re.I)), (await pg.inner_text("#yc-out"))[:200])
            old, new = ("apiVersion: apps/v1\nkind: Deployment\nmetadata: {name: web}\nspec:\n  selector: {matchLabels: {app: %s}}\n  template:\n    metadata: {labels: {app: %s}}\n    spec: {containers: [{name: c, image: nginx}]}\n" % (x, x) for x in ("web", "shop"))
            (box / "old.yaml").write_text(old)
            (box / "new.yaml").write_text(new)
            await shut()
            await js("yamlCheck()")
            await pg.set_input_files("#yc-old", str(box / "old.yaml"))
            await pg.set_input_files("#yc-file", str(box / "new.yaml"))
            await pg.wait_for_timeout(1200)
            S(r, "with the version before: the change that Kubernetes refuses", "selector" in (await pg.inner_text("#yc-out")).lower(), (await pg.inner_text("#yc-out"))[:300])
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_yaml.png"))
            await shut()
            await js("mopCheck()")
            await pg.wait_for_timeout(300)
            await js(drop, [".overlay .modal", [["steps.txt", "1. Stop the service\nsystemctl stop shop\n2. Delete\nrm -rf /var/lib/shop\n"]]])
            await pg.wait_for_timeout(1500)
            S(r, "a procedure dropped on the validator is checked", "rollback" in (await pg.inner_text(".overlay .modal")).lower())
            await shut()
        await W.step("Files dropped on the windows that check them", s_drop)

        async def s_keys(r):
            await js("textWorkbench('b\\na\\n')")
            await pg.click("#tw-in")
            async with pg.expect_download() as dl:
                await pg.keyboard.press("Control+s")
            S(r, "Ctrl+S in the Text workbench saves the text", b"a" in Path(await (await dl.value).path()).read_bytes())
            await shut()
            n = await js("S.order.length")
            await js("regexDlg()")
            if await pg.query_selector("#rx-p"):
                await pg.fill("#rx-p", "web-[0-9]")
                await pg.click('.mf button:has-text("Copy grep")')
                await pg.wait_for_timeout(200)
                S(r, "regex tester: the grep command", "grep -" in await clip() and "web-[0-9]" in await clip(), await clip())
                if await pg.query_selector("#rx-p"):
                    await pg.click('.mf button:has-text("Find all in tabs")')
                await pg.wait_for_timeout(500)
                S(r, "regex tester: the hits in all tabs", await js("document.body.innerText.includes('web-1')") and await js("S.order.length") == n)
            await shut()
            await js("showPanel('sftp')")
            (box / "Documents").mkdir(exist_ok=True)
            (box / "Documents" / "one.txt").write_text("1")
            await js("p => renderLocal(p)", str(box / "Documents"))
            await pg.wait_for_selector("#lc-list >> text=one.txt")
            (box / "Documents" / "two.txt").write_text("2")
            await pg.click("#lc-refresh")
            await pg.wait_for_selector("#lc-list >> text=two.txt", timeout=5000)
            await pg.click("#lc-up")
            await pg.wait_for_selector("#lc-list >> text=Documents", timeout=5000)
            await pg.fill("#lc-path", str(box / "Documents"))
            await pg.press("#lc-path", "Enter")
            await pg.wait_for_selector("#lc-list >> text=two.txt", timeout=5000)
            S(r, "this PC in Transfer: refresh, up, a typed path", True)
            await pg.fill("#lc-path", str(box / "nowhere"))
            await pg.press("#lc-path", "Enter")
            await pg.wait_for_timeout(600)
            said = await pg.inner_text("#lc-list")
            S(r, "a path that is not there: said in the list", "nowhere" in said and "Error" not in said, said[:200])
            places = await js("[...document.querySelector('#lc-places').options].map(o => o.value).filter(Boolean)")
            await pg.select_option("#lc-places", places[0])
            await pg.wait_for_timeout(500)
            S(r, "a place from the list", await js("S.local.path") == places[0], (places, await js("S.local.path")))
        await W.step("Ctrl+S in windows, regex tester, this PC in Transfer", s_keys)

        await b.close()
    prog.end()
    res = {"title": f"DVSynq {__version__}: what no other suite reached", "steps": W.steps, "page_errors": errors,
           "counts": {k: sum(1 for s in W.steps if s["status"] == k) for k in ("PASS", "FAIL", "SKIP")},
           "started": time.strftime("%Y-%m-%d %H:%M:%S"), "platform": sys.platform}
    await evidence_shots(W.steps, W.shots, res["title"])
    (out / "ui_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    shutil.rmtree(box, ignore_errors=True)
    print(f"\nGAPS: {res['counts']}  page errors: {len(errors)} {errors[:3]}")
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="ga_out")
    res = asyncio.run(run(Path(ap.parse_args().out)))
    sys.exit(1 if res["counts"]["FAIL"] or res["page_errors"] else 0)
