# Sessions and settings

[Test report](README.md) · 30 test cases

## TC-081 Sessions: sessions by folder, open LONDON over SSH

**✅ Passed** · 1.0 s

**Steps**

1. Expand a folder
2. Double-click a session

**Checked results**

- ✅ Connect panel lists the PROD sessions by folder
- ✅ LONDON connected to the real SSH host

![TC-081: Sessions: sessions by folder, open LONDON over SSH](images/tc-081.webp)

## TC-082 New session editor (password, logon action, startup command, logging)

**✅ Passed** · 1.1 s

**Steps**

1. Press Ctrl+N
2. Fill in host, user, password, logon action, startup command, logging
3. Save

**Checked results**

- ✅ session saved in E2E/UI
- ✅ password stored encrypted (not in sessions.json)

![TC-082: New session editor (password, logon action, startup command, logging)](images/tc-082.webp)

## TC-083 Session settings: all 25 pages, every field saved and restored

**✅ Passed** · 7.4 s

**Steps**

1. Press Ctrl+N
2. Open each of the 25 pages and fill in every field
3. Save
4. Open the session again and compare
5. Save again without typing the passwords

**Checked results**

- ✅ the test knows every field of the window
- ✅ tunnel list: add local, remote and dynamic, move up
- ✅ tunnel list: remove
- ✅ all 25 pages open
- ✅ the algorithm lists are filled from the SSH library
- ✅ saved passwords are not sent back to the window, only 'saved'
- ✅ all 73 fields are the same after saving and opening again
- ✅ both forwards are saved
- ✅ no password is stored in readable form
- ✅ saving again without typing them keeps both
- ✅ the stored-session list can be filtered

![TC-083: appearance](images/tc-083-appearance.webp)

![TC-083: auth](images/tc-083-auth.webp)

![TC-083: automation](images/tc-083-automation.webp)

![TC-083: behaviour](images/tc-083-behaviour.webp)

![TC-083: bell](images/tc-083-bell.webp)

![TC-083: colours](images/tc-083-colours.webp)

![TC-083: connection](images/tc-083-connection.webp)

![TC-083: data](images/tc-083-data.webp)

![TC-083: features](images/tc-083-features.webp)

![TC-083: hostkeys](images/tc-083-hostkeys.webp)

![TC-083: kex](images/tc-083-kex.webp)

![TC-083: keyboard](images/tc-083-keyboard.webp)

![TC-083: localsh](images/tc-083-localsh.webp)

![TC-083: logging](images/tc-083-logging.webp)

![TC-083: proxy](images/tc-083-proxy.webp)

![TC-083: selection](images/tc-083-selection.webp)

![TC-083: serial](images/tc-083-serial.webp)

![TC-083: session](images/tc-083-session.webp)

![TC-083: ssh](images/tc-083-ssh.webp)

![TC-083: telnet](images/tc-083-telnet.webp)

![TC-083: terminal](images/tc-083-terminal.webp)

![TC-083: translation](images/tc-083-translation.webp)

![TC-083: tunnels](images/tc-083-tunnels.webp)

![TC-083: window](images/tc-083-window.webp)

![TC-083: x11](images/tc-083-x11.webp)

## TC-084 Session options work on a live server (size, environment, compression, keys, look, log)

**✅ Passed** · 2.3 s

**Steps**

1. Create a session with fixed size, compression, terminal type, environment variables, Control-H, own font, colours and log
2. Connect
3. Ask the server for each value

**Checked results**

- ✅ window title is used for the tab
- ✅ command after login ran
- ✅ fixed size 33 rows x 101 columns reaches the server
- ✅ environment variables reach the server
- ✅ terminal type
- ✅ compression is active
- ✅ Backspace sends Control-H
- ✅ font size, cursor, colours and scrollback of this session only
- ✅ session log is written

![TC-084: Session options work on a live server (size, environment, compression, keys, look, log)](images/tc-084.webp)

## TC-085 Character set, server title, line ends, plain paste

**✅ Passed** · 2.3 s

**Steps**

1. Use ISO-8859-1
2. Print and type accented letters
3. Let the server set the title
4. Test line ends and paste

**Checked results**

- ✅ ISO-8859-1 text is shown correctly
- ✅ the server may set the tab title when allowed
- ✅ typed letters are sent in the chosen character set
- ✅ implicit CR in every LF: 'two' starts in the first column
- ✅ bracketed paste switched off: only the text is sent

![TC-085: Character set, server title, line ends, plain paste](images/tc-085.webp)

