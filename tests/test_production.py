"""What must hold on a bad day: a power cut, a virus scanner, a crash, half an update, a release with a red test."""
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

from dvsynq import safefile, updates, verify
from dvsynq.config import CONFIG_NAME, Store
from dvsynq.history import History

ROOT = Path(__file__).resolve().parent.parent


def filled(tmp_path):
    st = Store(tmp_path)
    for n in ("web", "db"):
        st.upsert_session({"name": n, "host": f"{n}.example.net"})
    st.update_settings({"font_size": 19})
    st.secrets.set("a", "first")
    st.secrets.set("b", "second")
    return st


@pytest.mark.parametrize("harm", [b"", b"\0" * 400, b'{"folders": [], "sessions": [{"na', b"\xff\xfe\x00"])
def test_a_damaged_list_of_sessions_comes_back(tmp_path, harm):
    filled(tmp_path)
    (tmp_path / "sessions.json").write_bytes(harm)
    st = Store(tmp_path)
    assert sorted(s["name"] for s in st.sessions) == ["db", "web"] and "uses its copy" in st.config_error
    assert next(tmp_path.glob("sessions.corrupt-*")).read_bytes() == harm
    again = Store(tmp_path)
    assert len(again.sessions) == 2 and not again.config_error


def test_settings_and_passwords_come_back_too(tmp_path):
    filled(tmp_path)
    for n in (CONFIG_NAME, "secrets.json"):
        (tmp_path / n).write_bytes(b"\0" * 50)
    st = Store(tmp_path)
    assert st.settings["font_size"] == 19 and (st.secrets.get("a"), st.secrets.get("b")) == ("first", "second")
    assert CONFIG_NAME in st.config_error and "secrets.json" in st.config_error


def test_the_last_copy_is_damaged_too_then_an_older_day(tmp_path):
    filled(tmp_path)
    d = tmp_path / "backups" / "auto"
    Store(tmp_path)                                       # the copy of the day is made at a start
    day = [p for p in d.glob("*-sessions.json")]
    assert len(day) == 1
    day[0].rename(d / "20200101-sessions.json")
    (tmp_path / "sessions.json").write_text("x")
    (d / "sessions.json").write_text("y")
    assert len(Store(tmp_path).sessions) == 2


def test_seven_days_are_kept_and_an_unchanged_file_makes_no_copy(tmp_path):
    for n in range(1, 12):
        d = tmp_path / "backups" / "auto"
        safefile.keep_day(tmp_path, "sessions.json", f"text {n}")
        new = [p for p in safefile.copies(tmp_path, "sessions.json")][0]
        new.rename(d / f"202001{n:02d}-sessions.json")
        safefile.keep_day(tmp_path, "sessions.json", f"text {n}")
    got = safefile.copies(tmp_path, "sessions.json")
    assert len(got) in (7, 8) and got[0].read_text() == "text 11"


def test_a_password_that_was_deleted_is_in_no_copy(tmp_path):
    st = filled(tmp_path)
    had = json.loads((tmp_path / "secrets.json").read_text())["a"]
    st.secrets.set("a", None)
    Store(tmp_path)
    for p in tmp_path.rglob("*"):
        if p.is_file():
            assert had.encode() not in p.read_bytes(), p


def test_a_file_that_another_program_holds_is_never_empty(tmp_path, monkeypatch):
    """The old way: unreadable once = no passwords, and the next saved one wrote over all others."""
    filled(tmp_path)
    before, real, n = (tmp_path / "secrets.json").read_bytes(), Path.read_bytes, []
    monkeypatch.setattr(safefile.time, "sleep", lambda s: None)

    def held(self):
        if self.name == "secrets.json" and len(n) < limit:
            n.append(1)
            raise PermissionError(13, "in use")
        return real(self)
    monkeypatch.setattr(Path, "read_bytes", held)
    limit = 3
    assert Store(tmp_path).secrets.get("b") == "second"
    n.clear()
    limit = 10_000
    with pytest.raises(safefile.Held, match="secrets.json cannot be read"):
        Store(tmp_path)
    monkeypatch.undo()
    assert (tmp_path / "secrets.json").read_bytes() == before and not list(tmp_path.glob("*corrupt*"))


