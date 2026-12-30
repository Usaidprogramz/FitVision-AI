@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Set up the Python 3.12 virtual environment using README.md first.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -m src dashboard
if errorlevel 1 pause
