@echo off
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0validate.ps1" %*
if not defined CI pause
