# Script de inicializacao do backend local.
# Ele tenta usar primeiro a virtualenv local e cai para o Python do sistema quando necessario.
param(
  [string]$Host = "127.0.0.1",
  [int]$Port = 8000
)

$projectRoot = Split-Path -Parent $PSScriptRoot
$venvPython = Join-Path $projectRoot ".venv\Scripts\python.exe"

# Preferimos a virtualenv do projeto para manter dependencias isoladas.
if (Test-Path $venvPython) {
  $python = $venvPython
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
  $python = "python"
} else {
  Write-Error "Python nao encontrado. Instale o Python 3.11+ ou crie uma .venv local antes de iniciar o backend."
  exit 1
}

# A execucao parte sempre da raiz do projeto para manter caminhos relativos coerentes.
Push-Location $projectRoot
try {
  & $python -m uvicorn backend.app.main:app --host $Host --port $Port --reload
} finally {
  Pop-Location
}
