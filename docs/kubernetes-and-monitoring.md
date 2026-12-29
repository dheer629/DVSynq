# Kubernetes and monitoring

## Clusters

Open **View → Kubernetes**. It works on the current tab, on any host where `kubectl` works.

1. Check the **context** and **namespace**. They are filled in from the [tab](personalize.md#kubernetes-context-and-namespace) when DVSynq knows them. Without them, the host's default context and all namespaces are used.
2. Choose **Health sweep**. It checks nodes, pods that are not running or not fully ready, restarts, warning events, memory, volumes, Helm releases and Flux.
3. Double-click a pod name to select it, then choose **Logs**, **Prev. logs** or **Describe**.

![Health sweep with one crashing pod](images/kube-health.webp)

The exact command is always shown and saved in the command history. These checks only read. They run in the terminal of the current tab, so wait until its prompt is free.

![Log of the crashed container, with the command that fetched it](images/kube-logs.webp)

**Prev. logs** shows why a container stopped. If the cluster no longer has that log, DVSynq shows the current one and says so.

**Not checked is not healthy.** What your account may not read, or what is not installed on the host, is listed under **Not checked**, with the reason, and its counter shows **?**. If the cluster does not answer, the sweep stops.

### Find the blocker

When Flux or Helm is stuck, one object is usually at the start and many wait for it. **Find the blocker** names that one.

![The blocker: a HelmRelease that failed because of a Job, what waits for it, and the next steps](images/kube-blocker.webp)

- It follows dependencies, health checks and sources of Kustomizations and HelmReleases. It also finds objects that wait for each other in a circle, for something that does not exist, and suspended ones.
- The reason is given in plain words, with the original message below it, and since when it has been so.
- The next steps are commands with their colour. **type** puts one at your prompt, and you press Enter.
- Without Flux it shows Helm releases that failed or are locked.
- It sees only the namespace you entered. A dependency in another namespace is named, but not followed.

The reasons come from a list of common messages. If yours is not on it, read **What Flux says**.

### Certificates in secrets

**Certificates** lists the certificates in the secrets of one namespace: expired and soon expiring ones first, then secrets that an Ingress or HTTPProxy uses for a name that is not in the certificate, or that do not exist.

![Certificates of a namespace: one has expired, one is used for a wrong name, and one is missing](images/kube-certificates.webp)

`openssl` on the host reads the names and dates. No key and no secret value is shown. It looks at `tls.crt`, `ca.crt` and similar names, and only at the first certificate of each.

### Restart, delete and scale

**Rollout restart**, **Delete pod** and **Scale** only *type* the command into your terminal. Check the context and namespace, then press Enter yourself, or **Ctrl+C** to discard it.

For everything else, **Ctrl+click** a pod, deployment, service or node in any output, or open the [command library](devops-tools.md) with **Ctrl+Shift+Q**.

### Missing permissions

"Forbidden" means that your account may not read that resource. It does not mean that nothing is wrong there. If `kubectl` asks for an OIDC login, DVSynq shows the link and code. Sign in, then repeat the check.

## Health of hosts

**View → Health** shows the health of every open SSH host. Choose **Probe now** to check them. The first time, DVSynq lists the hosts and the read-only command. It is typed into each terminal, so you see it there too. Nothing runs before that or by itself, and tabs showing a full-screen program are skipped.

![Health with load, memory, disk and uptime of three hosts](images/pulse.webp)

| Level | Load per CPU | Memory | Disk |
|---|---|---|---|
| OK | below 1.0 | below 85 % | below 85 % |
| Warning | 1.0 or more | 85 % or more | 85 % or more, or a failed systemd unit |
| Critical | 2.0 or more | 95 % or more | 95 % or more |

**Diagnose** asks Brain for the cause of anything that is not OK.

## Certificates

**Tools → Check YAML or a certificate → Certificate** checks one address: how long it is valid, whether the name fits, and whether the chain is complete and trusted.

![A certificate that is not made for the name that was asked for](images/certificate-check.webp)

- **Look from** another host if this PC cannot reach the address. `openssl` then runs there, in its terminal.
- For an IP address or a load balancer, enter the **host name** that clients use.
- Fewer than 30 days left is a warning, fewer than 7 days a problem.

**Files on a host:** ask Brain, for example *Find certificates expiring in 30 days in /etc/pki/tls and ~/certs*. DVSynq reads each expiry date with `openssl` on the host and counts the days itself, so the result does not depend on the AI's arithmetic. Without folders it checks the usual places, such as `/etc/ssl`, `/etc/kubernetes/pki` and `/etc/letsencrypt/live`.

## From the command line

```powershell
dvsynq kube web-01 -n shop
dvsynq kube web-01 blocker -n shop
dvsynq kube web-01 certs -n shop
dvsynq cert shop.example.net:8443 --via web-01
dvsynq kube web-01 previous -n shop --pod checkout-6f7c9d5b8-q4x2n
dvsynq monitor web-01 web-02 --watch 30
```

Exit codes are listed in the [command-line reference](command-line.md#exit-codes).
