"""Uses the real DVSynq window on Windows: the installed or built DVSynq.exe, its WebView2 page, real shells, the Windows clipboard, file dialogs, registry and folders.
    python tests/windows/gui_e2e.py --exe dist\\DVSynq\\DVSynq.exe --out gui_check\\window
Needs: playwright (only its client; the browser is the WebView2 of DVSynq) and pywinauto. Everything it creates is in a new data folder and new temp folders."""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import winreg
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from playwright.sync_api import sync_playwright  # noqa: E402

from dvsynq.testing import TestSSHServer  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--exe", default=r"dist\DVSynq\DVSynq.exe")
ap.add_argument("--out", default=r"gui_check\window")
A = ap.parse_args()
EXE, OUT = str(Path(A.exe).resolve()), Path(A.out).resolve()
OUT.mkdir(parents=True, exist_ok=True)
DATA = Path(tempfile.mkdtemp(prefix="dvs data "))              # with a space, as many Windows user folders have
WORK = Path(tempfile.mkdtemp(prefix="dvs work "))
results: list[dict] = []
CDP = 9333


def ps(cmd: str, timeout=60) -> str:
    """PowerShell, with UTF-8 both ways."""
    full = "[Console]::OutputEncoding=[Text.Encoding]::UTF8;$ProgressPreference='SilentlyContinue';" + cmd
    p = subprocess.run(["powershell.exe", "-NoProfile", "-STA", "-EncodedCommand", base64.b64encode(full.encode("utf-16-le")).decode()], capture_output=True, timeout=timeout)
    return p.stdout.decode("utf-8", "replace").strip()


class App:
    def start(self):
        env = dict(os.environ, DVSYNQ_HOME=str(DATA))
        for f in DATA.glob("runtime.json"):
            f.unlink()
        self.proc = subprocess.Popen([EXE, "--gui", "--data-dir", str(DATA)], env=env, cwd=str(Path(EXE).parent))
        why = "no runtime.json"
        for _ in range(80):
            time.sleep(0.5)
            if (DATA / "runtime.json").exists():
                try:
                    self.rt = json.loads((DATA / "runtime.json").read_text(encoding="utf-8"))
                    self.browser = pw.chromium.connect_over_cdp(f"http://127.0.0.1:{CDP}")
                    self.page = next(p for c in self.browser.contexts for p in c.pages if "127.0.0.1" in p.url)
                    self.page.wait_for_selector("#sess-tree", timeout=20000)
                    break
                except Exception as e:                         # noqa: BLE001 - the window is still loading
                    why = repr(e)[:600]
                    continue
        else:
            raise RuntimeError(f"the window did not load: {why}")
        self.errors = []
        # The questions are answered in the page. Answering them from outside is a race with the window itself, which took the test tool down with it.
        self.page.evaluate("""() => { window.__asked = []; window.__answer = null;
            const q = m => { window.__asked.push(String(m)); return window.__answer; };
            window.confirm = m => q(m) !== null; window.prompt = m => q(m); window.alert = m => { q(m); }; }""")
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.page.on("console", lambda m: self.errors.append(m.text) if m.type == "error" and "Content Security" in m.text else None)
        self.page.wait_for_timeout(1500)

    @property
    def asked(self) -> list:
        return self.page.evaluate("window.__asked")

    @asked.setter
    def asked(self, v):
        self.page.evaluate("v => { window.__asked = v; }", v)

    @property
    def answer(self):
        """What the next questions get: None = Cancel, a text = OK."""
        return self.page.evaluate("window.__answer")

    @answer.setter
    def answer(self, v):
        self.page.evaluate("v => { window.__answer = v; }", v)

    def js(self, code, arg=None):
        return self.page.evaluate(code, arg)

    def until(self, fn, t=20.0):
        end = time.time() + t
        while time.time() < end:
            v = fn()
            if v:
                return v
            self.page.wait_for_timeout(100)
        return False

    def text(self) -> str:
        return self.js("(() => { const t = S.tabs.get(S.active), b = t.term.buffer.active; let o = ''; for (let i = 0; i < b.length; i++) { const l = b.getLine(i); o += (l.isWrapped ? '' : '\\n') + l.translateToString(true); } return o; })()")

    def type(self, s, enter=True):
        self.page.click(".tw.active .xterm")
        self.page.keyboard.type(s)
        if enter:
            self.page.keyboard.press("Enter")

    def open(self, sess, wait=r"[>$#]\s*$"):
        n = self.js("S.order.length")
        self.js("s => { openSession(s); }", sess)
        assert self.until(lambda: self.js("S.order.length") > n, 30), "no new tab"
        ok = self.until(lambda: self.js("S.tabs.get(S.active)?.info.status") == "connected" and re.search(wait, self.text().rstrip("\n "), re.M), 40)
        self.page.wait_for_timeout(700)
        return ok

    def close_tab(self):
        self.answer = ""
        n = self.js("S.order.length")
        self.js("closeTab(S.active)")
        self.until(lambda: self.js("S.order.length") < n, 8)
        self.answer = None

    def hwnd(self):
        from pywinauto import Desktop
        # by its process: the release page in a browser is called "DVSynq AI" too
        return next(w for w in Desktop(backend="win32").windows(process=self.rt["pid"]) if "DVSynq AI" in w.window_text() and w.is_visible())


