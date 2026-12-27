# Tunnels

## Create a tunnel

A tunnel can belong to a session and start with it, or stand on its own in the **Tunnels** panel.

| Type | Listens on | Reaches the destination from |
|---|---|---|
| **Local** (`-L`) | Your PC | The SSH server |
| **Remote** (`-R`) | The SSH server | Your PC |
| **Dynamic** (`-D`) | Your PC, as a SOCKS proxy | The SSH server, at any address the client asks for |

To add one to a session, open **Change Settings → SSH → Tunnels**, enter the source port and destination and choose **Add**. In an open tab, **Apply** starts it at once.

![The Tunnels page of a gateway session with two running forwards](images/session-tunnels.webp)

![A new tunnel to the API server of a cluster](images/new-tunnel.webp)

In a local forward, `127.0.0.1` as the destination means the SSH server, not your PC. Listen on `127.0.0.1` unless other computers need the port.

## Sessions that depend on a gateway

Some hosts are reachable only through another session's tunnel, for example a site whose proxy is the SOCKS port of a gateway session. In DVSynq you open the site directly:

1. DVSynq sees that nothing listens on the proxy port and finds the session that provides it.
2. It connects that session first and waits for the port.
3. It then connects the site through the tunnel. The terminal shows what it is waiting for.

If the gateway cannot open the tunnel, the site's tab shows the gateway's reason instead of a timeout.

![The Proxy page: Test proxy now, and Connect this session first](images/session-proxy.webp)

DVSynq usually finds the right gateway itself. If not, name it in **Proxy → Connect this session first**.

## Check tunnels

Press **Ctrl+Shift+U** to test the proxy and every forward of the current tab through the server.

![Tunnel check: both forwards of the gateway work](images/check-tunnels.webp)

## Repair a tunnel

In the **Tunnels** panel, choose **Diagnose** to start the Tunnel Doctor. It finds the cause and proposes a fix with its impact. To check the server as well, open the tunnel's session first: the read-only command then runs in that tab, after you agree. Nothing changes until you choose **Apply fix**.

| Message | What to do |
|---|---|
| Port already in use | Another program has the port. The message names it. Close it or choose another port. |
| Server refuses forwarding | `AllowTcpForwarding` or `PermitOpen` on the server forbids it. Ask its administrator. |
| Destination unreachable | Check the address, port and service from the server's side of the tunnel. |
| Proxy is not reachable | The session that provides it is not connected. Open it or name it on the Proxy page. |

To check a name, use **Tools → Network tools → DNS lookup**. It asks your PC's DNS servers, which can differ from those of the SSH server.
