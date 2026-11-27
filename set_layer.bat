@echo off
chcp 65001 >nul
title OAS SET LAYER

:: Pure ASCII only. Runs the interactive layer picker.

cd /d "%~dp0"

set "PY=C:\Users\Asuka\AppData\Local\Programs\Python\Python310\python.exe"
if not exist "%PY%" (
    echo [ERROR] Python 3.10 not found: %PY%
    pause
    exit /B 1
)

"%PY%" set_layer.py
