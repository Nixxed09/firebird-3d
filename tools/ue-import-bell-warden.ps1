# Bring the sculpted Tartarian Brass Bellkeeper (SK_FB_BellWarden) into /Game/Firebird/BadGuys.
param([string]$From = "C:\FBExport\bell_warden")
. "$PSScriptRoot\ue-common.ps1"
$open = Get-FBProcesses
if ($open) { throw "Close the Firebird editor/game first (PID $($open.ProcessId -join ', '))" }
foreach ($f in 'SK_FB_BellWarden.fbx','T_BW_Color.png','T_BW_Normal.png','T_BW_ORM.png') {
    if (!(Test-Path (Join-Path $From $f))) { throw "Missing $f in $From" }
}
$env:FB_MEN = $From
$log = Join-Path $FBRoot 'captures\bell-warden-import.log'
& $FBEditorCmd $FBProject "-ExecutePythonScript=$(Join-Path $PSScriptRoot 'ue-import-bell-warden.py')" -unattended -nop4 -nosplash -NullRHI "-abslog=$log" | Out-Null
if (!(Select-String -LiteralPath $log -Pattern 'FB_BWARDEN_OK' -Quiet)) { throw "Import failed; see $log" }
Select-String -LiteralPath $log -Pattern 'FB_BWARDEN' | ForEach-Object { $_.Line -replace '^.*?(FB_BWARDEN)', '$1' }
