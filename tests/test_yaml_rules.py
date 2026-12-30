"""Every rule of the YAML check with an example that breaks it, and the good version that must stay quiet. All names are invented."""
import pytest

from dvsynq import yamlcheck as Y
from tests.test_yamlcheck import DEPLOY, JOB, one

SVC = "apiVersion: v1\nkind: Service\nmetadata: {name: web}\nspec:\n  ports:\n    - port: 80\n"
HR = "apiVersion: helm.toolkit.fluxcd.io/v2\nkind: HelmRelease\nmetadata: {name: web, namespace: shop}\nspec:\n  interval: 5m\n  chart: {spec: {chart: web, sourceRef: {kind: HelmRepository, name: r}}}\n"
CM = "apiVersion: v1\nkind: ConfigMap\nmetadata: {name: c}\ndata:\n  a: x\n"


def swap(text, a, b):
    assert text.count(a) >= 1, a
    return text.replace(a, b, 1)


D = DEPLOY
CASES = [                                                        # (yaml, words of the finding, level, line)
    ("web:\n  name: “x”\n", "typographic", "warn", 2),
    ("web:\n  a: 1 – 2\n", "typographic", "warn", 2),
    ("web:\n  b:2x\n", "No space after", "warn", 2),
    ("web:\n  debug: yes\n", "yes, no, on and off", "info", 2),
    ("only some words\n", "only text", "warn", 1),
    (swap(D, "kind: Deployment\n", ""), "“kind” is missing", "error", 1),
    (swap(D, "  name: web\n  namespace", "  namespace"), "no metadata.name", "error", 3),
    (swap(D, "  name: web\n", "  name: Web_1\n"), "name is not allowed", "error", 4),
    (swap(D, "labels: {app: web}\n    spec", "labels: {app: web, tier: true}\n    spec").replace("  namespace: shop", "  labels: {zone: 1}"), "takes only text", "error", 5),
    (swap(D, "  namespace: shop", "  labels: {zone: 'a b'}"), "label value is not allowed", "error", 5),
    (swap(D, "  namespace: shop", "  labels: [a, b]"), "must be a list of keys and values", "error", 5),
    (swap(D, "  replicas: 2", "  replicas: '2'"), "replicas must be a number", "error", 7),
    (swap(D, "  selector:\n    matchLabels: {app: web}\n", ""), "no selector", "error", 1),
    (swap(D, "matchLabels: {app: web}", "matchLabels: {app: shop}"), "does not fit the labels", "error", 8),
    (D.split("  template:")[0] + "  paused: true\n", "no pod template", "error", 1),
    (D.split("spec:")[0] + "spec:\n", "“spec” is empty", "error", 6),
    (D.split("spec:")[0], "has no spec", "error", 1),
    (D + "rollout: x\n", "does not belong at the top level", "error", 23),
    (swap(D, "        - name: web\n          image", "        - image"), "has no name", "error", 15),
    (swap(D, "          image: registry.example.net/web:1.4\n", "") + "        - {name: b, image: b}\n", "container web has no image", "error", 15),
    (D + "        - {name: web, image: b}\n", "Two containers have the name web", "error", 23),
    (swap(D, '              value: "8080"', "              value: 8080"), "environment variables must be text", "error", 19),
    (swap(D, "          resources", "            - name: PORT\n              value: x\n          resources"), "is there twice", "warn", 20),
    (swap(D, "          resources", "          volumeMounts:\n            - {name: data, mountPath: /d}\n          resources"), "not defined in volumes", "error", 21),
    (swap(D, "cpu: 100m, memory: 128Mi", "cpu: 1, memory: 128Mi"), "request for cpu is higher", "error", 21),
    (swap(D, "memory: 128Mi", "memory: 128MB"), "no amount of memory", "error", 21),
    (swap(D, "memory: 128Mi", "memory: 128m"), "less than one byte", "warn", 21),
    (D.split("      containers:")[0] + "      containers:\n        name: web\n        image: x\n      restartPolicy: Always\n", "containers must be a list", "error", 14),
    (D.split("      containers:")[0] + "      restartPolicy: Always\n      serviceAccountName: x\n", "no containers", "error", 14),
    (swap(SVC, "port: 80", "port: '80'"), "port must be a number", "error", 6),
    (swap(HR, "  interval: 5m\n", ""), "no spec.interval", "error", 1),
    (HR.split("  chart:")[0] + "  releaseName: web\n  timeout: 5m\n  values: {a: 1}\n", "no spec.chart", "error", 1),
    (HR + "  dependsOn: [{name: web}]\n", "waits for itself", "error", 7),
    (HR + "  values: |\n    a: 1\n", "spec.values is text", "error", 7),
    ("apiVersion: kustomize.toolkit.fluxcd.io/v1\nkind: Kustomization\nmetadata: {name: a}\nspec: {interval: 1m, prune: true}\n", "no spec.sourceRef", "error", 1),
    (CM + "  b: 5\n", "data takes only text", "error", 6),
    (CM + "  b: {c: d}\n", "a group of keys", "error", 6),
    (CM + "  b:\n", "has no value", "warn", 6),
    ("apiVersion: v1\nkind: Secret\nmetadata: {name: s}\nstringData: {password: hunter2}\n", "Secret in plain text", "warn", 4),
    ("apiVersion: extensions/v1beta1\nkind: Ingress\nmetadata: {name: i}\nspec: {rules: []}\n", "no longer exists", "warn", 1),
    (D + "---\n" + D, "is there twice", "error", 24),
    ("apiVersion: v1\nkind: List\nitems:\n  - apiVersion: v1\n    kind: Service\n    metadata: {name: Bad_Name}\n    spec: {ports: [{port: 80}]}\n", "name is not allowed", "error", 6),
    ("apiVersion: v1\nkind: ConfigMap\nmetadata: {name: c}\ndata:\n  app.yaml: |\n    a: 1\n     b: 2\n", "The YAML inside", "error", None),
]


