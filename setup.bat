@echo off
chcp 866 >nul
set "KOALA_TITLE_RU=Koala Time - установка"
set "KOALA_TITLE_EN=Koala Time - setup"
title %KOALA_TITLE_RU%
if exist "%~dp0settings\config.json" (
    findstr /R /C:"\"language\"[ ]*:[ ]*\"en\"" "%~dp0settings\config.json" >nul && title %KOALA_TITLE_EN%
)
cd /d "%~dp0"

echo ============================================
call koala_message.bat "   Koala Time - первоначальная установка" "   Koala Time - initial setup"
echo ============================================
echo.

rem --- Поиск Python: сначала py-лаунчер, затем python из PATH ---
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
    call koala_message.bat "[ОШИБКА] Python 3.10+ не найден." "[ERROR] Python 3.10+ was not found."
    call koala_message.bat "Установите Python с сайта python.org," "Install Python from python.org,"
    call koala_message.bat "отметив галочку ""Add Python to PATH""." "check ""Add Python to PATH""."
    pause
    exit /b 1
)

rem --- Проверка версии Python (нужна 3.10+) ---
%PYCMD% -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>nul
if errorlevel 1 (
    call koala_message.bat "[ОШИБКА] Требуется Python 3.10 или новее. Текущая версия:" "[ERROR] Python 3.10 or newer is required. Current version:"
    %PYCMD% --version
    pause
    exit /b 1
)
for /f "tokens=*" %%i in ('%PYCMD% --version') do call koala_message.bat "Найден Python: %%i" "Found Python: %%i"

rem --- Проверка и создание виртуального окружения ---
set "VENV_OK="
if exist "venv\Scripts\python.exe" if exist "venv\Scripts\pythonw.exe" (
    "venv\Scripts\python.exe" -c "import sys, pip; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>nul
    if not errorlevel 1 set "VENV_OK=1"
)
if not defined VENV_OK (
    call koala_message.bat "Создаю виртуальное окружение venv ..." "Creating virtual environment venv ..."
    if exist "venv" (
        rmdir /s /q "venv"
        if errorlevel 1 (
            call koala_message.bat "[ОШИБКА] Не удалось удалить неисправное окружение venv." "[ERROR] Could not remove the broken venv environment."
            pause
            exit /b 1
        )
    )
    %PYCMD% -m venv venv
    if errorlevel 1 (
        call koala_message.bat "[ОШИБКА] Не удалось создать виртуальное окружение." "[ERROR] Could not create the virtual environment."
        pause
        exit /b 1
    )
)

rem --- Установка зависимостей ---
call koala_message.bat "Устанавливаю зависимости из requirements.txt. Это может занять несколько минут ..." "Installing dependencies from requirements.txt. This may take several minutes ..."
"venv\Scripts\python.exe" -m pip install --upgrade pip --quiet
"venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    call koala_message.bat "[ОШИБКА] Не удалось установить зависимости." "[ERROR] Could not install dependencies."
    call koala_message.bat "Проверьте подключение к интернету и повторите setup.bat" "Check your internet connection and run setup.bat again"
    pause
    exit /b 1
)

echo.
echo ============================================
call koala_message.bat "   Установка завершена успешно!" "   Setup completed successfully!"
call koala_message.bat "   Запуск приложения: start.bat" "   Start the application: start.bat"
echo ============================================
pause
