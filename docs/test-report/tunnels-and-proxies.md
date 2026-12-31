# Tunnels and proxies

[Test report](README.md) · 37 test cases

## TC-187 Create -L tunnel in the UI (Find free port)

**✅ Passed** · 2.3 s

**Steps**

1. Choose New tunnel
2. Press Find free
3. Save and start
4. Send traffic

**Checked results**

- ✅ -L tunnel running; real sshd banner through it

![TC-187: Create -L tunnel in the UI (Find free port)](images/tc-187.webp)

## TC-188 Create SOCKS5 (-D) tunnel

**✅ Passed** · 2.3 s

**Steps**

1. Create a dynamic tunnel
2. Fetch a page through it

**Checked results**

- ✅ SOCKS5 CONNECT through -D reaches real sshd

![TC-188: Create SOCKS5 (-D) tunnel](images/tc-188.webp)

## TC-189 Tunnel manager overview

**✅ Passed** · 0.7 s

**Steps**

1. Open the tunnel panel
2. Look at every tunnel

**Checked results**

- ✅ tunnel list shows running + failed tunnels

![TC-189: Tunnel manager overview](images/tc-189.webp)

## TC-190 Tunnel Doctor on real hardened sshd (AllowTcpForwarding no)

**✅ Passed** · 1.9 s

**Steps**

1. Start a tunnel on a server that forbids forwarding
2. Read the diagnosis

**Checked results**

- ✅ no open tab: shows the server's answer and says the server side was not checked
- ✅ nothing signed in behind the scenes
- ✅ start refused by live probe -> Tunnel Doctor opened automatically
- ✅ root cause: AllowTcpForwarding (live probe on real sshd)
- ✅ fix offered with impact warning

![TC-190: Tunnel Doctor on real hardened sshd (AllowTcpForwarding no)](images/tc-190.webp)

## TC-191 Tunnel Doctor: port in use -> Apply fix

**✅ Passed** · 2.9 s

**Steps**

1. Start a tunnel on a used port
2. Apply the proposed fix

**Checked results**

- ✅ port conflict diagnosed + fix applied after confirm
- ✅ tunnel restarted on the free port and works

![TC-191: Tunnel Doctor: port in use -> Apply fix](images/tc-191.webp)

## TC-192 PuTTY session: -L, -D (SOCKS5), -R tunnels carry real traffic

**✅ Passed** · 3.1 s

**Steps**

1. Open an imported PuTTY session with three forwards
2. Send traffic through each

**Checked results**

- ✅ password asked in the terminal for the imported PuTTY session; connected to real sshd
- ✅ PuTTY: 3 tunnels started with the tab
- ✅ PuTTY: -L 56827 -> web server through SSH
- ✅ PuTTY: -D 51407 SOCKS5 CONNECT -> web server
- ✅ PuTTY: -R 54383 on the SSH server -> back to this PC
- ✅ PuTTY: live connection counters (each tunnel used once)
- ✅ PuTTY: Tunnels panel lists them under 'Running inside tabs'
- ✅ PuTTY: status bar shows 3 tunnel(s)

![TC-192: PuTTY session: -L, -D (SOCKS5), -R tunnels carry real traffic](images/tc-192.webp)

## TC-193 Change Settings on an open tab: add and remove a forward live

**✅ Passed** · 4.2 s

**Steps**

1. Open Change Settings
2. Add a forward
3. Remove it

**Checked results**

- ✅ Tunnels page marks the forwards running on this connection
- ✅ Check tunnels: L forwards verified through the server, D and R listed
- ✅ Apply started L52789 on the open connection (real traffic)
- ✅ the change was saved to the session
- ✅ Remove + Apply stopped it again

![TC-193: Change Settings on an open tab: add and remove a forward live](images/tc-193.webp)

## TC-194 SuperPuTTY session using a PuTTY saved session: same tunnels work

**✅ Passed** · 5.1 s

**Steps**

1. Open a SuperPuTTY session that loads a PuTTY session
2. Send traffic

**Checked results**

