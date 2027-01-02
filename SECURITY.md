# Security and privacy

## Report a vulnerability

Please do not describe it in a public issue. Contact the maintainer through the profile linked in the [README](README.md). Include the version, the steps and the impact. Remove real host names and credentials.

Fixes are made in the latest release.

## Where your data is

DVSynq has no server of its own, sends no usage data, and looks for a new version only when you click on it. Sessions, history, documents and settings stay [on your PC](docs/files-and-settings.md).

| Data | Protection |
|---|---|
| Passwords, API keys, sign-in tokens | Encrypted with Windows DPAPI for your Windows account |
| Exported configuration | Secrets are left out, or encrypted with your passphrase (PBKDF2-SHA256 with 600,000 rounds, AES) |
| Logs, documents, conversations, command history | **Not encrypted.** They can contain sensitive output. |
| What you choose often in the box at the top | **Not encrypted.** Names of sessions, saved commands and features, and how often. No addresses or questions typed there. `forget` empties it |

DVSynq listens only on `127.0.0.1`, and its window needs a random token for each start.

## What DVSynq defends against

| Attack | What stops it |
|---|---|
| A web page or another program on your PC talks to DVSynq | A random token for each start. Requests of other pages and under other names are refused. |
| Hostile text from a server, a file or the AI becomes code in the window | The window runs only the script files of DVSynq. Text stays text. |
| A hostile file that you attach and open | It opens without scripts and without access to DVSynq. |
| A server sends file names that lead out of your download folder | Names are changed to plain ones, and no file is lost. |
| Somebody pretends to be your server | [Server keys](docs/sessions.md#the-key-of-a-server). A changed key stops the connection before the password is sent. |
| A session list or configuration of somebody else | Programs in it need your yes. Protections are not weakened, and saved passwords do not go to a new address. |
| A copied command that is not what it looks like | Hidden characters are taken out. Several lines are shown before they are pasted. |
| Text in a log or web page gives orders to Brain | Every command, every web address that you did not name, every address in your network and every file that can hold keys needs your approval. |

[security_sweep](docs/testing.md) carries out these attacks before each release.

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

Commands *you* send from the command bar, snippets, MultiExec and scripts run with your rights. DVSynq asks before a red command goes to several terminals or to a [production system](docs/devops-tools.md#production-guard). That question goes by the text of the command: it cannot see into scripts, aliases or full-screen programs. The switch **NORMAL** at the top, or marking a session as not production, removes it.

## How a release is built

The program is built on GitHub from the public source, with the exact version and SHA-256 of every Python package ([requirements.lock](requirements.lock)) and of the build steps. The same files are then tested and published, and only when every test passed. `DVSynq-<version>.cdx.json` beside the release lists the parts. Every Monday, and before every release, the packages are compared with the public lists of known weaknesses.

## Known limits

- Release builds are not code-signed. Compare the checksum before you install.
- A new server that is not marked as production is trusted on the first connection, and its key is shown. **Settings → General → New servers** can ask every time.
- DVSynq runs with your Windows account. A hostile program that already runs under your account can read what you can read.
- The program contains Pillow 13.0.0. Its known weakness CVE-2026-137940 is in a function that DVSynq does not use. No corrected version existed when this was written.
- The JWT decoder does not verify signatures.
