"""Find what holds a namespace up: the Flux objects that wait for others, and the one at the start of the chain.

Only reads. The commands print one short line per fact, so the terminal shows what was read:
  F "HelmRelease" "shop" "web" "suspended" "12" "11"      object, generation, observed generation
  C "Ready" "False" "UpgradeFailed" "2026-10-28T05:07:00Z" "message"
  D "shop" "db"                                           waits for
  S "HelmRepository" "shop" "charts"                      takes its content from
"""
from __future__ import annotations

import ast
import re
import shlex
from datetime import datetime, timezone

Q = '{{printf "%q" '


def _opt(field: str) -> str:
    return '{{with ' + field + '}}{{printf "%q" .}}{{else}}""{{end}}'


_HEAD = ('{{range .items}}F {{printf "%q" .kind}} {{printf "%q" .metadata.namespace}} {{printf "%q" .metadata.name}} {{if .spec.suspend}}"suspended"{{else}}""{{end}} '
         '"{{.metadata.generation}}" {{with .status}}{{with .observedGeneration}}"{{.}}"{{else}}""{{end}}{{else}}""{{end}}{{"\\n"}}'
         '{{with .status}}{{range .conditions}}C {{printf "%q" .type}} {{printf "%q" .status}} ' + _opt(".reason") + ' ' + _opt(".lastTransitionTime") + ' ' + _opt(".message") + '{{"\\n"}}{{end}}{{end}}')
_DEPS = '{{range .spec.dependsOn}}D ' + _opt(".namespace") + ' {{printf "%q" .name}}{{"\\n"}}{{end}}'
_REF = 'S {{printf "%q" .kind}} ' + _opt(".namespace") + ' {{printf "%q" .name}}{{"\\n"}}'
KS_TEMPLATE = _HEAD + _DEPS + '{{with .spec.sourceRef}}' + _REF + '{{end}}{{end}}'
HR_TEMPLATE = _HEAD + _DEPS + '{{with .spec.chart}}{{with .spec}}{{with .sourceRef}}' + _REF + '{{end}}{{end}}{{end}}{{with .spec.chartRef}}' + _REF + '{{end}}{{end}}'
SRC_TEMPLATE = _HEAD + '{{end}}'
KS = "kustomizations.kustomize.toolkit.fluxcd.io"
HR = "helmreleases.helm.toolkit.fluxcd.io"
SOURCES = ("gitrepositories", "helmrepositories", "helmcharts", "ocirepositories")
SRC = ",".join(x + ".source.toolkit.fluxcd.io" for x in SOURCES)


def commands(kubectl: str, namespace: str = "") -> dict[str, str]:
    sel = f"-n {namespace}" if namespace else "-A"
    helm_ctx = m[1] if (m := re.search(r"--context (\S+)", kubectl)) else ""
    t = shlex.quote
    return {"kustomizations": f"{kubectl} get {KS} {sel} -o go-template={t(KS_TEMPLATE)}",
            "helmreleases": f"{kubectl} get {HR} {sel} -o go-template={t(HR_TEMPLATE)}",
            "sources": f"{kubectl} get {SRC} {sel} -o go-template={t(SRC_TEMPLATE)}",
            "helm": "helm list" + (f" --kube-context {helm_ctx}" if helm_ctx else "") + f" {sel} --failed --pending"}


# ------------------------------------------------------------------ what could not be read
NOT_READ = [
    (re.compile(r"\(Forbidden\)|is forbidden:|cannot list resource", re.I), "your account may not read this here"),
    (re.compile(r"doesn't have a resource type|could not find the requested resource|no matches for kind", re.I), "not installed in this cluster"),
    (re.compile(r"Metrics API not available|metrics not available", re.I), "the cluster has no metrics service"),
    (re.compile(r"command not found|is not recognized as|not found: (?:helm|kubectl)|No such file or directory", re.I), "the program is not installed on this host"),
    (re.compile(r"context \"?[^\"\n]*\"? does not exist|no context exists|context was not found", re.I), "this context does not exist here"),
    (re.compile(r"namespaces? \"[^\"]+\" not found", re.I), "this namespace does not exist"),
    (re.compile(r"Unauthorized|must be logged in|provide credentials|Please enter Username|oidc|device code|token (?:has|is) expired", re.I), "you are not signed in to the cluster"),
    (re.compile(r"Unable to connect to the server|connection refused|was refused|i/o timeout|no such host|network is unreachable|TLS handshake|x509:|the server is currently unable", re.I), "the cluster cannot be reached"),
    (re.compile(r"^\s*(?:error|Error):|^Error from server", re.M), "the command failed"),
]


