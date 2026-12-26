# Tunnels and proxies

[Test report](README.md) · 27 test cases

## TC-175 Create -L tunnel in the UI (Find free port)

**✅ Passed** · 2.1 s

**Steps**

1. Choose New tunnel
2. Press Find free
3. Save and start
4. Send traffic

**Checked results**

- ✅ -L tunnel running; real sshd banner through it

![TC-175: Create -L tunnel in the UI (Find free port)](images/tc-175.webp)

## TC-176 Create SOCKS5 (-D) tunnel

**✅ Passed** · 2.0 s

**Steps**

1. Create a dynamic tunnel
2. Fetch a page through it

**Checked results**

- ✅ SOCKS5 CONNECT through -D reaches real sshd

![TC-176: Create SOCKS5 (-D) tunnel](images/tc-176.webp)

## TC-177 Tunnel manager overview

**✅ Passed** · 0.7 s

**Steps**

1. Open the tunnel panel
2. Look at every tunnel

**Checked results**

- ✅ tunnel list shows running + failed tunnels

![TC-177: Tunnel manager overview](images/tc-177.webp)

## TC-178 Tunnel Doctor on real hardened sshd (AllowTcpForwarding no)

**✅ Passed** · 2.3 s

**Steps**

1. Start a tunnel on a server that forbids forwarding
2. Read the diagnosis

**Checked results**

- ✅ no open tab: shows the server's answer and says the server side was not checked
- ✅ nothing signed in behind the scenes
- ✅ start refused by live probe -> Tunnel Doctor opened automatically
- ✅ root cause: AllowTcpForwarding (live probe on real sshd)
- ✅ fix offered with impact warning

![TC-178: Tunnel Doctor on real hardened sshd (AllowTcpForwarding no)](images/tc-178.webp)

## TC-179 Tunnel Doctor: port in use -> Apply fix

**✅ Passed** · 3.0 s

**Steps**

1. Start a tunnel on a used port
2. Apply the proposed fix

**Checked results**

- ✅ port conflict diagnosed + fix applied after confirm
- ✅ tunnel restarted on the free port and works

![TC-179: Tunnel Doctor: port in use -> Apply fix](images/tc-179.webp)

## TC-180 PuTTY session: -L, -D (SOCKS5), -R tunnels carry real traffic

**✅ Passed** · 3.1 s

**Steps**

1. Open an imported PuTTY session with three forwards
2. Send traffic through each

**Checked results**

- ✅ password asked in the terminal for the imported PuTTY session; connected to real sshd
- ✅ PuTTY: 3 tunnels started with the tab
- ✅ PuTTY: -L 55589 -> web server through SSH
- ✅ PuTTY: -D 57923 SOCKS5 CONNECT -> web server
- ✅ PuTTY: -R 48817 on the SSH server -> back to this PC
- ✅ PuTTY: live connection counters (each tunnel used once)
- ✅ PuTTY: Tunnels panel lists them under 'Running inside tabs'
- ✅ PuTTY: status bar shows 3 tunnel(s)

![TC-180: PuTTY session: -L, -D (SOCKS5), -R tunnels carry real traffic](images/tc-180.webp)

## TC-181 Change Settings on an open tab: add and remove a forward live

**✅ Passed** · 2.4 s

**Steps**

1. Open Change Settings
2. Add a forward
3. Remove it

**Checked results**

- ✅ Tunnels page marks the forwards running on this connection
- ✅ Check tunnels: L forwards verified through the server, D and R listed
- ✅ Apply started L56503 on the open connection (real traffic)
- ✅ the change was saved to the session
- ✅ Remove + Apply stopped it again

![TC-181: Change Settings on an open tab: add and remove a forward live](images/tc-181.webp)

## TC-182 SuperPuTTY session using a PuTTY saved session: same tunnels work

**✅ Passed** · 5.8 s

**Steps**

1. Open a SuperPuTTY session that loads a PuTTY session
2. Send traffic

**Checked results**

