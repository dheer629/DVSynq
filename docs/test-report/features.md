# Features of DVSynq 1.1.56

[Test report](README.md)

This list is read from the running application, so nothing is missing. The tests use every menu entry, shortcut, setting, session page, text tool, theme, provider protocol and AI tool.

## Menus

| Menu | Entries |
|---|---|
| File | New session…, Quick connect, Import sessions / restore configuration…, Export configuration (backup)…, Credential vault…, Session layouts…, Session logs…, Open text file…, Save tab output to file, Export output of terminals…, Print…, Open data folder, Settings… |
| Edit | Copy, Paste, Select all, Find in this tab…, Replace in copy…, Find next, Find previous, Go to line…, Pass Ctrl and Alt keys to shell, Find in all tabs…, Toggle bookmark, List bookmarks, Copy all output, Clear scrollback, Send Ctrl+C |
| Session | New session…, Change Settings…, Tunnels / port forwarding…, Check tunnels, Duplicate session, Reconnect, Rename tab…, Tab colour…, Save as session…, Open file transfer for this session, Record macro, Start logging, Stop logging, Close tab |
| Window | Tabs, Grid, Split vertical, Split horizontal, Find a tab…, Reopen closed tab, Next part of the window, Next tab, Previous tab, Close all tabs |
| View | Minimal look (SuperPuTTY style), Quick-access toolbar (all buttons), Always show host/IP in the session tree, Command bar (bottom), Always start in the minimal view, Sessions, Tunnels, Snippets / Flow, Transfer (SFTP/SCP), Kube, Pulse (monitoring), Memory (knowledge base, history), Documents / MOPs, Hot-button toolbar, Button bar (snippet buttons), Command bar, Tabs, Grid, Split vertical, Split horizontal, Focus terminals, Full screen, Reset view to default, Theme…, AI features, Futuristic look |
| Tools | Command deck…, Command builder…, Last output as table or tree…, Find in all tabs…, Filter lines (grep output)…, Compare tabs (diff)…, Screenshot of this terminal, Screenshots of all tabs, Screenshot of the DVSynq window, Text workbench…, Regex tester…, Multi-tab command mode, MultiExec (mirror keystrokes), New tunnel…, Network tools…, JWT decoder…, Scripts…, New MOP…, Check a MOP…, New cheat sheet…, Command palette… |
| AI | DVSynq Brain (AI assistant), Explain selected output, Diagnose the active tab, Safe diagnosis · Evidence only…, Insight - root cause analysis…, AI settings (provider, key, sign in)…, Turn off AI features |
| Help | Help, Keyboard shortcuts, DevOps commands, Command builder, Tips and tricks, User guide, Troubleshooting, Show the key of every button, Command palette, Releases and updates on GitHub, Open data and log folder, About DVSynq AI |

## Panels

| Panel | What it is for |
|---|---|
| Connect | SSH manager: sessions, folders, import |
| Tunnels | SSH tunnels |
| Flow | workflow automation: snippets, macros, scripts |
| Tools | Vault, network, JWT, logs, MOPs |
| Brain | AI assistant (natural language to CLI); runs DVSynq Agents |
| Transfer | SFTP and SCP |
| Kube | Kubernetes cluster management |
| Pulse | infrastructure monitoring |
| Memory | local RAG knowledge base and command history |
| Documents | Documents and MOPs |
| Search results | Search results (find in all tabs) |
| Multi-run | Multi-run results: one command on many tabs, side by side |

## Session settings

