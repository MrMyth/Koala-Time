@echo off
chcp 866 >nul
title Koala Time
cd /d "%~dp0"

if not defined KOALA_SHARED_VENV if defined USERPROFILE set "KOALA_SHARED_VENV=%USERPROFILE%\.venv"
if not defined KOALA_SHARED_VENV set "KOALA_SHARED_VENV=.venv"

if not exist "%KOALA_SHARED_VENV%\Scripts\pythonw.exe" (
    call koala_message.bat "Shared .venv не найдено; запускаю setup_shared_venv.bat." "Shared .venv not found; running setup_shared_venv.bat."
    call setup_shared_venv.bat
    if errorlevel 1 exit /b 1
)

if not exist "%KOALA_SHARED_VENV%\Scripts\pythonw.exe" (
    call koala_message.bat "[ОШИБКА] Shared pythonw.exe не найден." "[ERROR] Shared pythonw.exe was not found."
    pause
    exit /b 1
)

start "Koala Time" "%KOALA_SHARED_VENV%\Scripts\pythonw.exe" "%~dp0main.py"
exit /b 0
