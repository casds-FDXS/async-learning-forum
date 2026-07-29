function Get-CondaCommand {
    $Candidates = @(
        "$env:USERPROFILE\anaconda3\condabin\conda.bat",
        "$env:USERPROFILE\anaconda3\Library\bin\conda.bat",
        "$env:USERPROFILE\miniconda3\condabin\conda.bat",
        "$env:USERPROFILE\miniconda3\Library\bin\conda.bat"
    )
    foreach ($Candidate in $Candidates) {
        if (Test-Path $Candidate) {
            return $Candidate
        }
    }
    return "conda"
}

function Get-ProjectCondaTarget {
    param(
        [string]$Root,
        [string]$EnvName = "ai_forum",
        [string]$EnvPrefix = ""
    )

    if ($EnvPrefix -and (Test-Path (Join-Path $EnvPrefix "python.exe"))) {
        return @{ Mode = "prefix"; Value = $EnvPrefix }
    }

    $ProjectEnv = Join-Path $Root ".conda_ai_forum"
    if (Test-Path (Join-Path $ProjectEnv "python.exe")) {
        return @{ Mode = "prefix"; Value = $ProjectEnv }
    }

    return @{ Mode = "name"; Value = $EnvName }
}

function Invoke-CondaPython {
    param(
        [string]$CondaCommand,
        [hashtable]$Target,
        [string[]]$PythonArgs
    )

    $env:CONDA_NO_PLUGINS = "true"
    if ($Target.Mode -eq "prefix") {
        & $CondaCommand run --no-capture-output -p $Target.Value python @PythonArgs
    }
    else {
        & $CondaCommand run --no-capture-output -n $Target.Value python @PythonArgs
    }
}

function Format-CondaTarget {
    param([hashtable]$Target)
    if ($Target.Mode -eq "prefix") {
        return "prefix: $($Target.Value)"
    }
    return "name: $($Target.Value)"
}
