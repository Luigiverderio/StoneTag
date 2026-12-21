@echo off
cd /d %~dp0..\..

echo Compilando stonetag-worker.exe...

if not exist desktop\src-tauri\binaries mkdir desktop\src-tauri\binaries

.venv\Scripts\python.exe -m PyInstaller scripts\build\stonetag_worker.spec ^
    --distpath dist\worker ^
    --workpath build\worker ^
    --noconfirm

if errorlevel 1 (
    echo ERRO: Build do worker falhou.
    exit /b 1
)

copy /Y dist\worker\stonetag-worker.exe desktop\src-tauri\binaries\stonetag-worker.exe
if errorlevel 1 (
    echo ERRO: Nao foi possivel copiar o worker para desktop\src-tauri\binaries\
    exit /b 1
)

echo.
echo Worker pronto em: desktop\src-tauri\binaries\stonetag-worker.exe
