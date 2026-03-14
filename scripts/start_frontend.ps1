# Script de inicializacao do frontend local com Vite.
$projectRoot = Split-Path -Parent $PSScriptRoot
$frontendDir = Join-Path $projectRoot "frontend"

# O frontend depende do npm local para instalar e executar o ambiente React.
if (-not (Get-Command npm.cmd -ErrorAction SilentlyContinue)) {
  Write-Error "npm nao encontrado. Instale o Node.js 20+ antes de iniciar o frontend."
  exit 1
}

# Rodamos dentro da pasta frontend para que o Vite encontre package.json e tsconfig.
Push-Location $frontendDir
try {
  & npm.cmd run dev
} finally {
  Pop-Location
}
