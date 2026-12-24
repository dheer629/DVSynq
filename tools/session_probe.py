"""Exercise DVSynq terminal sessions against a disposable loopback lab only."""
import argparse
import asyncio
import json
import platform
import secrets
import tempfile
import time
from pathlib import Path

import psutil

from dvsynq import __version__
from dvsynq.config import Store
from dvsynq.server import App
from dvsynq.testing import TestSSHServer


async def probe(count, seconds, interval, output):
    if not 1 <= count <= 100 or not 0 <= seconds <= 259200 or not 1 <= interval <= 300:
        raise ValueError("Use 1–100 sessions, 0–259200 seconds and 1–300 seconds per interval")
    process = psutil.Process()
    with tempfile.TemporaryDirectory() as temp, output.open("x", encoding="utf-8") as log:
        def record(**data):
            row = dict(time=time.time(), version=__version__, platform=platform.system(),
                       rss_mb=round(process.memory_info().rss / 2**20, 1),
                       threads=process.num_threads(), **data)
            print(json.dumps(row), file=log, flush=True)
            print(row, flush=True)

        app = App(Store(Path(temp)))
        password = secrets.token_urlsafe(32)
        server = TestSSHServer(pw=password, allow_forward=False)
        tabs = []

        async def connect(index):
            tab = await app.open_session(dict(name=f"Lab-{index}", protocol="ssh",
                                              host="127.0.0.1", port=server.port,
                                              username="tester", auth="password"), password=password)
            if tab.status != "connected":
                raise RuntimeError(f"Tab {index} failed to connect")
            return tab

        async def ping(tab, number):
            before = tab.stream_end
            marker = f"CHECK_{number}_{tab.id}"
            started = time.monotonic()
            app.tabs.write(tab, f"echo {marker}\r")
            await app.tabs.wait_for(tab, rf"^{marker}\r?$", timeout=15, since=before)
            return time.monotonic() - started

        await app.startup()
        try:
            start = time.monotonic()
            for batch in range(0, count, 5):
                tabs.extend(await asyncio.gather(*(connect(i) for i in range(batch, min(batch+5, count)))))
            if len({t.id for t in tabs}) != count:
                raise RuntimeError("Duplicate terminal identities")
            ready = time.monotonic()
            record(event="connected", sessions=count, startup_s=round(ready-start, 2))
            cycle = 0
            while True:
                cycle += 1
                times = sorted(await asyncio.gather(*(ping(tab, cycle) for tab in tabs)))
                if any(t.status != "connected" for t in tabs):
                    raise RuntimeError("Lost a session")
                elapsed = time.monotonic() - ready
                record(event="sample", cycle=cycle, sessions=count, elapsed_s=round(elapsed, 2),
                       p95_ms=round(times[(95*count-1)//100]*1000, 1), max_ms=round(times[-1]*1000, 1))
                if elapsed >= seconds:
                    break
                await asyncio.sleep(min(interval, seconds-elapsed))
        except BaseException as error:
            record(event="failed", reason=type(error).__name__)
            raise
        finally:
            # Allow the fixture to acknowledge exit before closing SSH transports.
            for tab in tabs:
                if tab.status == "connected":
                    app.tabs.write(tab, "exit\r")
            for _ in range(50):
                if all(t.status != "connected" for t in tabs):
                    break
                await asyncio.sleep(.1)
            await app.shutdown()
            app.history.close()
            server.close()
        record(event="completed", probes=cycle*count, sessions=count, duration_s=round(elapsed, 2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sessions", type=int, default=50)
    parser.add_argument("--seconds", type=int, default=60)
    parser.add_argument("--interval", type=int, default=10)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    asyncio.run(probe(args.sessions, args.seconds, args.interval, args.output))
