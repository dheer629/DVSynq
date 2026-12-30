"""YAML check: broken files, mistakes that are valid YAML, and changes that Kubernetes refuses. All names are invented."""
import pytest

from dvsynq import yamlcheck as Y

DEPLOY = """apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
  namespace: shop
spec:
  replicas: 2
  selector:
    matchLabels: {app: web}
  template:
    metadata:
      labels: {app: web}
    spec:
      containers:
        - name: web
          image: registry.example.net/web:1.4
          env:
            - name: PORT
              value: "8080"
          resources:
            requests: {cpu: 100m, memory: 128Mi}
            limits: {cpu: 500m, memory: 256Mi}
"""
JOB = """apiVersion: batch/v1
kind: Job
metadata: {name: notify-setup, namespace: shop}
spec:
  template:
    spec:
      restartPolicy: Never
      containers: [{name: setup, image: "registry.example.net/setup:1"}]
"""


def titles(text, **k):
    return {f["title"]: f for f in Y.check(text, **k)["findings"]}


def one(text, part, line=None, level="error", **k):
    r = Y.check(text, **k)
    hit = [f for f in r["findings"] if part in f["title"] + " " + f["note"]]
    assert hit, r["findings"]
    assert hit[0]["level"] == level and (line is None or hit[0]["line"] == line), hit
    return hit[0]


def test_good_files_are_quiet():
    r = Y.check(DEPLOY + "---\n" + JOB)
    assert r["verdict"] == "ok" and not r["findings"] and r["objects"] == ["Deployment shop/web", "Job shop/notify-setup"], r["findings"]


# ------------------------------------------------------------------ syntax, in plain words
def test_empty_value_with_children():
    f = one("web:\n  nodeSelector: {}\n    disk: ssd\n  replicas: 2\n", "empty value {}", 3)
    assert "Remove {} on line 2" in f["fix"]


def test_broken_yaml_inside_a_configmap():
    text = "apiVersion: v1\nkind: ConfigMap\nmetadata: {name: web-values, namespace: shop}\ndata:\n  values.yaml: |\n    web:\n      nodeSelector: {}\n        disk: ssd\n"
    f = one(text, "inside data.values.yaml is broken", 8)
    assert "Line 7 already has the empty value {}" in f["note"] and "Helm fails later" in f["note"] and "line 7" in f["fix"]


@pytest.mark.parametrize("text,part,line", [
    ("a:\n\tb: 1\n", "tab at the start", 2),
    ("a: b: c\n", "second “: ”", 1),
    ('a: "open\nb: 1\n', "never closed", 1),
    ("a:\n  - x\n b: 1\n", "indentation", 3),
    ("a: @x\n", "cannot start with @", 1),
    ("a: [1, 2\nb: 3\n", "bracket", 1),
    ("a: *x\n", "anchor", 1),
    ("<<<<<<< HEAD\na: 1\n=======\na: 2\n>>>>>>> x\n", "merge conflict", 1),
    ("a: 1\x00\n", "not allowed", 1),
])
def test_syntax(text, part, line):
    one(text, part, line)


def test_odd_input():
    assert Y.check("")["verdict"] == "warn"
    assert Y.check("\ufeffa: 1\r\nb: 2\r\n")["verdict"] == "ok"
    assert Y.check("{{ if .Values.on }}\na: 1\n{{ end }}\n")["findings"][0]["title"].startswith("This is a Helm template")
    assert Y.check("name: ${{ secrets.X }}\n")["verdict"] == "ok"
    assert Y.check("a: &x {b: 1}\nc:\n  <<: *x\n  d: 2\n")["verdict"] == "ok"
    assert Y.check("a: !vault |\n  xyz\nb: !Ref c\n")["verdict"] == "ok"
    deep = "".join("  " * i + "a:\n" for i in range(80)) + "  " * 80 + "b: 1\n"
    assert Y.check(deep)["verdict"] == "ok"


