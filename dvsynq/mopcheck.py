"""MOP validator: reads a procedure (from Memory, Documents, a file or pasted text) and reports what is missing, risky or wrong.

It works offline with fixed rules, without AI, and never runs a command: names, versions and results are not looked up on a server.
parse() finds sections and commands in Markdown, plain text, and the text of Word, PDF and HTML files; check() applies the rules.
"""
from __future__ import annotations

import difflib
import html
import re
from collections import Counter
from pathlib import Path

from .ai.explain import CMDS, FLUX, HELM, KUBE, SYSTEMCTL, explain
from .ai.policy import CHANGES, _mask_quotes, _strip_global_flags, classify
from .ai.privacy import SECRET_RULES
from .kb import MARK

MAX_CHARS = 2_000_000
LEVELS = ("error", "warn", "info")

# ------------------------------------------------------------------------------------------------ what a command looks like
_WORDS = set("find test top last date sort cut mount kill watch who which service free host head tail less more install export make vault reboot shutdown "
             "echo file time wait set source stop start run type ping cat login read screen join split at git go nice command env history link id w tree look "
             "flux helm salt chef puppet consul nomad halt mail patch".split())                                      # also ordinary words
PROGRAMS = set(CMDS) | _WORDS | set(
    "kubectl oc helm helmfile flux kustomize istioctl velero argocd calicoctl cilium stern kubectx kubens kubeadm k9s k3s rke rke2 kind minikube crictl ctr nerdctl docker "
    "docker-compose podman podman-compose skopeo buildah systemctl journalctl hostnamectl timedatectl loginctl sudo su grep egrep fgrep zgrep zcat gunzip bzip2 xz unzip zip vi vim "
    "nano ssh-keygen ssh-copy-id sftp ftp telnet dig host nmap tcpdump ethtool ifconfig route arp mtr tracepath nmcli iptables ip6tables nft ufw firewall-cmd ipset getenforce setenforce "
    "semanage restorecon sestatus useradd usermod userdel groupadd passwd chage visudo lsmod modprobe sysctl swapon swapoff mkfs fdisk parted lvs vgs pvs lvextend lvcreate vgextend pvcreate resize2fs "
    "xfs_growfs umount blkid findmnt mdadm rpm dnf yum apt apt-get dpkg zypper snap brew choco winget pip pip3 npm npx yarn node python python3 perl ruby java mvn gradle cmake gcc "
    "terraform tofu terragrunt ansible ansible-playbook ansible-galaxy packer pulumi aws az gcloud gsutil eksctl oci doctl openstack gh glab svn hg jq yq base64 md5sum sha256sum diff cmp "
    "psql pg_dump pg_restore pg_ctl mysql mysqldump sqlplus rman mongosh mongo mongodump redis-cli etcdctl etcdutl cqlsh nodetool kafka-topics kafka-topics.sh kafka-consumer-groups.sh rabbitmqctl nginx apachectl httpd "
    "keytool certbot curl wget nc ncat socat rsync rclone virsh virt-install pcs crm corosync drbdadm haproxy keepalived vmstat iostat mpstat sar strace ltrace pgrep pidof nohup tmux chroot logrotate "
    "exit umask alias unset printenv realpath readlink column nl tac comm join fmt fold paste shuf seq pushd popd bash sh zsh ksh pwsh powershell cmd netsh ipconfig tasklist taskkill robocopy sc reg "
    "dvsynq promtool amtool rook ceph rbd rados gluster zpool zfs getfacl setfacl lsattr chattr crontab update-ca-trust update-ca-certificates dracut grubby needs-restarting subscription-manager".split())
STRONG = PROGRAMS - _WORDS
_PS = re.compile(r"^(Get|Set|New|Remove|Restart|Start|Stop|Test|Invoke|Import|Export|Install|Uninstall|Enable|Disable|Add|Copy|Move|Resolve|Select|Where|Out|Write)-[A-Z]\w+$")
_ENGLISH = set("the a an is are was be to and or with if should will would you your this that these then for of as from when it on by in into after before which must can not all has have".split())
PROMPT = re.compile(r"^\s*(?:\$|PS [^>\n]{0,120}>|[A-Za-z]:\\[^>\n]{0,120}>|\[?[\w.-]+@[\w.-]+[^\n$#]{0,80}[$#]|(?:bash|sh)-[\d.]+[$#])\s+(?=\S)")
BULLET = re.compile(r"^\s*(?:[-*•▪◦+☐☑✓]|\(?\d{1,3}(?:\.\d{1,3})*[.)]|\(?[a-z][.)]|\[[ xX]?\])\s+")
LEAD = re.compile(r"^(?:(?:run|execute|enter|type|issue|use|command|cmd|cli|commands)(?: (?:the )?(?:following )?(?:command)?)?\s*:\s*|(?:run|execute|enter|issue)\s+)(?=\S)", re.I)
VERBS = {"kubectl": set(KUBE) | set("api-versions autoscale run debug attach diff kustomize proxy certificate plugin completion options alpha convert whoami".split()),
         "helm": set(HELM) | set("template repo pull push search lint package dependency env test create plugin registry verify completion secrets diff".split()),
         "systemctl": set(SYSTEMCTL) | set("list-timers list-unit-files list-dependencies unmask reset-failed is-failed try-restart reload-or-restart isolate edit kill daemon-reexec set-default get-default "
                                           "reboot poweroff halt rescue emergency suspend hibernate help set-property show-environment preset link revert list-sockets list-jobs".split()),
         "flux": set(FLUX) | set("bootstrap create export install uninstall trace tree diff build push pull tag version events stats envsubst migrate debug completion list".split())}
VERBS["oc"] = VERBS["kubectl"] | set("login project projects new-project new-app adm status start-build import-image process policy rsh rsync debug image extract observe registry".split())


def _words(s: str) -> list[str]:
    return re.sub(r"^(?:\w+=\S*\s+)+", "", re.sub(r"^sudo\s+(?:-[nSEHki]+\s+|-[ug]\s+\S+\s+)*", "", s.strip())).split()


def _program(s: str) -> str:
    w = _words(s)
    return w[0].rsplit("/", 1)[-1] if w else ""


def looks_like_command(s: str, block: bool = False) -> bool:
    """A line of text that is a command. block: the line stands in a code block, so one word is enough and prose is unlikely."""
    s = s.strip()
    w = _words(s)
    if not w:
        return bool(re.fullmatch(r"\w+=\S+", s)) and block
    p = w[0].rsplit("/", 1)[-1]
    if not (p in PROGRAMS or _PS.match(p) or (block and re.match(r"(\./|/|~/)[\w./-]+$", w[0])) or (block and re.match(r"(for|while|until|if)\s.+", s))):
        return bool(re.match(r"(?:\./|/(?:opt|usr|home|bin|sbin|tmp|srv|var)/)[\w./-]+(\.sh|\.py|\.pl)?(\s|$)", s)) and (block or len(w) > 1 or ".sh" in w[0])
    if block:
        return not re.search(r"[a-z]{2}[.:]$", s) or p in STRONG
    if len(w) < 2 or s.endswith((":", "?")) or re.search(r"[a-z]{3}\.$", s):
        return False
    rest = _mask_quotes(" ".join(w[1:])) or " ".join(w[1:])
    if any(x.lower().strip(",.;:") in _ENGLISH for x in rest.split()):
        return False
    shaped = bool(re.search(r"(^|\s)-{1,2}[A-Za-z]|[/=|>'\"$*]|\w\.\w|\d", rest))
    if p in VERBS:
        v = next((x for x in w[1:] if not x.startswith("-")), "")
        return shaped or v in VERBS[p] or bool(difflib.get_close_matches(v, VERBS[p], 1, .75)) or (p in STRONG and len(w) > 2 and w[1].islower())
    return shaped or (p in STRONG and len(w) <= 5)


# ------------------------------------------------------------------------------------------------ sections
SECTIONS = {   # order matters: "pre-checks" before "checks", "rollback procedure" before "procedure"
    "rollback": r"(?:roll[ -]?back|back[ -]?out|fall[ -]?back|roll-?back|revert|recovery|undo)\b.*|(?:plan|steps|procedure|how) (?:for|to) (?:roll ?back|back ?out|revert|undo).*",
    "prechecks": r"(?:pre[ -]?(?:checks?|validation|verification|health[ -]?checks?|upgrade checks?|change checks?|implementation checks?|activity checks?)|(?:health )?checks? before|before (?:the )?(?:change|upgrade|activity)|initial (?:checks?|state))\b.*",
    "prerequisites": r"(?:pre[ -]?requisites?|pre[ -]?conditions?|requirements?|before you (?:begin|start)|what you need|preparations?|access(?: needed| required)?)\b.*",
    "verification": r"(?:verif\w+|validat\w+|post[ -]?(?:checks?|validation|verification|health[ -]?checks?|upgrade checks?|implementation checks?|change checks?|activity checks?|steps)|(?:health )?checks? after|after (?:the )?(?:change|upgrade|activity)|acceptance(?: tests?| criteria)?|(?:final|smoke) (?:checks?|tests?)|success criteria|test plan)\b.*",
    "impact": r"(?:service |business |customer |expected |user )?impact\b.*|(?:service )?(?:down ?time|outage)\b.*|risks?(?: (?:and|&) (?:impact|mitigations?)| assessment| level)?|severity",
    "purpose": r"(?:purpose|objectives?|overview|introduction|summary|scope|description|goals?|background|meaning|about(?: this.*)?|reason(?: for change)?)\b.*",
    "environment": r"(?:environments?|targets?|target systems?|affected (?:systems?|hosts?|services?|components?)|systems?(?: (?:affected|in scope))?|hosts?|nodes?|clusters?|inventory|sites?|applies to)",
    "contacts": r"(?:contacts?|escalations?|owners?|support|responsib\w+|roles?(?: and responsibilities)?|on[ -]?call|stakeholders?|approv\w+|sign[ -]?off)\b.*",
    "procedure": r"(?:(?:implementation|upgrade|execution|installation|change|detailed|main|maintenance) )?(?:procedures?|steps|activit(?:y|ies)|instructions|tasks|method(?: of procedure)?|implementation|execution|mitigation|resolution|remediation|solution|diagnosis|debugging|investigation)(?: (?:steps|plan|details|procedure))?",
}
_SEC = {k: re.compile(rf"(?:{v})$", re.I) for k, v in SECTIONS.items()}
SECTION_NAMES = {"purpose": "Purpose", "environment": "Environment or target", "impact": "Service impact", "prerequisites": "Prerequisites", "prechecks": "Pre-checks", "procedure": "Steps",
                 "verification": "Verification", "rollback": "Rollback", "contacts": "Contacts or approval", "start": "Start of the document"}
