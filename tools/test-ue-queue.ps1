# pwsh -NoProfile -File tools/test-ue-queue.ps1
# No game launch. Each run uses its own Windows mutex and two temporary files.
param([guid]$Token = [guid]::NewGuid(), [switch]$Nested)
. "$PSScriptRoot\ue-common.ps1"
$script:FBMutexName = "Local\FirebirdTest-$Token"
$script:FBOwnerFile = Join-Path ([IO.Path]::GetTempPath()) "$Token.owner"
$script:FBPanelFile = Join-Path ([IO.Path]::GetTempPath()) "$Token.hold"

function Expect-Failure([scriptblock]$Run, [string]$Pattern) {
  try { & $Run } catch {
    if ($_.Exception.Message -notlike $Pattern) { throw }
    return
  }
  throw "Expected an error matching $Pattern"
}

if ($Nested) {
  # Simulate ue-build calling ue-capture with its own script scope.
  Expect-Failure { Enter-FBLock -ForBuild -WaitSeconds 0 } '*without an outer*'
  Enter-FBLock -WaitSeconds 0
  Exit-FBLock
  return
}

try {
  Set-Content -LiteralPath $script:FBPanelFile -Value $PID
  Expect-Failure { Enter-FBLock -ForBuild -WaitSeconds 0 } '*Playtest PID*'
  if ((Get-FBSlotStatus) -ne 'free') { throw 'Panel was blocked by the waiting build.' }
  Enter-FBLock -WaitSeconds 0
  try {
    & $PSCommandPath -Token $Token -Nested
    $other = Start-ThreadJob -ArgumentList $PSScriptRoot,$script:FBMutexName,$script:FBOwnerFile -ScriptBlock {
      param($Tools,$Name,$Owner)
      . "$Tools\ue-common.ps1"
      $script:FBMutexName = $Name
      $script:FBOwnerFile = $Owner
      try {
        Enter-FBLock -WaitSeconds 1 | Out-Null
        return 'free'
      } catch {
        if ($_.Exception.Message -notlike 'Timed out*') { throw }
        return 'busy'
      } finally { Exit-FBLock }
    }
    $state = Receive-Job $other -Wait -AutoRemoveJob
    if ($state -ne 'busy' -or !(Test-Path $script:FBOwnerFile)) { throw 'Nested check dropped the outer lock.' }
  } finally { Exit-FBLock }

  # Simulate a PID recycled after a crash, then an error just after acquisition.
  [IO.File]::SetLastWriteTimeUtc($script:FBPanelFile, [datetime]::UtcNow.AddDays(-1))
  Expect-Failure { Enter-FBLock -ForBuild -WaitSeconds 0 -MinFreeCommitGB 1e9 } '*memory pressure*'
  if ((Get-FBSlotStatus) -ne 'free' -or (Test-Path $script:FBOwnerFile)) { throw 'Failed admission leaked ownership.' }
  Enter-FBLock -ForBuild -WaitSeconds 0
  Exit-FBLock

  $result = @{ scenario='row'; all_ok=$true; proofs=@{} }
  foreach ($name in 'street','locked_throw','live_brand','interrupt','release') {
    $result.proofs[$name] = @{ ok=$true }
  }
  $summary = Join-Path ([IO.Path]::GetTempPath()) "$Token\summary.json"
  Assert-FBRowResult $summary $result
  Expect-Failure { Assert-FBRowResult $summary $result -Rendered } '*00-mission.png*'
  $result.proofs.Remove('release')
  Expect-Failure { Assert-FBRowResult $summary $result } '*release*'
  Write-Output 'PASS queue, nested access, stale PID, failure cleanup, Row proofs and missing frames'
} finally {
  Exit-FBLock
  Remove-Item -LiteralPath $script:FBOwnerFile,$script:FBPanelFile -ErrorAction SilentlyContinue
}
