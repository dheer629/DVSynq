# File transfer

Press **Ctrl+Shift+8** to open Transfer. Your PC is on the left and the host of the current tab on the right. **⇔** opens it across the full width.

![Transfer with a file uploaded to the server](images/transfer.webp)

| To | Do this |
|---|---|
| Upload | Drag files to the right side, or select them and choose **Upload**. Or press **Ctrl+C** here and **Ctrl+V** on the right |
| Download | Drag files to the left side, or select them and choose **Download**. Or press **Ctrl+C** there and **Ctrl+V** on the left |
| Use Windows Explorer | Drop files from Explorer on either side, or drag a remote file out |
| Copy into a subfolder | Drop on the folder's row |
| Select several | **Ctrl+click**, **Shift+click** or **Ctrl+A** |
| Rename, delete, change permissions, follow a log | Use the buttons in the file's row. **F2** renames and **Del** deletes |
| Refresh, go up, new folder | **F5**, **Backspace**, **Ctrl+Shift+N** |

Folders are copied with their contents. DVSynq asks before it overwrites a file. The queue at the bottom shows progress, size and time.

If a transfer fails, check permissions and free space, and look for a partial file at the destination before you try again.

**Existing files** are never overwritten without a question, also when you drop files from Explorer or rename a file. An upload goes to the folder where you dropped it, even if you switch to another tab.

## SFTP or SCP

**Auto** uses SFTP. If the server has none, DVSynq offers **Use SCP for this tab**. In SCP mode the folder commands, such as `ls` and `mkdir`, are typed into the tab's terminal, where you see them. Both support folders, renaming, deleting and editing.

## Edit a remote file

Choose the edit button in a remote file's row. **Ctrl+S** writes the change to the server.

![A remote configuration file in the editor](images/remote-editor.webp)

Only what you change is changed:

- **Encoding and line ends** stay as they are, also in old files that are not UTF-8.
- **Somebody else changed the file** after you opened it: DVSynq asks before it overwrites that change.
- **Unsaved text:** DVSynq asks before it closes the editor.
- **Programs, archives and files over 5 MB** can be looked at, not saved.

Keep a copy of important files anyway.