@pytest.mark.parametrize("text, part, level, line", CASES, ids=[c[1].replace(" ", "-")[:40] + f"-{i}" for i, c in enumerate(CASES)])
def test_rule(text, part, level, line):
    one(text, part, line, level)


@pytest.mark.parametrize("good", [
    D, JOB, SVC, HR, CM, "a: 1 # “quoted” – in a comment\n", "url: http://example.net:80/x\ntime: 10:30\nversion: 1.2:3\n", "apiVersion: v2\nname: web\nversion: 1.0.0\n",
    "apiVersion: v1\nkind: Secret\nmetadata: {name: s}\nstringData: {password: 'ENC[AES256_GCM,data:x]'}\nsops: {version: 3.9.0}\n",
    swap(D, "  replicas: 2", "  replicas: ${REPLICAS}"), "apiVersion: apps/v1\nkind: Deployment\nmetadata: {name: web}\nspec: {template: {spec: {containers: [{name: web, env: []}]}}}\n",
    "apiVersion: rbac.authorization.k8s.io/v1\nkind: Role\nmetadata: {name: 'shop:reader'}\nrules: []\n",
])
def test_good_versions_are_quiet(good):
    r = Y.check(good)
    assert not [f for f in r["findings"] if f["level"] != "info"], r["findings"]


def test_changes_and_several_files():
    pvc = "apiVersion: v1\nkind: PersistentVolumeClaim\nmetadata: {name: data}\nspec: {accessModes: [ReadWriteOnce], resources: {requests: {storage: 1Gi}}}\n"
    one(D, "PersistentVolumeClaim data is removed", None, "warn", old=D + "---\n" + pvc)
    one(D, "cannot be compared", None, "warn", old="a: [\n")
    imm = "apiVersion: v1\nkind: ConfigMap\nmetadata: {name: c}\nimmutable: true\ndata: {a: x}\n"
    assert any("immutable" in str(f) for f in Y.check(swap(imm, "a: x", "a: y"), old=imm)["findings"])
    r = Y.check_all([("a.yaml", D), ("b.yaml", D), ("c.yaml", "a: 1\n")])
    assert [bool([f for f in x["findings"] if "is also in a.yaml" in f["title"]]) for x in r] == [False, True, False]
    ring = [(f"{a}.yaml", HR.replace("name: web, n", f"name: {a}, n") + f"  dependsOn: [{{name: {b}}}]\n") for a, b in (("a", "b"), ("b", "c"), ("c", "a"))]
    assert all(any("waits for itself through others" in f["title"] for f in x["findings"]) for x in Y.check_all(ring))
    r = Y.check_all([("huge.yaml", "a: 1\n" * 2_000_000), ("ok.yaml", "a: 1\n")])
    assert "larger than 8 MB" in r[0]["error"] and r[1]["verdict"] == "ok"
    many = Y.check("web:\n" + "".join(f"  k{i}: yes\n" for i in range(60)))["findings"]
    assert len(many) <= 31 and "more of the same kind" in many[-1]["title"]
