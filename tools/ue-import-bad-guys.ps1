# Bring the five bad guys (meshes, rigs, clips, cracked-stone material) from art/exports/BadGuys into /Game/Firebird/BadGuys.
# Make the exports first: see art/source/bad_guys/build_bad_guys.py and stone_texture.py.
. "$PSScriptRoot\ue-common.ps1"
$open = Get-FBProcesses
if ($open) { throw "Close the Firebird editor/game first (PID $($open.ProcessId -join ', '))" }
$log = Join-Path $FBRoot 'art\bad-guys-import.log'
& $FBEditorCmd $FBProject "-ExecutePythonScript=$(Join-Path $PSScriptRoot 'ue-import-bad-guys.py')" -unattended -nop4 -nosplash -NullRHI "-abslog=$log" | Out-Null
if (!(Select-String -LiteralPath $log -Pattern 'FB_BAD_GUYS_OK' -Quiet)) { throw "Import failed; see $log" }
Select-String -LiteralPath $log -Pattern 'FB_BAD_GUYS?[_ ]' | ForEach-Object { $_.Line -replace '^.*?(FB_BAD)', '$1' }
