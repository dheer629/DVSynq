"""Command risk classification for the AI agent.

safe      -> read-only, auto-run in 'ask' and 'readonly' modes
normal    -> needs approval in 'ask', auto in 'auto', denied in 'readonly'
dangerous -> always needs explicit approval (never auto), denied in 'readonly'
"""
from __future__ import annotations

import re

# "The rest of this command": up to the next | ; & or line end
_R = r"[^|;&\n]*?"
_CLOUD = r"\b(az|gcloud|gsutil|openstack|doctl|oci|ibmcloud|eksctl|hcloud|linode-cli|gh|glab|velero|lxc|incus|skopeo|vault|consul|nomad|rclone|heroku|argocd|rancher)\b"
DANGEROUS = [
    # files and disks
    r"\brm\s+(?!--?(help|version)\b)\S", r"\bunlink\s+\S", r"\bfind\b.*\s-delete\b", r"\bmkfs\b", r"\bmkswap\b", r"\bdd\s+.*\bof=(?!/dev/null\b)", r"\bshred\s",
    r"\bfind\b.*\s-(exec|execdir|ok|okdir)\s+(\S*/)?(rm|rmdir|unlink|shred|kill)\b", rf"\bxargs\b{_R}\s(\S*/)?(rm|rmdir|unlink|shred|kill|killall)\b",
    r"\btruncate\s", rf"\brsync\b{_R}\s--(delete|remove-source-files)", r"\bmv\s+.*\s+/dev/null\b", r"\bwipefs\s", r"\bblkdiscard\b", r"\b(lv|vg|pv)(remove|reduce)\b",
    r"\b(c|s|sg)?fdisk\s+(?!(-\w*[lpv]|--(list|print|help|version|verify))\b)\S", r"\bgdisk\s+(?!-l)\S", r"\bsgdisk\s+(?!-\w*[pi]\b|--(print|info|help|version|verify)\b)\S", r"\bparted\s+(?!(-l|--list|--help|--version)\b)(?!.*\bprint\b)\S",
    r"\bzfs\s+(destroy|rollback)\b", r"\bzpool\s+(destroy|labelclear|remove|offline)\b", rf"\bmdadm\b{_R}\s(--(zero-superblock|stop|remove|fail)|-S)\b",
    r"\bcryptsetup\s+(luksformat|lukserase|erase)\b", r"\bnvme\s+(format|sanitize)\b", r"\bbtrfs\s+sub\w*\s+delete\b", rf"\bhdparm\b{_R}--security-erase",
    rf"\bch(mod|own|grp)\b{_R}\s(?-i:-\w*R\w*|--recursive)\b", r">\s*/(etc|boot|usr|bin|sbin|lib)\b", r">\s*/dev/(sd|hd|vd|xvd|nvme|mapper|disk|dm-)", rf"\btee\b{_R}\s/(etc|boot|usr|bin|sbin|lib)/",
    rf"\bsed\b{_R}\s(-\w*i\S*|--in-place\S*)\s.*\s['\"]?/etc/",
    # the host, its services, users and packages
    r"\b(shutdown|reboot|poweroff|halt)\b", r"\b(tel)?init\s+[016]\b", rf"\bkill(all)?\s+{_R}-(s\s*)?(9|(SIG)?KILL)\b", r"\bkillall\s+(?!-l)\S", r"\bpkill\b",
    rf"\bsystemctl\b{_R}\s(stop|restart|try-restart|reload-or-restart|disable|mask|kill|isolate|poweroff|reboot|halt|rescue|emergency|suspend|hibernate)\b",
    r"\bservice\s+\S+\s+(stop|restart|force-reload)\b",          # SysV form: same risk as systemctl restart/stop
    r"(^|[;&|]\s*)(sudo\s+(-\S+\s+)*)?(/etc/init\.d/|initctl\s+(stop|restart)\s)\S*",
    r"(?<![\w.-])(?<!/etc/)(?<!getent )(userdel|groupdel|passwd|chpasswd|usermod|deluser|delgroup)\b(?!\s*:|\.\w)", rf"\bcrontab\b{_R}\s-\w*r\w*", r":\(\)\s*\{",
    rf"\b(apt|apt-get|aptitude|dnf\d?|microdnf|yum|zypper|snap|flatpak)\b{_R}\s(remove|purge|autoremove|erase|rm|uninstall)\b",
    r"\brpm\s+(-\w*e\w*\s|--erase\b)(?!.*-q)", r"\bdpkg\s+(?-i:-r|-P|--remove|--purge)\b", r"\bpacman\s+(?-i:-R)", r"\bapk\s+del\b",
    r"\btmux\s+kill-(session|server|window|pane)\b",
    # network: these can also cut the connection you work on
    rf"\bip6?tables\b{_R}\s((?-i:-[FXDP])|--flush|--delete\S*|--policy)(\s|$)", r"\bfirewall-cmd\b.*--(remove|reload|panic-on|complete-reload)", rf"\bnft\b{_R}\s(delete|flush|destroy)\b",
    rf"\bufw\b{_R}\s(delete|reset|disable|enable)\b", r"\bipset\s+(destroy|flush)\b", rf"\bip\b{_R}\s(del|delete|flush|down)\b", r"\bifconfig\s+\S+\s+down\b", r"\bifdown\s",
    rf"\bnmcli\b{_R}\s(down|delete|disconnect|off)\b",
    # Kubernetes, containers, virtual machines
    r"\b(kubectl|oc)\b[^|;&]*?\s(delete|drain|cordon|uncordon|scale|edit|apply|patch|replace|taint|set|annotate|label|create|expose|autoscale|rollout\s+(restart|undo))\b",
    r"\bhelm\b[^|;&]*?\s(uninstall|delete|rollback|upgrade|install)\b", r"\bflux\b[^|;&]*?\s(suspend|delete|uninstall)\b", rf"\bhelmfile\b{_R}\s(destroy|delete|apply|sync)\b",
    rf"\b(docker|docker-compose|podman|podman-compose|nerdctl|crictl)\b{_R}\s(rm|rmi|rmp|stopp|kill|stop|restart|prune|down|leave)\b",
    r"\bkubeadm\s+reset\b", r"\b(rke2|k3s)-(uninstall|killall|agent-uninstall)", r"\betcdctl\b[^|;&]*?\s(del|member\s+remove|snapshot\s+restore)\b",
    r"\bvirsh\b[^|;&]*?\s(destroy|undefine|shutdown|reset|pool-delete|pool-destroy|vol-delete|vol-wipe|net-destroy|snapshot-delete|snapshot-revert)\b", r"\blxc-(destroy|stop)\b",
    # cloud and infrastructure as code
    r"\b(terraform|tofu|terragrunt)\s+(-\S+\s+)*(destroy|apply|taint|force-unlock|state\s+(rm|mv|push)|workspace\s+delete|run-all\s+(apply|destroy))\b", rf"\bpulumi\b{_R}\s(destroy|up)\b",
    rf"\baws\b{_R}\s([a-z]+-)?(delete|terminate|purge|deregister|destroy|stop|reboot|reset|revoke|disable|remove)-\S", rf"\baws\s+{_R}\bs3\s+(rm|rb)\b", rf"\baws\s+{_R}\bs3\s+sync\b{_R}\s--delete\b",
    rf"{_CLOUD}{_R}\s(delete|destroy|purge|terminate|deallocate|remove|rm|rb|stop|restart|reset|undelete-secret)\b",
    # git and databases
    rf"\bgit\b{_R}\s(reset\s{_R}--hard\b|clean\s{_R}(-\w*f|--force)|branch\s{_R}((?-i:-D)\b|--delete\s+--force)|stash\s+(drop|clear)|checkout\s+(--\s+)?\.(\s|$)|filter-branch\b|filter-repo\b|reflog\s+expire|restore\s+(?!\s*(--staged|-S)\s+(?!.*(--worktree|-W)\b))\S|branch\s+(-d|--delete)\b|tag\s+(-d|--delete)\b|worktree\s+(remove|prune)\b|clean\s+(-i|--interactive)\b|notes\s+(remove|prune)\b|update-ref\s+(-d|--delete)\b|symbolic-ref\s+(-d|--delete)\b|replace\s+(-d|--delete)\b|remote\s+(rm|remove)\b|prune\b|obliterate\b|clear(-soft)?\b|undo\b|reset-file\b|delete-\S+)",
    rf"\bgit\b{_R}\spush\b{_R}\s(-\w*f\w*\b|--force|--delete|--mirror|--prune|-d\b|:\S|\+\S)",
    r"\b(drop|truncate)\s+(table|database|schema|user|role|index|view|owned|tablespace|keyspace|collection)\b", r"\bdelete\s+from\b", r"\bdrop(db|user)\s+\S", r"\bflush(all|db)\b", r"\bdropDatabase\b",
    # programs from the internet, run at once
    r"\b(curl|wget)\b[^;&\n]*\|\s*(sudo\s+(-\S+\s+)*)?(\S*/)?(((ba|z|k|da|a)?sh\b|(python\d?|perl|ruby)\s*(-\s*)?($|[;&|])))", r"\b(ba|z|k|da)?sh\s+(-c\s+[\"']?\$|<)\(\s*(curl|wget)\b",
    r"\bbase(64|32)\b[^;&\n]*\s(-\w*[dD]\w*|--decode)\b[^;&\n]*\|\s*(sudo\s+)?(\S*/)?((ba|z|k|da)?sh|python\d?|perl|ruby)\b", r"\beval\b[^\n]*\b(curl|wget|base64)\b",
    # a door to this host for somebody else, and hiding what was done
    r"/dev/(tcp|udp)/", r"\b(nc|ncat|netcat)\b[^|;&\n]*\s(-\w*[ec]\w*\s+\S*(sh|cmd|powershell)\S*|--(sh-)?exec)", r"\bsocat\b[^\n]*\bexec:", r"\bhistory\s+-c\b|\bunset\s+HISTFILE\b|HISTFILE=/dev/null",
    r"\bsetenforce\s+0\b", r"\bauditctl\s+-[De]\b",
    # virtual machines, snapshots, kernel and system: found with the 31,358 commands of the tldr pages
    r"\b(qm|pct)\b[^|;&\n]*\s(destroy|stop|shutdown|reboot|reset|suspend|delsnapshot|rollback|unlink)\b", r"\b(qm|pct|pvenode)\b[^|;&\n]*\s--delete\b", r"\bpvecm\s+delnode\b", r"\b(pvesm|pveam)\s+(free|remove)\b", r"\bpveum\b[^|;&\n]*\sdelete\b",
    r"\bvagrant\b[^|;&\n]*\s(destroy|halt|suspend|reload|delete|remove|uninstall)\b", r"\bsnapper\b[^|;&\n]*\s(delete|undochange|rollback)\b", r"\bbtrfs\s+dev\w*\s+(remove|delete)\b", r"\bcryptsetup\s+(close|remove|luksclose)\b", r"\blvconvert\b[^|;&\n]*\s(--mirrors|-m)\s*0\b",
    r"\brmmod\s+(?!--help)\S", r"\bmodprobe\b[^|;&\n]*\s(-r|--remove)\b", r"\bipcrm\s+(?!--help)\S", r"\bipset\b[^|;&\n]*\s(del|destroy|flush)\b", r"\bjournalctl\b[^|;&\n]*\s--vacuum", r"\bsystemctl\b[^|;&\n]*\s(kexec|preset-all|hybrid-sleep|suspend-then-hibernate|soft-reboot|set-default)\b",
    r"\bkill\s+(?!-(l|L|0|HUP|SIGHUP|1|USR[12]|SIGUSR[12]|CONT|SIGCONT)\b)(?!--(list|table|help|version)\b)(?!-s\s*(0|(SIG)?(HUP|USR[12]|CONT))\b)(?!%)\S", r"\b(gitlab-ctl|gitlab-runner|supervisorctl|pm2|rc-service|launchctl|rabbitmq-service|pve-firewall|apachectl|apache2ctl)\b[^|;&\n]*\s(restart|stop|delete|remove|kill|unload|bootout|unregister|shutdown)\b",
    r"\bflatpak\s+remote-delete\b", r"\b(pip[\d.]*|pipx|pipenv|npm|pnpm|yarn|gem|cargo|brew|conda|choco|winget|scoop|krew)\s+(uninstall|remove|rm|un)\s", r"\bnpm\s+(prune|unpublish|deprecate|team\s+destroy|token\s+revoke)\b", r"\bpulumi\b[^|;&\n]*\sstate\s+delete\b", r"\bduplicity\s+(remove-\S+|cleanup)", r"\bipfs\s+repo\s+gc\b",
    # one line of a script language that deletes
    r"\b(python\d?(\.\d+)?|perl|ruby|node)\b[^\n]*\s-\w*e?c?\b[^\n]*(rmtree|os\.(remove|unlink|rmdir|system)|subprocess|\bunlink\b|rm_rf|rmSync|child_process)",
    # emptied or overwritten files, disks
    r"(^|[;&|]\s*)(sudo\s+)?(:|true)?\s*>\s*(?!/dev/(null|stderr|stdout|tty)\b)/?[\w./~$-]+\s*($|[;&|])", r"\bcp\s+(-\S+\s+)*/dev/(null|zero)\s", r"\s(-out|-o|--output)[\s=]+/dev/(sd|hd|vd|xvd|nvme|mapper)",
    r"\bmv\s+(-\S+\s+)*/(etc|usr|var|boot|bin|sbin|lib\w*|home|opt|root|data)/?\s", r"\bumount\b[^|;&\n]*\s-\w*[lf]", r"\bswapoff\s+-a\b",
    # databases, queues, search, backups, secrets
    r"\bupdate\s+\S+\s+set\b(?!.*\bwhere\b)", r"\bmysqladmin\b[^|;&\n]*\s(drop|shutdown)\b", r"\bpatronictl\b[^|;&\n]*\s(remove|reinit|failover|switchover|restart|pause)\b", r"\bpg_(resetwal|resetxlog|dropcluster)\b",
    r"\bpg_ctl\b[^|;&\n]*\s(stop|restart|promote)\b", r"\bkafka-(topics|consumer-groups|acls|delete-records|configs)(\.sh)?\b[^|;&\n]*\s--(delete|execute|reset-offsets)\b|\bkafka-delete-records\b",
    r"\brabbitmqctl\b[^|;&\n]*\s(reset|force_reset|stop\w*|delete_\w+|purge_queue|forget_cluster_node)\b", r"\bcurl\b[^|;&\n]*\s(-X\s*['\"]?|--request[\s=]+['\"]?)DELETE\b",
    r"\brestic\b[^|;&\n]*\s(forget|prune)\b", r"\bborg\s+(delete|prune)\b", r"\bvault\b[^|;&\n]*\s(seal|revoke|disable)\b", r"\bpodman\s+system\s+reset\b",
    # Windows
    r"\b(del|erase)\s+(\S+\s+)*/[sqf]\b", r"(^|[;&|]\s*)format\s+[a-z]:", r"(^|[;&|]\s*)diskpart\b", r"\bvssadmin\s+delete\b", r"\bbcdedit\s+/(set|delete)", r"\bcipher\s+/w", r"\bClear-(Disk|Content|EventLog)\b",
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

UNSAFE_IN_SAFE = re.compile(r"(-delete\b|-exec\b|-execdir\b|\s-o\s)", re.I)
# Output that goes nowhere: > /dev/null, 2>&1, &> /dev/null. Every other > writes a file, also 2> and &>.
HARMLESS_OUT = re.compile(r"(?:&|\d)?>{1,2}\s*(?:/dev/(?:null|stdout|stderr)(?![\w./-])|&\s*[\d-](?!\w))")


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
    r"|\bsed\b\s+-n\s.*(\bw\s+\S|/e['\"\s])|\bless\s+\+!|\bcurl\b[^|;&]*\s((?-i:-O|-F)|--form|--remote-name|--json)\b", re.I)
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


