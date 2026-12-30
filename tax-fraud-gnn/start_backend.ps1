$python = Join-Path $PSScriptRoot '..\big\Scripts\python.exe'
$entry = Join-Path $PSScriptRoot 'app.py'
& $python -X utf8 $entry
exit $LASTEXITCODE
