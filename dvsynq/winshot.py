"""A picture of DVSynq's own window (Windows). Only this process's window is captured, also when another window covers it."""
from __future__ import annotations

import io
import os
import sys

IS_WINDOWS = sys.platform.startswith("win")


def own_window() -> int:
    """Handle of the largest visible top-level window of this process."""
    import ctypes
    from ctypes import wintypes
    u32, best = ctypes.windll.user32, [0, 0]
    proto = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def each(hwnd, _):
        pid, r = wintypes.DWORD(), wintypes.RECT()
        u32.GetWindowThreadProcessId(wintypes.HWND(hwnd), ctypes.byref(pid))
        if pid.value == os.getpid() and u32.IsWindowVisible(wintypes.HWND(hwnd)) and not u32.IsIconic(wintypes.HWND(hwnd)):
            u32.GetClientRect(wintypes.HWND(hwnd), ctypes.byref(r))
            if r.right * r.bottom > best[1]:
                best[:] = [hwnd, r.right * r.bottom]
        return True
    u32.EnumWindows(proto(each), 0)
    return best[0]


def capture() -> bytes:
    """PNG of the content of the DVSynq window."""
    if not IS_WINDOWS:
        raise OSError("only the DVSynq window on Windows can be captured this way")
    import ctypes
    from ctypes import wintypes

    from PIL import Image
    hwnd = own_window()
    if not hwnd:
        raise OSError("DVSynq runs in a browser window, or its window is minimised")
    u32, g32 = ctypes.windll.user32, ctypes.windll.gdi32
    H, VP = wintypes.HANDLE, ctypes.c_void_p
    for f, args, res in ((u32.GetDC, [wintypes.HWND], H), (u32.ReleaseDC, [wintypes.HWND, H], ctypes.c_int), (u32.PrintWindow, [wintypes.HWND, H, wintypes.UINT], wintypes.BOOL),
                         (g32.CreateCompatibleDC, [H], H), (g32.CreateCompatibleBitmap, [H, ctypes.c_int, ctypes.c_int], H), (g32.SelectObject, [H, H], H),
                         (g32.DeleteObject, [H], wintypes.BOOL), (g32.DeleteDC, [H], wintypes.BOOL),
                         (g32.GetDIBits, [H, H, wintypes.UINT, wintypes.UINT, VP, VP, wintypes.UINT], ctypes.c_int)):
        f.argtypes, f.restype = args, res

    class Header(ctypes.Structure):
        _fields_ = [("size", wintypes.DWORD), ("w", wintypes.LONG), ("h", wintypes.LONG), ("planes", wintypes.WORD), ("bits", wintypes.WORD), ("comp", wintypes.DWORD),
                    ("img", wintypes.DWORD), ("xp", wintypes.LONG), ("yp", wintypes.LONG), ("used", wintypes.DWORD), ("imp", wintypes.DWORD)]
    r = wintypes.RECT()
    u32.GetClientRect(wintypes.HWND(hwnd), ctypes.byref(r))
    w, h = r.right, r.bottom
    dc = u32.GetDC(hwnd)
    mem = g32.CreateCompatibleDC(dc)
    bmp = g32.CreateCompatibleBitmap(dc, w, h)
    old = g32.SelectObject(mem, bmp)
    try:
        if not u32.PrintWindow(hwnd, mem, 1 | 2):          # PW_CLIENTONLY | PW_RENDERFULLCONTENT: also what WebView2 draws with the GPU
            raise OSError("Windows did not return a picture of the window")
        g32.SelectObject(mem, old)
        head, buf = Header(ctypes.sizeof(Header), w, -h, 1, 32, 0, 0, 0, 0, 0, 0), ctypes.create_string_buffer(w * h * 4)
        if g32.GetDIBits(mem, bmp, 0, h, buf, ctypes.byref(head), 0) != h:
            raise OSError("the picture of the window could not be read")
    finally:
        g32.DeleteObject(bmp)
        g32.DeleteDC(mem)
        u32.ReleaseDC(hwnd, dc)
    im = Image.frombuffer("RGB", (w, h), buf.raw, "raw", "BGRX", 0, 1)
    if im.getextrema() == ((0, 0), (0, 0), (0, 0)):
        raise OSError("the picture of the window is empty")
    out = io.BytesIO()
    im.save(out, "PNG")
    return out.getvalue()
