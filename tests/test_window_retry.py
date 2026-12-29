"""A window that opens without its page: DVSynq loads the page again, and leaves a slow one alone."""
import time

from dvsynq import __main__ as m


class Win:
    def __init__(self, core, cure=True):
        self.core, self.cure, self.n = core, cure, 0

    def load_url(self, url):
        self.n += 1
        if self.cure:
            self.core.clients = [1]


class Core:
    clients = ()
    page_asked = 0


def go(monkeypatch, core, win, seconds, speed=20):
    real, t0 = time.time, time.time()
    monkeypatch.setattr(m.time, "time", lambda: t0 + (real() - t0) * speed)
    log = []
    monkeypatch.setattr(m, "_stage", log.append)
    monkeypatch.setattr(m, "_app_window", lambda url: log.append("fallback"))
    monkeypatch.setattr(m.sys, "platform", "linux")
    m._window_watchdog(core, "http://127.0.0.1:1/", 40, win)
    end = real() + seconds / speed + 1.5
    while real() < end and "fallback" not in log and not any("connected" in x for x in log):
        time.sleep(0.02)
    return log


def test_blank_window_is_loaded_again(monkeypatch):
    c = Core()
    w = Win(c)
    log = go(monkeypatch, c, w, 45)
    assert w.n == 1 and "has not asked" in log[0] and "connected" in log[-1], log


def test_a_slow_page_is_left_alone(monkeypatch):
    c = Core()
    c.page_asked = time.time() + 2
    w = Win(c, cure=False)
    log = go(monkeypatch, c, w, 45)
    assert w.n == 2 and "has not finished" in log[0] and int(log[0].split("after ")[1].split("s")[0]) >= 20 and log[-1] == "fallback", log


def test_other_window_is_offered_when_nothing_helps(monkeypatch):
    c = Core()
    w = Win(c, cure=False)
    log = go(monkeypatch, c, w, 45)
    assert 3 <= w.n <= 4 and log[-1] == "fallback", (w.n, log)
