$root = Split-Path -Parent $PSScriptRoot
& (Join-Path $root 'backend\.venv\Scripts\python.exe') -B -X utf8 (Join-Path $root 'backend\app.py')
exit $LASTEXITCODE
