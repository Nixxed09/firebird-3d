@echo off
setlocal
pushd "%~dp0"
pwsh -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\ue-moment.ps1" market_hound
if errorlevel 1 pause
popd