- ✅ closing the tab stops its tunnels (port freed)
- ✅ SuperPuTTY session connected
- ✅ SuperPuTTY (via PuTTY session): 3 tunnels started with the tab
- ✅ SuperPuTTY (via PuTTY session): -L 56827 -> web server through SSH
- ✅ SuperPuTTY (via PuTTY session): -D 51407 SOCKS5 CONNECT -> web server
- ✅ SuperPuTTY (via PuTTY session): -R 54383 on the SSH server -> back to this PC
- ✅ SuperPuTTY (via PuTTY session): live connection counters (each tunnel used once)
- ✅ SuperPuTTY (via PuTTY session): Tunnels panel lists them under 'Running inside tabs'
- ✅ SuperPuTTY (via PuTTY session): status bar shows 3 tunnel(s)

![TC-194: SuperPuTTY session using a PuTTY saved session: same tunnels work](images/tc-194.webp)

## TC-195 SuperPuTTY ExtraArgs (-L -D -R) tunnels carry real traffic

**✅ Passed** · 3.1 s

**Steps**

1. Open a session with -L, -D and -R in ExtraArgs
2. Send traffic

**Checked results**

- ✅ SuperPuTTY ExtraArgs session connected
- ✅ ExtraArgs: 3 tunnels started with the tab
- ✅ ExtraArgs: -L 48793 -> web server through SSH
- ✅ ExtraArgs: -D 56595 SOCKS5 CONNECT -> web server
- ✅ ExtraArgs: -R 42957 on the SSH server -> back to this PC
- ✅ ExtraArgs: live connection counters (each tunnel used once)
- ✅ ExtraArgs: Tunnels panel lists them under 'Running inside tabs'
- ✅ ExtraArgs: status bar shows 3 tunnel(s)

![TC-195: SuperPuTTY ExtraArgs (-L -D -R) tunnels carry real traffic](images/tc-195.webp)

## TC-196 PuTTY session on hardened sshd: refused forward reported + Tunnel Doctor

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

![TC-196: PuTTY session on hardened sshd: refused forward reported + Tunnel Doctor](images/tc-196.webp)

## TC-197 Saved tunnel (Tunnels panel) using an imported PuTTY session

**✅ Passed** · 2.8 s

**Steps**

1. Create a tunnel through an imported session
2. Send traffic

**Checked results**

- ✅ password saved at first connect is reused (no prompt)
- ✅ saved tunnel on an imported session (own SSH connection) works

![TC-197: Saved tunnel (Tunnels panel) using an imported PuTTY session](images/tc-197.webp)

## TC-198 Tunnel overview after all imports

**✅ Passed** · 0.6 s

**Steps**

1. Look at all tunnels after the imports

**Checked results**

- ✅ overview: saved + per-tab tunnels visible

![TC-198: Tunnel overview after all imports](images/tc-198.webp)

## TC-199 A whole SuperPuTTY setup comes in

**✅ Passed** · 1.6 s

**Steps**

1. Choose File > Import
2. Select Sessions.XML with more than 170 sessions and a PuTTY .reg file
3. Import the same files again

**Checked results**

- ✅ all 173 sessions come in, also those with a name that is used in another folder
- ✅ the PuTTY saved sessions come in, Default Settings does not
- ✅ this takes a moment, not minutes (0.1 s)
- ✅ the same files again add nothing
- ✅ a password in the options is not kept in the notes

![TC-199: A whole SuperPuTTY setup comes in](images/tc-199.webp)

## TC-200 Every session of the export connects to its own server

**✅ Passed** · 20.0 s

**Steps**

1. Open every session
2. Type the user name where it is asked, and the password
3. Compare the server and the user

**Checked results**

- ✅ each of the 156 sessions reaches its own server, as the right user
- ✅ sessions without a user name ask for it (75 times)
- ✅ "user@host" in the host field is taken apart
- ✅ slowest sign-in 0.8 s, all of them in 20 s

![TC-200: Every session of the export connects to its own server](images/tc-200.webp)

## TC-201 Tunnels in ExtraArgs carry data

**✅ Passed** · 4.6 s

**Steps**

1. Open the sessions with -L and -D, alone and combined
2. Copy 8 MB through each
3. Close the tab
4. Look whether the ports are free

**Checked results**

