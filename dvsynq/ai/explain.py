"""Plain-language reading of a shell command, worked out by DVSynq itself (no AI), for the approval card.

The AI also says what its command does and why. This text is the independent second opinion next to it: it is made from
the command alone, so it cannot repeat a mistake or a hidden intention of the model. What is not known is said to be
unknown, never guessed.
"""
from __future__ import annotations

import re
import time

from .policy import CHANGES, SENSITIVE, _strip_global_flags, classify

OPS = {"|": "passes the result on to the next step", "||": "runs the next step only if this one fails", "&&": "runs the next step only if this one succeeds",
       ";": "then", "\n": "then", "&": "keeps this running in the background and goes on"}

KUBE = {"get": "Lists {o}", "describe": "Shows details and recent events of {o}", "logs": "Shows the log of {o}", "top": "Shows CPU and memory use of {o}",
        "delete": "DELETES {o}", "apply": "CREATES or CHANGES objects from {o}", "create": "CREATES {o}", "edit": "Opens {o} for CHANGES", "patch": "CHANGES {o}",
        "replace": "REPLACES {o}", "scale": "CHANGES the number of replicas of {o}", "set": "CHANGES {o}", "label": "CHANGES labels of {o}",
        "annotate": "CHANGES annotations of {o}", "drain": "EVICTS all pods from node {o}", "cordon": "STOPS new pods on node {o}",
        "uncordon": "Allows new pods on node {o} again", "taint": "CHANGES scheduling rules of {o}", "exec": "Runs a command INSIDE a container: {o}",
        "cp": "Copies files to or from a container: {o}", "port-forward": "Opens a local port to {o}", "events": "Lists recent events",
        "version": "Shows the client and server version", "cluster-info": "Shows the cluster addresses", "api-resources": "Lists the object types of the cluster",
        "explain": "Shows the documentation of {o}", "config": "Reads or changes the kubectl configuration: {o}", "auth": "Checks permissions: {o}",
        "rollout": "Shows, RESTARTS or UNDOES a rollout: {o}", "expose": "CREATES a service for {o}", "wait": "Waits until {o} reaches a state"}
HELM = {"list": "Lists Helm releases", "ls": "Lists Helm releases", "status": "Shows the state of release {o}", "get": "Shows stored data of release {o}",
        "history": "Shows the revisions of release {o}", "install": "INSTALLS {o}", "upgrade": "UPGRADES {o}: pods may restart", "rollback": "ROLLS BACK {o}: pods may restart",
        "uninstall": "REMOVES release {o}", "delete": "REMOVES release {o}", "version": "Shows the Helm version", "show": "Shows chart information of {o}"}
FLUX = {"get": "Lists Flux objects: {o}", "logs": "Shows Flux logs", "check": "Checks the Flux installation", "reconcile": "TRIGGERS a Flux sync of {o}",
        "suspend": "STOPS Flux syncing {o}", "resume": "STARTS Flux syncing {o} again", "delete": "DELETES the Flux object {o}"}
SYSTEMCTL = {"status": "Shows the state of service {o}", "restart": "RESTARTS service {o}: it is interrupted", "stop": "STOPS service {o}", "start": "STARTS service {o}",
             "reload": "Makes {o} RELOAD its configuration", "enable": "CHANGES {o} to start at boot", "disable": "CHANGES {o} not to start at boot",
             "is-active": "Checks if {o} is running", "is-enabled": "Checks if {o} starts at boot", "list-units": "Lists services", "daemon-reload": "RELOADS service definitions",
             "cat": "Shows the definition of {o}", "show": "Shows the properties of {o}", "mask": "BLOCKS service {o} from starting"}
