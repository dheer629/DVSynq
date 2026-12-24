"""Risk labels decide what may run under 'Approve read-only for this task', so a changing command must never be 'safe'."""
import pytest

from dvsynq.ai.policy import classify

READS = ["kubectl get nodes -o wide", "kubectl --context site9-oidc -n monitoring get pods 2>&1 | head -20",
         "kubectl get pods -A -o wide --no-headers | grep -vE 'Running|Completed' | head -60",
         "kubectl get pods -A --no-headers | awk '$(NF-1)+0>3 || $4+0>3' | head -40", "timeout 10 df -h", "ip addr show", "ip -br a",
         'echo "Hostname: $(hostname)"; whoami', "journalctl -u kubelet -o cat -n 50", "grep -E 'error|fail' /var/log/messages",
         "find /var/log -name '*.log' -mmin -60", "ps -eo pid,args --sort=-rss | head", "free -m", "date -u", "mount"]
CHANGES = ["ip link set eth0 down", "ip route add default via 10.0.0.1", "ls & mv a b", "echo '\"' ; mv a b '\"'", "echo \\' ; mv a b \\'",
           "echo $(ls; mv a b)", "diff <(mv a b) x", "timeout 5 mv a b", "env A=1 cp a b", "watch -n 2 touch x", "date -s 2020-01-01",
           "hostname newname", "dmesg -C", "history -c", "ss -K dst 10.0.0.1", "awk 'BEGIN{system(\"touch x\")}'",
           "awk '{print > \"/tmp/x\"}' f", "find . -name x -ok mv {} y ;", "journalctl --vacuum-size=1M", "mount /dev/sdb1 /mnt",
           "curl -s -o /tmp/x http://h", "sort -o a b", "echo x > f", "echo `mv a b`", "echo 'unclosed", "ls\nmv a b", "echo $(echo $(mv a b))"]
SECRETS = ["kubectl get secret db -o yaml", "kubectl -n x get secrets", "cat /etc/shadow", "cat ~/.ssh/id_rsa", "cat ~/.kube/config",
           "kubectl config view --raw", "cat server.key"]


@pytest.mark.parametrize("cmd", READS)
def test_reads_are_safe(cmd):
    assert classify(cmd) == "safe"


@pytest.mark.parametrize("cmd", CHANGES + SECRETS)
def test_changes_and_secrets_are_never_safe(cmd):
    assert classify(cmd) != "safe"