- ✅ way in 1: connected, 1 forwards run
- ✅ way in 1: -L 48387 leads to the right place, 8 MB arrive unchanged
- ✅ way in 1: the ports are free again when the tab is closed
- ✅ way in 2: connected, 2 forwards run
- ✅ way in 2: -L 51365 leads to the right place, 8 MB arrive unchanged
- ✅ way in 2: -D 59715 leads to the right place, 8 MB arrive unchanged
- ✅ way in 2: the ports are free again when the tab is closed
- ✅ way in 3: connected, 3 forwards run
- ✅ way in 3: -L 42865 leads to the right place, 8 MB arrive unchanged
- ✅ way in 3: -D 45951 leads to the right place, 8 MB arrive unchanged
- ✅ way in 3: -L 60561 leads to the right place, 8 MB arrive unchanged
- ✅ way in 3: the ports are free again when the tab is closed
- ✅ way in 4: connected, 4 forwards run
- ✅ way in 4: -L 33189 leads to the right place, 8 MB arrive unchanged
- ✅ way in 4: -D 51595 leads to the right place, 8 MB arrive unchanged
- ✅ way in 4: -L 37135 leads to the right place, 8 MB arrive unchanged
- ✅ way in 4: -L 39801 leads to the right place, 8 MB arrive unchanged
- ✅ way in 4: the ports are free again when the tab is closed
- ✅ way in 5: connected, 3 forwards run
- ✅ way in 5: -L 49269 leads to the SSH server behind it
- ✅ way in 5: -L 49097 leads to the SSH server behind it
- ✅ way in 5: -D 45393 leads to the right place, 8 MB arrive unchanged
- ✅ way in 5: the ports are free again when the tab is closed

![TC-201: Tunnels in ExtraArgs carry data](images/tc-201.webp)

## TC-202 A tab with tunnels on a dead line

**✅ Passed** · 4.4 s

**Steps**

1. Open a session with 7 forwards
2. Cut the line without a word
3. Paste 3 MB
4. Close the tab
5. Use another tab meanwhile

**Checked results**

- ✅ seven forwards, one of them on the server
- ✅ the tab closes, although the server never answers
- ✅ nothing of it goes on behind the scenes
- ✅ the other tabs go on meanwhile, also after a paste of 3 MB into the dead one (longest pause 0.29 s)

![TC-202: A tab with tunnels on a dead line](images/tc-202.webp)

## TC-203 Sessions behind the tunnel of another session

**✅ Passed** · 6.1 s

**Steps**

1. Open sessions on localhost whose tunnel belongs to another session
2. Open one that points into a SOCKS port
3. Open one whose port nobody forwards

**Checked results**

- ✅ 'till by tunnel': opens 'way in 5' first and lands on the server behind it
- ✅ 'stock by tunnel': uses the tab that is open and lands on the server behind it
- ✅ 'office by saved session': opens 'office way in' first and lands on the server behind it
- ✅ a session that points into a SOCKS port: says why this cannot work and what to change
- ✅ the same while that SOCKS port is open
- ✅ a port that no session forwards: says so, with the forward that is missing

![TC-203: Sessions behind the tunnel of another session](images/tc-203.webp)

## TC-204 Every PuTTY setting is taken over

**✅ Passed** · 0.4 s

**Steps**

1. Import a saved session with every setting changed, and one with none changed
2. Compare each field
3. Open the settings window

**Checked results**

