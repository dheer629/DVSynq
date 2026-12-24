<div align="center">
  <img src="assets/dvsynq.png" width="88" alt="DVSynq AI logo">
  <h1>DVSynq AI</h1>
  <p><strong>One Windows workspace for SSH, file transfers and Kubernetes.</strong></p>
  <p>Compare host output side by side, follow a failing pod into its logs<br>and review each AI shell command before it runs in your terminal.</p>
  <p>
    <a href="https://github.com/dheer629/DVSynq/releases/latest"><img alt="Version 1.1.38" src="https://img.shields.io/badge/release-1.1.38-00676e"></a>
    <a href="https://github.com/dheer629/DVSynq/actions/workflows/ci.yml"><img alt="Build and integration tests" src="https://github.com/dheer629/DVSynq/actions/workflows/ci.yml/badge.svg?branch=main"></a>
    <a href="https://github.com/dheer629/DVSynq/actions/workflows/gui.yml"><img alt="Windows launch check" src="https://github.com/dheer629/DVSynq/actions/workflows/gui.yml/badge.svg?branch=main"></a>
    <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-37465f"></a>
  </p>
  <p><strong><a href="https://github.com/dheer629/DVSynq/releases/latest">Install for Windows x64</a></strong> &nbsp; · &nbsp; <a href="https://github.com/dheer629/DVSynq/releases/latest">Portable ZIP</a> &nbsp; · &nbsp; <a href="docs/USER_GUIDE.md">Read the guide</a> &nbsp; · &nbsp; <a href="https://github.com/dheer629/DVSynq/raw/refs/heads/main/docs/releases/DVSynq-User-Guide-1.1.38.pdf">Download PDF</a> &nbsp; · &nbsp; <a href="https://github.com/dheer629/DVSynq/raw/refs/heads/main/docs/releases/DVSynq-User-Guide-1.1.38.zip">Offline guide</a></p>
</div>

<p align="center"><a href="#start-with-one-terminal">Quick start</a> · <a href="#choose-a-workflow">Features</a> · <a href="docs/GALLERY.md">Screenshots</a> · <a href="#connect-an-ai-provider">AI setup</a> · <a href="#keyboard-shortcuts">Shortcuts</a> · <a href="#release-validation">Validation</a></p>

[![DVSynq workspace with multiple lab terminals and docked file panes](docs/images/handbook/workspace.png)](docs/images/handbook/workspace.png)

*Windows x64 · v1.1.38 · The workspace above uses test sessions. You can start with a local shell and no AI account.*

> **Release status** · Downloads above are the unsigned 1.1.38 build, published automatically when every CI check passes. Compare each file with `SHA256SUMS.txt`. Review [Windows release qualification](docs/PRODUCTION.md) before enterprise deployment.

### Preview the 1.1.30 workspace

[![Three local terminals with Billing in focus and new output on Gateway](docs/images/terminal-focus.png)](docs/images/terminal-focus.png)

