@echo off
setlocal
cd /d "%~dp0\..\.."

if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" legacy\pyside_app\main.py
) else (
    echo .venv nao encontrada. Usando python global.
    python legacy\pyside_app\main.py
)

pause
