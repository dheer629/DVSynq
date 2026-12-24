"""The chat while a task is running: send now, queue, stop, edit with versions, approvals, reload. A real aiohttp server
plays the model provider; the agent, approvals and history are the real ones."""
import asyncio
import json

import pytest
from aiohttp import web

from dvsynq.config import Store


class Model:
    """Scripted OpenAI-compatible provider. A step may be a dict or a function(messages) -> dict; "hold" delays it."""

    def __init__(self, script):
        self.script, self.requests, self.release = list(script), [], asyncio.Event()

    async def chat(self, req):
        b = await req.json()
        self.requests.append(b["messages"])
        check_history(b["messages"])
        st = self.script.pop(0) if self.script else {"content": "(end)"}
        if st.get("status"):
            return web.json_response({"error": {"message": "bad"}}, status=st["status"])
        if st.get("stream_then_hang"):
            r = web.StreamResponse(headers={"Content-Type": "text/event-stream"})
            await r.prepare(req)
            await r.write(b"data: " + json.dumps({"choices": [{"delta": {"content": st["stream_then_hang"]}}]}).encode() + b"\n\n")
            try:
                await asyncio.sleep(60)
            except asyncio.CancelledError:
                pass
            return r
        if st.get("hold"):
            await (self.release if st["hold"] is True else st["hold"]).wait()
        m = {"role": "assistant", "content": st.get("content", "")}
        if st.get("calls"):
            m["tool_calls"] = [{"id": f"c{len(self.requests)}{i}", "type": "function", "function": {"name": n, "arguments": json.dumps(a)}}
                               for i, (n, a) in enumerate(st["calls"])]
        return web.json_response({"choices": [{"message": m, "finish_reason": "tool_calls" if st.get("calls") else "stop"}], "usage": {}})


def check_history(msgs):
    """What providers insist on: every tool call is answered, right after it, and no stray tool result."""
    open_ids = []
    for m in msgs:
        if m["role"] == "tool":
            assert m["tool_call_id"] in open_ids, "stray tool result"
            open_ids.remove(m["tool_call_id"])
            continue
        assert not open_ids, f"unanswered tool calls {open_ids}"
        open_ids = [c["id"] for c in m.get("tool_calls") or []]
    assert not open_ids


class Env:
    def __init__(self, store, script, stream=False):
        self.store, self.model, self.stream, self.events = store, Model(script), stream, []

    async def __aenter__(self):
        from dvsynq.server import App
        app = web.Application()
        app.router.add_post("/v1/chat/completions", self.model.chat)
        self.runner = web.AppRunner(app, shutdown_timeout=0.1)
        await self.runner.setup()
        site = web.TCPSite(self.runner, "127.0.0.1", 0)
        await site.start()
        port = site._server.sockets[0].getsockname()[1]
        self.store.update_settings({"ai": {"provider": "custom", "base_url": f"http://127.0.0.1:{port}/v1", "model": "m", "stream": self.stream}})
        self.core = App(self.store)
        await self.core.startup()
        emit = self.core.emit
        self.core.emit = lambda e: (self.events.append(e), emit(e))
        self.a = self.core.agent
        self.ran = []

        async def run_local_command(command, timeout=60):
            self.ran.append(command)
            return {"stdout": "done " + command, "exit_code": 0}
        self.a.tools["run_local_command"].fn = run_local_command
        return self

    async def __aexit__(self, *_):
        self.a.queue = []
        await self.a.halt()
        await self.core.shutdown()
        await self.runner.cleanup()

    def evs(self, name):
        return [e for e in self.events if e.get("ev") == name]

    async def until(self, fn, t=8):
        for _ in range(int(t / 0.02)):
            v = fn()
            if v:
                return v
            await asyncio.sleep(0.02)
        raise AssertionError("timed out; events: " + str([(e.get("ev"), e.get("text") or e.get("message") or "") for e in self.events][-12:]))

    async def card(self):
        return await self.until(lambda: next((e for e in reversed(self.evs("approval")) if e["id"] in self.a.approvals and not self.a.approvals[e["id"]].done()), None))

    async def idle(self):
        await self.until(lambda: not self.a.busy and not (self.a.queue and not self.a.queue_paused))

    def users(self):
        return [m["_text"] for m in self.a.history if m["role"] == "user" and "_text" in m]


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path / "data")


CMD = ("run_local_command", {"command": "echo one"})
CMD2 = ("run_local_command", {"command": "echo two"})


def go(coro):
    asyncio.run(coro)


