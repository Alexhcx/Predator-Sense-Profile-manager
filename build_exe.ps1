# Compila o PredatorSense Profile Manager em um executável único (.exe) para Windows
$ErrorActionPreference = "Stop"

$venvPython = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $venvPython)) {
    Write-Error "Ambiente virtual não encontrado em .venv. Crie com: python -m venv .venv; .\.venv\Scripts\pip install -r requirements.txt"
}

Write-Host "Verificando PyInstaller..." -ForegroundColor Cyan
& $venvPython -m pip show pyinstaller *> $null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Instalando PyInstaller..." -ForegroundColor Yellow
    & $venvPython -m pip install pyinstaller
}

$iconPath = Join-Path $PSScriptRoot "predator_manager\assets\app_icon.ico"
$assetsDir = Join-Path $PSScriptRoot "predator_manager\assets"

Write-Host "Compilando PredatorProfileManager.exe..." -ForegroundColor Cyan
& $venvPython -m PyInstaller `
    --noconfirm `
    --onefile `
    --windowed `
    --name "PredatorProfileManager" `
    --icon $iconPath `
    --add-data "$assetsDir;predator_manager\assets" `
    --exclude-module PySide6.QtWebEngine `
    --exclude-module PySide6.QtWebEngineCore `
    --exclude-module PySide6.QtWebEngineWidgets `
    --exclude-module PySide6.QtPdf `
    --exclude-module PySide6.Qt3DCore `
    --exclude-module PySide6.QtQuick `
    --exclude-module PySide6.QtQml `
    (Join-Path $PSScriptRoot "main.py")

if ($LASTEXITCODE -eq 0) {
    Write-Host "`nConcluído! Executável gerado em:" -ForegroundColor Green
    Write-Host (Join-Path $PSScriptRoot "dist\PredatorProfileManager.exe") -ForegroundColor White
}
