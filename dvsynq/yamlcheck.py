"""Check YAML before it goes to Git or to a cluster: broken syntax, mistakes that are valid YAML, and changes that Kubernetes refuses.

Runs nothing and asks no cluster. Text inside a block (values.yaml in a ConfigMap) is checked too: a mistake there is found by Helm or Flux only later."""
from __future__ import annotations

import re
from pathlib import Path

import yaml

LIMIT = "DVSynq reads only this text. It does not know your cluster, your charts or your policies. For the last word use: kubectl apply --dry-run=server, or helm template."
LEVELS = ("error", "warn", "info")
HIDE = re.compile(r"passw|secret|token|api[_-]?key|private[_-]?key|credential", re.I)
MAX = 8_000_000


class _Loader(yaml.SafeLoader):
    ESCAPE_REPLACEMENTS = {**yaml.SafeLoader.ESCAPE_REPLACEMENTS, "'": "'"}      # \' inside "...": Kubernetes, Flux and Helm take it, other programs do not
    pass


class _Map(dict):
    """A mapping that knows its lines: .at[key] = line of the key, .twice = [(key, first line, second line)]"""
    at: dict
    line: int
    twice: list


class _Seq(list):
    line: int
    at: list


def _no_blocks(lines: list[str]) -> list[str]:
    """The lines without comments and without the text in blocks (|, >); those are empty."""
    out, block = [], None
    for x in lines:
        ind = len(x) - len(x.lstrip(" "))
        if block is not None and (not x.strip() or ind > block):
            out.append("")
            continue
        block = ind if re.search(r":\s*[|>][+\-\d]*\s*(#.*)?$", x) else None
        out.append("" if x.lstrip().startswith("#") else x)
    return out


VAR = re.compile(r"\$\{|\{\{|\$\(|\$[A-Z_]{2,}")                         # filled in later by Flux, kustomize or a pipeline


def _pairs(ld, node, deep=True):
    m = _Map()
    m.at, m.line, m.twice = {}, node.start_mark.line + 1, []
    ld.flatten_mapping(node) if any(k.tag == "tag:yaml.org,2002:merge" for k, _ in node.value) else None
    for k, v in node.value:
        key = ld.construct_object(k, deep=True)
        try:
            hash(key)
        except TypeError:
            key = str(key)
        if key in m and k.start_mark.line + 1 != m.at.get(key):
            m.twice.append((key, m.at[key], k.start_mark.line + 1))
        m[key] = ld.construct_object(v, deep=True)
        m.at[key] = k.start_mark.line + 1
    return m


def _seq(ld, node):
    s = _Seq(ld.construct_object(x, deep=True) for x in node.value)
    s.line, s.at = node.start_mark.line + 1, [x.start_mark.line + 1 for x in node.value]
    return s


_Loader.add_constructor("tag:yaml.org,2002:map", _pairs)
_Loader.add_constructor("tag:yaml.org,2002:seq", _seq)
_Loader.add_constructor("tag:yaml.org,2002:timestamp", lambda ld, n: ld.construct_scalar(n))
_Loader.add_multi_constructor("!", lambda ld, suffix, node: ld.construct_scalar(node) if isinstance(node, yaml.ScalarNode) else _seq(ld, node) if isinstance(node, yaml.SequenceNode) else _pairs(ld, node))


class Doc:
    def __init__(self, file: str, data, line: int):
        self.file, self.data, self.line = file, data, line

    @property
    def id(self) -> tuple:
        m = self.data.get("metadata") if isinstance(self.data, dict) else None
        m = m if isinstance(m, dict) else {}
        return (str(self.data.get("kind", "")), str(m.get("namespace") or ""), str(m.get("name") or m.get("generateName") or "")) if isinstance(self.data, dict) else ("", "", "")

    @property
    def title(self) -> str:
        k, ns, n = self.id
        return f"{k} {ns + '/' if ns else ''}{n}".strip()