CMDS = {
    "ls": "Lists files in {o}", "ll": "Lists files in {o}", "cat": "Shows the content of {o}", "head": "Keeps only the first {n} lines", "tail": "Keeps only the last {n} lines",
    "echo": "Prints text", "printf": "Prints text", "whoami": "Shows the logged-in user", "id": "Shows user and group IDs", "hostname": "Shows the host name",
    "uname": "Shows the system name and kernel", "uptime": "Shows how long the host is up, and its load", "date": "Shows the date and time", "pwd": "Shows the current folder",
    "cd": "Goes to the folder {o}", "df": "Shows used and free disk space", "du": "Shows how much space {o} uses", "free": "Shows memory use", "ps": "Lists running processes",
    "top": "Shows the busiest processes", "ss": "Lists network connections and listening ports", "netstat": "Lists network connections and listening ports",
    "ip": "Shows network settings: {o}", "ping": "Tests whether {o} answers on the network", "dig": "Looks up the DNS name {o}", "nslookup": "Looks up the DNS name {o}",
    "curl": "Requests the address {o}", "wget": "Downloads from {o}", "nc": "Tests or opens a network connection: {o}", "journalctl": "Shows the system log",
    "dmesg": "Shows kernel messages", "find": "Searches for files in {o}", "sort": "Sorts the lines", "uniq": "Removes or counts repeated lines", "wc": "Counts lines, words or characters",
    "cut": "Keeps some columns", "awk": "Filters or computes on columns: {o}", "sed": "Edits text while it passes through: {o}", "tr": "Replaces characters", "jq": "Extracts fields from JSON: {o}",
    "xargs": "Runs a command for every item it receives: {o}", "openssl": "Works with certificates or keys: {o}", "stat": "Shows size, owner and dates of {o}", "env": "Shows environment variables",
    "rm": "DELETES {o}", "mv": "MOVES or RENAMES {o}", "cp": "COPIES {o}", "mkdir": "CREATES the folder {o}", "touch": "CREATES an empty file or updates its date: {o}",
    "chmod": "CHANGES permissions: {o}", "chown": "CHANGES the owner: {o}", "ln": "CREATES a link: {o}", "tee": "WRITES the text to {o}", "kill": "ENDS the process {o}",
    "pkill": "ENDS processes matching {o}", "killall": "ENDS all processes named {o}", "reboot": "REBOOTS the host", "shutdown": "SHUTS DOWN the host",
    "tar": "Packs or unpacks an archive: {o}", "gzip": "COMPRESSES {o}", "zcat": "Shows a compressed file: {o}", "ssh": "Connects to another host and may run commands there: {o}",
    "scp": "Copies files between hosts: {o}", "rsync": "Synchronises files: {o}", "crictl": "Works with containers on the node: {o}", "docker": "Works with containers: {o}",
    "podman": "Works with containers: {o}", "psql": "Runs a database query: {o}", "mysql": "Runs a database query: {o}", "timeout": "Stops the command after a time limit: {o}",
    "sleep": "Waits {o} seconds", "lsof": "Lists open files and the programs using them", "lsblk": "Lists disks", "mount": "Shows or CHANGES mounted disks", "which": "Shows where the program {o} is",
    "getent": "Looks up system entries: {o}", "last": "Shows recent logins", "who": "Shows who is logged in", "w": "Shows who is logged in", "crontab": "Shows or CHANGES scheduled jobs",
    "yum": "Works with software packages: {o}", "dnf": "Works with software packages: {o}", "apt": "Works with software packages: {o}", "rpm": "Works with software packages: {o}",
    "test": "Checks a condition", "true": "Does nothing", "basename": "Keeps only the file name", "dirname": "Keeps only the folder name", "traceroute": "Shows the network route to {o}",
}


def split_steps(cmd: str) -> list[tuple[str, str]]:
    """[(text, operator after it)], reading quotes, $(...) and backticks as a shell does."""
    out, cur, quote, depth, i = [], "", "", 0, 0
    while i < len(cmd):
        ch = cmd[i]
        if ch == "\\" and quote != "'":
            cur += cmd[i:i + 2]
            i += 2
            continue
        if quote:
            quote = "" if ch == quote else quote
        elif ch in "'\"`":
            quote = ch
        elif cmd.startswith("$(", i):
            depth, cur, i = depth + 1, cur + "$(", i + 2
            continue
        elif ch == "(" and depth:
            depth += 1
        elif ch == ")" and depth:
            depth -= 1
        elif not depth:
            op = next((o for o in ("||", "&&", "|", ";", "\n", "&") if cmd.startswith(o, i)), "")
            if op == "&" and (cur.endswith((">", "<")) or cmd[i + 1:i + 2] == ">"):
                op = ""
            if op:
                out.append((cur.strip(), op))
                cur = ""
                i += len(op)
                continue
        cur += ch
        i += 1
    out.append((cur.strip(), ""))
    return [(t, o) for t, o in out if t]


