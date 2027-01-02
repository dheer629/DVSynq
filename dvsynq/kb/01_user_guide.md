# DVSynq AI User Guide

DVSynq AI is an intelligent terminal for Windows: sessions in a tree as in SuperPuTTY, tunnels, file transfer, Kubernetes tools
and Brain, an AI assistant that asks before every command. The window shows sessions, terminals and one box. The rest appears when you need it.

## The box at the top (Ctrl+Shift+P or Ctrl+T)
Type a host (`user@host:port`), a command (`pod logs`), a document, or what you want to do (`screenshot`, `compare`, `theme`). Up and Down choose, Enter opens,
Esc goes back to the terminal. `?` at the start asks Brain. The dot shows the colour of a command: green only reads, orange can change, red can destroy.
Nothing chosen here runs on a server by itself: a library command opens filled in, a saved command is typed at the prompt, and you press Enter there. A saved command with several lines is shown first and asks.
It finds single settings too (`scrollback`), commands you sent before, whole folders, and words with typing mistakes. `lw1` finds lon-web-01.
Start with `@` for hosts only, `/` for commands, `>` for features and settings. The right arrow shows what else you can do with the chosen line, the left arrow goes back.
What you use often comes first. That list stays on this PC; type `forget` to empty it.
Features that are in no menu are found here too. Help (F1) → All features lists every one of them.

## Tab colours
Every tab gets its own colour (tab, terminal frame, pane header, status bar). Tab menu -> Colour... for swatches, custom, Auto or none.
Settings -> Tab colours: every tab its own colour, one colour per site folder, or off. Alt+1..Alt+9 jump to tabs 1-9.

## Multi-tab command mode (Ctrl+Shift+B)
The Multi-tab bar at the bottom picks target tabs: coloured chips, All, None, Invert, or a site folder (PROD/ALPHA).
Type mode: Enter types the command into every selected terminal. Collect mode: Enter runs it on every selected tab in parallel
and shows the results side by side in the Multi-run panel (differences highlighted, copy/save/compare with Brain).
Dangerous commands ask for confirmation with their impact. Start with # to let DVSynq Brain run and compare on the selected tabs.

## Kubernetes
Open with View → Kubernetes or Ctrl+Shift+4. Fill context (optional) and namespace (empty = all), then: Health sweep, Nodes, Pods,
Not running, Restarting, Warnings, Top pods, Deployments, Services, PVCs, Logs / Prev. logs / Describe (pod name; double-click
a pod in the output to pick it). Commands run in the active tab's terminal and are shown literally.
- Health sweep: nodes, pods not running or not fully ready, restarts, events, memory, volumes, Helm, Flux. "Not checked" with ? means no permission, not installed or no answer. It never means healthy.
- Find the blocker: names the Flux or Helm object at the start of a chain, why it failed, what waits for it and the next commands. CLI: `dvsynq kube web-01 blocker -n <namespace>`.
- Certificates: certificates in the secrets of one namespace, expired first, wrong names, missing secrets. No key is shown. CLI: `dvsynq kube web-01 certs -n <namespace>`.
- Certificate of an address: Tools → Check YAML or a certificate → Certificate. CLI: `dvsynq cert example.net:443 --via web-01`.
Rollout restart / Delete pod / Scale are only typed into the terminal - review and press Enter yourself.
CLI: `dvsynq kube web-01 -n <namespace>` and `dvsynq kube web-01 previous -n <namespace> --pod <pod>`.

## Health
View → Health shows every open host: load per CPU, memory, disk (/ and /var), uptime, failed systemd units and latency, plus
tunnel state. Warn at load 1.0/CPU, 85% memory or disk; critical at 2.0/CPU or 95%. It runs only when you choose Probe now, visibly in each terminal.
"Diagnose" asks Brain for the root cause of anything not OK. CLI: `dvsynq monitor web-01 web-02 --watch 30`.

