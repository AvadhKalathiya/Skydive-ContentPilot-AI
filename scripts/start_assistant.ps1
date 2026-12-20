param(
    [switch]$Minimized
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$PythonW = Join-Path $Root "backend\.venv\Scripts\pythonw.exe"
$PythonExe = Join-Path $Root "backend\.venv\Scripts\python.exe"
$Target = if (Test-Path $PythonW) { $PythonW } else { $PythonExe }

$ArgsList = @("-m", "desktop.floating_assistant")
if ($Minimized) {
    $ArgsList += "--minimized"
}

Write-Host "Launching Skydive ContentPilot AI Floating Desktop Assistant..." -ForegroundColor Cyan
Start-Process -FilePath $Target -ArgumentList $ArgsList -WorkingDirectory $Root
