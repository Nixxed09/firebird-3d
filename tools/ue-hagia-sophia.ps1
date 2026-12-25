# Pre-flights, imports the Byzantine Hagia Sophia Pendentive Basilica Tier-1 AAA Kit
# (Nanite + Weathered PBR), and builds /Game/Firebird/Maps/L_HagiaSophia with the Constantinople Horizon Ring.
param(
  [switch]$SkipImport,
  [switch]$SkipBuild,
  [switch]$NoShots,
  [ValidateRange(0,86400)][int]$WaitSeconds = 3600,
  [string]$Shots = '-3060,-160,185,3,11;-1080,0,185,0,19;-160,1060,540,-42,-14'
)
$ErrorActionPreference = "Stop"
. "$PSScriptRoot\ue-common.ps1"

$kitJson = Join-Path $FBRoot 'engine\Content\Firebird\RawArt\HagiaSophia\kit.json'
if (Test-Path -LiteralPath $kitJson) {
  & python (Join-Path $PSScriptRoot 'art\kit_compile.py') --kit $kitJson --preflight
  if ($LASTEXITCODE -ne 0) { throw "Hagia Sophia kit pre-flight failed before Unreal launch." }
}

$out = Join-Path $FBRoot ('captures\ue\hagia-sophia-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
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
    Invoke-FBEditor 'import_hagia_sophia_kit.py' "$out\import.log"
    Select-String -Path "$out\import.log" -Pattern 'FB_HS_IMPORT|LogPython: Error|Failed to compile' | ForEach-Object { $_.Line -replace '^\[.*?\]\[.*?\]', '' } | Select-Object -Unique -First 40
    if (-not (Select-String -Quiet -Path "$out\import.log" -Pattern 'FB_HS_IMPORT DONE')) { throw "Hagia Sophia kit import failed; see $out\import.log" }
  }

  if (-not $SkipBuild) {
    Invoke-FBEditor 'build_hagia_sophia.py' "$out\build.log"
    Select-String -Path "$out\build.log" -Pattern 'FB_HS|FB_HORIZON|LogPython: Error|Failed to compile' | ForEach-Object { $_.Line -replace '^\[.*?\]\[.*?\]', '' } | Select-Object -Unique -First 40
    if (-not (Select-String -Quiet -Path "$out\build.log" -Pattern 'FB_HS DONE')) { throw "Hagia Sophia map build failed; see $out\build.log" }
  }

  if (-not $NoShots) {
    $env:FB_MAPS = 'L_HagiaSophia'
    $env:FB_SHOTS = $Shots
    $env:FB_OUT = $out -replace '\\', '/'
    Invoke-FBEditor 'map_shots.py' "$out\shots.log"
  }
} finally {
  Exit-FBLock
}

Write-Output "FB_HS_OUT $out ($((Get-ChildItem $out -Filter *.png).Count) pictures)"
