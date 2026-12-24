@echo off
REM Installation checks (13) + end-to-end self test against an in-process SSH server.
cd /d "%~dp0"
set EXE=DVSynq.exe
if not exist %EXE% set EXE=dist\DVSynq\DVSynq.exe
if exist %EXE% (
  "%EXE%" --selftest
) else (
  python -m dvsynq --selftest
)
type "%TEMP%\dvsynq_selftest.txt"
pause
