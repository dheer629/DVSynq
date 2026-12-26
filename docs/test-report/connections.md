# Connections

[Test report](README.md) · 14 test cases

## TC-099 Connect (double-click) + logon actions + startup commands

**✅ Passed** · 1.2 s

**Steps**

1. Double-click a session with logon actions and startup commands

**Checked results**

- ✅ connected to real OpenSSH
- ✅ logon action (expect/send) ran
- ✅ startup command ran
- ✅ remote shell works (whoami = opsuser)

![TC-099: Connect (double-click) + logon actions + startup commands](images/tc-099.webp)

## TC-100 Quick connect user@host:port with password prompt

**✅ Passed** · 1.9 s

**Steps**

1. Type user@host:port in the quick connect box
2. Type the password in the terminal

**Checked results**

- ✅ password asked in the terminal (opsuser@127.0.0.1's password:)
- ✅ quick connect + password typed in the terminal -> connected
- ✅ the password is never shown

![TC-100: Quick connect user@host:port with password prompt](images/tc-100.webp)

## TC-101 Quick connect understands host, port and ssh command forms

**✅ Passed** · 1.4 s

**Steps**

1. Type user@host:port, "ssh user@host -p 2223" and "ssh -p 2224 user@host"

**Checked results**

- ✅ quick connect 'opsuser@127.0.0.1:2222'
- ✅ quick connect 'ssh opsuser@127.0.0.1 -p 2223'
- ✅ quick connect 'ssh -p 2224 opsuser@127.0.0.1'

![TC-101: Quick connect understands host, port and ssh command forms](images/tc-101.webp)

## TC-102 Telnet to a real telnet server

**✅ Passed** · 1.7 s

**Steps**

1. Connect to a telnet server
2. Run commands
3. Ask for the terminal type and the window size

**Checked results**

- ✅ connected to a real telnet server
- ✅ commands run and output returns
- ✅ terminal type is negotiated
- ✅ window size is negotiated

![TC-102: Telnet to a real telnet server](images/tc-102.webp)

## TC-103 Raw TCP connection with local echo

**✅ Passed** · 0.9 s

**Steps**

1. Connect to a raw TCP service with local echo
2. Type a line

**Checked results**

- ✅ banner of the raw service is shown
- ✅ typed bytes arrive unchanged
- ✅ local echo 'Force on' shows what is typed; the server sends no echo

![TC-103: Raw TCP connection with local echo](images/tc-103.webp)

## TC-104 Serial line (real pseudo-terminal pair)

**✅ Passed** · 0.9 s

**Steps**

1. Open a serial line at 9600 8N1
2. Exchange text with the device

**Checked results**

- ✅ serial line opened at 9600 8N1
- ✅ the device's output is shown
- ✅ typed text reaches the device

![TC-104: Serial line (real pseudo-terminal pair)](images/tc-104.webp)

## TC-105 Local shell

**✅ Passed** · 0.9 s

**Steps**

1. Open a local shell
2. Run a command

**Checked results**

- ✅ local shell runs on this PC
- ✅ quick connect 'local' is answered (opens a shell or explains)

![TC-105: Local shell](images/tc-105.webp)

## TC-106 RDP, VNC, PuTTY, WinSCP and folders open in their own programs (recorded start commands)

**✅ Passed** · 0.6 s

**Steps**

1. Open an RDP and a VNC session
2. Choose Open in PuTTY and Open in WinSCP
3. Open the data folder

**Checked results**

- ✅ started: xfreerdp /v:192.0.2.10:3390
- ✅ started: vncviewer 192.0.2.11::5901
- ✅ started: putty -ssh opsuser@127.0.0.1 -P 2222
- ✅ started: winscp sftp://opsuser@127.0.0.1:2222/
- ✅ started: xdg-open &lt;data folder>

![TC-106: RDP, VNC, PuTTY, WinSCP and folders open in their own programs (recorded start commands)](images/tc-106.webp)

## TC-107 SSH agent sign-in and agent forwarding

**✅ Passed** · 0.8 s

**Steps**

1. Load a key in the SSH agent
2. Connect with method Agent
3. List the forwarded key on the server

**Checked results**

- ✅ signed in with the key in the SSH agent, no password
- ✅ agent forwarding: the server can use the key

![TC-107: SSH agent sign-in and agent forwarding](images/tc-107.webp)

## TC-108 X11 forwarding with a real X server

**✅ Passed** · 10.9 s

**Steps**

1. Start an X server
2. Connect with X11 forwarding
3. Run an X program on the server

**Checked results**

- ✅ the server gets a DISPLAY
- ✅ a real X program on the server reaches the X server here

![TC-108: X11 forwarding with a real X server](images/tc-108.webp)

## TC-109 PuTTY .ppk keys and an EC2 .pem on a key-only server (EC2 style)

**✅ Passed** · 7.0 s

**Steps**

1. Import PuTTY .ppk keys and an EC2 .pem
2. Connect to a server that accepts keys only

**Checked results**

- ✅ PuTTY sessions with .ppk keys imported
- ✅ PublicKeyFile -> key file, user ec2-user, port 2225
- ✅ Ed25519 .ppk (v3): connected to the key-only server without any password
- ✅ logged in as ec2-user
- ✅ RSA .ppk (v2, older PuTTYgen): connected
- ✅ passphrase-protected .ppk: terminal asks 'Passphrase for the private key'
- ✅ correct passphrase: connected
- ✅ Import key… copies the .pem into DVSynq and fills the path; method switches to key
- ✅ session with the imported .pem: connected as ec2-user
- ✅ key-only server and no key: clear advice instead of a pointless password prompt

![TC-109: PuTTY .ppk keys and an EC2 .pem on a key-only server (EC2 style)](images/tc-109.webp)

## TC-110 Automatic reconnect after the server drops the connection

**✅ Passed** · 3.4 s

**Steps**

1. Switch on automatic reconnect
2. Kill the connection on the server

**Checked results**

- ✅ the drop is noticed
- ✅ DVSynq connects again by itself
- ✅ the new connection works

![TC-110: Automatic reconnect after the server drops the connection](images/tc-110.webp)

## TC-111 Duplicate tab + reconnect

**✅ Passed** · 5.2 s

**Steps**

1. Duplicate a tab
2. Reconnect it

**Checked results**

- ✅ duplicate tab opened + connected
- ✅ reconnect works

![TC-111: Duplicate tab + reconnect](images/tc-111.webp)

## TC-112 Commands stay pinned to the connection they were sent to

**✅ Passed** · 1.8 s

**Steps**

1. Prepare a command for a tab
2. Reconnect that tab
3. Send the command

**Checked results**

- ✅ reconnect gives the tab a new connection id
- ✅ a command addressed to the old connection is rejected

![TC-112: Commands stay pinned to the connection they were sent to](images/tc-112.webp)