# Programs that only read, unless one of these options is given: (short option letters, start of long options)
WRITES = {
    "sort": ("o", ("--o", "--compress-prog")), "sed": ("i", ("--i",)), "tree": ("o", ()), "sar": ("o", ()), "less": ("oOk", ("--log", "--LOG", "--lesskey")),
    "yq": ("is", ("--inplace", "--in-place", "--split")), "awk": ("ifoEl", ("--include", "--file", "--exec", "--load", "--pretty", "--dump", "--profile")), "xxd": ("r", ("--revert",)),
    "hostname": ("Fb", ("--file", "--boot")), "dmesg": ("cCDEn", ("--clear", "--read-clear", "--console")), "history": ("cdanrwsp", ()), "file": ("C", ("--compile",)),
    "date": ("s", ("--s",)), "sysctl": ("wp", ("--write", "--load", "--system")), "rpm": ("", ("--pipe",)), "kubectl": ("", ("--output-dir",)), "fuser": ("k", ("--kill",)),
    "journalctl": ("", ("--vacuum", "--rotate", "--flush", "--sync", "--relinquish", "--smart-relinquish", "--setup-keys", "--update-catalog")),
}
TAKES_VALUE = {"sort": "ktST", "sed": "el", "tree": "LPI", "sar": "nPesif", "less": "xypPtTbhjz", "yq": "poI", "awk": "Fv", "xxd": "lscgnoR", "dmesg": "lfs", "date": "drf", "uniq": "fsw"}
CURL_VALUE, CURL_WRITES = "HmwubxeArytYzCUPE", "dFTOJKcDQ"
WRAPPERS = ("timeout", "time", "env", "watch", "nice", "nohup")
# VAR=x cmd: these make a program start or load something else
LOADS = re.compile(r"^(?:\w+=\S*\s+)*(?:LD_\w+|DYLD_\w+|PATH|IFS|BASH_ENV|ENV|\w*PAGER|LESSOPEN|LESSCLOSE|PROMPT_COMMAND|KUBECTL_\w+|KUBE_EDITOR|EDITOR)=")


