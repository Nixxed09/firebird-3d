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
  [ValidateRange(0,86400)][int]$WaitSeconds = 5400,
  [switch]$Quick,
  [switch]$Help,
  [switch]$Status,
  [switch]$RebuildRow,
  [switch]$Render,
  [switch]$Video,
  [int]$SoftwareAdapter = -1,
  [switch]$Packaged,
  [switch]$NoUBA
)
if ($Help) {
  Write-Output @'
Build-Firebird.cmd   Incremental build, then play Bellfounders' Row headlessly.
  -Status            Show the shared Unreal slot, playtest hold and local build.
  -CheckOnly         Test the current binary and saved map without rebuilding.
  -Packaged          Test builds/windows without compiling an editor module.
  -Check kinds       Run another headless scenario instead of Row.
  -Check bookseller  Take the warning bell route through the market.
  -Render            Capture scenario screenshots at 960x540.
  -Video             Include a verified 30 fps MP4. Try -Check impacts -Video.
  -SoftwareAdapter 1 Render using the software adapter on WhiteNova.
  -RebuildRow        Regenerate and save L_TownRow before testing it.
  -WaitSeconds 0     Exit immediately if busy. Default wait is 90 minutes.
Run tools\ue-build.ps1 directly without switches to compile only.
'@
  return
}
. "$PSScriptRoot\ue-common.ps1"
if ($Status) {
  Write-Output "Unreal slot: $(Get-FBSlotStatus)"
  $panel = Get-FBPanelPid
  if ($panel) { Write-Output "Playtest PID $panel holds this build. -CheckOnly can run between matches." }
  else { Write-Output 'No active playtest hold in this checkout.' }
  $dll = Get-Item -LiteralPath "$FBRoot\engine\Binaries\Win64\UnrealEditor-Firebird.dll" -ErrorAction SilentlyContinue
  if ($dll) { Write-Output "Editor module built $($dll.LastWriteTime)" }
  else { Write-Output 'No local editor module yet.' }
  $compile = Get-ChildItem -LiteralPath "$FBRoot\captures\builds" -Filter '*.log' -File -ErrorAction SilentlyContinue |
    Sort-Object Name -Descending | Select-Object -First 1
  if ($compile) { Write-Output "Latest compiler log: $($compile.FullName)" }
  foreach ($folder in 'checks','ue') {
    $last = Get-ChildItem -LiteralPath "$FBRoot\captures\$folder" -Directory -Filter 'row-*' -ErrorAction SilentlyContinue |
      Sort-Object Name -Descending | Select-Object -First 1
    if ($last) { Write-Output "Latest Row run ($folder): $($last.FullName)" }
  }
  return
}
if ($Quick) {
  if (!$Check) { $Check = 'row' }
  if (!$PSBoundParameters.ContainsKey('MaxParallelActions')) { $MaxParallelActions = 3 }
  (Get-Process -Id $PID).PriorityClass = 'BelowNormal'
}
if ($SoftwareAdapter -ge 0 -or $Video) { $Render = $true }
if ($Packaged) { $CheckOnly = $true }
if ($RebuildRow -and $CheckOnly) { throw '-CheckOnly uses the saved level. Remove it to regenerate the map with -RebuildRow.' }
if ($RebuildRow -and $Check -ne 'row') { throw 'Use -Check row with -RebuildRow.' }
if (($Render -or $RebuildRow) -and ($ProjectRoot -or $PSBoundParameters.ContainsKey('Map'))) {
  throw 'Rendering and rebuilding use this checkout and the default scenario map.'
}
if ($Render) {
  # Share the capture command's list so new scenarios need one registration.
  $parameter = (Get-Command "$PSScriptRoot\ue-capture.ps1").Parameters['Scenario']
  $choices = ($parameter.Attributes | Where-Object { $_ -is [Management.Automation.ValidateSetAttribute] }).ValidValues
  if ($Check -cnotin $choices) { throw "Pick a rendered scenario with -Check from $($choices -join ', ')." }
  if ($Video) { Assert-FBVideoTools }
}
if ($Check -in 'row','deck' -and !$PSBoundParameters.ContainsKey('Map')) {
  $Map = '/Game/Firebird/Maps/L_LookRoom' # exercise the menu and level travel
}
$streetOptions = @()
if ($Check -eq 'bookseller') {
  $street = Get-FBStreetStart $Check
  if (!$PSBoundParameters.ContainsKey('Map')) { $Map = $street.Map }
  $streetOptions = @($street.Options | Where-Object { $_ -ne '-DisablePlugins=NiagaraToolsets' })
}
if (!$Check -and ($CheckOnly -or $PSBoundParameters.ContainsKey('Map'))) { throw 'Supply -Check <scenario>.' }
if ($ProjectRoot) {
  if (!$CheckOnly) { throw 'Use -CheckOnly to test a separate playable copy.' }
  $FBRoot = (Resolve-Path -LiteralPath $ProjectRoot).Path
  $FBProject = Join-Path $FBRoot 'engine\Firebird.uproject'
}
if ($Packaged) {
  $gameExe = Join-Path $FBRoot 'builds/windows/Firebird/Binaries/Win64/Firebird.exe'
  if (!(Test-Path -LiteralPath $gameExe -PathType Leaf)) { throw "Missing packaged game: $gameExe" }
} elseif (!(Test-Path -LiteralPath $FBProject -PathType Leaf)) { throw "No Firebird project at $FBProject" }
if (!$Packaged -and $Check -eq 'row' -and !$RebuildRow -and !(Test-Path -LiteralPath "$FBRoot\engine\Content\Firebird\Maps\L_TownRow.umap")) {
  throw "Bellfounders' Row is missing under $FBRoot. Run Build-Firebird.cmd -RebuildRow in that checkout."
}
if (!$Packaged -and $Check -and $Map.StartsWith('/Game/')) {
  $level = Join-Path $FBRoot ('engine/Content/' + $Map.Substring(6) + '.umap')
  if (!(Test-Path -LiteralPath $level -PathType Leaf)) { throw "Missing map: $level" }
}
if ($CheckOnly -and !$Packaged -and !(Test-Path -LiteralPath (Join-Path $FBRoot 'engine/Binaries/Win64/UnrealEditor-Firebird.dll'))) {
  throw "No editor build under $FBRoot. Build it first with tools/ue-build.ps1."
}