def not_read(text: str, exit_code=0, timed_out: bool = False) -> str:
    """Why this output is no answer, or "". An error next to rows is also no full answer."""
    if timed_out:
        return "no answer in time"
    for line in (text or "").splitlines():
        if re.match(r"\s*(?:Error|error|E\d{4} |Unable to|The connection|bash:|-?(?:ba|z|k|da)?sh:|zsh:|command not found|You must|Please enter)|.*(?:command not found|is not recognized as)", line):
            for rx, why in NOT_READ:
                if rx.search(line):
                    return why
    return ""


# ------------------------------------------------------------------ reading
_STR = re.compile(r'"(?:[^"\\]|\\.)*"')


def _words(line: str) -> list[str]:
    out = []
    for m in _STR.finditer(line):
        try:
            out.append(str(ast.literal_eval(m[0])))
        except (ValueError, SyntaxError):
            out.append(m[0][1:-1])
    return out


def parse(text: str) -> list[dict]:
    items: list[dict] = []
    for line in (text or "").splitlines():
        k, w = line[:2], _words(line)
        if k == "F " and len(w) >= 6:
            items.append({"kind": w[0], "ns": w[1], "name": w[2], "suspended": w[3] == "suspended", "gen": w[4], "seen": w[5], "conds": {}, "deps": [], "source": None})
        elif not items:
            continue
        elif k == "C " and len(w) >= 5:
            items[-1]["conds"][w[0]] = {"status": w[1], "reason": w[2], "since": w[3], "message": w[4]}
        elif k == "D " and len(w) >= 2:
            items[-1]["deps"].append((items[-1]["kind"], w[0] or items[-1]["ns"], w[1]))
        elif k == "S " and len(w) >= 3:
            items[-1]["source"] = (w[0], w[1] or items[-1]["ns"], w[2])
    return items


def ready(o: dict) -> str:
    """ready | failed | working | unknown"""
    c = o["conds"].get("Ready")
    if o["conds"].get("Stalled", {}).get("status") == "True":
        return "failed"
    if not c:
        return "unknown" if not o["suspended"] else "ready"
    if c["status"] == "True":
        return "ready"
    return "working" if c["status"] == "Unknown" else "failed"


