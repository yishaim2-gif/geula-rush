$ErrorActionPreference = "Stop"

Write-Host "========================================================" -ForegroundColor Yellow
Write-Host "  Geula Rush: Erev Shabbat - PowerShell EXE Builder" -ForegroundColor Yellow
Write-Host "========================================================" -ForegroundColor Yellow

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "[1/3] Creating virtual environment (.venv)..." -ForegroundColor Cyan
    python -m venv .venv
}

Write-Host "[2/3] Installing requirements (Pygame + PyInstaller)..." -ForegroundColor Cyan
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

Write-Host "[3/3] Building dist\GeulaRush.exe..." -ForegroundColor Cyan
.\.venv\Scripts\python.exe -m PyInstaller `
    --noconfirm `
    --clean `
    --onefile `
    --windowed `
    --name "GeulaRush" `
    --paths "." `
    --collect-submodules src `
    main.py

Write-Host "`nDONE! Run or share: dist\GeulaRush.exe" -ForegroundColor Green