FIELD = re.compile(r"^\s*(?:\|\s*)?\*{0,2}([A-Za-z][A-Za-z /&-]{2,40}?)\*{0,2}\s*(?:[:|]|\t)\s*\*{0,2}\s*(\S.*?)\s*\|?\s*$")
STEP = re.compile(r"^\s*(?:#{1,6}\s*)?\*{0,2}step\s*#?\s*(\d{1,3})((?:\.\d+)*)\b\*{0,2}\s*[:.)\-–—]?\s*(.*)$", re.I)
EXPECT = re.compile(r"^(?:the\s+)?(?:(?:expected|sample|example|desired)\s+(?:results?|outputs?|outcomes?|responses?|state|values?)|expected|expect|output|result|response|you (?:should|will) see|should (?:see|show|return)|sample)\b[^:]{0,60}:?\s*(.*)$", re.I)
LABEL_RB = re.compile(r"^(?:step )?(?:roll[ -]?back|back[ -]?out|undo|revert)(?: (?:step|command|commands|this step))?\s*:\s*(.*)$", re.I)
LABEL_CMD = re.compile(r"^(?:commands?|cmds?|run|execute|cli)(?: to (?:run|execute))?\s*:\s*$", re.I)
SHELL_LANG = re.compile(r"^(bash|sh|shell|zsh|ksh|powershell|ps1|pwsh|cmd|bat|batch)$", re.I)
TERM_LANG = re.compile(r"^(console|terminal|shell-session|shellsession|text|txt|plain|plaintext|none|)$", re.I)


def section_of(title: str) -> str:
    t = re.sub(r"^\s*(?:section\s+)?(?:\d+(?:\.\d+)*[.):]?|[A-Z][.)]|[IVX]+\.)\s+", "", re.sub(r"[*_`#]", "", title)).strip().rstrip(":").strip()
    if not t or len(t) > 70:
        return ""
    return next((k for k, rx in _SEC.items() if rx.match(t)), "")


def _html_text(s: str) -> str:
    """HTML as Markdown, so that headings, lists, tables and code keep their meaning."""
    s = re.sub(r"(?is)<(script|style|head|button)\b.*?</\1>|<!--.*?-->", "", s)
    keep: list[str] = []

    def pre(m):
        body = html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"(?i)<br\s*/?>", "\n", m.group(2)))).strip("\n")
        keep.append(f"\n```{'' if 'exp' in (m.group(1) or '') else 'console'}\n{body}\n```\n")
        return f"\n\x00{len(keep) - 1}\x00\n"
    s = re.sub(r"(?is)<pre\b([^>]*)>(.*?)</pre>", pre, s)
    s = re.sub(r"[ \t]*\n\s*", " ", re.sub(r"(\x00\d+\x00)", r"\1<br>", s))
    s = re.sub(r"(?is)<code\b[^>]*>(.*?)</code>", lambda m: "`" + re.sub(r"<[^>]+>", "", m.group(1)) + "`", s)
    s = re.sub(r"(?i)<h([1-6])\b[^>]*>", lambda m: "\n\n" + "#" * int(m.group(1)) + " ", s)
    s = re.sub(r"(?i)<li\b[^>]*>", "\n- ", s)
    s = re.sub(r"(?i)</t[hd]>\s*(?=<t[hd])", " | ", s)
    s = re.sub(r"(?i)<tr\b[^>]*>", "\n| ", s)
    s = re.sub(r"(?i)</tr>", " |", s)
    s = re.sub(r"(?i)<br\s*/?>|</(p|div|h[1-6]|ul|ol|table|section|article)>", "\n", s)
    s = html.unescape(re.sub(r"<[^>\n]+>", "", s))
    s = re.sub(r"\x00(\d+)\x00", lambda m: keep[int(m.group(1))], s)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(x.rstrip() for x in s.splitlines())).strip() + "\n"


def _open_quote(s: str) -> bool:
    return _mask_quotes(s) is None and (_mask_quotes(re.sub(r"(?m)(^|\s)#.*$", "", s)) is None)


def _open_sub(s: str) -> bool:
    m = _mask_quotes(s) or ""
    return m.count("$(") > m.count(")")


def _join(lines: list[tuple[int, str]]) -> list[tuple[int, str]]:
    """Physical lines of a code block -> whole commands: \\ | && at the end, here-documents, loops, open quotes."""
    out, i = [], 0
    while i < len(lines):
        no, cur = lines[i]
        i += 1
        if not cur.strip() or cur.lstrip().startswith("#"):
            continue
        start = i
        here = re.search(r"<<-?\s*(['\"]?)(\w+)\1", cur)
        if here:
            end = next((j for j in range(i, len(lines)) if lines[j][1].strip() == here.group(2)), None)
            if end is not None:
                cur, i = "\n".join([cur] + [x for _, x in lines[i:end + 1]]), end + 1
        elif re.match(r"\s*(for|while|until|if|case)\b", cur) and not re.search(r"\b(done|fi|esac)\b", cur):
            end = next((j for j in range(i, len(lines)) if re.search(r"^\s*(done|fi|esac)\b", lines[j][1])), None)
            if end is not None:
                cur, i = "\n".join([cur] + [x for _, x in lines[i:end + 1]]), end + 1
        else:
            while i < len(lines) and (re.search(r"(\\|\||&&)\s*$", cur) or re.match(r"\s*(\||&&)", lines[i][1])) and lines[i][1].strip():
                cur, i = re.sub(r"\\\s*$", "", cur).rstrip() + (" " if cur.rstrip().endswith("\\") else "\n") + lines[i][1].strip(), i + 1
            if _open_quote(cur) or _open_sub(cur):
                for j in range(i, min(len(lines), i + 60)):
                    more = "\n".join([cur] + [x for _, x in lines[i:j + 1]])
                    if not _open_quote(more) and not _open_sub(more):
                        cur, i = more, j + 1
                        break
                else:
                    i = start
        out.append((no, cur.strip()))
    return out