# ------------------------------------------------------------------ valid YAML that is wrong
def test_same_key_twice():
    f = one("web:\n  image: a\n  replicas: 1\n  image: b\n", "“image” is there twice", 4)
    assert "First on line 2" in f["note"]


@pytest.mark.parametrize("old,new,part,level", [
    ('value: "8080"', "value: 8080", "must be text", "error"),
    ('value: "8080"', "value: true", "must be text", "error"),
    ("labels: {app: web}\n    spec", "labels: {app: shop}\n    spec", "does not fit the labels", "error"),
    ("memory: 128Mi", "memory: 512Mi", "higher than the limit", "error"),
    ("memory: 256Mi", "memory: 256m", "less than one byte", "warn"),
    ("cpu: 500m", "cpu: 500mm", "no amount of cpu", "error"),
    ("  name: web\n", "  name: Web_1\n", "not allowed in Kubernetes", "error"),
    ("  replicas: 2", '  replicas: "2"', "replicas must be a number", "error"),
    ("kind: Deployment\n", "", "“kind” is missing", "error"),
    ("  replicas: 2\n", "", "", ""),
    ("apps/v1", "apps/v1beta1", "no longer exists since Kubernetes 1.16", "warn"),
])
def test_kubernetes_mistakes(old, new, part, level):
    assert old in DEPLOY
    if part:
        one(DEPLOY.replace(old, new), part, level=level)
    else:
        assert Y.check(DEPLOY.replace(old, new))["verdict"] == "ok"


def test_indentation_that_is_valid():
    one("apiVersion: apps/v1\nkind: Deployment\nmetadata: {name: web}\nreplicas: 2\nspec:\n  selector: {matchLabels: {a: b}}\n  template: {metadata: {labels: {a: b}}, spec: {containers: [{name: x, image: y}]}}\n", "“replicas” does not belong", 4)


def test_flux_objects():
    hr = "apiVersion: helm.toolkit.fluxcd.io/v2\nkind: HelmRelease\nmetadata: {name: web, namespace: shop}\nspec:\n  interval: 5m\n  dependsOn: [{name: web}]\n  chart: {spec: {chart: web, sourceRef: {kind: HelmRepository, name: charts}}}\n  values: |\n    a: 1\n"
    t = titles(hr)
    assert "It waits for itself (dependsOn)" in t and "spec.values is text" in t
    assert Y.check("apiVersion: helm.toolkit.fluxcd.io/v2\nkind: HelmRelease\nmetadata: {name: web}\nspec:\n  values: {a: 1}\n")["verdict"] == "ok"      # a patch
    assert Y.check("apiVersion: v1\nkind: ConfigMap\nmetadata: {name: 'web-${SITE}'}\ndata: {a: '${B}'}\n")["verdict"] == "ok"


def test_secrets_are_not_shown():
    text = "apiVersion: v1\nkind: Secret\nmetadata: {name: db}\nstringData:\n  password: Zx-Secr3t\n  password: Zx-0ther\n"
    r = Y.check(text, old=text.replace("Zx-Secr3t", "Zx-Before").replace("  password: Zx-0ther\n", ""))
    shown = repr({k: v for k, v in r.items() if k != "text"}) + Y.to_md([r])
    assert "Zx-" not in shown and "plain text" in shown and "●●●" in shown


def test_several_files():
    k = "apiVersion: kustomize.toolkit.fluxcd.io/v1\nkind: Kustomization\nmetadata: {name: %s, namespace: shop}\nspec: {interval: 5m, prune: true, sourceRef: {kind: GitRepository, name: x}, dependsOn: [{name: %s}]}\n"
    r = Y.check_all([("a.yaml", k % ("a", "b")), ("b.yaml", k % ("b", "c")), ("c.yaml", k % ("c", "a")), ("d.yaml", DEPLOY), ("e.yaml", DEPLOY), ("bad.yaml", "a: b: c")])
    assert sum("waits for itself through others" in f["title"] for x in r for f in x["findings"]) == 3
    assert "is also in d.yaml" in r[4]["findings"][0]["title"] and r[5]["verdict"] == "error" and r[3]["verdict"] == "ok"


