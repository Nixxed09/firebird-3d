# Builds the Canton Lantern Quarter ("Weavers' Row" — Chinatown Silk & Jade Guild Biome) Day & Night maps.
#   .\tools\ue-canton.ps1 [-Hours day,night] [-ShotsOnly] [-NoShots]
param(
  [string[]]$Hours = @('day', 'night'),
  [switch]$ShotsOnly,
  [switch]$NoShots,
  # 4 matching angles across Day and Night:
  # 0: West Silk Lane looking through the Paifang arch toward the central Jade Pavilion, hanging silk banners & Tea House
  # 1: South Apothecary Alley looking east through the carved Stone Moon-Gate & slide-under silk rack
  # 2: Elevated North Tea House 2nd-story balcony looking across the Jade Pavilion & Night timber catwalk
  # 3: East Silk Lane looking west toward the Jade Pavilion, Lantern Walk colonnade & distant Harbor Mooring Spire
  [string]$Shots = '-1180,-120,175,6,-4;-380,-960,170,48,-4;-480,420,565,-26,-16;1180,120,175,186,-4'
)
. "$PSScriptRoot\ue-common.ps1"
$Hours = $Hours -split ','
$out = Join-Path $FBRoot ('captures\ue\canton-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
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
    $env:FB_CANTON = $Hours -join ','
    Invoke-FBEditor 'build_canton.py' "$out\build.log"
    Select-String -Path "$out\build.log" -Pattern 'FB_CANTON|FB_BIOME|LogPython: Error|Failed to compile' | ForEach-Object { $_.Line -replace '^\[.*?\]\[.*?\]', '' } | Select-Object -Unique -First 60
    if (-not (Select-String -Quiet -Path "$out\build.log" -Pattern 'FB_CANTON DONE')) { throw "Canton Quarter build failed; see $out\build.log" }
  }

  if (-not $NoShots) {
    $names = @{ day = 'L_TownCantonDay'; night = 'L_TownCantonNight' }
    $env:FB_MAPS = ($Hours | ForEach-Object { $names[$_] }) -join ','
    $env:FB_SHOTS = $Shots
    $env:FB_OUT = $out -replace '\\', '/'
    Invoke-FBEditor 'map_shots.py' "$out\shots.log"
  }
} finally {
  Exit-FBLock
}

Write-Output "FB_CANTON_OUT $out ($((Get-ChildItem $out -Filter *.png).Count) pictures)"
