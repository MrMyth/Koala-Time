@echo off
cd /d "%~dp0"

if exist "venv\Scripts\python.exe" (
    "venv\Scripts\python.exe" tools\prepare_github.py %*
) else (
    python tools\prepare_github.py %*
)
