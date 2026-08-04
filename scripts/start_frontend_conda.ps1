param(
    [string]$EnvName = "ai_forum",
    [string]$EnvPrefix = "",
    [string]$BindHost = "127.0.0.1",
    [int]$Port = 5500,
    [string]$BackendApiBase = "http://127.0.0.1:8080/api"
)

$ErrorActionPreference = "Stop"
. "$PSScriptRoot\_conda_common.ps1"
. "$PSScriptRoot\_network_common.ps1"
$CondaCommand = Get-CondaCommand
$Root = Split-Path -Parent $PSScriptRoot
$Target = Get-ProjectCondaTarget -Root $Root -EnvName $EnvName -EnvPrefix $EnvPrefix
$FrontendDir = Join-Path $Root "Tzy1234"
$LanServer = Join-Path $Root "scripts\frontend_lan_server.py"
Set-Location -LiteralPath $FrontendDir

Write-Host "Frontend dir: $FrontendDir"
Write-Host "Conda command: $CondaCommand"
Write-Host "Conda target: $(Format-CondaTarget $Target)"
Write-LanAccessHint -FrontendPort $Port
Write-Host "Starting frontend on $($BindHost):$Port ..."
Invoke-CondaPython -CondaCommand $CondaCommand -Target $Target -PythonArgs @($LanServer, "--port", "$Port", "--bind", $BindHost, "--directory", $FrontendDir, "--backend-api-base", $BackendApiBase)
