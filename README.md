<div align="center">
  <img src="assets/dvsynq.png" width="80" alt="DVSynq AI logo">
  <h1>DVSynq AI</h1>
  <p><strong>SSH, file transfer, Kubernetes and a careful AI assistant in one Windows terminal.</strong></p>
  <p>
    <a href="https://github.com/dheer629/DVSynq/releases/latest">Download</a> ·
    <a href="docs/getting-started.md">Get started</a> ·
    <a href="docs/README.md">Documentation</a> ·
    <a href="CHANGELOG.md">Changelog</a>
  </p>
  <p>
    <a href="https://github.com/dheer629/DVSynq/actions/workflows/ci.yml"><img alt="Build status" src="https://github.com/dheer629/DVSynq/actions/workflows/ci.yml/badge.svg?branch=main"></a>
    <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-37465f"></a>
    <img alt="Windows x64" src="https://img.shields.io/badge/Windows-x64-00676e">
  </p>
</div>

![A failing pod in the terminal, and Brain's answer with the evidence it found](docs/images/brain-answer.webp)

DVSynq AI is a terminal for people who run servers. It imports your PuTTY and SuperPuTTY sessions, opens them with their tunnels, and adds the tools you usually need a second program for. The built-in assistant, **Brain**, can investigate a problem in your terminal. It shows every command first and waits for your approval.

The window shows sessions, terminals and [one box that finds everything](#one-box-instead-of-many-buttons). The rest appears when you need it. You can use everything except Brain without an AI account. **AI on** in the status bar [turns all AI off](docs/brain.md#turn-ai-off).

## What you can do

| | |
|---|---|
| **[Connect](docs/sessions.md)** | SSH, Telnet, serial and local shells. Import from PuTTY, SuperPuTTY, MobaXterm, SecureCRT and OpenSSH. PuTTY `.ppk` and AWS `.pem` keys work without conversion. |
| **[Work in many terminals](docs/terminal.md)** | Tabs, grids and splits. Run one command on several hosts and see the differences side by side. Search all tabs at once. Take screenshots of one or all terminals. |
| **[Tunnel](docs/tunnels.md)** | Local, remote and SOCKS forwards. Sessions that depend on another session's tunnel open it first. Every forward can be tested. |
| **[Transfer files](docs/file-transfer.md)** | Two-pane SFTP and SCP with drag and drop, a queue and a remote editor. |
| **[Check clusters and hosts](docs/kubernetes-and-monitoring.md)** | Health sweep, the blocker that holds Flux or Helm up, certificates, logs and events. CPU, memory and disk of every open host. |
| **[Work faster on the command line](docs/devops-tools.md)** | 160 DevOps commands, filled in from what is on the screen, and a command builder. Ctrl+click a pod, address or file for the right command. Any output as a table or JSON tree. A question before a dangerous command on production. |
| **[Ask Brain](docs/brain.md)** | Investigate, explain and document. Works with 16 providers, your company's AI gateway or a model on your own PC. |
| **[Keep what you learn](docs/knowledge-and-documents.md)** | Search your runbooks locally, and turn work into procedures and cheat sheets. [Check a procedure](docs/knowledge-and-documents.md#check-a-procedure-before-the-change) for missing rollback, blanks and unsafe commands before the change. |

## One switch: Normal or DevOps

| Normal | DevOps |
|---|---|
| ![Normal mode: thin tabs with the names of the sessions, and the terminal](docs/images/normal-mode.webp) | ![DevOps mode: Kubernetes context, a running and a failed command on the tabs, and the info line](docs/images/devops-mode.webp) |
| A plain terminal, as in PuTTY | Kubernetes context, running and failed commands, errors, tunnels and times |

Click the switch at the top or press **Ctrl+Shift+F12**. [What each mode shows](docs/personalize.md#devops-mode-and-normal-mode)

## One box instead of many buttons

![The box at the top with commands, actions and documents for "pod logs"](docs/images/box.webp)

Press **Ctrl+Shift+P** and type a host, a command or what you want to do.

| You type or press | You get |
|---|---|
| `lw1` | The session `lon-web-01`, by its first letters |
| `kuberntes` | Kubernetes. Typing mistakes are no problem |
| `pod logs` | The command, filled in from your screen, with a colour for its risk |
| `scrollback` | This one setting, in the settings window |
| `London` | The sessions of this folder, and what you can do with all of them |
| **→** | What else you can do with a result |
| `@`, `/` or `>` first | Only hosts, only commands, or only features and settings |

- **It learns.** What you use often comes first. The list stays on your PC, and `forget` empties it.
- **It tells you first.** The last line shows the whole command and the terminal it goes to.
- **It never runs a command on a server by itself.** You press Enter in the terminal.

| | |
|---|---|
| ![A typing mistake still finds Kubernetes](docs/images/box-typo.webp) | ![Right arrow on a session: settings, tunnels, copy as an ssh command](docs/images/box-more.webp) |
| A typing mistake still finds it | **→** shows what else you can do |

[All it can do](docs/getting-started.md#the-box-at-the-top)

## Know when it happened

![A deployment with the time of each line in the margin](docs/images/line-times.webp)

Each line of a terminal can show when it was finished, also lines that are already there. For a command that is the moment you pressed Enter. Show milliseconds, the date, UTC, or the seconds since the line before, to see where a script was waiting. Session logs have the same times. [Times and logs](docs/terminal.md#times-beside-the-lines)

## You approve every command

![Approval card: the command, where it runs, what it does, why it is needed and each step](docs/images/brain-card.webp)

- **What it does** and **why it is needed** come from the AI. **Step by step** is worked out by DVSynq from the command itself, without AI, so you can check one against the other.
- A task stays on the tab you started it from. Brain asks before it uses another one, and production tabs carry a red label.
- Copy the command with its summary to have it checked by a colleague, or save it to your Downloads folder.

[How approval works](docs/brain.md#approve-or-reject-a-command) · [Security and privacy](SECURITY.md)

## Your sessions survive a bad day

![After a power cut: the list of sessions was damaged, and DVSynq uses its own copy](docs/images/restored-copy.webp)

- DVSynq keeps its own copies of sessions, settings and passwords, and uses them by itself when a file is damaged. [Damaged files](docs/files-and-settings.md#damaged-files)
- Passwords and keys are encrypted for your Windows account. A dangerous command on production waits for your answer.
- A release is published only when every test has passed, with the same files that were tested. [How a release is built](SECURITY.md#how-a-release-is-built)

## Install

1. Download `DVSynq-Setup-<version>.exe` or the portable ZIP from the [latest release](https://github.com/dheer629/DVSynq/releases/latest). Setup needs no administrator rights.
2. Compare the file with `SHA256SUMS.txt` from the same release:

   ```powershell
   Get-FileHash .\DVSynq-Setup-1.18.0.exe -Algorithm SHA256
   ```

3. Start DVSynq, type `user@host` in the box at the top and press Enter.

The builds are not code-signed, so Windows may show a SmartScreen warning. **Help → Is there a newer version?** asks GitHub when you click it, never by itself. [Getting started](docs/getting-started.md) covers installation, upgrades and the first session.

## See more

| | |
|---|---|
| ![The same file on three hosts, differences highlighted](docs/images/multi-run.webp) | ![Local and remote folders with an upload in the queue](docs/images/transfer.webp) |
| One command on three hosts, differences highlighted | Two-pane file transfer |
| ![The command library, filled in from the pods on the screen](docs/images/command-deck.webp) | ![Commands for a failing pod after Ctrl and click](docs/images/ctrl-click.webp) |
| 160 commands, filled in from the screen | Ctrl+click a pod for its commands |
| ![Kubernetes health sweep next to the terminal](docs/images/kube-health.webp) | ![The same workspace in the light theme](docs/images/theme-light.webp) |
| Kubernetes health sweep | Light theme, one of 23 |

[All 125 screenshots on one page](docs/screenshots.md). They show the current version with an invented demo company. Cluster data and AI answers are samples.

## Tested

The [test report](docs/test-report/README.md) lists every feature and each of the 505 test cases, with steps, checked results and pictures. [Check with real data](docs/real-data-check.md) has the results with real outputs, logs and commands. [Performance](docs/performance.md) has the measurements. To check DVSynq on your own PC, use the [validation kit](docs/testing.md#on-your-own-windows-pc) beside each release.

## Command line

The installer can add `dvsynq` to your PATH:

```powershell
dvsynq connect web-01
dvsynq kube web-01 -n shop
dvsynq monitor web-01 web-02 --watch 30
dvsynq ask "Why are my pods restarting?" --session web-01
```

[Command-line reference](docs/command-line.md)

## Contribute

[CONTRIBUTING.md](CONTRIBUTING.md) explains how to build, test and release. Report a problem in [Issues](https://github.com/dheer629/DVSynq/issues), and a vulnerability as described in [SECURITY.md](SECURITY.md).

DVSynq AI is available under the [MIT license](LICENSE). Created by [Dheeraj Vishwakarma](https://www.linkedin.com/in/dheeraj-vishwakarma-61350918).