def _options(words: list[str], valued: str):
    """-> (option letter or --long, its value or None) and ("", word) for the rest; -uo f and -of are understood."""
    i = 0
    while i < len(words):
        w = words[i]
        i += 1
        if w.startswith("--") and len(w) > 2:
            name, eq, v = w.partition("=")
            yield name, v if eq else (words[i] if i < len(words) else "")
        elif len(w) > 1 and w[0] == "-":
            for n, ch in enumerate(w[1:], 2):
                if ch in valued:
                    if not w[n:]:
                        i += 1
                    yield ch, w[n:] or (words[i - 1] if i <= len(words) else "")
                    break
                yield ch, None
        else:
            yield "", w


def _writes(seg: str) -> bool:
    """A command with a read-only name whose options or arguments make it change something."""
    words = re.sub(r"<\s*\S+", " ", seg).split() or [""]            # < file only reads
    name, args = words[0], words[1:]
    if name in ("egrep", "fgrep", "grep"):
        return False
    if name == "curl":
        for o, v in _options(args, CURL_VALUE + CURL_WRITES + "oX"):
            if o == "o" or o == "--output":
                if v not in ("/dev/null", "-"):
                    return True
            elif o == "X" or o == "--request":
                if (v or "").upper() not in ("GET", "HEAD", "OPTIONS"):
                    return True
            elif (o and o in CURL_WRITES and not (o == "D" and v == "-")) or o.startswith((
                    "--data", "--form", "--json", "--upload", "--remote-", "--config", "--cookie-jar", "--dump-header", "--trace", "--stderr", "--etag-save",
                    "--hsts", "--alt-svc", "--libcurl", "--quote", "--url-query", "--output-dir", "--mail", "--create-dirs", "--ftp-create", "--post")):
                return True
        return False
    if name == "wget":
        return any(o in ("o", "a", "i", "e", "P", "x", "m", "r", "--execute", "--input-file") or o.startswith(("--post", "--method", "--body", "--output-f", "--append", "--save", "--warc", "--config", "--mirror", "--recursive"))
                   or (o == "O" and v != "-") for o, v in _options(args, "OoaietPTUQwlARDIX"))
    if name == "openssl":
        return any(w in ("-out", "-writerand", "-CAcreateserial") for w in args)
    if name == "ip":
        return any(re.match(r"-(b|ba\w*|force)$", w) for w in args)
    if name in ("uniq", "xxd", "date"):
        plain = [v for o, v in _options(args, TAKES_VALUE[name]) if not o]
        if name == "date" and any(not v.startswith(("+", "'", '"')) and args[args.index(v) - 1] not in ("--date", "--reference", "--file", "--rfc-3339") for v in plain):
            return True                                  # date 122618002026 sets the clock
        if name != "date" and len(plain) > 1:
            return True                                  # uniq IN OUT, xxd IN OUT
    if name == "sysctl" and any("=" in w for w in args):
        return True
    if name == "yq" and any(w in ("write", "w", "delete", "d", "merge", "m", "prefix", "new") for w in args[:1]):
        return True
    letters, longs = WRITES.get(name, ("", ()))
    return any((o and len(o) == 1 and o in letters) or (longs and o.startswith(longs)) for o, _ in _options(args, "".join(x for x in TAKES_VALUE.get(name, "") if x not in letters)))