def policy(on: bool):
    """Lets this test into the WebView2 of DVSynq.exe. Needs an administrator (a test machine), the program itself has no such door."""
    key = r"SOFTWARE\Policies\Microsoft\Edge\WebView2\AdditionalBrowserArguments"
    with winreg.CreateKey(winreg.HKEY_LOCAL_MACHINE, key) as k:
        if on:
            winreg.SetValueEx(k, "DVSynq.exe", 0, winreg.REG_SZ, f"--remote-debugging-port={CDP}")
        else:
            winreg.DeleteValue(k, "DVSynq.exe")


app = App()


def step(title):
    def deco(fn):
        t0, checks = time.time(), []

        def ok(name, cond, note=""):
            checks.append({"name": name, "ok": bool(cond), "note": "" if cond else str(note)[-600:]})
            print(("   + " if cond else "   X ") + name + ("" if cond else f": {str(note)[-600:]}"), flush=True)
        print(f"[{len(results) + 1}] {title}", flush=True)
        try:
            fn(ok)
        except Exception as e:                                 # noqa: BLE001
            ok("the step ran to its end", False, traceback.format_exc()[-600:] or repr(e))
        shot = f"{len(results) + 1:02d}_{re.sub(r'[^A-Za-z0-9]+', '_', title)}.png"
        try:
            app.page.screenshot(path=str(OUT / shot), timeout=15000)
        except Exception:                                      # noqa: BLE001 - the window is closed in the last steps
            shot = ""
        if shot:
            try:
                app.js("document.querySelectorAll('#modal-root .overlay').forEach(o => o.remove()); document.querySelector('#ctxmenu').classList.add('hidden')")
            except Exception:                                  # noqa: BLE001
                pass
        if shot and not all(c["ok"] for c in checks):          # the log is the only thing that is always at hand
            from io import BytesIO

            from PIL import Image
            b = BytesIO()
            im = Image.open(OUT / shot).convert("RGB")
            im.thumbnail((900, 900))
            im.save(b, "JPEG", quality=45)
            print(f"PICTURE {len(results) + 1} {base64.b64encode(b.getvalue()).decode()}", flush=True)
        results.append({"title": title, "checks": checks, "seconds": round(time.time() - t0, 1), "picture": shot})
        return fn
    return deco


BASH = r"C:\Program Files\Git\bin\bash.exe"
SPECIAL = "Grüße 東京 ✓ €"
pw = sync_playwright().start()
policy(True)
srv = TestSSHServer(user="ops", pw="s3cret Ä€")
app.start()


@step("The window shows the program")
def _(ok):
    ok("the version is in the window", f"v{app.js('S.state.version')}" in app.page.inner_text("body"), app.js("S.state.version"))
    ok("DVSynq knows that this is Windows", app.js("S.state.is_windows") is True)
    ok("no error in the page", not app.errors, app.errors)


