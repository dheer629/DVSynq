"""The step-by-step reading on an approval card comes from the command alone. It must not play a change down."""
import pytest

from dvsynq.ai.explain import approval_text, explain, split_steps, verdict
from dvsynq.ai.policy import classify


def text(cmd):
    return " | ".join(s["text"] for s in explain(cmd))


@pytest.mark.parametrize("cmd,words", [
    ("kubectl --context site9 -n shop get pods | head -5", ["Lists pods", "namespace shop", "cluster context site9", "first 5 lines"]),
    ("kubectl get nodes", ["cluster currently selected"]), ("kubectl delete pod web-0 -n shop", ["DELETES pod web-0"]),
    ("kubectl -n shop rollout restart deploy/web", ["RESTARTS"]), ("helm upgrade web ./chart", ["UPGRADES"]),
    ("sudo systemctl restart kubelet", ["administrator rights", "RESTARTS service kubelet"]), ("echo ok && rm -rf /data", ["Prints text", "DELETES /data"]),
    ("grep -v foo a.log", ["Leaves out lines"]), ("tail -f x.log", ["keeps running"]), ("cat a > /etc/b", ["WRITES the output to the file /etc/b"]),
    ("./own-tool --go", ["does not know it"]), ("kubectl frobnicate x", ["not in DVSynq's list"]), ("echo $(hostname)", ["inside $( )"])])
def test_words(cmd, words):
    for w in words:
        assert w in text(cmd), text(cmd)


@pytest.mark.parametrize("cmd", ["sed -i s/a/b/ f", "find . -name x -delete", "date -s 2020-01-01", "ip link set eth0 down", "journalctl --vacuum-size=1M", "curl -X POST http://h",
                                 "hostname new", "mount /dev/sdb1 /mnt", "awk 'BEGIN{system(\"x\")}'", "cat /etc/shadow", "crontab -r", "dmesg -C"])
def test_harmless_name_with_a_changing_option_is_pointed_out(cmd):
    assert classify(cmd) != "safe"
    assert "CHANGE" in text(cmd) or "WRITES" in text(cmd), text(cmd)


def test_steps_follow_the_shell():
    assert [t for t, _ in split_steps("echo 'a; b' | grep \"x|y\"; ls 2>&1 & mv a b")] == ["echo 'a; b'", 'grep "x|y"', "ls 2>&1", "mv a b"]
    assert [t for t, _ in split_steps("echo $(ls; pwd) && id")] == ["echo $(ls; pwd)", "id"]
    assert explain("") == [] and len(explain(";".join(["ls"] * 99))) == 31


def test_document_keeps_the_command_exactly():
    cmd = "awk '{print $1}' f | sort -u   # ünïcode ``` fence"
    doc = approval_text({"args": {"command": cmd}, "risk": "normal", "targets": ["ALPHA"], "steps": explain(cmd), "why_risk": verdict(cmd, "normal")})
    assert cmd in doc and "~~~~bash" in doc and "gave no reason" in doc


@pytest.mark.parametrize("junk", ["'", "$(", "((", "\\", "|||", "&", "\x00", "sudo", "kubectl", "kubectl -n", "FOO=1", "a" * 20000, "$($($("])
def test_never_fails(junk):
    explain(junk)
