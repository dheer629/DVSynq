# Test report: DVSynq 1.1.56

> The browser tests ran on the same program code just before the version number was raised, so a few results and pictures still show 1.1.55. Only the version number, the package limits and the documents changed afterwards; the unit tests were repeated on 1.1.56.

**350 of 351 test cases passed**, 0 failed, 1 skipped. 2119 single results were checked.

Run on 2026-12-28 10:00 on Linux, after commit `5e54e41`. Unit tests: 726 passed, 4 skipped.

- [Feature list](features.md): every menu entry, setting, shortcut, AI tool and command
- [test-cases.csv](test-cases.csv): all test cases with steps and results, for Excel or a test management tool

## Results

| Area | Test cases | Results checked | Passed | Failed | Skipped |
|---|---|---|---|---|---|
| [Start, look and window](start-look-and-window.md) | 49 | 354 | 49 | 0 | 0 |
| [Keys on every button and option](keys-on-every-button-and-option.md) | 13 | 191 | 13 | 0 | 0 |
| [Screenshots and exports in every type](screenshots-and-exports-in-every-type.md) | 6 | 47 | 6 | 0 | 0 |
| [Sessions and settings](sessions-and-settings.md) | 30 | 139 | 30 | 0 | 0 |
| [Connections](connections.md) | 14 | 48 | 14 | 0 | 0 |
| [Terminal](terminal.md) | 31 | 167 | 31 | 0 | 0 |
| [Several terminals at once](several-terminals-at-once.md) | 10 | 52 | 10 | 0 | 0 |
| [Automation](automation.md) | 8 | 30 | 8 | 0 | 0 |
| [Files](files.md) | 13 | 50 | 13 | 0 | 0 |
| [Tunnels and proxies](tunnels-and-proxies.md) | 27 | 96 | 26 | 0 | 1 |
| [Kubernetes and monitoring](kubernetes-and-monitoring.md) | 5 | 25 | 5 | 0 | 0 |
| [Tools and documents](tools-and-documents.md) | 12 | 64 | 12 | 0 | 0 |
| [Knowledge base and history](knowledge-base-and-history.md) | 28 | 124 | 28 | 0 | 0 |
| [AI assistant: chat](ai-assistant-chat.md) | 23 | 86 | 23 | 0 | 0 |
| [Real public data](real-public-data.md) | 11 | 58 | 11 | 0 | 0 |
| [Futuristic look](futuristic-look.md) | 5 | 25 | 5 | 0 | 0 |
| [Help window](help-window.md) | 6 | 76 | 6 | 0 | 0 |
| [MOP validator](mop-validator.md) | 5 | 29 | 5 | 0 | 0 |
| [DevOps tools](devops-tools.md) | 7 | 61 | 7 | 0 | 0 |
| [AI features off and on](ai-features-off-and-on.md) | 5 | 102 | 5 | 0 | 0 |
| [AI assistant: safety](ai-assistant-safety.md) | 10 | 64 | 10 | 0 | 0 |
| [AI assistant: every tool](ai-assistant-every-tool.md) | 19 | 132 | 19 | 0 | 0 |
| [AI providers](ai-providers.md) | 6 | 51 | 6 | 0 | 0 |
| [Command line](command-line.md) | 8 | 48 | 8 | 0 | 0 |

## How complete the tests are

Measured while the tests ran, not estimated:

| Part | Reached by the end-to-end tests |
|---|---|
| Tools of the AI assistant | 77 of 77 (100%) |
| API addresses | 89 of 99 (89%) |
| Functions of the interface | 2216 of 2476 (89%) |

The rest is mostly error handling, rare cases and shortcuts to functions that a test reached another way. The addresses not reached are browser sign-ins with real provider accounts, the Windows file window, and a few that only scripts use. Unit tests cover the sign-ins against a local server.

Tests without a window, such as most tunnel tests, have no picture.

## What was real

| Part | Used in the test |
|---|---|
| SSH, SFTP, SCP, tunnels | Real OpenSSH servers on the test machine: forwarding on, forwarding off, no SFTP, keys only. Real traffic and checksums |
| Telnet, raw TCP, serial, X11, SSH agent | A real Telnet server, a TCP service, a pair of serial ports, a real X server and program, a real SSH agent |
| Files and documents | Real PDF, Word, Excel, PowerPoint, pictures, scans and text files in many encodings |
| Imports | PuTTY, SuperPuTTY, MobaXterm, SecureCRT and OpenSSH files, and `.ppk` and `.pem` keys |

All names, hosts and people in the pictures are invented.

## What was not real, and what is not covered

- **AI answers.** A scripted model answered, so that every tool, card and rule could be tested the same way each time. The quality of a real model's answers was not tested.
- **AI provider accounts.** All 16 providers were tested against a local server that checks the request. No request went to the providers themselves.
- **Kubernetes.** On this machine, sample cluster data answered `kubectl`. GitHub Actions runs the same tests on a real cluster.
- **Remote Desktop, VNC, PuTTY and WinSCP.** The test checks that DVSynq starts the program with the right command. The programs were stand-ins.
- **Windows.** GitHub Actions builds the installer, runs the unit tests on Windows and starts the installed app. There it also taps Alt in the real window, puts a picture on the real clipboard and saves pictures and terminal output in Downloads. The Windows "choose a file" window must be tested by hand.

## Run it yourself

On a Linux machine you can discard (it creates accounts and starts SSH servers):

```bash
sudo apt-get install -y openssh-server netcat-openbsd putty-tools socat inetutils-telnetd xvfb x11-utils xauth poppler-utils
python -m pip install -r requirements-dev.txt playwright reportlab python-docx openpyxl python-pptx
python -m playwright install --with-deps chromium
bash tests/e2e/run_all.sh /tmp/results
python tools/make_test_report.py /tmp/results
```