def shell(name, sess, hello, want, unicode_cmd, size_cmd, exit4):
    @step(name)
    def _(ok):
        ok("it starts", app.open(sess), app.text())
        app.type(hello)
        ok("a command answers", app.until(lambda: re.search(want, app.text(), re.M), 20), app.text())
        app.type(unicode_cmd)
        ok("umlauts, Japanese and symbols come back unchanged", app.until(lambda: app.text().count(SPECIAL) >= 2, 10), app.text())
        app.page.wait_for_timeout(500)
        size = app.js("[S.tabs.get(S.active).term.cols, S.tabs.get(S.active).term.rows]")
        app.type(size_cmd)
        ok("the shell knows the size of the window (a real terminal, not a pipe)", app.until(lambda: re.search(rf"SIZE\D+{size[0]}\b", app.text()), 15), (size, app.text()))
        app.type("ping -n 30 127.0.0.1")
        app.page.wait_for_timeout(2500)
        n = len(app.asked)
        app.page.keyboard.press("Control+c")
        app.page.wait_for_timeout(1200)
        app.type("echo after-ctrl-c")
        ok("Ctrl+C stops a program", app.until(lambda: app.text().count("after-ctrl-c") >= 2, 8), (app.asked[n:], app.text()))
        r = app.js("async () => await post('/api/multirun', {tabs: [S.active], connections: {[S.active]: S.tabs.get(S.active).info.connection_id}, confirmed: true, command: 'echo from-multi', timeout: 15})")
        row = (r.get("results") or [r])[0] if isinstance(r, dict) else r
        r2 = app.js("async c => await post('/api/multirun', {tabs: [S.active], connections: {[S.active]: S.tabs.get(S.active).info.connection_id}, confirmed: true, command: c, timeout: 15})", exit4)
        ok("and a failing one with its own code", re.search(r'"(exit_code|code)": 4\b', json.dumps(r2)), json.dumps(r2))
        ok("a command of multi-tab ends with its exit code and output", "from-multi" in json.dumps(row) and re.search(r'"(exit_code|code)": 0', json.dumps(row)), json.dumps(r))
    return _


shell("PowerShell", {"protocol": "local", "name": "PowerShell", "shell": "powershell.exe"}, "Write-Output ('a'+'b'+$PSVersionTable.PSVersion.Major)", r"^ab5", f"Write-Output '{SPECIAL}'", "'SIZE ' + [Console]::WindowWidth", "cmd /c exit 4")


@step("Copy, paste and the Windows clipboard")
def _(ok):
    app.type("Write-Output COPY-ME-123")
    app.until(lambda: app.text().count("COPY-ME-123") >= 2)
    ps("Set-Clipboard -Value 'old'")
    pos = app.js("""(() => { const t = S.tabs.get(S.active).term, b = t.buffer.active; let y = -1; for (let i = 0; i < b.length; i++) if (b.getLine(i).translateToString(true) === 'COPY-ME-123') y = i;
      const r = document.querySelector('.tw.active .xterm-screen').getBoundingClientRect(); return { x: r.left, y: r.top + (y - b.viewportY + 0.5) * r.height / t.rows, w: r.width / t.cols }; })()""")
    app.page.mouse.move(pos["x"] + 2, pos["y"])
    app.page.mouse.down()
    app.page.mouse.move(pos["x"] + pos["w"] * 11.2, pos["y"], steps=8)
    app.page.mouse.up()
    app.page.wait_for_timeout(900)
    ok("selecting with the mouse copies to Windows, as in PuTTY", ps("Get-Clipboard -Raw") == "COPY-ME-123", (pos, app.js("S.tabs.get(S.active).term.getSelection()"), app.js("api('/api/clipboard')"), ps("Get-Clipboard -Raw"), app.text()[-300:].strip()))
    ps(f"Set-Clipboard -Value \"Write-Output 'pasted {SPECIAL}'\"")
    app.page.mouse.click(pos["x"] + 300, pos["y"])                 # ends the selection: with one, the right button copies and pastes that
    app.page.mouse.click(pos["x"] + 300, pos["y"], button="right")
    app.page.wait_for_timeout(900)
    app.page.keyboard.press("Enter")
    ok("the right mouse button pastes from Windows", app.until(lambda: re.search(f"^pasted {SPECIAL}", app.text(), re.M), 10), app.text())
    ps("Set-Clipboard -Value \"Write-Output one1`r`nWrite-Output two2\"")
    app.asked = []
    app.page.keyboard.press("Control+Shift+V")
    app.page.wait_for_timeout(1500)
    shown = app.js("document.querySelector('#modal-root .overlay')?.innerText || ''") + " ".join(app.asked)
    ok("several lines ask first", "two2" in shown and not re.search("^one1", app.text(), re.M), shown)


