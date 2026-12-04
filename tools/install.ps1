<#
One-time install (run by Install.bat): checks Python, creates .venv, installs the requirements,
creates mitmproxy's certificate, and offers to build Dr. Mog's tutorial cards.
#>
param([switch]$Cards, [switch]$NoCards)   # answer the tutorial-card question up front
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")

function Find-Python {
  # the py launcher first (python.org installs), then python on PATH; skip the Microsoft Store stub
  foreach ($c in @(@("py", "-3"), @("python"), @("python3"))) {
    $cmd = Get-Command $c[0] -ErrorAction SilentlyContinue
    if (-not $cmd -or $cmd.Source -like "*WindowsApps*") { continue }
    $pre = @($c | Select-Object -Skip 1)
    $v = (& $c[0] @pre -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null)
    if ($v -and [version]$v -ge [version]"3.11") { return , $c }
  }
  return $null
}

Write-Host "== Primer install ==" -ForegroundColor Cyan
$py = Find-Python
if (-not $py) {
  Write-Host "Python 3.11 or newer is needed. Install it from https://www.python.org/downloads/" -ForegroundColor Yellow
  Write-Host "(tick 'Add python.exe to PATH' in the installer), then run Install.bat again."
  exit 1
}
if (-not (Test-Path ".venv\Scripts\python.exe")) {
  Write-Host "Creating the Python environment (.venv)..."
  $pre = @($py | Select-Object -Skip 1)
  & $py[0] @pre -m venv .venv
  if ($LASTEXITCODE) { throw "could not create .venv (see above)" }
}
Write-Host "Installing mitmproxy and the card builder's libraries (a few minutes the first time)..."
& .venv\Scripts\python.exe -m pip install --disable-pip-version-check -q -r requirements.txt
if ($LASTEXITCODE) { throw "pip install failed (see above)" }

# mitmproxy's certificate: created on first use; make it now so the emulator setup can install it
$ca = "$env:USERPROFILE\.mitmproxy\mitmproxy-ca-cert.pem"
if (-not (Test-Path $ca)) {
  & .venv\Scripts\python.exe -c "import os; from mitmproxy.certs import CertStore; d=os.path.expanduser('~/.mitmproxy'); os.makedirs(d, exist_ok=True); CertStore.from_store(d, 'mitmproxy', 2048)"
}
if (Test-Path $ca) { Write-Host "Certificate ready: $ca" } else { Write-Host "Certificate not created yet; Start Primer.bat will create it." }

if (-not $Cards -and -not $NoCards) {
  $a = Read-Host "Build Dr. Mog's English tutorial cards now? Downloads ~120 images from the game's image server (Y/n)"
  $Cards = $a -notmatch "^[nN]"
}
if ($Cards) { & .venv\Scripts\python.exe cards\build_cards.py }

Write-Host ""
Write-Host "Done. Next: start MuMu (root permission on), then double-click 'Start Primer.bat'." -ForegroundColor Green
