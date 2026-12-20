@echo off
rem Play the newest Firebird on this computer, straight from the source (needs Unreal 5.8).
rem   Play-Firebird.cmd            Solo Siege, Play LAN, or Training Course
rem   Play-Firebird.cmd look       the same hall used by the title menu
rem   Play-Firebird.cmd row        Bellfounders' Row, a solo sixgun duel
rem When you quit, the session is saved as a play record on this computer only.
setlocal
if "%FIREBIRD_PLAYER%"=="" set "FIREBIRD_PLAYER=Nix"
set "MAPARG="
if /i "%~1"=="look" set "MAPARG=-Map /Game/Firebird/Maps/L_LookRoom"
if /i "%~1"=="row" set "MAPARG=-Map /Game/Firebird/Maps/L_TownRow"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\ue-play.ps1" -Player "%FIREBIRD_PLAYER%" %MAPARG%
echo.
pause
