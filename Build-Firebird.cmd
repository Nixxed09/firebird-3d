@echo off
rem Incremental editor build and Bellfounders' Row smoke test. Use -Status to see the queue.
setlocal
pwsh -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\ue-build.ps1" -Quick %*
exit /b %errorlevel%
