"""Files on their way to a server or to this PC: never half a file under the real name."""
import io
import os
import stat

import pytest

from dvsynq import transfer as X


class Sftp:
    """The calls of paramiko's SFTP client on a folder of this PC."""

    def __init__(self, posix=True, uid=None):
        self.posix, self.uid = posix, uid

    lstat = staticmethod(os.lstat)
    remove = staticmethod(os.unlink)
    chmod = staticmethod(os.chmod)

    def stat(self, p):
        s = os.stat(p)
        return s if self.uid is None or not p.endswith(X.PART) else type("S", (), {"st_uid": self.uid, "st_gid": s.st_gid, "st_size": s.st_size, "st_mode": s.st_mode})()

    def open(self, p, m="r"):
        return io.open(p, m if "b" in m else m + "b")

    def rename(self, a, b):
        if os.path.exists(b):
            raise OSError("exists")
        os.rename(a, b)

    def posix_rename(self, a, b):
        if not self.posix:
            raise OSError("unsupported")
        os.replace(a, b)


def write(sf, path, data, size=X.BIG, broken=False):
    with X.landing(sf, str(path), size) as p:
        with sf.open(p, "wb") as f:
            f.write(data[:3] if broken else data)
        if broken:
            raise OSError("line cut")
    return p


@pytest.mark.parametrize("posix", [True, False])
def test_replaced_only_when_complete(tmp_path, posix):
    f = tmp_path / "a.conf"
    f.write_bytes(b"old")
    os.chmod(f, 0o640)
    with pytest.raises(OSError):
        write(Sftp(posix), f, b"new text", broken=True)
    assert f.read_bytes() == b"old" and os.listdir(tmp_path) == ["a.conf"]
    write(Sftp(posix), f, b"new text")
    assert f.read_bytes() == b"new text" and os.listdir(tmp_path) == ["a.conf"]
    if os.name != "nt":
        assert stat.S_IMODE(f.stat().st_mode) == 0o640


def test_when_it_goes_straight_into_the_file(tmp_path):
    small = tmp_path / "small"
    assert write(Sftp(), small, b"x", size=1) == str(small)                # new and small
    other = tmp_path / "other"
    other.write_bytes(b"old")
    assert write(Sftp(uid=99999), other, b"new") == str(other)             # a file of another user keeps its owner
    assert other.read_bytes() == b"new" and not [n for n in os.listdir(tmp_path) if n.endswith(X.PART)]


@pytest.mark.skipif(os.name == "nt", reason="links")
def test_a_link_stays_a_link(tmp_path):
    (tmp_path / "real").write_bytes(b"old")
    os.symlink(tmp_path / "real", tmp_path / "link")
    write(Sftp(), tmp_path / "link", b"new")
    assert os.path.islink(tmp_path / "link") and (tmp_path / "real").read_bytes() == b"new"


def test_download_keeps_the_old_file(tmp_path):
    class Sf:
        def get(self, remote, local, callback=None):
            with open(local, "wb") as f:
                f.write(b"hal")
            if remote == "cut":
                raise OSError("line cut")
    r = X.Remote(None, Sf())
    f = tmp_path / "x"
    f.write_bytes(b"old")
    with pytest.raises(OSError):
        r.get("cut", str(f))
    assert f.read_bytes() == b"old" and os.listdir(tmp_path) == ["x"]
    assert r.get("ok", str(f)) == 3 and f.read_bytes() == b"hal"
