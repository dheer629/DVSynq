# Tunnels and proxies

[Test report](README.md) · 50 test cases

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

**✅ Passed** · 1.8 s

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

**✅ Passed** · 3.0 s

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
- ✅ PuTTY: -L 35415 -> web server through SSH
- ✅ PuTTY: -D 55497 SOCKS5 CONNECT -> web server
- ✅ PuTTY: -R 48257 on the SSH server -> back to this PC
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
- ✅ Apply started L32855 on the open connection (real traffic)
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
- ✅ SuperPuTTY (via PuTTY session): -L 35415 -> web server through SSH
- ✅ SuperPuTTY (via PuTTY session): -D 55497 SOCKS5 CONNECT -> web server
- ✅ SuperPuTTY (via PuTTY session): -R 48257 on the SSH server -> back to this PC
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
- ✅ ExtraArgs: -L 60617 -> web server through SSH
- ✅ ExtraArgs: -D 41873 SOCKS5 CONNECT -> web server
- ✅ ExtraArgs: -R 48927 on the SSH server -> back to this PC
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

**✅ Passed** · 3.0 s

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

## TC-199 Page Session: type, saved sessions, closing, colour, production

**✅ Passed** · 17.0 s

**Steps**

1. Choose each connection type
2. Load, save, delete and filter saved sessions
3. Set closing, colour, production and notes
4. Open and type exit

**Checked results**

- ✅ connection type serial
- ✅ connection type ssh
- ✅ telnet: port 23, and the right type is marked
- ✅ raw: port 23, and the right type is marked
- ✅ rdp: port 3389, and the right type is marked
- ✅ vnc: port 5900, and the right type is marked
- ✅ ssh: port 22, and the right type is marked
- ✅ the list has all 40 saved sessions
- ✅ the filter of the list
- ✅ Load fills the window with that session
- ✅ Save keeps the window open and stores the session
- ✅ Delete asks and removes it
- ✅ close on exit 'always', exit code 3: the tab goes
- ✅ close on exit 'clean', exit code 0: the tab goes
- ✅ close on exit 'clean', exit code 3: the tab stays
- ✅ close on exit 'never', exit code 0: the tab stays
- ✅ tab colour
- ✅ production: the red mark
- ✅ notes are kept
- ✅ both off again, in the open tab

![TC-199: Page Session: type, saved sessions, closing, colour, production](images/tc-199.webp)

## TC-200 Pages Logging and Terminal: log, line ends, highlighting, local echo

**✅ Passed** · 19.8 s

**Steps**

1. Set logging, line ends, highlighting and local echo
2. Type on SSH, Telnet and raw connections
3. Change them in the open tab

**Checked results**

- ✅ log all output: the file has it
- ✅ implicit CR in every LF off: the second line starts at column 3
- ✅ highlighting off
- ✅ implicit CR in every LF on: the second line starts at column 0
- ✅ highlighting on
- ✅ changed in the open tab: at once
- ✅ raw connection, local echo 'on': what I type is shown
- ✅ ... and sent
- ✅ raw connection, local echo 'off': what I type is not shown
- ✅ ... and sent
- ✅ raw connection, local echo 'auto': what I type is shown
- ✅ ... and sent
- ✅ telnet, auto: the server echoes, so nothing is doubled
- ✅ telnet, auto: the server does not echo, so DVSynq does

![TC-200: Pages Logging and Terminal: log, line ends, highlighting, local echo](images/tc-200.webp)

## TC-201 Pages Keyboard, Bell and Features

**✅ Passed** · 23.0 s

**Steps**

1. Set Backspace, the bell, bracketed paste and the title
2. Press Backspace, ring the bell, paste, let the server set the title

**Checked results**

