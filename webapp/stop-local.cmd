@echo off
powershell.exe -NoProfile -File "%~dp0stop-local.ps1" %*
exit /b %errorlevel%
