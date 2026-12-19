# Master Firebird Practical 1890s Craft Importer: brings our practical human roster,
# stitched leather first-person hand, and sculpted Tartarian terrain landmarks into Unreal.
param([switch]$SkipTown)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\ue-common.ps1"
$open = Get-FBProcesses
if ($open) { throw "Close all open UnrealEditor windows first (PID $($open.ProcessId -join ', '))" }

$steps = @(
    @{ Name = 'Practical 1890s Human Roster'; Script = 'ue-import-humans.ps1';        Dir = 'C:\FBExport\game' },
    @{ Name = '1890s Stitched Leather Hand';  Script = 'ue-import-leather-hand.ps1';  Dir = 'C:\FBExport\leather_hand' },
    @{ Name = 'Sculpted Terrain Landmarks';   Script = 'ue-import-terrain-props.ps1'; Dir = 'C:\FBExport\terrain_props' }
)

foreach ($s in $steps) {
    if (Test-Path $s.Dir) {
        Write-Host "=== Importing $($s.Name) ===" -ForegroundColor Yellow
        & (Join-Path $PSScriptRoot $s.Script)
    } else {
        Write-Host "Skipping $($s.Name) (not exported yet at $($s.Dir))" -ForegroundColor DarkGray
    }
}

if (-not $SkipTown) {
    Write-Host "=== Rebuilding L_TownVault & L_Town with Conservatory Glass + Sculpted Landmarks ===" -ForegroundColor Yellow
    & (Join-Path $PSScriptRoot 'ue-town.ps1') -Moments vault,day -NoShots
}
Write-Host "FB_FORGE_ALL_OK" -ForegroundColor Green