shell("Command Prompt (cmd)", {"protocol": "local", "name": "cmd", "shell": "cmd.exe"}, "echo a%OS%b", r"^aWindows_NTb", f"echo {SPECIAL}", "for /f \"tokens=2 delims=:\" %a in ('mode con ^| findstr /i Columns') do @echo SIZE %a", "cmd /c exit 4")
if Path(BASH).exists():
    shell("Git Bash, a program in a folder with a space", {"protocol": "local", "name": "Git Bash", "shell": BASH}, "echo a$((40+2))b", r"^a42b", f"echo '{SPECIAL}'", "echo SIZE $(tput cols)", "(exit 4)")


@step("A shell that ends by itself")
def _(ok):
    app.open({"protocol": "local", "name": "ends", "shell": "cmd.exe"})
    app.type("echo last-words& exit")
    ok("the tab says that it has ended, with the last line of the program", app.until(lambda: app.js("S.tabs.get(S.active)?.info.status") != "connected", 10) and app.text().count("last-words") >= 2, app.text())


@step("Files on Windows: names, folders, drives")
def _(ok):
    src = WORK / "server"
    src.mkdir()
    names = ["plain.txt", f"{SPECIAL}.txt", "a b.txt"]
    for n in names:
        (src / n).write_text("content of " + n, encoding="utf-8")
    deep = src / "x"
    long_name = "a-rather-long-folder-name-of-a-real-project"
    p = deep
    while len(str(p)) < 235:
        p = p / long_name
    os.makedirs("\\\\?\\" + str(p))
    with open("\\\\?\\" + str(p / "deep.txt"), "w", encoding="utf-8") as fh:
        fh.write("deep")
    app.js("s => { openSession(s, 's3cret Ä€'); }", {"protocol": "ssh", "name": "lon-web-01", "host": "127.0.0.1", "port": srv.port, "username": "ops", "auth": "password"})
    app.until(lambda: app.asked or "login ok" in app.text(), 20)
    ok("SSH with a password that has an umlaut and a euro sign", app.until(lambda: "login ok" in app.text(), 20), app.text())
    app.type("echo over-ssh")
    ok("the SSH session answers", app.until(lambda: app.text().count("over-ssh") >= 2, 8), app.text())
    dest = WORK / "down load"
    dest.mkdir()
    r = app.js("d => post('/api/transfer', d)", {"tab": app.js("S.active"), "direction": "download", "items": [src.as_posix()], "dest": str(dest), "via": "auto"})
    got = dest / "server"
    ok("a folder is downloaded with all names", all((got / n).exists() and (got / n).read_text(encoding="utf-8") == "content of " + n for n in names), (r, os.listdir(dest)))
    deep_there = Path("\\\\?\\" + str(got / p.relative_to(src) / "deep.txt"))
    ok("also when the Windows path is longer than 260 characters", os.path.exists(deep_there), (len(str(deep_there)), r))
    up = WORK / "up"
    up.mkdir()
    r = app.js("d => post('/api/transfer', d)", {"tab": app.js("S.active"), "direction": "upload", "items": [str(got / n) for n in names], "dest": up.as_posix(), "via": "auto"})
    ok("and uploaded again", all((up / n).exists() for n in names), (r, os.listdir(up)))
    d = app.js("api('/api/local/list?path=drives')")
    ok("the panel lists the drives of the PC", any(str(x.get("name", "")).upper().startswith("C:") or str(x.get("path", "")).upper().startswith("C:") for x in d["entries"]), d)
    app.js("showPanel('sftp')")
    app.page.wait_for_timeout(1500)
    app.page.fill("#lc-path", str(got))
    app.page.press("#lc-path", "Enter")
    ok("a typed Windows path opens in the panel", app.until(lambda: "plain.txt" in app.page.inner_text("#lc-list"), 8), app.page.inner_text("#lc-list")[:300])


