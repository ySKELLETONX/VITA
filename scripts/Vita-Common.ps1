<#
  Funcoes comuns dos scripts; carregado por eles com ". Vita-Common.ps1", nao se executa sozinho.

  Cada PC guarda o jogo e o runtime em pastas diferentes, entao nenhum script traz caminhos fixos.
  Um caminho vem, nesta ordem, de: parametro do script; variavel de ambiente; vita-local.env, na
  raiz do repositorio (copie vita-local.env.example; e ignorado pelo Git); padrao, quando existe.
#>
$VitaRoot = Split-Path $PSScriptRoot -Parent

function Get-VitaFullPath([string]$Path, [string]$Base) {
    # Relativo vale a partir da raiz do repositorio (vita-local.env) ou da pasta atual (parametro).
    $Path = [Environment]::ExpandEnvironmentVariables($Path.Trim().Trim('"'))
    if (-not [IO.Path]::IsPathRooted($Path)) { $Path = Join-Path $Base $Path }
    $full = [IO.Path]::GetFullPath($Path)
    if ($full -eq [IO.Path]::GetPathRoot($full)) { return $full }
    return $full.TrimEnd('\', '/')
}

function Get-VitaSetting([string]$Name) {
    $value = [Environment]::GetEnvironmentVariable($Name)
    if (-not [string]::IsNullOrWhiteSpace($value)) { return $value }
    $file = Join-Path $VitaRoot 'vita-local.env'
    if (-not (Test-Path -LiteralPath $file)) { return $null }
    foreach ($line in [IO.File]::ReadAllLines($file)) {
        $pair = $line.Trim() -split '=', 2
        if ($pair.Count -eq 2 -and $pair[0].Trim() -eq $Name -and $pair[1].Trim()) { return $pair[1].Trim() }
    }
    return $null
}

function Get-VitaPath {
    param([Parameter(Mandatory)][string]$Name, [string]$Value, [string]$Default, [switch]$MustExist)
    if ($Value) { $path = Get-VitaFullPath $Value (Get-Location -PSProvider FileSystem).ProviderPath }
    else {
        $setting = Get-VitaSetting $Name
        if (-not $setting) { $setting = $Default }
        if (-not $setting) { throw "Defina $Name em vita-local.env (copie vita-local.env.example), no ambiente, ou passe o parametro do script." }
        $path = Get-VitaFullPath $setting $VitaRoot
    }
    if ($MustExist -and -not (Test-Path -LiteralPath $path)) { throw "$Name nao encontrado: $path" }
    return $path
}

# Perfis isolados, seeds e logs. Fica ao lado do repositorio, nunca dentro dele.
function Get-VitaRuntime([string]$Value) {
    return Get-VitaPath 'VITA_RUNTIME' $Value (Join-Path (Split-Path $VitaRoot -Parent) 'vita-runtime')
}

# Start-Process nao poe aspas em argumentos: sem isto, pastas com espaco quebram.
function ConvertTo-VitaArgument([string]$Value) { return '"' + $Value + '"' }

function Assert-VitaCommand([string[]]$Names) {
    $missing = @($Names | Where-Object { -not (Get-Command $_ -ErrorAction SilentlyContinue) })
    if ($missing) { throw "Instale e deixe no PATH: $($missing -join ', ')." }
}

# Seed de saves para o modo de historia do servidor (VITA_STORY_COMPLETE, campo server.story de /v1/status).
# 'game' devolve o seed normal; 'completed' devolve VITA_STORY_SEED, gerado com tools\story_save.py a
# partir do seed normal quando ainda nao existe. 'auto' pergunta ao servidor em $StatusUrl.
function Get-VitaStorySeed {
    param([Parameter(Mandatory)][string]$Seed, [Parameter(Mandatory)][string]$Runtime,
        [ValidateSet('auto', 'game', 'completed')][string]$Story = 'auto', [string]$StatusUrl = 'http://127.0.0.1:7788/v1/status')
    if ($Story -eq 'auto') {
        try { $Story = [string](Invoke-RestMethod $StatusUrl -TimeoutSec 5).server.story } catch { $Story = 'game' }
        if ($Story -ne 'completed') { $Story = 'game' }
    }
    if ($Story -eq 'game') { return $Seed }
    $done = Get-VitaPath 'VITA_STORY_SEED' '' "$Runtime\seed-historia-concluida\saves"
    if (-not (Test-Path -LiteralPath $done)) {
        Assert-VitaCommand 'python', 'node'
        $codec = Get-VitaPath 'VITA_SAVE_CODEC' '' -MustExist
        python (Join-Path $VitaRoot 'tools\story_save.py') --seed $Seed --out $done --codec $codec
        if ($LASTEXITCODE) { throw 'tools\story_save.py nao gerou o seed com a historia concluida.' }
    }
    Write-Host "Historia concluida (servidor): seed $done" -ForegroundColor Cyan
    return $done
}
