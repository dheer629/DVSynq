"""A namespace with trouble, for checks_sweep: Flux objects that wait for each other, certificates, a pod that is half ready.

    python tests/e2e/kube_fixture.py setup      puts it into the cluster of kubectl (kind on GitHub) and makes a user that may read only this namespace
Without a cluster the same objects are printed by a stand-in for kubectl (write_stand_in)."""
from __future__ import annotations

import base64
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
NS = "shop"
OLD = "2026-01-05T05:07:00Z"
IMMUTABLE = ('Helm upgrade failed for release shop/alerts with chart alerts@1.1.0: cannot patch "alerts-setup" with kind Job: Job.batch "alerts-setup" is invalid: spec.template: '
             'Invalid value: "nodeAffinity": field is immutable')


def cond(kind, status, reason, msg, since=OLD):
    return {"type": kind, "status": status, "reason": reason, "message": msg, "lastTransitionTime": since}


def flux():
    ok = [cond("Ready", "True", "Succeeded", "Applied revision: main@sha1:9806feb")]
    dep = lambda n: [cond("Ready", "False", "DependencyNotReady", f"dependency '{NS}/{n}' is not ready")]                      # noqa: E731
    ks = lambda n, c, **s: ("Kustomization", "kustomize.toolkit.fluxcd.io/v1", n, {"interval": "10m", "prune": True, "path": "./" + n, "sourceRef": {"kind": "GitRepository", "name": "repo"}, **s}, c)      # noqa: E731
    hr = lambda n, c, **s: ("HelmRelease", "helm.toolkit.fluxcd.io/v2", n, {"interval": "5m", "chart": {"spec": {"chart": n, "sourceRef": {"kind": "HelmRepository", "name": "charts"}}}, **s}, c)             # noqa: E731
    return [("GitRepository", "source.toolkit.fluxcd.io/v1", "repo", {"interval": "1m", "url": "https://git.example.net/shop.git"}, ok),
            ("HelmRepository", "source.toolkit.fluxcd.io/v1", "charts", {"interval": "1h", "url": "https://charts.example.net"}, ok),
            ks("base", ok), ks("common", [cond("Ready", "False", "HealthCheckFailed", f"health check failed after 3s: failed early due to stalled resources: [HelmRelease/{NS}/alerts status: 'Failed']")]),
            ks("apps", dep("common"), dependsOn=[{"name": "common"}]),
            hr("alerts", [cond("Ready", "False", "UpgradeFailed", IMMUTABLE), cond("Stalled", "True", "RetriesExceeded", "Failed to upgrade after 1 attempt(s)")]),
            hr("supervisor", dep("alerts"), dependsOn=[{"name": "alerts"}]), hr("web", ok), hr("reports", ok, suspend=True)]


def tls():
    from test_gitops_certs import LEAF, SUB, make, pem
    from cryptography.hazmat.primitives import serialization as ser
    key = lambda k: k.private_bytes(ser.Encoding.PEM, ser.PrivateFormat.PKCS8, ser.NoEncryption())                            # noqa: E731
    old = make("old.example.net", ["old.example.net"], -3, SUB)
    return {"web-tls": (pem(LEAF[0], SUB[0]), key(LEAF[1])), "old-tls": (pem(old[0]), key(old[1]))}


INGRESS = [("old.example.net", "old-tls"), ("shop.example.net", "web-tls"), ("berlin.example.net", "web-tls")]
CRDS = [("kustomize.toolkit.fluxcd.io", "v1", "kustomizations", "Kustomization"), ("helm.toolkit.fluxcd.io", "v2", "helmreleases", "HelmRelease"), ("source.toolkit.fluxcd.io", "v1", "gitrepositories", "GitRepository"),
        ("source.toolkit.fluxcd.io", "v1", "helmrepositories", "HelmRepository"), ("source.toolkit.fluxcd.io", "v1", "helmcharts", "HelmChart"), ("source.toolkit.fluxcd.io", "v1", "ocirepositories", "OCIRepository"),
        ("projectcontour.io", "v1", "httpproxies", "HTTPProxy")]


