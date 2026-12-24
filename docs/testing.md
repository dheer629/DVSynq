# Testing

## Results for 1.1.40

Run on 24 December 2026 on Linux, with real OpenSSH servers and the app in a real browser.

| Suite | Result |
|---|---|
| Unit and integration tests | 388 passed, 4 skipped |
| App scenarios in ten suites | 223 passed, 1 skipped, 0 failed |

The skipped tests need Windows or IPv6. GitHub Actions runs them for each release, together with the Windows build, the native window and a real Kubernetes cluster.

**Not covered:** answers from live AI models. A scripted model answered here, so the quality of real answers was not tested.

## The suites

| Suite | Covers |
|---|---|
| `tests/` | Logic, imports, keys, risk rules, sign-in, storage |
| `dvsynq_sweep` | Every panel and the `dvsynq` command |
| `ui_sweep` | Sessions, tabs, search, text tools, themes, settings |
| `chat_sweep` | Queue, Send now, approval cards, colours, opening sessions, versions, reload |
| `capture_sweep` | Screenshots, hiding and blacking out, export of chats and terminal output |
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
