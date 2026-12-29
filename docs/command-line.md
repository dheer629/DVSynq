# Command line

Setup can add `dvsynq` to your PATH. Open a new console after installing. Session names are not case-sensitive, and `Folder/Name` works too. Put names with spaces in quotes.

| Command | Purpose |
|---|---|
| `dvsynq` | Opens the window |
| `dvsynq connect web-01` | Opens a session in the window |
| `dvsynq sessions` | Lists saved sessions. Add `--json` for scripts. |
| `dvsynq kube web-01 -n shop` | Kubernetes health sweep |
| `dvsynq kube web-01 logs -n shop --pod web-0` | One check: `nodes`, `pods`, `notrunning`, `restarts`, `events`, `top`, `deploy`, `svc`, `pvc`, `logs`, `previous`, `describe` or `contexts` |
| `dvsynq monitor web-01 web-02` | Load, memory and disk. Add `--watch 30` to repeat. |
| `dvsynq sftp web-01 ls /var/log` | Lists a remote folder |
| `dvsynq sftp web-01 get /var/log/messages C:\Temp\messages` | Downloads a file |
| `dvsynq sftp web-01 put C:\Temp\fix.yaml /home/ops/fix.yaml` | Uploads a file. `dvsynq scp` uses SCP. |
| `dvsynq check-mop upgrade.docx` | [Checks a procedure](knowledge-and-documents.md#check-a-procedure-before-the-change). Exit code 1 when something must be fixed. `--reference`, `--report`, `--strict` and `--json` are optional |
| `dvsynq history kubectl --unique` | Searches the command history |
| `dvsynq config` | Shows the settings. `--path` prints the file. |
| `dvsynq version` | Shows the version |

`dvsynq --help` lists everything.

## Brain in the console

| Command | Purpose |
|---|---|
| `dvsynq ai --session web-01` | A conversation. `/exit` ends it. |
| `dvsynq ask "Why are my pods restarting?" --session web-01` | One question |
| `dvsynq ask "Compare app.conf" -s web-01 -s web-02` | A question about several sessions |
| `dvsynq ask "Find the root cause" --attach C:\Temp\app.log` | A question about a file |
| `dvsynq ask "..." --provider "Ollama (this PC:11434)"` | Uses another provider once |
| `dvsynq login "Company AI gateway"` | Signs in to a custom API. Also `--status` and `--logout`. |

Commands ask `approve? [y/N]` in the console. `--yes` does not approve shell commands, and without an interactive console they are refused. `--mode readonly`, `ask` or `auto` sets the mode for one run.

These commands stop with a message when [AI features are turned off](brain.md#turn-ai-off).

## Back up and restore

```powershell
dvsynq config --export D:\backup\dvsynq.json --passphrase "my pass phrase"
dvsynq config --import D:\backup\dvsynq.json --passphrase "my pass phrase"
dvsynq config --import D:\backup\dvsynq.json --skip-secrets
dvsynq config --import D:\backup\dvsynq.json --replace
```

A passphrase on the command line can be stored in the history of your shell.

## Exit codes

| Command | Code |
|---|---|
| `dvsynq monitor` without `--watch` | 0 OK, 1 warning, 2 critical |
| `dvsynq kube` health sweep | 1 when pods are not running |
| `DVSynq.exe --smoke` | 0 when the installation is complete |
