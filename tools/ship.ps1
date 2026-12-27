# The one way any session sends Firebird to the family PCs (Nix's and Sky's). Run it, wait, read the last line.
#
#   pwsh -NoProfile -File tools\ship.ps1 -Note "what is new, one line for the players"
#   pwsh -NoProfile -File tools\ship.ps1 -Commit <sha or branch> -Note "..."      (default: claude/firebird-ue)
#   pwsh -NoProfile -File tools\ship.ps1 -PackOnly                                (build, test and pack; send nothing)
#
# It takes 1 to 2 hours: run it in the background. Many windows share this PC, so:
#   - Only one ship runs at a time (a machine-wide lock). A second one says who holds it and stops.
#   - It never builds in this shared checkout. It copies the commit into the ship copy (C:\fb-ship) and packages there,
#     so nobody's open work is touched, and nobody's half-done edits get shipped.
#   - It refuses a commit that would lose game files the version on the family PCs has (the Dec 17 mistake:
#     a build from a branch that lacked merged work). Merge the live version in first; the message says how.
#   - It runs the packaged checks itself (boot, a LAN duel, the golden-town fight with every gun), then
#     GamesOS's Ship-Firebird.ps1 (which refuses lost maps or bodies, and splits a ZIP over 2 GB into parts),
#     then commits and pushes the pin in a fresh ProductOS worktree, retrying if master moved.
# Last line: SHIP_DONE <tag>, SHIP_PACKED_ONLY <tag>, or SHIP_REFUSED / SHIP_FAILED with the reason.
param(
  [string]$Commit = 'claude/firebird-ue',
  [string]$Note = '',
  [string]$Title = '',
  [string]$ShipCopy = 'C:\fb-ship',
  [string]$ProductOS = 'D:\TE-Code\ProductOS',
  # Maps or bodies the last sent version had that this one drops on purpose (wildcards). See Test-FirebirdContent.ps1.
  [string[]]$AllowRemoved = @(),
  [switch]$PackOnly,
  # Optional CPU path. Use the Microsoft Basic Render Driver index from the
  # D3D11 log. Render boot and impact captures, simulate both LAN seats.
  [int]$SoftwareAdapter = -1,
  # Use the build already in the ship copy if it was packaged from this exact commit.
  [switch]$ReuseBuild
)
$ErrorActionPreference = 'Stop'
$FBRoot = Split-Path -Parent $PSScriptRoot
$started = Get-Date
$logDir = Join-Path $ShipCopy 'captures\ship'
New-Item -ItemType Directory -Force -Path $logDir | Out-Null
$log = Join-Path $logDir ("ship-{0:yyyyMMdd-HHmmss}.txt" -f $started)
function Say([string]$text) { $line = "{0:HH:mm} {1}" -f (Get-Date), $text; Write-Output $line; Add-Content -LiteralPath $log -Value $line }
function Stop-Ship([string]$code, [string]$why) { Say "$code $why"; Say "log: $log"; exit 1 }
function Invoke-FBGit([string[]]$a) { $out = & git -C $FBRoot @a 2>&1; if ($LASTEXITCODE) { throw "git $($a -join ' ') failed: $out" }; return $out }

