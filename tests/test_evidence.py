"""Synthetic boundary cases for the offline evidence reader, never actual run evidence."""
import pytest

from tools.check_evidence import validate
from dvsynq import __version__
from dvsynq.config import PROVIDERS


def test_qualification_boundaries():
    meta = {"platform": "Windows", "version": __version__}
    live = dict(meta, live=True, results={p: "passed" for p in PROVIDERS},
                browser_accounts=["azure", "gemini", "openai"], explicit_proxy=True)
    run = [dict(meta, sessions=100, event="connected")]
    run.extend(dict(meta, sessions=100, event="sample", cycle=i, elapsed_s=i * 300,
                    rss_mb=120, max_ms=1200, p95_ms=900) for i in range(1, 289))
    run.append(dict(meta, sessions=100, event="completed", probes=28800, duration_s=86400))
    assert validate(live, run)["probes"] == 28800
    for change in (dict(live=False), dict(results={}), dict(explicit_proxy=False),
                   dict(browser_accounts=[]), dict(platform="Linux"), dict(version="0")):
        with pytest.raises(ValueError):
            validate({**live, **change}, run)
    for invalid in (run[:-1], run[:7] + run[8:], run[:-1] + [dict(run[-1], probes=0)],
                    run[:-2] + [dict(run[-2], elapsed_s=86399), dict(run[-1], duration_s=86399)]):
        with pytest.raises(ValueError):
            validate(live, invalid)
