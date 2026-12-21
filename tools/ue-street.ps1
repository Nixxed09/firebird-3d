# One street or every consumer of a component. See docs/LEVELS.md.
param(
  [ValidateSet('list','plan','build','play','check','capture')][string]$Action = 'list',
  [string]$Street = 'all',
  [string]$Uses = '',
  [ValidateRange(0,19)][int]$Hero,
  [switch]$Compile,
  [int]$SoftwareAdapter = -1,
  [int]$ResX = 1280,
  [int]$ResY = 720
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$book = Get-Content -LiteralPath "$PSScriptRoot/streets.json" -Raw | ConvertFrom-Json -AsHashtable
$selected = @($book.streets.Keys | Where-Object {
  ($Street -eq 'all' -or $_ -eq $Street) -and (!$Uses -or $book.streets[$_].uses -contains $Uses)
})
if (!$selected.Count) { throw "No matching street. Run ue-street.ps1 list." }
if ($Action -in 'play','build' -and ($selected.Count -ne 1 -or !$book.streets[$selected[0]].level)) {
  throw 'Pick one playable street by name.'
}
if ($Action -eq 'check' -and $SoftwareAdapter -ge 0) { throw 'Use capture for a rendered run.' }
if ($PSBoundParameters.ContainsKey('Hero') -and $Action -ne 'play') { throw 'Use -Hero with play.' }
if ($Compile) {
  if ($Action -notin 'play','check','capture') { throw 'Use -Compile with play, check or capture.' }
  & "$PSScriptRoot/ue-build.ps1" -MaxParallelActions 3
}
$failed = @()
foreach ($id in $selected) {
  $streetDef = $book.streets[$id]
  $level = $streetDef.level
  $map = if ($level) { $book.levels[$level].map } else { '' }
  if ($level -and !$map) { throw "Missing level for $id" }
  Write-Output "$id  $($streetDef.title)  $map  [$($streetDef.uses -join ', ')]"
  if ($Action -eq 'list') { continue }
  if ($Action -eq 'build') {
    & "$PSScriptRoot/ue-town.ps1" -Moments $level -NullRHI -NoShots
    continue
  }
  if ($level -and !(Test-Path -LiteralPath "$root/engine/Content/Firebird/Maps/$map.umap")) {
    throw "Missing $map. Run ue-street.ps1 build $id."
  }
  if ($Action -eq 'play') {
    $options = @($streetDef.play)
    if ($PSBoundParameters.ContainsKey('Hero')) { $options += "-FBHero=$Hero" }
    & "$PSScriptRoot/ue-play.ps1" -Map "/Game/Firebird/Maps/$map" -ExtraArgs $options -NoRecord -ResX $ResX -ResY $ResY
    continue
  }
  if (!$streetDef.tests.Count) { throw "No tests for $id" }
  foreach ($case in $streetDef.tests) {
    $name = "$id/$($case.scenario)"
    $params = @{ Scenario=$case.scenario; ResX=$ResX; ResY=$ResY }
    if ($case.town) { $params.Town = $case.town }
    if ($case.marketPass) { $params.MarketPass = $true }
    if ($case.quayPass) { $params.QuayPass = $true }
    if (!$case.checks.Count) { throw "Empty check list for $name" }
    Write-Output "  $name  $($case.checks -join ', ')"
    if ($Action -eq 'plan') { continue }
    $logic = $Action -eq 'check'
    if ($logic) { $params.LogicOnly = $true }
    else { $params.SoftwareAdapter = $SoftwareAdapter }
    try {
      $lines = & "$PSScriptRoot/ue-capture.ps1" @params
      $label = if ($logic) { 'FB_LOGIC' } else { 'FB_CAPTURE' }
      $records = @($lines | Where-Object { $_ -like "$label *" })
      if ($records.Count -ne 1) { throw "Expected one $label receipt" }
      $path = $records[0].Substring($label.Length+1)
      $result = Get-Content -Raw -LiteralPath "$path/summary.json" | ConvertFrom-Json
      if ($result.scenario -cne $case.scenario -or $result.all_ok -isnot [bool] -or !$result.all_ok) { throw "Wrong or failed scenario in $path" }
      foreach ($key in $case.checks) {
        if ($result.proofs.$key.ok -isnot [bool] -or !$result.proofs.$key.ok) { throw "Missing or failed $key in $path" }
      }
      foreach ($frame in $case.frames) {
        # Travelling from a menu starts a new automation object. A pre-travel
        # request survives in this run's game.log but not the new world's array.
        if ($result.shots -notcontains $frame -and !(Select-String -Quiet -LiteralPath "$path/game.log" -Pattern ("FB_SHOT .*[/\\]" + [regex]::Escape($frame) + "\.png\s*$"))) {
          throw "Missing shot request $frame in $path"
        }
      }
      if (!$logic) {
        foreach ($frame in @($result.shots) + @($case.frames | Where-Object { $_ })) {
          if (!$frame -or !(Test-Path -LiteralPath "$path/$frame.png" -PathType Leaf)) { throw "Missing image $frame in $path" }
        }
      }
      $proofs = @($result.proofs.PSObject.Properties)
      foreach ($proof in $proofs) {
        if ($proof.Value.ok -isnot [bool] -or !$proof.Value.ok) { throw "Invalid proof $($proof.Name) in $path" }
      }
      if (!$logic -and $case.scenario -eq 'finishes') {
        $page = Get-Content -LiteralPath "$PSScriptRoot/compare-finishes.html" -Raw
        foreach ($frame in $case.frames) {
          $png = [IO.File]::ReadAllBytes("$path/$frame.png")
          $page = $page.Replace("$frame.png", "data:image/png;base64," + [Convert]::ToBase64String($png))
        }
        Set-Content -LiteralPath "$path/compare.html" -Value $page -Encoding utf8
        Write-Output "Compare holders in $path/compare.html"
      }
      Write-Output "PASS $name  $($proofs.Count) checks  $path"
    } catch {
      $failed += $name
      Write-Warning "$name  $_"
    }
  }
}
if ($failed.Count) { throw "Failed street checks: $($failed -join ', ')" }
