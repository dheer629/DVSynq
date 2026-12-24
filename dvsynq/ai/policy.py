"""Command risk classification for the AI agent.

safe      -> read-only, auto-run in 'ask' and 'readonly' modes
normal    -> needs approval in 'ask', auto in 'auto', denied in 'readonly'
dangerous -> always needs explicit approval (never auto), denied in 'readonly'
"""
from __future__ import annotations

import re

DANGEROUS = [
    r"\brm\s+(-[a-zA-Z]*[rRf][a-zA-Z]*\s+)", r"\brm\s+.*\*", r"\bmkfs\b", r"\bdd\s+.*\bof=", r"\bshred\b",
    r"\b(shutdown|reboot|poweroff|halt)\b", r"\binit\s+[06]\b", r"\bkill(all)?\s+-9\b", r"\bpkill\b",
    r"\bsystemctl\s+(stop|restart|disable|mask|kill|isolate|poweroff|reboot)\b",
    r"\bservice\s+\S+\s+(stop|restart|force-reload)\b",          # SysV form: same risk as systemctl restart/stop
    r"(^|[;&|]\s*)(sudo\s+(-\S+\s+)*)?(/etc/init\.d/|initctl\s+(stop|restart)\s)\S*",
    r"\b(kubectl|oc)\b[^|;&]*?\s(delete|drain|cordon|uncordon|scale|edit|apply|patch|replace|taint|set|annotate|label|create|expose|autoscale|rollout\s+(restart|undo))\b",
    r"\bhelm\b[^|;&]*?\s(uninstall|delete|rollback|upgrade|install)\b", r"\bflux\b[^|;&]*?\s(suspend|delete|uninstall)\b",
    r"\b(docker|podman|nerdctl|crictl)\s+(rm|rmi|kill|stop|system\s+prune|volume\s+rm|network\s+rm)\b",
    r"\btruncate\b", r"\bchmod\s+-R\b", r"\bchown\s+-R\b", r"\biptables\s+-(F|X|D)\b", r"\bfirewall-cmd\b.*--(remove|reload)",
    r"\b(userdel|groupdel|passwd|chpasswd|usermod)\b", r"\bcrontab\s+-r\b", r":\(\)\s*\{", r"\bwipefs\b",
    r"\b(drop|truncate)\s+(table|database|schema)\b", r"\bdelete\s+from\b", r"\bgit\s+push\b.*(-f|--force)",
    r"\bvirsh\s+(destroy|undefine)\b", r"\bfdisk\b|\bparted\b|\blvremove\b|\bvgremove\b|\bpvremove\b",
    r">\s*/(etc|boot|usr|bin|sbin|lib)\b", r"\bmv\s+.*\s+/dev/null\b", r"\bsed\s+-i\b.*\s/etc/",
    r"\bRemove-Item\b.*-Recurse", r"\bFormat-Volume\b", r"\bStop-Computer\b|\bRestart-Computer\b",
    r"\bdel\s+/[sq]\b", r"\brd\s+/s\b", r"\bnetsh\s+.*\b(delete|reset)\b", r"\breg\s+delete\b",
]
DANGER_RX = [re.compile(p, re.I) for p in DANGEROUS]

