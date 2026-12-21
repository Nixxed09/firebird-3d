# Run in pwsh. The quick check needs only MSVC. -Play also builds and
# plays on the Skylark, tests the launcher, then starts two LAN seats.
# -Packaged plays the staged Windows game instead, including both LAN seats.
param([switch]$Play, [ValidateRange(1,20)][int]$Rounds=1, [switch]$Packaged)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio/Installer/vswhere.exe'
$vs = & $vswhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
if (!$vs) { throw 'MSVC x64 build tools required' }
$log = New-Item -ItemType Directory -Force -Path "$root/captures/checks/deck-rules-$(Get-Date -Format yyyyMMdd-HHmmss)-$PID"
$proof = Join-Path $log.FullName 'rules.exe'
# Use the build tools shell only for its compiler environment.
Push-Location $log.FullName
try {
    & cmd.exe /d /c "call `"$vs/VC/Auxiliary/Build/vcvars64.bat`" && cl.exe /nologo /std:c++20 /W4 /WX /EHsc /Fe:rules.exe `"$PSScriptRoot/deck-rules-test.cpp`""
    if ($LASTEXITCODE) { throw 'Deck rule compile failed' }
    $verdict = & $proof
    if ($LASTEXITCODE -or $verdict -notmatch '^DECK_RULES_PASS permutations=163840 scenarios=11$') {
        throw "Deck rule test failed ($LASTEXITCODE)"
    }
    $verdict | Tee-Object -FilePath "$($log.FullName)/rules.txt"
} finally { Pop-Location }
if (!$Play -and !$Packaged) { return }

. "$PSScriptRoot/ue-common.ps1"
function Invoke-DeckScenario([string]$Scenario, [bool]$Build, [string[]]$Required) {
    $lines = @(& "$PSScriptRoot/ue-build.ps1" -Check $Scenario -Packaged:$Packaged -CheckOnly:(!$Build) -MaxParallelActions 2 -WaitSeconds 0 |
        ForEach-Object { Write-Host $_; [string]$_ })
    $receipt = $lines | Where-Object { $_ -like "FB_CHECK $Scenario PASS*" } | Select-Object -Last 1
    if (!$receipt -or $receipt -notmatch '([A-Za-z]:.+summary\.json)$') { throw "No $Scenario proof" }
    $result = Get-Content -LiteralPath $Matches[1] -Raw | ConvertFrom-Json
    foreach ($key in $Required) {
        if ($result.proofs.$key.ok -isnot [bool] -or !$result.proofs.$key.ok) { throw "Missing $Scenario evidence for $key" }
    }
}
Enter-FBLock -ForBuild:(!$Packaged) -WaitSeconds 0
try {
    Invoke-DeckScenario deck $true @('patrol','live','won','returned')
    Invoke-DeckScenario arms $false @('rocket_flight','sunlance_spends_sparks','sunlance_hurts')
    for ($i=1; $i -le $Rounds; $i++) {
        Assert-FBMemoryHeadroom
        & "$PSScriptRoot/ue-hall-test.ps1" -Deck -Packaged:$Packaged -HeadlessRole both
    }
    Write-Output "DECK_PLAY_PASS lan_rounds=$Rounds"
} finally { Exit-FBLock }
