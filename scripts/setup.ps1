$ErrorActionPreference = 'Stop'
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    $runtime = Join-Path (Get-Location) '.runtime'
    $temp = Join-Path $runtime 'tmp'
    [void][IO.Directory]::CreateDirectory($temp)
    $env:TEMP = $temp
    $env:TMP = $temp
    $env:PIP_CACHE_DIR = Join-Path $runtime 'pip-cache'
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Could not create the local Python environment.' }
    & .\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
    if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }
    & .\.venv\Scripts\python.exe -m aegiscore init --sqlite
    if ($LASTEXITCODE -ne 0) { throw 'Workspace initialization failed.' }
} finally {
    Pop-Location
}

