@echo off
setlocal EnableDelayedExpansion
REM Builds the app folder dist\DVSynq\ (DVSynq.exe + _internal\), the same way CI does.
REM Uses the bundled runtime\ (Python 3.12 with every dependency and PyInstaller pre-installed):
REM nothing to install, no venv, no pip, no internet. runtime\ is inside DVSynq-BuildKit-<version>.zip on the Releases page.
title DVSynq AI - build exe
cd /d "%~dp0"
set "PYTHONHOME="
set "PYTHONPATH="
set "PIP_REQUIRE_VIRTUALENV="

set "BPY="
if exist "runtime\python.exe" (
  set "BPY=%~dp0runtime\python.exe"
  echo [1/4] Using the bundled runtime\
) else (
  call :fallback || goto :noruntime
)
"!BPY!" -I -c "import sys, PyInstaller, webview, aiohttp, paramiko; print('     Python', sys.version.split()[0], '| PyInstaller', PyInstaller.__version__)" || goto :noruntime

echo [2/4] Unit tests ...
"!BPY!" -m pytest -q -p no:cacheprovider tests
if errorlevel 1 (
  if /i "%~1"=="/strict" goto :err
  echo     WARNING: some tests failed ^(see above^) - building anyway; use Build_EXE.bat /strict to stop on test failures
)
echo [3/4] Building dist\DVSynq\ (2-4 minutes) ...
if exist dist\DVSynq rmdir /s /q dist\DVSynq
"!BPY!" -m PyInstaller --noconfirm --clean --distpath dist --workpath build DVSynq.spec || goto :err
if not exist "dist\DVSynq\DVSynq.exe" goto :err
copy /y installer\dvsynq.cmd dist\DVSynq\ >nul
echo [4/4] Smoke test of the built app ...
"dist\DVSynq\DVSynq.exe" --smoke
type "%TEMP%\dvsynq_selftest.txt"
echo.
echo  Done:  %cd%\dist\DVSynq\DVSynq.exe
echo  Copy the whole dist\DVSynq folder anywhere and double-click DVSynq.exe (no Python needed).
if /i not "%~1"=="/quiet" pause
exit /b 0

:fallback
REM no runtime\ (plain git clone): a Python 3.12/3.11 with venv, packages from wheels\ (3.12) or PyPI
for %%V in (3.12 3.11) do (
  if not defined BPY (
    py -%%V -c "import venv, ensurepip" >nul 2>&1 && (
      if not exist ".venv\Scripts\python.exe" ( echo [1/4] No runtime\ - creating .venv with Python %%V & py -%%V -m venv .venv )
      if exist ".venv\Scripts\python.exe" set "BPY=%~dp0.venv\Scripts\python.exe"
    )
  )
)
if not defined BPY exit /b 1
"!BPY!" -c "import PyInstaller, webview, aiohttp" >nul 2>&1 && exit /b 0
if exist wheels ( "!BPY!" -m pip install --find-links wheels -r requirements-dev.txt ) else ( "!BPY!" -m pip install -r requirements-dev.txt )
exit /b %errorlevel%

:noruntime
echo.
echo  The bundled runtime\ folder is missing (a plain git clone does not have it).
echo  Get it one of these ways, then run Build_EXE.bat again:
echo    1. Download DVSynq-BuildKit-^<version^>.zip from https://github.com/dheer629/DVSynq/releases/latest
echo       and unzip it - it is this source plus runtime\.
echo    2. Or download DVSynq-runtime-win64-py312.zip from the same page and unzip it into this folder.
echo    3. Or run Get_Runtime.bat (needs the GitHub CLI "gh", signed in - the repository is private).
echo  You do not need to build at all to use the app: install DVSynq-Setup-^<version^>.exe from the same page.
if /i not "%~1"=="/quiet" pause
exit /b 1
:err
echo.
echo  BUILD FAILED - see the messages above.
if /i not "%~1"=="/quiet" pause
exit /b 1