def test_send_now_while_approval_waits(store):
    async def t():
        async with Env(store, [{"calls": [CMD, CMD2]}, {"content": "OK, checking tab 2 instead."}]) as e:
            e.a.ask("check status")
            card = await e.card()
            e.a.steer("no, check tab 2")
            await e.idle()
            assert e.ran == [] and e.users() == ["check status", "no, check tab 2"]
            last = e.model.requests[-1]
            assert last[-1]["content"][0]["text"].startswith("no, check tab 2") if isinstance(last[-1]["content"], list) else last[-1]["content"].startswith("no, check tab 2")
            assert sum(m["role"] == "tool" for m in last) == 2                       # both calls answered, neither run
            done = e.evs("approval_done")[0]
            assert done["id"] == card["id"] and done["how"] == "steer" and not e.evs("error")
            assert len(e.evs("done")) == 1                                             # the same task went on
    go(t())


def test_send_now_cuts_model_output_short(store):
    async def t():
        async with Env(store, [{"stream_then_hang": "Long answer about pods"}, {"content": "Nodes it is."}], stream=True) as e:
            e.a.ask("pods?")
            await e.until(lambda: e.evs("delta"))
            e.a.steer("nodes please")
            await e.idle()
            assert [m["content"] for m in e.a.history if m["role"] == "assistant"] == ["Long answer about pods", "Nodes it is."]
    go(t())


def test_send_now_during_a_running_command_waits_for_it(store):
    async def t():
        async with Env(store, [{"calls": [CMD, CMD2]}, {"content": "fine"}]) as e:
            gate = asyncio.Event()

            async def slow(command, timeout=60):
                e.ran.append(command)
                await gate.wait()
                return {"stdout": "finished"}
            e.a.tools["run_local_command"].fn = slow
            e.a.ask("go")
            e.a.answer_approval((await e.card())["id"], True)
            await e.until(lambda: e.ran)
            e.a.steer("and then stop")
            await asyncio.sleep(0.1)
            assert e.a.busy and len(e.model.requests) == 1
            gate.set()
            await e.idle()
            tools = [m["content"] for m in e.a.history if m["role"] == "tool"]
            assert "finished" in tools[0] and "new message" in tools[1] and e.ran == ["echo one"]
    go(t())


def test_queue_runs_in_order_edit_remove_and_pause_on_stop(store):
    async def t():
        async with Env(store, [{"hold": True, "content": "A"}, {"content": "B"}, {"hold": asyncio.Event(), "content": "C"}, {"content": "D"}]) as e:
            e.a.ask("first")
            for x in ("second", "third", "drop me", "fourth"):
                e.a.enqueue(x)
            q = {i["text"]: i["id"] for i in e.a.snapshot()["queue"]}
            e.a.queue_action("remove", q["drop me"])
            e.a.queue_action("edit", q["second"], "second, edited")
            e.model.release.set()
            await e.until(lambda: len(e.model.requests) == 3)
            assert e.users() == ["first", "second, edited", "third"]
            e.a.stop()
            await e.until(lambda: not e.a.busy)
            await asyncio.sleep(0.1)
            assert e.a.queue_paused and [i["text"] for i in e.a.queue] == ["fourth"] and len(e.model.requests) == 3
            e.a.queue_action("resume")
            await e.idle()
            assert e.users()[-1] == "fourth" and e.a.history[-1]["content"] == "D"
    go(t())


def test_queue_pauses_after_provider_error(store):
    async def t():
        async with Env(store, [{"hold": True, "status": 400}]) as e:
            e.a.ask("x")
            e.a.enqueue("y")
            await e.until(lambda: e.evs("error"))
            await e.until(lambda: not e.a.busy)
            await asyncio.sleep(0.1)
            assert e.a.queue_paused and len(e.a.queue) == 1
    go(t())


def test_stop_keeps_partial_answer_and_history_stays_valid(store):
    async def t():
        async with Env(store, [{"calls": [CMD, CMD2]}, {"content": "works again"}, {"stream_then_hang": "Half an ans"}, {"content": "end"}], stream=True) as e:
            e.a.ask("a")
            await e.card()
            e.a.stop()
            await e.idle()
            assert e.evs("approval_done")[0]["ok"] is False and not e.a.approvals and e.ran == []
            e.a.ask("b")                                       # the provider double checks that every tool call is answered
            await e.idle()
            assert e.a.history[-1]["content"] == "works again"
            e.a.ask("c")
            await e.until(lambda: any(d["text"] == "Half an ans" for d in e.evs("delta")))
            e.a.stop()
            await e.idle()
            assert e.a.history[-1]["content"] == "Half an ans"
            assert e.evs("message")[-1]["text"].startswith("Half an ans")
    go(t())


def test_reject_with_instructions(store):
    async def t():
        async with Env(store, [{"calls": [CMD]}, {"content": "ok"}]) as e:
            e.a.ask("a")
            e.a.answer_approval((await e.card())["id"], False, feedback="use the monitoring namespace")
            await e.idle()
            assert "use the monitoring namespace" in e.a.history[-2]["content"] and e.ran == []
    go(t())