## File transfer (SFTP and SCP) - WinSCP style
Two panes: Local (this PC) and Remote (the tab's host). Drag files/folders between them (recursive), drop files from Explorer onto either
pane, drag remote files out to Explorer. Ctrl/Shift multi-select, Upload -> / <- Download buttons, Ctrl+C then Ctrl+V on the other side, F2 rename, Del delete, F5 refresh, double-click to open a folder or
transfer a file. Wide view docks Transfer full-width. Existing files are never overwritten without asking, also when files are dropped from Explorer or renamed.
Protocol selector: Auto (SFTP; asks before it uses SCP when the server has no SFTP subsystem), SFTP, or SCP.
CLI: `dvsynq sftp web-01 ls|get|put ...`, `dvsynq scp ...` forces SCP.

## Memory - command history
Memory panel -> Command history: every command sent from the command bar, snippets, Brain, Kubernetes, Transfer
and the CLI, with session, host and exit code (stored in dvsynq.db). Click to reuse, ▶ to run on the active tab.
CLI: `dvsynq history <words> [--source agent|cmdbar|kube|transfer|cli|flow] [--unique]`.

## Command line (dvsynq)
`dvsynq` opens the window; `dvsynq connect web-01` opens a tab in the running window; `dvsynq sessions`;
`dvsynq ask "Why are my Kubernetes pods restarting?" --session web-01`; `dvsynq ai` for a console chat;
`dvsynq config` shows dvsynq.yaml. AI shell commands require interactive approval even with `--yes`. That flag covers eligible non-terminal steps only.

## Configuration
Settings live in `dvsynq.yaml` in the data folder (`%APPDATA%\DVSynq`). Edit it while DVSynq is closed, or use Settings.
Secrets are never written there (they stay encrypted in secrets.json).

## Layout of the window
- Top: logo, the switch Normal / DevOps, six menus, and the box for hosts, commands and actions.
- Bottom right, in the status bar: AI on / off and Safe on / off.
- Left: Sessions (folders), Tunnels, Snippets (with macros and scripts).
- Center: terminal tabs. View → Tabs, Grid, Split vertical, Split horizontal.
- Right, opened from View or Tools: Brain (Ctrl+Shift+A), File transfer (Ctrl+Shift+8), Kubernetes, Health, Memory (documents and command history), Documents.
- Off at first, turned on in View: command bar, format bar, toolbar with all buttons (Ctrl+F1). DVSynq remembers the bars you turn on.
- Status bar: connection status, latency (SSH keepalive RTT), bytes, log/recording indicators.

## Connect to a host
Type `user@host:port` or `ssh -p 2222 user@host` in the box at the top and press Enter. Prefix with `telnet://`, `raw://`, `serial://COM3@115200` or `local://` for other protocols. The second line, "Connect and save", stores it as a session.

## Sessions and folders
- New session: sidebar "+" button or Ctrl+N. Fields: name, folder (use `/` for nesting, e.g. `PROD/ALPHA`), protocol, host, port, username, authentication (auto, password, key, agent/Pageant), key file (PuTTY .ppk, OpenSSH or .pem, no conversion needed), identity (credential vault), jump host (another saved SSH session used as bastion).
- Advanced: startup commands (one per line, sent after login), logon actions (SecureCRT expect/send pairs), SSH tunnels started with the session, X11 forwarding (needs VcXsrv/Xming on the PC, display `localhost:0`), agent forwarding, auto-reconnect, session logging, keyword highlighting, tab color, environment variables, terminal type, encoding.
- Right-click a session: Connect, Connect in new window, Edit, Duplicate, Delete, Move to folder, Open in PuTTY/WinSCP, Copy as ssh command.
- Drag & drop sessions between folders.
- Passwords are stored only if "save password" is ticked; they are encrypted with Windows DPAPI for your Windows user.

## Credential vault (identities)
File → Credential vault. An identity holds username + password or key file. Point many sessions to one identity; change the password once.

## Importing sessions
File → Import sessions:
- PuTTY saved sessions (Windows registry) including port forwardings, X11, agent forwarding, proxy, compression, Backspace key, bell, character set, environment, cursor, title, closing, logging, serial parameters. Not: window size, fonts, colours, passwords.
- SuperPuTTY `Sessions.XML` (folders preserved).
- MobaXterm `.mxtsessions` or `MobaXterm.ini` (SSH, Telnet, RDP, VNC, serial, folders).
- SecureCRT: the Sessions folder (`%APPDATA%\VanDyke\Config\Sessions`) or a zip of it.
- OpenSSH `~/.ssh/config` (HostName, User, Port, IdentityFile, ProxyJump, Local/Remote/DynamicForward).
- DVSynq JSON export.
## Damaged files and automatic copies
DVSynq keeps the last saved copy of sessions, settings and passwords in `backups\auto\` in the data folder, and one copy of sessions and settings for each of the last seven days with a change. If a file is damaged, for example after a power cut, it uses its newest good copy and says so. The damaged file stays beside it, with `corrupt` in its name.

## Newer versions
**Help → Is there a newer version?** asks GitHub once, when you click. DVSynq never looks by itself. Run the new Setup over the old version: sessions and settings stay, open connections end. **About DVSynq → Check the files** shows whether the installation is complete.

## Export / import the configuration (backup, new PC)
- File → **Export configuration** saves `DVSynq-config-<date>.json` to Downloads.
  - It holds sessions + folders, the credential vault, tunnels, snippets (incl. pinned hot buttons), macros, layouts and settings.
  - Saved passwords and API keys are added only when you set a passphrase, and are then encrypted.
- File → **Import sessions / restore configuration** → DVSynq configuration: Merge (default) or Replace.
  - Enter the passphrase if the file has passwords. A wrong one imports nothing.
  - The current configuration is first saved to `%APPDATA%\DVSynq\backups\`.
- CLI: `dvsynq config --export FILE [--passphrase P]`, `dvsynq config --import FILE [--replace] [--passphrase P | --skip-secrets]`.
- Other formats: sessions-only JSON and an OpenSSH config (Export dialog links).

## Tabs
- Right-click a tab: Duplicate, Reconnect, Rename, Color, Start/stop logging, Record macro, Save scrollback, Save as session, Close.
- Ctrl+Tab / Ctrl+Shift+Tab switch tabs, Ctrl+W closes, Ctrl+Shift+D duplicates, Ctrl+F searches the scrollback.
- Tick the checkbox on tabs to put them in the broadcast group.
- Copy on select and right-click paste work like PuTTY (configurable). Several lines are shown before they are pasted, red commands first; hidden characters are taken out.

## Mirror your typing (MultiExec) and command bar
- Press Ctrl+Shift+B and select the terminals. Choose Mirror my typing, or press Ctrl+Shift+M, and confirm the list. It mirrors typing only to that group. Changing selection, leaving the group, losing a connection or reloading stops mirroring. Disable it before typing credentials.
- A snippet keeps its initial destinations. If delivery stops, inspect each terminal before retrying. Earlier commands can already have run.
- Command bar (View → Command bar): type a command and press Enter. It goes to the current terminal, or to the selected ones in Multi-tab. History with Up/Down.
- Start the command bar line with `#` to ask the AI to write the command for you (it is inserted, not executed).

## Snippets, command builder and button bar
- Snippets panel: saved commands in folders. Click to send to the active tab, Shift+click to send to selected tabs.
- Placeholders: `{{namespace}}`, `{{pod}}`, `{{context:prod-cluster|test-cluster}}` open a form before sending (choices after `:` separated by `|`).
- Pin a snippet to the button bar (star icon) for one-click access.

## Macros
Tab menu → Record macro, type, then Stop and name it. Replay from the Snippets panel (Macros section) on any tab. Timing is preserved (max 2 s per step).

## Scripts (SecureCRT style)
Tools → Commands → Scripts. Python scripts with the `dt` object:
`dt.open(session)`, `dt.send(tab, text)`, `dt.sendline(tab, text)`, `dt.wait_for(tab, regex, timeout)`, `dt.run(tab, command)`, `dt.screen(tab, lines)`, `dt.broadcast(text)`, `dt.log(...)`, `dt.sleep(s)`, `dt.tabs()`.
Scripts are stored in `%APPDATA%\DVSynq\scripts`.

## SFTP browser
Open it with Ctrl+Shift+8, or let it open with every SSH tab (Settings). Navigate, upload (button or drag files in), download, rename, delete, mkdir, chmod, open a file in the built-in editor (Ctrl+S saves back; encoding and line ends stay, and it asks when somebody else changed the file meanwhile), "Tail in terminal", "Analyze with AI".

## Tunnels (MobaSSHTunnel)
Sidebar → Tunnels. Types: Local (-L), Remote (-R), Dynamic SOCKS5 (-D). Start/stop, autostart at launch, Diagnose (Tunnel Doctor). Tunnels can also be attached to a session (start with the tab).

## Network tools
Tools → Network tools: ping, TCP port check, port scanner (ranges like `8000-8100`), DNS lookup, which process holds a local port, find a free port.

## Keyword highlighting
Settings → Highlighting. Regex rules with ANSI colors (`1;31` bold red, `1;33` yellow, `32` green, `36` cyan, `35` magenta). Not applied inside full-screen apps (vim, top, less).

## Logging
Per session or global. Logs go to `%APPDATA%\DVSynq\logs` with a time before each line: when the line was finished, for a command the moment of Enter. Settings → General: milliseconds and time zone, UTC, or no times. Corrections while typing are applied, a progress bar is one line, full-screen programs (vi, top) are only mentioned. File → Session logs lists and opens them.

## Times beside terminal lines
Type `times` in the box at the top. Each line shows when it was finished, also lines that are there already. Click a time to choose: time, milliseconds, date, seconds since the line before, UTC. The times are in the margin and not in copied text; "Copy with times" and the export can add them.

## Layouts
File → Session layouts: save the open tabs and view, restore later. The last layout is restored at startup (setting).

## External tools
RDP and VNC sessions launch mstsc / vncviewer. Configure PuTTY and WinSCP paths in Settings to open sessions there.

## JWT decoder
Tools → Text tools → Token (JWT): paste a token (Keycloak / Entra / OIDC). Shows header, claims, expiry, roles, groups. Signature is not verified (offline).

## Documents and MOPs
**Tools → Check YAML or a certificate** checks YAML before a commit: broken YAML (also inside a ConfigMap), double keys, numbers that must be text, selectors, and with the version before also changes that Kubernetes refuses (field is immutable). It runs nothing. CLI: `dvsynq check-yaml FILE --old OLD`.

**Tools → Check a MOP** validates a procedure from Memory, Documents, an attached file (Word, PDF, Markdown, text, HTML, script) or pasted text: missing rollback or verification, blanks, typographic characters, unsafe or misspelled commands, passwords. It needs no AI and runs nothing. Compare it with a template, save a report, or let Brain review the content. In a console: `dvsynq check-mop FILE`.

Documents panel lists MOPs and reports. Formats: `.txt` (Notepad++ friendly, CRLF), `.pdf`, `.html` (print / open in Word), `.md`, `.sh`, `.ps1`. Ask the agent "make a MOP of what we just did".
Every new MOP is also saved to the `MOP` folder of the knowledge base (local RAG), `%APPDATA%\DVSynq\kb\MOP`, so search and Brain find it at once. Creating the same MOP again (title + environment) replaces it there; a copy you edited is kept. Turn it off in Settings → General, or untick **Memory** in the New MOP window.

## Command line
`DVSynq.exe --browser` (Edge app window), `--port N`, `--data-dir PATH`, `--smoke` (installation checks), `--selftest` (end-to-end tests), `--version`.

## Review and format output
Use − and + to zoom all open and future tabs, including previous output. Ctrl+0 resets zoom. Choose Sans serif, emphasis and spacing from the format bar (View → Format bar). Page view displays a snapshot with natural spacing. Use Format → Save default to retain changes. Reset clears overrides and Save default persists the reset.

## Keyboard shortcuts
Press Ctrl+/ for the full list, or F1 for Help. Help has tabs for shortcuts, DevOps commands, a command builder, tips and tricks, all features, colours, the command line and troubleshooting, with one search box for everything.

| Keys | Action |
|---|---|
| Ctrl+Shift+P | The box at the top: host, command or action |
| Ctrl+T | The box at the top |
| Ctrl+N | New session |
| Ctrl+W | Close tab |
| Ctrl+Shift+D | Duplicate tab |
| Ctrl+Tab | Next tab |
| Ctrl+F | Find in scrollback |
| Ctrl+H | Replace in an editable copy of terminal output |
| Ctrl+Shift+H | Find across all terminal tabs |
| F3 / Shift+F3 | Next / previous match |
| F1, Ctrl+/ | Help, all keyboard shortcuts |
| Ctrl+Shift+M | Mirror typing on/off |
| Ctrl+Shift+A | AI agent panel |
| Ctrl+Shift+8 | Transfer panel (SFTP, SCP) |
| Ctrl+Shift+S | Save terminal output as |
| Ctrl+Shift+T | Reopen the closed tab |
| Ctrl+P | Print |
| F6, F11 | Next part of the window, full screen |
| Ctrl+Shift+G | Grid view |
| Ctrl+Shift+E | Explain selection with AI |
| Ctrl+= / Ctrl+- | Font size |

## Knowledge base (local document RAG)
- Open **View → Memory** and press ⤒ to upload your runbooks and MOPs: PDF, Word (.docx), Excel (.xlsx), PowerPoint (.pptx), Markdown, text, logs, YAML/JSON, scripts. Several files at once are fine.
- You can also copy files into the KB folder (hover the counter next to "Knowledge base" to see it); they are indexed automatically.
- Extraction, indexing and search run locally. AI features can send retrieved passages to your selected provider. Review sensitive documents before using them with AI.
- Search shows passages with highlighted words and a citation such as `user:runbook.pdf:43 (page 2)`. Click it to open the document at that line; "Open original" opens the PDF or Office file.
- **Ask the agent about …** answers from your documents and cites the passage. Click a source in the answer to open the document at that line. Check it before acting.
- Scanned PDFs and images (PNG/JPG/GIF/BMP/WEBP/TIFF screenshots, whiteboard photos) are read with **local OCR**, offline, and get an OCR badge. Recognition can contain small errors (0/O, l/1).
- Passwords, private keys and password columns are hidden from Brain, not from you. A PDF or picture whose text has one is not sent as a file. This can miss some: keep passwords out of runbooks.
- A second article with the same title gets a number. Uploading a file with the same name replaces the first.
- Any Notepad++ text file works: UTF-8, UTF-8-BOM, ANSI, UCS-2/UTF-16, any line ending, any extension (hosts, .bak, .log.1, .cfg ...).
- Text tools → Workbench → "⇤ file" opens a file and shows its encoding and line endings, like Notepad++'s status bar. Save .txt lets you choose UTF-8 / UTF-8-BOM and CR LF / LF.

## Custom APIs and locally running AI

Settings -> AI agent -> **+ Add custom API** saves your own AI endpoint by name: a company AI gateway, another cloud, or a
model server on this PC or the LAN. Set the base URL, protocol (OpenAI-compatible or Anthropic Messages), how the key is
sent (Authorization Bearer, api-key, x-api-key, a custom header name, or no key), extra headers, model and TLS (company CA
file, or verification off for a trusted lab server). Test connection, then Save and use.
**Find local AI** scans this PC (or one host you name) for Ollama 11434, LM Studio 1234, llama.cpp/LocalAI 8080, vLLM 8000,
Jan 1337, text-generation-webui 5000, KoboldCpp 5001, GPT4All 4891, Open WebUI 3000, LiteLLM 4000 and Xinference 9997,
then adds the model you pick. Local servers are reached directly (no proxy) and nothing leaves the PC.
Command line, for one run: `dvsynq ask "question" --provider "Ollama (this PC:11434)"`.
A custom API's **Credentials** can be an API key, **Browser sign-in (company SSO)** - OAuth 2.0 / OpenID Connect with
issuer URL, client ID, scopes and the registered redirect URI such as http://localhost:8400/callback; Save and use opens
the company login, tokens renew automatically - or a **token printed by a command** (a company CLI; plain text or a JSON
field). Console: `dvsynq login "<name>"`, `--status`, `--logout`.

## Private keys: PuTTY .ppk and AWS EC2 .pem

DVSynq reads PuTTY .ppk keys (PuTTYgen v3 and v2; RSA, Ed25519, ECDSA; with or without a passphrase), OpenSSH keys and
the .pem of an AWS EC2 key pair - no conversion. Session -> Connection -> SSH -> Auth -> **Import key…** copies a key to
%APPDATA%\DVSynq\keys and fills the path. For EC2 set the user (ec2-user for Amazon Linux/RHEL, ubuntu, admin for Debian).
A server that accepts only keys gets a clear message instead of a password prompt.

## Chat with Brain while it works

Every command card says What it does and Why it is needed (from the AI) and Step by step (read by DVSynq without AI). Copy command + summary, or
Save to Downloads, to have it checked elsewhere. Missing explanation: Ask AI to explain first (nothing runs). The save menu at the top of the Brain
panel writes the whole chat, or all commands + summaries, to the Windows Downloads folder.
The message box stays open during a task and while an approval waits. While Brain works, Enter = Queue (runs after the task) and Ctrl+Enter = Send now
(Brain reads it at once). While an approval card waits, Enter = Send now: the card is declined and Brain follows your message. Queue: edit, move up,
remove, send now; it pauses after Stop or an error, press Resume. Esc in an empty box = Stop. Alt+Y / Alt+N = approve / reject. Approval cards also
offer "Reject with a note" and, for read-only commands, "Approve read-only for this task" (same terminal, until the task ends).
Edit any earlier message with the pencil; versions are kept (1/2). Conversations (clock icon): search, rename, star. Click the model name to change it.

Current tab first: a task works on the tab that was current when the message was sent (named above the message box), even if the view changes. Brain asks
before it uses another tab: "Run on X" / "Use <current> instead" for commands, "Allow X for this task" / "Stay on <current>" for reading. Tabs named in the
message ("tab 2", "all tabs", a tab title) may be read without that question; their commands still ask.

## Screenshots

Ctrl+Shift+J or the camera button above the terminal: this terminal, this terminal with earlier output, all tabs, checked tabs, or the whole DVSynq
window. The Screenshots window keeps the pictures: Save to Downloads (PNG), Save as PDF, Copy, Attach to Brain. "Hide IP addresses and user@host"
covers them in terminal pictures; click a picture to black out other parts before sharing.

## Export chats

Brain panel -> save menu -> Export: this chat, chosen chats or all chats; sections: questions and answers, commands, summaries (what and why),
step by step, results; HTML, Markdown, text or JSON; one file or a ZIP with one file per chat. The arrow on a message exports only that question.
Save to Downloads, to a file you choose, or to the end of a log file (.log, .txt, .md). "Copy whole chat to the clipboard" is in the same menu.

## Export terminal output

File -> Export output of terminals, or the tab menu: one, chosen or all tabs; a separate file for each terminal
or all in one file; everything still in the scrollback, the last lines, or only what is visible; to Downloads, a file or folder you choose, the end of
a log file, or the clipboard. "Hide IP addresses and user@host" covers them.

## Colours and hidden commands
Every suggested command has a colour from DVSynq's own rules: green SAFE (only reads), amber CHECK FIRST (changes something, can show
secrets, or is unknown), red NOT SAFE (can delete, stop or restart something). DVSynq has no hidden commands: Kubernetes, Collect, Health, Tunnel
Doctor and Brain all run in a terminal you can see. Brain opens sessions only after you approve them.
