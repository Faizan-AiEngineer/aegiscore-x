param([ValidateSet('install','build','check','test','lint','audit')][string]$Action='build')
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$frontend=Join-Path $root 'frontend/react'
$runtime=Join-Path $root '.runtime/phase3'
[void][IO.Directory]::CreateDirectory($runtime)
$tempBefore=$env:TEMP
$tmpBefore=$env:TMP
$cacheBefore=$env:npm_config_cache
try {
    $env:TEMP=$runtime
    $env:TMP=$runtime
    $env:npm_config_cache=Join-Path $runtime 'npm-cache'
    $argsList=switch($Action) {
        'install' { @('ci') }
        'audit' { @('audit') }
        'test' { @('test') }
        default { @('run',$Action) }
    }
    $npm=Get-Command npm.cmd -ErrorAction SilentlyContinue
    if($npm) {
        & $npm.Source --prefix $frontend @argsList
    } else {
        $portable=Join-Path $runtime 'package/bin/npm-cli.js'
        if(-not (Test-Path -LiteralPath $portable)){throw 'Install npm or unpack its pinned tarball into .runtime/phase3.'}
        node $portable --prefix $frontend @argsList
    }
    if($LASTEXITCODE -ne 0){throw "Frontend command exited with status $LASTEXITCODE."}
} finally {
    $env:TEMP=$tempBefore
    $env:TMP=$tmpBefore
    $env:npm_config_cache=$cacheBefore
}

