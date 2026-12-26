"""Command deck, production mark (1.1.48)."""
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from dvsynq.ai.policy import classify
from dvsynq.config import Store, production

ROOT = Path(__file__).resolve().parents[1]
TEXT = (ROOT / "dvsynq" / "static" / "deck.js").read_text("utf-8")
DECK = [tuple(x.strip() for x in ln.split(" | ", 2)) for ln in TEXT.split("const DECK = `")[1].split("`.trim()")[0].strip().splitlines()]
FIELDS = set(re.findall(r"^  (\w+): \[|, (\w+): \[\"", TEXT, re.M)) and {a or b for a, b in re.findall(r"(?:^  |, )(?:(\w+)): \[(\")", TEXT, re.M)}
VALUES = {"ctx": " --context lab", "ns": " -n shop", "path": "/tmp/x", "other": "/tmp/y", "port": "443", "local": "8080", "count": "2", "revision": "1", "column": "1", "since": "15m", "label": "app=web",
          "image": "registry.example.net/web:1.2", "url": "https://example.net", "host": "example.net", "ip": "192.0.2.1", "field": "pod.spec", "pid": "1"}


def filled(cmd):
    cmd = cmd.replace("\\\\", "\\").replace("\\$", "$")
    return re.sub(r"\{(\w+)\}", lambda m: VALUES.get(m.group(1), "web") if m.group(1) in FIELDS else m.group(0), cmd)


def test_the_library_is_complete():
    assert len(DECK) >= 150 and all(len(x) == 3 and all(x) for x in DECK)
    assert len({t for _, t, _ in DECK}) == len(DECK), "a title is used twice"
    assert {"Pods", "Logs", "Workloads", "Cluster", "Helm", "GitOps", "Containers", "Linux", "Network", "Certificates", "Git", "Terraform", "Data"} <= {a for a, _, _ in DECK}


@pytest.mark.skipif(not shutil.which("bash"), reason="needs bash")
@pytest.mark.skipif(os.name == "nt", reason="bash of Windows runners is WSL")
def test_every_command_is_valid_shell():
    for _, title, cmd in DECK:
        r = subprocess.run(["bash", "-n", "-c", filled(cmd)], capture_output=True, text=True)
        assert r.returncode == 0, (title, r.stderr)


def test_colours_of_the_library():
    risk = {t: classify(filled(c), [], []) for _, t, c in DECK}
    for t in ("Delete a pod (it is created again)", "Roll back a deployment", "Empty a node for maintenance", "Apply the changes", "Throw away all local changes", "Restart a service", "Remove unused images, containers and networks"):
        assert risk[t] == "dangerous", t
    for t in ("Pods list", "Describe a pod", "Log of the container before the restart", "Nodes", "Status of a service", "Biggest folders", "Pretty JSON"):
        assert risk.get(t, "safe") == "safe", t
    assert sum(r == "safe" for r in risk.values()) > 90


@pytest.mark.skipif(os.name == "nt" or not shutil.which("kubectl"), reason="needs kubectl and bash")
def test_kubectl_knows_every_option(tmp_path):
    cfg = tmp_path / "config"
    cfg.write_text("apiVersion: v1\\nkind: Config\\nclusters: [{name: c, cluster: {server: 'http://127.0.0.1:1'}}]\\ncontexts: [{name: lab, context: {cluster: c}}]\\ncurrent-context: lab\\n".replace("\\n", "\n"))
    (tmp_path / "x.yaml").write_text("{}")
    bad = []
    for _, title, cmd in DECK:
        c = filled(cmd).split(" | ")[0].replace("/tmp/x", str(tmp_path / "x.yaml"))
        if not c.startswith("kubectl"):
            continue
        r = subprocess.run(["timeout", "20", "bash", "-c", c], capture_output=True, text=True, env={**os.environ, "KUBECONFIG": str(cfg)}, stdin=subprocess.DEVNULL)
        if re.search(r"unknown (short)?(hand)? ?(flag|command)|invalid argument|unrecognized|error parsing|flag needs|Usage:", r.stderr):
            bad.append((title, r.stderr[:200]))
    assert not bad, json.dumps(bad, indent=1)


@pytest.mark.parametrize("s,title,want", [
    ({"name": "web-prod-01"}, "", True), ({"folder": "Production/Oslo", "name": "a"}, "", True), ({"host": "db.live.example.net"}, "", True), ({"name": "product-db"}, "", False), ({"name": "oslo-1"}, "", False),
    ({"name": "oslo-1", "production": "on"}, "", True), ({"name": "web-prod-01", "production": "off"}, "web-prod-01", False), ({"name": "a"}, "PRD shell", True)])
def test_production(s, title, want):
    assert production(s, title) is want


def test_the_mark_is_saved_with_the_session(tmp_path):
    st = Store(tmp_path / "d")
    s = st.upsert_session({"name": "oslo-1", "host": "h", "production": "on"})
    assert Store(tmp_path / "d").find_session(s["id"])["production"] == "on"
    assert st.settings["prod_guard"] is True