## TC-086 Close on exit and warn before closing

**✅ Passed** · 6.5 s

**Steps**

1. Set each "Close window on exit" choice
2. Type exit 0 and exit 1
3. Close a tab with the warning switched on

**Checked results**

- ✅ 'Warn before closing' asks
- ✅ close on exit 'Always': the tab closes also after an error
- ✅ 'Never': the tab stays with its text
- ✅ 'Only on clean exit': stays after an error
- ✅ 'Only on clean exit': closes after a normal exit

![TC-086: Close on exit and warn before closing](images/tc-086.webp)

## TC-087 Credential vault identity (shared by sessions)

**✅ Passed** · 0.5 s

**Steps**

1. Create an identity
2. Use it in two sessions

**Checked results**

- ✅ identity saved in vault

![TC-087: Credential vault identity (shared by sessions)](images/tc-087.webp)

## TC-088 Connect using the vault identity

**✅ Passed** · 0.6 s

**Steps**

1. Open a session that uses the identity

**Checked results**

- ✅ connected with vault identity (no password prompt)

![TC-088: Connect using the vault identity](images/tc-088.webp)

## TC-089 Credential vault: add, use, delete

**✅ Passed** · 1.0 s

**Steps**

1. Choose File > Credential vault
2. Add an identity
3. Sign in with it
4. Delete it

**Checked results**

- ✅ identity saved, password not shown
- ✅ a session signs in with it
- ✅ identity deleted

![TC-089: Credential vault: add, use, delete](images/tc-089.webp)

## TC-090 Vault and Brain

**✅ Passed** · 0.5 s

**Steps**

1. Open the vault and the Brain panel
2. Look at the names and icons

**Checked results**

- ✅ Vault opens from the Tools panel
- ✅ Brain says that every command needs approval
- ✅ the approval selector has a name
- ✅ the instructions of Brain name every panel

![TC-090: Vault and Brain](images/tc-090.webp)

## TC-091 Folder menu: new, rename, connect all, delete with or without sessions

**✅ Passed** · 5.1 s

**Steps**

1. Right-click a folder
2. Use New subfolder, New session here, Rename, Connect all, Connect all in grid, Delete with and without sessions

**Checked results**

- ✅ New subfolder
- ✅ New session here: the folder is filled in
- ✅ Rename moves sessions and subfolders
- ✅ Connect all in grid opens both in a grid
- ✅ Connect all
- ✅ Delete folder keeps its session
- ✅ Delete folder and sessions asks, then deletes both

![TC-091: Folder menu: new, rename, connect all, delete with or without sessions](images/tc-091.webp)

## TC-092 Session menu, hover card, drag to a folder, filter

**✅ Passed** · 25.7 s

**Steps**

1. Right-click a session
2. Use every entry
3. Point at a session
4. Drag it to another folder
5. Type in the filter

**Checked results**

- ✅ Connect ×N opens three tabs
- ✅ Tunnels… opens that page
- ✅ Duplicate makes a copy with a new identity
- ✅ the copy connects (it asks for its password once)
- ✅ Move to folder
- ✅ Copy as ssh command
- ✅ pointing at a session shows its card
- ✅ drag a session into another folder
- ✅ Ask AI about this host starts a chat with its name
- ✅ the filter narrows the tree
- ✅ all folders collapsed

![TC-092: Session menu, hover card, drag to a folder, filter](images/tc-092.webp)

## TC-093 Session context menu: delete

**✅ Passed** · 0.9 s

**Steps**

1. Right-click a session
2. Choose Delete
3. Confirm

**Checked results**

- ✅ session deleted via context menu

![TC-093: Session context menu: delete](images/tc-093.webp)

## TC-094 Import SuperPuTTY Sessions.XML

**✅ Passed** · 0.5 s

**Steps**

1. Choose File > Import
2. Select Sessions.XML

**Checked results**

- ✅ 2 sessions imported from SuperPuTTY XML
- ✅ folders preserved (E2E/ALPHA, E2E/CHARLIE)

![TC-094: Import SuperPuTTY Sessions.XML](images/tc-094.webp)

## TC-095 Import OpenSSH config (with LocalForward)

**✅ Passed** · 0.1 s

**Steps**

1. Choose File > Import
2. Select an OpenSSH config with LocalForward

**Checked results**

- ✅ ssh_config host imported with its LocalForward

![TC-095: Import OpenSSH config (with LocalForward)](images/tc-095.webp)

## TC-096 Import from MobaXterm, SecureCRT and OpenSSH

