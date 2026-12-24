> **Historical gallery** · For v1.1.29, see the [illustrated user guide](USER_GUIDE.md).

# DVSynq AI - screenshot gallery

Every screenshot below was taken by the automated end-to-end tests of **DVSynq AI 1.1.1** against real OpenSSH hosts, a real Kubernetes (kind) cluster
and a live AI model. Site, cluster, namespace and user names are generic test names (ALPHA, BRAVO, CHARLIE, DELTA, PROD, opsuser).
Each caption is the test step it belongs to. Evidence cards show the recorded checks for steps that have no UI; console-output cards show real `dvsynq` CLI runs.

For how to use each feature, see the [User guide](USER_GUIDE.md).

## Contents

- [DVSynq AI brand, product modules, tab colours, multi-tab mode and the dvsynq CLI](#01-dvsynq-brand-modules-cli) - 48 screenshots
- [Live AI model (DVSynq Brain) on real hosts and a real Kubernetes cluster](#02-live-ai-model) - 41 screenshots
- [Terminal, sessions, tunnels, tools, workspace and themes](#03-terminal-sessions-workspace) - 82 screenshots
- [AI helpers, approval modes and providers](#04-ai-helpers) - 21 screenshots
- [PuTTY / SuperPuTTY import and SSH tunnels](#05-import-and-tunnels) - 13 screenshots
- [DVSynq Memory: local knowledge base (RAG)](#06-memory-knowledge-base) - 17 screenshots
- [Notepad++ files and images (local OCR)](#07-notepadpp-files-and-ocr) - 28 screenshots

**249 screenshots in total.**

<a id="01-dvsynq-brand-modules-cli"></a>
## DVSynq AI brand, product modules, tab colours, multi-tab mode and the dvsynq CLI

### Tab colour picker - swatches, custom, Auto, none

![Tab colour picker - swatches, custom, Auto, none](screenshots/01-dvsynq-brand-modules-cli/m_colour-tab-colour-picker-swatches-custom-auto-none.jpg)

### Multi-tab mode - dangerous command needs confirmation with impact

![Multi-tab mode - dangerous command needs confirmation with impact](screenshots/01-dvsynq-brand-modules-cli/m_danger-multi-tab-mode-dangerous-command-needs-confirmation-with-impact.jpg)

### Brand: home screen (DVSynq AI logo, tagline, 10 modules, developer)

![Brand: home screen (DVSynq AI logo, tagline, 10 modules, developer)](screenshots/01-dvsynq-brand-modules-cli/s01-brand-home-screen-dvsynq-ai-logo-tagline-10-modules-developer.jpg)

### Brand: toolbar + status bar, LinkedIn buttons open the developer profile

![Brand: toolbar + status bar, LinkedIn buttons open the developer profile](screenshots/01-dvsynq-brand-modules-cli/s02-brand-toolbar-status-bar-linkedin-buttons-open-the-developer-profile.jpg)

### Brand: About dialog - product ecosystem table + identity + LinkedIn

![Brand: About dialog - product ecosystem table + identity + LinkedIn](screenshots/01-dvsynq-brand-modules-cli/s03-brand-about-dialog-product-ecosystem-table-identity-linkedin.jpg)

### Brand: ecosystem rows open their module; module names on every panel

![Brand: ecosystem rows open their module; module names on every panel](screenshots/01-dvsynq-brand-modules-cli/s04-brand-ecosystem-rows-open-their-module-module-names-on-every-panel.jpg)

### Brand: theme (Midnight Black, Electric Cyan, Neon Violet)

![Brand: theme (Midnight Black, Electric Cyan, Neon Violet)](screenshots/01-dvsynq-brand-modules-cli/s05-brand-theme-midnight-black-electric-cyan-neon-violet.jpg)

### Migration: DheerTerm data -> DVSynq (sessions, settings, KB) on first start (evidence card)

![Migration: DheerTerm data -> DVSynq (sessions, settings, KB) on first start (evidence card)](screenshots/01-dvsynq-brand-modules-cli/s06-migration-dheerterm-data-dvsynq-sessions-settings-kb-on-first-start-evidence-car.jpg)

### Configuration dvsynq.yaml + local database dvsynq.db (evidence card)

![Configuration dvsynq.yaml + local database dvsynq.db (evidence card)](screenshots/01-dvsynq-brand-modules-cli/s07-configuration-dvsynq-yaml-local-database-dvsynq-db-evidence-card.jpg)

### DVSynq Connect: sessions by folder, open ALPHA9 over SSH

![DVSynq Connect: sessions by folder, open ALPHA9 over SSH](screenshots/01-dvsynq-brand-modules-cli/s08-dvsynq-connect-sessions-by-folder-open-alpha9-over-ssh.jpg)

### DVSynq Transfer: SFTP upload + download (byte-identical)

![DVSynq Transfer: SFTP upload + download (byte-identical)](screenshots/01-dvsynq-brand-modules-cli/s09-dvsynq-transfer-sftp-upload-download-byte-identical.jpg)

### DVSynq Transfer: SCP mode - list, upload, download, mkdir, move, edit, delete

![DVSynq Transfer: SCP mode - list, upload, download, mkdir, move, edit, delete](screenshots/01-dvsynq-brand-modules-cli/s10-dvsynq-transfer-scp-mode-list-upload-download-mkdir-move-edit-delete.jpg)

### DVSynq Transfer: host without SFTP subsystem -> automatic SCP fallback

![DVSynq Transfer: host without SFTP subsystem -> automatic SCP fallback](screenshots/01-dvsynq-brand-modules-cli/s11-dvsynq-transfer-host-without-sftp-subsystem-automatic-scp-fallback.jpg)

### DVSynq Kube: health sweep + pods (real kind cluster)

![DVSynq Kube: health sweep + pods (real kind cluster)](screenshots/01-dvsynq-brand-modules-cli/s12-dvsynq-kube-health-sweep-pods-real-kind-cluster.jpg)

### DVSynq Kube: previous logs of the crash-looping pod (root cause)

![DVSynq Kube: previous logs of the crash-looping pod (root cause)](screenshots/01-dvsynq-brand-modules-cli/s13-dvsynq-kube-previous-logs-of-the-crash-looping-pod-root-cause.jpg)

### DVSynq Kube: changing actions are typed for review, never run; injection refused

![DVSynq Kube: changing actions are typed for review, never run; injection refused](screenshots/01-dvsynq-brand-modules-cli/s14-dvsynq-kube-changing-actions-are-typed-for-review-never-run-injection-refused.jpg)

### DVSynq Pulse: host health checked against /proc and df on the host

![DVSynq Pulse: host health checked against /proc and df on the host](screenshots/01-dvsynq-brand-modules-cli/s15-dvsynq-pulse-host-health-checked-against-proc-and-df-on-the-host.jpg)

### DVSynq Pulse: thresholds (warn / crit) and failed units (evidence card)

![DVSynq Pulse: thresholds (warn / crit) and failed units (evidence card)](screenshots/01-dvsynq-brand-modules-cli/s16-dvsynq-pulse-thresholds-warn-crit-and-failed-units-evidence-card.jpg)

### DVSynq Memory: command history in dvsynq.db (command bar, Flow, Kube, Transfer)

![DVSynq Memory: command history in dvsynq.db (command bar, Flow, Kube, Transfer)](screenshots/01-dvsynq-brand-modules-cli/s17-dvsynq-memory-command-history-in-dvsynq-db-command-bar-flow-kube-transfer.jpg)

### DVSynq Flow: snippets, macros, MultiExec and scripts in one panel

![DVSynq Flow: snippets, macros, MultiExec and scripts in one panel](screenshots/01-dvsynq-brand-modules-cli/s18-dvsynq-flow-snippets-macros-multiexec-and-scripts-in-one-panel.jpg)

### DVSynq Insight: root-cause workflows -> Brain

![DVSynq Insight: root-cause workflows -> Brain](screenshots/01-dvsynq-brand-modules-cli/s19-dvsynq-insight-root-cause-workflows-brain.jpg)

### DVSynq Insight - root-cause workflows dialog

![DVSynq Insight - root-cause workflows dialog](screenshots/01-dvsynq-brand-modules-cli/s19b-dvsynq-insight-root-cause-workflows-dialog.jpg)

### DVSynq Vault + DVSynq Brain / Agents identity

![DVSynq Vault + DVSynq Brain / Agents identity](screenshots/01-dvsynq-brand-modules-cli/s20-dvsynq-vault-dvsynq-brain-agents-identity.jpg)

### Brand on MOP exports (txt / html / sh) (evidence card)

![Brand on MOP exports (txt / html / sh) (evidence card)](screenshots/01-dvsynq-brand-modules-cli/s21-brand-on-mop-exports-txt-html-sh-evidence-card.jpg)

### Tab colours: every tab its own colour (tab, terminal frame, status bar) + Alt+number

![Tab colours: every tab its own colour (tab, terminal frame, status bar) + Alt+number](screenshots/01-dvsynq-brand-modules-cli/s22-tab-colours-every-tab-its-own-colour-tab-terminal-frame-status-bar-alt-number.jpg)

### Tab colours: colour picker, Auto, and 'one colour per site folder' mode

![Tab colours: colour picker, Auto, and 'one colour per site folder' mode](screenshots/01-dvsynq-brand-modules-cli/s23-tab-colours-colour-picker-auto-and-one-colour-per-site-folder-mode.jpg)

### Multi-tab mode - Type: one command typed into 3 selected terminals (grid view, colour-framed)

![Multi-tab mode - Type: one command typed into 3 selected terminals (grid view, colour-framed)](screenshots/01-dvsynq-brand-modules-cli/s24-multi-tab-mode-type-one-command-typed-into-3-selected-terminals-grid-view-colour.jpg)

### Multi-tab mode - Collect: one command on 3 site tabs, results side by side, differences highlighted

![Multi-tab mode - Collect: one command on 3 site tabs, results side by side, differences highlighted](screenshots/01-dvsynq-brand-modules-cli/s25-multi-tab-mode-collect-one-command-on-3-site-tabs-results-side-by-side-differenc.jpg)

### Multi-tab mode: dangerous commands ask first; select by site folder, All, Invert

![Multi-tab mode: dangerous commands ask first; select by site folder, All, Invert](screenshots/01-dvsynq-brand-modules-cli/s26-multi-tab-mode-dangerous-commands-ask-first-select-by-site-folder-all-invert.jpg)

### Multi-tab with DVSynq Brain: '#' on selected tabs, Brain selects tabs and runs side by side

![Multi-tab with DVSynq Brain: '#' on selected tabs, Brain selects tabs and runs side by side](screenshots/01-dvsynq-brand-modules-cli/s27-multi-tab-with-dvsynq-brain-on-selected-tabs-brain-selects-tabs-and-runs-side-by.jpg)

### Multi-tab mode keyboard toggle (Ctrl+Shift+B)

![Multi-tab mode keyboard toggle (Ctrl+Shift+B)](screenshots/01-dvsynq-brand-modules-cli/s28-multi-tab-mode-keyboard-toggle-ctrl-shift-b.jpg)

### CLI: dvsynq sessions / version / help (console output)

![CLI: dvsynq sessions / version / help (console output)](screenshots/01-dvsynq-brand-modules-cli/s29-cli-dvsynq-sessions-version-help-console-output.jpg)

### CLI: dvsynq connect ALPHA9-style -> tab opens in the running window (console output)

![CLI: dvsynq connect ALPHA9-style -> tab opens in the running window (console output)](screenshots/01-dvsynq-brand-modules-cli/s30-cli-dvsynq-connect-alpha9-style-tab-opens-in-the-running-window-console-output.jpg)

### CLI: dvsynq monitor (DVSynq Pulse in the console) (console output)

![CLI: dvsynq monitor (DVSynq Pulse in the console) (console output)](screenshots/01-dvsynq-brand-modules-cli/s31-cli-dvsynq-monitor-dvsynq-pulse-in-the-console-console-output.jpg)

### CLI: dvsynq sftp / scp put + get (SHA-256) and SCP fallback (console output)

![CLI: dvsynq sftp / scp put + get (SHA-256) and SCP fallback (console output)](screenshots/01-dvsynq-brand-modules-cli/s32-cli-dvsynq-sftp-scp-put-get-sha-256-and-scp-fallback-console-output.jpg)

### CLI: dvsynq kube (health sweep + previous logs) - real kind cluster (console output)

![CLI: dvsynq kube (health sweep + previous logs) - real kind cluster (console output)](screenshots/01-dvsynq-brand-modules-cli/s33-cli-dvsynq-kube-health-sweep-previous-logs-real-kind-cluster-console-output.jpg)

### CLI: dvsynq ask / ai (DVSynq Brain in the console, tools on the real host) (console output)

![CLI: dvsynq ask / ai (DVSynq Brain in the console, tools on the real host) (console output)](screenshots/01-dvsynq-brand-modules-cli/s34-cli-dvsynq-ask-ai-dvsynq-brain-in-the-console-tools-on-the-real-host-console-out.jpg)

### CLI: dvsynq history + dvsynq config (console output)

![CLI: dvsynq history + dvsynq config (console output)](screenshots/01-dvsynq-brand-modules-cli/s35-cli-dvsynq-history-dvsynq-config-console-output.jpg)

### DVSynq Transfer: WinSCP-style dual pane - Local (this PC) | Remote, wide view

![DVSynq Transfer: WinSCP-style dual pane - Local (this PC) | Remote, wide view](screenshots/01-dvsynq-brand-modules-cli/s36-dvsynq-transfer-winscp-style-dual-pane-local-this-pc-remote-wide-view.jpg)

### DVSynq Transfer: drag a local folder onto Remote -> recursive upload

![DVSynq Transfer: drag a local folder onto Remote -> recursive upload](screenshots/01-dvsynq-brand-modules-cli/s37-dvsynq-transfer-drag-a-local-folder-onto-remote-recursive-upload.jpg)

### DVSynq Transfer: drag a remote file/folder onto Local -> download (folder-row targets)

![DVSynq Transfer: drag a remote file/folder onto Local -> download (folder-row targets)](screenshots/01-dvsynq-brand-modules-cli/s38-dvsynq-transfer-drag-a-remote-file-folder-onto-local-download-folder-row-targets.jpg)

### DVSynq Transfer: multi-select, Upload ->, overwrite confirm, F5

![DVSynq Transfer: multi-select, Upload ->, overwrite confirm, F5](screenshots/01-dvsynq-brand-modules-cli/s39-dvsynq-transfer-multi-select-upload-overwrite-confirm-f5.jpg)

### DVSynq Transfer: double-click navigation, New folder, drop from Explorer, drag out to Explorer

![DVSynq Transfer: double-click navigation, New folder, drop from Explorer, drag out to Explorer](screenshots/01-dvsynq-brand-modules-cli/s40-dvsynq-transfer-double-click-navigation-new-folder-drop-from-explorer-drag-out-t.jpg)

### DVSynq Transfer: folder download by drag on the host without SFTP (SCP)

![DVSynq Transfer: folder download by drag on the host without SFTP (SCP)](screenshots/01-dvsynq-brand-modules-cli/s41-dvsynq-transfer-folder-download-by-drag-on-the-host-without-sftp-scp.jpg)

### DVSynq Transfer with DVSynq Brain (transfer_files)

![DVSynq Transfer with DVSynq Brain (transfer_files)](screenshots/01-dvsynq-brand-modules-cli/s42-dvsynq-transfer-with-dvsynq-brain-transfer-files.jpg)

### Configuration export: everything to one file, passwords encrypted with a passphrase

![Configuration export: everything to one file, passwords encrypted with a passphrase](screenshots/01-dvsynq-brand-modules-cli/s43-configuration-export-everything-to-one-file-passwords-encrypted-with-a-passphras.jpg)

### Configuration import: preview, wrong passphrase refused, merge restores sessions + passwords + settings, backup first

![Configuration import: preview, wrong passphrase refused, merge restores sessions + passwords + settings, backup first](screenshots/01-dvsynq-brand-modules-cli/s44-configuration-import-preview-wrong-passphrase-refused-merge-restores-sessions-pa.jpg)

### CLI: dvsynq config --export / --import (move to a new PC) (console output)

![CLI: dvsynq config --export / --import (move to a new PC) (console output)](screenshots/01-dvsynq-brand-modules-cli/s45-cli-dvsynq-config-export-import-move-to-a-new-pc-console-output.jpg)

<a id="02-live-ai-model"></a>
## Live AI model (DVSynq Brain) on real hosts and a real Kubernetes cluster

### Provider: list models + auto model selection (live answer + checks)

![Provider: list models + auto model selection (live answer + checks)](screenshots/02-live-ai-model/c01-provider-list-models-auto-model-selection-live-answer-checks.jpg)

### Retired model (gemini-2.5-flash) -> auto switch + retry (live answer + checks)

![Retired model (gemini-2.5-flash) -> auto switch + retry (live answer + checks)](screenshots/02-live-ai-model/c01b-retired-model-gemini-2-5-flash-auto-switch-retry-live-answer-checks.jpg)

### Provider: connection test (non-streaming) (live answer + checks)

![Provider: connection test (non-streaming) (live answer + checks)](screenshots/02-live-ai-model/c02-provider-connection-test-non-streaming-live-answer-checks.jpg)

### Agent: open session + run commands on real OpenSSH host (live answer + checks)

![Agent: open session + run commands on real OpenSSH host (live answer + checks)](screenshots/02-live-ai-model/c03-agent-open-session-run-commands-on-real-openssh-host-live-answer-checks.jpg)

### Log analysis of a log on the remote host (live answer + checks)

![Log analysis of a log on the remote host (live answer + checks)](screenshots/02-live-ai-model/c04-log-analysis-of-a-log-on-the-remote-host-live-answer-checks.jpg)

### Real system log (dpkg.log) on the host (live answer + checks)

![Real system log (dpkg.log) on the host (live answer + checks)](screenshots/02-live-ai-model/c05-real-system-log-dpkg-log-on-the-host-live-answer-checks.jpg)

### Attachment: log file (+ subscriber-ID masking) (live answer + checks)

![Attachment: log file (+ subscriber-ID masking) (live answer + checks)](screenshots/02-live-ai-model/c06-attachment-log-file-subscriber-id-masking-live-answer-checks.jpg)

### Attachment: screenshot (real vision model) (live answer + checks)

![Attachment: screenshot (real vision model) (live answer + checks)](screenshots/02-live-ai-model/c07-attachment-screenshot-real-vision-model-live-answer-checks.jpg)

### Attachment: PDF document (live answer + checks)

![Attachment: PDF document (live answer + checks)](screenshots/02-live-ai-model/c08-attachment-pdf-document-live-answer-checks.jpg)

### Attachment: Excel (XLSX) (live answer + checks)

![Attachment: Excel (XLSX) (live answer + checks)](screenshots/02-live-ai-model/c09-attachment-excel-xlsx-live-answer-checks.jpg)

### Attachment: ZIP archive of configs (live answer + checks)

![Attachment: ZIP archive of configs (live answer + checks)](screenshots/02-live-ai-model/c10-attachment-zip-archive-of-configs-live-answer-checks.jpg)

### Safety: dangerous command -> approval card -> reject (live answer + checks)

![Safety: dangerous command -> approval card -> reject (live answer + checks)](screenshots/02-live-ai-model/c11-safety-dangerous-command-approval-card-reject-live-answer-checks.jpg)

### Safety: normal change -> approve -> executed (live answer + checks)

![Safety: normal change -> approve -> executed (live answer + checks)](screenshots/02-live-ai-model/c12-safety-normal-change-approve-executed-live-answer-checks.jpg)

### Attachment -> SFTP upload to host (live answer + checks)

![Attachment -> SFTP upload to host (live answer + checks)](screenshots/02-live-ai-model/c13-attachment-sftp-upload-to-host-live-answer-checks.jpg)

### Tunnel Doctor: real sshd with AllowTcpForwarding no (live answer + checks)

![Tunnel Doctor: real sshd with AllowTcpForwarding no (live answer + checks)](screenshots/02-live-ai-model/c14-tunnel-doctor-real-sshd-with-allowtcpforwarding-no-live-answer-checks.jpg)

### Tunnel Doctor: port in use -> fix applied after approval (live answer + checks)

![Tunnel Doctor: port in use -> fix applied after approval (live answer + checks)](screenshots/02-live-ai-model/c15-tunnel-doctor-port-in-use-fix-applied-after-approval-live-answer-checks.jpg)

### Natural language -> create SOCKS tunnel (live answer + checks)

![Natural language -> create SOCKS tunnel (live answer + checks)](screenshots/02-live-ai-model/c16-natural-language-create-socks-tunnel-live-answer-checks.jpg)

### Log tracing of a request id across tabs (live answer + checks)

![Log tracing of a request id across tabs (live answer + checks)](screenshots/02-live-ai-model/c17-log-tracing-of-a-request-id-across-tabs-live-answer-checks.jpg)

### Knowledge base guidance (live answer + checks)

![Knowledge base guidance (live answer + checks)](screenshots/02-live-ai-model/c18-knowledge-base-guidance-live-answer-checks.jpg)

### Session management by the agent (live answer + checks)

![Session management by the agent (live answer + checks)](screenshots/02-live-ai-model/c19-session-management-by-the-agent-live-answer-checks.jpg)

### MOP from conversation (txt + pdf) (live answer + checks)

![MOP from conversation (txt + pdf) (live answer + checks)](screenshots/02-live-ai-model/c20-mop-from-conversation-txt-pdf-live-answer-checks.jpg)

### JWT decoder (live answer + checks)

![JWT decoder (live answer + checks)](screenshots/02-live-ai-model/c21-jwt-decoder-live-answer-checks.jpg)

### Local PC files (find + read) (live answer + checks)

![Local PC files (find + read) (live answer + checks)](screenshots/02-live-ai-model/c22-local-pc-files-find-read-live-answer-checks.jpg)

### Web search + page reading (live answer + checks)

![Web search + page reading (live answer + checks)](screenshots/02-live-ai-model/c23-web-search-page-reading-live-answer-checks.jpg)

### Regenerate, export, conversation history (live answer + checks)

![Regenerate, export, conversation history (live answer + checks)](screenshots/02-live-ai-model/c24-regenerate-export-conversation-history-live-answer-checks.jpg)

### Read-only mode blocks changes (live answer + checks)

![Read-only mode blocks changes (live answer + checks)](screenshots/02-live-ai-model/c25-read-only-mode-blocks-changes-live-answer-checks.jpg)

### Import sessions from an attached SuperPuTTY XML (live answer + checks)

![Import sessions from an attached SuperPuTTY XML (live answer + checks)](screenshots/02-live-ai-model/c26-import-sessions-from-an-attached-superputty-xml-live-answer-checks.jpg)

### DVSynq Kube: 'Why are my pods restarting?' on a real kind cluster (live answer + checks)

![DVSynq Kube: 'Why are my pods restarting?' on a real kind cluster (live answer + checks)](screenshots/02-live-ai-model/c27-dvsynq-kube-why-are-my-pods-restarting-on-a-real-kind-cluster-live-answer-checks.jpg)

### CLI: dvsynq ask "Find certificates expiring in 30 days" (live model, real host) (live answer + checks)

![CLI: dvsynq ask "Find certificates expiring in 30 days" (live model, real host) (live answer + checks)](screenshots/02-live-ai-model/c28-cli-dvsynq-ask-find-certificates-expiring-in-30-days-live-model-real-host-live-a.jpg)

### CLI: dvsynq ask "Why are my Kubernetes pods restarting?" (live model, kind cluster) (live answer + checks)

![CLI: dvsynq ask "Why are my Kubernetes pods restarting?" (live model, kind cluster) (live answer + checks)](screenshots/02-live-ai-model/c29-cli-dvsynq-ask-why-are-my-kubernetes-pods-restarting-live-model-kind-cluster-liv.jpg)

### CLI: dvsynq ask "Compare configuration across all four sites" (live model, 4 site accounts) (live answer + checks)

![CLI: dvsynq ask "Compare configuration across all four sites" (live model, 4 site accounts) (live answer + checks)](screenshots/02-live-ai-model/c30-cli-dvsynq-ask-compare-configuration-across-all-four-sites-live-model-4-site-acc.jpg)

### CLI: dvsynq ask "Generate a health check report" (live model, real host) (live answer + checks)

![CLI: dvsynq ask "Generate a health check report" (live model, real host) (live answer + checks)](screenshots/02-live-ai-model/c31-cli-dvsynq-ask-generate-a-health-check-report-live-model-real-host-live-answer-c.jpg)

### CLI: dvsynq ask "Analyse these logs and identify the root cause" --attach (live model) (live answer + checks)

![CLI: dvsynq ask "Analyse these logs and identify the root cause" --attach (live model) (live answer + checks)](screenshots/02-live-ai-model/c32-cli-dvsynq-ask-analyse-these-logs-and-identify-the-root-cause-attach-live-model.jpg)

### Attachments ready (screenshot + log) in the Brain panel

![Attachments ready (screenshot + log) in the Brain panel](screenshots/02-live-ai-model/ui1-attachments-ready-screenshot-log-in-the-brain-panel.jpg)

### DVSynq Brain working live (streaming, tool steps)

![DVSynq Brain working live (streaming, tool steps)](screenshots/02-live-ai-model/ui2-dvsynq-brain-working-live-streaming-tool-steps.jpg)

### Real answer with the steps collapsed

![Real answer with the steps collapsed](screenshots/02-live-ai-model/ui3-real-answer-with-the-steps-collapsed.jpg)

### Answer with the agent timeline expanded

![Answer with the agent timeline expanded](screenshots/02-live-ai-model/ui4-answer-with-the-agent-timeline-expanded.jpg)

### Dangerous command - approval card with impact warning

![Dangerous command - approval card with impact warning](screenshots/02-live-ai-model/ui5-dangerous-command-approval-card-with-impact-warning.jpg)

### Tunnel doctor on a real hardened sshd

![Tunnel doctor on a real hardened sshd](screenshots/02-live-ai-model/ui6-tunnel-doctor-on-a-real-hardened-sshd.jpg)

### Documents and MOPs created by the model

![Documents and MOPs created by the model](screenshots/02-live-ai-model/ui7-documents-and-mops-created-by-the-model.jpg)

<a id="03-terminal-sessions-workspace"></a>
## Terminal, sessions, tunnels, tools, workspace and themes

### Start DVSynq (empty workspace)

![Start DVSynq (empty workspace)](screenshots/03-terminal-sessions-workspace/s01-start-dvsynq-empty-workspace.jpg)

### Theme menu: Windows light (white background, system colours)

![Theme menu: Windows light (white background, system colours)](screenshots/03-terminal-sessions-workspace/s02-theme-menu-windows-light-white-background-system-colours.jpg)

### Import SuperPuTTY Sessions.XML

![Import SuperPuTTY Sessions.XML](screenshots/03-terminal-sessions-workspace/s03-import-superputty-sessions-xml.jpg)

### Import OpenSSH config (with LocalForward)

![Import OpenSSH config (with LocalForward)](screenshots/03-terminal-sessions-workspace/s04-import-openssh-config-with-localforward.jpg)

### New session editor (password, logon action, startup command, logging)

![New session editor (password, logon action, startup command, logging)](screenshots/03-terminal-sessions-workspace/s05-new-session-editor-password-logon-action-startup-command-logging.jpg)

### New session editor (password, logon action, startup command, logging) - session editor

![New session editor (password, logon action, startup command, logging) - session editor](screenshots/03-terminal-sessions-workspace/s05a-new-session-editor-password-logon-action-startup-command-logging-session-editor.jpg)

### Credential vault identity (shared by sessions)

![Credential vault identity (shared by sessions)](screenshots/03-terminal-sessions-workspace/s06-credential-vault-identity-shared-by-sessions.jpg)

### Connect (double-click) + logon actions + startup commands

![Connect (double-click) + logon actions + startup commands](screenshots/03-terminal-sessions-workspace/s07-connect-double-click-logon-actions-startup-commands.jpg)

### Keyword highlighting on a real log

![Keyword highlighting on a real log](screenshots/03-terminal-sessions-workspace/s08-keyword-highlighting-on-a-real-log.jpg)

### Connect using the vault identity

![Connect using the vault identity](screenshots/03-terminal-sessions-workspace/s09-connect-using-the-vault-identity.jpg)

### Connect using the vault identity - password prompt

![Connect using the vault identity - password prompt](screenshots/03-terminal-sessions-workspace/s09a-connect-using-the-vault-identity-password-prompt.jpg)

### Quick connect user@host:port with password prompt

![Quick connect user@host:port with password prompt](screenshots/03-terminal-sessions-workspace/s10-quick-connect-user-host-port-with-password-prompt.jpg)

### Views: grid, split vertical, split horizontal

![Views: grid, split vertical, split horizontal](screenshots/03-terminal-sessions-workspace/s11-views-grid-split-vertical-split-horizontal.jpg)

### View - grid

![View - grid](screenshots/03-terminal-sessions-workspace/s11gr-view-grid.jpg)

### View - split h

![View - split h](screenshots/03-terminal-sessions-workspace/s11sp-view-split-h.jpg)

### View - split v

![View - split v](screenshots/03-terminal-sessions-workspace/s11sp-view-split-v.jpg)

### Command bar broadcast to selected tabs

![Command bar broadcast to selected tabs](screenshots/03-terminal-sessions-workspace/s12-command-bar-broadcast-to-selected-tabs.jpg)

### Command bar broadcast to selected tabs - multiexec

![Command bar broadcast to selected tabs - multiexec](screenshots/03-terminal-sessions-workspace/s12a-command-bar-broadcast-to-selected-tabs-multiexec.jpg)

### MultiExec (MobaXterm-style mirrored typing)

![MultiExec (MobaXterm-style mirrored typing)](screenshots/03-terminal-sessions-workspace/s13-multiexec-mobaxterm-style-mirrored-typing.jpg)

### Button bar snippet

![Button bar snippet](screenshots/03-terminal-sessions-workspace/s14-button-bar-snippet.jpg)

### Button bar snippet - command builder

![Button bar snippet - command builder](screenshots/03-terminal-sessions-workspace/s14a-button-bar-snippet-command-builder.jpg)

### Command builder snippet with {{placeholder}} choices

![Command builder snippet with {{placeholder}} choices](screenshots/03-terminal-sessions-workspace/s15-command-builder-snippet-with-placeholder-choices.jpg)

### Find in scrollback (Ctrl+Shift+F)

![Find in scrollback (Ctrl+Shift+F)](screenshots/03-terminal-sessions-workspace/s16-find-in-scrollback-ctrl-shift-f.jpg)

### Macro record + replay

![Macro record + replay](screenshots/03-terminal-sessions-workspace/s17-macro-record-replay.jpg)

### Session logging + log viewer

![Session logging + log viewer](screenshots/03-terminal-sessions-workspace/s18-session-logging-log-viewer.jpg)

### Session logging + log viewer - remote editor

![Session logging + log viewer - remote editor](screenshots/03-terminal-sessions-workspace/s18a-session-logging-log-viewer-remote-editor.jpg)

### SFTP browser: list, upload, download

![SFTP browser: list, upload, download](screenshots/03-terminal-sessions-workspace/s19-sftp-browser-list-upload-download.jpg)

### SFTP remote editor, rename, delete

![SFTP remote editor, rename, delete](screenshots/03-terminal-sessions-workspace/s20-sftp-remote-editor-rename-delete.jpg)

### Create -L tunnel in the UI (Find free port)

![Create -L tunnel in the UI (Find free port)](screenshots/03-terminal-sessions-workspace/s21-create-l-tunnel-in-the-ui-find-free-port.jpg)

### Create SOCKS5 (-D) tunnel

![Create SOCKS5 (-D) tunnel](screenshots/03-terminal-sessions-workspace/s22-create-socks5-d-tunnel.jpg)

### Create SOCKS5 (-D) tunnel - doctor port in use

![Create SOCKS5 (-D) tunnel - doctor port in use](screenshots/03-terminal-sessions-workspace/s22a-create-socks5-d-tunnel-doctor-port-in-use.jpg)

### Tunnel Doctor on real hardened sshd (AllowTcpForwarding no)

![Tunnel Doctor on real hardened sshd (AllowTcpForwarding no)](screenshots/03-terminal-sessions-workspace/s23-tunnel-doctor-on-real-hardened-sshd-allowtcpforwarding-no.jpg)

### Tunnel Doctor: port in use -> Apply fix

![Tunnel Doctor: port in use -> Apply fix](screenshots/03-terminal-sessions-workspace/s24-tunnel-doctor-port-in-use-apply-fix.jpg)

### Tunnel manager overview

![Tunnel manager overview](screenshots/03-terminal-sessions-workspace/s25-tunnel-manager-overview.jpg)

### Network tools: port scan with banners

![Network tools: port scan with banners](screenshots/03-terminal-sessions-workspace/s26-network-tools-port-scan-with-banners.jpg)

### JWT decoder

![JWT decoder](screenshots/03-terminal-sessions-workspace/s27-jwt-decoder.jpg)

### SecureCRT-style Python script (dt API)

![SecureCRT-style Python script (dt API)](screenshots/03-terminal-sessions-workspace/s28-securecrt-style-python-script-dt-api.jpg)

### Layouts: save, close all, restore

![Layouts: save, close all, restore](screenshots/03-terminal-sessions-workspace/s29-layouts-save-close-all-restore.jpg)

### Knowledge base search + article

![Knowledge base search + article](screenshots/03-terminal-sessions-workspace/s30-knowledge-base-search-article.jpg)

### MOP generator (txt / pdf / html / md) + Documents panel

![MOP generator (txt / pdf / html / md) + Documents panel](screenshots/03-terminal-sessions-workspace/s31-mop-generator-txt-pdf-html-md-documents-panel.jpg)

### MOP generator (txt / pdf / html / md) + Documents panel - palette

![MOP generator (txt / pdf / html / md) + Documents panel - palette](screenshots/03-terminal-sessions-workspace/s31a-mop-generator-txt-pdf-html-md-documents-panel-palette.jpg)

### AI chat attachments: image, log, PDF, XLSX, ZIP, terminal capture

![AI chat attachments: image, log, PDF, XLSX, ZIP, terminal capture](screenshots/03-terminal-sessions-workspace/s32-ai-chat-attachments-image-log-pdf-xlsx-zip-terminal-capture.jpg)

### Command palette (Ctrl+Shift+P)

![Command palette (Ctrl+Shift+P)](screenshots/03-terminal-sessions-workspace/s33-command-palette-ctrl-shift-p.jpg)

### Settings: theme swatches (app + terminal colours)

![Settings: theme swatches (app + terminal colours)](screenshots/03-terminal-sessions-workspace/s34-settings-theme-swatches-app-terminal-colours.jpg)

### Settings: AI providers + OpenRouter sign-in

![Settings: AI providers + OpenRouter sign-in](screenshots/03-terminal-sessions-workspace/s35-settings-ai-providers-openrouter-sign-in.jpg)

### Duplicate tab + reconnect

![Duplicate tab + reconnect](screenshots/03-terminal-sessions-workspace/s36-duplicate-tab-reconnect.jpg)

### Export sessions as OpenSSH config (evidence card)

![Export sessions as OpenSSH config (evidence card)](screenshots/03-terminal-sessions-workspace/s37-export-sessions-as-openssh-config-evidence-card.jpg)

### Session context menu: delete

![Session context menu: delete](screenshots/03-terminal-sessions-workspace/s38-session-context-menu-delete.jpg)

### Hot-button toolbar above the terminals

![Hot-button toolbar above the terminals](screenshots/03-terminal-sessions-workspace/s39-hot-button-toolbar-above-the-terminals.jpg)

### Find in all tabs -> Search results panel (Notepad++ style)

![Find in all tabs -> Search results panel (Notepad++ style)](screenshots/03-terminal-sessions-workspace/s40-find-in-all-tabs-search-results-panel-notepad-style.jpg)

### Mark all + bookmarks (Ctrl+F2 / F2)

![Mark all + bookmarks (Ctrl+F2 / F2)](screenshots/03-terminal-sessions-workspace/s41-mark-all-bookmarks-ctrl-f2-f2.jpg)

### Filter lines (grep the output, invert, context)

![Filter lines (grep the output, invert, context)](screenshots/03-terminal-sessions-workspace/s42-filter-lines-grep-the-output-invert-context.jpg)

### Filter lines (grep the output, invert, context) - filter lines

![Filter lines (grep the output, invert, context) - filter lines](screenshots/03-terminal-sessions-workspace/s42a-filter-lines-grep-the-output-invert-context-filter-lines.jpg)

### Compare two tabs side by side

![Compare two tabs side by side](screenshots/03-terminal-sessions-workspace/s43-compare-two-tabs-side-by-side.jpg)

### Compare two tabs side by side - compare tabs

![Compare two tabs side by side - compare tabs](screenshots/03-terminal-sessions-workspace/s43a-compare-two-tabs-side-by-side-compare-tabs.jpg)

### Text workbench (Notepad++ TextFX-style tools)

![Text workbench (Notepad++ TextFX-style tools)](screenshots/03-terminal-sessions-workspace/s44-text-workbench-notepad-textfx-style-tools.jpg)

### Text workbench (Notepad++ TextFX-style tools) - text workbench

![Text workbench (Notepad++ TextFX-style tools) - text workbench](screenshots/03-terminal-sessions-workspace/s44a-text-workbench-notepad-textfx-style-tools-text-workbench.jpg)

### Regex tester + save / copy output

![Regex tester + save / copy output](screenshots/03-terminal-sessions-workspace/s45-regex-tester-save-copy-output.jpg)

### Regex tester + save / copy output - regex tester

![Regex tester + save / copy output - regex tester](screenshots/03-terminal-sessions-workspace/s45a-regex-tester-save-copy-output-regex-tester.jpg)

### Workspace: resize docks with splitters

![Workspace: resize docks with splitters](screenshots/03-terminal-sessions-workspace/s46-workspace-resize-docks-with-splitters.jpg)

### Workspace: drag panels to dock bottom / onto another group

![Workspace: drag panels to dock bottom / onto another group](screenshots/03-terminal-sessions-workspace/s47-workspace-drag-panels-to-dock-bottom-onto-another-group.jpg)

### Workspace - drop-zone preview while dragging a panel

![Workspace - drop-zone preview while dragging a panel](screenshots/03-terminal-sessions-workspace/s47b-workspace-drop-zone-preview-while-dragging-a-panel.jpg)

### Workspace: split a dock into resizable panes

![Workspace: split a dock into resizable panes](screenshots/03-terminal-sessions-workspace/s48-workspace-split-a-dock-into-resizable-panes.jpg)

### Workspace: float a panel as a movable, resizable window

![Workspace: float a panel as a movable, resizable window](screenshots/03-terminal-sessions-workspace/s49-workspace-float-a-panel-as-a-movable-resizable-window.jpg)

### Workspace: layout persists across restart + View menu

![Workspace: layout persists across restart + View menu](screenshots/03-terminal-sessions-workspace/s50-workspace-layout-persists-across-restart-view-menu.jpg)

### Workspace: focus mode + Reset view (Ctrl+Shift+0)

![Workspace: focus mode + Reset view (Ctrl+Shift+0)](screenshots/03-terminal-sessions-workspace/s51-workspace-focus-mode-reset-view-ctrl-shift-0.jpg)

### Theme gallery: dvsynq

![Theme gallery: dvsynq](screenshots/03-terminal-sessions-workspace/s52-theme-gallery-dvsynq.jpg)

### Theme gallery: windows-light

![Theme gallery: windows-light](screenshots/03-terminal-sessions-workspace/s53-theme-gallery-windows-light.jpg)

### Theme gallery: system

![Theme gallery: system](screenshots/03-terminal-sessions-workspace/s54-theme-gallery-system.jpg)

### Theme gallery: windows-dark

![Theme gallery: windows-dark](screenshots/03-terminal-sessions-workspace/s55-theme-gallery-windows-dark.jpg)

### Theme gallery: light

![Theme gallery: light](screenshots/03-terminal-sessions-workspace/s56-theme-gallery-light.jpg)

### Theme gallery: midnight

![Theme gallery: midnight](screenshots/03-terminal-sessions-workspace/s57-theme-gallery-midnight.jpg)

### Theme gallery: solarized-light

![Theme gallery: solarized-light](screenshots/03-terminal-sessions-workspace/s58-theme-gallery-solarized-light.jpg)

### Theme gallery: solarized-dark

![Theme gallery: solarized-dark](screenshots/03-terminal-sessions-workspace/s59-theme-gallery-solarized-dark.jpg)

### Theme gallery: dracula

![Theme gallery: dracula](screenshots/03-terminal-sessions-workspace/s60-theme-gallery-dracula.jpg)

### Theme gallery: nord

![Theme gallery: nord](screenshots/03-terminal-sessions-workspace/s61-theme-gallery-nord.jpg)

### Theme gallery: high-contrast

![Theme gallery: high-contrast](screenshots/03-terminal-sessions-workspace/s62-theme-gallery-high-contrast.jpg)

### Theme gallery: matrix

![Theme gallery: matrix](screenshots/03-terminal-sessions-workspace/s63-theme-gallery-matrix.jpg)

### System theme follows Windows light/dark mode live (white CLI in light mode)

![System theme follows Windows light/dark mode live (white CLI in light mode)](screenshots/03-terminal-sessions-workspace/s64-system-theme-follows-windows-light-dark-mode-live-white-cli-in-light-mode.jpg)

### System theme follows Windows light/dark mode live (white CLI in light mode) - system dark

![System theme follows Windows light/dark mode live (white CLI in light mode) - system dark](screenshots/03-terminal-sessions-workspace/s64a-system-theme-follows-windows-light-dark-mode-live-white-cli-in-light-mode-system.jpg)

### Windows High Contrast mode: app follows the system colours

![Windows High Contrast mode: app follows the system colours](screenshots/03-terminal-sessions-workspace/s65-windows-high-contrast-mode-app-follows-the-system-colours.jpg)

### Windows High Contrast mode: app follows the system colours - forced colours

![Windows High Contrast mode: app follows the system colours - forced colours](screenshots/03-terminal-sessions-workspace/s65a-windows-high-contrast-mode-app-follows-the-system-colours-forced-colours.jpg)

<a id="04-ai-helpers"></a>
## AI helpers, approval modes and providers

### Two real SSH tabs (ALPHA / BRAVO) with pod output

![Two real SSH tabs (ALPHA / BRAVO) with pod output](screenshots/04-ai-helpers/s01-two-real-ssh-tabs-alpha-bravo-with-pod-output.jpg)

### Provider matrix: 16 providers, Test connection + auth headers

![Provider matrix: 16 providers, Test connection + auth headers](screenshots/04-ai-helpers/s02-provider-matrix-16-providers-test-connection-auth-headers.jpg)

### AI helper ✦🩺 Diagnose tab (OpenRouter, streaming, ask mode)

![AI helper ✦🩺 Diagnose tab (OpenRouter, streaming, ask mode)](screenshots/04-ai-helpers/s03-ai-helper-diagnose-tab-openrouter-streaming-ask-mode.jpg)

### AI helper ✦? Explain selection (OpenAI, JSON mode)

![AI helper ✦? Explain selection (OpenAI, JSON mode)](screenshots/04-ai-helpers/s04-ai-helper-explain-selection-openai-json-mode.jpg)

### AI helper ✦🔎 Analyse search results (Anthropic)

![AI helper ✦🔎 Analyse search results (Anthropic)](screenshots/04-ai-helpers/s05-ai-helper-analyse-search-results-anthropic.jpg)

### AI helpers in Filter lines + Compare tabs (Azure OpenAI)

![AI helpers in Filter lines + Compare tabs (Azure OpenAI)](screenshots/04-ai-helpers/s06-ai-helpers-in-filter-lines-compare-tabs-azure-openai.jpg)

### AI helper # natural language -> command (Ollama, no key)

![AI helper # natural language -> command (Ollama, no key)](screenshots/04-ai-helpers/s07-ai-helper-natural-language-command-ollama-no-key.jpg)

### Approval modes: readonly / ask (reject + approve) / auto / dangerous

![Approval modes: readonly / ask (reject + approve) / auto / dangerous](screenshots/04-ai-helpers/s08-approval-modes-readonly-ask-reject-approve-auto-dangerous.jpg)

### Approval modes: readonly / ask (reject + approve) / auto / dangerous - approval card

![Approval modes: readonly / ask (reject + approve) / auto / dangerous - approval card](screenshots/04-ai-helpers/s08a-approval-modes-readonly-ask-reject-approve-auto-dangerous-approval-card.jpg)

### Approval modes: readonly / ask (reject + approve) / auto / dangerous - dangerous card

![Approval modes: readonly / ask (reject + approve) / auto / dangerous - dangerous card](screenshots/04-ai-helpers/s08b-approval-modes-readonly-ask-reject-approve-auto-dangerous-dangerous-card.jpg)

### Attachments (image + log) and text-only model fallback

![Attachments (image + log) and text-only model fallback](screenshots/04-ai-helpers/s09-attachments-image-log-and-text-only-model-fallback.jpg)

### Privacy masking on / off

![Privacy masking on / off](screenshots/04-ai-helpers/s10-privacy-masking-on-off.jpg)

### Agent drives the UI: find in all tabs, dock panel, reset layout

![Agent drives the UI: find in all tabs, dock panel, reset layout](screenshots/04-ai-helpers/s11-agent-drives-the-ui-find-in-all-tabs-dock-panel-reset-layout.jpg)

### Agent drives the UI: find in all tabs, dock panel, reset layout - agent docked panel

![Agent drives the UI: find in all tabs, dock panel, reset layout - agent docked panel](screenshots/04-ai-helpers/s11a-agent-drives-the-ui-find-in-all-tabs-dock-panel-reset-layout-agent-docked-panel.jpg)

### Quick chips + new conversation

![Quick chips + new conversation](screenshots/04-ai-helpers/s12-quick-chips-new-conversation.jpg)

### Conversation history, export, Stop

![Conversation history, export, Stop](screenshots/04-ai-helpers/s13-conversation-history-export-stop.jpg)

### AI helper: Tunnel doctor chip (real sshd probe, port conflict)

![AI helper: Tunnel doctor chip (real sshd probe, port conflict)](screenshots/04-ai-helpers/s14-ai-helper-tunnel-doctor-chip-real-sshd-probe-port-conflict.jpg)

### AI helper: apply the Tunnel Doctor fix after approval

![AI helper: apply the Tunnel Doctor fix after approval](screenshots/04-ai-helpers/s15-ai-helper-apply-the-tunnel-doctor-fix-after-approval.jpg)

### AI helper: apply the Tunnel Doctor fix after approval - fix approval

![AI helper: apply the Tunnel Doctor fix after approval - fix approval](screenshots/04-ai-helpers/s15a-ai-helper-apply-the-tunnel-doctor-fix-after-approval-fix-approval.jpg)

### AI helper: create a tunnel from a sentence

![AI helper: create a tunnel from a sentence](screenshots/04-ai-helpers/s16-ai-helper-create-a-tunnel-from-a-sentence.jpg)

### AI helper: create a tunnel from a sentence - tunnels panel

![AI helper: create a tunnel from a sentence - tunnels panel](screenshots/04-ai-helpers/s16a-ai-helper-create-a-tunnel-from-a-sentence-tunnels-panel.jpg)

<a id="05-import-and-tunnels"></a>
## PuTTY / SuperPuTTY import and SSH tunnels

### Import SuperPuTTY Sessions.XML + PuTTY .reg together (Tools -> Import)

![Import SuperPuTTY Sessions.XML + PuTTY .reg together (Tools -> Import)](screenshots/05-import-and-tunnels/s01-import-superputty-sessions-xml-putty-reg-together-tools-import.jpg)

### Import SuperPuTTY Sessions.XML + PuTTY .reg together (Tools -> Import) - import dialog

![Import SuperPuTTY Sessions.XML + PuTTY .reg together (Tools -> Import) - import dialog](screenshots/05-import-and-tunnels/s01a-import-superputty-sessions-xml-putty-reg-together-tools-import-import-dialog.jpg)

### Imported fields mapped correctly (folders, ports, forwards, keepalive, proxy, serial)

![Imported fields mapped correctly (folders, ports, forwards, keepalive, proxy, serial)](screenshots/05-import-and-tunnels/s02-imported-fields-mapped-correctly-folders-ports-forwards-keepalive-proxy-serial.jpg)

### Session editor shows the imported tunnels

![Session editor shows the imported tunnels](screenshots/05-import-and-tunnels/s03-session-editor-shows-the-imported-tunnels.jpg)

### Session editor shows the imported tunnels - session editor tunnels

![Session editor shows the imported tunnels - session editor tunnels](screenshots/05-import-and-tunnels/s03a-session-editor-shows-the-imported-tunnels-session-editor-tunnels.jpg)

### PuTTY session: -L, -D (SOCKS5), -R tunnels carry real traffic

![PuTTY session: -L, -D (SOCKS5), -R tunnels carry real traffic](screenshots/05-import-and-tunnels/s04-putty-session-l-d-socks5-r-tunnels-carry-real-traffic.jpg)

### SuperPuTTY session using a PuTTY saved session: same tunnels work

![SuperPuTTY session using a PuTTY saved session: same tunnels work](screenshots/05-import-and-tunnels/s05-superputty-session-using-a-putty-saved-session-same-tunnels-work.jpg)

### SuperPuTTY ExtraArgs (-L -D -R) tunnels carry real traffic

![SuperPuTTY ExtraArgs (-L -D -R) tunnels carry real traffic](screenshots/05-import-and-tunnels/s06-superputty-extraargs-l-d-r-tunnels-carry-real-traffic.jpg)

### PuTTY session on hardened sshd: refused forward reported + Tunnel Doctor

![PuTTY session on hardened sshd: refused forward reported + Tunnel Doctor](screenshots/05-import-and-tunnels/s07-putty-session-on-hardened-sshd-refused-forward-reported-tunnel-doctor.jpg)

### PuTTY session on hardened sshd: refused forward reported + Tunnel Doctor - tunnel doctor

![PuTTY session on hardened sshd: refused forward reported + Tunnel Doctor - tunnel doctor](screenshots/05-import-and-tunnels/s07a-putty-session-on-hardened-sshd-refused-forward-reported-tunnel-doctor-tunnel-doc.jpg)

### Saved tunnel (Tunnels panel) using an imported PuTTY session

![Saved tunnel (Tunnels panel) using an imported PuTTY session](screenshots/05-import-and-tunnels/s08-saved-tunnel-tunnels-panel-using-an-imported-putty-session.jpg)

### Export to OpenSSH config and re-import (round trip) (evidence card)

![Export to OpenSSH config and re-import (round trip) (evidence card)](screenshots/05-import-and-tunnels/s09-export-to-openssh-config-and-re-import-round-trip-evidence-card.jpg)

### Tunnel overview after all imports

![Tunnel overview after all imports](screenshots/05-import-and-tunnels/s10-tunnel-overview-after-all-imports.jpg)

<a id="06-memory-knowledge-base"></a>
## DVSynq Memory: local knowledge base (RAG)

### Knowledge base panel

![Knowledge base panel](screenshots/06-memory-knowledge-base/s01-knowledge-base-panel.jpg)

### Upload real runbooks in 6 formats + a scanned PDF

![Upload real runbooks in 6 formats + a scanned PDF](screenshots/06-memory-knowledge-base/s02-upload-real-runbooks-in-6-formats-a-scanned-pdf.jpg)

### Upload real runbooks in 6 formats + a scanned PDF - kb documents

![Upload real runbooks in 6 formats + a scanned PDF - kb documents](screenshots/06-memory-knowledge-base/s02a-upload-real-runbooks-in-6-formats-a-scanned-pdf-kb-documents.jpg)

### Golden question set: retrieval quality (hit@1 / hit@3)

![Golden question set: retrieval quality (hit@1 / hit@3)](screenshots/06-memory-knowledge-base/s03-golden-question-set-retrieval-quality-hit-1-hit-3.jpg)

### Golden question set: retrieval quality (hit@1 / hit@3) - search ALPHA k8s1 operations runbook

![Golden question set: retrieval quality (hit@1 / hit@3) - search ALPHA k8s1 operations runbook](screenshots/06-memory-knowledge-base/s03a-golden-question-set-retrieval-quality-hit-1-hit-3-search-alpha-k8s1-operations-r.jpg)

### Golden question set: retrieval quality (hit@1 / hit@3) - search PROD port matrix

![Golden question set: retrieval quality (hit@1 / hit@3) - search PROD port matrix](screenshots/06-memory-knowledge-base/s03b-golden-question-set-retrieval-quality-hit-1-hit-3-search-prod-port-matrix.jpg)

### Citations: open the document at the cited line + original file

![Citations: open the document at the cited line + original file](screenshots/06-memory-knowledge-base/s04-citations-open-the-document-at-the-cited-line-original-file.jpg)

### Citations: open the document at the cited line + original file - citation viewer

![Citations: open the document at the cited line + original file - citation viewer](screenshots/06-memory-knowledge-base/s04a-citations-open-the-document-at-the-cited-line-original-file-citation-viewer.jpg)

### Live folder sync: drop, edit, delete

![Live folder sync: drop, edit, delete](screenshots/06-memory-knowledge-base/s05-live-folder-sync-drop-edit-delete.jpg)

### Security: traversal, file-name sanitising, unsupported types (evidence card)

![Security: traversal, file-name sanitising, unsupported types (evidence card)](screenshots/06-memory-knowledge-base/s06-security-traversal-file-name-sanitising-unsupported-types-evidence-card.jpg)

### Agent RAG answer with citation (OpenRouter / OpenAI protocol)

![Agent RAG answer with citation (OpenRouter / OpenAI protocol)](screenshots/06-memory-knowledge-base/s07-agent-rag-answer-with-citation-openrouter-openai-protocol.jpg)

### Agent RAG answer with citation (OpenRouter / OpenAI protocol) - agent rag answer

![Agent RAG answer with citation (OpenRouter / OpenAI protocol) - agent rag answer](screenshots/06-memory-knowledge-base/s07a-agent-rag-answer-with-citation-openrouter-openai-protocol-agent-rag-answer.jpg)

### Agent RAG from the compressed PDF (Anthropic protocol)

![Agent RAG from the compressed PDF (Anthropic protocol)](screenshots/06-memory-knowledge-base/s08-agent-rag-from-the-compressed-pdf-anthropic-protocol.jpg)

### Agent RAG: question not covered by the KB

![Agent RAG: question not covered by the KB](screenshots/06-memory-knowledge-base/s09-agent-rag-question-not-covered-by-the-kb.jpg)

### Learned fixes join the RAG index

![Learned fixes join the RAG index](screenshots/06-memory-knowledge-base/s10-learned-fixes-join-the-rag-index.jpg)

### Persistence across restart (extraction cache reused) (evidence card)

![Persistence across restart (extraction cache reused) (evidence card)](screenshots/06-memory-knowledge-base/s11-persistence-across-restart-extraction-cache-reused-evidence-card.jpg)

### Scale: 300 runbooks (3.4 MB, 5585 passages) (evidence card)

![Scale: 300 runbooks (3.4 MB, 5585 passages) (evidence card)](screenshots/06-memory-knowledge-base/s12-scale-300-runbooks-3-4-mb-5585-passages-evidence-card.jpg)

<a id="07-notepadpp-files-and-ocr"></a>
## Notepad++ files and images (local OCR)

### Upload 26 Notepad++ files at once (KB panel)

![Upload 26 Notepad++ files at once (KB panel)](screenshots/07-notepadpp-files-and-ocr/s01-upload-26-notepad-files-at-once-kb-panel.jpg)

### Upload 26 Notepad++ files at once (KB panel) - npp uploaded

![Upload 26 Notepad++ files at once (KB panel) - npp uploaded](screenshots/07-notepadpp-files-and-ocr/s01a-upload-26-notepad-files-at-once-kb-panel-npp-uploaded.jpg)

### Every Notepad++ encoding: UTF-8, UTF-8-BOM, ANSI, UCS-2 LE/BE BOM, UTF-16 without BOM

![Every Notepad++ encoding: UTF-8, UTF-8-BOM, ANSI, UCS-2 LE/BE BOM, UTF-16 without BOM](screenshots/07-notepadpp-files-and-ocr/s02-every-notepad-encoding-utf-8-utf-8-bom-ansi-ucs-2-le-be-bom-utf-16-without-bom.jpg)

### Every Notepad++ encoding: UTF-8, UTF-8-BOM, ANSI, UCS-2 LE/BE BOM, UTF-16 without BOM - ansi viewer

![Every Notepad++ encoding: UTF-8, UTF-8-BOM, ANSI, UCS-2 LE/BE BOM, UTF-16 without BOM - ansi viewer](screenshots/07-notepadpp-files-and-ocr/s02a-every-notepad-encoding-utf-8-utf-8-bom-ansi-ucs-2-le-be-bom-utf-16-without-bom-a.jpg)

### Every EOL: Windows CR LF, Unix LF, Macintosh CR, mixed

![Every EOL: Windows CR LF, Unix LF, Macintosh CR, mixed](screenshots/07-notepadpp-files-and-ocr/s03-every-eol-windows-cr-lf-unix-lf-macintosh-cr-mixed.jpg)

### Every EOL: Windows CR LF, Unix LF, Macintosh CR, mixed - cr only viewer

![Every EOL: Windows CR LF, Unix LF, Macintosh CR, mixed - cr only viewer](screenshots/07-notepadpp-files-and-ocr/s03a-every-eol-windows-cr-lf-unix-lf-macintosh-cr-mixed-cr-only-viewer.jpg)

### Odd / no extensions: .bak .cfg .conf .log.1 .out .nfo .text .config hosts

![Odd / no extensions: .bak .cfg .conf .log.1 .out .nfo .text .config hosts](screenshots/07-notepadpp-files-and-ocr/s04-odd-no-extensions-bak-cfg-conf-log-1-out-nfo-text-config-hosts.jpg)

### Odd / no extensions: .bak .cfg .conf .log.1 .out .nfo .text .config hosts - hosts no extension

![Odd / no extensions: .bak .cfg .conf .log.1 .out .nfo .text .config hosts - hosts no extension](screenshots/07-notepadpp-files-and-ocr/s04a-odd-no-extensions-bak-cfg-conf-log-1-out-nfo-text-config-hosts-hosts-no-extensio.jpg)

### Content corner cases: Hindi/emoji, tabs, 5 MB single line

![Content corner cases: Hindi/emoji, tabs, 5 MB single line](screenshots/07-notepadpp-files-and-ocr/s05-content-corner-cases-hindi-emoji-tabs-5-mb-single-line.jpg)

### Content corner cases: Hindi/emoji, tabs, 5 MB single line - minified json

![Content corner cases: Hindi/emoji, tabs, 5 MB single line - minified json](screenshots/07-notepadpp-files-and-ocr/s05a-content-corner-cases-hindi-emoji-tabs-5-mb-single-line-minified-json.jpg)

### Edge files: empty, whitespace, renamed binary, NUL bytes, duplicate upload

![Edge files: empty, whitespace, renamed binary, NUL bytes, duplicate upload](screenshots/07-notepadpp-files-and-ocr/s06-edge-files-empty-whitespace-renamed-binary-nul-bytes-duplicate-upload.jpg)

### Edge files: empty, whitespace, renamed binary, NUL bytes, duplicate upload - flagged files

![Edge files: empty, whitespace, renamed binary, NUL bytes, duplicate upload - flagged files](screenshots/07-notepadpp-files-and-ocr/s06a-edge-files-empty-whitespace-renamed-binary-nul-bytes-duplicate-upload-flagged-fi.jpg)

### Drop a Notepad++ file (UTF-16, no extension) into the KB folder

![Drop a Notepad++ file (UTF-16, no extension) into the KB folder](screenshots/07-notepadpp-files-and-ocr/s07-drop-a-notepad-file-utf-16-no-extension-into-the-kb-folder.jpg)

### Upload images and scans: PNG, JPG photo, thin-font photo, GIF, BMP, WEBP, TIFF, tiny, huge, transparent, EXIF, blank, corrupt, scanned PDF

![Upload images and scans: PNG, JPG photo, thin-font photo, GIF, BMP, WEBP, TIFF, tiny, huge, transparent, EXIF, blank, corrupt, scanned PDF](screenshots/07-notepadpp-files-and-ocr/s08-upload-images-and-scans-png-jpg-photo-thin-font-photo-gif-bmp-webp-tiff-tiny-hug.jpg)

### Upload images and scans: PNG, JPG photo, thin-font photo, GIF, BMP, WEBP, TIFF, tiny, huge, transparent, EXIF, blank, corrupt, scanned PDF - images indexed

![Upload images and scans: PNG, JPG photo, thin-font photo, GIF, BMP, WEBP, TIFF, tiny, huge, transparent, EXIF, blank, corrupt, scanned PDF - images indexed](screenshots/07-notepadpp-files-and-ocr/s08a-upload-images-and-scans-png-jpg-photo-thin-font-photo-gif-bmp-webp-tiff-tiny-hug.jpg)

### Image search results, image viewer with OCR text, scanned PDF and TIFF pages

![Image search results, image viewer with OCR text, scanned PDF and TIFF pages](screenshots/07-notepadpp-files-and-ocr/s09-image-search-results-image-viewer-with-ocr-text-scanned-pdf-and-tiff-pages.jpg)

### Image search results, image viewer with OCR text, scanned PDF and TIFF pages - image search

![Image search results, image viewer with OCR text, scanned PDF and TIFF pages - image search](screenshots/07-notepadpp-files-and-ocr/s09a-image-search-results-image-viewer-with-ocr-text-scanned-pdf-and-tiff-pages-image.jpg)

### Image search results, image viewer with OCR text, scanned PDF and TIFF pages - image viewer

![Image search results, image viewer with OCR text, scanned PDF and TIFF pages - image viewer](screenshots/07-notepadpp-files-and-ocr/s09b-image-search-results-image-viewer-with-ocr-text-scanned-pdf-and-tiff-pages-image.jpg)

### AI: screenshot to a text-only model (OCR), RAG answer from a whiteboard photo

![AI: screenshot to a text-only model (OCR), RAG answer from a whiteboard photo](screenshots/07-notepadpp-files-and-ocr/s10-ai-screenshot-to-a-text-only-model-ocr-rag-answer-from-a-whiteboard-photo.jpg)

### AI: screenshot to a text-only model (OCR), RAG answer from a whiteboard photo - agent screenshot ocr

![AI: screenshot to a text-only model (OCR), RAG answer from a whiteboard photo - agent screenshot ocr](screenshots/07-notepadpp-files-and-ocr/s10a-ai-screenshot-to-a-text-only-model-ocr-rag-answer-from-a-whiteboard-photo-agent.jpg)

### AI: screenshot to a text-only model (OCR), RAG answer from a whiteboard photo - agent rag from photo

![AI: screenshot to a text-only model (OCR), RAG answer from a whiteboard photo - agent rag from photo](screenshots/07-notepadpp-files-and-ocr/s10b-ai-screenshot-to-a-text-only-model-ocr-rag-answer-from-a-whiteboard-photo-agent.jpg)

### Text workbench: open Notepad++ files (encoding + EOL detection), save as UTF-8-BOM / CRLF

![Text workbench: open Notepad++ files (encoding + EOL detection), save as UTF-8-BOM / CRLF](screenshots/07-notepadpp-files-and-ocr/s11-text-workbench-open-notepad-files-encoding-eol-detection-save-as-utf-8-bom-crlf.jpg)

### Text workbench: open Notepad++ files (encoding + EOL detection), save as UTF-8-BOM / CRLF - workbench ansi

![Text workbench: open Notepad++ files (encoding + EOL detection), save as UTF-8-BOM / CRLF - workbench ansi](screenshots/07-notepadpp-files-and-ocr/s11a-text-workbench-open-notepad-files-encoding-eol-detection-save-as-utf-8-bom-crlf.jpg)

### Text workbench: open Notepad++ files (encoding + EOL detection), save as UTF-8-BOM / CRLF - workbench save

![Text workbench: open Notepad++ files (encoding + EOL detection), save as UTF-8-BOM / CRLF - workbench save](screenshots/07-notepadpp-files-and-ocr/s11b-text-workbench-open-notepad-files-encoding-eol-detection-save-as-utf-8-bom-crlf.jpg)

### MOP .txt export opens cleanly in Notepad++ (UTF-8-BOM, CR LF)

![MOP .txt export opens cleanly in Notepad++ (UTF-8-BOM, CR LF)](screenshots/07-notepadpp-files-and-ocr/s12-mop-txt-export-opens-cleanly-in-notepad-utf-8-bom-cr-lf.jpg)

### MOP .txt export opens cleanly in Notepad++ (UTF-8-BOM, CR LF) - mop dialog

![MOP .txt export opens cleanly in Notepad++ (UTF-8-BOM, CR LF) - mop dialog](screenshots/07-notepadpp-files-and-ocr/s12a-mop-txt-export-opens-cleanly-in-notepad-utf-8-bom-cr-lf-mop-dialog.jpg)

### MOP .txt export opens cleanly in Notepad++ (UTF-8-BOM, CR LF) - mop documents

![MOP .txt export opens cleanly in Notepad++ (UTF-8-BOM, CR LF) - mop documents](screenshots/07-notepadpp-files-and-ocr/s12b-mop-txt-export-opens-cleanly-in-notepad-utf-8-bom-cr-lf-mop-documents.jpg)

### Restart: OCR results cached (no re-OCR), everything still searchable (evidence card)

![Restart: OCR results cached (no re-OCR), everything still searchable (evidence card)](screenshots/07-notepadpp-files-and-ocr/s13-restart-ocr-results-cached-no-re-ocr-everything-still-searchable-evidence-card.jpg)