# message -> (what it means, next step). {ns} {name} {obj} {k} are filled in. A step that changes something is only typed.
CAUSES = [
    (r'(?P<kind>Job|StatefulSet|Deployment|DaemonSet|PersistentVolumeClaim|Service)(?:\.[\w.]+)? "(?P<obj>[^"]+)" is invalid.*?(?:immutable|Forbidden: updates to)',
     "The change touches a field of {kind} {obj} that Kubernetes does not let anybody change. The object must be made again.",
     ["{k} -n {ns} get {lkind} {obj} -o yaml", "{k} -n {ns} delete {lkind} {obj}", "flux{fc} -n {ns} reconcile helmrelease {name} --force"]),
    (r"field is immutable|cannot patch.*immutable", "The change touches a field that Kubernetes does not let anybody change. The object must be made again.", ["helm{hc} -n {ns} history {name}"]),
    (r"another operation \(install/upgrade/rollback\) is in progress|pending-(?:upgrade|install|rollback)", "An earlier Helm run was cut off and left a lock.",
     ["helm{hc} -n {ns} history {name}", "helm{hc} -n {ns} rollback {name}"]),
    (r"yaml: line (?P<line>\d+)[^\n]*|error converting YAML|error parsing .*yaml|mapping values are not allowed|did not find expected", "A YAML file in Git is broken{at}. Check it with: YAML check.", []),
    (r"dependency '(?P<obj>[^']+)' (?:is not ready|not found)|unable to get '(?P<obj2>[^']+)' dependency", "It waits for {obj}.", []),
    (r"(?:Secret|ConfigMap|secrets?|configmaps?) (?:\"|')?(?P<obj>[\w./\-]+)(?:\"|')? not found|could not find (?:Secret|ConfigMap)", "A Secret or ConfigMap that it needs does not exist: {obj}", ["{k} -n {ns} get secrets,configmaps"]),
    (r"no matches for kind \"(?P<obj>[^\"]+)\"", "The cluster does not know {obj}. Its definition (CRD) is missing or a newer version is needed.", ["{k} api-resources"]),
    (r"admission webhook \"(?P<obj>[^\"]+)\" denied", "A rule of the cluster ({obj}) refused the change.", []),
    (r"exceeded quota", "The quota of the namespace is used up.", ["{k} -n {ns} describe resourcequota"]),
    (r"is forbidden|cannot (?:get|create|patch|update|delete|list) resource", "The service account of Flux has no permission for this.", ["{k} -n {ns} get rolebindings"]),
    (r"authentication required|authorization failed|invalid credentials|access denied|\b40[13]\b|permission denied|Repository not found", "The sign-in to the source failed. The user, token or key is wrong or has expired.", ["{k} -n {ns} describe {lkind0} {name}"]),
    (r"x509|certificate (?:has expired|signed by unknown|is not valid|verify)", "The certificate of the source is not accepted.", []),
    (r"no such host|connection refused|i/o timeout|no route to host|\b50[0234]\b|EOF", "The source or service could not be reached.", ["flux{fc} -n {ns} reconcile source {src} {name}"]),
    (r"no chart version found|chart .* not found|no '[^']+' chart|invalid chart reference", "The chart or this version of it is not in the repository.", []),
    (r"cannot decrypt|sops|decryption", "An encrypted value could not be read.", []),
    (r"timed out|deadline exceeded|timeout", "The new pods did not become ready in time.", ["{k} -n {ns} get pods -l app.kubernetes.io/instance={name}", "{k} -n {ns} get events --field-selector type=Warning --sort-by=.lastTimestamp"]),
    (r"execution error at|template: |values don't meet the specifications|nil pointer evaluating", "The chart cannot be rendered with these values.", ["helm{hc} -n {ns} get values {name}"]),
    (r"[Hh]ealth ?check failed", "What it created did not become healthy.", ["{k} -n {ns} describe {lkind0} {name}"]),
]
SAFE_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._\-]{0,252}$")
HEALTH = re.compile(r"\b([A-Z]\w+)/([\w.\-]+)/([\w.\-]+)(?: status: '(\w+)')?")