# ------------------------------------------------------------------ syntax
def _syntax(e: yaml.MarkedYAMLError, text: str) -> tuple[int, str, str]:
    """(line, what is wrong, what to do) in plain words."""
    lines = text.split("\n")
    pm, cm = e.problem_mark, e.context_mark
    n = min((pm.line if pm else 0), len(lines) - 1)
    p, line = str(e.problem or ""), lines[n] if lines else ""
    prev = next((i for i in range(n - 1, -1, -1) if lines[i].strip() and not lines[i].lstrip().startswith("#")), None)
    before = lines[prev] if prev is not None else ""
    ind = lambda s: len(s) - len(s.lstrip(" "))                                                                                       # noqa: E731
    if "\\t" in repr(line[:len(line) - len(line.lstrip())]) or "'\\t'" in p:
        return n + 1, "There is a tab at the start of the line. YAML allows only spaces there", "Replace the tab with spaces"
    if prev is not None and re.search(r":\s*(\{\s*\}|\[\s*\])\s*(#.*)?$", before) and ind(line) > ind(before):
        v = re.search(r"(\{\s*\}|\[\s*\])", before)[1]
        return n + 1, f"Line {prev + 1} already has the empty value {v}, and this line is indented under it", f"Remove {v} on line {prev + 1}"
    if prev is not None and ind(line) > ind(before) and re.match(r"\s*[\w.\-/\"']+:\s+[^|>&*!\s#]", before) and not before.rstrip().endswith(":") and "mapping values" in p:
        return n + 1, f"This line is indented under line {prev + 1}, which already has a value", f"Put it at the same indentation as line {prev + 1}, or remove the value there"
    if "mapping values are not allowed" in p:
        return n + 1, "There is a second “: ” in this line, or the line is indented too far", "Put the value in quotes, or correct the indentation"
    if "found unexpected end of stream" in p or "while scanning a quoted scalar" in str(e.context or ""):
        return (cm.line + 1 if cm else n + 1), "A quote is opened here and never closed", "Close the quote"
    if "expected <block end>" in p:
        at = cm.line + 1 if cm else 1
        return n + 1, f"The indentation does not fit the block that starts on line {at}", "Move the line so that it starts in the same column as the other keys of its block"
    if "could not find expected ':'" in p:
        at = cm.line + 1 if cm else n + 1
        return at, "A key without “:”, or text that belongs to the line before", "Add “: ”, or indent the text under its key"
    if "expected '<document start>'" in p:
        return n + 1, "This line does not fit what is above it: the indentation is wrong, or “---” is missing between two objects", "Correct the indentation, or put --- on a line of its own"
    if "undefined alias" in p:
        return n + 1, f"{p[:1].upper() + p[1:]}. The anchor (&) must come before it, in the same document", ""
    if "found character" in p and "cannot start any token" in p:
        ch = m[1] if (m := re.search(r"character '(.+?)'", p)) else "this character"
        return n + 1, f"A value cannot start with {ch}", "Put the value in quotes"
    if "expected ',' or" in p:
        return (cm.line + 1 if cm else n + 1), "A bracket is not closed, or a comma is missing", "Close the bracket"
    return n + 1, (p[:1].upper() + p[1:] if p else "This is not valid YAML") + (f" ({e.context})" if e.context else ""), ""


