# Builds the Harbor Wharf & Dirigible Mooring Docks ("Harbor Quay" — Maritime Port & Sky-Spire Biome) Day & Night maps.
#   .\tools\ue-harbor.ps1 [-Hours day,night] [-ShotsOnly] [-NoShots]
param(
  [string[]]$Hours = @('day', 'night'),
  [switch]$ShotsOnly,
  [switch]$NoShots,
  # 4 matching angles across Day and Night:
  # 0: West Boat Pier looking east-northeast toward the Brass Dirigible Mooring Spire, moored barge & overhead airship prow
  # 1: North Customs Quay looking toward the breachable Customs Arch & twin red-brick Customs Warehouses
  # 2: Elevated Mooring Spire Deck (Z=360) looking across the harbor piers, boat slips & Night crane catwalks
  # 3: Looking up from the Central Pier toward the Mooring Spire beacon, cables & overhead tethered dirigible hull
  [string]$Shots = '-1320,-780,175,26,8;-420,1080,175,-42,-4;0,-420,520,62,-14;0,-1080,175,90,34'
)
. "$PSScriptRoot\ue-common.ps1"
$Hours = $Hours -split ','
$out = Join-Path $FBRoot ('captures\ue\harbor-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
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
    $env:FB_HARBOR = $Hours -join ','
    Invoke-FBEditor 'build_harbor.py' "$out\build.log"
    Select-String -Path "$out\build.log" -Pattern 'FB_HARBOR|FB_BIOME|LogPython: Error|Failed to compile' | ForEach-Object { $_.Line -replace '^\[.*?\]\[.*?\]', '' } | Select-Object -Unique -First 60
    if (-not (Select-String -Quiet -Path "$out\build.log" -Pattern 'FB_HARBOR DONE')) { throw "Harbor Quay build failed; see $out\build.log" }
  }

  if (-not $NoShots) {
    $names = @{ day = 'L_TownHarborDay'; night = 'L_TownHarborNight' }
    $env:FB_MAPS = ($Hours | ForEach-Object { $names[$_] }) -join ','
    $env:FB_SHOTS = $Shots
    $env:FB_OUT = $out -replace '\\', '/'
    Invoke-FBEditor 'map_shots.py' "$out\shots.log"
  }
} finally {
  Exit-FBLock
}

Write-Output "FB_HARBOR_OUT $out ($((Get-ChildItem $out -Filter *.png).Count) pictures)"
