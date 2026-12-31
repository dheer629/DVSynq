"""Typing and pasting never wait for a server that reads nothing."""
import threading
import time

from dvsynq.transports import Transport


class T(Transport):
    def __init__(self):
        self.ended = []
        super().__init__({}, None, None, self.ended.append)
        self.got, self.go = [], threading.Event()

    def write(self, data):
        self.go.wait(10)
        if data == b"fail":
            raise OSError("gone")
        self.got.append(data)


def until(f):
    for _ in range(200):
        if f():
            return True
        time.sleep(0.01)
    return False


def test_order_and_no_waiting():
    t, a = T(), time.time()
    for i in range(500):
        t.send(b"%d," % i)
    t.send(b"x" * 100_000)
    assert time.time() - a < 0.5
    t.go.set()
    want = b"".join(b"%d," % i for i in range(500)) + b"x" * 100_000
    assert until(lambda: b"".join(t.got) == want)


def test_ctrl_c_drops_the_rest_of_a_paste():
    t = T()
    t.send(b"y" * 1_000_000)
    until(lambda: len(t._out) == 30)                      # one piece is on its way
    t.send(b"\x03")
    t.go.set()
    assert until(lambda: t.got[-1:] == [b"\x03"]) and len(t.got) == 2


def test_a_failure_ends_the_connection_once():
    t = T()
    t.go.set()
    t.send(b"fail")
    assert until(lambda: t.ended == ["write failed: gone"])
    t.closed = True
    t.send(b"more")
    assert until(lambda: not t._out_runs) and t.got == []
