# Fails if Firebird's movement has changed. Phoenix likes it as it is (2026-12-16).
#   .\tools\check-movement-lock.ps1
# What is locked and how to change it on purpose: docs/MOVEMENT_LOCK.md
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$lock = Get-Content -Raw -LiteralPath (Join-Path $PSScriptRoot 'movement-lock.json') | ConvertFrom-Json
$bad = @()

foreach ($f in $lock.files.PSObject.Properties) {
  $path = Join-Path $root $f.Name
  if (!(Test-Path -LiteralPath $path)) { $bad += "missing file: $($f.Name)"; continue }
  $text = Get-Content -Raw -LiteralPath $path
  foreach ($line in $f.Value) {
    if (!$text.Contains($line)) { $bad += "$($f.Name): changed or gone: $line" }
  }
}

# Hero stat rows: BonusHp, SpeedMult, ReloadMult, BellBonus, HealBonus, DashMult, BonusSparks
$heroes = Join-Path $root $lock.heroes.file
if (Test-Path -LiteralPath $heroes) {
  $row = '^\s*(-?[\d.]+)f?,\s*([\d.]+)f?,\s*([\d.]+)f?,\s*([\d.]+)f?,\s*([\d.]+)f?,\s*([\d.]+)f?,\s*(\d+)\s*$'
  $n = 0
  foreach ($l in Get-Content -LiteralPath $heroes) {
    if ($l -match $row) {
      $n++
      if ([double]$Matches[2] -ne 1.0) { $bad += "hero row ${n}: SpeedMult is $($Matches[2]) (must be 1.0)" }
      if ([double]$Matches[6] -ne 1.0) { $bad += "hero row ${n}: DashMult is $($Matches[6]) (must be 1.0)" }
    }
  }
}

if ($bad.Count) {
  Write-Host "MOVEMENT LOCK: FAILED ($($bad.Count))" -ForegroundColor Red
  $bad | ForEach-Object { Write-Host "  $_" }
  Write-Host "Phoenix likes the movement as it is. Put it back, or see docs/MOVEMENT_LOCK.md rule 4."
  exit 1
}
Write-Host "MOVEMENT LOCK: ok" -ForegroundColor Green
