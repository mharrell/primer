<#
Point a MuMu Player (Android) instance at Primer.

  .\tools\setup_emulator.ps1                    # finds the running MuMu instance with the game
  .\tools\setup_emulator.ps1 -Port 16416        # or name the instance's adb port
  .\tools\setup_emulator.ps1 -Off               # stop using the proxy (normal internet again)

What it does:
  1. adb root on the instance (MuMu: Settings > Other > Root permission must be on)
  2. installs mitmproxy's CA certificate into the system trust store the apps use
     (Android 14+ keeps it in an APEX mount, so this goes through tools/android_ca.sh)
  3. sets the instance's proxy to this PC's mitmproxy (10.0.2.2:8080 by default)
  4. force-stops the game so its next launch trusts the certificate

The certificate install does NOT survive an emulator restart: run this again after every
MuMu restart, then launch the game. Run mitmproxy at least once first, so the CA exists.
#>
param(
  [int]$Port = 0,
  [string]$Adb = "",
  [string]$Cert = "$env:USERPROFILE\.mitmproxy\mitmproxy-ca-cert.pem",
  [string]$Proxy = "10.0.2.2:8080",
  [string]$Package = "jp.mbga.a12019103.lite",
  [switch]$Off
)
$ErrorActionPreference = "Continue"
if (-not $Adb) {
  $candidates = @("C:\Program Files\Netease\MuMuPlayer\nx_main\adb.exe", "C:\Program Files\Netease\MuMuPlayer-12.0\shell\adb.exe")
  $Adb = ($candidates | Where-Object { Test-Path $_ } | Select-Object -First 1)
  if (-not $Adb) { $Adb = (Get-Command adb -ErrorAction SilentlyContinue).Source }
  if (-not $Adb) { throw "adb not found: pass -Adb <path to adb.exe>" }
}
if (-not $Port) {
  # find the instance: MuMu's usual adb ports (16384, 16416, ... and the older 555x/7555); prefer one
  # with the game installed
  $found = @()
  foreach ($p in @(16384, 16416, 16448, 16480, 5555, 5557, 5559, 7555)) {
    $r = (& $Adb connect "127.0.0.1:$p" 2>&1 | Out-String)
    if ($r -match "connected") {
      $pk = (& $Adb -s "127.0.0.1:$p" shell pm list packages $Package 2>&1 | Out-String)
      $aid = (& $Adb -s "127.0.0.1:$p" shell settings get secure android_id 2>&1 | Out-String).Trim()
      $found += [pscustomobject]@{ Port = $p; Game = ($pk -match [regex]::Escape($Package)); Id = $aid }
    }
  }
  # one instance can answer on several ports; several instances with the game: ask which one
  $withGame = @($found | Where-Object Game | Group-Object Id)
  if ($withGame.Count -gt 1) {
    $ports = ($withGame | ForEach-Object { $_.Group[0].Port }) -join ", "
    throw "several MuMu instances have the game (adb ports $ports): run again with -Port <one of them>"
  }
  $pick = ($found | Where-Object Game | Select-Object -First 1)
  if (-not $pick) { $pick = ($found | Select-Object -First 1) }
  if (-not $pick) { throw "no running MuMu instance found - start the emulator first (or pass -Port <adb port>)" }
  $Port = $pick.Port
  Write-Host "emulator found on adb port $Port$(if (-not $pick.Game) { ' (the game is not installed there yet)' })"
}
$dev = "127.0.0.1:$Port"
& $Adb connect $dev | Out-Null

if ($Off) {
  & $Adb -s $dev shell settings put global http_proxy :0
  Write-Host "proxy off for $dev"
  exit 0
}
if (-not (Test-Path $Cert)) { throw "no mitmproxy CA at $Cert - run mitmdump once first (it creates the CA)" }
$lib = Join-Path $PSScriptRoot "android_ca.sh"

# adb root restarts adbd, so reconnect afterwards
& $Adb -s $dev root | Out-Null
Start-Sleep -Seconds 3
& $Adb connect $dev | Out-Null
Start-Sleep -Seconds 1
$id = (& $Adb -s $dev shell id | Out-String)
if ($id -notmatch "uid=0") { throw "no root on $dev - enable root in the MuMu instance's settings, restart it, and try again" }

# mitmproxy's CA file name in Android's store is its subject hash, the same for every mitmproxy CA
& $Adb -s $dev push $Cert /data/local/tmp/c8750f0d.0 | Out-Null
& $Adb -s $dev push $lib /data/local/tmp/android_ca.sh | Out-Null
& $Adb -s $dev shell sh /data/local/tmp/android_ca.sh c8750f0d.0
& $Adb -s $dev shell settings put global http_proxy $Proxy
& $Adb -s $dev shell am force-stop $Package
Write-Host "done: $dev trusts mitmproxy and uses proxy $Proxy. Start mitmdump with Primer, then launch the game."
