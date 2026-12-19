# Builds Ashgate Underway Central Station (Day & Night Quake-inspired subway maps) and captures comparison shots.
#   .\tools\ue-subway.ps1 [-Hours day,night] [-ShotsOnly] [-NoShots]
param(
  [string[]]$Hours = @('day', 'night'),
  [switch]$ShotsOnly,
  [switch]$NoShots,
  # 4 matching angles across Day and Night:
  # 0: East Mezzanine overlooking the entire cathedral concourse, central brass overpass, and parked vs. departed train
  # 1: Sunken Track Trench looking west (proves brass train walk-through/roof by Day vs. open long track trench + track vents by Night)
  # 2: South Under-Platform Culvert entrance (proves iron gate sealed by Day vs. open lit stealth culvert by Night)
  # 3: Looking up from Central Bridge through overhead iron street grates & grand surface stairwell toward Ashgate skyline & Dome sky
  # Heights follow build_subway.py: track -1240, platforms -1140, mezzanine -780, ceiling -60.
  [string]$Shots = '1780,620,-420,198,-16;1420,0,-1090,180,-3;1360,-1120,-1060,180,-6;0,-360,-640,90,26'
)
. "$PSScriptRoot\ue-common.ps1"
$Hours = $Hours -split ','
$out = Join-Path $FBRoot ('captures\ue\subway-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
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
    $env:FB_SUBWAY = $Hours -join ','
    Invoke-FBEditor 'build_subway.py' "$out\build.log"
    Select-String -Path "$out\build.log" -Pattern 'FB_SUBWAY|LogPython: Error|Failed to compile' | ForEach-Object { $_.Line -replace '^\[.*?\]\[.*?\]', '' } | Select-Object -Unique -First 60
    if (-not (Select-String -Quiet -Path "$out\build.log" -Pattern 'FB_SUBWAY DONE')) { throw "Subway build failed; see $out\build.log" }
    if (Select-String -Quiet -Path "$out\build.log" -Pattern 'Failed to compile Material') { throw "Subway material shader compile failed; see $out\build.log" }
  }

  if (-not $NoShots) {
    $names = @{ day = 'L_TownSubwayDay'; night = 'L_TownSubwayNight' }
    $env:FB_MAPS = ($Hours | ForEach-Object { $names[$_] }) -join ','
    $env:FB_SHOTS = $Shots
    $env:FB_OUT = $out -replace '\\', '/'
    Invoke-FBEditor 'map_shots.py' "$out\shots.log"
  }
} finally {
  Exit-FBLock
}

Write-Output "FB_SUBWAY_OUT $out ($((Get-ChildItem $out -Filter *.png).Count) pictures)"
