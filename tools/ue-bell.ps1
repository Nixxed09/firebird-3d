# Builds the World Bell maps (docs/WORLD_BELL.md) and takes pictures of them.
#   .\tools\ue-bell.ps1 [-Hours day,night] [-Import] [-ShotsOnly] [-Shots "x,y,z,yaw,pitch;..."]
# -Import reads the great pieces again from engine\Saved\WorldBell (made by art\source\world_bell\build_world_bell.py).
# Works beside a running game, but nobody may have these two maps open in an editor.
param(
  [string[]]$Hours = @('day', 'night'),
  [switch]$Import,
  [switch]$ShotsOnly,
  [switch]$NoShots,
  [string]$Shots = '0,0,700,0,0;0,0,700,90,0;0,0,700,180,0;-4500,-1700,170,24,16;-2420,0,590,0,14;-1600,2900,590,-40,6;0,-3450,170,90,24;-300,-150,170,210,4;-21000,-19000,9500,42,-12'
)
. "$PSScriptRoot\ue-common.ps1"
$Hours = $Hours -split ','
$out = Join-Path $FBRoot ('captures\ue\bell-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
New-Item -ItemType Directory -Force -Path $out | Out-Null
function Invoke-FBEditor([string]$Name, [string]$Log, [string[]]$More) {
  $py = (Join-Path $PSScriptRoot "editor\$Name") -replace '\\', '/'
  $p = Start-Process $FBEditorCmd -PassThru -WindowStyle Hidden -ArgumentList (@("`"$FBProject`"", "-ExecCmds=`"py $py`"", '-unattended', '-nosplash', '-RenderOffscreen', '-ResX=1600', '-ResY=900', "-abslog=`"$Log`"") + $More)
  $null = $p.Handle
  if (-not $p.WaitForExit(3000000)) { $p.Kill(); Write-Output "$Name ran out of time." }
}
if (-not $ShotsOnly) {
  $env:FB_BELL = ($Hours -join ',') + $(if ($Import) { ',import' })
  Invoke-FBEditor 'build_bell.py' "$out\build.log" @('-EnablePlugins=PCG,PCGBiomeCore,ProceduralVegetationEditor')
  Select-String -Path "$out\build.log" -Pattern 'FB_TOWN|LogPython: Error|Failed to compile' | ForEach-Object { $_.Line -replace '^\[.*?\]\[.*?\]', '' } | Select-Object -Unique -First 60
  if (-not (Select-String -Quiet -Path "$out\build.log" -Pattern 'FB_TOWN DONE')) { throw "The bell did not finish; see $out\build.log" }
}
if (-not $NoShots) {
  $names = @{ day = 'L_TownBell'; night = 'L_TownBellNight' }
  foreach ($h in $Hours) {                                      # pictures from the running game: what a player really sees
    $dir = Join-Path $out $h
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    $p = Start-Process $FBEditor -PassThru -WindowStyle Hidden -ArgumentList @("`"$FBProject`"", "/Game/FirebirdBell/$($names[$h])", '-game', '-windowed', '-ResX=1600', '-ResY=900', '-NoSplash', '-nosound', '-BENCHMARK', '-FPS=30', '-unattended', "-abslog=`"$dir\game.log`"", '-ExecCmds="DisableAllScreenMessages"', '-FBAuto', '-FBScenario=town', "-FBOut=`"$dir`"", "-FBViews=$Shots")
    $null = $p.Handle
    if (-not $p.WaitForExit(540000)) { $p.Kill(); Write-Output "The $h pictures ran out of time." }
  }
}
Write-Output "FB_BELL_OUT $out ($((Get-ChildItem $out -Recurse -Filter *.png).Count) pictures)"