class Checker:
    def __init__(self, name: str, text: str):
        self.name, self.findings, self.docs, self.text = name, [], [], text
        self.cap = {}

    def add(self, level: str, line: int | None, title: str, note: str = "", fix: str = "", kind: str = ""):
        k = kind or title
        self.cap[k] = self.cap.get(k, 0) + 1
        if self.cap[k] <= 30:
            q = self.lines[line - 1].strip()[:160] if line and 0 < line <= len(self.lines) else ""
            if HIDE.search(q.split(":")[0]) and ":" in q:
                q = q.split(":")[0] + ": ●●●"
            self.findings.append({"level": level, "line": line, "title": title, "note": note, "fix": fix, "quote": q})

    def run(self):
        text = self.text.replace("\r\n", "\n").replace("\r", "\n").lstrip("\ufeff")
        self.lines = text.split("\n")
        if len(text) > MAX:
            raise ValueError("The file is larger than 8 MB")
        if not text.strip():
            self.add("warn", None, "The file is empty")
            return self
        if m := re.search(r"^(<{7}|={7}|>{7})( |$)", text, re.M):
            self.add("error", text.count("\n", 0, m.start()) + 1, "A merge conflict of Git is still in the file", fix="Choose one of the two versions and remove the lines with <<<<<<<, ======= and >>>>>>>")
        plain = _no_blocks(self.lines)
        if any(re.match(r"\s*\{\{-?|\s*(?:- )?[\w.\-/\"']+:\s+[^\"'#]*(?<!\$)\{\{", x) for x in plain):
            self.add("info", None, "This is a Helm template and cannot be checked before it is rendered", fix="helm template RELEASE CHART -f values.yaml > out.yaml, then check out.yaml")
            return self
        try:
            self.docs = self.load(text, self.name, 0)
        except yaml.MarkedYAMLError as e:
            n, what, fix = _syntax(e, text)
            self.add("error", n, "The YAML is broken", what, fix)
            return self
        except yaml.YAMLError as e:
            pos = getattr(e, "position", None)
            self.add("error", text.count("\n", 0, pos) + 1 if isinstance(pos, int) else None, "The YAML is broken", f"A character that is not allowed: {str(e).splitlines()[0][:160]}", "Remove the invisible character")
            return self
        if "\\'" in text:
            try:
                list(yaml.compose_all(text, yaml.SafeLoader))
            except yaml.MarkedYAMLError as e:
                if e.problem_mark and "escape character" in str(e.problem):
                    self.add("warn", e.problem_mark.line + 1, "\\' inside double quotes", "kubectl accepts it, but it is not standard YAML, and other programs refuse the file", "Write ' without the backslash", "escape")
        for d in self.docs:
            self.walk(d.data, "", 0)
            if isinstance(d.data, dict) and ("apiVersion" in d.data or "kind" in d.data):
                self.manifest(d)
            elif isinstance(d.data, str) and ":" not in d.data and len(self.docs) == 1:
                self.add("warn", d.line, "This is only text, no YAML keys", fix="Look for a missing space after “:”")
        self.quirks()
        return self

    def load(self, text: str, name: str, shift: int) -> list[Doc]:
        ld = _Loader(text)
        out = []
        try:
            while ld.check_node():
                node = ld.get_node()
                out.append(Doc(name, ld.construct_document(node), node.start_mark.line + 1 + shift))
        finally:
            ld.dispose()
        return [d for d in out if d.data is not None]

    # -------------------------------------------------------------- valid YAML that is still wrong
    def walk(self, x, path: str, shift: int, depth: int = 0):
        if depth > 90:
            return
        if isinstance(x, _Map):
            for k, a, b in x.twice:
                self.add("error", b + shift, f"“{k}” is there twice", f"First on line {a + shift}. Only the second one counts, and Flux and kubectl may refuse the file", "Put both together", "twice")
            for k, v in x.items():
                p = f"{path}.{k}" if path else str(k)
                if isinstance(v, str) and "\n" in v and re.search(r"\.ya?ml$|\.json$", str(k)) or isinstance(v, str) and str(k) in ("values", "valuesContent") and "\n" in v:
                    self.inner(v, x.at.get(k, 0) + shift, p)
                self.walk(v, p, shift, depth + 1)
        elif isinstance(x, _Seq):
            for i, v in enumerate(x):
                self.walk(v, f"{path}[{i}]", shift, depth + 1)

    def inner(self, text: str, line: int, path: str):
        """YAML inside a text block, for example values.yaml in a ConfigMap."""
        if re.search(r"^\s*\{\{", text, re.M):
            return
        try:
            for d in self.load(text, self.name, line):
                self.walk(d.data, path, line)
        except yaml.MarkedYAMLError as e:
            n, what, fix = _syntax(e, text)
            what = re.sub(r"\b([Ll])ine (\d+)", lambda m: f"{m[1]}ine {int(m[2]) + line}", what)
            fix = re.sub(r"\bline (\d+)", lambda m: f"line {int(m[1]) + line}", fix)
            self.add("error", n + line, f"The YAML inside {path} is broken", what + ". The file itself is valid, so Git and Flux take it, and Helm fails later", fix)
        except yaml.YAMLError:
            self.add("error", line, f"The YAML inside {path} is broken")

    def quirks(self):
        for i, s in enumerate(_no_blocks(self.lines), 1):
            if m := re.search(r"[\u00a0\u200b\u2013\u2014\u201c\u201d\u2018\u2019]", s.split(" #")[0]):
                self.add("warn", i, "A typographic character, as Word and chat programs make them", f"U+{ord(m[0]):04X} in column {m.start() + 1}", "Type the character again", "typo")
            elif re.match(r"\s*[A-Za-z][\w.\-]*:(?!\d+\s*$)[^\s/:\\'\"\]},][^:]*$", s) and not re.search(r"://|\d:\d", s):
                self.add("warn", i, "No space after “:”", "YAML reads this line as text, not as key and value", "Add a space", "space")
            elif m := re.match(r"\s*(?:- )?([\w.\-/]+):\s+(yes|no|on|off|Yes|No|On|Off|NO|YES)\s*(#.*)?$", s):
                self.add("info", i, "yes, no, on and off mean true or false in YAML", "Kubernetes tools read them so, other programs as text", f'Write true or false, or "{m[2]}" for the text', "bool")

    # -------------------------------------------------------------- Kubernetes
    def manifest(self, d: Doc):
        o, at = d.data, d.data.at
        kind, api = o.get("kind"), str(o.get("apiVersion") or "")
        if not kind and api in ("v1", "v2") and "version" in o and "name" in o:      # Chart.yaml
            return
        if kind == "List" and isinstance(o.get("items"), list):
            for i, x in enumerate(o["items"]):
                if isinstance(x, _Map):
                    self.manifest(Doc(d.file, x, x.line))
            return
        for k in ("apiVersion", "kind"):
            if not o.get(k):
                self.add("error", d.line, f"“{k}” is missing")
        meta = o.get("metadata")
        if api.startswith("kustomize.config.k8s.io") or "metadata" not in o and not ("spec" in o or "data" in o):      # configuration files of programs
            return
        if _patch(str(kind), o):
            self.add("info", d.line, f"Only a part of a {kind}, as in a patch for kustomize", "What is missing here is not checked", kind="patch")
            return
        if not isinstance(meta, dict) or not (meta.get("name") or meta.get("generateName")):
            self.add("error", at.get("metadata", d.line), "The object has no metadata.name")
            meta = meta if isinstance(meta, dict) else {}
        name = meta.get("name")
        if name is not None and not VAR.search(str(name)) and (not isinstance(name, str) or not re.match(r"^[a-z0-9]([a-z0-9.\-]{0,251}[a-z0-9])?$", name)) and kind not in ("Role", "ClusterRole", "RoleBinding", "ClusterRoleBinding"):
            self.add("error", meta.at.get("name") if isinstance(meta, _Map) else None, "The name is not allowed in Kubernetes", "Only small letters, digits, “-” and “.”, and a number needs quotes")
        for f in ("labels", "annotations"):
            self.strings(meta.get(f), f"metadata.{f}", f == "labels")
        top = {"apiVersion", "kind", "metadata", "spec", "status", "data", "binaryData", "stringData", "type", "immutable", "rules", "subjects", "roleRef", "aggregationRule", "webhooks", "provisioner", "parameters", "reclaimPolicy",
               "mountOptions", "allowVolumeExpansion", "volumeBindingMode", "allowedTopologies", "automountServiceAccountToken", "secrets", "imagePullSecrets", "value", "globalDefault", "description", "preemptionPolicy", "handler", "scheduling",
               "overhead", "subsets", "endpoints", "ports", "addressType", "items", "sops", "driver", "webhook", "involvedObject", "roleref"}
        if kind in WORKLOADS or kind in ("Service", "Ingress", "HelmRelease", "Kustomization", "PersistentVolumeClaim", "ConfigMap", "Secret", "Pod"):
            for k in o:
                if k not in top:
                    self.add("error", at.get(k), f"“{k}” does not belong at the top level of a {kind}", "Kubernetes ignores or refuses it there", "Indent it, for example under spec:" if kind not in ("ConfigMap", "Secret") else "Indent it under data:", "top")
        spec = o.get("spec")
        if "spec" in o and spec is None and kind in WORKLOADS + ("Service", "Ingress", "HelmRelease", "Kustomization"):
            self.add("error", at.get("spec"), "“spec” is empty", fix="Check the indentation of the lines below it")
        if kind in WORKLOADS and not isinstance(spec, dict) and "spec" not in o:
            self.add("error", d.line, f"The {kind} has no spec")
        if rm := REMOVED.get((api, str(kind))) or REMOVED.get((api, "*")):
            self.add("warn", at.get("apiVersion"), f"{api} {kind} no longer exists since Kubernetes {rm[0]}", fix=f"Use {rm[1]}", kind="api")
        if kind == "Secret" and "sops" not in o:
            vals = [v for f in ("data", "stringData") for v in ((o.get(f) or {}).values() if isinstance(o.get(f), dict) else ()) if v]
            if vals and not str((meta.get("annotations") or {}).get("sealedsecrets.bitnami.com/managed", "")):
                self.add("warn", at.get("data") or at.get("stringData"), "A Secret in plain text", "base64 is no protection. Everybody who can read the repository can read it", "Encrypt it (SOPS, Sealed Secrets) or keep it in a vault", "plain")
        if kind == "ConfigMap":
            for f in ("data", "binaryData"):
                self.strings(o.get(f), f, False)
        if isinstance(spec, dict):
            self.spec(str(kind), api, spec, d)

    def strings(self, m, where: str, label: bool):
        if m is None:
            return
        if not isinstance(m, _Map):
            self.add("error", getattr(m, "line", None), f"{where} must be a list of keys and values")
            return
        for k, v in m.items():
            if not isinstance(v, str):                      # ${NAME} alone is text here and may become a number
                shown = {True: "true", False: "false", None: "nothing"}.get(v, v) if isinstance(v, (bool, type(None))) else v
                if v is None and not label:
                    self.add("warn", m.at.get(k), f"{where}: “{k}” has no value", "Kubernetes needs text here", 'Write ""', "novalue")
                else:
                    self.add("error", m.at.get(k), f"{where} takes only text", f"“{k}” is {'a group of keys' if isinstance(v, (dict, list)) else shown}", f'Write "{shown}" in quotes' if not isinstance(v, (dict, list)) else "Check the indentation, or use a text block with |", "text")
            elif label and not VAR.search(v) and (len(v) > 63 or not re.match(r"^([A-Za-z0-9]([\w.\-]*[A-Za-z0-9])?)?$", v)):
                self.add("error", m.at.get(k), "This label value is not allowed", "At most 63 letters, digits, “-”, “_” and “.”", "", "label")

    def spec(self, kind: str, api: str, spec: _Map, d: Doc):
        at = getattr(spec, "at", {})
        if kind in ("Deployment", "StatefulSet", "DaemonSet", "ReplicaSet"):
            sel, tpl = (spec.get("selector") or {}), spec.get("template")
            want = sel.get("matchLabels") if isinstance(sel, dict) else None
            if not isinstance(tpl, dict):
                self.add("error", at.get("template", d.line), f"The {kind} has no pod template (spec.template)")
            if not want and not (isinstance(sel, dict) and sel.get("matchExpressions")) and "beta" in api:
                pass                                       # the old versions filled it in
            elif not want and not (isinstance(sel, dict) and sel.get("matchExpressions")):
                self.add("error", at.get("selector", d.line), f"The {kind} has no selector (spec.selector.matchLabels)")
            elif isinstance(want, dict) and isinstance(tpl, dict):
                got = ((tpl.get("metadata") or {}).get("labels") or {}) if isinstance(tpl.get("metadata"), (dict, type(None))) else {}
                if diff := [k for k, v in want.items() if got.get(k) != v]:
                    self.add("error", at.get("selector"), "The selector does not fit the labels of the pods", f"Different: {', '.join(map(str, diff))}. Kubernetes refuses this", "Use the same labels in spec.selector and spec.template.metadata.labels")
            if "replicas" in spec and not isinstance(spec["replicas"], int) and not VAR.search(str(spec["replicas"])):
                self.add("error", at.get("replicas"), "replicas must be a number without quotes")
        for pod in _pods(kind, spec):
            self.pod(kind, pod)
        if kind == "Kustomization" and "kustomize.toolkit" in api or kind == "HelmRelease":
            need = ("interval", "sourceRef", "prune") if kind == "Kustomization" else ("interval",)
            for k in need:
                if k not in spec:
                    self.add("error", d.line, f"The {kind} has no spec.{k}")
            if kind == "HelmRelease" and not spec.get("chart") and not spec.get("chartRef"):
                self.add("error", d.line, "The HelmRelease has no spec.chart")
            for x in spec.get("dependsOn") or []:
                if isinstance(x, dict) and x.get("name") == d.id[2] and (x.get("namespace") or d.id[1]) == d.id[1]:
                    self.add("error", getattr(x, "line", None), "It waits for itself (dependsOn)")
            if isinstance(spec.get("values"), str):
                self.add("error", at.get("values"), "spec.values is text", "Helm needs keys and values here", "Remove the | after values:")
        if kind == "Service":
            for p in spec.get("ports") or []:
                if isinstance(p, dict) and isinstance(p.get("port"), str) and not VAR.search(p["port"]):
                    self.add("error", p.at.get("port"), "port must be a number without quotes")

    def pod(self, kind: str, pod: _Map):
        for f in ("nodeSelector",):
            self.strings(pod.get(f), f, False)
        names: dict = {}
        vols = {v.get("name") for v in pod.get("volumes") or [] if isinstance(v, dict)}
        for g in ("initContainers", "containers"):
            cs = pod.get(g)
            if cs is None:
                if g == "containers":
                    self.add("error", pod.line, "The pod has no containers")
                continue
            if not isinstance(cs, list):
                self.add("error", pod.at.get(g), f"{g} must be a list", fix="Start each container with “- name:”")
                continue
            for c in cs:
                if not isinstance(c, _Map):
                    continue
                n = c.get("name")
                if not n:
                    self.add("error", c.line, "A container has no name")
                elif n in names:
                    self.add("error", c.at.get("name"), f"Two containers have the name {n}")
                names[n] = 1
                if not c.get("image"):
                    self.add("error", c.line, f"The container {n or ''} has no image".replace("  ", " "))
                seen: dict = {}
                for e in c.get("env") or []:
                    if not isinstance(e, _Map):
                        continue
                    if "value" in e and e["value"] is not None and not isinstance(e["value"], str):
                        v = {True: "true", False: "false"}.get(e["value"], e["value"]) if isinstance(e["value"], bool) else e["value"]
                        self.add("error", e.at.get("value"), "Values of environment variables must be text", f"{e.get('name')} is {'a group' if isinstance(v, (dict, list)) else v}", f'Write "{v}" in quotes', "env")
                    if e.get("name") in seen:
                        self.add("warn", e.at.get("name"), f"The variable {e.get('name')} is there twice", f"First on line {seen[e.get('name')]}. The last one counts")
                    seen[e.get("name")] = e.at.get("name")
                for v in c.get("volumeMounts") or []:
                    if isinstance(v, _Map) and v.get("name") not in vols and kind != "StatefulSet":
                        self.add("error", v.line, f"The volume {v.get('name')} is mounted, but not defined in volumes")
                r = c.get("resources")
                if isinstance(r, dict):
                    lim, req = r.get("limits") or {}, r.get("requests") or {}
                    for k in ("cpu", "memory"):
                        a, b = quantity(req.get(k)) if isinstance(req, dict) else None, quantity(lim.get(k)) if isinstance(lim, dict) else None
                        if a is not None and b is not None and a > b:
                            self.add("error", req.at.get(k), f"The request for {k} is higher than the limit", f"{req[k]} > {lim[k]}")
                        for m, x in ((req, "request"), (lim, "limit")):
                            if isinstance(m, _Map) and m.get(k) is not None and quantity(m[k]) is None and not VAR.search(str(m[k])):
                                self.add("error", m.at.get(k), f"“{m[k]}” is no amount of {k}", f"in the {x}", "For example 500m for CPU, 512Mi for memory")
                            elif k == "memory" and isinstance(m, _Map) and re.fullmatch(r"\d+(\.\d+)?m", str(m.get(k))):
                                self.add("warn", m.at.get(k), f"{m[k]} memory is less than one byte", "m means a thousandth", "Did you mean Mi?")