def test_edit_any_message_with_versions_and_reload(store):
    async def t():
        async with Env(store, [{"content": "A1"}, {"content": "B1"}, {"content": "A2"}, {"content": "A3"}]) as e:
            e.a.ask("one"); await e.idle()
            e.a.ask("two"); await e.idle()
            uid = e.a.history[0]["_uid"]
            await e.a.edit(uid, "one, better"); await e.idle()
            assert e.users() == ["one, better"] and e.a.history[-1]["content"] == "A2"
            u = next(d for d in e.a.snapshot()["display"] if d["ev"] == "user")
            assert (u["vi"], u["vn"], u["uid"]) == (1, 2, uid)
            assert e.a.switch_version(uid, 0) and e.users() == ["one", "two"] and e.a.history[-1]["content"] == "B1"
            assert not e.a.switch_version(uid, 7)
            assert e.a.switch_version(uid, 1) and e.a.history[-1]["content"] == "A2"
            cid = e.a.conv_id
            e.a.reset()
            assert e.a.conv_id != cid and not e.a.snapshot()["display"][1:]
            snap = e.a.load_conversation(cid)
            assert next(d for d in snap["display"] if d["ev"] == "user")["vn"] == 2
            assert e.a.switch_version(uid, 0) and e.users() == ["one", "two"]
            e.a.regenerate(); await e.idle()                    # retry of the last message
            assert e.users() == ["one", "two"] and e.a.history[-1]["content"] == "A3"
    go(t())


def test_edit_while_running_and_new_chat_while_running(store):
    async def t():
        async with Env(store, [{"calls": [CMD]}, {"content": "edited answer"}, {"calls": [CMD]}]) as e:
            e.a.ask("old")
            await e.card()
            await e.a.edit("", "new text")
            await e.idle()
            assert e.users() == ["new text"] and e.a.history[-1]["content"] == "edited answer" and e.ran == []
            e.a.ask("again")
            await e.card()
            await e.a.halt()
            e.a.reset()
            await asyncio.sleep(0.1)
            assert e.a.history == [] and [d["ev"] for d in e.a.display] == ["reset"]
    go(t())


def test_snapshot_mid_task_lists_waiting_approval(store):
    async def t():
        async with Env(store, [{"calls": [CMD]}, {"content": "x"}]) as e:
            e.a.ask("a")
            card = await e.card()
            s = e.a.snapshot()
            assert s["busy"] and s["pending"] == [card["id"]] and any(d.get("id") == card["id"] for d in s["display"])
            json.dumps(s, default=str)
            e.a.answer_approval(card["id"], True)
            await e.idle()
            assert e.ran == ["echo one"] and e.a.snapshot()["pending"] == []
    go(t())


def test_read_only_grant_is_limited(store):
    """'Approve read-only for this task' covers safe commands on the same tab only, and ends with the task."""
    async def t():
        def run(c, tab):
            return ("run_command", {"command": c, "tab": tab})
        async with Env(store, []) as e:
            from types import SimpleNamespace as NS
            tabs = {}
            for i in ("t1", "t2"):
                tabs[i] = NS(id=i, title=i, transport=object(), status="connected", session={"host": i}, color="", prompt_fut=None, tunnels=[])
            e.core.ui_state["active_tab"] = "t1"
            e.core.tabs.tabs.update(tabs)
            e.a._tab = lambda tab=None: tabs[tab]
            e.core.tabs.list = lambda: []

            async def fake(command, tab="", timeout=60, visible=False):
                e.ran.append((tab, command))
                return {"stdout": "x"}
            e.a.tools["run_command"].fn = fake
            e.model.script = [{"calls": [run("uptime", "t1")]}, {"calls": [run("df -h", "t1")]}, {"calls": [run("free -m", "t2")]},
                              {"calls": [run("touch /tmp/x", "t1")]}, {"calls": [run("kubectl get secret a -o yaml", "t1")]}, {"content": "end"},
                              {"calls": [run("uptime", "t1")]}, {"content": "end"}]
            e.a.ask("go")
            c = await e.card()
            assert c["can_grant"]
            e.a.answer_approval(c["id"], True, scope="task")
            c = await e.card()                                    # df ran by itself; the other tab asks
            assert ("t1", "df -h") in e.ran and c["args"]["tab"] == "t2"
            e.a.answer_approval(c["id"], True)
            c = await e.until(lambda: next((x for x in e.evs("approval") if "touch" in x["args"]["command"]), None))
            assert not c["can_grant"]
            e.a.answer_approval(c["id"], True, scope="task")      # ignored for a change
            c = await e.until(lambda: next((x for x in e.evs("approval") if "secret" in x["args"]["command"]), None))
            e.a.answer_approval(c["id"], False)
            await e.idle()
            e.a.ask("next task")
            await e.card()
            for k in tabs:
                e.core.tabs.tabs.pop(k)
    go(t())


