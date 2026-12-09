@echo off
chcp 866 >nul
title Koala Time - shared Python EXE launcher
cd /d "%~dp0"

set "OUT_DIR=build_shared"
set "OUT_EXE=%OUT_DIR%\Koala Time Shared.exe"
set "VCVARS="

if defined VCINSTALLDIR if exist "%VCINSTALLDIR%Auxiliary\Build\vcvars64.bat" set "VCVARS=%VCINSTALLDIR%Auxiliary\Build\vcvars64.bat"
if defined VSINSTALLDIR if exist "%VSINSTALLDIR%VC\Auxiliary\Build\vcvars64.bat" set "VCVARS=%VSINSTALLDIR%VC\Auxiliary\Build\vcvars64.bat"
if not defined VCVARS if exist "%ProgramFiles%\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat" set "VCVARS=%ProgramFiles%\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat"
if not defined VCVARS if exist "%ProgramFiles%\Microsoft Visual Studio\2022\Professional\VC\Auxiliary\Build\vcvars64.bat" set "VCVARS=%ProgramFiles%\Microsoft Visual Studio\2022\Professional\VC\Auxiliary\Build\vcvars64.bat"
if not defined VCVARS if exist "%ProgramFiles%\Microsoft Visual Studio\2022\Enterprise\VC\Auxiliary\Build\vcvars64.bat" set "VCVARS=%ProgramFiles%\Microsoft Visual Studio\2022\Enterprise\VC\Auxiliary\Build\vcvars64.bat"
if not defined VCVARS if exist "%ProgramFiles%\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat" set "VCVARS=%ProgramFiles%\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat"

if not defined VCVARS (
    call koala_message.bat "[ОШИБКА] Visual Studio C++ Build Tools не найдены." "[ERROR] Visual Studio C++ Build Tools were not found."
    echo cl.exe + vcvars64.bat required.
    pause
    exit /b 1
)

call "%VCVARS%" >nul
if not exist "%OUT_DIR%" mkdir "%OUT_DIR%"

cl /nologo /Os /W4 tools\shared_launcher.c /Fe:"%OUT_EXE%" /Fo:"%OUT_DIR%\shared_launcher.obj" /link /SUBSYSTEM:WINDOWS user32.lib
if errorlevel 1 (
    call koala_message.bat "[ОШИБКА] Сборка shared launcher не удалась." "[ERROR] Shared launcher build failed."
    pause
    exit /b 1
)

call koala_message.bat "Готово: %OUT_EXE%" "Done: %OUT_EXE%"
pause
exit /b 0