def _patch(kind: str, o: dict) -> bool:
    """A part of an object that kustomize puts into another file. It has no selector and no complete containers, or no chart."""
    sp = o.get("spec")
    if "$patch" in o:
        return True
    if not isinstance(sp, dict):
        return False
    if kind in ("Deployment", "StatefulSet", "DaemonSet", "ReplicaSet") and not sp.get("selector"):
        cs = [c for p in _pods(kind, sp) for g in ("containers", "initContainers") for c in p.get(g) or [] if isinstance(c, dict)] if isinstance(sp, _Map) else []
        return not cs or any(not c.get("image") for c in cs)
    ch = sp.get("chart")
    return kind == "HelmRelease" and "interval" not in sp and not sp.get("chartRef") and not (isinstance(ch, dict) and isinstance(ch.get("spec"), dict) and ch["spec"].get("sourceRef"))


WORKLOADS = ("Deployment", "StatefulSet", "DaemonSet", "ReplicaSet", "Job", "CronJob")
REMOVED = {("extensions/v1beta1", "Ingress"): ("1.22", "networking.k8s.io/v1"), ("networking.k8s.io/v1beta1", "*"): ("1.22", "networking.k8s.io/v1"), ("extensions/v1beta1", "*"): ("1.16", "apps/v1"),
           ("apps/v1beta1", "*"): ("1.16", "apps/v1"), ("apps/v1beta2", "*"): ("1.16", "apps/v1"), ("batch/v1beta1", "CronJob"): ("1.25", "batch/v1"), ("policy/v1beta1", "PodDisruptionBudget"): ("1.25", "policy/v1"),
           ("policy/v1beta1", "PodSecurityPolicy"): ("1.25", "Pod Security Admission"), ("autoscaling/v2beta1", "*"): ("1.25", "autoscaling/v2"), ("autoscaling/v2beta2", "*"): ("1.26", "autoscaling/v2"),
           ("rbac.authorization.k8s.io/v1beta1", "*"): ("1.22", "rbac.authorization.k8s.io/v1"), ("apiextensions.k8s.io/v1beta1", "*"): ("1.22", "apiextensions.k8s.io/v1"),
           ("admissionregistration.k8s.io/v1beta1", "MutatingWebhookConfiguration"): ("1.22", "admissionregistration.k8s.io/v1"), ("admissionregistration.k8s.io/v1beta1", "ValidatingWebhookConfiguration"): ("1.22", "admissionregistration.k8s.io/v1"),
           ("storage.k8s.io/v1beta1", "StorageClass"): ("1.22", "storage.k8s.io/v1"), ("discovery.k8s.io/v1beta1", "EndpointSlice"): ("1.25", "discovery.k8s.io/v1")}
