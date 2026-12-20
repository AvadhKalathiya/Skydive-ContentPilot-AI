$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

Write-Host "Running preflight checks..." -ForegroundColor Cyan
.\backend\.venv\Scripts\python.exe scripts\doctor.py

Write-Host "Starting FastAPI backend on http://127.0.0.1:8000 ..." -ForegroundColor Cyan
$be = Start-Process -FilePath "$Root\backend\.venv\Scripts\python.exe" -ArgumentList "-m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000" -WorkingDirectory "$Root" -PassThru

Write-Host "Starting Next.js frontend on http://127.0.0.1:3000 ..." -ForegroundColor Cyan
$fe = Start-Process -FilePath "cmd.exe" -ArgumentList "/c npm run start" -WorkingDirectory "$Root\frontend" -PassThru

Write-Host "Skydive ContentPilot AI is running at http://127.0.0.1:3000/dashboard" -ForegroundColor Green
Write-Host "Press Ctrl+C or close the spawned windows to stop."
Wait-Process -Id $be.Id, $fe.Id
