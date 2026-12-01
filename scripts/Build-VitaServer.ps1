<#
  Compila o servidor VITA para Windows e monta a pasta pronta para uso:

    artifacts\server\vita-server.exe      servidor C++ (SQLite embutido, sem DLLs)
    artifacts\server\vita-directory.exe   lista de servidores (so quem hospeda a lista)
    artifacts\server\vita-tls.exe         TLS na frente do servidor (wss://), opcional
    artifacts\server\gamemodes\           JavaScript (requer Node.js) e C# (requer .NET 8)

  Configuracao (vita-server.env) e banco (vita.db) dessa pasta nunca sao tocados.
  Requer MinGW-w64 (g++), CMake, Ninja, .NET SDK 8+ e Node.js 26+.
#>
param([switch]$NoDirectory)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\Vita-Common.ps1"
Assert-VitaCommand 'gcc', 'g++', 'cmake', 'ninja', 'dotnet'
if (-not $NoDirectory) { Assert-VitaCommand 'node' }
$V = Split-Path $PSScriptRoot -Parent
$build = "$V\out-local\build"
$stage = "$V\out-local\stage"
$out = "$V\artifacts\server"

function Invoke-Checked([string]$Program, [string[]]$Arguments) {
    & $Program @Arguments | Out-Host
    if ($LASTEXITCODE -ne 0) { throw "$Program terminou com $LASTEXITCODE" }
}

& "$PSScriptRoot\Get-VitaDeps.ps1"
Invoke-Checked 'cmake' @('-S', $V, '-B', $build, '-G', 'Ninja', '-DCMAKE_BUILD_TYPE=Release', '-DCMAKE_C_COMPILER=gcc', '-DCMAKE_CXX_COMPILER=g++')
Invoke-Checked 'cmake' @('--build', $build)

# Gamemodes e fixtures dos testes, publicados fora da arvore de codigo.
if (Test-Path $stage) { Remove-Item -Recurse -Force $stage }
New-Item -ItemType Directory -Force "$stage\gamemodes\js" | Out-Null
Copy-Item "$build\vita_server.exe" "$stage\vita-server.exe"
Copy-Item "$build\vita_diagnostic_client.exe" "$stage\vita-diagnostic-client.exe"
Copy-Item "$build\vita_scripting_smoke.exe" "$stage\vita-scripting-smoke.exe"
Copy-Item "$V\gamemodes\js\*" "$stage\gamemodes\js"
$projects = [ordered]@{
    "$V\gamemodes\csharp\Runner\Runner.csproj" = "$stage\gamemodes\csharp\Runner"
    "$V\gamemodes\csharp\PrivateLobby\PrivateLobby.csproj" = "$stage\gamemodes\csharp\PrivateLobby"
    "$V\gamemodes\csharp\Host\Host.csproj" = "$stage\gamemodes\csharp\Host"
    "$V\gamemodes\csharp\Sandbox\Sandbox.csproj" = "$stage\gamemodes\csharp\Sandbox"
    "$V\gamemodes\csharp\WorldDemo\WorldDemo.csproj" = "$stage\gamemodes\csharp\WorldDemo"
    "$V\gamemodes\csharp\Characters\Characters.csproj" = "$stage\gamemodes\csharp\Characters"
    "$V\gamemodes\csharp\NativesDemo\NativesDemo.csproj" = "$stage\gamemodes\csharp\NativesDemo"
    "$V\gamemodes\csharp\MenuDemo\MenuDemo.csproj" = "$stage\gamemodes\csharp\MenuDemo"
    "$V\gamemodes\csharp\HudDemo\HudDemo.csproj" = "$stage\gamemodes\csharp\HudDemo"
    "$V\gamemodes\csharp\WelcomeMotorcycle\WelcomeMotorcycle.csproj" = "$stage\gamemodes\csharp\WelcomeMotorcycle"
    "$V\tests\gamemodes\CSharpFixtures\CSharpFixtures.csproj" = "$stage\fixtures\fixture"
    "$V\tests\gamemodes\CSharpAsyncFixture\CSharpAsyncFixture.csproj" = "$stage\fixtures\async-fixture"
    "$V\tests\gamemodes\CSharpHostFixture\CSharpHostFixture.csproj" = "$stage\fixtures\host-fixture"
}
foreach ($project in $projects.Keys) { Invoke-Checked 'dotnet' @('publish', $project, '-c', 'Release', '-o', $projects[$project], '--nologo', '-v', 'quiet') }

if (-not $NoDirectory) {
    $sea = "$V\out-local\sea"
    New-Item -ItemType Directory -Force $sea | Out-Null
    foreach ($program in @{ 'vita-directory' = 'directory\server.mjs'; 'vita-tls' = 'tls\proxy.mjs' }.GetEnumerator()) {
        $main = "$V\services\$($program.Value)"
        if ($program.Key -eq 'vita-tls') {
            # Dentro do executavel nao ha arquivo principal para comparar: a copia sempre inicia o proxy.
            $main = "$sea\tls.mjs"
            $source = [IO.File]::ReadAllText("$V\services\tls\proxy.mjs")
            [IO.File]::WriteAllText($main, "process.env.VITA_TLS_MAIN = `"1`";`n" + $source, (New-Object Text.UTF8Encoding $false))
        }
        $config = @{ main = $main; mainFormat = 'module'; output = "$stage\$($program.Key).exe"; disableExperimentalSEAWarning = $true } | ConvertTo-Json
        [IO.File]::WriteAllText("$sea\sea.json", $config, (New-Object Text.UTF8Encoding $false))
        Invoke-Checked 'node' @('--build-sea', "$sea\sea.json")
    }
}

New-Item -ItemType Directory -Force $out | Out-Null
Copy-Item "$stage\vita-server.exe" $out -Force
if (-not $NoDirectory) { Copy-Item "$stage\vita-directory.exe", "$stage\vita-tls.exe" $out -Force }
if (Test-Path "$out\gamemodes") { Remove-Item -Recurse -Force "$out\gamemodes" }
Copy-Item -Recurse "$stage\gamemodes" "$out\gamemodes"
Write-Host "Servidor: $out\vita-server.exe"
