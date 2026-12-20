# The co-op playtest: a host and N-1 joiners as real game processes on this
# computer, connected through the network stack (UDP, the same code path as
# two computers on the home network). Each plays its own Firebird through the
# arena until ARENA CLEAR and proves what its own screen saw. Real time (no
# -BENCHMARK: an unthrottled host would live through its wait before the
# others arrive), capped at 30 fps so recorded frames line up with the video.
#   .\tools\ue-coop-test.ps1 [-Players 2] [-Video]
param([ValidateRange(2, 4)][int]$Players = 2, [switch]$Video, [switch]$CleanHostView, [switch]$Packaged, [int]$Port = 27705, [int]$ResX = 1280, [int]$ResY = 720,
      [switch]$ImpactMarks, [switch]$Headless)
if ($Headless -and $Video) { throw 'Headless runs do not produce video.' }
. "$PSScriptRoot\ue-common.ps1"
$gameExe = $FBEditor
if ($Packaged) {
  $gameExe = Join-Path $FBRoot 'builds\windows\Firebird.exe'
  if (!(Test-Path -LiteralPath $gameExe)) { throw "No packaged game at $gameExe" }
}

$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$root = Join-Path $FBRoot "captures\ue\coop-$stamp"
New-Item -ItemType Directory -Force -Path $root | Out-Null
function Start-FB([string]$name, [string]$url, [bool]$record = $false) {
  $out = Join-Path $root $name
  New-Item -ItemType Directory -Force -Path $out | Out-Null
  $a = @("`"$FBProject`"", $url, "-game", "-windowed", "-ResX=$ResX", "-ResY=$ResY", "-NoSplash", "-nosound",
         "-abslog=`"$(Join-Path $out 'game.log')`"", "-ExecCmds=`"DisableAllScreenMessages, t.MaxFPS 30, t.IdleWhenNotForeground 0, tick.MinimizedSyncDrawToGPU 0`"",
         "-FBAuto", "-FBScenario=coop", "-FBPlayers=$Players", "-FBOut=`"$out`"")
  if ($record) { $a += "-FBFrames" }
  if ($ImpactMarks) { $a += '-FBCheckMarks' }
  if ($Headless) { $a += '-NullRHI' }
  if ($name -eq "host" -and $CleanHostView) { $a = $a -replace 'DisableAllScreenMessages, t.MaxFPS 30', 'DisableAllScreenMessages, t.MaxFPS 30, showhud' }   # pictures without the HUD (covers)   # only one recorder: saving every frame slows a game down
  if ($Packaged) {
    $a = $a | Where-Object { $_ -ne "`"$FBProject`"" -and $_ -ne '-game' }
    # Keep two automated clients independent of hidden Windows swapchains.
    # Rendering and screenshot capture remain enabled, capped at 30 fps.
    if (!$Headless) { $a += '-RenderOffscreen' }
  }
  Start-Process -FilePath $gameExe -ArgumentList $a -PassThru -WindowStyle Hidden
}

$procs = @()
$procs += Start-FB "host" "/Engine/Maps/Entry?listen -port=$Port"
Start-Sleep -Seconds 8   # let the host open its port
# the last joiner records (a slow client doesn't slow the host's game for everyone)
for ($i = 2; $i -le $Players; $i++) { $procs += Start-FB "p$i" "127.0.0.1:$Port" ($Video -and $i -eq $Players); Start-Sleep -Seconds 2 }

$deadline = (Get-Date).AddMinutes(12)
foreach ($p in $procs) {
  $left = [int]([Math]::Max(1, ($deadline - (Get-Date)).TotalMilliseconds))
  if (!$p.WaitForExit($left)) { Stop-Process -Id $p.Id -Force; Write-Warning "a game process ran past 12 minutes and was stopped" }
}

$all = $true
foreach ($dir in Get-ChildItem $root -Directory) {
  $s = Join-Path $dir.FullName "summary.json"
  if (Test-Path $s) {
    $j = Get-Content $s -Raw | ConvertFrom-Json
    Write-Output "== $($dir.Name): all_ok=$($j.all_ok)"
    $j.proofs.PSObject.Properties | ForEach-Object { Write-Output ("   {0,-28} {1}  {2}" -f $_.Name, $(if ($_.Value.ok) { 'PASS' } else { 'FAIL' }), $_.Value.detail) }
    if (-not $j.all_ok) { $all = $false }
    if ($ImpactMarks -and !$j.proofs.impact_mark_bound.ok) { $all = $false }
  } else { Write-Output "== $($dir.Name): no summary (see game.log)"; $all = $false }
  $frames = Join-Path $dir.FullName "frames"
  if ($Video -and (Test-Path (Join-Path $frames "f_00000.png"))) {
    # the recorder ran at whatever rate it managed: play the frames back at that rate, so time is true
    $j = Get-Content $s -Raw | ConvertFrom-Json
    $fps = [Math]::Max(2, [Math]::Round($j.frames / [Math]::Max(1, $j.seconds), 2))
    $mp4 = Join-Path $root "coop-view-$($dir.Name).mp4"
    & ffmpeg -y -loglevel error -framerate $fps -i (Join-Path $frames "f_%05d.png") -vf "fps=30,scale=1280:-2" -c:v libx264 -pix_fmt yuv420p -crf 22 $mp4
    if (Test-Path $mp4) {
      $resolvedFrames = (Resolve-Path -LiteralPath $frames).Path
      if ((Split-Path $resolvedFrames -Parent) -ne $dir.FullName -or (Split-Path $resolvedFrames -Leaf) -ne 'frames' -or (Split-Path $dir.FullName -Parent) -ne $root) { throw "Unexpected capture frames path: $resolvedFrames" }
      Remove-Item -LiteralPath $resolvedFrames -Recurse -Force
      Write-Output "FB_VIDEO $mp4 (recorded at $fps fps)"
    }
  }
}
foreach ($log in Get-ChildItem -LiteralPath $root -Filter game.log -Recurse) {
  if (Select-String -LiteralPath $log.FullName -Pattern 'FNetGUIDCache::SupportsObject: .*FBRange_.*NOT Supported|Failed to resolve.*CourseCollider' -Quiet) {
    Write-Warning "Unresolved course surface in $($log.FullName)"
    $all = $false
  }
}
Write-Output "FB_COOP $(if ($all) { 'PASS' } else { 'FAIL' }) $root"
if (-not $all) { throw "Co-op checks failed; see $root" }