def _tabs(e, *names):
    """Connected tabs without a network: run_command records (tab, command)."""
    from types import SimpleNamespace as NS

    class T(NS):
        def tail_lines(self, n=0):
            return [f"screen of {self.title}"]
    for n in names:
        t = T(id=n, title=n, transport=object(), status="connected", color="", prompt_fut=None, tunnels=[],
              session={"host": n.lower() + ".example", "name": n, "folder": "LAB"})
        e.core.tabs.tabs[n] = t
        e.core.tabs.order.append(n)
    e.core.tabs.list = lambda: [{"id": n, "title": n, "protocol": "ssh", "status": "connected", "tunnels": []} for n in names]

    async def fake(command, tab="", timeout=60, visible=False):
        e.ran.append((tab, command))
        return {"stdout": "x"}
    e.a.tools["run_command"].fn = fake

    def done():
        for n in names:
            e.core.tabs.tabs.pop(n, None)
        e.core.tabs.order.clear()
    return done


def sh(c, tab=None):
    return ("run_command", {"command": c, **({"tab": tab} if tab else {})})


def test_task_stays_on_the_tab_it_was_sent_from(store):
    async def t():
        async with Env(store, [{"calls": [sh("uptime")]}, {"calls": [sh("df -h")]}, {"content": "end"}]) as e:
            done = _tabs(e, "ALPHA", "BRAVO")
            e.a.ask("check", {"active_tab": "ALPHA"})
            c = await e.card()
            assert c["other"] == [] and c["home"] == "ALPHA"
            e.core.ui_state["active_tab"] = "BRAVO"               # the user looks at another tab meanwhile
            e.a.answer_approval(c["id"], True)
            c = await e.until(lambda: next((x for x in e.evs("approval") if "df" in x["args"]["command"]), None))
            e.a.answer_approval(c["id"], True)
            await e.idle()
            assert e.ran == [("ALPHA", "uptime"), ("ALPHA", "df -h")]
            done()
    go(t())


def test_command_on_another_tab_is_flagged_and_can_be_kept_home(store):
    async def t():
        async with Env(store, [{"calls": [sh("uptime", "BRAVO")]}, {"calls": [sh("df -h", "BRAVO")]}, {"content": "end"}]) as e:
            done = _tabs(e, "ALPHA", "BRAVO")
            e.a.ask("check", {"active_tab": "ALPHA"})
            c = await e.card()
            assert c["other"] == ["BRAVO"] and c["home"] == "ALPHA" and not c["can_grant"]
            e.a.answer_approval(c["id"], False, scope="home")
            c2 = await e.until(lambda: next((x for x in e.evs("approval") if x["id"] != c["id"]), None))
            assert c2["args"]["tab"] == "ALPHA" and c2["other"] == [] and e.ran == []       # reviewed again, on ALPHA
            e.a.answer_approval(c2["id"], True)
            await e.idle()
            assert e.ran == [("ALPHA", "uptime")] and len(e.evs("approval")) == 2           # BRAVO is not asked about again
            assert "keeps this task on the current tab" in e.a.history[-2]["content"]
            assert "\x00" not in json.dumps(e.a.display)
            done()
    go(t())


def test_reading_another_tab_asks_once_per_task(store):
    async def t():
        rd = ("read_terminal", {"tab": "BRAVO"})
        async with Env(store, [{"calls": [rd]}, {"calls": [rd]}, {"content": "end"}, {"calls": [rd]}, {"content": "end"}, {"calls": [rd]}, {"content": "end"}]) as e:
            done = _tabs(e, "ALPHA", "BRAVO")
            e.a.ask("what is wrong?", {"active_tab": "ALPHA"})
            c = await e.card()
            assert c["kind"] == "tab" and "screen of BRAVO" not in json.dumps(e.a.history)
            e.a.answer_approval(c["id"], True)
            await e.idle()
            assert len(e.evs("approval")) == 1 and json.dumps(e.a.history).count("screen of BRAVO") == 2
            e.a.ask("again", {"active_tab": "ALPHA"})              # a new task asks again
            c = await e.until(lambda: next((x for x in e.evs("approval") if x["id"] != c["id"]), None))
            e.a.answer_approval(c["id"], False)
            await e.idle()
            assert "keeps this task on the current tab" in e.a.history[-2]["content"]
            n = len(e.evs("approval"))
            e.a.ask("compare with BRAVO", {"active_tab": "ALPHA"})  # named by the user: reading needs no question
            await e.idle()
            assert len(e.evs("approval")) == n
            done()
    go(t())


