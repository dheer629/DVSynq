/* Command deck: the library. One line = area | what it does | command.
   {name} is a field. {ctx} and {ns} are optional and carry their own option (" --context X", " -n X"). Fields are filled from the screen where possible.
   The colour of every command comes from DVSynq's own rules (dvsynq/ai/policy.py). tests/test_v148.py checks every line. */
"use strict";
const DECK = `
Pods | List pods with node and IP | kubectl{ctx}{ns} get pods -o wide
Pods | Pods that are not healthy, all namespaces | kubectl{ctx} get pods -A | grep -vE 'Running|Completed'
Pods | Pods sorted by restarts | kubectl{ctx}{ns} get pods --sort-by='.status.containerStatuses[0].restartCount'
Pods | Newest pods last | kubectl{ctx}{ns} get pods --sort-by=.metadata.creationTimestamp
Pods | Describe a pod | kubectl{ctx}{ns} describe pod {pod}
Pods | Events of one pod | kubectl{ctx}{ns} get events --field-selector involvedObject.name={pod} --sort-by=.lastTimestamp
Pods | Why did it stop: last state of every container | kubectl{ctx}{ns} get pod {pod} -o jsonpath='{range .status.containerStatuses[*]}{.name}{"\\t"}{.lastState.terminated.reason}{"\\t"}{.lastState.terminated.exitCode}{"\\n"}{end}'
Pods | Images of a pod | kubectl{ctx}{ns} get pod {pod} -o jsonpath='{range .spec.containers[*]}{.name}{"\\t"}{.image}{"\\n"}{end}'
Pods | Requests and limits of a pod | kubectl{ctx}{ns} get pod {pod} -o jsonpath='{range .spec.containers[*]}{.name}{"\\t"}{.resources}{"\\n"}{end}'
Pods | YAML of a pod | kubectl{ctx}{ns} get pod {pod} -o yaml
Pods | Open a shell in a pod | kubectl{ctx}{ns} exec -it {pod} -- sh
Pods | Debug container next to a pod | kubectl{ctx}{ns} debug -it {pod} --image=busybox
Pods | Copy a file out of a pod | kubectl{ctx}{ns} cp {pod}:{path} ./{file}
Pods | Forward a local port to a pod | kubectl{ctx}{ns} port-forward pod/{pod} {local}:{port}
Pods | Delete a pod (it is created again) | kubectl{ctx}{ns} delete pod {pod}
Logs | Follow the log of a pod | kubectl{ctx}{ns} logs -f {pod} --all-containers --tail=100
Logs | Log of the container before the restart | kubectl{ctx}{ns} logs {pod} --previous --tail=200
Logs | Log since a time | kubectl{ctx}{ns} logs {pod} --all-containers --since={since}
Logs | Errors in the log of a pod | kubectl{ctx}{ns} logs {pod} --all-containers --tail=5000 | grep -iE 'error|exception|fatal|panic'
Logs | Log of all pods with a label | kubectl{ctx}{ns} logs -l {label} --all-containers --prefix --tail=50
Logs | Log of a deployment | kubectl{ctx}{ns} logs deployment/{deploy} --all-containers --tail=200
Logs | Follow a system log file | tail -F {path}
Logs | Journal of a service, follow | journalctl -u {unit} -f
Logs | Journal of a service since a time | journalctl -u {unit} --since '{since} ago' --no-pager
Logs | Errors of this boot | journalctl -b -p err --no-pager
Logs | Kernel messages with time | dmesg -T | tail -50
Logs | Count repeated lines of a log | sed -E 's/[0-9]+/N/g' {path} | sort | uniq -c | sort -rn | head -30
Workloads | Deployments | kubectl{ctx}{ns} get deployments -o wide
Workloads | All workloads of a namespace | kubectl{ctx}{ns} get deploy,sts,ds,job,cronjob
Workloads | Watch a rollout | kubectl{ctx}{ns} rollout status deployment/{deploy}
Workloads | History of a rollout | kubectl{ctx}{ns} rollout history deployment/{deploy}
Workloads | Images of all deployments | kubectl{ctx}{ns} get deploy -o custom-columns=NAME:.metadata.name,IMAGE:.spec.template.spec.containers[*].image
Workloads | Autoscalers | kubectl{ctx}{ns} get hpa
Workloads | Restart a deployment | kubectl{ctx}{ns} rollout restart deployment/{deploy}
Workloads | Roll back a deployment | kubectl{ctx}{ns} rollout undo deployment/{deploy}
Workloads | Scale a deployment | kubectl{ctx}{ns} scale deployment/{deploy} --replicas={count}
Workloads | Change an image | kubectl{ctx}{ns} set image deployment/{deploy} {container}={image}
Workloads | What would change: compare a file with the cluster | kubectl{ctx}{ns} diff -f {path}
Workloads | Check a file on the server, change nothing | kubectl{ctx}{ns} apply -f {path} --dry-run=server
Workloads | Apply a file | kubectl{ctx}{ns} apply -f {path}
Cluster | Nodes | kubectl{ctx} get nodes -o wide
Cluster | Nodes and their taints | kubectl{ctx} get nodes -o custom-columns=NAME:.metadata.name,TAINTS:.spec.taints[*].key
Cluster | Load of nodes | kubectl{ctx} top nodes
Cluster | Pods with the most memory | kubectl{ctx} top pods -A --sort-by=memory | head -20
Cluster | Pods with the most CPU | kubectl{ctx} top pods -A --sort-by=cpu | head -20
Cluster | Describe a node | kubectl{ctx} describe node {node}
Cluster | Pods on a node | kubectl{ctx} get pods -A -o wide --field-selector spec.nodeName={node}
Cluster | Warning events, newest last | kubectl{ctx} get events -A --field-selector type=Warning --sort-by=.lastTimestamp | tail -40
Cluster | Evicted and failed pods | kubectl{ctx} get pods -A --field-selector=status.phase=Failed
Cluster | Contexts | kubectl config get-contexts
Cluster | Namespaces | kubectl{ctx} get namespaces
Cluster | Resource kinds of the cluster | kubectl{ctx} api-resources
Cluster | Explain a field | kubectl{ctx} explain {field}
Cluster | What may I do here | kubectl{ctx}{ns} auth can-i --list
Cluster | Switch the context | kubectl config use-context {context}
Cluster | Show the current Kubernetes context on the tab, exactly (bash) | PROMPT_COMMAND="\${PROMPT_COMMAND:+\${PROMPT_COMMAND%;}; }"'printf "\\033]7337;%s;%s\\007" "$(kubectl config view --minify -o jsonpath="{.current-context};{.contexts[0].context.namespace}" 2>/dev/null)" "$KUBECONFIG"'
Cluster | Show the current Kubernetes context on the tab, exactly (zsh) | dvsynq_kube() { printf '\\033]7337;%s;%s\\007' "$(kubectl config view --minify -o jsonpath='{.current-context};{.contexts[0].context.namespace}' 2>/dev/null)" "$KUBECONFIG"; }; precmd_functions+=(dvsynq_kube)
Cluster | Set the default namespace | kubectl config set-context --current --namespace={namespace}
Cluster | Take no new pods on a node | kubectl{ctx} cordon {node}
Cluster | Allow new pods again | kubectl{ctx} uncordon {node}
Cluster | Empty a node for maintenance | kubectl{ctx} drain {node} --ignore-daemonsets --delete-emptydir-data
Services | Services | kubectl{ctx}{ns} get svc -o wide
Services | Pods behind a service | kubectl{ctx}{ns} get endpointslices -l kubernetes.io/service-name={service}
Services | Ingresses | kubectl{ctx}{ns} get ingress
Services | Network policies | kubectl{ctx}{ns} get networkpolicy
Services | Forward a local port to a service | kubectl{ctx}{ns} port-forward svc/{service} {local}:{port}
Services | Look up a service name inside the cluster | kubectl{ctx}{ns} run dns-test --rm -it --restart=Never --image=busybox -- nslookup {service}
Services | Config maps | kubectl{ctx}{ns} get configmap
Services | Names of secrets | kubectl{ctx}{ns} get secrets
Services | Storage claims | kubectl{ctx}{ns} get pvc
Services | Certificates of cert-manager | kubectl{ctx} get certificates -A
Helm | Releases of all namespaces | helm list -A
Helm | Failed and stuck releases | helm list -A --failed --pending
Helm | Status of a release | helm{ns} status {release}
Helm | History of a release | helm{ns} history {release}
Helm | Values that were set | helm{ns} get values {release}
Helm | Manifest of a release | helm{ns} get manifest {release}
Helm | Render a chart, install nothing | helm{ns} template {release} {path}
Helm | Test an upgrade, change nothing | helm{ns} upgrade {release} {path} --dry-run
Helm | Upgrade or install | helm{ns} upgrade --install {release} {path} --atomic --timeout 10m
Helm | Roll back a release | helm{ns} rollback {release} {revision}
GitOps | Everything Flux manages | flux get all -A
GitOps | What Flux cannot apply | flux get all -A --status-selector ready=false
GitOps | Errors in the Flux log | flux logs --all-namespaces --level=error
GitOps | Fetch and apply now | flux reconcile kustomization {name} --with-source
GitOps | Pause Flux for one release | flux suspend helmrelease {name}{ns}
GitOps | Continue Flux for one release | flux resume helmrelease {name}{ns}
GitOps | Argo CD applications | argocd app list
GitOps | What Argo CD would change | argocd app diff {name}
Containers | Running containers | docker ps --format 'table {{.Names}}\\t{{.Image}}\\t{{.Status}}\\t{{.Ports}}'
Containers | All containers | docker ps -a
Containers | Follow the log of a container | docker logs -f --tail 100 {container}
Containers | Load of containers | docker stats --no-stream
Containers | Open a shell in a container | docker exec -it {container} sh
Containers | State, IP and mounts of a container | docker inspect {container}
Containers | Space used by Docker | docker system df
Containers | Layers of an image | docker history {image}
Containers | Containers on a Kubernetes node | crictl ps -a
Containers | Log of a container on a node | crictl logs --tail 100 {container}
Containers | Restart a container | docker restart {container}
Containers | Remove unused images, containers and networks | docker system prune
Linux | Load, memory, disk in one view | uptime; free -h; df -hT -x tmpfs -x overlay
Linux | Processes with the most CPU | ps aux --sort=-%cpu | head -15
Linux | Processes with the most memory | ps aux --sort=-%mem | head -15
Linux | Biggest folders | du -xh --max-depth=1 {path} 2>/dev/null | sort -h | tail -20
Linux | Biggest files | find {path} -xdev -type f -size +500M -printf '%s\\t%p\\n' 2>/dev/null | sort -n | tail -20
Linux | Files changed in the last hour | find {path} -xdev -type f -mmin -60 2>/dev/null
Linux | Deleted files that still use space | lsof +L1
Linux | Free inodes | df -i
Linux | Who uses a file or folder | lsof {path}
Linux | Open files of a process | lsof -p {pid}
Linux | Failed services | systemctl list-units --failed
Linux | Status of a service | systemctl status {unit} --no-pager
Linux | Definition of a service | systemctl cat {unit}
Linux | Timers | systemctl list-timers --all
Linux | Slowest services at start | systemd-analyze blame
Linux | Last restarts of the host | last -x reboot | head
Linux | Version of the system | cat /etc/os-release
Linux | CPU, disk and swap every 2 seconds, 5 times | vmstat 2 5
Linux | Restart a service | sudo systemctl restart {unit}
Linux | Show exit codes in the info line, in this shell | PROMPT_COMMAND='printf "\\033]133;D;%s\\007" "$?"'"\${PROMPT_COMMAND:+; $PROMPT_COMMAND}"
Linux | Reload the service definitions | sudo systemctl daemon-reload
Network | Listening ports and their programs | sudo ss -ltnp
Network | Connections to a port | ss -tnp state established '( dport = :{port} or sport = :{port} )'
Network | Number of connections per state | ss -s
Network | Addresses | ip -br addr
Network | Routes | ip route
Network | Which way to an address | ip route get {ip}
Network | Is a port open | nc -zv -w 3 {ip} {port}
Network | Look up a name | dig +short {host}
Network | Look up a name step by step | dig +trace {host}
Network | Path to a host with loss | mtr -rwc 20 {host}
Network | Times of a web request | curl -s -o /dev/null -w 'dns %{time_namelookup}  connect %{time_connect}  tls %{time_appconnect}  first byte %{time_starttransfer}  total %{time_total}  code %{http_code}\\n' {url}
Network | Headers of a web page | curl -sI {url}
Network | Capture traffic of a port into a file | sudo tcpdump -i any -nn port {port} -w capture.pcap
Network | Watch traffic of a host | sudo tcpdump -i any -nn host {ip} -c 50
Certificates | Expiry of a server certificate | echo | openssl s_client -connect {host}:{port} -servername {host} 2>/dev/null | openssl x509 -noout -subject -issuer -dates
Certificates | Expiry of a certificate file | openssl x509 -in {path} -noout -subject -dates
Certificates | Names in a certificate file | openssl x509 -in {path} -noout -ext subjectAltName
Certificates | Whole chain of a server | openssl s_client -connect {host}:{port} -servername {host} -showcerts </dev/null
Certificates | Does the key belong to the certificate | openssl x509 -in {path} -noout -pubkey | openssl sha256
Certificates | Expiry of the cluster certificates (kubeadm) | sudo kubeadm certs check-expiration
Git | State in short | git status -sb
Git | Last commits as a graph | git log --oneline --graph --decorate -20
Git | What changed since the last commit | git diff HEAD
Git | Who changed a line | git blame {path}
Git | Commits that touched a text | git log -S'{text}' --oneline
Git | Files of a commit | git show --stat {commit}
Git | Branches, newest first | git branch -a --sort=-committerdate
Git | Undo a commit with a new commit | git revert {commit}
Git | Throw away all local changes | git reset --hard HEAD
Terraform | What would change | terraform plan
Terraform | Resources in the state | terraform state list
Terraform | One resource of the state | terraform state show {resource}
Terraform | Check the files | terraform validate
Terraform | Values of the outputs | terraform output
Terraform | Apply the changes | terraform apply
Data | Pretty JSON | jq . {path}
Data | Field of every item | jq -r '.items[].{field}' {path}
Data | Column of a table, counted | awk '{print \${column}}' {path} | sort | uniq -c | sort -rn | head
Data | Lines around a match | grep -n -C 3 '{text}' {path}
Data | Search in all files of a folder | grep -rn '{text}' {path}
Data | Compare two files | diff -u {path} {other}
Data | Decode base64 | echo '{text}' | base64 -d
Data | Status codes in a web server log | awk '{print $9}' {path} | sort | uniq -c | sort -rn
Data | Addresses with the most requests | awk '{print $1}' {path} | sort | uniq -c | sort -rn | head -20
`.trim().split("\n").map(l => { const [area, title, ...rest] = l.split(" | "); return { area: area.trim(), title: title.trim(), cmd: rest.join(" | ").trim() }; });

