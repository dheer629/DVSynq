"""Full UI feature sweep - the real app in a real browser against a real OpenSSH host.

Every step clicks/types through the UI like a user, then verifies the outcome against ground truth
(remote files over SSH, the app's backend state, real tunnel traffic) and takes a screenshot.

  sudo bash tests/e2e/setup_sshd.sh
  python tests/e2e/ui_sweep.py --out ui_out
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
os.environ.setdefault("DVSYNQ_UI", "full")   # sweeps drive the full toolbar (sudo may drop the CI env); minimal look has its own steps
import shutil
import socket
import struct
import sys
import tempfile
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from hold import held  # noqa: E402
from run_e2e import jwt_token, make_fixtures, prepare_host_files  # noqa: E402

from dvsynq import nettools  # noqa: E402
from dvsynq.__main__ import _free_port, start_server  # noqa: E402

PW = "E2e-Passw0rd!"
THEME_SHOTS = ["dvsynq", "windows-light", "system", "windows-dark", "light", "midnight", "solarized-light", "solarized-dark",
               "dracula", "nord", "high-contrast", "matrix", "graphite", "paper", "arctic", "deep-sea", "pine", "ember", "aurora", "ink", "blueprint", "clear-sight"]
LIGHT_THEMES = {"windows-light": "#ffffff", "light": "#fafafa", "solarized-light": "#fdf6e3", "paper": "#fbf8f1", "arctic": "#ffffff", "ink": "#ffffff"}
ANSI_DEMO = ("printf '\\033[31mred \\033[32mgreen \\033[33myellow \\033[34mblue \\033[35mmagenta \\033[36mcyan "
             "\\033[91mbright-red \\033[92mbright-green \\033[93mbright-yellow \\033[94mbright-blue \\033[0m\\n'; "
             "printf 'ERROR pod shop-files-7d9f5 CrashLoopBackOff\\nWARN retrying in 30s\\nOK 10.20.30.40:443 healthy Running\\n'; ls --color=always / | head -8\r")


EVIDENCE_CSS = """body{font:14px 'Segoe UI',system-ui,Arial;margin:0;background:#f3f3f3;color:#1b1b1b}
.c{margin:18px;background:#fff;border:1px solid #e5e5e5;border-radius:10px;padding:16px 20px}
h2{margin:0 0 4px;font-size:18px}.m{color:#5c5c5c;font-size:12px;margin-bottom:10px}
.ok{color:#0f7b0f}.bad{color:#c42b1c}li{margin:6px 0}pre{background:#f7f7f7;border:1px solid #eee;border-radius:6px;padding:6px 8px;
white-space:pre-wrap;word-break:break-all;font:12px Consolas,monospace;margin:4px 0 0;max-height:160px;overflow:hidden}
.b{font-weight:700;padding:1px 8px;border-radius:10px;border:1px solid currentColor;font-size:12px;margin-right:6px}"""


async def evidence_shots(steps: list[dict], shots: Path, title: str = "") -> int:
    """Every step gets a screenshot: steps that have no UI screenshot (API checks, restart/scale checks) get a
    rendered evidence card with their checks and the recorded evidence."""
    import html as _h
    from playwright.async_api import async_playwright
    todo = [s for s in steps if not s.get("shot")]
    if not todo:
        return 0
    chrome = os.environ.get("E2E_CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
    async with async_playwright() as p:
        b = await (p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch())
        pg = await b.new_page(viewport={"width": 1200, "height": 700})
        for s in todo:
            items = "".join(f"<li class={'ok' if c['ok'] else 'bad'}>{'✓' if c['ok'] else '✗'} {_h.escape(c['name'])}"
                            + (f"<pre>{_h.escape(str(c.get('evidence', ''))[:600])}</pre>" if c.get("evidence") else "") + "</li>" for c in s["checks"])
            err = f"<pre class=bad>{_h.escape(s.get('error', ''))}</pre>" if s.get("error") else ""
            await pg.set_content(f"<style>{EVIDENCE_CSS}</style><div class=c><h2><span class='b {'ok' if s['status'] == 'PASS' else 'bad'}'>{s['status']}</span>"
                                 f"{_h.escape(s['id'])} · {_h.escape(s['title'])}</h2><div class=m>{_h.escape(title)} · evidence recorded by the test (no UI for this step)</div>"
                                 f"<ul>{items}</ul>{err}</div>")
            h = await pg.evaluate("document.querySelector('.c').getBoundingClientRect().bottom + 20")
            await pg.set_viewport_size({"width": 1200, "height": int(min(max(h, 200), 1600))})
            name = f"{s['id']}_evidence.png"
            await pg.screenshot(path=str(shots / name))
            s["shot"] = name
        await b.close()
    return len(todo)


class Sweep:
    def __init__(self, out: Path):
        self.out = out
        self.shots = out / "screenshots"
        self.shots.mkdir(parents=True, exist_ok=True)
        self.steps: list[dict] = []
        self.dialog_answers: list[str] = []
        self.n = 0

    async def step(self, title: str, fn, shot: bool = True):
        self.n += 1
        sid = f"S{self.n:02d}"
        rec = {"id": sid, "title": title, "status": "FAIL", "checks": [], "shot": None}
        t0 = time.time()
        print(f"[{sid}] {title}", flush=True)
        try:
            await fn(rec)
            rec["status"] = "PASS" if rec["checks"] and all(c["ok"] for c in rec["checks"]) else ("SKIP" if rec.get("skip") else "FAIL")
        except Exception as e:
            rec["error"] = f"{type(e).__name__}: {e}"
            rec["trace"] = traceback.format_exc()[-1500:]
        if shot and not rec.get("noshot"):
            name = f"{sid}_{''.join(c if c.isalnum() else '_' for c in title)[:48]}.png"
            try:
                await self.pg.screenshot(path=str(self.shots / name))
                rec["shot"] = name
            except Exception:
                pass
        rec["seconds"] = round(time.time() - t0, 1)
        print(f"     -> {rec['status']}  " + "; ".join(("✓ " if c["ok"] else "✗ ") + c["name"] for c in rec["checks"]) +
              (f"  ERR {rec.get('error')}" if rec.get("error") else ""), flush=True)
        for c in rec["checks"]:
            if not c["ok"] and c.get("evidence"):
                print(f"        ✗ {c['name']}: {c['evidence']}", flush=True)
        self.steps.append(rec)

    @staticmethod
    def chk(rec, name, ok, ev=""):
        rec["checks"].append({"name": name, "ok": bool(ok), "evidence": str(ev)[:400]})
        return bool(ok)

    # ---------------------------------------------------------------- helpers
    async def js(self, code, *arg):
        return await self.pg.evaluate(code, *arg)

    async def active(self):
        return await self.js("S.active")

    def lines(self, tid, n=300):
        t = self.core.tabs.get(tid)
        return "\n".join(t.tail_lines(n)) if t else ""

    async def wait_text(self, tid, text, timeout=12):
        end = time.time() + timeout
        while time.time() < end:
            if text in self.lines(tid):
                return True
            await asyncio.sleep(0.2)
        return False

    async def type_term(self, text):
        await self.pg.click(".tw.active .xterm")
        await self.pg.keyboard.type(text, delay=2)

    async def close_modal(self):
        for b in await self.pg.query_selector_all(".overlay [data-close]"):
            try:
                await b.click()
            except Exception:
                pass

    async def wait_status(self, tid, status="connected", timeout=20):
        end = time.time() + timeout
        while time.time() < end:
            t = self.core.tabs.get(tid)
            if t and t.status == status:
                return True
            await asyncio.sleep(0.2)
        return False


async def run(out: Path):
    from playwright.async_api import async_playwright
    fx = make_fixtures(out / "fixtures")
    prepare_host_files()
    data = Path(tempfile.mkdtemp(prefix="dt_ui_"))
    W = Sweep(out)
    loop = asyncio.get_running_loop()
    port = _free_port()
    core, link, _, stop = await loop.run_in_executor(None, start_server, port, str(data))
    W.core = core
    W.base = link.split("/?")[0]
    chrome = os.environ.get("E2E_CHROME") or shutil.which("google-chrome") or shutil.which("chromium")
    errors: list[str] = []
    async with async_playwright() as p:
        b = await (p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch())
        ctx = await held(await b.new_context(viewport={"width": 1600, "height": 940}, accept_downloads=True))
        await ctx.grant_permissions(["clipboard-read", "clipboard-write"])
        pg = await ctx.new_page()
        W.pg = pg
        pg.on("pageerror", lambda e: errors.append(str(e)))

        async def on_dialog(d):
            ans = W.dialog_answers.pop(0) if W.dialog_answers else (d.default_value or "")
            await d.accept(ans) if d.type == "prompt" else await d.accept()
        pg.on("dialog", lambda d: asyncio.ensure_future(on_dialog(d)))
        S = W.chk

        async def s_start(r):
            await pg.goto(link)
            await pg.wait_for_selector("#sess-tree")
            S(r, "app loaded with token auth", await pg.title() == "DVSynq AI")
            S(r, "status bar shows version", __import__("dvsynq").__version__ in await pg.inner_text("#status"))
        await W.step("Start DVSynq (empty workspace)", s_start)

        async def s_theme_default(r):
            await pg.click("#btn-theme")
            await pg.click(".thc[data-v=windows-light]")
            await pg.wait_for_timeout(400)
            cls = await W.js("document.body.className")
            S(r, "Windows light theme applied (white, system colours)", "theme-windows-light" in cls and "is-light" in cls, cls)
            await W.close_modal()
            bg = await W.js("getComputedStyle(document.querySelector('#dock-left')).backgroundColor")
            S(r, "panels are white (Canvas system colour)", bg in ("rgb(255, 255, 255)",), bg)
        await W.step("Theme menu: Windows light (white background, system colours)", s_theme_default)

        async def s_import(r):
            xml = out / "fixtures" / "SuperPuTTY_Sessions.XML"
            xml.write_text('<ArrayOfSessionData>'
                           '<SessionData SessionId="E2E/ALPHA/real2222" SessionName="real2222" Host="127.0.0.1" Port="2222" Proto="SSH" Username="opsuser"/>'
                           '<SessionData SessionId="E2E/CHARLIE/real2223-hardened" SessionName="real2223-hardened" Host="127.0.0.1" Port="2223" Proto="SSH" Username="opsuser"/>'
                           '</ArrayOfSessionData>')
            await pg.click("[data-side=tools]")
            await pg.click("[data-tool=import]")
            await pg.set_input_files("#imp-file", str(xml))
            await pg.wait_for_selector("#imp-res >> text=added 2")
            await pg.wait_for_timeout(300)
            S(r, "2 sessions imported from SuperPuTTY XML", core.store.find_session("real2222") is not None)
            S(r, "folders preserved (E2E/ALPHA, E2E/CHARLIE)", core.store.find_session("real2223-hardened")["folder"] == "E2E/CHARLIE")
        await W.step("Import SuperPuTTY Sessions.XML", s_import)

        async def s_import_cfg(r):
            cfg = out / "fixtures" / "ssh_config"
            cfg.write_text("Host lab-bastion\n  HostName 127.0.0.1\n  Port 2222\n  User opsuser\n  LocalForward 15432 127.0.0.1:5432\n")
            await pg.set_input_files("#imp-file", str(cfg))
            await pg.wait_for_selector("#imp-res >> text=added 1")
            s = core.store.find_session("lab-bastion")
            S(r, "ssh_config host imported with its LocalForward", bool(s) and s["tunnels"][0]["listen_port"] == 15432)
            await W.close_modal()
            await pg.click("[data-side=sessions]")
        await W.step("Import OpenSSH config (with LocalForward)", s_import_cfg)

        async def s_new_session(r):
            await pg.click("#btn-new-session")
            await pg.fill("#f-name", "e2e-ui-session")
            await pg.fill("#f-folder", "E2E/UI")
            await pg.fill("#f-host", "127.0.0.1")
            await pg.fill("#f-port", "2222")
            await pg.click(".mtabs [data-mt=data]")
            await pg.fill("#f-username", "opsuser")
            await pg.click(".mtabs [data-mt=auth]")
            await pg.select_option("#f-auth", "password")
            await pg.fill("#f-pw", PW)
            await pg.check("#f-savepw")
            await pg.click(".mtabs [data-mt=automation]")
            await pg.fill("#f-logon", r"\$ $ => echo LOGON_ACTION_OK\r")
            await pg.fill("#f-startup", "echo STARTUP_OK")
            await pg.click(".mtabs [data-mt=logging]")
            await pg.check("#f-log")
            await pg.click(".mtabs [data-mt=session]")
            await pg.screenshot(path=str(W.shots / "S05a_session_editor.png"))
            await pg.click('.mf button:text-is("Save")')
            await pg.wait_for_timeout(400)
            s = core.store.find_session("e2e-ui-session")
            S(r, "session saved in E2E/UI", bool(s) and s["folder"] == "E2E/UI")
            S(r, "password stored encrypted (not in sessions.json)", PW not in (data / "sessions.json").read_text())
        await W.step("New session editor (password, logon action, startup command, logging)", s_new_session)

        async def s_vault(r):
            await pg.click("[data-side=tools]")
            await pg.click("[data-tool=identities]")
            await pg.fill("#i-n", "opsuser-ops")
            await pg.fill("#i-u", "opsuser")
            await pg.select_option("#i-a", "password")
            await pg.fill("#i-p", PW)
            await pg.click(".mf >> text=Save identity")
            await pg.wait_for_selector("#id-list >> text=opsuser-ops")
            S(r, "identity saved in vault", any(i["name"] == "opsuser-ops" for i in core.store.identities))
            await W.close_modal()
            sess = core.store.find_session("real2222")
            sess["identity"] = core.store.find_identity("opsuser-ops")["id"]
            core.store.upsert_session(sess)
            await pg.click("[data-side=sessions]")
        await W.step("Credential vault identity (shared by sessions)", s_vault)

        async def s_connect(r):
            await pg.evaluate("expandAllSessions()")
            await pg.dblclick("#sess-tree >> text=e2e-ui-session")
            await pg.wait_for_timeout(800)
            tid = await W.active()
            S(r, "connected to real OpenSSH", await W.wait_status(tid))
            S(r, "logon action (expect/send) ran", await W.wait_text(tid, "LOGON_ACTION_OK"))
            S(r, "startup command ran", await W.wait_text(tid, "STARTUP_OK"))
            await W.type_term("whoami; hostname\r")
            S(r, "remote shell works (whoami = opsuser)", await W.wait_text(tid, "\nopsuser"))
            W.t1 = tid
        await W.step("Connect (double-click) + logon actions + startup commands", s_connect)

        async def s_highlight(r):
            await W.type_term("tail -n 6 /home/opsuser/logs/shop-files.log\r")
            await W.wait_text(W.t1, "housekeeping freed")
            raw = "".join(core.tabs.get(W.t1).replay)
            S(r, "ERROR highlighted red (SecureCRT keyword rules)", "\x1b[1;31mERROR" in raw)
            S(r, "WARN highlighted yellow", "\x1b[1;33mWARN" in raw)
        await W.step("Keyword highlighting on a real log", s_highlight)

        async def s_identity_connect(r):
            await pg.evaluate("expandAllSessions()")
            await pg.dblclick("#sess-tree >> text=real2222")
            await pg.wait_for_timeout(500)
            tid = await W.active()
            S(r, "connected with vault identity (no password prompt)", await W.wait_status(tid))
            W.t2 = tid
        await W.step("Connect using the vault identity", s_identity_connect)

        async def s_last_row_visible(r):
            await W.type_term("for i in $(seq 1 300); do echo row$i; done\n")
            await pg.wait_for_timeout(1500)
            for dsf_note, w, h in (("1600x940", 1600, 940), ("1366x768", 1366, 768), ("1920x1050", 1920, 1050)):
                await pg.set_viewport_size({"width": w, "height": h})
                await pg.wait_for_timeout(500)
                m = await W.js("""(() => { const t=document.querySelector('.tw.active'); const s=t.querySelector('.xterm-screen').getBoundingClientRect();
                    const c=document.querySelector('#cmdbar').getBoundingClientRect(); const b=t.querySelector('.tx').getBoundingClientRect();
                    const bufEnd=S.tabs.get(S.active).term.buffer.active; return {screen:s.bottom, box:b.bottom, bar:c.top, atEnd: bufEnd.viewportY>=bufEnd.baseY}; })()""")
                S(r, f"{dsf_note}: last terminal row is above the command bar and the view is on the newest line", m["screen"] <= m["box"] and m["screen"] <= m["bar"] and m["atEnd"], m)
            await pg.set_viewport_size({"width": 1600, "height": 940})
            sb = await W.js("S.settings.scrollback")
            S(r, "scrollback defaults to 100,000 lines", sb == 100000, sb)
        await W.step("Terminal fits above the command bar (no hidden last line)", s_last_row_visible)

        async def s_active_tab(r):
            ids = await W.js("S.order")
            other = next(i for i in ids if i != W.t2)
            await W.js(f"activate('{W.t2}')")
            await pg.wait_for_timeout(300)
            st = await W.js(r"""(() => {
                const a = document.querySelector('.tab.active'), o = document.querySelector('.tab:not(.active)');
                const label = a.querySelector('.t-title'), style = getComputedStyle(a);
                function luminance(css) {
                    const g = document.createElement('canvas').getContext('2d'); g.fillStyle = css; g.fillRect(0, 0, 1, 1);
                    const rgb = [...g.getImageData(0, 0, 1, 1).data].slice(0, 3).map(n => n / 255)
                        .map(x => x <= .04045 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4);
                    return .2126 * rgb[0] + .7152 * rgb[1] + .0722 * rgb[2];
                }
                const fg = luminance(getComputedStyle(label).color), bg = luminance(style.backgroundColor);
                return {contrast:(Math.max(fg,bg)+.05)/(Math.min(fg,bg)+.05),
                        bold:+getComputedStyle(label).fontWeight >= 700,
                        distinct:style.backgroundColor !== getComputedStyle(o).backgroundColor,
                        opaque:+style.opacity === 1 && +getComputedStyle(o).opacity === 1,
                        marked:label.getAttribute("aria-current") === "true" && style.boxShadow !== getComputedStyle(o).boxShadow,
                        title:document.title};
            })()""")
            S(r, "current tab has a distinct surface, a line below and 7:1 text contrast",
              st["contrast"] >= 7 and all(st[k] for k in ("bold", "distinct", "opaque", "marked")), st)
            S(r, "window title names the session you are in", st["title"].endswith("DVSynq AI") and len(st["title"]) > len("DVSynq AI") + 3, st["title"])
            await W.js(f"wsSend({{t:'in', tab:'{other}', connection:S.tabs.get('{other}').info.connection_id, d:'echo bg-activity\\r'}})")
            await pg.wait_for_timeout(900)
            S(r, "background tab with new output gets the activity marker", await W.js(f"document.querySelector('.tab[data-tid=\"{other}\"]').classList.contains('activity')"))
            await W.js(f"activate('{other}')"); await pg.wait_for_timeout(300)
            S(r, "the marker clears when you switch to it", not await W.js(f"document.querySelector('.tab[data-tid=\"{other}\"]').classList.contains('activity')"))
            await W.js(f"activate('{W.t2}')")
        await W.step("Active tab stands out; background output is flagged", s_active_tab)

        async def s_pwprompt(r):
            await pg.fill("#qc-target", "opsuser@127.0.0.1:2223")
            await pg.click("#qc button[type=submit]")
            # PuTTY style: the password is asked inside the terminal, no dialog
            tid = None
            for _ in range(60):
                await pg.wait_for_timeout(250)
                tid = await W.active()
                if tid and W.core.tabs.get(tid) and "opsuser@127.0.0.1's password:" in W.core.tabs.get(tid).stream:
                    break
            S(r, "password asked in the terminal (opsuser@127.0.0.1's password:)", bool(tid) and "opsuser@127.0.0.1's password:" in W.core.tabs.get(tid).stream and not await pg.query_selector("#pw"))
            await pg.screenshot(path=str(W.shots / "S09a_password_prompt.png"))
            await pg.keyboard.type(PW)
            await pg.keyboard.press("Enter")
            await pg.wait_for_timeout(1500)
            S(r, "quick connect + password typed in the terminal -> connected", await W.wait_status(tid))
            S(r, "the password is never shown", PW not in W.core.tabs.get(tid).stream)
            W.t3 = tid
        await W.step("Quick connect user@host:port with password prompt", s_pwprompt)

        async def s_views(r):
            for v in ("grid", "split-v", "split-h"):
                await pg.click(f"[data-view={v}]")
                await pg.wait_for_timeout(500)
                await pg.screenshot(path=str(W.shots / f"S10_view_{v}.png"))
                S(r, f"{v} view", f"view-{v}" in await W.js("document.querySelector('#terms').className"))
                if v.startswith("split"):
                    positions = "Array.from(document.querySelectorAll('.tw.shown'), el => [el.offsetLeft, el.offsetTop])"
                    before = await W.js(positions)
                    old = await W.active()
                    await pg.click(".tw.shown:not(.active) .tx")
                    S(r, f"{v} switches in place", old != await W.active() and before == await W.js(positions))
            await pg.click("[data-view=grid]")
            await pg.click("#tab-finder")
            await pg.fill("#tab-query", "current")
            await pg.press("#tab-query", "Enter")
            S(r, "one current terminal", await pg.locator("#tabbar [aria-current=true]").count() == 1)
        await W.step("Views: grid, split vertical, split horizontal", s_views)

        async def s_broadcast(r):
            await pg.select_option("#cmd-target", "selected")
            await pg.fill("#cmd-input", "echo EMPTY_TICK_TEST")
            await pg.press("#cmd-input", "Enter")
            S(r, "no implicit recipient", await pg.input_value("#cmd-input") == "echo EMPTY_TICK_TEST"
              and await pg.inner_text("#cmd-tabdot") == "No target")
            for tid in (W.t1, W.t2):
                await pg.click(f"#tabbar .tab[data-tid='{tid}'] input[type=checkbox]")
            await pg.select_option("#cmd-target", "selected")
            S(r, "recipient preview", await pg.inner_text("#cmd-tabdot") == "2 targets")
            await pg.fill("#cmd-input", "echo BROADCAST_OK")
            await pg.press("#cmd-input", "Enter")
            await pg.wait_for_timeout(1200)
            S(r, "tab 1 received", "BROADCAST_OK" in W.lines(W.t1))
            S(r, "tab 2 received", "BROADCAST_OK" in W.lines(W.t2))
            S(r, "tab 3 (not selected) untouched", "BROADCAST_OK" not in W.lines(W.t3))
        await W.step("Command bar broadcast to selected tabs", s_broadcast)

        async def s_multiexec(r):
            await W.js(f"activate('{W.t1}')")
            await pg.click("#btn-multiexec")
            await pg.click(f".tw[data-id='{W.t1}'] .xterm")
            S(r, "keyboard broadcast warning", await pg.is_visible("#broadcast-stop"))
            await pg.keyboard.type("echo MULTIEXEC_OK\r", delay=3)
            await pg.wait_for_timeout(1200)
            S(r, "typed once, ran in tab 1", "MULTIEXEC_OK" in W.lines(W.t1))
            S(r, "mirrored to tab 2", "MULTIEXEC_OK" in W.lines(W.t2))
            await pg.screenshot(path=str(W.shots / "S12a_multiexec.png"))
            S(r, "unchecked terminal excluded", "MULTIEXEC_OK" not in W.lines(W.t3))
            await W.js(f"activate('{W.t3}')")
            S(r, "leaving confirmed group stops mirroring", not await W.js("S.multiexec"))
            await pg.select_option("#cmd-target", "active")
        await W.step("MultiExec (MobaXterm-style mirrored typing)", s_multiexec)

        async def s_pinned_snippet(r):
            await W.js(f"activate('{W.t1}')")
            await W.js(r"""runSnippet({command:'echo PIN_FIRST\necho PIN_SECOND\necho PIN_THIRD'},'active'); activate('""" + W.t2 + "');")
            await pg.wait_for_timeout(650)
            S(r, "first line reached original tab", await W.wait_text(W.t1, "PIN_FIRST"))
            S(r, "focus change cancelled remaining lines", "PIN_SECOND" not in W.lines(W.t1) and "PIN_THIRD" not in W.lines(W.t1))
            S(r, "new focus received no lines", "PIN_" not in W.lines(W.t2))
        await W.step("Snippet stops on focus change without retargeting", s_pinned_snippet)

        async def s_snippet_button(r):
            await pg.click("[data-view=tabs]")
            await pg.click(f"#tabbar .tab[data-tid='{W.t1}'] .t-title")
            await pg.click("#buttonbar >> text=Disk usage")
            S(r, "button-bar snippet ran df -h", await W.wait_text(W.t1, "Filesystem"))
        await W.step("Button bar snippet", s_snippet_button)

        async def s_builder(r):
            core.store.snippets.append({"id": "uiE2E", "name": "Tail service log", "folder": "E2E",
                                        "command": "tail -n 3 {{file:/home/opsuser/logs/svc-a.log|/home/opsuser/logs/svc-b.log}}"})
            core.store.save_snippets()
            await W.js("reloadState(['snippets'])")
            await pg.click("[data-side=snippets]")
            await pg.fill("#snip-filter", "Tail service")
            await pg.click("#snip-list >> text=Tail service log")
            await pg.select_option("[data-ph=file]", "/home/opsuser/logs/svc-b.log")
            await pg.wait_for_timeout(200)
            await pg.screenshot(path=str(W.shots / "S14a_command_builder.png"))
            await pg.click(".mf >> text=Send")
            S(r, "builder filled placeholder and ran it (real svc-b.log)", await W.wait_text(W.t1, "schema version mismatch"))
        await W.step("Command builder snippet with {{placeholder}} choices", s_builder)

        async def s_windows_search(r):
            await W.js("() => { if (L.hotbar) toggleBar('hotbar'); S.tabs.get(S.active).term.focus(); }")
            await pg.keyboard.press("Control+Shift+h")
            S(r, "Find all reveals a hidden toolbar", await pg.is_visible("#hb-q") and
              await W.js("document.activeElement.id === 'hb-q' && findOpts.scope === 'all'"))
            await pg.keyboard.press("Escape")
            await pg.keyboard.press("Control+f")
            await pg.fill("#fr-query", "mismatch")
            await pg.wait_for_function("bufferText(S.tabs.get(S.active)).includes('mismatch')")
            await pg.evaluate("() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(() => done())))")
            await pg.keyboard.press("F3")
            await pg.wait_for_function("S.tabs.get(S.active).term.getSelection() === 'mismatch'", timeout=4000)
            selection = await W.js("S.tabs.get(S.active).term.getSelection()")
            S(r, "F3 selects text in the terminal", selection == "mismatch", repr(selection))
            await pg.keyboard.press("Control+h")
            await pg.fill("#fr-with", "replaced")
            await pg.click("[data-op=replaceAll]")
            S(r, "Replace all edits only the copy", "replaced" in await pg.input_value("#search-copy")
              and await W.js("bufferText(S.tabs.get(S.active)).includes('mismatch')"))
            await pg.keyboard.press("Control+z")
            S(r, "Undo restores the copy", "mismatch" in await pg.input_value("#search-copy"))
            await pg.keyboard.press("Escape")
            await pg.keyboard.press("Escape")
        await W.step("Windows search shortcuts in a terminal and scratch copy", s_windows_search)

        async def s_find(r):
            await pg.click(".tw.active .xterm")
            await pg.keyboard.press("Control+Shift+F")
            await pg.fill("#fr-query", "mismatch")
            await pg.press("#fr-query", "Enter")
            await pg.wait_for_timeout(300)
            S(r, "find box opened", await pg.is_visible(".search-box"))
        await W.step("Find in scrollback (Ctrl+Shift+F)", s_find)

        async def s_macro(r):
            await pg.press("#fr-query", "Escape")
            await pg.click(f"#tabbar .tab[data-tid='{W.t1}']", button="right")
            await pg.click("#ctxmenu >> text=● Record macro")
            await W.type_term("echo MACRO_OK\r")
            await pg.wait_for_timeout(500)
            W.dialog_answers.append("e2e-macro")
            await pg.click(f"#tabbar .tab[data-tid='{W.t1}']", button="right")
            await pg.click("#ctxmenu >> text=■ Stop macro recording")
            await pg.wait_for_timeout(600)
            S(r, "macro recorded", "e2e-macro" in core.store.macros)
            await pg.click("[data-side=snippets]")
            await pg.wait_for_selector("#macro-list >> text=e2e-macro")
            await pg.click("[data-play='e2e-macro']")
            await pg.wait_for_timeout(2500)
            S(r, "macro replayed", W.lines(W.t1).count("MACRO_OK") >= 4, W.lines(W.t1).count("MACRO_OK"))
        await W.step("Macro record + replay", s_macro)

        async def s_logs(r):
            log = core.tabs.get(W.t1).log_fh
            S(r, "session log file is being written", bool(log))
            txt = Path(log.name).read_text()
            S(r, "log has timestamped lines with real output", txt.startswith("[20") and "STARTUP_OK" in txt)
            await pg.click("[data-side=tools]")
            await pg.click("[data-tool=logs]")
            await pg.wait_for_selector(".modal >> text=Session logs")
            S(r, "log viewer lists it", Path(log.name).name in await pg.inner_text(".modal"))
        await W.step("Session logging + log viewer", s_logs)

        async def s_sftp(r):
            await W.close_modal()
            await W.js(f"activate('{W.t1}'); showPanel('sftp')")
            await pg.wait_for_timeout(500)
            await pg.fill("#sftp-path", "/home/opsuser/logs")
            await pg.press("#sftp-path", "Enter")
            await pg.wait_for_selector("#sftp-list >> text=svc-b.log")
            S(r, "SFTP lists /home/opsuser/logs", True)
            await pg.set_input_files("#sftp-upload", str(fx["upload"]))
            await pg.wait_for_timeout(1500)
            up = Path("/home/opsuser/logs") / fx["upload"].name
            S(r, "upload landed on host byte-identical", up.exists() and up.read_bytes() == fx["upload"].read_bytes())
            resp = await pg.request.get(W.base + f"/api/sftp/{W.t1}/download?path=/home/opsuser/logs/svc-a.log")
            S(r, "download returns the remote file", b"req-7f3a9c" in await resp.body())
        await W.step("SFTP browser: list, upload, download", s_sftp)

        async def s_editor(r):
            await pg.click("#sftp-list tr[data-n='svc-a.log'] [data-fa=edit]")
            await pg.wait_for_selector("#ed")
            await pg.fill("#ed", "edited-by-dvsynq-ui\n")
            await pg.screenshot(path=str(W.shots / "S18a_remote_editor.png"))
            await pg.click(".mf >> text=Save (Ctrl+S)")
            await pg.wait_for_timeout(800)
            S(r, "remote file saved via SFTP editor", Path("/home/opsuser/logs/svc-a.log").read_text() == "edited-by-dvsynq-ui\n")
            await W.close_modal()
            W.dialog_answers.append("svc-a.renamed.log")
            await pg.click("#sftp-list tr[data-n='svc-a.log'] [data-fa=ren]")
            await pg.wait_for_timeout(800)
            ren = Path("/home/opsuser/logs/svc-a.renamed.log")
            S(r, "rename on host (content moved)", ren.exists() and ren.read_text() == "edited-by-dvsynq-ui\n" and not Path("/home/opsuser/logs/svc-a.log").exists())
            S(r, "no error toasts", "Error" not in await pg.inner_text("#toasts"), await pg.inner_text("#toasts"))
            await pg.click(f"#sftp-list tr[data-n='{fx['upload'].name}'] [data-fa=del]")
            await pg.wait_for_timeout(800)
            S(r, "delete on host", not (Path("/home/opsuser/logs") / fx["upload"].name).exists())
        await W.step("SFTP remote editor, rename, delete", s_editor)

        async def s_tunnel_l(r):
            await pg.click("[data-side=tunnels]")
            await pg.click("#btn-new-tunnel")
            await pg.fill("#tn-name", "ssh-through-L")
            await pg.select_option("#tn-sess", core.store.find_session("real2222")["id"])
            await pg.click("#tn-free")
            await pg.wait_for_timeout(300)
            lp = int(await pg.input_value("#tn-lp"))
            await pg.fill("#tn-dh", "127.0.0.1")
            await pg.fill("#tn-dp", "2222")
            await pg.click(".mf >> text=Save & start")
            await pg.wait_for_timeout(1500)
            ban = nettools.tcp_check("127.0.0.1", lp)
            S(r, "-L tunnel running; real sshd banner through it", ban["open"] and ban["banner"].startswith("SSH-2.0"), ban)
        await W.step("Create -L tunnel in the UI (Find free port)", s_tunnel_l)

        async def s_tunnel_d(r):
            await pg.click("#btn-new-tunnel")
            await pg.fill("#tn-name", "socks-proxy")
            await pg.select_option("#tn-sess", core.store.find_session("real2222")["id"])
            await pg.select_option("#tn-type", "D")
            await pg.click("#tn-free")
            await pg.wait_for_timeout(300)
            lp = int(await pg.input_value("#tn-lp"))
            await pg.click(".mf >> text=Save & start")
            await pg.wait_for_timeout(1500)
            s = socket.create_connection(("127.0.0.1", lp), timeout=5)
            s.sendall(b"\x05\x01\x00")
            s.recv(2)
            s.sendall(b"\x05\x01\x00\x01" + socket.inet_aton("127.0.0.1") + struct.pack(">H", 2222))
            rep, ban = s.recv(10), s.recv(64)
            s.close()
            S(r, "SOCKS5 CONNECT through -D reaches real sshd", rep[1] == 0 and ban.startswith(b"SSH-2.0"), ban)
        await W.step("Create SOCKS5 (-D) tunnel", s_tunnel_d)

        async def s_doctor_hardened(r):
            spec = core.tunnels.upsert({"name": "kube-api-hardened", "type": "L", "session": core.store.find_session("real2223-hardened")["id"],
                                        "listen_host": "127.0.0.1", "listen_port": nettools.find_free_port(33000), "dest_host": "127.0.0.1", "dest_port": 2223})
            core.store.secrets.set("pw:" + spec["session"], PW)
            await W.js("refreshTunnels()")
            await pg.wait_for_timeout(500)
            await pg.click("[data-side=tunnels]")
            await pg.click(f"[data-ta=start][data-id='{spec['id']}']")
            await pg.wait_for_selector(".modal >> text=What the server answered", timeout=40000)
            t = await pg.inner_text(".modal")
            S(r, "no open tab: shows the server's answer and says the server side was not checked", "prohibited" in t.lower() or "forwarding" in t.lower(), t)
            S(r, "nothing signed in behind the scenes", "not checked" in t and "Open real2223-hardened" in t, t)
            await W.close_modal()
            await W.js(f"openSession('{spec['session']}')")
            for _ in range(60):
                if any(x.session.get("id") == spec["session"] and x.status == "connected" for x in core.tabs.tabs.values()):
                    break
                await asyncio.sleep(0.25)
            await pg.click("[data-side=tunnels]")
            await pg.click(f"[data-ta=diagnose][data-id='{spec['id']}']")
            await pg.wait_for_selector(".modal >> text=Root cause", timeout=40000)
            await pg.wait_for_timeout(300)
            body = await pg.inner_text(".modal")
            S(r, "start refused by live probe -> Tunnel Doctor opened automatically", "Tunnel Doctor" in body)
            S(r, "root cause: AllowTcpForwarding (live probe on real sshd)", "AllowTcpForwarding" in body and "live probe" in body)
            S(r, "fix offered with impact warning", "Enable AllowTcpForwarding" in body and "SSH daemon" in body)
        await W.step("Tunnel Doctor on real hardened sshd (AllowTcpForwarding no)", s_doctor_hardened)

        async def s_doctor_port(r):
            await W.close_modal()
            blocker = socket.socket()
            blocker.bind(("127.0.0.1", 0))
            blocker.listen(1)
            bp = blocker.getsockname()[1]
            spec = core.tunnels.upsert({"name": "db-port-clash", "type": "L", "session": core.store.find_session("real2222")["id"],
                                        "listen_host": "127.0.0.1", "listen_port": bp, "dest_host": "127.0.0.1", "dest_port": 2222})
            await W.js("refreshTunnels()")
            await pg.wait_for_timeout(500)
            await pg.click(f"[data-ta=diagnose][data-id='{spec['id']}']")
            await pg.wait_for_selector("[data-fix=use-free-local-port]", timeout=40000)
            await pg.screenshot(path=str(W.shots / "S22a_doctor_port_in_use.png"))
            await pg.click("[data-fix=use-free-local-port]")
            await pg.wait_for_timeout(2000)
            cur = next(t for t in core.store.tunnels if t["id"] == spec["id"])
            ban = nettools.tcp_check("127.0.0.1", cur["listen_port"])
            S(r, "port conflict diagnosed + fix applied after confirm", cur["listen_port"] != bp, f"{bp} -> {cur['listen_port']}")
            S(r, "tunnel restarted on the free port and works", ban["banner"].startswith("SSH-2.0"), ban)
            blocker.close()
        await W.step("Tunnel Doctor: port in use -> Apply fix", s_doctor_port)

        async def s_tunnel_list(r):
            await W.close_modal()
            await W.js("refreshTunnels()")
            await pg.wait_for_timeout(600)
            txt = await pg.inner_text("#tunnel-list")
            S(r, "tunnel list shows running + failed tunnels", "ssh-through-L" in txt and "socks-proxy" in txt and "kube-api-hardened" in txt)
        await W.step("Tunnel manager overview", s_tunnel_list)

        async def s_net(r):
            await pg.click("[data-side=tools]")
            await pg.click("[data-tool=network]")
            await pg.select_option("#n-t", "port_scan")
            await pg.fill("#n-h", "127.0.0.1")
            await pg.fill("#n-ps", "2220-2225")
            await pg.click(".mf >> text=Run")
            await pg.wait_for_function("document.querySelector('#n-out').textContent.includes('closed_count')", timeout=20000)
            out_ = await pg.inner_text("#n-out")
            S(r, "port scan finds real sshd on 2222 and 2223", '"port": 2222' in out_ and '"port": 2223' in out_)
            S(r, "service banner captured", "SSH-2.0-OpenSSH" in out_)
        await W.step("Network tools: port scan with banners", s_net)

        async def s_jwt(r):
            await W.close_modal()
            await pg.click("[data-tool=jwt]")
            await pg.fill("#j-t", "Bearer " + jwt_token())
            await pg.click(".mf >> text=Decode")
            await pg.wait_for_selector("#j-out table")
            t = await pg.inner_text("#j-out")
            S(r, "subject, roles and validity decoded offline", "opsuser.ops" in t and "prod-admin" in t and "valid for" in t)
        await W.step("JWT decoder", s_jwt)

        async def s_scripts(r):
            await W.close_modal()
            await pg.click("[data-tool=scripts]")
            await pg.fill("#sc-name", "e2e_check.py")
            await pg.fill("#sc-code", "tab = dt.open('real2222')\nr = dt.run(tab, 'whoami; uname -s')\ndt.log('SCRIPT_RESULT ' + r['stdout'].replace(chr(10), ' '))\n")
            await pg.click(".mf >> text=Save & Run")
            await pg.wait_for_function("document.querySelector('#sc-out').textContent.includes('finished')", timeout=40000)
            t = await pg.inner_text("#sc-out")
            S(r, "Python script opened a session and ran a real command", "SCRIPT_RESULT opsuser Linux" in t, t)
        await W.step("SecureCRT-style Python script (dt API)", s_scripts)

        async def s_layout(r):
            await W.close_modal()
            n = len(core.tabs.tabs)
            W.dialog_answers.append("e2e-layout")
            await pg.click("#btn-layouts")
            await pg.click(".mf >> text=Save current as…")
            await pg.wait_for_timeout(600)
            S(r, "layout saved", "e2e-layout" in core.store.layouts)
            for tid in list(core.tabs.order):
                await pg.request.post(W.base + f"/api/tabs/{tid}/action", data=json.dumps({"action": "close"}), headers={"Content-Type": "application/json"})
            await pg.wait_for_timeout(500)
            await pg.click("#btn-layouts")
            await pg.click(".modal [data-l='e2e-layout']")
            await pg.wait_for_timeout(2500)
            if await pg.is_visible("#pw"):  # unsaved quick-connect tab asks for its password again (by design)
                S(r, "unsaved quick-connect tab re-prompts for its password", True)
                await pg.fill("#pw", PW)
                await pg.click(".mf >> text=Connect")
            await pg.wait_for_timeout(2500)
            S(r, f"layout restored {n} tabs", len(core.tabs.tabs) == n, len(core.tabs.tabs))
            W.t1 = core.tabs.order[0]
        await W.step("Layouts: save, close all, restore", s_layout)

        async def s_kb(r):
            await W.js("showPanel('kb')")
            await pg.fill("#kb-q", "administratively prohibited forwarding")
            await pg.wait_for_selector("#kb-results >> text=Server forbids forwarding", timeout=8000)
            S(r, "offline knowledge base finds the tunnel guide", "Server forbids forwarding" in await pg.inner_text("#kb-results"))
            await pg.click("#kb-results .kbhit >> nth=0")
            await pg.wait_for_selector(".modal .msg")
        await W.step("Knowledge base search + article", s_kb)

        async def s_mop(r):
            await W.close_modal()
            await pg.click("[data-side=tools]")
            await pg.click("[data-tool=mop]")
            await pg.fill("#m-title", "Recover shop-files quota")
            await pg.fill("#m-env", "ALPHA PROD - london-cluster2 / london-shop-52")
            await pg.fill("#m-steps", "Check quota :: kubectl --context london-cluster2 -n london-shop-52 exec shop-files-0 -- df -h /data/ftp\n"
                                      "Restart pod :: kubectl --context london-cluster2 -n london-shop-52 delete pod shop-files-0")
            await pg.check(".m-fmt[value=md]")
            await pg.click(".mf >> text=Create")
            await pg.wait_for_selector("#docs-list >> text=Recover_shop_files_quota")
            docs = data / "documents"
            txt = next(docs.glob("*Recover_shop_files_quota.txt")).read_bytes()
            pdf = next(docs.glob("*Recover_shop_files_quota.pdf")).read_bytes()
            S(r, "Notepad++ txt (CRLF) with literal commands", b"\r\n" in txt and b"london-shop-52 delete pod" in txt)
            S(r, "native PDF valid", pdf.startswith(b"%PDF") and b"%%EOF" in pdf[-20:])
            S(r, "html + md also written", any(docs.glob("*.html")) and any(docs.glob("*.md")))
            art = data / "kb" / "MOP" / "Recover shop-files quota.md"
            S(r, "the MOP is also filed in the local RAG folder (kb/MOP)", art.exists() and "delete pod shop-files-0" in art.read_text(encoding="utf-8"))
            shutil.copytree(docs, out / "documents", dirs_exist_ok=True)
        await W.step("MOP generator (txt / pdf / html / md) + Documents panel", s_mop)

        async def s_mop_memory(r):
            await W.js("showPanel('kb')")
            await pg.fill("#kb-q", "restart shop-files quota ftp")
            await pg.press("#kb-q", "Enter")
            await pg.wait_for_selector("text=Recover shop-files quota.md", timeout=10000)
            hits = core.kb.search("recover shop-files quota")
            S(r, "Memory finds the new MOP at once, no upload needed", any(h["doc"] == "user:MOP/Recover shop-files quota.md" for h in hits[:3]), hits[:1])
        await W.step("A new MOP is searchable in Memory (automatic RAG folder)", s_mop_memory)

        async def s_attach(r):
            await W.js("showPanel('agent')")
            await pg.set_input_files("#agent-file", [str(fx["png"]), str(fx["log"]), str(fx["pdf"]), str(fx["xlsx"]), str(fx["zip"])])
            await W.js(f"activate('{W.t1}'); showPanel('agent')")
            await pg.click("#agent-attach-term")
            await pg.wait_for_timeout(800)
            chips = await pg.query_selector_all("#agent-atts .chip")
            S(r, "6 attachments pending (5 files + terminal capture)", len(chips) == 6, len(chips))
            ids = await W.js("uploadPending()")
            metas = {m["id"]: m for m in core.attachments.list(ids)}
            kinds = sorted(m["kind"] for m in metas.values())
            S(r, "uploaded + classified", kinds == ["archive", "image", "office", "pdf", "text", "text"], kinds)
            x = next(m for m in metas.values() if m["kind"] == "office")
            S(r, "XLSX text extracted locally", "shop-files-7d9f5\t14" in core.attachments.text(x["id"]))
            p_ = next(m for m in metas.values() if m["kind"] == "pdf")
            S(r, "PDF text extracted locally", "rollout status" in core.attachments.text(p_["id"]))
            for f in (fx["png"], fx["log"]):
                await pg.set_input_files("#agent-file", str(f))
            await pg.fill("#agent-input", "Why is shop-files failing? (attached screenshot + log)")
        await W.step("AI chat attachments: image, log, PDF, XLSX, ZIP, terminal capture", s_attach)

        async def s_palette(r):
            await W.close_modal()
            await pg.click(".tw.active .xterm")
            await pg.keyboard.press("Control+Shift+P")
            await pg.keyboard.type("theme windows dark")
            await pg.wait_for_timeout(300)
            await pg.screenshot(path=str(W.shots / "S31a_palette.png"))
            await pg.keyboard.press("Enter")
            await pg.wait_for_timeout(500)
            S(r, "typed text went to the palette, not the shell", "theme windows" not in W.lines(await W.active(), 5))
            S(r, "palette switched the theme", "theme-windows-dark" in await W.js("document.body.className"))
        await W.step("Command palette (Ctrl+Shift+P)", s_palette)

        async def s_settings(r):
            await pg.click("#btn-settings")
            await pg.click(".swatch[data-v='windows-light']")
            await pg.wait_for_timeout(400)
            S(r, "theme swatch applies live", "theme-windows-light" in await W.js("document.body.className"))
            bgc = await W.js("[...S.tabs.values()][0].term.options.theme.background")
            S(r, "terminal follows with white scheme", bgc == "#ffffff", bgc)
        await W.step("Settings: theme swatches (app + terminal colours)", s_settings)

        async def s_settings_ai(r):
            await pg.click(".mtabs [data-mt=ai]")
            await pg.wait_for_timeout(300)
            S(r, "16 AI providers listed", len(await pg.query_selector_all("#a-prov option")) == 16)
            S(r, "Sign in with OpenRouter button present", await pg.is_visible("#a-orsign"))
            await W.close_modal()
        await W.step("Settings: AI providers + OpenRouter sign-in", s_settings_ai)

        async def s_dup_reconnect(r):
            await pg.click("[data-view=tabs]")
            await pg.click(".tw.active .xterm")
            n = len(core.tabs.tabs)
            await pg.keyboard.press("Control+Shift+D")
            await pg.wait_for_timeout(2500)
            S(r, "duplicate tab opened + connected", len(core.tabs.tabs) == n + 1 and await W.wait_status(await W.active()))
            tid = await W.active()
            await pg.click("#tabbar .tab.active", button="right")
            await pg.click("#ctxmenu >> text=Reconnect")
            await pg.wait_for_timeout(2500)
            S(r, "reconnect works", await W.wait_status(tid))
        await W.step("Duplicate tab + reconnect", s_dup_reconnect)

        async def s_export(r):
            resp = await pg.request.get(W.base + "/api/export?fmt=ssh_config")
            t = await resp.text()
            S(r, "ssh_config export", "Host E2E-ALPHA-real2222" in t and "Port 2223" in t, t[:200])
        await W.step("Export sessions as OpenSSH config", s_export, shot=False)

        async def s_delete(r):
            await pg.click("[data-side=sessions]")
            await pg.click("#sess-tree >> text=lab-bastion", button="right")
            await pg.click("#ctxmenu >> text=Delete")
            await pg.wait_for_timeout(500)
            S(r, "session deleted via context menu", core.store.find_session("lab-bastion") is None)
        await W.step("Session context menu: delete", s_delete)

        # ---- hot-button toolbar + Notepad++-style tools on real terminal output
        async def s_hotbar(r):
            await pg.click("[data-view=tabs]")
            live = [t.id for t in core.tabs.tabs.values() if t.status == "connected" and t.session.get("protocol", "ssh") == "ssh"]
            W.t1, W.t2 = live[0], live[1]
            await W.js(f"activate('{W.t1}')")
            await W.type_term("printf 'NAME READY STATUS\\nshop-web-7d9f8b6c5d-x2k4q 0/1 CrashLoopBackOff\\nTS 1765862590 ERROR refused 10.20.30.40:8443\\nHB_%s\\n' DONE\r")
            await W.wait_text(W.t1, "HB_DONE")
            await W.js(f"activate('{W.t2}')")
            await W.type_term("printf 'NAME READY STATUS\\nshop-web-5c6b7d8e9f-p9z8y 1/1 Running\\nHB_%s\\n' DONE\r")
            await W.wait_text(W.t2, "HB_DONE")
            ids = await W.js("[...document.querySelectorAll('#hotbar .hbt[id]')].map(b=>b.id)")
            S(r, "hot-button toolbar above the terminals (>= 25 buttons)", len(ids) >= 25, ids)
            top_hb = await W.js("document.getElementById('hotbar').getBoundingClientRect().bottom")
            top_terms = await W.js("document.getElementById('terms').getBoundingClientRect().top")
            S(r, "toolbar sits directly above the terminal area", abs(top_hb - top_terms) <= 2, (top_hb, top_terms))
            tips = await W.js("[...document.querySelectorAll('#hotbar .hbt[id]')].every(b=>b.title.length>5)")
            S(r, "every hot button has a tooltip", tips)
        await W.step("Hot-button toolbar above the terminals", s_hotbar)

        async def s_findall(r):
            await pg.click("#hotbar")   # focus off terminal
            await pg.keyboard.press("Control+Shift+H")
            S(r, "Ctrl+Shift+H focuses Find in all tabs", await W.js("document.activeElement.id") == "hb-q")
            await pg.fill("#hb-q", "crashloop|error")
            if not await W.js("findOpts.regex"):
                await pg.click("#hotbar [data-fo=regex]")
            await W.js("document.getElementById('hb-scope').value='all'; findOpts.scope='all'")
            await pg.press("#hb-q", "Enter"); await pg.wait_for_timeout(600)
            s0 = await W.js("({t:S.searches[0].total, g:S.searches[0].groups.map(g=>g.title)})")
            S(r, "Find all searches every tab (results grouped by tab)", s0["t"] >= 2 and len(s0["g"]) >= 1, s0)
            S(r, "Search results panel opens docked at the bottom", await W.js("findPanel('search').dock") == "bottom" and await pg.is_visible("#sr-list .sr-hit"))
            await W.js(f"activate('{W.t2}')")
            hit = pg.locator(f".sr-search:first-child .sr-hit[data-tab='{W.t1}']", has_text="CrashLoopBackOff").last
            await hit.click(); await pg.wait_for_timeout(400)
            act, sel = await W.js("S.active"), await W.js("S.tabs.get(S.active).term.getSelection()")
            S(r, "clicking a result jumps to the tab and selects the match", act == W.t1 and sel.lower() in ("crashloop", "error"), (act, sel))
            await pg.keyboard.press("F4"); await pg.wait_for_timeout(300)
            S(r, "F4 moves to the next result", await W.js("document.querySelectorAll('.sr-hit.sel').length") == 1)
            await pg.click("#hb-findall"); await pg.wait_for_timeout(300)
            S(r, "previous searches kept (collapsible history)", await W.js("S.searches.length") >= 2)
        await W.step("Find in all tabs -> Search results panel (Notepad++ style)", s_findall)

        async def s_mark_bm(r):
            await pg.click("#hb-mark"); await pg.wait_for_timeout(300)
            S(r, "Mark all highlights matches", await W.js("S.marked") == await pg.input_value("#hb-q"))
            await W.js(f"activate('{W.t1}')")
            row = await W.js("(()=>{const t=S.tabs.get(S.active),b=t.term.buffer.active;for(let y=b.length-1;y>=0;y--){if((b.getLine(y)?.translateToString(true)||'').includes('CrashLoopBackOff')&&!b.getLine(y).translateToString(true).includes('printf'))return y}return -1})()")
            await W.js(f"toggleBookmark(S.active,{row})")
            S(r, "bookmark added on a line", await W.js("(S.bookmarks[S.active]||[]).length") == 1)
            await W.js("S.tabs.get(S.active).term.scrollToTop()")
            await pg.click("#hb-bmnext"); await pg.wait_for_timeout(300)
            vy = await W.js("S.tabs.get(S.active).term.buffer.active.viewportY")
            S(r, "next-bookmark scrolls to it", vy <= row, (vy, row))
            await pg.click("#hb-bmlist"); await pg.wait_for_timeout(300)
            S(r, "bookmarks listed in the results panel", await W.js("S.searches[0].kind") == "bookmarks" and await W.js("S.searches[0].total") == 1)
            await pg.click("#hb-unmark")
            S(r, "Clear marks", await W.js("S.marked") == "")
        await W.step("Mark all + bookmarks (Ctrl+F2 / F2)", s_mark_bm)

        async def s_filter(r):
            await pg.click("#hb-filter"); await pg.wait_for_timeout(300)
            await pg.click(".overlay [data-fp] >> text=K8s problems"); await pg.wait_for_timeout(300)
            out = await pg.input_value("#fl-out")
            S(r, "Filter lines keeps only matching lines", "CrashLoopBackOff" in out and "HB_DONE" not in out, out[-300:])
            await pg.check("#fl-inv"); await pg.wait_for_timeout(200)
            S(r, "invert (grep -v) works", "CrashLoopBackOff" not in await pg.input_value("#fl-out"))
            await pg.uncheck("#fl-inv"); await pg.fill("#fl-ctx", "1"); await pg.dispatch_event("#fl-ctx", "input"); await pg.wait_for_timeout(200)
            S(r, "context lines (±N)", "HB_DONE" in await pg.input_value("#fl-out"))
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_filter_lines.png"))
            await W.close_modal()
        await W.step("Filter lines (grep the output, invert, context)", s_filter)

        async def s_compare(r):
            await pg.click("#hb-compare"); await pg.wait_for_timeout(300)
            await pg.select_option("#cp-a", W.t1); await pg.select_option("#cp-b", W.t2); await pg.wait_for_timeout(300)
            st = await pg.inner_text("#cp-stat")
            S(r, "compare two tabs shows added/removed lines", "added" in st and "removed" in st, st)
            S(r, "side-by-side diff rows coloured", await W.js("document.querySelectorAll('table.diff tr.chg, table.diff tr.del, table.diff tr.add').length") > 0)
            S(r, "unified diff available", "CrashLoopBackOff" in await W.js("S.lastDiff"))
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_compare_tabs.png"))
            await W.close_modal()
        await W.step("Compare two tabs side by side", s_compare)

        async def s_textwb(r):
            await W.js(f"activate('{W.t1}')")
            await pg.click("#hb-text"); await pg.wait_for_timeout(300)
            await pg.click("#tw-fromtab")
            results = {}
            for op in ("K8s pod names", "IP addresses", "Epoch → date", "Error / warning lines", "Count duplicates (uniq -c)", "Stats"):
                await pg.click(f"[data-op='{op}']"); await pg.wait_for_timeout(150)
                results[op] = await pg.input_value("#tw-out")
            S(r, "extract pod names", "shop-web-7d9f8b6c5d-x2k4q" in results["K8s pod names"])
            S(r, "extract IPs", "10.20.30.40:8443" in results["IP addresses"])
            S(r, "epoch -> date", "2025-12-16T05:23:10" in results["Epoch → date"])
            S(r, "error/warning lines", "ERROR refused" in results["Error / warning lines"])
            await pg.fill("#tw-in", '{"pod":"x","restarts":3}')
            await pg.click("[data-op='JSON pretty']")
            S(r, "JSON pretty", '"restarts": 3' in await pg.input_value("#tw-out"))
            await pg.click("[data-op='JSON → YAML']")
            S(r, "JSON -> YAML", "restarts: 3" in await pg.input_value("#tw-out"))
            await pg.fill("#tw-in", "london-k8s1"); await pg.click("[data-op='Base64 encode']"); await pg.click("#tw-use"); await pg.click("[data-op='Base64 decode']")
            S(r, "Base64 round-trip (chained)", await pg.input_value("#tw-out") == "london-k8s1")
            await pg.fill("#tw-in", "pod-1 pod-2"); await pg.fill("#tw-f", "pod-(\\d)"); await pg.fill("#tw-r", "node-$1"); await pg.click("#tw-rep")
            S(r, "regex replace with groups", await pg.input_value("#tw-out") == "node-1 node-2")
            await pg.click("[data-op='SHA-256']"); await pg.wait_for_timeout(200)
            S(r, "SHA-256", len(await pg.input_value("#tw-out")) == 64)
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_text_workbench.png"))
            await W.close_modal()
        await W.step("Text workbench (Notepad++ TextFX-style tools)", s_textwb)

        async def s_regex_out(r):
            await W.js("S.tabs.forEach(t=>t.term.clearSelection())")
            await pg.click("#hb-regex"); await pg.wait_for_timeout(300)
            await pg.fill("#rx-p", "(ERROR|WARN)\\s+(\\w+)"); await pg.wait_for_timeout(200)
            S(r, "regex tester highlights matches + groups", "match" in await pg.inner_text("#rx-stat") and await W.js("document.querySelectorAll('#rx-g td').length") > 3)
            S(r, "grep command generated", "grep -inE" in await pg.inner_text("#rx-grep"))
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_regex_tester.png"))
            await W.close_modal()
            async with pg.expect_download() as dl:
                await pg.click("#hb-save")
            d = await dl.value
            p2 = W.out / "saved_output.txt"; await d.save_as(str(p2))
            S(r, "Save output downloads the tab text", "CrashLoopBackOff" in p2.read_text(encoding="utf-8", errors="replace"))
            await pg.click("#hb-copy"); await pg.wait_for_timeout(200)
            S(r, "Copy output to clipboard", "CrashLoopBackOff" in await W.js("navigator.clipboard.readText()"))
            await pg.click("#hb-more"); await pg.wait_for_timeout(200)
            S(r, "⋯ menu lists more tools", await pg.is_visible("#ctxmenu >> text=Session logs"))
            await pg.keyboard.press("Escape"); await pg.mouse.click(700, 500)
        await W.step("Regex tester + save / copy output", s_regex_out)

        # ---- dockable workspace: resize, dock anywhere, split, float, persist, reset view
        async def drag_to(sel, x, y):
            bb = await (await pg.query_selector(sel)).bounding_box()
            await pg.mouse.move(bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2); await pg.mouse.down()
            await pg.mouse.move(x, y, steps=14); await pg.mouse.up(); await pg.wait_for_timeout(400)

        async def s_dock_resize(r):
            await W.js("resetLayout()"); await pg.wait_for_timeout(400)
            await pg.click("[data-view=tabs]")
            w0 = await W.js("L.docks.left.size")
            bb = await (await pg.query_selector(".dsplit[data-dock=left]")).bounding_box()
            await pg.mouse.move(bb["x"] + 2, bb["y"] + 300); await pg.mouse.down(); await pg.mouse.move(bb["x"] + 160, bb["y"] + 300, steps=10); await pg.mouse.up()
            w1 = await W.js("L.docks.left.size")
            S(r, "left dock resized by dragging the splitter", w1 > w0 + 100, f"{w0} -> {w1}")
            px = await W.js("document.getElementById('dock-left').offsetWidth")
            S(r, "dock width applied on screen", abs(px - w1) <= 2, px)
            await pg.dblclick(".dsplit[data-dock=left]"); await pg.wait_for_timeout(200)
            S(r, "double-click splitter restores default size", await W.js("L.docks.left.size") == 280)
            cols = await W.js("[...S.tabs.values()][0].term.cols")
            S(r, "terminal re-fitted after resize", cols > 40, cols)
        await W.step("Workspace: resize docks with splitters", s_dock_resize)

        async def s_dock_drag(r):
            await W.js("showPanel('agent')"); await pg.wait_for_timeout(300)
            c = await (await pg.query_selector("#center")).bounding_box()
            bb = await (await pg.query_selector(".dtab[data-pid=snippets]")).bounding_box()
            await pg.mouse.move(bb["x"] + 15, bb["y"] + 10); await pg.mouse.down()
            await pg.mouse.move(c["x"] + c["width"] / 2, c["y"] + c["height"] - 40, steps=14)
            S(r, "drop-zone overlay shows 'Dock bottom'", "Dock bottom" in (await W.js("document.getElementById('dropzone').textContent")))
            await pg.screenshot(path=str(W.shots / "S_dropzone_preview.png"))
            await pg.mouse.up(); await pg.wait_for_timeout(400)
            S(r, "Snippets dragged into the bottom dock", await W.js("findPanel('snippets').dock") == "bottom")
            S(r, "bottom dock visible with Snippets tree", await pg.is_visible("#dock-bottom #snip-list"))
            # drag Tools tab onto the right dock's tab strip -> joins the AI agent group as a tab
            rt = await (await pg.query_selector("#dock-right .dtabs")).bounding_box()
            await drag_to(".dtab[data-pid=tools]", rt["x"] + rt["width"] / 2, rt["y"] + rt["height"] / 2)
            f = await W.js("JSON.stringify(findPanel('tools').group.panels)")
            S(r, "Tools dropped onto right group as a tab", "agent" in f and "tools" in f, f)
        await W.step("Workspace: drag panels to dock bottom / onto another group", s_dock_drag)

        async def s_dock_split(r):
            await W.js("movePanel('tunnels','left')"); await pg.wait_for_timeout(300)
            S(r, "left dock split into 2 panes", await W.js("L.docks.left.groups.length") == 2)
            gs = await (await pg.query_selector("#dock-left .gsplit")).bounding_box()
            h0 = await W.js("document.querySelector('#dock-left .dgroup').offsetHeight")
            await pg.mouse.move(gs["x"] + 50, gs["y"] + 2); await pg.mouse.down(); await pg.mouse.move(gs["x"] + 50, gs["y"] - 150, steps=8); await pg.mouse.up()
            h1 = await W.js("document.querySelector('#dock-left .dgroup').offsetHeight")
            S(r, "pane splitter resizes the stacked panes", h1 < h0 - 100, f"{h0} -> {h1}")
            await pg.click("#dock-right .dmenu")
            vis = [await pg.is_visible(f"#ctxmenu >> text={t}") for t in ("Dock left (new pane)", "Float as window", "Close panel", "Reset view")]
            S(r, "panel ⋮ menu offers dock/float/split/close/reset", all(vis), vis)
            await pg.keyboard.press("Escape"); await pg.mouse.click(700, 400)
        await W.step("Workspace: split a dock into resizable panes", s_dock_split)

        async def s_float(r):
            await W.js(f"activate('{W.t1}')")
            await W.js("movePanel('sftp','float')"); await pg.wait_for_timeout(1200)
            S(r, "SFTP floats as its own window", await pg.is_visible(".fwin[data-pid=sftp]"))
            hb = await (await pg.query_selector(".fwin[data-pid=sftp] .fhead")).bounding_box()
            x0 = await W.js("L.floating.sftp.x")
            await pg.mouse.move(hb["x"] + 80, hb["y"] + 10); await pg.mouse.down(); await pg.mouse.move(hb["x"] + 80 - 200, hb["y"] + 70, steps=10); await pg.mouse.up()
            S(r, "window moved by dragging its title bar", await W.js("L.floating.sftp.x") < x0 - 150)
            rb = await (await pg.query_selector(".fwin[data-pid=sftp] .fres")).bounding_box()
            w0 = await W.js("L.floating.sftp.w")
            await pg.mouse.move(rb["x"] + 8, rb["y"] + 8); await pg.mouse.down(); await pg.mouse.move(rb["x"] + 130, rb["y"] + 60, steps=8); await pg.mouse.up()
            S(r, "window resized from its corner", await W.js("L.floating.sftp.w") > w0 + 100)
            await pg.wait_for_timeout(600)
            S(r, "floating SFTP still lists remote files", await W.js("document.querySelectorAll('#sftp-list .sf-row, #sftp-list tr').length") > 0)
        await W.step("Workspace: float a panel as a movable, resizable window", s_float)

        async def s_persist(r):
            before = json.loads(await W.js("JSON.stringify(L)"))
            await pg.wait_for_timeout(700)
            saved = core.store.root / "ui_layout.json"
            S(r, "layout saved to ui_layout.json", saved.exists())
            await pg.reload(); await pg.wait_for_timeout(2500)
            after = json.loads(await W.js("JSON.stringify(L)"))
            S(r, "custom layout restored after restart", after == before)
            S(r, "floating window restored", await pg.is_visible(".fwin[data-pid=sftp]"))
            await pg.click("#btn-view"); await pg.wait_for_timeout(200)
            vis = [await pg.is_visible(f"#ctxmenu >> text={t}") for t in ("Left dock", "Bottom dock", "Focus terminals", "Reset view to default")]
            S(r, "View menu lists panels, docks, focus and Reset view", all(vis), vis)
        await W.step("Workspace: layout persists across restart + View menu", s_persist)

        async def s_reset(r):
            await pg.keyboard.press("Escape"); await pg.mouse.click(700, 300)
            await pg.click("#btn-focus"); await pg.wait_for_timeout(300)
            S(r, "focus mode hides all docks", not await pg.is_visible("#dock-left") and not await pg.is_visible("#dock-right"))
            await pg.focus("#btn-view")
            await pg.keyboard.press("Control+Shift+0"); await pg.wait_for_timeout(700)
            lay = json.loads(await W.js("JSON.stringify(L)"))
            S(r, "Ctrl+Shift+0 resets to the default layout",
              lay["docks"]["left"]["groups"][0]["panels"] == ["sessions", "tunnels", "snippets", "tools"] and not lay["floating"] and not lay["focus"]
              and lay["docks"]["left"]["size"] == 280, json.dumps(lay)[:200])
            S(r, "saved layout file removed", not (core.store.root / "ui_layout.json").exists())
            await W.js("showPanel('agent')"); await pg.wait_for_timeout(300)
            await pg.click("[data-side=sessions]")
            S(r, "default panels usable again", await pg.is_visible("#sess-tree"))
        await W.step("Workspace: focus mode + Reset view (Ctrl+Shift+0)", s_reset)

        # ---- theme gallery: same busy workspace in every theme
        await pg.click("[data-view=grid]")
        await W.js("showPanel('sftp')")
        for tid in await W.js("S.order"):
            await W.js(f"activate('{tid}')"); await pg.wait_for_timeout(150)
            if (await W.js(f"S.tabs.get('{tid}').info.status")) == "connected":
                await W.type_term(ANSI_DEMO)
        await pg.wait_for_timeout(800)
        seen_bg = {}
        for th in THEME_SHOTS:
            async def s_theme(r, th=th):
                await W.js(f"setTheme('{th}')")
                await pg.wait_for_timeout(600)
                cls = await W.js("document.body.className")
                S(r, f"{th} applied", (f"theme-{th}" in cls) or (th == "system" and "theme-windows-" in cls), cls)
                want = await W.js("termTheme().background")
                # the colour one really sees: most frequent pixel in the middle of the terminal (the futuristic look adds a faint glow)
                import io
                from collections import Counter
                from PIL import Image
                im = Image.open(io.BytesIO(await pg.locator(".tw.active .tx").screenshot())).convert("RGB")
                got = Counter(im.crop((im.width // 4, im.height // 4, im.width * 3 // 4, im.height * 3 // 4)).getdata()).most_common(1)[0][0]
                rgb = tuple(int(want[k:k + 2], 16) for k in (1, 3, 5))
                S(r, f"terminal (CLI) really renders the scheme background {want}", max(abs(x - y) for x, y in zip(got, rgb)) <= 16, f"{got} vs {rgb}")
                if th in LIGHT_THEMES:
                    S(r, f"white/light CLI background ({LIGHT_THEMES[th]})", want.lower() == LIGHT_THEMES[th])
                ui_bg = await W.js("getComputedStyle(document.querySelector('#toolbar')).backgroundColor + '|' + getComputedStyle(document.body).getPropertyValue('--acc').trim()")
                if th != "system":
                    S(r, "distinct look (toolbar colour + accent differ from every other theme)", ui_bg not in seen_bg.values(), ui_bg)
                    seen_bg[th] = ui_bg
                if th == "windows-light":
                    v = await W.js("(()=>{const c=getComputedStyle(document.body);return [c.getPropertyValue('--bg2').trim(),c.getPropertyValue('--acc').trim(),c.getPropertyValue('--fg').trim()]})()")
                    S(r, "uses Windows system colours (Canvas, Highlight, CanvasText)", v == ["Canvas", "Highlight", "CanvasText"], v)
                S(r, "coloured CLI output visible in the terminal", "bright-green" in "\n".join(core.tabs.get(await W.js("S.order[0]")).tail_lines(60)))
            await W.step(f"Theme gallery: {th}", s_theme)

        async def s_system_follow(r):
            await W.js("setTheme('system')")
            await pg.emulate_media(color_scheme="dark"); await pg.wait_for_timeout(600)
            d = await W.js("[document.body.className, termTheme().background]")
            S(r, "System theme + Windows dark mode -> Windows dark (dark CLI)", "theme-windows-dark" in d[0] and d[1].lower() == "#0c0c0c", d)
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_system_dark.png"))
            await pg.emulate_media(color_scheme="light"); await pg.wait_for_timeout(600)
            d = await W.js("[document.body.className, termTheme().background]")
            S(r, "System theme + Windows light mode -> Windows light (white CLI)", "theme-windows-light" in d[0] and d[1].lower() == "#ffffff", d)
        await W.step("System theme follows Windows light/dark mode live (white CLI in light mode)", s_system_follow)

        async def s_forced(r):
            await W.js("setTheme('dvsynq')")
            await pg.emulate_media(forced_colors="active"); await pg.wait_for_timeout(600)
            v = await W.js("getComputedStyle(document.body).getPropertyValue('--bg').trim()")
            S(r, "Windows High Contrast (forced colours) overrides the app theme with system colours", v == "Canvas", v)
            tb = await W.js("termTheme().background")
            S(r, "the CLI switches to a high-contrast scheme too", tb.lower() in ("#000000", "#ffffff"), tb)
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}a_forced_colours.png"))
            await pg.emulate_media(forced_colors="none")
        await W.step("Windows High Contrast mode: app follows the system colours", s_forced)
        await W.js("setTheme('windows-light')")
        await b.close()
    stop()
    res = {"title": f"DVSynq {__import__('dvsynq').__version__}: real-data UI feature sweep", "steps": W.steps, "page_errors": errors, "counts": {k: sum(1 for s in W.steps if s["status"] == k) for k in ("PASS", "FAIL", "SKIP")},
           "started": time.strftime("%Y-%m-%d %H:%M:%S"), "platform": sys.platform}
    await evidence_shots(W.steps, W.shots, res["title"])
    (out / "ui_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"\nUI SWEEP: {res['counts']}  page errors: {len(errors)}")
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="ui_out")
    a = ap.parse_args()
    res = asyncio.run(run(Path(a.out)))
    sys.exit(1 if res['counts']['FAIL'] or res['page_errors'] else 0)   # CI fails on any failed step
