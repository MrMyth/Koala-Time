@echo off
chcp 866 >nul
set "KOALA_TITLE_RU=Koala Time - сборка EXE"
set "KOALA_TITLE_EN=Koala Time - build EXE"
title %KOALA_TITLE_RU%
if exist "%~dp0settings\config.json" (
    findstr /R /C:"\"language\"[ ]*:[ ]*\"en\"" "%~dp0settings\config.json" >nul && title %KOALA_TITLE_EN%
)
cd /d "%~dp0"

echo ============================================
call koala_message.bat "   Koala Time - необязательная сборка EXE" "   Koala Time - optional EXE build"
echo ============================================
echo.

if not exist "venv\Scripts\python.exe" (
    call koala_message.bat "[ОШИБКА] Сначала запустите setup.bat." "[ERROR] Run setup.bat first."
    pause
    exit /b 1
)

call koala_message.bat "Устанавливаю PyInstaller ..." "Installing PyInstaller ..."
"venv\Scripts\python.exe" -m pip install pyinstaller
if errorlevel 1 (
    call koala_message.bat "[ОШИБКА] Не удалось установить PyInstaller. Проверьте подключение к интернету." "[ERROR] Could not install PyInstaller. Check your internet connection."
    pause
    exit /b 1
)

call koala_message.bat "Собираю EXE (это может занять несколько минут) ..." "Building EXE (this may take several minutes) ..."
"venv\Scripts\python.exe" -m PyInstaller --noconfirm KoalaTime.spec
if errorlevel 1 (
    call koala_message.bat "[ОШИБКА] Сборка не удалась. Подробности - выше." "[ERROR] Build failed. Details are above."
    pause
    exit /b 1
)

echo.
if not exist "dist\Koala Time.exe" (
    call koala_message.bat "[ОШИБКА] PyInstaller не создал dist\Koala Time.exe." "[ERROR] PyInstaller did not create dist\Koala Time.exe."
    pause
    exit /b 1
)

call koala_message.bat "Копирую папки sounds и assets в dist ..." "Copying sounds and assets to dist ..."
xcopy /E /I /Y "sounds" "dist\sounds" >nul
if errorlevel 1 (
    call koala_message.bat "[ОШИБКА] Не удалось скопировать папку sounds." "[ERROR] Could not copy the sounds folder."
    pause
    exit /b 1
)
xcopy /E /I /Y "assets" "dist\assets" >nul
if errorlevel 1 (
    call koala_message.bat "[ОШИБКА] Не удалось скопировать папку assets." "[ERROR] Could not copy the assets folder."
    pause
    exit /b 1
)
call koala_message.bat "Готово: dist\Koala Time.exe" "Done: dist\Koala Time.exe"
call koala_message.bat "Папки data, settings, logs и backups создадутся рядом с EXE при первом запуске." "data, settings, logs and backups folders will be created next to the EXE on first launch."
pause
