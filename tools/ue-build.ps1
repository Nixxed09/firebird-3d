# Compiles the Firebird C++ module (editor target, which -game runs use too).
#   .\tools\ue-build.ps1 [-Configuration Development]
param([string]$Configuration = "Development", [int]$MaxParallelActions = 8)
. "$PSScriptRoot\ue-common.ps1"

# An agent panel (tools/agent.py panel) frees the UE lock between its four matches; wait for the
# whole panel so a rebuild doesn't split it across two game builds. Up to 60 minutes.
$hold = Join-Path $FBRoot 'captures\agent\.build-hold'
for ($i = 0; (Test-Path $hold) -and $i -lt 720; $i++) {
  $holder = [int](Get-Content $hold -Raw -ErrorAction SilentlyContinue)
  if (-not $holder -or -not (Get-Process -Id $holder -ErrorAction SilentlyContinue)) { break }
  if ($i -eq 0) { Write-Output "ue-build: waiting for agent panel (PID $holder) to finish its matches..." }
  Start-Sleep -Seconds 5
}

Enter-FBLock -MinFreeCommitGB 6.0
try {
  $open = Get-FBProcesses
  if ($open.Count -gt 0) { throw "Close the Firebird editor/game before building (PID $($open.ProcessId -join ', '))." }
  $buildBat = Join-Path $FBEngineRoot "Engine\Build\BatchFiles\Build.bat"
  & $buildBat FirebirdEditor Win64 $Configuration "-Project=$FBProject" -WaitMutex -NoHotReloadFromIDE "-MaxParallelActions=$MaxParallelActions"
  if ($LASTEXITCODE -ne 0) { throw "Build failed (exit $LASTEXITCODE)" }
  Write-Output "FB_BUILD ok"
} finally {
  Exit-FBLock
}
