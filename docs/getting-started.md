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
Get-FileHash .\DVSynq-Setup-1.1.55.exe -Algorithm SHA256
```

The builds are not code-signed, so Windows may show a SmartScreen warning.

**Check the installation:** run **DVSynq AI self test** from the Start menu.

### Upgrade

Save your work, close DVSynq and run the new Setup. Sessions, credentials and settings are kept. If you used DheerTerm, the earlier name of this program, its data is copied to DVSynq on the first start and the old folder is left as it was.

## Open your first terminal

![The start screen, with Import, Export and New session](images/start-screen.webp)

1. Press **Ctrl+T**, type `local://` and press Enter. A shell opens on your own PC.
2. Press **Ctrl+T** again, type `user@host` and press Enter to connect with SSH. DVSynq asks for the password in the terminal. Nothing is shown while you type.
3. Press **Ctrl+N** to save a session you will use again.

To bring your existing sessions, choose **Import sessions** on the start screen. See [Import](sessions.md#import-from-another-program).

> **Host keys:** DVSynq remembers the key of a server the first time you connect. If it later says that the key changed, stop and check with the owner of the server.

## The window

![The session tree on the left, three open tabs, and the command bar at the bottom](images/workspace.webp)

| Area | What it is for |
|---|---|
| Menu bar | Every feature. Press **Alt** and the first letter, for example **Alt+S** for Session. |
| Quick connect | Type an address and press Enter |
| Left panels | **Connect** (sessions), **Tunnels**, **Flow** (snippets and scripts) and **Tools** |
| Tabs | One per terminal, each with its own colour |
| Command bar | Send a command to the current tab, checked tabs or all tabs |
| Right panels | **Brain**, **Transfer**, **Kube**, **Pulse**, **Memory** and **Documents**. Open them from **View**. |

![All eight menus, with the key of every entry](images/menus.webp)

DVSynq starts with only the essentials. **Ctrl+F1** shows the toolbar, **Ctrl+Shift+P** finds any action, session or theme by name, and **Ctrl+Shift+Q** opens a library of [DevOps commands](devops-tools.md).

![The toolbar opened above the terminal](images/toolbar.webp)

## Help

Press **F1**. The Help window has eleven tabs, from first steps to troubleshooting, and one search box for all of them. The number on a tab shows how many matches it has.

![The Help window on All features](images/help-window.webp)

| Tab | What you find |
|---|---|
| **Start here** | First steps and the parts of the window |
| **Keyboard shortcuts** | Every key. **Ctrl+/** opens this tab. |
| **DevOps commands** | Every command of the [command deck](devops-tools.md#command-deck). **Fill in** takes one to the deck, **Copy** copies it. |
| **Command builder** | [Choose a task and options](devops-tools.md#command-builder) and get the finished command. |
| **Tips and tricks** | Faster ways to do everyday things |
| **All features** | Every menu entry, what it does, its key and a button that opens it |
| **Colours and marks** | The colours of commands, the marks on tabs, the header of a terminal |
| **Brain (AI)** | Questions to ask, approvals and modes. Hidden when AI is off. |
| **Command line** | Quick connect, `dvsynq`, start options and script functions |
| **Troubleshooting**, **User guide** | The guide with an index, offline |

![Tips and tricks, many with a button to try them](images/help-tips.webp)

![Searching all tabs for "tunnel"](images/help-search.webp)

## Next steps

- [Set up your sessions](sessions.md)
- [Get the right command from what is on the screen](devops-tools.md)
- [Work with several hosts](terminal.md#send-one-command-to-several-hosts)
- [Connect an AI provider](ai-providers.md)
