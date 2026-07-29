param(
    [string]$EnvName = "ai_forum",
    [string]$EnvPrefix = ""
)

$ErrorActionPreference = "Stop"
& "$PSScriptRoot\start_frontend_conda.ps1" -EnvName $EnvName -EnvPrefix $EnvPrefix
