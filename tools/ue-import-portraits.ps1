# Imports all 8 Firebird photoreal 256x256 HUD speaker portraits into /Game/Firebird/UI/Portraits/
# using the shared Firebird Unreal slot lock (never collides with builds or playtests).
param([int]$WaitSeconds = 300)
. "$PSScriptRoot\ue-common.ps1"
Enter-FBLock -WaitSeconds $WaitSeconds -Job "ue-import-portraits.ps1"
try {
  $script = Join-Path $PSScriptRoot "ue_import_portraits.py"
  $log = Join-Path $FBRoot "captures\ue\portraits-import.log"
  New-Item -ItemType Directory -Force -Path (Split-Path $log) | Out-Null
  & $FBEditorCmd $FBProject "-ExecutePythonScript=$script" -unattended -nop4 -nosplash -NullRHI "-abslog=$log" | Out-Null
  $uassets = Get-ChildItem (Join-Path $FBRoot "engine\Content\Firebird\UI\Portraits") -Filter "T_Portrait_*.uasset" -ErrorAction SilentlyContinue
  $count = ($uassets | Measure-Object).Count
  Select-String -Path $log -Pattern "FB_PORTRAIT" | ForEach-Object { Write-Output $_.Line }
  Write-Output "FB_PORTRAIT_UASSETS=$count/8"
  if ($count -lt 8) { throw "Portrait import incomplete ($count/8); see $log" }
} finally {
  Exit-FBLock
}
