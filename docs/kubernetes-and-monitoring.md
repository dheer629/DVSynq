# Kubernetes and monitoring

## Clusters

Open **View → Kubernetes**. It works on the current tab, on any host where `kubectl` works.

1. Enter the **context** and **namespace**. Without them, the host's default context and all namespaces are used.
2. Choose **Health sweep**. It checks nodes, pods, restarts, warning events, resource use, storage claims, Helm releases and Flux.
3. Double-click a pod name to select it, then choose **Logs**, **Prev. logs** or **Describe**.

![Health sweep with one crashing pod](images/kube-health.webp)

The exact command is always shown and saved in the command history. These checks only read. They run in the terminal of the current tab, so wait until its prompt is free.

![Log of the crashed container, with the command that fetched it](images/kube-logs.webp)

**Prev. logs** shows why a container stopped. If the cluster no longer has that log, DVSynq shows the current one and says so.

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

Ask Brain, for example: *Find certificates expiring in 30 days in /etc/pki/tls and ~/certs*. DVSynq reads each expiry date with `openssl` on the host and counts the days itself, so the result does not depend on the AI's arithmetic. Without folders it checks the usual places, such as `/etc/ssl`, `/etc/kubernetes/pki` and `/etc/letsencrypt/live`.

## From the command line

```powershell
dvsynq kube web-01 -n shop
dvsynq kube web-01 previous -n shop --pod checkout-6f7c9d5b8-q4x2n
dvsynq monitor web-01 web-02 --watch 30
```

Exit codes are listed in the [command-line reference](command-line.md#exit-codes).
