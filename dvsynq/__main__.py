"""DVSynq AI launcher.

  DVSynq.exe                 native window (pywebview / Edge WebView2)
  dvsynq <command> ...       command line (connect, sessions, kube, monitor, sftp, ai, ask, history, config, login) - see cli.py
  DVSynq.exe --open web-01     open the window with a session tab
  DVSynq.exe --browser       open in Edge/Chrome app window instead
  DVSynq.exe --port 8822     fixed port (default random)
  DVSynq.exe --smoke         installation checks (exit code 0 = all pass)
  DVSynq.exe --selftest      smoke + end-to-end SSH/SFTP/tunnel/agent tests against an in-process server
  DVSynq.exe --data-dir X    use another data directory
"""
from __future__ import annotations

import argparse
import asyncio
import os
import shutil
import socket
import subprocess
import sys
import threading
import time

T_START = time.time()
import webbrowser

from . import APP_NAME, __version__


def _free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def start_server(port: int, data_dir: str | None = None):
    """Start the backend on its own loop thread. Returns (core, url, loop, stop)."""
    from aiohttp import web

    from .config import Store
    from .server import App, build_app
    from pathlib import Path
    store = Store(Path(data_dir)) if data_dir else Store()
    core = App(store)
    app = build_app(core)
    loop = asyncio.new_event_loop()
    ready = threading.Event()
    holder: dict = {}

    def run():
        asyncio.set_event_loop(loop)
        runner = web.AppRunner(app, access_log=None)
        try:
            loop.run_until_complete(runner.setup())
            site = web.TCPSite(runner, "127.0.0.1", port)
            loop.run_until_complete(site.start())
        except Exception as e:                    # noqa: BLE001 - told by the caller, a window without a server would only stay blank
            holder["error"] = e
            ready.set()
            return
        holder["runner"] = runner
        ready.set()
        loop.run_forever()
        loop.run_until_complete(runner.cleanup())

    th = threading.Thread(target=run, daemon=True, name="dvsynq-server")
    th.start()
    ready.wait(20)
    if "runner" not in holder:
        raise RuntimeError("DVSynq could not start its server: " + (f"{type(holder['error']).__name__}: {holder['error']}" if "error" in holder else "no answer in 20 seconds")) from holder.get("error")

    def stop():
        loop.call_soon_threadsafe(loop.stop)
        th.join(10)
    return core, f"http://127.0.0.1:{port}/?t={core.token}", loop, stop


def _app_window(url: str) -> bool:
    for exe in ("msedge", "msedge.exe", "chrome", "chrome.exe", "google-chrome", "chromium", "chromium-browser"):
        path = shutil.which(exe)
        if not path and sys.platform.startswith("win"):
            for base in (os.environ.get("ProgramFiles(x86)", ""), os.environ.get("ProgramFiles", ""), os.environ.get("LOCALAPPDATA", "")):
                for sub in (r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe"):
                    cand = os.path.join(base, sub)
                    if base and os.path.exists(cand):
                        path = cand
                        break
                if path:
                    break
        if path:
            subprocess.Popen([path, f"--app={url}", "--new-window"])
            return True
    return webbrowser.open(url)


def _stage(msg: str) -> None:
    """Start-up trail in %APPDATA%\\DVSynq\\logs\\startup.log - shows how far a start got when no window appears."""
    try:
        base = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), "DVSynq", "logs")
        os.makedirs(base, exist_ok=True)
        p = os.path.join(base, "startup.log")
        if os.path.exists(p) and os.path.getsize(p) > 512_000:
            os.replace(p, p + ".old")
        with open(p, "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} pid {os.getpid()} {msg}\n")
    except Exception:
        pass


def _window_watchdog(core, url: str, wait: float = 40, win=None) -> None:
    """WebView2 sometimes opens its window and does not load the page: then the page is loaded again.
    If no window has connected after `wait` s (WebView2 missing/blocked/hung), say so and offer the Edge app window."""
    def load():
        try:
            win.load_url(url)
        except Exception as e:                    # noqa: BLE001
            _stage(f"loading again failed: {e!r}")

    def run():
        t0 = last = time.time()
        while time.time() - t0 < wait:            # note how long the page took - the start-up log shows where time goes
            if core.clients:
                _stage(f"page loaded and connected after {time.time() - T_START:.1f}s from launch")
                return
            now, asked = time.time(), getattr(core, "page_asked", 0)
            # never asked for the page: again after 8 s. Asked, but not connected: a slow PC gets 20 s
            if win is not None and now - max(last, asked) > (20 if asked > last else 8):
                last = now
                _stage(f"the window {'has not finished' if asked else 'has not asked for'} the page after {now - t0:.0f}s - loading it again")
                threading.Thread(target=load, daemon=True, name="load-again").start()     # it waits for the window, which may hang
            time.sleep(0.25)
        if core.clients:
            _stage(f"window connected (watchdog ok after {wait:.0f}s)")
            return
        _stage(f"NO WINDOW after {wait:.0f}s - WebView2 did not show the page; offering the Edge app window")
        if not sys.platform.startswith("win"):
            _app_window(url)
            return
        try:
            import ctypes
            logs = os.path.join(os.environ.get("APPDATA", ""), "DVSynq", "logs")
            ans = ctypes.windll.user32.MessageBoxW(
                None, "DVSynq AI is running, but its window did not appear after "
                f"{wait:.0f} seconds.\n\nThe Microsoft Edge WebView2 component it uses may be missing, blocked or still "
                "starting on this PC.\n\nOpen DVSynq AI in a Microsoft Edge app window instead?\n\n"
                f"(Start-up log: {logs}\\startup.log)", "DVSynq AI", 0x4 | 0x30 | 0x40000)
            if ans == 6:                                           # Yes
                _stage("user chose the Edge app window")
                _app_window(url)
        except Exception as e:
            _stage(f"watchdog message failed: {e}")
            _app_window(url)
    threading.Thread(target=run, daemon=True, name="window-watchdog").start()


