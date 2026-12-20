# Turn on Firebird's versioned git hooks (.githooks): every commit must say which model made it.
# Run once per checkout, on every computer:  pwsh -File tools\install-git-hooks.ps1
$root = Split-Path -Parent $PSScriptRoot
git -C $root config core.hooksPath .githooks
Write-Output "FB_HOOKS core.hooksPath=$(git -C $root config --get core.hooksPath)"
