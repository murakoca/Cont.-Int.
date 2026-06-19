@echo off
title CI/CD Pipeline Studio
echo ============================================
echo  CI/CD Pipeline Studio baslatiliyor...
echo ============================================
echo.

where python >nul 2>nul
if %errorlevel% neq 0 (
    echo HATA: Python bulunamadi.
    echo Lutfen once https://www.python.org/downloads/ adresinden Python kurun.
    echo Kurulum sirasinda "Add Python to PATH" kutusunu isaretlemeyi unutmayin.
    echo.
    pause
    exit /b 1
)

echo [1/2] Gerekli kutuphaneler kuruluyor (PyQt5, psutil)...
python -m pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo.
    echo HATA: Kutuphaneler kurulamadi. Yukaridaki hata mesajina bakin.
    echo.
    pause
    exit /b 1
)

echo.
echo [2/2] Uygulama aciliyor...
echo.
python main.py

if %errorlevel% neq 0 (
    echo.
    echo ============================================
    echo Uygulama bir hatayla kapandi. Yukarisi hata mesaji.
    echo error_log.txt dosyasina da kaydedildi.
    echo ============================================
)
echo.
pause
