# How doable is the Hanging Garden on keyboard and on controller? Tries every jump over a grid of timings by
# pressing real keys and pad buttons in the game, and writes garden.json + summary.json (docs/JUMP_GARDEN.md).
#   .\tools\ue-garden-test.ps1 [-Device keys|pad|both] [-Map L_TownGardenDay] [-Only stump]
param([ValidateSet('keys', 'pad', 'both')][string]$Device = 'both', [string]$Map = 'L_TownGardenDay', [string]$Only = '', [switch]$Visible)
. "$PSScriptRoot\ue-common.ps1"
$out = Join-Path $FBRoot ('captures\ue\garden-test-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
New-Item -ItemType Directory -Force -Path $out | Out-Null
$log = Join-Path $out 'game.log'
# -NoGamepad: a real controller plugged into this PC must not add its own input to the test
$argList = @("`"$FBProject`"", "/Game/Firebird/Maps/$Map", '-game', '-windowed', '-ResX=960', '-ResY=540', '-NoSplash', '-nosound',
  '-BENCHMARK', '-FPS=60', '-unattended', '-NoGamepad', '-FBGarden', "-FBDevice=$Device", $(if ($Only) { "-FBOnly=$Only" } else { '-FBOnly=' }), "-FBOut=`"$out`"", "-abslog=`"$log`"")
$p = Start-Process -FilePath $FBEditor -ArgumentList $argList -PassThru -WindowStyle $(if ($Visible) { 'Normal' } else { 'Hidden' })
$null = $p.Handle
if (-not $p.WaitForExit(2400000)) { $p.Kill(); throw "Garden test timed out; see $log" }
$sum = Join-Path $out 'summary.json'
if (-not (Test-Path $sum)) { throw "No summary; see $log" }
Get-Content $sum
Write-Output "FB_GARDEN_TEST_OUT $out"