**✅ Passed** · 0.3 s

**Steps**

1. Choose File > Import
2. Select a MobaXterm, a SecureCRT and an OpenSSH file together

**Checked results**

- ✅ MobaXterm session
- ✅ SecureCRT session (hexadecimal port)
- ✅ OpenSSH config with a jump host

![TC-096: Import from MobaXterm, SecureCRT and OpenSSH](images/tc-096.webp)

## TC-097 Import SuperPuTTY Sessions.XML + PuTTY .reg together (Tools -> Import)

**✅ Passed** · 1.8 s

**Steps**

1. Choose File > Import
2. Select Sessions.XML and a PuTTY .reg file together

**Checked results**

- ✅ Sessions.XML imported (3 SuperPuTTY sessions)
- ✅ putty_sessions.reg (UTF-16 reg export) imported, Default Settings skipped
- ✅ SuperPuTTY session linked to its PuTTY session (file order XML -> REG)
- ✅ serial session shown as COM3 @ 9600
- ✅ results table lists every session with its tunnels

![TC-097: Import SuperPuTTY Sessions.XML + PuTTY .reg together (Tools -> Import)](images/tc-097.webp)

## TC-098 Imported fields mapped correctly (folders, ports, forwards, keepalive, proxy, serial)

**✅ Passed** · 0.4 s

**Steps**

1. Compare each imported session with its source: folder, port, forwards, keepalive, proxy, serial line

**Checked results**

- ✅ PuTTY: name URL-decoded, user@host split, port, folder
- ✅ PuTTY PortForwardings -> L, D (4D), R tunnels
- ✅ PuTTY keepalive (PingIntervalSecs) and terminal type
- ✅ PuTTY SSH proxy (ProxyMethod 6) -> DVSynq jump host
- ✅ PuTTY serial session
- ✅ SuperPuTTY folder tree kept (PROD/ALPHA)
- ✅ SuperPuTTY PuttySession inherits the PuTTY tunnels + keepalive
- ✅ SuperPuTTY ExtraArgs -L / -D / -R / -A parsed
- ✅ SuperPuTTY telnet session
- ✅ session tree starts with every folder collapsed
- ✅ session tree shows PROD/ALPHA\|BRAVO\|DELTA and PuTTY folders

![TC-098: Imported fields mapped correctly (folders, ports, forwards, keepalive, proxy, serial)](images/tc-098.webp)

## TC-099 Session editor shows the imported tunnels

**✅ Passed** · 0.2 s

**Steps**

1. Open an imported session
2. Open the Tunnels page

**Checked results**

- ✅ PuTTY-style Tunnels page lists the inherited forwards
- ✅ settings window has the PuTTY categories

![TC-099: Session editor shows the imported tunnels](images/tc-099.webp)

## TC-100 Export sessions as OpenSSH config

**✅ Passed** · 0.0 s

**Steps**

1. Export the sessions as an OpenSSH config
2. Let ssh -G read it

**Checked results**

- ✅ ssh_config export

![TC-100: Export sessions as OpenSSH config](images/tc-100.webp)

## TC-101 Export to OpenSSH config and re-import (round trip)

**✅ Passed** · 0.0 s

**Steps**

1. Export
2. Import the file in an empty DVSynq
3. Compare

**Checked results**

- ✅ OpenSSH export contains LocalForward / DynamicForward / RemoteForward
- ✅ re-import of exported config keeps the 3 forwards

![TC-101: Export to OpenSSH config and re-import (round trip)](images/tc-101.webp)

## TC-102 Configuration export: everything to one file, passwords encrypted with a passphrase

**✅ Passed** · 0.6 s

**Steps**

1. Press Ctrl+Shift+X
2. Type a passphrase
3. Export everything

**Checked results**

- ✅ one file saved to Downloads (native window safe - no browser download needed)
- ✅ all sessions, folders, settings, snippets and layouts are in it
- ✅ passwords and the API key are encrypted, never in plain text
- ✅ dialog shows what was exported

![TC-102: Configuration export: everything to one file, passwords encrypted with a passphrase](images/tc-102.webp)

## TC-103 Configuration import: preview, wrong passphrase refused, merge restores sessions + passwords + settings, backup first

**✅ Passed** · 0.9 s

**Steps**

1. Open the export on an empty installation
2. Try a wrong passphrase
3. Import with the right one

**Checked results**

