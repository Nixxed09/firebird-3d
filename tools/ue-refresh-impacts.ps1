# Rebuild the hit materials without reimporting bodies, textures or clips.
. "$PSScriptRoot\ue-common.ps1"
Enter-FBLock
try {
  if (Get-FBProcesses) { throw 'Firebird is open. Leaving its materials untouched.' }
  $scriptFile = Join-Path $PSScriptRoot 'editor\refresh_impacts.py'
  $out = Join-Path $FBRoot 'captures'
  New-Item -ItemType Directory -Force -Path $out | Out-Null
  $log = Join-Path $out ("impacts-import-" + (Get-Date -Format 'yyyyMMdd-HHmmss') + '.log')
  $argsUE = @("`"$FBProject`"", "-ExecutePythonScript=`"$scriptFile`"", '-unattended', '-NullRHI', '-nop4', '-nosplash', "-abslog=`"$log`"")
  $job = Start-Process $FBEditorCmd -ArgumentList $argsUE -WindowStyle Hidden -PassThru
  $job.PriorityClass = 'BelowNormal'
  $job.WaitForExit()
  if ($job.ExitCode -ne 0 -or !(Select-String -Path $log -Pattern 'LogPython: FB_IMPACTS_OK' -Quiet)) {
    Select-String -Path $log -Pattern 'LogPython: Error|LogMaterial: Error' | Select-Object -Last 12 | ForEach-Object { $_.Line }
    throw "Material rebuild failed. See $log"
  }
  Write-Output "FB_IMPACTS_OK $log"
} finally {
  Exit-FBLock
}
