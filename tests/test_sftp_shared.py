"""Many threads on one SFTP connection: every one gets its own answers, and every byte is right."""
import hashlib
import os
import threading
import time

import paramiko
import pytest

from dvsynq.sftp import SharedSFTP
from dvsynq.testing import TestSSHServer


@pytest.fixture
def link(tmp_path):
    s = TestSSHServer()
    t = paramiko.Transport(("127.0.0.1", s.port))
    t.connect(username="tester", password="secret")
    yield t
    t.close()
    s.close()


def test_everybody_gets_the_own_answer(link, tmp_path):
    sf, wrong, done = SharedSFTP.from_transport(link), [], []
    for i in range(12):
        d = tmp_path / f"d{i}"
        d.mkdir()
        for j in range(i + 1):
            (d / f"f{j}").write_text("x" * (i + 1))
    big = os.urandom(3_000_000)
    (tmp_path / "big").write_bytes(big)

    def look(i):
        d = str(tmp_path / f"d{i}")
        for _ in range(25):
            if len(sf.listdir(d)) != i + 1 or sf.normalize(d) != os.path.realpath(d) or sf.stat(f"{d}/f0").st_size != i + 1:
                wrong.append(i)
            try:
                sf.stat(d + "/none")
                wrong.append("no error")
            except IOError:
                pass
        done.append(i)

    def get(i):
        for k in range(3):
            sf.get(str(tmp_path / "big"), str(tmp_path / f"out{i}{k}"))
            if (tmp_path / f"out{i}{k}").read_bytes() != big:
                wrong.append("get")
        done.append(i)

    def put(i):
        with sf.open(str(tmp_path / f"up{i}"), "wb") as f:
            f.set_pipelined(True)
            for k in range(0, len(big), 65536):
                f.write(big[k:k + 65536])
        done.append(i)
    ts = [threading.Thread(target=look, args=(i,), daemon=True) for i in range(12)] + [threading.Thread(target=get, args=(20 + i,), daemon=True) for i in range(3)] \
        + [threading.Thread(target=put, args=(30 + i,), daemon=True) for i in range(3)]
    for t in ts:
        t.start()
    end = time.time() + 60
    for t in ts:
        t.join(max(0.1, end - time.time()))
    assert len(done) == 18 and not wrong, (sorted(done), wrong[:5])
    for i in range(3):
        for _ in range(100):
            if (tmp_path / f"up{30 + i}").stat().st_size == len(big):
                break
            time.sleep(0.05)
        assert hashlib.sha256((tmp_path / f"up{30 + i}").read_bytes()).digest() == hashlib.sha256(big).digest()


def test_a_lost_connection_ends_all_waiting(link, tmp_path):
    sf, said = SharedSFTP.from_transport(link), []

    def ask():
        try:
            while True:
                sf.listdir(str(tmp_path))
        except Exception as e:                              # noqa: BLE001
            said.append(e)
    ts = [threading.Thread(target=ask, daemon=True) for _ in range(6)]
    for t in ts:
        t.start()
    time.sleep(0.3)
    link.close()
    for t in ts:
        t.join(10)
    assert len(said) == 6 and sf.sock.closed
