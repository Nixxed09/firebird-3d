# Plays a scripted run of the feel range and collects the evidence:
# key shots, summary.json (each move's proof) and, with -Video, an MP4 from
# every frame at a fixed 30 fps.
#   .\tools\ue-capture.ps1 [-Scenario feel|nodash|art|motion|frontend] [-Packaged] [-Video] [-Visible]
# frontend walks the title menu and the pause menu (a picture of every screen).
# gun holds the sidearm still in front of a Hollow: hip, aim, firing, reload, punch.
# arms takes, aims, fires and reloads every weapon in the table, with pictures of each.
# kinds answers the Hound (dodge the locked lunge, free it) and the Bellkeeper (ward, spark, fist).
# brains shows the bad guys side by side, checks where shots count on them, then their pathfinding, cover, flanks and turns.
param(
  [ValidateSet('feel', 'nodash', 'art', 'motion', 'frontend', 'gun', 'arms', 'solo', 'rival', 'kinds', 'brains', 'timber', 'town')][string]$Scenario = 'feel',
  [switch]$Video,
  [switch]$Visible,
  [switch]$Packaged,
  [switch]$Portraits,   # with -Scenario brains: only clean close-ups of each enemy, for the Game Studio
  [ValidateSet('', 'day', 'fire', 'ash', 'march', 'dawn', 'dusk')][string]$Town = '',   # town: pictures of that moment; solo: the round played there
  [string]$Views = '',    # with -Scenario town: your own camera places, x,y,z,yaw,pitch;...
  [switch]$Men,           # with -Views: a Torchman and a Warden stand in front of each camera
  [string]$Map = '',      # with -Scenario town: any other map, /Game/...
  [int]$ResX = 1280,
  [int]$ResY = 720
)
. "$PSScriptRoot\ue-common.ps1"

$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$out = Join-Path $FBRoot "captures\ue\$Scenario-$stamp"
New-Item -ItemType Directory -Force -Path $out | Out-Null
$log = Join-Path $out "game.log"
$argList = @(
  "`"$FBProject`"", "-game", "-windowed", "-ResX=$ResX", "-ResY=$ResY", "-NoSplash", "-nosound",
  "-BENCHMARK", "-FPS=30", "-unattended", "-abslog=`"$log`"",
  "-ExecCmds=`"DisableAllScreenMessages`"", "-FBAuto", "-FBScenario=$Scenario", "-FBOut=`"$out`""
)
if ($Scenario -eq 'town') {
  if ($Views) { $argList += "-FBViews=$Views" }
  if ($Men) { $argList += "-FBMen" }
  $level = @{ day = 'L_Town'; fire = 'L_TownFire'; ash = 'L_TownAsh'; march = 'L_TownRoad'; dawn = 'L_TownDawn'; dusk = 'L_TownDusk' }[$(if ($Town) { $Town } else { 'day' })]
  $argList = @($argList[0], $(if ($Map) { $Map } else { "/Game/Firebird/Maps/$level" })) + $argList[1..($argList.Count-1)]
}
elseif ($Town) { $argList += "-FBTown=$Town" }
if ($Scenario -notin @('frontend','solo','rival','timber','town')) { $argList = @($argList[0], '/Engine/Maps/Entry') + $argList[1..($argList.Count-1)] }
$captureExe = $FBEditor
if ($Packaged) {
  $captureExe = Join-Path $FBRoot 'builds\windows\Firebird.exe'
  if (!(Test-Path -LiteralPath $captureExe)) { throw "No packaged game at $captureExe" }
  $argList = $argList | Where-Object { $_ -ne "`"$FBProject`"" -and $_ -ne '-game' }
}
if ($Video) { $argList += "-FBFrames" }
if ($Portraits) { $argList += "-FBPortraits" }
$style = if ($Visible) { "Normal" } else { "Hidden" }
$p = Start-Process -FilePath $captureExe -ArgumentList $argList -PassThru -WindowStyle $style
if (!$p.WaitForExit(600000)) { Stop-Process -Id $p.Id -Force; throw "The run did not finish in 10 minutes; see $log" }

$summary = Join-Path $out "summary.json"
if ($Video) {
  $frames = Join-Path $out "frames"
  $mp4 = Join-Path $out "$Scenario.mp4"
  & ffmpeg -y -loglevel error -framerate 30 -i (Join-Path $frames "f_%05d.png") -c:v libx264 -pix_fmt yuv420p -crf 20 $mp4
  if (Test-Path $mp4) {
    $resolvedFrames = (Resolve-Path -LiteralPath $frames).Path
    $expectedCapture = [IO.Path]::GetFullPath($out)
    if ((Split-Path $resolvedFrames -Parent) -ne $expectedCapture -or (Split-Path $resolvedFrames -Leaf) -ne 'frames') { throw "Unexpected frames path: $resolvedFrames" }
    Remove-Item -LiteralPath $resolvedFrames -Recurse -Force
    Write-Output "FB_VIDEO $mp4"
  }
}
if (!(Test-Path $summary)) { throw "No summary.json; the run failed early. See $log" }
if ($Scenario -eq 'timber' -and (Select-String -Path $log -Pattern 'Ember(Beam|Plank).*([Ff]ailed to compile|default material)' -Quiet)) {
  throw "Burning wood fell back to a default material. See $log"
}
Get-Content $summary
Write-Output "FB_CAPTURE $out"
if (-not (Get-Content -LiteralPath $summary -Raw | ConvertFrom-Json).all_ok) { throw "Capture checks failed; see $summary" }
