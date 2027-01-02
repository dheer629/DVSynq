"""The box at the top: its list of settings must be the settings window, and what it learns stays small and on this PC."""
import asyncio
import json
import re
from pathlib import Path

import pytest

STATIC = Path(__file__).resolve().parent.parent / "dvsynq/static"


def test_every_setting_of_the_window_is_in_the_box():
    app, omni = ((STATIC / n).read_text(encoding="utf-8") for n in ("app.js", "omni.js"))
    save = app[app.index("async function saveSettings"):]
    save = save[:save.index("applySettings()")]
    window = set(re.findall(r'\b[vc]\("([sa]-[\w-]+)"\)', save))                     # what Save writes
    rows = re.findall(r'\["([sa]-[\w-]+)", "([^"]+)", "(g|t|h|ai)", "[^"]*"\]', omni)
    assert len(window) > 40 and window == {r[0] for r in rows}
    assert len({r[1] for r in rows}) == len(rows)


@pytest.fixture
def address(tmp_path):
    from dvsynq.__main__ import _free_port, start_server
    core, link, _loop, stop = start_server(_free_port(), str(tmp_path))
    yield link, tmp_path
    stop()


def test_what_the_box_learned(address):
    import aiohttp
    link, root = address

    async def go():
        async with aiohttp.ClientSession(cookie_jar=aiohttp.CookieJar(unsafe=True)) as s:
            base = link.split("/?")[0].rstrip("/")
            async with s.get(link) as r:
                assert r.status == 200

            async def post(d):
                async with s.post(base + "/api/box", json=d, headers={"Origin": base}) as r:
                    return r.status, await r.json()

            async def get():
                async with s.get(base + "/api/box") as r:
                    return (await r.json())["used"]
            assert await get() == {}
            assert (await post({"used": {"Action|logs": [3, 100]}}))[0] == 200 and await get() == {"Action|logs": [3, 100]}
            for bad in ({}, {"used": []}, {"used": {"a": 1}}, {"used": {"a": [1]}}, {"used": {"a": ["x", 2]}}, {"used": {"a": [True, 2]}}):
                status, d = await post(bad)
                assert status >= 400 or d.get("error"), bad
            assert await get() == {"Action|logs": [3, 100]}
            await post({"used": {"k" * 500 + str(n): [1, n] for n in range(900)}})
            used = await get()
            assert len(used) <= 300 and max(map(len, used)) <= 200
            await post({"used": {f"n{n}": [1, n] for n in range(900)}})
            assert len(await get()) == 300 and "n899" in await get() and "n1" not in await get()
            (root / "box.json").write_text("{half")
            assert await get() == {}
            await post({"used": {}})
            assert json.loads((root / "box.json").read_text()) == {}
    asyncio.run(go())
