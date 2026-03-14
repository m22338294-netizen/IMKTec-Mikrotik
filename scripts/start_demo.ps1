# Script utilitario para abrir backend e frontend em janelas separadas.
$backendScript = Join-Path $PSScriptRoot "start_backend.ps1"
$frontendScript = Join-Path $PSScriptRoot "start_frontend.ps1"

# Cada processo abre em uma janela PowerShell propria para facilitar a observacao dos logs.
Start-Process powershell -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-File", "`"$backendScript`""
Start-Process powershell -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-File", "`"$frontendScript`""

Write-Host "Backend previsto em http://127.0.0.1:8000"
Write-Host "Frontend previsto em http://127.0.0.1:5173"
Write-Host "Use o dataset 'Escritorio com falhas' para demonstracao completa."