def parse(text: str, name: str = "") -> dict:
    """-> {title, headings: [{line, level, text, section}], sections: {key: line}, fields, steps: [{line, n, title, expected}], commands, lines, pages}"""
    ext = Path(name).suffix.lower()
    if ext in (".html", ".htm") or re.match(r"\s*(<!doctype html|<html\b)", text, re.I):
        if re.search(r"(?i)</(p|div|h[1-6]|body|table|pre|li|html)>", text):       # not yet converted (kb.extract_text)
            text = _html_text(text)
        ext = ".html"
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = text.split("\n")
    pdf = ext == ".pdf" or bool(MARK.match(lines[0]))
    md = ext in (".md", ".markdown", ".html") or (not pdf and bool(re.search(r"(?m)^(#{1,4} \S.*\n\s*\n|```)", text)))
    d = {"title": "", "headings": [], "sections": {}, "fields": {}, "steps": [], "commands": [], "lines": lines, "pages": {}, "text": text, "expected": 0, "body": Counter()}
    script = ext in (".sh", ".bash", ".ps1") or lines[0].startswith("#!")
    if script:
        d["script"] = True
        for no, c in _join([(i, x) for i, x in enumerate(lines, 1)]):
            d["commands"].append({"line": no, "text": c, "section": "procedure", "step": None, "block": True, "lang": "ps1" if ext == ".ps1" else "sh"})
        d["title"] = Path(name).stem
        d["pages"] = {}
        return d
    full = max((len(x) for x in lines), default=0) if pdf else 0
    sec, sublevel, step, state, page, numbered = "start", 99, None, "", None, 0
    rb_step = False                                                       # commands under "Rollback:" of one step

    def command(no, c, block=False, lang=""):
        c = c.strip()
        if not c:
            return
        d["commands"].append({"line": no, "text": c, "section": "rollback" if rb_step else sec, "step": step["n"] if step else None, "block": block, "lang": lang, "page": page})
        d["body"][sec] += 1

    def heading(no, level, t):
        nonlocal sec, sublevel, step, state, rb_step, numbered
        state, rb_step = "", False
        t = re.sub(r"[*_`]", "", t).strip().rstrip("#").strip()
        if not t:
            return
        m = STEP.match(t)
        k = "" if m else section_of(t)
        num = re.match(r"(\d+)[.)]?\s", t)
        d["headings"].append({"line": no, "level": level, "text": t, "section": k})
        if not d["title"] and level <= 1 and not (k and level != 1) and not m:
            d["title"] = t
            if not (k and len(d["headings"]) > 1):
                numbered = 0
                return
        if m:
            begin_step(no, m)
            return
        if k:
            if k not in d["sections"]:
                d["sections"][k] = no
            if not (level > sublevel and sec in ("rollback", "verification", "prechecks") and k in ("procedure", "purpose", "environment", "impact")):
                sec, sublevel, step = k, level, None
        elif level <= sublevel:
            if level <= sublevel and sublevel != 99:
                sec, step = "procedure", None                         # a heading of its own, such as "Upgrade the chart"
                sublevel = level
            elif sec == "start" and d["title"]:
                sec = "procedure"
        if num:
            numbered = int(num.group(1))

    def begin_step(no, m):
        nonlocal step, sec, state, rb_step
        state, rb_step = "", False
        if sec in ("start", "purpose", "environment", "impact", "prerequisites", "contacts"):
            sec = "procedure"
            d["sections"].setdefault("procedure", no)
        step = {"line": no, "n": m.group(1) + (m.group(2) or ""), "title": re.sub(r"[*_`]", "", m.group(3)).strip(), "section": sec, "expected": False, "text": 0}
        d["steps"].append(step)

    i, n = 0, len(lines)
    while i < n:
        raw = lines[i]
        no = i + 1
        i += 1
        s = raw.strip()
        if pm := MARK.match(raw):
            page = int(pm.group(2)) if pm.group(2).isdigit() else None
            d["pages"][no] = page
            continue
        if not s:
            if state in ("cmd", "expect-text"):
                state = ""
            continue
        # --- code block
        if f := re.match(r"^\s*(```+|~~~+)\s*\{?\.?([\w+-]*)", raw):
            j = next((j for j in range(i, n) if re.match(rf"^\s*{re.escape(f.group(1)[:3])}", lines[j])), n)
            block, lang = [(k + 1, lines[k]) for k in range(i, j)], f.group(2)
            i = j + 1
            if state.startswith("expect"):
                if step:
                    step["expected"] = True
                d["expected"] += 1
                state = ""
                continue
            state = ""
            _block(block, lang, command)
            continue
        if re.fullmatch(r"[=\-_*~#+| ]{3,}", s):
            continue
        # --- headings
        if h := re.match(r"^(#{1,6})\s+(\S.*)$", raw):
            if md or not looks_like_command(h.group(2)):
                heading(no, len(h.group(1)), h.group(2))
                continue
        nxt = lines[i].strip() if i < n else ""
        if md and re.fullmatch(r"=+|-{3,}", nxt) and len(s) < 100 and not s.startswith(("|", "-", "*")) and (i < 2 or not lines[i - 2].strip()):
            heading(no, 1 if nxt[0] == "=" else 2, s)
            continue
        if m := STEP.match(raw):
            begin_step(no, m)
            c = re.sub(r"^`|`$", "", m.group(3).strip())
            if looks_like_command(c):
                command(no, c)
            continue
        plain = BULLET.sub("", BULLET.sub("", raw)) if not PROMPT.match(raw) else raw
        clean = re.sub(r"^\*{1,2}([^*]+)\*{1,2}(:?)", r"\1\2", plain.strip())
        is_cmd = bool(PROMPT.match(raw)) or looks_like_command(LEAD.sub("", clean))
        rule = re.fullmatch(r"[=\-_~]{3,}", nxt) is not None and not FIELD.match(raw)
        banner = rule and i > 1 and re.fullmatch(r"[=\-_~]{3,}", lines[i - 2].strip())
        if not md and not is_cmd and (pdf or banner or not raw.startswith((" ", "\t"))):
            k, mm = section_of(s), re.match(r"^(\d+)(?:\.0)?[.)]?\s+([A-Z][^.]{2,68})$", s)
            words = len(s.split())
            if words <= 12 and len(s) <= 90 and not re.search(r"[.;,]$", s) and "\t" not in s and (
                    (k and (words <= 7) and (s[:1].isupper() or s[:1].isdigit()) and not FIELD.match(s)) or rule or (s.isupper() and len(s) > 4 and words >= 1 and not re.search(r"[|=\t]| {3,}", s) and state != "expect-text")
                    or (mm and numbered and int(mm.group(1)) == numbered + 1)):
                title = not d["title"] and not k and not d["headings"]
                heading(no, 1 if title else 2, s)
                continue
        # --- labels
        if m := LABEL_RB.match(clean if ":" in clean or not step or sec == "rollback" else clean + ":"):
            if sec != "rollback":
                rb_step = True
            d["body"]["rollback"] += 1
            state = "cmd" if not m.group(1) else ""
            c = m.group(1).strip("` ")
            if c and looks_like_command(c):
                command(no, c, True)
            continue
        if LABEL_CMD.match(clean):
            state = "cmd"
            continue
        if (m := EXPECT.match(clean)) and not is_cmd and (":" in clean or len(clean) < 60 or clean.lower().startswith("expect")):
            state = "expect" if not m.group(1) else "expect-text"
            if step:
                step["expected"] = True
            d["expected"] += 1
            d["body"][sec] += 1
            continue
        # --- fields: "Environment : Production", | Risk | Low |
        fm = FIELD.match(raw) if not is_cmd else None
        if fm:
            key = fm.group(1).strip()
            d["fields"].setdefault(key.lower(), (no, fm.group(2).strip(" |*")))
            if not d["title"] and key.lower() in ("title", "mop title", "document title", "name", "activity", "subject"):
                d["title"] = fm.group(2).strip(" |*")
            k = section_of(key)
            if k and k not in ("procedure", "rollback", "verification", "prechecks") and not re.fullmatch(r"[-:| ]+|value", fm.group(2).strip(), re.I):
                d["sections"].setdefault(k, no)
                d["body"][k] += 1
        # --- commands
        if state == "cmd" and not is_cmd and not (raw.startswith("    ") and EXPECT.match(s)):
            is_cmd = looks_like_command(plain, True) or not (words_en(plain) or s.endswith("."))
        if is_cmd or (md and re.match(r"^(\t| {4,})\S", raw) and looks_like_command(plain, True)):
            j, group = i, [(no, _unprompt(LEAD.sub("", clean) if not PROMPT.match(raw) else raw))]
            while j < n and lines[j].strip():
                ln, prev = lines[j], group[-1][1]
                wraps = pdf and not MARK.match(ln) and ((ln.strip().startswith(("-", "|", "&&")) and not re.match(r"^\s*-\s", ln)) or (len(lines[j - 1]) >= full * .9 and not looks_like_command(ln) and not section_of(ln)))
                if re.search(r"(\\|\||&&)\s*$", prev) or re.match(r"\s*(\| \S|&& |--\w)", ln) and not ln.strip().startswith("| ") or wraps:
                    group[-1] = (group[-1][0], re.sub(r"\\\s*$", "", prev).rstrip() + " " + ln.strip())
                    j += 1
                elif re.search(r"<<-?\s*['\"]?\w+", prev) and len(group) == 1:
                    end = re.search(r"<<-?\s*['\"]?(\w+)", prev).group(1)
                    e = next((x for x in range(j, min(n, j + 400)) if lines[x].strip() == end), None)
                    if e is None:
                        break
                    group[-1] = (group[-1][0], "\n".join([prev] + lines[j:e + 1]))
                    j = e + 1
                    break
                else:
                    break
            i = j
            command(group[0][0], group[0][1], raw.startswith("    ") or bool(PROMPT.match(raw)) or state == "cmd")
            continue
        if raw.lstrip().startswith("|"):                                                  # a table: a cell can be a command
            for cell in re.split(r"(?<!\\)\|", s.strip("|")):
                c = cell.strip().strip("`").strip().replace("\\|", "|")
                if looks_like_command(c) and not re.search(r"``| or |`,", cell):
                    command(no, c)
        elif "\t" in raw:
            for c in raw.split("\t"):
                if looks_like_command(c):
                    command(no, c)
        else:
            for m in re.finditer(r"(`+)(?!`)(.+?)(?<!`)\1(?!`)", raw):                     # `kubectl get pods` inside a sentence
                c = m.group(2).strip()
                w = _words(c)
                before = raw[max(0, m.start() - 60):m.start()].rsplit(".", 1)[-1]
                if looks_like_command(c) and len(w) > (2 if w[0] in VERBS else 1) and any(not x.startswith("-") for x in w[1:]) and not re.search(r"\b(not|never|avoid|don't|instead of|like|similar to|output of|e\.g|such as)\b", before, re.I):
                    command(no, c)
        if state == "expect":
            state = "expect-text"
        d["body"][sec] += 1
        if step:
            step["text"] += 1
    if not d["title"]:
        first = next((x.strip() for x in lines if x.strip() and not MARK.match(x) and not re.fullmatch(r"[=\-_*~ ]{3,}", x.strip())), "")
        d["title"] = re.sub(r"[*_`#]", "", first).strip()[:120] if first and not looks_like_command(first) else ""
        d["guessed_title"] = True
    return d


def words_en(s: str) -> bool:
    return sum(w.lower().strip(",.;:") in _ENGLISH for w in s.split()) >= 2


def _unprompt(s: str) -> str:
    return PROMPT.sub("", s, count=1).strip().strip("`").strip()


def _block(block, lang, command):
    if not block or (lang and not SHELL_LANG.match(lang) and not TERM_LANG.match(lang)):
        return                                                            # yaml, json, sql, ...: content, not commands
    prompts = [bool(PROMPT.match(x)) and not x.lstrip().startswith("> ") for _, x in block]
    if any(prompts):                                                      # lines without a prompt are output
        out: list[tuple[int, str]] = []
        for (no, x), p in zip(block, prompts):
            if p:
                out.append((no, _unprompt(x)))
            elif out and re.search(r"(\\|\||&&)\s*$", out[-1][1]):
                out[-1] = (out[-1][0], re.sub(r"\\\s*$", "", out[-1][1]).rstrip() + " " + re.sub(r"^\s*>\s?", "", x).strip())
        for no, c in out:
            command(no, c, True, lang)
        return
    whole = _join(block)
    if SHELL_LANG.match(lang or "") or (whole and looks_like_command(whole[0][1], True) and sum(looks_like_command(c, True) for _, c in whole) * 2 >= len(whole)):
        for no, c in whole:
            if not looks_like_command(c, True) and not (SHELL_LANG.match(lang or "") and re.match(r"(?:[a-z][\w.-]*(?:\s|$)(?!=|:)|[A-Za-z_]\w*=\S|(?:\.{1,2}|~)?/[\w./-]+(?:\s|$)|\[\s|\{\s|\()", c) and not words_en(c.split("\n")[0])):
                continue
            command(no, c, True, lang)
    elif whole and looks_like_command(whole[0][1], True):
        command(whole[0][0], whole[0][1], True, lang)                     # a command and its output in one block


