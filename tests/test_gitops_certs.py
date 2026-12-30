"""Find the blocker, the health sweep that hides nothing, and certificates. All names are invented."""
import datetime as dt
import socket
import ssl
import subprocess
import sys
import threading

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

from dvsynq import certs, gitops, kube

shell = pytest.mark.skipif(sys.platform == "win32", reason="this part runs on the Linux host, not on Windows")
NOW = dt.datetime(2026, 12, 2, 5, 0, tzinfo=dt.timezone.utc)


def F(kind, name, status="True", reason="ok", msg="", deps=(), src=None, suspended=False, ns="shop", since="2026-10-28T05:07:00Z", stalled=False):
    q = lambda s: '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'                               # noqa: E731
    out = [f'F {q(kind)} {q(ns)} {q(name)} {q("suspended" if suspended else "")} "3" "3"']
    if status:
        out.append(f'C "Ready" {q(status)} {q(reason)} {q(since)} {q(msg)}')
    if stalled:
        out.append(f'C "Stalled" "True" "RetriesExceeded" {q(since)} {q(msg)}')
    out += [f'D {q("")} {q(d)}' for d in deps]
    if src:
        out.append(f"S {q(src[0])} \"\" {q(src[1])}")
    return "\n".join(out)


def run(ks=(), hr=(), src=(), **k):
    return gitops.analyse({"kustomizations": "\n".join(ks), "helmreleases": "\n".join(hr), "sources": "\n".join(src), "helm": k.pop("helm", "")}, "kubectl --context london-k8s", now=NOW, **k)


IMMUTABLE = 'Helm upgrade failed for release shop/alerts with chart alerts@1.1.0: cannot patch "alerts-setup" with kind Job: Job.batch "alerts-setup" is invalid: spec.template: Invalid value: core.PodTemplateSpec{...}: field is immutable'


def test_one_job_holds_up_the_rest():
    r = run(ks=[F("Kustomization", "common", "False", "HealthCheckFailed", "health check failed after 3s: failed early due to stalled resources: [HelmRelease/shop/alerts status: 'Failed']"),
                F("Kustomization", "apps", "False", "DependencyNotReady", "dependency 'shop/common' is not ready", deps=["common"]), F("Kustomization", "base")],
            hr=[F("HelmRelease", "alerts", "False", "UpgradeFailed", IMMUTABLE, stalled=True), F("HelmRelease", "supervisor", "False", "DependencyNotReady", "dependency 'shop/alerts' is not ready", deps=["alerts"]), F("HelmRelease", "web")])
    b, = r["blockers"]
    assert (b["name"], b["age"], b["state"]) == ("alerts", "5 weeks", "failed")
    assert {h["name"] for h in b["holds"]} == {"common", "apps", "supervisor"} and r["waiting"] == 3 and r["ready"] == 2
    assert "Job alerts-setup" in b["cause"] and "given up" in b["cause"]
    assert "kubectl --context london-k8s -n shop delete job alerts-setup" in b["steps"] and "flux --context london-k8s -n shop reconcile helmrelease alerts --force" in b["steps"]


@pytest.mark.parametrize("msg,cause,step", [
    ("unable to build values: error converting YAML to JSON: yaml: line 3379: did not find expected key", "line 3379", ""),
    ("Helm upgrade failed: another operation (install/upgrade/rollback) is in progress", "left a lock", "helm --kube-context london-k8s -n shop history web"),
    ("Helm install failed: context deadline exceeded", "did not become ready", "app.kubernetes.io/instance=web"),
    ('could not find Secret shop/web-values: secrets "web-values" not found', "does not exist", "get secrets,configmaps"),
    ('no matches for kind "HTTPProxy" in version "projectcontour.io/v1"', "HTTPProxy", "api-resources"),
    ("something nobody has seen", "Flux says why", "describe helmrelease web"),
])
def test_reasons_in_plain_words(msg, cause, step):
    b, = run(hr=[F("HelmRelease", "web", "False", "UpgradeFailed", msg)])["blockers"]
    assert cause in b["cause"] and (not step or any(step in s for s in b["steps"])), b