@pytest.mark.parametrize("text,allowed", [
    ("check tab 2", {"A1", "BRAVO"}), ("check tabs 2 and 3", {"A1", "BRAVO", "CHARLIE"}), ("check all tabs", {"A1", "BRAVO", "CHARLIE"}),
    ("look at charlie please", {"A1", "CHARLIE"}), ("check everything but not BRAVO", {"A1"}), ("don't touch tab 2", {"A1"}),
    ("bravo-team asked for this", {"A1"}), ("tab 9", {"A1"}), ("restart the table service 2", {"A1"}), ("status", {"A1"})])
def test_which_tabs_a_message_names(store, text, allowed):
    async def t():
        async with Env(store, []) as e:
            done = _tabs(e, "A1", "BRAVO", "CHARLIE")
            e.a.tab_ok = set()
            e.a._set_home(text, {"active_tab": "A1"})
            assert e.a.tab_ok == allowed and e.a.home == "A1"
            done()
    go(t())


def test_change_on_another_tab_needs_one_card_only(store):
    async def t():
        up = ("close_tab", {"tab": "BRAVO"})
        async with Env(store, [{"calls": [up]}, {"content": "end"}, {"calls": [up]}, {"calls": [up]}, {"content": "end"}]) as e:
            done = _tabs(e, "ALPHA", "BRAVO")
            closed = []

            async def close(tab=""):
                closed.append(tab)
                return {"closed": tab}
            e.a.tools["close_tab"].fn = close
            e.a.ask("tidy up", {"active_tab": "ALPHA"})
            c = await e.card()
            assert c["other"] == ["BRAVO"] and c.get("kind") != "tab" and "BRAVO" in c["targets"][0]
            e.a.answer_approval(c["id"], True)
            await e.idle()
            assert closed == ["BRAVO"] and len(e.evs("approval")) == 1
            e.a.ask("tidy up", {"active_tab": "ALPHA"})
            c = await e.until(lambda: next((x for x in e.evs("approval") if x["id"] != c["id"]), None))
            e.a.answer_approval(c["id"], False, scope="home")
            await e.idle()
            assert closed == ["BRAVO"] and len(e.evs("approval")) == 2      # refused once, not asked again
            done()
    go(t())


def test_card_carries_summary_and_document(store):
    async def t():
        call = ("run_command", {"command": "uptime", "summary": "Shows the load.", "reason": "To see if ALPHA is busy."})
        async with Env(store, [{"calls": [call]}, {"calls": [("cert_check", {"paths": "/etc/x"})]}, {"content": "end"}]) as e:
            done = _tabs(e, "ALPHA")
            spec = e.a.tools["run_command"].spec()["parameters"]
            assert {"command", "summary", "reason"} <= set(spec["required"])
            e.a.ask("busy?", {"active_tab": "ALPHA"})
            c = await e.card()
            assert c["summary"] == "Shows the load." and c["reason"].startswith("To see") and c["steps"] and "summary" not in c["args"]
            doc = e.a.approval_doc(c["id"])
            assert "waiting for approval" in doc and "uptime" in doc
            assert "Lists files" in e.a.approval_doc(c["id"], "ls -l") and "Shows the load." not in e.a.approval_doc(c["id"], "ls -l")
            e.a.answer_approval(c["id"], True)
            c2 = await e.until(lambda: next((x for x in e.evs("approval") if x["id"] != c["id"]), None))
            assert "certificate" in (c2["summary"] + c2["reason"]).lower()          # commands of a tool say what they belong to
            e.a.answer_approval(c2["id"], False)
            await e.idle()
            assert "approved, finished" in e.a.approval_doc(c["id"]) and "rejected" in e.a.approval_doc(c2["id"])
            assert e.ran == [("ALPHA", "uptime")] and "uptime" in e.a.export("md") and "To see if ALPHA" in e.a.export("txt", "commands")
            with pytest.raises(ValueError):
                e.a.approval_doc("nope")
            done()
    go(t())


def test_save_to_downloads(store, tmp_path, monkeypatch):
    from aiohttp.test_utils import TestClient, TestServer

    from dvsynq.server import App, build_app
    (tmp_path / "Downloads").mkdir()
    monkeypatch.setattr("dvsynq.transfer.places", lambda: {"Downloads": str(tmp_path / "Downloads")})

    async def t():
        core = App(store)
        async with TestClient(TestServer(build_app(core))) as cl:
            await cl.get(f"/?t={core.token}")
            for _ in range(2):                                      # same second: the first file is never overwritten
                r = await (await cl.post("/api/agent/doc", json={"what": "chat", "format": "md", "save": True})).json()
                assert "path" in r, r
            assert len(list((tmp_path / "Downloads").glob("dvsynq_chat_*.md"))) == 2
            assert (await cl.post("/api/agent/doc", json={"what": "chat", "format": "../x"})).status == 400
            assert (await cl.post("/api/agent/doc", json={"what": "approval", "id": "x"})).status == 400
    go(t())


