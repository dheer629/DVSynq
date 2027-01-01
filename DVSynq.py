"""PyInstaller / double-click entry point.

A windowed exe has no console, so a start-up failure would otherwise vanish (or show PyInstaller's bare
"Unhandled exception" box). Any crash is written to %APPDATA%\\DVSynq\\logs\\startup_error.log (and %TEMP%)
and shown in a readable message box with the log path."""
import os
import sys
import tempfile
import time
import traceback


def _crash(exc: BaseException) -> int:
    text = f"DVSynq AI failed to start ({time.strftime('%Y-%m-%d %H:%M:%S')})\n" + "".join(
        traceback.format_exception(type(exc), exc, exc.__traceback__))
    try:                            # files that a virus scanner took away, or an update that was cut off, look like a mistake of the program
        from dvsynq import verify
        found = verify.check(verify.here())
        if found["missing"] or found["changed"]:
            text += verify.sentence(found) + "\n"
    except Exception:
        pass
    paths = []
    for base in (os.path.join(os.environ.get("APPDATA", ""), "DVSynq", "logs") if os.environ.get("APPDATA") else "",
                 tempfile.gettempdir()):
        if not base:
            continue
        try:
            os.makedirs(base, exist_ok=True)
            p = os.path.join(base, "startup_error.log")
            with open(p, "a", encoding="utf-8") as f:
                f.write(text + "\n")
            paths.append(p)
        except Exception:
            pass
    if sys.platform.startswith("win") and "--smoke" not in sys.argv and "--selftest" not in sys.argv:
        try:
            import ctypes
            last = text.strip().splitlines()[-1]
            ctypes.windll.user32.MessageBoxW(
                None, f"{last}\n\nDetails were saved to:\n" + "\n".join(paths) + "\n\nPlease send that file to the developer.",
                "DVSynq AI could not start", 0x10)
        except Exception:
            pass
    return 3


if __name__ == "__main__":
    try:
        from dvsynq.__main__ import main
        sys.exit(main())
    except SystemExit:
        raise
    except BaseException as e:      # noqa: BLE001 - last-resort report for a windowed exe
        sys.exit(_crash(e))
