<#
Get new translations (run by Update.bat): git pull, refresh the libraries, rebuild the tutorial
cards if they were built before. Restart Primer afterwards.
#>
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
if (-not (Get-Command git -ErrorAction SilentlyContinue) -or -not (Test-Path ".git")) {
  Write-Host "Updating needs a git clone (and Git for Windows). Otherwise download a fresh copy from" -ForegroundColor Yellow
  Write-Host "https://github.com/mharrell/primer and copy your local\ folder (built cards) across."
  exit 1
}
git pull --ff-only
if ($LASTEXITCODE) { throw "git pull failed (local changes? see above)" }
if (Test-Path ".venv\Scripts\python.exe") {
  & .venv\Scripts\python.exe -m pip install --disable-pip-version-check -q -r requirements.txt
}
if (Test-Path "local\images") {
  Write-Host "Refreshing the tutorial cards..."
  & .venv\Scripts\python.exe cards\build_cards.py
}
Write-Host "Up to date. If Primer is running, close its window and start it again." -ForegroundColor Green
