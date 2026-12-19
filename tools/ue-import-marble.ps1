# Import 2K Chiseled Luxury Marble PBR textures/materials and sculpted fluted marble meshes into UE 5.8.
. "$PSScriptRoot\ue-common.ps1"
$open = Get-FBProcesses
if ($open) { throw "Close the Firebird editor/game first (PID $($open.ProcessId -join ', '))" }
$log = Join-Path $FBRoot 'captures\marble-kit-import.log'
& $FBEditorCmd $FBProject "-ExecutePythonScript=$(Join-Path $PSScriptRoot 'editor\import_marble_kit.py')" -unattended -nop4 -nosplash -NullRHI "-abslog=$log" | Out-Null
if (!(Select-String -LiteralPath $log -Pattern 'FB_MARBLE_IMPORT_OK' -Quiet)) { throw "Marble kit import failed; see $log" }
if (Select-String -LiteralPath $log -Pattern 'Failed to compile Material' -Quiet) { throw "Material compile failure during marble import; see $log" }
Select-String -LiteralPath $log -Pattern 'FB_MARBLE_' | ForEach-Object { $_.Line -replace '^.*?(FB_MARBLE_)', '$1' }
