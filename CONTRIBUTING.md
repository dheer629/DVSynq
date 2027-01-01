# Contributing

## Set up

You need Python 3.12. On Windows:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m dvsynq --browser
```

`--browser` opens the app in Edge or Chrome, which is the quickest way to work on the interface.

## Project layout

| Path | Contents |
|---|---|
| `dvsynq/` | The application |
| `dvsynq/server.py` | Local web server and API |
| `dvsynq/terminal_mgr.py` | Terminals and SSH connections |
| `dvsynq/ai/` | Brain: agent, risk rules, command explanations, providers, sign-in |
| `dvsynq/static/` | The interface, in plain JavaScript and CSS |
| `dvsynq/kb/` | Built-in help that Memory and Brain can search |
| `docs/` | This documentation and its images |
| `tests/`, `tests/e2e/` | Unit tests and browser scenarios |
| `tools/` | Screenshots, guide, signing and qualification |
| `installer/` | Inno Setup script |
| `wheels/` | Packages for offline builds with Python 3.12 |

## Before you submit

```powershell
python -m pyflakes dvsynq tests
python -m pytest -q tests
```

- Add a test for every fix and feature. See [Testing](docs/testing.md).
- Never commit keys, real host names, addresses, user names or customer data. Use `example.net` and the addresses `192.0.2.0/24`.
- A command that Brain can run must pass through the approval card.

## Update the documentation

Write for a reader who has the app open: short sentences, the task first, the exact names on the screen. Update `docs/` and the built-in help in `dvsynq/kb/` together.

Retake the pictures from the running app, on a Linux machine you can discard:

```bash
sudo bash tests/e2e/setup_sshd.sh
sudo python tools/make_screenshots.py              # all pictures
sudo python tools/make_screenshots.py brain-card   # only some
```

Build the PDF guide from the pages in `docs/`. The command also reports broken links and missing or unused pictures:

```bash
python tools/make_guide.py 1.15.1
```

## Build and release

To use another version of a package, change it in `requirements.lock` and run `python tools/make_lock.py`, which writes the checksums.

`Build_EXE.bat` builds the program to `dist\DVSynq\`. To release:

1. Change the version in `dvsynq/__init__.py`, `installer/DVSynq.iss`, `assets/version_info.txt` and `tests/test_dvsynq.py`.
2. Update `CHANGELOG.md`, write `docs/releases/v<version>.md` and build the guide.
3. Push to `main`. GitHub Actions builds the files once and tests them. Only when every job is green, after about 75 minutes, it publishes them. A published version is never changed: a correction needs a new number.

Every push to `main` with a new version publishes a release, so use a branch for unfinished work.