SAFE_PREFIXES = [
    "ls", "ll", "cat", "head", "tail", "grep", "egrep", "fgrep", "zgrep", "zcat", "xzcat", "bzcat", "awk", "wc", "sort",
    "uniq", "cut", "tr", "column", "jq", "yq", "df", "du", "free", "uptime", "uname", "hostname", "whoami", "id",
    "date", "ps", "top -b", "pidof", "pgrep", "ss", "netstat", "ip a", "ip addr", "ip r", "ip route", "ip link",
    "ip -", "ifconfig", "ping -c", "nslookup", "dig", "host ", "journalctl", "systemctl status", "systemctl is-",
    "systemctl list-", "systemctl show", "systemctl cat", "kubectl get", "kubectl describe", "kubectl logs",
    "kubectl top", "kubectl version", "kubectl explain", "kubectl api-resources", "kubectl api-versions",
    "kubectl config get", "kubectl config current-context", "kubectl config view", "kubectl cluster-info",
    "kubectl auth can-i", "kubectl events", "helm list", "helm ls", "helm status", "helm get", "helm history",
    "helm version", "helm show", "flux get", "flux logs", "flux check", "flux version", "flux tree", "flux stats",
    "crictl ps", "crictl pods", "crictl logs", "crictl images", "crictl inspect", "crictl stats",
    "docker ps", "docker logs", "docker inspect", "docker images", "docker stats --no-stream", "podman ps",
    "podman logs", "lsblk", "blkid", "findmnt", "mount", "env", "printenv", "echo", "printf", "which", "type ",
    "stat", "file ", "md5sum", "sha1sum", "sha256sum", "openssl x509", "openssl s_client", "timedatectl",
    "rpm -q", "dnf list", "yum list", "dpkg -l", "apt list", "nc -z", "test ", "[ ", "pwd", "history", "last",
    "w", "who", "dmesg", "sestatus", "getenforce", "sshd -T", "lscpu", "lsmem", "nproc", "vmstat", "iostat",
    "mpstat", "sar", "free -", "cat /proc", "readlink", "realpath", "basename", "dirname", "sed -n", "less",
    "more", "strings", "base64 -d", "xxd", "od ", "diff", "cmp", "comm", "nl", "tac", "rev", "seq", "true",
    "false", "sleep", "timeout", "time ", "chronyc", "ntpq", "getent", "groups", "ulimit -a", "sysctl -a",
    "sysctl -n", "lsof", "fuser", "traceroute", "tracepath", "mtr -r", "curl -s", "curl -I", "curl -k", "curl -v",
    "curl --head", "wget -qO-", "wget -O-", "etcdctl get", "etcdctl endpoint", "etcdctl member list", "rke2 -v",
    "Get-", "Test-NetConnection", "Resolve-DnsName", "ipconfig", "tasklist", "systeminfo", "dir", "type ",
    "find ", "locate", "tree", "watch -n", "cd ",
]

UNSAFE_IN_SAFE = re.compile(r"(-delete\b|-exec\b|-execdir\b|\s-X\s*(POST|PUT|DELETE|PATCH)|\s(-d|--data\S*)\s|"
                            r"\s-o\s|\s--output\s|-T\s|--upload-file)", re.I)
REDIRECT = re.compile(r"(?<![0-9&])>{1,2}\s*(?!/dev/null|&1|&2)\S")


_BOOL_FLAGS = {"-A", "--all-namespaces", "--insecure-skip-tls-verify", "-w", "--watch", "--debug", "-v"}
_GLOBAL_CLI = {"kubectl", "oc", "helm", "flux", "crictl", "etcdctl"}


def _strip_global_flags(seg: str) -> str:
    """'kubectl --context X -n Y get pods' -> 'kubectl get pods' so prefix matching works."""
    parts = seg.split()
    if not parts or parts[0] not in _GLOBAL_CLI:
        return seg
    i = 1
    while i < len(parts) and parts[i].startswith("-"):
        f = parts[i]
        i += 1 if ("=" in f or f in _BOOL_FLAGS or re.fullmatch(r"-v=?\d+", f)) else 2
    return " ".join([parts[0]] + parts[i:])


_DASH_O_FORMAT = {"kubectl", "oc", "helm", "flux", "crictl", "ps", "journalctl", "grep", "egrep", "zgrep", "find", "lsblk", "findmnt", "df"}

# Commands whose name looks read-only but whose options change something: they need an approval of their own.
CHANGES = re.compile(
    r"\bip\b[^|;&\n]*\s(set|add|del|delete|flush|replace|change|append|up|down)\b|\bdate\s+(-s|--set)|\bhostname\s+[^-|;&\s]"
    r"|\bdmesg\s+(-\w*[cC]|--clear)|\bhistory\s+-[cdaw]|\bss\s+(-\w*K|--kill)|\bfuser\s[^|;&]*-\w*k"
    r"|\bjournalctl\b[^|;&]*--(vacuum|rotate|flush)|\btimedatectl\s+set-|\bmount\s+(?!-[lt]\b)\S|\bifconfig\s+\S+\s+\S"
    r"|\bchronyc\b(?!\s+(-n\s+)?(sources|sourcestats|tracking|activity|ntpdata))"
    r"|\bfind\b[^|;&]*\s-(ok|okdir|fprint\w*|fls)\b|\bxxd\s+-r|\bg?awk\b.*(system\s*\(|\bprintf?\b[^}]*>|\|\s*getline|\|\s*\")"
    r"|\bsed\b\s+-n\s.*(\bw\s+\S|/e['\"\s])|\bless\s+\+!|\bcurl\b[^|;&]*\s(-O|-F|--form|--remote-name|--json)\b", re.I)
