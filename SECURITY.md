# Security and privacy

## Report a vulnerability

Please do not describe it in a public issue. Contact the maintainer through the profile linked in the [README](README.md). Include the version, the steps and the impact. Remove real host names and credentials.

Fixes are made in the latest release.

## Where your data is

DVSynq has no server of its own and sends no usage data. Sessions, history, documents and settings stay [on your PC](docs/files-and-settings.md).

| Data | Protection |
|---|---|
| Passwords, API keys, sign-in tokens | Encrypted with Windows DPAPI for your Windows account |
| Exported configuration | Secrets are left out, or encrypted with your passphrase (PBKDF2-SHA256 with 600,000 rounds, AES) |
| Logs, documents, conversations, command history | **Not encrypted.** They can contain sensitive output. |

DVSynq listens only on `127.0.0.1`, and its window needs a random token for each start.

## What Brain sends to an AI provider

Your messages, and the terminal output, files and documents Brain reads for your task. Known secrets are redacted and subscriber identifiers are masked first. **Masking cannot catch everything**, and host names, user names and addresses are sent.

- Free or public models may keep or train on what you send. Read the provider's terms.
- For customer or confidential systems, use a provider your organisation approved, or a [model on your own PC](docs/ai-providers.md#ai-on-your-own-pc).
- [Safe diagnosis](docs/brain.md#safe-diagnosis) shows the exact lines before anything is sent.

To send nothing at all, click **AI ON** next to the logo, so that it says **AI OFF**. DVSynq then refuses every AI request, also from the command line. See [Turn AI off](docs/brain.md#turn-ai-off).

## How commands are controlled

- **No hidden commands.** Every command DVSynq runs on a host is typed into a terminal where you see it. There is no background command channel. Two things use the open SSH connection without a command line: SFTP, and the data of an SCP copy, which is announced in the terminal.
- Every shell command from Brain needs your approval, in every mode and in the console. The only exception is one you give yourself for read-only commands, in one terminal, until the task ends.
- Brain opens a session only after you approve it. The engine refuses any other attempt.
- DVSynq classifies commands with its own rules, not with the AI. Unknown commands count as changes.
- Brain cannot change its own approval, masking or provider settings.
- The rules reduce mistakes. They do not replace reading the command.

Commands *you* send from the command bar, snippets, MultiExec and scripts run with your rights. DVSynq warns about dangerous commands to several hosts, and asks before a red command on a [production system](docs/devops-tools.md#production-guard). That question goes by the text of the command: it cannot see into scripts, aliases or full-screen programs. Turning it off, or marking a session as not production, removes it.

## Known limits

- Release builds are not code-signed. Compare the checksum before you install.
- A host key is trusted on the first connection. Check the fingerprint with the owner for important servers.
- The JWT decoder does not verify signatures.
