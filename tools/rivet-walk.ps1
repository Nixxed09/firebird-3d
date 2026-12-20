# An unattended walk through the packaged menu. Only the game's own viewport receives keys.
param([Parameter(Mandatory)][string]$Package, [Parameter(Mandatory)][ValidatePattern('^[a-zA-Z0-9_-]+$')][string]$Run)
$ErrorActionPreference = 'Stop'
$exe = (Resolve-Path -LiteralPath (Join-Path $Package 'Firebird/Binaries/Win64/Firebird.exe')).Path
$folder = Join-Path (Split-Path -Parent $PSScriptRoot) "captures/league/walks/$Run"
New-Item -ItemType Directory -Path $folder | Out-Null
$log = Join-Path $folder 'walk.log'
$opts = @('-FBRivetWalk','-FBRivetTrace','-unattended','-nosound','-NoSplash','-NoSteam','-NoCrashDialog',
          '-RenderOffscreen','-windowed','-ResX=960','-ResY=540','-benchmark','-fps=30',
          "-abslog=`"$log`"","-UserDir=`"$folder`"",'-LogCmds="LogConfig off"')
$game = Start-Process -FilePath $exe -WorkingDirectory (Split-Path -Parent $exe) -ArgumentList $opts -WindowStyle Hidden -PassThru
try {
    $game.PriorityClass = 'BelowNormal'
    if (!$game.WaitForExit(180000)) {throw "RIVET walk timed out. See $log"}
    $lines = Get-Content -LiteralPath $log
    $starts = @($lines | Select-String 'RIVET_START map=L_TownTwinDay left=YOU right=FOUNDRY skill=4 goal=3')
    $evidence = Join-Path $folder 'Saved/Rivet'
    foreach ($file in 'menu.png','duel.png','result.png') {
        if (!(Test-Path -LiteralPath (Join-Path $evidence $file))) {throw "Missing $file"}
    }
    if ($game.ExitCode -ne 0 -or $starts.Count -ne 2 -or !($lines -match 'RIVET_WALK_OK') -or !($lines -match 'RIVET_RESULT')) {
        throw "Menu, match, rematch or exit failed. See $log"
    }
    Write-Output "RIVET_WALK_OK $evidence"
} finally {
    if (!$game.HasExited) {Stop-Process -InputObject $game}
}