# ------------------------------------------------------------------------------------------------ rules for one command
_BLANK_WORDS = r"name|namespace|ns|pod|pod[-_ ]name|node|node[-_ ]name|host|hostname|ip|ip[-_ ]address|user|username|password|version|tag|cluster|context|release|chart|file|filename|path|dir|directory|service|deployment|container|image|port|domain|url|id|value|site|server|date|bucket|region|secret|key|token"
BLANKS = [re.compile(p) for p in (
    r"<(?![\s/(<!])(?!<)[A-Za-z][\w .:/'-]{0,48}(?<![\s])>(?!\()", r"\{\{\s*(?!end\b|else\b|range\b|if\b|json\b|with\b|printf?\b|upper\b|lower\b|index\b|len\b)[A-Za-z_][\w -]*(?:[:|][^{}]*)?\}\}",
    r"(?i)(?<![\w/.-])(?:x{3,}|y{3,}|tod[o]|tb[dc]|fixm[e])(?![\w/])", r"(?i)\b(?:change|replace)[_-]?(?:me|this)\b", r"(?i)(?<![\w/])<?your[_-][a-z][\w-]*", rf"(?i)(?<![\w\])$*?-])\[(?:{_BLANK_WORDS})\](?![\w*?])",
    r"(?<!\S)\.\.\.(?!\S)|(?<![\w.])…", r"\bx\.x(?:\.x)*\b", r"(?<![\w$={.-])(?:NAMESPACE|POD|POD_NAME|PODNAME|NODE|NODE_NAME|NODENAME|HOSTNAME|HOST|IP_ADDRESS|USERNAME|VERSION|CLUSTER_NAME|RELEASE_NAME|SERVICE_NAME|DEPLOYMENT_NAME|NAME|FILENAME)(?![\w=])",
    r"%[A-Z][A-Z_]{2,}%|@@\w+@@")]
_SHELL_ENV = set("HOME USER PATH PWD OLDPWD HOSTNAME SHELL LANG KUBECONFIG LOGNAME UID EUID RANDOM SECONDS PIPESTATUS BASH_SOURCE BASH_VERSION IFS OPTARG OPTIND EDITOR TERM TMPDIR LINENO REPLY".split())
QUOTES = {"“": '"', "”": '"', "„": '"', "‘": "'", "’": "'", "‚": "'", "–": "-", "—": "--", "−": "-", "\u00a0": " ", "\u2007": " ", "\u202f": " ", "\u200b": "", "\u200c": "", "\u200d": "", "\ufeff": "", "\u00ad": "", "‑": "-", "‐": "-"}
_TYPO = re.compile(r"[“”„‘’‚\u00a0\u2007\u202f\u200b\u200c\u200d\ufeff\u00ad‑‐−]|(?:(?<=\s)|^)[–—]+(?=\w)")
_LONG = r"(?:-A|--all-namespaces)"
_CLUSTER = set("node nodes no namespace namespaces ns pv persistentvolume persistentvolumes crd crds customresourcedefinition customresourcedefinitions clusterrole clusterroles clusterrolebinding clusterrolebindings "
               "sc storageclass storageclasses csr csrs apiservices apiservice ingressclass priorityclass priorityclasses mutatingwebhookconfiguration validatingwebhookconfiguration validatingwebhookconfigurations mutatingwebhookconfigurations componentstatuses cs clusterversion clusteroperators co clusteroperator mcp machineconfigpool machineconfig".split())
_NAMESPACED = set("pod pods po deployment deployments deploy statefulset statefulsets sts daemonset daemonsets ds replicaset replicasets rs job jobs cronjob cronjobs cj service services svc endpoints ep endpointslice endpointslices ingress ingresses ing "
                  "configmap configmaps cm secret secrets pvc persistentvolumeclaim persistentvolumeclaims serviceaccount serviceaccounts sa role roles rolebinding rolebindings networkpolicy networkpolicies netpol hpa horizontalpodautoscaler pdb poddisruptionbudget "
                  "poddisruptionbudgets events event ev all helmrelease helmreleases hr kustomization kustomizations route routes".split())
_NO_NS = set("config version cluster-info api-resources api-versions explain cordon uncordon drain taint certificate completion plugin options kustomize auth proxy adm login project projects new-project whoami".split())
LOOPS = re.compile(r"^\s*(?:for|while|until)\s", re.M)
ENDLESS = re.compile(r"(?:^|[|;&]\s*|sudo\s)(?:tail\s[^|;&]*(?:-\w*[fF]\b|--follow)|watch\s|top\s*$|htop\b|journalctl\s[^|;&]*(?:-\w*f\b|--follow)|(?:kubectl|oc)\s[^|;&]*?\s(?:logs\s[^|;&]*(?:\s-f\b|--follow)|get\s[^|;&]*(?:\s-w\b|--watch\b))|ping\s(?![^|;&]*-[cn]\s)|tcpdump\s(?![^|;&]*-c))")
EDITOR = re.compile(r"(?:^|[|;&]\s*|sudo\s+)(?:vi|vim|nano|visudo|emacs)\b|\bcrontab\s+-e\b|\b(?:kubectl|oc)\b[^|;&]*?\sedit\b")
BACKUP = re.compile(r"\bcp\b|\btar\b|\brsync\b|backup|\.bak\b|snapshot|pg_dump|mysqldump|\bvelero\b|-o[= ]?ya?ml|-o[= ]?json|\bhelm\b.*\bget\b|\bhelm\b.*\bhistory\b|\brman\b|etcdctl.*save|git\s+(commit|tag|stash)", re.I)
RESTART = re.compile(r"\b(?:restart|reboot|shutdown|poweroff|drain|stop|scale\b.*--replicas[= ]0|rollout\s+restart|helm\s.*\b(?:upgrade|uninstall|rollback)|delete)\b", re.I)


def _q(s: str) -> str:
    """The command without what stands in single quotes: the shell takes that as it is."""
    return _mask_quotes(s, keep_double=True) or s


def mask(s: str) -> str:
    for rx, rep in SECRET_RULES:
        s = rx.sub(rep, s)
    s = re.sub(r"(://[^\s:/@]+:)(?![\s<$*{])([^\s@/]+)(@)", r"\1<REDACTED>\3", s)
    s = re.sub(r"(--(?:password|passwd|token|secret|client-secret|api-key)[= ])(?![<$*{\"']?[<$*{])(\S+)", r"\1<REDACTED>", s)
    s = re.sub(r"(\bsshpass\s+-p\s*)(?![<$*{\"']?[<$*{])(\S+)", r"\1<REDACTED>", s)
    s = re.sub(r"(\bcurl\b[^|;&]*?\s(?:-u|--user)[= ]?['\"]?[^\s:'\"]+:)(?![<$*{])([^\s'\"]+)", r"\1<REDACTED>", s)
    return re.sub(r"(\b(?:mysql|mysqldump|mariadb)\b[^|;&]*?\s-p)(?![<$*{\"']?[<$*{])(\S+)", r"\1<REDACTED>", s)


def _secret(line: str, cmd: bool) -> bool:
    line = re.sub(r"([=:]\s*|\s)(\"?'?)(?:<[^<>\n]{1,60}>|\$\{?\w+\}?|\$\([^)\n]*\)?|\{\{[^}\n]*\}\}|\*{2,}|[xX]{3,}|\.\.\.)", r"\1\2", line)          # a blank or a variable is no secret
    line = re.sub(r"(?i)([=:]\s*|\s)([\"']?)(?:[A-Z]+_[A-Z_]+|[a-z_-]*(?:your|example|bearer|docker)[a-z_-]*)(?=[\s\"'\],;)]|$)", r"\1\2", line)
    m = mask(line)
    if m == line:
        return False
    if re.search(r"(?i)authorization:", line) and m.count("<REDACTED>") == 1:
        return bool(re.search(r"(?i)authorization:\s*(?:bearer|basic)\s+(?!token\b|redacted)[\w.~+/=-]{8,}", line))
    if "<REDACTED>" not in m or re.search(r"(?i)-----BEGIN|client-key-data", line) or cmd and re.search(r"sshpass|--password|--token|-u |-p", line):
        return True
    v = re.search(r"(?i)(?<![A-Za-z0-9])(?:password|passwd|pwd|secret|token|api[_-]?key|client[_-]?secret|access[_-]?key)(?:\s*[=:]\s*|\"\s*:\s*\")([^\s\"',;]{3,})", line)
    if not v:
        return "://" in line
    x = v.group(1)
    if re.match(r"[<$*{\[(`x.]|see\b|same\b|ask\b|from\b|as\b|vault|n/a|none|null|true|false|/", x, re.I):
        return False
    return len(x) >= 5 and bool(re.search(r"\d", x)) and bool(re.search(r"[A-Za-z]", x))


def _flag(cmd: str, *names: str) -> str:
    alt = "|".join(re.escape(x) for x in names)
    m = re.search(rf"(?:^|\s)(?:{alt})(?:=|\s+)(['\"]?)([^\s'\"]+)\1", cmd)
    return m.group(2) if m else ""


def _kube(seg: str) -> dict | None:
    """What a kubectl or helm command works on; None for other programs."""
    w = _words(seg)
    if not w or w[0].rsplit("/", 1)[-1] not in ("kubectl", "oc", "helm"):
        return None
    tool, own = w[0].rsplit("/", 1)[-1], re.split(r"\s--\s", " " + " ".join(w[1:]) + " ", maxsplit=1)[0]
    bare = _strip_global_flags(tool + own).split()[1:]
    verb, args, skip = "", [], False
    for x in bare:
        if skip:
            skip = False
        elif x.startswith("-"):
            skip = "=" not in x and x in ("-n", "--namespace", "--context", "-o", "--output", "-l", "--selector", "-c", "--container", "-f", "--filename", "--kubeconfig", "--kube-context", "--sort-by", "--field-selector", "--version", "--set", "--values", "--timeout", "--tail", "--since", "--type", "-p", "--patch", "--grace-period", "--replicas")
        elif not verb:
            verb = x
        else:
            args.append(x)
    return {"tool": tool, "verb": verb, "args": args, "ns": _flag(own, "-n", "--namespace"), "ctx": _flag(own, "--context", "--kube-context"), "all": bool(re.search(rf"\s{_LONG}\s", own)), "file": bool(re.search(r"\s(-f|-k|--filename|--kustomize)[= ]", own)), "own": own}


def _segments(cmd: str) -> list[str]:
    from .ai.explain import split_steps
    return [t for t, _ in split_steps(re.sub(r"<<-?\s*['\"]?(\w+)['\"]?[\s\S]*?\n\s*\1\s*$", "<HERE", cmd))]


def typographic_fix(cmd: str) -> str:
    return "".join(QUOTES.get(ch, ch) for ch in re.sub(r"(?:(?<=\s)|^)[–—](?=\w{2,})", "--", re.sub(r"(?:(?<=\s)|^)[–—]{1,2}(?=\w\b)", "-", cmd)))


