$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$python = '.\.venv\Scripts\python.exe'
if (-not (Test-Path $python)) { throw 'Ejecuta instalar.bat primero.' }
if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) { throw 'Instala Ollama desde https://ollama.com/download/windows y abre otra terminal.' }
$url = if ($env:OLLAMA_URL) { $env:OLLAMA_URL.TrimEnd('/') } else { 'http://localhost:11434' }
$model = if ($env:VISION_MODEL) { $env:VISION_MODEL } else { 'qwen2.5vl:3b' }
try { $version = Invoke-RestMethod "$url/api/version" -TimeoutSec 5 } catch {
 if ($url -ne 'http://localhost:11434') { throw 'No responde el servidor Ollama configurado.' }
 Start-Process ollama -ArgumentList 'serve'
 for ($i=0; $i -lt 15; $i++) {
  Start-Sleep -Seconds 2
  try { $version = Invoke-RestMethod "$url/api/version" -TimeoutSec 3; break } catch {}
 }
}
if (-not $version) { throw 'No responde Ollama. Abre la aplicacion y vuelve a intentarlo.' }
Write-Host "Ollama: $($version.version)"
if ($model -like 'qwen2.5vl*' -and [version]($version.version.Split('-')[0]) -lt [version]'0.7.0') { throw 'Actualiza Ollama desde https://ollama.com/download/windows (Qwen2.5-VL requiere 0.7.0 o posterior).' }
$tags = Invoke-RestMethod "$url/api/tags" -TimeoutSec 10
if ($model -notin @($tags.models.name)) {
 Write-Host "Descargando modelo visual $model..."
 $env:OLLAMA_HOST = $url
 & ollama pull $model
 if ($LASTEXITCODE -ne 0) { throw 'No se pudo descargar el modelo visual.' }
}
& $python probar_imagen.py
if ($LASTEXITCODE -ne 0) { throw 'La prueba real de imagen no ha terminado correctamente.' }
Write-Host 'Prueba terminada. Abre iniciar.bat para utilizar HelpDeskIA.'
