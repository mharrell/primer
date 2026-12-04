<#
Every session (run by "Start Primer.bat"): sets up the emulator (certificate + proxy; needed after
every MuMu restart) and runs the translating proxy in this window. Close the window to stop it.

  Start Primer.bat                 # finds the MuMu instance with the game
  Start Primer.bat -Port 16416     # or name its adb port
  Start Primer.bat -SkipEmulator   # proxy only
#>
param([int]$Port = 0, [switch]$SkipEmulator)
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
if (-not (Test-Path ".venv\Scripts\mitmdump.exe")) {
  Write-Host "Primer isn't installed yet: double-click Install.bat first." -ForegroundColor Yellow
  exit 1
}
$ca = "$env:USERPROFILE\.mitmproxy\mitmproxy-ca-cert.pem"
if (-not (Test-Path $ca)) {
  & .venv\Scripts\python.exe -c "import os; from mitmproxy.certs import CertStore; d=os.path.expanduser('~/.mitmproxy'); os.makedirs(d, exist_ok=True); CertStore.from_store(d, 'mitmproxy', 2048)"
}
if (-not $SkipEmulator) {
  Write-Host "Setting up the emulator..." -ForegroundColor Cyan
  try {
    if ($Port) { & (Join-Path $PSScriptRoot "setup_emulator.ps1") -Port $Port } else { & (Join-Path $PSScriptRoot "setup_emulator.ps1") }
  } catch {
    Write-Host "Emulator setup failed: $($_.Exception.Message)" -ForegroundColor Yellow
    Write-Host "Starting the proxy anyway; fix the emulator and run this again if the game can't connect."
  }
}
Write-Host ""
Write-Host "Primer is running. Launch the game in the emulator. Keep this window open; close it to stop." -ForegroundColor Green
Write-Host "(While Primer is stopped the emulator has no internet: use 'Turn off proxy.bat' to go back to normal.)"
Write-Host ""
& .venv\Scripts\mitmdump.exe -p 8080 -s proxy\primer.py