def test_source_suspended_missing_and_circle():
    r = run(src=[F("GitRepository", "repo", "False", "GitOperationFailed", "failed to checkout: authentication required")], ks=[F("Kustomization", "apps", "False", "ArtifactFailed", "x", src=("GitRepository", "repo"))])
    assert [b["name"] for b in r["blockers"]] == ["repo"] and "sign-in" in r["blockers"][0]["cause"]
    r = run(ks=[F("Kustomization", "a", "False", "x", "health check timed out", suspended=True), F("Kustomization", "b", "False", "DependencyNotReady", "", deps=["a"]), F("Kustomization", "calm", suspended=True)])
    assert r["blockers"][0]["state"] == "suspended" and "resume kustomization a" in r["blockers"][0]["steps"][0] and [x["name"] for x in r["suspended"]] == ["calm"]
    r = run(hr=[F("HelmRelease", "web", "False", "DependencyNotReady", "", deps=["gone"])])
    assert "gone does not exist" in r["blockers"][0]["notes"][0]
    r = run(hr=[F("HelmRelease", n, "False", "DependencyNotReady", "", deps=[d]) for n, d in (("a", "b"), ("b", "c"), ("c", "a"), ("d", "a"))])
    assert len(r["blockers"]) == 1 and "circle" in r["blockers"][0]["notes"][0] and r["waiting"] == 3, r
    r = run(hr=[F("HelmRelease", "new", "")])
    assert "controller may not run" in r["blockers"][0]["cause"]


def test_odd_text_and_size():
    r = run(hr=[F("HelmRelease", "web", "False", "x", 'line one\n"quoted" C "Ready" \\ ünï')])
    assert r["blockers"][0]["message"] == 'line one\n"quoted" C "Ready" \\ ünï'
    assert run()["blockers"] == [] and gitops.parse('F "broken\nC\nD "x') == []
    chain = [F("HelmRelease", "r0", "False", "x", "boom")] + [F("HelmRelease", f"r{i}", "False", "DependencyNotReady", "", deps=[f"r{i - 1}"]) for i in range(1, 600)]
    r = run(hr=chain)
    assert len(r["blockers"]) == 1 and len(r["blockers"][0]["holds"]) == 599
    ring = run(hr=[F("HelmRelease", f"r{i}", "False", "DependencyNotReady", "", deps=[f"r{(i + 1) % 60}"]) for i in range(60)] + [F("HelmRelease", f"x{i}", "False", "D", "", deps=["r0"]) for i in range(20)])
    assert len(ring["blockers"]) == 1 and len(ring["blockers"][0]["holds"]) == 79


def test_helm_without_flux():
    r = run(helm="NAME  NAMESPACE  REVISION  UPDATED  STATUS  CHART\nweb  shop  7  2026-12-01 10:00:00.1 +0000 UTC  pending-upgrade  web-1.2\n", failed={"kustomizations": "not installed in this cluster", "helmreleases": "not installed in this cluster"})
    warn = 'level=WARN msg="Kubernetes configuration file is group-readable. This is insecure. Location: /tmp/failed/config"\n'
    assert run(helm=warn + "NAME  NAMESPACE  REVISION  UPDATED  STATUS  CHART  APP VERSION\n")["helm"] == [] and kube.summarize({"helm_failed": warn + "NAME  NAMESPACE  REVISION\n"})["helm"] == 0
    assert not r["flux"] and r["helm"] == [{"name": "web", "ns": "shop", "revision": "7", "status": "pending-upgrade"}]


# ------------------------------------------------------------------ health sweep
def test_every_part_uses_the_same_cluster():
    for ns, want in (("shop", "-n shop"), ("", "-A")):
        for k, c in kube.health_commands(ns, "london-k8s").items():
            assert "london-k8s" in c and "2>/dev/null" not in c and (want in c or k == "nodes"), c


@shell
def test_pods_that_are_not_ready():
    rows = "web-0 2/4 Running 0 5d x\nweb-1 4/4 Running 0 5d x\njob-1 0/1 Completed 0 5d x\nbad-1 0/1 CrashLoopBackOff 14 (2m ago) 5d x\nnew-1 0/1 Pending 0 1m x\n"
    for ns in ("shop", ""):
        c = kube.health_commands(ns)["not_running_pods"].split(" | ", 1)[1]
        data = rows if ns else "\n".join("shop " + x for x in rows.splitlines()) + "\n"
        out = subprocess.run(["bash", "-c", c], input=data, capture_output=True, text=True).stdout
        assert [x.replace("shop ", "").split()[0] for x in out.splitlines()] == ["web-0", "bad-1", "new-1"], out
        c = kube.health_commands(ns)["high_restarts"].split(" | ", 1)[1]
        assert "bad-1" in subprocess.run(["bash", "-c", c], input=data, capture_output=True, text=True).stdout


