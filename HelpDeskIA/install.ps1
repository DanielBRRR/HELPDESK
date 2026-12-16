$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
function Run($exe, $arguments) { & $exe @arguments; if ($LASTEXITCODE -ne 0) { throw "Error ejecutando $exe $arguments" } }
$python = '.\.venv\Scripts\python.exe'
if (-not (Test-Path $python)) {
  if (Get-Command py -ErrorAction SilentlyContinue) { Run py @('-3','-m','venv','.venv') }
  elseif (Get-Command python -ErrorAction SilentlyContinue) { Run python @('-m','venv','.venv') }
  else { throw 'Instala Python 3.11 a 3.14 de 64 bits, marca Add to PATH y abre otra terminal.' }
}
Run $python @('-c','import sys,struct; assert (3,11)<=sys.version_info[:2]<=(3,14) and struct.calcsize(chr(80))==8')
Run $python @('-m','pip','install','--upgrade','pip')
Run $python @('-m','pip','install','--only-binary=:all:','-r','requirements.txt')
Run docker @('info','--format','{{.ServerVersion}}')
Run docker @('compose','up','-d')
$ready = $false
for ($i=0; $i -lt 45; $i++) {
  try { Invoke-RestMethod 'http://localhost:6333/readyz' -TimeoutSec 2 | Out-Null; $ready=$true; break } catch { Start-Sleep -Seconds 2 }
}
if (-not $ready) { throw 'Qdrant no responde. Revisa Docker Desktop y el puerto 6333.' }
if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) { throw 'Instala Ollama: winget install --id Ollama.Ollama -e. Cierra y abre PowerShell.' }
try { Invoke-RestMethod 'http://localhost:11434/api/tags' -TimeoutSec 3 | Out-Null } catch { Start-Process ollama -ArgumentList 'serve'; Start-Sleep -Seconds 5; Invoke-RestMethod 'http://localhost:11434/api/tags' -TimeoutSec 5 | Out-Null }
Run ollama @('pull','nomic-embed-text')
Run ollama @('pull','qwen2.5:3b')
Run ollama @('pull','qwen2.5vl:3b')
Run $python @('data_source.py')
Run $python @('knowledge_source.py')
Run $python @('train.py')
Run $python @('train_escalation.py')
Run $python @('agent.py','index')
Run $python @('-m','unittest','-v','tests','tests_chat','tests_auth')
Write-Host 'Instalacion completada. Ejecuta iniciar.bat.'