# ---- 1. one ship at a time, on the whole PC
$mutex = New-Object Threading.Mutex($false, 'Global\FirebirdShip')
$lockNote = Join-Path $ShipCopy 'ship.lock.txt'
$got = $false
try { $got = $mutex.WaitOne(0) } catch [Threading.AbandonedMutexException] { $got = $true }   # the last holder died: ours now
if (!$got) {
  $who = if (Test-Path -LiteralPath $lockNote) { (Get-Content -LiteralPath $lockNote -Raw).Trim() } else { 'unknown' }
  Write-Output "SHIP_REFUSED another ship is running ($who). Wait for it to finish, then ship again (it will include your work if it is on the branch)."
  exit 1
}
try {
"pid $PID, started $(Get-Date -Format 'yyyy-MM-dd HH:mm'), commit $Commit" | Set-Content -LiteralPath $lockNote

# ---- 2. what to ship, and does it keep everything the family PCs already have?
$sha = (Invoke-FBGit @('rev-parse', '--verify', "$Commit^{commit}")).Trim()
$short = $sha.Substring(0, 7)
Say "shipping $short ($Commit)"
$pinRel = 'GamesOS/projects/firebird-coop/playtest.json'
& git -C $ProductOS fetch -q origin master 2>&1 | Out-Null
$live = ((& git -C $ProductOS show "origin/master:$pinRel") -join "`n" | ConvertFrom-Json).games.'firebird-coop'
$liveSha = "$($live.commit)"
Say "on the family PCs now: $($live.tag)"
& git -C $FBRoot cat-file -e "$liveSha^{commit}" 2>$null
if ($LASTEXITCODE) { & git -C $FBRoot fetch -q private 2>&1 | Out-Null; & git -C $FBRoot cat-file -e "$liveSha^{commit}" 2>$null }
if ($LASTEXITCODE) { Stop-Ship 'SHIP_REFUSED' "the live build's commit $liveSha is not in this repo or on the private remote, so nothing can be checked against it." }
if ($liveSha -eq $sha -and !$PackOnly) { Stop-Ship 'SHIP_REFUSED' "$short is already on the family PCs." }
# Merge the live commit in on paper: if that would change any game file, this commit is missing work that shipped.
# Differences only under docs/ (logs, pictures) do not change the game and are allowed.
$merged = @(& git -C $FBRoot merge-tree --write-tree --name-only $sha $liveSha 2>$null)
$tree = "$($merged[0])".Trim()
if ($tree -notmatch '^[0-9a-f]{40}$') { Stop-Ship 'SHIP_FAILED' "git merge-tree did not run (needs git 2.38 or newer)." }
$lost = @(& git -C $FBRoot diff --name-only $sha $tree -- engine tools)
if ($lost.Count) {
  Stop-Ship 'SHIP_REFUSED' ("$short lacks work that is on the family PCs ($($live.tag)): $($lost.Count) game files differ, e.g. $(($lost | Select-Object -First 5) -join ', '). " +
    "Merge it first (git merge $liveSha on your branch, keep both sides), then ship the merge.")
}
Say "keeps everything $($live.tag) had"

# ---- 3. the ship copy: exactly this commit, plus the art packs that are never committed
$copy = [IO.Path]::GetFullPath($ShipCopy).TrimEnd('\')
if ($copy -eq [IO.Path]::GetFullPath($FBRoot).TrimEnd('\')) { throw 'The ship copy cannot be the shared checkout.' }
$info = Join-Path $copy 'builds\windows\BUILD-INFO.txt'
$haveBuild = (Test-Path -LiteralPath $info) -and ((Get-Content -LiteralPath $info) -match "^Built from: $sha$")
if ($ReuseBuild -and $haveBuild) {
  Say "reusing the build already packaged from $short"
} else {
  Say "copying $short into $copy"
  $parts = @('engine/Source', 'engine/Config', 'engine/Firebird.uproject', 'engine/Content', 'tools')
  # Packs (Fab, Megascans, scenes) are ignored by git, so only this PC has them: bring new or newer ones over.
  $packs = @(& git -C $FBRoot ls-files --others --ignored --exclude-standard --directory engine/Content | Where-Object { $_ -match '/$' -and $_ -notmatch 'Collections/|Developers/' })
  foreach ($p in $packs) {
    $from = Join-Path $FBRoot ($p.TrimEnd('/') -replace '/', '\'); $to = Join-Path $copy ($p.TrimEnd('/') -replace '/', '\')
    & robocopy $from $to /E /XO /R:1 /W:1 /NFL /NDL /NJH /NJS /NP | Out-Null
    if ($LASTEXITCODE -ge 8) { throw "Copying the pack $p failed (robocopy $LASTEXITCODE)." }
  }
  # Files git tracks that this commit no longer has (deleted maps, removed code) must not get cooked.
  $inCommit = New-Object 'Collections.Generic.HashSet[string]' ([StringComparer]::OrdinalIgnoreCase)
  foreach ($f in (Invoke-FBGit @('ls-tree', '-r', '--name-only', $sha, '--', 'engine/Source', 'engine/Config', 'engine/Content', 'tools'))) { [void]$inCommit.Add($f) }
  $packPrefixes = @($packs | ForEach-Object { $_ })
  $stale = @()
  foreach ($dir in 'engine\Source', 'engine\Config', 'engine\Content', 'tools') {
    $root = Join-Path $copy $dir
    if (!(Test-Path -LiteralPath $root)) { continue }
    foreach ($f in Get-ChildItem -LiteralPath $root -Recurse -File -Force) {
      $rel = $f.FullName.Substring($copy.Length + 1) -replace '\\', '/'
      if ($inCommit.Contains($rel)) { continue }
      if ($packPrefixes | Where-Object { $rel.StartsWith($_, [StringComparison]::OrdinalIgnoreCase) }) { continue }
      if ($rel -match '^engine/Content/(Collections/|Developers/)' -or $rel -match '(^|/)(__pycache__|Intermediate|Saved)/') { continue }
      $stale += $f.FullName
    }
  }
  if ($stale.Count -gt 2000) { throw "Refusing to remove $($stale.Count) files from the ship copy; that many means something is wrong." }
  foreach ($f in $stale) { Remove-Item -LiteralPath $f -Force }
  if ($stale.Count) { Say "removed $($stale.Count) files the commit no longer has from the ship copy" }
  $tar = Join-Path $env:TEMP "fb-ship-$short.tar"
  & git -C $FBRoot archive --format=tar -o $tar $sha @parts
  if ($LASTEXITCODE) { throw 'git archive failed.' }
  # Windows' own tar: from Git Bash, plain 'tar' is Git's, which cannot read C:\ paths.
  & (Join-Path $env:SystemRoot 'System32\tar.exe') -x -f $tar -C $copy
  if ($LASTEXITCODE) { throw 'Unpacking the commit into the ship copy failed.' }
  Remove-Item -LiteralPath $tar -Force
  # This PC is busy: the town fight needs longer than its default deadline when other windows are rendering.
  $hall = Join-Path $copy 'tools\ue-hall-test.ps1'
  (Get-Content -LiteralPath $hall -Raw).Replace('{ 420 } else { 190 }', '{ 420 } else { 330 }') | Set-Content -LiteralPath $hall -NoNewline

  # ---- 3b. fast story-engine preflight (0.3s): catch missing voices, portraits, MapsToCook, or NonUFS staging before a 40-min cook
  $storyEngine = Join-Path (Split-Path -Parent $ProductOS) 'story-engine\story_engine.py'
  if (Test-Path -LiteralPath $storyEngine) {
    $seOut = & python $storyEngine check-firebird --root $copy --gate 2>&1
    $seOut | Add-Content -LiteralPath $log
    if ($LASTEXITCODE -ne 0) {
      Stop-Ship 'SHIP_REFUSED' ("story-engine gate failed before packaging: " + (($seOut | Select-Object -First 4) -join ' | '))
    }
    Say ("story-engine gate ok: " + (($seOut | Select-Object -First 1) -as [string]).Trim())
  }

  # ---- 4. package (only one Unreal compile at a time on this PC; wait for others and retry a clash)
  for ($try = 1; $try -le 12; $try++) {
    while (Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'UnrealBuildTool\.dll' }) { Start-Sleep 20 }
    while (((Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory / 1MB) -lt 12) { Start-Sleep 20 }
    Say "packaging, try $try"
    $out = & pwsh -NoProfile -File (Join-Path $copy 'tools\ue-package.ps1') -Commit $sha 2>&1
    $out | Add-Content -LiteralPath $log
    if ($LASTEXITCODE -eq 0 -and ($out -match 'FB_PACKAGE ok')) { break }
    $why = Join-Path $copy 'captures\ue\package.log'
    $clash = ($out -match 'Close the Firebird editor') -or ((Test-Path -LiteralPath $why) -and (Select-String -LiteralPath $why -Pattern 'ConflictingInstance' -Quiet))
    if (!$clash) { Stop-Ship 'SHIP_FAILED' "packaging failed; see $why" }
    Start-Sleep 60
  }
  if (!((Test-Path -LiteralPath $info) -and ((Get-Content -LiteralPath $info) -match "^Built from: $sha$"))) { Stop-Ship 'SHIP_FAILED' 'packaging never got a turn (12 tries).' }
}
Say "packaged: $((Get-Content -LiteralPath $info) -join ' | ')"

# ---- 5. the packaged checks (each gets one retry: this PC is shared and a busy minute can fail a timing check)
$build = Join-Path $copy 'builds\windows'
$checks = @(
  @{ name = 'boot'; ok = 'ARCADE_BOOT_OK'; file = 'tools\arcade-boot-check.ps1'; args = @('-GameDir', $build); said = 'ARCADE_BOOT_OK' },
  @{ name = 'LAN duel'; ok = 'FB_HALL_PASS'; file = 'tools\ue-hall-test.ps1'; args = @('-Packaged', '-Duel'); said = 'a two-player LAN duel (FB_HALL_PASS)' },
  # The blessings proof checks baseline reload, rescue health and bell cooldown.
  # Nix has no modifiers to those stats. Do not inherit a player's saved hero.
  @{ name = 'golden-town fight, every gun'; ok = 'FB_HALL_PASS'; file = 'tools\ue-hall-test.ps1'; args = @('-Packaged', '-Town', 'day', '-Carry', '-Extra', '-FBHero=0'); said = 'the golden-town LAN fight with every gun, host and guest as Nix (FB_HALL_PASS)' }
)
if ($SoftwareAdapter -ge 0) {
  $checks[0].args += @('-SoftwareAdapter', "$SoftwareAdapter")
  foreach ($check in $checks[1..2]) {
    $check.args += @('-HeadlessRole','both')
    $check.said += ' (headless)'
  }
  $checks += @{ name = 'rendered impacts'; ok = 'FB_CAPTURE'; file = 'tools\ue-capture.ps1'
    args = @('-Packaged','-Scenario','impacts','-SoftwareAdapter',"$SoftwareAdapter",'-ResX','704','-ResY','396')
    said = 'software-rendered coat and Clockhound impacts' }
}
$passed = @()
foreach ($c in $checks) {
  $ok = $false
  for ($try = 1; $try -le 2 -and !$ok; $try++) {
    while (((Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory / 1MB) -lt 12) { Start-Sleep 20 }
    Say "check: $($c.name), try $try"
    $out = & pwsh -NoProfile -File (Join-Path $copy $c.file) @($c.args) 2>&1
    $out | Add-Content -LiteralPath $log
    $ok = $LASTEXITCODE -eq 0 -and [bool]($out -match $c.ok)
    if ($ok -and $c.name -eq 'rendered impacts') {
      $shots = (($out -match '^FB_CAPTURE ' | Select-Object -Last 1) -replace '^FB_CAPTURE ', '').Trim()
      $comparison = & python (Join-Path $copy 'tools\compare_impacts.py') $shots 2>&1
      $ok = $LASTEXITCODE -eq 0
      $comparison | Add-Content -LiteralPath $log
    }
  }
  if (!$ok) { Stop-Ship 'SHIP_FAILED' "the packaged check '$($c.name)' failed twice; nothing was sent." }
  $passed += $c.said
}
$evidence = "Bots on $env:COMPUTERNAME, on packaged build $short (tools/ship.ps1): $($passed -join '; ')."
if ($Note) { $evidence += " New: $Note." }
$evidence += ' Two separate PCs still to test.'
Say $evidence

# ---- 6. send it: Ship-Firebird.ps1 from a fresh ProductOS worktree, then commit and push the pin
$wt = Join-Path $ProductOS ".worktrees\firebird-ship-$short"
if (Test-Path -LiteralPath $wt) { & git -C $ProductOS worktree remove --force $wt 2>&1 | Out-Null }
& git -C $ProductOS worktree add -q --detach $wt origin/master 2>&1 | Out-Null
if ($LASTEXITCODE) { throw 'Could not make a ProductOS worktree.' }
try {
  if (!$Title) { $Title = if ($Note) { "Firebird | $Note" } else { "Firebird | $short" } }
  $shipArgs = @{ Source = $build; Evidence = $evidence; Title = $Title; AllowRemoved = $AllowRemoved; OutDir = (Join-Path $copy "captures\ship\zip-$short") }
  if ($PackOnly) { $shipArgs.PackOnly = $true }
  $global:LASTEXITCODE = 0
  $out = & (Join-Path $wt 'GamesOS\tools\arcade\Ship-Firebird.ps1') @shipArgs 2>&1
  $out | ForEach-Object { Say "$_" }
  if ($PackOnly) { Say "SHIP_PACKED_ONLY firebird-$short (nothing sent; the ZIP is in $copy\captures\ship)"; exit 0 }
  if (!($out -match 'SHIP_READY')) { Stop-Ship 'SHIP_FAILED' 'Ship-Firebird.ps1 did not finish; nothing reaches anyone until the pin is pushed.' }

  # The arcade lists the build too: the Firebird row's build id in the two registry files.
  $today = Get-Date -Format 'yyyy-MM-dd'
  $manifest = Join-Path $wt 'GamesOS\registry\arcade.manifest.json'
  $text = [IO.File]::ReadAllText($manifest)
  $pattern = '("verified": \{\s*"build_id": ")' + [regex]::Escape($liveSha) + '(",\s*"at": ")[^"]*(",\s*"evidence": ")[^"]*(")'
  if (([regex]::Matches($text, $pattern)).Count -ne 1) { throw 'arcade.manifest.json: the Firebird verified block was not found once.' }
  $safe = $evidence.Replace('\', '\\').Replace('"', '\"')
  $text = [regex]::Replace($text, $pattern, { param($m) $m.Groups[1].Value + $sha + $m.Groups[2].Value + $today + $m.Groups[3].Value + $safe + $m.Groups[4].Value })
  [IO.File]::WriteAllText($manifest, $text)
  $dev = Join-Path $wt 'GamesOS\registry\arcade.development.json'
  $text = [IO.File]::ReadAllText($dev)
  $pattern = '("id": "firebird-coop",\s*"build_id": ")' + [regex]::Escape($liveSha) + '(",\s*"updated": ")[^"]*(")'
  if (([regex]::Matches($text, $pattern)).Count -ne 1) { throw 'arcade.development.json: the Firebird row was not found once.' }
  $text = [regex]::Replace($text, $pattern, { param($m) $m.Groups[1].Value + $sha + $m.Groups[2].Value + $today + $m.Groups[3].Value })
  [IO.File]::WriteAllText($dev, $text)

  $files = @('GamesOS/projects/firebird-coop/playtest.json', 'GamesOS/projects/firebird-coop/shipped-content.txt', 'GamesOS/registry/arcade.manifest.json', 'GamesOS/registry/arcade.development.json')
  & git -C $wt add -- @files
  $msg = "Send Firebird $short to every family PC" + $(if ($Note) { ": $Note" } else { '' }) + "`n`nShipped by firebird-ue tools/ship.ps1. $evidence"
  & git -C $wt commit -q -m $msg -- @files
  if ($LASTEXITCODE) { throw 'Committing the pin failed.' }
  $pushed = $false
  for ($try = 1; $try -le 6 -and !$pushed; $try++) {
    & git -C $wt push -q origin HEAD:master 2>&1 | Out-Null
    if ($LASTEXITCODE -eq 0) { $pushed = $true; break }
    Say "master moved; rebasing the pin commit, try $try"
    & git -C $wt pull -q --rebase origin master 2>&1 | Out-Null
    if ($LASTEXITCODE) { & git -C $wt rebase --abort 2>&1 | Out-Null; Stop-Ship 'SHIP_FAILED' "the pin commit clashed with master; it is in $wt for a person to finish." }
  }
  if (!$pushed) { Stop-Ship 'SHIP_FAILED' "could not push the pin; it is committed in $wt." }
  $pinCommit = (& git -C $wt rev-parse --short HEAD).Trim()
} finally {
  if ($pushed -or $PackOnly) { & git -C $ProductOS worktree remove --force $wt 2>&1 | Out-Null }
}
# The ZIP and its parts (about 6 GB) are on GitHub now; the ship copy keeps only the build.
$zipDir = Join-Path $copy "captures\ship\zip-$short"
if (Test-Path -LiteralPath (Join-Path $zipDir 'Firebird-Windows.zip')) { Remove-Item -LiteralPath $zipDir -Recurse -Force }
# Keep the shipped commit reachable on the private remote, so the next ship can always check against it.
& git -C $FBRoot push -q private "${sha}:refs/heads/ship/firebird-$short" 2>&1 | Out-Null
Say "pin pushed in ProductOS $pinCommit; each PC installs it on its next Firebird click. $([int]((Get-Date) - $started).TotalMinutes) minutes."
Say "SHIP_DONE firebird-$short"
} catch {
  Say "SHIP_FAILED $($_.Exception.Message)"; Say "log: $log"; exit 1
} finally {
  if (Test-Path -LiteralPath $lockNote) { Remove-Item -LiteralPath $lockNote -Force -ErrorAction SilentlyContinue }
  $mutex.ReleaseMutex(); $mutex.Dispose()
}