- ✅ Backspace sends ^?
- ✅ changed in the open tab: at once
- ✅ Backspace sends ^H
- ✅ bell 'none'
- ✅ bell 'visual'
- ✅ bell 'sound'
- ✅ bell 'global setting'
- ✅ bracketed paste on: the marks are sent
- ✅ the server may not set the title
- ✅ bracketed paste disabled: the plain text
- ✅ the server may set the title

![TC-201: Pages Keyboard, Bell and Features](images/tc-201.webp)

## TC-202 Pages Window, Appearance, Behaviour and Colours

**✅ Passed** · 12.2 s

**Steps**

1. Set columns, rows, scrollback, title, font, cursor, colours and the warning
2. Open
3. Change them in the open tab
4. Press Ctrl+W

**Checked results**

- ✅ columns and rows: the server sees them
- ✅ window title
- ✅ lines of scrollback
- ✅ 0 × 0 in the open tab: it fits again, and the server knows
- ✅ only the columns set: the rows still fit
- ✅ another window title in the open tab
- ✅ no window title any more: the name of the session again
- ✅ font, size, cursor, blinking
- ✅ changed in the open tab: at once
- ✅ colour scheme of the session, and the global one again
- ✅ a very large font, as on a wall screen
- ✅ warn before closing 'on'
- ✅ warn before closing 'off'

![TC-202: Pages Window, Appearance, Behaviour and Colours](images/tc-202.webp)

## TC-203 Page Translation: every character set, both ways

**✅ Passed** · 21.4 s

**Steps**

1. Choose each character set
2. Print text and type text
3. Change it in the open tab

**Checked results**

- ✅ utf-8: shown right
- ✅ utf-8: typed right
- ✅ latin-1: shown right
- ✅ latin-1: typed right
- ✅ cp1252: shown right
- ✅ cp1252: typed right
- ✅ cp437: shown right
- ✅ cp437: typed right
- ✅ cp850: shown right
- ✅ cp850: typed right
- ✅ koi8-r: shown right
- ✅ koi8-r: typed right
- ✅ shift_jis: shown right
- ✅ shift_jis: typed right
- ✅ gb18030: shown right
- ✅ gb18030: typed right
- ✅ changed in the open tab: at once

![TC-203: Page Translation: every character set, both ways](images/tc-203.webp)

## TC-204 Page Selection: copy and paste with the mouse

**✅ Passed** · 6.9 s

**Steps**

1. Set copy on select and the right button
2. Double-click a word
3. Right-click, with and without Shift

**Checked results**

- ✅ copy on select 'on'
- ✅ right mouse button: pastes
- ✅ Shift and the right button: always the menu
- ✅ copy on select 'off'
- ✅ right mouse button: opens the menu

![TC-204: Page Selection: copy and paste with the mouse](images/tc-204.webp)

## TC-205 Pages Connection, Data, SSH, Auth and Automation

**✅ Passed** · 18.9 s

**Steps**

1. Set keepalives, Nagle, compression, reconnect, user, terminal type, variables, commands, logon actions, a password that is not saved
2. Open

**Checked results**

- ✅ Nagle's algorithm disabled
- ✅ keepalives every 7 s
- ✅ compression on
- ✅ Nagle's algorithm left on
- ✅ keepalives off
- ✅ compression off
- ✅ the same box on the page Behaviour follows
- ✅ reconnect automatically on
- ✅ the same box on the page Behaviour follows
- ✅ reconnect automatically off
- ✅ terminal type and environment variables
- ✅ no user name: it is asked
- ✅ logon actions, then the remote commands
- ✅ a password that is not to be saved works once and is not on the disk

![TC-205: Pages Connection, Data, SSH, Auth and Automation](images/tc-205.webp)

## TC-206 Page Proxy: every type, exceptions, test, jump host

**✅ Passed** · 18.9 s

**Steps**

1. Set SOCKS 4, SOCKS 5, HTTP, Telnet and a local command, with name and password
2. Exclude a host
3. Press Test proxy now with a right and a wrong password
4. Choose a jump host

**Checked results**

