# Builds Step 0 Twin Yards Day & Night gray-box Duel maps (docs/WORLD_PLAN.md) and captures comparison shots.
#   .\tools\ue-twin-yards.ps1 [-Hours day,night] [-ShotsOnly] [-NoShots]
param(
  [string[]]$Hours = @('day', 'night'),
  [switch]$ShotsOnly,
  [switch]$NoShots,
  # 4 matching angles across Day and Night:
  # 0: Sun Yard looking toward Mid courtyard (proves mid open by day, barricaded by night + bridge overhead)
  # 1: South Wagon Alley looking west (proves stalls clutter by day, cleared long sightline by night)
  # 2: Elevated 2nd-story window looking across Mid & Moon House (proves upper plank bridge & sky dome)
  # 3: Cellar entrance / under-mid looking west (proves cellar hatch sealed by day, open lit shortcut by night)
  [string]$Shots = '740,-40,170,180,-4;1150,-920,170,180,-2;860,300,560,192,-12;680,0,150,180,-26'
)
. "$PSScriptRoot\ue-common.ps1"
$Hours = $Hours -split ','
$out = Join-Path $FBRoot ('captures\ue\twin-yards-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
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
    $env:FB_TWIN = $Hours -join ','
    Invoke-FBEditor 'build_twin_yards.py' "$out\build.log"
    Select-String -Path "$out\build.log" -Pattern 'FB_TWIN|LogPython: Error|Failed to compile' | ForEach-Object { $_.Line -replace '^\[.*?\]\[.*?\]', '' } | Select-Object -Unique -First 60
    if (-not (Select-String -Quiet -Path "$out\build.log" -Pattern 'FB_TWIN DONE')) { throw "Twin Yards build failed; see $out\build.log" }
  }

  if (-not $NoShots) {
    $names = @{ day = 'L_TownTwinDay'; night = 'L_TownTwinNight' }
    $env:FB_MAPS = ($Hours | ForEach-Object { $names[$_] }) -join ','
    $env:FB_SHOTS = $Shots
    $env:FB_OUT = $out -replace '\\', '/'
    Invoke-FBEditor 'map_shots.py' "$out\shots.log"
  }
} finally {
  Exit-FBLock
}

Write-Output "FB_TWIN_OUT $out ($((Get-ChildItem $out -Filter *.png).Count) pictures)"
