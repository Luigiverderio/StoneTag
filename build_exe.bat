@echo off
cd /d "%~dp0"

set "ICON_ARGS="
set "ICON_DATA_ARGS="
if exist "assets\icone.ico" (
    set "ICON_ARGS=--icon assets\icone.ico"
    set "ICON_DATA_ARGS=--add-data assets\icone.ico;assets"
)

python -m pip install -r requirements-dev.txt
if errorlevel 1 (
    echo.
    echo Falha ao instalar dependencias.
    pause
    exit /b 1
)

python -m PyInstaller ^
    --noconfirm ^
    --onefile ^
    --windowed ^
    --name StoneTag ^
    %ICON_ARGS% ^
    %ICON_DATA_ARGS% ^
    --add-data ".env;." ^
    --add-data "C:\Program Files\Tesseract-OCR;tesseract" ^
    interface.py

if errorlevel 1 (
    echo.
    echo Falha ao gerar o executavel.
    pause
    exit /b 1
)

echo.
echo Executavel gerado em: dist\StoneTag.exe
if exist "assets\icone.ico" echo Icone usado: assets\icone.ico
echo Este build embute o .env atual e a pasta local do Tesseract.
echo Nao compartilhe este exe publicamente se ele contem sua chave da API.
pause