# rule id -> (level, title, why, what to do)
RULES = {
    "no-steps": ("error", "No steps or commands found", "DVSynq found nothing that can be carried out.", "Write each command on its own line or in a code block. For a scanned file, check that the text can be selected."),
    "no-commands": ("warn", "Steps without a command", "DVSynq found text, but no command. Everybody carries out a described step a little differently.", "Write the exact command of each step in a code block, or say which button to press."),
    "no-rollback": ("error", "No rollback", "The procedure changes something, but does not say how to undo it.", "Add a section “Rollback” with the commands that bring back the state before the change."),
    "no-verification": ("error", "No check after the change", "Nobody can tell whether the change worked.", "Add a section “Verification” with commands and the result you expect."),
    "rollback-text": ("warn", "Rollback without a command", "In an incident, a sentence costs time and leaves room for mistakes.", "Write the exact commands, also for the check after the rollback."),
    "verify-text": ("warn", "Verification without a command", "“Check that it works” is done differently by everybody.", "Write the command and the expected result."),
    "verify-heading": ("info", "No section for verification", "Commands after the last change can serve as a check, but the document does not say so.", "Give them the heading “Verification”."),
    "no-precheck": ("warn", "The first change comes before any check", "A problem that was there before looks like a result of the change.", "Add “Pre-checks” that record the state before the first change."),
    "no-impact": ("warn", "No word about the impact", "The procedure can interrupt a service.", "Say what is interrupted, for how long and who notices it."),
    "no-purpose": ("info", "No purpose", "The reader does not know what the change is for.", "Add one or two sentences."),
    "no-environment": ("warn", "No environment or target", "The document does not say where the commands are to run.", "Name the site, cluster or hosts."),
    "no-prerequisites": ("info", "No prerequisites", "Access, files, versions or approvals that are missing are noticed too late.", "List what must be ready before the start."),
    "no-expected": ("warn", "No expected results", "The reader cannot decide whether to go on or stop.", "Say after each change what the output must look like."),
    "no-version": ("info", "No date, version or author", "It is not clear whether this is the current document and whom to ask.", "Add them at the top."),
    "empty-section": ("warn", "Empty section", "There is a heading, but nothing below it.", "Fill it in, or write “None”."),
    "step-order": ("warn", "Step numbers are not in order", "A step may be missing or may be done twice.", "Number the steps without gaps."),
    "open-point": ("warn", "Open point in the text", "Something was still to be written.", "Decide it before the change."),
    "typography": ("error", "Characters that a shell does not understand", "Word processors turn quotes and hyphens into other characters. The command fails or does something else.", "Use plain quotes, hyphens and spaces."),
    "blank": ("error", "Value still to be filled in", "The command cannot run as it is written, and a wrong value may be typed in the middle of the night.", "Write the real name, or give the command once for each site."),
    "syntax": ("error", "Command is not complete", "The shell would wait for more input or report an error.", "Complete the command."),
    "unknown-verb": ("error", "Misspelled command", "The program does not have this subcommand.", "Correct the spelling."),
    "unknown-program": ("warn", "Program name looks misspelled", "There is a well-known program with almost the same name.", "Correct it, or ignore this when it is your own script."),
    "secret": ("error", "Password or key in the document", "Everybody who can read the document can use it, and copies stay around.", "Remove it, change it, and say where the reader gets it."),
    "unset-variable": ("error", "Variable that is never set", "An empty value changes the meaning of the command: “rm -rf $DIR/” becomes “rm -rf /”.", "Write the real value."),
    "variable": ("warn", "Shell variables instead of real names", "The reader cannot see what the command works on, and a new terminal has forgotten the value.", "Write every command with the real names."),
    "loop": ("info", "Loop", "One mistake is repeated on every object, and there is no point to stop in between.", "For a change, write one command per object."),
    "delete-root": ("error", "Can delete the whole system or far too much", "The path is a system folder, a wildcard alone, or can be empty.", "Give the exact path, and list it first."),
    "no-where": ("error", "Changes every row of a table", "DELETE or UPDATE without WHERE.", "Add WHERE, count the rows first, and use a transaction."),
    "wide-delete": ("warn", "Deletes everything inside", "All objects in it go too, also those that nobody thought of.", "List the contents first and keep a copy."),
    "force": ("warn", "Forced or without the normal safety", "It skips checks that prevent damage.", "Say why it is needed, and try the normal way first."),
    "pipe-shell": ("warn", "Runs a program straight from the internet", "What it does can change at any time.", "Download it, check it, and run the checked file."),
    "security": ("warn", "Weakens protection", "It stays that way when nobody turns it on again.", "Say how long it lasts, and add the command that restores it."),
    "no-backup": ("warn", "Changes a file without a copy", "The rollback needs the old content.", "Copy the file first, for example: cp -p FILE FILE.bak"),
    "no-state": ("info", "The present state is not saved", "Before the first change, nothing records versions, values or manifests.", "Save them first, for example with “helm get values” or “kubectl get … -o yaml”."),
    "no-namespace": ("warn", "No namespace", "The command works in whatever namespace the terminal has selected.", "Add -n and the name."),
    "no-context": ("warn", "No cluster named", "Other commands of this document name the cluster. This one uses whatever is selected.", "Add the same --context."),
    "which-cluster": ("info", "The document does not check which cluster is selected", "kubectl uses the context that was used last.", "Name it with --context, or start with: kubectl config current-context"),
    "similar-name": ("warn", "Two names that differ by one or two letters", "One of them may be a typing mistake.", "Compare them."),
    "known-name": ("warn", "Name is almost the same as a known one", "Your other documents and saved sessions spell it differently.", "Check the spelling."),
    "floating-version": ("warn", "No fixed version", "Another version may be installed tomorrow, and the rollback does not know the old one.", "Write the exact version."),
    "editor": ("warn", "Change is typed by hand in an editor", "The result depends on the person, and nobody can review it before.", "Use a prepared file, or show the lines before and after."),
    "endless": ("info", "Command does not end by itself", "The reader must know when to go on.", "Say what to wait for and that Ctrl+C ends it, or add a limit."),
    "alias": ("warn", "Short name that only works on some hosts", "An alias such as “k” is not set for every user.", "Write kubectl."),
    "twice": ("info", "The same change appears twice", "It may be left over from copying.", "Remove one, or say why it is repeated."),
    "ref-section": ("warn", "Missing compared with the reference", "The reference document has this part.", "Add it, or say why it does not apply."),
    "ref-command": ("warn", "Command of the reference is missing", "The reference document runs it and this one does not.", "Add it, or say why it does not apply."),
    "ref-differs": ("info", "Differs from the reference", "Almost the same command, with other values.", "Check that the difference is intended."),
}


def _near(a: str, b: str) -> bool:
    """Two names that are probably meant to be the same. Names that differ only in digits (web-01, web-02) are different on purpose."""
    a, b = a.lower(), b.lower()
    if a == b or min(len(a), len(b)) < 4 or abs(len(a) - len(b)) > 2 or re.findall(r"\d+", a) != re.findall(r"\d+", b) or a.startswith(b) or b.startswith(a):
        return False
    pa, pb = re.split(r"[-_.]", a), re.split(r"[-_.]", b)
    if len(pa) == len(pb) and len(pa) > 1:                                 # shop-dev, shop-uat: another word, not a typing mistake
        diff = [(x, y) for x, y in zip(pa, pb) if x != y]
        if len(diff) != 1:
            return False
        a, b = diff[0]
        if min(len(a), len(b)) < 4:
            return sorted(a) == sorted(b) and _distance(a, b) == 1        # wbe, web
    return _distance(a, b) <= (1 if min(len(a), len(b)) < 8 else 2)


def _distance(a: str, b: str) -> int:
    """Letters to change, with two swapped letters as one change."""
    prev2, prev = [], list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            v = min(prev[j] + 1, cur[-1] + 1, prev[j - 1] + (x != y))
            if i > 1 and j > 1 and x == b[j - 2] and a[i - 2] == y:
                v = min(v, prev2[j - 2] + 1)
            cur.append(v)
        prev2, prev = prev, cur
    return prev[-1]


def names_in(text: str) -> dict[str, Counter]:
    out = {"namespace": Counter(), "context": Counter()}
    for m in re.finditer(r"\b(?:kubectl|oc|helm|flux)\b[^\n|;&]*", text):
        own = re.split(r"\s--\s", m.group(0))[0]
        for k, f in (("namespace", ("-n", "--namespace")), ("context", ("--context", "--kube-context"))):
            v = _flag(own, *f)
            if re.fullmatch(r"[a-z0-9][\w.@:/-]{2,}", v):
                out[k][v] += 1
    return out


