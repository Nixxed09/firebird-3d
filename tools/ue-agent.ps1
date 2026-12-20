# Worker for agent.py. Hold the normal Firebird lock for this process's lifetime.
param(
  [Parameter(Mandatory)][string]$RunDir,
  [ValidateSet('duel','rush','siege')][string]$Mode,
  [ValidateSet('L_TownTwinDay','L_TownTwinNight','L_LookRoom','L_Town','L_Skylark')][string]$Level,
  [ValidateRange(1,4)][int]$Skill,
  [switch]$Film
)
. "$PSScriptRoot\ue-common.ps1"
$game = $null
Enter-FBLock
try {
  if (Test-Path -LiteralPath "$RunDir\stop") { throw 'Run cancelled before launch.' }
  if (Get-FBProcesses) { throw 'Firebird is open. Leaving it untouched.' }
  $os = Get-CimInstance Win32_OperatingSystem
  Assert-FBMemoryHeadroom -MinFreeCommitGB ($os.TotalVirtualMemorySize / 4MB + 8)
  $argsUE = @(
    "`"$FBProject`"", "/Game/Firebird/Maps/$Level", "-game", "-windowed", "-ResX=960", "-ResY=540",
    "-NoSplash", "-nosound", "-unattended", "-BENCHMARK", "-FPS=30", "-FBAgent", "-FBMatch=$Mode",
    "-DisablePlugins=NiagaraToolsets",
    "-FBSkill=$Skill", "-FBOut=`"$RunDir`"", "-abslog=`"$RunDir\game.log`"", "-ExecCmds=DisableAllScreenMessages"
  )
  if ($Film) { $argsUE += '-FBFilm' }
  $game = Start-Process -FilePath $FBEditor -ArgumentList $argsUE -PassThru -WindowStyle Hidden
  $game.PriorityClass = 'BelowNormal'
  if (!$game.WaitForExit(1800000)) { throw "Agent match exceeded 30 minutes." }
  if ($game.ExitCode -ne 0) { throw "Unreal exited with code $($game.ExitCode). See $RunDir\game.log" }
} finally {
  if ($game -and !$game.HasExited) { Stop-FBProcessTree $game }
  Exit-FBLock
}