def _end_process(pid: int) -> None:
    if not pid or pid == os.getpid():
        return
    try:
        import psutil
        p = psutil.Process(pid)
        if "dvsynq" not in " ".join(p.cmdline()).lower() and "dvsynq" not in p.name().lower():
            return                              # pid was reused by another program - leave it alone
        p.terminate()
        p.wait(8)
    except Exception:
        pass


def _attach_console() -> bool:
    """Windowed (no-console) exe: print into (and read from) the parent cmd/PowerShell window when started
    from one. Returns True when a parent console is attached."""
    if sys.stdout is not None and sys.stderr is not None:
        return bool(getattr(sys.stdout, "isatty", lambda: False)())
    if sys.platform.startswith("win"):
        try:                    # redirected / piped (dvsynq sessions > x.txt, | findstr): use the inherited handles
            import ctypes
            import msvcrt
            k = ctypes.windll.kernel32
            k.GetStdHandle.restype = ctypes.c_void_p
            h_out = k.GetStdHandle(-11)
            if h_out and h_out != ctypes.c_void_p(-1).value and k.GetFileType(ctypes.c_void_p(h_out)) in (1, 3):
                fd = msvcrt.open_osfhandle(h_out, os.O_WRONLY)
                sys.stdout = open(fd, "w", buffering=1, encoding="utf-8", errors="replace")
                h_err = k.GetStdHandle(-12)
                if h_err and h_err != h_out and k.GetFileType(ctypes.c_void_p(h_err)) in (1, 3):
                    sys.stderr = open(msvcrt.open_osfhandle(h_err, os.O_WRONLY), "w", buffering=1, encoding="utf-8", errors="replace")
                else:
                    sys.stderr = sys.stdout
                h_in = k.GetStdHandle(-10)
                if sys.stdin is None and h_in and k.GetFileType(ctypes.c_void_p(h_in)) in (1, 3):
                    sys.stdin = open(msvcrt.open_osfhandle(h_in, os.O_RDONLY), "r", encoding="utf-8", errors="replace")
                return False
        except Exception:
            pass
        try:
            import ctypes
            if ctypes.windll.kernel32.AttachConsole(-1):
                sys.stdout = open("CONOUT$", "w", buffering=1, encoding="utf-8", errors="replace")
                sys.stderr = sys.stdout
                if sys.stdin is None:
                    sys.stdin = open("CONIN$", "r", encoding="utf-8", errors="replace")
                return True
        except Exception:
            pass
    import tempfile
    sys.stdout = sys.stderr = open(os.path.join(tempfile.gettempdir(), "dvsynq_console.log"), "a", buffering=1)
    return False


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    console = _attach_console()
    from .cli import COMMANDS
    if argv and (argv[0] in COMMANDS or (argv[0] == "--data-dir" and len(argv) > 2 and argv[2] in COMMANDS)):
        from .cli import run as cli_run
        return cli_run(argv)
    if not argv and console and getattr(sys, "frozen", False) and sys.platform.startswith("win"):
        from .cli import _spawn_gui            # `dvsynq` typed in a console: open the window, give the prompt back
        _stage("started from a console - handing the window to a detached copy (--gui)")
        _spawn_gui([])
        return 0
    ap = argparse.ArgumentParser(prog="DVSynq", description=f"{APP_NAME} {__version__}")
    ap.add_argument("--gui", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--open", default=None, help="open this saved session in a tab")
    ap.add_argument("--port", type=int, default=0)
    ap.add_argument("--browser", action="store_true", help="open in Edge/Chrome app window instead of the native window")
    ap.add_argument("--headless", action="store_true", help="only run the server, print the URL")
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--data-dir", default=None)
    ap.add_argument("--version", action="store_true")
    a = ap.parse_args(argv)
    if a.version:
        print(f"{APP_NAME} {__version__}")
        return 0
    if a.data_dir:
        os.environ["DVSYNQ_HOME"] = a.data_dir
    if a.smoke or a.selftest:
        from .selftest import run
        return run(full=a.selftest)

    from .cli import clear_runtime, running_gui, write_runtime, _gui_call
    from .config import data_dir as _dd
    from pathlib import Path
    root = Path(a.data_dir) if a.data_dir else _dd()
    other = running_gui(root)
    if other and not a.headless and not a.port:    # single instance: hand over to the open window
        same = str(other.get("version") or "") == __version__
        r = _gui_call(other, "POST", "/api/focus", {"session": a.open} if a.open else {}, timeout=40 if a.open else 5) if same else None
        starting = time.time() - float(other.get("started") or 0) < 25      # its window may still be loading
        # hand over only to a copy of THIS version that reports a connected window (older copies cannot report it)
        if same and r and (r.get("window") is True or starting):
            _stage(f"already running (pid {other.get('pid')}, window={r.get('window')}) - handed over and exited")
            print(f"{APP_NAME} is already running - switched to it", flush=True)
            return 0
        # the other copy has no window (closed/crashed WebView, hung start): end it and start a fresh one
        why = "is an older version " + str(other.get("version") or "?") if not same else "has no window"
        _stage(f"previous copy pid {other.get('pid')} {why} - ending it and starting fresh")
        print(f"{APP_NAME}: a previous copy (pid {other.get('pid')}) {why} - restarting", flush=True)
        _end_process(int(other.get("pid") or 0))
    from . import crashlog
    crashed = crashlog.start(root, __version__)
    if crashed:
        _stage(crashed)
    port = a.port or _free_port()
    _stage(f"start {APP_NAME} {__version__} exe={sys.executable} argv={sys.argv[1:]} frozen={getattr(sys, 'frozen', False)}")
    if sys.platform.startswith("win") and not a.headless:
        try:   # same id as the Start-menu / desktop shortcuts: the taskbar shows the shortcut's (new) icon and groups windows
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Dheeraj.DVSynqAI")
        except Exception:
            pass
    try:
        core, url, loop, stop = start_server(port, a.data_dir)
    except Exception as e:                        # noqa: BLE001
        import traceback
        _stage(f"start failed: {traceback.format_exc()}")
        print(f"{APP_NAME}: {e}", flush=True)
        if sys.platform.startswith("win") and not a.headless:
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, f"{e}\n\nYour sessions and settings are untouched in\n{root}\n\nDetails: %APPDATA%\\DVSynq\\logs\\startup.log", "DVSynq AI could not start", 0x10 | 0x40000)
        return 1
    if crashed:
        core.store.tell(crashed)
    _stage(f"server up on 127.0.0.1:{port}")
    write_runtime(core.store.root, port, core.token)
    import atexit
    atexit.register(clear_runtime, core.store.root)
    if a.open:
        fut = asyncio.run_coroutine_threadsafe(core.open_session(a.open), loop)
        try:
            fut.result(40)
        except Exception as e:
            print(f"could not open {a.open}: {e}", flush=True)
    print(f"{APP_NAME} {__version__} running at {url}", flush=True)
    if a.headless:
        try:
            while True:
                time.sleep(3600)
        except KeyboardInterrupt:
            pass
        stop()
        return 0
    if not a.browser:
        try:
            import webview  # pywebview
            getattr(webview, "settings", {})["ALLOW_FILE_URLS"] = False        # the page never needs files of this PC by address
            win = webview.create_window(f"DVSynq AI {__version__} - Think. Connect. Command.", "about:blank" if os.environ.get("DVSYNQ_TEST_BLANK") else url, width=1500, height=920,
                                        min_size=(900, 560), text_select=True, confirm_close=True)

            def _focus():
                try:
                    win.restore()
                    win.show()
                except Exception:
                    pass
            core.on_focus = _focus
            core.on_fullscreen = win.toggle_fullscreen

            def _pick(kind: str, name: str) -> str:
                """Windows' own file dialog. Returns "" when the user cancels."""
                D = getattr(webview, "FileDialog", None)
                typ = {"save": D.SAVE, "open": D.OPEN, "folder": D.FOLDER}[kind] if D else {"save": webview.SAVE_DIALOG, "open": webview.OPEN_DIALOG, "folder": webview.FOLDER_DIALOG}[kind]
                kw = {} if kind == "folder" else {"file_types": ("Log and text files (*.log;*.txt;*.md)", "All files (*.*)")}
                if kind == "save":
                    kw["save_filename"] = name or "dvsynq.log"
                    if name.endswith((".html", ".json", ".zip")):
                        kw["file_types"] = (f"{name.rsplit('.', 1)[1].upper()} (*.{name.rsplit('.', 1)[1]})", "All files (*.*)")
                r = win.create_file_dialog(typ, **kw)
                return (r if isinstance(r, str) else r[0]) if r else ""
            core.on_pick = _pick
            _stage(f"opening WebView2 window (pywebview {getattr(webview, '__version__', '?')})")
            _window_watchdog(core, url, float(os.environ.get("DVSYNQ_WINDOW_WAIT") or 40), win)
            webview.start(private_mode=False, storage_path=os.path.join(core.store.root, "webview"))
            _stage("window closed - exiting")
            stop()
            return 0
        except Exception as e:  # missing WebView2 runtime etc.
            _stage(f"native window unavailable: {e!r}")
            print(f"native window unavailable ({e}); falling back to browser app window", flush=True)
    _stage("using the Edge/Chrome app window")
    _app_window(url)
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        pass
    stop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
