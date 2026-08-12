@echo off
setlocal
cd /d "%~dp0"
title LinkedIn Video Downloader

echo.
echo   LinkedIn Video Downloader
echo   =========================
echo.

python --version >nul 2>&1
if errorlevel 1 (
    echo   [X] Python nu e instalat sau nu e in PATH.
    echo       Instaleaza-l de pe https://www.python.org/downloads/
    echo       si bifeaza "Add Python to PATH" la instalare.
    echo.
    pause
    exit /b 1
)

if not exist ".venv\" (
    echo   Prima rulare: creez mediul virtual...
    python -m venv .venv
    if errorlevel 1 (
        echo   [X] Nu am putut crea mediul virtual.
        pause
        exit /b 1
    )
    echo   Instalez dependintele ^(dureaza un minut^)...
    ".venv\Scripts\python.exe" -m pip install --upgrade pip --quiet
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt --quiet
    if errorlevel 1 (
        echo   [X] Instalarea dependintelor a esuat.
        pause
        exit /b 1
    )
    echo   Gata.
    echo.
)

echo   Pornesc serverul...
".venv\Scripts\python.exe" app.py

echo.
echo   Serverul s-a oprit.
pause