# Read-only, but the output is a credential: never auto-run, because the output goes to the AI model.
SENSITIVE = re.compile(r"\b(kubectl|oc)\b[^|;&\n]*\ssecrets?\b|config\s+view\b[^|;&]*--raw|/etc/(g?shadow|sudoers)|\bid_(rsa|dsa|ecdsa|ed25519)\b(?!\.pub)"
                       r"|\.kube/config|\.(ppk|key|p12|pfx|jks)\b|\.aws/credentials|\.netrc|\bhelm\s+get\s+(values|all)\b", re.I)


def _mask_quotes(c: str, keep_double: bool = False) -> str | None:
    """Replace quoted text by Q, reading left to right as a shell does (keep_double: leave "..." as it is, because the
    shell still runs $(...) in it). None when a quote is never closed."""
    out, i = [], 0
    while i < len(c):
        ch = c[i]
        if ch == "\\":
            out.append("\\Q")
            i += 2
        elif ch in "'\"":
            j = i + 1
            while j < len(c) and c[j] != ch:
                j += 2 if ch == '"' and c[j] == "\\" else 1
            if j >= len(c):
                return None
            out.append(c[i:j + 1] if keep_double and ch == '"' else ch + "Q" + ch)
            i = j + 1
        else:
            out.append(ch)
            i += 1
    return "".join(out)


# The user's own patterns (Settings > AI agent > Advanced). Set by the App; used wherever a command is judged: cards, colours,
# Collect, snippets, typed keys and edited commands.
own_patterns = lambda: ([], [])  # noqa: E731


def classify(cmd: str, extra_danger: list[str] | None = None, extra_safe: list[str] | None = None) -> str:
    c = (cmd or "").strip()
    if not c:
        return "safe"
    if extra_danger is None and extra_safe is None:
        extra_danger, extra_safe = own_patterns()
    for rx in DANGER_RX:
        if rx.search(c):
            return "dangerous"
    for p in extra_danger or []:
        try:
            if re.search(p, c, re.I):
                return "dangerous"
        except re.error:
            pass
    masked = _mask_quotes(c)
    if masked is None or REDIRECT.search(masked) or "tee " in c or re.search(r"[<>]\(", masked):
        return "normal"                                  # unbalanced quotes, file writes, process substitution
    if re.search(r"\bsudo\b|\bsu\s", c) or SENSITIVE.search(c) or CHANGES.search(c):
        return "normal"
    # $(...) and `...` run commands of their own: each must be safe too; nested ones are not analysed
    for a, b in re.findall(r"\$\(([^)]*)\)|`([^`]*)`", _mask_quotes(c, keep_double=True) or c):
        sub = a or b
        if "$(" in sub or "`" in sub or classify(sub, extra_danger, extra_safe) != "safe":
            return "normal"
    # quote-aware: |, ;, && inside quotes (grep -E 'error|fail', awk '{print $1; ...}') are data, not shell operators
    segments = re.split(r"\|\||&&|;|\||\n|(?<![>&])&(?![>&\d])", re.sub(r"\$\([^)]*\)|`[^`]*`", "X", masked))
    prefixes = SAFE_PREFIXES + list(extra_safe or [])
    for seg in segments:
        s = seg.strip().lstrip("(").rstrip(")").strip()
        s = re.sub(r"^(\w+=\S+\s+)+", "", s)  # VAR=x cmd
        while True:                             # timeout 5 CMD / time CMD / env A=b CMD / watch -n 2 CMD: judge CMD
            inner = re.sub(r"^(?:timeout|time|env|watch|nice|nohup)\s+(?:(?:-\S+|\d[\w.]*|\w+=\S*)\s+)*(?=[A-Za-z/.])", "", s)
            if inner == s:
                break
            s = inner
        s = _strip_global_flags(s)
        if not s or s == "X":
            continue
        test = " " + s + " "
        if s.split()[0] in _DASH_O_FORMAT:      # "-o wide" picks an output format here, it does not write a file
            test = re.sub(r"\s-o\s", " ", test)
        if UNSAFE_IN_SAFE.search(test):
            return "normal"
        if not any(s == p.strip() or s.startswith(p if p.endswith((" ", "-")) else p + " ") or s == p for p in prefixes):
            return "normal"
    return "safe"


