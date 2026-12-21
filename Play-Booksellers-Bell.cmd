@echo off
setlocal
pushd "%~dp0"
pwsh -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\ue-street.ps1" play bookseller
set "result=%errorlevel%"
if not "%result%"=="0" pause
popd
exit /b %result%