# ------------------------------------------------------------------ the version before
def test_job_template_is_frozen():
    new = JOB.replace("      restartPolicy: Never\n", "      restartPolicy: Never\n      nodeSelector: {pool: shop}\n")
    r = Y.check(new, old=JOB)
    f = [x for x in r["findings"] if "does not allow a change of spec.template" in x["title"]]
    assert f and f[0]["line"] == 8 and "upgrade.force" in f[0]["fix"] and r["changes"][0]["path"] == "spec.template.spec.nodeSelector.pool", r


@pytest.mark.parametrize("text,old,new,part", [
    (DEPLOY, "matchLabels: {app: web}", "matchLabels: {app: web, tier: a}", "spec.selector"),
    ("apiVersion: apps/v1\nkind: StatefulSet\nmetadata: {name: db}\nspec:\n  serviceName: db\n  selector: {matchLabels: {a: b}}\n  template: {metadata: {labels: {a: b}}, spec: {containers: [{name: x, image: y}]}}\n", "serviceName: db", "serviceName: db2", "spec.serviceName"),
    ("apiVersion: v1\nkind: PersistentVolumeClaim\nmetadata: {name: data}\nspec:\n  storageClassName: fast\n  accessModes: [ReadWriteOnce]\n  resources: {requests: {storage: 10Gi}}\n", "10Gi", "5Gi", "cannot become smaller"),
    ("apiVersion: v1\nkind: PersistentVolumeClaim\nmetadata: {name: data}\nspec:\n  storageClassName: fast\n  accessModes: [ReadWriteOnce]\n  resources: {requests: {storage: 10Gi}}\n", "fast", "slow", "spec.storageClassName"),
    ("apiVersion: rbac.authorization.k8s.io/v1\nkind: RoleBinding\nmetadata: {name: r}\nroleRef: {kind: Role, name: a, apiGroup: rbac.authorization.k8s.io}\n", "name: a,", "name: b,", "roleRef"),
])
def test_other_frozen_fields(text, old, new, part):
    one(text.replace(old, new), part, old=text)


def test_allowed_changes_are_quiet():
    r = Y.check(DEPLOY.replace("web:1.4", "web:1.5").replace("replicas: 2", "replicas: 3"), old=DEPLOY)
    assert r["verdict"] == "ok" and [(c["path"], c["old"], c["new"]) for c in r["changes"]] == [
        ("spec.replicas", "2", "3"), ("spec.template.spec.containers[web].image", "registry.example.net/web:1.4", "registry.example.net/web:1.5")]


def test_values_file_warns_about_jobs():
    r = Y.check("web:\n  affinity: {nodeAffinity: {x: 1}}\n", old="web:\n  affinity: {}\n")
    assert any("plain Job" in f["note"] for f in r["findings"]) and r["changes"]


def test_order_of_named_lists_does_not_matter():
    a = "env:\n  - {name: A, value: '1'}\n  - {name: B, value: '2'}\n"
    assert Y.check("env:\n  - {name: B, value: '2'}\n  - {name: A, value: '1'}\n", old=a)["changes"] == []


def test_large_file_is_fast():
    import time
    t = time.perf_counter()
    r = Y.check("---\n".join(DEPLOY.replace("name: web\n  namespace", f"name: web-{i}\n  namespace") for i in range(400)))
    assert r["docs"] == 400 and time.perf_counter() - t < 20


def test_backslash_quote_is_accepted_like_kubectl_does():
    from dvsynq import yamlcheck
    t = "apiVersion: v1\nkind: Pod\nmetadata: {name: x}\nspec:\n  containers:\n  - name: a\n    image: nginx:1\n    command: [sh, -c, \"echo \\'a\\'\"]\n"
    r = yamlcheck.check_all([("a.yaml", t)], [])[0]
    assert r["count"]["error"] == 0 and any(f["level"] == "warn" and f["line"] == 8 and "standard YAML" in f["note"] for f in r["findings"]), r["findings"]
