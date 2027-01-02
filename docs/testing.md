# Testing

The [test report](test-report/README.md) shows every feature, every test case with its steps, the checked results and pictures. It also says what is not covered.

## The validation kit

One command runs everything and writes one page with the results:

```bash
python tests/kit.py --out /tmp/kit            # code checks, unit tests, every suite: about 90 minutes
python tests/kit.py --quick                   # the most important ones: about 20 minutes
python tests/kit.py --only keys journeys      # some suites
python tests/kit.py --busy --only security   # with every processor busy, as on a slow PC
python tests/kit.py --resume --out /tmp/kit   # go on where it was stopped
```

`validation.html` shows each test case with its checks. It also shows what the tests reached: addresses of the program, tools of the AI assistant, functions of the window, and lines of each file. What was not reached is listed, not hidden. A suite that passes only at the second try is named.

Use a Linux machine that you can throw away. The kit makes accounts and SSH servers on it.

### On your own Windows PC

`DVSynq-Validation-Kit-….zip` is beside each [release](https://github.com/dheer629/DVSynq/releases/latest). Unpack it and double-click **Validate.cmd**. In about two minutes it checks the installed program: the self test with SSH, files and a tunnel, cmd and PowerShell, the import of your own PuTTY and SuperPuTTY sessions, the encryption of passwords, the backup and the serial ports. It works in a folder of its own, opens no session and sends nothing. The result is `DVSynq-check.html`.

`Checklist.csv` has what only a person can check: your servers, a serial device, two screens, sleep and wake.

## The suites

| Suite | Covers |
|---|---|
| `tests/` | Logic, imports, keys, risk rules, sign-in, storage |
| `complete_sweep` | Every menu entry, shortcut, setting, session page, text tool, button and connection type |
| `brain_tools_sweep` | Every tool of the AI assistant, with its real effect |
| `dvsynq_sweep` | Every panel and the `dvsynq` command |
| `ui_sweep` | Sessions, tabs, search, text tools, themes, settings |
| `chat_sweep` | Queue, Send now, approval cards, colours, opening sessions, versions, reload |
| `aiswitch_sweep` | AI features off: nothing AI is left in the window, no request leaves, all else works. On again: all is as before |
| `future_sweep` | Info line, futuristic look and the ten new themes: values are true, no line is hidden, large output is as quick as without them, contrast of every text |
| `times_sweep` | Times beside terminal lines and in log files: the time of Enter, the same clock for both, other widths, clear, full-screen programs, reload, 120,000 lines, copy and export |
| `box_sweep` | The box at the top: typing mistakes, habits, only hosts, commands or features, every single setting, old commands, more to do with a result, 5,000 sessions |
| `slim_sweep` | The default window: the box at the top, menus, windows with pages, Diagnose, Multi-tab. Nothing chosen in the box runs by itself |
| `devops_sweep` | Command library, Ctrl + click, tables and JSON, production guard, time, context and jumping. Nothing runs by itself |
| `help_sweep` | The Help window: every tab, the search, every button, all menu entries explained, with and without AI |
| `realdata_sweep` | Real public data: server logs of 16 systems from [loghub](https://github.com/logpai/loghub) command pages from [tldr](https://github.com/tldr-pages/tldr) and command outputs from [jc](https://github.com/kellyjonbrazil/jc), fetched at fixed versions. Transfer, terminal, filter, log analysis, Safe diagnosis, Memory search, session log, tables, errors, names and the search of the command builder are compared with the files, `grep` and the experts' labels |
| `realuse_sweep` | Real programs and documents: all Oh My Zsh themes, exit codes, screens of vim, less, nano, git and Midnight Commander against tmux, 1,860 files both ways, compare against git, search in the Kubernetes documentation, real runbooks |
| `icons_sweep` | The icon of every kind of session, choosing one, folders that are renamed, pins, icons readable in every theme |
| `random_sweep` | Two windows never share their fields, an open window has the keyboard, and a random user clicks, types and drags for minutes (`--seed` repeats a run) |
| `motion_sweep` | The movements of the window and how they end, press and hold with mouse and keyboard, motion off and as Windows says |
| `files_sweep` | Editing, renaming and dropping files never destroys anything unasked, each of two remote tunnels reaches its own service, a file name that is a command, every menu action |
| `realguard_sweep` | The protections with real data: the safety colours against the descriptions of 32,000 commands, real destructive commands typed on production, hostile names, real scripts pasted, manifests, server keys |
| `tabs_sweep` | DevOps mode and Normal mode, facts on the tabs: Kubernetes context from commands, shells and prompts, running and failed commands, root, another host, contrast in every theme. With the real `kubectl` on GitHub |
| `checks_sweep` | Health sweep, blocker of Flux and Helm, certificates, YAML. On GitHub with a real cluster, Flux objects, an account that may read one namespace only, and the real `kubectl` and `helm` |
| `security_sweep` | Hostile files, pages, servers and pastes, new and changed server keys, configuration files of others, and the questions before red commands. In a real browser, with real OpenSSH |
| `hover_sweep` | Opens every window and fails when a button, field, option or menu entry has no help text |
| `cluster_check` | Every reading Kubernetes command of the deck and the builder on a real cluster, and its output as a table. Runs on GitHub |
| `capture_sweep` | Screenshots, hiding and blacking out, export of chats and terminal output |
| `keys_sweep` | A key on every menu entry, button and option. Types every one of them |
| `export_sweep` | Every kind of screenshot and export in every type. Opens each file and reads it back |
| `ai_helpers_sweep` | All 16 provider protocols, approval modes, attachments |
| `features_130_sweep` | Formatting, Page view, mirrored typing, Safe diagnosis |
| `tunnel_import_sweep`, `tunnel_matrix_sweep` | Imports and every kind of tunnel, with real traffic |
| `journeys_sweep` | Long ways through the program, as its own process: a move to a new PC, a change at night from the plan to the report, kill -9 while it writes, a full disk, a bad line, two windows, 5,000 sessions and 30 busy terminals, names in every script |
| `gaps_sweep` | What the kit showed as never reached, and every address of the program with 1,500 wrong requests, in a cage where it cannot write anywhere else |
| `putty_options_sweep` | Every option of the session window, set by hand there and in Change Settings of an open tab, and what it does to a real connection: 8 character sets, 5 types of proxy, tunnels, X11. Every key inside vim, nano and full-screen programs. `--xml FILE` takes the sessions of your own SuperPuTTY export, in a closed lab that has its addresses |
| `superputty_sweep` | A whole SuperPuTTY setup moved over: more than 170 sessions, each on its own address, tunnels, sessions behind other sessions, every PuTTY setting and what it does, serial lines, a dead line |
| `rag_sweep`, `npp_ocr_sweep` | Document search, encodings, text recognition |
| `run_e2e` | Questions to a live AI model. Needs an API key |

`complete_sweep` and `brain_tools_sweep` read the list of menu entries and tools from the running app, and fail when one of them has no test.

## Windows

GitHub builds the program once for every push, and tests exactly the files that the release gets. It installs them on a Windows machine and uses its real window (`tests/windows/gui_e2e.py`): PowerShell, cmd and Git Bash, the clipboard, files with long names and other alphabets, PuTTY sessions in the registry, the file dialogs, a tunnel, every menu action, closing and starting again.

## Run the tests

It also makes a real update (`tests/windows/update_check.ps1`): the published version is installed, gets a session with a tunnel and a password, and stays open. The new installer goes over it. Everything must still be there. At the end it removes the program: PATH and shortcuts must be clean, and your data must stay.

The release is published by the last job, `tools/publish.sh`, only when every other job is green.

Unit tests run on Windows and Linux:

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q tests
```

The scenario suites need a Linux machine you can discard. They create accounts and start SSH servers. [The test report](test-report/README.md#run-it-yourself) lists the packages.

```bash
bash tests/e2e/run_all.sh /tmp/results                  # everything, about 45 minutes
bash tests/e2e/run_all.sh /tmp/results chat_sweep       # one suite
python tools/make_test_report.py /tmp/results           # writes docs/test-report
```

A new scenario needs a line in `tests/test_cases.txt`. GitHub Actions runs all suites for every push, with a real Kubernetes cluster, and attaches the results to the release.
