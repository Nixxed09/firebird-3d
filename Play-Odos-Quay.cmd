@echo off
setlocal
pushd "%~dp0"
pwsh -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\ue-street.ps1" play quay -ResX 1600 -ResY 900
if errorlevel 1 pause
popd