| Page | Settings |
|---|---|
| Session | Host name (or IP), Connection type, SSH, Serial, Other:, Saved session, Close window on exit, Always, Never, Only on clean exit, Tab colour, automatic, Production system, Notes |
| Logging | log all session output to a file (Logs folder) |
| Terminal | implicit CR in every LF, keyword highlighting (errors, warnings, IPs), Local echo, Auto, Force on, Force off |
| Keyboard | The Backspace key, Control-? (127), Control-H |
| Bell | Action on bell, Use global setting, None (bell disabled), Visual bell (flash tab), Beep |
| Features | disable bracketed paste mode, let the server set the tab title (xterm title sequence) |
| Window | Columns, Rows, Lines of scrollback, Window title |
| Appearance | Font, Font size, Cursor appearance, Global, Block, Underline, Vertical line, Cursor blinks, Global, Yes, No |
| Behaviour | Warn before closing, Global setting, Yes, No, reconnect automatically when the connection drops |
| Translation | Remote character set |
| Selection | Right mouse button, Global setting, Paste (PuTTY), Context menu, Copy on select, Global setting, Yes, No |
| Colours | Colour scheme |
| Connection | Seconds between keepalives, reconnect automatically when the connection drops, disable Nagle's algorithm (TCP_NODELAY) |
| Data | Auto-login username, Terminal-type string, Environment variables |
| Proxy | Proxy type, Proxy hostname, Port, Exclude hosts/IPs, consider proxying local host connections, Username, Password, Telnet / local command, Connect this session first, SSH jump host |
| SSH | enable compression |
| Kex & Cipher | Key exchange, Ciphers, MACs |
| Host keys | Preferred types |
| Auth | Method, Private key file, Identity (vault), Password, save the password (encrypted), allow agent forwarding |
| X11 | enable X11 forwarding, X display location |
| Tunnels | local ports accept connections from other hosts, remote ports do the same (SSH-2 only), Forwarded ports, Add new forwarded port, Local, Remote, Dynamic |
| Telnet / Raw |  |
| Automation | Logon actionsexpect => send, Remote commands |
| Serial | Serial line, Speed (baud), Data bits, Parity, Stop bits |
| Local shell | Shell |

## Program settings

| Page | Settings |
|---|---|
| General | App theme, Terminal colours, futuristic look: live header with speed and time online, glow and frame around the terminal, Tab colours, Backup & restore, Window layout, Default protocol, Default username, Keepalive (s), restore last layout at startup, open SFTP panel when an SSH session connects (MobaXterm) - off = plain terminal, like PuTTY, show live latency on tabs (sends an SSH keepalive every 20 s), ask before a red command is sent to a production system, confirm before closing connected tabs, log all sessions, timestamp every log line, save every new MOP to Memory (local RAG folder), save every new cheat sheet to Memory (local RAG folder), PuTTY path, WinSCP path |
| Terminal | Font family, Font size, Scrollback lines, blinking cursor, copy on select (PuTTY), right-click pastes (Shift+right-click for menu) |
| Highlighting | keyword highlighting enabled, Aa, on, Aa, on, Aa, on, Aa, on |
| AI agent | AI features, Provider, Custom & local, Browser, API key, Model, free, tools, Mode, stream replies (with Stop), redact secrets before sending to AI, pseudonymize subscriber IDs (IMSI/MSISDN/IMEI), full output to AI (no truncation, more tokens), send attached images / PDFs to the model (vision); text is always extracted locally, Advanced Base URL Temperature Max tokens (0=auto) Max steps Max output chars Proxy CA bundle (PEM) Timeout (s) Extra dangerous regex Extra safe prefixes, Base URL, Temperature, Max tokens (0=auto), Max steps, Max output chars, Proxy, CA bundle (PEM), Timeout (s), Extra dangerous regex, Extra safe prefixes |

## Right-click menus

| Menu | Entries |
|---|---|
| Session | ▶ Connect, Connect ×N (multi), Change Settings…, Rename…, Tunnels…, Duplicate, Move to folder…, Open in PuTTY, Open in WinSCP, Copy as ssh command, Ask AI about this host, Delete |
| Folder | ▶ Connect all (3), ▶ Connect all in grid, New session here, New subfolder, Rename…, Delete folder (keep sessions), Delete folder AND sessions |

## Keyboard shortcuts

