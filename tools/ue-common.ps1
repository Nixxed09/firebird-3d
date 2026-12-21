# Shared paths for the Firebird UE tools. Dot-source it: . "$PSScriptRoot\ue-common.ps1"
$ErrorActionPreference = "Stop"
$FBRoot = Split-Path -Parent $PSScriptRoot
$FBProject = Join-Path $FBRoot "engine\Firebird.uproject"
$FBEditor = @(
  "D:\Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe",
  "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe"
) | Where-Object { Test-Path $_ } | Select-Object -First 1
if (!$FBEditor) { throw "Unreal Editor 5.8 not found (expected D:\Games\UE_5.8)." }
$FBEngineRoot = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $FBEditor)))
$FBEditorCmd = Join-Path (Split-Path -Parent $FBEditor) "UnrealEditor-Cmd.exe"

# Is this project open in an editor or game right now? (never touch other projects' processes)
function Get-FBProcesses {
  @(Get-CimInstance Win32_Process | Where-Object {
    $_.Name -match '^UnrealEditor(-Cmd)?\.exe$' -and $_.CommandLine -and
    $_.CommandLine.IndexOf($FBProject, [StringComparison]::OrdinalIgnoreCase) -ge 0
  })
}

# Serialize heavy Firebird UE5 launches across concurrent terminals/agents so multiple
# UnrealEditor(-Cmd) runs never pile up and exhaust virtual memory or GPU contexts.
$script:FBMutex = $null
$script:FBMutexOwned = $false
$script:FBMutexName = 'Local\FirebirdUEToolLock'
$script:FBPanelFile = Join-Path $FBRoot 'captures\agent\.build-hold'
$script:FBOwnerFile = Join-Path ([IO.Path]::GetTempPath()) "FirebirdUE-$([Diagnostics.Process]::GetCurrentProcess().SessionId).txt"
$script:FBJob = [IO.Path]::GetFileName($MyInvocation.ScriptName)
if (!$script:FBJob) { $script:FBJob = 'PowerShell' }

function Get-FBPanelPid {
  $file = Get-Item -LiteralPath $script:FBPanelFile -Force -ErrorAction SilentlyContinue
  if (!$file) { return }
  $holder = 0
  if (![int]::TryParse((Get-Content -LiteralPath $file.FullName -Raw -ErrorAction SilentlyContinue), [ref]$holder) -or $holder -le 0) { return }
  $process = Get-Process -Id $holder -ErrorAction SilentlyContinue
  # A dead panel may have left a PID which Windows has since reassigned.
  if ($process -and $process.StartTime.ToUniversalTime() -le $file.LastWriteTimeUtc) { return $holder }
}

function Get-FBSlotStatus {
  if ([Threading.Thread]::GetData([Threading.Thread]::GetNamedDataSlot($script:FBMutexName))) {
    return "owned by this thread (PID $PID)"
  }
  $probe = New-Object System.Threading.Mutex($false, $script:FBMutexName)
  $available = $false
  try {
    try { $available = $probe.WaitOne(0) }
    catch [System.Threading.AbandonedMutexException] { $available = $true }
    if ($available) { return 'free' }
    $owner = Get-Content -LiteralPath $script:FBOwnerFile -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($owner) { return "busy ($owner)" }
    # Older checkouts take the same mutex without publishing an owner.
    # Show active jobs as context only. The mutex still decides admission.
    $filter = "Name='UnrealEditor.exe' OR Name='UnrealEditor-Cmd.exe' OR Name='dotnet.exe'"
    $jobs = foreach ($job in Get-CimInstance Win32_Process -Filter $filter -ErrorAction SilentlyContinue) {
      if ($job.CommandLine -notmatch '[\\/]Firebird\.uproject\b') { continue }
      $task = if ($job.CommandLine -match '-FBScenario=([\w-]+)') { $Matches[1] }
              elseif ($job.CommandLine -match 'UnrealBuildTool\.dll') { 'compile' }
              elseif ($job.CommandLine -match '[\\/]([\w-]+\.py)\b') { $Matches[1] }
              else { $job.Name }
      "$task PID $($job.ProcessId)"
    }
    if ($jobs) { return "busy (active Firebird jobs: $($jobs -join ', '))" }
    return 'busy (owner unavailable)'
  } finally {
    if ($available) { $probe.ReleaseMutex() }
    $probe.Dispose()
  }
}

# Use the same start as ue-street play for tests that enter a street directly.
function Get-FBStreetStart([string]$Street) {
  $catalog = Get-Content -Raw -LiteralPath "$PSScriptRoot/streets.json" | ConvertFrom-Json
  $entry = $catalog.streets.$Street
  $level = $entry.level
  if (!$level -or !$catalog.levels.$level.map) { throw "Missing playable street: $Street" }
  [pscustomobject]@{
    Map = "/Game/Firebird/Maps/$($catalog.levels.$level.map)"
    Options = @($entry.play)
  }
}

function Assert-FBVideoTools {
  foreach ($tool in 'python','ffmpeg','ffprobe') {
    if (!(Get-Command $tool -CommandType Application -ErrorAction SilentlyContinue)) {
      throw "Install $tool or capture without -Video."
    }
  }
}

function Assert-FBMemoryHeadroom([double]$MinFreeCommitGB = 8.0) {
  $os = Get-CimInstance Win32_OperatingSystem -ErrorAction SilentlyContinue
  if (-not $os) { return }
  $freeCommitGB = [math]::Round($os.FreeVirtualMemory / 1MB, 2)
  $totalCommitGB = [math]::Round($os.TotalVirtualMemorySize / 1MB, 2)
  if ($freeCommitGB -lt $MinFreeCommitGB) {
    throw ("Refusing to start Firebird UE5 under memory pressure: only {0:N1} GB / {1:N1} GB commit free (need >= {2:N1} GB)." -f $freeCommitGB, $totalCommitGB, $MinFreeCommitGB)
  }
}

