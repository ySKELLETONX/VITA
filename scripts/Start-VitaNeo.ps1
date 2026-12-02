<#
  Abre um cliente pelo VIctory-Neo compilado no VILauncher, num perfil isolado, e conecta a ponte
  ao servidor VITA, sem limite de tempo.

  Start-VitaNeo.ps1                    abre o jogo, espera o mundo e conecta
  Start-VitaNeo.ps1 -AttachPid 1234    so conecta a ponte a um jogo do Neo ja aberto
  Start-VitaNeo.ps1 -NoBridge          so abre o jogo

  Caminhos: vita-local.env (veja vita-local.env.example) ou os parametros.

  O seed de saves e copiado a cada abertura; o save anterior do perfil e movido, nao apagado.
  Para sair da cena do parapeito (docs/reverse-engineering.md) o script anda com o personagem
  por VICTORY_KEYS_FILE, do proprio Neo; se ele nao andar, pede que voce ande (salvo com -Ready).

  Segundo cliente (cerca de 30 GB cada, confira a memoria):
  Start-VitaNeo.ps1 -Add -Root ..\vita-runtime\neo2 -Name Neo2 -OffsetY 2.5
#>
param(
    [string]$Root,       # padrao: VITA_RUNTIME\neo1
    [string]$Name = 'Neo1',
    [string]$Room = 'amigos',
    [string]$Exe,        # padrao: VITA_GAME_EXE
    [string]$Seed,       # padrao: VITA_RUNTIME\seed-pos-prologo\saves
    [ValidateSet('auto', 'game', 'completed')]
    [string]$Story = 'auto',  # auto: segue VITA_STORY_COMPLETE do servidor (seed com a historia concluida)
    [string]$Launcher,   # padrao: %LOCALAPPDATA%\VILauncher
    [int]$Fps = 60,
    [int]$AttachPid = 0,
    [switch]$NoBridge,
    [double]$OffsetX = 0,
    [double]$OffsetY = 0,   # desloca o ponto do aeroporto neste cliente
    [switch]$Add,    # permite outro jogo aberto
    [switch]$Ready   # conecta mesmo que o personagem nao ande, sem pedir Enter
)
$ErrorActionPreference = 'Stop'
$V = Split-Path $PSScriptRoot -Parent
. "$PSScriptRoot\Vita-Common.ps1"
Assert-VitaCommand 'python'
$runtime = Get-VitaRuntime
if (-not $Root) { $Root = "$runtime\neo1" }
$Root = Get-VitaPath 'Root' $Root
$Launcher = Get-VitaPath 'VITA_VILAUNCHER' $Launcher "$env:LOCALAPPDATA\VILauncher"
if (-not $AttachPid) {
    $Exe = Get-VitaPath 'VITA_GAME_EXE' $Exe -MustExist
    $Seed = Get-VitaPath 'VITA_SEED' $Seed "$runtime\seed-pos-prologo\saves" -MustExist
    if ($NoBridge -and $Story -eq 'auto') { $Story = 'game' }
    $Seed = Get-VitaStorySeed -Seed $Seed -Runtime $runtime -Story $Story
}
$build = 'KyleS98_VIctory-Neo'
$victory = "$Launcher\target\$build\release\victory.exe"

function Get-PedPos([int]$Id) {
    # $null enquanto o titulo ainda nao tem um ped local.
    $ErrorActionPreference = 'Continue'
    $line = python "$V\tools\read_player.py" --pid $Id --samples 1 2>$null | Select-Object -Last 1
    try { return ($line | ConvertFrom-Json).ped_pos } catch { return $null }
}

if (-not $NoBridge) {
    try { $null = Invoke-RestMethod 'http://127.0.0.1:7788/v1/status' -TimeoutSec 5 }
    catch { throw 'O servidor VITA nao responde em 127.0.0.1:7788 (scripts\Start-VitaServer.ps1).' }
    $token = Get-Content "$V\artifacts\server\vita-server.env" | Where-Object { $_ -match '^VITA_JOIN_TOKEN=' } | Select-Object -First 1
    if (-not $token) { throw 'VITA_JOIN_TOKEN nao esta em artifacts\server\vita-server.env.' }
}

