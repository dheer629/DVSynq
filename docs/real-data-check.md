# Check with real data

DVSynq 1.4.1, 29 December 2026. Data that DVSynq had not been written for, compared with an independent answer: the meaning recorded by others, the labels of experts, `grep`, or a second calculation.

## Real programs, shells and documents

New in 1.4.1. The answer always comes from another program.

| What | Real data | Compared with | 1.4.0 | 1.4.1 |
|---|---|---|---|---|
| Prompt recognised | All 143 themes of [Oh My Zsh](https://github.com/ohmyzsh/ohmyzsh), in a real repository | | 48 | **93** |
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

First done with 1.1.53 on 27 December 2026. The logs, tables and the search of the builder were repeated with 1.4.1, with the same results.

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

- **Helm, Flux, Argo CD and Terraform commands** were checked for syntax and safety colour, not run.
- **Brain with a live account** was not repeated for 1.4.1.
- **Windows:** these checks run on Linux. On Windows, GitHub builds the program, installs it and starts it.
- **Docker** commands were not run. Their tables are checked with samples.

## Do it again

```bash
python tests/e2e/realdata_sweep.py --out results     # fetches the data at fixed versions
python tests/e2e/realuse_sweep.py --out results      # needs zsh vim nano less mc tmux git
python tests/e2e/cluster_check.py                    # needs a Kubernetes cluster you can discard
```

The data is not part of this repository. All three run on GitHub for every push.
