# Changelog

## DVSynq AI 1.1.38 · Windows x64

- **The chat no longer blocks.** You can type and send while DVSynq Brain works and while an approval waits:
  - **Queue** (Enter while working): runs after the current task; edit, reorder, remove or send now. Pauses after Stop or an error.
  - **Send now** (Ctrl+Enter, or Enter while an approval waits): Brain reads it at once in the same task. A waiting approval is
    declined, model output is cut short, a running command finishes first.
  - Approval pop-ups no longer cover the message box; the line above it says what Brain is waiting for.
- **Every command explains itself.** The approval card says *What it does* and *Why it is needed* (from the AI) and *Step by step* (read by DVSynq
  from the command, without AI). *Ask AI to explain first* when an explanation is missing. The command-line version prints the same.
- **Copy command + summary** and **Save to Downloads** on every card, also after the answer. The ⇩ menu saves the whole chat, or all commands with
  their summaries and outcomes, to the Windows Downloads folder. Existing files are never overwritten.
- **Current tab first.** Every task is tied to the tab it was sent from, even when the view changes. Before, a later step could follow the view to another
  server. Commands for another tab are marked *Not your current tab* (Run there / Use the current tab instead); reading or changing another tab
  asks once per task. If the tab is closed, the task stops. PRODUCTION label on cards for production-named tabs.
- **Brain cannot widen its own permissions:** its settings tool can no longer change masking, risk rules, provider or model.
- **Approval cards:** *Reject with a note…*, *Approve read-only for this task* (same terminal, read-only commands only), Alt+Y / Alt+N.
- **Edit any earlier message**, with versions (‹ 1/2 ›). Retry keeps both answers.
- **Reload-safe:** chat, waiting approval, queue and unsent text come back after a reload. Several windows stay in step.
- **Conversations:** search, rename, star. Click the model name to change the model.
- **Stop** keeps the text already written, and the next message works: before, stopping during an approval could make some AI providers
  refuse the rest of the conversation. *New conversation* during a task no longer mixes the old task into the new chat.
- **Fixed:** DVSynq's end marker (`; echo __DT…END_$?_`) leaked into command results when the command was wider than the terminal.
- **Kubernetes:** "Forbidden" is explained as a missing permission (RBAC), not a login problem, and is not retried with other flags. The health
  sweep skips cluster-wide queries the user may not run and continues when you reject one part.
- **Risk labels corrected.** Commands that change something but were labelled read-only now need approval as changes (`ip link set`, `mount`, `date -s`,
  `awk` with `system()`, `cmd & other`, commands inside `$( )`, `timeout`, `env`). Printing secrets or private keys is no longer "read-only".
  `kubectl get -o wide` and `awk` comparisons are read-only again.
- Message bubbles use dark text on bright accent colours.

## DVSynq AI 1.1.37 · Windows x64

- **Fixed: PuTTY .ppk keys did not work.** Connecting with any `.ppk` failed with "not a valid OPENSSH private key
  file" (the SSH library reads only OpenSSH/PEM). DVSynq now reads PuTTY key files itself: format v3 and v2, RSA,
  Ed25519 and ECDSA (nistp256/384/521), unprotected or with a passphrase (Argon2id / SHA-1 key derivation,
  AES-256-CBC, MAC verified). Imported PuTTY and SuperPuTTY sessions with a `.ppk` connect straight away.
- **Import key…** next to every key-file box (session Auth page and vault identities) copies a `.ppk`, OpenSSH key or
  the `.pem` of an AWS EC2 key pair into `%APPDATA%\DVSynq\keys`, fills the path, switches the method to the key
  and shows the key type and fingerprint.
- **Key-only servers (cloud VMs):** no pointless password prompt; DVSynq says the server accepts only keys and what to
  set, and when a key is refused it points to the user name (ec2-user, ubuntu, admin ...) and the key pair.
- Passphrase-protected `.ppk`: asked in the terminal; a wrong passphrase is reported as such.
- Tests: every key kind made by the real PuTTYgen against a key-only sshd (user ec2-user, publickey only).

## DVSynq AI 1.1.36 · Windows x64

- **Company sign-in for custom AI APIs.** A custom API can now take its credential from:
  - **Browser sign-in (SSO)**: OAuth 2.0 authorization code with PKCE against any OpenID Connect / OAuth identity
    provider. Issuer (discovery) URL or authorize + token URLs, client ID, scopes, the registered loopback redirect
    URI (e.g. `http://localhost:8400/callback`, listened on only during sign-in), optional client secret (vault) and
    extra parameters; send the access or ID token. Tokens are stored per API with DPAPI and renewed automatically.
  - **Token printed by a command**: runs a company CLI that prints a token (plain or JSON field), cached until expiry.
- Save and use goes straight to Sign in; the window shows *Signed in as …*, Sign out forgets the tokens.
- `dvsynq login "<name>"` (also `--status`, `--logout`, `--no-browser`) for console use.

## DVSynq AI 1.1.35 · Windows x64

- **Custom AI APIs.** Settings → AI agent → **+ Add custom API** saves any number of named endpoints: company AI
  gateways, other clouds, or model servers on this PC or the LAN. Per API: base URL, protocol (OpenAI-compatible or
  Anthropic Messages), how the key is sent (Bearer, `api-key`, `x-api-key`, a custom header name, or none), extra
  headers, model, TLS verification and a company CA file. Keys go to the vault; header values are shown masked.
  Test connection before saving, Save and use, Edit, Delete. They appear in the Provider list next to the built-ins.
- **Find local AI.** Scans this PC, or one host you name, for Ollama, LM Studio, llama.cpp/LocalAI, vLLM, Jan,
  text-generation-webui, KoboldCpp, GPT4All, Open WebUI, LiteLLM and Xinference, lists their models and adds the one
  you pick. A server on 127.0.0.1 is reached directly, never through the proxy; redaction and masking stay on.
- Command line: `dvsynq ai|ask --provider "<name>"` uses a saved custom or local AI for one run only.
- Configuration export/import carries custom API keys (encrypted with the export passphrase).

## DVSynq AI 1.1.34 · Windows x64

- **User cheat sheets.** Tools → New cheat sheet, the 🗒 button in Documents, or DVSynq Brain's new
  `create_cheatsheet` tool: commands grouped by section, each with what it does, plus tips. Formats Markdown,
  TXT (Notepad++), two-column HTML (print/Word) and PDF.
- Every new cheat sheet is also filed in the local RAG folder `%APPDATA%\DVSynq\kb\Cheatsheets`, with the same rules
  as MOPs: remaking it replaces its article, an article you edited is kept. Memory box per cheat sheet, and
  Settings → General → **save every new cheat sheet to Memory**.
- The MOP PDF writer is shared with cheat sheets (no change to MOP PDFs).

## DVSynq AI 1.1.33 · Windows x64

