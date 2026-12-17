# Bring the torch men (Torchman, Warden) into /Game/FirebirdMen. That folder is not in git: the bodies are
# fitted on Epic's template body, which may ship inside the game but not in a public repo. Recipe: art/source/torch_men/README.md
param([string]$From = "C:\FBExport\game")
. "$PSScriptRoot\ue-common.ps1"
$open = Get-FBProcesses
if ($open) { throw "Close the Firebird editor/game first (PID $($open.ProcessId -join ', '))" }
foreach ($f in 'SK_FB_Torchman.fbx','SK_FB_Warden.fbx','T_TM_Color.png','T_TM_Normal.png','T_TM_ORM.png') { if (!(Test-Path (Join-Path $From $f))) { throw "Missing $f in $From" } }
$env:FB_MEN = $From
$log = Join-Path $FBRoot 'captures\torch-men-import.log'
& $FBEditorCmd $FBProject "-ExecutePythonScript=$(Join-Path $PSScriptRoot 'ue-import-torch-men.py')" -unattended -nop4 -nosplash -NullRHI "-abslog=$log" | Out-Null
if (!(Select-String -LiteralPath $log -Pattern 'FB_MEN_OK' -Quiet)) { throw "Import failed; see $log" }
Select-String -LiteralPath $log -Pattern 'FB_MEN' | ForEach-Object { $_.Line -replace '^.*?(FB_MEN)', '$1' }