- ✅ Compression = 1 becomes compression
- ✅ TCPNoDelay = 0 becomes tcp_nodelay
- ✅ BackspaceIsDelete = 0 becomes backspace
- ✅ CloseOnExit = 2 becomes close_on_exit
- ✅ WarnOnClose = 0 becomes confirm_close
- ✅ WinTitle = 'Till system' becomes window_title
- ✅ LFImpliesCR = 1 becomes convert_eol
- ✅ LocalEcho = 1 becomes local_echo
- ✅ LineCodePage = 'ISO-8859-1:1998 (Latin-1, West Europe)' becomes encoding
- ✅ Environment = 'DVS_SHOP=till\\\\,7,LC_DVS=two' becomes env
- ✅ CurType = 1 becomes cursor_style
- ✅ BlinkCur = 1 becomes cursor_blink
- ✅ Beep = 2 becomes bell
- ✅ ScrollbackLines = 250000 becomes scrollback
- ✅ LogType = 1 becomes log_session
- ✅ TerminalType = 'xterm-color' becomes term_type
- ✅ PingIntervalSecs = 45 becomes keepalive
- ✅ X11Forward = 1 becomes x11
- ✅ X11Display = 'localhost:4' becomes x11_display
- ✅ AgentFwd = 1 becomes agent_forward
- ✅ RemoteCommand = 'echo READY_FOR_SALE' becomes startup_commands
- ✅ LocalPortAcceptAll = 1 becomes local_accept_all
- ✅ ports accept other hosts, also a forward from the command line
- ✅ one port in both places: the command line wins, as in PuTTY
- ✅ a saved session with nothing changed leaves the general settings of DVSynq in charge
- ✅ the settings window shows them

![TC-204: Every PuTTY setting is taken over](images/tc-204.webp)

## TC-205 Every PuTTY setting does what it says

**✅ Passed** · 5.0 s

**Steps**

1. Open that session
2. Check compression, keepalive, title, remote command, variables, character set, Backspace, cursor, log, forwards, closing

**Checked results**

- ✅ compression is on, both ways
- ✅ Nagle's algorithm is left on
- ✅ a keepalive every 45 s
- ✅ the tab has PuTTY's window title
- ✅ the remote command ran
- ✅ environment variables arrive, with a comma in the value
- ✅ text of a Latin-1 server is read right
- ✅ Backspace sends Control-H
- ✅ cursor, blinking, lines kept and line ends of the terminal
- ✅ the session is written to a log file
- ✅ forwards run, open for other hosts
- ✅ "Close window on exit: Always": the tab goes when the shell ends
- ✅ "Warn before closing window" is off: no question

![TC-205: Every PuTTY setting does what it says](images/tc-205.webp)

## TC-206 Sessions only for tunnels

**✅ Passed** · 6.1 s

**Steps**

1. Open a session of an account that has no shell
2. Send traffic
3. Do the same with -N
4. Cut the connection

**Checked results**

- ✅ an account without a shell stays connected
- ✅ its tunnel carries data
- ✅ typing there does no harm
- ✅ the same with -N and -C in ExtraArgs
- ✅ a lost connection is noticed, although there is no terminal
- ✅ the choice is in the settings window, ticked
- ✅ and can be changed
- ✅ without it the server ends the session at once

![TC-206: Sessions only for tunnels](images/tc-206.webp)

## TC-207 Serial lines

**✅ Passed** · 3.5 s

**Steps**

1. Import a serial session from SuperPuTTY and one from PuTTY
2. Open them on a real pair of lines
3. Compare speed, bits, parity, flow control
4. Send text both ways

**Checked results**

- ✅ scale: line and speed
- ✅ scale: 7 data bits, even parity, 2 stop bits, XON/XOFF
- ✅ scale: text goes both ways
- ✅ scale by registry: line and speed
- ✅ scale by registry: 7 data bits, odd parity, 2 stop bits, XON/XOFF
- ✅ scale by registry: text goes both ways
- ✅ flow control is in the settings window
- ✅ and is kept

![TC-207: Serial lines](images/tc-207.webp)

## TC-208 A character set that is not in the list

**✅ Passed** · 1.2 s

**Steps**

1. Save a session with a character set that is not in the list

**Checked results**

- ✅ a character set that is not in the list survives Save

![TC-208: A character set that is not in the list](images/tc-208.webp)

## TC-209 -L, -D (by IP and by name) and -R carry real traffic

**✅ Passed** · 0.6 s

**Steps**

1. Open a gateway with local, dynamic and remote forwards
2. Send traffic by address and by name

**Checked results**

- ✅ gateway connected with its three forwards running
- ✅ -L 39653 -> web server through SSH
- ✅ -D 46003 SOCKS5 by IP
- ✅ -D SOCKS5 by host name (resolved on the server side)
- ✅ -D to a closed port: SOCKS error returned, listener stays up
- ✅ -R 33817: the server reaches back to this PC

