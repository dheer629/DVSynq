# Validation of 1.11.1

What was checked before this version, what was found, and how each correction is kept from coming back. The results of every single test case are in the
[test report](test-report/README.md).

## What was run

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

## What was found and corrected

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
