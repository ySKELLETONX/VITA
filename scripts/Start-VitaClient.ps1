<#
  Abre um cliente do jogo num perfil isolado (-Root).
  Caminhos: vita-local.env (veja vita-local.env.example) ou os parametros.
#>
param([Parameter(Mandatory)][string]$Root,[string]$Keys,[string]$Output='1920x1080',[string]$Exe,[string]$VictoryRepo)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\Vita-Common.ps1"
# O PowerShell nao diferencia maiusculas: $root e $exe sao os proprios parametros.
$root = Get-VitaPath 'Root' $Root
$repo = Get-VitaPath 'VITA_VICTORY_REPO' $VictoryRepo -MustExist
$victory = Join-Path $repo 'target\diag\victory.exe'
if (-not (Test-Path -LiteralPath $victory)) { throw "VIctory nao compilado: $victory" }
$exe = Get-VitaPath 'VITA_GAME_EXE' $Exe -MustExist
foreach ($d in 'data\7952987A', 'cache', 'appdata', 'localappdata', 'temp', 'logs') { New-Item -ItemType Directory -Force "$root\$d" | Out-Null }
if (-not (Test-Path "$root\victory.toml")) { Set-Content -Encoding ascii "$root\victory.toml" "[paths]`ntest_titles = []" }

$saved = @{}
foreach ($e in @(Get-ChildItem Env:VICTORY_*)) { $saved[$e.Name] = $e.Value; Remove-Item -LiteralPath "Env:$($e.Name)" }
$oldEnv = @{ APPDATA = $env:APPDATA; LOCALAPPDATA = $env:LOCALAPPDATA; TEMP = $env:TEMP; TMP = $env:TMP }
$settings = @{
    VICTORY_TEXTURE_NO_WAIT = '1'; VICTORY_RELAY = '2'; VICTORY_WIDE_BACK = '1'; VICTORY_CARD_REHASH_RUNS = '1'
    VICTORY_JOIN_COPIES = '1'; VICTORY_INDIRECT_WINDOW = '1'; VICTORY_RELAY_COPY = '1'; VICTORY_CARD_STEPS = '2'
    VICTORY_INDIRECT_BATCH = '2'; VICTORY_MAP_THREADS = '1'; VICTORY_TITLE_PRIORITIES = '0'; VICTORY_CARD_AWAKE = '1'
    VICTORY_SHOW_AFTER = '1'; VICTORY_AMBIENT = '0.8'; VICTORY_D3D12_DRED = 'light'
    VICTORY_THIN = '1'; VICTORY_JOIN_PARTS = '8'; VICTORY_UPLOAD_AHEAD = '1'
    VICTORY_OUTPUT = $Output
    VICTORY_CONFIG = "$root\victory.toml"; VICTORY_GAME_DIR = (Split-Path $exe)
    VICTORY_DATA_DIR = "$root\data"; VICTORY_CACHE_DIR = "$root\cache"
}
if ($Keys) { $settings.VICTORY_KEYS = $Keys }
$stamp = (Get-Date).ToString('yyyyMMdd-HHmmss')
$code = 1
try {
    foreach ($k in $settings.Keys) { Set-Item -LiteralPath "Env:$k" -Value $settings[$k] }
    $env:APPDATA = "$root\appdata"; $env:LOCALAPPDATA = "$root\localappdata"; $env:TEMP = "$root\temp"; $env:TMP = "$root\temp"
    Write-Host "Perfil: $root" -ForegroundColor Green
    Write-Host 'Jogue ate o fim do prologo, deixe salvar (ou salve manualmente) e feche o jogo.' -ForegroundColor Yellow
    # Start-Process grava stdout/stderr direto em arquivo. O redirecionamento "2>" do
    # PowerShell 5.1 processava cada linha do log diag e travou o jogo (AppHang).
    $p = Start-Process -FilePath $victory -ArgumentList @('run', (ConvertTo-VitaArgument $exe), '--execute', '--console', 'series-s') `
        -WorkingDirectory $repo -PassThru `
        -RedirectStandardOutput "$root\logs\stdout-$stamp.log" -RedirectStandardError "$root\logs\stderr-$stamp.log"
    Write-Host "Jogo iniciado (PID $($p.Id)). Aguardando o fechamento..." -ForegroundColor Green
    $p.WaitForExit()
    $code = $p.ExitCode
} finally {
    foreach ($e in @(Get-ChildItem Env:VICTORY_*)) { Remove-Item -LiteralPath "Env:$($e.Name)" }
    foreach ($k in $saved.Keys) { Set-Item -LiteralPath "Env:$k" -Value $saved[$k] }
    foreach ($k in $oldEnv.Keys) { Set-Item -LiteralPath "Env:$k" -Value $oldEnv[$k] }
}
Write-Host "Jogo encerrado (codigo $code). Saves:" -ForegroundColor Cyan
Get-ChildItem "$root\data\7952987A\saves" -Recurse -Filter manifest -ErrorAction SilentlyContinue | ForEach-Object { '  {0}  {1}' -f $_.LastWriteTime, $_.Directory.Parent.Name }
exit $code
