"""System clipboard without the browser's permission prompts (the embedded WebView can block navigator.clipboard).

Windows: Win32 clipboard via ctypes (CF_UNICODETEXT). Elsewhere: wl-copy/xclip/pbcopy when present.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import time

IS_WINDOWS = sys.platform.startswith("win")
CF_UNICODETEXT = 13
GMEM_MOVEABLE = 0x0002


def _win():
    import ctypes
    from ctypes import wintypes
    u32, k32 = ctypes.windll.user32, ctypes.windll.kernel32
    u32.OpenClipboard.argtypes = [wintypes.HWND]
    u32.GetClipboardData.restype = wintypes.HANDLE
    u32.GetClipboardData.argtypes = [wintypes.UINT]
    u32.SetClipboardData.restype = wintypes.HANDLE
    u32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
    k32.GlobalLock.restype = ctypes.c_void_p
    k32.GlobalLock.argtypes = [wintypes.HGLOBAL]
    k32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
    k32.GlobalAlloc.restype = wintypes.HGLOBAL
    k32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
    return ctypes, u32, k32


def _open(u32) -> bool:
    for _ in range(20):                       # another program may hold the clipboard for a moment
        if u32.OpenClipboard(None):
            return True
        time.sleep(0.02)
    return False


def read() -> str:
    if IS_WINDOWS:
        ctypes, u32, k32 = _win()
        if not _open(u32):
            raise OSError("the clipboard is busy")
        try:
            h = u32.GetClipboardData(CF_UNICODETEXT)
            if not h:
                return ""
            p = k32.GlobalLock(h)
            try:
                return ctypes.wstring_at(p) if p else ""
            finally:
                k32.GlobalUnlock(h)
        finally:
            u32.CloseClipboard()
    for cmd in (["wl-paste", "-n"], ["xclip", "-selection", "clipboard", "-o"], ["pbpaste"]):
        if shutil.which(cmd[0]):
            return subprocess.run(cmd, capture_output=True, timeout=5).stdout.decode("utf-8", "replace")
    raise OSError("no system clipboard available")


def write_image(png: bytes) -> None:
    """Put a picture on the clipboard: as a bitmap (Office, Teams, Paint) and as PNG (browsers, chat apps)."""
    if IS_WINDOWS:
        import io

        from PIL import Image
        out = io.BytesIO()
        Image.open(io.BytesIO(png)).convert("RGB").save(out, "BMP")
        ctypes, u32, k32 = _win()
        u32.RegisterClipboardFormatW.argtypes, u32.RegisterClipboardFormatW.restype = [ctypes.c_wchar_p], ctypes.c_uint
        items = []
        for fmt, data in ((8, out.getvalue()[14:]), (u32.RegisterClipboardFormatW("PNG"), png)):      # 8 = CF_DIB: a BMP without its file header
            h = k32.GlobalAlloc(GMEM_MOVEABLE, len(data))
            ctypes.memmove(k32.GlobalLock(h), data, len(data))
            k32.GlobalUnlock(h)
            items.append((fmt, h))
        if not _open(u32):
            raise OSError("the clipboard is busy")
        try:
            u32.EmptyClipboard()
            if not all(u32.SetClipboardData(f, h) for f, h in items):
                raise OSError("could not set the clipboard")
        finally:
            u32.CloseClipboard()
        return
    for cmd in (["wl-copy", "-t", "image/png"], ["xclip", "-selection", "clipboard", "-t", "image/png"]):
        if shutil.which(cmd[0]):
            subprocess.run(cmd, input=png, timeout=5)
            return
    raise OSError("no system clipboard available")


def write(text: str) -> None:
    if IS_WINDOWS:
        ctypes, u32, k32 = _win()
        data = (text or "").encode("utf-16-le") + b"\x00\x00"
        h = k32.GlobalAlloc(GMEM_MOVEABLE, len(data))
        p = k32.GlobalLock(h)
        ctypes.memmove(p, data, len(data))
        k32.GlobalUnlock(h)
        if not _open(u32):
            raise OSError("the clipboard is busy")
        try:
            u32.EmptyClipboard()
            if not u32.SetClipboardData(CF_UNICODETEXT, h):
                raise OSError("could not set the clipboard")
        finally:
            u32.CloseClipboard()
        return
    for cmd in (["wl-copy"], ["xclip", "-selection", "clipboard"], ["pbcopy"]):
        if shutil.which(cmd[0]):
            subprocess.run(cmd, input=(text or "").encode(), timeout=5)
            return
    raise OSError("no system clipboard available")
