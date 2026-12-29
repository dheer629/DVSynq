"""Kubernetes cluster management over any connected SSH/local tab.

Builds literal kubectl commands (real context / namespace / pod names, no shell variables) so every command
shown in the panel, the history and MOPs can be copied and run as-is. Read actions run on the tab's exec
channel; changing actions (rollout restart, delete pod, scale) are only typed into the terminal for the
user to review and press Enter - DVSynq never runs them silently."""
from __future__ import annotations

import re

from . import gitops

NAME_RX = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:@/+-]{0,252}$")

READ_ACTIONS = {
    "contexts": "Contexts",
    "health": "Health sweep",
    "nodes": "Nodes",
    "pods": "Pods",
    "notrunning": "Not running",
    "restarts": "Restarting pods",
    "events": "Warning events",
    "top": "Top pods",
    "deploy": "Deployments",
    "svc": "Services",
    "pvc": "PVCs",
    "logs": "Pod logs",
    "previous": "Previous logs (crash)",
    "describe": "Describe pod",
}
WRITE_ACTIONS = {
    "rollout_restart": "Rollout restart deployment",
    "delete_pod": "Delete pod",
    "scale": "Scale deployment",
}
NEEDS_POD = {"logs", "previous", "describe", "delete_pod"}
NEEDS_DEPLOY = {"rollout_restart", "scale"}


def _name(v: str, what: str) -> str:
    v = (v or "").strip()
    if v and not NAME_RX.match(v):
        raise ValueError(f"invalid {what}: {v!r}")
    return v


def base(context: str = "") -> str:
    c = _name(context, "context")
    return "kubectl" + (f" --context {c}" if c else "")


def command(action: str, namespace: str = "", context: str = "", pod: str = "", deploy: str = "",
            replicas: int | None = None, tail: int = 300) -> str:
    """One literal kubectl command for an action (health is a set: see health_commands)."""
    k = base(context)
    ns = _name(namespace, "namespace")
    pod = _name(pod, "pod")
    deploy = _name(deploy, "deployment")
    sel = f"-n {ns}" if ns else "-A"
    if action in NEEDS_POD and not pod:
        raise ValueError("this action needs a pod name")
    if action in NEEDS_DEPLOY and not deploy:
        raise ValueError("this action needs a deployment name")
    if (action in NEEDS_POD or action in NEEDS_DEPLOY) and not ns:
        raise ValueError("this action needs a namespace")
    tail = max(10, min(int(tail or 300), 5000))
    restart_col = "$4" if ns else "$5"
    return {
        "contexts": "kubectl config get-contexts",
        "nodes": f"{k} get nodes -o wide",
        "pods": f"{k} get pods {sel} -o wide",
        "notrunning": health_commands(ns, context)["not_running_pods"].replace(" | head -60", ""),
        "restarts": f"{k} get pods {sel} --no-headers | awk '{restart_col}+0>0' | sort -k{4 if ns else 5} -n -r | head -40",
        "events": f"{k} get events {sel} --field-selector type=Warning --sort-by=.lastTimestamp | tail -40",
        "top": f"{k} top pods {sel} --no-headers | sort -k{3 if ns else 4} -h -r | head -30",
        "deploy": f"{k} get deploy {sel} -o wide",
        "svc": f"{k} get svc {sel} -o wide",
        "pvc": f"{k} get pvc {sel}",
        "logs": f"{k} -n {ns} logs {pod} --all-containers --timestamps --tail={tail}",
        "previous": f"{k} -n {ns} logs {pod} --all-containers --timestamps --previous --tail={tail}",
        "describe": f"{k} -n {ns} describe pod {pod}",
        "rollout_restart": f"{k} -n {ns} rollout restart deployment {deploy}",
        "delete_pod": f"{k} -n {ns} delete pod {pod}",
        "scale": f"{k} -n {ns} scale deployment {deploy} --replicas={int(replicas if replicas is not None else 1)}",
    }[action]


