# AI assistant: every tool

[Test report](README.md) · 19 test cases

## TC-349 Tools: sessions, folders, vault list, import

**✅ Passed** · 2.1 s

**Steps**

1. Let Brain save, read, list, import and delete sessions
2. Reject one deletion

**Checked results**

- ✅ save_session creates it after approval
- ✅ get_session returns the settings
- ✅ … without the proxy password
- ✅ list_sessions finds it
- ✅ create_folder
- ✅ list_identities: names, no secrets
- ✅ import_sessions
- ✅ delete_session rejected: nothing is deleted
- ✅ delete_session after approval, on a red card

![TC-349: Tools: sessions, folders, vault list, import](images/tc-349.webp)

## TC-350 Tools: open, connect, duplicate, reconnect, close tabs

**✅ Passed** · 4.2 s

**Steps**

1. Let Brain open one, several, a new host, a duplicate
2. Reconnect
3. Close

**Checked results**

- ✅ list_tabs
- ✅ open_session asks and opens
- ✅ open_sessions asks once and opens two
- ✅ quick_connect; the password is not on the card
- ✅ duplicate_tab
- ✅ reconnect_tab
- ✅ close_tab

![TC-350: Tools: open, connect, duplicate, reconnect, close tabs](images/tc-350.webp)

## TC-351 Tools: drive the window (views, panels, tabs, notification)

**✅ Passed** · 2.1 s

**Steps**

1. Let Brain rename and colour a tab, change views, show, float and hide panels

**Checked results**

- ✅ rename_tab
- ✅ color_tab
- ✅ set_view grid
- ✅ set_view split-v
- ✅ set_view split-h
- ✅ set_view tabs
- ✅ show_panel
- ✅ dock_panel float
- ✅ hide_panel
- ✅ focus_mode
- ✅ open_sftp
- ✅ find_all opens the result list
- ✅ focus_tab
- ✅ reset_layout
- ✅ notify shows a message

![TC-351: Tools: drive the window (views, panels, tabs, notification)](images/tc-351.webp)

## TC-352 Tools: commands, keys, reading, waiting, comparing

**✅ Passed** · 5.9 s

**Steps**

1. Let Brain run a command here, on two tabs and on this PC
2. Type keys
3. Wait for output
4. Compare tabs

**Checked results**

- ✅ run_command: approved, visible in the terminal, output returned
- ✅ rejected command does not run
- ✅ run_on_many: both tabs on the card, both results
- ✅ select_tabs switches multi-tab mode on
- ✅ send_keys types into the terminal
- ✅ send_keys without Enter only types
- ✅ read_terminal with a filter
- ✅ wait_for_output
- ✅ search_tabs
- ✅ compare_tabs shows the difference
- ✅ run_local_command opens a visible local terminal

![TC-352: Tools: commands, keys, reading, waiting, comparing](images/tc-352.webp)

## TC-353 Tools: text operations and token decoder

**✅ Passed** · 2.9 s

**Steps**

1. Use all 30 text operations with known inputs
2. Decode a token

**Checked results**

- ✅ text_transform: 30 operations with known results
- ✅ jwt_decode

![TC-353: Tools: text operations and token decoder](images/tc-353.webp)

## TC-354 Tools: logs, digest, certificates, request tracing

**✅ Passed** · 4.0 s

**Steps**

1. Find, read, search and digest logs
2. Check certificates
3. Follow one request over two services

**Checked results**

- ✅ find_logs
- ✅ tail_log with a filter
- ✅ tail_log reads .gz
- ✅ search_logs
- ✅ log_digest counts levels and finds the top error
- ✅ cert_check: one certificate is due
- ✅ trace_id: one timeline over two services
- ✅ session_logs lists and reads DVSynq's own logs

![TC-354: Tools: logs, digest, certificates, request tracing](images/tc-354.webp)

## TC-355 Tools: Kubernetes health and pod logs

**✅ Passed** · 4.1 s

**Steps**

1. Ask for a health check and the logs of a crashed pod

**Checked results**

- ✅ k8s_health finds the failing pod
- ✅ the kubectl command was shown on a card first
- ✅ k8s_logs --previous shows the cause

![TC-355: Tools: Kubernetes health and pod logs](images/tc-355.webp)

## TC-356 Tools: network checks, tunnels, Tunnel Doctor and fix

**✅ Passed** · 3.8 s

**Steps**

1. Check and scan ports
2. Create, stop and break a tunnel
3. Diagnose
4. Apply the fix
5. Delete

**Checked results**

- ✅ tcp_check, after approval
- ✅ port_scan
- ✅ dns
- ✅ find_free_port
- ✅ save_tunnel: real traffic goes through it
- ✅ list_tunnels
- ✅ tunnel_control stop
- ✅ diagnose_tunnel: the port is in use
- ✅ apply_tunnel_fix: another port, traffic works again
- ✅ tunnel_control delete

![TC-356: Tools: network checks, tunnels, Tunnel Doctor and fix](images/tc-356.webp)

## TC-357 Tools: files on the server (SFTP) and copies both ways

**✅ Passed** · 5.0 s

**Steps**

1. List, read, write, copy folders both ways, rename, change rights, delete

**Checked results**

- ✅ sftp_list, after approval
- ✅ sftp_read
- ✅ sftp_write keeps a backup of the old file
- ✅ transfer_files uploads a folder
- ✅ transfer_files downloads a folder
- ✅ sftp_transfer download
- ✅ sftp_transfer upload
- ✅ sftp_manage mkdir
- ✅ sftp_manage rename
- ✅ sftp_manage chmod
- ✅ sftp_manage delete and rmdir, on red cards