## TC-210 Data integrity (32 MB) and 30 parallel connections

**✅ Passed** · 4.4 s

**Steps**

1. Copy 32 MB through a tunnel
2. Open 30 connections at once
3. Compare checksums

**Checked results**

- ✅ 32 MB through -L: SHA-256 identical (32.0 MB/s)
- ✅ 32 MB through -D SOCKS5: SHA-256 identical
- ✅ 30 parallel connections through -L all answered correctly
- ✅ 30 parallel SOCKS5 connections all answered correctly
- ✅ connection counters count every use

## TC-211 Session behind another session's SOCKS tunnel (gateway opened first automatically)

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

## TC-212 Missing proxy provider is explained

**✅ Passed** · 3.1 s

**Steps**

1. Open a session whose proxy nobody provides

**Checked results**

- ✅ proxy port nobody provides: clear message naming the missing forward, no hang

## TC-213 HTTP CONNECT proxy

**✅ Passed** · 0.5 s

**Steps**

1. Connect through an HTTP proxy

**Checked results**

- ✅ connected through an HTTP CONNECT proxy
- ✅ -L of a proxied session works

## TC-214 Jump host carries the target's forwards

**✅ Passed** · 0.4 s

**Steps**

1. Connect through a jump host
2. Use the target's forwards

**Checked results**

- ✅ connected through the jump host (shared gateway connection)
- ✅ -L of the target behind the jump host works

## TC-215 Forwards over a key-only server with a PuTTY .ppk key (EC2 style)

**✅ Passed** · 0.5 s

**Steps**

1. Connect with a .ppk key
2. Send traffic through the forwards

**Checked results**

- ✅ key-only server with a .ppk key: connected, three forwards running
- ✅ -L over the .ppk session
- ✅ -D over the .ppk session
- ✅ -R over the .ppk session

## TC-216 Forwarding refused by the server is reported

**✅ Passed** · 1.5 s

**Steps**

1. Ask for a forward that the server refuses

**Checked results**

- ✅ server with AllowTcpForwarding no: Check tunnels marks the -L failed with the reason
- ✅ the shell session itself stays usable

## TC-217 Busy local port: reported, the other forwards still start

**✅ Passed** · 0.5 s

**Steps**

1. Occupy one of the ports
2. Connect

**Checked results**

- ✅ busy local port: '1 of 2 port forwards not started' with the reason
- ✅ the other forward still runs

## TC-218 Saved tunnels: free port pick, stop and restart

**✅ Passed** · 1.0 s

**Steps**

1. Create a tunnel on a free port
2. Stop it
3. Start it again

**Checked results**

- ✅ saved tunnel with port 0 picks a free port and keeps it
- ✅ saved tunnel carries traffic
- ✅ stop frees the port
- ✅ start again on the same port works

## TC-219 Change Settings adds and removes a forward live

**✅ Passed** · 0.5 s

**Steps**

1. Add and remove a forward on an open session

**Checked results**

- ✅ Change Settings: a new -L starts on the open tab
- ✅ Change Settings: removing it stops it and frees the port

## TC-220 Reconnect restarts every forward

**✅ Passed** · 0.3 s

**Steps**

1. Reconnect
2. Send traffic through every forward

**Checked results**

- ✅ reconnect: new connection, forwards restarted
- ✅ -L works after reconnect
- ✅ -D works after reconnect
- ✅ -R works after reconnect

## TC-221 IPv6 loopback listener

**➖ Skipped** · 0.0 s

**Steps**

1. Listen on ::1
2. Connect to it

**Checked results**

- Not run on this machine: needs something this machine does not have

## TC-222 Closing tabs frees all ports (local and on the server)

**✅ Passed** · 0.3 s

**Steps**

1. Close the tabs
2. Check the ports here and on the server

**Checked results**

- ✅ closing the tabs frees every local forward port
- ✅ the server-side -R listener is gone too

## TC-223 Open session: forwards list, Check tunnels now, delete a tunnel, export

**✅ Passed** · 11.0 s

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

![TC-223: Open session: forwards list, Check tunnels now, delete a tunnel, export](images/tc-223.webp)
