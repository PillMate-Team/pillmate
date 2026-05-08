$ErrorActionPreference = "Stop"

function Setup-BackendVenv {
    param(
        [Parameter(Mandatory = $true)]
        [string] $ProjectPath
    )

    $venvPath = Join-Path $ProjectPath ".venv"
    $pythonPath = Join-Path $venvPath "Scripts\python.exe"
    $requirementsPath = Join-Path $ProjectPath "requirements.txt"

    if (-not (Test-Path $requirementsPath)) {
        throw "requirements.txt not found: $requirementsPath"
    }

    if (-not (Test-Path $pythonPath)) {
        Write-Host "Creating venv: $ProjectPath" -ForegroundColor Cyan
        python -m venv $venvPath
    }
    else {
        Write-Host "Using existing venv: $ProjectPath" -ForegroundColor DarkCyan
    }

    Write-Host "Upgrading pip: $ProjectPath" -ForegroundColor Cyan
    & $pythonPath -m pip install --upgrade pip

    Write-Host "Installing requirements: $ProjectPath" -ForegroundColor Cyan
    & $pythonPath -m pip install -r $requirementsPath

    Write-Host "Done: $ProjectPath" -ForegroundColor Green
}

$rootPath = Split-Path -Parent $MyInvocation.MyCommand.Path

Setup-BackendVenv -ProjectPath (Join-Path $rootPath "backend-core")
Setup-BackendVenv -ProjectPath (Join-Path $rootPath "backend-ai")

Write-Host ""
Write-Host "All backend virtual environments are ready." -ForegroundColor Green
Write-Host ""
Write-Host "Run backend-core:" -ForegroundColor Yellow
Write-Host "cd backend-core"
Write-Host ".\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000"
Write-Host ""
Write-Host "Run backend-ai:" -ForegroundColor Yellow
Write-Host "cd backend-ai"
Write-Host ".\.venv\Scripts\python.exe -m uvicorn main:app --reload --port 8001"