# The user's own patterns (Settings > AI agent > Advanced). Set by the App; used wherever a command is judged: cards, colours,
# Collect, snippets, typed keys and edited commands.
own_patterns = lambda: ([], [])  # noqa: E731


_SUDO = re.compile(r"\bsudo\s+(?:-[nSEHk]+\s+|-[ug]\s+\S+\s+)*")


_ALIAS = re.compile(r"(^|[;&|(]\s*|\bsudo\s+|\bwatch\s+)(k|kc|tf)(?=\s)")
_DRY = re.compile(r"\s--dry-run(=(client|server)|\b(?!=))")


def plain(c: str) -> str:
    """What the shell runs, without the ways to write a name differently: r""m, \\rm, k for kubectl."""
    c = re.sub(r"\\\n", " ", c)
    c = re.sub(r"(?<=\w)(\"\"|'')(?=\w)|(?<![\w\\'\"])\\(?=[a-z])", "", c)
    return _ALIAS.sub(lambda m: m[1] + {"tf": "terraform"}.get(m[2], "kubectl"), c)


# What cannot be brought back: the question on a production system then wants the name of the system, not only a yes.
LOSS = [(re.compile(p, re.I), what) for p, what in (
    (r"\b(kubectl|oc)\b[^|;&]*?\sdelete\s+(?:(?:-n|--(?:namespace|context|cluster|kubeconfig|user))\s+\S+\s+|-\S+\s+)*(?:[\w.]+,)*(ns|namespaces?|projects?)(?=[\s/,.]|$)", "a whole namespace with everything in it"),
    (r"\b(kubectl|oc)\b[^|;&]*?\sdelete\s+(?:(?:-n|--(?:namespace|context|cluster|kubeconfig|user))\s+\S+\s+|-\S+\s+)*(?:[\w.]+,)*(crds?|customresourcedefinitions?)(?=[\s/,.]|$)", "a resource type and every object of it in all namespaces"),
    (r"\b(kubectl|oc)\b[^|;&]*?\sdelete\s+(?:(?:-n|--(?:namespace|context|cluster|kubeconfig|user))\s+\S+\s+|-\S+\s+)*(?:[\w.]+,)*(pvc?s?|persistentvolume(claim)?s?|statefulsets?|sts)(?=[\s/,.]|$)", "storage, perhaps with its data"),
    (r"\b(kubectl|oc)\b[^|;&]*?\sdelete\s[^|;&]*\s(--all\b|-A\b|--all-namespaces\b)", "every object of this kind"),
    (r"\b(terraform|tofu|terragrunt|pulumi)\b[^|;&]*\sdestroy\b|\bflux\s+uninstall\b|\bkubeadm\s+reset\b|\b(rke2|k3s)-uninstall|\b(eksctl|az\s+aks|gcloud)\b[^|;&]*\sdelete\b[^|;&]*cluster|\baz\s+group\s+delete\b", "infrastructure"),
    (r"\bdrop\s+(database|schema|table|tablespace|keyspace|collection)\b|\bdropdb\b|\btruncate\s+table\b|\bdropDatabase\b|\bflush(all|db)\b|\bdelete\s+from\s+\S+\s*(;|\"|'|$)|\bpg_(dropcluster|resetwal)\b|\bpatronictl\s+remove\b", "data of a database"),
    (r"\betcdctl\b[^|;&]*\sdel\b|\brabbitmqctl\s+(force_)?reset\b|\bkafka-topics\S*\b[^|;&]*--delete\b", "data of the cluster"),
    (r"\bmkfs|\bwipefs\b|\bblkdiscard\b|\bdd\s[^\n]*\bof=/dev/|\b(lv|vg|pv)remove\b|\b(zfs|zpool)\s+destroy\b|(^|[;&|]\s*)format\s+[a-z]:|\bClear-Disk\b", "a disk or volume"),
    (r"\brm\s+(-\S+\s+)*-(\w*[rR]\w*|-recursive)\s(-\S+\s+)*[\"']?(/|~|\$|\*|\.\s*$|\./?\*)", "a folder tree"),
    (r"\bfind\s+[/~$.][^|;&]*(-delete\b|-exec\s+rm\b)", "all files that find lists"),
    (r"\b(qm|pct)\s+destroy\b|\bvagrant\s+destroy\b|\bvirsh\b[^|;&]*\s(undefine|vol-delete|vol-wipe|pool-delete)\b", "a virtual machine or its disk"),
    (r"\baws\s+s3\s+(rb|rm\b[^|;&]*--recursive)|\bgsutil\b[^|;&]*\srm\s+-\w*r|\b(velero|restic|borg)\b[^|;&]*\s(delete|forget|prune)\b", "a storage area or backups"),
)]