- ✅ socks4: through the proxy, with its user name
- ✅ socks4: the password is not in the settings of the tab
- ✅ socks5: through the proxy, with its user name
- ✅ socks5: the password is not in the settings of the tab
- ✅ http: through the proxy, with its user name
- ✅ http: the password is not in the settings of the tab
- ✅ telnet: through the proxy, with its user name
- ✅ telnet: the password is not in the settings of the tab
- ✅ excluded hosts go directly
- ✅ local command
- ✅ Test proxy now: works
- ✅ ... and says what is wrong
- ✅ SSH jump host: opened first, in its own tab, and used
- ✅ Connect this session first

![TC-206: Page Proxy: every type, exceptions, test, jump host](images/tc-206.webp)

## TC-207 Page Tunnels: add, move, remove, edit, other hosts, check

**✅ Passed** · 4.3 s

**Steps**

1. Add, move, remove and edit forwards
2. Type wrong ones
3. Open
4. Allow other hosts
5. Press Check tunnels now

**Checked results**

- ✅ Add: local, dynamic, remote
- ✅ a port twice, no number, no port in the destination: refused, with the reason
- ✅ ▲ moves it
- ✅ Remove
- ✅ a double click takes it back into the fields
- ✅ they carry data
- ✅ ports for other hosts, in the open tab: reached on another address of this PC
- ✅ Check tunnels now

![TC-207: Page Tunnels: add, move, remove, edit, other hosts, check](images/tc-207.webp)

## TC-208 Pages X11 and Local shell

**✅ Passed** · 11.7 s

**Steps**

1. Turn on X11 with another display
2. Start a program that uses it
3. Choose a local shell

**Checked results**

- ✅ X11: the server has a display
- ✅ a program there reaches the X display location set here
- ✅ off: no display
- ✅ local shell: the one that was chosen

![TC-208: Pages X11 and Local shell](images/tc-208.webp)

## TC-209 Change Settings, then Reconnect

**✅ Passed** · 4.0 s

**Steps**

1. Change terminal type, variables and compression in an open tab
2. Reconnect

**Checked results**

- ✅ the running connection goes on
- ✅ after Reconnect they are in force
- ✅ and in the saved session

![TC-209: Change Settings, then Reconnect](images/tc-209.webp)

## TC-210 Keys inside programs

**✅ Passed** · 21.1 s

**Steps**

1. Press 51 keys in a full-screen program, and 52 with Pass Ctrl and Alt keys to shell
2. Save with Ctrl+O in nano
3. Split the window with Ctrl+W in vim

**Checked results**

- ✅ in a full-screen program: all 51 keys reach the program, with the codes of xterm
- ✅ with 'Pass Ctrl and Alt keys to shell': all 52 keys reach the program, with the codes of xterm
- ✅ nano: Ctrl+O saves, Ctrl+X ends
- ✅ vim: Ctrl+W s splits the window, the tab stays open
- ✅ at the prompt Ctrl+W closes the tab, as before

![TC-210: Keys inside programs](images/tc-210.webp)

## TC-211 Session list: folders and names by keyboard

**✅ Passed** · 1.8 s

**Steps**

1. Open folders with the arrow keys
2. Type a name with spaces

**Checked results**

- ✅ the arrow keys open folders down to a session
- ✅ a name with spaces is found by typing it

![TC-211: Session list: folders and names by keyboard](images/tc-211.webp)

## TC-212 A whole SuperPuTTY setup comes in

**✅ Passed** · 1.7 s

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

![TC-212: A whole SuperPuTTY setup comes in](images/tc-212.webp)

## TC-213 Every session of the export connects to its own server

**✅ Passed** · 21.5 s

**Steps**

1. Open every session
2. Type the user name where it is asked, and the password
3. Compare the server and the user

**Checked results**

- ✅ each of the 156 sessions reaches its own server, as the right user
- ✅ sessions without a user name ask for it (75 times)
- ✅ "user@host" in the host field is taken apart
- ✅ slowest sign-in 0.8 s, all of them in 21 s