**Billing** is the current terminal. **Gateway** has new output and is the only checked command recipient. Press **Ctrl+Shift+Space** to find a terminal by name, host or status. [How tab selection works](docs/USER_GUIDE.md#4-work-with-terminal-tabs)

### New in 1.1.38

| | |
|---|---|
| [![Typing a new instruction while an approval waits](docs/images/1.1.38/type-during-approval.jpg)](docs/images/1.1.38/type-during-approval.jpg) | [![Queued messages above the message box](docs/images/1.1.38/queue.jpg)](docs/images/1.1.38/queue.jpg) |
| **Keep talking while Brain works.** Type at any time, also while an approval waits. **Send now** changes course in the same task. | **Queue the next steps.** Edit, reorder, remove or send them now. Stop pauses the queue. [How it works](docs/USER_GUIDE.md#keep-talking-while-brain-works) |
| [![Approval card with read-only approval for the task](docs/images/1.1.38/approve-read-only.jpg)](docs/images/1.1.38/approve-read-only.jpg) | [![Edited message with two versions](docs/images/1.1.38/edit-versions.jpg)](docs/images/1.1.38/edit-versions.jpg) |
| **Fewer clicks, same control.** Approve read-only commands for one task, or reject with a note. Changes always ask. | **Edit any message.** The earlier branch is kept as a version. Conversations can be searched, renamed and starred. |

[![Approval card with what the command does, why it is needed and each step](docs/images/1.1.38/command-summary.jpg)](docs/images/1.1.38/command-summary.jpg)

**Every command explains itself.** What it does and why, from the AI, plus a step-by-step reading that DVSynq makes without AI. Copy the command with its summary, or save it or the whole chat to Downloads.

**Current tab first.** A task stays on the tab you sent it from, and Brain asks before it uses another one. [See the card](docs/images/1.1.38/other-tab.jpg)

### New in 1.1.34 to 1.1.37

| | |
|---|---|
| [![Imported PuTTY session with a .ppk key on a key-only server](docs/images/1.1.37/ec2-ppk-connected.jpg)](docs/images/1.1.37/ec2-ppk-connected.jpg) | [![Import key fills in the EC2 .pem](docs/images/1.1.37/import-key.jpg)](docs/images/1.1.37/import-key.jpg) |
| **PuTTY .ppk keys.** v3 and v2, RSA, Ed25519 and ECDSA, with or without a passphrase. | **AWS EC2 ready.** Import key… takes the key pair's `.pem` or a `.ppk`. [Guide](docs/USER_GUIDE.md#keys-for-cloud-servers-such-as-aws-ec2) |
| [![Browser sign-in for a company AI API](docs/images/1.1.36/company-sso-form.jpg)](docs/images/1.1.36/company-sso-form.jpg) | [![Find local AI](docs/images/1.1.35/find-local-ai.jpg)](docs/images/1.1.35/find-local-ai.jpg) |
| **Company sign-in for AI.** OAuth 2.0 / OpenID Connect in the browser, or a token from a command. | **Custom and local AI.** Any compatible API, and AI servers found on this PC. [Guide](docs/USER_GUIDE.md#add-a-custom-api-or-locally-running-ai) |
| [![New cheat sheet window](docs/images/1.1.34/cheatsheet-dialog.jpg)](docs/images/1.1.34/cheatsheet-dialog.jpg) | [![Printable two-column HTML cheat sheet](docs/images/1.1.34/cheatsheet-html.jpg)](docs/images/1.1.34/cheatsheet-html.jpg) |
| **User cheat sheets.** Tools → New cheat sheet, or ask the Brain. One command per line with what it does. | **Print or share.** Markdown, Notepad++ TXT, two-column HTML and PDF. A copy is filed in the local RAG folder `kb\Cheatsheets`, as MOPs are in `kb\MOP`. [How it works](docs/USER_GUIDE.md#make-a-user-cheat-sheet) |

### New in 1.1.30

Captured from the [22 December end-to-end run](docs/validation/1.1.30/DVSYNQ-E2E.md) on real SSH servers.

| | |
|---|---|
| [![AI command waiting for approval in the target terminal](docs/images/1.1.30/approval.jpg)](docs/images/1.1.30/approval.jpg) | [![Command bar showing its recipients before sending](docs/images/1.1.30/recipients.jpg)](docs/images/1.1.30/recipients.jpg) |
| **Review before it runs.** The AI's command, reason and target terminal are shown; nothing runs until you approve. | **See who receives it.** The command bar lists its recipients and keeps the command if none is connected. |
| [![Check tunnels: proxy and each forward tested through the server](docs/images/1.1.30/check-tunnels.jpg)](docs/images/1.1.30/check-tunnels.jpg) | [![Current tab and a background tab with new output](docs/images/1.1.30/current.jpg)](docs/images/1.1.30/current.jpg) |
| **Check tunnels.** Every forward is tested through the server, from the tab menu or **Ctrl+Shift+U**. | **Know where you are.** The current tab, checked recipients and unseen output are marked. |

## Start with one terminal

1. **Install or unzip.** From the [Windows release](https://github.com/dheer629/DVSynq/releases/latest), download Setup or the portable ZIP and `SHA256SUMS.txt`. Compare the file hash with its entry before running Setup or extracting the ZIP. [Installation and upgrade instructions](docs/USER_GUIDE.md#1-install-and-upgrade)
2. **Open a shell.** Press **Ctrl+T**, enter `local://` and connect. Run `hostname`. The result should be your workstation name.
3. **Try the controls.** Press **Ctrl+F** to find that name. Use **+** and **−** to resize the output. Press **Ctrl+N** when you are ready to save an SSH session.

<details>
<summary>Verify the Windows download in PowerShell</summary>

Run the matching command in the download directory. Compare the entire SHA-256 value. Stop if the values differ.

```powershell
Get-FileHash .\DVSynq-Setup-1.1.38.exe -Algorithm SHA256
Get-FileHash .\DVSynq-Windows-1.1.38.zip -Algorithm SHA256
```

</details>

## Choose a workflow

| I want to… | Start here |
|---|---|
| Move my existing sessions | [Connect](docs/USER_GUIDE.md#3-connect-and-import-sessions) · [PuTTY, SuperPuTTY, MobaXterm, SecureCRT and OpenSSH imports](docs/USER_GUIDE.md#import) · [Vault](docs/USER_GUIDE.md#14-manage-credentials-in-vault) |
| Manage several shells | [Tabs and grids](docs/USER_GUIDE.md#4-work-with-terminal-tabs) · [Target selection](docs/USER_GUIDE.md#identify-and-select-targets) · [Type and Collect](docs/USER_GUIDE.md#send-or-collect-a-command) · [Compare sites](docs/USER_GUIDE.md#compare-two-sites) |
| Read and search output | [Fonts and zoom](docs/USER_GUIDE.md#read-and-format-terminal-output) · [Page view](docs/USER_GUIDE.md#read-a-terminal-snapshot) · [Find and Replace](docs/USER_GUIDE.md#5-find-and-replace-text) · [Filters and bookmarks](docs/USER_GUIDE.md#filter-bookmark-and-transform) · [Text tools](docs/USER_GUIDE.md#clean-text-in-the-workbench) |
| Work with files | [SFTP and SCP](docs/USER_GUIDE.md#6-transfer-files) · [Queue](docs/USER_GUIDE.md#check-the-queue-and-protocol) · [Remote editor](docs/USER_GUIDE.md#edit-a-remote-text-file) · [Logs](docs/USER_GUIDE.md#record-and-review-session-logs) |
| Diagnose connectivity | [Port forwarding](docs/USER_GUIDE.md#choose-a-forwarding-direction) · [Tunnel Doctor](docs/USER_GUIDE.md#7-ssh-tunnels-and-tunnel-doctor) · [DNS](docs/USER_GUIDE.md#check-name-resolution) · [Token claims](docs/USER_GUIDE.md#inspect-token-claims-locally) |
| Investigate an incident | [Kubernetes](docs/USER_GUIDE.md#8-kubernetes-health-checks) · [Pulse](docs/USER_GUIDE.md#9-monitor-hosts-with-pulse) · [Insight](docs/USER_GUIDE.md#11-diagnose-with-insight) · [Safe diagnosis](docs/USER_GUIDE.md#safe-diagnosis) · [Handover](docs/USER_GUIDE.md#turn-evidence-into-a-handover) |
| Ask AI for help | [Brain setup](docs/USER_GUIDE.md#10-set-up-dvsynq-brain) · [Spelling](docs/USER_GUIDE.md#ask-a-question-and-check-spelling) · [Attachments](docs/USER_GUIDE.md#attach-evidence-to-a-conversation) · [Command approval](docs/USER_GUIDE.md#review-every-ai-shell-command) |
| Turn evidence into a procedure | [Memory](docs/USER_GUIDE.md#12-search-local-knowledge) · [OCR](docs/USER_GUIDE.md#verify-an-ocr-result) · [History](docs/USER_GUIDE.md#reuse-previous-commands) · [Flow and scripts](docs/USER_GUIDE.md#13-automate-with-flow) · [MOP exports](docs/USER_GUIDE.md#15-write-a-method-of-procedure) · [Cheat sheets](docs/USER_GUIDE.md#make-a-user-cheat-sheet) |
| Customize or migrate | [Layouts](docs/USER_GUIDE.md#16-arrange-your-workspace) · [Themes](docs/USER_GUIDE.md#17-themes-and-accessibility) · [Backup](docs/USER_GUIDE.md#back-up-settings) · [Restore](docs/USER_GUIDE.md#restore-on-another-pc) · [Storage paths](docs/USER_GUIDE.md#19-configuration-and-storage) |

**Reference** &nbsp; [Illustrated guide](docs/USER_GUIDE.md) · [Feature gallery: 182 scenarios, 250 screenshots](docs/GALLERY.md) · [Screenshot index](docs/SCREENSHOTS.md) · [CLI](docs/USER_GUIDE.md#18-command-line-reference) · [All shortcuts](docs/USER_GUIDE.md#20-windows-keyboard-shortcuts) · [Troubleshooting](docs/USER_GUIDE.md#21-troubleshooting) · [Change history](CHANGELOG.md)

## Inside the workspace

### Compare hosts before you act

Select the intended tabs, verify their names, then choose **Type** for interactive input or **Collect** for parallel SSH results. Compare the exit codes before reading highlighted differences. Check the current terminal and at least one other terminal, then confirm the MultiExec recipients. In RC2, switching active tabs or changing the selection stops mirroring. Verify the receiving host and tab ID before replaying history or pasting commands. **Keep MultiExec off before entering credentials.** The older 1.1.29 download can broadcast to all connected tabs with an empty selection.

| [Identify and select targets](docs/USER_GUIDE.md#identify-and-select-targets) | [Compare two sites](docs/USER_GUIDE.md#compare-two-sites) |
|---|---|
| [![The selected tab group and the command target controls.](docs/images/1.1.31/features/S09a_multiexec.jpg)](docs/images/1.1.31/features/S09a_multiexec.jpg) | [![Illustrative lab values highlight a difference in file mediation status.](docs/images/handbook/comparison.png)](docs/images/handbook/comparison.png) |
| Check the selected count and colored target markers. | Filter identical rows and inspect an unexpected result in its original tab. |

| [Transfer files](docs/USER_GUIDE.md#6-transfer-files) | [Kubernetes health checks](docs/USER_GUIDE.md#8-kubernetes-health-checks) |
|---|---|
| [![Transfer shows local and remote folders alongside the transfer queue.](docs/images/1.1.31/dvsynq/S37_DVSynq_Transfer__WinSCP_style_dual_pane___Local_.jpg)](docs/images/1.1.31/dvsynq/S37_DVSynq_Transfer__WinSCP_style_dual_pane___Local_.jpg) | [![Kube runs checks through the active session.](docs/images/1.1.23/kube.jpg)](docs/images/1.1.23/kube.jpg) |
| Verify both paths and the transfer direction before copying. | Check the context and namespace before opening events or previous logs. |

## Sessions and tunnels the PuTTY way

Import your PuTTY, SuperPuTTY, MobaXterm, SecureCRT or OpenSSH sessions, including dynamic `-D` forwards and `user@host` hosts. Right-click any session or tab for **Change Settings…**: PuTTY's category tree with every page, the Saved Sessions list, and **Apply** on an open tab. A session that uses another session's tunnel, such as a site behind a gateway's SOCKS port, connects the gateway first.

| [Find sessions in the tree](docs/USER_GUIDE.md#find-sessions-in-the-tree) | [Change Settings](docs/USER_GUIDE.md#configure-a-connection) |
|---|---|
| [![Hover card with host, user, proxy and the session that provides it](docs/images/1.1.31/guide/tree-hover.jpg)](docs/images/1.1.31/guide/tree-hover.jpg) | [![Proxy page with Test proxy now and Connect this session first](docs/images/1.1.31/guide/settings-proxy.jpg)](docs/images/1.1.31/guide/settings-proxy.jpg) |
| Folders start collapsed. Hover a session for its address and details; a green bar marks sessions open now. | **Test proxy now** and **Connect this session first** for sessions that ride on another session's tunnel. |
| [![Opening the dependent session connects its gateway first](docs/images/1.1.31/guide/interdependent.jpg)](docs/images/1.1.31/guide/interdependent.jpg) | [![Check tunnels flags a forward the server cannot reach](docs/images/1.1.31/guide/check-tunnels-gateway.jpg)](docs/images/1.1.31/guide/check-tunnels-gateway.jpg) |
| The terminal says which session it is waiting for, then connects through its tunnel. | **Check tunnels** (**Ctrl+Shift+U**) tests every forward through the server and shows its reason for a failure. |

[Interdependent sessions](docs/USER_GUIDE.md#sessions-that-depend-on-another-sessions-tunnel) · [All Change Settings pages](docs/GALLERY.md#session-tree-change-settings-and-views)

## Format all terminals together

Use **− / +** or type a size above the terminal. Select **Sans serif**, Arial, Calibri, Aptos or a fixed-width font. Each change applies to earlier output and new lines across every tab. Open **Format** to adjust spacing, colours and saved defaults.

| Live terminal | Page view |
|---|---|
| [![Global formatting controls with sans-serif text and spacing options](docs/images/1.1.31/features/S03a_format_bar_styled.jpg)](docs/images/1.1.31/features/S03a_format_bar_styled.jpg) | [![Document view with Arial applied to previous terminal output](docs/images/1.1.31/features/S04a_page_view.jpg)](docs/images/1.1.31/features/S04a_page_view.jpg) |
| **Ctrl+mouse wheel** zooms all tabs. **Ctrl+0** restores each session’s size. | Read selected output or a snapshot of up to 5,000 rows. Font changes also update live terminals. |

[Formatting and reset guide](docs/USER_GUIDE.md#read-and-format-terminal-output)

## Safe incident diagnosis

Open **AI → Safe diagnosis** to investigate pasted logs or a snapshot of one terminal. Review local signals before deciding whether to share the masked evidence with your selected model. This mode has no shell access, agent tools or automatic fixes.

| Review locally | Check the hypothesis |
|---|---|
| [![Masked evidence with local memory and restart signals](docs/images/1.1.31/features/S12a_safe_diagnosis.jpg)](docs/images/1.1.31/features/S12a_safe_diagnosis.jpg) | [![Example assessment with line references and alternative explanations](docs/images/1.1.27/findings.jpg)](docs/images/1.1.27/findings.jpg) |
| Inspect the numbered lines and remove confidential details before approval. | Follow each citation to the evidence. Review gaps and alternatives before planning recovery. |

[Walk through the example](docs/USER_GUIDE.md#safe-diagnosis) · Sample logs and a simulated AI reply are shown above.

### See exactly what ran

| [Check a proposal before approval](docs/USER_GUIDE.md#check-a-proposal-before-approval) | [Read a Kubernetes CLI result](docs/USER_GUIDE.md#read-a-kubernetes-cli-result) |
|---|---|
| [![The lab approval card for pwd shows the command and target before execution.](docs/images/1.1.31/features/S10a_approval.jpg)](docs/images/1.1.31/features/S10a_approval.jpg) | [![The test console shows the fallback notice, actual log command and refused database connection.](docs/images/handbook/kubecli.png)](docs/images/handbook/kubecli.png) |
| Brain shows the command, reason and target terminal; it runs only after you approve, in every mode. | A successful log retrieval can still show an application failure. Read the fallback notice before citing the log. |

## Connect an AI provider

Choose **Settings → AI agent → Provider**. After authorization, verify the model, choose **Test connection** and **Save**. [Browser setup with screenshots](docs/BROWSER_SIGN_IN.md) · [All 16 provider settings](docs/USER_GUIDE.md#provider-and-credential-reference)

| Provider | Browser options |
|---|---|
| OpenRouter | Authorize in the browser to save an OpenRouter key. |
| OpenAI | Continue with ChatGPT for eligible plan usage, or enter an API key. |
| Gemini | Load a Google Desktop OAuth client JSON and sign in with Google. |
| Azure OpenAI | Use a registered Microsoft Entra desktop app, resource URL and deployment name. |
| Other hosted providers | Open the provider portal to create a key. Switching to OpenRouter is a separate service choice. |
| Ollama, LM Studio and custom endpoints | Use your own server and its authentication requirements. |
| Custom APIs and locally running AI | **+ Add custom API** for company gateways and other clouds, with an API key, company browser sign-in (SSO) or a token from a command; **🖥 Find local AI** for Ollama, LM Studio, llama.cpp, vLLM, Jan and more. [Guide](docs/USER_GUIDE.md#add-a-custom-api-or-locally-running-ai) |

- **AI shell commands** require approval in every mode and run in the approved terminals. Manual broadcasts, file actions and background checks have separate controls. Disable MultiExec before entering credentials.
- **Data handling** · Windows protects saved credentials with DPAPI. Review prompts, attached files, retrieved documents and terminal output before sending them to a hosted model. Check logs and reports before sharing.

## Keyboard shortcuts

| Find and edit | Action | Navigate | Action |
|---|---|---|---|
| Ctrl+F / Ctrl+H | Find / replace in a copy of output | Ctrl+Tab / Ctrl+Shift+Tab | Next / previous tab |
| F3 / Shift+F3 | Next / previous match | Ctrl+1–8 / Ctrl+9 | Numbered / last tab |
| Ctrl+Shift+H | Search all tabs | Ctrl+Shift+G | Toggle grid |
| F4 / Shift+F4 | Next / previous result | Ctrl+Shift+P | Command palette |
| Ctrl+plus / minus / 0 | Zoom in / out / reset | Ctrl+/ | [Search shortcuts](docs/USER_GUIDE.md#20-windows-keyboard-shortcuts) |

**Ctrl+C** copies a selection or interrupts the foreground command when nothing is selected. Use **Edit → Pass Ctrl keys to shell** for terminal editors.

## Use the command line

Open a new PowerShell window after installation. Replace the sample session names and namespace with your own.

```powershell
dvsynq version
dvsynq sessions --json
dvsynq connect ALPHA9
dvsynq kube ALPHA9 -n prod-demo
dvsynq monitor ALPHA9 BRAVO9 --watch 30
```

[CLI examples](docs/USER_GUIDE.md#18-command-line-reference) · [Data folder](docs/USER_GUIDE.md#19-configuration-and-storage) · [Troubleshooting](docs/USER_GUIDE.md#21-troubleshooting)

## Release validation

**v1.1.37** · All eight end-to-end suites passed on real SSH servers: [201 scenarios and 829 checks](docs/validation/1.1.37/DVSYNQ-E2E.md), including the new tunnelling matrix (-L/-R/-D with 32 MB integrity and 30 parallel connections, a site behind a gateway's SOCKS tunnel, HTTP proxy, jump host, .ppk key-only server, reconnect) and 189 unit tests.

**v1.1.31** · On GitHub CI all seven end-to-end suites passed: [182 scenarios and 747 checks](docs/validation/1.1.31/DVSYNQ-E2E.md), with Kubernetes on a real kind cluster and no browser page errors, plus 32 of 33 live-model cases in the latest run (the failure is a model judgement error, explained in the record). Every scenario's screenshots are in the [feature gallery](docs/GALLERY.md).

[CI runs](https://github.com/dheer629/DVSynq/actions/workflows/ci.yml) · [1.1.30 record](docs/validation/1.1.30/DVSYNQ-E2E.md) [Windows launch check](https://github.com/dheer629/DVSynq/actions/workflows/gui.yml) · [Verify your installation](docs/USER_GUIDE.md#22-release-verification)

The guide uses lab sessions and simulated responses. Verify sign-in and model access with your own account. If a previous provider is unavailable after upgrading, choose a supported provider and test the connection before sending any data.

[Archived v1.1.26 scenario gallery](docs/validation/1.1.26/README.md) · [Release notes](docs/releases/v1.1.38.md)

## Build and verify

For a Windows build with bundled Python, extract the [BuildKit](https://github.com/dheer629/DVSynq/releases/latest) and run `Build_EXE.bat`. For development from a checkout, use Python 3.12 in a virtual environment.

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q tests
python -m dvsynq --selftest
python -m dvsynq --browser
```

[Build results](https://github.com/dheer629/DVSynq/actions) · [Release assets](https://github.com/dheer629/DVSynq/releases) · [Report an issue](https://github.com/dheer629/DVSynq/issues/new) · [License](LICENSE)

Created by **[Dheeraj Vishwakarma](https://www.linkedin.com/in/dheeraj-vishwakarma-61350918)**.