# ------------------------------------------------------------------------------------------------ check
def check(text: str, name: str = "", reference: tuple[str, str] | None = None, known: dict | None = None) -> dict:
    """reference: (name, text) of a template or an approved procedure. known: {"namespace": names, "context": names, "host": names} from Memory and the sessions."""
    cut = len(text) > MAX_CHARS
    d = parse(text[:MAX_CHARS], name)
    lines, cmds, found = d["lines"], d["commands"], {}
    pages = sorted(d["pages"].items())

    def add(rule, line=0, quote="", fix="", note=""):
        f = found.setdefault(rule, {"rule": rule, "places": []})
        if any(p["line"] == line and p["quote"] == quote and p["note"] == note for p in f["places"]):
            return
        pg = next((p for no, p in reversed(pages) if no <= line), None) if line else None
        f["places"].append({"line": line, "quote": mask(quote)[:400], "fix": mask(fix)[:400], "note": note, "page": pg})

    # --- each command
    changed_at, first_check, last_check, backups = [], None, None, []
    assigned: dict[str, int] = {}
    ctx_used, kube_cmds = Counter(), []
    default_ns = context_checked = False
    for x in cmds:
        c, no = x["text"], x["line"]
        x["risk"] = risk = risk_of(c)
        x["changes"] = changes = changes_something(c)
        q = _q(c)
        prog = _program(c)
        ps = bool(_PS.match(prog)) or x["lang"] == "ps1" or prog in ("powershell", "pwsh")
        head = c.split("\n")[0]
        # characters, blanks, completeness
        if _TYPO.search(re.sub(r"(?s)<<-?\s*['\"]?(\w+).*", "", c)):
            add("typography", no, head, typographic_fix(head))
        blanks = [m.group(0) for rx in BLANKS for m in rx.finditer(re.sub(r"--(?:format|template)[= ]\S+|(?s:<<.*)", " ", c))]
        if blanks:
            add("blank", no, head, note=", ".join(dict.fromkeys(b.strip() for b in blanks if not any(b != z and b.strip() in z for z in blanks)))[:120])
        fixed = typographic_fix(c)
        if not ps and "<<" not in c and _open_quote(fixed) and not re.search(r"\w'\w", c):
            add("syntax", no, head, note="a quote is not closed")
        elif re.search(r"(\||&&|\\)\s*$", c):
            add("syntax", no, head, note=f"ends with {c.rstrip()[-1]}")
        elif not ps and _open_sub(fixed):
            add("syntax", no, head, note="$( is not closed")
        # programs
        for seg in _segments(c):
            if m := re.match(r"(?s)(?:export\s+)?\w+=[\"']?\$\((.*?)\)?[\"']?\s*$", seg):          # NAME=$(command)
                seg = m.group(1)
            w = _words(seg)
            p = w[0].rsplit("/", 1)[-1] if w else ""
            if p in VERBS:
                own = _strip_global_flags(" ".join([p] + w[1:])).split()
                v = next((a for a in own[1:] if not a.startswith("-")), "")
                if re.fullmatch(r"[a-z][a-z-]{1,30}", v) and v not in VERBS[p] and (near := difflib.get_close_matches(v, VERBS[p], 1, .7 if len(v) > 3 else .6)):
                    add("unknown-verb", no, seg.split("\n")[0], seg.split("\n")[0].replace(v, near[0], 1), f"{p} has no “{v}”. Did you mean “{near[0]}”?")
            elif p == "k" and len(w) > 1 and w[1] in KUBE:
                add("alias", no, seg, "kubectl" + seg.strip()[1:])
            elif x["block"] and re.fullmatch(r"[a-z][a-z0-9_-]{4,20}", p) and p not in PROGRAMS and len(w) > 1 and (near := [z for z in difflib.get_close_matches(p, STRONG, 3, .84) if len(z) > 4]):
                add("unknown-program", no, seg.split("\n")[0], note=f"“{p}”: did you mean “{near[0]}”?")
            if k := _kube(seg):
                k.update(line=no, seg=seg.split("\n")[0], changes=changes and changes_something(seg), section=x["section"])
                kube_cmds.append(k)
                if k["ctx"]:
                    ctx_used[k["ctx"]] += 1
                if m := re.search(r"\s(-n|--namespace|--context|--kube-context|-l|--selector" + ("|-f|--filename" if k["verb"] in ("apply", "create", "replace", "delete", "diff") else "") + r")(?=\s+-{1,2}[a-zA-Z]|\s*$)", k["own"]):
                    add("syntax", no, seg.split("\n")[0], note=f"{m.group(1)} has no value")
        default_ns = default_ns or bool(re.search(r"config set-context\b.*--namespace|\bkubens\s+\w|\boc project\s+\w", c))
        context_checked = context_checked or bool(re.search(r"config (use-context|current-context|get-contexts|view)|cluster-info|\bkubectx\b|\boc (login|whoami|project)", c))
        # variables
        if not ps:
            for m in re.finditer(r"(?:^|[;&\n]\s*|\bexport\s+|\blocal\s+|\bdeclare\s+(?:-\w+\s+)?)(\w+)=", q):
                assigned.setdefault(m.group(1), no)
            for m in re.finditer(r"\bfor\s+(\w+)\s+in\b|\bread\s+(?:-\w+\s+(?:['\"][^'\"]*['\"]\s+)?)*(\w+)", q):
                assigned.setdefault(m.group(1) or m.group(2), no)
            used = list(dict.fromkeys(m.group(1) for m in re.finditer(r"(?<!\\)\$\{?([A-Za-z_]\w*)", re.sub(r"(?s)<<-?\s*'(\w+)'.*", "", q)) if m.group(1) not in _SHELL_ENV))
            unset = [v for v in used if v not in assigned]
            if unset:
                add("unset-variable", no, head, note=", ".join("$" + v for v in unset))
            if [v for v in used if v in assigned]:
                add("variable", no, head, note=", ".join("$" + v for v in used if v in assigned))
        if LOOPS.match(c):
            add("loop", no, head)
        # what the command can do
        hazards(c, q, no, head, add)
        if _secret(c, True):
            add("secret", no, head)
        if ENDLESS.search(q) and "timeout" not in q:
            add("endless", no, head)
        if EDITOR.search(q):
            add("editor", no, head)
        if changes and (tgt := _edited_file(q)):
            base = tgt.rsplit("/", 1)[-1]
            if not any(base in b for b in backups) and x["section"] != "rollback":
                add("no-backup", no, head, note=tgt)
        if BACKUP.search(c):
            backups.append(c)
        if x["section"] != "rollback":
            if changes and not _only_prepares(c):
                changed_at.append(x)
                last_check = None
            elif not changes and risk != "dangerous" and not re.match(r"(?:export\s+)?\w+=\S*$|\s*(cd|ssh|su|sudo\s+-?[si]|sudo su|exit|source|\.)\b[^|;&]*$", c):
                first_check = first_check or (x if not changed_at else None)
                last_check = x
    # --- Kubernetes: where does it run
    for k in kube_cmds:
        first = (k["args"][0] if k["args"] else "").strip("'\"").split("/")[0].split(",")[0].split(".")[0].lower()
        scoped = k["verb"] not in _NO_NS and first not in _CLUSTER and not (k["verb"] == "top" and first.startswith("no")) and not (k["tool"] == "helm" and k["verb"] in ("repo", "version", "template", "search", "pull", "push", "show", "lint", "package", "dependency", "env", "plugin", "registry", "create", "completion"))
        known_kind = k["tool"] == "helm" or k["verb"] in ("logs", "exec", "rollout", "scale", "autoscale", "expose", "cp", "attach", "port-forward", "events", "run", "top", "set") or first in _NAMESPACED
        if scoped and known_kind and k["verb"] and not (k["ns"] or k["all"] or default_ns) and not (k["file"] and k["verb"] in ("apply", "create", "replace", "delete", "diff", "get")):
            add("no-namespace", k["line"], k["seg"])
        if ctx_used and not k["ctx"] and k["verb"] not in ("config", "version", "explain", "kustomize", "repo", "template", "completion", "plugin"):
            add("no-context", k["line"], k["seg"])
    if kube_cmds and not ctx_used and not context_checked and any(k["changes"] for k in kube_cmds):
        add("which-cluster", next(k["line"] for k in kube_cmds if k["changes"]))
    if "no-namespace" in found and not any(k["changes"] for k in kube_cmds if any(p["line"] == k["line"] for p in found["no-namespace"]["places"])):
        found["no-namespace"]["level"] = "info"
    # --- names
    mine = names_in("\n".join(x["text"] for x in cmds))
    for kind, count in mine.items():
        ns = sorted(count, key=lambda n: -count[n])
        for a, b in ((a, b) for i, a in enumerate(ns) for b in ns[i + 1:]):
            if _near(a, b) and count[b] <= 2 and count[a] > count[b]:
                ln = _line_with(cmds, b)
                add("similar-name", ln, _quote(lines, ln), note=f"{kind} “{b}” here, “{a}” in {count[a]} other places")
        for n in ns:
            others = (known or {}).get(kind) or ()
            if others and n not in others and (o := next((o for o in others if _near(n, o)), "")) and o not in count:
                ln = _line_with(cmds, n)
                add("known-name", ln, _quote(lines, ln), note=f"{kind} “{n}”, known: “{o}”")
    for h in sorted({m.group(1).lower() for x in cmds for m in re.finditer(r"(?:\b(?:ssh|scp|sftp|ping|dig|nc)\s(?:[^|;&\n]*?[\s@])?|@)([A-Za-z][\w-]*(?:[.-][\w-]+)+)(?=[:\s]|$)", x["text"])}):
        o = next((o for o in (known or {}).get("host") or () if _near(h, o)), "")
        if o and h not in {z.lower() for z in known["host"]}:
            ln = _line_with(cmds, h)
            add("known-name", ln, _quote(lines, ln), note=f"host “{h}”, known: “{o}”")
    # --- the text itself
    for i, ln in enumerate(lines, 1):
        if len(ln) > 4000:
            continue
        if re.search(r"\b(TODO|TBD|TBC|FIXME)\b|\?\?\?|\blorem ipsum\b|\bto be (defined|decided|confirmed|added|filled)\b", ln) and not any(p["line"] == i for p in found.get("blank", {}).get("places", [])):
            add("open-point", i, ln.strip())
        if _secret(ln, False) and not any(p["line"] == i for p in found.get("secret", {}).get("places", [])):
            add("secret", i, ln.strip())
    # --- the structure
    sec, body, script = d["sections"], d["body"], d.get("script")
    here = Counter(x["section"] for x in cmds)
    if not cmds and not d["steps"] and not body["procedure"]:
        add("no-steps")
    elif not cmds:
        add("no-commands", sec.get("procedure", 0))
    elif not script:
        change = bool(changed_at)
        checks_after = bool(last_check) and change
        if change and "rollback" not in sec and not here["rollback"] and not body["rollback"]:
            add("no-rollback")
        elif change and not here["rollback"]:
            add("rollback-text", sec.get("rollback", 0))
        if change and "verification" not in sec:
            add("verify-heading" if checks_after else "no-verification")
        elif change and not here["verification"]:
            add("verify-text", sec["verification"])
        if change and not first_check:
            add("no-precheck", changed_at[0]["line"], changed_at[0]["text"].split("\n")[0])
        elif change and not any(b for b in (y["text"] for y in cmds if y["line"] <= changed_at[0]["line"]) if BACKUP.search(b)):
            add("no-state")
        if change and any(RESTART.search(y["text"]) for y in changed_at) and "impact" not in sec and not re.search(r"(?i)\b(impact|downtime|interrupt\w*|outage)\b", d["text"]):
            add("no-impact")
        if "environment" not in sec and not (ctx_used or re.search(r"(?i)\b(environment|production|staging|site|cluster)\s*[:=|]", d["text"])) and change:
            add("no-environment")
        if "purpose" not in sec:
            add("no-purpose")
        if "prerequisites" not in sec and change:
            add("no-prerequisites")
        if change and not d["expected"] and not re.search(r"(?i)\b(expected|should (?:be|show|see|return|say)|must (?:be|show))\b", d["text"]):
            add("no-expected")
        if not re.search(r"(?i)\b(author|owner|version|revision|date|updated|prepared by|reviewed)\b\W{0,6}[:|\t]|\b20\d\d-\d\d-\d\d\b", "\n".join(lines[:80])):
            add("no-version")
        for h, nx in zip(d["headings"], [*d["headings"][1:], None]):
            end = nx["line"] if nx else len(lines) + 1
            if h["section"] and not (nx and nx["level"] > h["level"]) and not any(re.search(r"\w", z) for z in lines[h["line"]:end - 1]) and not any(s["line"] > h["line"] and s["line"] < end for s in d["steps"]):
                add("empty-section", h["line"], h["text"])
    by = {}
    for s in d["steps"]:
        by.setdefault(s["section"], []).append(s)
    for steps in by.values():
        ns = [(s, int(s["n"])) for s in steps if s["n"].isdigit()]
        for (a, x1), (b, y1) in zip(ns, ns[1:]):
            if y1 != x1 + 1 and y1 != 1:
                add("step-order", b["line"], _quote(lines, b["line"]), note=f"step {y1} comes after step {x1}")
    seen: dict[str, int] = {}
    for x in changed_at:
        t = re.sub(r"\s+", " ", x["text"])
        if len(t) > 12 and x["section"] == "procedure" and not re.search(r"daemon-reload|\bcd\b|config use-context|systemctl\s+(re)?start|systemctl\s+reload", t):
            if t in seen:
                add("twice", x["line"], t[:200], note=f"also in line {seen[t]}")
            seen.setdefault(t, x["line"])
    ref = _compare(d, reference, add) if reference else None
    # --- result
    out = []
    for r, f in found.items():
        lv, title, why, fix = RULES[r]
        f["places"].sort(key=lambda p: p["line"])
        if r == "unset-variable" and not any(y["changes"] for y in cmds if any(p["line"] == y["line"] for p in f["places"])):
            lv = "warn"
        if r == "blank" and not any(y["changes"] for y in cmds if any(p["line"] == y["line"] for p in f["places"])):
            lv = "warn"
        out.append({"rule": r, "level": f.get("level", lv), "title": title, "why": why, "fix": fix, "places": f["places"]})
    out.sort(key=lambda f: (LEVELS.index(f["level"]), f["places"][0]["line"] if f["places"] else 0))
    count = {lv: sum(f["level"] == lv for f in out) for lv in LEVELS}
    notes = []
    if cut:
        notes.append("The document is very long. Only the first 2 million characters were read.")
    if script:
        notes.append("This is a script, so only its commands were checked, not the sections of a procedure.")
    if any(p for p in found.values() if p["rule"] == "no-steps") and len(d["text"].strip()) < 200:
        notes.append("The file has almost no text. It may be a scan or consist of pictures.")
    return {"name": name, "title": d["title"] or Path(name).stem, "findings": out, "count": count, "verdict": "error" if count["error"] else "warn" if count["warn"] else "ok", "notes": notes, "reference": ref,
            "sections": [{"key": k, "name": SECTION_NAMES[k], "line": sec.get(k, 0), "commands": here[k]} for k in ("purpose", "environment", "impact", "prerequisites", "prechecks", "procedure", "verification", "rollback") if not script] ,
            "steps": len(d["steps"]), "commands": [{"line": x["line"], "text": mask(x["text"])[:4000], "risk": x["risk"], "changes": x["changes"], "section": SECTION_NAMES.get(x["section"], ""), "step": x["step"], "does": "; then ".join(s["text"] for s in explain(typographic_fix(mask(x["text"])))[:4])} for x in cmds],
            "text": d["text"]}


