$ErrorActionPreference = "Stop"
$Root = (Resolve-Path (Join-Path $PSScriptRoot ".."))
$Engine = Join-Path $Root "engine"
$Helper = Join-Path $PSScriptRoot "imgtopdf-helper.exe"
$Version = (Get-Content (Join-Path $Root "VERSION") -Raw).Trim()

Write-Host "Building the shared Go engine..."
Push-Location $Engine
try {
    $env:GOOS = "windows"
    $env:GOARCH = "amd64"
    $env:CGO_ENABLED = "0"
    go build -trimpath -ldflags="-s -w -X main.AppVersion=$Version" -o $Helper .
} finally { Pop-Location }

Write-Host "Building ImageToSecurePDF.exe..."
Push-Location $Root
try {
    python -m pip install -r windows/requirements.txt
    python -m PyInstaller --noconfirm --clean windows/ImageToSecurePDF.spec
} finally { Pop-Location }
Write-Host "Output: $Root\dist\ImageToSecurePDF.exe"