@pytest.mark.parametrize("text,why", [
    ('Error from server (Forbidden): pods is forbidden: User "x" cannot list resource "pods"', "may not read"),
    ("Unable to connect to the server: dial tcp 192.0.2.1:6443: i/o timeout", "cannot be reached"),
    ('error: context "x" does not exist', "context does not exist"),
    ("bash: helm: command not found", "not installed on this host"),
    ('error: the server doesn\'t have a resource type "helmreleases"', "not installed in this cluster"),
    ("error: You must be logged in to the server (Unauthorized)", "not signed in"),
    ("web-0 0/1 Error 3 5d", ""), ("error-page-7d 1/1 Running 0 5d", ""), ("", ""), ("No resources found in shop namespace.", ""),
])
def test_what_was_not_read(text, why):
    got = gitops.not_read(text)
    assert (why in got) if why else got == ""


def test_denied_is_not_healthy():
    s = kube.summarize({"nodes": "Error from server (Forbidden): nodes is forbidden", "not_running_pods": "(none)", "high_restarts": "", "warning_events": "", "helm_failed": "bash: helm: command not found",
                        "flux_helmreleases": F("HelmRelease", "web", "False", "UpgradeFailed", "boom") + "\n" + F("HelmRelease", "db")})
    assert s["unread"] == {"nodes": "your account may not read this here", "helm_failed": "the program is not installed on this host"} and s["nodes"] == 0 and s["flux"] == 1 and s["helm"] == 0


# ------------------------------------------------------------------ certificates
def make(cn, names=(), days=90, signer=None, ca=False, start=-1):
    key = ec.generate_private_key(ec.SECP256R1())
    now = dt.datetime.now(dt.timezone.utc)
    n = lambda s: x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, s)])                                                      # noqa: E731
    issuer, ikey = signer or (n(cn), key)
    issuer = issuer if isinstance(issuer, x509.Name) else issuer.subject
    b = x509.CertificateBuilder().subject_name(n(cn)).issuer_name(issuer).public_key(key.public_key()).serial_number(x509.random_serial_number())
    b = b.not_valid_before(now + dt.timedelta(days=min(start, days - 1))).not_valid_after(now + dt.timedelta(days=days)).add_extension(x509.BasicConstraints(ca, None), True)
    if names:
        b = b.add_extension(x509.SubjectAlternativeName([x509.DNSName(x) for x in names]), False)
    return b.sign(ikey, hashes.SHA256()), key


def pem(*cs):
    return b"".join(c.public_bytes(serialization.Encoding.PEM) for c in cs)


ROOT = make("Shop Root", ca=True, days=3000)
SUB = make("Shop Issuing", ca=True, days=2000, signer=ROOT)
LEAF = make("shop.example.net", ["shop.example.net", "*.oslo.example.net"], signer=SUB)


def texts(r):
    return " | ".join(f["text"] for f in r["findings"])


def test_good_chain():
    r = certs.inspect(pem(LEAF[0], SUB[0]), "shop.example.net")
    assert r["level"] == "ok" and [c["subject"] for c in r["chain"]] == ["shop.example.net", "Shop Issuing"] and r["chain"][0]["key"] == "EC 256"


@pytest.mark.parametrize("cs,host,trust,part,level", [
    ((make("shop.example.net", ["shop.example.net"], -24, SUB)[0], SUB[0]), "shop.example.net", "certificate has expired", "expired 24 days ago", "error"),
    ((make("shop.example.net", ["shop.example.net"], 5.5, SUB)[0], SUB[0]), "shop.example.net", "", "valid for 5 days", "error"),
    ((make("shop.example.net", ["shop.example.net"], 20.5, SUB)[0], SUB[0]), "shop.example.net", "", "valid for 20 days", "warn"),
    ((LEAF[0], SUB[0]), "berlin.example.net", "", "not made for berlin.example.net", "error"),
    ((LEAF[0], SUB[0]), "a.b.oslo.example.net", "", "not made for", "error"),
    ((LEAF[0],), "shop.example.net", "unable to get local issuer certificate", "Shop Issuing is not known", "error"),
    ((LEAF[0], ROOT[0]), "shop.example.net", "", "chain is broken", "error"),
    ((make("web")[0],), "web", "self-signed certificate", "no list of names", "error"),
    ((make("web", ["web"])[0],), "web", "self-signed certificate", "self-signed", "warn"),
])
def test_certificate_findings(cs, host, trust, part, level):
    r = certs.inspect(pem(*cs), host, trust)
    assert part in texts(r) and r["level"] == level, (texts(r), r["level"])


