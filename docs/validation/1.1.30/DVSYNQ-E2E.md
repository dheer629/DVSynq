# DVSynq 1.1.30 · end-to-end run on real systems

[Release qualification](../../PRODUCTION.md) · [Candidate verification](README.md) · [Release notes](../../releases/v1.1.30.md)

Run on 22 December 2026 on Linux (Python 3.13, Chromium through Playwright) against the 1.1.30 source in this
repository. The suites drive the real application window and connect to real OpenSSH servers. They are the same
commands that the `e2e-real` CI job runs.

## Results

| Suite | Scenarios | Checks | Result | Browser page errors |
|---|---:|---:|---|---:|
| Interface: sessions, views, MultiExec, search, SFTP, tunnels, themes, workspace | 69 | 210 | Pass | 0 |
| AI helpers: 16 providers, approval modes, attachments, privacy masking | 16 | 74 | Pass | 0 |
| PuTTY / SuperPuTTY import and tunnels with real traffic | 11 | 59 | Pass | 0 |
| Local document search (RAG): PDF, DOCX, XLSX, PPTX, Markdown, logs | 12 | 46 | Pass | 0 |
| Notepad++ files and OCR of images | 13 | 75 | Pass | 0 |
| DVSynq product sweep: Connect, Transfer, Kube, Pulse, Memory, Flow, Insight, Vault, CLI | 47 | 214 | Pass | 0 |
| 1.1.19-1.1.30 features: format bar, Page view, spelling, review before run, MultiExec, Safe diagnosis | 14 | 69 | Pass | 0 |
| **Total** | **182** | **747** | **Pass** | **0** |

All seven suites, the unit tests and the platform cases were run again later the same day after the feature suite was
added: every result above was reproduced, so the new features did not break the earlier ones.

Also run:

- Unit and integration tests: 160 passed, 1 skipped (Win32 clipboard, Windows only).
- Linux platform cases against real OpenSSH: SSH agent forwarding, two Tunnel Doctor scenarios and the HTTP/WebSocket
  API: 4 of 4 passed, none skipped.
- Document search quality: 8 of 10 golden questions answered by the first result, 10 of 10 within the first three.
  300 documents (3.4 MB, 5,589 chunks) indexed in 0.65 s; median search 4.4 ms.

## 1.1.19-1.1.30 features in the real window

A dedicated suite, `tests/e2e/features_130_sweep.py`, checks each new feature through the controls a user clicks,
against real SSH terminals: **14 scenarios, 69 checks, all passed, no page errors** (run on 22 December 2026).

| Feature | What was checked |
|---|---|
| Format bar zoom | **−** / **+**, the size box, **Ctrl +** / **Ctrl −**, Ctrl + mouse wheel and **Reset**; every open tab follows; the zoomed terminal still ends above the command bar |
| Format bar styles | Bold, italic, underline, strikethrough, fixed-width and sans-serif fonts, line spacing, tracking, colour schemes and custom colours; **Save default** survives a window reload; **Reset** clears all tabs |
| Page view | Shows the terminal's real output; Georgia and other reading fonts, bold and zoom; closes back to the live terminal and never writes to the shell |
| Brain spelling | Suggestions appear for typos (plese → please, chek → check, deploymnet → deployment); `kubectl`, `pods` and similar words are not flagged; one click fixes one word |
| Switch terminal | **Ctrl+Shift+Space** filters by name and activates the chosen terminal |
| Find and Replace | **Ctrl+H** Replace all in an editor; the terminal's own output is unchanged |
| Command bar recipients | The bar names its recipient; with no connected recipient the command stays in the bar and nothing is sent |
| MultiExec | Refuses to start without a checked group; with both tabs checked and confirmed it mirrors typing to both real terminals; changing the group turns it off |
| AI command review | In **auto** and **ask** mode the command waits for approval, the card names the target terminal, and after approval it runs once in that visible terminal only |
| Connection pinning | After a reconnect, a command addressed to the old connection is rejected |
| Safe diagnosis | Loads the last 300 lines, masks the IMSI before anything is shared (a format-preserving pseudonym replaces it), finds local signals, sends nothing to the AI before approval and saves a plain-text report |
| Keyboard guide and AI settings | Lists the Windows shortcuts; 16 providers; OpenRouter browser sign-in is offered |

