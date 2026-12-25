# Imports the 1859-1888 Barcelona Plaça Reial 2K PBR & Blender FBX kit, builds /Game/Firebird/Maps/L_BarcelonaPlaca,
# and captures 4 architectural gallery angles (open plaza, arcade portico, Gaudi lamppost, diagonal wide).
param(
  [switch]$SkipImport,
  [switch]$SkipBuild,
  [switch]$NoShots,
  [ValidateRange(0,86400)][int]$WaitSeconds = 3600,
  # 4 clean architectural views across L_BarcelonaPlaca:
  # 0: Southwest diagonal wide across the Three Graces Fountain, Gaudi Lamppost & North/East Plaça Reial facades
  # 1: Center-west promenade looking dead-on at Gaudi's 1879 6-Arm Lamppost & Three Graces Fountain
  # 2: Inside the shadowed Catalan-vaulted North Portico looking out through the rusticated Montjuic arches
  # 3: Elevated Piano Nobile balcony angle across the calm limestone plaza & continuous Corinthian facade
  [string]$Shots = '-1420,-780,190,26,-3;-1360,0,190,0,-2;-1140,1520,185,-18,-2;-1480,-920,540,30,-11'
)
$ErrorActionPreference = "Stop"
. "$PSScriptRoot\ue-common.ps1"
$kitJson = Join-Path $FBRoot 'engine\Content\Firebird\RawArt\Barcelona\kit.json'
if (Test-Path -LiteralPath $kitJson) {
  & python (Join-Path $PSScriptRoot 'art\kit_compile.py') --kit $kitJson --preflight
  if ($LASTEXITCODE -ne 0) { throw "Barcelona kit pre-flight failed before Unreal launch." }
}
$out = Join-Path $FBRoot ('captures\ue\barcelona-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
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
    Invoke-FBEditor 'import_barcelona_kit.py' "$out\import.log"
    Select-String -Path "$out\import.log" -Pattern 'FB_BCN_IMPORT|LogPython: Error|Failed to compile' | ForEach-Object { $_.Line -replace '^\[.*?\]\[.*?\]', '' } | Select-Object -Unique -First 40
    if (-not (Select-String -Quiet -Path "$out\import.log" -Pattern 'FB_BCN_IMPORT DONE')) { throw "Barcelona kit import failed; see $out\import.log" }
  }

  if (-not $SkipBuild) {
    Invoke-FBEditor 'build_barcelona.py' "$out\build.log"
    Select-String -Path "$out\build.log" -Pattern 'FB_BCN|LogPython: Error|Failed to compile' | ForEach-Object { $_.Line -replace '^\[.*?\]\[.*?\]', '' } | Select-Object -Unique -First 40
    if (-not (Select-String -Quiet -Path "$out\build.log" -Pattern 'FB_BCN DONE')) { throw "Barcelona map build failed; see $out\build.log" }
  }

  if (-not $NoShots) {
    $env:FB_MAPS = 'L_BarcelonaPlaca'
    $env:FB_SHOTS = $Shots
    $env:FB_OUT = $out -replace '\\', '/'
    Invoke-FBEditor 'map_shots.py' "$out\shots.log"
  }
} finally {
  Exit-FBLock
}

Write-Output "FB_BCN_OUT $out ($((Get-ChildItem $out -Filter *.png).Count) pictures)"