def setup() -> None:
    def k(*a, data=None, check=True):
        r = subprocess.run(["kubectl", *a], input=json.dumps(data) if data is not None else None, capture_output=True, text=True)
        if check and r.returncode:
            raise SystemExit(f"kubectl {' '.join(a)}: {r.stderr}")
        return r.stdout
    any_ = {"type": "object", "x-kubernetes-preserve-unknown-fields": True}
    for g, v, plural, kind in CRDS:
        k("apply", "-f", "-", data={"apiVersion": "apiextensions.k8s.io/v1", "kind": "CustomResourceDefinition", "metadata": {"name": f"{plural}.{g}"}, "spec": {
            "group": g, "scope": "Namespaced", "names": {"plural": plural, "singular": kind.lower(), "kind": kind},
            "versions": [{"name": v, "served": True, "storage": True, "subresources": {"status": {}}, "schema": {"openAPIV3Schema": {"type": "object", "properties": {"spec": any_, "status": any_}}}}]}})
    for g, _, plural, _ in CRDS:
        k("wait", "--for=condition=Established", f"crd/{plural}.{g}", "--timeout=60s")
    k("create", "namespace", NS, check=False)
    for kind, api, name, spec, conds in flux():
        res = {"Kustomization": "kustomizations", "HelmRelease": "helmreleases", "GitRepository": "gitrepositories", "HelmRepository": "helmrepositories"}[kind] + "." + api.split("/")[0]
        k("apply", "-f", "-", data={"apiVersion": api, "kind": kind, "metadata": {"name": name, "namespace": NS}, "spec": spec})
        k("-n", NS, "patch", res, name, "--type=merge", "--subresource=status", "-p", json.dumps({"status": {"observedGeneration": 1, "conditions": conds}}))
    for name, (crt, key) in tls().items():
        b = lambda x: base64.b64encode(x).decode()                                                                             # noqa: E731
        k("apply", "-f", "-", data={"apiVersion": "v1", "kind": "Secret", "type": "kubernetes.io/tls", "metadata": {"name": name, "namespace": NS}, "data": {"tls.crt": b(crt), "tls.key": b(key)}})
    k("-n", NS, "create", "secret", "generic", "app-password", "--from-literal=password=Zx-Secr3t", check=False)
    k("apply", "-f", "-", data={"apiVersion": "networking.k8s.io/v1", "kind": "Ingress", "metadata": {"name": "web", "namespace": NS}, "spec": {
        "tls": [{"hosts": [h], "secretName": s} for h, s in INGRESS], "defaultBackend": {"service": {"name": "web", "port": {"number": 80}}}}})
    k("apply", "-f", "-", data={"apiVersion": "projectcontour.io/v1", "kind": "HTTPProxy", "metadata": {"name": "pay", "namespace": NS}, "spec": {"virtualhost": {"fqdn": "pay.example.net", "tls": {"secretName": "gone-tls"}}}})
    k("apply", "-f", "-", data={"apiVersion": "v1", "kind": "Pod", "metadata": {"name": "half-0", "namespace": NS}, "spec": {"containers": [
        {"name": "app", "image": "busybox:1.36", "command": ["sleep", "9999"]}, {"name": "db", "image": "busybox:1.36", "command": ["sleep", "9999"], "readinessProbe": {"exec": {"command": ["false"]}, "periodSeconds": 2}}]}})
    # a user with rights in this namespace only
    k("-n", NS, "create", "serviceaccount", "reader", check=False)
    k("apply", "-f", "-", data={"apiVersion": "rbac.authorization.k8s.io/v1", "kind": "Role", "metadata": {"name": "reader", "namespace": NS}, "rules": [{"apiGroups": ["*"], "resources": ["*"], "verbs": ["get", "list", "watch"]}]})
    k("-n", NS, "create", "rolebinding", "reader", "--role=reader", f"--serviceaccount={NS}:reader", check=False)
    token = k("-n", NS, "create", "token", "reader", "--duration=8h").strip()
    conf = json.loads(k("config", "view", "--raw", "--minify", "-o", "json"))
    cl = conf["clusters"][0]["cluster"]
    conf["users"].append({"name": "reader", "user": {"token": token}})
    conf["clusters"].append({"name": "gone", "cluster": {"server": "https://127.0.0.1:1"}})
    first = conf["contexts"][0]["context"]
    conf["contexts"] = [{"name": "london-k8s", "context": {**first, "namespace": NS}}, {"name": "london-reader", "context": {"cluster": first["cluster"], "user": "reader", "namespace": NS}},
                        {"name": "gone-k8s", "context": {"cluster": "gone", "user": "reader"}}]
    conf["current-context"] = "gone-k8s"                       # the default is another cluster: a forgotten --context is noticed
    assert cl
    Path("/tmp/dvck").mkdir(exist_ok=True)
    Path("/tmp/dvck/config").write_text(json.dumps(conf))
    Path("/tmp/dvck/config").chmod(0o644)
    Path("/tmp/dvck/real").write_text("1")
    for _ in range(40):
        if "1/2" in k("-n", NS, "get", "pod", "half-0", "--no-headers"):
            break
        __import__("time").sleep(3)
    print("fixture ready")