UNIT = {"": 1, "n": 1e-9, "u": 1e-6, "m": 1e-3, "k": 1e3, "M": 1e6, "G": 1e9, "T": 1e12, "P": 1e15, "E": 1e18, "Ki": 2**10, "Mi": 2**20, "Gi": 2**30, "Ti": 2**40, "Pi": 2**50, "Ei": 2**60}


def quantity(v) -> float | None:
    if isinstance(v, bool) or v is None:
        return None
    m = re.fullmatch(r"([+-]?\d*\.?\d+(?:[eE][+-]?\d+)?)([A-Za-z]{0,2})", str(v).strip())
    return float(m[1]) * UNIT[m[2]] if m and m[2] in UNIT else None


def _pods(kind: str, spec) -> list:
    if kind == "Pod":
        return [spec] if isinstance(spec, _Map) else []
    if kind == "CronJob":
        spec = ((spec.get("jobTemplate") or {}).get("spec") or {}) if isinstance(spec.get("jobTemplate"), (dict, type(None))) else {}
    t = spec.get("template") if isinstance(spec, dict) and kind in WORKLOADS else None
    p = t.get("spec") if isinstance(t, dict) else None
    return [p] if isinstance(p, _Map) else []


# ------------------------------------------------------------------ what changes, and what may not change
def flat(x, path=()) -> dict:
    if isinstance(x, dict) and x:
        out = {}
        for k, v in x.items():
            out.update(flat(v, path + (str(k),)))
        return out
    if isinstance(x, list) and x:
        out, names = {}, [v.get("name") if isinstance(v, dict) else None for v in x]
        for i, v in enumerate(x):                           # lists of named things are compared by name, not by place
            out.update(flat(v, path + (f"[{names[i] if names[i] and names.count(names[i]) == 1 else i}]",)))
        return out
    return {path: x}