| Keys | Action |
|---|---|
| `Alt / F10` | Show a key on every button, also in dialogs. Type it to press the button |
| `Alt+F / E / V / S / T / A / W / H` | Open a menu. Then type the underlined letter |
| `↑ / ↓ / Enter / Esc` | Move in a menu / choose / close |
| `Shift+F10 / Menu key` | Right-click menu of the terminal, session or panel |
| `F6 / Shift+F6` | Next / previous part of the window |
| `Tab / Ctrl+Tab / Enter / Esc` | In a dialog: next field / next page / main button / close |
| `Ctrl+F` | Find in the current terminal or editor |
| `Ctrl+H` | Replace in an editor or a copy of terminal output |
| `F3 / Shift+F3` | Next / previous match |
| `Ctrl+Shift+H` | Search all terminal tabs |
| `F4 / Shift+F4` | Next / previous result |
| `Ctrl+G` | Go to line |
| `Ctrl+F2 / F2 / Shift+F2` | Toggle / next / previous bookmark |
| `Ctrl+Shift+L` | Filter lines of the output |
| `Ctrl+Shift+K` | Compare two tabs |
| `Ctrl+Shift+Y` | Text workbench |
| `Ctrl+Shift+J` | Screenshot of this terminal |
| `Ctrl+Shift+F10 / F11` | Screenshots of all tabs / of the DVSynq window |
| `Ctrl+N / Ctrl+T` | New session / quick connect |
| `Ctrl+O / Ctrl+S` | Open text / save output or editor file |
| `Ctrl+Shift+S / Ctrl+P` | Save output as (choose type and place) / print |
| `Ctrl+Shift+T` | Reopen the closed tab |
| `Ctrl+W / Ctrl+F4` | Close active session |
| `Ctrl+Shift+Space` | Find an open terminal |
| `Ctrl+Tab / Ctrl+Shift+Tab` | Next / previous tab |
| `Ctrl+PgUp / Ctrl+PgDn` | Previous / next tab |
| `Ctrl+1 … 8 / Ctrl+9` | Tab 1–8 / last tab |
| `Alt+1 … 9` | Tab by its number |
| `Ctrl+Shift+D` | Duplicate the tab |
| `Ctrl+Shift+G` | All terminals in a grid, on and off |
| `Ctrl+Shift+B` | Multi-tab mode: one command for several hosts |
| `Ctrl+Shift+M` | MultiExec: type in several terminals at once |
| `Ctrl+Shift+Z` | Only terminals, on and off |
| `Ctrl+Shift+0` | Put all panels back in their place |
| `Ctrl+Shift+1 … 8` | Sessions, Tunnels, Snippets, Kube, Pulse, Memory, Documents, Transfer |
| `Ctrl+Shift+R` | Reconnect |
| `Ctrl+Shift+O / U` | Change settings / check tunnels |
| `Ctrl+Shift+I / X` | Import / export configuration |
| `Ctrl+Shift+F9` | Start / stop macro recording |
| `Ctrl+Shift+A` | Open or close Brain |
| `Ctrl+Shift+E` | Explain the selected text |
| `Enter / Ctrl+Enter` | Main / second button: Send, Queue or Send now |
| `Shift+Enter` | New line |
| `Alt+Y / Alt+N` | Approve / reject a command |
| `↑ in an empty box` | Edit your last message |
| `Esc in an empty box` | Stop the task |
| `↑ / ↓ / ← / →` | Move / close / open a folder |
| `Enter` | Connect, open or transfer |
| `F2 / Del` | Rename / delete |
| `Alt+Enter` | Settings of the session |
| `F5` | Refresh |
| `Ctrl+C, then Ctrl+V on the other side` | Copy files between this PC and the server |
| `Backspace / Alt+↑` | Folder above |
| `Ctrl+Shift+N` | New folder in a file list |
| `Letters` | Go to the name |
| `Ctrl+A / Ctrl+C / Ctrl+V` | Select all / copy / paste |
| `Ctrl+X / Ctrl+Z / Ctrl+Y` | Cut / undo / redo in text fields |
| `Ctrl+Insert / Shift+Insert` | Copy selection / paste in terminal |
| `Ctrl++ / Ctrl+− / Ctrl+0` | Zoom in / out / restore font size |
| `Ctrl + mouse wheel` | Text size |
| `Ctrl+Shift+Q` | Command deck: DevOps commands filled in from the screen |
| `Ctrl+Shift+9` | Last output as a table or tree |
| `Ctrl + click` | On a pod, IP, service, file …: commands for it |
| `Ctrl+Alt+↑ / ↓` | Previous / next command in the output |
| `Ctrl+Alt+PgUp / PgDn` | Previous / next error |
| `Ctrl+Shift+P / Ctrl+,` | Command palette / settings |
| `F11` | Full screen |
| `Ctrl+Shift+Home / End` | Start / end of the terminal output |
| `F1 / Ctrl+/` | Help / this list |
| `Ctrl+F1` | Show or hide the toolbar |

## Text workbench

