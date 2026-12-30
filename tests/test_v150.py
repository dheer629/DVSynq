"""Command builder of the Help window (1.1.50)."""
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from dvsynq.ai.explain import explain
from dvsynq.ai.policy import classify

HERE = Path(__file__).resolve().parent
UNKNOWN = re.compile(r"(unknown|unrecognized|invalid|illegal|bad) (short)?(hand)?( ?(flag|option|command|argument|predicate|mode))|unknown predicate|Usage:|usage:|requires an argument|Try '.* --help'|syntax error|can only be used", re.I)
pytestmark = pytest.mark.skipif(os.name == "nt" or not (shutil.which("node") and shutil.which("bash")), reason="needs node and bash")


@pytest.fixture(scope="module")
def tasks():
    return json.loads(subprocess.run(["node", str(HERE / "builder_cases.js")], capture_output=True, text=True, check=True).stdout)


def test_every_command_is_valid_shell_and_has_an_explanation(tasks):
    assert len(tasks) >= 40 and len({(t["g"], t["t"]) for t in tasks}) == len(tasks)
    for t in tasks:
        for c in [t["min"], t["full"], *(c for _, c in t["each"])]:
            r = subprocess.run(["bash", "-n", "-c", c], capture_output=True, text=True)
            assert r.returncode == 0 and "undefined" not in c and "  " not in c, (t["t"], c, r.stderr)
        assert all(s["text"] for s in explain(t["min"])), t["min"]


def test_text_of_the_user_never_becomes_a_command(tasks, tmp_path):
    """Hostile values in every field: with all programs replaced by harmless ones, nothing else runs."""
    names = {re.match(r"\S+", p.strip()).group() for t in tasks for p in re.split(r"\|", t["full"])} | {"grep", "head", "tail", "tee", "openssl", "touch", "id", "sudo"}
    for n in names:
        f = tmp_path / n
        f.write_text(f"#!/bin/bash\n[ {n} = touch ] || [ {n} = id ] && echo {n} >> {tmp_path}/HIT\nexit 0\n")
        f.chmod(0o755)
    for t in tasks:
        subprocess.run(["/bin/bash", "-c", t["evil"]], cwd=tmp_path, env={"PATH": str(tmp_path)}, capture_output=True, stdin=subprocess.DEVNULL, timeout=20)
        assert not (tmp_path / "HIT").exists(), (t["t"], t["evil"])


def test_colours(tasks):
    risk = {t["t"]: classify(t["min"]) for t in tasks}
    for n in ("List pods or other resources", "Read the logs of a pod", "See recent events", "List releases", "Find files", "Search text in files", "Read the log of a service", "Look up a name (DNS)"):
        assert risk[n] == "safe", n
    rollback = next(t["min"] for t in tasks if t["t"] == "Roll back a release")
    assert risk["Change the number of pods"] == "dangerous" == classify(rollback.replace(" --dry-run", "")), rollback
    assert "--dry-run" not in rollback or risk["Roll back a release"] == "normal"             # a rehearsal changes nothing
    delete = next(t for t in tasks if t["t"] == "Delete a pod or resource")
    assert all(classify(c) == ("normal" if "--dry-run" in c else "dangerous") for _, c in delete["each"])


# tasks that only read, or only touch the test folder: run each option once with the real program
LOCAL = {"Find files", "Search text in files", "Show columns of a file", "Replace text in a file", "See what uses the disk space", "Change the rights of a file", "Pack a folder", "Read the log of a service", "See running processes", "See open ports",
         "See the history", "See what changed", "Pick values from JSON", "Unpack an archive"}


def test_every_option_is_known_to_the_real_program(tasks, tmp_path):
    (tmp_path / "app").mkdir()
    for n, text in (("app.log", "error one\nok two\n"), ("app.conf", "old value\n"), ("deploy.sh", "#!/bin/sh\n"), ("pods.json", '{"items": []}'), ("app/x", "1")):
        (tmp_path / n).write_text(text)
    g = ["git", "-c", "user.name=t", "-c", "user.email=t@example.net"]
    for c in (["git", "init", "-q", "-b", "main"], ["git", "add", "-A"], [*g, "commit", "-qm", "one"], ["tar", "-czf", "backup.tar.gz", "app"], ["mkdir", "-p", "restore"]):
        subprocess.run(c, cwd=tmp_path, check=True)
    bad, ran = [], 0
    for t in tasks:
        if t["t"] not in LOCAL:
            continue
        for label, c in [("defaults", t["min"]), *t["each"]]:
            c = re.sub(r"/var/log/app\.log", "app.log", c).replace("/var/log", ".").replace("/var", ".").replace("/srv", ".").replace("/tmp/restore", "restore").replace("sudo ", "").replace("-user nginx", "-user root")
            if not shutil.which(c.split()[0]):
                continue
            r = subprocess.run(["timeout", "4", "bash", "-c", c], cwd=tmp_path, capture_output=True, text=True, stdin=subprocess.DEVNULL)
            ran += 1
            if UNKNOWN.search(r.stderr):
                bad.append((t["t"], label, c, r.stderr[:160]))
    assert not bad, json.dumps(bad, indent=1)
    assert ran > 80


@pytest.mark.skipif(not shutil.which("kubectl"), reason="needs kubectl")
def test_kubectl_knows_every_option(tasks, tmp_path):
    cfg = tmp_path / "config"
    cfg.write_text("apiVersion: v1\nkind: Config\nclusters: [{name: c, cluster: {server: 'http://127.0.0.1:1'}}]\ncontexts: [{name: london-k8s, context: {cluster: c}}]\ncurrent-context: london-k8s\n")
    (tmp_path / "web.yaml").write_text("{}")
    bad = []
    for t in tasks:
        for label, c in [("defaults", t["min"]), *t["each"]] if t["g"] == "Kubernetes" else []:
            if t["t"].startswith("See CPU") and label in ("All namespaces", "Namespace", "Each container (pods)") and " nodes" in c:
                continue
            r = subprocess.run(["timeout", "15", "bash", "-c", c], cwd=tmp_path, capture_output=True, text=True, env={**os.environ, "KUBECONFIG": str(cfg)}, stdin=subprocess.DEVNULL)
            if UNKNOWN.search(r.stderr):
                bad.append((t["t"], label, c, r.stderr[:160]))
    assert not bad, json.dumps(bad, indent=1)
