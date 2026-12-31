"""DVSynq Brain chat while a task runs, in a real browser against a real SSH server: queue, send now, stop, approvals
that do not block the composer, edit with versions, reload in the middle of a task, conversations, model picker.

    sudo bash tests/e2e/setup_sshd.sh && python tests/e2e/chat_sweep.py --out chat_out
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

from aiohttp import web

ROOT = Path(__file__).resolve().parents[2]
for d in (ROOT / "tests", Path(__file__).resolve().parent, ROOT):
    sys.path.insert(0, str(d))

from hold import held  # noqa: E402
from test_agent_chat import Model  # noqa: E402
os.environ.setdefault("DVSYNQ_UI", "minimal")                # the view of a new installation
from ui_sweep import PW, Sweep, evidence_shots  # noqa: E402
from dvsynq import __version__  # noqa: E402
from dvsynq.__main__ import _free_port, start_server  # noqa: E402


async def run(out: Path):
    from playwright.async_api import async_playwright
    model = Model([])
    app = web.Application(client_max_size=1 << 26)
    app.router.add_post("/v1/chat/completions", model.chat)

    async def models(_):
        return web.json_response({"data": [{"id": "test/one"}, {"id": "test/two"}]})
    app.router.add_get("/v1/models", models)
    runner = web.AppRunner(app, shutdown_timeout=0.1)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    url = f"http://127.0.0.1:{site._server.sockets[0].getsockname()[1]}/v1"
    W = Sweep(out)
    loop = asyncio.get_running_loop()
    core, link, _, stop = await loop.run_in_executor(None, start_server, _free_port(), tempfile.mkdtemp(prefix="dt_chat_"))
    st, W.core = core.store, core
    st.update_settings({"ai": {"provider": "custom", "base_url": url, "model": "test/one", "stream": False}})
    sess = [st.upsert_session({"name": n, "host": "127.0.0.1", "port": 2222, "username": "opsuser", "auth": "password",
                               "save_password": True}, PW) for n in ("ALPHA", "BRAVO")]
    S = W.chk
    a = core.agent
    async with async_playwright() as p:
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        b = await (p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch())
        ctx = await held(await b.new_context(viewport={"width": 1600, "height": 940}))
        W.pg = pg = await ctx.new_page()
        errors: list[str] = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.on("dialog", lambda d: asyncio.ensure_future(d.accept()))
        await pg.goto(link)
        await pg.wait_for_timeout(1200)
        tabs = []
        for s in sess:
            tabs.append(await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(core.tabs.open(dict(s), PW), core.tabs.loop)))
        await pg.wait_for_timeout(1500)
        await W.js("showPanel('agent')")
        A, B = (t.id for t in tabs)

        def cmd(c, tab=A):
            words = {} if "NO_WORDS" in c else {"summary": "Prints a short test text in the terminal. Changes nothing.", "reason": "To show which terminal answers, as you asked."}
            return ("run_command", {"command": c, **words, **({"tab": tab} if tab else {})})

        async def until(fn, t=15):
            for _ in range(int(t / 0.1)):
                v = fn()
                if asyncio.iscoroutine(v):
                    v = await v
                if v:
                    return v
                await asyncio.sleep(0.1)
            return False

        async def say(text, key="Enter", tab=A):
            await W.js(f"activate('{tab}')")
            await pg.fill("#agent-input", text)
            await pg.press("#agent-input", key)

        async def idle():
            ok = await until(lambda: not a.busy and not (a.queue and not a.queue_paused))
            await pg.wait_for_timeout(300)
            return ok

        async def shot(n):
            await pg.wait_for_timeout(200)
            await pg.screenshot(path=str(W.shots / f"S{W.n:02d}{n}.png"))

        async def log():
            return await pg.text_content("#agent-log")     # also inside collapsed steps
        card = ".approval"

        async def s_type_during_approval(r):
            model.script = [{"calls": [cmd("echo CHECK_ALPHA")]}, {"calls": [cmd("echo CHECK_BRAVO", B)]}, {"content": "BRAVO is fine."}]
            await say("check the cli and status")
            await pg.wait_for_selector(card)
            S(r, "approval open: message box and send button stay usable", await pg.is_enabled("#agent-input") and await pg.is_enabled("#agent-send"))
            S(r, "main button is Send now, second one is Queue, status explains it", await pg.inner_text("#agent-send") == "Send now"
              and await pg.inner_text("#agent-alt") == "Queue" and "Waiting for your approval" in await pg.inner_text("#agent-status"))
            await pg.fill("#agent-input", "no, check tab 2 only")
            await shot("a_type_during_approval")
            await pg.press("#agent-input", "Enter")
            S(r, "the card closes as 'Not run, you sent a new message'", await until(lambda: log_has("Not run, you sent a new message")))
            ok = await until(lambda: "CHECK_BRAVO" in str([m.get("tool_calls") for m in a.history]))
            await pg.wait_for_selector(card)
            S(r, "the same task goes on with the new instruction and asks for BRAVO", ok and "BRAVO" in await pg.inner_text(card))
            await pg.click(f"{card} [data-ok='1']:not([data-scope])")
            await idle()
            S(r, "BRAVO ran it, ALPHA never did", "CHECK_BRAVO" in W.lines(B) and "CHECK_ALPHA" not in W.lines(A))
            S(r, "both messages and the answer are in the chat", all([x in await log() for x in ("check the cli and status", "no, check tab 2 only", "BRAVO is fine.")]))
            S(r, "nothing covers the message box or its buttons", await pg.locator(".toast").count() == 0)

        async def log_has(x):
            return x in await log()
        await W.step("Type and send while an approval is waiting", s_type_during_approval)

        async def s_queue(r):
            hold = asyncio.Event()
            model.script = [{"hold": hold, "content": "first done"}, {"content": "second done"}, {"content": "fourth done"}]
            await say("first task")
            await until(lambda: a.busy)
            await pg.wait_for_timeout(200)
            S(r, "while working: main button is Queue, second is Send now", await pg.inner_text("#agent-send") == "Queue" and await pg.inner_text("#agent-alt") == "Send now")
            for t in ("second task", "third task", "fourth task"):
                await say(t)
            await until(lambda: len(a.queue) == 3)
            await pg.wait_for_timeout(200)
            S(r, "three queued messages are listed", await pg.locator("#agent-queue .qi").count() == 3)
            await pg.click("#agent-queue .qi:nth-of-type(3) [data-q=remove]")
            await until(lambda: len(a.queue) == 2)
            await pg.click("#agent-queue .qi:nth-of-type(2) [data-q=edit]")
            await pg.fill("#agent-queue textarea", "second task, edited")
            await shot("a_queue")
            await pg.press("#agent-queue textarea", "Enter")
            S(r, "remove and edit in the queue", await until(lambda: [q["text"] for q in a.queue] == ["second task, edited", "fourth task"]), [q["text"] for q in a.queue])
            loop.call_soon(hold.set)
            await until(lambda: len(model.requests) and not a.queue)
            await idle()
            users = [m["_text"] for m in a.history if "_text" in m]
            S(r, "they run one after another, in order", users[-3:] == ["first task", "second task, edited", "fourth task"] and "fourth done" in await log(), users)
            S(r, "queue box disappears when empty", not await pg.is_visible("#agent-queue"))
        await W.step("Queue messages, edit and remove them", s_queue)

        async def s_now(r):
            hold = asyncio.Event()
            model.script = [{"hold": hold, "content": "never shown"}, {"content": "changed course"}]
            await say("long question")
            await until(lambda: a.busy)
            await pg.wait_for_timeout(200)
            t0 = time.time()
            await say("actually, only the nodes", "Control+Enter")
            ok = await until(lambda: log_has("changed course"), 5)
            S(r, f"Ctrl+Enter: the model is interrupted and answers the new message ({time.time() - t0:.1f}s)", ok and "never shown" not in await log())
            hold.set()
            await idle()
            hold2 = asyncio.Event()
            model.script = [{"hold": hold2, "content": "x"}, {"content": "queued one went first"}]
            await say("another")
            await until(lambda: a.busy)
            await pg.wait_for_timeout(200)
            await say("urgent one")
            await until(lambda: a.queue)
            await pg.wait_for_timeout(200)
            await pg.click("#agent-queue [data-q=now]")
            S(r, "Send now on a queued message does the same", await until(lambda: log_has("queued one went first"), 5) and not a.queue)
            hold2.set()
            await idle()
        await W.step("Send now interrupts and redirects", s_now)

        async def s_stop(r):
            model.script = [{"hold": asyncio.Event(), "content": "x"}, {"content": "resumed fine"}]
            await say("something long")
            await until(lambda: a.busy)
            await pg.wait_for_timeout(200)
            await say("next in line")
            await until(lambda: a.queue)
            await pg.wait_for_timeout(200)
            await pg.press("#agent-input", "Escape")
            await until(lambda: not a.busy)
            await pg.wait_for_timeout(500)
            S(r, "Esc stops the task; the queue pauses instead of firing", not a.busy and a.queue_paused and "Queue paused" in await pg.inner_text("#agent-queue"))
            await shot("a_paused")
            await pg.click("#agent-queue [data-q=resume]")
            await idle()
            S(r, "Resume sends it", "resumed fine" in await log())
        await W.step("Stop pauses the queue, Resume continues", s_stop)

        async def s_note(r):
            model.script = [{"calls": [cmd("echo SHOULD_NOT_RUN")]}, {"content": "Using the monitoring namespace."}]
            await say("pods?")
            await pg.wait_for_selector(card)
            await pg.click(f"{card} [data-fb]")
            await pg.fill(f"{card} .fb", "use only the monitoring namespace")
            await shot("a_reject_with_note")
            await pg.press(f"{card} .fb", "Enter")
            await idle()
            S(r, "the note reaches the AI and the command did not run", "use only the monitoring namespace" in str(model.requests[-1]) and "SHOULD_NOT_RUN" not in W.lines(A))
            S(r, "the note is shown in the chat", await log_has("use only the monitoring namespace"))
        await W.step("Reject with a note", s_note)

        async def s_grant(r):
            model.script = [{"calls": [cmd("echo RO_1")]}, {"calls": [cmd("echo RO_2; df -h | head -3")]}, {"calls": [cmd("touch /tmp/dt_chat_change")]}, {"content": "end"}]
            await say("look around")
            await pg.wait_for_selector(card)
            S(r, "read-only command: card offers approval for the whole task", await pg.is_visible(f"{card} [data-scope=task]"))
            await shot("a_read_only_grant")
            await pg.click(f"{card} [data-scope=task]")
            await until(lambda: "RO_2" in W.lines(A))
            await pg.wait_for_selector(card)
            S(r, "the next read-only command ran without asking, marked pre-approved", "RO_2" in W.lines(A) and "pre-approved" in await pg.inner_text(".run:last-of-type"))
            S(r, "a change still asks, without that option", "touch" in await pg.input_value(f"{card} .cmd") and not await pg.is_visible(f"{card} [data-scope=task]"))
            await pg.focus("#agent-input")
            await pg.keyboard.press("Alt+n")
            await idle()
            S(r, "Alt+N rejects", "touch /tmp" not in W.lines(A) and "Rejected" in await log())
        await W.step("Approve read-only commands for this task", s_grant)

        async def s_summary(r):
            await W.js("window.__clip = []; clipWrite = async t => { window.__clip.push(t); }")
            c = "kubectl -n shop get pods -o wide 2>&1 | grep -vE 'Running|Completed' | head -20"
            full = ("run_command", {"command": c, "tab": A, "summary": "Lists pods of the shop namespace that are not healthy. Reads only.",
                                    "reason": "You asked why the shop is slow; unhealthy pods are the first suspect."})
            model.script = [{"calls": [cmd("echo NO_WORDS")]}, {"calls": [full]}, {"content": "All pods are healthy."}]
            await say("why is the shop slow?")
            await pg.wait_for_selector(card)
            t = await pg.inner_text(card)
            S(r, "no explanation from the AI: the card says so and offers to ask", "gave no description" in t and "gave no reason" in t and "Ask AI to explain first" in t)
            await pg.click(f"{card} [data-scope=explain]")
            await pg.wait_for_selector(f"{card}:has-text('not healthy')")
            t = await pg.inner_text(card)
            S(r, "then the card has What it does, Why it is needed and DVSynq's own step by step", all(x in t for x in (
                "What it does", "Lists pods of the shop namespace", "Why it is needed", "unhealthy pods are the first suspect", "Step by step", "Lists pods (in namespace shop",
                "Leaves out lines containing", "Keeps only the first 20 lines")) and "NO_WORDS" not in W.lines(A), t)
            await shot("a_command_summary")
            await pg.click(f"{card} [data-doc=copy]")
            clip = await until(lambda: W.js("window.__clip.at(-1)"))
            S(r, "Copy: command, what, why, steps, target and risk in one text", all(x in clip for x in (c, "What it does (AI)", "Why it is needed (AI)", "Step by step (DVSynq", "ALPHA", "read-only")), clip)
            await pg.click(f"{card} [data-doc=save]")
            toast = await pg.wait_for_selector(".toast:has-text('Saved:')")
            f = Path((await toast.inner_text()).split("Saved: ", 1)[1].rsplit(" open", 1)[0].strip())
            S(r, "Save writes the same text to Downloads", c in f.read_text(encoding="utf-8") and "waiting for approval" in f.read_text(encoding="utf-8"), f)
            f.unlink()
            send, last = await pg.locator("#agent-send").bounding_box(), await pg.locator(".toast").last.bounding_box()
            S(r, "the message does not cover the message box", last["y"] + last["height"] < send["y"] - 80, [send, last])
            await pg.locator(f"{card} .cmd").scroll_into_view_if_needed()
            log, yes = await pg.locator("#agent-log").bounding_box(), await pg.locator(f"{card} [data-ok='1']:not([data-scope])").bounding_box()
            S(r, "Approve and Reject stay in view while the card is read from the top", yes["y"] >= log["y"] and yes["y"] + yes["height"] <= log["y"] + log["height"] + 1, [log, yes])
            await pg.fill(f"{card} .cmd", "echo EDITED_BY_ME")
            S(r, "editing the command marks the AI text as outdated", await pg.locator(f"{card} .aps.stale").count() == 3)
            await pg.click(f"{card} [data-ok='1']:not([data-scope])")
            await pg.wait_for_selector(f"{card}:has-text('You edited this command')")
            S(r, "the edited command is explained again before it runs", "EDITED_BY_ME" not in W.lines(A) and "Prints text" in await pg.inner_text(card))
            await pg.click(f"{card} [data-ok='1']:not([data-scope])")
            await idle()
            for label, want in (("Save whole chat to Downloads (Markdown)", ["why is the shop slow?", "All pods are healthy.", "echo EDITED_BY_ME"]),
                                ("Save all commands + summaries", ["echo EDITED_BY_ME", "approved", c])):
                await W.js("document.querySelectorAll('.toast').forEach(t => t.remove())")
                await pg.click("#agent-export")
                await pg.click(f"#ctxmenu >> text={label}")
                toast = await pg.wait_for_selector(".toast:has-text('Saved:')")
                f = Path((await toast.inner_text()).split("Saved: ", 1)[1].rsplit(" open", 1)[0].strip())
                body = f.read_text(encoding="utf-8")
                S(r, label, all(x in body for x in want), [x for x in want if x not in body])
                shutil.copy(f, out / f.name)
                f.unlink()
            await W.js("document.querySelectorAll('.toast').forEach(t => t.remove())")
        await W.step("Every command explained; copy it, save it, save the chat", s_summary)

        async def s_open(r):
            for n, f, x in (("web-01", "Shop/London", {}), ("web-02", "Shop/Oslo", {}), ("live-01", "Shop/Production", {"startup_commands": "echo HELLO_START"})):
                st.upsert_session({"name": n, "folder": f, "host": "127.0.0.1", "port": 2222, "username": "opsuser", "auth": "password", "save_password": True, **x}, PW)
            n0 = len(core.tabs.tabs)
            model.script = [{"calls": [("open_sessions", {"sessions": ["web-01", "Shop/Oslo/web-02", "live-01"], "reason": "You asked to compare the shop servers."})]}, {"content": "Two are open."}]
            await say("open web-01, web-02 and live-01")
            await pg.wait_for_selector(".seslist")
            t = await pg.inner_text(card)
            S(r, "one card lists every session with its address, folder and production label; nothing is open yet", all(x in t for x in (
                "Open 3 sessions?", "web-01", "opsuser@127.0.0.1:2222", "Shop/Oslo", "PRODUCTION", "You asked to compare")) and len(core.tabs.tabs) == n0, t)
            S(r, "commands that run by themselves on opening are shown", "HELLO_START" in t)
            await shot("a_open_sessions")
            await pg.locator(".seslist label", has_text="live-01").locator("input").uncheck()
            S(r, "the button follows the ticks", await pg.locator(f"{card} .row [data-ok='1']").inner_text() == "Open 2 sessions")
            await pg.click(f"{card} .row [data-ok='1']")
            await idle()
            names = sorted(t.title for t in core.tabs.tabs.values() if t.title in ("web-01", "web-02", "live-01") and t.status == "connected")
            S(r, "exactly the ticked sessions are open and connected", names == ["web-01", "web-02"], names)
            S(r, "your view stays on your tab", await W.active() == A)
            model.script = [{"calls": [("open_session", {"session": "web-01", "reason": "A second shell."})]}, {"content": "OK, not opened."}]
            await say("open another web-01")
            await pg.wait_for_selector(".seslist")
            S(r, "already open: the card says so", "Already open in 1 tab" in await pg.inner_text(card))
            await pg.click(f"{card} .row [data-ok='0']:not([data-scope])")
            await idle()
            S(r, "rejected: no new tab", sum(t.title == "web-01" for t in core.tabs.tabs.values()) == 1)
            for t in [t for t in core.tabs.tabs.values() if t.title in ("web-01", "web-02")]:
                await W.js(f"post('/api/tabs/{t.id}/action', {{action: 'close'}})")
            await pg.wait_for_timeout(500)
        await W.step("Brain opens sessions only after approval, several with one card", s_open)

        async def s_other_tab(r):
            S(r, "the current tab is named above the message box", "ALPHA" in await pg.inner_text("#agent-target"), await pg.inner_text("#agent-target"))
            model.script = [{"calls": [cmd("echo HOME_ONE", None)]}, {"calls": [cmd("echo HOME_TWO", None)]}, {"content": "end"}]
            await say("check it")
            await pg.wait_for_selector(card)
            await W.js(f"activate('{B}')")                         # the user looks at BRAVO while ALPHA's task runs
            await pg.click(f"{card} [data-ok='1']:not([data-scope])")
            await until(lambda: "HOME_ONE" in W.lines(A))
            await W.js(f"activate('{B}')")
            await pg.wait_for_selector(card)
            await pg.click(f"{card} [data-ok='1']:not([data-scope])")
            await idle()
            S(r, "both commands ran on ALPHA although BRAVO was in view", "HOME_TWO" in W.lines(A) and "HOME_" not in W.lines(B))

            model.script = [{"calls": [cmd("echo ON_WHICH", B)]}, {"content": "end"}]
            await say("status")
            await pg.wait_for_selector(card)
            t = await pg.inner_text(card)
            S(r, "the card lists the tab with its number and 'Other tab'; the tab bar marks it", "Will run in" in t and "OTHER TAB" in t.upper()
              and await pg.locator(f"#tabbar .tab.asked[data-tid='{B}'] .asked-tag").count() == 1 and await pg.locator("#tabbar .tab.asked").count() == 1, t)
            S(r, "a read-only command is green and says SAFE", "SAFE" in t and await pg.locator(f"{card}.risk-safe .rtag.safe").count() >= 1)
            S(r, "a command for BRAVO is marked 'Not your current tab' with clear buttons", all(x in t for x in ("Not your current tab", "Use ALPHA instead", "Run on BRAVO")), t)
            await shot("a_other_tab")
            await pg.focus("#agent-input")
            await pg.keyboard.press("Alt+y")
            await pg.wait_for_timeout(400)
            S(r, "Alt+Y does not approve another tab", "ON_WHICH" not in W.lines(B) and await pg.is_visible(card))
            await pg.click(f"{card} [data-scope=home]")
            await until(lambda: pg.locator(f"{card}:not(.othertab)").count())
            await pg.click(f"{card} [data-ok='1']:not([data-scope])")
            await idle()
            S(r, "the mark goes away once answered", await pg.locator("#tabbar .tab.asked").count() == 0)
            S(r, "'Use ALPHA instead' reviews and runs it on ALPHA", "ON_WHICH" in W.lines(A) and "ON_WHICH" not in W.lines(B))

            model.script = [{"calls": [("read_terminal", {"tab": B})]}, {"content": "read it"}]
            await say("anything else wrong?")
            await pg.wait_for_selector(card)
            t = await pg.inner_text(card)
            S(r, "reading another tab's screen asks too", "Use another tab?" in t and "Allow BRAVO for this task" in t and "Stay on ALPHA" in t, t)
            await shot("b_ask_tab")
            await pg.click(f"{card} [data-ok='1']")
            await idle()
            S(r, "after Allow it is read", "BRAVO" in str(a.history[-2]["content"]) and "error" not in a.history[-2]["content"][:20])
        await W.step("Stay on the current tab, ask before another one", s_other_tab)

        async def s_colours(r):
            block = "```bash\nkubectl get pods -n shop\n# make a folder\nmkdir /srv/shop/new\nrm -rf /srv/shop/cache\n```\nand\n```yaml\nkind: Pod\n```"
            model.script = [{"content": block}]
            await say("give me the commands")
            await idle()
            pre = pg.locator("#agent-log pre[data-lang=bash]").last
            await pre.locator(".rtag").wait_for()
            cls = await pre.locator(".rk").evaluate_all("xs => xs.map(x => x.className)")
            S(r, "each suggested command has its own colour: green, amber, red", cls == ["rk safe", "rk", "rk check", "rk danger"], cls)
            S(r, "the block says NOT SAFE in words", await pre.locator(".rtag").inner_text() == "NOT SAFE")
            S(r, "other code is not coloured", await pg.locator("#agent-log pre[data-lang=yaml] .rk").count() == 0)
            S(r, "the text for copy and run is unchanged", await pre.locator("code").evaluate("x => x.textContent") == block.split("```bash\n")[1].split("\n```")[0])
            await shot("a_colours")
            for text, want in (("uptime", "SAFE"), ("systemctl restart nginx", "NOT SAFE"), ("some-unknown-tool --x", "CHECK FIRST")):
                await pg.evaluate("L.cmdbar || toggleBar('cmdbar')")
                await pg.fill("#cmd-input", text)
                await pg.wait_for_timeout(700)
                got = await pg.inner_text("#cmd-risk")
                S(r, f"command bar: '{text}' shows {want}", got == want, got)
            await pg.fill("#cmd-input", "")
            for c, k in (("rm -rf /srv/x", "danger"), ("touch /tmp/x", "check")):
                model.script = [{"calls": [cmd(c, None)]}, {"content": "end"}]
                await say("do it")
                await pg.wait_for_selector(card)
                S(r, f"approval card for '{c}' is {k}", await pg.locator(f"{card}.risk-{k} .rtag.{k}").count() >= 1)
                await shot("b_card_" + k)
                await pg.click(f"{card} .row [data-ok='0']:not([data-scope])")
                await idle()
        await W.step("Colour code: safe, check first, not safe", s_colours)

        async def s_versions(r):
            await pg.click("#agent-reset")
            await until(lambda: not a.history)
            model.script = [{"content": "ANSWER ONE"}, {"content": "ANSWER TWO"}, {"content": "ANSWER NEW"}]
            await say("question one")
            await idle()
            await say("question two")
            await idle()
            u = pg.locator("#agent-log .msg.user").first
            await u.hover()
            await u.locator("[data-edit]").click()
            await say("question one, better")
            await idle()
            t = await log()
            S(r, "an earlier message can be edited; the chat continues from there", "ANSWER NEW" in t and "ANSWER TWO" not in t and "question one, better" in t)
            S(r, "version switch 2/2 appears", "2/2" in await pg.locator("#agent-log .msg.user").first.inner_text())
            await shot("a_versions")
            await pg.click("#agent-log .msg.user [data-v='-1']")
            await until(lambda: log_has("ANSWER TWO"))
            t = await log()
            S(r, "‹ brings the old branch back completely", "ANSWER ONE" in t and "question two" in t and "ANSWER NEW" not in t)
            await pg.click("#agent-log .msg.user [data-v='1']")
            S(r, "› returns to the new one", await until(lambda: log_has("ANSWER NEW")))
            await pg.focus("#agent-input")
            await pg.keyboard.press("ArrowUp")
            S(r, "↑ in an empty box edits the last message, Esc cancels", await pg.input_value("#agent-input") == "question one, better")
            await pg.keyboard.press("Escape")
        await W.step("Edit any message, keep every version", s_versions)

        async def s_reload(r):
            model.script = [{"calls": [cmd("echo AFTER_RELOAD")]}, {"content": "done after reload"}]
            await say("run it")
            await pg.wait_for_selector(card)
            await say("then this", "Control+Enter")
            await until(lambda: a.queue)
            await pg.fill("#agent-input", "half written")
            await pg.reload()
            await pg.wait_for_selector(card, timeout=15000)
            await pg.wait_for_timeout(500)
            S(r, "after a reload: chat, waiting approval, queue and draft are all back", "run it" in await log() and await pg.locator(card).count() == 1
              and await pg.locator("#agent-queue .qi").count() == 1 and await pg.input_value("#agent-input") == "half written" and await pg.inner_text("#agent-send") == "Send now")
            await shot("a_reloaded")
            await pg.fill("#agent-input", "")
            model.script.append({"content": "and this too"})
            await pg.click(f"{card} [data-ok='1']:not([data-scope])")
            await idle()
            S(r, "the restored card works, then the queue continues", "AFTER_RELOAD" in W.lines(A) and "and this too" in await log())
        await W.step("Reload the window in the middle of a task", s_reload)

        async def s_two_windows(r):
            pg2 = await ctx.new_page()
            await pg2.goto(link)
            await pg2.wait_for_timeout(1500)
            model.script = [{"calls": [cmd("echo TWO_WINDOWS")]}, {"content": "ok"}]
            await say("from window one")
            await pg.wait_for_selector(card)
            await pg2.wait_for_selector(card)
            await pg2.click(f"{card} [data-ok='1']:not([data-scope])")
            await idle()
            S(r, "approved in one window: the card closes in the other", await pg.locator(card).count() == 0 and "TWO_WINDOWS" in W.lines(A))
            await pg2.close()
        await W.step("Two windows stay in step", s_two_windows)

        async def s_history(r):
            await pg.click("#agent-history")
            await pg.click("#cv-list tr >> nth=0 >> [data-ren]")
            await pg.keyboard.type("Pinned check")
            await pg.keyboard.press("Enter")
            await pg.wait_for_timeout(400)
            await pg.click("#cv-list tr:has-text('Pinned check') [data-star]")
            await pg.wait_for_timeout(400)
            first = await pg.locator("#cv-list tr").first.inner_text()
            S(r, "rename and star", "Pinned check" in first and "★" in first, first)
            await shot("a_conversations")
            await pg.fill("#cv-find", "check the cli")
            S(r, "search", await pg.locator("#cv-list tr").count() == 1 and "check the cli" in await pg.inner_text("#cv-list"))
            await pg.click("#cv-list [data-load]")
            S(r, "open brings the conversation back", await until(lambda: log_has("BRAVO is fine.")))
            await pg.click("#agent-model")
            await pg.wait_for_selector("#mp-list [data-m]")
            await pg.fill("#mp-find", "two")
            await pg.click("#mp-list [data-m='test/two']")
            await pg.wait_for_timeout(400)
            S(r, "model picker changes the model", st.settings["ai"]["model"] == "test/two" and "test/two" in await pg.inner_text("#agent-model"))
        await W.step("Conversations: rename, star, search, open; model picker", s_history)

        async def s_offline(r):
            await W.js("ws.onclose = null, ws.close()")
            await pg.wait_for_timeout(300)
            await say("must not get lost")
            await pg.wait_for_timeout(300)
            S(r, "engine not reachable: the text stays in the box", await pg.input_value("#agent-input") == "must not get lost")
            await pg.fill("#agent-input", "")
            await W.js("connectWS()")
            await pg.wait_for_timeout(600)
            await pg.set_viewport_size({"width": 1100, "height": 640})
            hold = asyncio.Event()
            model.script = [{"hold": hold, "content": "ok"}]
            await say("small window")
            await until(lambda: a.busy)
            await until(lambda: pg.locator("#agent-stop").is_visible())          # after a new connection a slow machine needs a moment
            await pg.wait_for_timeout(300)
            boxes = [await pg.locator(x).bounding_box() for x in ("#agent-stop", "#agent-alt", "#agent-send")]
            panel = await pg.locator("#rp-agent").bounding_box()
            S(r, "small window: Stop, Send now and Queue are all visible", all(x and x["x"] >= panel["x"] and x["x"] + x["width"] <= panel["x"] + panel["width"] + 1
              and x["y"] + x["height"] <= 640 for x in boxes), boxes)
            hold.set()
            await idle()
        await W.step("Lost connection and small window", s_offline)
        await b.close()
    stop()
    await runner.cleanup()
    res = {"title": f"DVSynq {__version__}: chat while a task runs", "steps": W.steps, "page_errors": errors,
           "counts": {k: sum(1 for s in W.steps if s["status"] == k) for k in ("PASS", "FAIL", "SKIP")},
           "started": time.strftime("%Y-%m-%d %H:%M:%S"), "platform": sys.platform}
    await evidence_shots(W.steps, W.shots, res["title"])
    (out / "ui_results.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(f"\nCHAT: {res['counts']}  page errors: {len(errors)} {errors[:3]}")
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="chat_out")
    res = asyncio.run(run(Path(ap.parse_args().out)))
    sys.exit(1 if res["counts"]["FAIL"] or res["page_errors"] else 0)
