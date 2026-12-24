param(
    [switch]$SkipFrontendBuild
)

$ErrorActionPreference = "Stop"

$root = Resolve-Path (Join-Path $PSScriptRoot "..")
$frontend = Join-Path $root "frontend"
$backend = Join-Path $root "backend"
$release = Join-Path $root "desktop-release"
$exeName = "EMDS World.exe"

if (-not $SkipFrontendBuild) {
    Push-Location $frontend
    try {
        npm run build
    }
    finally {
        Pop-Location
    }
}

Push-Location $backend
try {
    $pyInstallerCheck = python -m PyInstaller --version 2>$null
    if (-not $?) {
        python -m pip install pyinstaller
    }

    python -m PyInstaller `
        --noconfirm `
        --clean `
        --noconsole `
        --onefile `
        --name "EMDS World" `
        --collect-submodules app `
        --collect-submodules passlib.handlers `
        --add-data "$frontend\dist;frontend\dist" `
        desktop_launcher.py

    New-Item -ItemType Directory -Force -Path $release | Out-Null
    Copy-Item -Force (Join-Path $backend "dist\$exeName") (Join-Path $release $exeName)
}
finally {
    Pop-Location
}

Write-Host ""
Write-Host "Ready:"
Write-Host "  $release\$exeName"
Write-Host ""
Write-Host "Double-click this file to run the PC app."
