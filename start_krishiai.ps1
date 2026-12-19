# One-command launcher for KrishiAI Backend & Frontend
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path

if (-not (Test-Path "$Root\.env")) {
    Write-Host "No .env found; starting backend with USE_MONGOMOCK=true (in-memory demo DB)." -ForegroundColor Yellow
    $env:USE_MONGOMOCK = "true"
}
$env:FLASK_ENV = "production"

Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$Root'; python backend/app.py"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$Root\frontend'; npm run dev"

Write-Host "KrishiAI starting -> Frontend: http://localhost:5173 | Backend: http://127.0.0.1:5000" -ForegroundColor Green