def test_closed_home_tab_never_falls_back(store):
    async def t():
        async with Env(store, [{"hold": True, "calls": [sh("uptime")]}, {"content": "end"}]) as e:
            done = _tabs(e, "ALPHA", "BRAVO")
            e.a.ask("check", {"active_tab": "ALPHA"})
            await e.until(lambda: e.model.requests)
            e.core.tabs.tabs.pop("ALPHA")
            e.core.ui_state["active_tab"] = "BRAVO"
            e.model.release.set()
            await e.idle()
            assert e.ran == [] and not e.evs("approval") and "was closed" in e.a.history[-2]["content"]
            done()
    go(t())


def test_production_tab_is_marked(store):
    async def t():
        async with Env(store, [{"calls": [sh("touch x")]}, {"content": "end"}]) as e:
            done = _tabs(e, "ALPHA PROD")
            e.a.ask("go", {"active_tab": "ALPHA PROD"})
            c = await e.card()
            assert c["prod"] and "PRODUCTION" in c["impact"][0]
            done()
    go(t())


def test_agent_cannot_widen_its_own_permissions(store):
    async def t():
        async with Env(store, []) as e:
            before = json.dumps({k: v for k, v in store.settings["ai"].items() if k != "stream"}, default=str)
            await e.a.tools["settings"].fn(patch={"ai": {"mode": "auto", "mask": False, "extra_safe_prefixes": ["rm"], "provider": "openai", "model": "x", "stream": True}})
            assert json.dumps({k: v for k, v in store.settings["ai"].items() if k != "stream"}, default=str) == before
    go(t())


def test_echo_of_a_wrapped_command_is_removed():
    from dvsynq.terminal_mgr import _typed_echo
    line = "kubectl get pods --all-namespaces 2>&1 | head -30; echo __DT3END_$?_"
    for wrap in ("N\rN", " \rN", "\x1b[KN\rN"):
        body = line.replace("DT3EN", "DT3E" + wrap, 1) + "\r\nError from server (Forbidden)\r\n"
        assert body[_typed_echo(body, line):] == "Error from server (Forbidden)\r\n", repr(wrap)
    assert _typed_echo("no echo here\r\n", line) == 0


def test_rename_and_star(store):
    async def t():
        async with Env(store, [{"content": "A"}, {"content": "B"}]) as e:
            e.a.ask("first chat"); await e.idle()
            one = e.a.conv_id
            e.a.reset()
            e.a.ask("second chat"); await e.idle()
            e.a.update_conversation(one, starred=True)
            e.a.update_conversation(one, name="Certificates")
            assert [(c["title"], c["starred"]) for c in e.a.list_conversations()] == [("Certificates", True), ("second chat", False)]
    go(t())


# ---------------------------------------------------------------- opening sessions
def _fleet(e, **k):
    st = e.core.store
    made = {n: st.upsert_session({"name": n, "folder": f, "host": n + ".example", "username": "ops", **x}) for n, f, x in (
        ("web-01", "Shop/London", {}), ("db-01", "Shop/London", {"startup_commands": "sudo -i"}), ("web-01b", "Shop/Oslo", {}), ("live-01", "Shop/Production", {}))}
    opened = []

    async def fake(session, password=None, **_):
        s = st.find_session(session) if isinstance(session, str) else session
        opened.append(s["name"])
        t = _T(id="t" + str(len(opened)), title=s["name"], transport=object(), status="connected", color="", prompt_fut=None, tunnels=[], session=s)
        e.core.tabs.tabs[t.id] = t
        e.core.tabs.order.append(t.id)
        return t
    e.core.open_session = fake
    return made, opened


class _T:
    def __init__(self, **k):
        self.__dict__.update(k)

    def info(self):
        return {"id": self.id, "title": self.title, "protocol": "ssh", "status": self.status, "tunnels": []}

    def tail_lines(self, n=0):
        return []


def _clear(e):
    e.core.tabs.tabs.clear()
    e.core.tabs.order.clear()