| Group | Tools |
|---|---|
| Lines | Sort A→Z, Sort Z→A, Sort numeric, Remove duplicates, Count duplicates (uniq -c), Remove blank lines, Trim spaces, Reverse lines, Add line numbers, Join lines with ,, Split on , ; \|, Align columns |
| Case | UPPER, lower, Title Case |
| Encode | Base64 encode, Base64 decode, URL encode, URL decode, Hex dump, Strip ANSI / colours, HTML escape |
| Data | JSON pretty, JSON minify, JSON → YAML, JWT decode, Epoch → date, Date → epoch, SHA-256, Stats |
| Extract | IP addresses, URLs, Error / warning lines, K8s pod names, Hostnames / FQDNs, Numbers |

## Themes

| Kind | Choices |
|---|---|
| Window | DVSynq (brand default) – midnight black, cyan, violet, System (follow Windows light/dark), Windows light – white, system colours, Windows dark, GitHub light, Midnight, Solarized light, Solarized dark, Dracula, Nord, High contrast, Matrix |
| Terminal | Match app theme, DVSynq brand, White (system colours), One Half Light, Campbell (Windows Terminal), PuTTY classic, Midnight, Solarized light, Solarized dark, Dracula, Nord, High contrast, Matrix |

## AI providers

Any other OpenAI- or Anthropic-compatible API can be added.

| Providers |
|---|
| openrouter, openai, groq, deepseek, mistral, gemini, xai, together, perplexity, fireworks, cerebras, azure, ollama, lmstudio, anthropic, custom |

## Tools of the AI assistant

Tools that reach a host, a file, a network or a program always ask first.

