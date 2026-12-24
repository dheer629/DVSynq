"""Defects found by the complete end-to-end test of 1.1.40, each with the test that keeps it fixed."""
import asyncio
import json

import pytest
from aiohttp.test_utils import TestClient, TestServer

from dvsynq.config import Store


@pytest.fixture()
def store(tmp_path):
    return Store(tmp_path)


def go(coro):
    return asyncio.run(asyncio.wait_for(coro, 60))


PROXY = {"type": "http", "host": "px", "port": 3128, "username": "u", "password": "Pr0xy-Secret"}


def test_proxy_password_is_encrypted_hidden_and_kept(store):
    s = store.upsert_session({"name": "a", "host": "h", "proxy": dict(PROXY)})
    disk = "".join(f.read_text("utf-8", "ignore") for f in store.root.rglob("*") if f.is_file())
    assert "Pr0xy-Secret" not in disk
    assert Store(store.root).find_session("a")["proxy"]["password"] == "Pr0xy-Secret"          # after a restart
    pub = store.public_sessions()["sessions"][0]
    assert "password" not in pub["proxy"] and pub["proxy"]["has_password"]
    pub.pop("has_password")
    assert store.upsert_session({**pub, "notes": "edited"})["proxy"]["password"] == "Pr0xy-Secret"   # saved again without typing it
    pub = store.public_sessions()["sessions"][0]
    other = store.upsert_session({**pub, "proxy": {**pub["proxy"], "username": "someone-else"}})
    assert not other["proxy"].get("password")                                         # it belongs to the old user name
    store.delete_session(s["id"])
    assert not store.secrets.has("proxypw:" + s["id"])


def test_readable_proxy_password_of_older_versions_is_encrypted_at_start(tmp_path):
    st = Store(tmp_path)
    st.upsert_session({"name": "old", "host": "h"})
    f = tmp_path / "sessions.json"
    d = json.loads(f.read_text("utf-8"))
    d["sessions"][0]["proxy"] = dict(PROXY)
    f.write_text(json.dumps(d), "utf-8")
    assert Store(tmp_path).find_session("old")["proxy"]["password"] == "Pr0xy-Secret"
    assert "Pr0xy-Secret" not in f.read_text("utf-8")


def test_two_starts_in_one_browser(store):
    """Cookies are shared by all ports of 127.0.0.1: an old or foreign one must not lock the right link out."""
    from dvsynq.server import App, build_app

    async def t():
        core = App(store)
        async with TestClient(TestServer(build_app(core))) as c:
            old = {"Cookie": f"dt_token=old; dvsynq_token_{c.port}=wrong"}
            assert (await c.get("/api/state", headers=old)).status == 403
            r = await c.get(f"/?t={core.token}", headers=old)
            assert r.status == 200 and f"dvsynq_token_{c.port}" in r.cookies
    go(t())


def test_own_patterns_count_everywhere(store):
    from dvsynq.ai.policy import classify
    from dvsynq.server import App
    App(store)
    assert classify("nuke-it now") == "normal"
    store.update_settings({"ai": {"extra_dangerous_patterns": ["nuke-it", "("], "extra_safe_prefixes": ["mytool status"]}})
    assert classify("nuke-it now") == "dangerous" and classify("mytool status") == "safe" and classify("rm -rf /") == "dangerous"


def test_a_partial_change_by_the_ai_keeps_the_rest(store):
    from dvsynq.server import App

    async def t():
        core = App(store)
        await core.startup()
        s = store.upsert_session({"name": "web", "host": "h", "folder": "Shop", "username": "ops", "save_password": True, "proxy": dict(PROXY),
                                  "tunnels": [{"type": "L", "listen_port": 1, "dest_host": "d", "dest_port": 2}]}, "pw")
        out = await core.agent.tools["save_session"].fn(session={"id": s["id"], "host": "h2"})
        n = store.find_session("web")
        assert (n["host"], n["folder"], n["username"], len(n["tunnels"]), n["proxy"]["password"]) == ("h2", "Shop", "ops", 1, "Pr0xy-Secret")
        assert store.session_password(s["id"]) == "pw" and "Pr0xy-Secret" not in json.dumps(out)
        assert "Pr0xy-Secret" not in json.dumps(await core.agent.tools["get_session"].fn(session="web"))
    go(t())


def test_mobaxterm_line_with_a_space():
    from dvsynq.importers import import_mobaxterm
    for eq in ("=", "= "):
        r = import_mobaxterm(f"[Bookmarks]\nSubRep=Lab\\Web\nweb{eq}#109#0%192.0.2.21%2201%ops%%-1\n")
        assert [(x["name"], x["host"], x["port"], x["username"], x["folder"]) for x in r] == [("web", "192.0.2.21", 2201, "ops", "Lab/Web")]


def test_tool_names_are_unique(store):
    import re
    from pathlib import Path

    import dvsynq.ai.agent as mod
    names = re.findall(r'^        add\("([a-z_0-9]+)"', Path(mod.__file__).read_text("utf-8"), re.M)
    assert len(names) == len(set(names)) > 70


def test_script_log_is_returned(store):
    from dvsynq.server import App

    async def t():
        core = App(store)
        await core.startup()
        rid = core.scripts.start(None, "dt.log('answer', 42)\nprint('printed')")
        r = await core.scripts.wait(rid, 20)
        assert r["log"] == "answer 42" and "printed" in r["output"]
    go(t())


