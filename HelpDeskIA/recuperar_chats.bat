@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Ejecuta instalar.bat primero.
  pause
  exit /b 1
)
echo Cierra el servidor y haz copia de runtime antes de continuar.
echo Utiliza esta herramienta solo si todos los chats antiguos son de la misma persona.
".venv\Scripts\python.exe" auth.py adopt
pause
