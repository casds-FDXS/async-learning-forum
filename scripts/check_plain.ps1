param(
    [string]$PythonCommand = "python"
)

$ErrorActionPreference = "Stop"
. "$PSScriptRoot\_plain_common.ps1"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $Root
$PythonPath = Get-ProjectVenvPython -Root $Root -PythonCommand $PythonCommand

Write-Host "Project root: $Root"
Write-Host "Virtualenv python: $PythonPath"
Write-Host "Installing backend dependencies if needed..."
Install-BackendRequirements -PythonPath $PythonPath -Root $Root

Write-Host "`n[1/4] Django check"
Invoke-CheckedCommand -FilePath $PythonPath -Arguments @("backend/manage.py", "check")

Write-Host "`n[2/4] Python compileall"
Invoke-CheckedCommand -FilePath $PythonPath -Arguments @("-m", "compileall", "backend")

Write-Host "`n[3/4] Django tests"
Invoke-CheckedCommand -FilePath $PythonPath -Arguments @("backend/manage.py", "test", "forum_api", "-v", "2")

Write-Host "`n[4/4] Frontend JS syntax"
$NodeCommand = Get-Command node -ErrorAction SilentlyContinue
if ($null -eq $NodeCommand) {
    Write-Host "Node.js not found. Skipped frontend JS syntax check."
}
if ($null -ne $NodeCommand) {
    Invoke-CheckedCommand -FilePath "node" -Arguments @("--check", "Tzy1234/assets/js/config.js")
    Invoke-CheckedCommand -FilePath "node" -Arguments @("--check", "Tzy1234/assets/js/api.js")
    Invoke-CheckedCommand -FilePath "node" -Arguments @("--check", "Tzy1234/assets/js/common.js")
    Invoke-CheckedCommand -FilePath "node" -Arguments @("--check", "Tzy1234/assets/js/index.js")
    Invoke-CheckedCommand -FilePath "node" -Arguments @("--check", "Tzy1234/assets/js/boards.js")
    Invoke-CheckedCommand -FilePath "node" -Arguments @("--check", "Tzy1234/assets/js/board.js")
    Invoke-CheckedCommand -FilePath "node" -Arguments @("--check", "Tzy1234/assets/js/create.js")
    Invoke-CheckedCommand -FilePath "node" -Arguments @("--check", "Tzy1234/assets/js/post.js")
    Invoke-CheckedCommand -FilePath "node" -Arguments @("--check", "Tzy1234/assets/js/admin.js")
    Invoke-CheckedCommand -FilePath "node" -Arguments @("--check", "Tzy1234/assets/js/mock.js")
}

Write-Host "`nPlain Python check finished."
