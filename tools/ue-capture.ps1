# Plays a scripted run of the feel range and collects the evidence:
# key shots, summary.json (each move's proof) and, with -Video, an MP4 from
# every frame at a fixed 30 fps.
#   .\tools\ue-capture.ps1 [-Scenario feel|nodash|art|motion|frontend] [-Packaged] [-Video] [-Visible]
# frontend walks the title menu and the pause menu (a picture of every screen).
# gun holds the sidearm still in front of a Hollow: hip, aim, firing, reload, punch.
# arms takes, aims, fires and reloads every weapon in the table, with pictures of each.
# kinds answers the Hound (dodge the locked lunge, free it) and the Bellkeeper (ward, spark, fist).
# brains shows the bad guys side by side, checks where shots count on them, then their pathfinding, cover, flanks and turns.
# impacts freezes a coat and a clockwork hound for matched clean, contact and settled damage frames.
param(
  [ValidateSet('feel', 'nodash', 'art', 'motion', 'frontend', 'gun', 'arms', 'rocket', 'body', 'solo', 'rival', 'kinds', 'brains', 'impacts', 'timber', 'town', 'ashgate', 'contract', 'underworld', 'row', 'deck')][string]$Scenario = 'feel',
  [switch]$Video,
  [switch]$KeepFrames,   # retain the PNG sequence after a verified encode
  [switch]$Visible,
  [int]$SoftwareAdapter = -1, # Microsoft Basic Render Driver index on this PC
  [switch]$Packaged,
  [switch]$Portraits,   # with -Scenario brains: only clean close-ups of each enemy, for the Game Studio
  [ValidateSet('', 'day', 'fire', 'ash', 'march', 'dawn', 'dusk', 'vault')][string]$Town = '',   # town: pictures of that moment; solo: the round played there
  [string]$Views = '',    # with -Scenario town: your own camera places, x,y,z,yaw,pitch;...
  [switch]$Men,           # with -Views: a Torchman and a Warden stand in front of each camera
  [string]$Map = '',      # with -Scenario town: any other map, /Game/...
  [int]$ResX = 1280,
  [int]$ResY = 720,
  [ValidateRange(0,86400)][int]$WaitSeconds = 5400
)
. "$PSScriptRoot\ue-common.ps1"
if ($KeepFrames -and !$Video) { throw 'Use -KeepFrames with -Video.' }
if ($Video) {
  Assert-FBVideoTools
  if ($ResX % 2 -or $ResY % 2) { throw 'Use even ResX and ResY for H.264 video.' }
}

