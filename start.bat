@echo off
chcp 866 >nul
title Koala Time
cd /d "%~dp0"

rem Если виртуальное окружения ещё нет - сначала выполняем установку
if not exist "venv\Scripts\pythonw.exe" (
    call koala_message.bat "Первый запуск: выполняю первоначальную установку ..." "First run: running initial setup ..."
    call setup.bat
    if errorlevel 1 (
        call koala_message.bat "[ОШИБКА] Первоначальная установка завершилась с ошибкой." "[ERROR] Initial setup failed."
        pause
        exit /b 1
    )
)

if not exist "venv\Scripts\pythonw.exe" (
    call koala_message.bat "[ОШИБКА] Окружение не создано. Запустите setup.bat вручную." "[ERROR] Environment was not created. Run setup.bat manually."
    pause
    exit /b 1
)

rem Проверяем зависимости перед запуском
"venv\Scripts\python.exe" -c "import PySide6" >nul 2>nul
if errorlevel 1 (
    call koala_message.bat "[ВНИМАНИЕ] Зависимости не установлены. Запускаю setup.bat ..." "[WARNING] Dependencies are not installed. Running setup.bat ..."
    call setup.bat
    if errorlevel 1 (
        call koala_message.bat "[ОШИБКА] Не удалось установить зависимости. Запустите setup.bat вручную." "[ERROR] Could not install dependencies. Run setup.bat manually."
        pause
        exit /b 1
    )
    "venv\Scripts\python.exe" -c "import PySide6" >nul 2>nul
    if errorlevel 1 (
        call koala_message.bat "[ОШИБКА] PySide6 всё ещё недоступен. Запустите setup.bat вручную." "[ERROR] PySide6 is still unavailable. Run setup.bat manually."
        pause
        exit /b 1
    )
)

rem Запуск в отдельном процессе без консольного окна
start "Koala Time" "venv\Scripts\pythonw.exe" "main.py"
exit /b 0