def explain(o: dict, kubectl: str) -> dict:
    msgs = [c["message"] for k, c in o["conds"].items() if k in ("Ready", "Released", "Stalled", "TestSuccess", "Remediated") and c["status"] != "True" or k == "Stalled"]
    text = "\n".join(dict.fromkeys(x for x in msgs if x))
    ctx = m[1] if (m := re.search(r"--context (\S+)", kubectl)) else ""
    v = {"ns": o["ns"], "name": o["name"], "k": kubectl, "fc": f" --context {ctx}" if ctx else "", "hc": f" --kube-context {ctx}" if ctx else "",
         "lkind0": o["kind"].lower(), "src": {"GitRepository": "git", "HelmRepository": "helm", "HelmChart": "chart", "OCIRepository": "oci"}.get(o["kind"], "git"), "obj": "", "kind": "", "lkind": "", "at": ""}
    cause, steps = "", []
    for rx, why, cmds in CAUSES:
        if m := re.search(rx, text, re.S if "invalid" in rx else 0):
            g = m.groupdict()
            v["obj"] = g.get("obj") or g.get("obj2") or ""
            v["kind"], v["lkind"] = g.get("kind") or "", (g.get("kind") or "").lower()
            v["at"] = f", line {ln[1]}" if (ln := re.search(r"\bline (\d+)", text)) else ""
            cause = why.format(**v).removesuffix(": ").rstrip()
            steps = [c.format(**v) for c in cmds if "{obj}" not in c or SAFE_NAME.match(v["obj"])]
            break
    if o["suspended"]:
        cause = "It is suspended: Flux leaves it alone until somebody resumes it. Look in Git too, it may be set there." + (f" {cause}" if cause else "")
        steps = [f"flux{v['fc']} -n {o['ns']} resume {_flux_kind(o['kind'])} {o['name']}"] + steps
    elif ready(o) == "working":
        cause = cause or "Flux is working on it. If this takes long, look at its pods and events."
        steps = steps or [f"{kubectl} -n {o['ns']} describe {o['kind'].lower()} {o['name']}"]
    elif ready(o) == "unknown":
        cause = "Flux has not looked at it yet. Its controller may not run."
    gave_up = o["conds"].get("Stalled", {}).get("status") == "True" or re.search(r"retries exhausted|RetriesExceeded", text + str(o["conds"].get("Stalled", {}).get("reason")))
    if gave_up and not o["suspended"]:
        cause = (cause or "The last attempt failed.") + " Flux has given up and will not try again by itself."
        if o["kind"] == "HelmRelease" and not any("--force" in s for s in steps):
            steps.append(f"flux{v['fc']} -n {o['ns']} reconcile helmrelease {o['name']} --reset")
    if not steps:
        steps = [f"{kubectl} -n {o['ns']} describe {o['kind'].lower()} {o['name']}"]
    return {"cause": cause or "Flux says why in the message below.", "message": text, "steps": steps}


def _flux_kind(kind: str) -> str:
    return {"Kustomization": "kustomization", "HelmRelease": "helmrelease", "GitRepository": "source git", "HelmRepository": "source helm", "HelmChart": "source chart", "OCIRepository": "source oci"}.get(kind, kind.lower())


def age(ts: str, now: datetime | None = None) -> str:
    try:
        t = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return ""
    s = max(0, int(((now or datetime.now(timezone.utc)) - t).total_seconds()))
    for n, w in ((604800, "week"), (86400, "day"), (3600, "hour"), (60, "minute")):
        if s >= (2 if w == "week" else 1) * n:
            c = round(s / n) if w == "week" else s // n
            return f"{c} {w}{'s' if c != 1 else ''}"
    return "less than a minute"


