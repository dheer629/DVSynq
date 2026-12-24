# DVSynq AI 1.1.31 · feature gallery

[User guide](USER_GUIDE.md) · [Project overview](../README.md) · [Guide figure index](SCREENSHOTS.md) · [Test results](validation/1.1.31/DVSYNQ-E2E.md)

Every picture below was captured from the real application window during an end-to-end run against real OpenSSH servers. Each scenario lists what was checked. Click a picture for full size.

**182 scenarios, 747 checks and 250 screenshots.**

## Contents

- [Session tree, Change Settings and views](#session-tree-change-settings-and-views)
- [Workspace, sessions and terminals](#workspace-sessions-and-terminals) · 69 scenarios, 210 checks
- [Formatting, Page view, spelling and safe commands (1.1.19-1.1.31)](#formatting-page-view-spelling-and-safe-commands-1119-1131) · 14 scenarios, 69 checks
- [PuTTY / SuperPuTTY import and tunnels](#putty--superputty-import-and-tunnels) · 11 scenarios, 59 checks
- [DVSynq Brain (AI helpers)](#dvsynq-brain-ai-helpers) · 16 scenarios, 74 checks
- [DVSynq modules: Connect, Transfer, Kube, Pulse, Memory, Flow, Insight, Vault and the command line](#dvsynq-modules-connect-transfer-kube-pulse-memory-flow-insight-vault-and-the-command-line) · 47 scenarios, 214 checks
- [Local document search](#local-document-search) · 12 scenarios, 46 checks
- [Notepad++-style tools and text from images](#notepad-style-tools-and-text-from-images) · 13 scenarios, 75 checks

## Session tree, Change Settings and views

**The session tree starts with every folder collapsed.**

[![The session tree starts with every folder collapsed.](images/1.1.31/guide/tree-collapsed.jpg)](images/1.1.31/guide/tree-collapsed.jpg)

**Right-click empty space for Expand all folders and Collapse all folders.**

[![Right-click empty space for Expand all folders and Collapse all folders.](images/1.1.31/guide/tree-menu.jpg)](images/1.1.31/guide/tree-menu.jpg)

**Opening the site session connects its gateway first, then connects through the gateway's SOCKS tunnel.**

[![Opening the site session connects its gateway first, then connects through the gateway's SOCKS tunnel.](images/1.1.31/guide/interdependent.jpg)](images/1.1.31/guide/interdependent.jpg)

**Hover a session to see its host, user, proxy and the session that provides it, tunnels and open tabs.**

[![Hover a session to see its host, user, proxy and the session that provides it, tunnels and open tabs.](images/1.1.31/guide/tree-hover.jpg)](images/1.1.31/guide/tree-hover.jpg)

**Check tunnels on the site session: its SOCKS proxy is reachable and provided by the gateway session.**

[![Check tunnels on the site session: its SOCKS proxy is reachable and provided by the gateway session.](images/1.1.31/guide/check-tunnels-proxy.jpg)](images/1.1.31/guide/check-tunnels-proxy.jpg)

**Check tunnels on the gateway: the SOCKS listener works, and an -L forward to a port with no service is flagged with the server's reason.**

[![Check tunnels on the gateway: the SOCKS listener works, and an -L forward to a port with no service is flagged with the server's reason.](images/1.1.31/guide/check-tunnels-gateway.jpg)](images/1.1.31/guide/check-tunnels-gateway.jpg)

**Change Settings, Session page: host, connection type, the Saved Sessions list with Load / Save / Delete, and close-on-exit.**

[![Change Settings, Session page: host, connection type, the Saved Sessions list with Load / Save / Delete, and close-on-exit.](images/1.1.31/guide/settings-session.jpg)](images/1.1.31/guide/settings-session.jpg)

**Window page: fixed columns and rows, scrollback with a Max button, and the tab title.**

[![Window page: fixed columns and rows, scrollback with a Max button, and the tab title.](images/1.1.31/guide/settings-window.jpg)](images/1.1.31/guide/settings-window.jpg)

**Appearance page: font, size and cursor for this session.**

[![Appearance page: font, size and cursor for this session.](images/1.1.31/guide/settings-appearance.jpg)](images/1.1.31/guide/settings-appearance.jpg)

**Proxy page: the SOCKS proxy, Test proxy now, and Connect this session first.**

[![Proxy page: the SOCKS proxy, Test proxy now, and Connect this session first.](images/1.1.31/guide/settings-proxy.jpg)](images/1.1.31/guide/settings-proxy.jpg)

**Tunnels page on the gateway's open tab: its forwards are marked running; Add / Remove and Apply change them live.**

[![Tunnels page on the gateway's open tab: its forwards are marked running; Add / Remove and Apply change them live.](images/1.1.31/guide/settings-tunnels.jpg)](images/1.1.31/guide/settings-tunnels.jpg)

**A saved session's settings: filter the Saved Sessions list, then Load, Save, Delete or Open.**

[![A saved session's settings: filter the Saved Sessions list, then Load, Save, Delete or Open.](images/1.1.31/guide/settings-saved-sessions.jpg)](images/1.1.31/guide/settings-saved-sessions.jpg)

**View menu: Always show host/IP in the session tree, Command bar, and the minimal view.**

[![View menu: Always show host/IP in the session tree, Command bar, and the minimal view.](images/1.1.31/guide/view-menu.jpg)](images/1.1.31/guide/view-menu.jpg)

**Command bar hidden: the terminal uses the full height. Multi-tab (Ctrl+Shift+B) brings it back.**

[![Command bar hidden: the terminal uses the full height. Multi-tab (Ctrl+Shift+B) brings it back.](images/1.1.31/guide/cmdbar-hidden.jpg)](images/1.1.31/guide/cmdbar-hidden.jpg)

**View → Always show host/IP adds the address column to the session tree.**

[![View → Always show host/IP adds the address column to the session tree.](images/1.1.31/guide/tree-hosts.jpg)](images/1.1.31/guide/tree-hosts.jpg)

**Ctrl+Shift+Space: find an open terminal by name, host or status.**

[![Ctrl+Shift+Space: find an open terminal by name, host or status.](images/1.1.31/guide/switch-terminal.jpg)](images/1.1.31/guide/switch-terminal.jpg)

**Help → Keyboard shortcuts: the searchable list of Windows shortcuts.**

[![Help → Keyboard shortcuts: the searchable list of Windows shortcuts.](images/1.1.31/guide/keyboard-guide.jpg)](images/1.1.31/guide/keyboard-guide.jpg)

## Workspace, sessions and terminals

Sessions and import, terminal views, MultiExec, command bar, snippets, search, logging, SFTP, tunnels, network tools, scripts, layouts, knowledge base, MOP, AI attachments, settings, themes and accessibility.

69 scenarios · 210 checks · all passed

### S01 · Start DVSynq (empty workspace)

Checked (2): app loaded with token auth; status bar shows version.

[![Start DVSynq (empty workspace)](images/1.1.31/ui/S01_Start_DVSynq__empty_workspace_.jpg)](images/1.1.31/ui/S01_Start_DVSynq__empty_workspace_.jpg)

### S02 · Theme menu: Windows light (white background, system colours)

Checked (2): Windows light theme applied (white, system colours); panels are white (Canvas system colour).

[![Theme menu: Windows light (white background, system colours)](images/1.1.31/ui/S02_Theme_menu__Windows_light__white_background__sys.jpg)](images/1.1.31/ui/S02_Theme_menu__Windows_light__white_background__sys.jpg)

### S03 · Import SuperPuTTY Sessions.XML

Checked (2): 2 sessions imported from SuperPuTTY XML; folders preserved (E2E/ALPHA, E2E/CHARLIE).

[![Import SuperPuTTY Sessions.XML](images/1.1.31/ui/S03_Import_SuperPuTTY_Sessions_XML.jpg)](images/1.1.31/ui/S03_Import_SuperPuTTY_Sessions_XML.jpg)

### S04 · Import OpenSSH config (with LocalForward)

Checked (1): ssh_config host imported with its LocalForward.

[![Import OpenSSH config (with LocalForward)](images/1.1.31/ui/S04_Import_OpenSSH_config__with_LocalForward_.jpg)](images/1.1.31/ui/S04_Import_OpenSSH_config__with_LocalForward_.jpg)

### S05 · New session editor (password, logon action, startup command, logging)

Checked (2): session saved in E2E/UI; password stored encrypted (not in sessions.json).

[![New session editor (password, logon action, startup command, logging)](images/1.1.31/ui/S05_New_session_editor__password__logon_action__star.jpg)](images/1.1.31/ui/S05_New_session_editor__password__logon_action__star.jpg)

[![New session editor (password, logon action, startup command, logging)](images/1.1.31/ui/S05a_session_editor.jpg)](images/1.1.31/ui/S05a_session_editor.jpg)

### S06 · Credential vault identity (shared by sessions)

Checked (1): identity saved in vault.

[![Credential vault identity (shared by sessions)](images/1.1.31/ui/S06_Credential_vault_identity__shared_by_sessions_.jpg)](images/1.1.31/ui/S06_Credential_vault_identity__shared_by_sessions_.jpg)

### S07 · Connect (double-click) + logon actions + startup commands

Checked (4): connected to real OpenSSH; logon action (expect/send) ran; startup command ran; remote shell works (whoami = opsuser).

[![Connect (double-click) + logon actions + startup commands](images/1.1.31/ui/S07_Connect__double_click____logon_actions___startup.jpg)](images/1.1.31/ui/S07_Connect__double_click____logon_actions___startup.jpg)

### S08 · Keyword highlighting on a real log

Checked (2): ERROR highlighted red (SecureCRT keyword rules); WARN highlighted yellow.

[![Keyword highlighting on a real log](images/1.1.31/ui/S08_Keyword_highlighting_on_a_real_log.jpg)](images/1.1.31/ui/S08_Keyword_highlighting_on_a_real_log.jpg)

### S09 · Connect using the vault identity

Checked (1): connected with vault identity (no password prompt).

[![Connect using the vault identity](images/1.1.31/ui/S09_Connect_using_the_vault_identity.jpg)](images/1.1.31/ui/S09_Connect_using_the_vault_identity.jpg)

[![Connect using the vault identity](images/1.1.31/ui/S09a_password_prompt.jpg)](images/1.1.31/ui/S09a_password_prompt.jpg)

### S10 · Terminal fits above the command bar (no hidden last line)

Checked (4): 1600x940: last terminal row is above the command bar and the view is on the newest line; 1366x768: last terminal row is above the command bar and the view is on the newest line; 1920x1050: last terminal row is above the command bar and the view is on the newest line; scrollback defaults to 100,000 lines.

[![Terminal fits above the command bar (no hidden last line)](images/1.1.31/ui/S10_Terminal_fits_above_the_command_bar__no_hidden_l.jpg)](images/1.1.31/ui/S10_Terminal_fits_above_the_command_bar__no_hidden_l.jpg)

### S11 · Active tab stands out; background output is flagged

Checked (4): current tab has a distinct surface, explicit label and 7:1 text contrast; window title names the session you are in; background tab with new output gets the activity marker; the marker clears when you switch to it.

[![Active tab stands out; background output is flagged](images/1.1.31/ui/S11_Active_tab_stands_out__background_output_is_flag.jpg)](images/1.1.31/ui/S11_Active_tab_stands_out__background_output_is_flag.jpg)

### S12 · Quick connect user@host:port with password prompt

Checked (3): password asked in the terminal (opsuser@127.0.0.1's password:); quick connect + password typed in the terminal -> connected; the password is never shown.

[![Quick connect user@host:port with password prompt](images/1.1.31/ui/S12_Quick_connect_user_host_port_with_password_promp.jpg)](images/1.1.31/ui/S12_Quick_connect_user_host_port_with_password_promp.jpg)

[![Quick connect user@host:port with password prompt](images/1.1.31/ui/S12a_multiexec.jpg)](images/1.1.31/ui/S12a_multiexec.jpg)

### S13 · Views: grid, split vertical, split horizontal

Checked (6): grid view; split-v view; split-v switches in place; split-h view; split-h switches in place; one current terminal.

[![Views: grid, split vertical, split horizontal](images/1.1.31/ui/S13_Views__grid__split_vertical__split_horizontal.jpg)](images/1.1.31/ui/S13_Views__grid__split_vertical__split_horizontal.jpg)

### S14 · Command bar broadcast to selected tabs

Checked (5): no implicit recipient; recipient preview; tab 1 received; tab 2 received; tab 3 (not selected) untouched.

[![Command bar broadcast to selected tabs](images/1.1.31/ui/S14_Command_bar_broadcast_to_selected_tabs.jpg)](images/1.1.31/ui/S14_Command_bar_broadcast_to_selected_tabs.jpg)

[![Command bar broadcast to selected tabs](images/1.1.31/ui/S14a_command_builder.jpg)](images/1.1.31/ui/S14a_command_builder.jpg)

### S15 · MultiExec (MobaXterm-style mirrored typing)

Checked (5): keyboard broadcast warning; typed once, ran in tab 1; mirrored to tab 2; unchecked terminal excluded; leaving confirmed group stops mirroring.

[![MultiExec (MobaXterm-style mirrored typing)](images/1.1.31/ui/S15_MultiExec__MobaXterm_style_mirrored_typing_.jpg)](images/1.1.31/ui/S15_MultiExec__MobaXterm_style_mirrored_typing_.jpg)

### S16 · Snippet stops on focus change without retargeting

Checked (3): first line reached original tab; focus change cancelled remaining lines; new focus received no lines.

[![Snippet stops on focus change without retargeting](images/1.1.31/ui/S16_Snippet_stops_on_focus_change_without_retargetin.jpg)](images/1.1.31/ui/S16_Snippet_stops_on_focus_change_without_retargetin.jpg)

### S17 · Button bar snippet

Checked (1): button-bar snippet ran df -h.

[![Button bar snippet](images/1.1.31/ui/S17_Button_bar_snippet.jpg)](images/1.1.31/ui/S17_Button_bar_snippet.jpg)

### S18 · Command builder snippet with {{placeholder}} choices

Checked (1): builder filled placeholder and ran it (real svc-b.log).

[![Command builder snippet with {{placeholder}} choices](images/1.1.31/ui/S18_Command_builder_snippet_with___placeholder___cho.jpg)](images/1.1.31/ui/S18_Command_builder_snippet_with___placeholder___cho.jpg)

[![Command builder snippet with {{placeholder}} choices](images/1.1.31/ui/S18a_remote_editor.jpg)](images/1.1.31/ui/S18a_remote_editor.jpg)

### S19 · Windows search shortcuts in a terminal and scratch copy

Checked (4): Find all reveals a hidden toolbar; F3 selects text in the terminal; Replace all edits only the copy; Undo restores the copy.

[![Windows search shortcuts in a terminal and scratch copy](images/1.1.31/ui/S19_Windows_search_shortcuts_in_a_terminal_and_scrat.jpg)](images/1.1.31/ui/S19_Windows_search_shortcuts_in_a_terminal_and_scrat.jpg)

### S20 · Find in scrollback (Ctrl+Shift+F)

Checked (1): find box opened.

[![Find in scrollback (Ctrl+Shift+F)](images/1.1.31/ui/S20_Find_in_scrollback__Ctrl_Shift_F_.jpg)](images/1.1.31/ui/S20_Find_in_scrollback__Ctrl_Shift_F_.jpg)

### S21 · Macro record + replay

Checked (2): macro recorded; macro replayed.

[![Macro record + replay](images/1.1.31/ui/S21_Macro_record___replay.jpg)](images/1.1.31/ui/S21_Macro_record___replay.jpg)

### S22 · Session logging + log viewer

Checked (3): session log file is being written; log has timestamped lines with real output; log viewer lists it.

[![Session logging + log viewer](images/1.1.31/ui/S22_Session_logging___log_viewer.jpg)](images/1.1.31/ui/S22_Session_logging___log_viewer.jpg)

[![Session logging + log viewer](images/1.1.31/ui/S22a_doctor_port_in_use.jpg)](images/1.1.31/ui/S22a_doctor_port_in_use.jpg)

### S23 · SFTP browser: list, upload, download

Checked (3): SFTP lists /home/opsuser/logs; upload landed on host byte-identical; download returns the remote file.

[![SFTP browser: list, upload, download](images/1.1.31/ui/S23_SFTP_browser__list__upload__download.jpg)](images/1.1.31/ui/S23_SFTP_browser__list__upload__download.jpg)

### S24 · SFTP remote editor, rename, delete

Checked (4): remote file saved via SFTP editor; rename on host (content moved); no error toasts; delete on host.

[![SFTP remote editor, rename, delete](images/1.1.31/ui/S24_SFTP_remote_editor__rename__delete.jpg)](images/1.1.31/ui/S24_SFTP_remote_editor__rename__delete.jpg)

### S25 · Create -L tunnel in the UI (Find free port)

Checked (1): -L tunnel running; real sshd banner through it.

[![Create -L tunnel in the UI (Find free port)](images/1.1.31/ui/S25_Create__L_tunnel_in_the_UI__Find_free_port_.jpg)](images/1.1.31/ui/S25_Create__L_tunnel_in_the_UI__Find_free_port_.jpg)

### S26 · Create SOCKS5 (-D) tunnel

Checked (1): SOCKS5 CONNECT through -D reaches real sshd.

[![Create SOCKS5 (-D) tunnel](images/1.1.31/ui/S26_Create_SOCKS5___D__tunnel.jpg)](images/1.1.31/ui/S26_Create_SOCKS5___D__tunnel.jpg)

### S27 · Tunnel Doctor on real hardened sshd (AllowTcpForwarding no)

Checked (3): start refused by live probe -> Tunnel Doctor opened automatically; root cause: AllowTcpForwarding (live probe on real sshd); fix offered with impact warning.

[![Tunnel Doctor on real hardened sshd (AllowTcpForwarding no)](images/1.1.31/ui/S27_Tunnel_Doctor_on_real_hardened_sshd__AllowTcpFor.jpg)](images/1.1.31/ui/S27_Tunnel_Doctor_on_real_hardened_sshd__AllowTcpFor.jpg)

### S28 · Tunnel Doctor: port in use -> Apply fix

Checked (2): port conflict diagnosed + fix applied after confirm; tunnel restarted on the free port and works.

[![Tunnel Doctor: port in use -> Apply fix](images/1.1.31/ui/S28_Tunnel_Doctor__port_in_use____Apply_fix.jpg)](images/1.1.31/ui/S28_Tunnel_Doctor__port_in_use____Apply_fix.jpg)

### S29 · Tunnel manager overview

Checked (1): tunnel list shows running + failed tunnels.

[![Tunnel manager overview](images/1.1.31/ui/S29_Tunnel_manager_overview.jpg)](images/1.1.31/ui/S29_Tunnel_manager_overview.jpg)

### S30 · Network tools: port scan with banners

Checked (2): port scan finds real sshd on 2222 and 2223; service banner captured.

[![Network tools: port scan with banners](images/1.1.31/ui/S30_Network_tools__port_scan_with_banners.jpg)](images/1.1.31/ui/S30_Network_tools__port_scan_with_banners.jpg)

### S31 · JWT decoder

Checked (1): subject, roles and validity decoded offline.

[![JWT decoder](images/1.1.31/ui/S31_JWT_decoder.jpg)](images/1.1.31/ui/S31_JWT_decoder.jpg)

[![JWT decoder](images/1.1.31/ui/S31a_palette.jpg)](images/1.1.31/ui/S31a_palette.jpg)

### S32 · SecureCRT-style Python script (dt API)

Checked (1): Python script opened a session and ran a real command.

[![SecureCRT-style Python script (dt API)](images/1.1.31/ui/S32_SecureCRT_style_Python_script__dt_API_.jpg)](images/1.1.31/ui/S32_SecureCRT_style_Python_script__dt_API_.jpg)

### S33 · Layouts: save, close all, restore

Checked (2): layout saved; layout restored 4 tabs.

[![Layouts: save, close all, restore](images/1.1.31/ui/S33_Layouts__save__close_all__restore.jpg)](images/1.1.31/ui/S33_Layouts__save__close_all__restore.jpg)

### S34 · Knowledge base search + article

Checked (1): offline knowledge base finds the tunnel guide.

[![Knowledge base search + article](images/1.1.31/ui/S34_Knowledge_base_search___article.jpg)](images/1.1.31/ui/S34_Knowledge_base_search___article.jpg)

### S35 · MOP generator (txt / pdf / html / md) + Documents panel

Checked (3): Notepad++ txt (CRLF) with literal commands; native PDF valid; html + md also written.

[![MOP generator (txt / pdf / html / md) + Documents panel](images/1.1.31/ui/S35_MOP_generator__txt___pdf___html___md____Document.jpg)](images/1.1.31/ui/S35_MOP_generator__txt___pdf___html___md____Document.jpg)

### S36 · AI chat attachments: image, log, PDF, XLSX, ZIP, terminal capture

Checked (4): 6 attachments pending (5 files + terminal capture); uploaded + classified; XLSX text extracted locally; PDF text extracted locally.

[![AI chat attachments: image, log, PDF, XLSX, ZIP, terminal capture](images/1.1.31/ui/S36_AI_chat_attachments__image__log__PDF__XLSX__ZIP_.jpg)](images/1.1.31/ui/S36_AI_chat_attachments__image__log__PDF__XLSX__ZIP_.jpg)

### S37 · Command palette (Ctrl+Shift+P)

Checked (2): typed text went to the palette, not the shell; palette switched the theme.

[![Command palette (Ctrl+Shift+P)](images/1.1.31/ui/S37_Command_palette__Ctrl_Shift_P_.jpg)](images/1.1.31/ui/S37_Command_palette__Ctrl_Shift_P_.jpg)

### S38 · Settings: theme swatches (app + terminal colours)

Checked (2): theme swatch applies live; terminal follows with white scheme.

[![Settings: theme swatches (app + terminal colours)](images/1.1.31/ui/S38_Settings__theme_swatches__app___terminal_colours.jpg)](images/1.1.31/ui/S38_Settings__theme_swatches__app___terminal_colours.jpg)

### S39 · Settings: AI providers + OpenRouter sign-in

Checked (2): 16 AI providers listed; Sign in with OpenRouter button present.

[![Settings: AI providers + OpenRouter sign-in](images/1.1.31/ui/S39_Settings__AI_providers___OpenRouter_sign_in.jpg)](images/1.1.31/ui/S39_Settings__AI_providers___OpenRouter_sign_in.jpg)

### S40 · Duplicate tab + reconnect

Checked (2): duplicate tab opened + connected; reconnect works.

[![Duplicate tab + reconnect](images/1.1.31/ui/S40_Duplicate_tab___reconnect.jpg)](images/1.1.31/ui/S40_Duplicate_tab___reconnect.jpg)

### S41 · Export sessions as OpenSSH config

Checked (1): ssh_config export.

[![Export sessions as OpenSSH config](images/1.1.31/ui/S41_evidence.jpg)](images/1.1.31/ui/S41_evidence.jpg)

### S42 · Session context menu: delete

Checked (1): session deleted via context menu.

[![Session context menu: delete](images/1.1.31/ui/S42_Session_context_menu__delete.jpg)](images/1.1.31/ui/S42_Session_context_menu__delete.jpg)

### S43 · Hot-button toolbar above the terminals

Checked (3): hot-button toolbar above the terminals (>= 25 buttons); toolbar sits directly above the terminal area; every hot button has a tooltip.

[![Hot-button toolbar above the terminals](images/1.1.31/ui/S43_Hot_button_toolbar_above_the_terminals.jpg)](images/1.1.31/ui/S43_Hot_button_toolbar_above_the_terminals.jpg)

### S44 · Find in all tabs -> Search results panel (Notepad++ style)

Checked (6): Ctrl+Shift+H focuses Find in all tabs; Find all searches every tab (results grouped by tab); Search results panel opens docked at the bottom; clicking a result jumps to the tab and selects the match; F4 moves to the next result; previous searches kept (collapsible history).

[![Find in all tabs -> Search results panel (Notepad++ style)](images/1.1.31/ui/S44_Find_in_all_tabs____Search_results_panel__Notepa.jpg)](images/1.1.31/ui/S44_Find_in_all_tabs____Search_results_panel__Notepa.jpg)

### S45 · Mark all + bookmarks (Ctrl+F2 / F2)

Checked (5): Mark all highlights matches; bookmark added on a line; next-bookmark scrolls to it; bookmarks listed in the results panel; Clear marks.

[![Mark all + bookmarks (Ctrl+F2 / F2)](images/1.1.31/ui/S45_Mark_all___bookmarks__Ctrl_F2___F2_.jpg)](images/1.1.31/ui/S45_Mark_all___bookmarks__Ctrl_F2___F2_.jpg)

### S46 · Filter lines (grep the output, invert, context)

Checked (3): Filter lines keeps only matching lines; invert (grep -v) works; context lines (±N).

[![Filter lines (grep the output, invert, context)](images/1.1.31/ui/S46_Filter_lines__grep_the_output__invert__context_.jpg)](images/1.1.31/ui/S46_Filter_lines__grep_the_output__invert__context_.jpg)

[![Filter lines (grep the output, invert, context)](images/1.1.31/ui/S46a_filter_lines.jpg)](images/1.1.31/ui/S46a_filter_lines.jpg)

### S47 · Compare two tabs side by side

Checked (3): compare two tabs shows added/removed lines; side-by-side diff rows coloured; unified diff available.

[![Compare two tabs side by side](images/1.1.31/ui/S47_Compare_two_tabs_side_by_side.jpg)](images/1.1.31/ui/S47_Compare_two_tabs_side_by_side.jpg)

[![Compare two tabs side by side](images/1.1.31/ui/S47a_compare_tabs.jpg)](images/1.1.31/ui/S47a_compare_tabs.jpg)

### S48 · Text workbench (Notepad++ TextFX-style tools)

Checked (9): extract pod names; extract IPs; epoch -> date; error/warning lines; JSON pretty; JSON -> YAML; ….

[![Text workbench (Notepad++ TextFX-style tools)](images/1.1.31/ui/S48_Text_workbench__Notepad___TextFX_style_tools_.jpg)](images/1.1.31/ui/S48_Text_workbench__Notepad___TextFX_style_tools_.jpg)

[![Text workbench (Notepad++ TextFX-style tools)](images/1.1.31/ui/S48a_text_workbench.jpg)](images/1.1.31/ui/S48a_text_workbench.jpg)

### S49 · Regex tester + save / copy output

Checked (5): regex tester highlights matches + groups; grep command generated; Save output downloads the tab text; Copy output to clipboard; ⋯ menu lists more tools.

[![Regex tester + save / copy output](images/1.1.31/ui/S49_Regex_tester___save___copy_output.jpg)](images/1.1.31/ui/S49_Regex_tester___save___copy_output.jpg)

[![Regex tester + save / copy output](images/1.1.31/ui/S49a_regex_tester.jpg)](images/1.1.31/ui/S49a_regex_tester.jpg)

### S50 · Workspace: resize docks with splitters

Checked (4): left dock resized by dragging the splitter; dock width applied on screen; double-click splitter restores default size; terminal re-fitted after resize.

[![Workspace: resize docks with splitters](images/1.1.31/ui/S50_Workspace__resize_docks_with_splitters.jpg)](images/1.1.31/ui/S50_Workspace__resize_docks_with_splitters.jpg)

### S51 · Workspace: drag panels to dock bottom / onto another group

Checked (4): drop-zone overlay shows 'Dock bottom'; Snippets dragged into the bottom dock; bottom dock visible with Snippets tree; Tools dropped onto right group as a tab.

[![Workspace: drag panels to dock bottom / onto another group](images/1.1.31/ui/S51_Workspace__drag_panels_to_dock_bottom___onto_ano.jpg)](images/1.1.31/ui/S51_Workspace__drag_panels_to_dock_bottom___onto_ano.jpg)

### S52 · Workspace: split a dock into resizable panes

Checked (3): left dock split into 2 panes; pane splitter resizes the stacked panes; panel ⋮ menu offers dock/float/split/close/reset.

[![Workspace: split a dock into resizable panes](images/1.1.31/ui/S52_Workspace__split_a_dock_into_resizable_panes.jpg)](images/1.1.31/ui/S52_Workspace__split_a_dock_into_resizable_panes.jpg)

### S53 · Workspace: float a panel as a movable, resizable window

Checked (4): SFTP floats as its own window; window moved by dragging its title bar; window resized from its corner; floating SFTP still lists remote files.

[![Workspace: float a panel as a movable, resizable window](images/1.1.31/ui/S53_Workspace__float_a_panel_as_a_movable__resizable.jpg)](images/1.1.31/ui/S53_Workspace__float_a_panel_as_a_movable__resizable.jpg)

### S54 · Workspace: layout persists across restart + View menu

Checked (4): layout saved to ui_layout.json; custom layout restored after restart; floating window restored; View menu lists panels, docks, focus and Reset view.

[![Workspace: layout persists across restart + View menu](images/1.1.31/ui/S54_Workspace__layout_persists_across_restart___View.jpg)](images/1.1.31/ui/S54_Workspace__layout_persists_across_restart___View.jpg)

### S55 · Workspace: focus mode + Reset view (Ctrl+Shift+0)

Checked (4): focus mode hides all docks; Ctrl+Shift+0 resets to the default layout; saved layout file removed; default panels usable again.

[![Workspace: focus mode + Reset view (Ctrl+Shift+0)](images/1.1.31/ui/S55_Workspace__focus_mode___Reset_view__Ctrl_Shift_0.jpg)](images/1.1.31/ui/S55_Workspace__focus_mode___Reset_view__Ctrl_Shift_0.jpg)

### S56 · Theme gallery: dvsynq

Checked (4): dvsynq applied; terminal (CLI) really renders the scheme background #07090D; distinct look (toolbar colour + accent differ from every other theme); coloured CLI output visible in the terminal.

[![Theme gallery: dvsynq](images/1.1.31/ui/S56_Theme_gallery__dvsynq.jpg)](images/1.1.31/ui/S56_Theme_gallery__dvsynq.jpg)

### S57 · Theme gallery: windows-light

Checked (6): windows-light applied; terminal (CLI) really renders the scheme background #ffffff; white/light CLI background (#ffffff); distinct look (toolbar colour + accent differ from every other theme); uses Windows system colours (Canvas, Highlight, CanvasText); coloured CLI output visible in the terminal.

[![Theme gallery: windows-light](images/1.1.31/ui/S57_Theme_gallery__windows_light.jpg)](images/1.1.31/ui/S57_Theme_gallery__windows_light.jpg)

### S58 · Theme gallery: system

Checked (3): system applied; terminal (CLI) really renders the scheme background #ffffff; coloured CLI output visible in the terminal.

[![Theme gallery: system](images/1.1.31/ui/S58_Theme_gallery__system.jpg)](images/1.1.31/ui/S58_Theme_gallery__system.jpg)

### S59 · Theme gallery: windows-dark

Checked (4): windows-dark applied; terminal (CLI) really renders the scheme background #0c0c0c; distinct look (toolbar colour + accent differ from every other theme); coloured CLI output visible in the terminal.

[![Theme gallery: windows-dark](images/1.1.31/ui/S59_Theme_gallery__windows_dark.jpg)](images/1.1.31/ui/S59_Theme_gallery__windows_dark.jpg)

### S60 · Theme gallery: light

Checked (5): light applied; terminal (CLI) really renders the scheme background #fafafa; white/light CLI background (#fafafa); distinct look (toolbar colour + accent differ from every other theme); coloured CLI output visible in the terminal.

[![Theme gallery: light](images/1.1.31/ui/S60_Theme_gallery__light.jpg)](images/1.1.31/ui/S60_Theme_gallery__light.jpg)

### S61 · Theme gallery: midnight

Checked (4): midnight applied; terminal (CLI) really renders the scheme background #0b0e14; distinct look (toolbar colour + accent differ from every other theme); coloured CLI output visible in the terminal.

[![Theme gallery: midnight](images/1.1.31/ui/S61_Theme_gallery__midnight.jpg)](images/1.1.31/ui/S61_Theme_gallery__midnight.jpg)

### S62 · Theme gallery: solarized-light

Checked (5): solarized-light applied; terminal (CLI) really renders the scheme background #fdf6e3; white/light CLI background (#fdf6e3); distinct look (toolbar colour + accent differ from every other theme); coloured CLI output visible in the terminal.

[![Theme gallery: solarized-light](images/1.1.31/ui/S62_Theme_gallery__solarized_light.jpg)](images/1.1.31/ui/S62_Theme_gallery__solarized_light.jpg)

### S63 · Theme gallery: solarized-dark

Checked (4): solarized-dark applied; terminal (CLI) really renders the scheme background #002b36; distinct look (toolbar colour + accent differ from every other theme); coloured CLI output visible in the terminal.

[![Theme gallery: solarized-dark](images/1.1.31/ui/S63_Theme_gallery__solarized_dark.jpg)](images/1.1.31/ui/S63_Theme_gallery__solarized_dark.jpg)

### S64 · Theme gallery: dracula

Checked (4): dracula applied; terminal (CLI) really renders the scheme background #282a36; distinct look (toolbar colour + accent differ from every other theme); coloured CLI output visible in the terminal.

[![Theme gallery: dracula](images/1.1.31/ui/S64_Theme_gallery__dracula.jpg)](images/1.1.31/ui/S64_Theme_gallery__dracula.jpg)

### S65 · Theme gallery: nord

Checked (4): nord applied; terminal (CLI) really renders the scheme background #2e3440; distinct look (toolbar colour + accent differ from every other theme); coloured CLI output visible in the terminal.

[![Theme gallery: nord](images/1.1.31/ui/S65_Theme_gallery__nord.jpg)](images/1.1.31/ui/S65_Theme_gallery__nord.jpg)

### S66 · Theme gallery: high-contrast

Checked (4): high-contrast applied; terminal (CLI) really renders the scheme background #000000; distinct look (toolbar colour + accent differ from every other theme); coloured CLI output visible in the terminal.

[![Theme gallery: high-contrast](images/1.1.31/ui/S66_Theme_gallery__high_contrast.jpg)](images/1.1.31/ui/S66_Theme_gallery__high_contrast.jpg)

### S67 · Theme gallery: matrix

Checked (4): matrix applied; terminal (CLI) really renders the scheme background #000800; distinct look (toolbar colour + accent differ from every other theme); coloured CLI output visible in the terminal.

[![Theme gallery: matrix](images/1.1.31/ui/S67_Theme_gallery__matrix.jpg)](images/1.1.31/ui/S67_Theme_gallery__matrix.jpg)

### S68 · System theme follows Windows light/dark mode live (white CLI in light mode)

Checked (2): System theme + Windows dark mode -> Windows dark (dark CLI); System theme + Windows light mode -> Windows light (white CLI).

[![System theme follows Windows light/dark mode live (white CLI in light mode)](images/1.1.31/ui/S68_System_theme_follows_Windows_light_dark_mode_liv.jpg)](images/1.1.31/ui/S68_System_theme_follows_Windows_light_dark_mode_liv.jpg)

[![System theme follows Windows light/dark mode live (white CLI in light mode)](images/1.1.31/ui/S68a_system_dark.jpg)](images/1.1.31/ui/S68a_system_dark.jpg)

### S69 · Windows High Contrast mode: app follows the system colours

Checked (2): Windows High Contrast (forced colours) overrides the app theme with system colours; the CLI switches to a high-contrast scheme too.

[![Windows High Contrast mode: app follows the system colours](images/1.1.31/ui/S69_Windows_High_Contrast_mode__app_follows_the_syst.jpg)](images/1.1.31/ui/S69_Windows_High_Contrast_mode__app_follows_the_syst.jpg)

[![Windows High Contrast mode: app follows the system colours](images/1.1.31/ui/S69a_forced_colours.jpg)](images/1.1.31/ui/S69a_forced_colours.jpg)

## Formatting, Page view, spelling and safe commands (1.1.19-1.1.31)

Format bar, Page view, Brain spelling, terminal switcher, Find and Replace, recipients, MultiExec groups, AI command review, connection pinning, Safe diagnosis, keyboard guide and AI settings.

14 scenarios · 69 checks · all passed

### S01 · Two real SSH tabs with output

Checked (3): ALPHA-gw: real SSH tab connected with sample output; BRAVO-gw: real SSH tab connected with sample output; format bar is visible above the terminal.

[![Two real SSH tabs with output](images/1.1.31/features/S01_Two_real_SSH_tabs_with_output.jpg)](images/1.1.31/features/S01_Two_real_SSH_tabs_with_output.jpg)

### S02 · Format bar: − / + / size box / Ctrl± / Ctrl+wheel / Reset

Checked (10): + twice: 14 -> 16 px on the active tab; zoom applies to every open tab (All tabs); size field shows the new size; − shrinks by 1 px; typing 20 in the size box sets 20 px; Ctrl + zooms in from the keyboard; ….

[![Format bar: − / + / size box / Ctrl± / Ctrl+wheel / Reset](images/1.1.31/features/S02_Format_bar__________size_box___Ctrl____Ctrl_whee.jpg)](images/1.1.31/features/S02_Format_bar__________size_box___Ctrl____Ctrl_whee.jpg)

### S03 · Format bar: bold, italic, underline, strike, fonts, spacing, colours, Save default

Checked (14): B makes the terminal text bold; B button shows pressed; I renders the text in italics; U and S add underline and strikethrough; font choice applies to the other tab too; sans-serif fonts are offered for the terminal; ….

[![Format bar: bold, italic, underline, strike, fonts, spacing, colours, Save default](images/1.1.31/features/S03_Format_bar__bold__italic__underline__strike__fon.jpg)](images/1.1.31/features/S03_Format_bar__bold__italic__underline__strike__fon.jpg)

[![Format bar: bold, italic, underline, strike, fonts, spacing, colours, Save default](images/1.1.31/features/S03a_format_bar_styled.jpg)](images/1.1.31/features/S03a_format_bar_styled.jpg)

### S04 · Page view: snapshot with reading fonts and formatting

Checked (6): Page view shows the terminal's real output; Page view uses a reading font (Georgia, Word-style); Page view bold; Page view zoom follows the terminal; closing Page view returns to the live terminal; Page view never wrote anything to the shell.

[![Page view: snapshot with reading fonts and formatting](images/1.1.31/features/S04_Page_view__snapshot_with_reading_fonts_and_forma.jpg)](images/1.1.31/features/S04_Page_view__snapshot_with_reading_fonts_and_forma.jpg)

[![Page view: snapshot with reading fonts and formatting](images/1.1.31/features/S04a_page_view.jpg)](images/1.1.31/features/S04a_page_view.jpg)

### S05 · Brain spelling: offline suggestions, DevOps words ignored

Checked (5): spelling suggestions appear under the AI box; suggestions are correct (plese → please, chek → check); commands and DevOps words are not flagged; clicking a suggestion fixes that word only; dictionary catches words outside the common-typo list (deploymnet → deployment).

[![Brain spelling: offline suggestions, DevOps words ignored](images/1.1.31/features/S05_Brain_spelling__offline_suggestions__DevOps_word.jpg)](images/1.1.31/features/S05_Brain_spelling__offline_suggestions__DevOps_word.jpg)

[![Brain spelling: offline suggestions, DevOps words ignored](images/1.1.31/features/S05a_spelling.jpg)](images/1.1.31/features/S05a_spelling.jpg)

### S06 · Switch terminal with Ctrl+Shift+Space

Checked (2): Ctrl+Shift+Space opens the switcher and filters by name; choosing it makes BRAVO the current terminal.

[![Switch terminal with Ctrl+Shift+Space](images/1.1.31/features/S06_Switch_terminal_with_Ctrl_Shift_Space.jpg)](images/1.1.31/features/S06_Switch_terminal_with_Ctrl_Shift_Space.jpg)

### S07 · Find and Replace in editable text

Checked (2): Ctrl+H Replace all changes every match in the editor; the terminal's own output was not changed.

[![Find and Replace in editable text](images/1.1.31/features/S07_Find_and_Replace_in_editable_text.jpg)](images/1.1.31/features/S07_Find_and_Replace_in_editable_text.jpg)

[![Find and Replace in editable text](images/1.1.31/features/S07a_replace.jpg)](images/1.1.31/features/S07a_replace.jpg)

### S08 · Command bar shows recipients and keeps the command when none is connected

Checked (4): command bar names its recipient before sending; no checked tab -> 'No target'; with no recipient the command stays in the bar; and nothing was sent to any terminal.

[![Command bar shows recipients and keeps the command when none is connected](images/1.1.31/features/S08_Command_bar_shows_recipients_and_keeps_the_comma.jpg)](images/1.1.31/features/S08_Command_bar_shows_recipients_and_keeps_the_comma.jpg)

### S09 · MultiExec needs a checked, confirmed group and stops when it changes

Checked (5): MultiExec will not start without a checked group; with both tabs checked and confirmed, MultiExec turns on; the stop button lists both recipients; typing is mirrored to both real terminals; changing the group turns MultiExec off.

[![MultiExec needs a checked, confirmed group and stops when it changes](images/1.1.31/features/S09_MultiExec_needs_a_checked__confirmed_group_and_s.jpg)](images/1.1.31/features/S09_MultiExec_needs_a_checked__confirmed_group_and_s.jpg)

[![MultiExec needs a checked, confirmed group and stops when it changes](images/1.1.31/features/S09a_multiexec.jpg)](images/1.1.31/features/S09a_multiexec.jpg)

### S10 · AI commands are shown in the target terminal and run only after approval (auto and ask)

Checked (8): auto: the command waits for approval and has not run; auto: the approval card names the target terminal; auto: after approval it runs in the visible terminal; auto: it ran once, only in ALPHA; ask: the command waits for approval and has not run; ask: the approval card names the target terminal; ….

[![AI commands are shown in the target terminal and run only after approval (auto and ask)](images/1.1.31/features/S10_AI_commands_are_shown_in_the_target_terminal_and.jpg)](images/1.1.31/features/S10_AI_commands_are_shown_in_the_target_terminal_and.jpg)

[![AI commands are shown in the target terminal and run only after approval (auto and ask)](images/1.1.31/features/S10a_approval.jpg)](images/1.1.31/features/S10a_approval.jpg)

### S11 · Commands stay pinned to the connection they were sent to

Checked (2): reconnect gives the tab a new connection id; a command addressed to the old connection is rejected.

[![Commands stay pinned to the connection they were sent to](images/1.1.31/features/S11_Commands_stay_pinned_to_the_connection_they_were.jpg)](images/1.1.31/features/S11_Commands_stay_pinned_to_the_connection_they_were.jpg)

### S12 · Safe diagnosis: local review, masking, signals and report

Checked (5): 'Use last 300 lines' loads the terminal output; Review locally masks the IMSI before anything is shared; local signals find the error and the crash loop; nothing was sent to the AI before approval; Save report writes a plain-text incident report.

[![Safe diagnosis: local review, masking, signals and report](images/1.1.31/features/S12_Safe_diagnosis__local_review__masking__signals_a.jpg)](images/1.1.31/features/S12_Safe_diagnosis__local_review__masking__signals_a.jpg)

[![Safe diagnosis: local review, masking, signals and report](images/1.1.31/features/S12a_safe_diagnosis.jpg)](images/1.1.31/features/S12a_safe_diagnosis.jpg)

### S13 · Searchable keyboard guide

Checked (1): keyboard guide lists Windows shortcuts.

[![Searchable keyboard guide](images/1.1.31/features/S13_Searchable_keyboard_guide.jpg)](images/1.1.31/features/S13_Searchable_keyboard_guide.jpg)

### S14 · AI settings: provider list and browser sign-in

Checked (2): provider list has 16 providers; OpenRouter offers browser sign-in.

[![AI settings: provider list and browser sign-in](images/1.1.31/features/S14_AI_settings__provider_list_and_browser_sign_in.jpg)](images/1.1.31/features/S14_AI_settings__provider_list_and_browser_sign_in.jpg)

[![AI settings: provider list and browser sign-in](images/1.1.31/features/S14a_ai_settings.jpg)](images/1.1.31/features/S14a_ai_settings.jpg)

## PuTTY / SuperPuTTY import and tunnels

Importing PuTTY and SuperPuTTY sessions, -L / -D / -R forwards carrying real traffic, PuTTY-style Change Settings, Check tunnels and Tunnel Doctor.

11 scenarios · 59 checks · all passed

### S01 · Import SuperPuTTY Sessions.XML + PuTTY .reg together (Tools -> Import)

Checked (5): Sessions.XML imported (3 SuperPuTTY sessions); putty_sessions.reg (UTF-16 reg export) imported, Default Settings skipped; SuperPuTTY session linked to its PuTTY session (file order XML -> REG); serial session shown as COM3 @ 9600; results table lists every session with its tunnels.

[![Import SuperPuTTY Sessions.XML + PuTTY .reg together (Tools -> Import)](images/1.1.31/tunnels/S01_Import_SuperPuTTY_Sessions_XML___PuTTY__reg_toge.jpg)](images/1.1.31/tunnels/S01_Import_SuperPuTTY_Sessions_XML___PuTTY__reg_toge.jpg)

[![Import SuperPuTTY Sessions.XML + PuTTY .reg together (Tools -> Import)](images/1.1.31/tunnels/S01a_import_dialog.jpg)](images/1.1.31/tunnels/S01a_import_dialog.jpg)

### S02 · Imported fields mapped correctly (folders, ports, forwards, keepalive, proxy, serial)

Checked (11): PuTTY: name URL-decoded, user@host split, port, folder; PuTTY PortForwardings -> L, D (4D), R tunnels; PuTTY keepalive (PingIntervalSecs) and terminal type; PuTTY SSH proxy (ProxyMethod 6) -> DVSynq jump host; PuTTY serial session; SuperPuTTY folder tree kept (PROD/ALPHA); ….

[![Imported fields mapped correctly (folders, ports, forwards, keepalive, proxy, serial)](images/1.1.31/tunnels/S02_Imported_fields_mapped_correctly__folders__ports.jpg)](images/1.1.31/tunnels/S02_Imported_fields_mapped_correctly__folders__ports.jpg)

### S03 · Session editor shows the imported tunnels

Checked (2): PuTTY-style Tunnels page lists the inherited forwards; settings window has the PuTTY categories.

[![Session editor shows the imported tunnels](images/1.1.31/tunnels/S03_Session_editor_shows_the_imported_tunnels.jpg)](images/1.1.31/tunnels/S03_Session_editor_shows_the_imported_tunnels.jpg)

[![Session editor shows the imported tunnels](images/1.1.31/tunnels/S03a_session_editor_tunnels.jpg)](images/1.1.31/tunnels/S03a_session_editor_tunnels.jpg)

### S04 · PuTTY session: -L, -D (SOCKS5), -R tunnels carry real traffic

Checked (8): password asked in the terminal for the imported PuTTY session; connected to real sshd; PuTTY: 3 tunnels started with the tab; PuTTY: -L 58963 -> web server through SSH; PuTTY: -D 39947 SOCKS5 CONNECT -> web server; PuTTY: -R 58255 on the SSH server -> back to this PC; PuTTY: live connection counters (each tunnel used once); ….

[![PuTTY session: -L, -D (SOCKS5), -R tunnels carry real traffic](images/1.1.31/tunnels/S04_PuTTY_session___L___D__SOCKS5____R_tunnels_carry.jpg)](images/1.1.31/tunnels/S04_PuTTY_session___L___D__SOCKS5____R_tunnels_carry.jpg)

### S05 · Change Settings on an open tab: add and remove a forward live

Checked (5): Tunnels page marks the forwards running on this connection; Check tunnels: L forwards verified through the server, D and R listed; Apply started L40367 on the open connection (real traffic); the change was saved to the session; Remove + Apply stopped it again.

[![Change Settings on an open tab: add and remove a forward live](images/1.1.31/tunnels/S05_Change_Settings_on_an_open_tab__add_and_remove_a.jpg)](images/1.1.31/tunnels/S05_Change_Settings_on_an_open_tab__add_and_remove_a.jpg)

[![Change Settings on an open tab: add and remove a forward live](images/1.1.31/tunnels/S05a_change_settings_tunnels.jpg)](images/1.1.31/tunnels/S05a_change_settings_tunnels.jpg)

[![Change Settings on an open tab: add and remove a forward live](images/1.1.31/tunnels/S05b_check_tunnels.jpg)](images/1.1.31/tunnels/S05b_check_tunnels.jpg)

### S06 · SuperPuTTY session using a PuTTY saved session: same tunnels work

Checked (9): closing the tab stops its tunnels (port freed); SuperPuTTY session connected; SuperPuTTY (via PuTTY session): 3 tunnels started with the tab; SuperPuTTY (via PuTTY session): -L 58963 -> web server through SSH; SuperPuTTY (via PuTTY session): -D 39947 SOCKS5 CONNECT -> web server; SuperPuTTY (via PuTTY session): -R 58255 on the SSH server -> back to this PC; ….

[![SuperPuTTY session using a PuTTY saved session: same tunnels work](images/1.1.31/tunnels/S06_SuperPuTTY_session_using_a_PuTTY_saved_session__.jpg)](images/1.1.31/tunnels/S06_SuperPuTTY_session_using_a_PuTTY_saved_session__.jpg)

### S07 · SuperPuTTY ExtraArgs (-L -D -R) tunnels carry real traffic

Checked (8): SuperPuTTY ExtraArgs session connected; ExtraArgs: 3 tunnels started with the tab; ExtraArgs: -L 41589 -> web server through SSH; ExtraArgs: -D 60849 SOCKS5 CONNECT -> web server; ExtraArgs: -R 59663 on the SSH server -> back to this PC; ExtraArgs: live connection counters (each tunnel used once); ….

[![SuperPuTTY ExtraArgs (-L -D -R) tunnels carry real traffic](images/1.1.31/tunnels/S07_SuperPuTTY_ExtraArgs___L__D__R__tunnels_carry_re.jpg)](images/1.1.31/tunnels/S07_SuperPuTTY_ExtraArgs___L__D__R__tunnels_carry_re.jpg)

### S08 · PuTTY session on hardened sshd: refused forward reported + Tunnel Doctor

Checked (6): hardened sshd session connects (shell works); forward refused by AllowTcpForwarding no is reported as a notification when used, not silent; nothing is written into the shell session; the tunnel shows the refusal as its error; Tunnel Doctor opens and names AllowTcpForwarding as root cause; Doctor offers a fix with an impact warning.

[![PuTTY session on hardened sshd: refused forward reported + Tunnel Doctor](images/1.1.31/tunnels/S08_PuTTY_session_on_hardened_sshd__refused_forward_.jpg)](images/1.1.31/tunnels/S08_PuTTY_session_on_hardened_sshd__refused_forward_.jpg)

[![PuTTY session on hardened sshd: refused forward reported + Tunnel Doctor](images/1.1.31/tunnels/S08a_tunnel_doctor.jpg)](images/1.1.31/tunnels/S08a_tunnel_doctor.jpg)

### S09 · Saved tunnel (Tunnels panel) using an imported PuTTY session

Checked (2): password saved at first connect is reused (no prompt); saved tunnel on an imported session (own SSH connection) works.

[![Saved tunnel (Tunnels panel) using an imported PuTTY session](images/1.1.31/tunnels/S09_Saved_tunnel__Tunnels_panel__using_an_imported_P.jpg)](images/1.1.31/tunnels/S09_Saved_tunnel__Tunnels_panel__using_an_imported_P.jpg)

### S10 · Export to OpenSSH config and re-import (round trip)

Checked (2): OpenSSH export contains LocalForward / DynamicForward / RemoteForward; re-import of exported config keeps the 3 forwards.

[![Export to OpenSSH config and re-import (round trip)](images/1.1.31/tunnels/S10_evidence.jpg)](images/1.1.31/tunnels/S10_evidence.jpg)

### S11 · Tunnel overview after all imports

Checked (1): overview: saved + per-tab tunnels visible.

[![Tunnel overview after all imports](images/1.1.31/tunnels/S11_Tunnel_overview_after_all_imports.jpg)](images/1.1.31/tunnels/S11_Tunnel_overview_after_all_imports.jpg)

## DVSynq Brain (AI helpers)

16 providers, helpers in the terminal, filter and compare panels, approval modes, attachments, privacy masking, and the agent driving the window. Answers come from a local protocol server; see the validation record for live-model runs.

16 scenarios · 74 checks · all passed

### S01 · Two real SSH tabs (ALPHA / BRAVO) with pod output

Checked (2): ALPHA-k8s1: real SSH tab connected with sample output; BRAVO-k8s1: real SSH tab connected with sample output.

[![Two real SSH tabs (ALPHA / BRAVO) with pod output](images/1.1.31/ai/S01_Two_real_SSH_tabs__ALPHA___BRAVO__with_pod_outpu.jpg)](images/1.1.31/ai/S01_Two_real_SSH_tabs__ALPHA___BRAVO__with_pod_outpu.jpg)

### S02 · Provider matrix: 16 providers, Test connection + auth headers

Checked (17): openrouter: Test connection OK, correct protocol + auth header; openai: Test connection OK, correct protocol + auth header; groq: Test connection OK, correct protocol + auth header; deepseek: Test connection OK, correct protocol + auth header; mistral: Test connection OK, correct protocol + auth header; gemini: Test connection OK, correct protocol + auth header; ….

[![Provider matrix: 16 providers, Test connection + auth headers](images/1.1.31/ai/S02_Provider_matrix__16_providers__Test_connection__.jpg)](images/1.1.31/ai/S02_Provider_matrix__16_providers__Test_connection__.jpg)

### S03 · AI helper ✦🩺 Diagnose tab (OpenRouter, streaming, ask mode)

Checked (6): agent run finished; tools ran on the real tab (read_terminal + search_tabs); streaming (SSE) requests used; tool calls round-tripped to the model; search_tabs opened the Search results panel; answer rendered as table + code block with Run/Copy.

[![AI helper ✦🩺 Diagnose tab (OpenRouter, streaming, ask mode)](images/1.1.31/ai/S03_AI_helper____Diagnose_tab__OpenRouter__streaming.jpg)](images/1.1.31/ai/S03_AI_helper____Diagnose_tab__OpenRouter__streaming.jpg)

### S04 · AI helper ✦? Explain selection (OpenAI, JSON mode)

Checked (3): run finished; selection sent and explained; non-streaming JSON request (OpenAI).

[![AI helper ✦? Explain selection (OpenAI, JSON mode)](images/1.1.31/ai/S04_AI_helper____Explain_selection__OpenAI__JSON_mod.jpg)](images/1.1.31/ai/S04_AI_helper____Explain_selection__OpenAI__JSON_mod.jpg)

### S05 · AI helper ✦🔎 Analyse search results (Anthropic)

Checked (3): run finished; Anthropic Messages protocol used; search hits sent and analysed.

[![AI helper ✦🔎 Analyse search results (Anthropic)](images/1.1.31/ai/S05_AI_helper____Analyse_search_results__Anthropic_.jpg)](images/1.1.31/ai/S05_AI_helper____Analyse_search_results__Anthropic_.jpg)

### S06 · AI helpers in Filter lines + Compare tabs (Azure OpenAI)

Checked (5): Filter -> Ask AI finished; filtered lines analysed; Azure api-key header; Compare -> Ask AI finished; diff explained.

[![AI helpers in Filter lines + Compare tabs (Azure OpenAI)](images/1.1.31/ai/S06_AI_helpers_in_Filter_lines___Compare_tabs__Azure.jpg)](images/1.1.31/ai/S06_AI_helpers_in_Filter_lines___Compare_tabs__Azure.jpg)

### S07 · AI helper # natural language -> command (Ollama, no key)

Checked (3): run finished; command bar filled with the generated literal command (not executed); local provider (Ollama) needs no API key.

[![AI helper # natural language -> command (Ollama, no key)](images/1.1.31/ai/S07_AI_helper___natural_language____command__Ollama_.jpg)](images/1.1.31/ai/S07_AI_helper___natural_language____command__Ollama_.jpg)

### S08 · Approval modes: readonly / ask (reject + approve) / auto / dangerous

Checked (7): readonly: write command denied, nothing changed; ask: approval card shows command + reason; ask + Reject: command not run; ask + Approve: command ran on the real host; auto: command waits for approval; auto: approved command ran; ….

[![Approval modes: readonly / ask (reject + approve) / auto / dangerous](images/1.1.31/ai/S08_Approval_modes__readonly___ask__reject___approve.jpg)](images/1.1.31/ai/S08_Approval_modes__readonly___ask__reject___approve.jpg)

[![Approval modes: readonly / ask (reject + approve) / auto / dangerous](images/1.1.31/ai/S08a_approval_card.jpg)](images/1.1.31/ai/S08a_approval_card.jpg)

[![Approval modes: readonly / ask (reject + approve) / auto / dangerous](images/1.1.31/ai/S08b_dangerous_card.jpg)](images/1.1.31/ai/S08b_dangerous_card.jpg)

### S09 · Attachments (image + log) and text-only model fallback

Checked (3): image + log sent as multimodal parts; request carried image_url part; text-only model: auto-retried without the image, still answered.

[![Attachments (image + log) and text-only model fallback](images/1.1.31/ai/S09_Attachments__image___log__and_text_only_model_fa.jpg)](images/1.1.31/ai/S09_Attachments__image___log__and_text_only_model_fa.jpg)

### S10 · Privacy masking on / off

Checked (2): privacy ON: IMSI never leaves the PC (pseudonymised); privacy OFF: sent as typed.

[![Privacy masking on / off](images/1.1.31/ai/S10_Privacy_masking_on___off.jpg)](images/1.1.31/ai/S10_Privacy_masking_on___off.jpg)

### S11 · Agent drives the UI: find in all tabs, dock panel, reset layout

Checked (4): search_tabs + text_transform tools answer from real tab data; agent opened Find-all results for the user; agent docked Search results on the right; agent reset the window layout.

[![Agent drives the UI: find in all tabs, dock panel, reset layout](images/1.1.31/ai/S11_Agent_drives_the_UI__find_in_all_tabs__dock_pane.jpg)](images/1.1.31/ai/S11_Agent_drives_the_UI__find_in_all_tabs__dock_pane.jpg)

[![Agent drives the UI: find in all tabs, dock panel, reset layout](images/1.1.31/ai/S11a_agent_docked_panel.jpg)](images/1.1.31/ai/S11a_agent_docked_panel.jpg)

### S12 · Quick chips + new conversation

Checked (2): K8s health chip runs a sweep and renders a table; New conversation clears the chat.

[![Quick chips + new conversation](images/1.1.31/ai/S12_Quick_chips___new_conversation.jpg)](images/1.1.31/ai/S12_Quick_chips___new_conversation.jpg)

### S13 · Conversation history, export, Stop

Checked (3): conversation history lists past chats; chat exported; Stop interrupts streaming.

[![Conversation history, export, Stop](images/1.1.31/ai/S13_Conversation_history__export__Stop.jpg)](images/1.1.31/ai/S13_Conversation_history__export__Stop.jpg)

### S14 · AI helper: Tunnel doctor chip (real sshd probe, port conflict)

Checked (5): Tunnel doctor chip: run finished; agent listed tunnels and ran the Tunnel Doctor on the failing ones; root cause AllowTcpForwarding found on the hardened sshd (real probe); port conflict found for the clashing tunnel; tool chain list_tunnels -> diagnose_tunnel.

[![AI helper: Tunnel doctor chip (real sshd probe, port conflict)](images/1.1.31/ai/S14_AI_helper__Tunnel_doctor_chip__real_sshd_probe__.jpg)](images/1.1.31/ai/S14_AI_helper__Tunnel_doctor_chip__real_sshd_probe__.jpg)

### S15 · AI helper: apply the Tunnel Doctor fix after approval

Checked (4): fix needs approval and shows what it changes; run finished; tunnel moved to a free port and running; real traffic through the fixed tunnel (sshd banner).

[![AI helper: apply the Tunnel Doctor fix after approval](images/1.1.31/ai/S15_AI_helper__apply_the_Tunnel_Doctor_fix_after_app.jpg)](images/1.1.31/ai/S15_AI_helper__apply_the_Tunnel_Doctor_fix_after_app.jpg)

[![AI helper: apply the Tunnel Doctor fix after approval](images/1.1.31/ai/S15a_fix_approval.jpg)](images/1.1.31/ai/S15a_fix_approval.jpg)

### S16 · AI helper: create a tunnel from a sentence

Checked (5): creating a tunnel asks first (ask mode); run finished; agent created + started the tunnel; real sshd banner through the AI-made tunnel; Tunnels panel shows it running.

[![AI helper: create a tunnel from a sentence](images/1.1.31/ai/S16_AI_helper__create_a_tunnel_from_a_sentence.jpg)](images/1.1.31/ai/S16_AI_helper__create_a_tunnel_from_a_sentence.jpg)

[![AI helper: create a tunnel from a sentence](images/1.1.31/ai/S16a_tunnels_panel.jpg)](images/1.1.31/ai/S16a_tunnels_panel.jpg)

## DVSynq modules: Connect, Transfer, Kube, Pulse, Memory, Flow, Insight, Vault and the command line

If this run had no Kubernetes cluster, the Kube pictures use the test suite's kubectl stand-in; the CI job runs the same scenarios against a real kind cluster.

47 scenarios · 214 checks · all passed

### S01 · Brand: home screen (logo, tagline, Import / Export / New session)

Checked (5): window title is 'DVSynq AI'; logo shown (toolbar, home, status bar); home screen: product name and tagline; home screen is clean: no developer name, LinkedIn or module blurbs; home screen: Import / Export / New session buttons.

[![Brand: home screen (logo, tagline, Import / Export / New session)](images/1.1.31/dvsynq/S01_Brand__home_screen__logo__tagline__Import___Expo.jpg)](images/1.1.31/dvsynq/S01_Brand__home_screen__logo__tagline__Import___Expo.jpg)

### S02 · Brand: subtle toolbar + status bar (name and LinkedIn only in About)

Checked (6): status bar: just 'DVSynq AI v1.1.31' (opens About); toolbar: no name or LinkedIn; Import and Export visible with their words; toolbar module buttons: Brain, Transfer, Kube, Pulse, Memory; every toolbar control fits and nothing overlaps; status bar version opens About; only DVSynq's own links can be opened (arbitrary URL refused).

[![Brand: subtle toolbar + status bar (name and LinkedIn only in About)](images/1.1.31/dvsynq/S02_Brand__subtle_toolbar___status_bar__name_and_Lin.jpg)](images/1.1.31/dvsynq/S02_Brand__subtle_toolbar___status_bar__name_and_Lin.jpg)

### S03 · Brand: About dialog - product ecosystem table + identity + LinkedIn

Checked (10): ecosystem table has the 11 modules exactly as specified; identity shows DVSynq.exe; identity shows dvsynq.yaml; identity shows dvsynq.db; identity shows #07090D; identity shows #00E5FF; ….

[![Brand: About dialog - product ecosystem table + identity + LinkedIn](images/1.1.31/dvsynq/S03_Brand__About_dialog___product_ecosystem_table___.jpg)](images/1.1.31/dvsynq/S03_Brand__About_dialog___product_ecosystem_table___.jpg)

### S04 · Brand: ecosystem rows open their module; module names on every panel

Checked (4): clicking 'DVSynq Kube' opens the Kube panel; clicking 'DVSynq Memory' opens the Memory panel; panel names: Connect, Flow, Brain, Transfer, Kube, Pulse, Memory; Brain panel header 'DVSynq Brain', Vault and Insight in Tools.

[![Brand: ecosystem rows open their module; module names on every panel](images/1.1.31/dvsynq/S04_Brand__ecosystem_rows_open_their_module__module_.jpg)](images/1.1.31/dvsynq/S04_Brand__ecosystem_rows_open_their_module__module_.jpg)

### S05 · Brand: theme (Midnight Black, Electric Cyan, Neon Violet)

Checked (4): DVSynq brand theme is the default; Midnight Black / Electric Cyan / Neon Violet; terminal colours follow the brand (background #07090D); brand theme listed first in Settings.

[![Brand: theme (Midnight Black, Electric Cyan, Neon Violet)](images/1.1.31/dvsynq/S05_Brand__theme__Midnight_Black__Electric_Cyan__Neo.jpg)](images/1.1.31/dvsynq/S05_Brand__theme__Midnight_Black__Electric_Cyan__Neo.jpg)

### S06 · Migration: DheerTerm data -> DVSynq (sessions, settings, KB) on first start

Checked (6): DheerTerm data folder copied to the DVSynq folder on first start; sessions carried over; settings carried over (font 15) and old default theme -> DVSynq brand theme; KB documents carried over; settings now live in dvsynq.yaml; the DheerTerm folder is left untouched (rollback possible).

[![Migration: DheerTerm data -> DVSynq (sessions, settings, KB) on first start](images/1.1.31/dvsynq/S06_evidence.jpg)](images/1.1.31/dvsynq/S06_evidence.jpg)

### S07 · Configuration dvsynq.yaml + local database dvsynq.db

Checked (4): dvsynq.yaml written with a header and no secrets; hand-edited dvsynq.yaml is applied (theme nord, font 17, readonly) and defaults fill the rest; a broken dvsynq.yaml is set aside and DVSynq still starts with defaults; dvsynq.db created (SQLite command history).

[![Configuration dvsynq.yaml + local database dvsynq.db](images/1.1.31/dvsynq/S07_evidence.jpg)](images/1.1.31/dvsynq/S07_evidence.jpg)

### S08 · DVSynq Connect: sessions by folder, open ALPHA9 over SSH

Checked (2): Connect panel lists the PROD sessions by folder; ALPHA9 connected to the real SSH host.

[![DVSynq Connect: sessions by folder, open ALPHA9 over SSH](images/1.1.31/dvsynq/S08_DVSynq_Connect__sessions_by_folder__open_ALPHA9_.jpg)](images/1.1.31/dvsynq/S08_DVSynq_Connect__sessions_by_folder__open_ALPHA9_.jpg)

### S09 · Terminal typography, page view and local spelling

Checked (6): Spelling leaves flags intact; Zoom and emphasis; Formatting retains earlier output and updates the terminal; Read-only page; Page typography follows through to live output; Session font restored.

[![Terminal typography, page view and local spelling](images/1.1.31/dvsynq/S09_Terminal_typography__page_view_and_local_spellin.jpg)](images/1.1.31/dvsynq/S09_Terminal_typography__page_view_and_local_spellin.jpg)

### S10 · DVSynq Transfer: SFTP upload + download (byte-identical)

Checked (2): upload over SFTP: byte-identical on the host; download over SFTP returns the same size.

[![DVSynq Transfer: SFTP upload + download (byte-identical)](images/1.1.31/dvsynq/S10_DVSynq_Transfer__SFTP_upload___download__byte_id.jpg)](images/1.1.31/dvsynq/S10_DVSynq_Transfer__SFTP_upload___download__byte_id.jpg)

### S11 · DVSynq Transfer: SCP mode - list, upload, download, mkdir, move, edit, delete

Checked (7): SCP mode lists the folder (ls over the exec channel); upload over SCP: byte-identical on the host; download over SCP: same SHA-256; mkdir in SCP mode; rename/move in SCP mode; remote editor read/write in SCP mode; ….

[![DVSynq Transfer: SCP mode - list, upload, download, mkdir, move, edit, delete](images/1.1.31/dvsynq/S11_DVSynq_Transfer__SCP_mode___list__upload__downlo.jpg)](images/1.1.31/dvsynq/S11_DVSynq_Transfer__SCP_mode___list__upload__downlo.jpg)

### S12 · DVSynq Transfer: host without SFTP subsystem -> automatic SCP fallback

Checked (3): the DELTA host really has no SFTP subsystem (SFTP-only request fails); Auto mode falls back to SCP and lists the folder; download works on the no-SFTP host (via SCP).

[![DVSynq Transfer: host without SFTP subsystem -> automatic SCP fallback](images/1.1.31/dvsynq/S12_DVSynq_Transfer__host_without_SFTP_subsystem____.jpg)](images/1.1.31/dvsynq/S12_DVSynq_Transfer__host_without_SFTP_subsystem____.jpg)

### S13 · DVSynq Kube: health sweep + pods (kubectl stand-in: no cluster on this machine)

Checked (4): health sweep summary: nodes Ready, crashy not running; crashy shown in CrashLoopBackOff / Error; pods view runs the literal command (no variables); pods: web Running.

[![DVSynq Kube: health sweep + pods (kubectl stand-in: no cluster on this machine)](images/1.1.31/dvsynq/S13_DVSynq_Kube__health_sweep___pods.jpg)](images/1.1.31/dvsynq/S13_DVSynq_Kube__health_sweep___pods.jpg)

### S14 · DVSynq Kube: previous logs of the crash-looping pod (root cause)

Checked (3): previous logs of the crashed container show the root cause; runtime had discarded the previous log -> fell back to the current container and said so; commands are literal (kubectl -n prod-demo logs crashy ...).

[![DVSynq Kube: previous logs of the crash-looping pod (root cause)](images/1.1.31/dvsynq/S14_DVSynq_Kube__previous_logs_of_the_crash_looping_.jpg)](images/1.1.31/dvsynq/S14_DVSynq_Kube__previous_logs_of_the_crash_looping_.jpg)

### S15 · DVSynq Kube: changing actions are typed for review, never run; injection refused

Checked (5): rollout restart is typed into the terminal for review; ... and NOT executed (deployment generation unchanged); panel says it was typed, not run; shell injection in a namespace is refused; switching hosts clears the Kubernetes target and result.

[![DVSynq Kube: changing actions are typed for review, never run; injection refused](images/1.1.31/dvsynq/S15_DVSynq_Kube__changing_actions_are_typed_for_revi.jpg)](images/1.1.31/dvsynq/S15_DVSynq_Kube__changing_actions_are_typed_for_revi.jpg)

### S16 · DVSynq Pulse: host health checked against /proc and df on the host

Checked (8): 3 open tabs monitored; CPU count matches the host; memory total matches /proc/meminfo; memory used % within 5 points of /proc/meminfo; root disk % matches df; hostname and uptime reported; ….

[![DVSynq Pulse: host health checked against /proc and df on the host](images/1.1.31/dvsynq/S16_DVSynq_Pulse__host_health_checked_against__proc_.jpg)](images/1.1.31/dvsynq/S16_DVSynq_Pulse__host_health_checked_against__proc_.jpg)

### S17 · DVSynq Pulse: thresholds (warn / crit) and failed units

Checked (3): load 7.9 on 4 CPU -> warn; 98% memory and 97% disk -> crit; failed systemd unit reported.

[![DVSynq Pulse: thresholds (warn / crit) and failed units](images/1.1.31/dvsynq/S17_evidence.jpg)](images/1.1.31/dvsynq/S17_evidence.jpg)

### S18 · DVSynq Memory: command history in dvsynq.db (command bar, Flow, Kube, Transfer)

Checked (7): clicking the Flow tab opens Flow (never closes it); command bar command recorded (source cmdbar, session ALPHA9, host); Flow snippet recorded (source flow); Kube commands recorded with exit codes (source kube); Transfer operations recorded (source transfer); search filters the history; ….

[![DVSynq Memory: command history in dvsynq.db (command bar, Flow, Kube, Transfer)](images/1.1.31/dvsynq/S18_DVSynq_Memory__command_history_in_dvsynq_db__com.jpg)](images/1.1.31/dvsynq/S18_DVSynq_Memory__command_history_in_dvsynq_db__com.jpg)

### S19 · DVSynq Flow: snippets, macros, MultiExec and scripts in one panel

Checked (6): inactive dock tabs' close buttons can't be hit by a click on the tab; switching Flow/Tools tabs repeatedly never closes a panel; Flow panel: snippets, macros, scripts & automation; empty selection cannot broadcast; MultiExec toggled from Flow; Python scripts opened from Flow.

[![DVSynq Flow: snippets, macros, MultiExec and scripts in one panel](images/1.1.31/dvsynq/S19_DVSynq_Flow__snippets__macros__MultiExec_and_scr.jpg)](images/1.1.31/dvsynq/S19_DVSynq_Flow__snippets__macros__MultiExec_and_scr.jpg)

### S20 · DVSynq Insight: root-cause workflows -> Brain

Checked (4): Insight offers 6 root-cause workflows; Safe diagnosis masks evidence before approval; Local review detects memory and restart signals without a model request; Insight hands the question to DVSynq Brain.

[![DVSynq Insight: root-cause workflows -> Brain](images/1.1.31/dvsynq/S20_DVSynq_Insight__root_cause_workflows____Brain.jpg)](images/1.1.31/dvsynq/S20_DVSynq_Insight__root_cause_workflows____Brain.jpg)

### S21 · DVSynq Vault + DVSynq Brain / Agents identity

Checked (4): Vault dialog opens from 'DVSynq Vault'; Brain greets as DVSynq Brain with the tagline and Agents; approval selector is labelled for DVSynq Agents; agent system prompt carries the brand and every module.

[![DVSynq Vault + DVSynq Brain / Agents identity](images/1.1.31/dvsynq/S21_DVSynq_Vault___DVSynq_Brain___Agents_identity.jpg)](images/1.1.31/dvsynq/S21_DVSynq_Vault___DVSynq_Brain___Agents_identity.jpg)

### S22 · Brand on MOP exports (txt / html / sh)

Checked (3): MOP .txt footer: Generated by DVSynq AI (no personal name in documents); MOP .html and .sh carry the product brand only; MOP author defaults to DVSynq Agents.

[![Brand on MOP exports (txt / html / sh)](images/1.1.31/dvsynq/S22_evidence.jpg)](images/1.1.31/dvsynq/S22_evidence.jpg)

### S23 · Tab colours: every tab its own colour (tab, terminal frame, status bar) + Alt+number

Checked (5): 5 open tabs, every one with its own colour; the tab bar shows each tab's colour; the active terminal is framed in its tab colour; status bar shows the active tab's colour chip; Alt+2 switches to the second tab.

[![Tab colours: every tab its own colour (tab, terminal frame, status bar) + Alt+number](images/1.1.31/dvsynq/S23_Tab_colours__every_tab_its_own_colour__tab__term.jpg)](images/1.1.31/dvsynq/S23_Tab_colours__every_tab_its_own_colour__tab__term.jpg)

### S24 · Tab colours: colour picker, Auto, and 'one colour per site folder' mode

Checked (3): picked colour applied to the tab; 'Auto' picks a colour no other open tab uses; 'one colour per site folder' mode: same folder -> same colour.

[![Tab colours: colour picker, Auto, and 'one colour per site folder' mode](images/1.1.31/dvsynq/S24_Tab_colours__colour_picker__Auto__and__one_colou.jpg)](images/1.1.31/dvsynq/S24_Tab_colours__colour_picker__Auto__and__one_colou.jpg)

### S25 · Multi-tab mode - Type: one command typed into 3 selected terminals (grid view, colour-framed)

Checked (6): Multi-tab bar opens with a chip per tab; 3 tabs selected via chips; typed into all 3 selected terminals; ... and not into the unselected DELTA9-site tab; the alpha site tab ran it as its own user; recorded in the command history (source multitab).

[![Multi-tab mode - Type: one command typed into 3 selected terminals (grid view, colour-framed)](images/1.1.31/dvsynq/S25_Multi_tab_mode___Type__one_command_typed_into_3_.jpg)](images/1.1.31/dvsynq/S25_Multi_tab_mode___Type__one_command_typed_into_3_.jpg)

### S26 · Multi-tab mode - Collect: one command on 3 site tabs, results side by side, differences highlighted

Checked (6): 3 result cards, one per selected tab; each card shows that host's real file (DELTA: geo-redundant, file_mediation=stopped); differences against the first tab are highlighted; 'outputs differ' summary; nothing was typed into the terminals (exec channel); 'differences only' hides identical lines.

[![Multi-tab mode - Collect: one command on 3 site tabs, results side by side, differences highlighted](images/1.1.31/dvsynq/S26_Multi_tab_mode___Collect__one_command_on_3_site_.jpg)](images/1.1.31/dvsynq/S26_Multi_tab_mode___Collect__one_command_on_3_site_.jpg)

### S27 · Multi-tab mode: dangerous commands ask first; select by site folder, All, Invert

Checked (4): dangerous multi-tab command needs confirmation, with impact; Cancel: nothing ran on any tab; site folder 'SITES' selects every open tab of that folder; Invert selects the other connected tabs.

[![Multi-tab mode: dangerous commands ask first; select by site folder, All, Invert](images/1.1.31/dvsynq/S27_Multi_tab_mode__dangerous_commands_ask_first__se.jpg)](images/1.1.31/dvsynq/S27_Multi_tab_mode__dangerous_commands_ask_first__se.jpg)

### S28 · Multi-tab with DVSynq Brain: '#' on selected tabs, Brain selects tabs and runs side by side

Checked (4): '#' in multi-tab mode: Brain ran on exactly the selected tabs and compared them; Brain's run appears in the Multi-run panel; Brain ticked the site tabs and switched the bar to Collect (select_tabs); Brain's comparison shows both roles.

[![Multi-tab with DVSynq Brain: '#' on selected tabs, Brain selects tabs and runs side by side](images/1.1.31/dvsynq/S28_Multi_tab_with_DVSynq_Brain______on_selected_tab.jpg)](images/1.1.31/dvsynq/S28_Multi_tab_with_DVSynq_Brain______on_selected_tab.jpg)

### S29 · Multi-tab mode keyboard toggle (Ctrl+Shift+B)

Checked (2): Ctrl+Shift+B toggles Multi-tab mode off; ... and on again.

[![Multi-tab mode keyboard toggle (Ctrl+Shift+B)](images/1.1.31/dvsynq/S29_Multi_tab_mode_keyboard_toggle__Ctrl_Shift_B_.jpg)](images/1.1.31/dvsynq/S29_Multi_tab_mode_keyboard_toggle__Ctrl_Shift_B_.jpg)

### S30 · CLI: dvsynq sessions / version / help

Checked (4): dvsynq sessions lists all three PROD sessions by folder; --json is machine-readable; dvsynq version -> DVSynq AI 1.1.31; help lists connect, sessions, kube, monitor, sftp, ai, ask.

[![CLI: dvsynq sessions / version / help](images/1.1.31/dvsynq/S30_cli.jpg)](images/1.1.31/dvsynq/S30_cli.jpg)

### S31 · CLI: dvsynq connect ALPHA9-style -> tab opens in the running window

Checked (3): dvsynq connect hands the session to the running window; a new BRAVO9 tab opened in the window; unknown session -> clear error, exit 2.

[![CLI: dvsynq connect ALPHA9-style -> tab opens in the running window](images/1.1.31/dvsynq/S31_cli.jpg)](images/1.1.31/dvsynq/S31_cli.jpg)

### S32 · CLI: dvsynq monitor (DVSynq Pulse in the console)

Checked (2): Pulse table for both hosts; memory % / disk % columns match the host (~10.9% / 25%).

[![CLI: dvsynq monitor (DVSynq Pulse in the console)](images/1.1.31/dvsynq/S32_cli.jpg)](images/1.1.31/dvsynq/S32_cli.jpg)

### S33 · CLI: dvsynq sftp / scp put + get (SHA-256) and SCP fallback

Checked (5): sftp: put is byte-identical; sftp: get is byte-identical (via sftp); scp: put is byte-identical; scp: get is byte-identical (via scp); no-SFTP host: dvsynq sftp falls back to SCP and lists files.

[![CLI: dvsynq sftp / scp put + get (SHA-256) and SCP fallback](images/1.1.31/dvsynq/S33_cli.jpg)](images/1.1.31/dvsynq/S33_cli.jpg)

### S34 · CLI: dvsynq kube (health sweep + previous logs) - kubectl stand-in

Checked (2): health sweep in the console: crashy found, exit 1 (problem); previous logs show the root cause.

[![CLI: dvsynq kube (health sweep + previous logs) - kubectl stand-in](images/1.1.31/dvsynq/S34_cli.jpg)](images/1.1.31/dvsynq/S34_cli.jpg)

### S35 · CLI: dvsynq ask / ai (DVSynq Brain in the console, tools on the real host)

Checked (5): Noninteractive --yes cannot authorize a terminal command; the tool step is shown in the console; Certificate command requires interactive approval; model received real tool output from the host; dvsynq ai: interactive chat answers and exits cleanly.

[![CLI: dvsynq ask / ai (DVSynq Brain in the console, tools on the real host)](images/1.1.31/dvsynq/S35_cli.jpg)](images/1.1.31/dvsynq/S35_cli.jpg)

### S36 · CLI: dvsynq history + dvsynq config

Checked (4): CLI runs are in the shared history (dvsynq.db); history search finds the Kube panel's kubectl commands; dvsynq config --path -> dvsynq.yaml; dvsynq config shows the YAML without secrets.

[![CLI: dvsynq history + dvsynq config](images/1.1.31/dvsynq/S36_cli.jpg)](images/1.1.31/dvsynq/S36_cli.jpg)

### S37 · DVSynq Transfer: WinSCP-style dual pane - Local (this PC) | Remote, wide view

Checked (5): Wide view docks Transfer full-width at the bottom; Local pane lists this PC's folder; Remote pane lists the host folder side by side; panes are side by side in wide view; Places menu offers Home (and Desktop/Downloads/Documents where present).

[![DVSynq Transfer: WinSCP-style dual pane - Local (this PC) | Remote, wide view](images/1.1.31/dvsynq/S37_DVSynq_Transfer__WinSCP_style_dual_pane___Local_.jpg)](images/1.1.31/dvsynq/S37_DVSynq_Transfer__WinSCP_style_dual_pane___Local_.jpg)

### S38 · DVSynq Transfer: drag a local folder onto Remote -> recursive upload

Checked (3): dragging a local folder onto Remote uploads it recursively; byte-identical (400 KB binary); transfer queue shows files, folders, size and protocol.

[![DVSynq Transfer: drag a local folder onto Remote -> recursive upload](images/1.1.31/dvsynq/S38_DVSynq_Transfer__drag_a_local_folder_onto_Remote.jpg)](images/1.1.31/dvsynq/S38_DVSynq_Transfer__drag_a_local_folder_onto_Remote.jpg)

### S39 · DVSynq Transfer: drag a remote file/folder onto Local -> download (folder-row targets)

Checked (2): dragging a remote file onto Local downloads it into the open folder; dropping on a local folder row targets that folder (deploy-bundle/deploy-bundle).

[![DVSynq Transfer: drag a remote file/folder onto Local -> download (folder-row targets)](images/1.1.31/dvsynq/S39_DVSynq_Transfer__drag_a_remote_file_folder_onto_.jpg)](images/1.1.31/dvsynq/S39_DVSynq_Transfer__drag_a_remote_file_folder_onto_.jpg)

### S40 · DVSynq Transfer: multi-select, Upload ->, overwrite confirm, F5

Checked (4): Ctrl+click selects several local items; Upload -> copies the selection to the remote folder; re-upload asks before overwriting and overwrites after OK; F5 in the Remote pane downloads the selection.

[![DVSynq Transfer: multi-select, Upload ->, overwrite confirm, F5](images/1.1.31/dvsynq/S40_DVSynq_Transfer__multi_select__Upload_____overwr.jpg)](images/1.1.31/dvsynq/S40_DVSynq_Transfer__multi_select__Upload_____overwr.jpg)

### S41 · DVSynq Transfer: double-click navigation, New folder, drop from Explorer, drag out to Explorer

Checked (7): double-click opens a local folder; Up goes to the parent folder; double-click opens a remote folder; double-click on a remote file downloads it; New local folder; files dropped from Windows Explorer onto Local are copied into that folder; ….

[![DVSynq Transfer: double-click navigation, New folder, drop from Explorer, drag out to Explorer](images/1.1.31/dvsynq/S41_DVSynq_Transfer__double_click_navigation__New_fo.jpg)](images/1.1.31/dvsynq/S41_DVSynq_Transfer__double_click_navigation__New_fo.jpg)

### S42 · DVSynq Transfer: folder download by drag on the host without SFTP (SCP)

Checked (2): no-SFTP host browses over SCP; whole remote folder downloaded over SCP (drag).

[![DVSynq Transfer: folder download by drag on the host without SFTP (SCP)](images/1.1.31/dvsynq/S42_DVSynq_Transfer__folder_download_by_drag_on_the_.jpg)](images/1.1.31/dvsynq/S42_DVSynq_Transfer__folder_download_by_drag_on_the_.jpg)

### S43 · DVSynq Transfer with DVSynq Brain (transfer_files)

Checked (3): the transfer asked for approval first (DVSynq Agents, ask mode); DVSynq Brain downloaded the folder with transfer_files; Brain's transfer is in the command history.

[![DVSynq Transfer with DVSynq Brain (transfer_files)](images/1.1.31/dvsynq/S43_DVSynq_Transfer_with_DVSynq_Brain__transfer_file.jpg)](images/1.1.31/dvsynq/S43_DVSynq_Transfer_with_DVSynq_Brain__transfer_file.jpg)

### S44 · Configuration export: everything to one file, passwords encrypted with a passphrase

Checked (4): one file saved to Downloads (native window safe - no browser download needed); all sessions, folders, settings, snippets and layouts are in it; passwords and the API key are encrypted, never in plain text; dialog shows what was exported.

[![Configuration export: everything to one file, passwords encrypted with a passphrase](images/1.1.31/dvsynq/S44_Configuration_export__everything_to_one_file__pa.jpg)](images/1.1.31/dvsynq/S44_Configuration_export__everything_to_one_file__pa.jpg)

### S45 · Configuration import: preview, wrong passphrase refused, merge restores sessions + passwords + settings, backup first

Checked (7): BRAVO9 deleted and theme changed (to be restored); a wrong passphrase is refused and nothing is imported; merge restored BRAVO9 with its saved password; existing sessions updated, not duplicated; settings restored (theme back from dracula); the configuration before the import was backed up; ….

[![Configuration import: preview, wrong passphrase refused, merge restores sessions + passwords + settings, backup first](images/1.1.31/dvsynq/S45_Configuration_import__preview__wrong_passphrase_.jpg)](images/1.1.31/dvsynq/S45_Configuration_import__preview__wrong_passphrase_.jpg)

### S46 · CLI: dvsynq config --export / --import (move to a new PC)

Checked (4): dvsynq config --export writes the same configuration; dvsynq config --import on a new PC (merge); the new PC has every session; passwords decrypted on the new PC.

[![CLI: dvsynq config --export / --import (move to a new PC)](images/1.1.31/dvsynq/S46_cli.jpg)](images/1.1.31/dvsynq/S46_cli.jpg)

### S47 · Minimal look (SuperPuTTY style): menu bar + quick connect + sessions; View -> Full toolbar

Checked (12): menu bar File / View / Tools / AI / Help shown; only the essentials: logo, menus, quick connect; hot-button toolbar hidden (View menu brings it back); File menu: New session, Import, Export, Vault, Settings; View menu: quick-access toolbar on/off, show any panel or bar; Windows-style menu bar: File Edit View Session Tools AI Window Help; ….

[![Minimal look (SuperPuTTY style): menu bar + quick connect + sessions; View -> Full toolbar](images/1.1.31/dvsynq/S47_Minimal_look__SuperPuTTY_style___menu_bar___quic.jpg)](images/1.1.31/dvsynq/S47_Minimal_look__SuperPuTTY_style___menu_bar___quic.jpg)

## Local document search

PDF, Word, Excel, PowerPoint, Markdown and logs, with citations.

12 scenarios · 46 checks · all passed

### S01 · Knowledge base panel

Checked (2): KB panel open with built-in guide indexed; upload takes multiple files of any type (PDF/Office/images/any Notepad++ text file); the server decides.

[![Knowledge base panel](images/1.1.31/rag/S01_Knowledge_base_panel.jpg)](images/1.1.31/rag/S01_Knowledge_base_panel.jpg)

### S02 · Upload real runbooks in 6 formats + a scanned PDF

Checked (8): ALPHA_k8s1_operations_runbook.pdf: indexed (6 passages), original kept; CHARLIE_GenericDB_failover_MOP.docx: indexed (1 passages), original kept; PROD_port_matrix.xlsx: indexed (1 passages), original kept; PROD_architecture_overview.pptx: indexed (2 passages), original kept; scanned_handover_notes.pdf: image-only PDF read by local OCR and indexed; delta_gr_site_notes.md: indexed (3 passages), original kept; ….

[![Upload real runbooks in 6 formats + a scanned PDF](images/1.1.31/rag/S02_Upload_real_runbooks_in_6_formats___a_scanned_PD.jpg)](images/1.1.31/rag/S02_Upload_real_runbooks_in_6_formats___a_scanned_PD.jpg)

[![Upload real runbooks in 6 formats + a scanned PDF](images/1.1.31/rag/S02a_kb_documents.jpg)](images/1.1.31/rag/S02a_kb_documents.jpg)

### S03 · Golden question set: retrieval quality (hit@1 / hit@3)

Checked (13): 'how do I recover fileserver6 crashloopbackoff on alpha' -> ALPHA_k8s1_operations_runbook.pdf (rank 0, answer text in excerpt); 'patroni genericdb failover candidate command' -> CHARLIE_GenericDB_failover_MOP.docx (rank 0, answer text in excerpt); 'which port does sec-access-mgmt keycloak admin use' -> PROD_port_matrix.xlsx (rank 0, answer text in excerpt); 'UPSTREAM FEEDER to PROD data flow file mediation ingest' -> PROD_architecture_overview.pptx (rank 1, answer text in excerpt); 'certificate expiry renew ingress tls secret' -> ALPHA_k8s1_operations_runbook.pdf (rank 0, answer text in excerpt); 'delta GR site stopped flows expected' -> delta_gr_site_notes.md (rank 0, answer text in excerpt); ….

[![Golden question set: retrieval quality (hit@1 / hit@3)](images/1.1.31/rag/S03_Golden_question_set__retrieval_quality__hit_1___.jpg)](images/1.1.31/rag/S03_Golden_question_set__retrieval_quality__hit_1___.jpg)

[![Golden question set: retrieval quality (hit@1 / hit@3)](images/1.1.31/rag/S03a_search_ALPHA_k8s1_operations_runbook.jpg)](images/1.1.31/rag/S03a_search_ALPHA_k8s1_operations_runbook.jpg)

[![Golden question set: retrieval quality (hit@1 / hit@3)](images/1.1.31/rag/S03b_search_PROD_port_matrix.jpg)](images/1.1.31/rag/S03b_search_PROD_port_matrix.jpg)

### S04 · Citations: open the document at the cited line + original file

Checked (3): citation opens the PDF text at the cited line (highlighted); page marker visible for PDF citations; 'Open original .pdf' serves the uploaded PDF unchanged.

[![Citations: open the document at the cited line + original file](images/1.1.31/rag/S04_Citations__open_the_document_at_the_cited_line__.jpg)](images/1.1.31/rag/S04_Citations__open_the_document_at_the_cited_line__.jpg)

[![Citations: open the document at the cited line + original file](images/1.1.31/rag/S04a_citation_viewer.jpg)](images/1.1.31/rag/S04a_citation_viewer.jpg)

### S05 · Live folder sync: drop, edit, delete

Checked (3): file dropped into the KB folder is searchable without restart; edited file re-indexed automatically; Delete in the UI removes it from disk and the index.

[![Live folder sync: drop, edit, delete](images/1.1.31/rag/S05_Live_folder_sync__drop__edit__delete.jpg)](images/1.1.31/rag/S05_Live_folder_sync__drop__edit__delete.jpg)

### S06 · Security: traversal, file-name sanitising, unsupported types

Checked (3): path traversal / absolute paths / cache refused (404); upload file name sanitised into the KB folder; unsupported type rejected with a clear message.

[![Security: traversal, file-name sanitising, unsupported types](images/1.1.31/rag/S06_evidence.jpg)](images/1.1.31/rag/S06_evidence.jpg)

### S07 · Agent RAG answer with citation (OpenRouter / OpenAI protocol)

Checked (4): Ask the agent: run finished; answer quotes the literal command from the DOCX MOP; answer cites the source passage [doc:line]; agent used kb_search then kb_read (line range).

[![Agent RAG answer with citation (OpenRouter / OpenAI protocol)](images/1.1.31/rag/S07_Agent_RAG_answer_with_citation__OpenRouter___Ope.jpg)](images/1.1.31/rag/S07_Agent_RAG_answer_with_citation__OpenRouter___Ope.jpg)

[![Agent RAG answer with citation (OpenRouter / OpenAI protocol)](images/1.1.31/rag/S07a_agent_rag_answer.jpg)](images/1.1.31/rag/S07a_agent_rag_answer.jpg)

### S08 · Agent RAG from the compressed PDF (Anthropic protocol)

Checked (2): Anthropic protocol run finished; answer quotes the PDF command and cites the page.

[![Agent RAG from the compressed PDF (Anthropic protocol)](images/1.1.31/rag/S08_Agent_RAG_from_the_compressed_PDF__Anthropic_pro.jpg)](images/1.1.31/rag/S08_Agent_RAG_from_the_compressed_PDF__Anthropic_pro.jpg)

### S09 · Agent RAG: question not covered by the KB

Checked (1): no matching passage -> agent says it is not in the KB (no invented runbook).

[![Agent RAG: question not covered by the KB](images/1.1.31/rag/S09_Agent_RAG__question_not_covered_by_the_KB.jpg)](images/1.1.31/rag/S09_Agent_RAG__question_not_covered_by_the_KB.jpg)

### S10 · Learned fixes join the RAG index

Checked (1): agent-learned fix is searchable and ranked first (learned boost).

[![Learned fixes join the RAG index](images/1.1.31/rag/S10_Learned_fixes_join_the_RAG_index.jpg)](images/1.1.31/rag/S10_Learned_fixes_join_the_RAG_index.jpg)

### S11 · Persistence across restart (extraction cache reused)

Checked (3): all uploaded documents still indexed after restart; restart re-index 19 ms using cached PDF/Office text; same answer after restart.

[![Persistence across restart (extraction cache reused)](images/1.1.31/rag/S11_evidence.jpg)](images/1.1.31/rag/S11_evidence.jpg)

### S12 · Scale: 300 runbooks (3.4 MB, 5589 passages)

Checked (3): full index built in 0.6 s; median search 4 ms; needle-in-haystack: 20/20 unique markers found at rank 1.

[![Scale: 300 runbooks (3.4 MB, 5589 passages)](images/1.1.31/rag/S12_evidence.jpg)](images/1.1.31/rag/S12_evidence.jpg)

## Notepad++-style tools and text from images

Files, filters, regular expressions and OCR.

13 scenarios · 75 checks · all passed

### S01 · Upload 26 Notepad++ files at once (KB panel)

Checked (3): upload picker accepts any file (hosts, *.bak, *.log.1 have no/odd extensions); all 22 Notepad++ files indexed (22/22); summary toast instead of 26 toasts.

[![Upload 26 Notepad++ files at once (KB panel)](images/1.1.31/npp_ocr/S01_Upload_26_Notepad___files_at_once__KB_panel_.jpg)](images/1.1.31/npp_ocr/S01_Upload_26_Notepad___files_at_once__KB_panel_.jpg)

[![Upload 26 Notepad++ files at once (KB panel)](images/1.1.31/npp_ocr/S01a_npp_uploaded.jpg)](images/1.1.31/npp_ocr/S01a_npp_uploaded.jpg)

### S02 · Every Notepad++ encoding: UTF-8, UTF-8-BOM, ANSI, UCS-2 LE/BE BOM, UTF-16 without BOM

Checked (7): npp_utf8.txt: found by search and decoded correctly ('€1200'); npp_utf8_bom.txt: found by search and decoded correctly ('“approval”'); npp_ansi_cp1252.txt: found by search and decoded correctly ('€1200 — owner’s “approval”'); npp_ucs2_le_bom.txt: found by search and decoded correctly ('€1200'); npp_ucs2_be_bom.txt: found by search and decoded correctly ('€1200'); npp_utf16le_nobom.txt: found by search and decoded correctly ('€1200'); ….

[![Every Notepad++ encoding: UTF-8, UTF-8-BOM, ANSI, UCS-2 LE/BE BOM, UTF-16 without BOM](images/1.1.31/npp_ocr/S02_Every_Notepad___encoding__UTF_8__UTF_8_BOM__ANSI.jpg)](images/1.1.31/npp_ocr/S02_Every_Notepad___encoding__UTF_8__UTF_8_BOM__ANSI.jpg)

[![Every Notepad++ encoding: UTF-8, UTF-8-BOM, ANSI, UCS-2 LE/BE BOM, UTF-16 without BOM](images/1.1.31/npp_ocr/S02a_ansi_viewer.jpg)](images/1.1.31/npp_ocr/S02a_ansi_viewer.jpg)

### S03 · Every EOL: Windows CR LF, Unix LF, Macintosh CR, mixed

Checked (5): eol_windows_crlf.txt: searchable, split into 4 lines; eol_unix_lf.txt: searchable, split into 4 lines; eol_old_mac_cr.txt: searchable, split into 4 lines; eol_mixed.txt: searchable, split into 4 lines; old-Mac CR-only file shows as separate numbered lines.

[![Every EOL: Windows CR LF, Unix LF, Macintosh CR, mixed](images/1.1.31/npp_ocr/S03_Every_EOL__Windows_CR_LF__Unix_LF__Macintosh_CR_.jpg)](images/1.1.31/npp_ocr/S03_Every_EOL__Windows_CR_LF__Unix_LF__Macintosh_CR_.jpg)

[![Every EOL: Windows CR LF, Unix LF, Macintosh CR, mixed](images/1.1.31/npp_ocr/S03a_cr_only_viewer.jpg)](images/1.1.31/npp_ocr/S03a_cr_only_viewer.jpg)

### S04 · Odd / no extensions: .bak .cfg .conf .log.1 .out .nfo .text .config hosts

Checked (9): sshd_config.bak: indexed and found; hosts: indexed and found; server.cfg: indexed and found; nginx.conf: indexed and found; app.log.1: indexed and found; job.out: indexed and found; ….

[![Odd / no extensions: .bak .cfg .conf .log.1 .out .nfo .text .config hosts](images/1.1.31/npp_ocr/S04_Odd___no_extensions___bak__cfg__conf__log_1__out.jpg)](images/1.1.31/npp_ocr/S04_Odd___no_extensions___bak__cfg__conf__log_1__out.jpg)

[![Odd / no extensions: .bak .cfg .conf .log.1 .out .nfo .text .config hosts](images/1.1.31/npp_ocr/S04a_hosts_no_extension.jpg)](images/1.1.31/npp_ocr/S04a_hosts_no_extension.jpg)

### S05 · Content corner cases: Hindi/emoji, tabs, 5 MB single line

Checked (3): Hindi + emoji text searchable; tab-separated file indexed; 5 MB single-line minified JSON: needle found in 4 ms, cited as line 1.

[![Content corner cases: Hindi/emoji, tabs, 5 MB single line](images/1.1.31/npp_ocr/S05_Content_corner_cases__Hindi_emoji__tabs__5_MB_si.jpg)](images/1.1.31/npp_ocr/S05_Content_corner_cases__Hindi_emoji__tabs__5_MB_si.jpg)

[![Content corner cases: Hindi/emoji, tabs, 5 MB single line](images/1.1.31/npp_ocr/S05a_minified_json.jpg)](images/1.1.31/npp_ocr/S05a_minified_json.jpg)

### S06 · Edge files: empty, whitespace, renamed binary, NUL bytes, duplicate upload

Checked (6): empty file flagged 'empty file' (not a silent 0-passage doc); whitespace-only file flagged; renamed binary (.exe as .txt) rejected, not indexed as garbage; upload API explains the rejection; log with NUL bytes indexed (NULs stripped); uploading the same file again replaces it (no duplicate).

[![Edge files: empty, whitespace, renamed binary, NUL bytes, duplicate upload](images/1.1.31/npp_ocr/S06_Edge_files__empty__whitespace__renamed_binary__N.jpg)](images/1.1.31/npp_ocr/S06_Edge_files__empty__whitespace__renamed_binary__N.jpg)

[![Edge files: empty, whitespace, renamed binary, NUL bytes, duplicate upload](images/1.1.31/npp_ocr/S06a_flagged_files.jpg)](images/1.1.31/npp_ocr/S06a_flagged_files.jpg)

### S07 · Drop a Notepad++ file (UTF-16, no extension) into the KB folder

Checked (1): UTF-16 file without extension dropped into the KB folder is picked up live.

[![Drop a Notepad++ file (UTF-16, no extension) into the KB folder](images/1.1.31/npp_ocr/S07_Drop_a_Notepad___file__UTF_16__no_extension__int.jpg)](images/1.1.31/npp_ocr/S07_Drop_a_Notepad___file__UTF_16__no_extension__int.jpg)

### S08 · Upload images and scans: PNG, JPG photo, thin-font photo, GIF, BMP, WEBP, TIFF, tiny, huge, transparent, EXIF, blank, corrupt, scanned PDF

Checked (15): 14 images / scanned docs uploaded and OCR'd in 43.4 s; terminal_screenshot.png: OCR text found by search (rank 1); whiteboard_photo.jpg: OCR text found by search (rank 1); whiteboard_thin_font.jpg: OCR text found by search (rank 1); network_diagram.gif: OCR text found by search (rank 1); legacy_capture.bmp: OCR text found by search (rank 1); ….

[![Upload images and scans: PNG, JPG photo, thin-font photo, GIF, BMP, WEBP, TIFF, tiny, huge, transparent, EXIF, blank, corrupt, scanned PDF](images/1.1.31/npp_ocr/S08_Upload_images_and_scans__PNG__JPG_photo__thin_fo.jpg)](images/1.1.31/npp_ocr/S08_Upload_images_and_scans__PNG__JPG_photo__thin_fo.jpg)

[![Upload images and scans: PNG, JPG photo, thin-font photo, GIF, BMP, WEBP, TIFF, tiny, huge, transparent, EXIF, blank, corrupt, scanned PDF](images/1.1.31/npp_ocr/S08a_images_indexed.jpg)](images/1.1.31/npp_ocr/S08a_images_indexed.jpg)

### S09 · Image search results, image viewer with OCR text, scanned PDF and TIFF pages

Checked (4): whiteboard photo found, marked OCR; viewer shows the image and its OCR text; scanned PDF (image only) OCR'd and cited with its page; multi-page TIFF: page 2 cited.

[![Image search results, image viewer with OCR text, scanned PDF and TIFF pages](images/1.1.31/npp_ocr/S09_Image_search_results__image_viewer_with_OCR_text.jpg)](images/1.1.31/npp_ocr/S09_Image_search_results__image_viewer_with_OCR_text.jpg)

[![Image search results, image viewer with OCR text, scanned PDF and TIFF pages](images/1.1.31/npp_ocr/S09a_image_search.jpg)](images/1.1.31/npp_ocr/S09a_image_search.jpg)

[![Image search results, image viewer with OCR text, scanned PDF and TIFF pages](images/1.1.31/npp_ocr/S09b_image_viewer.jpg)](images/1.1.31/npp_ocr/S09b_image_viewer.jpg)

### S10 · AI: screenshot to a text-only model (OCR), RAG answer from a whiteboard photo

Checked (2): text-only model: screenshot answered from local OCR text; agent RAG answer quotes the whiteboard photo and cites it [OCR].

[![AI: screenshot to a text-only model (OCR), RAG answer from a whiteboard photo](images/1.1.31/npp_ocr/S10_AI__screenshot_to_a_text_only_model__OCR___RAG_a.jpg)](images/1.1.31/npp_ocr/S10_AI__screenshot_to_a_text_only_model__OCR___RAG_a.jpg)

[![AI: screenshot to a text-only model (OCR), RAG answer from a whiteboard photo](images/1.1.31/npp_ocr/S10a_agent_screenshot_ocr.jpg)](images/1.1.31/npp_ocr/S10a_agent_screenshot_ocr.jpg)

[![AI: screenshot to a text-only model (OCR), RAG answer from a whiteboard photo](images/1.1.31/npp_ocr/S10b_agent_rag_from_photo.jpg)](images/1.1.31/npp_ocr/S10b_agent_rag_from_photo.jpg)

### S11 · Text workbench: open Notepad++ files (encoding + EOL detection), save as UTF-8-BOM / CRLF

Checked (14): open npp_utf8.txt: status 'UTF-8 · Unix (LF) · 4 lines'; open npp_utf8_bom.txt: status 'UTF-8-BOM · Unix (LF) · 4 lines'; open npp_ansi_cp1252.txt: status 'ANSI (Windows-1252) · Unix (LF) · 4 lines'; ANSI text decoded (€ — ’ “ ”); open npp_ucs2_le_bom.txt: status 'UTF-16 LE BOM · Unix (LF) · 4 lines'; open npp_ucs2_be_bom.txt: status 'UTF-16 BE BOM · Unix (LF) · 4 lines'; ….

[![Text workbench: open Notepad++ files (encoding + EOL detection), save as UTF-8-BOM / CRLF](images/1.1.31/npp_ocr/S11_Text_workbench__open_Notepad___files__encoding__.jpg)](images/1.1.31/npp_ocr/S11_Text_workbench__open_Notepad___files__encoding__.jpg)

[![Text workbench: open Notepad++ files (encoding + EOL detection), save as UTF-8-BOM / CRLF](images/1.1.31/npp_ocr/S11a_workbench_ansi.jpg)](images/1.1.31/npp_ocr/S11a_workbench_ansi.jpg)

[![Text workbench: open Notepad++ files (encoding + EOL detection), save as UTF-8-BOM / CRLF](images/1.1.31/npp_ocr/S11b_workbench_save.jpg)](images/1.1.31/npp_ocr/S11b_workbench_save.jpg)

### S12 · MOP .txt export opens cleanly in Notepad++ (UTF-8-BOM, CR LF)

Checked (4): MOP .txt starts with UTF-8 BOM (Notepad++ shows UTF-8-BOM); MOP .txt uses Windows CR LF only; typographic dash/quotes folded to ASCII (copy-paste safe into a shell), command literal; same bytes from the MOP generator.

[![MOP .txt export opens cleanly in Notepad++ (UTF-8-BOM, CR LF)](images/1.1.31/npp_ocr/S12_MOP__txt_export_opens_cleanly_in_Notepad____UTF_.jpg)](images/1.1.31/npp_ocr/S12_MOP__txt_export_opens_cleanly_in_Notepad____UTF_.jpg)

[![MOP .txt export opens cleanly in Notepad++ (UTF-8-BOM, CR LF)](images/1.1.31/npp_ocr/S12a_mop_dialog.jpg)](images/1.1.31/npp_ocr/S12a_mop_dialog.jpg)

[![MOP .txt export opens cleanly in Notepad++ (UTF-8-BOM, CR LF)](images/1.1.31/npp_ocr/S12b_mop_documents.jpg)](images/1.1.31/npp_ocr/S12b_mop_documents.jpg)

### S13 · Restart: OCR results cached (no re-OCR), everything still searchable

Checked (2): re-index after restart 0.43 s (13 images would take ~15 s to OCR again); image + Notepad++ needles still found.

[![Restart: OCR results cached (no re-OCR), everything still searchable](images/1.1.31/npp_ocr/S13_evidence.jpg)](images/1.1.31/npp_ocr/S13_evidence.jpg)
