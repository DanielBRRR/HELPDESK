@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo No existe el entorno virtual. Ejecuta instalar.bat primero.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" train_escalation.py
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m unittest -v tests tests_chat tests_auth
if errorlevel 1 goto failed
echo Actualizacion completada. Ejecuta iniciar.bat.
pause
exit /b 0
:failed
echo Error al actualizar. Revisa el mensaje anterior.
pause
exit /b 1