def decide(mode: str, risk: str) -> str:
    """-> 'allow' | 'ask' | 'deny'"""
    if risk == "dangerous":
        return "deny" if mode == "readonly" else "ask"
    if risk in ("safe", "read"):
        return "allow"
    if mode == "readonly":
        return "deny"
    if mode == "auto":
        return "allow"
    return "ask"


IMPACT_RULES = [
    (r"\bsystemctl\s+(restart|stop)\s+\S*sshd?\b|\bservice\s+sshd?\s+restart", "Restarts SSH daemon: may drop the current SSH connection and lock out new logins if the config is broken."),
    (r"\bsystemctl\s+reload\s+\S*sshd?\b", "Reloads SSH daemon config: existing sessions stay up; a broken sshd_config could block NEW logins (validate with 'sshd -t' first)."),
    (r"\bsystemctl\s+(restart|stop|disable|mask)\b|\bservice\s+\S+\s+(stop|restart|force-reload)\b",
     "Stops/restarts a system service: dependent traffic will be interrupted."),
    (r"\bkubectl\b.*\bdelete\b", "Deletes Kubernetes objects: pods restart / data may be lost; controllers may recreate them."),
    (r"\bkubectl\b.*\b(drain|cordon)\b", "Evicts/blocks workloads on a node: capacity drops, pods get rescheduled."),
    (r"\bkubectl\b.*\b(apply|patch|edit|replace|scale|set|rollout)\b", "Changes live Kubernetes state: rolling restarts possible; GitOps (Flux) may revert or conflict."),
    (r"\bhelm\s+(upgrade|install|rollback|uninstall|delete)\b", "Changes a Helm release: pods will roll; uninstall removes resources."),
    (r"\bflux\s+(suspend|resume|reconcile|delete)\b", "Changes Flux reconciliation: drift may be applied or left unmanaged."),
    (r"\bsed\s+-i\b|\btee\b|(?<![0-9&])>{1,2}\s*(?!/dev/null|&1|&2)\S", "Modifies files on the target: keep a backup (the agent should create *.bak first)."),
    (r"/etc/ssh/sshd_config", "Edits SSH server configuration."),
    (r"\biptables\b|\bfirewall-cmd\b|\bnetsh\s+advfirewall\b|\bNew-NetFirewallRule\b|\bufw\b", "Changes firewall rules: may open/close network access."),
    (r"\bkill(all)?\b|\bpkill\b|\bStop-Process\b|\btaskkill\b", "Terminates processes: the program holding the resource will stop."),
    (r"\bsudo\b|\bsu\s|-Verb\s+RunAs", "Runs with elevated privileges."),
    (r"\brm\b|\bRemove-Item\b|\bdel\b", "Deletes files."),
    (r"\breboot\b|\bshutdown\b|\bRestart-Computer\b", "Reboots / powers off the host: ALL sessions and services on it go down."),
    (r"\b(crontab|at)\b", "Changes scheduled jobs."),
    (r"\b(useradd|usermod|userdel|passwd|chpasswd)\b", "Changes user accounts / credentials."),
]
IMPACT_RX = [(re.compile(p, re.I), w) for p, w in IMPACT_RULES]


def impact(cmd: str) -> list[str]:
    seen, out = set(), []
    for rx, w in IMPACT_RX:
        if rx.search(cmd or "") and w not in seen:
            seen.add(w)
            out.append(w)
    return out