- ✅ closing the tab stops its tunnels (port freed)
- ✅ SuperPuTTY session connected
- ✅ SuperPuTTY (via PuTTY session): 3 tunnels started with the tab
- ✅ SuperPuTTY (via PuTTY session): -L 55589 -> web server through SSH
- ✅ SuperPuTTY (via PuTTY session): -D 57923 SOCKS5 CONNECT -> web server
- ✅ SuperPuTTY (via PuTTY session): -R 48817 on the SSH server -> back to this PC
- ✅ SuperPuTTY (via PuTTY session): live connection counters (each tunnel used once)
- ✅ SuperPuTTY (via PuTTY session): Tunnels panel lists them under 'Running inside tabs'
- ✅ SuperPuTTY (via PuTTY session): status bar shows 3 tunnel(s)

![TC-182: SuperPuTTY session using a PuTTY saved session: same tunnels work](images/tc-182.webp)

## TC-183 SuperPuTTY ExtraArgs (-L -D -R) tunnels carry real traffic

**✅ Passed** · 3.1 s

**Steps**

1. Open a session with -L, -D and -R in ExtraArgs
2. Send traffic

**Checked results**

- ✅ SuperPuTTY ExtraArgs session connected
- ✅ ExtraArgs: 3 tunnels started with the tab
- ✅ ExtraArgs: -L 60399 -> web server through SSH
- ✅ ExtraArgs: -D 43797 SOCKS5 CONNECT -> web server
- ✅ ExtraArgs: -R 36065 on the SSH server -> back to this PC
- ✅ ExtraArgs: live connection counters (each tunnel used once)
- ✅ ExtraArgs: Tunnels panel lists them under 'Running inside tabs'
- ✅ ExtraArgs: status bar shows 3 tunnel(s)

![TC-183: SuperPuTTY ExtraArgs (-L -D -R) tunnels carry real traffic](images/tc-183.webp)

## TC-184 PuTTY session on hardened sshd: refused forward reported + Tunnel Doctor

**✅ Passed** · 5.6 s

**Steps**

1. Open the session on a server that forbids forwarding

**Checked results**

- ✅ hardened sshd session connects (shell works)
- ✅ forward refused by AllowTcpForwarding no is reported as a notification when used, not silent
- ✅ nothing is written into the shell session
- ✅ the tunnel shows the refusal as its error
- ✅ Tunnel Doctor opens and names AllowTcpForwarding as root cause
- ✅ Doctor offers a fix with an impact warning

![TC-184: PuTTY session on hardened sshd: refused forward reported + Tunnel Doctor](images/tc-184.webp)

## TC-185 Saved tunnel (Tunnels panel) using an imported PuTTY session

**✅ Passed** · 2.7 s

**Steps**

1. Create a tunnel through an imported session
2. Send traffic

**Checked results**

- ✅ password saved at first connect is reused (no prompt)
- ✅ saved tunnel on an imported session (own SSH connection) works

![TC-185: Saved tunnel (Tunnels panel) using an imported PuTTY session](images/tc-185.webp)

## TC-186 Tunnel overview after all imports

**✅ Passed** · 0.5 s

**Steps**

1. Look at all tunnels after the imports

**Checked results**

- ✅ overview: saved + per-tab tunnels visible

![TC-186: Tunnel overview after all imports](images/tc-186.webp)

## TC-187 -L, -D (by IP and by name) and -R carry real traffic

**✅ Passed** · 0.5 s

**Steps**

1. Open a gateway with local, dynamic and remote forwards
2. Send traffic by address and by name

**Checked results**

- ✅ gateway connected with its three forwards running
- ✅ -L 58227 -> web server through SSH
- ✅ -D 38585 SOCKS5 by IP
- ✅ -D SOCKS5 by host name (resolved on the server side)
- ✅ -D to a closed port: SOCKS error returned, listener stays up
- ✅ -R 47397: the server reaches back to this PC

## TC-188 Data integrity (32 MB) and 30 parallel connections

**✅ Passed** · 4.5 s

**Steps**

1. Copy 32 MB through a tunnel
2. Open 30 connections at once
3. Compare checksums

**Checked results**

- ✅ 32 MB through -L: SHA-256 identical (31.4 MB/s)
- ✅ 32 MB through -D SOCKS5: SHA-256 identical
- ✅ 30 parallel connections through -L all answered correctly
- ✅ 30 parallel SOCKS5 connections all answered correctly
- ✅ connection counters count every use

## TC-189 Session behind another session's SOCKS tunnel (gateway opened first automatically)

**✅ Passed** · 1.4 s

**Steps**

1. Open a session whose proxy is another session's tunnel

**Checked results**

