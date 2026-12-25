# Build a 2x2 Dawn/Day/Dusk/Night visual review contact sheet for fast 15-second taste approval.
# Usage:
#   .\tools\ue-review-sheet.ps1 -Slug barcelona
#   .\tools\ue-review-sheet.ps1 -Capture captures\ue\ashgate-20261224-162112-040-45764 -Slug barcelona -Title "BARCELONA - PLACA REIAL 1888"
param(
    [string]$Capture = "",
    [string]$Slug = "barcelona",
    [string]$Title = "",
    [string]$Out = ""
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$py = Join-Path $PSScriptRoot "make_review_sheet.py"

$pyArgs = @($py, "--slug", $Slug)
if ($Capture) {
    $pyArgs += @("--capture", $Capture)
} else {
    $pyArgs += @("--previews", $Slug)
}
if ($Title) { $pyArgs += @("--title", $Title) }
if ($Out)   { $pyArgs += @("--out", $Out) }

& python @pyArgs
if ($LASTEXITCODE -ne 0) { throw "Review sheet build failed (exit $LASTEXITCODE)" }
