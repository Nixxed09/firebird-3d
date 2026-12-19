param([string]$From = "C:\FBExport\clockwork_sentinel")
. "$PSScriptRoot\ue-common.ps1"
$open = Get-FBProcesses
if ($open) { throw "Close the Firebird editor/game first (PID $($open.ProcessId -join ', '))" }
foreach ($f in 'SK_FB_Sentinel.fbx','T_CS_Color.png','T_CS_Normal.png','T_CS_ORM.png') {
    if (!(Test-Path (Join-Path $From $f))) { throw "Missing $f in $From" }
}
$env:FB_MEN = $From
$log = Join-Path $FBRoot 'captures\sentinel-import.log'
& $FBEditorCmd $FBProject "-ExecutePythonScript=$(Join-Path $PSScriptRoot 'ue-import-sentinel.py')" -unattended -nop4 -nosplash -NullRHI "-abslog=$log" | Out-Null
if (!(Select-String -LiteralPath $log -Pattern 'FB_SENTINEL_OK' -Quiet)) { throw "Import failed; see $log" }
Select-String -LiteralPath $log -Pattern 'FB_SENTINEL' | ForEach-Object { $_.Line -replace '^.*?(FB_SENTINEL)', '$1' }
