# Pre-flights, imports the Milan Galleria Vittorio Emanuele II (1877) Tier-1 AAA Kit
# (Nanite + Weathered PBR), and builds /Game/Firebird/Maps/L_MilanGalleria with the Old-World Horizon Ring.
param(
  [switch]$SkipImport,
  [switch]$SkipBuild,
  [switch]$NoShots,
  [ValidateRange(0,86400)][int]$WaitSeconds = 3600,
  [string]$Shots = '-2980,-180,185,4,9;-1160,0,185,0,18;-180,585,540,-42,-14;-2360,-960,185,-96,-2'
)
$ErrorActionPreference = "Stop"
. "$PSScriptRoot\ue-common.ps1"

$kitJson = Join-Path $FBRoot 'engine\Content\Firebird\RawArt\Galleria\kit.json'
if (Test-Path -LiteralPath $kitJson) {
  & python (Join-Path $PSScriptRoot 'art\kit_compile.py') --kit $kitJson --preflight
  if ($LASTEXITCODE -ne 0) { throw "Galleria kit pre-flight failed before Unreal launch." }
}

$out = Join-Path $FBRoot ('captures\ue\galleria-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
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
    Invoke-FBEditor 'import_galleria_kit.py' "$out\import.log"
    Select-String -Path "$out\import.log" -Pattern 'FB_GAL_IMPORT|LogPython: Error|Failed to compile' | ForEach-Object { $_.Line -replace '^\[.*?\]\[.*?\]', '' } | Select-Object -Unique -First 40
    if (-not (Select-String -Quiet -Path "$out\import.log" -Pattern 'FB_GAL_IMPORT DONE')) { throw "Galleria kit import failed; see $out\import.log" }
  }

  if (-not $SkipBuild) {
    Invoke-FBEditor 'build_galleria.py' "$out\build.log"
    Select-String -Path "$out\build.log" -Pattern 'FB_GAL|FB_HORIZON|LogPython: Error|Failed to compile' | ForEach-Object { $_.Line -replace '^\[.*?\]\[.*?\]', '' } | Select-Object -Unique -First 40
    if (-not (Select-String -Quiet -Path "$out\build.log" -Pattern 'FB_GAL DONE')) { throw "Galleria map build failed; see $out\build.log" }
  }

  if (-not $NoShots) {
    $env:FB_MAPS = 'L_MilanGalleria'
    $env:FB_SHOTS = $Shots
    $env:FB_OUT = $out -replace '\\', '/'
    Invoke-FBEditor 'map_shots.py' "$out\shots.log"
  }
} finally {
  Exit-FBLock
}

Write-Output "FB_GAL_OUT $out ($((Get-ChildItem $out -Filter *.png).Count) pictures)"
