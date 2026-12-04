@echo off
rem Every session: set up the emulator and run the translating proxy. Close this window to stop.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\start.ps1" %*
pause
