@echo off
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0reparar_imagenes.ps1"
if errorlevel 1 echo La comprobacion visual ha fallado. Revisa el error anterior.
pause
