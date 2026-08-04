param(
    [string]$PythonCommand = "python",
    [string]$BindHost = "127.0.0.1",
    [int]$Port = 8080
)

$ErrorActionPreference = "Stop"
. "$PSScriptRoot\_plain_common.ps1"
. "$PSScriptRoot\_network_common.ps1"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $Root
$PythonPath = Get-ProjectVenvPython -Root $Root -PythonCommand $PythonCommand

Write-Host "Project root: $Root"
Write-Host "Virtualenv python: $PythonPath"
Write-Host "Installing backend dependencies if needed..."
Install-BackendRequirements -PythonPath $PythonPath -Root $Root

Write-Host "Running Django migrate..."
Invoke-CheckedCommand -FilePath $PythonPath -Arguments @("backend/manage.py", "migrate")

Write-LanAccessHint -BackendPort $Port
Write-Host "Starting backend on $($BindHost):$Port ..."
& $PythonPath backend/manage.py runserver "$($BindHost):$Port" --noreload