- ✅ OSLO deleted and theme changed (to be restored)
- ✅ a wrong passphrase is refused and nothing is imported
- ✅ merge restored OSLO with its saved password
- ✅ existing sessions updated, not duplicated
- ✅ settings restored (theme back from dracula)
- ✅ the configuration before the import was backed up
- ✅ Connect panel shows the restored session at once

![TC-103: Configuration import: preview, wrong passphrase refused, merge restores sessions + passwords + settings, backup first](images/tc-103.webp)

## TC-104 CLI: dvsynq config --export / --import (move to a new PC)

**✅ Passed** · 0.5 s

**Steps**

1. Export on one PC with the console
2. Import on another

**Checked results**

- ✅ dvsynq config --export writes the same configuration
- ✅ dvsynq config --import on a new PC (merge)
- ✅ the new PC has every session
- ✅ passwords decrypted on the new PC

![TC-104: CLI: dvsynq config --export / --import (move to a new PC)](images/tc-104.webp)

## TC-105 Layouts: save, close all, restore

**✅ Passed** · 6.8 s

**Steps**

1. Open tabs
2. Save a layout
3. Close all
4. Load it

**Checked results**

- ✅ layout saved
- ✅ layout restored 5 tabs

![TC-105: Layouts: save, close all, restore](images/tc-105.webp)

## TC-106 Layouts: save, load, delete

**✅ Passed** · 2.4 s

**Steps**

1. Save a grid with two tabs
2. Close them
3. Load the layout
4. Delete it

**Checked results**

- ✅ layout saved
- ✅ layout loaded: both tabs and the grid are back
- ✅ layout deleted

![TC-106: Layouts: save, load, delete](images/tc-106.webp)

## TC-107 Restart: the last workspace can be restored

**✅ Passed** · 1.4 s

**Steps**

1. Open a tab
2. Restart DVSynq
3. Choose Restore last workspace
4. Keep both windows open

**Checked results**

- ✅ after a restart 'Restore last workspace' opens the tabs again
- ✅ sessions, settings and snippets are still there
- ✅ two DVSynq windows in one browser do not lock each other out

![TC-107: Restart: the last workspace can be restored](images/tc-107.webp)

## TC-108 Settings: all four pages, every setting saved, reloaded and used

**✅ Passed** · 4.1 s

**Steps**

1. Open Settings
2. Change every setting on the four pages
3. Save
4. Open again and compare
5. Print text for the new highlight rule

**Checked results**

- ✅ the test knows every setting
- ✅ highlight rules: add one, remove one
- ✅ the AI switch works at once, off and on
- ✅ 46 settings are the same after saving and opening again
- ✅ they are in the file on disk
- ✅ the new highlight rule colours the terminal (magenta)
- ✅ font size is used at once
- ✅ your own dangerous and safe patterns change the colour everywhere

![TC-108: ai](images/tc-108-ai.webp)

![TC-108: g](images/tc-108-g.webp)

![TC-108: h](images/tc-108-h.webp)

![TC-108: t](images/tc-108-t.webp)

## TC-109 Settings that act on connecting: SFTP, logging, latency, confirm, default user

**✅ Passed** · 23.3 s

**Steps**

1. Switch on SFTP on connect, log all sessions, confirm, latency and a default user, one by one
2. Connect

**Checked results**

- ✅ 'Open SFTP panel when an SSH session connects'
- ✅ 'Log all sessions' with a time on each line
- ✅ 'Confirm before closing connected tabs'
- ✅ 'Show live latency on tabs'
- ✅ 'Default username' is used when none is typed
- ✅ a tab closed while it connects is gone for good

![TC-109: Settings that act on connecting: SFTP, logging, latency, confirm, default user](images/tc-109.webp)

## TC-110 Session window: saved list, connection type, forwards list, proxy test

**✅ Passed** · 3.2 s

**Steps**

1. Open the session window
2. Search, load, save and delete in the saved list
3. Change the connection type
4. Add, move, edit forwards
5. Test a proxy that works and one that does not

**Checked results**

- ✅ the saved-session list can be searched
- ✅ Load opens the other session
- ✅ Save keeps the window open and saves
- ✅ another connection type sets its port
- ✅ back to SSH: port 22
- ✅ three forwards added
- ✅ Down moves a forward
- ✅ Up moves it back
- ✅ a double-click puts a forward back in the fields
- ✅ a wrong port is explained
- ✅ Test proxy reaches the proxy
- ✅ ... and says when there is none
- ✅ Delete removes the chosen session

![TC-110: Session window: saved list, connection type, forwards list, proxy test](images/tc-110.webp)