- **MOPs go into the local RAG folder automatically.** Every MOP made in the New MOP window, by DVSynq Brain or through
  the API is written to Documents as before and also filed as a searchable article in `%APPDATA%\DVSynq\kb\MOP`.
  Memory search and Brain find and cite it at once. Nothing is uploaded; the folder is on this PC.
- Making the same MOP again (same title and environment) replaces its article, so answers never cite an outdated
  version. An article you edited is kept and the new one gets a number. MOPs for different sites stay separate.
- Switch it off for all MOPs in Settings → General, or for one MOP with the **Memory** box.

## DVSynq AI 1.1.32 · Windows x64

- **More reliable certificate-expiry answers.** New Brain tool `cert_check`: DVSynq reads each certificate's expiry
  with `openssl` on the host and computes the days left from the host clock, then hands the model exact expired /
  expiring / valid lists. Before, the model read raw dates and sometimes called a certificate with 400 days left
  "expiring" (live test C28). The check is a terminal command and needs approval like every other one.
- Folders for the check can be separated by spaces or commas (commas allow folder names with spaces).
- Tests: unit tests for the day calculation and for real certificates made with openssl; C28 checks that the tool
  was used.

## DVSynq AI 1.1.31 · Windows x64

- **Fixed: Continue with ChatGPT failed** with "Invalid authorize request" (`ext_agent_host_id`). OpenAI requires the
  host ID as `urn:uuid:…`; DVSynq sent a bare UUID. Existing host IDs keep their UUID and gain the prefix once.
- ChatGPT sign-in now returns to `http://127.0.0.1:<port>/auth/callback`, the only loopback path OpenAI accepts, and
  that path reaches DVSynq without its session token. Google and Microsoft keep their own callbacks.
- Documentation: feature gallery (docs/GALLERY.md) with 250 screenshots of all 182 scenarios and their checks; user
  guide sections for the session tree, every Change Settings page, interdependent sessions and Check tunnels,
  scrollback and the command bar; README section on PuTTY-style sessions and tunnels; pictures refreshed to 1.1.31.
- User guide 1.1.31 as PDF (91 pages) and offline HTML ZIP, built by tools/make_guide.py and attached to the release.
- Live AI tests approve terminal commands like a user: in the window for ordinary commands, and at the command line
  through a real console prompt, since `--yes` never approves terminal commands.

## DVSynq AI 1.1.30 · Candidate

- Brought into DVSynq from DSyncGPT (1.1.19 to 1.1.30, commit 23e3c66). DVSynq keeps publishing each passing
  build to GitHub Releases (unsigned); `tools/Sign-Windows.ps1` and `tools/Package-Signed.ps1` produce signed packages.
- New end-to-end suite for the 1.1.19-1.1.30 features (format bar, Page view, spelling, review before run, MultiExec,
  Safe diagnosis): 14 scenarios, 69 checks; runs in CI. All seven suites: 182 scenarios and 747 checks passed
  (docs/validation/1.1.30/DVSYNQ-E2E.md);
  README, screenshot index and release notes updated with captures from that run.
- Test fix: AI-helper marker files are unique per run, so files left by another test account cannot fail the approval check.
- Keep snippets and macro playback on the original connections and reject stale recipients.
- Require a checked, confirmed MultiExec group and disable mirroring on reload or group changes.
- Review broadcast destinations and changed draft targets. Reject missing or ambiguous AI targets and match folder boundaries.
- Local API clients sending WebSocket input arrays or POST /api/multirun must include a connections map from tab IDs to their current connection_id. Macro playback requires the connection field.

- Distinguish the current terminal, checked recipients and unseen output across themes.
- Switch terminals with Ctrl+Shift+Space and keep split panes in place when focus moves.
- Preview connected recipients and show a one-click stop control for keyboard mirroring.
- Keep an unsent command in the bar when no connected recipient is selected.
- Apply the saved AI proxy and additional trust roots to browser token requests.
- Align built-in help with command approval, privacy and Windows keyboard behavior.
- Exercise Windows shell workflows, SSH load, profile checks and offline evidence validation.
- Separate unsigned build tests from Windows signing and release.

## DVSynq AI 1.1.29

- Simplify AI settings and the Brain toolbar. The provider list contains 16 options.
- Clear unavailable provider selections on upgrade or restore. Select and test a provider before using AI again.
- Update Windows documentation and screenshots.

## DVSynq AI 1.1.28

- Apply zoom, fonts, emphasis, colours and spacing to retained output, live sessions and new tabs.
- Share formatting with Page view and optionally save defaults. Keep the top visible scrollback row anchored during resizing.
- Restore an active tab and its toolbar when reconnecting to an existing workspace.

## DVSynq AI 1.1.27

- Add Safe diagnosis with local signals, a masked preview and optional tool-free AI analysis.
- Bind approval to one snapshot and provider configuration for five minutes. Reject invalid citations and tool requests.
- Export a plain-text incident report with observed evidence, alternatives and verification steps.

## DVSynq AI 1.1.25

- Align AI settings checkboxes and add illustrated Windows setup instructions.

## DVSynq AI 1.1.24

- Added browser authorization for Google Gemini, Microsoft Entra for Azure OpenAI, and eligible ChatGPT accounts alongside OpenRouter.
- Added Google Desktop JSON import, account selection, token renewal, sign-out and dedicated key portal links.
- Added browser setup instructions and three new screenshots to the user guide.

## DVSynq AI 1.1.23

- Separate model, base URL and credential status for all 16 providers. Clear unsaved key input on provider changes and restrict browser sign-in to OpenRouter.
- Browse and test draft settings without activating them. Restore direct OpenAI defaults for legacy OpenRouter model IDs and support tagged local models.
- Add the illustrated Windows user guide in Markdown, PDF and offline HTML, with provider setup, approvals and keyboard examples.

## DVSynq AI 1.1.22

- The Kubernetes integration check now accepts both Error and CrashLoopBackOff on the test pod's own row. Keyboard behavior is unchanged from 1.1.21.

## DVSynq AI 1.1.21

- Restored the explicit Find in this tab menu label with Ctrl+F.
- Fit the terminal before searching so the first F3 selection survives the search bar opening.
- Synchronize the integration checks with terminal rendering and the test pod's crash-loop phase.

## DVSynq AI 1.1.20

- Restored Ctrl+Shift+H in minimal mode, added Windows shortcuts and a searchable keyboard guide.
- Added Find and Replace in editable text and isolated copies of terminal output.
- Kept terminal shortcuts available through the Edit menu and preserved the original Ctrl+Shift bindings.

## DVSynq AI 1.1.19

