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

## SFTP or SCP

**Auto** uses SFTP. If the server has none, DVSynq offers **Use SCP for this tab**. In SCP mode the folder commands, such as `ls` and `mkdir`, are typed into the tab's terminal, where you see them. Both support folders, renaming, deleting and editing.

## Edit a remote file

Choose the edit button in a remote file's row. **Ctrl+S** writes the change to the server.

![A remote configuration file in the editor](images/remote-editor.webp)

Keep a copy of important files. The editor does not lock the file, so another person's change can be overwritten.