@step("Passwords are protected by Windows")
def _(ok):
    r = app.js("d => post('/api/sessions', d)", {"name": "lon-web-01", "folder": "Shop", "protocol": "ssh", "host": "127.0.0.1", "port": srv.port, "username": "ops", "auth": "password", "password": "s3cret Ä€", "save_password": True})
    app.page.wait_for_timeout(800)
    raw = b"".join(f.read_bytes() for f in DATA.rglob("*") if f.is_file() and "webview" not in str(f) and f.stat().st_size < 5_000_000)
    ok("the saved password is in no file of DVSynq in plain text", "s3cret".encode() not in raw and "s3cret".encode("utf-16-le") not in raw, r)
    acl = subprocess.run(["icacls", str(DATA / "sessions.json")], capture_output=True, text=True).stdout
    ok("other normal users of the PC cannot read the sessions file", not re.search(r"(Everyone|BUILTIN\\Users|Authenticated Users):", acl), acl)


@step("PuTTY sessions from the registry of this PC")
def _(ok):
    base = r"Software\SimonTatham\PuTTY\Sessions"
    for name, port, tun in (("web%20server%20%C3%A4", 2201, "L8080=web.example.net:80"), ("db", 2202, "D1080")):
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, base + "\\" + name) as k:
            for n, v in (("HostName", "192.0.2.7"), ("UserName", "ops"), ("Protocol", "ssh"), ("PortForwardings", tun)):
                winreg.SetValueEx(k, n, 0, winreg.REG_SZ, v)
            winreg.SetValueEx(k, "PortNumber", 0, winreg.REG_DWORD, port)
    try:
        app.answer = ""
        app.js("importDlg()")
        app.page.click("[data-src=putty_registry]")
        app.page.wait_for_timeout(2500)
        d = json.loads((DATA / "sessions.json").read_text(encoding="utf-8"))["sessions"]
        mine = {s["port"]: s for s in d if s["port"] in (2201, 2202)}
        ok("both are in the tree with name, port and user", {s["name"] for s in mine.values()} == {"web server ä", "db"} and all(s["username"] == "ops" for s in mine.values()), mine or app.page.inner_text("body")[-500:])
        ok("their tunnels came along", all(s.get("tunnels") for s in mine.values()), mine)
    finally:
        app.answer = None
        for name in ("web%20server%20%C3%A4", "db"):
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, base + "\\" + name)


@step("Tunnel through the window")
def _(ok):
    web = socket.create_server(("127.0.0.1", 0))

    def serve():
        while True:
            try:
                c, _a = web.accept()
            except OSError:
                return
            c.recv(1000)
            c.sendall(b"HTTP/1.0 200 OK\r\n\r\nthrough the tunnel")
            c.close()
    threading.Thread(target=serve, daemon=True).start()
    free = socket.create_server(("127.0.0.1", 0))
    port = free.getsockname()[1]
    free.close()
    app.js("s => { openSession(s, 's3cret Ä€'); }", {"protocol": "ssh", "name": "tunnel", "host": "127.0.0.1", "port": srv.port, "username": "ops", "auth": "password",
           "tunnels": [{"type": "L", "listen_host": "127.0.0.1", "listen_port": port, "dest_host": "127.0.0.1", "dest_port": web.getsockname()[1]}]})
    body = b""

    def ask():
        nonlocal body
        try:
            with socket.create_connection(("127.0.0.1", port), 2) as s:
                s.sendall(b"GET / HTTP/1.0\r\n\r\n")
                s.settimeout(3)
                while (d := s.recv(1000)):
                    body += d
        except OSError:
            return False
        return b"through the tunnel" in body
    ok("a program on Windows reaches the server through it", app.until(ask, 20), body)
    web.close()


def dialogs():
    """The dialogs of DVSynq. A machine can have others open."""
    from pywinauto import Desktop
    return [w for w in Desktop(backend="win32").windows(class_name="#32770", process=app.rt["pid"]) if w.is_visible()]


