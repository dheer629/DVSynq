[DVSynq AI](../../../README.md) / [Validation](README.md) / SSH forwarding and imports

# SSH forwarding and imports

**11 scenarios passed · 59 checks passed · v1.1.26**

A PuTTY session opened local, dynamic and reverse forwards. Each carried traffic to a web server. A second SSH daemon accepted a shell but refused forwarding. Tunnel Doctor identified the server setting behind that refusal.

[Tunnel Doctor](tunnels/S08a.png)

Linked scenarios include the original capture. Other rows retain the recorded checks. Each row lists what the test verified. Some captures show the final workspace after a dialog closed. For console and background checks the suite also uses rendered result sheets.

| Run | Scenario and image | Verified output |
|:---|:---|:---|
| S01 | [Import SuperPuTTY Sessions.XML + PuTTY .reg together (Tools -&gt; Import)](tunnels/S01.png) | ✓ Sessions.XML imported (3 SuperPuTTY sessions)<br>✓ putty_sessions.reg (UTF-16 reg export) imported, Default Settings skipped<br>✓ SuperPuTTY session linked to its PuTTY session (file order XML -&gt; REG)<br>✓ serial session shown as COM3 @ 9600<br>✓ results table lists every session with its tunnels |
| S02 | [Imported fields mapped correctly (folders, ports, forwards, keepalive, proxy, serial)](tunnels/S02.png) | ✓ PuTTY: name URL-decoded, user@host split, port, folder<br>✓ PuTTY PortForwardings -&gt; L, D (4D), R tunnels<br>✓ PuTTY keepalive (PingIntervalSecs) and terminal type<br>✓ PuTTY SSH proxy (ProxyMethod 6) -&gt; DVSynq jump host<br>✓ PuTTY serial session<br>✓ SuperPuTTY folder tree kept (PROD/ALPHA)<br>✓ SuperPuTTY PuttySession inherits the PuTTY tunnels + keepalive<br>✓ SuperPuTTY ExtraArgs -L / -D / -R / -A parsed<br>✓ SuperPuTTY telnet session<br>✓ session tree starts with every folder collapsed<br>✓ session tree shows PROD/ALPHA&#124;BRAVO&#124;DELTA and PuTTY folders |
| S03 | [Session editor shows the imported tunnels](tunnels/S03.png) | ✓ PuTTY-style Tunnels page lists the inherited forwards<br>✓ settings window has the PuTTY categories |
| S04 | [PuTTY session: -L, -D (SOCKS5), -R tunnels carry real traffic](tunnels/S04.png) | ✓ password asked in the terminal for the imported PuTTY session; connected to real sshd<br>✓ PuTTY: 3 tunnels started with the tab<br>✓ PuTTY: -L 46737 -&gt; web server through SSH<br>✓ PuTTY: -D 51079 SOCKS5 CONNECT -&gt; web server<br>✓ PuTTY: -R 36071 on the SSH server -&gt; back to this PC<br>✓ PuTTY: live connection counters (each tunnel used once)<br>✓ PuTTY: Tunnels panel lists them under 'Running inside tabs'<br>✓ PuTTY: status bar shows 3 tunnel(s) |
| S05 | [Change Settings on an open tab: add and remove a forward live](tunnels/S05.png) | ✓ Tunnels page marks the forwards running on this connection<br>✓ Check tunnels: L forwards verified through the server, D and R listed<br>✓ Apply started L41215 on the open connection (real traffic)<br>✓ the change was saved to the session<br>✓ Remove + Apply stopped it again |
| S06 | [SuperPuTTY session using a PuTTY saved session: same tunnels work](tunnels/S06.png) | ✓ closing the tab stops its tunnels (port freed)<br>✓ SuperPuTTY session connected<br>✓ SuperPuTTY (via PuTTY session): 3 tunnels started with the tab<br>✓ SuperPuTTY (via PuTTY session): -L 46737 -&gt; web server through SSH<br>✓ SuperPuTTY (via PuTTY session): -D 51079 SOCKS5 CONNECT -&gt; web server<br>✓ SuperPuTTY (via PuTTY session): -R 36071 on the SSH server -&gt; back to this PC<br>✓ SuperPuTTY (via PuTTY session): live connection counters (each tunnel used once)<br>✓ SuperPuTTY (via PuTTY session): Tunnels panel lists them under 'Running inside tabs'<br>✓ SuperPuTTY (via PuTTY session): status bar shows 3 tunnel(s) |
| S07 | [SuperPuTTY ExtraArgs (-L -D -R) tunnels carry real traffic](tunnels/S07.png) | ✓ SuperPuTTY ExtraArgs session connected<br>✓ ExtraArgs: 3 tunnels started with the tab<br>✓ ExtraArgs: -L 42867 -&gt; web server through SSH<br>✓ ExtraArgs: -D 44855 SOCKS5 CONNECT -&gt; web server<br>✓ ExtraArgs: -R 60659 on the SSH server -&gt; back to this PC<br>✓ ExtraArgs: live connection counters (each tunnel used once)<br>✓ ExtraArgs: Tunnels panel lists them under 'Running inside tabs'<br>✓ ExtraArgs: status bar shows 3 tunnel(s) |
| S08 | [PuTTY session on hardened sshd: refused forward reported + Tunnel Doctor](tunnels/S08.png) | ✓ hardened sshd session connects (shell works)<br>✓ forward refused by AllowTcpForwarding no is reported as a notification when used, not silent<br>✓ nothing is written into the shell session<br>✓ the tunnel shows the refusal as its error<br>✓ Tunnel Doctor opens and names AllowTcpForwarding as root cause<br>✓ Doctor offers a fix with an impact warning |
| S09 | [Saved tunnel (Tunnels panel) using an imported PuTTY session](tunnels/S09.png) | ✓ password saved at first connect is reused (no prompt)<br>✓ saved tunnel on an imported session (own SSH connection) works |
| S10 | [Export to OpenSSH config and re-import (round trip)](tunnels/S10.png) | ✓ OpenSSH export contains LocalForward / DynamicForward / RemoteForward<br>✓ re-import of exported config keeps the 3 forwards |
| S11 | [Tunnel overview after all imports](tunnels/S11.png) | ✓ overview: saved + per-tab tunnels visible |

[All suites](README.md) · [Current releases](https://github.com/dheer629/DSyncGPT/releases)
