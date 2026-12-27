"""Every reading Kubernetes command of the command deck and the command builder on a real cluster, and its output as a table.

    sudo bash tests/e2e/setup_kind.sh && python tests/e2e/cluster_check.py

Commands that DVSynq marks as safe run as they are. The others run only with --dry-run=server, or not at all.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from dvsynq.ai.policy import classify  # noqa: E402

NS = "prod-demo"


def sh(c, t=40):
    return subprocess.run(["timeout", str(t), "bash", "-c", c], capture_output=True, text=True, stdin=subprocess.DEVNULL)


def main():
    pod = sh(f"kubectl -n {NS} get pods -l app=web -o name | head -1").stdout.strip().split("/")[-1]
    node = sh("kubectl get nodes -o name | head -1").stdout.strip().split("/")[-1]
    if not pod or not node:
        print("no cluster")
        return 2
    sh(f"kubectl -n {NS} expose deployment web --port=80 2>/dev/null")
    y = Path("/tmp/dvsynq_web.yaml")
    y.write_text(sh(f"kubectl -n {NS} get deployment web -o yaml").stdout)
    names = {"ns": NS, "namespace": NS, "ctx": "", "context": sh("kubectl config current-context").stdout.strip(), "pod": pod, "deploy": "web", "service": "web", "node": node, "label": "app=web", "path": str(y), "since": "1h", "count": "2",
             "container": "nginx", "command": "ls /", "target": "svc/web", "ports": "18080:80", "local": "18080", "port": "80", "field": "pod.spec", "file": "x", "image": "nginx:alpine", "name": "web"}
    cases = json.loads(subprocess.run(["node", str(HERE / "cluster_cases.js")], input=json.dumps(names), capture_output=True, text=True, check=True).stdout)
    ran, skipped, bad, outs, empty = 0, [], [], [], []
    for c in cases:
        cmd = c["cmd"]
        if classify(cmd) != "safe" and "--dry-run=server" not in cmd and not re.search(r" diff | rollout (status|history) | config get-contexts|custom-columns", cmd):
            skipped.append(c["title"])
            continue
        r = sh(cmd, 8 if re.search(r" -[fw]\b(?! /)", cmd) else 40)
        ran += 1
        err = r.stderr.strip()
        # a cluster without metrics, cert-manager or matching objects is not a wrong command
        fine = r.returncode in (0, 124) or (" diff " in cmd and r.returncode == 1 and not err) or re.search(r"Metrics API not available|metrics not available|doesn't have a resource type \"certificates\"|previous terminated container|\(NotFound\)|No resources found", err)
        if not fine and not ("grep" in cmd and r.returncode == 1 and not err):
            bad.append((c["title"], cmd, r.returncode, err[:200]))
        elif r.returncode == 0 and re.match(r"(NAMESPACE\s+)?NAME\s|LAST SEEN|CURRENT\s", r.stdout) and "-o yaml" not in cmd:
            if len(r.stdout.strip().splitlines()) < 2:
                empty.append(c["title"])  # only the heading is left, for example while the crashing pod is Running for two seconds
                continue
            outs.append((c["title"], cmd, r.stdout))
    v = (HERE.parents[1] / "dvsynq/static/devops.js").read_text("utf-8")
    parse = v[v.index("/** All tables in an output"):v.index("const UNIT = {")]
    got = json.loads(subprocess.run(["node", "-e", parse + "\nconst t=JSON.parse(require('fs').readFileSync(0,'utf8'));console.log(JSON.stringify(t.map(x=>parseTables(x).map(y=>[y.head,y.rows]))))"],
                                    input=json.dumps([o[2] for o in outs]), capture_output=True, text=True, check=True).stdout)
    odd, tables = [], 0
    for (title, cmd, text), tabs in zip(outs, got):
        blocks = [b.splitlines() for b in re.split(r"\n\s*\n", text.strip())]
        tables += len(tabs)
        for b, (head, rows) in zip(blocks, tabs):
            if len(rows) != len(b) - 1 or any(re.sub(r"\s+", "", "".join(x)) != re.sub(r"\s+", "", ln) for x, ln in zip(rows, b[1:])) or head != re.split(r"\s{2,}", b[0].strip()):
                odd.append((title, head, b[0]))
        if len(blocks) != len(tabs):
            odd.append((title, "tables", len(tabs), len(blocks)))
    print(f"{ran} commands ran on the real cluster, {len(bad)} failed; {len(outs)} outputs with {tables} tables, {len(odd)} read wrongly; heading without rows: {len(empty)}; not run because they change something: {len(skipped)}")
    for x in bad + odd:
        print("  ✗", x)
    out = Path("e2e_out")
    out.mkdir(exist_ok=True)
    (out / "cluster_check.json").write_text(json.dumps({"ran": ran, "failed": bad, "tables": tables, "wrong_tables": odd, "heading_only": empty, "not_run": skipped}, indent=1))
    return 1 if bad or odd or ran < 40 or tables < 15 else 0


if __name__ == "__main__":
    sys.exit(main())