if ($AttachPid) {
    $g = Get-Process -Id $AttachPid
    if ($g.Path -ne $victory) { throw "O processo $AttachPid nao e o victory.exe do Neo." }
    $id = $AttachPid
} else {
    if (-not $Add -and (Get-Process victory -ErrorAction SilentlyContinue)) { throw 'Ha um victory.exe aberto: feche-o, ou use -Add ou -AttachPid.' }
    if (Get-CimInstance Win32_Process -Filter "Name='victory.exe'" | Where-Object { $_.CommandLine -like "*VICTORY_KEYS_FILE=$Root\*" }) { throw "O perfil $Root ja esta em uso." }
    if (-not (Test-Path $victory)) { throw "Neo nao compilado: $victory" }
    foreach ($d in 'data\7952987A', 'cache', 'home', 'appdata', 'localappdata', 'temp', 'logs') { New-Item -ItemType Directory -Force "$Root\$d" | Out-Null }
    $saves = "$Root\data\7952987A\saves"
    if (Test-Path $saves) { Move-Item $saves "$Root\saves-old-$(Get-Date -f yyyyMMdd-HHmmss)" }
    Copy-Item -Recurse $Seed $saves
    # So caches regeneraveis; nenhum dado do jogador.
    foreach ($c in 'shaders', 'pipelines', 'shaders-ahead.txt') {
        if ((Test-Path "$Launcher\cache\$build\$c") -and -not (Test-Path "$Root\cache\$c")) { Copy-Item -Recurse "$Launcher\cache\$build\$c" "$Root\cache\$c" }
    }
    Set-Content -Encoding ascii "$Root\victory.toml" "[paths]`ntest_titles = []"
    $keys = "$Root\keys.txt"
    Set-Content -Encoding ascii $keys ''
    $old = @{}
    foreach ($n in 'APPDATA', 'LOCALAPPDATA', 'TEMP', 'TMP') { $old[$n] = (Get-Item "Env:$n").Value }
    $oldVictory = @{}
    foreach ($e in @(Get-ChildItem Env:VICTORY_*)) { $oldVictory[$e.Name] = $e.Value; Remove-Item "Env:$($e.Name)" }
    try {
        $env:VICTORY_HOME = "$Root\home"; $env:VICTORY_CONFIG = "$Root\victory.toml"; $env:VICTORY_GAME_DIR = Split-Path $Exe
        $env:VICTORY_DATA_DIR = "$Root\data"; $env:VICTORY_CACHE_DIR = "$Root\cache"
        $env:APPDATA = "$Root\appdata"; $env:LOCALAPPDATA = "$Root\localappdata"; $env:TEMP = "$Root\temp"; $env:TMP = "$Root\temp"
        $stamp = Get-Date -f yyyyMMdd-HHmmss
        $id = (Start-Process -FilePath $victory -WorkingDirectory $Root -PassThru `
            -RedirectStandardOutput "$Root\logs\out-$stamp.log" -RedirectStandardError "$Root\logs\err-$stamp.log" `
            -ArgumentList @('play', "`"$Exe`"", '--series-s', '--dlss', 'off', '--fps', $Fps, '--set', 'VICTORY_KEYS=15:Enter,25:Enter,35:Enter,45:Enter,55:Enter', '--set', (ConvertTo-VitaArgument "VICTORY_KEYS_FILE=$keys"))).Id
    } finally {
        foreach ($e in @(Get-ChildItem Env:VICTORY_*)) { Remove-Item "Env:$($e.Name)" }
        foreach ($n in $oldVictory.Keys) { Set-Item "Env:$n" $oldVictory[$n] }
        foreach ($n in $old.Keys) { Set-Item "Env:$n" $old[$n] }
    }
    Write-Host "Jogo iniciado (PID $id). Esperando o mundo..."
    $start = Get-Date
    $last = $null
    while ($true) {
        Start-Sleep 5
        if (-not (Get-Process -Id $id -ErrorAction SilentlyContinue)) { throw "O jogo saiu durante o carregamento. Logs: $Root\home\logs" }
        if (((Get-Date) - $start).TotalSeconds -gt 420) { throw 'O mundo nao carregou em 7 minutos; o jogo continua aberto.' }
        $p = Get-PedPos $id
        # O seed pos-prologo nasce no parapeito (-2352.7, -5522.4); o da historia concluida, onde o save mandar.
        # Mundo pronto: duas leituras seguidas do ped local fora da origem e no mesmo lugar.
        if ($p -and ([math]::Abs($p[0]) + [math]::Abs($p[1])) -gt 100 -and $last -and
            ([math]::Abs($p[0] - $last[0]) + [math]::Abs($p[1] - $last[1])) -lt 5) { break }
        $last = $p
    }
    Write-Host "No mundo em $([int]((Get-Date) - $start).TotalSeconds) s."
    Start-Sleep 30   # a cena precisa terminar de carregar
    $moved = 0.0
    $from = Get-PedPos $id
    foreach ($key in 'W', 'S', 'W', 'A', 'D') {
        if (-not $from) { break }
        # O jogo mantem o arquivo aberto: Add-Content falha por compartilhamento.
        $line = [Text.Encoding]::ASCII.GetBytes("$key 4`r`n")
        $f = [IO.File]::Open($keys, 'Append', 'Write', 'ReadWrite')
        try { $f.Write($line, 0, $line.Length) } finally { $f.Dispose() }
        Start-Sleep 7
        $to = Get-PedPos $id
        if ($to) { $moved = [math]::Abs($to[0] - $from[0]) + [math]::Abs($to[1] - $from[1]) }
        if ($moved -gt 1) { break }
    }
    if (-not (Get-Process -Id $id -ErrorAction SilentlyContinue)) { throw "O jogo fechou depois de entrar no mundo. Relatorio: $Root\data\7952987A\crashes.log" }
    Write-Host "Andou $([math]::Round($moved, 1)) m."
}
if ($NoBridge) { return }
if (-not $AttachPid -and -not $Ready -and $moved -le 1) { $null = Read-Host 'Ande alguns passos com o personagem e aperte Enter para conectar' }

$running = Get-CimInstance Win32_Process -Filter "Name like 'python%'" | Where-Object { $_.CommandLine -match 'vita_bridge\.py' -and $_.CommandLine -match "--pid\s+$id(\s|$)" }
if ($running) { throw "Ja ha uma ponte ligada ao processo $id (PID $($running[0].ProcessId))." }
New-Item -ItemType Directory -Force "$Root\bridge" | Out-Null
$stamp = Get-Date -f yyyyMMdd-HHmmss
$oldToken = $env:VITA_JOIN_TOKEN
try {
    $env:VITA_JOIN_TOKEN = (($token -split '=', 2)[1]).Trim().Trim('"')
    $b = Start-Process python -WindowStyle Hidden -PassThru -RedirectStandardOutput "$Root\bridge\out-$stamp.log" -RedirectStandardError "$Root\bridge\err-$stamp.log" `
        -ArgumentList @('-u', "`"$V\tools\vita_bridge.py`"", '--pid', $id, '--name', $Name, '--room', $Room, '--engine-teleport', '--airport-offset', $OffsetX.ToString([cultureinfo]::InvariantCulture), $OffsetY.ToString([cultureinfo]::InvariantCulture))
} finally {
    if ($null -eq $oldToken) { Remove-Item Env:VITA_JOIN_TOKEN -ErrorAction SilentlyContinue } else { $env:VITA_JOIN_TOKEN = $oldToken }
}
$start = Get-Date
while (((Get-Date) - $start).TotalSeconds -lt 120) {
    Start-Sleep 2
    if (Select-String -Quiet -SimpleMatch '"ready_sent"' "$Root\bridge\out-$stamp.log") {
        Write-Host "Conectado como $Name na sala $Room (ponte PID $($b.Id)). Para sair: Stop-Process -Id $($b.Id)"
        return
    }
    if ($b.HasExited) { Get-Content "$Root\bridge\err-$stamp.log" -Tail 5; throw "A ponte saiu. Logs: $Root\bridge" }
}
throw "A ponte (PID $($b.Id)) nao confirmou a conexao em 120 s; ela continua ligada. Logs: $Root\bridge"
