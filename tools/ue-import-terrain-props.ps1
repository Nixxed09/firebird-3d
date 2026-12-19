param([string]$From = "C:\FBExport\terrain_props")
. "$PSScriptRoot\ue-common.ps1"
$open = Get-FBProcesses
if ($open) { throw "Close the Firebird editor/game first (PID $($open.ProcessId -join ', '))" }
foreach ($f in 'SM_FB_TartarianFountain.fbx','SM_FB_DynamoCoil.fbx','SM_FB_FirebirdMonument.fbx') {
    if (!(Test-Path (Join-Path $From $f))) { throw "Missing $f in $From" }
}
$env:FB_PROPS = $From
$log = Join-Path $FBRoot 'captures\terrain-props-import.log'
& $FBEditorCmd $FBProject "-ExecutePythonScript=$(Join-Path $PSScriptRoot 'ue-import-terrain-props.py')" -unattended -nop4 -nosplash -NullRHI "-abslog=$log" | Out-Null
if (!(Select-String -LiteralPath $log -Pattern 'FB_PROPS_IMPORT_OK' -Quiet)) { throw "Import failed; see $log" }
Select-String -LiteralPath $log -Pattern 'FB_PROPS' | ForEach-Object { $_.Line -replace '^.*?(FB_PROPS)', '$1' }
