# Bring the sculpted 1890s stitched leather glove & cuffed sleeve into /Game/Firebird/ArtKitV01/Meshes.
param([string]$From = "C:\FBExport\leather_hand")
. "$PSScriptRoot\ue-common.ps1"
$open = Get-FBProcesses
if ($open) { throw "Close the Firebird editor/game first (PID $($open.ProcessId -join ', '))" }
foreach ($f in 'SM_FB_LeatherHand.fbx','T_LH_Color.png','T_LH_Normal.png','T_LH_ORM.png') {
    if (!(Test-Path (Join-Path $From $f))) { throw "Missing $f in $From" }
}
$env:FB_LHAND = $From
$log = Join-Path $FBRoot 'captures\leather-hand-import.log'
& $FBEditorCmd $FBProject "-ExecutePythonScript=$(Join-Path $PSScriptRoot 'ue-import-leather-hand.py')" -unattended -nop4 -nosplash -NullRHI "-abslog=$log" | Out-Null
if (!(Select-String -LiteralPath $log -Pattern 'FB_LHAND_IMPORT_OK' -Quiet)) { throw "Import failed; see $log" }
Select-String -LiteralPath $log -Pattern 'FB_LHAND' | ForEach-Object { $_.Line -replace '^.*?(FB_LHAND)', '$1' }