def test_a_full_disk_leaves_the_old_file(tmp_path, monkeypatch):
    st = filled(tmp_path)
    before = (tmp_path / "sessions.json").read_bytes()

    def full(fd):
        raise OSError(28, "No space left on device")
    monkeypatch.setattr(safefile.os, "fsync", full)
    with pytest.raises(OSError):
        st.upsert_session({"name": "new", "host": "x.example.net"})
    monkeypatch.undo()
    assert (tmp_path / "sessions.json").read_bytes() == before and not list(tmp_path.glob("*.tmp"))


def test_the_file_that_is_replaced_is_held_for_a_moment(tmp_path, monkeypatch):
    real, n = os.replace, []

    def busy(a, b):
        if len(n) < 4:
            n.append(1)
            raise PermissionError(5, "Access is denied")
        return real(a, b)
    monkeypatch.setattr(safefile.time, "sleep", lambda s: None)
    monkeypatch.setattr(safefile.os, "replace", busy)
    safefile.write(tmp_path / "f.json", "new")
    assert (tmp_path / "f.json").read_text() == "new" and len(n) == 4


@pytest.mark.parametrize("harm", [b"not a database at all" * 300, None])
def test_a_damaged_history_does_not_stop_the_start(tmp_path, harm):
    p = tmp_path / "dvsynq.db"
    h = History(p)
    for i in range(500):
        h.add(f"echo {i} " + "x" * 200, "terminal")
    h.db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    h.db.close()
    raw = p.read_bytes()
    p.write_bytes(harm or raw[:8192] + b"\x07" * 20000 + raw[28192:])
    h = History(p)
    assert "damaged" in h.damaged and h.search() == []
    h.add("uptime", "terminal")
    assert h.search()[0]["command"] == "uptime" and next(tmp_path.glob("dvsynq.corrupt-*.db")).stat().st_size > 1000
    h.db.close()
    assert not History(p).damaged


def test_a_history_in_use_is_not_called_damaged(tmp_path):
    p = tmp_path / "dvsynq.db"
    History(p).db.close()
    other = sqlite3.connect(p)
    other.execute("BEGIN IMMEDIATE")
    try:
        h = History.__new__(History)
        real = sqlite3.connect
        sqlite3.connect = lambda *a, **k: real(*a, **{**k, "timeout": 0.1})
        try:
            with pytest.raises(sqlite3.OperationalError):
                h.__init__(p)
        finally:
            sqlite3.connect = real
    finally:
        other.rollback()
        other.close()
    assert p.exists() and not list(tmp_path.glob("*corrupt*"))


CRASH = """import sys, json, os, faulthandler
from pathlib import Path
from dvsynq import crashlog
root = Path(sys.argv[1])
print(crashlog.start(root, "1.2.3"))
(root / "runtime.json").write_text(json.dumps({"pid": os.getpid()}))
if sys.argv[2] == "crash": faulthandler._sigsegv()
if sys.argv[2] == "thread":
    import threading; t = threading.Thread(target=lambda: 1 / 0, name="worker"); t.start(); t.join()
(root / "runtime.json").unlink()
"""


def run(tmp_path, how):
    return subprocess.run([sys.executable, "-c", CRASH, str(tmp_path), how], capture_output=True, text=True, cwd=ROOT, timeout=60)


def test_a_crash_is_told_once_at_the_next_start(tmp_path):
    assert run(tmp_path, "crash").returncode != 0
    r = run(tmp_path, "ok")
    assert "ended with an error last time" in r.stdout, r
    kept = next((tmp_path / "logs").glob("crash-*.log")).read_text()
    assert re.search(r"(Fatal Python error|fatal exception)", kept) and "1.2.3" in kept
    assert run(tmp_path, "ok").stdout.strip() == ""


