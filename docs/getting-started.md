# Getting started

## Install

DVSynq runs on 64-bit Windows. Download one of these from the [latest release](https://github.com/dheer629/DVSynq/releases/latest), together with `SHA256SUMS.txt`.

| File | Use it when |
|---|---|
| `DVSynq-Setup-<version>.exe` | You want a normal installation. No administrator rights needed. It installs to `%LOCALAPPDATA%\Programs\DVSynq` and can add the `dvsynq` command to your PATH. |
| `DVSynq-Windows-<version>.zip` | You want a portable copy. Unzip it and run `DVSynq\DVSynq.exe`. |
| `DVSynq-BuildKit-<version>.zip` | You want to build it yourself. It contains the source and its own Python. Run `Build_EXE.bat`. |

Compare the hash of your download with its line in `SHA256SUMS.txt` before you open it:

```powershell
Get-FileHash .\DVSynq-Setup-1.18.0.exe -Algorithm SHA256
```

The builds are not code-signed, so Windows may show a SmartScreen warning.

**Check the installation:** run **DVSynq AI self test** from the Start menu, or click **Check the files** in **Help → About DVSynq AI**.

### Upgrade

**Help → Is there a newer version?** asks GitHub once and shows what is new.

![A newer version is available. The one in the picture is an example](images/newer-version.webp)

Save your work and run the new Setup. It asks before it closes an open DVSynq. Sessions, credentials and settings are kept. If you used DheerTerm, the earlier name of this program, its data is copied to DVSynq on the first start and the old folder is left as it was.

## Open your first terminal

![The start screen, with Import, Export and New session](images/start-screen.webp)

1. Press **Ctrl+T**, type `local://` and press Enter. A shell opens on your own PC.
2. Press **Ctrl+T** again, type `user@host` and press Enter to connect with SSH. DVSynq asks for the password in the terminal. Nothing is shown while you type.
3. Press **Ctrl+N** to save a session you will use again.

To bring your existing sessions, choose **Import sessions** on the start screen. See [Import](sessions.md#import-from-another-program).

> **Server keys:** DVSynq shows the key of a new server and remembers it. If it later says that the key has changed, stop and check with the owner of the server. See [The key of a server](sessions.md#the-key-of-a-server).

## The window

![The slim window: sessions on the left, three open tabs, and the box at the top](images/workspace.webp)

| Area | What it is for |
|---|---|
| [The box at the top](#the-box-at-the-top) | Type a host, a command, a setting or what you want to do. **Ctrl+Shift+P** or **Ctrl+T** |
| Menus | The everyday features. Press **Alt** and the first letter, for example **Alt+S** for Session. |
| Left panels | **Sessions**, **Tunnels** and **Snippets** |
| Tabs | One per terminal, each with its own colour and [live facts](personalize.md#facts-on-the-tabs): Kubernetes context, running command, failures |
| **Normal** / **DevOps** | [A plain terminal, or all facts](personalize.md#devops-mode-and-normal-mode). **Ctrl+Shift+F12** |
| **AI on**, **Safe on** in the status bar | Turn [AI](brain.md#turn-ai-off) and the [questions before expensive mistakes](devops-tools.md#safe-on-or-off) off and on |

Everything else is hidden until you need it. **View** opens **File transfer**, **Kubernetes**, **Health**, **Memory** and **Documents**. **Tools → Brain** opens the assistant.

### What does this do?

Rest the mouse on a button, a field, an option or a menu entry. A small box says what it does, often with an example, and shows its keys.

![Resting on a field of the session settings explains it](images/hover-help.webp)

- The words beside a field explain it too.
- **Shift+F1** explains the field or button that is selected, without the mouse.
- To turn the boxes off, use **Settings → General → hover help**.

### The box at the top

![The box with commands, actions and documents for "pod logs"](images/box.webp)

| Type | You get |
|---|---|
| `web-01`, or `lw1` for `lon-web-01` | The session or the open tab with that name |
| `user@host`, `telnet://host:23` | A connection. The second line also saves it as a session |
| `London` | All sessions of a folder. Enter shows what you can do with them, for example connect to all |
| `pod logs`, `check port` | Commands from the [library](devops-tools.md#command-library), filled in from your screen, your own commands, and those in the [command history](knowledge-and-documents.md#command-history) |
| `screenshot`, `compare`, `theme` | Any feature, by its name or by what it does |
| `scrollback`, `font size` | One single setting. Enter opens Settings at this place |
| `? why is the disk full` | An answer from Brain |

| Key | What it does |
|---|---|
| **↑** **↓**, **Enter** | Choose a line and use it. The line at the bottom shows the whole command and says what Enter does |
| **→** at the end of the text, or the small **›** | What else you can do: change a session, open its files, copy a command. **←** goes back |
| `@`  `/`  `>` at the start | Only hosts, only commands, or only features and settings. The buttons at the top do the same |
| **Esc** | Empties the box, then goes back to the terminal |

![Right arrow on a session: change it, its tunnels, copy it as an ssh command](images/box-more.webp)

**Typing mistakes** are no problem: `kuberntes` finds Kubernetes.

![A typing mistake still finds Kubernetes](images/box-typo.webp)

With host names the box is careful. It never takes another number for a mistake, and if it only guesses a host, Enter does not open it.

**It learns what you use.** What you choose often comes first, and the empty box shows what you used last. This list has only names of entries and stays on your PC. Addresses and questions are not kept in it. To empty it, type `forget`.

The coloured dot shows whether a command only reads (green) or can change (orange) or destroy something (red). Nothing you choose here runs on a server by itself: a command opens filled in or stands at your prompt, and you press Enter there. A saved command with several lines asks first.

![The six menus, with the key of every entry](images/menus.webp)

### If you like buttons

**Ctrl+F1** shows the toolbar with all buttons, and hides it again. **View** also has the command bar and the format bar. DVSynq remembers which of them you turned on.

![The toolbar opened above the terminal](images/toolbar.webp)

## Help

Press **F1**. The Help window has eleven tabs, from first steps to troubleshooting, and one search box for all of them. The number on a tab shows how many matches it has.

![The Help window on All features](images/help-window.webp)

| Tab | What you find |
|---|---|
| **Start here** | First steps and the parts of the window |
| **Keyboard shortcuts** | Every key. **Ctrl+/** opens this tab. |
| **DevOps commands** | Every command of the [library](devops-tools.md#command-library). **Fill in** opens it with names from your screen, **Copy** copies it. |
| **Command builder** | [Choose a task and options](devops-tools.md#command-builder) and get the finished command. |
| **Tips and tricks** | Faster ways to do everyday things |
| **All features** | Every feature, what it does, its key and a button that opens it. This includes features that are in no menu. |
| **Colours and marks** | The colours of commands, the marks on tabs, the header of a terminal |
| **Brain (AI)** | Questions to ask, approvals and modes. Hidden when AI is off. |
| **Command line** | Addresses you can type, `dvsynq`, start options and script functions |
| **Troubleshooting**, **User guide** | The guide with an index, offline |

![Tips and tricks, many with a button to try them](images/help-tips.webp)

![Searching all tabs for "tunnel"](images/help-search.webp)

## Next steps

- [Set up your sessions](sessions.md)
- [Get the right command from what is on the screen](devops-tools.md)
- [Work with several hosts](terminal.md#send-one-command-to-several-hosts)
- [Connect an AI provider](ai-providers.md)
