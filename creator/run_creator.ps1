# EMDS World - GMAO Factory & Creator PowerShell Launcher
Write-Host "=================================================================" -ForegroundColor Cyan
Write-Host "  Starting EMDS GMAO Factory & Multi-Tenant Creator Platform     " -ForegroundColor Cyan
Write-Host "=================================================================" -ForegroundColor Cyan

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$projectRoot = Split-Path -Parent $scriptDir
Set-Location $projectRoot

$venvPython = Join-Path $projectRoot ".venv\Scripts\python.exe"
$pythonCmd = if (Test-Path $venvPython) { $venvPython } else { "python" }

Write-Host "Opening Creator Dashboard at: http://localhost:8080" -ForegroundColor Green
Start-Process "http://localhost:8080"

& $pythonCmd -m uvicorn creator.creator_app:app --host 0.0.0.0 --port 8080 --reload

