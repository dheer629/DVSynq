# Files

[Test report](README.md) · 13 test cases

## TC-162 SFTP browser: list, upload, download

**✅ Passed** · 2.2 s

**Steps**

1. Open the transfer panel
2. List, upload and download a file

**Checked results**

- ✅ SFTP lists /home/opsuser/logs
- ✅ upload landed on host byte-identical
- ✅ download returns the remote file

![TC-162: SFTP browser: list, upload, download](images/tc-162.webp)

## TC-163 SFTP remote editor, rename, delete

**✅ Passed** · 2.8 s

**Steps**

1. Edit a remote file
2. Rename it
3. Delete it

**Checked results**

- ✅ remote file saved via SFTP editor
- ✅ rename on host (content moved)
- ✅ no error toasts
- ✅ delete on host

![TC-163: SFTP remote editor, rename, delete](images/tc-163.webp)

## TC-164 DVSynq Transfer: SFTP upload + download (byte-identical)

**✅ Passed** · 0.9 s

**Steps**

1. Upload and download a file
2. Compare checksums

**Checked results**

- ✅ upload over SFTP: byte-identical on the host
- ✅ download over SFTP returns the same size

![TC-164: DVSynq Transfer: SFTP upload + download (byte-identical)](images/tc-164.webp)

## TC-165 DVSynq Transfer: SCP mode - list, upload, download, mkdir, move, edit, delete

**✅ Passed** · 2.8 s

**Steps**

1. Choose SCP
2. List, upload, download, make a folder, move, edit, delete

**Checked results**

- ✅ SCP mode lists the folder (ls, visible in the terminal)
- ✅ upload over SCP: byte-identical on the host
- ✅ download over SCP: same SHA-256
- ✅ mkdir in SCP mode
- ✅ rename/move in SCP mode
- ✅ remote editor read/write in SCP mode
- ✅ delete in SCP mode

![TC-165: DVSynq Transfer: SCP mode - list, upload, download, mkdir, move, edit, delete](images/tc-165.webp)

## TC-166 DVSynq Transfer: host without SFTP subsystem -> SCP after the user chooses it

**✅ Passed** · 1.0 s

**Steps**

1. Connect to a server without SFTP
2. Choose Use SCP for this tab

**Checked results**

- ✅ the DELTA host really has no SFTP subsystem (SFTP-only request fails)
- ✅ the folder command is visible in the terminal
- ✅ Auto mode uses SCP once the user chose it
- ✅ download works on the no-SFTP host (via SCP)

![TC-166: DVSynq Transfer: host without SFTP subsystem -> SCP after the user chooses it](images/tc-166.webp)

## TC-167 DVSynq Transfer: WinSCP-style dual pane - Local (this PC) | Remote, wide view

**✅ Passed** · 0.9 s

**Steps**

1. Open the wide view with both panes
2. Walk through folders

**Checked results**

- ✅ Wide view docks Transfer full-width at the bottom
- ✅ Local pane lists this PC's folder
- ✅ Remote pane lists the host folder side by side
- ✅ panes are side by side in wide view
- ✅ Places menu offers Home (and Desktop/Downloads/Documents where present)

![TC-167: DVSynq Transfer: WinSCP-style dual pane - Local (this PC) \| Remote, wide view](images/tc-167.webp)

## TC-168 DVSynq Transfer: drag a local folder onto Remote -> recursive upload

**✅ Passed** · 0.2 s

**Steps**

1. Drag a local folder to the remote pane

**Checked results**

- ✅ dragging a local folder onto Remote uploads it recursively
- ✅ byte-identical (400 KB binary)
- ✅ transfer queue shows files, folders, size and protocol

![TC-168: DVSynq Transfer: drag a local folder onto Remote -> recursive upload](images/tc-168.webp)

## TC-169 DVSynq Transfer: drag a remote file/folder onto Local -> download (folder-row targets)

**✅ Passed** · 4.2 s

**Steps**

1. Drag a remote file and a folder to the local pane

**Checked results**

- ✅ dragging a remote file onto Local downloads it into the open folder
- ✅ dropping on a local folder row targets that folder (deploy-bundle/deploy-bundle)

![TC-169: DVSynq Transfer: drag a remote file/folder onto Local -> download (folder-row targets)](images/tc-169.webp)

## TC-170 DVSynq Transfer: multi-select, Upload ->, overwrite confirm, Ctrl+C and Ctrl+V

**✅ Passed** · 5.8 s

**Steps**

1. Select several files
2. Upload
3. Confirm overwriting
4. Download with Ctrl+C and Ctrl+V

**Checked results**

- ✅ Ctrl+click selects several local items
- ✅ Upload -> copies the selection to the remote folder
- ✅ re-upload asks before overwriting and overwrites after OK
- ✅ Ctrl+C in the Remote pane and Ctrl+V in the Local pane download the selection

![TC-170: DVSynq Transfer: multi-select, Upload ->, overwrite confirm, Ctrl+C and Ctrl+V](images/tc-170.webp)

## TC-171 DVSynq Transfer: double-click navigation, New folder, drop from Explorer, drag out to Explorer

**✅ Passed** · 6.4 s

**Steps**

1. Double-click folders
2. Make a folder
3. Drop files from Explorer
4. Drag files out

**Checked results**

- ✅ double-click opens a local folder
- ✅ Up goes to the parent folder
- ✅ double-click opens a remote folder
- ✅ double-click on a remote file downloads it
- ✅ New local folder
- ✅ files dropped from Windows Explorer onto Local are copied into that folder
- ✅ remote files can be dragged out to Explorer/desktop (DownloadURL)

![TC-171: DVSynq Transfer: double-click navigation, New folder, drop from Explorer, drag out to Explorer](images/tc-171.webp)

## TC-172 DVSynq Transfer: folder download by drag on the host without SFTP (SCP)

**✅ Passed** · 3.1 s

**Steps**

1. Drag a folder from the server without SFTP

**Checked results**

- ✅ the folder command is visible in the terminal
- ✅ no-SFTP host browses over SCP
- ✅ whole remote folder downloaded over SCP (drag)

![TC-172: DVSynq Transfer: folder download by drag on the host without SFTP (SCP)](images/tc-172.webp)

## TC-173 DVSynq Transfer with DVSynq Brain (transfer_files)

**✅ Passed** · 0.2 s

**Steps**

1. Ask Brain to copy files
2. Approve

**Checked results**

- ✅ the transfer asked for approval first (DVSynq Agents, ask mode)
- ✅ DVSynq Brain downloaded the folder with transfer_files
- ✅ Brain's transfer is in the command history

![TC-173: DVSynq Transfer with DVSynq Brain (transfer_files)](images/tc-173.webp)

## TC-174 Transfer panel: Up, path box, drop files, Ctrl+S in the editor

**✅ Passed** · 2.0 s

**Steps**

1. Type a path
2. Go up
3. Drop a file on the list
4. Save a remote file with Ctrl+S

**Checked results**

- ✅ Up goes to the folder above
- ✅ a file dropped on the remote list is uploaded
- ✅ Ctrl+S in the remote editor saves the file

![TC-174: Transfer panel: Up, path box, drop files, Ctrl+S in the editor](images/tc-174.webp)
