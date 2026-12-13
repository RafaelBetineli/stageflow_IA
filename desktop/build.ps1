[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$environment = Join-Path $PSScriptRoot ".venv"
$python = Join-Path $environment "Scripts/python.exe"

function Assert-Succeeded {
    param([string]$Step)
    if ($LASTEXITCODE -ne 0) { throw "$Step falhou (código $LASTEXITCODE)." }
}

if (-not (Test-Path -LiteralPath $python)) {
    python -m venv $environment
    Assert-Succeeded "Criar ambiente Python"
}
& $python -m pip install -r (Join-Path $PSScriptRoot "requirements.txt")
Assert-Succeeded "Instalar dependências da versão desktop"

Push-Location (Join-Path $PSScriptRoot "ui")
try {
    npm.cmd ci
    Assert-Succeeded "Instalar dependências da interface"
    npm.cmd run build
    Assert-Succeeded "Compilar a interface"
} finally {
    Pop-Location
}

& $python -c "import docx, lxml.etree, holidays, webview"
Assert-Succeeded "Verificar dependências nativas"
Push-Location $root
try {
    & $python -m PyInstaller --noconfirm --onefile --windowed --name StageFlow `
        --paths src --icon (Join-Path $PSScriptRoot "stageflow.ico") --collect-all holidays --collect-all webview --collect-all pythonnet `
        --add-data ((Join-Path $PSScriptRoot "ui/dist") + ":ui") --add-data ((Join-Path $root "templates") + ":templates") `
        --specpath output/desktop-build --workpath output/desktop-build/work `
        --distpath output/desktop desktop/launch.py
    Assert-Succeeded "Empacotar o StageFlow"
} finally {
    Pop-Location
}
Write-Host "Executável: $root\output\desktop\StageFlow.exe"