$stamp = Get-Date -Format "yyyyMMdd-HHmmss-fff"
$out = Join-Path $FBRoot "captures\ue\$Scenario-$stamp-$PID"
New-Item -ItemType Directory -Path $out | Out-Null
$log = Join-Path $out "game.log"
$argList = @(
  "`"$FBProject`"", "-game", "-windowed", "-ResX=$ResX", "-ResY=$ResY", "-NoSplash", "-nosound",
  "-BENCHMARK", "-FPS=30", "-unattended", "-abslog=`"$log`"",
  "-ExecCmds=`"DisableAllScreenMessages, r.Streaming.FullyLoadUsedTextures 1`"", "-FBAuto", "-FBScenario=$Scenario", "-FBOut=`"$out`""
)
if ($Scenario -eq 'town' -or $Scenario -eq 'ashgate' -or $Scenario -eq 'underworld') {
  if ($Views) { $argList += "-FBViews=$Views" }
  if ($Men) { $argList += "-FBMen" }
  $defaultTown = if ($Scenario -eq 'underworld') { 'dusk' } else { 'day' }
  $level = @{ day = 'L_Town'; fire = 'L_TownFire'; ash = 'L_TownAsh'; march = 'L_TownRoad'; dawn = 'L_TownDawn'; dusk = 'L_TownDusk'; vault = 'L_TownVault' }[$(if ($Town) { $Town } else { $defaultTown })]
  $argList = @($argList[0], $(if ($Map) { $Map } else { "/Game/Firebird/Maps/$level" })) + $argList[1..($argList.Count-1)]
}
elseif ($Town) { $argList += "-FBTown=$Town" }
if ($Scenario -notin @('frontend','solo','rival','timber','town','ashgate','contract','underworld','row','deck')) { $argList = @($argList[0], '/Engine/Maps/Entry') + $argList[1..($argList.Count-1)] }
$captureExe = $FBEditor
if ($Packaged) {
  $captureExe = Join-Path $FBRoot 'builds\windows\Firebird.exe'
  if (!(Test-Path -LiteralPath $captureExe)) { throw "No packaged game at $captureExe" }
  $argList = $argList | Where-Object { $_ -ne "`"$FBProject`"" -and $_ -ne '-game' }
}
if ($Video) { $argList += "-FBFrames" }
if ($SoftwareAdapter -ge 0) {
  $argList += @('-d3d11','-sm5','-AllowSoftwareRendering',"-graphicsadapter=$SoftwareAdapter",'-RenderOffscreen',
    '-ini:Engine:[/Script/Engine.RendererSettings]:r.AntiAliasingMethod=1,[/Script/Engine.RendererSettings]:r.DynamicGlobalIlluminationMethod=0,[/Script/Engine.RendererSettings]:r.ReflectionMethod=0')
}
if ($Portraits) { $argList += "-FBPortraits" }
$style = if ($Visible) { "Normal" } else { "Hidden" }
Enter-FBLock -WaitSeconds $WaitSeconds
$p = $null
try {
  Write-Output "ue-capture: $Scenario at ${ResX}x${ResY}. Log: $log"
  $p = Start-Process -FilePath $captureExe -ArgumentList $argList -PassThru -WindowStyle $style
  $null = $p.Handle
  if (!$p.HasExited) { $p.PriorityClass = 'BelowNormal' }
  if (!$p.WaitForExit(600000)) { Stop-FBProcessTree $p; throw "The run did not finish in 10 minutes; see $log" }
  if ($p.ExitCode -ne 0) { throw "Capture exited with code $($p.ExitCode). See $log" }
} finally {
  Stop-FBProcessTree $p
  Exit-FBLock
}

$summary = Join-Path $out "summary.json"
if (!(Test-Path -LiteralPath $summary)) { throw "No summary.json. See $log" }
if ($Scenario -in 'arms','rocket') {
  $range = Get-Content -Raw -LiteralPath $summary | ConvertFrom-Json
  if ($range.scenario -cne $Scenario -or $range.proofs.rocket_flight.ok -isnot [bool] -or !$range.proofs.rocket_flight.ok) {
    throw "No rocket flight proof. See $summary"
  }
  foreach ($step in 'rocket-flight','d-fire') {
    $framesForStep = @(Get-ChildItem -LiteralPath $out -File -Filter "*-sunlance-$step.png")
    if ($framesForStep.Count -ne 1 -or !$framesForStep[0].Length) { throw "Missing Sun Lance $step frame. See $out" }
  }
}
if ($Video) {
  & python "$PSScriptRoot\encode_capture.py" $out
  if ($LASTEXITCODE -ne 0) { throw "Retry with python tools/encode_capture.py `"$out`"" }
  if (!$KeepFrames) {
    $frames = Join-Path $out "frames"
    $resolvedFrames = (Resolve-Path -LiteralPath $frames).Path
    $expectedCapture = [IO.Path]::GetFullPath($out)
    if ((Split-Path $resolvedFrames -Parent) -ne $expectedCapture -or (Split-Path $resolvedFrames -Leaf) -ne 'frames') { throw "Unexpected frames path: $resolvedFrames" }
    Remove-Item -LiteralPath $resolvedFrames -Recurse -Force
  }
}
$styleGate = Join-Path $PSScriptRoot 'check_style_regression.py'
if (Test-Path -LiteralPath $styleGate) {
  $gateOut = & python $styleGate --log-only --log $log --shots-dir $out 2>&1
  if ($LASTEXITCODE -ne 0) {
    throw "Style/texture/pixel regression detected in capture ($out):`n$($gateOut -join "`n")"
  }
}
if ($Scenario -eq 'timber' -and (Select-String -Path $log -Pattern 'Ember(Beam|Plank).*([Ff]ailed to compile|default material)' -Quiet)) {
  throw "Burning wood fell back to a default material. See $log"
}
$json = Get-Content -LiteralPath $summary -Raw
Write-Output $json
$result = $json | ConvertFrom-Json
if (-not $result.all_ok) { throw "Capture checks failed. See $summary" }
if ($Scenario -eq 'row') { Assert-FBRowResult -Summary $summary -Result $result -Rendered }
Write-Output "FB_CAPTURE $out"
