# One local season. Reuse the league studio, earlier qualifiers and the tested Windows package.
param(
    [Parameter(Mandatory)][ValidatePattern('^[a-zA-Z0-9_-]{1,18}$')][string]$Season,
    [Parameter(Mandatory)][string]$Package,
    [string]$LeagueRoot = (Join-Path (Split-Path -Parent $PSScriptRoot) 'captures/league'),
    [switch]$VerifyOnly, [switch]$Bundle
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath $LeagueRoot).Path
$packagePath = (Resolve-Path -LiteralPath $Package).Path
$studio = Join-Path $root 'studio/Scripts/python.exe'
$destination = Join-Path $root "seasons/$Season"
if (!(Test-Path -LiteralPath $studio) -or !(Test-Path -LiteralPath (Join-Path $root 'play/ground.json'))) {
    throw 'Set up the RIVET studio and the play qualifier archive first. See docs/RIVET_LEAGUE.md.'
}
function Invoke-SeasonTool {
    param([string]$Tool,[string[]]$Options)
    & $studio -I (Join-Path $PSScriptRoot $Tool) $destination @Options
    if ($LASTEXITCODE) {throw "$Tool failed with exit code $LASTEXITCODE"}
}
$process = [System.Diagnostics.Process]::GetCurrentProcess()
$priority = $process.PriorityClass
try {
    $process.PriorityClass = 'BelowNormal'
    $run=@($packagePath,'--tactical')
    $weeks=@('1','2','3','4','5')
    $screen=@($packagePath)
    if ($VerifyOnly) {
        $run+='--report-only'
        $weeks+='--verify-only'
        $screen+='--reuse-game'
    }
    if ($Bundle) {$screen+='--bundle'}
    Invoke-SeasonTool 'rivet_season.py' $run
    Invoke-SeasonTool 'rivet_week.py' $weeks
    Invoke-SeasonTool 'rivet_screening.py' $screen
} finally {
    $process.PriorityClass=$priority
}
