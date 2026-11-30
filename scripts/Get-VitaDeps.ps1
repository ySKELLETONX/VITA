<#
  Baixa as bibliotecas do servidor C++ para out-local\deps, conferindo o hash de cada uma:
  Boost 1.90.0 (so cabecalhos), nlohmann/json 3.12.0 e SQLite 3.54.1.
  Nada e instalado no sistema. Rodar de novo nao baixa o que ja esta pronto.
#>
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$deps = Join-Path (Split-Path $PSScriptRoot -Parent) 'out-local\deps'
$download = Join-Path $deps 'download'
New-Item -ItemType Directory -Force $download | Out-Null

function Get-Checked([string]$Url, [string]$Name, [string]$Sha256) {
    $file = Join-Path $download $Name
    if (-not (Test-Path $file)) { & curl.exe -fsSL --retry 3 -o "$file.part" $Url; if ($LASTEXITCODE) { throw "download falhou: $Url" }; Move-Item "$file.part" $file }
    $actual = (Get-FileHash -Algorithm SHA256 $file).Hash.ToLowerInvariant()
    if ($actual -ne $Sha256) { Remove-Item $file; throw "hash inesperado em ${Name}: $actual" }
    return $file
}

if (-not (Test-Path "$deps\boost\boost\version.hpp")) {
    $file = Get-Checked 'https://archives.boost.io/release/1.90.0/source/boost_1_90_0.tar.gz' 'boost_1_90_0.tar.gz' '5e93d582aff26868d581a52ae78c7d8edf3f3064742c6e77901a1f18a437eea9'
    New-Item -ItemType Directory -Force "$deps\boost.part" | Out-Null
    & "$env:SystemRoot\System32\tar.exe" -xf $file -C "$deps\boost.part" --strip-components 1 'boost_1_90_0/boost' 'boost_1_90_0/LICENSE_1_0.txt'
    if ($LASTEXITCODE) { throw 'extracao do Boost falhou' }
    Move-Item "$deps\boost.part" "$deps\boost"
}
if (-not (Test-Path "$deps\json\nlohmann\json.hpp")) {
    $file = Get-Checked 'https://github.com/nlohmann/json/releases/download/v3.12.0/json.hpp' 'json.hpp' 'aaf127c04cb31c406e5b04a63f1ae89369fccde6d8fa7cdda1ed4f32dfc5de63'
    New-Item -ItemType Directory -Force "$deps\json\nlohmann" | Out-Null
    Copy-Item $file "$deps\json\nlohmann\json.hpp"
}
if (-not (Test-Path "$deps\sqlite\sqlite3.c")) {
    # sqlite.org publica SHA3-256; o SHA-256 abaixo e o do mesmo arquivo, conferido por ele.
    $file = Get-Checked 'https://sqlite.org/2026/sqlite-amalgamation-3540100.zip' 'sqlite-amalgamation-3540100.zip' '0a9c8e34352dad46006aa82836d5383bff9dc6bc9ce5a60553c05aa30e6ad1f9'
    Expand-Archive $file "$deps\sqlite.part" -Force
    New-Item -ItemType Directory -Force "$deps\sqlite" | Out-Null
    Copy-Item "$deps\sqlite.part\sqlite-amalgamation-3540100\sqlite3.*" "$deps\sqlite"
    Remove-Item -Recurse "$deps\sqlite.part"
}
Write-Host "Dependencias prontas em $deps"
