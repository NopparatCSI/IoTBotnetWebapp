@echo off
call "%~dp0ml-python.cmd" "%~dp0project.py" %*
exit /b %ERRORLEVEL%
