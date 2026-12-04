@echo off
setlocal
set "interpreter=python"
if exist "%~dp0.venv\Scripts\python.exe" set "interpreter=%~dp0.venv\Scripts\python.exe"
if "%~1"=="" (
    "%interpreter%" -B "%~dp0src\main.py" --help
) else (
    "%interpreter%" -B "%~dp0src\main.py" %*
)
exit /b %errorlevel%
