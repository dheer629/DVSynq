# SSH Tunnels and Port Forwarding

## Types
- Local (-L): listen on this PC `listen_host:listen_port`, traffic goes through SSH to `dest_host:dest_port` as seen FROM THE SSH SERVER. Example: kube-apiserver on a director host: L 16443 -> 127.0.0.1:6443.
- Remote (-R): listen on the SSH server `listen_port`, traffic comes back to `dest_host:dest_port` as seen FROM THIS PC.
- Dynamic (-D): SOCKS5/SOCKS4a proxy on this PC; configure the browser or tools to use `127.0.0.1:port`.

## Tunnel port already in use
Symptom: "Address already in use" / bind error on start. Cause: another program (or an old tunnel, PuTTY, a local service) listens on the local port. Tunnel Doctor shows the owning process and PID and proposes a free port. Fix: move the tunnel to the free port (update your client URL / kubeconfig `server:`), or stop the other process if it is not needed.

## Tunnel starts but connections fail immediately
Usually the destination is not reachable FROM THE SSH SERVER:
- dest_host is resolved on the server, not on your PC. Use a name the server can resolve or an IP.
- Service listens only on 127.0.0.1 of the server → use dest_host 127.0.0.1.
- Wrong port: Tunnel Doctor lists the ports that are listening on the server.
- Firewall / security group / Kubernetes NetworkPolicy between server and destination.
Test on the server: `nc -zv <dest_host> <dest_port>`.

## Server forbids forwarding
`administratively prohibited: open failed` means sshd has `AllowTcpForwarding no` (or `local`/`remote` only), or `PermitOpen` restricts destinations. Check: `sudo sshd -T | grep -Ei 'allowtcpforwarding|permitopen|gatewayports'`. Changing it requires the platform owner's approval on hardened hosts. Safe procedure: backup sshd_config, edit, validate with `sudo sshd -t`, then `sudo systemctl reload sshd` (reload keeps existing sessions).

## Remote forward only reachable from the server itself
sshd binds remote forwards to 127.0.0.1 unless `GatewayPorts clientspecified` (or yes) is set. Either bind to 127.0.0.1 and use it from the server, or enable GatewayPorts with approval.

## Ports below 1024
Need root on Linux for remote listeners. Use a high port (e.g. 10000 + port).

## Other machines cannot use my local tunnel
Bind listen_host to 0.0.0.0 and allow the port in Windows Firewall: `netsh advfirewall firewall add rule name="DVSynq tunnel 16443" dir=in action=allow protocol=TCP localport=16443` (admin).

## Kubernetes API through a tunnel
- Tunnel: L 127.0.0.1:16443 -> 127.0.0.1:6443 via the SSH gateway.
- kubeconfig: `server: https://127.0.0.1:16443`. The API certificate is not issued for 127.0.0.1, so add `tls-server-name: <original api host name>` to the cluster entry instead of disabling TLS verification.

## Common service ports
| Port | Service |
|---|---|
| 6443 | kube-apiserver |
| 2379 | etcd |
| 10250 | kubelet |
| 9090 | Prometheus |
| 3000 | Grafana |
| 5432 | PostgreSQL |
| 8089 | Splunk management |
| 3389 | RDP |

## Tunnel Doctor checks
spec validity → SSH reachability (TCP + DNS) → login → sshd AllowTcpForwarding / PermitOpen / PermitListen / GatewayPorts → local port free + owning process → destination reachable from the server → remote port free (for -R) → bind address/firewall → live end-to-end test (TCP or SOCKS CONNECT). Each fix shows its impact and needs your approval.


## Importing tunnels from PuTTY / SuperPuTTY
- **PuTTY:** on the old PC run `reg export HKCU\Software\SimonTatham\PuTTY\Sessions putty.reg`, then use File → Import sessions → choose `putty.reg`. On Windows you can also use "PuTTY (this PC's registry)".
  - Every saved session keeps its tunnels (Connection → SSH → Tunnels), key, keepalive, X11 / agent forwarding and SSH proxy (as jump host).
  - "Local ports accept connections from other hosts" becomes bind address 0.0.0.0.
- **SuperPuTTY:** import `Documents\SuperPuTTY\Sessions.XML`, together with `putty.reg` if your sessions load PuTTY saved sessions; the order doesn't matter.
  - Tunnels written in Extra Args (`-L 16443:127.0.0.1:6443 -D 1080 -R 9000:localhost:3000`) are imported as well.
  - A session on localhost needs a local forward (L) of another session. A dynamic forward (D) is a SOCKS proxy: an SSH session cannot connect into it. Give the session the real address and the proxy SOCKS 5 localhost:PORT.
  - Two sessions that forward the same local port cannot be open together. The second one says which tab has the port.
- **Session only for tunnels:** Change Settings → Connection → SSH → "don't start a shell or command at all" (PuTTY's option, plink `-N`). For accounts without a shell.
- Imported tunnels start automatically when the session's tab connects and stop when it closes. You can see them in the Tunnels panel under "Running inside tabs", and edit them in Edit session → Tunnels & forwarding.
- If a forward is refused (`AllowTcpForwarding no` / `PermitOpen`), the terminal says so. Save the tunnel in the Tunnels panel and press 🩺 Diagnose for the root cause and fixes.
