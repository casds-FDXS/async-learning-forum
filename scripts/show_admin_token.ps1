$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$EnvPath = Join-Path $Root "backend\.env"
if (-not (Test-Path $EnvPath)) {
    throw "backend/.env was not found. Copy backend/.env.example and set a strong ADMIN_ACCESS_TOKEN first."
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
Write-Host "Admin token is configured (length: $($Token.Length))."