![TC-213: Every session of the export connects to its own server](images/tc-213.webp)

## TC-214 Tunnels in ExtraArgs carry data

**✅ Passed** · 5.0 s

**Steps**

1. Open the sessions with -L and -D, alone and combined
2. Copy 8 MB through each
3. Close the tab
4. Look whether the ports are free

**Checked results**

- ✅ way in 1: connected, 1 forwards run
- ✅ way in 1: -L 38031 leads to the right place, 8 MB arrive unchanged
- ✅ way in 1: the ports are free again when the tab is closed
- ✅ way in 2: connected, 2 forwards run
- ✅ way in 2: -L 56575 leads to the right place, 8 MB arrive unchanged
- ✅ way in 2: -D 49985 leads to the right place, 8 MB arrive unchanged
- ✅ way in 2: the ports are free again when the tab is closed
- ✅ way in 3: connected, 3 forwards run
- ✅ way in 3: -L 45313 leads to the right place, 8 MB arrive unchanged
- ✅ way in 3: -D 45815 leads to the right place, 8 MB arrive unchanged
- ✅ way in 3: -L 50231 leads to the right place, 8 MB arrive unchanged
- ✅ way in 3: the ports are free again when the tab is closed
- ✅ way in 4: connected, 4 forwards run
- ✅ way in 4: -L 40087 leads to the right place, 8 MB arrive unchanged
- ✅ way in 4: -D 46919 leads to the right place, 8 MB arrive unchanged
- ✅ way in 4: -L 60629 leads to the right place, 8 MB arrive unchanged
- ✅ way in 4: -L 53349 leads to the right place, 8 MB arrive unchanged
- ✅ way in 4: the ports are free again when the tab is closed
- ✅ way in 5: connected, 3 forwards run
- ✅ way in 5: -L 38433 leads to the SSH server behind it
- ✅ way in 5: -L 35117 leads to the SSH server behind it
- ✅ way in 5: -D 43611 leads to the right place, 8 MB arrive unchanged
- ✅ way in 5: the ports are free again when the tab is closed

![TC-214: Tunnels in ExtraArgs carry data](images/tc-214.webp)

## TC-215 A tab with tunnels on a dead line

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

![TC-215: A tab with tunnels on a dead line](images/tc-215.webp)

## TC-216 Sessions behind the tunnel of another session

**✅ Passed** · 6.3 s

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

![TC-216: Sessions behind the tunnel of another session](images/tc-216.webp)

## TC-217 Every PuTTY setting is taken over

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

![TC-217: Every PuTTY setting is taken over](images/tc-217.webp)

## TC-218 Every PuTTY setting does what it says

**✅ Passed** · 5.2 s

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

![TC-218: Every PuTTY setting does what it says](images/tc-218.webp)

## TC-219 Sessions only for tunnels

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

![TC-219: Sessions only for tunnels](images/tc-219.webp)

## TC-220 Serial lines

**✅ Passed** · 3.6 s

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

![TC-220: Serial lines](images/tc-220.webp)

## TC-221 A character set that is not in the list

**✅ Passed** · 1.2 s

**Steps**

1. Save a session with a character set that is not in the list

**Checked results**

- ✅ a character set that is not in the list survives Save

![TC-221: A character set that is not in the list](images/tc-221.webp)

## TC-222 -L, -D (by IP and by name) and -R carry real traffic

**✅ Passed** · 0.6 s

**Steps**

1. Open a gateway with local, dynamic and remote forwards
2. Send traffic by address and by name

**Checked results**

- ✅ gateway connected with its three forwards running
- ✅ -L 39601 -> web server through SSH
- ✅ -D 34089 SOCKS5 by IP
- ✅ -D SOCKS5 by host name (resolved on the server side)
- ✅ -D to a closed port: SOCKS error returned, listener stays up
- ✅ -R 44241: the server reaches back to this PC