def line_of(root, path) -> int | None:
    x, line = root, None
    for p in path:
        if isinstance(x, _Map):
            k = next((k for k in x if str(k) == p), None)
            if k is None:
                break
            line, x = x.at.get(k, line), x[k]
        elif isinstance(x, _Seq) and p.startswith("["):
            i = next((i for i, v in enumerate(x) if isinstance(v, dict) and str(v.get("name")) == p[1:-1]), int(p[1:-1]) if p[1:-1].isdigit() else None)
            if i is None or i >= len(x):
                break
            line, x = x.at[i], x[i]
        else:
            break
    return line


def dotted(path) -> str:
    return ".".join(path).replace(".[", "[")


def frozen(kind: str, path: tuple) -> str:
    """Why Kubernetes refuses a change of this field, or ""."""
    p = path[1:] if path[:1] == ("spec",) else ()
    if path[:1] == ("roleRef",) and kind in ("RoleBinding", "ClusterRoleBinding"):
        return "roleRef"
    if kind == "StorageClass" and path[:1] and path[0] in ("provisioner", "parameters", "reclaimPolicy", "volumeBindingMode"):
        return path[0]
    if not p:
        return ""
    if kind == "Job" and p[0] in ("template", "selector", "completionMode", "manualSelector"):
        return "spec." + p[0]
    if kind in ("Deployment", "DaemonSet", "ReplicaSet") and p[0] == "selector":
        return "spec.selector"
    if kind == "StatefulSet" and p[0] not in ("replicas", "template", "updateStrategy", "ordinals", "persistentVolumeClaimRetentionPolicy", "minReadySeconds", "revisionHistoryLimit"):
        return "spec." + p[0]
    if kind == "PersistentVolumeClaim" and not (p[:2] == ("resources", "requests") or p[0] == "volumeAttributesClassName"):
        return "spec." + p[0]
    if kind == "Service" and p[0] in ("clusterIP", "clusterIPs"):
        return "spec." + p[0]
    return ""


