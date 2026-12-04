@echo off
rem Give the emulator normal internet again (stop using Primer).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\setup_emulator.ps1" -Off %*
pause
