# Personalize

## Panels

Drag a panel's tab to the left, right or bottom edge, onto another panel, or into the open to float it. The ⋮ menu offers the same. **View** shows and hides panels.

| To | Press |
|---|---|
| Hide everything except terminals | **Ctrl+Shift+Z** |
| Show or hide the toolbar | **Ctrl+F1** |
| Restore the default arrangement | **Ctrl+Shift+0** |

Three resets are easy to confuse: **Ctrl+0** resets the text size, **Reset** in the format bar resets fonts and colours, and **Ctrl+Shift+0** resets the panels. None of them clears a terminal.

![Two saved layouts](images/layouts.webp)

**Layouts** saves a set of open tabs under a name and opens it again. It reconnects the sessions but does not restore running programs or earlier output.

## Themes

Open **View → Theme** and click a picture. The window changes at once. **System** follows the light or dark mode of Windows. The terminal colours follow the theme, or you can choose them separately in the same window.

![The theme window with all 22 themes](images/theme-gallery.webp)

Ten themes also change the shapes of tabs, buttons and the info line:

| Style | Themes |
|---|---|
| **Flat**, surfaces without lines | Graphite (neutral grey), Pine (quiet green) |
| **Lines**, like a printed page | Paper (warm white), Ink (black on white), Clear sight (safe for colour blindness) |
| **Round** | Arctic (cool white), Deep sea (navy and teal) |
| **Blocks** | Ember (warm dark, amber), Blueprint (blue on a grid) |
| **Glow** | Aurora (violet and green) |

![All 22 themes](images/themes.webp)

![The workspace in the Windows light theme](images/theme-light.webp)

If Windows uses a high-contrast mode, DVSynq follows it. You can also set the theme in **Settings → General**.

![Themes and terminal colours in Settings](images/settings-general.webp)

## Info line

The line above each terminal tells you where you are and what happened. Items that do not apply are hidden.

![The info line: ONLINE, the session, user, host and folder, the Kubernetes context, the last command, errors, a graph of the output, its speed, the time online and the size](images/futuristic.webp)

| Item | Meaning | Click |
|---|---|---|
| **ONLINE**, **LINKING**, **SIGN IN**, **OFFLINE**, **FAILED** | State of the connection | |
| **PRODUCTION**, **ROOT** | A [production system](devops-tools.md#production-guard), or you are root here | |
| Session | Its name | Settings of this terminal |
| `user@host:folder` | From your prompt. **↪** means that you went further, to another host | Folder commands, file transfer |
| **⑂** | Git branch, if your prompt shows it | Git commands |
| **⎈** | Kubernetes context and namespace of your last `kubectl`, `helm` or `flux` command | Kubernetes commands and panel |
| **▶**, **⏱**, **✔**, **✖ 2** | Running command with its time; time of the last one; success; exit code | Its output as a table |
| **2 errors** | Lines with an error in the last output | Go to the last one |
| **⇄ 2/3** | Two of three port forwards run | Test the tunnels |
| **via** | Jump host or proxy | |
| **● REC**, **▤ LOG** | A macro is recorded, a log is written | Stop it |
| Graph, **↓**, **UP**, 142×43 | Output of the last 40 seconds, its speed, time since you signed in, columns and lines | |

- **Right-click** the line to choose its items. Turn it off in **View → Info line**.
- In the grid and split views the main facts are in the header of each terminal. The tooltip of a tab has them too.
- A click never runs a command. Commands open filled in, and you decide.
- DVSynq reads the prompt, your typed commands and the output in its own window. It runs nothing on your server for the line. An unusual prompt shows less.

**Exit codes** need a shell that reports them. For bash, open **Tools → Commands**, search for `exit codes` and run the line. It lasts until you close that shell. Add it to `~/.bashrc` to keep it. Shells that send the codes of iTerm2 or VS Code work without it.

## Futuristic look

Some themes, such as DVSynq and Aurora, add glowing corners, a faint grid and a glowing cursor. Turn this off or on in **View → Futuristic look** or in **Settings → General**. High contrast always uses the plain look. If Windows is set to show no animations, nothing moves.

## Tab colours

Every tab gets its own colour. **Settings → General → Tab colours** can use one colour per folder instead, or none. A colour set in a session always applies.

## Highlighting

DVSynq colours errors red, warnings yellow and success green. Change the rules in **Settings → Highlighting**.

![Highlighting rules in Settings](images/settings-highlighting.webp)

## Command bar, format bar, toolbar

They are off at first. Turn them on in **View**. DVSynq remembers your choice. To start every time with the slim window, keep **Always start in the slim view** on in **Settings → General**. The toolbar is then hidden at each start, and the bars you chose stay.
