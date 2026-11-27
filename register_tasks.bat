@echo off
chcp 65001 >nul
title Register OAS scheduled tasks

:: Run ONCE as administrator (right click - Run as administrator).
:: After it succeeds the desktop shortcuts call schtasks /run, no UAC prompt.
::
:: Pure ASCII only. No self-elevation: an earlier version relaunched itself via
:: ShellExecute "runas" and looped forever when the elevated copy did not get
:: its marker argument.

fltmc >nul 2>&1
if %errorlevel% neq 0 (
    echo ============================================================
    echo  Administrator rights required.
    echo  Close this window, then right click register_tasks.bat
    echo  and choose "Run as administrator".
    echo ============================================================
    echo.
    pause
    exit /B 1
)

cd /d "%~dp0"
set "OUT=%~dp0log\task_register.txt"
if not exist "%~dp0log" mkdir "%~dp0log"

echo === register start %DATE% %TIME% === > "%OUT%"

schtasks /create /tn "OAS-Run" /xml "%TEMP%\oas_task_OAS-Run.xml" /f >> "%OUT%" 2>&1
echo [OAS-Run] exit=%errorlevel% >> "%OUT%"

schtasks /create /tn "OAS-Gui" /xml "%TEMP%\oas_task_OAS-Gui.xml" /f >> "%OUT%" 2>&1
echo [OAS-Gui] exit=%errorlevel% >> "%OUT%"

echo. >> "%OUT%"
echo === query === >> "%OUT%"
schtasks /query /tn "OAS-Run" >> "%OUT%" 2>&1
schtasks /query /tn "OAS-Gui" >> "%OUT%" 2>&1

echo.
echo Done. Result written to log\task_register.txt
timeout /t 3 >nul
