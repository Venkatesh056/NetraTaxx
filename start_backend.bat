@echo off
setlocal
cd /d "%~dp0"
set "PYTHON=backend\.venv\Scripts\python.exe"
if not exist "%PYTHON%" (
    echo Missing local Python environment. See docs\RUN_NETRA.md.
    exit /b 1
)
"%PYTHON%" -B -X utf8 backend\app.py
exit /b %errorlevel%
