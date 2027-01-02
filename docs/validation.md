# Validation

What was checked before a version, what was found, and how each correction is kept from coming back. The results of every single test case are in the
[test report](test-report/README.md).

## 1.18.0: Normal mode, DevOps mode and a calmer window

Does everything still work after the change of the window, in both modes and in every theme?

| Check | Result |
|---|---|
| All window tests, all run again for this version | 37 suites, 505 test cases: 504 passed, 0 failed, 1 skipped |
| Unit tests on Linux | 1488 passed, 5 skipped |
| PuTTY settings against real SSH servers | 13 test cases, 130 checks, 0 failed |
| SuperPuTTY import, sessions and tunnels | 10 test cases, 98 checks, 0 failed |
| Every address of the local API with 12 kinds of wrong input | A clear answer each time, no crash, nothing changed |
| Every call of the window | Has an address on the server |
| Every theme in both modes: text of tabs, info line and status bar | Contrast of at least 4.5 |
| Ctrl+Shift+F12 in a terminal | Changes the mode and sends nothing to the server |
| Settings of an older version | The info line stays as it was, the glow is turned off |

| Weight | What was found | Kept away by |
|---|---|---|
| Medium | In light themes, and in Dracula and Nord, some texts of the info line were too pale to read well. Older than this version | tabs_sweep, every theme in both modes |

The skipped test case is a tunnel on the IPv6 loopback address, which the Linux test machine does not have. The Windows checks run on GitHub before each release.

## 1.17.0: times on terminal lines and in logs

Is the time right, is it the same in the terminal and in the log, and does a busy terminal stay as quick as before?

| Check | Result |
|---|---|
| Times: a new suite with real SSH | 10 test cases, 48 checks, 0 failed |
| All window tests, all run again for this version | 37 suites, 505 test cases: 504 passed, 0 failed, 1 skipped |
| Unit tests on Linux | 1487 passed, 5 skipped |
| A command typed first and sent 1.7 seconds later | It has the time of Enter |
| The same line in the terminal and in the log | The same millisecond |
| 120,000 lines with and without times | No noticeable difference |
| Writing 50,000 lines to a log | 0.02 s |

| Weight | What was found | Kept away by |
|---|---|---|
| Medium | After a reload of the window, a terminal answered old questions of `vi` again, and the answers stood as junk at the prompt. Older than this version | times_sweep, reload after vi |
| Medium | In a log, a command had the time of its prompt, not of Enter | times_sweep, test_times |
| Low | Typing mistakes, progress bars and full-screen programs left garbage in a log | test_times |

Not tested: a daylight saving change while a session is open, and servers with their own line editing other than bash.

## 1.16.0 and 1.16.1: the box at the top

Does the box find what it should, does it stay careful with hosts, and does anything run without you?

| Check | Result |
|---|---|
| The box: a new suite with real SSH | 10 test cases, 64 checks, 0 failed |
| All window tests | 36 suites, 495 test cases: 494 passed, 0 failed, 1 skipped |
| Unit tests | Linux 1467 passed, 5 skipped. Windows 1434 passed, 37 skipped |
| Windows: the files of the release, installed, updated from 1.15.1, used, and removed | 0 failed |
| 5,000 sessions | Every kind of search in less than 0.3 s |
| The list of settings in the box | The same as the settings window, compared by a test. Each one leads to its field |

For this version, the suites that touch the box were run again here. The other results in the test report are from the run for 1.15. GitHub ran every suite but one before the release. The one for the default window, `slim_sweep`, was missing there. It passed here, and GitHub runs it from now on.

| Weight | What was found | Kept away by |
|---|---|---|
| Medium | On a busy PC, the empty box opened again after a quick Enter and covered the terminal. Found by the run on GitHub, corrected in 1.16.1 | box_sweep, Enter and Esc at once after opening |
| Low | A folder in the list had no action when it was not chosen with the keyboard or the mouse | complete_sweep, every entry of the box is used |

Not tested: your own servers, and commands that DVSynq does not record because you typed them directly into a terminal.

## 1.15.0 and 1.15.1: a bad day, and the way to a release

What happens to your data after a power cut, with a virus scanner that holds files, after a crash or half an update, and can a version with a red test reach you?

