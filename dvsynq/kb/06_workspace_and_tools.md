# Workspace layout, toolbar and text tools

## Windows keyboard shortcuts

Tap **Alt** to see a key on every button and field, also in dialogs. Type it to press the button. Esc goes back. Pointing at a button shows its keys, and every menu entry has an underlined letter.

Press **Ctrl+/** for a searchable guide. Full-screen programs (vim, nano, tmux, htop) get the function keys and Ctrl with a letter by themselves; Ctrl+V still pastes, and shortcuts with Ctrl+Shift stay with DVSynq (Ctrl+Shift+F search, Ctrl+Shift+W close). In the desktop app, select **Edit → Pass Ctrl and Alt keys to shell** to restore terminal control sequences for shell editors. Browsers may reserve shortcuts such as Ctrl+W and Ctrl+T.

| Keys | Action |
|---|---|
| Ctrl+F, Ctrl+H | Find, replace. In a terminal, Replace opens a separate editable copy with Copy and Save actions. |
| F3, Shift+F3 | Next or previous match, wrapping at either end |
| Ctrl+Shift+H | Show the all-tabs search field even when the toolbar is hidden. Enter lists results. |
| F4, Shift+F4 | Next or previous result in the Search panel |
| Ctrl+G | Go to a line in output or an editor |
| Ctrl+N, Ctrl+T, Ctrl+O | New session, the box at the top, open a text file |
| Ctrl+S | Save terminal output, the current file or the editable copy |
| Ctrl+Shift+1 to 8 | Show or hide Sessions, Tunnels, Snippets, Kubernetes, Health, Memory, Documents, Transfer |
| Ctrl+Shift+R | Reconnect |
| Ctrl+Shift+T | Reopen the closed tab |
| Ctrl+Shift+S, Ctrl+P | Save terminal output as, print |
| Ctrl+Shift+F9 | Record a macro |
| Ctrl+Shift+F10, Ctrl+Shift+F11 | Screenshots of all tabs, of the window |
| F6, F11, F10 or Alt | Next part of the window, full screen, keys on every button |
| Shift+F10 or the menu key | Right-click menu |
| Arrow keys, Enter, F2, Del, F5, Alt+Enter | In the session list and file lists: move, open, rename, delete, refresh, settings |
| Ctrl+Tab, Ctrl+Shift+Tab | Next or previous tab. Ctrl+PgDn and Ctrl+PgUp also work. |
| Ctrl+1 through Ctrl+8, Ctrl+9 | Jump to a numbered tab or the last tab |
| Ctrl+W, Ctrl+F4 | Close the active terminal using its confirmation setting |
| Ctrl+A, Ctrl+C, Ctrl+V | Select all, copy selection, paste. Ctrl+C without a terminal selection sends an interrupt. |
| Ctrl+X, Ctrl+Z, Ctrl+Y | Cut, undo and redo in editable fields |
| Ctrl+plus, Ctrl+minus, Ctrl+0 | Adjust terminal size or reset just the zoom |
| Ctrl+comma | Settings |

Search supports case, whole words, match counts and JavaScript regular expressions. Enable Regex to use capture groups such as `$1` in a replacement. Escape dismisses search. The existing Ctrl+Shift+F shortcut still finds text in the active terminal.

## Dockable workspace
- Every component is a panel: Sessions, Tunnels, Snippets, Tools, AI Agent, SFTP, Knowledge base, Documents and Search results.
- **Resize:** drag the thin splitter between a dock and the terminals, or between two stacked panes. Double-click a splitter to restore its default size.
- **Move or pin a panel:** drag its tab.
  - Drop it on the left, right or bottom edge to dock it there; a blue zone shows where it will land.
  - Drop it on another panel's tab strip to stack it as a tab.
  - Drop it in the open area to float it as a window.
- **Panel ⋮ menu** (or right-click a tab): Dock left / right / bottom, Add as tab, Split into its own pane, Float as window, Close, Reset view.
- **Floating window:** drag the title bar to move it, drag the corner to resize it, and use ⇤ / ⤓ / ⇥ to dock it back.
- **View** menu: show or hide each panel, the command bar, the format bar and the toolbar. Focus terminals (Ctrl+Shift+Z) hides everything except the terminals.
- **Reset view** (⟲ button, View menu, Settings → General, the box at the top, or **Ctrl+Shift+0**): restores the default layout when the alignment gets messed up.
- The layout is saved automatically in `ui_layout.json` in the data folder and restored at the next launch.

## The toolbar (Ctrl+F1)
Off at first. All of this is also in the menus or in the box at the top.
| Button | What it does | Shortcut |
|---|---|---|
| ＋ ⧉ ⟳ ✕ | new session, duplicate, reconnect, close tab | Ctrl+N / Ctrl+Shift+D / tab menu / Ctrl+W |
| Find box + Aa W .* + scope | find next / previous in the active tab; **Find all** in all / active / ticked tabs | Ctrl+Shift+H, Enter = Find all, Shift+Enter = previous |
| 🖍 ⌫ | mark all matches in every tab / clear marks | |
| 🔖 ⇡ ⇣ ☰ | toggle bookmark, previous / next bookmark, list bookmarks | Ctrl+F2, Shift+F2 / F2 |
| ⧩ | Filter lines (grep the output) | Ctrl+Shift+L |
| ⇋ | Compare tabs (diff) | Ctrl+Shift+K |
| Tт | Text tools | Ctrl+Shift+Y |
| .* | Regex tester | |
| 📡 🔐 | Network tools, JWT decoder | |
| 💾 📋 🧹 | save output to .txt, copy output, clear scrollback | |
| A− A+ | font size | Ctrl+- / Ctrl+= |
| 📢 | Mirror typing | Ctrl+Shift+M |
| ✦? ✦🔎 ✦🩺 | AI: explain selection, analyse search results, diagnose tab | Ctrl+Shift+E |

## Search results panel
- Works like Notepad++'s *Search results*: each search is one block, grouped by tab, with line numbers and highlighted matches.
- Click a line to jump to that tab and select the match. F4 / Shift+F4 go to the next / previous result.
- Older searches stay below, collapsed. Use Copy, Save, Ask AI and Clear (which also clears marks).

## Filter lines
- Options: regex, match case, invert (`grep -v`), ±N context lines, line numbers, remove duplicates. Run it on one tab or all tabs.
- Presets: Errors, Warnings, K8s problems (CrashLoopBackOff / Evicted / OOMKilled / ImagePull / Pending / 0/N ready), HTTP 4xx/5xx, IPs, Timestamps.

## Compare tabs
- Compare two tabs side by side, or pasted text.
- Turn on **ignore numbers / ages / timestamps** to compare the same `kubectl get pods` output from two sites (for example ALPHA and BRAVO) and see only structural differences.
- Export a unified `.diff`, or ask the AI to explain which differences matter.

## Text workbench
- Load the input from a selection, the tab's whole output or the clipboard. Chain operations with "⇐ use as input".
- **Lines:** sort A→Z / Z→A / numeric, remove duplicates, count duplicates (`uniq -c`), remove blank lines, trim, reverse, add line numbers, join with commas, split on , ; |, align columns.
- **Case / Encode:** UPPER / lower / Title, Base64, URL encode / decode, hex dump, strip ANSI colours, HTML escape.
- **Data:** JSON pretty / minify / → YAML, JWT decode (shows expiry), epoch → date, date → epoch, SHA-256, stats.
- **Extract:** IP addresses, URLs, error / warning lines, K8s pod names, hostnames, numbers.
- **Find / replace:** regex with `$1` groups; Column N works like `awk '{print $N}'`.

## AI agent tools for this
- `search_tabs(pattern)`: searches every tab and opens the Search results panel.
- `compare_tabs(tab_a, tab_b, ignore_numbers)`: unified diff of two tabs.
- `text_transform(op, text|tab, arg)`: deterministic versions of the workbench operations.
- `ui_action`: `reset_layout`, `show_panel`, `hide_panel`, `dock_panel('<panel>:left|right|bottom|float')`, `focus_mode`, `find_all`.

## DevOps tools (no AI needed, commands are only typed at the prompt)
- **Commands** (Ctrl+Shift+Q, Tools menu): 164 DevOps commands, filled in from pods, namespaces, addresses and files on the screen. Enter types the command, it does not run it.
- **Command builder** (Tools menu, tab of Help): choose a task or type what you want ("logs of a pod", "find big files") and press Enter, fill in the needed fields (one click for names on the screen; more under More options), then type the command at the prompt, copy it or save it as a snippet.
- **Ctrl + click** on a pod, deployment, service, node, address, unit, image or file in the output: commands for it.
- **Last output as table or tree** (Ctrl+Shift+9): sort, filter, copy as Markdown / JSON, save as CSV. JSON opens as a tree; click a name to copy its jq path.
- **Production system** (right-click a tab): red PROD mark, and a question before a red command. Type `yes`, or the name of the system when the command cannot be undone (namespace, storage, database, disk, folder tree). Enter alone means no. The question names the Kubernetes context and namespace. A red command for several terminals asks for their number. `--dry-run` does not ask. Safe on in the status bar (or type safety questions in the box) turns all these questions off: red commands run and several lines are pasted at once, as in PuTTY. A changed server key and the approval of Brain's commands stay.
- **Ctrl+Alt+↑ / ↓**: previous / next command. **Ctrl+Alt+PgUp / PgDn**: previous / next error.
- Hover help: rest the mouse on any button, field, option or menu entry and a box says what it does, with an example and its keys. Shift+F1 explains the selected field without the mouse. Turned off in Settings -> General -> hover help.
- Switch at the top, Normal or DevOps (Ctrl+Shift+F12, or type devops mode in the box at the top). DevOps mode: two-line tabs with facts, info line, times beside the lines. Normal mode: a plain terminal as in PuTTY, thin tabs with only the name. Point at a tab to read its facts.
- Facts on the tabs: ROOT, failed command with exit code, running command with time, broken tunnels, errors, Kubernetes context / namespace, another host, Git branch. Right-click a tab -> Shown on the tabs.
- Kubernetes context on a tab: what is set in that shell. Seen in the output of use-context, get-contexts, kubectx, kubens; exact when the shell reports it: right-click a tab -> Kubernetes context -> Show the current Kubernetes context on the tab, exactly. A ? means that it may have changed.
- Info line above each terminal (View -> Info line): state, session, user@host:folder and Git branch from the prompt, ROOT, Kubernetes context and namespace of the last kubectl/helm/flux, running command with its time, last command with time and exit code, errors in the last output, tunnels, jump host, recording, log, latency, graph, speed, time online, size. Click an item for the next step, right-click to choose items. It runs nothing on the server.
- Exit codes in the info line need a shell that reports them (OSC 133): Commands -> search "exit codes" -> run the line in bash.
- Themes: View -> Theme shows 23 as pictures. Linen is light with warm sides, soft violet and quiet headings. With their own style: Graphite, Pine (flat), Paper, Ink, Clear sight for colour blindness (lines), Arctic, Deep sea (round), Ember, Blueprint (blocks), Aurora (glow).
- Alt+A opens the Brain menu, Alt+W the menu of tabs and views.
- Icons: every session and folder has an icon, found from the protocol and the name. Right-click -> Icon... chooses another, Automatic goes back.
- Pins: right-click a session -> Pin to the top shows it above the tree as well. Unpin removes it there.
- Press and hold: deleting (sessions, folders, files, documents, tunnels, snippets, history) and approving a NOT SAFE command of the AI need a held button, or Enter held. A click does nothing. Esc cancels.
- Motion: Settings -> General -> Motion: as Windows, on, off. Press and hold stays when motion is off.
