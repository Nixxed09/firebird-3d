# Bring the clockwork hound into /Game/Firebird/BadGuys. Make it first: art/source/clockhound/README.md
param([string]$From = "C:\FBExport\hound")
. "$PSScriptRoot\ue-common.ps1"
$open = Get-FBProcesses
if ($open) { throw "Close the Firebird editor/game first (PID $($open.ProcessId -join ', '))" }
foreach ($f in 'SK_FB_ClockHound.fbx','T_CH_Color.png','T_CH_Normal.png','T_CH_ORM.png') { if (!(Test-Path (Join-Path $From $f))) { throw "Missing $f in $From" } }
$env:FB_MEN = $From
$log = Join-Path $FBRoot 'captures\clockhound-import.log'
& $FBEditorCmd $FBProject "-ExecutePythonScript=$(Join-Path $PSScriptRoot 'ue-import-clockhound.py')" -unattended -nop4 -nosplash -NullRHI "-abslog=$log" | Out-Null
if (!(Select-String -LiteralPath $log -Pattern 'FB_HOUND_OK' -Quiet)) { throw "Import failed; see $log" }
Select-String -LiteralPath $log -Pattern 'FB_HOUND' | ForEach-Object { $_.Line -replace '^.*?(FB_HOUND)', '$1' }