function Enter-FBLock([ValidateRange(0,86400)][int]$WaitSeconds = 900, [double]$MinFreeCommitGB = 8.0, [switch]$ForBuild) {
  # Script scopes differ when ue-build invokes ue-capture. The thread, and
  # therefore ownership of the Windows mutex, stays the same.
  $slot = [Threading.Thread]::GetNamedDataSlot($script:FBMutexName)
  $nested = [bool][Threading.Thread]::GetData($slot)
  $clock = [Diagnostics.Stopwatch]::StartNew()
  $budget = $WaitSeconds * 1000
  $nextNotice = 0
  while ($true) {
    # A panel needs the mutex between matches. Never sleep on it while owning the mutex.
    if ($ForBuild -and ($panel = Get-FBPanelPid)) {
      if ($nested -or $script:FBMutexOwned) { throw "Panel PID $panel needs the Unreal slot. Run ue-build without an outer Enter-FBLock." }
      $left = $budget - $clock.ElapsedMilliseconds
      if ($left -le 0) { throw "Build wait expired after ${WaitSeconds}s. Playtest PID $panel still active." }
      if ($clock.ElapsedMilliseconds -ge $nextNotice) {
        Write-Output "Waiting for playtest PID $panel ($([Math]::Ceiling($left / 1000))s left). Unreal slot left open for matches."
        $nextNotice = $clock.ElapsedMilliseconds + 60000
      }
      Start-Sleep -Milliseconds ([Math]::Min(2000L, $left))
      continue
    }
    if ($script:FBMutexOwned) { return }
    $script:FBMutex = New-Object System.Threading.Mutex($false, $script:FBMutexName)
    try {
      try {
        $script:FBMutexOwned = $script:FBMutex.WaitOne(0)
        if (!$script:FBMutexOwned -and $clock.ElapsedMilliseconds -lt $budget) {
          # A timed poll drops us from the Windows wait list every minute.
          # Stay queued while longer jobs run. -Status can inspect the owner.
          $status = Get-FBSlotStatus
          $left = $budget - $clock.ElapsedMilliseconds
          if ($left -gt 0) {
            Write-Output "Waiting for Unreal slot, $status. $([Math]::Ceiling($left / 1000))s remaining. Run Build-Firebird.cmd -Status for updates."
            $script:FBMutexOwned = $script:FBMutex.WaitOne([int]$left)
          }
        }
      } catch [System.Threading.AbandonedMutexException] { $script:FBMutexOwned = $true }
      if (!$script:FBMutexOwned) { throw "Timed out after ${WaitSeconds}s waiting for the Firebird Unreal slot." }
      $script:FBOutermost = !$nested
      if (!$nested) {
        [Threading.Thread]::SetData($slot, $true)
        # Advisory only. The mutex remains authoritative across worktrees.
        Set-Content -LiteralPath $script:FBOwnerFile -Value "$script:FBJob PID $PID since $(Get-Date -Format HH:mm:ss) in $FBRoot" -ErrorAction SilentlyContinue
      }
      # A panel may have started while this build was in the queue.
      if ($ForBuild -and (Get-FBPanelPid)) {
        Exit-FBLock
        continue
      }
      Assert-FBMemoryHeadroom -MinFreeCommitGB $MinFreeCommitGB
      return
    } catch {
      Exit-FBLock
      throw
    }
  }
}

function Exit-FBLock {
  if ($script:FBMutex) {
    if ($script:FBMutexOwned) {
      if ($script:FBOutermost) {
        [Threading.Thread]::SetData([Threading.Thread]::GetNamedDataSlot($script:FBMutexName), $null)
        Remove-Item -LiteralPath $script:FBOwnerFile -ErrorAction SilentlyContinue
      }
      try { $script:FBMutex.ReleaseMutex() } catch {}
      $script:FBMutexOwned = $false
    }
    try { $script:FBMutex.Dispose() } catch {}
    $script:FBMutex = $null
  }
}

function Stop-FBProcessTree([System.Diagnostics.Process]$Process) {
  if ($Process -and -not $Process.HasExited) {
    & taskkill /PID $Process.Id /T /F 2>$null | Out-Null
  }
}

# A menu-only run can exit normally without reaching the street. Look for
# the complete encounter, plus the requested frames on a rendered run.
function Assert-FBRowResult([string]$Summary, $Result, [switch]$Rendered) {
  if ($result.scenario -cne 'row' -or $result.all_ok -isnot [bool] -or !$result.all_ok) {
    throw "Bellfounders' Row failed. See $Summary"
  }
  foreach ($key in 'street','locked_throw','live_brand','interrupt','release') {
    $check = $result.proofs.$key
    if ($check.ok -isnot [bool] -or !$check.ok) { throw "Missing or failed proof '$key' in $Summary" }
  }
  if ($Rendered) {
    foreach ($shot in '00-mission','01-row','02-lock','03-sight','04-break','05-approach','06-return') {
      $path = Join-Path (Split-Path -Parent $Summary) "$shot.png"
      $file = Get-Item -LiteralPath $path -ErrorAction SilentlyContinue
      if (!$file -or $file.Length -lt 24) { throw "Missing or empty frame $path" }
    }
  }
}
