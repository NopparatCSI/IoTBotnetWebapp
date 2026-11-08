@echo off
setlocal
set "ML_PROJECT_ROOT=%~dp0"
set "ML_PROJECT_PYTHON=%ML_PROJECT_ROOT%.venv\python.exe"
if not exist "%ML_PROJECT_PYTHON%" (
  echo Project Python is missing: %ML_PROJECT_PYTHON% 1>&2
  exit /b 2
)
set "PYTHONNOUSERSITE=1"
set "PYTHONDONTWRITEBYTECODE=1"
set "PIP_DISABLE_PIP_VERSION_CHECK=1"
set "CONDA_PREFIX=%ML_PROJECT_ROOT%.venv"
set "PATH=%ML_PROJECT_ROOT%.venv;%ML_PROJECT_ROOT%.venv\Scripts;%ML_PROJECT_ROOT%.venv\Library\bin;%PATH%"
"%ML_PROJECT_PYTHON%" -u -B -X utf8 %*
exit /b %ERRORLEVEL%
