param(
    [string]$EnvName = "ai_forum",
    [string]$EnvPrefix = ""
)

$ErrorActionPreference = "Stop"
& "$PSScriptRoot\check_conda.ps1" -EnvName $EnvName -EnvPrefix $EnvPrefix