- Use **− / +** or **Ctrl − / Ctrl +** on the active tab. Choose a fixed-width font, toggle **B**, *I* or underline, or use **Reset** to restore the session settings. These changes last for the life of the tab.
- **Page view** opens a read-only snapshot of selected text or up to 5,000 recent rows. Choose a reading font such as Segoe UI, Aptos or Arial. Copy text or close the page to return to the live terminal. Font availability depends on the PC.
- In Brain, click a spelling suggestion to replace one word. English suggestions run locally using a frequency list derived from pyspellchecker 0.9.1 (MIT, see `dvsynq/static/vendor/spelling-LICENSE.txt`). Drafts are never silently rewritten by this feature.
- AI shell commands require approval in every mode. Check the target list before approving. Edits trigger a fresh review. A command runs once per approved terminal using its current shell and working directory. Output combines stdout and stderr. The terminal may show an exit-status marker. If a command times out, check the tab before considering a retry.
- Read-only still blocks changes. Auto and console `--yes` apply only to eligible non-terminal operations. Use an interactive console to approve terminal commands. Manual typing, background monitoring and file transfers retain their existing workflows.

## DVSynq AI 1.1.18 - you always know which tab you are in
- The active tab is bold, fully bright and raised, with a bar in its colour that runs along the top of its terminal;
  other tabs are dimmed. In split/grid views the focused pane gets the frame and the others dim slightly.
- A background tab that prints new output gets an amber dot until you look at it.
- The window/taskbar title shows the session you are in ("Final -- Tunnel-Model1 – DVSynq AI").
- The session you are working in is highlighted in the session tree.
- Thin frames everywhere (1-2 px): the active tab is shown by its colour and bold title, not heavy borders.
- Tidy-ups: no stray scrollbar under the left panel's tabs; the terminal's padding uses the terminal colour in every
  theme; a local shell no longer shows "COM1" as its host.

## DVSynq AI 1.1.17 - full-height terminal, clean session tree
- **Fixed: the last terminal line (the prompt) could hide under the command bar**, most visibly on Windows displays
  scaled to 125% or more. The terminal now always fits above the bar and stays on the newest line.
- Slimmer command bar (31 px instead of 41 px). View -> **Command bar** hides it completely; it comes back by itself
  when you turn on Multi-tab (Ctrl+Shift+B).
- Scrollback defaults to **100,000 lines** (was 20,000); a **Max** button sets 1,000,000. Existing settings at
  20,000 or less are raised once.
- Session tree shows names only. Hover a session to see its host/IP, and after a moment a card with user, proxy
  (and which session provides it), jump host, tunnels, open tabs and notes. View -> **Always show host/IP** brings the
  column back. Sessions open right now have a green marker; the SSH badge is hidden in the minimal view.

## DVSynq AI 1.1.16 - session tree starts collapsed
- Every folder in the session tree starts collapsed, like SuperPuTTY. Click a folder to open it; typing in the filter
  box opens every match. Right-click empty space in the tree for **Expand all folders** / **Collapse all folders**.

## DVSynq AI 1.1.15 - PuTTY settings window, tunnels between sessions fixed
- **Fixed: SOCKS (dynamic) forwards from PuTTY were dropped on import.** PuTTY stores them as `D1080=`; DVSynq ignored that
  form, so no session "provided" port 1080 and sessions using `localhost:1080` as a proxy failed with "actively refused".
  Existing imports are repaired once from the PuTTY saved session (registry) the first time they are needed.
- The session that provides a proxy port is found among open tabs first, then your "Connect this session first" choice,
  then sessions in the same folder, then any saved or PuTTY session. If the provider tab is already open without that
  forward, the forward is added to it live.
- SuperPuTTY `Host="user@host"` is split into user name and host (as PuTTY does), for new imports and saved sessions.
- **PuTTY-style settings window** for every session (right-click a tab or session -> Change Settings, Ctrl+Shift+O):
  Session (with the Saved Sessions list: Load / Save / Delete), Logging, Terminal, Keyboard, Bell, Features, Window,
  Appearance, Behaviour, Translation, Selection, Colours, Connection, Data, Proxy (with Test), SSH, Kex & Cipher,
  Host keys, Auth, X11, Tunnels, Serial, Telnet / Raw, Local shell, Automation.
- Per-session fonts, size, cursor, colours, fixed columns/rows, scrollback, backspace key, bell, close-on-exit,
  right-click action, copy-on-select, compression, Nagle.
- On an open tab, **Apply** changes fonts and colours at once and starts or stops port forwards on the live connection.
- **Check tunnels** (tab menu, Session menu, Ctrl+Shift+U): the proxy and every forward, each tested through the server.

## DVSynq AI 1.1.14 - faster logins in new tabs
- **The password is tried on the connection that asked for it**, the same as PuTTY. Before, every password login opened a
  second connection after you typed it: TCP, key exchange, and the proxy or jump-host hop all over again.
  A login now takes one connection, even after a wrong password.
- A local port is probed only when another saved session forwards it, so ordinary logins do no extra checks.

## DVSynq AI 1.1.13 - interdependent tunnelling (SuperPuTTY style)
- **Sessions that reach their host through another session's tunnel now work.**
  - PuTTY's Connection -> Proxy settings are imported and used: SOCKS 4/4a, SOCKS 5 (with remote DNS), HTTP CONNECT, Telnet,
    local proxy command (e.g. `plink -load gateway -nc %host:%port`) and PuTTY 0.77+ "SSH proxy" (jump host).
  - SuperPuTTY sessions also pick these up from the PuTTY saved session they load, from the live registry.
  - Before, these settings were dropped, so such sessions tried the customer IP directly and timed out.
- **The session that provides the tunnel is connected automatically, first.**
  - Example: Site A uses SOCKS 127.0.0.1:1080, which the Jump gateway session's D1080 forward provides.
  - Opening it first connects the gateway session (you log in there as usual), waits for its forward, then connects the site through it.
  - Sessions whose host is 127.0.0.x:port served by another session's L forward work the same way.
- **Connection sharing for jump hosts.** If the jump host is already open in a tab, its connection is reused: no second login
  or second 2FA prompt.
- **Clear messages** such as "the SOCKS5 proxy 127.0.0.1:1080 is not reachable - it is normally provided by another session's
  tunnel (D1080)", "SOCKS5 proxy could not reach 192.0.2.38:22: host unreachable", and "port 8443 is already forwarded by
  DVSynq tab ...".
- **Session editor:** a new Proxy row (type, host, port, user, command).
  Proxy and jump settings are no longer dropped when a session is saved.
- Configuration exports keep proxy passwords encrypted, like other passwords.

## DVSynq AI 1.1.12 - AI works on low OpenRouter credit
- **Brain no longer fails with HTTP 402 "requires more credits, or fewer max_tokens".**
  - DVSynq now asks for at most 8,192 answer tokens by default. Before, OpenRouter reserved the model's maximum (65,536) for
    every request.
  - If the account still can't cover a request, DVSynq retries automatically with a budget that fits the remaining credit.
- The test suites always drive the full toolbar, whatever the CI environment passes through; the minimal look has its own
  test steps.

## DVSynq AI 1.1.11 - quiet port forwards
- A problem on a forwarded connection never writes into your shell session any more.
  - It shows as a short notification and on the tab's tunnel list, like PuTTY's event log.
  - The wording is plain. For example, `ChannelException(2, 'Connect failed')` now reads "the SSH server could not reach
    203.0.113.76:8080 (host down, port closed or firewalled)".

