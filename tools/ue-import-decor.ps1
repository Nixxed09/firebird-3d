# Import Tartarian Courtyard Decor Kit (Guild Signboard, Coat of Arms, Marble Urn, Lived-In Plinth Dressing) into UE 5.8.
. "$PSScriptRoot\ue-common.ps1"
$open = Get-FBProcesses
if ($open) { throw "Close the Firebird editor/game first (PID $($open.ProcessId -join ', '))" }
$log = Join-Path $FBRoot 'captures\decor-kit-import.log'
& $FBEditorCmd $FBProject "-ExecutePythonScript=$(Join-Path $PSScriptRoot 'editor\import_decor_kit.py')" -unattended -nop4 -nosplash -NullRHI "-abslog=$log" | Out-Null
if (!(Select-String -LiteralPath $log -Pattern 'FB_DECOR_IMPORT_OK' -Quiet)) { throw "Decor kit import failed; see $log" }
if (Select-String -LiteralPath $log -Pattern 'Failed to compile Material' -Quiet) { throw "Material compile failure during decor import; see $log" }
Select-String -LiteralPath $log -Pattern 'FB_DECOR_' | ForEach-Object { $_.Line -replace '^.*?(FB_DECOR_)', '$1' }
