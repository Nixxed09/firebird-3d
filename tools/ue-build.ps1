# Compiles the Firebird C++ module (editor target, which -game runs use too).
#   .\tools\ue-build.ps1 -Check kinds
#   .\tools\ue-build.ps1 -Check market -Map /Game/Firebird/Maps/L_TownDawn -CheckOnly -ProjectRoot captures/FirstTorches
param(
  [string]$Configuration = "Development",
  [int]$MaxParallelActions = 8,
  [ValidatePattern('^[a-zA-Z0-9_-]+$')][string]$Check,
  [ValidatePattern('^/(Engine|Game)/[a-zA-Z0-9_/]+$')][string]$Map = '/Engine/Maps/Entry',
  [switch]$CheckOnly,
  [string]$ProjectRoot,
  [ValidateRange(0,86400)][int]$WaitSeconds = 3600
)
. "$PSScriptRoot\ue-common.ps1"
if (!$Check -and ($CheckOnly -or $PSBoundParameters.ContainsKey('Map'))) { throw 'Supply -Check <scenario>.' }
if ($ProjectRoot) {
  if (!$CheckOnly) { throw 'Use -CheckOnly to test a separate playable copy.' }
  $FBRoot = (Resolve-Path -LiteralPath $ProjectRoot).Path
  $FBProject = Join-Path $FBRoot 'engine\Firebird.uproject'
}
if (!(Test-Path -LiteralPath $FBProject -PathType Leaf)) { throw "No Firebird project at $FBProject" }
if ($Check -and $Map.StartsWith('/Game/')) {
  $level = Join-Path $FBRoot ('engine/Content/' + $Map.Substring(6) + '.umap')
  if (!(Test-Path -LiteralPath $level -PathType Leaf)) { throw "Missing map: $level" }
}
if ($CheckOnly -and !(Test-Path -LiteralPath (Join-Path $FBRoot 'engine/Binaries/Win64/UnrealEditor-Firebird.dll'))) {
  throw "No editor build under $FBRoot. Build it first with tools/ue-build.ps1."
}

# A panel drops the Unreal lock between matches. Check its hold again after
# queuing, and never keep the lock while the panel needs it to finish.
function Get-FBPanelOwner {
  $hold = Join-Path $FBRoot 'captures\agent\.build-hold'
  $holder = [int](Get-Content -LiteralPath $hold -Raw -ErrorAction SilentlyContinue)
  if ($holder -and (Get-Process -Id $holder -ErrorAction SilentlyContinue)) { return $holder }
}
$timer = [Diagnostics.Stopwatch]::StartNew()
$lastNotice = -60
while ($true) {
  $left = [Math]::Max(0, $WaitSeconds - [int]$timer.Elapsed.TotalSeconds)
  $holder = Get-FBPanelOwner
  if (!$holder) {
    Enter-FBLock -WaitSeconds $left -MinFreeCommitGB 6.0
    $holder = Get-FBPanelOwner
    if (!$holder) { break }
    Exit-FBLock
  }
  if (!$left) { throw "Agent panel PID $holder still holds the build after ${WaitSeconds}s. No build started." }
  if ($timer.Elapsed.TotalSeconds - $lastNotice -ge 60) {
    Write-Output "ue-build: waiting for panel PID $holder ($left seconds remaining)"
    $lastNotice = $timer.Elapsed.TotalSeconds
  }
  Start-Sleep -Seconds ([Math]::Min($left,5))
}
try {
  $wait = [int]$timer.Elapsed.TotalSeconds
  if (!$CheckOnly) {
    $open = Get-FBProcesses
    if ($open.Count -gt 0) { throw "Close the Firebird editor/game before building (PID $($open.ProcessId -join ', '))." }
    $buildBat = Join-Path $FBEngineRoot "Engine\Build\BatchFiles\Build.bat"
    & $buildBat FirebirdEditor Win64 $Configuration "-Project=$FBProject" -WaitMutex -NoHotReloadFromIDE "-MaxParallelActions=$MaxParallelActions"
    if ($LASTEXITCODE -ne 0) { throw "Build failed (exit $LASTEXITCODE)" }
    Write-Output "FB_BUILD ok"
  }
  if ($Check) {
    Assert-FBMemoryHeadroom
    $start = [int]$timer.Elapsed.TotalSeconds
    $out = Join-Path $FBRoot ("captures\checks\$Check-" + (Get-Date -Format 'yyyyMMdd-HHmmss-fff') + "-$PID")
    New-Item -ItemType Directory -Path $out | Out-Null
    $log = Join-Path $out 'game.log'
    Write-Output "ue-build: headless $Check on $Map (queue ${wait}s, build $($start-$wait)s). Log: $log"
    $launch = @("`"$FBProject`"", $Map, '-game', '-NullRHI', '-nosound', '-nosplash', '-unattended',
      '-DisablePlugins=NiagaraToolsets', '-BENCHMARK', '-FPS=30', '-FBAuto', "-FBScenario=$Check",
      "-FBOut=`"$out`"", "-abslog=`"$log`"")
    $p = Start-Process -FilePath $FBEditor -ArgumentList $launch -WindowStyle Hidden -PassThru
    try {
      $p.PriorityClass = 'BelowNormal'
      if (!$p.WaitForExit(300000)) { throw "Check timed out. See $log" }
      if ($p.ExitCode -ne 0) { throw "Game exited $($p.ExitCode). See $log" }
    } finally { Stop-FBProcessTree $p }
    $summary = Join-Path $out 'summary.json'
    if (!(Test-Path -LiteralPath $summary)) { throw "No gameplay summary. See $log" }
    $result = Get-Content -LiteralPath $summary -Raw | ConvertFrom-Json
    $proofs = @($result.proofs.PSObject.Properties | Where-Object MemberType -eq NoteProperty)
    $failed = @($proofs | Where-Object { $true -ne $_.Value.ok -or $_.Value.ok -isnot [bool] })
    if ($result.scenario -cne $Check -or $result.all_ok -isnot [bool] -or !$result.all_ok -or !$proofs.Count -or $failed.Count) {
      foreach ($f in $failed) { Write-Output "FAIL $($f.Name) $($f.Value.detail)" }
      throw "Missing or failed gameplay checks for $Check. See $summary"
    }
    Write-Output "FB_CHECK $Check PASS $($proofs.Count) checks in $([int]$timer.Elapsed.TotalSeconds-$start)s. $summary"
  }
} finally {
  Exit-FBLock
}
