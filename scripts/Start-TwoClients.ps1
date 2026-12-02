<#
  Sobe dois clientes reais com o seed pós-prólogo, sai da cena do parapeito pelo analógico
  (pad_server, sessão única por jogo) e liga as duas pontes na sala.
  Requer vita-server saudável e nenhum victory.exe aberto. Saves anteriores são movidos, não apagados.
  Caminhos: vita-local.env (veja vita-local.env.example) ou os parâmetros.
#>
param([Parameter(Mandatory)][string]$OutDir, [string]$Runtime, [string]$Exe, [string]$VictoryRepo, [string]$Seed, [ValidateSet('auto', 'game', 'completed')][string]$Story = 'auto', [switch]$NoBridge, [int[]]$Clients = @(1, 2), [switch]$Add)
$ErrorActionPreference = 'Continue'
$V = Split-Path $PSScriptRoot -Parent
. "$PSScriptRoot\Vita-Common.ps1"
Assert-VitaCommand 'python'
$Runtime = Get-VitaRuntime $Runtime
$Exe = Get-VitaPath 'VITA_GAME_EXE' $Exe -MustExist
$VictoryRepo = Get-VitaPath 'VITA_VICTORY_REPO' $VictoryRepo -MustExist
$Seed = Get-VitaPath 'VITA_SEED' $Seed "$Runtime\seed-pos-prologo\saves" -MustExist
$Seed = Get-VitaStorySeed -Seed $Seed -Runtime $Runtime -Story $Story   # VITA_STORY_COMPLETE do servidor
$OutDir = Get-VitaPath 'OutDir' $OutDir
$client = ConvertTo-VitaArgument "$V\scripts\Start-VitaClient.ps1"
$running = @(Get-Process victory -ErrorAction SilentlyContinue | ForEach-Object Id)
if ($running -and -not $Add) { throw 'feche os jogos abertos antes' }
New-Item -ItemType Directory -Force $OutDir | Out-Null
$ids = @()
foreach ($n in $Clients) {
    $d = "$Runtime\client$n\data\7952987A\saves"
    if (Test-Path $d) { Move-Item $d "$Runtime\client$n\saves-old-$(Get-Date -f yyyyMMdd-HHmmss)" }
    New-Item -ItemType Directory -Force (Split-Path $d) | Out-Null
    Copy-Item -Recurse $Seed $d
    Start-Process powershell -WindowStyle Hidden -ArgumentList '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $client, '-Root', (ConvertTo-VitaArgument "$Runtime\client$n"), '-Exe', (ConvertTo-VitaArgument $Exe), '-VictoryRepo', (ConvertTo-VitaArgument $VictoryRepo), '-Keys', '"15:Enter,25:Enter,35:Enter,45:Enter,55:Enter"'
    $t = Get-Date; $id = $null; $in = $null
    while ($true) {
        Start-Sleep 3
        if (((Get-Date) - $t).TotalSeconds -gt 240) { throw "cliente ${n}: tempo esgotado" }
        if (-not $id) { $id = (Get-Process victory -ErrorAction SilentlyContinue | Where-Object { ($ids + $running) -notcontains $_.Id } | Select-Object -First 1).Id; continue }
        if (-not (Get-Process -Id $id -ErrorAction SilentlyContinue)) { throw "cliente $n saiu durante o carregamento" }
        if (-not $in) {
            $x = python "$V\tools\read_player.py" --pid $id --samples 1 2>$null | Select-Object -Last 1
            if ($x -match 'ped_pos": \[-2352') { $in = Get-Date; Write-Host "cliente $n PID $id no mundo em $([int]((Get-Date)-$t).TotalSeconds)s" }
        } elseif (((Get-Date) - $in).TotalSeconds -gt 30) { break }
    }
    $ids += $id
    Start-Process python -WindowStyle Hidden -ArgumentList '-u', (ConvertTo-VitaArgument "$V\tools\pad_server.py"), '--pid', $id, '--commands', (ConvertTo-VitaArgument "$OutDir\pad$n.cmd") -RedirectStandardOutput "$OutDir\pad$n.out" -RedirectStandardError "$OutDir\pad$n.err"
    Start-Sleep 12
    # A tarefa da cena puxa o ped de volta enquanto ele não anda (docs: "Cena do parapeito").
    $x0 = python "$V\tools\read_player.py" --pid $id --samples 1 | Select-Object -Last 1 | ConvertFrom-Json
    foreach ($try in 1..5) {
        Add-Content -Encoding ascii "$OutDir\pad$n.cmd" 'press 0 4000 0 0 0 -1'; Start-Sleep 7
        $x1 = python "$V\tools\read_player.py" --pid $id --samples 1 | Select-Object -Last 1 | ConvertFrom-Json
        $m = [math]::Abs($x1.ped_pos[0] - $x0.ped_pos[0]) + [math]::Abs($x1.ped_pos[1] - $x0.ped_pos[1])
        if ($m -gt 1) { break }
    }
    Write-Host "cliente ${n}: andou $([math]::Round($m,1)) m"
}
Set-Content -Encoding ascii "$Runtime\two-clients-pids.txt" "$ids"
Write-Host "PIDS $ids"
if ($NoBridge) { return }
$env:VITA_JOIN_TOKEN = (((Get-Content "$V\artifacts\server\vita-server.env" | Where-Object { $_ -match '^VITA_JOIN_TOKEN=' }) -split '=', 2)[1]).Trim().Trim('"')
foreach ($n in $Clients) {
    $x = @('-u', (ConvertTo-VitaArgument "$V\tools\vita_bridge.py"), '--pid', $ids[[array]::IndexOf($Clients, $n)], '--name', "Jogador$n", '--engine-teleport')
    if ($n -eq 2) { $x += @('--airport-offset', '0', '2.5') }
    Start-Process python -WindowStyle Hidden -ArgumentList $x -RedirectStandardOutput "$OutDir\bridge$n.out" -RedirectStandardError "$OutDir\bridge$n.err"
}
