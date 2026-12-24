#!/bin/bash
# Real Kubernetes for DVSynq Kube E2E (CI): a kind cluster reachable with kubectl by the SSH test user `opsuser`,
# with a healthy deployment (web) and a crash-looping pod (crashy) whose previous log names the root cause.
set -euo pipefail
command -v kind >/dev/null || { curl -sLo /usr/local/bin/kind https://kind.sigs.k8s.io/dl/v0.24.0/kind-linux-amd64 && chmod +x /usr/local/bin/kind; }
command -v kubectl >/dev/null || { curl -sLo /usr/local/bin/kubectl "https://dl.k8s.io/release/$(curl -sL https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl" && chmod +x /usr/local/bin/kubectl; }
kind get clusters | grep -qx dvsynq || kind create cluster --name dvsynq --wait 180s
kubectl create namespace prod-demo --dry-run=client -o yaml | kubectl apply -f -
kubectl -n prod-demo create deployment web --image=nginx:alpine --replicas=2 --dry-run=client -o yaml | kubectl apply -f -
cat <<'YAML' | kubectl apply -f -
apiVersion: v1
kind: Pod
metadata: {name: crashy, namespace: prod-demo, labels: {app: crashy}}
spec:
  restartPolicy: Always
  containers:
  - name: app
    image: busybox:1.36
    command: ["sh", "-c", "echo 'starting fileserver6'; sleep 2; echo 'ERROR: cannot connect to postgres-db:5432 (connection refused)'; exit 1"]
YAML
kubectl -n prod-demo rollout status deployment/web --timeout=180s
for i in $(seq 1 60); do
  r=$(kubectl -n prod-demo get pod crashy -o jsonpath='{.status.containerStatuses[0].restartCount}' 2>/dev/null || echo 0)
  [ "${r:-0}" -ge 2 ] && break; sleep 3
done
kubectl -n prod-demo get pods -o wide
# kubectl for the SSH user
install -d -o opsuser -g opsuser /home/opsuser/.kube
kind get kubeconfig --name dvsynq > /home/opsuser/.kube/config
chown opsuser:opsuser /home/opsuser/.kube/config && chmod 600 /home/opsuser/.kube/config
su - opsuser -c 'kubectl get nodes'
echo "kind cluster dvsynq ready for user opsuser"