def _line_with(cmds, word):
    return next((x["line"] for x in cmds if re.search(rf"(?<![\w-]){re.escape(word)}(?![\w-])", x["text"], re.I)), 0)


def _quote(lines, no):
    return lines[no - 1].strip() if 0 < no <= len(lines) else ""


def risk_of(c: str) -> str:
    """The colour DVSynq gives a command; oc (OpenShift) reads and changes with the same words as kubectl."""
    c = re.sub(r"(?<![<\w])<(?![\s/(<!])[A-Za-z][\w .:/'-]{0,48}(?<!\s)>(?!\()", "X", c)                  # <pod-name> is a blank, not a file
    r = classify(c)
    return classify(re.sub(r"(^|[|;&(]\s*)oc(?=\s)", r"\1kubectl", c)) if r == "normal" and re.search(r"\boc\s", c) else r


_NOT_A_CHANGE = re.compile(
    r"--dry-run(?:=client|=server)?\b|\bterraform (?:init|plan|validate|fmt|show|output)\b|\bhelm (?:template|repo|search|pull|lint|dependency)\b|--check\b|\bnginx -t\b|\bapachectl configtest\b"
    r"|\b(?:kubectl|oc)\b[^|;&]*?\s(?:diff|port-forward|wait|proxy|auth|login|whoami|project|logs|get|describe|must-gather|config\s+(?:use-context|set-context|set-credentials|set-cluster|view)|rollout\s+(?:status|history)|adm\s+(?:must-gather|top|inspect|node-logs))\b"
    r"|\bgit\s+(?:status|log|diff|fetch|clone|show|pull|checkout|remote|branch)\b|\b(?:tcpdump|telnet|nslookup|nc|ncat|dig|ping|curl|wget|top|htop|less|more|script|jq|yq|ssh|dvsynq|nmap|promtool|amtool)\b")
_CHANGE_WORD = re.compile(
    r"(?:^|\s)(?:apply|create|add|set|unset|install|uninstall|upgrade|update|enable|disable|start|stop|restart|reload|remove|delete|del|import|load|put|push|deploy|migrate|patch|replace|scale|resume|suspend|reconcile|sync|mount|umount|"
    r"attach|detach|promote|demote|failover|switchover|move|mv|cp|copy|write|restore|init|join|leave|reset|repair|resize|extend|format|kill|clear|cleanup|purge|rotate|renew|generate|grant|revoke|commit|merge|rebase|tag|build|run|exec|play)(?=\s|$)|"
    r"(?:^|\s)-{1,2}(?:set|add|delete|remove|apply|install|force|fix|repair|write|restart|reload)\b", re.I)
_CHANGERS = set("rm mv cp mkdir touch chmod chown ln tee kill pkill killall reboot shutdown useradd usermod groupadd passwd chage modprobe sysctl swapoff swapon mkfs fdisk parted resize2fs xfs_growfs umount mount dd truncate crontab visudo vi vim nano unzip make "
                "ansible-playbook terraform tofu pulumi patch restorecon setenforce systemctl dracut grubby update-ca-trust sqlplus psql mysql pg_restore npm pip pip3 unlink install logrotate certbot rsync scp sftp".split())


def changes_something(c: str) -> bool:
    """Known to change something, or a script or program whose name says nothing. A program that is only unknown to DVSynq is not a change."""
    if risk_of(c) == "safe":
        return False
    c = re.sub(r"(?<![<\w])<(?![\s/(<!])[A-Za-z][\w .:/'-]{0,48}(?<!\s)>(?!\()", "X", c)
    if re.fullmatch(r"(?s)\s*(?:export\s+|local\s+)?\w+=(.*)", c) and not re.search(r"[;&|\n]\s*\w", re.sub(r"(?s)\$\(.*\)", "", c)):
        inner = re.findall(r"(?s)\$\((.*)\)|`(.*)`", c)
        return any(changes_something((a or b).strip()) for a, b in inner)
    for s in _segments(c):
        s = re.sub(r"^(?:sudo\s+(?:-[nEHki]+\s+|-[ug]\s+\S+\s+)*|(?:\w+=\S*\s+)+|(?:do|then|else|time|nohup)\s+|[({]\s*)*", "", s.strip())
        r, w = risk_of(s), _words(s)
        if r == "safe" or not w or re.match(r"(?:for|while|until|if|elif|case|done|fi|esac|do|then|else|exit|break|continue|return|source|\.|cd|pushd|popd|alias|unset|set|su|bash|sh|zsh|export|function|read|login|\[+)(?:\s|$)[^>]*$|\w+=\S*$|[})]", s) and not re.search(r"\b(?:ba)?sh\s+\S*(?:\.sh|/)", s):
            continue
        if m := re.search(r"\s--\s+(?:chroot\s+\S+\s+)?(\S.*)$", s) if w[0] in ("kubectl", "oc", "crictl", "docker", "podman") else re.search(r"\bchroot\s+\S+\s+(\S.*)$|\bdocker\s+exec\s+(?:-\S+\s+)*\S+\s+(\S.*)$", s):
            if changes_something((m.group(1) or (m.group(2) if m.lastindex and m.lastindex > 1 else "") or "").strip("'\" ")):
                return True
            continue
        if re.match(r"(?:kubectl|oc)\s", s) and re.search(r"\s(?:exec|debug|attach|rsh)\s", s):
            continue
        out = re.search(r"(?<![<\d&=-])>{1,2}\s*(?!/dev/null|&|\s)(\S+)", _mask_quotes(s) or "")
        if out:
            return True
        if _NOT_A_CHANGE.search(s) and not (w[0] in ("curl", "wget") and re.search(r"-X\s*(POST|PUT|DELETE|PATCH)|--request[= ](POST|PUT|DELETE|PATCH)|\s(-d|--data\S*|-T)\s", s)):
            continue
        p = w[0].rsplit("/", 1)[-1]
        if r == "dangerous" or CHANGES.search(s) or p in _CHANGERS or re.search(r"\.(sh|py|pl|ps1|run|bin)$", w[0]) or w[0].startswith("./") or _CHANGE_WORD.search(" " + " ".join(w[1:6])) or re.match(r"(Set|New|Remove|Restart|Start|Stop|Install|Uninstall|Enable|Disable|Add|Copy|Move)-", p):
            return True
    return False