def loss(cmd: str) -> str:
    """What this command destroys for good, or nothing."""
    c = plain(cmd or "")
    if _reads_only(c, []) or _dry(c) or _only_tells(c):
        return ""
    return next((what for rx, what in LOSS if rx.search(c)), "")


def _only_tells(c: str) -> bool:
    """One command that only shows its help, a manual page or a list, whatever it is called: docker rmi --help, tldr mkfs, killall --list."""
    m = _mask_quotes(c)
    if m is None or re.search(r"[;|&\n`<>]|\$\(", m):
        return False
    w = re.sub(r"^\s*(sudo\s+)?", "", m).split()
    if not w:
        return False
    if w[0] in ("command", "man"):                        # command NAME runs it, man -P runs a pager
        return w[0] == "man" and not any(x.startswith("-") for x in w[1:]) or w[1:2] in (["-v"], ["-V"])
    runs = re.fullmatch(r"(ba|z|k|da|fi|c|tc)?sh|env|exec|eval|builtin|xargs|nohup|timeout|time|nice|watch|ssh|su|doas|find|parallel|python[\d.]*|perl|ruby|node|awk", w[0])
    return w[0] in ("tldr", "info", "whatis", "apropos", "type", "which") or (len(w) > 1 and w[-1] == "--help" and not runs and "-c" not in w) or (w[0] == "aws" and w[-1] == "help") \
        or (w[0] in ("killall", "passwd", "sgdisk", "wipefs", "pacman", "kubectl", "oc", "systemctl") and bool(_LISTS.match(" ".join(w))))


