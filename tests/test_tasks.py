import asyncio
import gc
import logging

from dvsynq import tasks


def test_background_work_is_not_dropped_and_its_error_is_written(caplog):
    done, others = [], set(tasks._running)               # left over from loops of other tests

    async def job(i):
        await asyncio.sleep(0.02)
        done.append(i)
        if i == 3:
            raise ValueError("no route")

    async def main():
        for i in range(20):
            tasks.background(job(i))
        gc.collect()
        assert len(tasks._running - others) == 20
        await asyncio.sleep(0.1)
    with caplog.at_level(logging.ERROR, "dvsynq"):
        asyncio.run(main())
    assert sorted(done) == list(range(20)) and not tasks._running - others
    assert [r.getMessage() for r in caplog.records] == ["background work failed: ValueError: no route"]
