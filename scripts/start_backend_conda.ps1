param(
    [string]$EnvName = "ai_forum",
    [string]$EnvPrefix = "",
    [string]$BindHost = "127.0.0.1",
    [int]$Port = 8080
)

$ErrorActionPreference = "Stop"
. "$PSScriptRoot\_conda_common.ps1"
. "$PSScriptRoot\_network_common.ps1"
$CondaCommand = Get-CondaCommand
$Root = Split-Path -Parent $PSScriptRoot
$Target = Get-ProjectCondaTarget -Root $Root -EnvName $EnvName -EnvPrefix $EnvPrefix
Set-Location -LiteralPath $Root

Write-Host "Project root: $Root"
Write-Host "Conda command: $CondaCommand"
Write-Host "Conda target: $(Format-CondaTarget $Target)"
Write-Host "Running Django migrate..."
Invoke-CondaPython -CondaCommand $CondaCommand -Target $Target -PythonArgs @("backend/manage.py", "migrate")

Write-LanAccessHint -BackendPort $Port
Write-Host "Starting backend on $($BindHost):$Port ..."
Invoke-CondaPython -CondaCommand $CondaCommand -Target $Target -PythonArgs @("backend/manage.py", "runserver", "$($BindHost):$Port", "--noreload")
