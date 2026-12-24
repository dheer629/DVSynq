@echo off
setlocal
REM Starts DVSynq AI with a visible console that shows every message and error, then keeps the window open.
REM Use it when the app does not open - and send the text (or the log files listed at the end) to the developer.
title DVSynq AI - debug start
cd /d "%~dp0"
set "PYTHONHOME="
set "PYTHONPATH="
set "EXE="
if exist "%~dp0DVSynq.exe" set "EXE=%~dp0DVSynq.exe"
if not defined EXE if exist "%~dp0dist\DVSynq\DVSynq.exe" set "EXE=%~dp0dist\DVSynq\DVSynq.exe"
echo DVSynq AI debug start - %DATE% %TIME%
echo Windows: & ver
if defined EXE (
  echo Program: %EXE%
  echo.
  echo --- installation checks ---
  start "" /wait /b "%EXE%" --smoke
  type "%TEMP%\dvsynq_selftest.txt" 2>nul
  echo.
  echo --- starting the window (close it to return here) ---
  start "" /wait /b "%EXE%" --gui %*
) else if exist "runtime\python.exe" (
  echo Program: source with runtime\python.exe
  "runtime\python.exe" -I -m dvsynq --smoke
  "runtime\python.exe" -I -m dvsynq --gui %*
) else (
  echo DVSynq.exe was not found next to this file.
)
echo.
echo Exit code: %errorlevel%
echo Log files:
echo   %TEMP%\dvsynq_console.log
echo   %APPDATA%\DVSynq\logs\startup_error.log
if exist "%APPDATA%\DVSynq\logs\startup_error.log" ( echo. & echo --- startup_error.log --- & type "%APPDATA%\DVSynq\logs\startup_error.log" )
if exist "%TEMP%\dvsynq_console.log" ( echo. & echo --- last lines of dvsynq_console.log --- & powershell -NoProfile -Command "Get-Content -Tail 40 '%TEMP%\dvsynq_console.log'" )
echo.
pause
