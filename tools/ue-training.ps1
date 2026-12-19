# Builds the Drill Yard training run, L_TrainingYard (docs/TRAINING_COURSE.md), and takes a picture of each station.
#   .\tools\ue-training.ps1 [-ShotsOnly] [-NoShots]   Close nothing: it runs its own hidden editor.
param(
  [switch]$ShotsOnly,
  [switch]$NoShots,
  # 0 start bell down the lantern lane, 1 the ditch and hose gate from the ledge, 2 the dash gap,
  # 3 side-step alley, 4 the gallery, 5 the long shot from the brass spot, 6 the bell yard from above
  [string]$Shots = '100,0,170,0,-4;2100,0,300,0,-8;4800,0,300,0,-6;6750,0,300,0,-6;8150,0,300,0,-4;10550,0,280,0,2;11000,-1400,900,70,-30'
)
. "$PSScriptRoot\ue-common.ps1"
$out = Join-Path $FBRoot ('captures\ue\training-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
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
    Invoke-FBEditor 'build_training.py' "$out\build.log"
    Select-String -Path "$out\build.log" -Pattern 'FB_TRAIN|LogPython: Error|Failed to compile' | ForEach-Object { $_.Line -replace '^\[.*?\]\[.*?\]', '' } | Select-Object -Unique -First 60
    if (-not (Select-String -Quiet -Path "$out\build.log" -Pattern 'FB_TRAIN DONE')) { throw "Training build failed; see $out\build.log" }
  }

  if (-not $NoShots) {
    $env:FB_MAPS = 'L_TrainingYard'
    $env:FB_SHOTS = $Shots
    $env:FB_OUT = $out -replace '\\', '/'
    Invoke-FBEditor 'map_shots.py' "$out\shots.log"
  }
} finally {
  Exit-FBLock
}

Write-Output "FB_TRAIN_OUT $out ($((Get-ChildItem $out -Filter *.png).Count) pictures)"
