@echo off
chcp 65001 >nul
title OAS STOP

:: Pure ASCII only. cmd decodes .bat with the system code page; non-ASCII
:: comment bytes can be parsed as command separators.
::
:: Processes launched by the scheduled tasks run as administrator, so a plain
:: taskkill from a normal shell cannot terminate them. schtasks /end is the
:: supported way and kills the task's process tree.

set "PROJ=%~dp0"

echo Stopping OAS tasks ...
schtasks /end /tn "OAS-Run" >nul 2>&1
schtasks /end /tn "OAS-Gui" >nul 2>&1

echo Killing leftover OAS python processes ...
powershell -NoProfile -ExecutionPolicy Bypass -Command "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -like '*run_script.py*' -or $_.CommandLine -like '*run_gui.py*' } | ForEach-Object { Write-Host ('  kill PID ' + $_.ProcessId); Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"

echo Cleaning instance locks ...
if exist "%PROJ%log\.oas_oas1.lock" del /q "%PROJ%log\.oas_oas1.lock"
if exist "%PROJ%log\.oas_oas2.lock" del /q "%PROJ%log\.oas_oas2.lock"
if exist "%PROJ%log\.oas_gui.lock" del /q "%PROJ%log\.oas_gui.lock"

echo.
echo Done. Press any key to close.
pause >nul
