param([switch]$Initialize,[switch]$ExperimentalEvidence,[string]$ModelUrl)
$ErrorActionPreference = 'Stop'
$previousDatabaseUrl = $env:AEGIS_DATABASE_URL
$previousTemp = $env:TEMP
$previousTmp = $env:TMP
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    $runtime = (Resolve-Path '.runtime/phase2').Path
    $env:TEMP = $runtime
    $env:TMP = $runtime
    $env:AEGIS_DATABASE_URL = (Get-Content -LiteralPath (Join-Path $runtime 'postgres-access.json') -Raw | ConvertFrom-Json).dsn
    $mode = if ($Initialize) { 'init' } else { 'serve' }
    $options=@()
    if($ExperimentalEvidence){$options+=@('--experimental-evidence')}
    if($ModelUrl){$options+=@('--model-url',$ModelUrl)}
    & .\.venv\Scripts\python.exe -m aegiscore $mode --directory .runtime/phase2/interactive @options
    if ($LASTEXITCODE -ne 0) { throw "AegisCore exited with status $LASTEXITCODE" }
} finally {
    $env:AEGIS_DATABASE_URL = $previousDatabaseUrl
    $env:TEMP = $previousTemp
    $env:TMP = $previousTmp
    Pop-Location
}