def _only_prepares(c: str) -> bool:
    """Writes something new, such as a backup or a folder, but does not touch the running system."""
    return all(not changes_something(s) or re.match(r"(sudo\s+)?(cp|mkdir|tar\s+-?c|tar\s+-\w*c|curl|wget|scp|rsync|touch|pg_dump|mysqldump|velero backup|gzip|docker pull|crictl pull|podman pull|etcdctl.* save|script|tee /tmp)\b", s) or re.search(r"-o[= ]?(ya?ml|json)\b.*>|\bget (values|manifest)\b", s)
               for s in _segments(c)) and not re.search(r"\s--delete\b", c) or bool(re.fullmatch(r"(?s)[^>]*(?:-o[= ]?(?:ya?ml|json)|get (?:values|manifest)|get all|history|status)[^>]*>\s*[^\s>|;&]+", c) and classify(c.split(">")[0]) == "safe")


def _edited_file(q: str) -> str:
    for rx in (r"\bsed\b[^|;&]*?\s(?:-i|--in-place)(?=\s)[^|;&]*?\s(['\"]?)(/?[\w./~-]*\w)\1\s*(?:$|[|;&])", r"\b(?:sudo\s+)?(?:vi|vim|nano)()\s+(/[\w./-]+)", r"(?<![<\d&])>()\s*(/etc/[\w./-]+)", r"\btee()\s+(/etc/[\w./-]+)"):
        if m := re.search(rx, q):
            return m.group(2)
    return ""


def hazards(c: str, q: str, no: int, head: str, add) -> None:
    for m in re.finditer(r"(?<![-\w])rm\s+((?:-\S+\s+)*)([^|;&\n]*)", q):
        if not re.search(r"-\w*[rR]|--recursive", m.group(1) + " " + m.group(2)):
            continue
        for t in m.group(2).split():
            if re.fullmatch(r"/|/\*|~/?|\*|\.|\./?\*?|/(etc|usr|var|bin|sbin|lib|lib64|boot|home|opt|root|srv|dev)/?\*?|['\"]?\$\{?\w+\}?['\"]?/?\*?", t):
                add("delete-root", no, head, note=t)
    if re.search(r"\bdelete\s+from\s+\S+\s*(;|\"|'|$)|\bupdate\s+\S+\s+set\s+(?:(?!\bwhere\b)[^;])*(;|\"|$)", c, re.I) and not re.search(r"\bwhere\b", c, re.I) and re.search(r"(?i)sql|\bdb\b|mongo|cqlsh|;|^\s*(delete|update)", c):
        add("no-where", no, head)
    k = _kube(c.split("|")[0]) or {}
    if k.get("verb") == "delete" and (re.search(r"\s--all\s", k["own"]) or k["args"] and re.fullmatch(r"namespaces?|ns|crds?|customresourcedefinitions?|pv|persistentvolumes?|pvc|persistentvolumeclaims?", k["args"][0].split("/")[0])) or re.search(r"\bdrop\s+(database|schema|table)\b|\bdocker\s+(system|volume)\s+prune", q, re.I) or re.search(r"(?i)\bdrop\s+(database|schema|table)\b", c):
        add("wide-delete", no, head)
    if re.search(r"--force\b.*--grace-period[= ]0|--grace-period[= ]0.*--force\b|--no-verify(?![\w-])|\bgit push\b[^|;&]*(--force\b|\s-f\b)|--disable-eviction\b|\brpm\b[^|;&]*--nodeps|\bkill\s+-(9|KILL)\b|\b(dnf|yum|apt-get|apt)\b[^|;&]*--(nogpgcheck|allow-unauthenticated)|\bhelm\b[^|;&]*(--no-hooks|--force\b)|\bterraform\b[^|;&]*-auto-approve", q):
        add("force", no, head)
    if re.search(r"\b(curl|wget)\b[^;&\n]*\|\s*(sudo\s+(-\S+\s+)*)?(\S*/)?(ba|z|k|da)?sh\b|\b(ba)?sh\s+(-c\s+[\"']?\$|<)\(\s*(curl|wget)\b", c):
        add("pipe-shell", no, head)
    if re.search(r"\bchmod\s+(-\w+\s+)*0?777\b|\bsetenforce\s+0\b|SELINUX=(disabled|permissive)|\bsystemctl\b[^|;&]*(stop|disable|mask)[^|;&]*\b(firewalld|auditd|iptables|nftables)|\bufw\s+disable|\biptables\s+(-F|--flush)|StrictHostKeyChecking[= ]no|--insecure-skip-tls-verify\b(?!=false)", c):
        add("security", no, head)
    if re.search(r":latest\b", c) or (re.search(r"\bhelm\b[^|;&]*?\s(upgrade|install)\b", q) and "--version" not in q and (m := re.search(r"\s([a-z][\w-]*/[\w-]+|oci://\S+)(\s|$)", q)) and not m.group(1).endswith(".tgz") and not re.search(r"oci://\S+:\d", q)):
        add("floating-version", no, head)


# ------------------------------------------------------------------------------------------------ comparison with a reference
def _key(c: str) -> str:
    return re.sub(r"\s+", " ", c.replace("\\\n", " ")).strip()


def _pattern(c: str):
    """A command of a template: its blanks stand for any value."""
    parts, last = [], 0
    spans = sorted(m.span() for rx in BLANKS for m in rx.finditer(c))
    spans += [m.span() for m in re.finditer(r"\$\{?\w+\}?", c)]
    for a, b in sorted(spans):
        if a >= last:
            parts += [re.escape(c[last:a]), r"\S+"]
            last = b
    return re.compile("".join(parts) + re.escape(c[last:]) + r"\Z") if last else None


def _compare(d: dict, reference: tuple[str, str], add) -> dict:
    name, text = reference
    r = parse(text[:MAX_CHARS], name)
    norm = lambda t: re.sub(r"[^a-z0-9 ]+", " ", re.sub(r"^\s*[\d.)]+\s*", "", t.lower())).strip()  # noqa: E731
    mine = {norm(h["text"]) for h in d["headings"]} | {norm(k) for k in d["fields"]}
    for h in r["headings"]:
        if h["level"] > 2 and not h["section"] or h["text"] == r["title"]:
            continue
        t = norm(h["text"])
        if not t or STEP.match(h["text"]) or (h["section"] and h["section"] in d["sections"]) or t in mine or difflib.get_close_matches(t, mine, 1, .8):
            continue
        add("ref-section", 0, note=f"“{h['text']}” (line {h['line']} of the reference)")
    ours, used, same, differs, missing = [_key(x["text"]) for x in d["commands"]], set(), 0, 0, 0
    todo = []
    for x in r["commands"]:
        k, rx = _key(x["text"]), _pattern(_key(x["text"]))
        i = next((i for i, o in enumerate(ours) if i not in used and (o == k or rx and rx.match(o))), None)
        if i is None:
            todo.append((x, k))
        else:
            used.add(i)
            same += 1
    for x, k in todo:
        kw = _strip_global_flags(k).split()[:2]
        best = max(((difflib.SequenceMatcher(None, k, o, autojunk=False).ratio(), i) for i, o in enumerate(ours) if i not in used and _strip_global_flags(o).split()[:2] == kw), default=(0, -1)) if len(ours) * len(todo) < 40000 else (0, -1)
        if best[0] >= .72:
            used.add(best[1])
            differs += 1
            add("ref-differs", d["commands"][best[1]]["line"], ours[best[1]][:300], note=f"reference: {mask(k)[:300]}")
        else:
            missing += 1
            add("ref-command", 0, note=f"{mask(k)[:300]} (line {x['line']} of the reference)")
    return {"name": name, "title": r["title"], "commands": len(r["commands"]), "same": same, "differs": differs, "missing": missing}


# ------------------------------------------------------------------------------------------------ report
VERDICT = {"error": "Not ready", "warn": "Read the remarks before you use it", "ok": "No problem found"}
LEVEL_NAMES = {"error": "Must be fixed", "warn": "Check", "info": "Suggestion"}
LIMIT = "DVSynq read the document only. It ran no command and did not look up whether names, versions or files exist."


def summary(r: dict) -> str:
    c = r["count"]
    parts = [f"{c['error']} to fix" if c["error"] else "", f"{c['warn']} to check" if c["warn"] else "", f"{c['info']} suggestion{'s' * (c['info'] != 1)}" if c["info"] else ""]
    return f"{VERDICT[r['verdict']]}" + (": " + ", ".join(p for p in parts if p) if any(parts) else "")


def to_md(results: list[dict]) -> str:
    import time
    out = ["# MOP check", "", f"{time.strftime('%Y-%m-%d %H:%M')} · {LIMIT}", ""]
    for r in results:
        out += [f"## {r['title']}", "", f"**{summary(r)}**", "", f"- File: {r['name']}", f"- Commands found: {len(r['commands'])}, of these change something: {sum(x['changes'] for x in r['commands'])}"]
        if r.get("reference"):
            f = r["reference"]
            out.append(f"- Compared with: {f['title']} ({f['same']} commands the same, {f['differs']} differ, {f['missing']} missing)")
        out += [f"- {n}" for n in r["notes"]] + [""]
        for lv in LEVELS:
            fs = [f for f in r["findings"] if f["level"] == lv]
            if fs:
                out += [f"### {LEVEL_NAMES[lv]}", ""]
            for f in fs:
                out += [f"**{f['title']}.** {f['why']} {f['fix']}", ""]
                for p in f["places"]:
                    where = (f"page {p['page']}, " if p["page"] else "") + (f"line {p['line']}" if p["line"] else "")
                    q = p["quote"].replace("`", "'")
                    s = " · ".join(x for x in (where, f"`{q}`" if q else "", p["note"]) if x)
                    if s:
                        out.append(f"- {s}")
                    if p["fix"]:
                        out.append(f"  - better: `{p['fix'].replace('`', chr(39))}`")
                out.append("")
        if r["commands"]:
            out += ["### Commands in order", "", "| Line | Part | Safety | Command |", "|---|---|---|---|"]
            label = {"safe": "reads", "normal": "check first", "dangerous": "NOT SAFE"}
            for x in r["commands"]:
                cell = re.sub(r"\s*\n\s*", " ⏎ ", x["text"]).replace("|", "\\|").replace("`", "'")
                out.append(f"| {x['line']} | {x['section']}{' ' + str(x['step']) if x['step'] else ''} | {label[x['risk']]} | `{cell[:300]}` |")
            out.append("")
    return "\n".join(out).rstrip() + "\n"
