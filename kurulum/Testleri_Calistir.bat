@echo off
rem Kutuphane Otomasyonu - testleri calistirir (masaustundeki "Kutuphane Testleri" kisayolu).
chcp 65001 >nul
cd /d "%~dp0.."
if not exist "venv\Scripts\python.exe" (
    echo Once kurulum\Kur.bat dosyasini calistirin.
    pause
    exit /b 1
)
venv\Scripts\python.exe -m pytest -v -p no:cacheprovider
echo.
pause
