@echo off
rem koala_message.bat "Russian message" "English message"
setlocal
set "KOALA_MESSAGE_RU=%~1"
set "KOALA_MESSAGE_EN=%~2"
set "KOALA_LANG=ru"
if exist "%~dp0settings\config.json" (
    findstr /R /C:"\"language\"[ ]*:[ ]*\"en\"" "%~dp0settings\config.json" >nul && set "KOALA_LANG=en"
)
if /I "%KOALA_LANG%"=="en" goto :english
echo(%KOALA_MESSAGE_RU%
goto :done
:english
echo(%KOALA_MESSAGE_EN%
:done
endlocal
exit /b 0
