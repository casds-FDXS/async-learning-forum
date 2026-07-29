function Invoke-CheckedCommand {
    param(
        [Parameter(Mandatory = $true)][string]$FilePath,
        [Parameter(Mandatory = $true)][string[]]$Arguments
    )

    & $FilePath @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Command failed: $FilePath $($Arguments -join ' ')"
    }
}

function Get-BasePythonCommand {
    param([string]$PythonCommand = "python")

    $Command = Get-Command $PythonCommand -ErrorAction SilentlyContinue
    if ($null -ne $Command) {
        return $Command.Source
    }

    $PyLauncher = Get-Command py -ErrorAction SilentlyContinue
    if ($null -ne $PyLauncher) {
        return $PyLauncher.Source
    }

    throw "未找到 Python。请先安装 Python 3.10+，或改用 Anaconda 启动脚本。"
}

function Get-ProjectVenvPython {
    param(
        [string]$Root,
        [string]$PythonCommand = "python"
    )

    $VenvDir = Join-Path $Root ".venv"
    $VenvPython = Join-Path $VenvDir "Scripts\python.exe"
    if (-not (Test-Path $VenvPython)) {
        $BasePython = Get-BasePythonCommand -PythonCommand $PythonCommand
        Write-Host "Creating local virtual environment: $VenvDir"
        if ((Split-Path -Leaf $BasePython) -eq "py.exe") {
            Invoke-CheckedCommand -FilePath $BasePython -Arguments @("-3", "-m", "venv", $VenvDir)
        }
        else {
            Invoke-CheckedCommand -FilePath $BasePython -Arguments @("-m", "venv", $VenvDir)
        }
    }
    return $VenvPython
}

function Install-BackendRequirements {
    param(
        [string]$PythonPath,
        [string]$Root
    )

    $Requirements = Join-Path $Root "backend\requirements.txt"
    Invoke-CheckedCommand -FilePath $PythonPath -Arguments @("-m", "pip", "install", "-r", $Requirements)
}
