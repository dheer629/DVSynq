# Troubleshooting

## DVSynq does not start

| Symptom | What to do |
|---|---|
| Nothing appears | Start **DVSynq AI (debug start - shows errors)** from the Start menu. It shows every message. The log is `%APPDATA%\DVSynq\logs\startup.log`. |
| "… files are missing" | A virus scanner took files away, or an update was cut off. Install DVSynq again over it. Your sessions stay. **About DVSynq → Check the files** shows whether all is complete |
| "… cannot be read. Another program may hold it" | A backup, sync or virus program has the file open. Start again in a moment |
| The window stays empty | Install 1.5.2 or later. Versions 1.3.0 to 1.5.1 could do this on a slow start |
| "Native window unavailable" | Install the Microsoft Edge WebView2 Runtime, or run `DVSynq.exe --browser` |
| `dvsynq` is not found | Run Setup again, select **Add the dvsynq command to PATH**, and open a new console |

## Connecting

| Symptom | What to do |
|---|---|
| Authentication failed | Check the user name first. For cloud servers, see [the user of each image](sessions.md#keys-and-cloud-servers). |
| The server asks for a code | Type it in the terminal. See [Second factor](sessions.md#second-factor). |
| "The server also asks for …" | The command line and standalone tunnels cannot answer questions. Open the session in a tab. |
| "Server accepts only keys" | Set a key in **Change Settings → SSH → Auth** |
| The host key changed | Stop. Ask the owner of the server whether it was rebuilt. If so, connect again and type `replace`. See [The key of a server](sessions.md#the-key-of-a-server). |
| "The program from the imported file was not started" | Connect again, read the program, and type `yes` if you want it |
| Timeout | Check VPN, firewall and address with **Tools → Network tools** |
| The proxy is not reachable | See [Sessions that depend on a gateway](tunnels.md#sessions-that-depend-on-a-gateway) |
| The connection drops when idle | Set a keepalive in **Change Settings → Connection** |
| A serial port is busy | Close the other program that uses it |

## Terminal

| Symptom | What to do |
|---|---|
| PowerShell, cmd or Git Bash closes at once | Update to 1.10.0 or later |
| Strange characters | Set the encoding of the session. Older devices may need `latin-1`. |
| Ctrl keys do not reach vim or nano | Turn on **Edit → Pass Ctrl and Alt keys to shell** |
| A feature or setting is hard to find | Type its name in the [box at the top](getting-started.md#the-box-at-the-top), also with typing mistakes |
| The box does not find a command I typed | It knows the commands that DVSynq sent for you, not what you type directly into a terminal. Save it as a snippet |
| The box lists the wrong things first | Type `forget` and choose **Forget what the box has learned** |
| A time beside a line is missing | The line is not finished, or it is a further row of a long line. Full-screen programs have no times |
| The times differ from the server's own logs | They show when the output reached your PC. Check whether the server writes UTC: [Times beside the lines](terminal.md#times-beside-the-lines) |
| The Kubernetes context, times or the line above the terminal are gone | The switch at the top says **Normal**. Click **DevOps**, or press **Ctrl+Shift+F12** |
| A panel disappeared | Open it from **View**, or press **Ctrl+Shift+0** |
| A command is copied instead of typed | The prompt is not free, holds text already, or does not end in `$`, `#`, `%`, `>` or `❯`. Paste the command yourself. |
| Too many questions before commands or pastes | Click **Safe on** at the bottom right. See [Safe on or off](devops-tools.md#safe-on-or-off). |
| No question before a red command | The status bar says **Safe off**, or the session is not marked. Right-click the tab and choose **Production system**. See [what the guard cannot see](devops-tools.md#production-guard). |
| X11 programs show nothing | Start an X server such as VcXsrv, and turn on X11 in the session |

## Files, tunnels and clusters

| Symptom | What to do |
|---|---|
| SFTP is not available | Choose **Auto** or **SCP** in Transfer |
| The file panel waits for ever | Update to 1.10.0 or later |
| Permission denied | Your account may not write there. Copy to a folder you own first. |
| A tunnel does not start | Choose **Diagnose** in the Tunnels panel. See [Repair a tunnel](tunnels.md#repair-a-tunnel). |
| Kubernetes says "Forbidden" | Your account lacks the permission. See [Missing permissions](kubernetes-and-monitoring.md#missing-permissions). |
| No CPU or memory values for pods | The cluster has no metrics service, or you may not read it |

## Brain

| Symptom | What to do |
|---|---|
| No API key, HTTP 401 to 404 | See [AI providers](ai-providers.md#if-it-does-not-work) |
| An approved command seems to hang | Look at the terminal. A prompt or running program may be waiting. |
| The queue does not continue | Choose **Resume**. It pauses after an error or Stop. |

## Report a problem

Open an [issue](https://github.com/dheer629/DVSynq/issues) with the version from **Help → About**, the steps, and what you saw. Remove host names, user names, addresses and keys first.
