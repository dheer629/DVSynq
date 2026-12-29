# Files and settings

Your data is in `%APPDATA%\DVSynq`. **Help → Open data and log folder** opens it. To use another folder, set the environment variable `DVSYNQ_HOME` or start `DVSynq.exe --data-dir D:\DVSynqData`.

| File or folder | Contents |
|---|---|
| `dvsynq.yaml` | Settings. You can edit it while DVSynq is closed. A damaged file is set aside and DVSynq starts with defaults. |
| `sessions.json`, `identities.json`, `tunnels.json`, `snippets.json`, `macros.json`, `layouts.json` | Your sessions and what belongs to them |
| `secrets.json` | Passwords (also of proxies) and API keys, encrypted with Windows DPAPI |
| `known_hosts` | Keys of the servers you connected to |
| `keys\` | Private keys you imported |
| `dvsynq.db` | Command history |
| `kb\` | Your documents for Memory |
| `documents\` | Procedures, cheat sheets and reports |
| `scripts\` | Python scripts |
| `logs\` | Session logs and the start-up log |
| `agent\` | Conversations with Brain |
| `backups\` | Configuration saved before each import |

**Logon actions, startup commands and notes of a session are stored readable** in `sessions.json`. Do not put a password there. Save it in the session or in the credential vault.

DPAPI ties secrets to your Windows account. Copying the folder to another PC does not carry your passwords with it. Use [export and import](sessions.md#back-up-and-move-to-another-pc) with a passphrase instead.

Logs, documents and conversations are not encrypted. Restrict access to the folder if several people use the PC.

## Start options

| Option | Purpose |
|---|---|
| `--open web-01` | Opens a session |
| `--browser` | Uses an Edge or Chrome window instead of the built-in one |
| `--data-dir PATH` | Uses another data folder |
| `--smoke` | Checks the installation and exits |
| `--selftest` | Runs a longer self test |
| `--version` | Shows the version |
