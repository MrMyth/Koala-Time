@echo off
chcp 866 >nul
title Koala Time - shared Python environment
cd /d "%~dp0"

if not defined KOALA_SHARED_VENV if defined USERPROFILE set "KOALA_SHARED_VENV=%USERPROFILE%\.venv"
if not defined KOALA_SHARED_VENV set "KOALA_SHARED_VENV=.venv"

rem External Python: py launcher, then python from PATH. No project-local venv is used.
set "PYCMD="
where py >nul 2>nul && set "PYCMD=py -3"
if defined PYCMD (
    %PYCMD% -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>nul
    if errorlevel 1 set "PYCMD="
)
if not defined PYCMD (
    where python >nul 2>nul && set "PYCMD=python"
)
if not defined PYCMD (
    call koala_message.bat "[ОШИБКА] Не найден внешний Python 3.10+." "[ERROR] External Python 3.10+ was not found."
    pause
    exit /b 1
)
%PYCMD% -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>nul
if errorlevel 1 (
    call koala_message.bat "[ОШИБКА] Нужен Python 3.10 или новее." "[ERROR] Python 3.10 or newer is required."
    pause
    exit /b 1
)

if not exist "%KOALA_SHARED_VENV%\Scripts\python.exe" (
    call koala_message.bat "Создаю shared .venv: %KOALA_SHARED_VENV%" "Creating shared .venv: %KOALA_SHARED_VENV%"
    %PYCMD% -m venv "%KOALA_SHARED_VENV%"
    if errorlevel 1 (
        call koala_message.bat "[ОШИБКА] Не удалось создать shared .venv." "[ERROR] Could not create shared .venv."
        pause
        exit /b 1
    )
)

"%KOALA_SHARED_VENV%\Scripts\python.exe" -m pip install --upgrade pip --quiet
if errorlevel 1 (
    call koala_message.bat "[ОШИБКА] Не удалось обновить pip." "[ERROR] Could not update pip."
    pause
    exit /b 1
)
"%KOALA_SHARED_VENV%\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    call koala_message.bat "[ОШИБКА] Не удалось установить зависимости Koala Time." "[ERROR] Could not install Koala Time dependencies."
    pause
    exit /b 1
)

call koala_message.bat "Shared .venv готово; другие пакеты не удалялись." "Shared .venv ready; other packages were not removed."
pause
exit /b 0
