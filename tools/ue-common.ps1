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

function Assert-FBMemoryHeadroom([double]$MinFreeCommitGB = 8.0) {
  $os = Get-CimInstance Win32_OperatingSystem -ErrorAction SilentlyContinue
  if (-not $os) { return }
  $freeCommitGB = [math]::Round($os.FreeVirtualMemory / 1MB, 2)
  $totalCommitGB = [math]::Round($os.TotalVirtualMemorySize / 1MB, 2)
  if ($freeCommitGB -lt $MinFreeCommitGB) {
    throw ("Refusing to start Firebird UE5 under memory pressure: only {0:N1} GB / {1:N1} GB commit free (need >= {2:N1} GB)." -f $freeCommitGB, $totalCommitGB, $MinFreeCommitGB)
  }
}

function Enter-FBLock([int]$WaitSeconds = 900, [double]$MinFreeCommitGB = 8.0) {
  if ($script:FBMutexOwned) { return }
  $script:FBMutex = New-Object System.Threading.Mutex($false, 'Local\FirebirdUEToolLock')
  try {
    $acquired = $script:FBMutex.WaitOne(0)
    if (-not $acquired) {
      Write-Output "ue-common: waiting for another Firebird UE5 job to finish (timeout ${WaitSeconds}s)..."
      $acquired = $script:FBMutex.WaitOne($WaitSeconds * 1000)
    }
    if (-not $acquired) {
      $script:FBMutex.Dispose()
      $script:FBMutex = $null
      throw "Timed out after ${WaitSeconds}s waiting for another Firebird UE5 job (Local\FirebirdUEToolLock)."
    }
    $script:FBMutexOwned = $true
  } catch [System.Threading.AbandonedMutexException] {
    $script:FBMutexOwned = $true
  }
  try {
    Assert-FBMemoryHeadroom -MinFreeCommitGB $MinFreeCommitGB
  } catch {
    Exit-FBLock
    throw
  }
}

function Exit-FBLock {
  if ($script:FBMutex) {
    if ($script:FBMutexOwned) {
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