_LISTS = re.compile(r"killall\s+(--list|-l)$|passwd\s+(--status|-S)(\s+[\w.-]+)?$|sgdisk\s+(--list-types|-L)$|wipefs(\s+(--(no-headings|json|parsable|output[= ]\S+)|-[Jip]))*\s+/dev/[\w/-]+$"
                    r"|pacman\s+-R\w*[ph]\w*(\s|$)|(kubectl|oc)(\s+-\S+(\s+[^-\s]\S*)?)*?\s+(annotate|label)\s[^|]*--list\b|(kubectl|oc)\s+apply\s+view-last-applied\b|systemctl\s+kill\s+(--signal|-s)[= ](help|list)$")


def _dry(c: str) -> bool:
    """A rehearsal: one kubectl, helm or rsync command that only shows what it would do."""
    m = _mask_quotes(c)
    if m is None or re.search(r"[;|&\n`<>]|\$\(", m):
        return False
    return bool(re.match(r"\s*(sudo\s+)?(kubectl|oc|helm)\s", m) and _DRY.search(m) or re.match(r"\s*(sudo\s+)?rsync\s+(-\w*n\w*\s|.*\s(-\w*n\w*|--dry-run)\s)", m))


def classify(cmd: str, extra_danger: list[str] | None = None, extra_safe: list[str] | None = None) -> str:
    c = (cmd or "").strip()
    if not c:
        return "safe"
    if extra_danger is None and extra_safe is None:
        extra_danger, extra_safe = own_patterns()
    for p in extra_danger or []:
        try:
            if re.search(p, c, re.I):
                return "dangerous"
        except re.error:
            pass
    # Only reading, by the built-in list alone: then "reboot" in  grep reboot /var/log/messages  is a word to look for.
    if _reads_only(c, []):
        return "safe"
    if "sudo" in c and _reads_only(_SUDO.sub("", c), []):
        return "normal"
    c = plain(c)
    if any(rx.search(c) for rx in DANGER_RX):
        return "normal" if _dry(c) or _only_tells(c) else "dangerous"
    return "safe" if extra_safe and _reads_only(c, list(extra_safe)) else "normal"


