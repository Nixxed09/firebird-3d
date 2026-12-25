# Pre-flights, imports the Sunken Cathedral Cloister & Catacomb Crypt Tier-1 AAA Kit
# (Nanite + Weathered PBR), and builds /Game/Firebird/Maps/L_SunkenCrypt with the 1888 Paris Horizon Ring.
param(
  [switch]$SkipImport,
  [switch]$SkipBuild,
  [switch]$NoShots,
  [ValidateRange(0,86400)][int]$WaitSeconds = 3600,
  [string]$Shots = '-880,740,185,-48,4;0,-1120,185,-90,-14;0,-2860,-560,-90,-4'
)
$ErrorActionPreference = "Stop"
. "$PSScriptRoot\ue-common.ps1"

$kitJson = Join-Path $FBRoot 'engine\Content\Firebird\RawArt\SunkenCrypt\kit.json'
if (Test-Path -LiteralPath $kitJson) {
  & python (Join-Path $PSScriptRoot 'art\kit_compile.py') --kit $kitJson --preflight
  if ($LASTEXITCODE -ne 0) { throw "Sunken Crypt kit pre-flight failed before Unreal launch." }
}

$out = Join-Path $FBRoot ('captures\ue\sunken-crypt-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
New-Item -ItemType Directory -Force -Path $out | Out-Null

function Invoke-FBEditor([string]$Name, [string]$Log) {
  $py = (Join-Path $PSScriptRoot "editor\$Name") -replace '\\', '/'
  $p = $null
  try {
    $p = Start-Process $FBEditorCmd -PassThru -WindowStyle Hidden -ArgumentList @("`"$FBProject`"", "-ExecCmds=`"py $py`"", '-unattended', '-nosplash', '-RenderOffscreen', '-ResX=1600', '-ResY=900', "-abslog=`"$Log`"")
    $null = $p.Handle
    if (-not $p.WaitForExit(1800000)) { Stop-FBProcessTree $p; throw "$Name timed out" }
  } finally {
    Stop-FBProcessTree $p
  }
}

Enter-FBLock -WaitSeconds $WaitSeconds
try {
  if (-not $SkipImport) {
    Invoke-FBEditor 'import_sunken_crypt_kit.py' "$out\import.log"
    Select-String -Path "$out\import.log" -Pattern 'FB_SC_IMPORT|LogPython: Error|Failed to compile' | ForEach-Object { $_.Line -replace '^\[.*?\]\[.*?\]', '' } | Select-Object -Unique -First 40
    if (-not (Select-String -Quiet -Path "$out\import.log" -Pattern 'FB_SC_IMPORT DONE')) { throw "Sunken Crypt kit import failed; see $out\import.log" }
  }

  if (-not $SkipBuild) {
    Invoke-FBEditor 'build_sunken_crypt.py' "$out\build.log"
    Select-String -Path "$out\build.log" -Pattern 'FB_SC|FB_HORIZON|LogPython: Error|Failed to compile' | ForEach-Object { $_.Line -replace '^\[.*?\]\[.*?\]', '' } | Select-Object -Unique -First 40
    if (-not (Select-String -Quiet -Path "$out\build.log" -Pattern 'FB_SC DONE')) { throw "Sunken Crypt map build failed; see $out\build.log" }
  }

  if (-not $NoShots) {
    $env:FB_MAPS = 'L_SunkenCrypt'
    $env:FB_SHOTS = $Shots
    $env:FB_OUT = $out -replace '\\', '/'
    Invoke-FBEditor 'map_shots.py' "$out\shots.log"
  }
} finally {
  Exit-FBLock
}

Write-Output "FB_SC_OUT $out ($((Get-ChildItem $out -Filter *.png).Count) pictures)"
