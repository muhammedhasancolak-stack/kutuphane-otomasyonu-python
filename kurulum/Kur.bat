@echo off
rem Kutuphane Otomasyonu - kurulum. Cift tiklayin.
rem Asil isi ayni klasordeki kur.ps1 yapar; bu dosya onu dogru ayarlarla baslatir.
chcp 65001 >nul
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0kur.ps1"
echo.
pause