def _short(s: str, n: int = 90) -> str:
    return s if len(s) <= n else s[:n - 1] + "…"


def _one(step: str) -> str:
    s = re.sub(r"^(\w+=\S*\s+)+", "", step)
    pre = ""
    if m := re.match(r"sudo\s+((-\w+\s+)*)", s):
        pre, s = "With administrator rights (sudo): ", s[m.end():]
    flags = " " + s + " "
    core = re.sub(r"\s*\d?>{1,2}\s*(&\d|/dev/null|\S+)", "", _strip_global_flags(s)).strip()
    words = core.split()
    if not words:
        return "Nothing to run"
    name = words[0].rsplit("/", 1)[-1]
    rest = [w for w in words[1:] if w]
    plain = [w for w in rest if not w.startswith("-")]
    notes = []
    if name in ("kubectl", "oc", "helm", "flux", "systemctl"):
        table = {"helm": HELM, "flux": FLUX, "systemctl": SYSTEMCTL}.get(name, KUBE)
        verb = plain[0] if plain else ""
        skip, args = False, []
        for w in rest[rest.index(verb) + 1:] if verb else []:
            if skip:
                skip = False
            elif w.startswith("-"):
                skip = w in ("-n", "--namespace", "--context", "-o", "--output", "-l", "--selector", "-c", "--container", "--sort-by", "--field-selector", "-f", "--kubeconfig")
            else:
                args.append(w)
        obj = " ".join(args) or (re.search(r"\s-f\s+(\S+)", flags) or [None, "this"])[1]
        text = table[verb].format(o=_short(obj)) if verb in table else f"Runs {name} {_short(verb)}; not in DVSynq's list, so check what it does"
        for rx, t in ((r"\s(?:-n|--namespace)[= ]+(\S+)", "in namespace {0}"), (r"\s--context[= ]+(\S+)", "on cluster context {0}")):
            if m := re.search(rx, flags):
                notes.append(t.format(m.group(1)))
        if re.search(r"\s(-A|--all-namespaces)\s", flags):
            notes.append("in all namespaces")
        if name in ("kubectl", "oc") and "--context" not in flags:
            notes.append("on the cluster currently selected in this shell")
    elif name in ("grep", "egrep", "fgrep", "zgrep"):
        pat = next((w for w in re.findall(r"'[^']*'|\"[^\"]*\"|\S+", core)[1:] if not w.startswith("-")), "")
        neg = any(re.fullmatch(r"-\w*v\w*|--invert-match", w) for w in rest)
        text = f"{'Leaves out' if neg else 'Keeps only'} lines containing {_short(pat, 60)}"
    elif name in ("head", "tail"):
        n = re.search(r"-n?\s*(\d+)", core)
        files = [w for w in plain if not w.isdigit()]
        text = CMDS[name].format(n=n.group(1) if n else 10) + (f" of {_short(' '.join(files))}" if files else "")
        if re.search(r"\s-\w*[fF]\b", flags) and name == "tail":
            notes.append("keeps running and shows new lines until stopped")
    elif name in CMDS:
        fallback = {"ls": "the current folder", "ll": "the current folder", "find": "the current folder", "du": "the current folder"}.get(name, "")
        t = CMDS[name]
        text = t.format(o=_short(" ".join(plain) or fallback or "what it receives"), n="")
    elif name.startswith("Get-"):
        text = f"Reads information on this PC (PowerShell {name})"
    else:
        text = f"Runs the program or script '{_short(name, 40)}'. DVSynq does not know it: check it before you approve"
    if m := re.search(r"(?<![0-9&])>{1,2}\s*(?!/dev/null|&)(\S+)", s):
        notes.append(f"{'ADDS the output to' if '>>' in s else 'WRITES the output to'} the file {m.group(1)}")
    if name in CMDS and not re.search(r"\b([A-Z]{5,}|ENDS|ADDS)\b", CMDS[name]) and classify(s) != "safe" and not notes:
        notes.append("this form may CHANGE something or show secrets: check its options")
    if "$(" in step or "`" in step:
        notes.append("first runs the commands inside $( ) and uses their output")
    return pre + text + (" (" + "; ".join(notes) + ")" if notes else "")