The first run of this suite had four failed checks. All four were mistakes in the new test, not the application:
three read terminal output character by character instead of line by line, and one measured italics on a row
container instead of the text. Two of the line checks had passed for the same wrong reason; all were corrected and
the suite was rerun.

| | |
|---|---|
| [![Format bar with bold, italic, underline, strike, Segoe UI, spacing and colours](../../images/1.1.30/format-bar.jpg)](../../images/1.1.30/format-bar.jpg) | [![Page view in Georgia with bold](../../images/1.1.30/page-view.jpg)](../../images/1.1.30/page-view.jpg) |
| [![Spelling suggestion under the Brain box](../../images/1.1.30/spelling.jpg)](../../images/1.1.30/spelling.jpg) | [![Safe diagnosis with masked lines and local signals](../../images/1.1.30/safe-diagnosis.jpg)](../../images/1.1.30/safe-diagnosis.jpg) |

## Real systems used

- Three OpenSSH servers: port 2222 with forwarding on, 2223 with `AllowTcpForwarding no`, and 2224 without an SFTP
  subsystem, plus four site accounts.
- Real `-L`, `-R` and `-D` (SOCKS5) forwards that carry HTTP traffic.
- Real files: logs with errors, PDF/DOCX/XLSX/PPTX documents, ZIP archives, images for OCR and SuperPuTTY/PuTTY exports.

## Not covered by this run

- **Kubernetes:** no kind cluster could be created in this environment, so the product sweep used its kubectl
  stand-in for the Kube checks. The CI job runs them against a real kind cluster with a crash-looping pod.
- **Live AI model:** the network of this environment refuses connections to `openrouter.ai`, so the 33 live-model
  cases did not run. The provider matrix above uses the local protocol simulator. The CI job runs the live cases when
  the `OPENROUTER_API_KEY` secret is set.
- **Windows:** build, installer, launch and upgrade checks run in the Windows CI jobs.

## Test fix made during this run

The AI-helper check "auto: command waits for approval" failed twice. The cause was two marker files in `/tmp` left
by an earlier run under a different test account; `/tmp` lets only a file's owner delete it, so the test's clean-up
could not remove them and the check found the old file. The application waited for approval as it should: the
approved command reached the terminal and failed with "Permission denied" on the stale file. The marker file names
now include a per-run ID, and the suite passed 16 of 16.

## Screenshots from this run

| | |
|---|---|
| [![Current tab and a background tab with new output](../../images/1.1.30/current.jpg)](../../images/1.1.30/current.jpg) | [![Command bar with selected recipients](../../images/1.1.30/recipients.jpg)](../../images/1.1.30/recipients.jpg) |
| [![AI command waiting for approval with its target terminal](../../images/1.1.30/approval.jpg)](../../images/1.1.30/approval.jpg) | [![Dangerous command with impact warning](../../images/1.1.30/dangerous.jpg)](../../images/1.1.30/dangerous.jpg) |
| [![Check tunnels results](../../images/1.1.30/check-tunnels.jpg)](../../images/1.1.30/check-tunnels.jpg) | [![PuTTY-style Change Settings, Tunnels page](../../images/1.1.30/change-settings.jpg)](../../images/1.1.30/change-settings.jpg) |
| [![MultiExec mirrored typing](../../images/1.1.30/multiexec.jpg)](../../images/1.1.30/multiexec.jpg) | [![Find in all tabs with the results panel](../../images/1.1.30/find-all.jpg)](../../images/1.1.30/find-all.jpg) |
| [![Terminal fits above the command bar](../../images/1.1.30/fit.jpg)](../../images/1.1.30/fit.jpg) | [![Import dialog for SuperPuTTY, PuTTY, MobaXterm, SecureCRT and OpenSSH](../../images/1.1.30/import.jpg)](../../images/1.1.30/import.jpg) |
| [![AI provider settings](../../images/1.1.30/ai-settings.jpg)](../../images/1.1.30/ai-settings.jpg) | [![AI chat with image, log, PDF, XLSX and ZIP attachments](../../images/1.1.30/attachments.jpg)](../../images/1.1.30/attachments.jpg) |