def press(d, *names):
    """Clicks a button of a dialog, whichever window has the keyboard. Again, when the dialog was still busy and the click got lost."""
    for _ in range(8):
        try:
            next(b for b in d.descendants(class_name="Button") if b.window_text().replace("&", "") in names).click()
        except Exception:                                      # noqa: BLE001 - it closes at this moment
            pass
        time.sleep(1.5)
        if not d.is_visible():
            return


def native(kind, name, act):
    """The dialog of Windows blocks the call: a thread asks for it, this one uses it."""
    out: dict = {}
    import urllib.request

    def ask():
        req = urllib.request.Request(f"http://127.0.0.1:{app.rt['port']}/api/pick", json.dumps({"kind": kind, "name": name}).encode(), {"X-DT-Token": app.rt["token"], "Content-Type": "application/json"})
        out.update(json.load(urllib.request.urlopen(req, timeout=60)))
    th = threading.Thread(target=ask)
    th.start()
    dlg = None
    for _ in range(60):
        time.sleep(0.5)
        dlg = next(iter(dialogs()), None)
        if dlg:
            break
    if dlg:
        dlg.set_focus()
        time.sleep(1)
        act(dlg)
    th.join(30)
    return bool(dlg), out


@step("File dialogs of Windows")
def _(ok):
    target = WORK / "saved here.log"

    def save(d):
        """The path goes into the field in one piece: single key presses can get lost while the dialog is still loading its folder."""
        name = app.until(lambda: next((e for e in d.descendants(class_name="Edit") if e.is_visible() and "dvsynq" in e.window_text()), None), 15)
        if not name:
            press(d, "Cancel")
            return
        for _ in range(3):
            name.set_edit_text(str(target))
            time.sleep(0.5)
            if name.window_text() == str(target):
                break
        press(d, "Save")
    seen, r = native("save", "dvsynq.log", save)
    ok("Save: the Windows dialog opens, and the typed path comes back", seen and r.get("path") and Path(r["path"]).name == target.name and Path(r["path"]).parent.samefile(WORK), (seen, r))
    seen, r = native("open", "", lambda d: press(d, "Cancel"))
    ok("Open: Cancel gives no file and no error", seen and r.get("path") == "", (seen, r))


@step("Every entry of the menus opens without an error")
def _(ok):
    skip = {"closeTab", "ctrlC", "print", "openText", "aiOn", "shotTab", "shotAll", "shotWindow", "fullscreen", "macro"}
    ids = [i for i in app.js("Object.keys(ACTIONS)") if i not in skip]
    bad = []
    for i in ids:
        app.errors.clear()
        app.js("i => { try { const r = ACTIONS[i][3](S.tabs.get(S.active)); r?.catch?.(e => console.log('late', e)); } catch (e) { setTimeout(() => { throw e; }); } }", i)
        app.page.wait_for_timeout(180)
        if app.errors:
            bad.append((i, app.errors[:1]))
        app.js("document.querySelectorAll('#modal-root .overlay').forEach(o => o.remove()); document.querySelector('#ctxmenu').classList.add('hidden')")
    ok(f"{len(ids)} actions, none fails", not bad, bad)
    app.errors.clear()


