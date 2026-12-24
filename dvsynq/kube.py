"""DVSynq Kube - Kubernetes cluster management over any connected SSH/local tab.

Builds literal kubectl commands (real context / namespace / pod names, no shell variables) so every command
shown in the panel, the history and MOPs can be copied and run as-is. Read actions run on the tab's exec
channel; changing actions (rollout restart, delete pod, scale) are only typed into the terminal for the
user to review and press Enter - DVSynq never runs them silently."""
from __future__ import annotations

import re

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
        "notrunning": f"{k} get pods {sel} -o wide --no-headers | grep -vE 'Running|Completed'",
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
    """Sentinel-style sweep, shared by the Kube panel, the AI agent (k8s_health) and `dvsynq kube`."""
    k = base(context)
    ns = _name(namespace, "namespace")
    sel = f"-n {ns}" if ns else "-A"
    helm_ns = f"-n {ns}" if ns else "-A"
    return {
        "nodes": f"{k} get nodes -o wide",
        "not_running_pods": f"{k} get pods {sel} -o wide --no-headers | grep -vE 'Running|Completed' | head -60",
        "high_restarts": f"{k} get pods {sel} --no-headers | awk '$(NF-1)+0>3 || $4+0>3' | head -40",
        "warning_events": f"{k} get events {sel} --field-selector type=Warning --sort-by=.lastTimestamp | tail -40",
        "top_pods": f"{k} top pods {sel} --no-headers 2>/dev/null | sort -k3 -h -r | head -20",
        "pvc_not_bound": f"{k} get pvc {sel} --no-headers 2>/dev/null | grep -v Bound | head -20",
        "helm_failed": f"helm list {helm_ns} --failed --pending 2>/dev/null",
        "flux_not_ready": "flux get all -A --status-selector ready=false 2>/dev/null | head -40",
    }


def summarize(sections: dict[str, str]) -> dict:
    """Counts for the panel / CLI headline."""
    def rows(key):
        t = (sections.get(key) or "").strip()
        return [] if t in ("", "(none)") or t.startswith("No resources") else [x for x in t.splitlines() if x.strip()]
    nodes = [x for x in rows("nodes") if not x.startswith("NAME")]
    return {"nodes": len(nodes), "nodes_not_ready": sum(1 for x in nodes if " NotReady" in x),
            "not_running": len(rows("not_running_pods")), "high_restarts": len(rows("high_restarts")),
            "warnings": len([x for x in rows("warning_events") if not x.startswith(("NAMESPACE", "LAST SEEN"))])}
