$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

Write-Host "=== Skydive ContentPilot AI — Local Setup ===" -ForegroundColor Cyan

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Created .env from .env.example"
}

foreach ($dir in @("data", "data\database", "data\workspaces", "data\temp", "data\backups", "data\logs")) {
    if (-not (Test-Path $dir)) {
        New-Item -ItemType Directory -Path $dir -Force | Out-Null
    }
}

if (-not (Test-Path "backend\.venv\Scripts\python.exe")) {
    Write-Host "Creating Python virtual environment..."
    python -m venv --system-site-packages backend\.venv
}

Write-Host "Installing backend dependencies..."
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt

Write-Host "Applying SQLite Alembic migrations..."
Push-Location backend
.\.venv\Scripts\python.exe -m alembic upgrade head
Pop-Location

Write-Host "Installing frontend dependencies & building Next.js..."
Push-Location frontend
npm install
npm run build
Pop-Location

Write-Host "Running system preflight checks..."
.\backend\.venv\Scripts\python.exe scripts\doctor.py
Write-Host "Setup complete. Run .\scripts\start.ps1 to launch." -ForegroundColor Green
