@echo off
setlocal
REM Runs DVSynq AI from this folder: the built dist\DVSynq\DVSynq.exe if present, otherwise the source with the
REM bundled runtime\ (no Python install needed). Most users simply install DVSynq-Setup-<version>.exe instead.
cd /d "%~dp0"
set "PYTHONHOME="
set "PYTHONPATH="
if exist "dist\DVSynq\DVSynq.exe" ( start "" "dist\DVSynq\DVSynq.exe" %* & exit /b 0 )
if exist "runtime\pythonw.exe" ( start "" "%~dp0runtime\pythonw.exe" -I -m dvsynq %* & exit /b 0 )
echo.
echo  Nothing to run here yet: runtime\ is missing (a plain git clone does not have it).
echo  Easiest: install DVSynq-Setup-^<version^>.exe from https://github.com/dheer629/DVSynq/releases/latest
echo  To run or build from source, download DVSynq-BuildKit-^<version^>.zip from the same page and unzip it.
echo.
pause
exit /b 1