const DECK_FIELDS = {                                      // field: [label, example, kinds on the screen that fit]
  ctx: ["Context (optional)", "", ["context"]], ns: ["Namespace (optional)", "", ["namespace"]], pod: ["Pod", "web-5b8d7f9c46-hx6rp", ["pod"]], deploy: ["Deployment", "web", ["deployment"]],
  service: ["Service", "web", ["service"]], node: ["Node", "worker-1", ["node"]], unit: ["Service unit", "nginx.service", ["unit"]], container: ["Container", "web", ["container"]], image: ["Image", "registry.example.net/web:1.2", ["image"]],
  path: ["File or folder", "/var/log", ["path"]], other: ["Second file", "", ["path"]], file: ["Local file name", "dump.txt", []], ip: ["Address", "192.0.2.10", ["ip"]], host: ["Host", "example.net", ["host", "ip"]], port: ["Port", "443", ["port"]],
  local: ["Port on this machine", "8080", []], since: ["Since", "15m", []], label: ["Label", "app=web", []], count: ["Replicas", "2", []], release: ["Release", "web", ["release"]], revision: ["Revision", "1", []], name: ["Name", "web", ["release", "deployment"]],
  context: ["Context", "", ["context"]], namespace: ["Namespace", "", ["namespace"]], pid: ["Process", "1234", ["pid"]], url: ["Address (URL)", "https://example.net", ["url"]], commit: ["Commit", "HEAD~1", ["commit"]], text: ["Text", "", []],
  field: ["Field", "metadata.name", []], column: ["Column number", "1", []], resource: ["Resource", "aws_instance.web", []],
};
const DECK_DEFAULT = { since: "15m", local: "8080", count: "2", revision: "", column: "1", file: "copy.txt" };
