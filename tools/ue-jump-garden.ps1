# Builds THE HANGING GARDEN jump map, day (gates open) and night (gates shut), and takes matching pictures.
# Design: docs/JUMP_GARDEN.md. Play: .\tools\ue-play.ps1 -Map /Game/Firebird/Maps/L_TownGardenDay
#   .\tools\ue-jump-garden.ps1 [-Hours day,night] [-ShotsOnly] [-NoShots]
param(
  [string[]]$Hours = @('day', 'night'),
  [switch]$ShotsOnly,
  [switch]$NoShots,
  # 0 from the east spawn, 1 on the east tree platform looking at the dash gap, 2 down the jump line,
  # 3 over the whole garden from the south, 4 from the canopy nest
  [string]$Shots = '2100,-1300,300,150,-8;1950,0,600,180,-8;-2150,-1600,260,0,-12;0,-3400,2200,90,-32;-120,820,1050,-90,-22'
)
. "$PSScriptRoot\ue-common.ps1"
$Hours = $Hours -split ','
$out = Join-Path $FBRoot ('captures\ue\jump-garden-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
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

Enter-FBLock
try {
  if (-not $ShotsOnly) {
    $env:FB_GARDEN = $Hours -join ','
    Invoke-FBEditor 'build_jump_garden.py' "$out\build.log"
    Select-String -Path "$out\build.log" -Pattern 'FB_GARDEN|LogPython: Error' | ForEach-Object { $_.Line -replace '^\[.*?\]\[.*?\]', '' } | Select-Object -Unique -First 60
    if (-not (Select-String -Quiet -Path "$out\build.log" -Pattern 'FB_GARDEN DONE')) { throw "Garden build failed; see $out\build.log" }
  }

  if (-not $NoShots) {
    $names = @{ day = 'L_TownGardenDay'; night = 'L_TownGardenNight' }
    $env:FB_MAPS = ($Hours | ForEach-Object { $names[$_] }) -join ','
    $env:FB_SHOTS = $Shots
    $env:FB_OUT = $out -replace '\\', '/'
    Invoke-FBEditor 'map_shots.py' "$out\shots.log"
  }
} finally {
  Exit-FBLock
}

Write-Output "FB_GARDEN_OUT $out ($((Get-ChildItem $out -Filter *.png).Count) pictures)"
