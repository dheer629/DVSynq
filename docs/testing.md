# Testing

## Results for 1.1.38

Run on 24 December 2026 on Linux, with real OpenSSH servers and the app in a real browser.

| Suite | Result |
|---|---|
| Unit and integration tests | 311 passed, 1 skipped |
| App scenarios in nine suites | 213 passed, 1 skipped, 0 failed (883 checks) |

**Not covered by this run**

- The Windows build and the native window. These are tested by GitHub Actions for each release.
- A real Kubernetes cluster. A stand-in answered `kubectl`. GitHub Actions uses a real one.
- Live AI models. A scripted model answered, so the quality of real answers was not tested.
- IPv6 tunnels, because the test machine has no IPv6.

## The suites

| Suite | Covers |
|---|---|
| `tests/` | Logic, imports, keys, risk rules, sign-in, storage |
| `dvsynq_sweep` | Every panel and the `dvsynq` command |
| `ui_sweep` | Sessions, tabs, search, text tools, themes, settings |
| `chat_sweep` | Queue, Send now, approval cards, versions, reload |
| `ai_helpers_sweep` | All 16 provider protocols, approval modes, attachments |
| `features_130_sweep` | Formatting, Page view, MultiExec, Safe diagnosis |
| `tunnel_import_sweep`, `tunnel_matrix_sweep` | Imports and every kind of tunnel, with real traffic |
| `rag_sweep`, `npp_ocr_sweep` | Document search, encodings, text recognition |
| `run_e2e` | Questions to a live AI model. Needs an API key. |

## Run the tests

Unit tests run on Windows and Linux:

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q tests
```

The scenario suites need a Linux machine you can discard. They create accounts and start SSH servers.

```bash
sudo bash tests/e2e/setup_sshd.sh
python tests/e2e/chat_sweep.py --out out/chat
python tests/e2e/make_ui_report.py out/chat
```

Each suite writes a screenshot of every step and a report. GitHub Actions runs all of them for every push and attaches the report to the release.