def write_stand_in(folder: Path) -> None:
    q = lambda s: json.dumps(s, ensure_ascii=False)                                                                            # noqa: E731
    lines = {"kustomizations": [], "helmreleases": [], "sources": []}
    for kind, _, name, spec, conds in flux():
        to = lines[{"Kustomization": "kustomizations", "HelmRelease": "helmreleases"}.get(kind, "sources")]
        to.append(f'F {q(kind)} {q(NS)} {q(name)} {q("suspended" if spec.get("suspend") else "")} "1" "1"')
        to += [f'C {q(c["type"])} {q(c["status"])} {q(c["reason"])} {q(c["lastTransitionTime"])} {q(c["message"])}' for c in conds]
        to += [f'D "" {q(d["name"])}' for d in spec.get("dependsOn", [])]
        if ref := spec.get("sourceRef") or spec.get("chart", {}).get("spec", {}).get("sourceRef"):
            to.append(f'S {q(ref["kind"])} "" {q(ref["name"])}')
    out = {k: "\n".join(v) for k, v in lines.items()}
    out["secrets"] = "\n".join(f"{n} tls.crt {base64.b64encode(c).decode()}" for n, (c, _) in tls().items())
    out["ingresses"] = "\n".join(f"USE Ingress web {s} {h}" for h, s in INGRESS)
    out["httpproxies"] = "USE HTTPProxy pay gone-tls pay.example.net"
    out["pods"] = "half-0   1/2   Running   0   9d   10.244.0.9   worker-1   <none>   <none>"
    out["nodes"] = "NAME       STATUS   ROLES           AGE   VERSION\nworker-1   Ready    control-plane   90d   v1.33.3"
    (folder / "data.json").write_text(json.dumps(out))
    (folder / "kubectl").write_text(f'''#!/usr/bin/env python3
import json, sys
a = " ".join(sys.argv[1:]); d = json.load(open("{folder}/data.json"))
open("{folder}/calls", "a").write(a + "\\n")
if "--context london-" not in a: sys.exit("The connection to the server 127.0.0.1:1 was refused - did you specify the right host or port?")
if "--context london-reader" in a and " nodes" in a: sys.exit('Error from server (Forbidden): nodes is forbidden: User "system:serviceaccount:shop:reader" cannot list resource "nodes" in API group "" at the cluster scope')
if "-n nowhere" in a or "-n shop" not in a and " nodes" not in a: print("No resources found", file=sys.stderr); sys.exit()
if " top " in a: sys.exit("error: Metrics API not available")
for k in ("kustomizations", "helmreleases", "secrets", "ingresses", "httpproxies", "nodes", "pods"):
    if " get " + k in a: print(d[k]); break
else:
    if "source.toolkit" in a: print(d["sources"])
    else: print("No resources found in shop namespace.", file=sys.stderr)
''')
    (folder / "kubectl").chmod(0o755)
    (folder / "calls").write_text("")
    (folder / "calls").chmod(0o666)


if __name__ == "__main__":
    setup()
