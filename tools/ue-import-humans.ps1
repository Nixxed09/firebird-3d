# Import Practical 1890s Human Roster (Foreman, Sapper, Surveyor, HeavyGiant) into /Game/FirebirdMen.
param([string]$SourceDir = 'C:\FBExport\game')
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\ue-common.ps1"
$open = Get-FBProcesses
if ($open) { throw "Close all open UnrealEditor windows first (PID $($open.ProcessId -join ', '))" }

$env:FB_MEN = $SourceDir
$py = Join-Path $PSScriptRoot 'ue-import-humans.py'
& $script:UE_EDITOR_CMD $script:FB_UPROJECT -ExecutePythonScript="$py" -unattended -nop4 -nosplash -NullRHI -stdout -FullStdOutLogOutput
if ($LASTEXITCODE -ne 0) { throw "ue-import-humans failed with exit code $LASTEXITCODE" }
Write-Host "FB_HUMANS_IMPORT_OK" -ForegroundColor Green
