$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$python='.\.venv\Scripts\python.exe'
if (-not (Test-Path $python)) { throw 'Ejecuta instalar.bat primero.' }
& $python auth.py setup
if ($LASTEXITCODE -ne 0) { throw 'No se pudo configurar la cuenta tecnica.' }
if (-not (Test-Path '.\results\escalation_model.joblib')) {
  & $python train_escalation.py
  if ($LASTEXITCODE -ne 0) { throw 'No se pudo entrenar el modelo de escalado.' }
}
docker compose up -d
if ($LASTEXITCODE -ne 0) { throw 'Abre Docker Desktop y comprueba el motor.' }
try { Invoke-RestMethod 'http://localhost:11434/api/tags' -TimeoutSec 3 | Out-Null } catch { Start-Process ollama -ArgumentList 'serve'; Start-Sleep -Seconds 5; Invoke-RestMethod 'http://localhost:11434/api/tags' -TimeoutSec 5 | Out-Null }
try { & $python -c 'import agent; agent.ensure_index()'; if ($LASTEXITCODE -ne 0) { Write-Warning 'No se pudo comprobar el indice. El agente puede dar orientacion general sin fuentes.' } } catch { Write-Warning 'Qdrant no disponible.' }
Write-Host 'Abre http://localhost:8080 en el navegador. No cierres esta ventana.'
& $python app.py
