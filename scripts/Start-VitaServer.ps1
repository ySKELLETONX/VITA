<#
  Abre o servidor VITA e a lista de servidores local, cada um na sua janela.
  Feche as janelas (ou Ctrl+C) para parar. Configuracao: artifacts\server\vita-server.env.
#>
param([switch]$NoDirectory)
$ErrorActionPreference = 'Stop'
$folder = Join-Path (Split-Path $PSScriptRoot -Parent) 'artifacts\server'
if (-not (Test-Path "$folder\vita-server.exe")) { throw 'Servidor nao compilado: rode scripts\Build-VitaServer.ps1.' }
function Test-Port([int]$Port) { [bool](Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue) }
if (-not $NoDirectory -and (Test-Path "$folder\vita-directory.exe") -and -not (Test-Port 7799)) {
    Start-Process "$folder\vita-directory.exe" -WorkingDirectory $folder
}
if (Test-Port 7788) { throw 'A porta 7788 ja esta em uso: o servidor ja esta aberto?' }
Start-Process "$folder\vita-server.exe" -WorkingDirectory $folder
Start-Sleep 2
Invoke-RestMethod 'http://127.0.0.1:7788/v1/status' -TimeoutSec 5 | Select-Object storage, players, @{ n = 'nome'; e = { $_.server.name } }, @{ n = 'aberto'; e = { $_.server.open } } | Format-List
