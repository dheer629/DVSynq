# PyInstaller spec - builds the windowed app as a folder: dist\DVSynq\DVSynq.exe + dist\DVSynq\_internal\
# (a folder build starts at once and does not unpack DLLs into %TEMP% - which company policies / antivirus often block)
# pyinstaller --noconfirm DVSynq.spec
import importlib.util
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs, collect_submodules

datas = [("dvsynq/static", "dvsynq/static"), ("dvsynq/kb", "dvsynq/kb")]
datas += collect_data_files("webview")
# local OCR: RapidOCR models + config, onnxruntime and pdfium native libraries
datas += collect_data_files("rapidocr_onnxruntime") + collect_data_files("pypdfium2_raw") + collect_data_files("pypdfium2")
# the terminal for local shells: without OpenConsole.exe and winpty-agent.exe every local shell ends at once
if sys.platform == "win32":
    pty = Path(importlib.util.find_spec("winpty").origin).parent
    helpers = [(str(pty / n), "winpty") for n in ("OpenConsole.exe", "winpty-agent.exe")]
    datas += helpers
binaries = collect_dynamic_libs("onnxruntime") + collect_dynamic_libs("pypdfium2_raw")
hidden = collect_submodules("webview") + collect_submodules("paramiko") + [
    "serial.tools.list_ports", "yaml", "sqlite3", "dvsynq.cli", "winpty", "psutil", "clr", "aiohttp", "dvsynq.testing", "PIL.ImageGrab", "pypdf",
] + collect_submodules("rapidocr_onnxruntime") + ["onnxruntime", "cv2", "pyclipper", "shapely", "pypdfium2", "pypdfium2_raw", "dvsynq.ocr"]

a = Analysis(["DVSynq.py"], pathex=["."], datas=datas, binaries=binaries, hiddenimports=hidden,
             excludes=["tkinter", "matplotlib", "PyQt5", "PySide6", "IPython", "pandas", "scipy"], noarchive=False)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="DVSynq", console=False, upx=False,
          icon="assets/dvsynq.ico", version="assets/version_info.txt")
coll = COLLECT(exe, a.binaries, a.datas, name="DVSynq", upx=False)
