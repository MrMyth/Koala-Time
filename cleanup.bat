@echo off
chcp 866 >nul
set "KOALA_TITLE_RU=Koala Time - очистка кеша"
set "KOALA_TITLE_EN=Koala Time - clear cache"
title %KOALA_TITLE_RU%
if exist "%~dp0settings\config.json" (
    findstr /R /C:"\"language\"[ ]*:[ ]*\"en\"" "%~dp0settings\config.json" >nul && title %KOALA_TITLE_EN%
)
cd /d "%~dp0"

if not exist "venv\Scripts\python.exe" (
    call koala_message.bat "[ОШИБКА] venv не найден. Сначала запустите setup.bat." "[ERROR] venv was not found. Run setup.bat first."
    pause
    exit /b 1
)

call koala_message.bat "Очищаю папки __pycache__ (venv не затрагивается) ..." "Clearing __pycache__ folders (venv is untouched) ..."
"venv\Scripts\python.exe" tools\clean_pycache.py
if errorlevel 1 (
    call koala_message.bat "[ОШИБКА] Очистка кеша завершилась с ошибкой." "[ERROR] Cache cleanup failed."
    pause
    exit /b 1
)
call koala_message.bat "Готово." "Done."
pause
