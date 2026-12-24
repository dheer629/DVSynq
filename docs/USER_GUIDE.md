# DVSynq AI · Windows user guide

**Version 1.1.38** &nbsp; [Feature gallery: every scenario with screenshots](GALLERY.md) · [PDF for printing](https://github.com/dheer629/DVSynq/raw/refs/heads/main/docs/releases/DVSynq-User-Guide-1.1.38.pdf) · [Searchable offline ZIP](https://github.com/dheer629/DVSynq/raw/refs/heads/main/docs/releases/DVSynq-User-Guide-1.1.38.zip) · [Screenshot index](SCREENSHOTS.md) · [Windows release](https://github.com/dheer629/DVSynq/releases/latest) · [Repository](../README.md)

Open a local shell, manage remote sessions and investigate incidents from one workspace. AI is optional. For an offline copy, extract the ZIP and open **START-HERE.html**.

| Start with a task | Follow these steps |
|---|---|
| First session | [Install and upgrade](#1-install-and-upgrade) → [Your first five minutes](#your-first-five-minutes) → [Connect and import sessions](#3-connect-and-import-sessions) |
| Review output | [Read and format terminal output](#read-and-format-terminal-output) → [Find a line in scrollback](#find-a-line-in-scrollback) → [Find and replace text](#5-find-and-replace-text) |
| Investigate a restart | [Investigate a restarting pod](#investigate-a-restarting-pod) → [Safe diagnosis](#safe-diagnosis) → [Turn evidence into a handover](#turn-evidence-into-a-handover) |
| Configure AI | [Provider and credential reference](#provider-and-credential-reference) → [Verify a provider change](#verify-a-provider-change) → [Review every AI shell command](#review-every-ai-shell-command) · [Keep talking while Brain works](#keep-talking-while-brain-works) |

## Contents

Select a chapter or a section. Screenshots use lab data and include earlier releases where the workflow remains applicable. The [screenshot index](SCREENSHOTS.md) lists image versions, and the [feature gallery](GALLERY.md) shows every 1.1.31 scenario (1.1.32 to 1.1.38 add chat while a task runs, the certificate check, MOPs and cheat sheets in Memory, custom and local AI, company sign-in for custom AI, and PuTTY .ppk / EC2 .pem keys).

| Chapter | In this chapter |
|---|---|
| 1. [Install and upgrade](#1-install-and-upgrade) | [Your first five minutes](#your-first-five-minutes) |
| 2. [Navigate the window](#2-navigate-the-window) | [Find sessions in the tree](#find-sessions-in-the-tree) · [Choose the right panel](#choose-the-right-panel) · [Set up the quick-access toolbar](#set-up-the-quick-access-toolbar) |
| 3. [Connect and import sessions](#3-connect-and-import-sessions) | [Keys for cloud servers such as AWS EC2](#keys-for-cloud-servers-such-as-aws-ec2) · [Import](#import) · [Back up settings](#back-up-settings) · [Restore on another PC](#restore-on-another-pc) · [Configure a connection](#configure-a-connection) |
| 4. [Work with terminal tabs](#4-work-with-terminal-tabs) | [Current terminal, recipients and new output](#current-terminal-recipients-and-new-output) · [Record and review session logs](#record-and-review-session-logs) · [Identify and select targets](#identify-and-select-targets) · [Send or collect a command](#send-or-collect-a-command) · [Compare two sites](#compare-two-sites) · [Read and format terminal output](#read-and-format-terminal-output) · [Read a terminal snapshot](#read-a-terminal-snapshot) · [Find a line in scrollback](#find-a-line-in-scrollback) |
| 5. [Find and replace text](#5-find-and-replace-text) | [Filter, bookmark and transform](#filter-bookmark-and-transform) · [Test a regular expression](#test-a-regular-expression) · [Clean text in the workbench](#clean-text-in-the-workbench) · [Inspect token claims locally](#inspect-token-claims-locally) · [Inspect differences](#inspect-differences) |
| 6. [Transfer files](#6-transfer-files) | [Check an upload](#check-an-upload) · [Check the queue and protocol](#check-the-queue-and-protocol) · [Edit a remote text file](#edit-a-remote-text-file) |
| 7. [SSH tunnels and Tunnel Doctor](#7-ssh-tunnels-and-tunnel-doctor) | [Sessions that depend on another session's tunnel](#sessions-that-depend-on-another-sessions-tunnel) · [Choose a forwarding direction](#choose-a-forwarding-direction) · [Interpret a failed tunnel](#interpret-a-failed-tunnel) · [Check name resolution](#check-name-resolution) |
| 8. [Kubernetes health checks](#8-kubernetes-health-checks) | [Investigate a restarting pod](#investigate-a-restarting-pod) · [Read a Kubernetes CLI result](#read-a-kubernetes-cli-result) |
| 9. [Monitor hosts with Pulse](#9-monitor-hosts-with-pulse) | [Monitor from PowerShell](#monitor-from-powershell) |
| 10. [Set up DVSynq Brain](#10-set-up-dvsynq-brain) | [Sign in with Google for Gemini](#sign-in-with-google-for-gemini) · [Sign in with Microsoft for Azure](#sign-in-with-microsoft-for-azure) · [Provider and credential reference](#provider-and-credential-reference) · [Add a custom API or locally running AI](#add-a-custom-api-or-locally-running-ai) · [Verify a provider change](#verify-a-provider-change) · [Ask a question and check spelling](#ask-a-question-and-check-spelling) · [Check a proposal before approval](#check-a-proposal-before-approval) · [Review every AI shell command](#review-every-ai-shell-command) · [Attach evidence to a conversation](#attach-evidence-to-a-conversation) |
| 11. [Diagnose with Insight](#11-diagnose-with-insight) | [Safe diagnosis](#safe-diagnosis) · [Read an AI incident report](#read-an-ai-incident-report) · [Turn evidence into a handover](#turn-evidence-into-a-handover) |
| 12. [Search local knowledge](#12-search-local-knowledge) | [Verify an OCR result](#verify-an-ocr-result) · [Follow a citation to its source](#follow-a-citation-to-its-source) · [Reuse previous commands](#reuse-previous-commands) |
| 13. [Automate with Flow](#13-automate-with-flow) | [Run a local script example](#run-a-local-script-example) |
| 14. [Manage credentials in Vault](#14-manage-credentials-in-vault) | Create a reusable identity and assign it to a session. |
| 15. [Write a method of procedure](#15-write-a-method-of-procedure) | [Make a user cheat sheet](#make-a-user-cheat-sheet) |
| 16. [Arrange your workspace](#16-arrange-your-workspace) | [Save and reopen a layout](#save-and-reopen-a-layout) |
| 17. [Themes and accessibility](#17-themes-and-accessibility) | [Choose colors that stay readable](#choose-colors-that-stay-readable) |
| 18. [Command-line reference](#18-command-line-reference) | [CLI chat, history and backup](#cli-chat-history-and-backup) |
| 19. [Configuration and storage](#19-configuration-and-storage) | Console output for configuration and backup operations. |
| 20. [Windows keyboard shortcuts](#20-windows-keyboard-shortcuts) | [Additional shortcuts](#additional-shortcuts) |
| 21. [Troubleshooting](#21-troubleshooting) | Symptoms and recovery |
| 22. [Release verification](#22-release-verification) | A command-line connection check from the automated release suite. |

## 1. Install and upgrade

**Windows x64** · Save your work and close DheerTerm and DVSynq first. Setup can stop running copies. Download the package and SHA256SUMS.txt from the same release. Compare the full hash before launching.

| You have | Do this |
|---|---|
| `DVSynq-Setup-1.1.29.exe` (recommended) | Run it. No admin rights needed · it installs to `%LOCALAPPDATA%\Programs\DVSynq`, adds Start-menu and desktop shortcuts, and (tick **Add the dvsynq command to PATH**) installs the `dvsynq` command line. |
| `DVSynq-Windows-1.1.29.zip` (portable) | Unzip it and double-click `DVSynq\DVSynq.exe`. Nothing is installed. |
| `DVSynq-BuildKit-1.1.29.zip` (source + bundled Python) | Unzip it. `Build_EXE.bat` builds the app folder `dist\DVSynq\` (tests included) and `Run_DVSynq.bat` runs it. No Python install, venv, pip or internet is needed. |
| The app does not open | Start menu → **DVSynq AI (debug start - shows errors)**, or run `DVSynq_Debug.bat`. It shows every message and the start-up log. |

Download from the [v1.1.29 release](https://github.com/dheer629/DVSynq/releases/latest) and compare with `SHA256SUMS.txt`:

```powershell
Get-FileHash .\DVSynq-Setup-1.1.29.exe -Algorithm SHA256
```

**Verify installation** Start menu → *DVSynq AI self test*, or `DVSynq.exe --smoke` (exit code 0 = all checks pass).

**Upgrading from DheerTerm.** The installer replaces DheerTerm (same product id) and removes its old shortcuts. On first start DVSynq copies
`%APPDATA%\DheerTerm` to `%APPDATA%\DVSynq` - sessions, folders, vault identities, saved passwords, tunnels, snippets, macros, knowledge base,
conversations, logs and settings. The DheerTerm folder is left untouched, so you can roll back. A `MIGRATED_FROM.txt` file records the copy.

![The start screen before the first connection.](images/1.1.23/brand.jpg)

*Figure 01 · The start screen before the first connection.* [Full size](images/1.1.23/brand.jpg)

[Contents](#contents) · [Next](#your-first-five-minutes)

---

### Your first five minutes

1. Open DVSynq. Press **Ctrl+T**, enter `local://` and connect. You can use the terminal without configuring an AI provider.
2. In a Windows PowerShell tab, run the example below. If you use another shell, start PowerShell first with `powershell.exe`.
3. Select **Ctrl+F**, search for `worker`, then press **Esc**. Press **Ctrl+H** to edit a copy. Replace `pending` with `under review` and save the copy. The original line remains in scrollback.
4. Use **Ctrl+N** to save an SSH session named **ALPHA9** for an authorized lab host. Confirm the host independently before first use. The built-in SSH client remembers a new host key on first connection. Investigate a changed key with the administrator. Use **Ctrl+Tab** to return to your local shell.

```powershell
hostname
'service=api status=ready'
'service=worker status=pending'
'service=queue status=ready'
```

**Example names** · Substitute your own sessions, paths, context and namespace throughout. Linux commands assume a compatible remote shell. Search the keyboard guide with **Ctrl+/**.

![A connected session with the command bar below the terminal.](images/1.1.23/connect.jpg)

*Figure 02 · A connected session with the command bar below the terminal.* [Full size](images/1.1.23/connect.jpg)

[Previous](#1-install-and-upgrade) · [Contents](#contents) · [Next](#2-navigate-the-window)

---

## 2. Navigate the window

Start in **Connect** on the left. Double-click a session to open a terminal in the center. Press **Ctrl+Shift+P** and type a few letters of an action, session or theme to find it without navigating menus.

| Menu | Use it to |
|---|---|
| File · Alt+F | Open sessions, import or back up configuration, review logs, open Settings or the data folder. |
| Edit · Alt+E | Copy, paste, find, bookmark or send an interrupt. |
| View · Alt+V | Choose panels, toolbars, theme, focus mode and splits. |
| Session · Alt+S | Duplicate, reconnect, record a macro or start logging. |
| Tools · Alt+T | Compare output, test regex, check networks, set up tunnels or run scripts. |
| AI · Alt+A | Open Brain, review evidence or configure a provider. |
| Window · Alt+W | Switch between tabs and arrange the workspace. |
| Help · Alt+H | Find shortcuts, release links, About and the user guide. |

Use the arrow keys to move within menus, Enter to select and Esc to close. **Ctrl+F1** switches the quick-access toolbar on or off.

![Search actions, sessions and themes from the command palette.](images/1.1.23/palette.jpg)

*Figure 03 · Search actions, sessions and themes from the command palette.* [Full size](images/1.1.23/palette.jpg)

[Previous](#your-first-five-minutes) · [Contents](#contents) · [Next](#choose-the-right-panel)

---

### Find sessions in the tree

The **Connect** panel lists your saved sessions by folder. Every folder starts collapsed, so a long PuTTY or SuperPuTTY import stays readable. Click a folder to open it, or type in **Filter sessions…** to open every folder with a match.

- **Hover** a session to see its address in the row. After a moment a card shows the host and port, user, connection type and folder, the proxy and the session that provides it, any jump host, the first tunnels, open tabs and notes.
- A **green bar** marks sessions that are open right now. The session in the current tab is highlighted.
- Right-click empty space in the tree for **Expand all folders** and **Collapse all folders**.
- **View → Always show host/IP in the session tree** shows every address permanently.
- **View → Command bar (bottom)** hides the command bar so the terminal uses the full height. Turning on Multi-tab (**Ctrl+Shift+B**) shows it again, because sending to several tabs needs it.

![The session tree starts with every folder collapsed.](images/1.1.31/guide/tree-collapsed.jpg)

*Figure 03a · The session tree starts with every folder collapsed.* [Full size](images/1.1.31/guide/tree-collapsed.jpg)

![Hover a session to see its host, user, proxy and the session that provides it, tunnels and open tabs.](images/1.1.31/guide/tree-hover.jpg)

*Figure 03b · Hover a session to see its host, user, proxy and the session that provides it, tunnels and open tabs.* [Full size](images/1.1.31/guide/tree-hover.jpg)

![Right-click empty space for Expand all folders and Collapse all folders.](images/1.1.31/guide/tree-menu.jpg)

*Figure 03c · Right-click empty space for Expand all folders and Collapse all folders.* [Full size](images/1.1.31/guide/tree-menu.jpg)

![View menu: Always show host/IP, Command bar and the minimal view.](images/1.1.31/guide/view-menu.jpg)

*Figure 03d · View menu: Always show host/IP, Command bar and the minimal view.* [Full size](images/1.1.31/guide/view-menu.jpg)

[Previous](#2-navigate-the-window) · [Contents](#contents) · [Next](#choose-the-right-panel)

---

### Choose the right panel

| Task | Panel | First check |
|---|---|---|
| Open a shell | Connect | Confirm host, user and folder. |
| Move a file | Transfer | Read both paths and the copy direction. |
| Inspect a cluster | Kube | Verify context and namespace. |
| Compare resources | Pulse | Choose hosts and check sample time. |
| Ask for help | Brain | Check provider and selected targets. |
| Investigate an incident | Insight | Choose Safe diagnosis for evidence only. |
| Find a runbook | Memory | Open the source behind a citation. |
| Repeat a task | Flow | Preview parameters before replay. |
| Reuse an identity | Vault | Confirm which sessions share it. |
| Document a change | Documents | Review the procedure before export. |

Select the logo for **About** to find the current executable, CLI, configuration and database paths. This helps distinguish an installed copy from a portable one.

![The session tree, active terminal and Brain panel share one window.](images/1.1.23/home.jpg)

*Figure 04 · The session tree, active terminal and Brain panel share one window.* [Full size](images/1.1.23/home.jpg)

[Previous](#2-navigate-the-window) · [Contents](#contents) · [Next](#set-up-the-quick-access-toolbar)

---

### Set up the quick-access toolbar

1. Press **Ctrl+F1** to show the toolbar above the terminals. Use **View** to expose the command bar and the panels you need.
2. Open one local shell. Try Find, change the terminal zoom, then switch to grid view with **Ctrl+Shift+G**.
3. Use **Ctrl+Shift+Z** for a focused terminal. Press it again to return. **Ctrl+Shift+0** restores the default workspace.

**Three different resets** · Ctrl+0 resets zoom. The formatting reset clears terminal styling. Reset view changes panel placement. None of these actions should be used to clear a shell or its history.

![The quick-access toolbar and Brain panel in the Windows guide lab.](images/handbook/toolbar.png)

*Figure 05 · The quick-access toolbar and Brain panel in the Windows guide lab.* [Full size](images/handbook/toolbar.png)

[Previous](#choose-the-right-panel) · [Contents](#contents) · [Next](#3-connect-and-import-sessions)

---

## 3. Connect and import sessions

**New session:** `+` in the Connect panel or **Ctrl+N**. Use `/` in *Folder* for nesting, e.g. `PROD/ALPHA`.

- **General:** name, folder, protocol (SSH, Telnet, Raw, Serial, local shell, RDP, VNC), host, port, username, colour, notes.
- **Credentials:** auth (auto / password / key / agent-Pageant), key file (PuTTY `.ppk`, OpenSSH or `.pem`, used as they are; **Import key…** copies one in, see [Keys for cloud servers](#keys-for-cloud-servers-such-as-aws-ec2)), *save password* (encrypted with Windows DPAPI), vault identity, jump host (another saved SSH session).
- **Advanced:** logon actions (SecureCRT-style expect/send pairs), startup commands (one per line), SSH tunnels started with the session, X11 forwarding, agent forwarding, auto-reconnect, keep-alive, session logging, keyword highlighting, terminal type, encoding, environment.

Double-click a session to connect · logon actions and startup commands run, and the tab turns green.

Right-click a session to choose Connect, Edit, Duplicate, Delete, Move to folder, Open in PuTTY/WinSCP, Copy as ssh command.

#### Quick connect

Type `user@host:port` in the toolbar box (**Ctrl+T**) and press Enter. Other protocols: `telnet://host:23`, `raw://host:7000`,
`serial://COM3@115200`, `local://`. Tick **save** to keep it as a session. Without a saved password you are prompted (never echoed).

![Create a named session and choose its connection settings.](images/1.1.23/session.jpg)

*Figure 06 · Create a named session and choose its connection settings.* [Full size](images/1.1.23/session.jpg)

[Previous](#set-up-the-quick-access-toolbar) · [Contents](#contents) · [Next](#keys-for-cloud-servers-such-as-aws-ec2)

---

### Keys for cloud servers such as AWS EC2

Cloud servers usually accept **only keys**, no passwords. DVSynq reads every common private key file directly, no conversion needed:

| Key file | Made by |
|---|---|
| `.pem` | The key pair you download when you create an AWS EC2 instance (or from other clouds) |
| `.ppk` version 3 and version 2 | PuTTYgen, including keys protected with a passphrase |
| OpenSSH (`id_ed25519`, `id_rsa`, `id_ecdsa`) | `ssh-keygen` |

RSA, Ed25519 and ECDSA keys are supported.

1. **New session:** Host name = the instance's public DNS name or IP, port 22.
2. **Connection → Data → Auto-login username:** the image's user: `ec2-user` (Amazon Linux, RHEL), `ubuntu` (Ubuntu), `admin` (Debian), `centos` or `rocky`.
3. **Connection → SSH → Auth → Import key…:** choose the `.pem` or `.ppk`. DVSynq copies it to its data folder (`%APPDATA%\DVSynq\keys`), fills in the path, sets the method to use the key and shows the key type and fingerprint. You can also type the path of a key that stays where it is.
4. **Open.** A key with a passphrase asks for it in the terminal (*Passphrase for the private key:*); tick *save the password* to keep it encrypted.

PuTTY and SuperPuTTY sessions that point to a `.ppk` (PuTTY's *Auth → Private key file*) keep that key when you import them, and connect straight away. If a server accepts only keys and none is set, DVSynq says so instead of asking for a password. If the key is refused, check the user name and that it is the key pair the instance was launched with.

![An imported PuTTY session with an Ed25519 .ppk key, connected as ec2-user to a key-only server.](images/1.1.37/ec2-ppk-connected.jpg)

*Figure 06a · An imported PuTTY session with an Ed25519 .ppk key, connected as ec2-user to a key-only server.* [Full size](images/1.1.37/ec2-ppk-connected.jpg)

![Import key… copies the EC2 .pem into DVSynq and fills in the path.](images/1.1.37/import-key.jpg)

*Figure 06b · Import key… copies the EC2 .pem into DVSynq and fills in the path.* [Full size](images/1.1.37/import-key.jpg)

![Key-only server and no key set: DVSynq explains what to set instead of asking for a password.](images/1.1.37/key-only-advice.jpg)

*Figure 06c · Key-only server and no key set: DVSynq explains what to set instead of asking for a password.* [Full size](images/1.1.37/key-only-advice.jpg)

[Previous](#3-connect-and-import-sessions) · [Contents](#contents) · [Next](#import)

---

### Import

File → **Import sessions / restore configuration**. Sources:

- PuTTY saved sessions (Windows registry) or a PuTTY `.reg` export - including port forwards, X11, agent forwarding, proxy, serial settings.
- SuperPuTTY `Sessions.XML` (folders kept · sessions that load a PuTTY saved session inherit its tunnels and key · `ExtraArgs` `-L/-R/-D` are converted).
- MobaXterm `.mxtsessions` / `MobaXterm.ini`, SecureCRT Sessions folder or a zip of it, OpenSSH `~/.ssh/config` (with `LocalForward`/`RemoteForward`/`DynamicForward`).

> **Try it**
> Save two lab hosts in the same folder. Open each and run `hostname` to verify the tab labels. Use SSH for sensitive work. Telnet traffic is unencrypted.

![Import a session list or restore a DVSynq backup. Review imported startup actions before connecting.](images/handbook/import.png)

*Figure 07 · Import a session list or restore a DVSynq backup. Review imported startup actions before connecting.* [Full size](images/handbook/import.png)

[Previous](#keys-for-cloud-servers-such-as-aws-ec2) · [Contents](#contents) · [Next](#back-up-settings)

---

### Back up settings

File → **Export configuration** saves one file, `DVSynq-config-<date>-<time>.json`, to your **Downloads** folder.
The dialog then shows its path and has an **Open folder** button.

| Part | What is in it |
|---|---|
| Sessions and folders | every session with its folder, tunnels, jump host, colour and options · empty folders too |
| Credential vault | identities (user, auth, key file) · sessions keep pointing at them |
| Tunnels | saved tunnels, still linked to their session |
| Snippets | snippets, including the pinned hot buttons |
| Recorded macros, saved layouts | as saved |
| Settings | everything from `dvsynq.yaml`: theme, fonts, tab colours, AI provider/model, mode, ... |

- **Passwords and API keys are never written in plain text.** They are left out unless you tick *Include saved passwords and API keys*.
  They are then encrypted with your passphrase (PBKDF2-SHA256, 600,000 rounds, plus Fernet/AES), but hostnames, notes and startup commands may remain readable. Store the backup securely and keep the passphrase separate.
- The dialog also has *sessions only (JSON)* and *OpenSSH config* exports.

> **Try it**
> Export a sessions-only file for a teammate. Inspect it for internal hostnames, usernames and logon actions before sharing.

![Export options let you control which settings travel with the backup.](images/1.1.23/export.jpg)

*Figure 08 · Export options let you control which settings travel with the backup.* [Full size](images/1.1.23/export.jpg)

[Previous](#import) · [Contents](#contents) · [Next](#restore-on-another-pc)

---

### Restore on another PC

File → **Import sessions / restore configuration** → *DVSynq configuration*: pick the file. A summary of what it holds is shown before anything changes.

- **Merge** keeps your own sessions. Sessions with the same folder and name are updated, not duplicated, and running the import again changes nothing.
- **Replace** makes the configuration exactly the file's.
- If the file has encrypted passwords, type its passphrase. A wrong passphrase imports nothing, or you can choose to import without the passwords.
- Your current configuration is always saved first to `%APPDATA%\DVSynq\backups\dvsynq-config-<time>-before-import.json`.
  To undo an import, import that file with **Replace**.

From the command line:

```
dvsynq config --export D:\backup\dvsynq-config.json --passphrase "my pass phrase"
dvsynq config --import D:\backup\dvsynq-config.json --passphrase "my pass phrase"
dvsynq config --import D:\backup\dvsynq-config.json --replace
dvsynq config --import D:\backup\dvsynq-config.json --skip-secrets
```

> **Try it**
> Start with Merge and skip secrets. Open one restored connection and confirm the folder, username, key path and proxy. Keep a separate protected backup before using Replace.

![Choose the import mode and review the affected sessions.](images/1.1.23/restore.jpg)

*Figure 09 · Choose the import mode and review the affected sessions.* [Full size](images/1.1.23/restore.jpg)

[Previous](#back-up-settings) · [Contents](#contents) · [Next](#configure-a-connection)

---

### Configure a connection

Double-click a session, or use quick connect, and the terminal opens straight away. If the session has no user name, the terminal asks **`login as:`**.
If the server wants a password, it asks **`user@host's password:`** · type it and press Enter. Nothing is echoed. A wrong password prints "Access denied" and asks again, up to 3 tries.
Ctrl+C cancels, and Enter on a closed tab reconnects. To skip the prompts, save the user name, the password (DPAPI-encrypted) or a key in the session or in the credential vault.
Nothing else starts on connect: the Transfer panel opens only when you open it (Settings can make it open automatically).

#### Session settings (PuTTY Configuration)
Right-click a session or a tab and choose **Change Settings…** (or press **Ctrl+Shift+O** on an open tab). The window
has PuTTY's category tree: Session (with the Saved Sessions list: Load / Save / Delete), Logging, Terminal, Keyboard,
Bell, Features, Window, Appearance, Behaviour, Translation, Selection, Colours, Connection, Data, Proxy, SSH,
Kex & Cipher, Host keys, Auth, X11, Tunnels, Serial, Telnet / Raw, Local shell and Automation.

- On an open tab, **Apply** changes fonts, colours and size at once, and starts or stops port forwards on the live
  connection. Other connection settings apply the next time you connect.
- **Tunnels**: type a source port and a destination, choose Local, Remote or Dynamic, then click **Add**, as in PuTTY.
- **Proxy → Test proxy now** shows whether the proxy is reachable and which session provides it.
- **Proxy → Connect this session first** names the session whose tunnel provides this session's proxy, for example
  the gateway session with D1080. Left on *Automatic*, DVSynq finds it.
- **Check tunnels** (tab menu, Session menu or **Ctrl+Shift+U**) tests the proxy and every forward through the server.

Other pages worth knowing:

- **Session**: host, port and connection type, **Close window on exit** (Always, Never, Only on clean exit) and the tab colour. The **Saved Sessions** box filters your sessions; **Load** opens one in this window, **Save** stores the current settings under the name shown, **Delete** removes the selected one, and **Open** connects.
- **Window**: fixed **Columns** and **Rows** (0 × 0 fits the tab), **Lines of scrollback** with a **Max** button (1,000,000), and the tab title. The global default is 100,000 lines.
- **Appearance** and **Colours**: font, size, cursor and colour scheme for this session only.
- **Keyboard** and **Bell**: Backspace sends Control-? (PuTTY's default) or Control-H; the bell can be silent, visual or a beep.
- **Connection** and **Data**: keepalive, automatic reconnect, Nagle, the auto-login user name, terminal type and environment variables.
- **SSH → Kex & Cipher** and **Host keys** list the algorithms DVSynq negotiates, in order of preference.

![Change Settings, Session page: host, connection type, the Saved Sessions list with Load / Save / Delete, and close-on-exit.](images/1.1.31/guide/settings-session.jpg)

*Figure 10 · Change Settings, Session page: host, connection type, the Saved Sessions list with Load / Save / Delete, and close-on-exit.* [Full size](images/1.1.31/guide/settings-session.jpg)

![A saved session's settings: filter the Saved Sessions list, then Load, Save, Delete or Open.](images/1.1.31/guide/settings-saved-sessions.jpg)

*Figure 10a · A saved session's settings: filter the Saved Sessions list, then Load, Save, Delete or Open.* [Full size](images/1.1.31/guide/settings-saved-sessions.jpg)

![Window page: fixed columns and rows, scrollback with a Max button, and the tab title.](images/1.1.31/guide/settings-window.jpg)

*Figure 10b · Window page: fixed columns and rows, scrollback with a Max button, and the tab title.* [Full size](images/1.1.31/guide/settings-window.jpg)

![Appearance page: font, size and cursor for this session.](images/1.1.31/guide/settings-appearance.jpg)

*Figure 10c · Appearance page: font, size and cursor for this session.* [Full size](images/1.1.31/guide/settings-appearance.jpg)

[Previous](#restore-on-another-pc) · [Contents](#contents) · [Next](#4-work-with-terminal-tabs)

---

## 4. Work with terminal tabs

### Current terminal, recipients and new output

![Split view showing Billing as the current terminal and Gateway selected for commands](images/terminal-focus.png)

The screenshot uses three local lab shells. **Current** marks Billing. **New** means Gateway received output since you last viewed it. A check mark on Gateway selects it for group actions. These states are independent.

| Action | Result |
|---|---|
| Click a pane | Focus moves while the split stays in place. |
| Click **Tabs** or press **Ctrl+Shift+Space** | Search open terminals by title, host, user, protocol or state. Try `new`, `selected` or `ssh connected`. Use the arrow keys and Enter to switch, or Esc to cancel. |
| Choose **Selected tabs** in the command bar | Only checked, connected terminals receive the command. If none qualify, the draft stays in the bar. Hover over the target count for names. |
| Choose **All tabs** | All connected terminals receive the command. Check the count before sending. |
| Enable **MultiExec** | A warning lists keyboard recipients. Click it to stop mirroring. This control operates independently of the command bar. |
| Close the current tab | Return to the previous terminal if it is still open. |

**Try it in local shells.** With MultiExec off, open two tabs and check the first. Click the second and choose **Selected tabs**. Enter `echo hello` in the command bar. Only the first shell should print the message. Switch to it to clear **New**.

### Terminal controls

**Scrollback** keeps 100,000 lines per tab by default (Settings → Scrollback lines, or **Max** for 1,000,000). A tab that is fully filled at 1,000,000 lines can use several hundred MB of memory. The last line always stays above the command bar, and the view follows new output unless you scroll up. Hide the command bar with **View → Command bar (bottom)** for a full-height terminal.

![Command bar hidden: the terminal uses the full height. Multi-tab brings it back.](images/1.1.31/guide/cmdbar-hidden.jpg)

*Figure 16a · Command bar hidden: the terminal uses the full height. Multi-tab brings it back.* [Full size](images/1.1.31/guide/cmdbar-hidden.jpg)

- **Views:** tabs, grid (**Ctrl+Shift+G**), split vertical, split horizontal.

- **Command bar** (bottom): type a command and press Enter to send it to the *active*, *selected* (ticked) or *all* tabs. Up/Down recall history.
  Start with `#` to have DVSynq Brain write the command for you (it is placed in the bar, never run automatically).

- **MultiExec in the 1.1.30 candidate** requires the current terminal and at least one other connected terminal to be checked. Press **Ctrl+Shift+M**, verify each host and tab ID, then confirm. In the updated candidate, changing the active tab (even within the group), changing the selection, losing a recipient or reloading stops mirroring. Review the destination before pasting mirrored input or text containing a line break. A trailing newline can execute a command. Reconfirm before using it again.
- **Older builds** can mirror to every connected tab when nothing is checked. Turn MultiExec off before switching sites or entering credentials.

- **Keyword highlighting:** errors red, warnings yellow, success green, IPs cyan (rules editable in Settings).

- **Find in scrollback** (**Ctrl+F**), copy (**Ctrl+Shift+C**), paste (**Ctrl+Shift+V**), font size (**Ctrl+plus / Ctrl+minus**), next/previous tab (**Ctrl+Tab / Ctrl+Shift+Tab**).

- **Session logging** to `%APPDATA%\DVSynq\logs` with timestamps · File → *Session logs* opens the viewer (with "analyse with AI").

- **Tab menu:** duplicate (**Ctrl+Shift+D**), reconnect, rename, colour, start/stop log, record macro, save as session, close (**Ctrl+W**).

> **Try it**
> Open two test sessions, toggle grid view and switch with Ctrl+Tab. Leave MultiExec off when entering a password or working at an interactive prompt.

![Grid view keeps multiple shells visible at once.](images/1.1.23/grid.jpg)

*Figure 11 · Grid view keeps multiple shells visible at once.* [Full size](images/1.1.23/grid.jpg)

[Previous](#configure-a-connection) · [Contents](#contents) · [Next](#record-and-review-session-logs)

---

### Record and review session logs

1. Open the tab menu and start logging before the task. Run `hostname` in a lab shell, wait for the prompt, then stop logging.
2. Open **File → Session logs**. Choose the recording by session and time. Open it and locate the hostname and surrounding lines.
3. Keep the original in `%APPDATA%\DVSynq\logs`. Copy only the relevant interval to a separate file for review.

**Before using AI** · Logs can contain pasted credentials, command arguments and personal information. Review the excerpt locally first. To control exactly which lines you share, paste them into Safe diagnosis and inspect the preview.

**Missing output?** Check that logging was active on the correct tab during the event. Saving current scrollback with Ctrl+S is a separate action.

![The session log list identifies recorded sessions. Select the relevant time period before opening a log.](images/handbook/logs.png)

*Figure 12 · The session log list identifies recorded sessions. Select the relevant time period before opening a log.* [Full size](images/handbook/logs.png)

[Previous](#4-work-with-terminal-tabs) · [Contents](#contents) · [Next](#identify-and-select-targets)

---

### Identify and select targets

Every tab gets its **own colour**: the tab itself, a coloured frame around its terminal, the pane header in grid and split views,
the chip in the status bar, its chip in the multi-tab bar and its card in Multi-run. The 8 most distinct hues are used first, and no two
open tabs share a colour while a free one exists, so ALPHA9, BRAVO9, CHARLIE9 and DELTA9 never look alike. Tab numbers are shown and **Alt+1 … Alt+9** jumps to them.

- Tab menu (right-click a tab) → **Colour…**: 16 swatches, a custom colour, **Auto** (the next free colour) or no colour.
- Settings → General → **Tab colours**: *Every tab its own colour* (default), *One colour per site folder* (all `PROD/ALPHA` tabs alike), or *Off*.
- A colour set on a saved session (session editor → Tab color) always wins.

Press **Ctrl+Shift+B** and choose **None**. Select only the chips you need. Confirm the target count and hostnames. **Alt+click** a chip to inspect its terminal. A focused tab and a selected broadcast target are separate states.

![The selected tab group and the command target controls.](images/1.1.23/group.jpg)

*Figure 13 · The selected tab group and the command target controls.* [Full size](images/1.1.23/group.jpg)

[Previous](#record-and-review-session-logs) · [Contents](#contents) · [Next](#send-or-collect-a-command)

---

### Send or collect a command

Press **Ctrl+Shift+B** (or **Multi-tab** at the left of the command bar). A bar opens above the command bar:

| Control | What it does |
|---|---|
| Coloured chips | One per tab · click to include or exclude it (Alt+click jumps to the tab). Ticking a tab's checkbox does the same. |
| **Site folder…** | Selects every open tab of a folder: `PROD` (all sites), `PROD/ALPHA`, ... |
| **All / None / Invert** | Quick selection (only connected tabs count). |
| **Type** | Enter **types** the command into every selected terminal, as if you typed it in each one (interactive tools, menus, sudo prompts). |
| **Collect** | Enter **runs** the command on every selected tab in parallel on the SSH exec channel (nothing is typed into the terminals) and shows the results side by side in the **Multi-run** panel. |

The colour stripes at the right of the command bar show exactly where Enter will go.

**Multi-run panel:** one card per tab in the tab's colour, with exit code and time. Lines that differ from the first tab are highlighted, so for
the same file on four sites the differences stand out. *Differences only* hides identical lines. **Copy** and **Save** export all results.
**Compare with Brain** asks DVSynq Brain to explain the differences and say which site looks wrong. Double-click a card to open that tab.

**Check the scope before pressing Enter.** The 1.1.30 candidate asks you to review the recipients for Selected, All, Type and Collect. Direct typing in the current shell still runs immediately. If a command bar draft moves to a different active destination, review the new target or cancel.

Snippets keep the original terminal connections across all lines. Switching tabs or reconnecting a target cancels the remaining lines. **Inspect every terminal before retrying.** Lines already sent cannot be undone and a group command can finish on some terminals before a connection fails.

> **Try it**
> Select two lab SSH tabs. Choose Collect and run `hostname`. Check for two separate results. Switch to Type and run `pwd` in the live shells. Return the target to the active tab afterwards.

![Collect shows results in the Multi-run panel.](images/1.1.23/compare.jpg)

*Figure 14 · Collect shows results in the Multi-run panel.* [Full size](images/1.1.23/compare.jpg)

[Previous](#identify-and-select-targets) · [Contents](#contents) · [Next](#compare-two-sites)

---

### Compare two sites

1. Open two approved Linux lab sessions with the same status file. Press **Ctrl+Shift+B**, select only those tabs and choose **Collect**.
2. Run `cat /tmp/lab-status.txt` if that file exists on both hosts. Compare the exit codes before comparing the lines.
3. Turn on **Differences only**. Double-click the outlying card to inspect the host. Save the results before taking further action.

| Example output | Interpretation |
|---|---|
| `file_mediation=running` | Baseline reported by one host. |
| `file_mediation=stopped` | Different state. Check the intended role and maintenance window. |
| `No such file or directory` | Missing evidence. Do not count this as a stopped service. |

**Optional AI question** · “Which values differ from the first host? Quote each source and flag missing results.” Review the selected output before sharing.

![Illustrative lab values highlight a difference in file mediation status.](images/handbook/comparison.png)

*Figure 15 · Illustrative lab values highlight a difference in file mediation status.* [Full size](images/handbook/comparison.png)

[Previous](#send-or-collect-a-command) · [Contents](#contents) · [Next](#read-and-format-terminal-output)

---

### Read and format terminal output

1. Use **− / +**, **Ctrl+minus / Ctrl+plus** or **Ctrl+mouse wheel** over the terminal. For an exact size, type 8–56 pixels and press Enter. **Ctrl+0** restores each configured size while keeping other styling.
2. Select **Sans serif**, Segoe UI, Aptos, Calibri, Arial or a fixed-width font. Use **B**, **I**, **U** and **S** for bold, italic, underline and strikethrough. Missing fonts fall back to an available face.
3. Open **Format** for line spacing, letter spacing (tracking), colour schemes and custom text and background colours. **Auto colours** restores the session palette. Terminal colours from ANSI output stay available. Low-contrast colours may be adjusted for readability.
4. Changes apply to earlier and incoming output, hidden tabs and new tabs. **Save default** remembers these overrides after restart. **Reset** returns to each session’s settings. Choose **Save default** after Reset to clear saved overrides.

![The toolbar applies each change to every terminal, including retained scrollback.](images/1.1.28/format.jpg)

*Figure 16 · The toolbar applies each change to every terminal, including retained scrollback.* [Full size](images/1.1.28/format.jpg)

[Previous](#compare-two-sites) · [Contents](#contents) · [Next](#read-a-terminal-snapshot)

---

### Read a terminal snapshot

**Page view** opens selected text or up to 5,000 recent terminal rows on a document-style page. It starts with a sans-serif reading font if you have no font override. Select a font or change the text size on the page to update your live tabs too.

The live terminal uses a character grid for cursor placement. Choose a fixed-width font for aligned tables, and use Page view for natural paragraph spacing. The snapshot does not stream new output. Close and reopen it to capture later lines.

**Try it** · Open two tabs, run `hostname` in each and scroll up. Select Arial and 16 px. Return to the first tab and check the earlier output. Open Page view and choose **Copy text**. The clipboard receives plain text without formatting codes.

![Page view shows a read-only snapshot with natural character spacing.](images/1.1.28/document.jpg)

*Figure 17 · Page view shows a read-only snapshot with natural character spacing.* [Full size](images/1.1.28/document.jpg)

[Previous](#read-and-format-terminal-output) · [Contents](#contents) · [Next](#find-a-line-in-scrollback)

---

### Find a line in scrollback

Run the three service lines from the first exercise, then click the terminal.

1. Press **Ctrl+F** and enter `worker`. Confirm the highlighted match is the line containing `status=pending`.
2. Search for `service=` and press **F3** or **Shift+F3** to move through the matches.
3. Press **Ctrl+Shift+H** to search all tabs. Enter the query and press Enter. Use **F4** and **Shift+F4** to move through the results.

**If nothing matches** · Clear whole-word, case and regex options. Try a literal substring. Verify that the line is still in retained output. Search the saved log for older lines.

![The active terminal shows a match for worker in a three-line sample. Find leaves the shell input untouched.](images/handbook/find.png)

*Figure 18 · The active terminal shows a match for worker in a three-line sample. Find leaves the shell input untouched.* [Full size](images/handbook/find.png)

[Previous](#read-a-terminal-snapshot) · [Contents](#contents) · [Next](#5-find-and-replace-text)

---

## 5. Find and replace text

| Task | Action |
|---|---|
| Find in the active tab | Press **Ctrl+F**. Enter text, choose case or whole words and check the match count. **F3** moves forward and **Shift+F3** moves back. |
| Replace | Press **Ctrl+H**. Enter the search and replacement text. Try **Replace** once before **Replace all**. Save or copy the result. In a file editor you are editing the document itself. |
| Search open sessions | Press **Ctrl+Shift+H**, enter the term and press Enter. Click a result or move with **F4** and **Shift+F4**. |
| Go to a line | Press **Ctrl+G**, enter the line number and confirm. Escape closes Find. |

**Regular expression example** · Enable Regex and find `service=(\w+) status=ready`. Replace with `$1 is healthy`. The first sample row becomes `api is healthy`. The pending worker row stays unchanged. Replacing terminal text cannot change a running service.

![Ctrl+H opens an editable copy of the terminal output.](images/1.1.23/replace.jpg)

*Figure 19 · Ctrl+H opens an editable copy of the terminal output.* [Full size](images/1.1.23/replace.jpg)

[Previous](#find-a-line-in-scrollback) · [Contents](#contents) · [Next](#filter-bookmark-and-transform)

---

### Filter, bookmark and transform

The toolbar above the terminals gives one-click access to the most used actions.

| Tool | Shortcut | What it does |
|---|---|---|
| Find in all tabs | Ctrl+Shift+H | Regex/case/whole-word search across every tab · results in a Notepad++-style **Search results** panel - click a line to jump. |
| Mark all / bookmarks | Ctrl+F2, F2 | Highlight every match · jump between bookmarked lines. |
| Filter lines | Ctrl+Shift+L | grep the output (invert, context lines), copy/save/ask AI. |
| Compare tabs | Ctrl+Shift+K | Side-by-side diff of two tabs (e.g. the same `kubectl` on ALPHA and BRAVO). |
| Text workbench | Ctrl+Shift+Y | Sort, dedupe, JSON/YAML pretty, Base64, JWT, epoch, extract IPs/pods/errors, regex replace · opens and saves Notepad++ files in any encoding/EOL. |
| Regex tester | - | Live matches and groups · save or copy output. |
| Explain selection | Ctrl+Shift+E | DVSynq Brain explains the selected output. |

> **Try it**
> Filter for `pending` in the sample. Include context to see the neighboring services. Copy the result to the workbench and remove duplicate rows.

![Filter lines keeps matching output together for review.](images/1.1.23/filter.jpg)

*Figure 20 · Filter lines keeps matching output together for review.* [Full size](images/1.1.23/filter.jpg)

[Previous](#5-find-and-replace-text) · [Contents](#contents) · [Next](#test-a-regular-expression)

---

### Test a regular expression

Open the **Regex tester** from Tools. Paste this sample into the text area.

```text
service=api status=ready
service=worker status=pending
```

Use `service=(\w+) status=(\w+)`. The first capture is the service name and the second is its state. Check both matches before editing a copy.

In the editable copy, enable Regex and try `$1 → $2` as the replacement. Expect `api → ready` and `worker → pending`. If the dollar signs appear literally, check whether Regex is selected. Save under a new name.

![The tester separates the pattern from the sample input so you can inspect groups before replacement.](images/handbook/regex.png)

*Figure 21 · The tester separates the pattern from the sample input so you can inspect groups before replacement.* [Full size](images/handbook/regex.png)

[Previous](#filter-bookmark-and-transform) · [Contents](#contents) · [Next](#clean-text-in-the-workbench)

---

### Clean text in the workbench

1. Press **Ctrl+Shift+Y**. Paste a copy of the output or open a text file. Check encoding and line endings before editing.
2. Paste `{"service":"worker","retries":3}` and format JSON. Confirm the count is still numeric and the service name is unchanged.
3. For a list of repeated hostnames, sort and deduplicate a copy. Compare its line count with the original. Keep the unsorted log for timeline analysis.

Other transformations include YAML formatting, Base64, time conversion and extracting IPs, pods or errors. Decoding makes data readable and can expose sensitive values.

![The workbench presents text transformations alongside the editable document.](images/handbook/text.png)

*Figure 22 · The workbench presents text transformations alongside the editable document.* [Full size](images/handbook/text.png)

[Previous](#test-a-regular-expression) · [Contents](#contents) · [Next](#inspect-token-claims-locally)

---

### Inspect token claims locally

Choose the JWT tool from **Tools**. Use an expired training token without real credentials. A JWT typically has three dot-separated parts. Inspect the header and payload.

| Field | Check |
|---|---|
| `iss` and `aud` | Which issuer and audience the payload claims. |
| `iat` and `exp` | Whether the reported lifetime matches the expected time window. |
| `sub` | Whether the subject is the intended test identity. |

**Trust boundary** · Decoding alone does not establish authenticity. The illustrated token has a deliberately invalid signature. Never use decoded fields alone to grant access or paste a live bearer token into a support ticket.

![A synthetic, expired token illustrates claim inspection. It grants no access.](images/handbook/claims.png)

*Figure 23 · A synthetic, expired token illustrates claim inspection. It grants no access.* [Full size](images/handbook/claims.png)

[Previous](#clean-text-in-the-workbench) · [Contents](#contents) · [Next](#inspect-differences)

---

### Inspect differences

1. Run the same read-only query on two authorized test hosts, for example `uname -sr`. Use comparable output and remove unrelated history from the comparison.
2. Press **Ctrl+Shift+K** and choose the two tabs. Check which host appears on each side before interpreting a difference.
3. Use **Ctrl+Shift+Y** for the text workbench. For a formatting exercise paste `{"service":"api","replicas":2}`, format JSON, and save a new file. Preserve its encoding and line endings if another tool consumes it.

**Other tools** · Use the regex tester to inspect capture groups. Open Tools for network diagnostics or JWT decoding. Decoding a token does not verify its signature. Use synthetic values in examples and keep live tokens out of screenshots.

![A side-by-side comparison highlights differing rows.](images/1.1.23/diff.jpg)

*Figure 24 · A side-by-side comparison highlights differing rows.* [Full size](images/1.1.23/diff.jpg)

[Previous](#inspect-token-claims-locally) · [Contents](#contents) · [Next](#6-transfer-files)

---

## 6. Transfer files

Open **Transfer** (or **Ctrl+Shift+S**). It works like **WinSCP**: **Local** (this PC) on the left and **Remote** (the active SSH tab's host)
on the right, each with its own path bar, Up, Refresh and New folder. **⇔ Wide view** docks Transfer full-width at the bottom · in a narrow
panel the two sides stack.

| Action | How |
|---|---|
| Browse | Double-click a folder · **↑** or Backspace goes up · type a path and press Enter. Local **Places…** has Home, Desktop, Downloads, Documents and every drive. |
| Select | Click · **Ctrl+click** adds an item, **Shift+click** selects a range, **Ctrl+A** selects all. |
| Upload | Drag local files/folders onto Remote, or **Upload →**, or **F5** in the Local pane, or double-click a local file. |
| Download | Drag remote files/folders onto Local, or **← Download**, or **F5** in the Remote pane, or double-click a remote file. |
| Into a sub-folder | Drop onto a folder **row** instead of the empty list. |
| From Windows Explorer | Drop files onto **Remote** to upload them, or onto **Local** to copy them into that folder. |
| Out to Explorer / desktop | Drag a remote file out of the window. |
| Folders | Copied **recursively** in both directions. |
| Existing files | Never overwritten silently: you get a list and an *Overwrite?* question. |
| Rename / delete / chmod / edit | Row buttons on either side (Remote also has the editor, `tail -f` and *Analyze with AI*). |

![Transfer shows local and remote folders alongside the transfer queue.](images/1.1.23/transfer.jpg)

*Figure 25 · Transfer shows local and remote folders alongside the transfer queue.* [Full size](images/1.1.23/transfer.jpg)

[Previous](#inspect-differences) · [Contents](#contents) · [Next](#check-an-upload)

---

### Check an upload

Choose a disposable text file and an authorized scratch directory. Confirm the host name and both directory paths before copying.

1. Select the local file and upload it. Watch the queue for completion or a conflict.
2. Refresh the remote listing. Compare file name and size. If integrity matters, compare checksums using your approved tools.
3. Download into a separate empty directory to test the reverse direction. Compare content with the original.

**If a transfer fails** · Check directory permissions, available storage and protocol support. Inspect the destination for a partial file before retrying.

![The Transfer panel shows local and remote paths and upload notifications.](images/handbook/upload.png)

*Figure 26 · The Transfer panel shows local and remote paths and upload notifications.* [Full size](images/handbook/upload.png)

[Previous](#6-transfer-files) · [Contents](#contents) · [Next](#check-the-queue-and-protocol)

---

### Check the queue and protocol

The **transfer queue** under the panes shows each job: direction, files, folders, size, time and protocol.

**Protocol:** the selector at the top has three modes.

| Mode | Behaviour |
|---|---|
| **Auto** (default) | SFTP · if the server has no SFTP subsystem it falls back to SCP automatically and remembers it for that connection. |
| **SFTP** | SFTP only. |
| **SCP** | SCP only (listing via `ls` on the exec channel). |

Everything works in both protocols, including recursive folder copies.

**With DVSynq Brain:** *"download /var/log/app from ALPHA9 to my Downloads"* or *"upload C:\Temp\fix.yaml to /home/opsuser"*. Brain uses
`transfer_files` (approval-gated like any change) and opens Transfer to show the result.

Every transfer is recorded in the command history (source *transfer*). CLI: `dvsynq sftp ALPHA9 get|put ...` (see [the CLI](#18-command-line-reference)).

> **Try it**
> Download a small test log to an empty folder. Wait for completion, check its size and open the copy. Verify a binary transfer with SHA-256 at both ends.

![Browse directories and check the destination before starting a copy.](images/1.1.23/folders.jpg)

*Figure 27 · Browse directories and check the destination before starting a copy.* [Full size](images/1.1.23/folders.jpg)

[Previous](#check-an-upload) · [Contents](#contents) · [Next](#edit-a-remote-text-file)

---

### Edit a remote text file

Open a disposable text file from the remote Transfer pane. Check the path and the selected session at the top of the editor.

1. Keep a backup and confirm no other user is modifying the file.
2. In a lab copy, change `status=pending` to `status=reviewed`. Use **Ctrl+S** to write the change.
3. Close and reopen the remote file. Verify the saved line and check that surrounding lines remain intact.

**Important** · The remote editor writes to the server. Terminal Ctrl+H edits a separate copy of output. Use the copy when preparing incident notes.

![The remote editor opens over Transfer. Saving here can modify a remote file.](images/handbook/fileeditor.png)

*Figure 28 · The remote editor opens over Transfer. Saving here can modify a remote file.* [Full size](images/handbook/fileeditor.png)

[Previous](#check-the-queue-and-protocol) · [Contents](#contents) · [Next](#7-ssh-tunnels-and-tunnel-doctor)

---

## 7. SSH tunnels and Tunnel Doctor

**Tunnels** panel → `+`: local (`-L`), remote (`-R`) or dynamic SOCKS5 (`-D`), listen host/port (*Find free port*), destination, via which session,
auto-start. Tunnels in a session start when the session connects.

**Tunnel Doctor** (DVSynq Insight) diagnoses a failing tunnel: local port already in use (and by which process), destination unreachable,
`AllowTcpForwarding no` / `PermitOpen` on the server, firewall, wrong bind address. It proposes fixes with their impact · nothing changes until you click **Apply fix**.

> **Try it**
> For a lab HTTP service listening on the SSH host, create a local forward from port 18080 to `127.0.0.1:8080`. Start it, open `http://127.0.0.1:18080` locally, then stop the tunnel. Keep the listener private.

![Tunnel Doctor reports a forwarding failure and possible causes.](images/1.1.23/doctor.jpg)

*Figure 29 · Tunnel Doctor reports a forwarding failure and possible causes.* [Full size](images/1.1.23/doctor.jpg)

[Previous](#edit-a-remote-text-file) · [Contents](#contents) · [Next](#choose-a-forwarding-direction)

---

### Sessions that depend on another session's tunnel

Some sessions only work through another session's tunnel, for example a site that uses `SOCKS5 localhost:1080` as its proxy, where port 1080 is a dynamic (`-D`) forward of the gateway session. In SuperPuTTY you open the gateway first by hand. DVSynq does it for you:

1. Open the dependent session. If nothing listens on the proxy port yet, DVSynq finds the session that forwards it. It looks first in open tabs, then at the session named in **Change Settings → Proxy → Connect this session first**, then in the same folder, then in all saved sessions and finally in your PuTTY saved sessions.
2. It connects that session (or adds the forward to it if it is already open), waits for the port and then connects. The terminal says which session it is waiting for.
3. If the gateway cannot open the forward, the dependent tab shows the gateway's reason instead of a time-out.

PuTTY stores a dynamic forward as `D1080=` and SuperPuTTY may store `user@host` in the host field. DVSynq 1.1.15 and later read both. Sessions imported by older versions are completed once from the PuTTY saved session in the registry the first time they are needed.

**Check tunnels** (tab menu, Session menu or **Ctrl+Shift+U**) tests the proxy and each forward of the current tab through the server and shows the server's reason for any failure. **Change Settings → Proxy → Test proxy now** does the same for the proxy before you connect.

![Opening the site session connects its gateway first, then connects through the gateway's SOCKS tunnel.](images/1.1.31/guide/interdependent.jpg)

*Figure 29a · Opening the site session connects its gateway first, then connects through the gateway's SOCKS tunnel.* [Full size](images/1.1.31/guide/interdependent.jpg)

![Proxy page: the SOCKS proxy, Test proxy now and Connect this session first.](images/1.1.31/guide/settings-proxy.jpg)

*Figure 29b · Proxy page: the SOCKS proxy, Test proxy now and Connect this session first.* [Full size](images/1.1.31/guide/settings-proxy.jpg)

![Check tunnels on the dependent session: its SOCKS proxy is reachable and provided by the gateway session.](images/1.1.31/guide/check-tunnels-proxy.jpg)

*Figure 29c · Check tunnels on the dependent session: its SOCKS proxy is reachable and provided by the gateway session.* [Full size](images/1.1.31/guide/check-tunnels-proxy.jpg)

![Check tunnels on the gateway: the SOCKS listener works, and an -L forward to a port with no service is flagged with the server's reason.](images/1.1.31/guide/check-tunnels-gateway.jpg)

*Figure 29d · Check tunnels on the gateway: the SOCKS listener works, and an -L forward to a port with no service is flagged with the server's reason.* [Full size](images/1.1.31/guide/check-tunnels-gateway.jpg)

![Tunnels page on an open tab: running forwards are marked; Add, Remove and Apply change them on the live connection.](images/1.1.31/guide/settings-tunnels.jpg)

*Figure 29e · Tunnels page on an open tab: running forwards are marked; Add, Remove and Apply change them on the live connection.* [Full size](images/1.1.31/guide/settings-tunnels.jpg)

[Previous](#7-ssh-tunnels-and-tunnel-doctor) · [Contents](#contents) · [Next](#choose-a-forwarding-direction)

---

### Choose a forwarding direction

| Type | Listener | Destination |
|---|---|---|
| Local · `-L` | On your workstation | Reached from the SSH server |
| Remote · `-R` | On the SSH server | Reached from your workstation |
| Dynamic · `-D` | Local SOCKS proxy | Chosen by the proxy client |

Choose a saved SSH session. Bind a local lab listener to `127.0.0.1` and choose an available port. For a local forward, enter the service address as seen from the SSH server. Leave auto-start off while testing. Stop the forward after the test.

**Common mistake** · For a local forward, the destination `127.0.0.1` refers to the SSH server itself. It may differ from the machine running the client.

![The tunnel form separates listener settings from the remote destination and SSH session.](images/handbook/tunnelform.png)

*Figure 30 · The tunnel form separates listener settings from the remote destination and SSH session.* [Full size](images/handbook/tunnelform.png)

[Previous](#7-ssh-tunnels-and-tunnel-doctor) · [Contents](#contents) · [Next](#interpret-a-failed-tunnel)

---

### Interpret a failed tunnel

Start with the first error in Tunnel Doctor. Several causes can appear during the same investigation.

| Observation | Next check |
|---|---|
| Address already in use | Identify the listener. Choose a free local port and update the client URL. |
| SSH server refuses forwarding | Confirm forwarding policy and allowed destinations with the server owner. |
| Destination refuses connection | Confirm service address, port and listener from the correct side of the tunnel. |

Review proposed fixes individually. A port conflict does not justify editing server policy. Follow the normal change process for any privileged operation.

![The lab shows a forwarding refusal and a busy local port. Each requires a separate check.](images/handbook/trace.png)

*Figure 31 · The lab shows a forwarding refusal and a busy local port. Each requires a separate check.* [Full size](images/handbook/trace.png)

[Previous](#choose-a-forwarding-direction) · [Contents](#contents) · [Next](#check-name-resolution)

---

### Check name resolution

Open **Tools → Network tools**, select **DNS lookup**, enter `localhost` and run the lookup. A typical response contains `127.0.0.1`, `::1` or both.

Repeat with an authorized hostname. Record the returned addresses and which machine performed the lookup. Compare with the expected service record. A successful lookup establishes name resolution only.

**Next check** · If the name resolves but the application fails, verify its expected port and protocol. An SSH host may use different DNS servers from your workstation.

![The DNS lookup uses localhost so the example can be repeated without a remote system.](images/handbook/dns.png)

*Figure 32 · The DNS lookup uses localhost so the example can be repeated without a remote system.* [Full size](images/handbook/dns.png)

[Previous](#interpret-a-failed-tunnel) · [Contents](#contents) · [Next](#8-kubernetes-health-checks)

---

## 8. Kubernetes health checks

Open **Kube**. It runs on the **active tab** - any host where `kubectl` works (your director host, a jump host with OIDC kubeconfig, WSL).
In the updated 1.1.30 candidate, switching terminals or reconnecting clears the Kube form and results. Use **Contexts** to check the host’s configured clusters. For list queries, an empty context uses the host default and an empty namespace can include all namespaces.

**Before a change**, turn off MultiExec. Enter an explicit context and namespace, then select the resource. Check the host, tab ID, context, namespace and resource in the confirmation. Cancel if any item differs from the work order. The application cannot verify which physical site a context name represents. Verify the terminal prompt and the staged command before pressing Enter. Use Ctrl+C to discard it in a standard shell.

Choose an action in the panel. The literal command is shown above the output and
saved to the command history, ready to copy into a runbook.

| Read-only actions (run on the SSH exec channel, nothing is typed into your terminal) |
|---|
| Health sweep · Nodes · Pods · Not running · Restarting · Warnings · Top pods · Deployments · Services · PVCs · Logs · Prev. logs · Describe · Contexts |

The **health sweep** runs nodes, not-running pods, restarts > 3, warning events, top pods, unbound PVCs, failed Helm releases and Flux
objects that are not ready, with a summary line.

Double-click a pod name in the output to select it, then **Prev. logs** requests the previous container log. If the container runtime has already
discarded the previous log (common in CrashLoopBackOff), Kube shows the current container's log, which may lack the original failure, and says so.

**Changing actions** - *Rollout restart*, *Delete pod*, *Scale* - are only **typed** into the terminal for you to review and press Enter.
DVSynq never runs them silently. Check the context, namespace and resource name before confirming.

> **Try it**
> Check `kubectl config current-context` and `kubectl auth can-i list pods -n prod-demo` on the target. Run the sweep. Treat Forbidden as missing visibility. Record what was skipped.

![Kube runs checks through the active session.](images/1.1.23/kube.jpg)

*Figure 33 · Kube runs checks through the active session.* [Full size](images/1.1.23/kube.jpg)

[Previous](#check-name-resolution) · [Contents](#contents) · [Next](#investigate-a-restarting-pod)

---

### Investigate a restarting pod

1. Set the context and namespace. Sort the findings by restart count and identify the affected pod and container.
2. Compare current and previous logs. Use Describe and Events to locate the last termination, exit code and probe failures.
3. Record timestamps, pod name and namespace. If the container has no previous instance, use events and current logs. Keep restart or delete actions separate from evidence collection.

Example commands Kube shows (literal, per site):

```bash
kubectl --context alpha9-11-k8s1-oidc get pods -n alpha9-prod-app-1131 -o wide
kubectl --context alpha9-11-k8s1-oidc -n alpha9-prod-app-1131 logs app-fm-fileserver6-7d9f5 --all-containers --timestamps --previous --tail=300
kubectl --context charlie9-11-k8s1-oidc get events -n charlie9-prod-app-1131 --field-selector type=Warning --sort-by=.lastTimestamp
```

**Ask Brain** sends the result to DVSynq Brain for possible causes and suggested checks. Review the data first and verify any suggestion independently. CLI: [`dvsynq kube`](#18-command-line-reference).

![Previous container logs help distinguish startup failures from later crashes.](images/1.1.23/logs.jpg)

*Figure 34 · Previous container logs help distinguish startup failures from later crashes.* [Full size](images/1.1.23/logs.jpg)

[Previous](#8-kubernetes-health-checks) · [Contents](#contents) · [Next](#read-a-kubernetes-cli-result)

---

### Read a Kubernetes CLI result

Use a saved SSH session with the intended cluster context. The release test used `prod-demo` and a pod called `crashy`. Substitute your own approved lab values.

```powershell
dvsynq kube ALPHA9 -n prod-demo
dvsynq kube ALPHA9 previous -n prod-demo --pod crashy
```

**Read the two results separately.** The health sweep returned 1 for an unhealthy pod. The log command returned 0 because it retrieved text. Its fallback notice identifies the current container as the source.

The application reported `connection refused` for `postgres-db:5432`. Check endpoints, listener readiness and the event timeline before assigning a cause. A successful retrieval does not establish that the service recovered.

![The test console shows the fallback notice, actual log command and refused database connection.](images/handbook/kubecli.png)

*Figure 35 · The test console shows the fallback notice, actual log command and refused database connection.* [Full size](images/handbook/kubecli.png)

[Previous](#investigate-a-restarting-pod) · [Contents](#contents) · [Next](#9-monitor-hosts-with-pulse)

---

## 9. Monitor hosts with Pulse

Open **Pulse**. Every open tab is probed **read-only on the SSH exec channel** (nothing appears in your terminal): load per CPU, memory used,
disk use of `/` and `/var`, uptime, failed systemd units, hostname, plus link latency. Tunnels are listed with their state.

| Level | Load per CPU | Memory | Disk |
|---|---|---|---|
| ok | below 1.0 | below 85 % | below 85 % |
| warn | 1.0 or more | 85 % or more | 85 % or more (or any failed unit) |
| crit | 2.0 or more | 95 % or more | 95 % or more |

Pulse refreshes every 30 s while visible (*auto*), or click **Probe now**. Click a card to open that tab. **Insight** asks DVSynq Brain for the root
cause of every host that is not OK.

CLI: `dvsynq monitor ALPHA9 BRAVO9 --watch 30`.

> **Try it**
> Start a 30-second watch over two SSH hosts. Compare warnings with `df -h / /var` on the same host. Press Ctrl+C in the console to end the watch.

![Pulse brings host metrics into one table.](images/1.1.23/pulse.jpg)

*Figure 36 · Pulse brings host metrics into one table.* [Full size](images/1.1.23/pulse.jpg)

[Previous](#read-a-kubernetes-cli-result) · [Contents](#contents) · [Next](#monitor-from-powershell)

---

### Monitor from PowerShell

Open a new console with the DVSynq CLI on PATH. Use one snapshot for automation and watch mode for observation.

```powershell
dvsynq monitor ALPHA9 BRAVO9
$LASTEXITCODE
dvsynq monitor ALPHA9 BRAVO9 --watch 30
```

Read the exit code immediately after the single snapshot. **0** means OK, **1** warning and **2** critical. Stop watch mode with Ctrl+C.

**Interpretation** · Check the host label, collection time and the metric behind a warning. Repeat the sample to separate a brief spike from sustained pressure. Record connection failures as gaps in coverage.

![A console snapshot shows the monitored hosts and the measurements used to assess their health.](images/handbook/clihealth.png)

*Figure 37 · A console snapshot shows the monitored hosts and the measurements used to assess their health.* [Full size](images/handbook/clihealth.png)

[Previous](#9-monitor-hosts-with-pulse) · [Contents](#contents) · [Next](#10-set-up-dvsynq-brain)

---

## 10. Set up DVSynq Brain

1. Open **Settings → AI agent**. Select the provider first. Switching providers clears unsaved key input. For OpenRouter, click **Sign in with OpenRouter** and approve the browser request to save a key.
2. For OpenAI, choose **Continue with ChatGPT** and review the requested plan permissions. Plan usage needs an eligible ChatGPT Plus or Pro account and your consent in the browser. If 1.1.30 or earlier showed "Invalid authorize request" (`ext_agent_host_id`), update to 1.1.31: it sends the host identifier and callback address in the form OpenAI requires. An API key from platform.openai.com works without browser sign-in. Pick an existing registration or add an account. Click **Use account** for a connected registration.
3. For Google and Microsoft, follow the next two pages. For other hosted services choose **Open API key portal**, sign in there and paste a key. Alternatively, switch to OpenRouter if it offers your model. That changes the service handling requests and billing.
4. Click **Browse**, select a model and choose **Test connection**. Check the result and click **Save**. Start a new chat before switching contexts. A test sends a short request that can incur charges.

**Privacy** · Sign-in stores a credential immediately. Browser sessions take priority over saved keys. Sign out to use an API key again. Review attached data and terminal context before sharing them with a model.

![OpenAI offers ChatGPT plan sign-in and a separate API key option.](images/1.1.24/openai.jpg)

*Figure 38 · OpenAI offers ChatGPT plan sign-in and a separate API key option.* [Full size](images/1.1.24/openai.jpg)

[Previous](#monitor-from-powershell) · [Contents](#contents) · [Next](#sign-in-with-google-for-gemini)

---

### Sign in with Google for Gemini

1. Choose **gemini** and expand **Desktop app registration**. Select **Open registration portal**. Use an authorized Google Cloud project with the Generative Language API enabled.
2. Configure consent and authorized test users as needed. Create an OAuth client of type **Desktop app** and download its JSON. Keep this file private.
3. Select **Load Google Desktop JSON**. Verify the project ID. Click **Sign in with Google**. Review the Cloud Platform permission, which extends beyond Gemini, before granting it. An API key is available as an alternative.
4. Return to DVSynq, select an available model, test and save. If blocked, check project permissions, consent settings and the correct signed-in account.

**Example** · Use a dedicated development project and ask “Explain the difference between a Kubernetes pod and a deployment without using tools.”

![Select Desktop app registration to load a Google OAuth client file.](images/1.1.24/gemini.jpg)

*Figure 39 · Select Desktop app registration to load a Google OAuth client file.* [Full size](images/1.1.24/gemini.jpg)

[Previous](#10-set-up-dvsynq-brain) · [Contents](#contents) · [Next](#sign-in-with-microsoft-for-azure)

---

### Sign in with Microsoft for Azure

1. Choose **azure** and expand **Desktop app registration**. Register a public mobile and desktop app in Microsoft Entra. Use the redirect URI `http://localhost/oauth/azure/callback`. DVSynq adds the local port at runtime.
2. Enter the application client ID and, if required, the tenant ID. Your organization must grant the application delegated access and the user appropriate access to the Azure AI resource.
3. In Advanced set `https://RESOURCE.openai.azure.com/openai/v1` using your resource name. Enter the **deployment name** as Model. Choose **Sign in with Microsoft**, finish consent, then test and save.

**Sign out** · Google and Microsoft sign-out removes the session locally. Manage remote consent in your account. ChatGPT sign-out also requests session revocation. Windows protects the local browser session with DPAPI. DVSynq configuration exports exclude browser sessions.

![Microsoft sign-in uses a public desktop client and your Azure resource.](images/1.1.24/azure.jpg)

*Figure 40 · Microsoft sign-in uses a public desktop client and your Azure resource.* [Full size](images/1.1.24/azure.jpg)

[Previous](#sign-in-with-google-for-gemini) · [Contents](#contents) · [Next](#provider-and-credential-reference)

---

### Provider and credential reference

| Provider | Credential or setup |
|---|---|
| OpenRouter | Browser sign-in or `OPENROUTER_API_KEY` |
| OpenAI | ChatGPT (eligible accounts) or `OPENAI_API_KEY` |
| Anthropic | `ANTHROPIC_API_KEY` |
| Gemini | Google desktop OAuth or `GEMINI_API_KEY` |
| Groq | `GROQ_API_KEY` |
| DeepSeek | `DEEPSEEK_API_KEY` |
| Mistral | `MISTRAL_API_KEY` |
| xAI | `XAI_API_KEY` |
| Together | `TOGETHER_API_KEY` |
| Perplexity | `PERPLEXITY_API_KEY` · Enter `sonar` if browsing is unavailable. |
| Fireworks | `FIREWORKS_API_KEY` |
| Cerebras | `CEREBRAS_API_KEY` |
| Azure OpenAI | Entra sign-in or `AZURE_OPENAI_API_KEY`. Use the deployment name. |
| Ollama | Start the server at `http://127.0.0.1:11434/v1` and choose an installed model. |
| LM Studio | Load a model and start the local server at `http://127.0.0.1:1234/v1`. |
| Custom | Set the OpenAI-compatible API base and model. Supply a key if required. For several endpoints, other auth headers or Anthropic-style APIs, see [Add a custom API or locally running AI](#add-a-custom-api-or-locally-running-ai). |

**Example** · For Azure, replace RESOURCE in `https://RESOURCE.openai.azure.com/openai/v1`. Specify the deployment name directly. For local servers, a key is optional unless the server requires authentication.

**Troubleshooting** · For HTTP 401, verify the provider and credential. For 403, check permissions. For 404, check the endpoint and model. If Browse is unavailable, enter the exact model ID. Test checks a chat request. Model support for tools, vision and streaming varies.

[Previous](#sign-in-with-microsoft-for-azure) · [Contents](#contents) · [Next](#add-a-custom-api-or-locally-running-ai)

---

### Add a custom API or locally running AI

Besides the built-in providers you can save any number of your own AI endpoints by name: a company AI gateway, another cloud, or a model server on this PC or a GPU box on your network. They appear in the **Provider** list as **★ name (custom)** or **🖥 name (local)**, and Brain, the AI helpers and the command line use them like any other provider.

**Find local AI** · Settings → AI agent → **🖥 Find local AI**. DVSynq checks the usual ports on this PC (or one host you type, for example a GPU server) and lists every server that answers, with its models:

| Server | Port |
|---|---|
| Ollama | 11434 |
| LM Studio | 1234 |
| llama.cpp server, LocalAI | 8080 |
| vLLM | 8000 |
| Jan | 1337 |
| text-generation-webui | 5000 |
| KoboldCpp | 5001 |
| GPT4All | 4891 |
| Open WebUI | 3000 |
| LiteLLM | 4000 |
| Xinference | 9997 |

Pick a model and choose **Use this**. **Edit first…** opens the full form. Only the host you name is contacted, never a network range. Start the server and load a model before you scan.

**Add custom API** · Settings → AI agent → **+ Add custom API**:

| Field | What to enter |
|---|---|
| Name | How it appears in the Provider list, e.g. *Company AI gateway* |
| Base URL | The API root, e.g. `https://ai.example.com/v1` or `http://127.0.0.1:11434/v1` |
| Protocol | **OpenAI-compatible** (`/chat/completions`, most servers and gateways) or **Anthropic Messages** (`/messages`) |
| Send key as | `Authorization: Bearer` · `api-key` header (Azure-style gateways) · `x-api-key` · a **custom header name** such as `X-Gateway-Key` · **no key** |
| Credentials | **API key**, **Browser sign-in (company SSO)** or **Token printed by a command**, see below |
| API key | Saved in the Windows-protected vault, never in `dvsynq.yaml` or exports without a passphrase |
| Extra headers | One `Name: value` per line, e.g. `X-Tenant: ops`. Shown masked after saving |
| Model | Type it, or **Browse…** the server's list. `auto` picks a working tool-capable model |
| TLS | Leave **verify** on. For a company certificate give its CA `.pem`; untick only for a lab server you trust |

**Credentials** · Choose how DVSynq gets the key for this API:

| Credentials | Use it when | What to enter |
|---|---|---|
| **API key** | The service gives you a fixed key | The key (kept in the vault) |
| **Browser sign-in (company SSO)** | Your organisation signs you in through its identity provider (OAuth 2.0 / OpenID Connect, for example Microsoft Entra ID, Okta, Keycloak, Ping) | **Issuer URL** (the OpenID discovery address), **Client ID** of the app registration your IT team gives you, **Scopes**, and the **Redirect URI** exactly as registered, for example `http://localhost:8400/callback`. Under *More sign-in options*: authorize and token URLs when there is no discovery document, a client secret for confidential apps, and extra parameters such as `prompt=select_account`. **Send** chooses the access token (usual) or the ID token |
| **Token printed by a command** | You already sign in with a company command-line tool that can print a token | The **command**, e.g. `mycli auth token`; a **JSON field** if it prints JSON (for example `accessToken`); how long to reuse a token that carries no expiry |

With browser sign-in, **Save and use** goes straight to **Sign in**: your browser opens the company login page (with MFA if required), and DVSynq listens on the registered redirect port only until you return. The window then shows *Signed in as …*. DVSynq renews the token by itself while the refresh token is valid. Tokens are stored per API in the data folder, protected with Windows DPAPI, and never in `dvsynq.yaml`, exports or the window. **Sign out** forgets them.

The command option runs your command only when a token is needed and keeps the result in memory until it expires; the command's output is never shown or saved.

From a console: `dvsynq login "Company AI"` signs in, `--status` shows who is signed in, `--logout` signs out, and `--no-browser` prints the link to open on another screen.

![Browser sign-in for a company AI API: issuer, client ID, scopes and the registered redirect URI.](images/1.1.36/company-sso-form.jpg)

*Figure 40d · Browser sign-in for a company AI API: issuer, client ID, scopes and the registered redirect URI.* [Full size](images/1.1.36/company-sso-form.jpg)

![After signing in in the browser, the window shows the signed-in user and that the token renews automatically.](images/1.1.36/company-sso-signed-in.jpg)

*Figure 40e · After signing in in the browser, the window shows the signed-in user and that the token renews automatically.* [Full size](images/1.1.36/company-sso-signed-in.jpg)

**Test connection** sends one short request before you save. **Save and use** selects it at once. **Edit this API…** changes a saved one; **Delete** removes it and its key.

**Privacy** · A server on this PC (`127.0.0.1`) is reached directly, never through the AI proxy, so nothing leaves the PC. Secret redaction and subscriber-ID masking stay on for every provider. Model quality matters: Brain works best with models that support tool calling (for example Qwen 2.5, Llama 3.1 or newer, Mistral).

**Command line** · Use a saved custom or local AI for one run only, without changing the saved choice:

```
dvsynq ask "Why are my Kubernetes pods restarting?" --session ALPHA9 --provider "Ollama (this PC:11434)"
```

![Find local AI lists the servers running on this PC with their models.](images/1.1.35/find-local-ai.jpg)

*Figure 40a · Find local AI lists the servers running on this PC with their models.* [Full size](images/1.1.35/find-local-ai.jpg)

![The local server selected as provider: no key needed, Test connection succeeds.](images/1.1.35/local-ai-selected.jpg)

*Figure 40b · The local server selected as provider: no key needed, Test connection succeeds.* [Full size](images/1.1.35/local-ai-selected.jpg)

![A company gateway that takes its key in a named header, with an extra tenant header.](images/1.1.35/custom-api.jpg)

*Figure 40c · A company gateway that takes its key in a named header, with an extra tenant header.* [Full size](images/1.1.35/custom-api.jpg)

[Previous](#provider-and-credential-reference) · [Contents](#contents) · [Next](#verify-a-provider-change)

---

### Verify a provider change

1. In **Settings → AI agent**, select the destination provider. Check the endpoint under Advanced when applicable. Use credentials issued for that service.
2. Use **Browse** or enter a model identifier supplied by the selected provider. For Azure, use the deployment name. Avoid carrying a routed model name into a direct provider.
3. Choose **Test connection** and **Save**. Reopen Settings to verify the selection. Start a clean conversation and ask “Reply with the word ready. Use no tools.”

| Symptom | Check first |
|---|---|
| Browser login succeeds but chat fails | API permissions, plan eligibility and selected account |
| The model list is empty | Listing permissions or a manually configured model |
| The response stops midway | Streaming support, proxy timeout and provider limits |

Never put an API key in chat. A successful text reply verifies only the tested request.

**After an upgrade** · If a previously selected provider is unavailable, the app leaves the custom endpoint empty. Choose a supported provider, test it and save before sending messages.

![Provider, model, approval mode and privacy controls are grouped under AI agent.](images/handbook/settings.png)

*Figure 41 · Provider, model, approval mode and privacy controls are grouped under AI agent.* [Full size](images/handbook/settings.png)

[Previous](#add-a-custom-api-or-locally-running-ai) · [Contents](#contents) · [Next](#ask-a-question-and-check-spelling)

---

### Ask a question and check spelling

Open **Brain** (**Ctrl+Shift+A**) and ask in plain English: *"why are my pods restarting on ALPHA9?"*, *"my tunnel to 6443 fails - fix it"*,
*"compare fileserver6 config on ALPHA9 and BRAVO9"*, *"make a MOP of what we did"*. Brain reads screens, runs commands, traces logs, opens sessions,
manages tunnels, SFTP, the knowledge base and the UI itself - showing each step in a timeline.

- In Brain, click a spelling suggestion to replace one word. English suggestions run locally using a frequency list derived from pyspellchecker 0.9.1 (MIT, see `dvsynq/static/vendor/spelling-LICENSE.txt`). Drafts are never silently rewritten by this feature.

> **Try it**
> Type “Plese chek the connection” and click the suggestion for one word. Review hostnames and command flags manually. Enter sends the prompt and Shift+Enter starts a new line.

![Spelling suggestions appear near the draft. Select a suggestion to apply it.](images/1.1.23/spelling.jpg)

*Figure 42 · Spelling suggestions appear near the draft. Select a suggestion to apply it.* [Full size](images/1.1.23/spelling.jpg)

[Previous](#verify-a-provider-change) · [Contents](#contents) · [Next](#check-a-proposal-before-approval)

---

### Check a proposal before approval

Use a lab tab with a known working directory. Open Brain with **Ctrl+Shift+A**. Ask “Show the current working directory on this Linux tab using pwd.”

1. Check that the proposal names exactly one intended terminal.
2. Read the complete command. Reject any extra steps you did not request.
3. If approved, compare the terminal output with the answer. For `pwd`, expect the current path in that shell. If the shell is waiting for input, resolve that first.

**When to stop** · A busy terminal, changed context, unexpected target or ambiguous command is a reason to reject and ask again. Keep manual broadcast off during the exercise.

![The lab approval card for pwd shows the command and target before execution.](images/handbook/approve.png)

*Figure 43 · The lab approval card for pwd shows the command and target before execution.* [Full size](images/handbook/approve.png)

[Previous](#ask-a-question-and-check-spelling) · [Contents](#contents) · [Next](#review-every-ai-shell-command)

---

### Review every AI shell command

- AI shell commands require approval in every mode. The only exception is one you give yourself: [Approve read-only for this task](#keep-talking-while-brain-works). Check the target list before approving. Edits trigger a fresh review. A command runs once per approved terminal using its current shell and working directory. Output combines stdout and stderr. The terminal may show an exit-status marker. If a command times out, check the tab before considering a retry.
- Read-only still blocks changes. Auto and console `--yes` apply only to eligible non-terminal operations. Use an interactive console to approve terminal commands. Manual typing, background monitoring and file transfers retain their existing workflows.

#### DVSynq Agents - approval modes
| Mode | What Brain may do |
|---|---|
| **Read-only** | Only safe reads · any change is refused. |
| **Ask before changes** (default) | Shell commands and changes require an approval card with the exact command, the reason and its impact. |
| **Auto** | Shell commands and **dangerous** actions (restarts, deletes, `rm -rf`, service stops, reboots...) always ask. |

You can edit the command in the card before approving. Rejected commands are never run.

**Privacy** · Check identifier masking in Settings. Review anything sent to a model, including terminal output, attachments and retrieved text. Masking cannot guarantee removal of all secrets.

> **Try it**
> In a clean Linux lab shell ask “Propose pwd on this tab only.” Reject the first proposal and check that nothing ran. Ask again, verify the command and approve once. Watch the terminal for the command and output. Check the shell prompt before a retry.

![An approval card for pwd in the Sandbox terminal. This example was rejected.](images/1.1.23/review.jpg)

*Figure 44 · An approval card for pwd in the Sandbox terminal. This example was rejected.* [Full size](images/1.1.23/review.jpg)

[Previous](#check-a-proposal-before-approval) · [Contents](#contents) · [Next](#keep-talking-while-brain-works)

---

### Keep talking while Brain works

The message box stays open during a task, also while an approval card is waiting. What **Enter** does depends on the moment, and the main button always says it:

| Situation | Enter (main button) | Ctrl+Enter (second button) |
|---|---|---|
| Brain is idle | **Send** | Send |
| Brain is working | **Queue**: runs when the current task has finished | **Send now**: Brain reads it at once and changes course |
| An approval card is waiting | **Send now**: the card is declined, nothing runs, and Brain follows your message | **Queue** |

*Send now* cuts off a model answer in progress. A command that is already running in the terminal finishes first.

**Queue** · Queued messages are listed above the message box. Edit ✎, move up ↑, remove ✕ or **Send now** each one. After **Stop** or a provider error the queue pauses, so nothing more runs until you press **Resume**. It holds up to 50 messages.

**Stop** · Press **Stop**, or **Esc** in an empty message box. Text already written stays in the chat. A command that was already sent may still be running in the terminal: press **Ctrl+C** there.

**Answer an approval card**

- **Approve** (Alt+Y) or **Reject** (Alt+N). Dangerous actions can only be approved with the button.
- **Reject with a note…** tells Brain what to do instead, in the same step.
- **Approve read-only for this task** appears on read-only commands. Further read-only commands on the same terminal then run without asking and are marked *pre-approved*, until this task ends. Changes, dangerous commands, other terminals, and anything that prints credentials (Kubernetes secrets, private keys, kubeconfig) still ask.

**What it does, and why** · Every command card explains itself in three parts:

| Part | Written by | Use it to |
|---|---|---|
| **What it does** | the AI | read the intention in plain words |
| **Why it is needed** | the AI | see how it serves your request, and the expected impact |
| **Step by step** | DVSynq, from the command itself, without AI | check the AI: each part of the pipe, namespace, cluster context, files written, and whether it changes something |

If the AI left its part out, choose **Ask AI to explain first**: nothing runs, and the command comes back with an explanation. If you edit the command, the AI's text no longer applies and is struck through; the edited command is explained again before it runs. The step-by-step reading knows common Linux, Kubernetes, Helm and network commands. It says so when it does not know a program.

**Have it checked by somebody else**

- **Copy command + summary** copies the command, both explanations, the steps, target, risk and impact as one text. **Command only** copies just the command.
- **Save to Downloads** writes the same text as a Markdown file to the Downloads folder of your PC. **Open** in the message shows the folder.
- Both stay available after you answered. The text then also has the outcome.
- **⇩** at the top of the panel saves the **whole chat** (Markdown, text or JSON) or **all commands + summaries** to Downloads. It can also copy the whole chat.

A saved chat holds the terminal output that Brain read, such as host and user names. Look through it before you share it.

![Every command card says what it does, why it is needed, and what each step does.](images/1.1.38/command-summary.jpg)

*Figure 44e · Every command card says what it does, why it is needed, and what each step does.* [Full size](images/1.1.38/command-summary.jpg)

**Current tab first** · A message works on the tab that is current when you send it. The line above the message box names it, and the task stays there even if you look at another tab meanwhile. If Brain wants another tab, you decide:

- **A command** on another tab shows *Not your current tab*, with **Run on …**, **Use … instead** (you review the same command on the current tab) and **Reject**.
- **Reading a screen, files or closing a tab** elsewhere shows *Use another tab?*, with **Allow … for this task** or **Stay on …**. A refusal covers the rest of the task.
- Name a tab in your message ("check tab 2", "compare with BRAVO", "all tabs") and Brain may read it without this question. Its commands still ask.
- If the task's tab is closed, Brain stops and asks. It never moves to another tab by itself.
- Tabs whose name, folder or host contains *prod*, *production*, *prd* or *live* get a red **PRODUCTION** label on the card. The label depends on the name, so check the target line as well.

![A command for another tab: run it there, use the current tab instead, or reject.](images/1.1.38/other-tab.jpg)

*Figure 44d · A command for another tab: run it there, use the current tab instead, or reject.* [Full size](images/1.1.38/other-tab.jpg)

**Edit and versions** · Point at any of your messages and choose ✎, or press **↑** in an empty message box for the last one. The chat continues from that message and the earlier branch is kept: switch with **‹ 1/2 ›**. ↻ under an answer retries it and keeps both. Editing does not undo commands that already ran.

**Nothing gets lost** · Close or reload the window during a task and the chat, the waiting card, the queue and your unsent text come back. If the connection to the engine drops, the text stays in the box.

**Conversations 🕘** · Search, rename, star ☆ to keep on top, open or delete. Click the model name under the title to change the model.

![Typing a new instruction while an approval waits: Enter sends it now and nothing runs.](images/1.1.38/type-during-approval.jpg)

*Figure 44a · Typing a new instruction while an approval waits: Enter sends it now and nothing runs.* [Full size](images/1.1.38/type-during-approval.jpg)

![Queued messages can be edited, moved, removed or sent now.](images/1.1.38/queue.jpg)

*Figure 44b · Queued messages can be edited, moved, removed or sent now.* [Full size](images/1.1.38/queue.jpg)

![An edited message with its two versions.](images/1.1.38/edit-versions.jpg)

*Figure 44c · An edited message with its two versions.* [Full size](images/1.1.38/edit-versions.jpg)

[Previous](#review-every-ai-shell-command) · [Contents](#contents) · [Next](#attach-evidence-to-a-conversation)

---

### Attach evidence to a conversation

**Attach files**, drag and drop, or paste a screenshot (Ctrl+V) - logs, images (vision models see them · text-only models get local OCR text),
PDF, DOCX, XLSX, PPTX, ZIP of configs, the terminal's own output (**term**).

#### AI helpers everywhere
Diagnose tab, Explain selection, Analyse search results, AI in Filter lines and Compare tabs, `#` natural-language-to-command in the command bar,
quick chips (K8s health, Analyze screen, Tunnel doctor, MOP), conversation history, export (MD/TXT/JSON), regenerate, Stop.

> **Try it**
> Attach a sanitized error excerpt and ask “Quote the failing line, identify what remains unknown and propose one read-only check.” Confirm each quoted line against the source. Start a fresh conversation when changing environments.

![Attachment previews in a test conversation.](images/1.1.23/attach.jpg)

*Figure 45 · Attachment previews in a test conversation.* [Full size](images/1.1.23/attach.jpg)

[Previous](#keep-talking-while-brain-works) · [Contents](#contents) · [Next](#11-diagnose-with-insight)

---

## 11. Diagnose with Insight

Choose **AI → Insight**. Start with **Safe diagnosis** when you already have evidence and want to control what leaves the workstation. Other workflows can involve agent tools and command approvals.

| Investigation | Evidence to check |
|---|---|
| Analyze the active screen | Current tab, visible errors and surrounding lines |
| Investigate pod restarts | Context, restart count, events and previous logs |
| Check hosts | Named targets, gaps in coverage and sample times |
| Diagnose a tunnel | Bind address, destination and server policy |
| Review certificates | Expiry date and days left for each certificate, worked out by DVSynq |
| Trace an ID | Matching lines, timestamps and source tabs |

**Certificate expiry.** Ask, for example, *Find certificates expiring in 30 days in /etc/pki/tls and ~/certs*. The Brain uses the certificate check: DVSynq reads each certificate's expiry date with `openssl` on the host and counts the days left from the host's own clock, so the answer lists exactly the certificates that are expired or due within the limit. Separate folders with spaces, or with commas when a folder name contains a space. Without folders it checks /etc/ssl, /etc/pki/tls, /etc/kubernetes/pki, /etc/nginx, /etc/letsencrypt/live and ~/certs. The check runs in the terminal after you approve it, like every other command.

**Exercise** · Trace a synthetic ID such as `REQ-1042`. Compare clocks and time zones before ordering events. Ask for the earliest observed failure and its source line.

![The evidence-only action is separated from workflows that can use tools.](images/handbook/insight.png)

*Figure 46 · The evidence-only action is separated from workflows that can use tools.* [Full size](images/handbook/insight.png)

[Previous](#attach-evidence-to-a-conversation) · [Contents](#contents) · [Next](#safe-diagnosis)

---

### Safe diagnosis

1. Select **AI → Safe diagnosis**, or choose **Safe diagnosis** in Brain. The other Insight workflows can use agent tools. Safe diagnosis has no tools or shell access.
2. Paste existing output, or select **Use last 300 lines** to copy a snapshot from the indicated tab. The snapshot keeps at most 24,000 characters. Remove unrelated data, command history and internal identifiers. Add an optional question of up to 500 characters.
3. Select **Review locally**. Check the masked question, source and numbered observations. Blank lines are omitted. Line numbers refer to the review, in input order. Pattern matches can include quoted or historical errors.
4. Stop here to keep the investigation local. Copy or save a plain-text report if needed. Review the tab title and report for private data before sharing.

**Example** · Paste `Last State: OOMKilled` followed by a line containing `CrashLoopBackOff`. Inspect both signals. The restart alone does not establish what exhausted memory.

![A sample incident with memory and restart signals. A sensitive line was removed.](images/1.1.27/safe.jpg)

*Figure 47 · A sample incident with memory and restart signals. A sensitive line was removed.* [Full size](images/1.1.27/safe.jpg)

[Previous](#11-diagnose-with-insight) · [Contents](#contents) · [Next](#read-an-ai-incident-report)

---

### Read an AI incident report

Check the displayed provider, model and host. With **auto**, the provider selects a model during analysis. If policy permits sharing, choose **Approve and send to AI**. Masking can miss private data. The model receives the displayed question and evidence with analysis instructions. Existing chat, saved credentials and other tabs are excluded from the evidence.

- Review approval is single-use and expires in five minutes. If the model or account changes, preview again.
- For each possible cause, select a line number and check the observation. A valid reference does not prove the interpretation. Compare the alternative and identify missing evidence.
- Treat all returned text as untrusted advice. No command, remediation or rollback runs from this view. Review any proposed action independently under your change process.
- If the provider fails, requests a tool or returns invalid citations, the local review remains available. Select **Edit evidence** and review again to retry.

![Sample response from a simulated provider. The citations focus the matching input lines.](images/1.1.27/findings.jpg)

*Figure 48 · Sample response from a simulated provider. The citations focus the matching input lines.* [Full size](images/1.1.27/findings.jpg)

[Previous](#safe-diagnosis) · [Contents](#contents) · [Next](#turn-evidence-into-a-handover)

---

### Turn evidence into a handover

Use the Kubernetes console example to prepare a short incident update. Keep the original log and add its time zone and source before distributing an excerpt.

| Field | Example handover |
|---|---|
| Scope | Lab namespace `prod-demo`, pod `crashy`. Other workloads were not assessed. |
| Observation | Startup log reports a refused connection to `postgres-db:5432`. |
| Limitation | Previous logs unavailable. The displayed lines came from the current container. |
| Hypotheses | The service may have no ready endpoints, or its listener may be unavailable. |
| Next evidence | Compare endpoints and readiness events at the incident time. |
| Decision | Cause unconfirmed. No remediation performed. |

**Before closing** · Ask a peer to trace each observation to a source. Record the verified cause, action owner and recovery evidence separately. Keep generated recommendations out of the list of completed actions.

![The Knowledge panel can retain a local reference document. The example handover above illustrates a reporting format.](images/handbook/evidence.png)

*Figure 49 · The Knowledge panel can retain a local reference document. The example handover above illustrates a reporting format.* [Full size](images/handbook/evidence.png)

[Previous](#read-an-ai-incident-report) · [Contents](#contents) · [Next](#12-search-local-knowledge)

---

## 12. Search local knowledge

**Memory → Knowledge**: upload runbooks, MOPs and screenshots (↥) or drop them into `%APPDATA%\DVSynq\kb` - new and changed files are picked up automatically.
Supported: PDF (scanned ones are OCR'd locally), DOCX, XLSX, PPTX, Markdown, images (PNG/JPG/GIF/BMP/WEBP/TIFF - local OCR) and any Notepad++ text file
in any encoding and with any extension. Search shows passages with a citation `document:line (page/sheet/slide)` · click to open the document at that line.
Brain answers from your runbooks with the same citations and says so when the answer is not in them.

> **Try it**
> Add a Markdown file containing “Demo queue maintenance window is Sunday 03:00 UTC.” Search for the exact phrase. Open the citation and verify the source file and time before relying on an answer.

![A knowledge result opens at the cited passage.](images/1.1.23/citation.jpg)

*Figure 50 · A knowledge result opens at the cited passage.* [Full size](images/1.1.23/citation.jpg)

[Previous](#turn-evidence-into-a-handover) · [Contents](#contents) · [Next](#verify-an-ocr-result)

---

### Verify an OCR result

Import a non-sensitive screenshot or scanned page into **Memory → Knowledge**. Use a file with a known, distinctive line. Wait for indexing and search for that phrase.

1. Open the result and check the file name and page.
2. Compare the extracted text with the original. Pay attention to zeros, the letter O, hyphens and spaces.
3. If the result is incomplete, use a clearer scan or a text export. Preserve the original for verification.

**Before reuse** · Never execute a command copied from OCR until you have checked each character. Local extraction and sending evidence to an AI provider are separate operations.

![A document preview displays text recovered from a test image.](images/handbook/ocr.png)

*Figure 51 · A document preview displays text recovered from a test image.* [Full size](images/handbook/ocr.png)

[Previous](#12-search-local-knowledge) · [Contents](#contents) · [Next](#follow-a-citation-to-its-source)

---

### Follow a citation to its source

Search for a distinctive phrase in an indexed document. Open a match to review the surrounding lines. Check whether the source applies to the same version and environment.

**Example question** · “Which prechecks are required for this procedure? Give the source document and quote the matching line.”

A highlighted passage helps locate evidence. If the text describes a different release, mark the mismatch. If there is no applicable source, record the gap and leave the step pending.

![A matching passage is highlighted within a longer source document from the search test.](images/handbook/result.png)

*Figure 52 · A matching passage is highlighted within a longer source document from the search test.* [Full size](images/handbook/result.png)

[Previous](#verify-an-ocr-result) · [Contents](#contents) · [Next](#reuse-previous-commands)

---

### Reuse previous commands

**Memory → Command history** lists every command DVSynq ran or sent for you, with source (*cmdbar, flow, agent, kube, transfer, cli*), session, host
and exit code. Search, filter by source, show each command once (*unique*), click to put it in the command bar, ▶ to review the receiving terminal before running it, 📋 to copy.
Brain can search it too ("what did I run on DELTA9 last time?"), and so can `dvsynq history`.

> **Try it**
> Run `dvsynq history kubectl --unique` in PowerShell. Review the saved cluster and namespace before reusing a command. Avoid putting credentials on a command line.

![Search the local history and inspect the source before reusing a command.](images/1.1.23/history.jpg)

*Figure 53 · Search the local history and inspect the source before reusing a command.* [Full size](images/1.1.23/history.jpg)

[Previous](#follow-a-citation-to-its-source) · [Contents](#contents) · [Next](#13-automate-with-flow)

---

## 13. Automate with Flow

- **Snippets:** saved commands by folder · click to run on the active tab, Shift+click for the ticked tabs, ★ to pin to the button bar.
  Placeholders build commands from choices: `kubectl --context {{context:alpha9-11-k8s2-oidc|alpha9-11-k8s1-oidc|charlie9-11-k8s1-oidc}} -n {{namespace}} logs {{pod}}`.
- **Macros:** tab menu → record, then replay on any tab.
- **Python scripts** (SecureCRT style): the `dt` API opens sessions, sends text, waits for prompts, runs commands and reads output.
- **MultiExec** toggle.

> **Try it**
> Save `kubectl -n {{namespace}} get pods` as a lab snippet. Supply `prod-demo` and verify the target before execution. Record a short macro with `hostname` and replay only in a compatible shell. Review Python scripts as executable code.

![A reusable snippet can take inputs at run time.](images/1.1.23/snippet.jpg)

*Figure 54 · A reusable snippet can take inputs at run time.* [Full size](images/1.1.23/snippet.jpg)

[Previous](#reuse-previous-commands) · [Contents](#contents) · [Next](#run-a-local-script-example)

---

### Run a local script example

Open **Tools → Scripts**. Create a test script with just these two statements.

```python
dt.log("Local script started")
dt.log("No remote commands requested")
```

Run the script and check the script output for both messages in order. This example only writes log messages. It does not require a remote command. Save the script if you intend to reuse it.

**Before adding automation** · Review Python code and imports as carefully as any local program. Scripts can interact with sessions. Confirm the current prompt, host and expected response before adding any send or execute step. Never store passwords in script text.

![The script editor and output area show a two-message exercise using dt.log.](images/handbook/script.png)

*Figure 55 · The script editor and output area show a two-message exercise using dt.log.* [Full size](images/handbook/script.png)

[Previous](#13-automate-with-flow) · [Contents](#contents) · [Next](#14-manage-credentials-in-vault)

---

## 14. Manage credentials in Vault

Tools → **DVSynq Vault**: an identity holds a username plus a password or key file. Point many sessions at one identity and change the password once.
Secrets are encrypted with Windows DPAPI for your Windows user for saved credentials. Check logs and reports for sensitive terminal output before sharing.

> **Try it**
> Use one lab identity on two sessions. Reconnect after updating the identity and test both. Windows user protection ties stored secrets to the original account. Use protected export for migration.

![Create a reusable identity and assign it to a session.](images/1.1.23/vault.jpg)

*Figure 56 · Create a reusable identity and assign it to a session.* [Full size](images/1.1.23/vault.jpg)

[Previous](#run-a-local-script-example) · [Contents](#contents) · [Next](#15-write-a-method-of-procedure)

---

## 15. Write a method of procedure

Ask Brain to *"create a MOP of what we did"*, or Tools → **New MOP**. Exports: **TXT** (Notepad++ friendly - UTF-8 with BOM, CRLF, ASCII rules, every command
on its own line), PDF, HTML, Markdown, `.sh` and `.ps1`. Commands are always literal. Reports (health checks, sweeps) are saved as filterable HTML.
All carry the DVSynq AI footer.

> **Try it**
> Create a document called “Pod health baseline”. Include scope, prechecks, commands, expected output, stop conditions and recovery steps. Export TXT for peer review. Inspect commands and remove sensitive output before distributing an executable script.

![Create a method of procedure (MOP) from the steps of a task.](images/1.1.23/mop.jpg)

*Figure 57 · Create a method of procedure (MOP) from the steps of a task.* [Full size](images/1.1.23/mop.jpg)

### MOPs go into Memory automatically

Every new MOP, from the New MOP window or from Brain, is also saved as an article in the local RAG folder:

```
%APPDATA%\DVSynq\kb\MOP
```

Memory search and Brain can find and cite it straight away. You don't need to upload it, and the folder stays on this PC. Passages Brain uses in an answer are sent to the AI provider you chose, as with any Memory document.

![New MOP window with the Memory option.](images/1.1.33/mop-new.jpg)

*Figure 57a · Leave Memory ticked to file the MOP in the local RAG folder.* [Full size](images/1.1.33/mop-new.jpg)

![Memory search finds the MOP that was just created.](images/1.1.33/mop-memory.jpg)

*Figure 57b · The new MOP is the first result, with a citation to its line.* [Full size](images/1.1.33/mop-memory.jpg)

| Situation | What DVSynq does |
|---|---|
| You make the same MOP again (same title and environment) | Replaces its article, so answers never cite an old version. Earlier files stay in Documents. |
| You edited the article yourself | Keeps your version and saves the new MOP with a number |
| Same title for another site | Keeps one article per environment |
| A MOP should not be searchable | Untick **Memory** in the New MOP window |
| No MOP should be saved | Settings → General → clear **save every new MOP to Memory** |

[Previous](#14-manage-credentials-in-vault) · [Contents](#contents) · [Next](#make-a-user-cheat-sheet)

---

### Make a user cheat sheet

A cheat sheet is a one-page quick reference: commands grouped by topic, each with a line on what it does, plus tips. Open Tools → **New cheat sheet**, the 🗒 button in **Documents**, or ask Brain: *"make a cheat sheet of the kubectl commands for BRAVO"*.

- In the **Commands** box write one command per line as `command :: what it does`. Start a line with `##` to begin a new section such as `## Logs`.
- Formats: **Markdown**, **TXT** for Notepad++, **HTML** with sections side by side (prints well and opens in Word) and **PDF**.
- **Let AI write it** passes the title, environment and audience to Brain, which writes literal commands with your real cluster and namespace names.

Like a MOP, every new cheat sheet is also filed in the local RAG folder, so Memory search and Brain find and cite it:

```
%APPDATA%\DVSynq\kb\Cheatsheets
```

Making the same cheat sheet again (same title and environment) replaces its article; one you edited yourself is kept and the new one gets a number. Untick **Memory** in the window to skip one, or clear **save every new cheat sheet to Memory** in Settings → General to skip them all.

![The New cheat sheet window: one command per line with what it does, sections start with ##.](images/1.1.34/cheatsheet-dialog.jpg)

*Figure 57c · The New cheat sheet window: one command per line with what it does, sections start with ##.* [Full size](images/1.1.34/cheatsheet-dialog.jpg)

![The HTML cheat sheet: sections side by side, commands in dark blocks, tips at the end.](images/1.1.34/cheatsheet-html.jpg)

*Figure 57d · The HTML cheat sheet: sections side by side, commands in dark blocks, tips at the end.* [Full size](images/1.1.34/cheatsheet-html.jpg)

![Memory search finds the new cheat sheet first, from the Cheatsheets folder.](images/1.1.34/cheatsheet-memory.jpg)

*Figure 57e · Memory search finds the new cheat sheet first, from the Cheatsheets folder.* [Full size](images/1.1.34/cheatsheet-memory.jpg)

[Previous](#15-write-a-method-of-procedure) · [Contents](#contents) · [Next](#16-arrange-your-workspace)

---

## 16. Arrange your workspace

Every panel can be resized, docked left/right/bottom, stacked as tabs, split into panes or floated as a window. Drag a panel's tab to move it, or use its ⋮ menu.
**View ▾** shows or hides panels and docks. **Focus** (**Ctrl+Shift+Z**) hides all panels. **Reset view** (**Ctrl+Shift+0**) restores the default.
The layout is saved and restored across restarts. **Layouts** saves sets of open tabs.

**Command palette** (**Ctrl+Shift+P**) finds any action, session, snippet or theme by name.

> **Try it**
> Dock Connect on the left and Brain on the right. Open your lab tabs and save their layout. Toggle focus mode twice. If a dock goes missing, reset the view with Ctrl+Shift+0.

![A workspace with docked panes and two file listings.](images/1.1.23/workspace.jpg)

*Figure 58 · A workspace with docked panes and two file listings.* [Full size](images/1.1.23/workspace.jpg)

[Previous](#make-a-user-cheat-sheet) · [Contents](#contents) · [Next](#save-and-reopen-a-layout)

---

### Save and reopen a layout

Arrange two lab sessions side by side. Open **Layouts** and save the current set with a descriptive name such as **Lab comparison**.

Close the test tabs only after saving any work. Reopen the layout and verify each connection with `hostname`. Review any configured startup commands before reopening sessions.

**What to expect** · A layout is a convenient way to reopen tabs. A running process, unsaved shell input and scrollback are not a session backup. Save any required output independently.

![The empty Layouts dialog offers the option to save the current set of tabs.](images/handbook/layouts.png)

*Figure 59 · The empty Layouts dialog offers the option to save the current set of tabs.* [Full size](images/handbook/layouts.png)

[Previous](#16-arrange-your-workspace) · [Contents](#contents) · [Next](#17-themes-and-accessibility)

---

## 17. Themes and accessibility

Open **Settings → General** or use the theme control on the toolbar. Choose from 12 themes. Preview the background, highlights and cursor in a working tab.

| Theme | Look | Terminal (CLI) background |
|---|---|---|
| **DVSynq** (default) | Midnight Black, Electric Cyan, Neon Violet | `#07090D` |
| **Windows light** | Windows system colors and accent | `#FFFFFF` with darker text |
| **System** | Follows Windows light/dark mode live | white in light mode, `#0C0C0C` in dark mode |
| Windows dark | Windows 11 dark | `#0C0C0C` (Campbell) |
| GitHub light | Light grey UI | near-white `#FAFAFA` (One Half Light) |
| Midnight | Deep blue-black | `#0B0E14` |
| Solarized light / dark | Solarized | `#FDF6E3` / `#002B36` |
| Dracula | Dracula | `#282A36` |
| Nord | Nord | `#2E3440` |
| High contrast | Black, yellow and cyan | `#000000` |
| Matrix | Green on black | `#000800` |

Terminal colours follow the app theme (*Match app theme*), or pick any scheme separately (White, One Half Light, Campbell, PuTTY classic, ...).
**Windows High Contrast** mode always wins: the whole UI switches to your system colours and the CLI to a matching high-contrast scheme.

Settings also cover fonts, scrollback, copy-on-select, right-click paste, highlight rules, logging, keep-alive, tab colours, PuTTY/WinSCP paths and the AI provider.

![Choose an application theme and a terminal color scheme.](images/1.1.23/theme.jpg)

*Figure 60 · Choose an application theme and a terminal color scheme.* [Full size](images/1.1.23/theme.jpg)

[Previous](#save-and-reopen-a-layout) · [Contents](#contents) · [Next](#choose-colors-that-stay-readable)

---

### Choose colors that stay readable

Use the tab menu to assign a color. Pair it with a clear session name such as `LAB / Reader`. Check the selected-tab indicator against the background in both focused and unfocused states.

1. Open **Settings** and choose a theme and terminal color scheme.
2. Compare normal text, warnings, selection and the cursor. Adjust keyword highlighting so names and numbers remain legible.
3. Use the formatting controls to enlarge output. Try Page view for reading paragraphs and a fixed-width terminal for tables.

Always confirm the text label and target count before sending a command. Color is a supplementary cue.

![The tab color picker helps distinguish open sessions. The session name remains the primary identifier.](images/handbook/theme.png)

*Figure 61 · The tab color picker helps distinguish open sessions. The session name remains the primary identifier.* [Full size](images/handbook/theme.png)

[Previous](#17-themes-and-accessibility) · [Contents](#contents) · [Next](#18-command-line-reference)

---

## 18. Command-line reference

With the PATH option selected, the installer adds `dvsynq` to PATH (it is `dvsynq.cmd` next to `DVSynq.exe`). Output can be piped and redirected. Session names match the
session name or `Folder/Name`, case-insensitively · saved passwords, keys and Vault identities are used, otherwise you are asked (never echoed).

| Command | What it does |
|---|---|
| `dvsynq` | Opens the DVSynq window and returns the prompt. |
| `dvsynq connect ALPHA9` | Opens ALPHA9 in the running window (or starts DVSynq with it). |
| `dvsynq sessions` / `dvsynq sessions --json` | Lists saved sessions by folder. |
| `dvsynq kube ALPHA9 -n prod-demo` | Health sweep · exit code 1 if pods are not running. |
| `dvsynq kube ALPHA9 previous -n prod-demo --pod crashy` | Previous container logs. Other actions: `nodes pods notrunning restarts events top deploy svc pvc logs describe contexts` · `--context alpha9-11-k8s1-oidc`. |
| `dvsynq monitor ALPHA9 BRAVO9 CHARLIE9 DELTA9 --watch 30` | Pulse table (exit 0 ok / 1 warn / 2 crit without `--watch`). |
| `dvsynq sftp ALPHA9 ls /var/log` | Directory listing (falls back to SCP when there is no SFTP). |
| `dvsynq sftp ALPHA9 get /var/log/messages C:\Temp\messages` | Download. |
| `dvsynq sftp ALPHA9 put C:\Temp\fix.yaml /home/opsuser/fix.yaml` | Upload. `dvsynq scp ...` forces SCP. |


Use `dvsynq --help` for the complete list. Run one example at a time. Uploads write to the remote destination.

![The CLI test exercises the console entry point and saved session commands.](images/handbook/cli.png)

*Figure 62 · The CLI test exercises the console entry point and saved session commands.* [Full size](images/handbook/cli.png)

[Previous](#choose-colors-that-stay-readable) · [Contents](#contents) · [Next](#cli-chat-history-and-backup)

---

### CLI chat, history and backup

| Command | What it does |
|---|---|
| `dvsynq ai --session ALPHA9` | Interactive DVSynq Brain chat in the console (`/reset`, `/exit`). |
| `dvsynq ask "Why are my Kubernetes pods restarting?" --session ALPHA9` | One question · tool steps and approvals in the console. |
| `dvsynq ask "Find certificates expiring in 30 days" --session ALPHA9` | Lists expired and expiring certificates with exact days left. Approve the check at the prompt. |
| `dvsynq ask "Analyse these logs and identify the root cause" --attach C:\Temp\fileserver6.log` | Review and redact the file before sending it. |
| `dvsynq ask "Compare configuration across all four sites" -s ALPHA9 -s BRAVO9 -s CHARLIE9 -s DELTA9` | Compare four sessions. |
| `dvsynq ask "Generate a health check report" --session ALPHA9` | Saves an HTML report in Documents. |
| `dvsynq history kubectl --unique` | Command history · `--source agent`, `--json`. |
| `dvsynq config` / `dvsynq config --path` | Shows `dvsynq.yaml` / its path. |
| `dvsynq version` | `DVSynq AI 1.1.29`. |

**Approvals in the console:** a change prints the command, its impact and asks `approve? [y/N]`. `--yes` applies only to eligible non-terminal steps. Shell commands always require approval. Without a console (piped input) changes are rejected. `--mode readonly`, `--mode ask` or `--mode auto` overrides the mode for one run.

Use `dvsynq --help` or add `--help` after a subcommand for options. Open a fresh Windows console after installing. Use quotes around session names containing spaces.

```powershell
dvsynq config --export ".\lab-backup.json"
dvsynq config --import ".\lab-backup.json" --skip-secrets
```

The second command imports configuration. Run it only on the intended workstation after backing up current settings.

[Previous](#18-command-line-reference) · [Contents](#contents) · [Next](#19-configuration-and-storage)

---

## 19. Configuration and storage

The default user data folder is `%APPDATA%\DVSynq` (Tools → *Data folder* · `dvsynq config --path`). Override with the `DVSYNQ_HOME` environment variable
or `DVSynq.exe --data-dir D:\DVSynqData`.

| File / folder | Contents |
|---|---|
| `dvsynq.yaml` | All settings, human-editable (edit while DVSynq is closed). A broken file is set aside as `dvsynq.yaml.corrupt-<time>` and DVSynq starts with defaults and a warning. No secrets. |
| `dvsynq.db` | SQLite command history (DVSynq Memory). |
| `secrets.json` | Passwords and API keys, encrypted with Windows DPAPI. |
| `sessions.json`, `identities.json`, `tunnels.json`, `snippets.json`, `macros.json`, `layouts.json` | Sessions, vault, tunnels, Flow and layouts. |
| `kb\` | Your knowledge-base documents (drop files here). |
| `documents\` | MOPs and reports. |
| `logs\` | Session logs. |
| `agent\` | Brain conversations. |

> **Try it**
> Open the path returned by `dvsynq config --path`. Back up your data before editing settings. Restrict access to transcripts, history, attachments and exported reports.

![Console output for configuration and backup operations.](images/1.1.23/config.jpg)

*Figure 63 · Console output for configuration and backup operations.* [Full size](images/1.1.23/config.jpg)

[Previous](#cli-chat-history-and-backup) · [Contents](#contents) · [Next](#20-windows-keyboard-shortcuts)

---

## 20. Windows keyboard shortcuts

Press **Ctrl+/** for a searchable guide. In the desktop app, select **Edit → Pass Ctrl keys to shell** to restore terminal control sequences for shell editors. Browsers may reserve shortcuts such as Ctrl+W and Ctrl+T.

| Keys | Action |
|---|---|
| Ctrl+F, Ctrl+H | Find, replace. In a terminal, Replace opens a separate editable copy with Copy and Save actions. |
| F3, Shift+F3 | Next or previous match, wrapping at either end |
| Ctrl+Shift+H | Show the all-tabs search field even when the toolbar is hidden. Enter lists results. |
| F4, Shift+F4 | Next or previous result in the Search panel |
| Ctrl+G | Go to a line in output or an editor |
| Ctrl+N, Ctrl+T, Ctrl+O | New session, quick connect, open a text file |
| Ctrl+S | Save terminal output, the current file or the editable copy |
| Ctrl+Tab, Ctrl+Shift+Tab | Next or previous tab. Ctrl+PgDn and Ctrl+PgUp also work. |
| Ctrl+1 through Ctrl+8, Ctrl+9 | Jump to a numbered tab or the last tab |
| Ctrl+W, Ctrl+F4 | Close the active terminal using its confirmation setting |
| Ctrl+A, Ctrl+C, Ctrl+V | Select all, copy selection, paste. Ctrl+C without a terminal selection sends an interrupt. |
| Ctrl+X, Ctrl+Z, Ctrl+Y | Cut, undo and redo in editable fields |
| Ctrl+plus, Ctrl+minus, Ctrl+0 | Adjust terminal size or reset just the zoom |
| Ctrl+comma | Settings |

Search supports case, whole words, match counts and JavaScript regular expressions. Enable Regex to use capture groups such as `$1` in a replacement. Escape dismisses search. Ctrl+Shift+F also searches the active tab.

![The searchable shortcut guide opens with Ctrl+/.](images/1.1.23/keys.jpg)

*Figure 64 · The searchable shortcut guide opens with Ctrl+/.* [Full size](images/1.1.23/keys.jpg)

[Previous](#19-configuration-and-storage) · [Contents](#contents) · [Next](#additional-shortcuts)

---

![Ctrl+Shift+Space: find an open terminal by name, host or status.](images/1.1.31/guide/switch-terminal.jpg)

*Figure 63a · Ctrl+Shift+Space: find an open terminal by name, host or status.* [Full size](images/1.1.31/guide/switch-terminal.jpg)

![Help → Keyboard shortcuts: the searchable list of Windows shortcuts.](images/1.1.31/guide/keyboard-guide.jpg)

*Figure 63b · Help → Keyboard shortcuts: the searchable list of Windows shortcuts.* [Full size](images/1.1.31/guide/keyboard-guide.jpg)

### Additional shortcuts

| Shortcut | Action |
|---|---|
| Ctrl+Shift+P | Command palette |
| Ctrl+Shift+D | Duplicate tab |
| Ctrl+Shift+G | Grid view on/off |
| Ctrl+Shift+B | Multi-tab command mode |
| Alt+1 … Alt+9 | Jump to tab 1-9 |
| Ctrl+Shift+U | Check tunnels and proxy |
| Ctrl+Shift+M | MultiExec |
| Ctrl+F2 / F2 | Toggle bookmark / next bookmark |
| Ctrl+Shift+L | Filter lines |
| Ctrl+Shift+K | Compare tabs |
| Ctrl+Shift+Y | Text workbench |
| Ctrl+Shift+E | Explain selection with AI |
| Ctrl+Shift+I | Import sessions / restore configuration |
| Ctrl+Shift+X | Export configuration (backup) |
| Alt+F, E, V, S, T, A, W, H | Open the File, Edit, View, Session, Tools, AI, Window, Help menu |
| Ctrl+F1 | Show / minimise the quick-access toolbar |
| F1 | User guide |
| Ctrl+Shift+A | Brain panel |
| Ctrl+Shift+S | Transfer panel |
| F5 (in a Transfer pane) | Upload / download the selection |
| Ctrl+Shift+Z | Focus terminals |
| Ctrl+Shift+0 | Reset view |
| Ctrl+Shift+C / Ctrl+Shift+V | Copy / paste in the terminal |
| Ctrl+S | Save in the remote editor |
| Enter / Shift+Enter | Send / new line in Brain |

**If a shortcut fails** · Click the intended pane. Check **Edit → Pass Ctrl keys to shell** and turn it off for Windows-style editing. Try the desktop window when a browser intercepts a shortcut.

[Previous](#20-windows-keyboard-shortcuts) · [Contents](#contents) · [Next](#21-troubleshooting)

---

## 21. Troubleshooting

| Symptom | What to do |
|---|---|
| "native window unavailable" | Install the Microsoft Edge WebView2 Runtime, or start with `DVSynq.exe --browser`. |
| AI says "no API key" | Open Settings → AI agent. Sign in or provide a key for the selected provider. For a local endpoint, check its authentication settings. |
| AI model "no longer available" | Try model *auto*, then test the connection. |
| `kubectl` asks for an OIDC login | Brain shows the device-login URL and code as a toast · finish the login in your browser and ask again. |
| Transfer says SFTP is not available | Use *Auto* or *SCP* - DVSynq falls back to SCP for hosts without the SFTP subsystem. |
| Tunnel will not start | Tunnels → Tunnel Doctor (port in use, `AllowTcpForwarding no`, unreachable destination...). |
| A panel disappeared | View ▾ → tick the panel, or Reset view (Ctrl+Shift+0). |
| `dvsynq` not found in cmd | Re-run the installer with *Add the dvsynq command to PATH*, then open a new terminal. |
| Check the install | `DVSynq.exe --smoke` (exit code 0 = OK) or `DVSynq.exe --selftest`. |

Built-in help: Memory → Knowledge contains this product's user guide, troubleshooting, tunnels and PROD quick reference, which you can search locally. Brain also needs a working model.

| Symptom | Next check |
|---|---|
| Approved command appears delayed | Inspect the target tab for a prompt, timeout or active foreground program. Verify completion before resubmitting. |
| Unexpected SSH host key | Stop and verify the change independently with the host owner. |
| No spelling suggestion | Try a common English typo in the Brain draft. Check technical terms manually. |
| Missing Kubernetes metrics | Check authorization and availability of the metrics API. Missing data does not imply zero usage. |

[Previous](#additional-shortcuts) · [Contents](#contents) · [Next](#22-release-verification)

---

## 22. Release verification

Use the [release page](https://github.com/dheer629/DVSynq/releases/latest) to locate the Windows downloads and SHA256SUMS.txt. Check each downloaded file against its matching line before opening it.

| Check | Expected result |
|---|---|
| Version | Run `dvsynq version` in a new console. Confirm 1.1.29. |
| Installation | Run `DVSynq.exe --smoke` from the application directory. Expect exit code 0. |
| Shell | Connect to `local://`. Run `hostname` and verify your workstation name. |
| Settings | Open AI agent. Confirm the 16 available providers. Select the intended one before testing. |
| Restore | Check the session folder, provider, model and endpoint before connecting. |

[Build and integration runs](https://github.com/dheer629/DVSynq/actions/workflows/ci.yml) · [Windows launch checks](https://github.com/dheer629/DVSynq/actions/workflows/gui.yml).

The guide uses lab systems and simulated AI responses. Test the credentials and access permissions for your environment separately. [Report an issue](https://github.com/dheer629/DVSynq/issues/new) with redacted steps, the version and observed behavior.

![A command-line connection check from the automated release suite.](images/1.1.23/cli.jpg)

*Figure 65 · A command-line connection check from the automated release suite.* [Full size](images/1.1.23/cli.jpg)

[Previous](#21-troubleshooting) · [Contents](#contents)

---
