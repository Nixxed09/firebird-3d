param([string]$From = "C:\FBExport\mud_risen")
. "$PSScriptRoot\ue-common.ps1"
$open = Get-FBProcesses
if ($open) { throw "Close the Firebird editor/game first (PID $($open.ProcessId -join ', '))" }
foreach ($f in 'SK_FB_MudRisen.fbx','T_MR_Color.png','T_MR_Normal.png','T_MR_ORM.png') {
    if (!(Test-Path (Join-Path $From $f))) { throw "Missing $f in $From" }
}
$env:FB_MEN = $From
$log = Join-Path $FBRoot 'captures\mud-risen-import.log'
& $FBEditorCmd $FBProject "-ExecutePythonScript=$(Join-Path $PSScriptRoot 'ue-import-mud-risen.py')" -unattended -nop4 -nosplash -NullRHI "-abslog=$log" | Out-Null
if (!(Select-String -LiteralPath $log -Pattern 'FB_MUDRISEN_OK' -Quiet)) { throw "Import failed; see $log" }
Select-String -LiteralPath $log -Pattern 'FB_MUDRISEN' | ForEach-Object { $_.Line -replace '^.*?(FB_MUDRISEN)', '$1' }