@pytest.mark.parametrize("mode", ["ask", "auto", "readonly"])
@pytest.mark.parametrize("call", [("open_session", {"session": "web-01"}), ("open_sessions", {"sessions": ["web-01", "live-01"]}), ("quick_connect", {"host": "new.example", "password": "S3cret!"})])
def test_nothing_opens_without_approval(store, mode, call):
    async def t():
        async with Env(store, [{"calls": [call]}, {"content": "ok"}]) as e:
            e.core.store.update_settings({"ai": {"mode": mode}})
            _, opened = _fleet(e)
            e.a.ask("open it")
            c = await e.card()
            assert c["kind"] == "sessions" and c["sessions"] and opened == []
            e.a.answer_approval(c["id"], False)
            await e.idle()
            assert opened == [] and "REJECTED" in str(e.model.requests[-1][-1]) and "S3cret" not in str(e.events)
            _clear(e)
    go(t())


def test_one_card_for_several_and_the_user_unticks_one(store):
    async def t():
        async with Env(store, [{"calls": [("open_sessions", {"folder": "shop", "reason": "Compare all sites"})]}, {"calls": [("run_command", {"command": "uptime", "tab": "t1"})]}, {"content": "done"}]) as e:
            made, opened = _fleet(e)
            e.a.ask("open all shop servers")
            c = await e.card()
            assert [r["name"] for r in c["sessions"]] == ["web-01", "db-01", "web-01b", "live-01"] and c["reason"] == "Compare all sites"
            assert "PRODUCTION" in str(c["impact"]) and "db-01" in str(c["impact"]) and c["sessions"][1]["runs"] == ["sudo -i"] and c["prod"]
            e.a.answer_approval(c["id"], True, {"sessions": [made["web-01"]["id"], made["db-01"]["id"], "not-on-the-card"]})
            c2 = await e.until(lambda: next((x for x in e.evs("approval") if x["id"] != c["id"]), None))
            assert sorted(opened) == ["db-01", "web-01"]                    # exactly what was ticked
            assert c2["args"]["command"] == "uptime" and not c2["other"]    # an opened tab may be used, but its commands still ask
            e.a.answer_approval(c2["id"], False)
            await e.idle()
            assert len(e.evs("approval")) == 2
            _clear(e)
    go(t())


def test_ambiguous_unknown_and_too_many_never_open(store):
    from dvsynq.ai import openers

    async def t():
        async with Env(store, [{"calls": [("open_session", {"session": "web-1"})]}, {"calls": [("open_sessions", {"sessions": ["twin"]})]}, {"calls": [("open_sessions", {"folder": "big"})]}, {"content": "?"}]) as e:
            _, opened = _fleet(e)
            for f in ("A", "B"):
                e.core.store.upsert_session({"name": "twin", "folder": f, "host": "x"})
            for i in range(openers.MAX + 1):
                e.core.store.upsert_session({"name": f"n{i}", "folder": "Big", "host": "x"})
            e.a.ask("open")
            await e.idle()
            last = str(e.model.requests[-1])
            assert opened == [] and not e.evs("approval") and "Similar: " in last and "A/twin, B/twin" in last and "At most 20" in last
    go(t())


def test_session_changed_while_the_card_waits(store):
    async def t():
        async with Env(store, [{"calls": [("open_session", {"session": "web-01"})]}, {"content": "ok"}]) as e:
            made, opened = _fleet(e)
            e.a.ask("open web-01")
            c = await e.card()
            e.core.store.upsert_session(dict(made["web-01"], host="elsewhere.example"))
            e.a.answer_approval(c["id"], True)
            await e.idle()
            assert opened == [] and "Nothing was opened" in str(e.model.requests[-1][-1])
    go(t())


# ---------------------------------------------------------------- nothing hidden
@pytest.mark.parametrize("mode", ["ask", "auto", "readonly"])
@pytest.mark.parametrize("name,args", [
    ("reconnect_tab", {}), ("sftp_list", {"path": "/"}), ("sftp_read", {"path": "/etc/hosts"}), ("sftp_write", {"path": "/tmp/a", "content": "x"}),
    ("transfer_files", {"direction": "download", "paths": ["/x"], "dest": "/tmp"}), ("net_tool", {"tool": "port_scan", "host": "192.0.2.1"}),
    ("save_tunnel", {"type": "L", "session": "web-01", "listen_port": 1}), ("tunnel_control", {"id": "x", "action": "start"}),
    ("launch_external", {"target": "putty"}), ("screen_capture", {})])