@step("Pictures, exports and reading text from a picture")
def _(ok):
    import urllib.request
    H = {"X-DT-Token": app.rt["token"], "Content-Type": "application/json"}
    u = f"http://127.0.0.1:{app.rt['port']}"
    png = urllib.request.urlopen(urllib.request.Request(u + "/api/screenshot/window", b"{}", H), timeout=30).read()
    (OUT / "own_window.png").write_bytes(png)
    ok("the picture of the window is a picture", png[:4] == b"\x89PNG" and len(png) > 20000, len(png))
    r = app.js("d => post('/api/export/terminals', d)", {"items": [{"title": "a/b:c*?", "host": "CON", "text": f"line {SPECIAL}\nsecond"}], "separate": True, "format": "txt", "heading": True, "to": {"mode": "downloads"}})
    f = Path(r.get("path") or (r.get("paths") or [""])[0])
    f = next(iter(f.glob("*")), f) if f.is_dir() else f
    ok("terminal output with a difficult name is saved in Downloads", f.is_file() and SPECIAL in f.read_text(encoding="utf-8-sig"), r)
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB", (900, 160), "white")
    ImageDraw.Draw(im).text((20, 40), "ERROR checkout failed 502", font=ImageFont.truetype("arial.ttf", 52), fill="black")
    pic = WORK / "pic.png"
    im.save(pic)
    p = subprocess.run(["curl.exe", "-s", "-H", f"X-DT-Token: {app.rt['token']}", "-F", f"file=@{pic}", u + "/api/attachments"], capture_output=True, timeout=120).stdout.decode("utf-8", "replace")
    ids = re.findall(r'"id": ?"([^"]+)"', p)
    ok("text in a picture is read on this PC", ids and int((re.findall(r'"text_chars": ?(\d+)', p) or ["0"])[0]) >= 20, p[:400])


@step("Closing with open terminals asks, and nothing is left running")
def _(ok):
    old = [x.window_text() for x in dialogs()]
    ok("no dialog of an earlier step is still open", not old, old)
    kids = ps(f"(Get-CimInstance Win32_Process | Where-Object {{ $_.ParentProcessId -eq {app.rt['pid']} }}).ProcessId -join ','")
    w = app.hwnd()
    threading.Thread(target=lambda: w.post_message(0x0010, 0, 0), daemon=True).start()
    dlg = None
    for _ in range(20):
        time.sleep(0.5)
        dlg = next(iter(dialogs()), None)
        if dlg:
            break
    ok("Windows asks before the window closes", dlg is not None)
    if dlg:
        press(dlg, "OK", "Yes")
    for _ in range(40):
        time.sleep(0.5)
        if not ps(f"(Get-Process -Id {app.rt['pid']} -ErrorAction SilentlyContinue).Id"):
            break
    ok("the program ends", not ps(f"(Get-Process -Id {app.rt['pid']} -ErrorAction SilentlyContinue).Id"))
    left = ps(f"(Get-Process -Id {kids} -ErrorAction SilentlyContinue | Where-Object {{ $_.ProcessName -match 'cmd|powershell|pwsh|bash|conhost|OpenConsole|winpty' }} | ForEach-Object {{ $_.ProcessName + ' ' + $_.Id }}) -join '; '") if kids else ""
    ok("no shell of a tab is left behind", not left, left)
    ok("no error in the page during all this", not app.errors, app.errors)


@step("The next start: sessions and the protected password are still there")
def _(ok):
    app.start()
    tree = app.js("S.state.sessions.sessions.map(s => s.name)")
    ok("the sessions are there", {"lon-web-01", "db"} <= set(tree), tree)
    sid = app.js("S.state.sessions.sessions.find(s => s.name === 'lon-web-01').id")
    app.answer = "yes"
    app.js("i => { openSession(i); }", sid)
    ok("the saved password signs in without a question for it", app.until(lambda: app.js("S.active") and "login ok" in app.text(), 25) and not any("assword" in a for a in app.asked), app.asked)
    subprocess.run(["taskkill", "/F", "/T", "/PID", str(app.rt["pid"])], capture_output=True)


policy(False)
bad = [(r["title"], c) for r in results for c in r["checks"] if not c["ok"]]
(OUT / "results.json").write_text(json.dumps(results, indent=1, ensure_ascii=False), encoding="utf-8")
n = sum(len(r["checks"]) for r in results)
print(f"WINDOWS WINDOW: {len(results)} steps, {n} checks, {len(bad)} failed", flush=True)
for t, c in bad:
    print(f"FAILED {t} / {c['name']}: {c['note']}", flush=True)
if os.environ.get("GITHUB_STEP_SUMMARY"):
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as fh:
        fh.write(f"\n**The real window on Windows:** {n - len(bad)} of {n} checks passed\n\n" + "".join(f"- {'✅' if all(c['ok'] for c in r['checks']) else '❌'} {r['title']}\n" for r in results))
shutil.rmtree(WORK, ignore_errors=True)
os._exit(1 if bad else 0)
