@echo off
rem One-time install: Python environment, mitmproxy, certificate, tutorial cards.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\install.ps1" %*
pause
