@echo off
setlocal
title ATLAS Launcher
cd /d "%~dp0"
echo ========================================
echo              ATLAS Launcher
echo ========================================
echo.
if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment...
    where py >nul 2>nul
    if errorlevel 1 (
        python -m venv .venv
    ) else (
        py -3 -m venv .venv
    )
    if errorlevel 1 goto failed
)
echo Installing required packages...
".venv\Scripts\python.exe" -m pip install --no-cache-dir --upgrade pip
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip install --no-cache-dir -r requirements.txt
if errorlevel 1 goto failed
echo.
echo Starting ATLAS...
".venv\Scripts\python.exe" app.py
if errorlevel 1 goto failed
exit /b 0
:failed
echo.
echo ATLAS could not be started. Check the error above.
pause
exit /b 1