# DVSynq AI 1.1.37 · full validation (22 December 2026)

Run on real OpenSSH servers on 127.0.0.1: 2222 (normal), 2223 (forwarding refused), 2224 (no SFTP subsystem) and 2225
(key-only, user ec2-user, like an AWS EC2 instance), with a real HTTP CONNECT proxy and real web servers. Kubernetes used
the kubectl stand-in on this machine (GitHub CI runs a real kind cluster). The live-model AI suite was not run: the
OpenRouter account has no credit (HTTP 402) and GitHub Actions is paused by billing.

| Suite | Passed | Failed | Skipped | Checks |
|---|---|---|---|---|
| DVSynq core (sessions, transfer, Kube, Pulse, Memory) | 47 | 0 | 0 | 214 |
| Window and terminal UI | 70 | 0 | 0 | 212 |
| AI helpers incl. custom/local AI and company sign-in | 18 | 0 | 0 | 95 |
| 1.1.19-1.1.30 features | 14 | 0 | 0 | 69 |
| PuTTY/SuperPuTTY import, tunnels, .ppk / EC2 keys | 12 | 0 | 0 | 69 |
| Tunnelling and port-forwarding matrix (new) | 13 | 0 | 1 | 42 |
| Local document RAG, MOPs and cheat sheets | 13 | 0 | 0 | 53 |
| Notepad++ tools and OCR | 13 | 0 | 0 | 75 |
| **Total** | | | | **829 checks in 201 scenarios** |

Unit tests: 189 passed, 1 skipped.

## Tunnelling and port-forwarding matrix

| # | Scenario | Result | Checks |
|---|---|---|---|
| T01 | -L, -D (by IP and by name) and -R carry real traffic | PASS | gateway connected with its three forwards running; -L 55783 -> web server through SSH; -D 46043 SOCKS5 by IP; -D SOCKS5 by host name (resolved on the server side); -D to a closed port: SOCKS error returned, listener stays up; -R 44105: the server reaches back to this PC |
| T02 | Data integrity (32 MB) and 30 parallel connections | PASS | 32 MB through -L: SHA-256 identical (28.7 MB/s); 32 MB through -D SOCKS5: SHA-256 identical; 30 parallel connections through -L all answered correctly; 30 parallel SOCKS5 connections all answered correctly; connection counters count every use |
| T03 | Session behind another session's SOCKS tunnel (gateway opened first automatically) | PASS | gateway closed: its SOCKS port is free again; opening the site session connects the gateway first (it provides the SOCKS proxy); the site session connects through the gateway's -D proxy; the site's own -L works through the chain (PC -> SOCKS -> gateway -> site -> web); Check tunnels: proxy reachable and provided by the gateway session; Check tunnels: the site's -L reaches its destination |
| T04 | Missing proxy provider is explained | PASS | proxy port nobody provides: clear message naming the missing forward, no hang |
| T05 | HTTP CONNECT proxy | PASS | connected through an HTTP CONNECT proxy; -L of a proxied session works |
| T06 | Jump host carries the target's forwards | PASS | connected through the jump host (shared gateway connection); -L of the target behind the jump host works |
| T07 | Forwards over a key-only server with a PuTTY .ppk key (EC2 style) | PASS | key-only server with a .ppk key: connected, three forwards running; -L over the .ppk session; -D over the .ppk session; -R over the .ppk session |
| T08 | Forwarding refused by the server is reported | PASS | server with AllowTcpForwarding no: Check tunnels marks the -L failed with the reason; the shell session itself stays usable |
| T09 | Busy local port: reported, the other forwards still start | PASS | busy local port: '1 of 2 port forwards not started' with the reason; the other forward still runs |
| T10 | Saved tunnels: free port pick, stop and restart | PASS | saved tunnel with port 0 picks a free port and keeps it; saved tunnel carries traffic; stop frees the port; start again on the same port works |
| T11 | Change Settings adds and removes a forward live | PASS | Change Settings: a new -L starts on the open tab; Change Settings: removing it stops it and frees the port |
| T12 | Reconnect restarts every forward | PASS | reconnect: new connection, forwards restarted; -L works after reconnect; -D works after reconnect; -R works after reconnect |
| T13 | IPv6 loopback listener | SKIP (no IPv6 loopback on this machine) |  |
| T14 | Closing tabs frees all ports (local and on the server) | PASS | closing the tabs frees every local forward port; the server-side -R listener is gone too |

Run it with `python tests/e2e/tunnel_matrix_sweep.py --out tunnel_matrix_out` after `sudo bash tests/e2e/setup_sshd.sh`.
