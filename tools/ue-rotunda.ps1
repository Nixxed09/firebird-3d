# Pre-flights, imports the Old-World Pantheon & Crystal Rotunda 2K PBR & Blender FBX kit,
# and builds /Game/Firebird/Maps/L_OldWorldRotunda.
param(
  [switch]$SkipImport,
  [switch]$SkipBuild,
  [switch]$NoShots,
  [ValidateRange(0,86400)][int]$WaitSeconds = 3600,
  [string]$Shots = '-2680,-180,185,5,9;-920,0,185,0,12;0,1040,540,-90,-14;-2120,-960,185,-96,-2'
)
$ErrorActionPreference = "Stop"
. "$PSScriptRoot\ue-common.ps1"

$kitJson = Join-Path $FBRoot 'engine\Content\Firebird\RawArt\Rotunda\kit.json'
if (Test-Path -LiteralPath $kitJson) {
  & python (Join-Path $PSScriptRoot 'art\kit_compile.py') --kit $kitJson --preflight
  if ($LASTEXITCODE -ne 0) { throw "Rotunda kit pre-flight failed before Unreal launch." }
}

$out = Join-Path $FBRoot ('captures\ue\rotunda-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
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
    Invoke-FBEditor 'import_rotunda_kit.py' "$out\import.log"
    Select-String -Path "$out\import.log" -Pattern 'FB_ROT_IMPORT|LogPython: Error|Failed to compile' | ForEach-Object { $_.Line -replace '^\[.*?\]\[.*?\]', '' } | Select-Object -Unique -First 40
    if (-not (Select-String -Quiet -Path "$out\import.log" -Pattern 'FB_ROT_IMPORT DONE')) { throw "Rotunda kit import failed; see $out\import.log" }
  }

  if (-not $SkipBuild) {
    Invoke-FBEditor 'build_rotunda.py' "$out\build.log"
    Select-String -Path "$out\build.log" -Pattern 'FB_ROT|LogPython: Error|Failed to compile' | ForEach-Object { $_.Line -replace '^\[.*?\]\[.*?\]', '' } | Select-Object -Unique -First 40
    if (-not (Select-String -Quiet -Path "$out\build.log" -Pattern 'FB_ROT DONE')) { throw "Rotunda map build failed; see $out\build.log" }
  }

  if (-not $NoShots) {
    $env:FB_MAPS = 'L_OldWorldRotunda'
    $env:FB_SHOTS = $Shots
    $env:FB_OUT = $out -replace '\\', '/'
    Invoke-FBEditor 'map_shots.py' "$out\shots.log"
  }
} finally {
  Exit-FBLock
}

Write-Output "FB_ROT_OUT $out ($((Get-ChildItem $out -Filter *.png).Count) pictures)"