def _reads_only(c: str, extra: list[str]) -> bool:
    masked = _mask_quotes(c)
    if masked is None:
        return False                                     # a quote is never closed
    masked = HARMLESS_OUT.sub(" ", masked)
    if ">" in masked or re.search(r"<\(", masked):
        return False                                     # file writes, process substitution
    if re.search(r"\bsudo\b|\bsu\s", c) or SENSITIVE.search(c) or CHANGES.search(c):
        return False
    # $(...) and `...` run commands of their own: each must only read too; nested ones are not analysed
    for a, b in re.findall(r"\$\(([^)]*)\)|`([^`]*)`", _mask_quotes(c, keep_double=True) or c):
        sub = a or b
        if "$(" in sub or "`" in sub or not _reads_only(sub, extra):
            return False
    # quote-aware: |, ;, && inside quotes (grep -E 'error|fail', awk '{print $1; ...}') are data, not shell operators
    segments = re.split(r"\|\||&&|;|\||\n|&", re.sub(r"\$\([^)]*\)|`[^`]*`", "X", masked))
    prefixes = SAFE_PREFIXES + extra
    for seg in segments:
        s = seg.strip().lstrip("(").rstrip(")").strip()
        if LOADS.match(s):
            return False
        s = re.sub(r"^(\w+=\S+\s+)+", "", s)  # VAR=x cmd
        while True:                             # timeout 5 CMD / time CMD / env A=b CMD / watch -n 2 CMD: judge CMD
            inner = re.sub(r"^(?:timeout|time|env|watch|nice|nohup)\s+(?:(?:-\S+|\d[\w.]*|\w+=\S*)\s+)*(?=[A-Za-z/.])", "", s)
            if inner == s:
                break
            s = inner
        s = _strip_global_flags(s)
        if not s:
            continue
        words = s.split()
        if words[0] in WRAPPERS and len(words) > 1:
            # watch 'CMD' runs what is in the quotes; anything else that is left names a program we did not recognise
            m = re.fullmatch(r"\s*watch\s+(?:-\S+\s+|\d[\d.]*\s+)*(['\"])(.*)\1\s*", c, re.S)
            if len(segments) == 1 and m and m.group(1) not in m.group(2) and _reads_only(m.group(2), extra):
                continue
            return False
        test = " " + s + " "
        if words[0] in _DASH_O_FORMAT or words[0] == "curl":      # "-o wide" picks an output format here, it does not write a file
            test = re.sub(r"\s-o\s", " ", test)
        if UNSAFE_IN_SAFE.search(test) or _writes(s):
            return False
        if not any(s == p.strip() or s.startswith(p if p.endswith((" ", "-")) else p + " ") for p in prefixes):
            return False
    return True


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
