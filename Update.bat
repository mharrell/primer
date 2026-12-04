@echo off
rem Get new translations, then restart Primer.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\update.ps1" %*
pause