POD_WORDS = re.compile(r"affinity|nodeSelector|tolerations|image|tag|resources|env|securityContext|annotations|labels|args|command|serviceAccount|priorityClass", re.I)
GONE = object()


def compare(new: Checker, old: Checker) -> list[dict]:
    """Changes from old to new. Adds a finding for every change that Kubernetes refuses."""
    a, b = {d.id: d for d in old.docs if d.id[2]}, {d.id: d for d in new.docs if d.id[2]}
    pairs = [(a.get(i), d) for i, d in b.items()] + [(d, None) for i, d in a.items() if i not in b]
    if not a and not b and old.docs and new.docs:            # values files
        pairs = list(zip(old.docs, new.docs))
    out = []
    for x, y in pairs:
        what = (y or x).title
        if x is None or y is None:
            out.append({"object": what, "path": "", "old": "" if x is None else "present", "new": "added" if x is None else "removed", "line": y.line if y else None})
            if y is None and x.id[0] in ("PersistentVolumeClaim", "Namespace", "CustomResourceDefinition"):
                new.add("warn", None, f"{what} is removed", "With pruning, Flux deletes it in the cluster, and its data with it")
            continue
        fa, fb = flat(x.data), flat(y.data)
        kind, told = x.id[0], {}
        for p in dict.fromkeys([*fa, *fb]):
            u, v = fa.get(p, GONE), fb.get(p, GONE)
            if u is v or u == v and type(u) is type(v):
                continue
            line = line_of(y.data, p)
            hide = any(HIDE.search(s) for s in p) or kind == "Secret" and p[:1] and p[0] in ("data", "stringData")
            show = lambda z: "" if z is GONE else "●●●" if hide else ("null" if z is None else str(z).lower() if isinstance(z, bool) else re.sub(r"\s+", " ", str(z))[:160])       # noqa: E731,B023
            out.append({"object": what, "path": dotted(p), "old": show(u), "new": show(v), "line": line})
            if f := frozen(kind, p):
                told.setdefault(f, []).append((p, line))
            if kind in ("ConfigMap", "Secret") and x.data.get("immutable") is True and p[:1] != ("metadata",):
                told.setdefault("data (the object is marked immutable)", []).append((p, line))
            if kind == "PersistentVolumeClaim" and p == ("spec", "resources", "requests", "storage") and (quantity(u) or 0) > (quantity(v) or 0) and v is not GONE:
                new.add("error", line, f"{what}: a volume cannot become smaller", f"{u} → {v}")
        for f, ps in told.items():
            again = {"Job": "Delete the Job before the update, or set spec.upgrade.force: true in its HelmRelease for this change", "StatefulSet": "Delete the StatefulSet with --cascade=orphan before the update; the pods go on",
                     "PersistentVolumeClaim": "Make a new claim and copy the data"}.get(kind, "Delete the object before the update, or give it a new name")
            new.add("error", ps[0][1], f"{what}: Kubernetes does not allow a change of {f}", "Changed: " + ", ".join(dotted(p) for p, _ in ps[:4]) + (f" and {len(ps) - 4} more" if len(ps) > 4 else "") + ". The update fails with “field is immutable”", again, "frozen")
        if not x.id[0] or x.id[0] == "HelmRelease":
            if hit := [c for c in out if c["object"] == what and POD_WORDS.search(c["path"])]:
                new.add("info", hit[0]["line"], "Values for pods change", f"{hit[0]['path']}" + (f" and {len(hit) - 1} more" if len(hit) > 1 else "") + ". If the chart has a plain Job, its update fails, because the pod template of a Job is immutable",
                        "Render both versions with helm template and compare the two results here", "values")
    return out


