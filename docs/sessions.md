# Sessions

## Connect to a host

Type an address in the box at the top (**Ctrl+T**) and press Enter. The second line, **Connect and save**, keeps it as a session.

For a saved session, type a part of its name, or its first letters: `lw1` finds `lon-web-01`. **→** changes it, opens its tunnels or copies it as an ssh command. The name of a folder offers to connect to all its sessions. See [the box at the top](getting-started.md#the-box-at-the-top).

| Address | Opens |
|---|---|
| `user@host` or `user@host:2222` | SSH |
| `ssh -p 2222 user@host` | SSH. The options `-p`, `-l` and `-i` work |
| `telnet://host:23` | Telnet (not encrypted) |
| `raw://host:7000` | A raw TCP connection |
| `serial://COM3@115200` | A serial port |
| `local://` | A shell on this PC |

If the session has no user name, the terminal asks `login as:`, as PuTTY does. A wrong password can be tried again, up to three times. **Ctrl+C** cancels, and Enter on a closed tab reconnects.

### Second factor

Some servers ask more than a password, for example a code from your phone. Each question appears in the terminal, as in PuTTY. A saved password answers only the question for the password. A key followed by a code works the same way, and so does a password that has expired and must be changed.

A jump host asks for its own password under its own name.

### The key of a server

Each server has a key that proves which server it is. DVSynq saves it on the first connection.

![A changed server key: the old and the new key, and what to type](images/server-key.webp)

| | |
|---|---|
| **New server** | DVSynq shows its key in the terminal. For a production system it asks first. **Settings → General → New servers** can ask for every server, as PuTTY does. |
| **The key has changed** | DVSynq stops before your password is sent. Ask the owner of the server. Type `replace` only if the change is expected. |

## The session tree

![Session tree with a card showing the address, user, proxy and notes of a session](images/session-tree.webp)

- Folders start closed. Type in **Filter sessions** to open every folder with a match.
- Point at a session to see its address. After a moment a card shows the user, proxy, tunnels and notes.
- A green bar marks sessions that are open.
- The icon shows what it is: a database, a cluster, a gateway, a web server. DVSynq finds it from the protocol and the name. **Right-click → Icon…** chooses another one, for folders too. **Automatic** goes back.
- **Right-click → Pin to the top** shows a session above the tree as well. **Unpin** removes it there.
- Right-click a session to connect, edit, duplicate, move or delete it, open it in PuTTY or WinSCP, or copy it as an `ssh` command.
![The right-click menu of a session](images/session-menu.webp)

![Choose the icon of a session](images/icon-picker.webp)

- **Settings → General → Always show host/IP in the session tree** keeps the addresses visible.

## Save and change a session

**Ctrl+N** creates a session. Use `/` in the folder name for subfolders, for example `Shop/London`. To change one, right-click it and choose **Change Settings**, or press **Ctrl+Shift+O** in an open tab. The pages follow PuTTY's names.

![Change Settings, Session page](images/session-settings.webp)

| Page | Settings |
|---|---|
| **Session** | Host, port, connection type, tab colour, whether it is a [production system](devops-tools.md#production-guard), notes, and the list of saved sessions |
| **Logging** | Write the session to a file |
| **Terminal, Keyboard, Bell, Features** | Backspace key, bell and terminal behaviour |
| **Window, Appearance, Colours** | Size, lines of scrollback, font, cursor and colours of this session |
| **Connection, Data** | Keepalive, automatic reconnect, user name, terminal type, environment variables |
| **Proxy** | SOCKS 4 and 5, HTTP, Telnet, a local command, or a jump host |
| **SSH** | Key exchange, host keys, authentication, X11 and [tunnels](tunnels.md) |
| **Automation** | Commands to run after login, and answers to login prompts |

In an open tab, **Apply** changes fonts, colours and tunnels immediately. Other changes take effect at the next connection.

## Import from another program

Choose **File → Import sessions**, or press **Ctrl+Shift+I**.

![The import window](images/import.webp)

| Source | What is imported |
|---|---|
| **PuTTY** | Saved sessions from this PC or a `.reg` file, with port forwards, keys, proxy and the settings [listed below](#settings-of-putty-and-superputty) |
| **SuperPuTTY** | `Sessions.XML` with its folders. Sessions keep the tunnels, the key and the settings of the PuTTY session they load. |
| **MobaXterm** | `.mxtsessions` or `MobaXterm.ini` |
| **SecureCRT** | The Sessions folder, or a ZIP of it |
| **OpenSSH** | `~/.ssh/config`, including forwards and `ProxyJump` |

A session from a file can start a program on your PC, such as a proxy command. DVSynq shows the program and asks before it starts it for the first time.

You can choose several files at once. Import your PuTTY and SuperPuTTY files together so that they are linked.

### Settings of PuTTY and SuperPuTTY

PuTTY saves every setting, also those you never touched. DVSynq takes over what differs from PuTTY's own default. Everything else follows the settings of DVSynq.

| Page in PuTTY | Taken over |
|---|---|
| Session | Host, port, type, serial line and speed, close window on exit |
| Logging | Session output goes to a log file |
| Terminal, Keyboard, Bell | Implicit CR in every LF, local echo, the Backspace key, style of the bell |
| Window, Behaviour, Appearance | Lines of scrollback (more than 100,000), window title, warn before closing, shape and blinking of the cursor |
| Translation | Remote character set |
| Connection, Data, Proxy | Keepalives, Nagle's algorithm, user name, terminal type, environment variables, every type of proxy |
| SSH, Auth, X11, Tunnels | Remote command, compression, *Don't start a shell or command at all*, key file, agent forwarding, X11 and its display, all forwards |
| Serial | Data bits, stop bits, parity, flow control |

From **ExtraArgs** of SuperPuTTY: `-L -R -D -l -i -A -X -C -N -load -proxycmd -sercfg -sessionlog`. When the saved session and ExtraArgs use the same local port, ExtraArgs win, as in PuTTY.

Not taken over, on purpose:

- **Size of the window, fonts and colours.** The terminal fills its tab, and themes give the colours. Change them in the session window.
- **Passwords** (`-pw`). DVSynq asks for the password and can save it encrypted.
- **Lists of ciphers and key types.** DVSynq offers the strongest that both sides know.

Sessions that you imported with an earlier version get these settings the next time you open them, if PuTTY is on this PC. What you changed in DVSynq stays, and a tunnel that you removed does not come back.

### Sessions that need another session

A session on `localhost` usually goes through the tunnel of another one. DVSynq finds the session with that forward, also among PuTTY's saved sessions, opens it first and waits for the port. When there is none, the terminal says which forward is missing. A SOCKS port (`-D`) is not a way to a server: give the session the real address and that port as its proxy.

## Keys and cloud servers

DVSynq reads PuTTY `.ppk` (versions 2 and 3), OpenSSH and `.pem` keys directly. RSA, Ed25519 and ECDSA are supported, with or without a passphrase.

![The Auth page with a key file and the Import key button](images/session-key.webp)

To connect to a cloud server such as AWS EC2:

1. Create a session with the public address of the server and port 22.
2. In **Connection → Data**, enter the user of the image:

   | Image | User |
   |---|---|
   | Amazon Linux, RHEL | `ec2-user` |
   | Ubuntu | `ubuntu` |
   | Debian | `admin` |

3. In **SSH → Auth**, choose **Import key** and select the `.pem` or `.ppk`. DVSynq copies it to its data folder and shows its fingerprint. You can also type the path of a key that stays where it is.
4. Choose **Open**.

If the server accepts only keys and none is set, DVSynq says so instead of asking for a password. If the key is refused, check the user name first.

## Shared credentials

**File → Credential vault** stores a user name with a password or key as an *identity*. Point several sessions to one identity and you change the password in one place. Passwords are encrypted with Windows DPAPI for your Windows account.

![The credential vault with two identities](images/vault.webp)

## Back up and move to another PC

**File → Export configuration** (**Ctrl+Shift+X**) writes one file to your Downloads folder.

![The export window](images/export.webp)

- Passwords and API keys are left out unless you select them and set a passphrase. They are then encrypted with it.
- Host names, notes and startup commands stay readable in the file, so store it safely.
- The same window can export only the sessions, or an OpenSSH config.

On the other PC, choose **File → Import sessions** and select the file under **DVSynq configuration**:

| Choice | Result |
|---|---|
| **Merge** | Keeps your sessions and updates those with the same folder and name |
| **Replace** | Makes the configuration identical to the file |

Some things are never taken over from a file. The import lists them, and you can set them yourself:

- the paths of PuTTY and WinSCP, and commands that get a token
- settings that would weaken a protection, such as the production guard or masking
- a new address for an AI service that has a saved key
- your saved password, when the file gives a session another address

Your current configuration is saved to `%APPDATA%\DVSynq\backups` before every import. To undo an import, import that file with **Replace**.