![TC-357: Tools: files on the server (SFTP) and copies both ways](images/tc-357.webp)

## TC-358 Tools: files on this PC

**✅ Passed** · 1.5 s

**Steps**

1. Find, inspect, read and write local files

**Checked results**

- ✅ known_folders
- ✅ find_files
- ✅ inspect_path
- ✅ read_local_file with a filter
- ✅ write_local_file does not overwrite by itself
- ✅ … and keeps a copy when it may

![TC-358: Tools: files on this PC](images/tc-358.webp)

## TC-359 Tools: attachments, pictures, screen

**✅ Passed** · 3.2 s

**Steps**

1. Attach files
2. Read, digest, view, upload and save them
3. Take the screen

**Checked results**

- ✅ list_attachments
- ✅ read_attachment
- ✅ attachment_digest
- ✅ view_image gives the picture to the model
- ✅ upload_attachment
- ✅ save_attachment
- ✅ screen_capture, after approval

![TC-359: Tools: attachments, pictures, screen](images/tc-359.webp)

## TC-360 Tools: snippets, macros, scripts, layouts, settings, programs

**✅ Passed** · 5.7 s

**Steps**

1. Save and run snippets, macros, scripts and layouts
2. Change a setting
3. Try to change the AI's own permissions

**Checked results**

- ✅ snippets save and list
- ✅ snippets run with a value
- ✅ macros record, stop, list
- ✅ macros play
- ✅ scripts write, list, read
- ✅ scripts run
- ✅ layouts save, list
- ✅ layouts load asks before it opens the tabs
- ✅ settings change
- ✅ settings: the AI cannot change its own permissions
- ✅ settings read, no key
- ✅ launch_external, after approval

![TC-360: Tools: snippets, macros, scripts, layouts, settings, programs](images/tc-360.webp)

## TC-361 Tools: knowledge base, documents, history

**✅ Passed** · 0.9 s

**Steps**

1. Save and find a fix
2. Create a MOP, a cheat sheet and a report
3. Search the history

**Checked results**

- ✅ kb_save
- ✅ kb_search finds the saved fix
- ✅ kb_read
- ✅ create_mop writes the files and files it in Memory
- ✅ validate_mop finds the missing rollback
- ✅ create_cheatsheet
- ✅ html_report; text cannot become code
- ✅ command_history searches the saved history
- ✅ commands_run lists this chat's commands for a MOP

![TC-361: Tools: knowledge base, documents, history](images/tc-361.webp)

## TC-362 Tools: read a web page, web search

**✅ Passed** · 0.5 s

**Steps**

1. Read a web page
2. Search the web

**Checked results**

- ✅ ... after a question: the address is in the own network and was not named by the user
- ✅ fetch_url reads a page as text
- ✅ web_search reads the result list (recorded page; the search site is not reachable here)

![TC-362: Tools: read a web page, web search](images/tc-362.webp)

## TC-363 Check: no tool was left out

**✅ Passed** · 0.0 s

**Steps**

1. Read all tools from the running app
2. Compare them with the tools used above

**Checked results**

- ✅ all 77 tools of the running app were used with success

## TC-364 Agent drives the UI: find in all tabs, dock panel, reset layout

**✅ Passed** · 3.6 s

**Steps**

1. Ask for a search in all tabs, a docked panel and a layout reset

**Checked results**

- ✅ search_tabs + text_transform tools answer from real tab data
- ✅ agent opened Find-all results for the user
- ✅ agent docked Search results on the right
- ✅ agent reset the window layout

![TC-364: Agent drives the UI: find in all tabs, dock panel, reset layout](images/tc-364.webp)

## TC-365 AI helper: Tunnel doctor chip (real sshd probe, port conflict)

**✅ Passed** · 2.9 s

**Steps**

1. Click the Tunnel doctor button
2. Approve the server check

**Checked results**

- ✅ the server checks are shown on a card with their tab before they run
- ✅ Tunnel doctor chip: run finished
- ✅ agent listed tunnels and ran the Tunnel Doctor on the failing ones
- ✅ root cause AllowTcpForwarding found on the hardened sshd (real probe)
- ✅ port conflict found for the clashing tunnel
- ✅ tool chain list_tunnels -> diagnose_tunnel

![TC-365: AI helper: Tunnel doctor chip (real sshd probe, port conflict)](images/tc-365.webp)

## TC-366 AI helper: apply the Tunnel Doctor fix after approval

**✅ Passed** · 7.5 s

**Steps**

1. Ask for the fix
2. Approve it

**Checked results**

- ✅ fix needs approval and shows what it changes
- ✅ run finished
- ✅ tunnel moved to a free port and running
- ✅ real traffic through the fixed tunnel (sshd banner)

![TC-366: AI helper: apply the Tunnel Doctor fix after approval](images/tc-366.webp)

## TC-367 AI helper: create a tunnel from a sentence

**✅ Passed** · 1.5 s

**Steps**

1. Ask for a tunnel in one sentence
2. Approve

**Checked results**

- ✅ creating a tunnel asks first (ask mode)
- ✅ run finished
- ✅ agent created + started the tunnel
- ✅ real sshd banner through the AI-made tunnel
- ✅ Tunnels panel shows it running

![TC-367: AI helper: create a tunnel from a sentence](images/tc-367.webp)