def health_commands(namespace: str = "", context: str = "") -> dict[str, str]:
    """The health sweep, shared by the Kube panel, the AI agent (k8s_health) and `dvsynq kube`. No error is thrown away:
    what could not be read must not look like "nothing wrong"."""
    k = base(context)
    ns = _name(namespace, "namespace")
    sel = f"-n {ns}" if ns else "-A"
    ready, status, restarts = ("$2", "$3", "$4") if ns else ("$3", "$4", "$5")
    flux = gitops.commands(k, ns)
    return {
        "nodes": f"{k} get nodes -o wide",
        "not_running_pods": f"{k} get pods {sel} -o wide --no-headers | awk '{{split({ready}, r, \"/\")}} {status} != \"Completed\" && ({status} != \"Running\" || r[1] != r[2])' | head -60",
        "high_restarts": f"{k} get pods {sel} --no-headers | awk '{restarts}+0 > 3' | head -40",
        "warning_events": f"{k} get events {sel} --field-selector type=Warning --sort-by=.lastTimestamp | tail -40",
        "top_pods": f"{k} top pods {sel} --no-headers | sort -k{3 if ns else 4} -h -r | head -20",
        "pvc_not_bound": f"{k} get pvc {sel} --no-headers | grep -v ' Bound ' | head -20",
        "helm_failed": flux["helm"],
        "flux_kustomizations": flux["kustomizations"],
        "flux_helmreleases": flux["helmreleases"],
    }


LABELS = {"nodes": "Nodes", "not_running_pods": "Pods not running or not ready", "high_restarts": "Pods with more than 3 restarts", "warning_events": "Warning events", "top_pods": "Pods with the most memory",
          "pvc_not_bound": "Volumes not bound", "helm_failed": "Helm releases failed or stuck", "flux_kustomizations": "Flux Kustomizations not ready", "flux_helmreleases": "Flux HelmReleases not ready"}
OPTIONAL = {"top_pods", "helm_failed", "flux_kustomizations", "flux_helmreleases"}       # "not installed" is an answer for these


def tidy(key: str, text: str) -> str:
    """The output of one part as it is shown."""
    if key.startswith("flux_") and re.search(r'^F "', text or "", re.M):
        return gitops.table(text) or "(none)"
    if key == "helm_failed" and re.search(r"^NAME\s+NAMESPACE", text or "", re.M):
        return "\n".join(x for x in text.splitlines() if x.startswith("NAME") or x in gitops.helm_rows(text)) if gitops.helm_rows(text) else "(none)"
    return (text or "").strip() or "(none)"


def rows_of(key: str, text: str) -> list[str]:
    t = (text or "").strip()
    if t in ("", "(none)") or t.startswith("No resources"):
        return []
    skip = ("NAME", "NAMESPACE", "LAST SEEN", "No resources", "Error", "error", "E0", "E1", "Unable to", "WARNING", "bash:", "-bash:")
    return [x for x in t.splitlines() if x.strip() and not x.startswith(skip) and not re.match(r"^\w\d{4} \d\d:", x)]


def summarize(sections: dict[str, str], failed: dict[str, str] | None = None) -> dict:
    """Counts for the headline. failed: part -> why it could not be read. Only parts that were read count as fine."""
    unread = {}
    for k, v in sections.items():
        why = (failed or {}).get(k) or gitops.not_read(v)
        if why and not (k in OPTIONAL and "not installed in this cluster" in why) and not (k == "top_pods" and "metrics" in why):
            unread[k] = why
    n = {k: 0 if (failed or {}).get(k) or gitops.not_read(v) else len(rows_of(k, tidy(k, v))) for k, v in sections.items()}
    nodes = rows_of("nodes", sections.get("nodes", ""))
    return {"nodes": len(nodes), "nodes_not_ready": sum(1 for x in nodes if re.search(r"\sNotReady|\sUnknown\s", x)),
            "not_running": n.get("not_running_pods", 0), "high_restarts": n.get("high_restarts", 0), "warnings": n.get("warning_events", 0),
            "volumes": n.get("pvc_not_bound", 0), "helm": n.get("helm_failed", 0), "flux": n.get("flux_kustomizations", 0) + n.get("flux_helmreleases", 0), "unread": unread}
