param(
    [string]$PythonCommand = "python",
    [string]$BindHost = "127.0.0.1",
    [int]$Port = 5500,
    [string]$BackendApiBase = "http://127.0.0.1:8080/api"
)

$ErrorActionPreference = "Stop"
. "$PSScriptRoot\_plain_common.ps1"
. "$PSScriptRoot\_network_common.ps1"
$Root = Split-Path -Parent $PSScriptRoot
$FrontendDir = Join-Path $Root "Tzy1234"
$LanServer = Join-Path $Root "scripts\frontend_lan_server.py"
$PythonPath = Get-ProjectVenvPython -Root $Root -PythonCommand $PythonCommand
Set-Location -LiteralPath $FrontendDir

Write-Host "Frontend dir: $FrontendDir"
Write-Host "Virtualenv python: $PythonPath"
Write-LanAccessHint -FrontendPort $Port
Write-Host "Starting frontend on $($BindHost):$Port ..."
& $PythonPath $LanServer --port $Port --bind $BindHost --directory $FrontendDir --backend-api-base $BackendApiBase
