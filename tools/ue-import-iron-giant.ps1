# Bring the sculpted Tartarian Iron Giant into /Game/Firebird/BadGuys.
# Make it first: "C:\Program Files\Blender Foundation\Blender 4.5\blender.exe" -b --factory-startup --python art/source/iron_giant/iron_giant.py -- C:/FBExport/iron_giant look bake
param([string]$From = "C:\FBExport\iron_giant")
. "$PSScriptRoot\ue-common.ps1"
$open = Get-FBProcesses
if ($open) { throw "Close the Firebird editor/game first (PID $($open.ProcessId -join ', '))" }
foreach ($f in 'SK_FB_IronGiant.fbx','T_IG_Color.png','T_IG_Normal.png','T_IG_ORM.png') {
    if (!(Test-Path (Join-Path $From $f))) { throw "Missing $f in $From" }
}
$env:FB_MEN = $From
$log = Join-Path $FBRoot 'captures\iron-giant-import.log'
& $FBEditorCmd $FBProject "-ExecutePythonScript=$(Join-Path $PSScriptRoot 'ue-import-iron-giant.py')" -unattended -nop4 -nosplash -NullRHI "-abslog=$log" | Out-Null
if (!(Select-String -LiteralPath $log -Pattern 'FB_GIANT_OK' -Quiet)) { throw "Import failed; see $log" }
Select-String -LiteralPath $log -Pattern 'FB_GIANT' | ForEach-Object { $_.Line -replace '^.*?(FB_GIANT)', '$1' }