def test_an_error_in_a_thread_is_written_down_but_is_no_crash(tmp_path):
    assert run(tmp_path, "thread").returncode == 0
    assert "ZeroDivisionError" in (tmp_path / "logs" / "crash.log").read_text() and "worker" in (tmp_path / "logs" / "crash.log").read_text()
    assert run(tmp_path, "ok").stdout.strip() == ""


def test_the_files_of_an_installation(tmp_path):
    (tmp_path / "_internal" / "sub").mkdir(parents=True)
    for n in ("DVSynq.exe", "_internal/a.dll", "_internal/sub/b.pyd"):
        (tmp_path / n).write_bytes(n.encode())
    (tmp_path / "README.md").write_text("may change")
    assert verify.make(tmp_path) == 3 and "all 3 files" in verify.sentence(verify.check(tmp_path))
    (tmp_path / "_internal/a.dll").unlink()
    (tmp_path / "_internal/sub/b.pyd").write_bytes(b"half")
    r = verify.check(tmp_path)
    assert r["missing"] == ["_internal/a.dll"] and r["changed"] == ["_internal/sub/b.pyd"] and "Install DVSynq again" in verify.sentence(r)


def test_newer_versions():
    d = {"tag_name": "v1.10.0", "published_at": "2027-01-02T10:00:00Z", "body": "text", "assets": [{"name": "DVSynq-Setup-1.10.0.exe"}]}
    r = updates.read(d, "1.9.9")
    assert r["newer"] and r["latest"] == "1.10.0" and r["ready"] and r["date"] == "2027-01-02"
    assert not updates.read(d, "1.10.0")["newer"] and not updates.read(d, "2.0.0")["newer"]
    for bad in ({}, {"tag_name": "latest"}, {"tag_name": None}):
        with pytest.raises(ValueError):
            updates.read(bad, "1.0.0")


def test_nothing_asks_for_updates_by_itself():
    js = {p.name: p.read_text(encoding="utf-8") for p in (ROOT / "dvsynq/static").glob("*.js")}
    assert sum(t.count("/api/update") for t in js.values()) == 1 and sum(t.count("checkNewer()") for t in js.values()) == 3
    assert "updates.latest" not in (ROOT / "dvsynq/__main__.py").read_text(encoding="utf-8")


def test_the_parts_of_the_program(tmp_path):
    sys.path.insert(0, str(ROOT / "tools"))
    try:
        import parts
    finally:
        sys.path.pop(0)
    import aiohttp
    import paramiko
    parts.write(tmp_path, [aiohttp.__file__, paramiko.__file__, None, "/nowhere/x.py"], ROOT, "1.2.3")
    d = json.loads((tmp_path / "sbom.cdx.json").read_text())
    names = {c["name"].lower() for c in d["components"]}
    assert {"aiohttp", "paramiko", "xterm.js", "cpython"} <= names and "pytest" not in names
    text = (tmp_path / "THIRD-PARTY-NOTICES.txt").read_text(encoding="utf-8")
    assert "GNU LESSER GENERAL PUBLIC LICENSE" in text and "xterm.js authors" in text


def test_every_package_has_a_checksum():
    t = (ROOT / "requirements.lock").read_text(encoding="utf-8")
    parts = re.findall(r"^(\S+)==\S+[^\n]*\\\n((?:    --hash=sha256:[0-9a-f]{64}(?: \\)?\n)+)", t, re.M)
    assert len(parts) == len(re.findall(r"^\S+==", t, re.M)) > 50


