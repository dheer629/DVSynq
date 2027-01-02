"""Lines and times of a log file (logline.py) and the times that go to the window (outbox.py)."""
import re
import time

import pytest

from dvsynq.logline import Lines, stamp, zone
from dvsynq.outbox import times_of


def lines(text, cols=80, step=0):
    """step: the text arrives in pieces of this length, as it does from a network."""
    x, out = Lines(), []
    for i in range(0, len(text), step or len(text)):
        out += x.feed(text[i:i + (step or len(text))], 1.0, cols)
    return out + ([r] if (r := x.rest()) else [])


@pytest.mark.parametrize("text, want", [
    ("one\r\ntwo\r\n", ["one", "two"]),
    ("one\n\r\ntwo", ["one", "", "two"]),
    ("$ echo helo\b \bllo\r\n", ["$ echo helllo"]),
    ("10%\r50%\r100%\r\n", ["100%"]),
    ("longer text\rab\r\n", ["abnger text"]),
    ("longer text\rab\x1b[K\r\n", ["ab"]),
    ("\x1b[1;32mok\x1b[0m \x1b]0;a title\x07done\r\n", ["ok done"]),
    ("$ lss\x1b[D\x1b[P -l\r\n", ["$ ls -l"]),
    ("$ l x\x1b[3D\x1b[1@s\r\n", ["$ sl x"]),
    ("col\x1b[10Gten\r\n", ["col      ten"]),
    ("\x1b[H\x1b[2Jafter clear\r\n", ["after clear"]),
    ("tab\there\r\n", ["tab\there"]),
    ("no end", ["no end"]),
])
def test_what_stands_on_the_screen(text, want):
    assert lines(text) == want


def test_a_long_command_that_the_shell_wraps():
    # readline at the right edge: the character of the next row, or a blank, and back to the left
    cmd = "$ " + "abcdefgh " * 20 + "END"
    sent = "".join(cmd[i:i + 20] + (" \r" if len(cmd) > i + 20 else "") for i in range(0, len(cmd), 20))
    assert lines(sent + "\r\n", cols=20) == [cmd]


def test_programs_that_use_the_whole_screen():
    x = Lines()
    assert x.feed("$ vi a\r\n\x1b[?1049h~\r\n~\r\n", 100.0) == ["$ vi a"]
    assert x.feed("more ~\r\n", 105.0) == []
    assert x.feed("x\x1b[?1049l$ ls\r\n", 190.0) == ["(a program used the whole screen for 1 min 30 s: not in the log)", "$ ls"]


def test_any_cut_gives_the_same_lines_for_plain_output():
    text = "".join(f"line {i} of the output\r\n" for i in range(40)) + "10%\r20%\r30%\r\nend"
    for n in (1, 2, 3, 7, 50):
        assert lines(text, step=n) == lines(text)


def test_a_line_without_end_does_not_fill_the_memory():
    x, out = Lines(), []
    for _ in range(50):
        out += x.feed("y" * 20_000, 1.0)
    assert len(x.buf) <= 220_000 and sum(map(len, out)) + len(x.rest()) == 1_000_000


def test_speed():
    t = time.perf_counter()
    assert len(lines("a\rb\x1b[K" + "y" * 70 + "\r\n" + ("x" * 78 + "\r\n") * 100_000)) == 100_001
    assert time.perf_counter() - t < 3


def test_stamps():
    t = 1798880425.1239
    assert re.fullmatch(r"\[\d{4}-\d\d-\d\d \d\d:\d\d:\d\d\] ", stamp(t))
    assert stamp(t, utc=True) == "[2027-01-02 09:00:25Z] " and stamp(t, True, True) == "[2027-01-02T09:00:25.123Z] "
    assert re.fullmatch(r"\[\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.123[+-]\d\d:\d\d\] ", stamp(t, True))
    assert re.fullmatch(r"UTC[+-]\d\d:\d\d", zone(t)) and zone(t, True) == "UTC"


def test_times_for_the_window_count_like_javascript():
    assert times_of(["ab", "c", "\U0001f600é", ""], [1.0, 1.0004, 2.5, 2.5]) == [[1000, 3], [2500, 3]]
