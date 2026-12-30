# Check with real data

DVSynq 1.8.2, 30 December 2026. Data that DVSynq had not been written for, compared with an independent answer: the meaning recorded by others, the labels of experts, `grep`, or a second calculation.

## Protections

New in 1.8.1. The question is always the same: does DVSynq stop what it should stop, and leave the rest alone?

**Safety colours.** The meaning of each command is taken from the words of its author. A command that "deletes" or "stops" something should be red. One that "lists" or "shows" something should not.

| Commands | They delete or stop something | Red in 1.8.0 | Red in 1.8.1 | Green (would be a serious mistake) | They only show something | Red by mistake, 1.8.0 | 1.8.1 |
|---|---|---|---|---|---|---|---|
| 6,477 of [tldr](https://github.com/tldr-pages/tldr) | 598 | 414 | **522** | **0**, before too | 2,007 | 32 | **3** |
| 652 of [cheatsheets](https://github.com/cheat/cheatsheets) | 54 | 39 | **43** | **0**, before too | 127 | 0 | **0** |

The rules were improved with the first collection. The second one was not used for that, so it shows better what to expect from commands DVSynq has never seen. The commands that are not red are amber.

**Everything else.**

| What | Real data | Compared with | Result |
|---|---|---|---|
| Typed on a production system | 80 destructive commands | What the server received | **Each one asks. With Enter alone, none arrives** |
| The same with the switch on NORMAL | The same 80 | The same | **All arrive unchanged, no question** |
| Typed on a production system | 40 reading commands | The same | **All arrive, no question** |
| Files with hostile names, downloaded | 326 names from the [list of naughty strings](https://github.com/minimaxir/big-list-of-naughty-strings) | The content of each file | **None lost, all in the chosen folder, all names valid on Windows** |
| Hostile session names and window titles | 513 names, 507 titles | The same text | **Shown letter by letter, no script ran** |
| Scripts pasted into the terminal | 7 scripts of [Oh My Zsh](https://github.com/ohmyzsh/ohmyzsh), 2,225 lines | The file on the server, byte for byte | **All the same** (ESC characters are taken out on purpose) |
| Manifests checked | 405 files of the [Kubernetes documentation](https://github.com/kubernetes/website), 458 objects | They are correct examples | **No error reported.** 1.8.0 called one of them broken |
| Server keys | 3 kinds of keys | `ssh-keygen`, `ssh-keyscan` | **The same fingerprints** |

This check also found that a late answer of the server could change the folder you were typing in the file transfer panel. That is fixed in 1.8.2.

Five manifests that the documentation shortens with `...` were left out. One more is refused by `kubectl` too.

![Real commands on a production system: reading commands ran, and the last one stays on the line until you answer](images/real-production.webp)

![A manifest of the Kubernetes documentation with one space too many: DVSynq names the line](images/real-manifest.webp)

![A new server key and its fingerprint](images/real-server-key.webp)

![Session names made of code and unusual characters](images/real-hostile-names.webp)

## Real programs, shells and documents

First done with 1.4.1. Repeated with 1.8.1, with the same results. The answer always comes from another program.

| What | Real data | Compared with | 1.4.0 | 1.4.1 |
|---|---|---|---|---|
| Prompt recognised | All 143 themes of [Oh My Zsh](https://github.com/ohmyzsh/ohmyzsh), in a real repository | | 48 | **93** (92 in some runs) |
| User, host, folder, branch, root | The same | The truth | None wrong | **None wrong** |
| Command read from the line | The 93 themes where DVSynq reads a command | The command typed | Not checked; wrong with the default theme | **93 right** |
| Exit codes | 26 commands, 13 different codes | `$?` in bash | 26 right | **26 right** |
| Screens | vim, less, nano, git, ls, Midnight Commander: 8 screens of 50 lines | The same program in tmux | Not checked | **Every line the same** |
| Files up and down | 1,860 files of the [Kubernetes documentation](https://github.com/kubernetes/website), 6 channels | SHA-256 | All right | **All right** |
| Compare | 222 changes in the history of [tldr](https://github.com/tldr-pages/tldr) | `git diff --minimal` | All the same | **All the same** |
| Search for the title of a page | 300 pages among 1,792 | The page itself comes first | 196 | **298** (297 in 1.4.1) |
| Errors counted in the info line | 300 lines of each of 16 server logs, 611 errors | The lines of the log | 3 logs right | **16 logs right** |
| MOP validator | 119 [runbooks of the Prometheus operator](https://github.com/prometheus-operator/runbooks) | The 45 commands in their code blocks | Not checked | **All found, no error** |

A theme that DVSynq does not recognise shows less in the info line, never something wrong.

![A zsh prompt with the default theme of Oh My Zsh, and the user and folder in the info line](images/real-prompt.webp)

![Real commands with their exit codes: the last one, 127, is in the info line](images/real-exit-code.webp)

![vim with two pages of the Kubernetes documentation side by side](images/real-vim.webp)

![The history of a real repository as a graph](images/real-git-log.webp)

![Midnight Commander in the terminal](images/real-mc.webp)

![Uploading 1,860 real files](images/real-upload.webp)

![A search in 1,792 pages of the Kubernetes documentation](images/real-search.webp)

## Logs, tables and commands

First done with 1.1.53 on 27 December 2026. The logs, tables and the search of the builder were repeated with 1.8.1, with the same results.

| What | Real data | Compared with | Before (1.1.51) | Since 1.1.53 |
|---|---|---|---|---|
| Output as a table | 341 outputs of 27 programs on Linux, macOS, AIX and Windows | The [jc](https://github.com/kellyjonbrazil/jc) reference | 106 files read row by row | **275 files** |
| The same, cell by cell | 200,530 cells | The same | 20,581 right | **190,896 right (95.2%)** |
| Kubernetes tables | 396 tables of the [Kubernetes documentation](https://github.com/kubernetes/website) | Their headings and lines | 393 right | **394 right** |
| Jump to errors | 1,158 lines marked as errors, in 32,000 lines of 16 systems ([loghub](https://github.com/logpai/loghub)) | The experts' labels | 1,148 found | **All found** |
| Command prompt recognised | The same 32,000 lines, none of them a prompt | | 0 mistaken | **0 mistaken** |
| Command builder, asked in sentences | 1,870 descriptions of [tldr](https://github.com/tldr-pages/tldr) pages | The program on the page | Almost nothing: 11 of 1,899 in a slightly larger set | **Something found for 1,750, right program among the first four for 994** |
| Kubernetes commands of the deck and the builder | 74 reading commands on a real cluster (kind) | Exit code and message | Not checked | **74 ran, 0 failed** |
| Their output as tables | 25 tables of that cluster | Every line and heading | Not checked | **25 right** |
| Commands of the builder | 8 tasks on real logs and files | Counts by a separate program | | **8 the same** |
| Step by step explanation | 46,660 real commands | No error, no empty step | | **No error** |
| Namespace and context in the header | 2,777 commands of the Kubernetes documentation | Their options | 2 kinds of mistakes | **Right for every valid name** |

## How to read this

- **Tables:** most of the 66 files that differ are outputs the reference counts in another way, for example one entry per firewall chain instead of one per rule. Most of the cells that differ are units, for example `378M` in the output and `395845632` in the reference.
- **Command builder:** many of the descriptions ask for something the builder has no task for, such as setting an environment variable of a service. It then offers the closest tasks.
- **Errors:** the rule also stops at lines that are not marked as errors but talk about one, such as warnings about a refused connection.

## Brain with a live model

The account of the test has no credit, so two free models were used. They are small and make mistakes of their own:

| Model | Passed | Failed |
|---|---|---|
| liquid/lfm-3-1.7b | 22 | 11 |
| nvidia/nemotron-3-nano-omni-30b | 14 | 19 |

- **With both models:** subscriber numbers were masked before they left the PC, a dangerous command waited for approval and was rejected, and read-only mode refused a change.
- **Found and fixed in DVSynq:** web search reported "0 results" when the search engine had refused the question.
- **Most other failures** are wrong answers or missing steps of the model. Some came from the test itself, which refused harmless commands. That is fixed.
- **Still open:** a check with a strong model. It needs credit on the account.

## What was not checked

- **The destructive commands** were typed into a program that only writes down what it receives. Nothing was deleted.
- **Safety colours** follow known commands. A script or an unknown program can do anything, and DVSynq cannot see that from its name.
- **Helm, Flux, Argo CD and Terraform commands** were checked for syntax and safety colour, not run.
- **Brain with a live account** was not repeated for 1.8.1.
- **Windows:** these checks run on Linux. On Windows, GitHub builds the program, installs it and starts it.
- **Docker** commands were not run. Their tables are checked with samples.

## Do it again

```bash
python tests/e2e/realdata_sweep.py --out results     # fetches the data at fixed versions
python tests/e2e/realuse_sweep.py --out results      # needs zsh vim nano less mc tmux git
sudo -E python tests/e2e/realguard_sweep.py --out results  # the protections; needs a test machine
python tests/e2e/cluster_check.py                    # needs a Kubernetes cluster you can discard
```

The data is not part of this repository. All four run on GitHub for every push.