# ---------------------------------------------------------------- the pipeline
def test_nothing_is_published_before_every_job_is_green():
    import yaml
    d = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8"))
    jobs = d["jobs"]
    assert set(jobs["publish"]["needs"]) == set(jobs) - {"publish"} and "if" not in jobs["publish"]
    assert [n for n, j in jobs.items() if (j.get("permissions") or {}).get("contents") == "write"] == ["publish"]
    for n, j in jobs.items():
        for s in j.get("steps", []):
            assert "gh release upload" not in s.get("run", "") and "continue-on-error" not in s, (n, s.get("name"))
            if "uses" in s:
                assert re.search(r"@[0-9a-f]{40}$", s["uses"].split()[0]), s["uses"]
    assert "pyinstaller" not in " ".join(s.get("run", "") for s in jobs["launch"]["steps"])       # it uses the files of the build


GH = r"""#!/usr/bin/env python3
import json, os, sys
d = os.environ["FAKE"]; f = os.path.join(d, "state.json"); st = json.load(open(f)) if os.path.exists(f) else {}
a = sys.argv[1:]; open(os.path.join(d, "calls"), "a").write(" ".join(a) + "\n")
def save(): json.dump(st, open(f, "w"))
if a[1] == "view":
    tag = a[2] if not a[2].startswith("-") else next((t for t, r in st.items() if r.get("latest")), None)
    if tag not in st: sys.exit(1)
    if "isDraft" in a: print(str(st[tag]["draft"]).lower())
    elif "assets" in a: print("\n".join(f"{s} {n}" for n, s in st[tag]["files"].items()))
    else: print(tag)
elif a[1] == "create": st[a[2]] = {"draft": "--draft" in a, "files": {}}; save()
elif a[1] == "upload":
    if os.environ.get("FAIL") and not os.path.exists(os.path.join(d, "failed")): open(os.path.join(d, "failed"), "w"); sys.exit(1)
    st[a[2]]["files"][os.path.basename(a[3])] = os.path.getsize(a[3]) - (1 if os.environ.get("CUT") and "Setup" in a[3] else 0); save()
elif a[1] == "edit": st[a[2]]["draft"] = False; st[a[2]]["latest"] = "--latest=true" in a; save()
"""