## DVSynq AI 1.1.10 - next-hop ssh through gateways, PuTTY copy/paste
- **`ssh nexthop` on a jump gateway (gateway -> next host) no longer hangs** after "Connecting to ... as user ...".
  - Cause: with agent forwarding on (imported from PuTTY's AgentFwd) and no Pageant running, the forwarded agent channel was
    never answered, so the next hop waited forever.
  - Fix: forwarded agent requests now go to Pageant or the Windows OpenSSH agent when one is running. Otherwise they get an
    immediate "no keys" answer, the same as PuTTY, and the next hop asks for its password.
  - Tested against a real OpenSSH server.
- **Copy and paste like PuTTY.**
  - Selecting text copies it.
  - Right-click pastes. If you just selected something, it copies that first, so select + right-click pastes it.
  - Shift+right-click opens the menu.
- **Clipboard works in the app window.** All copy and paste now goes through DVSynq to the Windows clipboard, so the
  embedded browser can no longer block it with "Clipboard read blocked".

## DVSynq AI 1.1.9 - faster start, touchpad scrolling, taskbar icon
- **Faster start.**
  - Tunnels marked "start automatically" now connect a few seconds after the window is up, instead of before it.
    An unreachable host used to hold the whole start for its connection timeout.
  - The "is DVSynq already running?" check talks to 127.0.0.1 directly. On PCs with a system or corporate proxy it was sent to the
    proxy and waited up to 40 s; it now gives up after 3 s.
  - `startup.log` records how long the window took to load.
- **Touchpad scrolling in the sessions list.** The list scrolls by itself, so the filter box stays in place.
  If the Windows touchpad driver's scroll does not move a side panel, DVSynq scrolls it.
- **New icon everywhere.**
  - The installer gives the shortcuts an icon file that is new with each version, and refreshes Windows' icon cache.
  - The app registers the same taskbar id as its shortcuts, so the taskbar, Start menu and desktop show the new icon right away.
  - The LinkedIn link is no longer in the Start menu (it stays in Help -> About).

## DVSynq AI 1.1.8 - clean start, readable port-forward errors
- **Every start opens in the minimal view**: the menu bar, quick connect, the sessions tree and terminals. Side panels and floating
  windows from the last run are put away, and you can bring them back from the menus. You can switch this off under
  View -> "Always start in the minimal view".
- **Port forwards of a session start the way PuTTY's do.**
  - Forwards that can't start produce one short block, for example
    `L 0.0.0.0:8443 -> 192.0.2.141:8443 - port 8443 is already in use by putty.exe (pid 4412)`, instead of a raw
    `{'type': ...} failed: [WinError 10013]` line per forward.
  - The block names the program that holds the port, or the Windows reserved port range (Hyper-V/WSL/Docker),
    and adds a tip when PuTTY or SuperPuTTY already has the same session open.
  - Session forwards no longer probe the destination at login (no background checks). A server that refuses forwarding
    (AllowTcpForwarding / PermitOpen) is reported in the tab the first time the forward is used.

## DVSynq AI 1.1.7 - new icon colours
- New icon, clearly different from DVDecodr: a black tile with a white rim, a blue D, an orange V, a white terminal prompt and green network nodes.
  The app window, taskbar, installer, desktop and Start-menu shortcuts and the in-app logo all use it.
- `tools/make_icons.py` regenerates the .ico, .png and installer images from `dvsynq/static/logo.svg`.

## DVSynq AI 1.1.6 - connect like PuTTY
- **Plain connect, like PuTTY.** A session without a user name (common after importing from SuperPuTTY or PuTTY) used to fail with
  "username is required for SSH".
  - It now asks **`login as:`** in the terminal, then **`user@host's password:`**. The password is never shown.
  - A wrong password prints "Access denied" and asks again, up to 3 tries.
  - Ctrl+C cancels, and Enter on a closed tab reconnects.
  - There is no password dialog, and the saved session is not changed.
- **Nothing runs in the background on connect.**
  - The file-transfer (SFTP) panel no longer opens by itself. It is off by default and existing settings are switched off once;
    turn it back on in Settings if you want it.
  - The tab latency ping is off by default too (Settings -> "show live latency on tabs").

## DVSynq AI 1.1.5 - minimal, familiar Windows look
- **Minimal look by default (SuperPuTTY style).** The window shows only a menu bar, quick connect, the sessions tree and your terminals.
  Existing layouts switch once.
- **Quick-access toolbar on demand:** **▾ Toolbar** (top right), Ctrl+F1, or a double-click on the menu bar opens a second row
  with every quick-access button plus the hot-button toolbar. **▴** or Ctrl+F1 minimises it again, like a ribbon.
- **Windows menu bar: File, Edit, View, Session, Tools, AI, Window, Help.**
  - Every feature is reachable from these menus.
  - Alt+F / E / V / S / T / A / W / H open them, the arrow keys move between items and menus, Enter runs an item, Esc closes the menu.
  - Shortcuts are shown on the right of each item. F1 opens the user guide.
- **Import / Export are easy to find:** File menu, toolbar buttons, Connect panel, start screen, Settings -> Backup & restore,
  the command palette, Ctrl+Shift+I (import) and Ctrl+Shift+X (export).
- **Subtle branding.** The developer's name and LinkedIn appear only in Help -> About. The status bar shows just "DVSynq AI v<version>".
  MOP documents say "Generated by DVSynq AI".
- The toolbar no longer overlaps the Connect button on narrow windows.

## DVSynq AI 1.1.4 - fix: Sign in with OpenRouter
- OpenRouter replaces the callback address's query string with `?code=...`. That dropped DVSynq's sign-in state, so every sign-in ended with
  "sign-in link expired or invalid". The state now travels in the callback path. A callback without it still works when exactly one
  sign-in is pending, because the PKCE verifier still ties the code to this app.
- Unit test drives the callback exactly as OpenRouter sends it.

## DVSynq AI 1.1.3 - fix: app did not open after an upgrade
- Root cause, found from a user's `startup.log`: an older DVSynq copy was still running in the background without a window.
  Every click handed over to it and exited, so nothing appeared.
- A new start now hands over only to a running copy of the same version that reports an open window.
  An older or windowless copy is ended and a fresh window opens.
- The installer ends every running DVSynq/DheerTerm copy before installing, and clears the stale `runtime.json`.
- New CI case: an older version left running in the background must be replaced by a working window.

## DVSynq AI 1.1.2 - the window always appears (or says why)
- Start-up trail in `%APPDATA%\DVSynq\logs\startup.log`. It shows how far each start got: server, WebView2 window, hand-over to a running copy.
- Window watchdog: if no window has appeared after 40 seconds, DVSynq says so and offers to open in a Microsoft Edge app window instead.
  This covers WebView2 being missing, blocked by policy or hung, which can happen on managed PCs.
- New CI case: a start with a broken WebView2 must still end in a visible window.

## DVSynq AI 1.1.1 - Windows start-up fixes, configuration export / import
- **Export / import the whole configuration** (Tools -> Export config / Import / restore, or `dvsynq config --export/--import`).
  - One file holds sessions and folders, the credential vault, tunnels, snippets (including pinned hot buttons), recorded macros, layouts and settings.
  - Passwords and API keys are included only when you give a passphrase, and are then encrypted (PBKDF2-SHA256 600k + Fernet).
  - Merge or Replace. You see a preview first, and a wrong passphrase imports nothing.
  - References are kept: session -> identity, jump host and tunnel.
  - Your current configuration is backed up before every import.
  - Exports are saved to Downloads, so they also work in the native window, where browser downloads were silently blocked.
- The app is now built and installed as a folder (`DVSynq\DVSynq.exe` + `_internal\`) instead of one self-unpacking exe:
  it starts at once and no longer unpacks DLLs into `%TEMP%`, which company policies and antivirus often block (the app then never opened).
  The portable download is `DVSynq-Windows-1.1.1.zip`.
- `Build_EXE.bat` / `Run_DVSynq.bat`: the bundled `wheels\` are for Python 3.12; on another Python the missing packages now come from PyPI.
- Double-click never fails silently: a start-up crash is saved to `%APPDATA%\DVSynq\logs\startup_error.log` and shown in a readable message box.
- An orphaned copy (server running but no window) no longer swallows the next launch - it is ended and a fresh window opens.
- `Run_DVSynq.bat` / `Build_EXE.bat`: find a Python 3.11+ that has pip + venv (py launcher, then PATH); clear guidance instead of
  "No module named venv"; fall back to a per-user install; the window start is reported instead of closing silently.
- Source installs on Python 3.13: the optional local OCR package is skipped (no 3.13 wheels yet) instead of failing the install.
- New CI workflow `windows-gui-launch`: real double-click launches on Windows (fresh, relaunch, DheerTerm upgrade, orphaned copy,
  installed via the setup) must show the DVSynq AI window.

## DVSynq AI 1.1.0 - Tab colours and multi-tab command mode

- **Every tab gets its own colour**, applied to the tab, a coloured frame around its terminal, the pane header in grid/split views, the status bar chip, the Multi-run cards and the multi-tab chips. The 8 most distinct hues are used first, and no two open tabs share a colour while a free one exists.
  - Tab menu -> **Colour…** offers 16 swatches, a custom colour, *Auto* (the next free colour) or no colour.
  - Settings -> **Tab colours**: every tab its own colour (default), one colour per site folder (all PROD/ALPHA tabs alike), or off.
- **Multi-tab command mode** (**Ctrl+Shift+B**, or the ⧉ Multi-tab button in the command bar):
  - Pick target tabs with coloured chips, *All*, *None*, *Invert*, or a **site folder** (PROD, PROD/ALPHA, ...).
  - **Type**: Enter types the command into every selected terminal.
  - **Collect**: Enter runs the command on every selected tab in parallel on the exec channel. Results appear in the new **Multi-run** panel side by side, with each tab's colour, exit code and time. Lines that differ from the first tab are highlighted, and *differences only*, Copy, Save and *Compare with Brain* are available.
  - Dangerous commands sent to several tabs always show a confirmation with their impact first.
  - Every send is kept in the command history (source *multitab* / *multirun*).
- **DVSynq Brain does multi-tab work too:**
  - `#` in multi-tab mode asks Brain to run and compare on exactly the selected tabs.
  - `run_on_many` now takes `folder` (e.g. PROD/ALPHA) or `selected`, and shows its results in the Multi-run panel.
  - The new `select_tabs` tool ticks tabs and switches the bar between Type and Collect.
  - `send_keys` can type into a folder or into the selected tabs.
- **12 themes, each verified with real CLI output:** DVSynq, Windows light (white CLI with Windows system colours), System (follows Windows light/dark live), Windows dark, GitHub light, Midnight, Solarized light/dark, Dracula, Nord, High contrast and Matrix.
  - Every terminal scheme now meets a minimum contrast: text 4.5:1 and every ANSI colour 3:1. GitHub light's bright colours were nearly invisible on near-white (as low as 1.66:1). Some Solarized light, Campbell and PuTTY colours were also below 3:1. They are adjusted, keeping their hues.
- **Fix: Windows High Contrast** mode now wins over the app theme. Before, the theme's own colours overrode the system colours. The CLI also switches to a matching high-contrast scheme.
- **DVSynq Transfer is now WinSCP-style:**
  - Two panes, **Local** (this PC: Places, drives, path bar) and **Remote**, side by side. **⇔ Wide view** docks Transfer full-width; the panes stack when narrow.
  - **Drag and drop:**
    - Local to Remote uploads; Remote to Local downloads. Whole folders are copied recursively, over SFTP or SCP.
    - Dropping onto a folder row targets that folder.
    - Files from Windows Explorer can be dropped onto either pane, and remote files can be dragged out to Explorer.
  - Ctrl/Shift multi-select, **Upload → / ← Download**, F5, double-click and Backspace.
  - Local New folder, Rename, Delete and *Open in Explorer*.
  - A transfer queue with progress.
  - Existing files are never overwritten silently.
  - New Brain tool `transfer_files`.
- **Alt+1 … Alt+9** jump to tab 1-9. Tab numbers are shown on the tabs.
- **Safety fix:** a `|`, `;` or `&&` inside a quoted string (`grep -E 'error|fail'`, `awk '{print $1; ...}'`) is no longer treated as a shell operator, so harmless read-only commands no longer need approval. Command substitutions inside quotes are still checked.

## DVSynq AI 1.0.0 - Think. Connect. Command. (formerly DheerTerm 1.3.4)

- **New brand:** DVSynq AI by Dheeraj Vishwakarma.
  - New logo: an interconnected DV monogram with a terminal prompt and neural nodes.
  - New default theme in Midnight Black, Electric Cyan and Neon Violet.
  - Home screen with the product ecosystem.
  - About dialog with the 11-module ecosystem table and identity.
  - LinkedIn buttons in the toolbar, status bar, home screen and About, plus a Start-menu shortcut.
  - Branded MOP/report footers; `DVSynq.exe` with new version info.
- **Product ecosystem:** Connect, Transfer, Kube, Flow, Pulse, Insight, Vault, Memory, Brain and Agents now name the panels, the dialogs and the agent.
- **DVSynq Kube (new panel):**
  - Read-only actions run on the SSH exec channel: health sweep, nodes, pods, not running, restarts, warnings, top, deployments, services, PVCs, logs, previous logs, describe and contexts.
  - Every command is literal.
  - Rollout restart, delete pod and scale are typed into the terminal for review and never run silently.
  - Names are validated, so nothing can be injected.
- **DVSynq Pulse (new panel):** load per CPU, memory, disk (/ and /var), uptime and failed systemd units for every open host, plus latency and tunnels. Warn and crit thresholds apply, it refreshes automatically, and Insight can explain any warning.
- **DVSynq Transfer:** SCP alongside SFTP (Auto / SFTP / SCP).
  - Hosts without the SFTP subsystem fall back to SCP automatically.
  - In SCP mode, listing, upload, download, mkdir, rename, delete, chmod and the remote editor all work.
- **DVSynq Memory:**
  - Command history in `dvsynq.db` (SQLite), covering the command bar, Flow snippets, Brain/Agents, Kube, Transfer and the CLI.
  - Searchable in the Memory panel, by the agent (`command_history` tool) and with `dvsynq history`.
- **`dvsynq` CLI:**
  - Commands: `connect` (hands over to the running window), `sessions`, `kube`, `monitor`, `sftp`/`scp`, `ai`, `ask`, `history`, `config` and `version`.
  - Output can be piped and redirected.
  - The installer adds `dvsynq` to your PATH.
- **Configuration and data:**
  - Settings live in human-editable `dvsynq.yaml`. A broken file is set aside and DVSynq still starts.
  - The data folder is `%APPDATA%\DVSynq`. The DheerTerm folder is copied over on first start and left untouched.
  - The installer replaces DheerTerm (same AppId) and offers the PATH entry.
- **Single instance:** starting DVSynq again (or `dvsynq connect X`) switches to the open window.

## 1.3.4 - Live-model validation: retired-model auto-switch

- **Found by the first live OpenRouter run:** the default model `google/gemini-2.5-flash` was **retired by OpenRouter** ("no provider serves this model anymore"). Every AI request on a fresh install returned a 404.
- **Fix:**
  - The default model is now `auto`: the best live tool-capable model from the provider's catalogue (same family first, stable over preview/free, newest, then cheapest), resolved on first use and saved.
  - When a provider retires the configured model, the agent and *Test connection* switch to a live replacement, tell you which, and retry once.
  - Image/PDF "no endpoints" errors keep their own text-only fallback.
  - Found by the second live run: auto-selection picked `google/gemini-3.8-flash:batch`, a batch-only variant that can't serve chat. Routing variants (`:batch`, `:nitro`, `:free`, ...) are now excluded. Every candidate must also answer a tiny probe request before it's saved, trying up to 4, so a broken catalogue entry can't break the agent.
- **Safety fix (found by the live run):** `service <name> restart|stop|force-reload`, `/etc/init.d/<name> restart` and `initctl stop/restart` are now classified **dangerous**, like `systemctl restart`. Before, `sudo service ssh restart` was only "normal", so "auto" mode would have run it without an approval card.
- **CI:** the real-model E2E runs on GitHub's runner with the repo secret `OPENROUTER_API_KEY` (or `DHEERTERM`):
  - Every case gets a screenshot card with the live answer.
  - A check fails the build if a key ever appears in a report.
  - A new case, C01b, proves the retired-model switch against the live API.

## 1.3.3 - Notepad++ files and images (local OCR)

- **Notepad++ files, any encoding:**
  - Text is decoded the way Notepad++ detects it: BOM (UTF-8-BOM, UCS-2/UTF-16 LE/BE, UTF-32), UTF-16 without a BOM, strict UTF-8, then **ANSI as Windows-1252**.
  - Fixes ANSI files whose `€ — ’ “ ”` turned into control characters (they were decoded as latin-1).
  - Applies to the knowledge base, AI attachments and the Text workbench.
- **Every line ending:** Windows CR LF, Unix LF, old-Mac CR and mixed. The KB viewer now shows CR-only files line by line instead of as one line.
- **Any extension or none:** `hosts`, `.bak`, `.log.1`, `.out`, `.nfo`, `.cfg` and so on are indexed when the content is text, both when uploaded and when dropped into the KB folder. Executables, archives and binaries renamed to `.txt` are rejected with a reason.
- **Corner cases:**
  - Empty and whitespace-only files are flagged.
  - NUL bytes are stripped.
  - Lines of several MB (minified JSON) are split safely and still cited as their real line number.
  - Re-uploading a file replaces it instead of duplicating it.
  - Uploading many files gives one summary notice.
- **Images (local, offline OCR; nothing leaves the PC):**
  - PNG, JPG, GIF, BMP, WEBP and multi-page TIFF screenshots, whiteboard photos and diagrams become searchable, with an OCR badge and image preview in the KB.
  - **Scanned PDFs are OCR'd page by page** instead of only being flagged.
  - Handles EXIF rotation, transparency, tiny crops (upscaled) and huge photos (downscaled). Blank and corrupt images get a clear reason.
  - OCR results are cached, so a restart doesn't re-OCR.
- **AI and screenshots:** a screenshot's OCR text goes to the agent as well (privacy-masked), so text-only models and the automatic retry without images still understand it.
- **Text workbench:** "Open file" with Notepad++-style encoding and line-ending detection shown like Notepad++'s status bar. Save as UTF-8 or UTF-8-BOM, with CR LF or LF.
- **MOP .txt:** UTF-8-BOM with CR LF only (Notepad++ shows "UTF-8-BOM"). Typographic dashes and quotes are folded to ASCII so commands paste safely into a shell.
- **OCR with merged words:** some fonts and photos make OCR drop spaces (`walrusscreenshotmarker`). Search also matches query words inside the space-free text of OCR'd passages, and cites the right line. Found by the Linux CI run, whose fonts behave differently from the dev box.
- **OCR look-alike characters:** inside OCR'd passages, `0/o`, `1/l/i/|`, `5/s`, `8/6/B`, `rn/m` and similar are matched as equal. Questions still find thin-font or noisy photos whose OCR reads `kangar0o whiteb0ard:CA8 approva1`. Plain-text documents keep exact matching.
- **Hard photos:** for photos, scans and low-confidence results, a second, enhanced OCR pass runs (grayscale, despeckle, contrast stretch, sharpen, upscale) and the better result is kept. It recovers lines in thin or hairline fonts and faint, blurred whiteboard photos that the text detector otherwise misses: 9/9 thin/light fonts, against 5/9 before. Normal screenshots are not slowed down.
- Tokenizer no longer glues words across `:` (`whiteboard:CAB` is two words).
- **CI is strict:** every sweep exits non-zero on any failed step or page error and fails the build. All sweeps still run, and the report is published either way.
- **Self-test:** the exe's `--smoke` now proves OCR works inside the packaged app. RapidOCR, onnxruntime and pdfium are bundled; the models ship with the exe.
- **Tests:**
  - New `tests/e2e/npp_ocr_sweep.py` (13 steps, in CI) and 28 new unit tests (70 in total).
  - **Every step of every sweep now has a screenshot.** Steps without a UI get a rendered evidence card.

## 1.3.2 - Local document RAG hardened

Found while validating the knowledge-base RAG with real documents, and fixed:
- **Security:** a doc id like `user:../kb2/secret.md` could read files outside the KB folder, because the path check was a string prefix test. It now uses real path containment, refuses the cache folder, and sanitises uploaded file names.
- **PDF / DOCX / XLSX / PPTX uploads were stored as raw bytes decoded as text**, so compressed PDFs were unsearchable.
  - Originals are now kept, and their text is extracted locally and cached by size and modification time.
  - Citations name the PDF page, slide or sheet.
  - Scanned image-only PDFs are flagged instead of being silently indexed as empty.
- **Long documents:** 3000-character chunks and a first-1200-characters excerpt hid the answer, so a runbook wasn't retrieved for its own topic.
  - Now ~900-character windows on line boundaries with overlap.
  - Excerpts centre on the matching lines, and the citation points at the best-matching line.
  - Up to two passages per document.
- Light stemming (restart / restarting / restarted), Unicode tokens, and a small boost for the user's own runbooks over the built-in guide.
- **Relevance floor:** a passage must cover about 40% of the question's terms, so a single common word can't reach the model as evidence.
- **Live folder sync:** files dropped into, edited in or removed from the KB folder are picked up without a restart.
- **Agent:**
  - `kb_search` returns hits with `cite` (doc:line, page) and a "no match - don't invent" note.
  - `kb_read` takes a line range and is clipped, so a huge document can't flood the context.
  - The system prompt requires `[doc:line]` citations.
- **KB panel:**
  - Multi-file upload of every supported format, with document and passage counts.
  - Highlighted matches.
  - The citation opens the document at the cited line; "Open original" opens PDFs and Office files.
  - Delete and re-index buttons.
- **New `tests/e2e/rag_sweep.py`** (12 steps, in CI): real reportlab PDF, python-docx, openpyxl and python-pptx runbooks; golden questions (hit@3 10/10, hit@1 8/10); citation viewer; live sync; security; agent RAG answers quoting and citing the passage (OpenAI and Anthropic protocols); the no-match case; persistence; and 300 documents / 5,500 passages (index 0.6 s, median search 3.4 ms). Plus 7 new unit tests.

## 1.3.1 - PuTTY / SuperPuTTY import with tunnels, tunnel close fix

- **Fix (tunnels):** when the remote service closed a connection, the local client never got end-of-stream. HTTP/1.0 and `Connection: close` clients (curl, browsers, health probes, `nc`) hung through `-L`, `-D` and `-R` tunnels. The pump now forwards half-closes in both directions with `shutdown()`, and has a regression test.
- **PuTTY `.reg` import on any PC** (`reg export HKCU\Software\SimonTatham\PuTTY\Sessions putty.reg`; UTF-16 or UTF-8; KiTTY too):
  - PortForwardings (L / R / D, 4/6 prefixes, bind addresses, LocalPortAcceptAll / RemotePortAcceptAll)
  - key file, keepalive, terminal type, X11 / agent forwarding
  - SSH proxy (ProxyMethod 6) → jump host, RemoteCommand
  - serial port and speed
- **SuperPuTTY:**
  - ExtraArgs `-L / -R / -D / -P / -l / -i / -A / -X / -load` become tunnels and settings.
  - Each session is linked to the PuTTY saved session it loads (`PuttySession`) and inherits its tunnels and key, whichever file is imported first (on Windows, also from the live registry). Linking is idempotent.
- **Import dialog:** pick several files at once; a per-file summary and a table of every imported session with its tunnels.
- **Tunnels panel:** per-tab tunnels show bind address, SOCKS5 label and live connection counts (refreshed every 5 s while visible).
- **New E2E sweep `tests/e2e/tunnel_import_sweep.py`** (10 steps, in CI):
  - Imports Sessions.XML + putty.reg in the UI, then connects the imported sessions to a real sshd.
  - Pushes real HTTP through every `-L`, SOCKS5 `-D` and `-R`.
  - Checks that a refused forward on a hardened sshd is reported and that the Tunnel Doctor names the root cause.
  - Runs an OpenSSH export → re-import round trip.
- **AI-helper sweep now 16 steps:** adds the Tunnel doctor chip (real probe), AI-applied Doctor fix after approval (real traffic afterwards), and creating a tunnel from a sentence.

## 1.3.0 - Dockable workspace

- Every component (Sessions, Tunnels, Snippets, Tools, AI Agent, SFTP, Knowledge base, Documents) is a dockable panel.
- **Resize anything:** drag the splitters between docks, the terminal and stacked panes; double-click a splitter to restore its default size. Terminals re-fit live.
- **Pin anywhere:** drag a panel tab to the left, right or bottom edge (blue drop-zone preview), onto another panel's tab strip to stack it as a tab, or into the open area to float it. The ⋮ menu / right-click on a tab offers Dock left / right / bottom, Add as tab, Split into its own pane, Float as window, Close.
- **Floating windows:** move by the title bar, resize from the corner, dock back with one click; stay inside the screen.
- **View menu:** show/hide each panel, each dock, the button bar and command bar; Focus terminals mode (Ctrl+Shift+Z).
- **Reset view:** toolbar ⟲, View menu, Settings, command palette or Ctrl+Shift+0 restore the default layout at any time. The AI agent can also reset, show, hide or dock panels.
- Layout is saved automatically (ui_layout.json in the data folder) and restored on next launch.

### Hot-button toolbar and Notepad++-style tools
- **Hot-button toolbar** directly above the terminals, with a tooltip and shortcut on every button: new / duplicate / reconnect / close, Find in all tabs, mark, bookmarks, filter, compare, text tools, regex, network, JWT, save / copy / clear output, font size, MultiExec and AI helpers. Hide it from View; it wraps on narrow windows.
- **Find in all tabs** (Ctrl+Shift+H) with match case, whole word and regex options, and a scope of all tabs, the active tab or ticked tabs. Results open in a dockable **Search results** panel, grouped by tab with line numbers and highlighted matches. Click a line to jump to it and select the match; F4 / Shift+F4 step through results. History is kept, and results can be copied, saved or sent to the AI.
- **Mark all** highlights matches in every tab, including the scrollbar ruler.
- **Bookmarks:** Ctrl+F2 toggles one, F2 / Shift+F2 jump to the next / previous, and you can list them all.
- **Filter lines** (Ctrl+Shift+L): grep, invert (grep -v), ±N context, line numbers and dedupe, plus presets for errors, warnings, K8s problems, HTTP 4xx/5xx, IPs and timestamps.
- **Compare tabs** (Ctrl+Shift+K): a side-by-side diff of two tabs or pasted text. It can ignore whitespace, case, or numbers / ages / timestamps, which helps when comparing the same kubectl output across sites. Export as a unified .diff or ask the AI to explain it.
- **Text workbench** (Ctrl+Shift+Y):
  - Lines: sort, numeric sort, dedupe, uniq -c, trim, remove blanks, reverse, number, join / split, align columns.
  - Case and encoding: case change, Base64, URL, hex dump, strip ANSI.
  - Data: JSON pretty / minify / → YAML, JWT decode, epoch ↔ date, SHA-256, stats.
  - Extract: IPs, URLs, error lines, K8s pod names, hostnames.
  - Editing: regex find / replace with $1 groups, awk-style column, and chaining (use the output as the next input).
- **Regex tester** with live highlighting and a capture-group table. It generates a grep command and can run Find all.
- AI agent tools added:
  - `search_tabs`: find in every tab and open the results panel.
  - `compare_tabs`: diff two tabs.
  - `text_transform`: the deterministic text operations above.
  - `ui_action find_all`.

### Validation
- 61-step real-data UI sweep against a real OpenSSH host.
- 13-step AI-helper validation: all 16 providers (protocol and auth header per provider); every AI helper button; readonly / ask (approve and reject) / auto / dangerous approvals; image and log attachments with fallback for text-only models; privacy masking on and off; the agent driving the UI (find all, dock, reset); history, export and Stop.

## [1.2.0] — 2026-12-15 — Themes + real-data UI sweep
### Added
- **App themes:**
  - **Windows light** is a white background with the OS system colours (Canvas, CanvasText, Highlight, ButtonFace, GrayText) and Segoe UI.
  - **System** follows the Windows light/dark setting live.
  - Also available: Windows dark, GitHub light, Midnight, Solarized light and dark, Dracula, Nord, High contrast and Matrix.
  - Windows High Contrast (forced colours) is honoured.
- **Terminal colour schemes,** separate from the app theme: Match app, White (system colours, WCAG-contrast ANSI), One Half Light, Campbell (Windows Terminal), PuTTY classic, Solarized, Dracula, Nord, High contrast and Matrix.
- **Theme pickers:** the ◐ toolbar menu, swatch pickers in Settings, and "Theme:" / "Terminal colours:" entries in the command palette.
- **Real-data UI sweep (`tests/e2e/ui_sweep.py`):** 48 steps through the real UI against real OpenSSH (forwarding on and off), checked against remote files, backend state and real tunnel traffic, with a screenshot of every step and an HTML report.
### Fixed (found by the sweep)
- Menus opened from a toolbar button (◐ theme, chat export) closed on the same click.
- A tunnel through an sshd with forwarding disabled "started" anyway, because the local listener bound. Start now probes the server and refuses with a clear reason, and the Tunnel Doctor opens automatically. Before, the UI swallowed that error.
- Ctrl+Shift+P from inside a terminal leaked the typed keys into the shell. Now, while a dialog is open, keys that reach a terminal are forwarded into the dialog, never to the shell behind it.
- The command palette ranks exact phrases first ("theme windows dark" now picks Windows dark).
- The knowledge-base panel could show stale results when a slow document list arrived after a search.
- SFTP rename onto an existing file showed a bare "OSError: Failure". It now says the file exists and offers an atomic overwrite (posix-rename), and other SFTP errors get plain explanations.
- The provider count in the 1.1.0 notes was 16, not 17.


## [1.1.0] — 2026-12-15 — Claude-style AI: attachments, visible thinking, real E2E
### Added
- **Attachments in the AI chat:**
  - 📎 button, drag and drop, and pasting screenshots with Ctrl+V; the ⊞ term button attaches the active terminal's output.
  - Supported files: logs and configs, `.gz`, PDF, DOCX/XLSX/PPTX, zip/tar listings, and a hexdump for binaries. Text is extracted locally.
  - Images and PDFs go to vision/document models. If a model can't take them, the agent retries with text only.
  - Attachments are masked like everything else (secrets and IMSI/MSISDN/IMEI).
- **Claude-style timeline:**
  - Each step has a plain title ("Running `uname -r` on real2222"), live status and timing.
  - The model's thinking streams into its step, and the run folds into "Worked for Xs · N actions".
- **Chat features:**
  - Edit and resend, regenerate, and copy.
  - Conversation history (saved), and export to MD/TXT/JSON.
  - Tables have copy TSV and save CSV; code blocks have run, wrap, save and copy.
- **New agent tools (67 in total):**
  - Attachments: `list_attachments`, `read_attachment`, `attachment_digest`, `view_image`, `upload_attachment`, `save_attachment`, and import of sessions from an attachment.
  - This PC: `known_folders` (OneDrive-aware), `find_files`, `read_local_file`, `inspect_path`, `write_local_file`.
  - Web: `web_search`, `fetch_url`.
  - Screen: `screen_capture`.
- **Providers from video-ai:** Azure OpenAI, xAI, Together, Perplexity, Fireworks and Cerebras (now 16 providers). Switching provider also picks video-ai's fast tool-calling default model.
- **Sign in with OpenRouter:** OAuth PKCE with a loopback callback, and the key is saved with DPAPI.
- **Reliability:** retries with backoff on 429/5xx and network errors, automatic continuation when output is cut off, and a history trim that never orphans tool results.
- **Tunnel Doctor live probe:** a real `direct-tcpip` / remote-forward attempt is now ground truth for "administratively prohibited" and "connect failed", even when sshd_config isn't readable.
- **Real E2E suite (`tests/e2e`):** real OpenSSH (forwarding on and off), real attachments and real OpenRouter calls across 27 functional cases, plus UI screenshots and an HTML report.


## [1.0.0] — 2026-12-15 — First release
### Added
- **SuperPuTTY base:**
  - session tree with folders, tabs, views (tabs/grid/split), command bar and layouts;
  - import from PuTTY, SuperPuTTY, MobaXterm, SecureCRT and ssh_config.
- **MobaXterm features:**
  - MultiExec, an SFTP side panel that opens on connect, a remote file editor, tunnels (-L/-R/-D) with autostart;
  - X11 and agent forwarding, network tools, RDP/VNC launchers.
- **SecureCRT features:**
  - logon actions, startup commands, keyword highlighting, auto-reconnect;
  - a button bar, macros, Python scripting (`dt` API) and timestamped logs.
- **Workflow:** credential vault, command palette, command builder with placeholder forms, PROD snippet pack, offline JWT decoder.
- **AI operations agent:**
  - 53 tools, 10+ providers, streaming with Stop, reasoning display, proxy and CA support, model picker;
  - read-only, ask and auto modes, risk classification, impact warnings, editable approvals;
  - secret and subscriber-ID masking.
- **Tunnel Doctor:** root-cause analysis plus guided, approval-gated fixes for port conflicts, sshd forwarding policy, GatewayPorts, unreachable destinations and firewall rules.
- **Knowledge base:** built-in guide, troubleshooting, tunnels and PROD reference, plus your own docs and AI-learned fixes, all searched offline.
- **MOP / runbook export:** Notepad++ txt (CRLF), native PDF, HTML (print/Word), Markdown, sh and ps1; HTML dashboard reports.
- **Build and checks:** `--smoke` / `--selftest`, `Smoke_Test.bat`, `Build_EXE.bat`, Inno Setup installer, GitHub Actions Windows CI.
