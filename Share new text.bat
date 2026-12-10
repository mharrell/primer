@echo off
rem Send back the Japanese text Primer noted while you played, so it can be translated.
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Primer isn't installed yet: double-click Install.bat first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" tools\share_text.py %*
pause