| Check | Result |
|---|---|
| All window tests | 35 suites, 485 test cases: 484 passed, 0 failed, 1 skipped |
| Unit tests | Linux 1461 passed, 5 skipped. Windows 1429 passed, 37 skipped |
| Windows: the files of the release themselves, installed, updated from 1.14.2, used, and removed | 0 failed. 276 program files complete; a missing one is found |
| The publishing step, against a stand-in for GitHub | 7 cases: good, slow upload, cut upload, changed file, missing file, published already, older version |
| Reached | 105 of 106 addresses, 77 of 77 AI tools, 2,722 of 2,928 window functions (93.0 %), 14,796 of 16,837 program lines (87.9 %) |

| Weight | What happened | Kept away by |
|---|---|---|
| **High** | The password file could not be read for a moment at the start: DVSynq began without passwords, and the next one saved wrote over all others | test_production |
| **High** | A damaged session file, for example after a power cut: set aside, and the list was empty | test_production |
| **High** | A release was public before its long test had ended. 1.14.0 and 1.14.1 had a red check | test_production, the job *publish* |
| Medium | A damaged command history kept DVSynq from starting | test_production |
| Medium | After removing DVSynq, its folder stayed in PATH | Windows, step 9 |
| Medium | A new push with the same version replaced files that were published already | test_production |
| Low | *Is there a newer version?* was announced for the Help menu, but was only in the box and in *About*. Found while taking the pictures, corrected in 1.15.1 | test_production, every menu path in the docs |
| Low | The BuildKit contained the guides of all versions: 1.6 GB | test_production |

Not tested: a real power cut, a real virus scanner, real servers, a real serial device, real AI accounts.

## 1.14.0 to 1.14.2: the validation kit

