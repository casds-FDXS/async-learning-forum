$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$EnvPath = Join-Path $Root "backend\.env"
$ExamplePath = Join-Path $Root "backend\.env.example"

if (-not (Test-Path $EnvPath)) {
    if (Test-Path $ExamplePath) {
        Copy-Item -LiteralPath $ExamplePath -Destination $EnvPath
        Write-Host "backend/.env did not exist, copied from backend/.env.example."
    }
    else {
        throw "backend/.env and backend/.env.example were not found."
    }
}

$Line = Get-Content -LiteralPath $EnvPath | Where-Object { $_ -match '^\s*ADMIN_ACCESS_TOKEN\s*=' } | Select-Object -First 1
if (-not $Line) {
    throw "ADMIN_ACCESS_TOKEN was not found in backend/.env."
}

$Token = ($Line -split '=', 2)[1].Trim().Trim('"').Trim("'")
if (-not $Token) {
    throw "ADMIN_ACCESS_TOKEN is empty in backend/.env."
}

Write-Host "Admin page: http://127.0.0.1:5500/admin.html"
Write-Host "Admin token: $Token"
