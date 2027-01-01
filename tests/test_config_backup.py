"""Configuration export / import: full round trip, encrypted passwords, merge vs replace, references, CLI."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from dvsynq import backup  # noqa: E402
from dvsynq.config import Store  # noqa: E402
from dvsynq.importers import detect_and_import  # noqa: E402


def _populated(root: Path) -> Store:
    st = Store(root)
    ident = st.upsert_identity({"name": "ops", "username": "opsuser", "auth": "password"}, "Id-Secret-1")
    st.ensure_folder("PROD/EMPTY")
    jump = st.upsert_session({"name": "JUMP1", "folder": "PROD", "host": "10.0.0.1", "save_password": True}, "Jump-Pw-1")
    a = st.upsert_session({"name": "LONDON", "folder": "PROD/ALPHA", "host": "10.20.30.40", "identity": ident["id"],
                           "jump_session": jump["id"], "tunnels": [{"type": "L", "listen_port": 15432, "dest_host": "db", "dest_port": 5432}]})
    st.tunnels.append({"id": "t1", "name": "pg-alpha", "session": a["id"], "type": "L", "listen_port": 25432,
                       "dest_host": "db", "dest_port": 5432})
    st.save_tunnels()
    st.snippets = [{"folder": "K8s", "name": "pods", "command": "kubectl get pods -A"}]
    st.save_snippets()
    st.macros = {"hb1": {"steps": [{"send": "df -h"}]}}
    st.save_macros()
    st.layouts = {"two-up": {"view": "grid2"}}
    st.save_layouts()
    st.update_settings({"theme": "windows-light", "font_size": 15, "ai": {"api_key": "sk-test-not-exported", "model": "m/x"}})
    return st


def test_round_trip_to_a_new_pc(tmp_path):
    src = _populated(tmp_path / "pc1")
    doc = backup.build(src)
    text = json.dumps(doc)
    assert "sk-test-not-exported" not in text and "Jump-Pw-1" not in text and "Id-Secret-1" not in text
    assert doc["counts"] == {"sessions": 2, "folders": 3, "identities": 1, "tunnels": 1, "snippets": 1, "macros": 1, "layouts": 1}
    dst = Store(tmp_path / "pc2")
    r = backup.apply(dst, json.loads(text))
    assert r["sessions_added"] == 2 and r["identities"] == 1 and r["tunnels"] == 1 and r["settings"] is True
    assert Path(r["backup"]).is_file()
    assert "PROD/EMPTY" in dst.folders                                    # empty folders survive
    a, j = dst.find_session("LONDON"), dst.find_session("JUMP1")
    assert a["jump_session"] == j["id"] and dst.find_identity(a["identity"])["username"] == "opsuser"
    assert a["tunnels"][0]["listen_port"] == 15432
    assert dst.tunnels[0]["session"] == a["id"]
    assert any(x.get("name") == "pods" and x.get("command") == "kubectl get pods -A" for x in dst.snippets) and dst.macros["hb1"]["steps"][0]["send"] == "df -h"
    assert dst.layouts["two-up"]["view"] == "grid2"
    assert dst.settings["theme"] == "windows-light" and dst.settings["font_size"] == 15
    assert dst.session_password(j["id"]) is None and not dst.ai_api_key()      # nothing secret without a passphrase
    st3 = Store(tmp_path / "pc2")                                               # persisted to disk
    assert st3.find_session("LONDON") and st3.settings["theme"] == "windows-light" and "PROD/EMPTY" in st3.folders


def test_passwords_travel_encrypted(tmp_path):
    src = _populated(tmp_path / "pc1")
    doc = json.loads(json.dumps(backup.build(src, passphrase="correct horse")))
    blob = json.dumps(doc)
    assert doc["secrets"]["count"] >= 2 and "Jump-Pw-1" not in blob and "Id-Secret-1" not in blob
    dst = Store(tmp_path / "pc2")
    with pytest.raises(PermissionError):
        backup.apply(dst, doc)                                   # passphrase required
    with pytest.raises(PermissionError, match="wrong passphrase"):
        backup.apply(dst, doc, passphrase="wrong")
    assert not dst.sessions                                      # nothing half-imported
    r = backup.apply(dst, doc, passphrase="correct horse")
    j = dst.find_session("JUMP1")
    assert r["passwords"] >= 2 and dst.session_password(j["id"]) == "Jump-Pw-1"
    ident = dst.find_identity(dst.find_session("LONDON")["identity"])
    assert dst.secrets.get("idpw:" + ident["id"]) == "Id-Secret-1"
    other = Store(tmp_path / "pc3")
    backup.apply(other, doc, skip_secrets=True)                  # or without them
    assert other.find_session("JUMP1") and other.session_password(other.find_session("JUMP1")["id"]) is None


def test_merge_keeps_mine_and_replace_replaces(tmp_path):
    doc = backup.build(_populated(tmp_path / "pc1"))
    dst = Store(tmp_path / "pc2")
    mine = dst.upsert_session({"name": "MINE", "folder": "LAB", "host": "192.168.1.5"})
    dst.upsert_session({"name": "LONDON", "folder": "PROD/ALPHA", "host": "1.1.1.1"})
    r = backup.apply(dst, doc, "merge")
    assert r["sessions_added"] == 1 and r["sessions_updated"] == 1
    assert dst.find_session(mine["id"]) and dst.find_session("LONDON")["host"] == "10.20.30.40"
    assert len([s for s in dst.sessions if s["name"] == "LONDON"]) == 1          # updated, not duplicated
    backup.apply(dst, doc, "merge")                                               # idempotent
    assert len(dst.sessions) == 3
    r = backup.apply(dst, doc, "replace")
    assert not dst.find_session("MINE") and len(dst.sessions) == 2 and "LAB" not in dst.folders
    backups = list((dst.root / "backups").glob("*.json"))
    assert len(backups) == 3 and any("MINE" in p.read_text() for p in backups)   # the replaced config can be restored
    restored = Store(tmp_path / "pc2")
    backup.apply(restored, json.loads(sorted(backups)[0].read_text()), "replace")
    assert restored.find_session("MINE")


def test_bad_files_are_refused(tmp_path):
    st = Store(tmp_path / "x")
    with pytest.raises(ValueError):
        backup.apply(st, {"sessions": []})
    with pytest.raises(ValueError):
        backup.apply(st, {"format": "dvsynq-config", "format_version": 99})
    with pytest.raises(ValueError):
        backup.apply(st, backup.build(st), "wipe")
    assert not (st.root / "backups").exists() or not list((st.root / "backups").glob("*.json"))


def test_partial_export_and_session_importer_accepts_it(tmp_path):
    src = _populated(tmp_path / "pc1")
    doc = backup.build(src, ["sessions"])
    assert "settings" not in doc and "identities" not in doc and len(doc["sessions"]) == 2
    items = detect_and_import("DVSynq-config.json", json.dumps(doc).encode())     # Import sessions understands it too
    assert {i["name"] for i in items} == {"LONDON", "JUMP1"}


def test_cli_export_import(tmp_path):
    _populated(tmp_path / "pc1")
    f = tmp_path / "cfg.json"
    env = dict(os.environ, PYTHONPATH=str(ROOT), NO_COLOR="1", DVSYNQ_PASSPHRASE="pp-123456")
    run = lambda *a: subprocess.run([sys.executable, "-m", "dvsynq", *a], capture_output=True, text=True, env=env, cwd=ROOT, timeout=120)
    r = run("--data-dir", str(tmp_path / "pc1"), "config", "--export", str(f))
    assert r.returncode == 0 and "2 sessions" in r.stdout and "encrypted" in r.stdout, r.stdout + r.stderr
    r = run("--data-dir", str(tmp_path / "pc2"), "config", "--import", str(f))
    assert r.returncode == 0 and "2 sessions added" in r.stdout and "passwords/keys" in r.stdout, r.stdout + r.stderr
    st = Store(tmp_path / "pc2")
    assert st.session_password(st.find_session("JUMP1")["id"]) == "Jump-Pw-1"
    env["DVSYNQ_PASSPHRASE"] = "nope"
    r = run("--data-dir", str(tmp_path / "pc3"), "config", "--import", str(f))
    assert r.returncode == 2 and "wrong passphrase" in r.stderr


def test_default_snippets_can_be_clicked():
    from dvsynq.config import default_snippets
    sn = default_snippets()
    assert len({x["id"] for x in sn}) == len(sn) >= 10 and all(x["name"] and x["command"] and x["folder"] for x in sn)
    assert "{{namespace}}" in " ".join(x["command"] for x in sn)
