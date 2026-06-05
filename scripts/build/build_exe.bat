@echo off
setlocal
cd /d "%~dp0\..\.."

set "PYTHON=python"
if exist ".venv\Scripts\python.exe" (
    set "PYTHON=.venv\Scripts\python.exe"
)

set "ICON_ARGS="
set "ICON_DATA_ARGS="
if exist "assets\icons\icone.ico" (
    set "ICON_ARGS=--icon assets\icons\icone.ico"
    set "ICON_DATA_ARGS=--add-data assets;assets"
)

%PYTHON% -m pip install -r requirements-dev.txt
if errorlevel 1 (
    echo.
    echo Falha ao instalar dependencias.
    pause
    exit /b 1
)

%PYTHON% -m PyInstaller ^
    --noconfirm ^
    --onefile ^
    --windowed ^
    --name StoneTag ^
    %ICON_ARGS% ^
    %ICON_DATA_ARGS% ^
    --add-data "C:\Program Files\Tesseract-OCR;tesseract" ^
    legacy\pyside_app\main.py

if errorlevel 1 (
    echo.
    echo Falha ao gerar o executavel.
    pause
    exit /b 1
)

echo.
echo Executavel gerado em: dist\StoneTag.exe
if exist "assets\icons\icone.ico" echo Icone usado: assets\icons\icone.ico
echo Este build nao embute .env. O app deve usar o backend configurado em STONETAG_API_URL ou localhost.
echo A chave da LlamaCloud fica apenas no server/.env.
pause