| Tool | What it does |
|---|---|
| apply_tunnel_fix | Apply ONE fix from the last diagnose_tunnel result (after the user agreed). |
| attachment_digest | Log analysis of an attached file |
| cert_check | Find TLS certificates (*.crt, *.pem, *.cer) in folders on the host and report each one's expiry date and DAYS LEFT (paths |
| close_tab | Close a tab. |
| command_history | DVSynq Memory |
| commands_run | Commands executed by the agent in this conversation (host, exit code) - use to build a MOP of what was done. |
| compare_tabs | Diff the output of two terminal tabs (e.g. |
| create_cheatsheet | Create a user CHEAT SHEET (quick-reference card) of literal commands grouped by topic. |
| create_folder | Create a session folder (nested with /). |
| create_mop | Create a MOP / runbook / command-list document. |
| delete_session | Delete a saved session. |
| diagnose_tunnel | Tunnel Doctor |
| duplicate_tab | Open a second tab to the same session. |
| fetch_url | Read a web page (HTML converted to text) or a raw text/JSON URL. |
| find_files | Find files on this PC by glob/name (e.g. |
| find_logs | Find recently modified log files under a directory on the tab's host. |
| get_session | Get full settings of a saved session. |
| html_report | Export findings as an HTML dashboard report (sections [{heading, text?, table? |
| import_sessions | Import sessions. |
| inspect_path | Inspect a path on this PC |
| jwt_decode | Decode a JWT offline (Keycloak/Entra) |
| k8s_health | One-shot Kubernetes health sweep (Sentinel-style) |
| k8s_logs | Kubernetes pod logs by pod or label selector (all containers, timestamps, --previous for crash loops), optional grep and digest. |
| kb_read | Read a knowledge-base document by doc id (text of PDF/Office docs too). |
| kb_save | Save a CONFIRMED fix / procedure to the knowledge base as a learned article (markdown |
| kb_search | Search the LOCAL knowledge base (RAG over the user's own runbooks/MOPs/PDF/DOCX/XLSX/PPTX/markdown in the KB folder, the app guide, troubleshooting, learned fixes). |
| known_folders | Locations of Desktop, Downloads, Documents, Pictures (OneDrive-aware) and DVSynq folders on this PC. |
| launch_external | Launch external apps |
| layouts | Workspace layouts (open tabs + view) |
| list_attachments | List files/screenshots attached in this conversation (all=true |
| list_identities | List credential-vault identities (no secrets). |
| list_sessions | List saved sessions (optionally filter by folder prefix or text). |
| list_tabs | List open terminal tabs with status. |
| list_tunnels | List tunnels (standalone tunnel manager + tunnels running inside tabs) with status/errors. |
| log_digest | Analyze a log (path) or command output (e.g. |
| macros | Keystroke macros |
| net_tool | Network tools from THIS PC |
| notify | Show a toast notification to the user. |
| open_session | Open one saved session in a new tab (waits for connect). |
| open_sessions | Open several saved sessions, each in its own tab, with ONE question to the user. |
| quick_connect | Connect to a host that is not a saved session, or open a local shell on this PC (protocol=local). |
| read_attachment | Read an attachment's extracted text (logs, configs, PDF, DOCX/XLSX/PPTX, zip/tar listings, .gz) by line range, or regex grep with context lines. |
| read_local_file | Read a file on this PC (any type |
| read_terminal | Read the last N lines of a terminal's screen/scrollback (optionally regex grep). |
| reconnect_tab | Reconnect a dropped tab. |
| run_command | Run an approved command in the visible terminal. |
| run_local_command | Run a command on THIS Windows PC (PowerShell) / local shell. |
| run_on_many | DVSynq multi-tab mode |
| save_attachment | Save an attachment to a folder on this PC (default |
| save_session | Create or update a saved session. |
| save_tunnel | Create/update a standalone SSH tunnel and start it. |
| screen_capture | Take a screenshot of this PC's screen(s) and look at it (e.g. |
| scripts | SecureCRT-style Python automation scripts with the `dt` API (dt.open, dt.send, dt.sendline, dt.wait_for, dt.run, dt.screen, dt.broadcast, dt.log, dt.sleep) |
| search_logs | Regex search across log files/directories (paths is a space-separated list, globs allowed) incl. |
| search_tabs | Regex search over the scrollback of the current tab, or of the tabs listed in tabs (the user is asked first); |
| select_tabs | DVSynq multi-tab mode in the UI |
| send_keys | Type text into terminal(s) as the user would (interactive programs, sudo prompts, menus like menu-driven scripts). |
| session_logs | List DVSynq's own session transcript logs, or read one (name) with optional grep. |
| settings | Read settings (no patch) or update them (patch |
| sftp_list | List a remote directory via SFTP. |
| sftp_manage | SFTP mkdir/delete/rmdir/rename/chmod (new_path = target name or octal mode). |
| sftp_read | Read a remote text file via SFTP. |
| sftp_transfer | Download (remote->this PC downloads folder or local path) or upload (local->remote) a file. |
| sftp_write | Write/overwrite a remote file via SFTP (creates a timestamped .bak first). |
| snippets | Command snippets / button bar |
| tail_log | Tail a log file on the tab's host (handles .gz), optional regex filter. |
| text_transform | Deterministic Notepad++-style text tools on given text or a tab's output. |
| trace_id | Trace a request/session/correlation ID (or any string) in the current tab's logs, several tabs (list them in tabs) or a k8s namespace and merge hits into one timeline. |
| transfer_files | DVSynq Transfer (WinSCP-style) |
| tunnel_control | Start / stop / delete a saved tunnel. |
| ui_action | Drive the UI |
| upload_attachment | Upload an attached file to the host of an SSH tab via SFTP (remote_path ending with / = keep name). |
| validate_mop | Check a MOP / runbook with DVSynq's own rules (no AI, runs nothing) |
| view_image | Look at an image (attachment id, or a local image path on this PC) |
| wait_for_output | Wait until regex appears in the terminal output (after send_keys). |
| web_search | Search the web (vendor docs, error messages, release notes, CVEs). |
| write_local_file | Write a text file on this PC (scripts, configs, kubeconfig snippets, notes). |

## Console commands

| Command | What it does |
|---|---|
| `dvsynq ai` | Chat with the AI assistant |
| `dvsynq ask` | One question to the AI assistant |
| `dvsynq check-mop` | check a procedure (MOP, runbook) without running anything; exit code 1 when something must be fixed |
| `dvsynq config` | show dvsynq.yaml, or export / import the whole configuration |
| `dvsynq connect` | open a session tab in DVSynq |
| `dvsynq help` | Help |
| `dvsynq history` | DVSynq Memory command history |
| `dvsynq kube` | Kubernetes health sweep / kubectl view over SSH |
| `dvsynq login` | browser sign-in (SSO) for a custom AI API |
| `dvsynq monitor` | DVSynq Pulse: host health |
| `dvsynq scp` | Files over SCP: ls, get, put |
| `dvsynq sessions` | list saved sessions |
| `dvsynq sftp` | Files over SFTP: ls, get, put |
| `dvsynq version` | Version |

## Connection types

| Type |
|---|
| SSH |
| Telnet |
| Raw TCP |
| Serial line |
| Local shell |
| RDP (Windows Remote Desktop) |
| VNC (installed viewer) |