def test_names():
    assert certs.covers(["*.example.net"], "a.example.net") and not certs.covers(["*.example.net"], "example.net") and not certs.covers(["*.example.net"], "a.b.example.net")
    assert certs.covers(["192.0.2.1"], "192.0.2.1") and certs.covers(["Shop.Example.net"], "shop.example.NET.")
    assert certs.address("https://shop.example.net:8443/login?x") == ("shop.example.net", 8443) and certs.address("[2001:db8::1]:444") == ("2001:db8::1", 444) and certs.address("2001:db8::1") == ("2001:db8::1", 443)
    for bad in ("", "a b", "x;rm -rf", "-oProxy", "a:0", "a:99999", "$(id)", "a:x"):
        with pytest.raises(ValueError):
            certs.address(bad)


def test_real_connection(tmp_path):
    (tmp_path / "c.pem").write_bytes(pem(LEAF[0], SUB[0]) + LEAF[1].private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(tmp_path / "c.pem")
    srv = socket.create_server(("127.0.0.1", 0))
    port = srv.getsockname()[1]

    def serve():
        for _ in range(3):
            try:
                s, _ = srv.accept()
                with ctx.wrap_socket(s, server_side=True) as t:
                    t.recv(1)
            except OSError:
                pass
    threading.Thread(target=serve, daemon=True).start()
    p, trust = certs.fetch("127.0.0.1", port, "shop.example.net", 5)
    r = certs.inspect(p, "shop.example.net", trust)
    assert len(r["chain"]) == 2 and trust and "Shop Root is not known" in texts(r), (trust, texts(r))
    if sys.platform != "win32":
        seen_from_a_host(port, p)
    srv.close()
    with pytest.raises(ValueError, match="Nothing listens|does not answer"):          # Windows waits instead of refusing
        certs.fetch("127.0.0.1", port, "", 2)


def seen_from_a_host(port, p):
    cmd = certs.host_command("127.0.0.1", port, "shop.example.net")
    out = subprocess.run(["bash", "-c", cmd], capture_output=True, text=True, timeout=20).stdout
    p2, trust2 = certs.from_host(out)
    assert p2.replace(b"\n", b"") == p.replace(b"\n", b"") and trust2 and "PRIVATE" not in out
    out = subprocess.run(["bash", "-c", certs.host_command("127.0.0.1", 9)], capture_output=True, text=True, timeout=20).stdout
    with pytest.raises(ValueError, match="nothing listens"):
        certs.from_host(out)


@shell
def test_secrets_of_a_namespace(tmp_path):
    """The shell part runs for real; kubectl is replaced by its output."""
    import base64
    b = lambda c: base64.b64encode(pem(c) if not isinstance(c, bytes) else c).decode()                                         # noqa: E731
    lines = [f"web-tls tls.crt {b(LEAF[0])}", f"old-tls tls.crt {b(make('old.example.net', ['old.example.net'], -3, SUB)[0])}", f"web-tls ca.crt {b(SUB[0])}", f"odd tls.crt {b(b'hello')}"]
    (tmp_path / "kubectl").write_text("#!/bin/bash\ncat <<'X'\n" + "\n".join(lines) + "\nX\n")
    (tmp_path / "kubectl").chmod(0o755)
    cmd = certs.kube_commands(str(tmp_path / "kubectl"), "shop")["secrets"]
    out = subprocess.run(["bash", "-c", cmd], capture_output=True, text=True, timeout=30).stdout
    uses = "USE Ingress web web-tls shop.example.net\nUSE Ingress web web-tls berlin.example.net\nUSE HTTPProxy pay gone-tls pay.example.net\n"
    r = certs.parse_secrets(out, uses)
    by = {(c["secret"], c["key"]): c for c in r["certs"]}
    assert by["old-tls", "tls.crt"]["level"] == "error" and "3 days ago" in by["old-tls", "tls.crt"]["life"]
    assert "uses it for berlin.example.net" in by["web-tls", "tls.crt"]["findings"][0]["text"] and len(by["web-tls", "tls.crt"]["findings"]) == 1
    assert by["web-tls", "tls.crt"]["age"] == "ok" and by["old-tls", "tls.crt"]["age"] == "error"
    assert by["web-tls", "ca.crt"]["level"] == "ok" and by["web-tls", "ca.crt"]["ca"] and "no certificate" in by["odd", "tls.crt"]["findings"][0]["text"]
    assert [m["secret"] for m in r["missing"]] == ["gone-tls"] and r["certs"][0]["level"] == "error"
    assert "tls.key" not in cmd
