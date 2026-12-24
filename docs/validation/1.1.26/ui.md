[DVSynq AI](../../../README.md) / [Validation](README.md) / Terminal and workspace

# Terminal and workspace

**68 scenarios passed · 199 checks passed · v1.1.26**

Three SSH tabs were open. A broadcast reached both selected tabs and left the third untouched. Find selected terminal text, Replace All changed a copy, and Undo restored that copy.

Compare tabs · [Text workbench](ui/S47a.png)

Linked scenarios include the original capture. Other rows retain the recorded checks. Each row lists what the test verified. Some captures show the final workspace after a dialog closed. For console and background checks the suite also uses rendered result sheets.

| Run | Scenario and image | Verified output |
|:---|:---|:---|
| S01 | [Start DVSynq (empty workspace)](ui/S01.png) | ✓ app loaded with token auth<br>✓ status bar shows version |
| S02 | [Theme menu: Windows light (white background, system colours)](ui/S02.png) | ✓ Windows light theme applied (white, system colours)<br>✓ panels are white (Canvas system colour) |
| S03 | [Import SuperPuTTY Sessions.XML](ui/S03.png) | ✓ 2 sessions imported from SuperPuTTY XML<br>✓ folders preserved (E2E/ALPHA, E2E/CHARLIE) |
| S04 | [Import OpenSSH config (with LocalForward)](ui/S04.png) | ✓ ssh_config host imported with its LocalForward |
| S05 | [New session editor (password, logon action, startup command, logging)](ui/S05.png) | ✓ session saved in E2E/UI<br>✓ password stored encrypted (not in sessions.json) |
| S06 | [Credential vault identity (shared by sessions)](ui/S06.png) | ✓ identity saved in vault |
| S07 | [Connect (double-click) + logon actions + startup commands](ui/S07.png) | ✓ connected to real OpenSSH<br>✓ logon action (expect/send) ran<br>✓ startup command ran<br>✓ remote shell works (whoami = opsuser) |
| S08 | [Keyword highlighting on a real log](ui/S08.png) | ✓ ERROR highlighted red (SecureCRT keyword rules)<br>✓ WARN highlighted yellow |
| S09 | [Connect using the vault identity](ui/S09.png) | ✓ connected with vault identity (no password prompt) |
| S10 | [Terminal fits above the command bar (no hidden last line)](ui/S10.png) | ✓ 1600x940: last terminal row is above the command bar and the view is on the newest line<br>✓ 1366x768: last terminal row is above the command bar and the view is on the newest line<br>✓ 1920x1050: last terminal row is above the command bar and the view is on the newest line<br>✓ scrollback defaults to 100,000 lines |
| S11 | [Active tab stands out; background output is flagged](ui/S11.png) | ✓ active tab is bold and fully opaque, other tabs dimmed<br>✓ window title names the session you are in<br>✓ background tab with new output gets the activity marker<br>✓ the marker clears when you switch to it |
| S12 | [Quick connect user@host:port with password prompt](ui/S12.png) | ✓ password asked in the terminal (opsuser@127.0.0.1's password:)<br>✓ quick connect + password typed in the terminal -&gt; connected<br>✓ the password is never shown |
| S13 | [Views: grid, split vertical, split horizontal](ui/S13.png) | ✓ grid view<br>✓ split-v view<br>✓ split-h view |
| S14 | [Command bar broadcast to selected tabs](ui/S14.png) | ✓ tab 1 received<br>✓ tab 2 received<br>✓ tab 3 (not selected) untouched |
| S15 | [MultiExec (MobaXterm-style mirrored typing)](ui/S15.png) | ✓ typed once, ran in tab 1<br>✓ mirrored to tab 2 |
| S16 | [Button bar snippet](ui/S16.png) | ✓ button-bar snippet ran df -h |
| S17 | [Command builder snippet with {{placeholder}} choices](ui/S17.png) | ✓ builder filled placeholder and ran it (real svc-b.log) |
| S18 | [Windows search shortcuts in a terminal and scratch copy](ui/S18.png) | ✓ Find all reveals a hidden toolbar<br>✓ F3 selects text in the terminal<br>✓ Replace all edits only the copy<br>✓ Undo restores the copy |
| S19 | [Find in scrollback (Ctrl+Shift+F)](ui/S19.png) | ✓ find box opened |
| S20 | [Macro record + replay](ui/S20.png) | ✓ macro recorded<br>✓ macro replayed |
| S21 | [Session logging + log viewer](ui/S21.png) | ✓ session log file is being written<br>✓ log has timestamped lines with real output<br>✓ log viewer lists it |
| S22 | [SFTP browser: list, upload, download](ui/S22.png) | ✓ SFTP lists /home/opsuser/logs<br>✓ upload landed on host byte-identical<br>✓ download returns the remote file |
| S23 | [SFTP remote editor, rename, delete](ui/S23.png) | ✓ remote file saved via SFTP editor<br>✓ rename on host (content moved)<br>✓ no error toasts<br>✓ delete on host |
| S24 | [Create -L tunnel in the UI (Find free port)](ui/S24.png) | ✓ -L tunnel running; real sshd banner through it |
| S25 | [Create SOCKS5 (-D) tunnel](ui/S25.png) | ✓ SOCKS5 CONNECT through -D reaches real sshd |
| S26 | [Tunnel Doctor on real hardened sshd (AllowTcpForwarding no)](ui/S26.png) | ✓ start refused by live probe -&gt; Tunnel Doctor opened automatically<br>✓ root cause: AllowTcpForwarding (live probe on real sshd)<br>✓ fix offered with impact warning |
| S27 | [Tunnel Doctor: port in use -&gt; Apply fix](ui/S27.png) | ✓ port conflict diagnosed + fix applied after confirm<br>✓ tunnel restarted on the free port and works |
| S28 | [Tunnel manager overview](ui/S28.png) | ✓ tunnel list shows running + failed tunnels |
| S29 | [Network tools: port scan with banners](ui/S29.png) | ✓ port scan finds real sshd on 2222 and 2223<br>✓ service banner captured |
| S30 | [JWT decoder](ui/S30.png) | ✓ subject, roles and validity decoded offline |
| S31 | [SecureCRT-style Python script (dt API)](ui/S31.png) | ✓ Python script opened a session and ran a real command |
| S32 | [Layouts: save, close all, restore](ui/S32.png) | ✓ layout saved<br>✓ layout restored 4 tabs |
| S33 | [Knowledge base search + article](ui/S33.png) | ✓ offline knowledge base finds the tunnel guide |
| S34 | [MOP generator (txt / pdf / html / md) + Documents panel](ui/S34.png) | ✓ Notepad++ txt (CRLF) with literal commands<br>✓ native PDF valid<br>✓ html + md also written |
| S35 | AI chat attachments: image, log, PDF, XLSX, ZIP, terminal capture | ✓ 6 attachments pending (5 files + terminal capture)<br>✓ uploaded + classified<br>✓ XLSX text extracted locally<br>✓ PDF text extracted locally |
| S36 | Command palette (Ctrl+Shift+P) | ✓ typed text went to the palette, not the shell<br>✓ palette switched the theme |
| S37 | [Settings: theme swatches (app + terminal colours)](ui/S37.png) | ✓ theme swatch applies live<br>✓ terminal follows with white scheme |
| S38 | Settings: AI providers + OpenRouter sign-in | ✓ Provider list checked for that release<br>✓ Sign in with OpenRouter button present |
| S39 | Duplicate tab + reconnect | ✓ duplicate tab opened + connected<br>✓ reconnect works |
| S40 | [Export sessions as OpenSSH config](ui/S40.png) | ✓ ssh_config export |
| S41 | Session context menu: delete | ✓ session deleted via context menu |
| S42 | Hot-button toolbar above the terminals | ✓ hot-button toolbar above the terminals (&gt;= 25 buttons)<br>✓ toolbar sits directly above the terminal area<br>✓ every hot button has a tooltip |
| S43 | Find in all tabs -&gt; Search results panel (Notepad++ style) | ✓ Ctrl+Shift+H focuses Find in all tabs<br>✓ Find all searches every tab (results grouped by tab)<br>✓ Search results panel opens docked at the bottom<br>✓ clicking a result jumps to the tab and selects the match<br>✓ F4 moves to the next result<br>✓ previous searches kept (collapsible history) |
| S44 | Mark all + bookmarks (Ctrl+F2 / F2) | ✓ Mark all highlights matches<br>✓ bookmark added on a line<br>✓ next-bookmark scrolls to it<br>✓ bookmarks listed in the results panel<br>✓ Clear marks |
| S45 | Filter lines (grep the output, invert, context) | ✓ Filter lines keeps only matching lines<br>✓ invert (grep -v) works<br>✓ context lines (±N) |
| S46 | Compare two tabs side by side | ✓ compare two tabs shows added/removed lines<br>✓ side-by-side diff rows coloured<br>✓ unified diff available |
| S47 | Text workbench (Notepad++ TextFX-style tools) | ✓ extract pod names<br>✓ extract IPs<br>✓ epoch -&gt; date<br>✓ error/warning lines<br>✓ JSON pretty<br>✓ JSON -&gt; YAML<br>✓ Base64 round-trip (chained)<br>✓ regex replace with groups<br>✓ SHA-256 |
| S48 | Regex tester + save / copy output | ✓ regex tester highlights matches + groups<br>✓ grep command generated<br>✓ Save output downloads the tab text<br>✓ Copy output to clipboard<br>✓ ⋯ menu lists more tools |
| S49 | [Workspace: resize docks with splitters](ui/S49.png) | ✓ left dock resized by dragging the splitter<br>✓ dock width applied on screen<br>✓ double-click splitter restores default size<br>✓ terminal re-fitted after resize |
| S50 | [Workspace: drag panels to dock bottom / onto another group](ui/S50.png) | ✓ drop-zone overlay shows 'Dock bottom'<br>✓ Snippets dragged into the bottom dock<br>✓ bottom dock visible with Snippets tree<br>✓ Tools dropped onto right group as a tab |
| S51 | [Workspace: split a dock into resizable panes](ui/S51.png) | ✓ left dock split into 2 panes<br>✓ pane splitter resizes the stacked panes<br>✓ panel ⋮ menu offers dock/float/split/close/reset |
| S52 | [Workspace: float a panel as a movable, resizable window](ui/S52.png) | ✓ SFTP floats as its own window<br>✓ window moved by dragging its title bar<br>✓ window resized from its corner<br>✓ floating SFTP still lists remote files |
| S53 | [Workspace: layout persists across restart + View menu](ui/S53.png) | ✓ layout saved to ui_layout.json<br>✓ custom layout restored after restart<br>✓ floating window restored<br>✓ View menu lists panels, docks, focus and Reset view |
| S54 | Workspace: focus mode + Reset view (Ctrl+Shift+0) | ✓ focus mode hides all docks<br>✓ Ctrl+Shift+0 resets to the default layout<br>✓ saved layout file removed<br>✓ default panels usable again |
| S55 | [Theme gallery: dvsynq](ui/S55.png) | ✓ dvsynq applied<br>✓ terminal (CLI) really renders the scheme background #07090D<br>✓ distinct look (toolbar colour + accent differ from every other theme)<br>✓ coloured CLI output visible in the terminal |
| S56 | [Theme gallery: windows-light](ui/S56.png) | ✓ windows-light applied<br>✓ terminal (CLI) really renders the scheme background #ffffff<br>✓ white/light CLI background (#ffffff)<br>✓ distinct look (toolbar colour + accent differ from every other theme)<br>✓ uses Windows system colours (Canvas, Highlight, CanvasText)<br>✓ coloured CLI output visible in the terminal |
| S57 | [Theme gallery: system](ui/S57.png) | ✓ system applied<br>✓ terminal (CLI) really renders the scheme background #ffffff<br>✓ coloured CLI output visible in the terminal |
| S58 | [Theme gallery: windows-dark](ui/S58.png) | ✓ windows-dark applied<br>✓ terminal (CLI) really renders the scheme background #0c0c0c<br>✓ distinct look (toolbar colour + accent differ from every other theme)<br>✓ coloured CLI output visible in the terminal |
| S59 | [Theme gallery: light](ui/S59.png) | ✓ light applied<br>✓ terminal (CLI) really renders the scheme background #fafafa<br>✓ white/light CLI background (#fafafa)<br>✓ distinct look (toolbar colour + accent differ from every other theme)<br>✓ coloured CLI output visible in the terminal |
| S60 | [Theme gallery: midnight](ui/S60.png) | ✓ midnight applied<br>✓ terminal (CLI) really renders the scheme background #0b0e14<br>✓ distinct look (toolbar colour + accent differ from every other theme)<br>✓ coloured CLI output visible in the terminal |
| S61 | [Theme gallery: solarized-light](ui/S61.png) | ✓ solarized-light applied<br>✓ terminal (CLI) really renders the scheme background #fdf6e3<br>✓ white/light CLI background (#fdf6e3)<br>✓ distinct look (toolbar colour + accent differ from every other theme)<br>✓ coloured CLI output visible in the terminal |
| S62 | [Theme gallery: solarized-dark](ui/S62.png) | ✓ solarized-dark applied<br>✓ terminal (CLI) really renders the scheme background #002b36<br>✓ distinct look (toolbar colour + accent differ from every other theme)<br>✓ coloured CLI output visible in the terminal |
| S63 | [Theme gallery: dracula](ui/S63.png) | ✓ dracula applied<br>✓ terminal (CLI) really renders the scheme background #282a36<br>✓ distinct look (toolbar colour + accent differ from every other theme)<br>✓ coloured CLI output visible in the terminal |
| S64 | [Theme gallery: nord](ui/S64.png) | ✓ nord applied<br>✓ terminal (CLI) really renders the scheme background #2e3440<br>✓ distinct look (toolbar colour + accent differ from every other theme)<br>✓ coloured CLI output visible in the terminal |
| S65 | [Theme gallery: high-contrast](ui/S65.png) | ✓ high-contrast applied<br>✓ terminal (CLI) really renders the scheme background #000000<br>✓ distinct look (toolbar colour + accent differ from every other theme)<br>✓ coloured CLI output visible in the terminal |
| S66 | [Theme gallery: matrix](ui/S66.png) | ✓ matrix applied<br>✓ terminal (CLI) really renders the scheme background #000800<br>✓ distinct look (toolbar colour + accent differ from every other theme)<br>✓ coloured CLI output visible in the terminal |
| S67 | [System theme follows Windows light/dark mode live (white CLI in light mode)](ui/S67.png) | ✓ System theme + Windows dark mode -&gt; Windows dark (dark CLI)<br>✓ System theme + Windows light mode -&gt; Windows light (white CLI) |
| S68 | [Windows High Contrast mode: app follows the system colours](ui/S68.png) | ✓ Windows High Contrast (forced colours) overrides the app theme with system colours<br>✓ the CLI switches to a high-contrast scheme too |

[All suites](README.md) · [Current releases](https://github.com/dheer629/DSyncGPT/releases)
