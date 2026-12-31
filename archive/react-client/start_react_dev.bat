@echo off
echo Starting React Development Server...
echo Make sure Flask backend is running on port 5000!
echo.
cd /d "%~dp0"
call npm run dev