# Take one slot for the whole run. A read-only check can share the panel's
# existing binary between matches. Compiling or rewriting a level must wait.
$timer = [Diagnostics.Stopwatch]::StartNew()
Enter-FBLock -WaitSeconds $WaitSeconds -ForBuild:(!$CheckOnly) -MinFreeCommitGB 6.0
try {
  $wait = [int]$timer.Elapsed.TotalSeconds
  if (!$CheckOnly) {
    $open = Get-FBProcesses
    if ($open.Count -gt 0) { throw "Close the Firebird editor/game before building (PID $($open.ProcessId -join ', '))." }
    $buildBat = Join-Path $FBEngineRoot "Engine\Build\BatchFiles\Build.bat"
    # Auto-guard against UBA virtual-memory kill loops when parallel sessions share this PC.
    $ubtExtra = @()
    $osMem = Get-CimInstance Win32_OperatingSystem -ErrorAction SilentlyContinue
    if ($osMem) {
      $freeCommitGB = [math]::Round($osMem.FreeVirtualMemory / 1MB, 1)
      $freeRamGB = [math]::Round($osMem.FreePhysicalMemory / 1MB, 1)
      if ($NoUBA -or $freeCommitGB -lt 18.0 -or $freeRamGB -lt 10.0) {
        $ubtExtra += '-NoUBA'
        $safeActions = if ($freeCommitGB -lt 10.0 -or $freeRamGB -lt 6.0) { 1 } else { 2 }
        if (!$PSBoundParameters.ContainsKey('MaxParallelActions') -or $MaxParallelActions -gt $safeActions) {
          $MaxParallelActions = $safeActions
        }
        Write-Output ("ue-build: low headroom ({0:N1} GB RAM / {1:N1} GB commit free) -> -NoUBA -MaxParallelActions={2}" -f $freeRamGB, $freeCommitGB, $MaxParallelActions)
      }
    } elseif ($NoUBA) {
      $ubtExtra += '-NoUBA'
    }
    # UnrealBuildTool reuses Log.txt, so keep this run's diagnostics across retries.
    $logs = New-Item -ItemType Directory -Force -Path "$FBRoot\captures\builds"
    $buildLog = Join-Path $logs.FullName ("editor-" + (Get-Date -Format 'yyyyMMdd-HHmmss-fff') + "-$PID.log")
    Write-Output "Building FirebirdEditor (queue ${wait}s). Log: $buildLog"
    & $buildBat FirebirdEditor Win64 $Configuration "-Project=$FBProject" -WaitMutex -NoHotReloadFromIDE "-MaxParallelActions=$MaxParallelActions" @ubtExtra 2>&1 |
      Tee-Object -FilePath $buildLog
    $code = $LASTEXITCODE
    if ($code -ne 0) {
      $first = Select-String -LiteralPath $buildLog -Pattern '(^|: )(fatal )?error( [A-Z]+\d+)?:|^Unhandled exception' | Select-Object -First 1
      if ($first) { Write-Output "First error: $($first.Line)" }
      throw "Build failed (exit $code). See $buildLog"
    }
    Write-Output "FB_BUILD ok"
  }
  if ($RebuildRow) {
    & "$PSScriptRoot\ue-town.ps1" -Moments row -NullRHI -NoShots
  }
  if ($Render) {
    & "$PSScriptRoot\ue-capture.ps1" -Scenario $Check -Packaged:$Packaged -Video:$Video -SoftwareAdapter $SoftwareAdapter -ResX 960 -ResY 540
  } elseif ($Check) {
    Assert-FBMemoryHeadroom
    $start = [int]$timer.Elapsed.TotalSeconds
    $out = Join-Path $FBRoot ("captures\checks\$Check-" + (Get-Date -Format 'yyyyMMdd-HHmmss-fff') + "-$PID")
    New-Item -ItemType Directory -Path $out | Out-Null
    $log = Join-Path $out 'game.log'
    Write-Output "ue-build: headless $Check on $Map (queue ${wait}s, build $($start-$wait)s). Log: $log"
    if ($Packaged) { $launch = @($Map) }
    else {
      $gameExe = $FBEditor
      $launch = @("`"$FBProject`"", $Map, '-game')
    }
    $launch += @('-NullRHI', '-nosound', '-nosplash', '-unattended',
      '-DisablePlugins=NiagaraToolsets', '-BENCHMARK', '-FPS=30', '-FBAuto', "-FBScenario=$Check",
      "-FBOut=`"$out`"", "-abslog=`"$log`"")
    $p = Start-Process -FilePath $gameExe -ArgumentList ($launch + $streetOptions) -WindowStyle Hidden -PassThru
    try {
      $null = $p.Handle
      if (!$p.HasExited) { $p.PriorityClass = 'BelowNormal' }
      if (!$p.WaitForExit(300000)) { throw "Check timed out. See $log" }
      if ($p.ExitCode -ne 0) { throw "Game exited $($p.ExitCode). See $log" }
    } finally { Stop-FBProcessTree $p }
    $summary = Join-Path $out 'summary.json'
    if (!(Test-Path -LiteralPath $summary)) { throw "No gameplay summary. See $log" }
    $result = Get-Content -LiteralPath $summary -Raw | ConvertFrom-Json
    # Older playable copies silently ran the movement course for unknown names.
    if ($Check -notin 'feel','nodash' -and $result.proofs.coyote_jump) {
      throw "This binary fell back to the movement course. Rebuild with support for '$Check'. See $summary"
    }
    $proofs = @($result.proofs.PSObject.Properties | Where-Object MemberType -eq NoteProperty)
    $failed = @($proofs | Where-Object { $true -ne $_.Value.ok -or $_.Value.ok -isnot [bool] })
    if ($result.scenario -cne $Check -or $result.all_ok -isnot [bool] -or !$result.all_ok -or !$proofs.Count -or $failed.Count) {
      foreach ($f in $failed) { Write-Output "FAIL $($f.Name) $($f.Value.detail)" }
      throw "Missing or failed gameplay checks for $Check. See $summary"
    }
    if ($Check -eq 'row') { Assert-FBRowResult -Summary $summary -Result $result }
    Write-Output "FB_CHECK $Check PASS $($proofs.Count) checks in $([int]$timer.Elapsed.TotalSeconds-$start)s. $summary"
  }
  if ($Quick -and $Check -eq 'row') {
    Write-Output "Play Bellfounders' Row: .\Play-Firebird.cmd row"
  }
} finally {
  Exit-FBLock
}