def check(text: str, name: str = "file.yaml", old: str | None = None, old_name: str = "") -> dict:
    c = Checker(name, text).run()
    changes = None
    if old is not None:
        o = Checker(old_name or name, old).run()
        if any(f["title"].startswith("The YAML is broken") for f in o.findings):
            c.add("warn", None, "The version before cannot be compared", "Its YAML is broken")
        elif c.docs:
            changes = compare(c, o)
    seen: dict = {}
    for d in c.docs:
        if d.id[2] and d.id[0]:
            if d.id in seen:
                c.add("error", d.line, f"{d.title} is there twice", f"First on line {seen[d.id]}", kind="same")
            seen.setdefault(d.id, d.line)
    for k, n in c.cap.items():
        if n > 30:
            c.findings.append({"level": "info", "line": None, "title": f"… and {n - 30} more of the same kind", "note": "", "fix": "", "quote": ""})
    c.findings.sort(key=lambda f: (LEVELS.index(f["level"]), f["title"].startswith("… and "), f["line"] or 0))
    count = {lv: sum(1 for f in c.findings if f["level"] == lv) for lv in LEVELS}
    return {"name": name, "findings": c.findings, "count": count, "verdict": "error" if count["error"] else "warn" if count["warn"] else "ok", "objects": [d.title for d in c.docs if d.id[0]][:500], "docs": len(c.docs),
            "changes": changes, "text": c.text}


def check_all(files: list[tuple[str, str]], old: list[tuple[str, str]] | None = None) -> list[dict]:
    """Several files together: an object that is in two files, and dependsOn in a circle. Old versions are matched by file name, or are the only one."""
    before = {Path(n).name: t for n, t in old or []}
    out, where, deps = [], {}, {}
    for n, t in files:
        o = before.get(Path(n).name, next(iter(before.values())) if len(before) == 1 and len(files) == 1 else None)
        try:
            r = check(t, n, o)
        except Exception as e:                             # noqa: BLE001 - one strange file does not stop the others
            r = {"name": n, "error": str(e) or type(e).__name__}
        out.append(r)
        if r.get("error"):
            continue
        for d in Checker(n, t).run().docs if r["verdict"] != "error" or r["docs"] else []:
            if d.id[0] and d.id[2]:
                if d.id in where and where[d.id] != n:
                    r["findings"].insert(0, {"level": "warn", "line": d.line, "title": f"{d.title} is also in {where[d.id]}", "note": "Only one of them can win", "fix": "", "quote": ""})
                    r["count"]["warn"] += 1
                    r["verdict"] = "error" if r["count"]["error"] else "warn"
                where.setdefault(d.id, n)
                sp = d.data.get("spec")
                if d.id[0] in ("HelmRelease", "Kustomization") and isinstance(sp, dict):
                    deps[d.id] = ([(d.id[0], str(x.get("namespace") or d.id[1]), str(x.get("name"))) for x in sp.get("dependsOn") or [] if isinstance(x, dict)], r, d.line)
    for k, (ds, r, line) in deps.items():
        seen, todo = set(), [x for x in ds if x != k]
        while todo:
            x = todo.pop()
            if x == k:
                r["findings"].insert(0, {"level": "error", "line": line, "title": f"{k[0]} {k[2]} waits for itself through others (dependsOn)", "note": "No one of them can start: " + ", ".join(sorted(y[2] for y in seen)), "fix": "Remove one dependsOn", "quote": ""})
                r["count"]["error"] += 1
                r["verdict"] = "error"
                break
            if x not in seen:
                seen.add(x)
                todo += deps[x][0] if x in deps else []
    return out


def to_md(results: list[dict]) -> str:
    out = ["# YAML check", ""]
    for r in results:
        out += [f"## {r['name']}", ""]
        if r.get("error"):
            out += [r["error"], ""]
            continue
        out += [{"error": "**Do not commit this yet.**", "warn": "**Look at the remarks first.**", "ok": "**No problem found.**"}[r["verdict"]], ""]
        out += [f"- {f['level']}{': line ' + str(f['line']) if f['line'] else ''}: **{f['title']}**" + (f". {f['note']}" if f["note"] else "") + (f". Do: {f['fix']}" if f["fix"] else "") for f in r["findings"]]
        if r["changes"]:
            out += ["", "| Object | Field | Before | After |", "|---|---|---|---|"] + ["| " + " | ".join(str(x).replace("|", "\\|") for x in (c["object"], c["path"], c["old"], c["new"])) + " |" for c in r["changes"][:300]]
        out.append("")
    return "\n".join(out + [LIMIT, ""])