[`tests/kit.py`](testing.md#the-validation-kit) ran everything with one command, and recorded what the tests reach.

| Check | Result |
|---|---|
| All window tests | 35 suites, 485 test cases: 484 passed, 0 failed, 1 skipped |
| Unit tests | Linux 1431 passed, 5 skipped. Windows 1406 passed, 30 skipped |
| Windows: the installed program, the update from 1.13.0, and the kit for a PC | 0 failed. The kit: 14 passed, 1 skipped (the program is not signed) |
| Addresses of the program reached | 101 of 103 (98.1 %) |
| Tools of the AI assistant reached | 77 of 77 (100.0 %) |
| Functions of the window reached | 2,721 of 2,916 (93.3 %) |
| Lines of the program reached | 14,545 of 16,602 (87.6 %) |
| Wrong requests | 1,507 to 100 addresses: all answered, none broke the program or wrote outside of its folders |
| 5,000 sessions | imported in 2 s, one found in 0.2 s |
| 30 terminals that print 20,000 lines each at once | complete after 4 s, program at 145 MB |

| Weight | What happened | Kept away by |
|---|---|---|
| **High** | A transfer that was cut destroyed the file it was going to replace, on the server and on this PC | test_landing, journeys_sweep, *A bad line* |
| **High** | The backup of the configuration, called with a path, wrote over any file. Found because it wrote over the list of accounts of the test machine | gaps_sweep, *Every address, every kind of nonsense* |
| Medium | A session log that could not be written failed in silence, and a tab on a full disk could not be closed | journeys_sweep, *A full disk* |
| Medium | Two tabs with the same name wrote into one log file | journeys_sweep |
| Medium | The sign-in of OpenRouter stopped the program until a browser in a console was closed | gaps_sweep |
| Medium | On a busy PC a paste could overtake the copy just before it and bring the old content. Found by the run on GitHub, corrected in 1.14.2 | complete_sweep, with a slow copy |
| Low | On a busy PC the production question judged only the part of the line that the server had echoed, and asked about a `--dry-run`. Found by the run on GitHub, corrected in 1.14.1 | security_sweep, with `--busy` |
| Low | Ten addresses answered with names of Python errors | gaps_sweep |

Lines that no test reaches are mostly code that runs only on Windows, sign-ins with real accounts, and rare errors. On Windows, GitHub runs the unit tests and the installed window.
Not tested: real servers, a real serial device, real AI accounts.

## 1.13.0: every option of the session window, every key

Each option was set by hand in the session window and tried on a real connection, then once more in *Change Settings* of an open tab. Once with the 173 sessions
of the same real export on the closed test machine, once with invented ones. Nothing of the export is in this repository.

| Check | Result |
|---|---|
| Options of the session window (`putty_options_sweep`) | 13 test cases, 130 checks, on the real export and on the invented sessions: 0 failed |
| 179 key combinations at the prompt, in the slim view and with all toolbars, tabs on sessions of the export | as recorded from version 1.1.56. Three texts contain the name of the tab, and one key had another screen in front of it |
| Keys inside programs | 51 in a full-screen program, 52 with *Pass Ctrl and Alt keys to shell*: all arrive, with the codes of xterm |
| The session list with 173 sessions, by keyboard only | 19 folders opened, every session reached, rename, settings, menu, delete, filter |
| All window tests | 33 suites, 471 test cases: 470 passed, 0 failed, 1 skipped |
| Unit tests | Linux 1425 passed, 5 skipped. Windows 1401 passed, 29 skipped |
| Windows: the installed program, and the update from 1.12.2 | 53 checks, 0 failed. Update: 0 failed |

| Weight | What happened | Kept away by |
|---|---|---|
| **High** | vim, nano, tmux and htop did not get Ctrl+W, Ctrl+O, Ctrl+A, Ctrl+F, Ctrl+G, Ctrl+N, Ctrl+T, Ctrl+H and F3. Ctrl+O in nano did not save | putty_options_sweep, *Keys inside programs* |
| Medium | Local echo *Auto* showed nothing on Telnet and raw connections whose server does not echo | test_putty_settings, putty_options_sweep |
| Medium | Keepalives 0 did not turn them off, and the general setting had no effect on saved sessions | test_putty_settings, putty_options_sweep |
| Medium | *Test proxy now* approved a wrong password | putty_options_sweep |
| Medium | A password that is not to be saved was not used at all | putty_options_sweep |
| Low | Character set, tab colour and an empty title did not change in an open tab; only columns or only rows had no effect; a name with spaces was not found by typing | putty_options_sweep |

Not tested: a real COM port with a device, and the servers of the export themselves.

## 1.12.0 to 1.12.2: SuperPuTTY and PuTTY, moved over

A real export with 173 sessions was opened on a closed test machine that has every address of it, with real OpenSSH servers and services behind the tunnels.
Nothing of that export is in this repository. The test that stays, `superputty_sweep`, has the same shapes with invented names.

| Check | Result |
|---|---|
| Sessions that reach the right server, as the right user | 173 of 173. Four of them need a tunnel that is only in a PuTTY saved session. Without that session they say which forward is missing |
| Tunnels of the export (9 `-L`, 4 `-D`) | all lead to the right place |
| Time to connect | median 0.3 s |
| PuTTY settings, compared with the source of PuTTY 0.81 | 22 settings compared as fields, and tried where they have an effect. Serial settings on a real pair of lines |
| All window tests | 32 suites, 458 test cases: 457 passed, 0 failed, 1 skipped |
| Unit tests | Linux 1416 passed, 5 skipped. Windows 1392 passed, 29 skipped, with PuTTY sessions in the real registry |
| Windows: the installed program, and the updates from 1.11.1 and 1.12.0 | 53 checks, 0 failed. Update: 0 failed |

| Weight | What happened | Kept away by |
|---|---|---|
| **High** | Closing a tab with a remote forward on a dead line: the whole program stood still until the connection ended | superputty_sweep, *A tab with tunnels on a dead line* |
| **High** | A paste of some MB into a program that reads nothing: all terminals stood still | test_sending, superputty_sweep |
| **High** | The same with a paste still on its way, or a new size of the window. Found by the run on GitHub after 1.12.0 was published, where the line has less room; corrected in 1.12.1. The test now makes the room small everywhere | test_sending, superputty_sweep, *A tab with tunnels on a dead line* |
| Medium | Closing a tab with tunnels stopped the other terminals, up to half a second for each tunnel | test_putty_settings, superputty_sweep |
| Medium | Most terminal and serial settings of PuTTY were not taken over | test_putty_settings, superputty_sweep |
| Medium | A session on `localhost` was sent into a SOCKS port | test_putty_settings, superputty_sweep |
| Medium | A password in ExtraArgs was copied into the notes | test_putty_settings, superputty_sweep |
| Low | The same local port in ExtraArgs and in the PuTTY session: two forwards, one failed | test_putty_settings |
| Low | A request to the AI on its way while AI features were turned off failed without a message. Found by the random user on GitHub | aiswitch_sweep |
| Low | Saving a session replaced a character set that is not in the list | superputty_sweep |

Not tested: a real COM port with a device, fonts and colours of PuTTY (they are not taken over).

## 1.11.1: a random user

### What was run

| Check | Extent | Result |
|---|---|---|
| Window tests with real servers | 31 suites, 448 test cases, 2729 single results | 447 passed, 0 failed, 1 skipped |
| Unit tests | 1380 passed, 4 skipped | all passed |
| Random user | more than 700 000 clicks, keys, drags and texts in 19 runs | the last 3 runs, on the final code: 236 000 steps, no error |
| Analysis of the source | ruff, pyflakes, bandit, eslint over all window code | one kind of real error, corrected |
| Settings of older versions | the sample of 1.1.39 | opens, nothing lost |
| Windows, on two machines of GitHub | the installed program in its real window: 15 steps, 53 checks | 0 failed |
| Windows, update | the installer over the published 1.11.0, which was open | 0 failed, nothing lost |
| Windows, unit tests | 1355 passed, 29 skipped (they need Linux) | 0 failed |
| Each new version | the same again, automatically | see [Actions](https://github.com/dheer629/DVSynq/actions) |

The random user clicks, double-clicks, right-clicks, types difficult texts, presses keys and shortcuts, drags, and changes the size of the window, thousands
of times. After each group of steps it looks for errors in the window, answers 5xx of the server, errors in the log, words such as *undefined* or *NaN* on the
screen, leftovers of drags, fields that exist twice, and a window that does not answer. A run can be repeated with its number:
`python tests/e2e/random_sweep.py --seed 41 --seconds 400`.

### What was found and corrected

| # | Weight | What happened | Since | Kept away by |
|---|---|---|---|---|
| 1 | **High** | A second session window over the first one (Ctrl+Shift+N, Ctrl+Shift+O). Saving it wrote the values of the lower one into its session | before 1.8 | random_sweep, *Two windows never share their fields* |
| 2 | **High** | Shortcuts worked behind an open window. Ctrl+Shift+W closed the terminal there | before 1.8 | random_sweep, *An open window has the keyboard* |
| 3 | **High** | 99999999999 in Columns or Rows closed the program, each time the session was opened | before 1.8 | test_limits, random_sweep, *Impossible numbers* |
| 4 | Medium | Search with a full scrollback and a very long line: "Maximum call stack size exceeded", or endless use of memory. This is in the search add-on of xterm.js, see [its notes](../dvsynq/static/vendor/README.md) | before 1.8 | random_sweep, *Impossible numbers* |
| 5 | Medium | An error inside DVSynq while connecting left the tab on "connecting" for ever | before 1.8 | random_sweep, *Impossible numbers* |
| 6 | Medium | Python may drop background work that nobody holds (reconnect, sign-in actions, new chat) | before 1.8 | test_tasks |
| 7 | Low | An unfinished regular expression in the search failed again with each new line of output | before 1.8 | random_sweep, *Impossible numbers* |
| 8 | Low | A port outside of 1 to 65535 gave "Servname not supported for ai_socktype" | before 1.8 | random_sweep, *Impossible numbers* |
| 9 | Low | "All tasks" did nothing in the command window | before 1.8 | random_sweep, *Impossible numbers* |
| 10 | Low | A command without any output could show its time as "NaN m NaN s" | 1.6 | random_sweep, *A random user* |
| 11 | Low | A picture was removed while it was being copied: the copy failed without a word | before 1.8 | random_sweep, *A random user* |
| 12 | Low | Buttons whose window was closed in the meantime showed "Cannot read properties of null" | before 1.8 | random_sweep, *A random user* |

## What was not tested

- The AI with a real account of a provider. The tests use a stand-in that answers like one.
- A run of 24 hours. The longest was 8.5 minutes with 676 terminals opened and closed.
- Sign-in with a second factor at a real company server. A test server asks for it.
- The installer is not signed: Windows can show a warning.