def test_shown_commands_refuse_injection():
    from dvsynq.nettools import shown_command
    assert "192.0.2.1" in shown_command("ping", "192.0.2.1")
    for bad in ("a; id", "a && id", "$(id)", "-f", "a b", ""):
        with pytest.raises(ValueError):
            shown_command("ping", bad)


@pytest.mark.parametrize("late,code,want", [(0.3, 1, "remote shell exited (1)"), (0, 0, "remote shell exited (0)"), (0, -1, "connection closed without an exit code")])
def test_exit_code_that_arrives_after_the_output(late, code, want):
    """The server may send it a moment later. "Close only on clean exit" closed the tab of a failed shell then."""
    import threading

    from dvsynq.transports import SSHTransport

    class Chan:
        status_event, exit_status = threading.Event(), -1

        def recv(self, _n):
            def done():
                self.exit_status = code
                self.status_event.set()
            threading.Timer(late, done).start()
            return b""
    t = SSHTransport.__new__(SSHTransport)
    t.chan, seen = Chan(), []
    t._fire_close = seen.append
    t._reader()
    assert seen == [want]


def test_every_scenario_has_a_test_case_line():
    """tests/test_cases.txt is the published list of test cases; the report tool also checks it against a real run."""
    import re
    from pathlib import Path
    here = Path(__file__).parent
    n = 0
    for line in (here / "test_cases.txt").read_text("utf-8").splitlines():
        if line and line[0] not in "#[":
            suite, start, steps = line.split("|", 2)
            src = (here / "e2e" / f"{suite}_sweep.py").read_text("utf-8")
            assert steps and (start in src or start.startswith("Theme gallery")), line
            n += 1
    src = (here / "e2e" / "complete_sweep.py").read_text("utf-8")
    lines = (here / "test_cases.txt").read_text("utf-8")
    for title in re.findall(r'await step\("([^"]+)"', src):
        assert any(title.startswith(x.split("|")[1]) for x in lines.splitlines() if x.startswith("complete|")), title
    assert n > 280


def test_a_tab_closed_while_connecting_leaves_nothing_behind(store, monkeypatch):
    """The connection finished without its tab: it stayed open, and the window showed a tab that could not be closed."""
    import time

    import dvsynq.terminal_mgr as tm
    from dvsynq.server import App
    made = []

    class Slow:
        def __init__(self, *a, cols=80, rows=24, **k):
            self.cols, self.rows, self.closed, self.reading = cols, rows, False, False
            made.append(self)

        def connect(self):
            time.sleep(0.4)

        def start_reader(self):
            self.reading = True

        def resize(self, *a):
            pass

        def close(self):
            self.closed = True
    monkeypatch.setitem(tm.TRANSPORTS, "telnet", Slow)

    async def t():
        core = App(store)
        await core.startup()
        ev = []
        core.tabs._emit = core.emit = ev.append
        job = asyncio.ensure_future(core.tabs.open({"name": "slow", "protocol": "telnet", "host": "h"}))
        while not made:
            await asyncio.sleep(0.02)
        tab = next(iter(core.tabs.tabs.values()))
        core.tabs.close(tab)
        made[0].closed = False                             # what counts is the state after the connection is up
        n = len(ev)
        await asyncio.wait_for(asyncio.gather(job, return_exceptions=True), 5)
        await asyncio.sleep(0.6)
        assert made[0].closed and not made[0].reading and not core.tabs.tabs
        assert not [e for e in ev[n:] if e.get("t") == "tab"], "the closed tab came back"
    go(t())


@pytest.mark.skipif(__import__("os").name == "nt", reason="uses /bin/sh")
@pytest.mark.parametrize("how", ["close", "exit"])
def test_collect_does_not_wait_for_a_tab_that_is_gone(store, how):
    import time

    from dvsynq.server import App

    async def t():
        core = App(store)
        await core.startup()
        tabs = [await core.tabs.open({"name": n, "protocol": "local", "shell": "/bin/sh"}) for n in "ab"]
        a, b = tabs
        core.tabs.write(a, "ROLE=a\r")
        core.tabs.write(b, "ROLE=b\r")
        await asyncio.sleep(0.3)
        t0 = time.time()
        job = asyncio.ensure_future(core.multirun([a.id, b.id], "sleep 1; [ $ROLE = a ] && exit 3; echo DONE_$((1+1))", 30))
        await asyncio.sleep(0.4)
        if how == "close":
            core.tabs.close(a)
        r = (await job)["results"]
        assert time.time() - t0 < 10
        assert r[0]["error"] and "clos" in r[0]["stderr"] and "DONE_2" in r[1]["stdout"], r
        core.tabs.close(b)
    go(t())


def test_console_question_with_an_attached_file(store, tmp_path, monkeypatch, capsys):
    """dvsynq ask --attach always crashed: a variable hid the function that colours the text."""
    import argparse

    from dvsynq import cli
    store.update_settings({"ai": {"provider": "custom", "base_url": "http://127.0.0.1:9/v1"}})
    f = tmp_path / "app.log"
    f.write_text("ERROR x")
    h, _, atts = cli._brain(argparse.Namespace(data_dir=str(store.root), provider=None, session=None, attach=[str(f)], yes=False, mode=None))
    h.close()
    assert len(atts) == 1 and "attached app.log" in capsys.readouterr().out