## TC-223 Data integrity (32 MB) and 30 parallel connections

**✅ Passed** · 4.5 s

**Steps**

1. Copy 32 MB through a tunnel
2. Open 30 connections at once
3. Compare checksums

**Checked results**

- ✅ 32 MB through -L: SHA-256 identical (34.0 MB/s)
- ✅ 32 MB through -D SOCKS5: SHA-256 identical
- ✅ 30 parallel connections through -L all answered correctly
- ✅ 30 parallel SOCKS5 connections all answered correctly
- ✅ connection counters count every use

## TC-224 Session behind another session's SOCKS tunnel (gateway opened first automatically)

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

## TC-225 Missing proxy provider is explained

**✅ Passed** · 3.1 s

**Steps**

1. Open a session whose proxy nobody provides

**Checked results**

- ✅ proxy port nobody provides: clear message naming the missing forward, no hang

## TC-226 HTTP CONNECT proxy

**✅ Passed** · 0.5 s

**Steps**

1. Connect through an HTTP proxy

**Checked results**

- ✅ connected through an HTTP CONNECT proxy
- ✅ -L of a proxied session works

## TC-227 Jump host carries the target's forwards

**✅ Passed** · 0.4 s

**Steps**

1. Connect through a jump host
2. Use the target's forwards

**Checked results**

- ✅ connected through the jump host (shared gateway connection)
- ✅ -L of the target behind the jump host works

## TC-228 Forwards over a key-only server with a PuTTY .ppk key (EC2 style)

**✅ Passed** · 0.5 s

**Steps**

1. Connect with a .ppk key
2. Send traffic through the forwards

**Checked results**

- ✅ key-only server with a .ppk key: connected, three forwards running
- ✅ -L over the .ppk session
- ✅ -D over the .ppk session
- ✅ -R over the .ppk session

## TC-229 Forwarding refused by the server is reported

**✅ Passed** · 1.5 s

**Steps**

1. Ask for a forward that the server refuses

**Checked results**

- ✅ server with AllowTcpForwarding no: Check tunnels marks the -L failed with the reason
- ✅ the shell session itself stays usable

## TC-230 Busy local port: reported, the other forwards still start

**✅ Passed** · 0.6 s

**Steps**

1. Occupy one of the ports
2. Connect

**Checked results**

- ✅ busy local port: '1 of 2 port forwards not started' with the reason
- ✅ the other forward still runs

## TC-231 Saved tunnels: free port pick, stop and restart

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

## TC-232 Change Settings adds and removes a forward live

**✅ Passed** · 0.5 s

**Steps**

1. Add and remove a forward on an open session

**Checked results**

- ✅ Change Settings: a new -L starts on the open tab
- ✅ Change Settings: removing it stops it and frees the port

## TC-233 Reconnect restarts every forward

**✅ Passed** · 0.3 s

**Steps**

1. Reconnect
2. Send traffic through every forward

**Checked results**

- ✅ reconnect: new connection, forwards restarted
- ✅ -L works after reconnect
- ✅ -D works after reconnect
- ✅ -R works after reconnect

## TC-234 IPv6 loopback listener

**➖ Skipped** · 0.0 s

**Steps**

1. Listen on ::1
2. Connect to it

**Checked results**

- Not run on this machine: needs something this machine does not have

## TC-235 Closing tabs frees all ports (local and on the server)

**✅ Passed** · 0.3 s

**Steps**

1. Close the tabs
2. Check the ports here and on the server

**Checked results**

- ✅ closing the tabs frees every local forward port
- ✅ the server-side -R listener is gone too

## TC-236 Open session: forwards list, Check tunnels now, delete a tunnel, export

**✅ Passed** · 11.2 s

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

![TC-236: Open session: forwards list, Check tunnels now, delete a tunnel, export](images/tc-236.webp)
