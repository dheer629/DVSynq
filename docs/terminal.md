# Terminal

## Tabs and views

| To | Do this |
|---|---|
| Switch tabs | **Ctrl+Tab**, or **Alt+1** to **Alt+9** |
| Find an open terminal | **Ctrl+Shift+Space**, then type a name, host or state |
| See all terminals | **Ctrl+Shift+G** |
| Duplicate, close | **Ctrl+Shift+D**, **Ctrl+W** |
| Rename, colour, reconnect, record, log, mark as production | Right-click the tab |

![The menu of a tab, with Production system](images/tab-menu.webp)

![Three terminals in the grid view](images/grid-view.webp)

![Two terminals side by side, after View → Split vertical](images/split-view.webp)

These marks tell you where you are. They are independent of each other.

| Mark | Meaning |
|---|---|
| Filled tab | The terminal that receives your typing. With the toolbar it also says **CURRENT** |
| **NEW** | Output you have not seen yet |
| Check mark | The tab is selected for commands to several hosts. The boxes appear with Multi-tab |
| **AI**, **NO AI** | AI features are [on or off](brain.md#turn-ai-off) |
| **PROD** | A production system. DVSynq [asks before a red command](devops-tools.md#production-guard) |

![Switch terminal: type part of a name or host](images/switch-terminal.webp)

## Copy and paste

Selecting text copies it, and a right-click pastes, as in PuTTY. **Shift+right-click** opens the menu. **Ctrl+C** copies a selection, or interrupts the running command when nothing is selected. **Edit → Pass Ctrl and Alt keys to shell** sends all Ctrl keys to the shell, for terminal editors.

Before several lines are pasted, DVSynq shows them, with the red commands first. The switch **NORMAL** at the top [turns this off](devops-tools.md#safe-or-normal). Characters that you cannot see are taken out of the text: a web page can hide some in what you copy, to change a command or to press Enter for you.

## Send one command to several hosts

1. Press **Ctrl+Shift+B** and select the tabs. **Site folder** selects every open tab of a folder.
2. Choose a mode:

   | Mode | What Enter does |
   |---|---|
   | **Collect** | Runs the command in all selected terminals at once and shows the results side by side. |
   | **Type** | Types the command into every selected terminal, for menus and interactive tools |
   | **Mirror my typing** | Sends every key you type in the terminal to all of them. [How it works](automation.md#mirror-your-typing) |

3. Check the number of targets, type the command and press Enter.

![The same file on three hosts, with the lines that differ highlighted](images/multi-run.webp)

Lines that differ from the first host are highlighted. **Differences only** hides the rest. Read the exit codes first: a missing file is not the same as a stopped service.

![The multi-tab bar in Type mode with three targets](images/multi-tab.webp)

Dangerous commands ask for confirmation. If a connection fails, check each terminal before you repeat a command, because some hosts may already have run it.

## Find and replace

| To | Press |
|---|---|
| Find in this tab | **Ctrl+F**, then **F3** and **Shift+F3** |
| Find in all tabs | **Ctrl+Shift+H**, then **F4** and **Shift+F4** |
| Replace in a copy of the output | **Ctrl+H** |
| Go to a line | **Ctrl+G** |
| Set or visit a bookmark | **Ctrl+F2**, **F2** |

![Find in one terminal](images/find.webp)

![Search results from all tabs, grouped by terminal](images/find-all-tabs.webp)

Matching can use case, whole words and regular expressions. In a replacement, `$1` stands for the first group.

## Filter lines

**Ctrl+Shift+L** shows only the lines that match, with presets for errors, Kubernetes problems, HTTP errors and IP addresses. It can also invert the match and add lines of context.

![Filter lines with the Errors preset](images/filter-lines.webp)

To sort output or read JSON, open it [as a table or a tree](devops-tools.md#output-as-a-table-or-a-tree) with **Ctrl+Shift+9**.

## Compare two terminals

**Ctrl+Shift+K** compares the output of two tabs. Select **ignore numbers / ages / timestamps** to compare the same `kubectl` output from two sites.

![Two configuration files compared line by line](images/compare-tabs.webp)

## Text tools

**Ctrl+Shift+Y** opens the text tools: **Workbench**, **Filter lines**, **Compare tabs**, **Regular expression** and **Token (JWT)**. The workbench sorts, removes duplicates, formats JSON and YAML, encodes, converts times, and extracts IP addresses, pod names and errors. It opens and saves files in any common encoding and line ending.

![JSON formatted in the workbench](images/text-workbench.webp)

**Regular expression** shows matches and groups while you type, and writes the matching `grep` command.

![The regex tester with two matches](images/regex-tester.webp)

**Tools → Network tools** has ping, port check and DNS lookup. **Token (JWT)** shows the claims of a token but does not verify its signature.

![Network tools: a port check](images/network-tools.webp)

![The JWT decoder with the claims and the time left](images/jwt-decoder.webp)

## Read and format

- **Ctrl+plus**, **Ctrl+minus** or **Ctrl+mouse wheel** changes the text size of all tabs. **Ctrl+0** resets it.
- The format bar (**View → Format bar**) sets font, bold, italic, spacing and colours for earlier and new output. **Format → Save default** keeps them.
- **Page view** (type it in the box at the top) shows the last 5,000 lines, or your selection, as a page with a reading font. It is a snapshot and does not update.

![Terminal output in Page view](images/page-view.webp)

Each tab keeps 100,000 lines. You can raise this to 1,000,000 in **Settings → Terminal**. A full tab of that size can use several hundred MB of memory.

## Screenshots

Press **Ctrl+Shift+J**, or choose 📷 above the terminal.

| Choose | You get |
|---|---|
| **This terminal** | What the current terminal shows now |
| **This terminal with earlier output** | As many earlier lines as fit in one tall picture, about 450 at the normal text size |
| **All tabs** | One picture per terminal, without switching tabs |
| **Checked tabs** | One picture per checked terminal |
| **The whole DVSynq window** | The window with its panels. If DVSynq runs in a browser, the browser asks which window to share. |

![Pictures of three terminals in the Screenshots window](images/screenshots.webp)

The Screenshots window collects your pictures until you remove them or close DVSynq. Select the ones you need, then **Save to Downloads**, **Save as PDF**, **Copy** one, or **Attach to Brain**.

**Before you share a picture**

- **Hide IP addresses and user@host** covers them in terminal pictures. Other names stay visible.
- Click a picture and drag over anything else that must not be seen. It is removed from the picture, not just covered.
- Pictures you attach to Brain go to your AI provider. If DVSynq recognises a password, key or subscriber number in a picture, it sends only the text with that hidden. Text recognition can miss some, so look at the picture first.

## Export terminal output

Choose **File → Export output of terminals**.

![The Export terminal output window](images/export-terminals.webp)

1. Choose the terminals. All open tabs are selected unless you have checked some of them.
2. Choose how much: everything DVSynq still has, the last lines, or only what is visible.
3. Choose **All in one file** or **A separate file for each terminal**.
4. Choose where to save, or choose **Copy to clipboard**.

| Save to | Result |
|---|---|
| **New file in Downloads** | A new file each time. Nothing is overwritten. |
| **A file I choose** | DVSynq asks before it replaces an existing file. For separate files you choose a folder. |
| **The end of a log file** | The text is added to an existing `.log`, `.txt` or `.md` file. The next export offers the same file. |

**Hide IP addresses and user@host** covers them in the file. Other names stay visible.

An export contains what is still in the terminal's scrollback. To keep everything from the start, use a session log.

## Times beside the lines

![A deployment with the time of each line in the margin. The line after a long pause is marked](images/line-times.webp)

Each line can show when it was finished. Type `times` in the [box at the top](getting-started.md#the-box-at-the-top), or press **Shift** and right-click in the terminal. Lines that are there already have their time too.

- **For a command it is the moment you pressed Enter,** not the moment its prompt appeared.
- **Click a time** to choose: the time, with milliseconds, with the date, or the seconds since the line before. The last one shows where a script was waiting.
- A line that came 5 seconds or more after the one before is marked.
- Rest the mouse on a time to see the whole date and the time zone.
- **UTC** helps to compare with servers that write their logs in UTC.

The times are in the margin. They are not part of the text, so copying and searching work as before. To have them in the text, select lines and choose **Copy with times**, or turn on **Time before each line** when you export.

![The same lines as seconds since the line before](images/line-times-gap.webp)

The times are those of your PC: when the output arrived, not when the server wrote it.

## Session logs

Right-click a tab and start logging, or turn it on for a session in **Change Settings → Logging**. **File → Session logs** lists the recordings. They are stored in `%APPDATA%\DVSynq\logs`.

![The list of session logs](images/session-logs.webp)

```text
[2027-01-02 14:30:27] --- log of web-01 (ops@web-01.example.net). Times are UTC+05:30. A line has the time when it was finished ---
[2027-01-02 14:30:30] ops@web-01:~$ systemctl restart nginx
[2027-01-02 14:30:36] ops@web-01:~$ vi /etc/nginx/nginx.conf
[2027-01-02 14:31:52] (a program used the whole screen for 1 min 16 s: not in the log)
```

- A log has the same times as the terminal. **Settings → General** turns them off, adds milliseconds and the time zone (`[2027-01-02T14:30:30.486+05:30]`), or uses UTC.
- The log reads like the screen: corrections while typing are applied, a progress bar is one line, and full-screen programs such as `vi` are only mentioned.
- It says when the connection ended and came back.
- A line is written when it is finished. A question that waits for an answer appears after the answer.

Logs can contain passwords that someone typed or printed. Read them before you share them.
