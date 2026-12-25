# Imports all voiced 1889 brass-telegraph radio WAVs into /Game/Firebird/Audio/Radio/
# using the shared Firebird Unreal slot lock (never collides with builds or playtests).
param([int]$WaitSeconds = 300, [switch]$NoSynth)
. "$PSScriptRoot\ue-common.ps1"
if (!$NoSynth) {
  & python (Join-Path $PSScriptRoot "gen_radio_voices.py")
  if ($LASTEXITCODE -ne 0) { throw "Radio voice synthesis failed" }
}
Enter-FBLock -WaitSeconds $WaitSeconds -Job "ue-import-radio-voices.ps1"
try {
  $script = Join-Path $PSScriptRoot "ue_import_radio_voices.py"
  $log = Join-Path $FBRoot "captures\ue\radio-voices-import.log"
  New-Item -ItemType Directory -Force -Path (Split-Path $log) | Out-Null
  & $FBEditorCmd $FBProject "-ExecutePythonScript=$script" -unattended -nop4 -nosplash -NullRHI "-abslog=$log" | Out-Null
  $count = (Get-ChildItem (Join-Path $FBRoot "engine\Content\Firebird\Audio\Radio") -Filter "radio_*.uasset" -ErrorAction SilentlyContinue | Measure-Object).Count
  $srcCount = (Get-ChildItem (Join-Path $FBRoot "engine\Content\Firebird\Audio\Radio\Source") -Filter "radio_*.wav" -ErrorAction SilentlyContinue | Measure-Object).Count
  $line = Select-String -Path $log -Pattern "FB_RADIO_IMPORT" | Select-Object -Last 1
  if ($line) { Write-Output $line.Line }
  Write-Output "FB_RADIO_UASSETS=$count/$srcCount"
  if ($count -lt $srcCount) { throw "Radio voice import incomplete ($count/$srcCount); see $log" }
} finally {
  Exit-FBLock
}
