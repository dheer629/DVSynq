# AI Agent

## Providers
Select a provider in Settings → AI agent. Choose its model, test the connection and save. Check the account and endpoint before sending data. Save any proxy and CA file changes before starting browser sign-in.

- OpenRouter, OpenAI, Gemini and Azure OpenAI offer browser authorization. Availability depends on your account and application registration. For Azure specify the deployment name.
- Anthropic, Groq, DeepSeek, Mistral, xAI, Together, Perplexity, Fireworks and Cerebras use provider credentials.
- Ollama, LM Studio and custom endpoints use your configured server. Verify its address and authentication requirements.

## Turn AI features off or on
Click AI on, at the bottom right in the status bar. It then says AI off, and in DevOps mode every open tab shows NO AI. Also in Tools → AI features and Settings → AI agent. Off: no Brain panel, no AI buttons, menu entries or shortcuts, and nothing is sent to an AI provider. Everything else works as before. Settings, keys and conversations are kept and come back when it is turned on.

## Modes
AI shell commands require approval in every mode, including Auto. Review the complete command and selected terminals. Edited commands require a new review. Rejection cancels execution. Approved shell commands appear in the target terminals.

- Read-only blocks changes. Allowed shell reads still require approval.
- Ask before changes requests approval for changes.
- Auto can perform eligible non-terminal steps automatically. Dangerous operations still require approval.
- Manual typing, mirrored typing, file operations and background checks use separate controls.

## Colours of commands
Green only reads. Yellow changes something. Red destroys something or can cut your connection: every rm, terraform destroy, git reset --hard, docker volume prune, systemctl stop. Red always asks, also in auto mode. The rules can be wrong: read the command, also when it is green.

## Safe diagnosis
Use Tools → Diagnose → Check only the text for evidence-only incident review. Inspect the numbered, masked lines locally. Only approve sending the preview to your selected provider if permitted. This view has no shell or agent tools. Check cited lines, alternative explanations and missing evidence before any remediation.

## What the agent can do
Sessions and folders, connect by address, open/close/duplicate tabs, run approved commands in visible terminals, parallel commands on many tabs, read the screen, wait for output, send keys (interactive menus, sudo prompts), Kubernetes health sweep, pod logs with digest, log search/digest/find, trace an ID across hosts and namespaces, SFTP list/read/write/transfer, tunnels with Tunnel Doctor (diagnose + guided fixes), network tools, snippets, macros, Python scripts, layouts, settings, external launchers, knowledge base search/save, MOP/runbook creation, HTML reports, JWT decoding.

## Privacy
Review prompts, logs, attachments and retrieved passages before sharing them. Masking can miss secrets and subscriber identifiers. Keep sensitive data out of prompts and exports.

## Good prompts
- "Check pods in namespace shop on context prod-cluster and explain any CrashLoopBackOff"
- "My tunnel to 6443 fails, fix it"
- "Trace session id abc123 across all open tabs"
- "Analyze /var/log/messages on this host for the last hour"
- "Make a MOP in txt and pdf of the commands we ran"
- "Check the attached MOP" or "Validate the upgrade MOP in my knowledge base"
- "Open all sessions in folder PROD/ALPHA in grid view and run uptime on all"

## Explain selection
Select text in a terminal and press Ctrl+Shift+E (or right-click → Explain with AI).

## Natural language to command
In the command bar (View → Command bar) type `# show pods not running in all namespaces` and press Enter. The command is inserted for review.