- ✅ gateway closed: its SOCKS port is free again
- ✅ opening the site session connects the gateway first (it provides the SOCKS proxy)
- ✅ the site session connects through the gateway's -D proxy
- ✅ the site's own -L works through the chain (PC -> SOCKS -> gateway -> site -> web)
- ✅ Check tunnels: proxy reachable and provided by the gateway session
- ✅ Check tunnels: the site's -L reaches its destination

## TC-190 Missing proxy provider is explained

**✅ Passed** · 3.1 s

**Steps**

1. Open a session whose proxy nobody provides

**Checked results**

- ✅ proxy port nobody provides: clear message naming the missing forward, no hang

## TC-191 HTTP CONNECT proxy

**✅ Passed** · 0.5 s

**Steps**

1. Connect through an HTTP proxy

**Checked results**

- ✅ connected through an HTTP CONNECT proxy
- ✅ -L of a proxied session works

## TC-192 Jump host carries the target's forwards

**✅ Passed** · 0.9 s

**Steps**

1. Connect through a jump host
2. Use the target's forwards

**Checked results**

- ✅ connected through the jump host (shared gateway connection)
- ✅ -L of the target behind the jump host works

## TC-193 Forwards over a key-only server with a PuTTY .ppk key (EC2 style)

**✅ Passed** · 1.0 s

**Steps**

1. Connect with a .ppk key
2. Send traffic through the forwards

**Checked results**

- ✅ key-only server with a .ppk key: connected, three forwards running
- ✅ -L over the .ppk session
- ✅ -D over the .ppk session
- ✅ -R over the .ppk session

## TC-194 Forwarding refused by the server is reported

**✅ Passed** · 1.9 s

**Steps**

1. Ask for a forward that the server refuses

**Checked results**

- ✅ server with AllowTcpForwarding no: Check tunnels marks the -L failed with the reason
- ✅ the shell session itself stays usable

## TC-195 Busy local port: reported, the other forwards still start

**✅ Passed** · 1.0 s

**Steps**

1. Occupy one of the ports
2. Connect

**Checked results**

- ✅ busy local port: '1 of 2 port forwards not started' with the reason
- ✅ the other forward still runs

## TC-196 Saved tunnels: free port pick, stop and restart

**✅ Passed** · 1.9 s

**Steps**

1. Create a tunnel on a free port
2. Stop it
3. Start it again

**Checked results**

- ✅ saved tunnel with port 0 picks a free port and keeps it
- ✅ saved tunnel carries traffic
- ✅ stop frees the port
- ✅ start again on the same port works

## TC-197 Change Settings adds and removes a forward live

**✅ Passed** · 1.0 s

**Steps**

1. Add and remove a forward on an open session

**Checked results**

- ✅ Change Settings: a new -L starts on the open tab
- ✅ Change Settings: removing it stops it and frees the port

## TC-198 Reconnect restarts every forward

**✅ Passed** · 1.0 s

**Steps**

1. Reconnect
2. Send traffic through every forward

**Checked results**

- ✅ reconnect: new connection, forwards restarted
- ✅ -L works after reconnect
- ✅ -D works after reconnect
- ✅ -R works after reconnect

## TC-199 IPv6 loopback listener

**➖ Skipped** · 0.0 s

**Steps**

1. Listen on ::1
2. Connect to it

**Checked results**

- Not run on this machine: needs something this machine does not have

## TC-200 Closing tabs frees all ports (local and on the server)

**✅ Passed** · 0.5 s

**Steps**

1. Close the tabs
2. Check the ports here and on the server

**Checked results**

- ✅ closing the tabs frees every local forward port
- ✅ the server-side -R listener is gone too

## TC-201 Open session: forwards list, Check tunnels now, delete a tunnel, export

**✅ Passed** · 11.4 s

**Steps**

1. Open the forwards of a connected session
2. Choose Check tunnels now
3. Delete a saved tunnel in the panel
4. Export the sessions as JSON and as an OpenSSH config

**Checked results**

- ✅ Change Settings shows the forward as running
- ✅ Check tunnels now tests it
- ✅ a saved tunnel is deleted after a question
- ✅ export of the sessions only: JSON
- ✅ export of the sessions only: OpenSSH config

![TC-201: Open session: forwards list, Check tunnels now, delete a tunnel, export](images/tc-201.webp)
