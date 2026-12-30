@echo off
setlocal
cd /d "%~dp0tax-fraud-gnn"
if not exist "..\big\Scripts\python.exe" (
    echo Missing big virtual environment. See docs\RUN_NETRA.md.
    exit /b 1
)
"..\big\Scripts\python.exe" -X utf8 app.py