@pytest.mark.skipif(os.name == "nt" or not shutil.which("sha256sum"), reason="this step runs on Linux")
@pytest.mark.parametrize("case", ["good", "slow", "cut", "changed", "missing", "again", "older"])
def test_publishing(tmp_path, case):
    import hashlib

    from dvsynq import __version__ as v
    d, fake = tmp_path / "files", tmp_path / "fake"
    for x in (d, fake):
        x.mkdir()
    for n in (f"DVSynq-Setup-{v}.exe", f"DVSynq-Windows-{v}.zip", f"DVSynq-Validation-Kit-{v}.zip", f"DVSynq-BuildKit-{v}.zip", "DVSynq-runtime-win64-py312.zip", f"DVSynq-{v}.cdx.json"):
        (d / n).write_bytes(n.encode() * 9)
    (d / "SHA256SUMS.txt").write_bytes("".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\r\n" for p in sorted(d.iterdir())).encode())
    (d / "DVSynq-E2E-report.zip").write_bytes(b"report")
    (fake / "gh").write_text(GH)
    (fake / "gh").chmod(0o755)
    (fake / "python").symlink_to(sys.executable)
    env = {**os.environ, "PATH": f"{fake}:{os.environ['PATH']}", "FAKE": str(fake), "GITHUB_SHA": "abc", "PAUSE": "0", "TMPDIR": str(tmp_path)}
    state = {"v0.0.1": {"draft": False, "files": {}, "latest": True}}
    if case == "again":
        state[f"v{v}"] = {"draft": False, "files": {"DVSynq-Setup.exe": 5}}
    if case == "older":
        state = {"v99.0.0": {"draft": False, "files": {}, "latest": True}}
    (fake / "state.json").write_text(json.dumps(state))
    env.update({"slow": {"FAIL": "1"}, "cut": {"CUT": "1"}}.get(case, {}))
    if case == "changed":
        (d / f"DVSynq-Setup-{v}.exe").write_bytes(b"other")
    if case == "missing":
        (d / f"DVSynq-Setup-{v}.exe").unlink()
    r = subprocess.run(["bash", "tools/publish.sh", str(d)], cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
    now = json.loads((fake / "state.json").read_text()).get(f"v{v}")
    if case in ("good", "slow", "older"):
        assert r.returncode == 0 and not now["draft"] and len(now["files"]) == 8 and now["latest"] == (case != "older"), (r.stdout, r.stderr)
        assert "DVSynq-E2E-report.zip" in (d / "SHA256SUMS.txt").read_text()
    elif case == "again":
        assert r.returncode == 0 and "Nothing was replaced" in r.stdout and now["files"] == {"DVSynq-Setup.exe": 5}
    else:
        assert r.returncode != 0 and (now is None or now["draft"]), (r.stdout, r.stderr)


def test_the_build_kit_has_no_guides_in_it():
    t = (ROOT / ".gitattributes").read_text(encoding="utf-8")
    assert "docs/releases/*.pdf export-ignore" in t and "docs/releases/*.zip export-ignore" in t


def test_the_docs_name_menu_entries_that_exist():
    """1.15.0 sent people to Help > Is there a newer version?, and the menu did not have it."""
    js = (ROOT / "dvsynq/static/menubar.js").read_text(encoding="utf-8")
    label = {k: re.sub(r"\\u[0-9a-f]{4}|[^\w ?/()-]", "", v).strip().lower() for k, v in re.findall(r'^  (\w+): \["\w[^"]*", (?:\(\) => [^"]*)?"([^"]+)"', js, re.M)}
    menus = {m: ids.split() for m, ids in re.findall(r'^  (file|edit|view|session|tools|help): "([^"]+)"', js, re.M)}
    assert len(menus) == 6 and all(i == "-" or i in js for ids in menus.values() for i in ids)
    docs = [ROOT / "README.md", ROOT / "SECURITY.md", *(ROOT / "docs").glob("*.md"), *(ROOT / "dvsynq/kb").rglob("*.md")]
    n, wrong = 0, []
    for p in docs:
        for menu, entry in re.findall(r"\*\*(File|Edit|View|Session|Tools|Help) → ([^*→]+?)(?: →[^*]*)?\*\*", p.read_text(encoding="utf-8")):
            n += 1
            want = re.sub(r"[^\w ?/()-]", "", entry).strip().lower()
            if not any(label.get(i, "").startswith(want) for i in menus[menu.lower()]):
                wrong.append((p.name, menu, entry))
    assert n > 25 and not wrong


def test_the_gallery_says_how_many_pictures_it_has():
    t = (ROOT / "docs/screenshots.md").read_text(encoding="utf-8")
    shown = re.findall(r"^!\[[^\]]*\]\(images/([\w-]+\.webp)\)", t, re.M)
    assert int(re.search(r"All (\d+) pictures", t).group(1)) == len(shown) == len(set(shown))
    assert f"All {len(shown)} pictures" in (ROOT / "docs/README.md").read_text(encoding="utf-8")


def test_a_damaged_file_is_told_in_words(tmp_path):
    for harm, want in ((b"\0" * 9, "(it was empty)"), (b'{"folders": [],\n"sessions": [x]}', "(line 2)"), (b"[]", "(not what DVSynq writes there)")):
        filled(tmp_path)
        (tmp_path / "sessions.json").write_bytes(harm)
        said = Store(tmp_path).config_error
        assert want in said and "Expecting" not in said and "char" not in said, said


def test_github_runs_every_suite_of_the_kit():
    """slim_sweep was not part of the release until 1.16.0."""
    ci, kit = ((ROOT / p).read_text(encoding="utf-8") for p in (".github/workflows/ci.yml", "tests/kit.py"))
    loops = " ".join(re.findall(r"for s in ([a-z_0-9 ]+); do", ci)).split()
    suites = re.search(r'SUITES = """(.*?)"""', kit, re.S).group(1).split()
    assert len(suites) > 30 and [s for s in suites if s not in loops and f"tests/e2e/{s}_sweep.py" not in ci] == []
