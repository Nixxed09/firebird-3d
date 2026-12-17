# Bring the torch men (Torchman, Warden) and the other dressed people into /Game/FirebirdMen.
# -Who Firebird,Titan,Officer,Risen imports only those. That folder is not in git: the bodies are
# fitted on Epic's template body, which may ship inside the game but not in a public repo. Recipe: art/source/torch_men/README.md
param([string]$From = "C:\FBExport\game", [string[]]$Who = @('Torchman', 'Warden'))
. "$PSScriptRoot\ue-common.ps1"
$open = Get-FBProcesses
if ($open) { throw "Close the Firebird editor/game first (PID $($open.ProcessId -join ', '))" }
$Who = @($Who -split ',')
$need = foreach ($w in $Who) { $t = if ($w -in 'Torchman', 'Warden') { 'TM' } else { $w.ToLower() }; "SK_FB_$w.fbx"; "T_${t}_Color.png"; "T_${t}_Normal.png"; "T_${t}_ORM.png" }
foreach ($f in $need | Select-Object -Unique) { if (!(Test-Path (Join-Path $From $f))) { throw "Missing $f in $From" } }
$env:FB_MEN = $From
$env:FB_WHO = $Who -join ','
$log = Join-Path $FBRoot 'captures\torch-men-import.log'
& $FBEditorCmd $FBProject "-ExecutePythonScript=$(Join-Path $PSScriptRoot 'ue-import-torch-men.py')" -unattended -nop4 -nosplash -NullRHI "-abslog=$log" | Out-Null
if (!(Select-String -LiteralPath $log -Pattern 'FB_MEN_OK' -Quiet)) { throw "Import failed; see $log" }
Select-String -LiteralPath $log -Pattern 'FB_MEN' | ForEach-Object { $_.Line -replace '^.*?(FB_MEN)', '$1' }
