@echo off
setlocal
cd /d "%~dp0\..\..\desktop"

if not exist "node_modules" (
    call npm install
    if errorlevel 1 (
        echo.
        echo Falha ao instalar dependencias do desktop.
        pause
        exit /b 1
    )
)

call npm run tauri:build
pause
