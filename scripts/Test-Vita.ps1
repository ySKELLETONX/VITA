<#
  Compila e roda toda a verificacao automatica do servidor, sem o jogo: C++ com -Werror, CTest,
  smoke dos gamemodes, conformidade do protocolo, gamemodes, SQLite e cliente de diagnostico.
  Nao toca em artifacts\server\vita-server.env nem em vita.db.
#>
param([switch]$NoBuild)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\Vita-Common.ps1"
Assert-VitaCommand 'node', 'dotnet', 'ctest'
$V = Split-Path $PSScriptRoot -Parent
$stage = "$V\out-local\stage"
if (-not $NoBuild) { & "$PSScriptRoot\Build-VitaServer.ps1" }

function Invoke-Checked([string]$Program, [string[]]$Arguments) {
    & $Program @Arguments | Out-Host
    if ($LASTEXITCODE -ne 0) { throw "$Program terminou com $LASTEXITCODE" }
}

$node = (Get-Command node).Source
$dotnet = (Get-Command dotnet).Source
Invoke-Checked 'ctest' @('--test-dir', "$V\out-local\build", '--output-on-failure')
Invoke-Checked "$stage\vita-scripting-smoke.exe" @($node, "$stage\gamemodes\js\runner.mjs", "$stage\gamemodes\js\arena.mjs",
    $dotnet, "$stage\gamemodes\csharp\Runner\Runner.dll", "$stage\gamemodes\csharp\PrivateLobby\PrivateLobby.dll",
    "$stage\gamemodes\js\storage-fixture.mjs", "$stage\fixtures\async-fixture\CSharpAsyncFixture.dll")
$old = @{}
foreach ($name in 'VITA_SERVER', 'VITA_CLIENT', 'VITA_STAGE') { $old[$name] = [Environment]::GetEnvironmentVariable($name) }
try {
    $env:VITA_SERVER = "$stage\vita-server.exe"; $env:VITA_CLIENT = "$stage\vita-diagnostic-client.exe"; $env:VITA_STAGE = $stage
    $files = Get-ChildItem "$V\tests\conformance\*.test.mjs", "$V\tests\gamemodes\*.test.mjs", "$V\tests\storage\*.test.mjs" | ForEach-Object FullName
    Invoke-Checked 'node' (@('--test', '--test-concurrency=1') + $files)
    Invoke-Checked 'node' @("$V\clients\diagnostic\smoke.js", "$stage\vita-server.exe")
} finally {
    foreach ($name in $old.Keys) { [Environment]::SetEnvironmentVariable($name, $old[$name]) }
}
Write-Host 'Tudo aprovado.'
