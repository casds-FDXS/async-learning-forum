param(
    [string]$EnvName = "ai_forum",
    [string]$EnvPrefix = ""
)

$ErrorActionPreference = "Stop"
. "$PSScriptRoot\_conda_common.ps1"
$CondaCommand = Get-CondaCommand
$Root = Split-Path -Parent $PSScriptRoot
$Target = Get-ProjectCondaTarget -Root $Root -EnvName $EnvName -EnvPrefix $EnvPrefix
Set-Location -LiteralPath $Root

Write-Host "Project root: $Root"
Write-Host "Conda command: $CondaCommand"
Write-Host "Conda target: $(Format-CondaTarget $Target)"

Write-Host "`n[0/4] Python executable"
Invoke-CondaPython -CondaCommand $CondaCommand -Target $Target -PythonArgs @("-c", "import sys; print(sys.executable)")

Write-Host "`n[1/4] Django check"
Invoke-CondaPython -CondaCommand $CondaCommand -Target $Target -PythonArgs @("backend/manage.py", "check")

Write-Host "`n[2/4] Python compileall"
Invoke-CondaPython -CondaCommand $CondaCommand -Target $Target -PythonArgs @("-m", "compileall", "backend")

Write-Host "`n[3/4] Django tests"
Invoke-CondaPython -CondaCommand $CondaCommand -Target $Target -PythonArgs @("backend/manage.py", "test", "forum_api", "-v", "2")

Write-Host "`n[4/4] Frontend JS syntax"
$NodeCommand = Get-Command node -ErrorAction SilentlyContinue
if ($null -eq $NodeCommand) {
    Write-Host "Node.js not found. Skipped frontend JS syntax check."
}
if ($null -ne $NodeCommand) {
    & node --check "Tzy1234/assets/js/config.js"
    & node --check "Tzy1234/assets/js/api.js"
    & node --check "Tzy1234/assets/js/common.js"
    & node --check "Tzy1234/assets/js/index.js"
    & node --check "Tzy1234/assets/js/boards.js"
    & node --check "Tzy1234/assets/js/board.js"
    & node --check "Tzy1234/assets/js/create.js"
    & node --check "Tzy1234/assets/js/post.js"
    & node --check "Tzy1234/assets/js/admin.js"
    & node --check "Tzy1234/assets/js/mock.js"
}

Write-Host "`nCheck finished."