def explain(cmd: str) -> list[dict]:
    """One line per step: {"cmd", "text", "then"}. Bounded, for the card."""
    steps = split_steps(cmd or "")
    out = [{"cmd": t, "text": _one(t), "then": OPS.get(o, "")} for t, o in steps[:30]]
    if len(steps) > 30:
        out.append({"cmd": "…", "text": f"{len(steps) - 30} more steps: read the command itself", "then": ""})
    return out


def verdict(cmd: str, risk: str) -> str:
    """Why the command carries its label."""
    if risk == "dangerous":
        return "Can delete, stop or restart something. It can be hard or impossible to undo."
    if risk == "safe":
        return "Every step is on DVSynq's list of commands that only read."
    if SENSITIVE.search(cmd or ""):
        return "Reads only, but the output can contain passwords, keys or secrets, and it is sent to the AI model."
    if CHANGES.search(cmd or "") or classify(cmd or "") == "dangerous":
        return "Changes something."
    return "At least one step changes something, or is not on DVSynq's list of read-only commands."


def approval_text(ev: dict, outcome: str = "", result: str = "") -> str:
    """The whole card as Markdown: to copy, save, or have checked by somebody else."""
    a = ev.get("args") or {}
    cmd = a.get("command") or a.get("text") or ""
    out = [f"# {'Command' if cmd else 'Action'} for approval: DVSynq AI", ""]
    rows = [("Status", outcome or "waiting for approval"), ("Time", ev.get("time") or time.strftime("%Y-%m-%d %H:%M:%S")), ("Target", "; ".join(ev.get("targets") or []) or "this PC"),
            ("Current tab", ev.get("home", "")), ("Risk", {"safe": "read-only", "normal": "change or unknown"}.get(ev.get("risk", ""), ev.get("risk", ""))),
            ("Production", "yes, by its name" if ev.get("prod") else "")]
    out += [f"- **{k}:** {v}" for k, v in rows if v] + [""]
    if cmd:
        fence = "```" if "```" not in cmd else "~~~~"
        out += ["## Command", "", fence + "bash", cmd, fence, ""]
    else:
        import json
        out += ["## Action", "", ev.get("title", ""), "", "```json", json.dumps({k: v for k, v in a.items() if k not in ("reason", "summary", "_impact")}, indent=1, default=str)[:20000], "```", ""]
    out += ["## What it does (AI)", "", ev.get("summary") or "The AI gave no description.", "", "## Why it is needed (AI)", "", ev.get("reason") or "The AI gave no reason.", ""]
    if ev.get("steps"):
        out += ["## Step by step (DVSynq, from the command itself, no AI)", ""]
        out += [f"{i}. `{s['cmd']}`  \n   {s['text']}" + (f". Then {s['then']}" if s["then"] and s["then"] != "then" else "") for i, s in enumerate(ev["steps"], 1)] + [""]
    if ev.get("why_risk") or ev.get("impact"):
        out += ["## Risk and impact", ""] + [f"- {x}" for x in [ev.get("why_risk", ""), *(ev.get("impact") or [])] if x] + [""]
    if result:
        out += ["## Result (shortened)", "", "```", result, "```", ""]
    out.append("AI descriptions can be wrong. Compare them with the command and the step-by-step reading.")
    return "\n".join(out) + "\n"