def analyse(outputs: dict[str, str], kubectl: str = "kubectl", failed: dict[str, str] | None = None, now: datetime | None = None) -> dict:
    """outputs of commands() -> {blockers: [...], waiting, total, helm, unread}. failed: key -> why it could not be read."""
    failed = dict(failed or {})
    objs = [o for k in ("kustomizations", "helmreleases", "sources") for o in parse(outputs.get(k, ""))]
    by = {(o["kind"], o["ns"], o["name"]): o for o in objs}
    read_ns = {o["ns"] for o in objs}
    kinds_read = {"Kustomization": "kustomizations" not in failed, "HelmRelease": "helmreleases" not in failed}
    bad = {k: o for k, o in by.items() if ready(o) != "ready" or o["suspended"] and o["seen"] and o["gen"] != o["seen"]}
    up: dict[tuple, list] = {}                              # what an object waits for, and is not ready
    notes: dict[tuple, list[str]] = {}
    for key, o in by.items():
        ups = []
        if key in bad:
            for d in o["deps"]:
                if d in bad:
                    ups.append(d)
                elif d not in by:
                    here = d[1] in read_ns and kinds_read.get(d[0], True)
                    notes.setdefault(key, []).append(f"{d[0]} {d[1]}/{d[2]} " + ("does not exist" if here else "was not read (another namespace, or no permission)"))
            if o["source"] in bad:
                ups.append(o["source"])
            if o["kind"] == "HelmRelease" and (c := ("HelmChart", o["source"][1] if o["source"] else o["ns"], f"{o['ns']}-{o['name']}")) in bad:
                ups.append(c)
            for m in HEALTH.finditer("\n".join(c["message"] for c in o["conds"].values() if c["status"] != "True")):      # a Kustomization names what is not healthy
                t = (m[1], m[2], m[3])
                if t in bad and t != key:
                    ups.append(t)
        up[key] = list(dict.fromkeys(ups))
    down: dict[tuple, set] = {}
    for k, ups in up.items():
        for u in ups:
            down.setdefault(u, set()).add(k)

    def held(k):
        seen, todo = set(), [k]
        while todo:
            for x in down.get(todo.pop(), ()):
                if x not in seen and x != k:
                    seen.add(x)
                    todo.append(x)
        return seen

    roots = [k for k in bad if not up[k]]
    covered = set(roots).union(*(held(r) for r in roots)) if roots else set()
    ring = [k for k in bad if k not in covered]             # they wait for each other
    while ring:
        ks = {ring[0]} | {x for x in held(ring[0]) if ring[0] in held(x)}
        if len(ks) == 1 and up[ring[0]]:                    # hangs on a ring, is not in it
            ring = ring[1:] + ring[:1]
            nxt = next((k for k in ring if k in held(k) or any(k in held(x) and x in held(k) for x in ring if x != k)), None)
            if nxt is None:
                break
            ks = {nxt} | {x for x in held(nxt) if nxt in held(x)}
        first = sorted(ks)[0]
        roots.append(first)
        notes.setdefault(first, []).insert(0, "waits in a circle: " + " → ".join(f"{k[0]} {k[2]}" for k in sorted(ks)) + ". No one can start. Remove one dependsOn in Git")
        covered |= ks | held(first)
        ring = [k for k in ring if k not in covered]
    out = []
    for k in roots:
        o, h = by[k], sorted(held(k))
        e = explain(o, kubectl)
        c = o["conds"].get("Ready") or {}
        since = c.get("since", "")
        out.append({"kind": k[0], "ns": k[1], "name": k[2], "state": "suspended" if o["suspended"] else ready(o), "reason": c.get("reason", ""), "since": since, "age": age(since, now),
                    "holds": [{"kind": x[0], "ns": x[1], "name": x[2]} for x in h], "notes": notes.get(k, []), **e})
    out.sort(key=lambda r: (-len(r["holds"]), {"failed": 0, "suspended": 1, "unknown": 2, "working": 3}[r["state"]], r["since"] or "~", r["name"]))
    asleep = [{"kind": k[0], "ns": k[1], "name": k[2]} for k, o in by.items() if o["suspended"] and k not in bad]
    rel = helm_rows(outputs.get("helm", "")) if "helm" not in failed else []
    known = {o["name"] for o in objs if o["kind"] == "HelmRelease" and (o["kind"], o["ns"], o["name"]) in bad}
    helm = [{"name": f[0], "ns": f[1], "revision": f[2], "status": m[0]} for x in rel if len(f := x.split()) > 4 and (m := re.search(r"\b(failed|pending-\w+)\b", x)) and f[0] not in known]
    flux = bool(objs) or not (failed.get("kustomizations") and failed.get("helmreleases"))
    return {"blockers": out, "waiting": len(covered - set(roots)), "total": len(objs), "ready": len(objs) - len(bad), "suspended": asleep, "helm": helm, "unread": failed, "flux": flux}


def helm_rows(text: str) -> list[str]:
    """The releases of helm list: what is under the heading. Helm also prints warnings, for example about the rights of the kubeconfig file."""
    lines = (text or "").splitlines()
    at = next((i for i, x in enumerate(lines) if re.match(r"NAME\s+NAMESPACE\s+REVISION", x)), None)
    return [] if at is None else [x for x in lines[at + 1:] if len(x.split()) > 4 and not re.match(r"WARNING|level=|time=|coalesce", x)]


def table(text: str) -> str:
    """The same facts for people: only what is not ready."""
    rows = [(o["kind"], f"{o['ns']}/{o['name']}", (o["conds"].get("Ready") or {}).get("reason") or "-", (o["conds"].get("Ready") or {}).get("message", "").split("\n")[0][:160]) for o in parse(text) if ready(o) != "ready"]
    return "\n".join(f"{a:<14}{b:<44} {c:<24} {d}".rstrip() for a, b, c, d in rows)
