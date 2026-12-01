<#
  Administra um servidor VITA em execucao neste PC.

  Vita-Admin.ps1 players                          quem esta no servidor
  Vita-Admin.ps1 kick -Id <id>
  Vita-Admin.ps1 ban -Id <id> [-Minutes 60] [-Reason "..."]
  Vita-Admin.ps1 ban -Account Nick | -Ip 1.2.3.4
  Vita-Admin.ps1 unban -Account Nick | -Ip 1.2.3.4
  Vita-Admin.ps1 bans
  Vita-Admin.ps1 release -Account Nick            libera o nickname de quem perdeu o segredo
  Vita-Admin.ps1 message -Text "..." [-Room sala]
  Vita-Admin.ps1 backup                           copia consistente do banco (VITA_BACKUP_DIR)
  Vita-Admin.ps1 metrics

  Restaurar: pare o servidor, copie o arquivo do backup por cima do vita.db (apague vita.db-wal e
  vita.db-shm) e inicie de novo.

  O token vem de VITA_ADMIN_TOKEN, no ambiente ou em artifacts\server\vita-server.env.
#>
param(
    [Parameter(Mandatory, Position = 0)][ValidateSet('players', 'kick', 'ban', 'unban', 'bans', 'release', 'message', 'backup', 'metrics')][string]$Command,
    [string]$Id, [string]$Account, [string]$Ip, [int]$Minutes = 0, [string]$Reason = '', [string]$Text, [string]$Room,
    [string]$Server = 'http://127.0.0.1:7788'
)
$ErrorActionPreference = 'Stop'
$token = $env:VITA_ADMIN_TOKEN
if (-not $token) {
    $file = Join-Path (Split-Path $PSScriptRoot -Parent) 'artifacts\server\vita-server.env'
    if (Test-Path $file) {
        $line = Get-Content $file | Where-Object { $_ -match '^VITA_ADMIN_TOKEN=' } | Select-Object -First 1
        if ($line) { $token = ($line -split '=', 2)[1].Trim() }
    }
}
if (-not $token) { throw 'Defina VITA_ADMIN_TOKEN (24+ caracteres) no vita-server.env e reinicie o servidor.' }
$headers = @{ Authorization = "Bearer $token" }
if ($Command -eq 'metrics') { (Invoke-WebRequest "$Server/v1/metrics" -Headers $headers -UseBasicParsing).Content; return }
if ($Command -in 'players', 'bans') { Invoke-RestMethod "$Server/v1/admin/$Command" -Headers $headers | Format-Table -AutoSize; return }
$body = @{}
if ($Id) { $body.id = $Id }
if ($Account) { $body.account = $Account }
if ($Ip) { $body.ip = $Ip }
if ($Command -eq 'ban') { $body.minutes = $Minutes; $body.reason = $Reason }
if ($Command -eq 'message') { $body.text = $Text; $body.room = $Room }
$json = [Text.Encoding]::UTF8.GetBytes(($body | ConvertTo-Json -Compress))
try { Invoke-RestMethod "$Server/v1/admin/$Command" -Method Post -Headers $headers -Body $json -ContentType 'application/json' }
catch {
    $answer = $_.ErrorDetails.Message
    if (-not $answer) { throw }
    throw "O servidor recusou: $answer"
}
