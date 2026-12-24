"""Exports go where the user says, never over an existing file without a question, and never into a program or script."""
import pytest

from dvsynq import save_out as O

F = [("a b/../c", "log", b"DATA")]


@pytest.fixture(autouse=True)
def downloads(tmp_path, monkeypatch):
    (tmp_path / "Downloads").mkdir()
    monkeypatch.setattr("dvsynq.transfer.places", lambda: {"Downloads": str(tmp_path / "Downloads")})


def test_new_files_never_overwrite(tmp_path):
    a = O.save(F) + O.save(F) + O.save(F * 2, {"mode": "folder", "path": str(tmp_path)})
    assert len(set(a)) == 4 and all(".." not in p for p in a) and a[0].startswith(str(tmp_path / "Downloads"))


def test_chosen_file_asks_before_replacing(tmp_path):
    p = tmp_path / "x.log"
    assert O.save(F, {"mode": "file", "path": str(p)}) == [str(p)]
    with pytest.raises(O.Exists):
        O.save(F, {"mode": "file", "path": str(p)})
    O.save([("n", "log", b"NEW")], {"mode": "file", "path": f'"{p}"', "replace": True})
    assert p.read_bytes() == b"NEW"
    assert O.save(F, {"mode": "file", "path": str(tmp_path / "noext")}) == [str(tmp_path / "noext.log")]


@pytest.mark.parametrize("name", ["run.ps1", "x.bat", "a.exe", "profile.yaml", "id_rsa.pem"])
@pytest.mark.parametrize("mode", ["file", "append"])
def test_not_into_programs(tmp_path, name, mode):
    with pytest.raises(ValueError):
        O.save(F, {"mode": mode, "path": str(tmp_path / name)}, "text")
    assert not (tmp_path / name).exists()


@pytest.mark.parametrize("to", [{"mode": "file", "path": ""}, {"mode": "file", "path": "rel.log"}, {"mode": "file", "path": "/nope/dir/x.log"}, {"mode": "folder", "path": "/nope"}, {"mode": "folder"}, {"mode": "x"}])
def test_clear_errors(to):
    with pytest.raises(ValueError):
        O.save(F, to)


def test_append_keeps_the_file_and_its_encoding(tmp_path):
    p = tmp_path / "shift.log"
    p.write_bytes("start ü".encode())
    O.save([], {"mode": "append", "path": str(p)}, "one\n")
    O.save([], {"mode": "append", "path": str(p)}, "two\n")
    assert p.read_text(encoding="utf-8").splitlines() == ["start ü", "one", "two"]
    u = tmp_path / "ps.log"                                  # Windows PowerShell 5 writes UTF-16
    u.write_bytes("alt\n".encode("utf-16"))
    O.append(u, "neu ü\n")
    assert u.read_text(encoding="utf-16").splitlines() == ["alt", "neu ü"]
    b = tmp_path / "bin.log"
    b.write_bytes(b"\x01\x00\x02")
    with pytest.raises(ValueError):
        O.append(b, "x")
    O.append(tmp_path / "new.log", "first\n")
    assert (tmp_path / "new.log").read_text().strip() == "first"


def test_terminals_one_or_many():
    items = [{"title": "web-01", "host": "ops@h", "text": "A\nB"}, {"title": "web-01", "host": "", "text": "C"}]
    one, many = O.terminals(items), O.terminals(items, "txt", True, False)
    assert len(one) == 1 and one[0][2].count(b"web-01") == 2 and b"\r\n" in one[0][2]
    assert [x[2] for x in many] == [b"A\r\nB\r\n", b"C\r\n"] and {x[1] for x in many} == {"txt"}
    for bad in (([], "log"), (items, "exe")):
        with pytest.raises(ValueError):
            O.terminals(*bad)
