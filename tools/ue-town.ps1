# Builds the golden town maps from tools/editor/build_town.py and takes pictures of them.
#   .\tools\ue-town.ps1 [-Moments road,dawn,day,dusk,fire,ash] [-ShotsOnly] [-Shots "x,y,z,yaw,pitch;..."]
# Pictures land in captures\ue\town-<time>. Close the Unreal editor first.
param(
  [string[]]$Moments = @('road', 'dawn', 'day', 'dusk', 'fire', 'ash', 'vault'),
  [switch]$ShotsOnly,
  [switch]$NullRHI,
  [switch]$NoShots,
  [string]$Shots = '-2150,-250,170,6,5;-1750,1250,620,-32,-10;1500,-1700,170,150,6;2900,-600,420,195,-6;-900,-2650,170,20,4'
)
. "$PSScriptRoot\ue-common.ps1"
$catalog = (Get-Content -Raw -LiteralPath "$PSScriptRoot/streets.json" | ConvertFrom-Json).levels
$Moments = $Moments -split ','
$maps = foreach ($moment in $Moments) {
  if (!$catalog.$moment.map) { throw "Unknown town moment '$moment'. Check tools/streets.json" }
  $catalog.$moment.map
}
Enter-FBLock
try {
  if ((Get-FBProcesses).Count) { throw 'Close the Firebird editor first.' }
  $out = Join-Path $FBRoot ('captures\ue\town-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
  New-Item -ItemType Directory -Force -Path $out | Out-Null
  # the whole editor, with no window: the script-only mode cannot make or draw maps
  function Invoke-FBEditor([string]$Name, [string]$Log, [string[]]$More) {
    $py = (Join-Path $PSScriptRoot "editor\$Name") -replace '\\', '/'
    $p = $null
    try {
      $p = Start-Process $FBEditorCmd -PassThru -WindowStyle Hidden -ArgumentList (@("`"$FBProject`"", "-ExecCmds=`"py $py`"", '-unattended', '-nosplash', '-RenderOffscreen', '-ResX=1600', '-ResY=900', "-abslog=`"$Log`"") + $More)
      $null = $p.Handle
      if (!$p.HasExited) { $p.PriorityClass = 'BelowNormal' }
      if (-not $p.WaitForExit(3000000)) { throw "$Name ran out of time. See $Log" }
      if ($p.ExitCode -ne 0) { throw "$Name exited with code $($p.ExitCode). See $Log" }
    } finally {
      Stop-FBProcessTree $p
    }
  }
  if (-not $ShotsOnly) {
    $env:FB_TOWN = $Moments -join ','
    $buildArgs = @('-EnablePlugins=PCG,PCGBiomeCore,ProceduralVegetationEditor')
    if ($NullRHI) { $buildArgs += '-nullrhi' }
    Invoke-FBEditor 'build_town.py' "$out\build.log" $buildArgs
    Select-String -Path "$out\build.log" -Pattern 'FB_TOWN|LogPython: Error|Failed to compile' | ForEach-Object { $_.Line -replace '^\[.*?\]\[.*?\]', '' } | Select-Object -Unique -First 30
    if (-not (Select-String -Quiet -Path "$out\build.log" -Pattern 'FB_TOWN DONE')) { throw "The town did not finish; see $out\build.log" }
    foreach ($map in $maps) {
      if (!(Select-String -Quiet -Path "$out\build.log" -Pattern "FB_TOWN saved /Game/Firebird/Maps/$map\b")) {
        throw "No save recorded for $map in $out\build.log"
      }
    }
  }
  if (-not $NoShots) {
    $env:FB_MAPS = $maps -join ','
    $env:FB_SHOTS = $Shots
    $env:FB_OUT = $out -replace '\\', '/'
    Invoke-FBEditor 'map_shots.py' "$out\shots.log" @()
  }
  Write-Output "FB_TOWN_OUT $out ($((Get-ChildItem $out -Filter *.png).Count) pictures)"
} finally {
  Exit-FBLock
}
