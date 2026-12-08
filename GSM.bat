@echo off
chcp 65001 >nul
title Git Smart Manager (GSM)
cd /d "%~dp0"

set "PY_EXE="
if exist "%~dp0.venv\Scripts\python.exe" (
    "%~dp0.venv\Scripts\python.exe" -c "import flask" >nul 2>&1
    if not errorlevel 1 set "PY_EXE=%~dp0.venv\Scripts\python.exe"
)
if not defined PY_EXE (
    python -c "import flask" >nul 2>&1
    if not errorlevel 1 set "PY_EXE=python"
)
if not defined PY_EXE if exist "C:\Users\phamn\scoop\apps\python313\current\python.exe" (
    set "PY_EXE=C:\Users\phamn\scoop\apps\python313\current\python.exe"
)
if not defined PY_EXE (
    echo [ERROR] Khong tim thay Python co cai dat Flask. Hay chay: pip install -r requirements.txt
    pause
    exit /b 1
)

start "" cmd /c "timeout /t 2 >nul & start http://127.0.0.1:8765"
"%PY_EXE%" app.py
if errorlevel 1 pause