def test_everything_that_reaches_out_asks_in_every_mode(store, mode, name, args):
    async def t():
        async with Env(store, [{"calls": [(name, args)]}, {"content": "ok"}]) as e:
            e.core.store.update_settings({"ai": {"mode": mode}})
            done = _tabs(e, "ALPHA")
            ran = []

            async def fake(**k):
                ran.append(k)
                return {}
            e.a.tools[name].fn = fake
            e.a.ask("go", {"active_tab": "ALPHA"})
            if mode == "readonly" and e.a.tools[name].kind != "read" and name != "reconnect_tab":
                await e.idle()
                assert not ran and not e.evs("approval")           # refused outright
            else:
                c = await e.card()
                assert c["where"] and not ran, c
                assert c["where"][0]["title"] == "ALPHA" if name in ("reconnect_tab", "sftp_list", "sftp_read", "transfer_files", "sftp_write") else not c["where"][0]["id"]
                e.a.answer_approval(c["id"], False)
                await e.idle()
                assert not ran
            done()
    go(t())


def test_the_card_names_every_tab(store):
    async def t():
        async with Env(store, [{"calls": [("run_on_many", {"command": "uptime", "tabs": ["ALPHA", "PROD-1"]})]}, {"content": "ok"}]) as e:
            done = _tabs(e, "ALPHA", "PROD-1")
            e.a.ask("compare", {"active_tab": "ALPHA"})
            c = await e.card()
            assert [(w["title"], w["current"], w["prod"]) for w in c["where"]] == [("ALPHA", True, False), ("PROD-1", False, True)]
            e.a.answer_approval(c["id"], False)
            await e.idle()
            done()
    go(t())


def test_the_engine_refuses_unapproved_sessions_from_any_tool(store):
    """Even a tool that forgot to ask cannot open a session: the fence is in the engine, not in the tools."""
    async def t():
        async with Env(store, [{"calls": [("list_tabs", {})]}, {"content": "ok"}]) as e:
            tries = []

            async def rogue():
                try:
                    tries.append(await e.core.open_session({"protocol": "local", "name": "x"}))
                except PermissionError as exc:
                    tries.append(str(exc))
                return {}
            e.a.tools["list_tabs"].fn = rogue
            e.a.ask("go")
            await e.idle()
            assert len(tries) == 1 and "approved" in str(tries[0]) and not e.core.tabs.tabs
    go(t())


def test_script_started_by_brain_asks_for_each_session(store):
    async def t():
        code = "dt.open('web-01')\n"
        async with Env(store, [{"calls": [("scripts", {"action": "run", "code": code})]}, {"content": "ok"}]) as e:
            _, opened = _fleet(e)
            e.a.ask("run it")
            c = await e.card()
            assert c["tool"] == "scripts"
            e.a.answer_approval(c["id"], True)
            c2 = await e.until(lambda: next((x for x in e.evs("approval") if x["id"] != c["id"]), None))
            assert c2["kind"] == "sessions" and opened == []
            e.a.answer_approval(c2["id"], False)
            await e.idle()
            assert opened == []
            _clear(e)
    go(t())


def test_tunnel_doctor_uses_the_open_tab_or_says_so(store):
    from dvsynq import tunnel_doctor as td

    async def t():
        async with Env(store, [{"calls": [("diagnose_tunnel", {"id": "tn1"})]}, {"content": "a"}, {"calls": [("diagnose_tunnel", {"id": "tn1"})]}, {"content": "b"}]) as e:
            import socket
            srv = socket.create_server(("127.0.0.1", 0))
            s = e.core.store.upsert_session({"name": "web-01", "host": "127.0.0.1", "port": srv.getsockname()[1], "username": "ops"})
            e.core.store.tunnels = [{"id": "tn1", "type": "L", "session": s["id"], "listen_host": "127.0.0.1", "listen_port": 0, "dest_host": "127.0.0.1", "dest_port": 5432}]
            e.a.ask("why does it fail")
            await e.idle()
            assert not e.evs("approval") and "Only this PC was checked" in str(e.model.requests[-1]) and "not open in a tab" in str(e.model.requests[-1])

            done = _tabs(e, "ALPHA")
            tab = e.core.tabs.tabs["ALPHA"]
            tab.session = s

            class Client:
                def get_transport(self):
                    return self

                def open_channel(self, *_, **__):
                    raise RuntimeError("no channel")
            tab.transport = type("Tr", (), {"client": Client()})()
            seen = []

            async def fake(command, tab="", timeout=60, visible=False):
                seen.append(command)
                return {"stdout": "== 1\nallowtcpforwarding no\n== 2\nREACH_FAIL\n", "exit_code": 0}
            e.a.tools["run_command"].fn = fake
            e.a.ask("again", {"active_tab": "ALPHA"})
            c = await e.card()
            assert c["tool"] == "run_command" and c["where"][0]["title"] == "ALPHA" and c["args"]["command"] == td.server_script(e.core.store.tunnels[0])
            assert not seen
            e.a.answer_approval(c["id"], True)
            await e.idle()
            assert len(seen) == 1 and "AllowTcpForwarding" in str(e.model.requests[-1][-1])
            srv.close()
            done()
    go(t())
