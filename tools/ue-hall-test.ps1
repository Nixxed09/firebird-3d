# Two independent clients use the actual LAN menu entries and compare round results.
param([ValidateSet('Party','Defense')][string]$Together, [switch]$Packaged, [switch]$Rush, [switch]$Duel, [ValidateSet("Furnace","Horde","Arena")][string]$Foundry, [switch]$Private, [switch]$Carry, [ValidateSet('','day','fire','ash','march','dawn','dusk')][string]$Town='', [int]$BeaconPort=27542, [string]$Extra='',   # more switches for both games, e.g. '-FBDie=6'
   
    [ValidateSet('host','guest','none','both')][string]$HeadlessRole='none', [switch]$Deck)
. "$PSScriptRoot\ue-common.ps1"
$mode = if ($Foundry) { $Foundry } elseif ($Duel) { "duel" } elseif ($Rush) { 'rush' } else { 'siege' }
if ($Together) { $mode = $Together }
if ($Deck) {
    if ($Together -or $Foundry -or $Rush -or $Duel -or $Town -or $Carry -or $Private) { throw 'Run -Deck on its own.' }
    $mode = 'deck'
    $Extra = ("-FBDeck " + $Extra).Trim()
}
# Siege checks baseline bell, healing and reload times. Use the same hero as ship.ps1
# without changing either player's saved hero. Respect explicit hero experiments.
if ($mode -eq 'siege' -and $Extra -notmatch '(?:^|\s)-FBHero=') {
    $Extra = ("-FBHero=0 " + $Extra).Trim()
}
if ($Private) { $mode += '-private' }
$root = Join-Path $FBRoot "captures\ue\$mode-$(Get-Date -Format yyyyMMdd-HHmmss)"
$exe = if ($Packaged) { Join-Path $FBRoot 'builds\windows\Firebird.exe' } else { $FBEditor }
$games = @()
# Bench stamp (tools/bench/firebird_bench.py): which commit this run tested and whether the code was edited.
$benchCommit = (git -C $FBRoot rev-parse HEAD 2>$null)
$benchDirty = @(git -C $FBRoot status --porcelain -- engine/Source engine/Config 2>$null).Count
if ($Packaged) {
    # A staged executable can come from a different commit than the checkout.
    $benchCommit = $null
    $benchDirty = $null
    $info = Join-Path (Split-Path -Parent $exe) 'BUILD-INFO.txt'
    if (Test-Path -LiteralPath $info) {
        foreach ($line in Get-Content -LiteralPath $info) {
            if ($line -match '^Built from: ([0-9a-f]{40})$') { $benchCommit = $Matches[1] }
        }
    }
}
$benchStarted = Get-Date; $benchOk = $false; $benchWhy = ""
try {
    foreach ($role in 'host','guest') {
        $dir = New-Item -ItemType Directory -Path (Join-Path $root $role) -Force
        $a = @('-windowed','-ResX=1280','-ResY=720','-nosplash','-nosound','-unattended','-NoGamepad',
            '-FBAuto','-FBScenario=hall',"-FBLanBeaconPort=$BeaconPort",'-FBLanTarget=127.0.0.1',
            "-FBOut=`"$dir`"", "-abslog=`"$dir\game.log`"", '-ExecCmds="DisableAllScreenMessages, t.MaxFPS 40"')
        if ($Together) {
            $a = @($a -replace '^-FBScenario=hall$','-FBScenario=friends') + '-RenderOffscreen'
            if ($Together -eq 'Defense') { $a += '-FBBase' }
        }
        if (!$Packaged) { $a = @("`"$FBProject`"",'-game') + $a }
        if ($Foundry) { $a += "-FB$Foundry",'-RenderOffscreen' }
        if ($Duel) { $a += '-FBDuel','-RenderOffscreen' }
        if ($Rush) { $a += '-FBRush' }
        if ($Carry) { $a += '-FBCarry' }   # both fight with every gun in turn
        if ($Deck) { $a += '-FBTown=skylark' }
        elseif ($Town) { $a += "-FBTown=$Town" }   # the golden town at that moment
        if ($Private) { $a += '-FBPrivate' }
        if ($role -eq $HeadlessRole -or $HeadlessRole -eq 'both') { $a += '-nullrhi' }
        if ($role -eq 'guest') { $a += '-FBGuest' }
        if ($Extra) { $a += $Extra.Split(' ') }
        $game = Start-Process -FilePath $exe -ArgumentList $a -PassThru -WindowStyle Hidden
        $games += $game
        $game.PriorityClass = 'BelowNormal'
        if ($role -eq 'host') {
            $deadline = (Get-Date).AddSeconds(300)
            while (!(Test-Path "$dir\game.log") -or !(Select-String -Quiet -LiteralPath "$dir\game.log" -Pattern 'FB_SESSION hosting room=\w+')) {
                if ($game.HasExited -or (Get-Date) -gt $deadline) { throw "No host at $dir" }
                Start-Sleep -Milliseconds 500
            }
            Write-Output "Room announced at $dir"
        }
    }
    $verdicts = foreach ($role in 'host','guest') {
        $file = Join-Path $root "$role\summary.json"
        # The game ends a town round itself at 280 s. Stopping sooner failed fights that were still going.
        $deadline = (Get-Date).AddSeconds($(if ($Town -eq 'march') { 420 } elseif ($Town) { 300 } else { 190 }))
        while (!(Test-Path $file)) {
            if ((Get-Date) -gt $deadline -or ($games | Where-Object { !$_.HasExited }).Count -eq 0) { throw "Missing $file" }
            Start-Sleep -Seconds 1
        }
        $data = Get-Content -Raw $file | ConvertFrom-Json
        if ($Deck) {
            $setup = if ($role -eq 'host') { 'requires_name','name_entry' } else { 'named_game' }
            foreach ($check in $setup) {
                if (!(Select-String -Quiet -LiteralPath "$root\$role\game.log" -SimpleMatch "FB_PROOF $check PASS")) { throw "Missing $role $check in $root" }
            }
            $checks = @('patrol','declined','live','won','returned')
            if ($role -eq 'host') { $checks += 'ally_hint' }
            foreach ($check in $checks) {
                if ($data.proofs.$check.ok -isnot [bool] -or !$data.proofs.$check.ok) { throw "Missing or failed $role $check" }
            }
            if ($data.scenario -ne 'hall' -or $data.all_ok -isnot [bool] -or !$data.all_ok -or
                $data.proofs.won.detail -notmatch '^P[12] won$') { throw "Bad deck summary at $file" }
            $data.proofs.won.detail
            continue
        }
        if ($Together) {
            $required = if ($Together -eq 'Party') { 'room','pickup','flag_point','seeker_point','result','ballot','next_game','new_scores' } else { 'room','breach','result' }
            foreach ($check in $required) {
                if (!$data.proofs.$check.ok) { throw "Failed $check in $file" }
            }
            if (!$data.all_ok) { throw "Failed scenario in $file" }
            "$($data.proofs.room.detail) $($data.proofs.result.detail)"
            continue
        }
        # Travel creates a new automation world. The setup checks live in the pre-travel log.
        $checks = if ($role -eq 'host') { 'requires_name','name_entry' } elseif ($Private) { 'unlisted','wrong_code' } else { 'named_game' }
        foreach ($check in $checks) {
            if (!(Select-String -Quiet -LiteralPath "$root\$role\game.log" -SimpleMatch "FB_PROOF $check PASS")) { throw "Missing $role $check in $root" }
        }
        if (!$data.all_ok -or !$data.proofs.round_finished.ok -or !$data.proofs.player_joined.ok) { throw "Failed $file" }
        Write-Host "$role $($data.proofs.player_joined.detail) $($data.proofs.round_finished.detail)"
        if (!$Foundry -and !$Rush -and !$Duel -and (!$data.proofs.titan_freed.ok -or !$data.proofs.titan_fan.ok -or !$data.proofs.titan_pulse.ok)) { throw "Missing Titan evidence on $role" }
        "$($data.proofs.round_finished.detail) $($data.proofs.titan_freed.detail)"
    }
    if ($verdicts[0] -ne $verdicts[1]) { throw 'Round results disagree' }
    if (!(Select-String -Quiet -LiteralPath "$root\guest\game.log" -Pattern 'FB_SESSION joined room=')) { throw 'No room handshake' }
    foreach ($game in $games) { if (!$game.WaitForExit(35000) -or $game.ExitCode -ne 0) { throw "Exit failure at $root" } }
    $benchOk = $true
    Write-Output "FB_HALL_PASS $root"
} catch { $benchWhy = "$_"; throw } finally {
    if (Test-Path $root) {
        [ordered]@{ schema = "firebird-hall-run/v1"; commit = $benchCommit; dirty_files = $benchDirty; mode = $mode; extra = $Extra;
            packaged = [bool]$Packaged; headless = $HeadlessRole; started = $benchStarted.ToString("o"); wall_s = [int]((Get-Date) - $benchStarted).TotalSeconds;
            outcome = $(if ($benchOk) { "pass" } else { "fail" }); why = $benchWhy } | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $root "bench.json") -Encoding utf8
    }
    foreach ($game in $games) { if (!$game.HasExited) { $game.Kill($true) } }
}
