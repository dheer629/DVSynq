"""Log analysis fixes found with real public logs (1.1.46)."""
import re

import pytest

from dvsynq import diagnosis, texttools
from dvsynq.ai import logtools as L


@pytest.mark.parametrize("line,level,minute", [
    ("03-17 16:13:46.764  2227  2794 E KeyguardUpdateMonitor: isSimPinSecure mSimDatas is null or empty", "ERROR", "03-17 16:13"),
    ("03-17 16:13:38.811  1702  2395 D WindowManager: failed to find token", "DEBUG", "03-17 16:13"),
    ("[Sun Dec 04 04:56:52 2005] [notice] jk2_init() Found child 8527 in scoreboard slot 10", "INFO", "Dec 04 04:56"),
    ("[Sun Dec 04 04:56:52 2005] [emerg] could not bind", "FATAL", "Dec 04 04:56"),
    ("17/06/09 20:10:40 INFO executor.Backend: Registered", "INFO", "17/06/09 20:10"),
    ("081109 214043 2561 WARN dfs.DataNode: Got exception", "WARN", "081109 2140"),
    ("20171223-22:15:29:606|Step_LSC|30002312|onStandStepChanged 3579", "OTHER", "20171223-22:15"),
    ("- 1117838570 2005.06.03 R02 2005-06-03-15.42.50.675872 R02 RAS KERNEL FATAL x", "FATAL", "2005-06-03-15.42"),
    ('192.0.2.7 - - [10/Oct/2026:13:55:36 +0000] "GET / HTTP/1.1" 502 157', "ERROR", "10/Oct/2026:13:55"),
    ('192.0.2.7 - - [10/Oct/2026:13:55:36 +0000] "GET / HTTP/1.1" 200 1502', "OTHER", "10/Oct/2026:13:55"),
    ("2026-01-01T10:00:00Z request done status=503", "ERROR", "2026-01-01T10:00"),
    ("Dec 10 06:55:46 web-gw-1 sshd[24500]: check pass; user unknown", "OTHER", "Dec 10 06:55"),
    ("E0312 10:15:00.123456 1 reflector.go:1] x", "ERROR", "E0312 10:15"),
])
def test_level_and_time(line, level, minute):
    assert L._level(line) == level and L._ts_bucket(line) == minute


def test_a_merged_trace_follows_the_calendar():
    def order(*lines):
        return [x["line"] for x in L.merge_trace([{"source": "a", "lines": list(lines)}])]
    assert order("Jul 01 00:00:05 b", "no time", "Jun 30 23:59:59 a") == ["Jun 30 23:59:59 a", "Jul 01 00:00:05 b", "no time"]
    assert order("2026-01-01 00:00:05 b", "2025-12-31 23:59 a") == ["2025-12-31 23:59 a", "2026-01-01 00:00:05 b"]
    assert order("Jul 01 00:00:05 b", "2026-06-30T23:59:58 a") == ["2026-06-30T23:59:58 a", "Jul 01 00:00:05 b"]


def test_the_same_problem_with_other_numbers_is_one_problem():
    text = "\n".join(f"081109 2140{n:02} 2561 WARN dfs.DataNode: Got exception while serving blk_{b} to /192.0.2.{n}:" for n, b in enumerate((-2918118818249673980, 5792489080791696128, 38865049064139660)))
    d = L.digest(text)
    assert d["distinct_problem_signatures"] == 1 and d["top_signatures"][0]["count"] == 3


@pytest.mark.parametrize("line,label", [
    ("sshd[1]: Failed password for invalid user admin from 192.0.2.9 port 38926 ssh2", "Failed sign-ins"),
    ("java.net.NoRouteToHostException: No Route to Host from web-gw-1", "Host not reachable"),
    ("curl: (6) Could not resolve host: api.example.net", "Name lookup failed"),
    ("read: Connection reset by peer", "Connection dropped"),
])
def test_local_diagnosis(line, label):
    assert label in [s["label"] for s in diagnosis.prepare(line, "")["signals"]]


def test_extract_errors_finds_connection_problems():
    lines = ["Connection timed out", "No route to host", "all good", "Connection reset by peer"]
    assert texttools.apply("extract_errors", "\n".join(lines)).split("\n") == [lines[0], lines[1], lines[3]]
    assert re.search("timed out", (texttools.ERR.pattern))
