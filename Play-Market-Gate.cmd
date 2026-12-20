@echo off
setlocal
pushd "%~dp0"
pwsh -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\ue-play.ps1" -Map /Game/Firebird/Maps/L_TownRoad -NoRecord -ExtraArgs "-FBStory"
if errorlevel 1 pause
popd
