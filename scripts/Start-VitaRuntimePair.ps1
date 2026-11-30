<#
.SYNOPSIS
Abre dois launchers VIctory reais, com dados, cache e logs privados (runtime-only).
.DESCRIPTION
Nao implementa GameAdapter, sincronizacao ou multiplayer. Retorna depois de despachar
os launchers; launcher iniciado nao comprova janela, intro ou gameplay. Nunca encerra
processos. Exige target\diag\victory.exe pronto, para nao disparar builds concorrentes.

SeedDataRoot e uma raiz VICTORY_DATA_DIR existente. Copia somente
<title-id hexadecimal de 8 digitos>\{saves,storage,settings} para destinos novos.
Encerre os escritores da origem antes de usar seeds: a copia nao e um snapshot atomico.
SeedShaderCacheRoot aponta diretamente para cache\shaders; copia para caches privados,
sem hardlinks/junctions ou escrita na origem. Nenhum cache e compartilhado para escrita.
SeedPipelineCacheRoot copia cache\pipelines; o VIctory valida a biblioteca contra
adapter, driver e descricao de pipeline antes de reutiliza-la.

More aceita opcoes VICTORY_* explicitas, inclusive ports. Nao herda VICTORY_* do pai,
nao ativa ports por padrao e nao permite substituir caminhos protegidos. Os valores
customizados nao entram no manifest; client-plan.json contem a configuracao operacional.
Nao forneca segredos em More. Os logs sao a saida real do launcher/runtime.

session.json registra o despacho e aponta para status.json por cliente (atualizado pelo
bootstrap ate o launcher sair). pid e o PowerShell bootstrap; launcher_pid e seu filho;
runtime_pid
e uma observacao opcional de victory.exe, nunca uma inferencia a partir daquele pid.
Se o bootstrap for encerrado externamente, seu ultimo status pode ficar desatualizado;
nenhum supervisor permanece para reconciliar processos mortos.
Exe, Launcher, RuntimeRepo e RuntimeRoot vem de vita-local.env (veja
vita-local.env.example) quando nao sao informados.
.EXAMPLE
.\Start-VitaRuntimePair.ps1 -DryRun
.EXAMPLE
.\Start-VitaRuntimePair.ps1 -SeedDataRoot 'C:\caminho\victory-data\data' -SeedShaderCacheRoot 'C:\caminho\victory-data\cache\shaders' -DryRun
.EXAMPLE
.\Start-VitaRuntimePair.ps1 -More @{ VICTORY_PORT_CBV = '1' }
#>
[CmdletBinding()]
param(
    [ValidateNotNullOrEmpty()][string]$Exe,
    [ValidateNotNullOrEmpty()][string]$Launcher,
    [ValidateNotNullOrEmpty()][string]$RuntimeRepo,
    [ValidateNotNullOrEmpty()][string]$RuntimeRoot,
    [ValidateSet('series-s', 'series-x')][string]$Console = 'series-s',
    [ValidateSet('1280x720', '1920x1080', '2560x1440', '1664x936', '3840x2160')]
    [string]$Output = '1920x1080',
    [hashtable]$More = @{},
    [string]$SeedDataRoot,
    [string]$SeedShaderCacheRoot,
    [string]$SeedPipelineCacheRoot,
    # Usa a API de teclas roteirizadas do build diag, com pulsos de 200 ms.
    [switch]$AutoStart,
    [switch]$DryRun
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Get-SafePath([string]$Value, [string]$Kind = 'Any') {
    if ([string]::IsNullOrWhiteSpace($Value) -or $Value -notmatch '^(?:[A-Za-z]:[\\/]|\\\\[^\\]+\\[^\\]+)') {
        throw 'Use um caminho absoluto do sistema de arquivos.'
    }
    if ($Value -match '[\x00-\x1f"<>|*?]' -or $Value.Substring(2).Contains(':')) {
        throw 'Caminho invalido (caractere reservado, wildcard ou alternate data stream).'
    }
    foreach ($part in $Value.Substring([IO.Path]::GetPathRoot($Value).Length).Split([char[]]@('\', '/'))) {
        if ($part -notin @('.', '..') -and $part -match '[ .]$|^(?i:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\.|$)') {
            throw 'Componente de caminho ambiguo/reservado no Windows.'
        }
    }
    $full = [IO.Path]::GetFullPath($Value)
    # Nao seguir junctions/symlinks: isolamento nao pode redirecionar para originais.
    $cursor = $full
    while ($cursor) {
        if (Test-Path -LiteralPath $cursor) {
            $item = Get-Item -Force -LiteralPath $cursor
            if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Reparse point nao permitido.' }
            if ($cursor -ne $full -and -not $item.PSIsContainer) { throw 'Ancestral do caminho nao e diretorio.' }
        }
        $cursor = Split-Path -Parent $cursor
    }
    if ($Kind -eq 'File' -and -not (Test-Path -LiteralPath $full -PathType Leaf)) { throw "Arquivo inexistente: $full" }
    if ($Kind -eq 'Directory' -and -not (Test-Path -LiteralPath $full -PathType Container)) { throw "Diretorio inexistente: $full" }
    if ($Kind -eq 'NewDirectory' -and (Test-Path -LiteralPath $full -PathType Leaf)) { throw 'RuntimeRoot nao pode ser arquivo.' }
    if ($full -eq [IO.Path]::GetPathRoot($full)) { return $full }
    return $full.TrimEnd('\', '/')
}

function Test-Inside([string]$Path, [string]$Root) {
    return $Path.Equals($Root, [StringComparison]::OrdinalIgnoreCase) -or
        $Path.StartsWith($Root.TrimEnd('\') + '\', [StringComparison]::OrdinalIgnoreCase)
}

function Assert-Separate([string]$First, [string]$Second) {
    if ((Test-Inside $First $Second) -or (Test-Inside $Second $First)) {
        throw "Caminhos devem ser separados: $First ; $Second"
    }
}

function Get-Tree([string]$Root) {
    # Enumeracao manual: rejeita o link antes de considerar entrar nele.
    foreach ($item in Get-ChildItem -Force -LiteralPath $Root) {
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Seed contem reparse point.' }
        $item
        if ($item.PSIsContainer) { Get-Tree $item.FullName }
    }
}

function Copy-NewTree([string]$Source, [string]$Destination) {
    if (Test-Path -LiteralPath $Destination) { throw 'Destino de copia deve ser novo.' }
    $entries = @(Get-Tree $Source)
    [void][IO.Directory]::CreateDirectory($Destination)
    foreach ($entry in $entries) {
        $target = Join-Path $Destination $entry.FullName.Substring($Source.Length + 1)
        if ($entry.PSIsContainer) { [void][IO.Directory]::CreateDirectory($target) }
        else { [IO.File]::Copy($entry.FullName, $target, $false) }
    }
}

function Get-Identity([string]$Path) {
    $file = Get-Item -LiteralPath $Path
    return [ordered]@{
        path = $Path; sha256 = (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
        bytes = $file.Length; last_write_utc = $file.LastWriteTimeUtc.ToString('o')
    }
}

function Write-Json([string]$Path, $Value) {
    [IO.File]::WriteAllText($Path, ($Value | ConvertTo-Json -Depth 12), [Text.UTF8Encoding]::new($false))
}

. "$PSScriptRoot\Vita-Common.ps1"
# Um caminho informado segue intacto para Get-SafePath, que exige forma absoluta e segura.
if (-not $Exe) { $Exe = Get-VitaPath 'VITA_GAME_EXE' }
if (-not $Launcher) { $Launcher = Get-VitaPath 'VITA_VICTORY_LAUNCHER' }
if (-not $RuntimeRepo) { $RuntimeRepo = Get-VitaPath 'VITA_VICTORY_REPO' }
if (-not $RuntimeRoot) { $RuntimeRoot = Get-VitaRuntime }
$Exe = Get-SafePath $Exe 'File'
$Launcher = Get-SafePath $Launcher 'File'
if ([IO.Path]::GetExtension($Exe) -ine '.exe') { throw 'Exe deve ter extensao .exe.' }
if ([IO.Path]::GetExtension($Launcher) -ine '.ps1') { throw 'Launcher deve ter extensao .ps1.' }
$RuntimeRepo = Get-SafePath $RuntimeRepo 'Directory'
$RuntimeRoot = Get-SafePath $RuntimeRoot 'NewDirectory'
$gameDir = Split-Path -Parent $Exe
$vitaRepo = Split-Path -Parent $PSScriptRoot
foreach ($protected in @($gameDir, $RuntimeRepo, $vitaRepo)) {
    Assert-Separate $RuntimeRoot $protected
}
if (Test-Inside $Launcher $RuntimeRoot) { throw 'RuntimeRoot nao pode conter o launcher.' }
$cursor = $RuntimeRoot
while ($cursor) {
    if (Test-Path -LiteralPath (Join-Path $cursor '.victory-root')) { throw 'RuntimeRoot esta dentro de um repositorio VIctory.' }
    $cursor = Split-Path -Parent $cursor
}
[void](Get-SafePath (Join-Path $RuntimeRepo 'Cargo.toml') 'File')
$runtimeBinary = Get-SafePath (Join-Path $RuntimeRepo 'target\diag\victory.exe') 'File'
$powershell = Get-SafePath (Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe') 'File'

# Duas instancias dividem a RAM da maquina. O runtime possui controle de admissao
# de texturas e descarte de staging para esse caso; nao altera o pagefile do Windows.
$effectiveMore = @{
    VICTORY_PROCESS_PRIORITY = 'normal'; VICTORY_OUTPUT = $Output
    VICTORY_RESIDENCY = '1'; VICTORY_RESIDENCY_LIMITED = '1'
}
if ($null -eq $More) { throw 'More nao pode ser null.' }
foreach ($key in $More.Keys) {
    if ($key -isnot [string] -or $key -cnotmatch '^VICTORY_[A-Z0-9_]+$') { throw 'Chave invalida em More.' }
    if ($key -match '(?:_DIR|_ROOT|_PATH|_FILE|_FOLDER|_STORE|_DUMP|_CAPTURE|_LOG)$|^VICTORY_(CONFIG|TEST_TITLES)$') {
        throw "More nao pode substituir destinos/configuracao de isolamento: $key"
    }
    if ($key -match 'SECRET|TOKEN|PASSWORD|CREDENTIAL|API_KEY') { throw 'Nao forneca segredos em More.' }
    if ($null -eq $More[$key] -or $More[$key] -is [array] -or $More[$key] -is [Collections.IDictionary]) { throw 'More aceita somente valores escalares nao nulos.' }
    $value = [string]$More[$key]
    if ($value -match '[\x00-\x1f]') { throw 'More nao aceita caracteres de controle.' }
    $effectiveMore[$key] = $value
}
if ($AutoStart) {
    if ($More.ContainsKey('VICTORY_KEYS')) { throw 'Use AutoStart ou More.VICTORY_KEYS, sem combinar ambos.' }
    $effectiveMore.VICTORY_KEYS = '5:Enter,10:Enter,15:Enter,20:Enter'
}
if ($effectiveMore.VICTORY_OUTPUT -notin @('1280x720', '1920x1080', '2560x1440', '1664x936', '3840x2160')) { throw 'VICTORY_OUTPUT invalido.' }
if ($Console -eq 'series-s' -and $effectiveMore.VICTORY_OUTPUT -ne '1920x1080') {
    throw 'Esta build Series S exige saida 1920x1080 nas tabelas FSR4. Outras resolucoes causaram crash observado; use 1920x1080.'
}

$dataSeeds = @()
if ($PSBoundParameters.ContainsKey('SeedDataRoot')) {
    $SeedDataRoot = Get-SafePath $SeedDataRoot 'Directory'
    Assert-Separate $RuntimeRoot $SeedDataRoot
    if (Test-Inside $SeedDataRoot $gameDir) { throw 'SeedDataRoot deve conter dados persistentes, fora da instalacao do jogo.' }
    foreach ($title in Get-ChildItem -Force -LiteralPath $SeedDataRoot) {
        if ($title.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Seed contem reparse point.' }
        if ($title.PSIsContainer -and $title.Name -match '^[0-9A-Fa-f]{8}$') {
            foreach ($name in @('saves', 'storage', 'settings')) {
                $source = Join-Path $title.FullName $name
                if (Test-Path -LiteralPath $source) {
                    $source = Get-SafePath $source 'Directory'
                    [void]@(Get-Tree $source)
                    $dataSeeds += [pscustomobject]@{ source = $source; relative = "$($title.Name)\$name" }
                }
            }
        }
    }
    if ($dataSeeds.Count -eq 0) { throw 'SeedDataRoot nao contem <title-id>\saves, storage ou settings.' }
}
if ($PSBoundParameters.ContainsKey('SeedShaderCacheRoot')) {
    $SeedShaderCacheRoot = Get-SafePath $SeedShaderCacheRoot 'Directory'
    Assert-Separate $RuntimeRoot $SeedShaderCacheRoot
    if (Test-Inside $SeedShaderCacheRoot $gameDir) { throw 'SeedShaderCacheRoot deve ficar fora da instalacao do jogo.' }
    [void]@(Get-Tree $SeedShaderCacheRoot)
}
if ($PSBoundParameters.ContainsKey('SeedPipelineCacheRoot')) {
    $SeedPipelineCacheRoot = Get-SafePath $SeedPipelineCacheRoot 'Directory'
    Assert-Separate $RuntimeRoot $SeedPipelineCacheRoot
    if (Test-Inside $SeedPipelineCacheRoot $gameDir) { throw 'SeedPipelineCacheRoot deve ficar fora da instalacao do jogo.' }
    [void]@(Get-Tree $SeedPipelineCacheRoot)
}

$sessionId = [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssfffZ') + '-' + [Guid]::NewGuid().ToString('N')
$sessionDir = Join-Path $RuntimeRoot $sessionId
$sessionPath = Join-Path $sessionDir 'session.json'
$clients = @(foreach ($number in 1..2) {
    $root = Join-Path $sessionDir "client-$number"
    [ordered]@{
        client = $number; root = $root; data_dir = (Join-Path $root 'data'); cache_dir = (Join-Path $root 'cache')
        stdout = (Join-Path $root 'logs\stdout.log'); stderr = (Join-Path $root 'logs\stderr.log')
        status_file = (Join-Path $root 'status.json'); plan_file = (Join-Path $root 'client-plan.json')
        pid = $null; pid_kind = 'powershell_bootstrap'; launcher_pid = $null
        runtime_pid = $null; runtime_observation = 'not_observed'
        status = 'planned'
    }
})
$manifest = [ordered]@{
    schema_version = 1; session_id = $sessionId; created_utc = [DateTime]::UtcNow.ToString('o')
    runtime_only = $true; game_adapter = 'not_implemented'; status = 'planned'; dry_run = [bool]$DryRun
    manifest_path = $sessionPath; runtime_root = $RuntimeRoot; runtime_repo = $RuntimeRepo
    build = 'diag'; exe = (Get-Identity $Exe); launcher = (Get-Identity $Launcher); runtime = (Get-Identity $runtimeBinary)
    console = $Console; output = $effectiveMore.VICTORY_OUTPUT
    auto_start_requested = [bool]$AutoStart
    process_priority = $(if ($effectiveMore.VICTORY_PROCESS_PRIORITY -in @('normal', '0')) { $effectiveMore.VICTORY_PROCESS_PRIORITY } else { 'explicit_override' })
    more_keys = @($effectiveMore.Keys | Sort-Object); cache_policy = 'private_per_client_no_shared_writes'
    seed_data_root = $SeedDataRoot; seed_data_subdirs = @($dataSeeds | ForEach-Object { $_.relative })
    seed_shader_cache_root = $SeedShaderCacheRoot; clients = $clients
    seed_pipeline_cache_root = $SeedPipelineCacheRoot
    status_semantics = 'session=dispatch snapshot; clients[*].status_file=launcher lifecycle and runtime observation; no gameplay assertion'
}
if ($DryRun) { return [pscustomobject]$manifest }

# Toda validacao acima e somente leitura. Criar uma sessao exclusiva, sem reutilizar dados.
[void][IO.Directory]::CreateDirectory($RuntimeRoot)
$null = New-Item -ItemType Directory -Path $sessionDir -ErrorAction Stop
$manifest.status = 'preparing'
Write-Json $sessionPath $manifest

$bootstrap = @'
param([Parameter(Mandatory=$true)][string]$ClientPlan)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$plan = Get-Content -Raw -Encoding UTF8 -LiteralPath $ClientPlan | ConvertFrom-Json
$state = [ordered]@{
    runtime_only = $true; game_adapter = 'not_implemented'; client = $plan.client
    pid = $PID; pid_kind = 'powershell_bootstrap'; launcher_pid = $null
    runtime_pid = $null; runtime_observation = 'not_observed'; status = 'bootstrap_running'
    started_utc = [DateTime]::UtcNow.ToString('o'); ended_utc = $null; exit_code = $null
    stdout = $plan.stdout; stderr = $plan.stderr; error_type = $null
}
function Save-State {
    $temp = $plan.status_file + '.tmp'
    [IO.File]::WriteAllText($temp, ($state | ConvertTo-Json -Depth 5), [Text.UTF8Encoding]::new($false))
    if ([IO.File]::Exists($plan.status_file)) { [IO.File]::Replace($temp, $plan.status_file, $plan.status_file + '.previous') }
    else { [IO.File]::Move($temp, $plan.status_file) }
}
$code = 1
$worker = $null
$outFile = $null
$errFile = $null
try {
    # Somente este filho e seus descendentes recebem o ambiente configurado.
    foreach ($entry in @(Get-ChildItem Env:VICTORY_*)) { Remove-Item -LiteralPath ('Env:' + $entry.Name) }
    foreach ($entry in $plan.environment.PSObject.Properties) {
        [Environment]::SetEnvironmentVariable($entry.Name, [string]$entry.Value, 'Process')
    }
    Save-State
    $workerCode = @"
`$ErrorActionPreference = 'Stop'
`$ProgressPreference = 'SilentlyContinue'
try {
    `$p = Get-Content -Raw -Encoding UTF8 -LiteralPath '$($ClientPlan.Replace("'", "''"))' | ConvertFrom-Json
    `$options = @{}
    foreach (`$entry in `$p.more.PSObject.Properties) { `$options[`$entry.Name] = [string]`$entry.Value }
    `$global:LASTEXITCODE = 0
    & `$p.launcher -Exe `$p.exe -Repo `$p.repo -Build diag -Console `$p.console -More `$options
    if (-not `$? -and `$LASTEXITCODE -eq 0) { exit 1 }
    exit `$LASTEXITCODE
} catch {
    [Console]::Error.WriteLine('VITA launcher invocation failed.')
    exit 1
}
"@
    $info = [Diagnostics.ProcessStartInfo]::new()
    $info.FileName = $plan.powershell
    $info.Arguments = '-NoLogo -NoProfile -NonInteractive -OutputFormat Text -ExecutionPolicy Bypass -WindowStyle Hidden -EncodedCommand ' + [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($workerCode))
    $info.UseShellExecute = $false
    $info.CreateNoWindow = $true
    $info.WindowStyle = [Diagnostics.ProcessWindowStyle]::Hidden
    $info.WorkingDirectory = $plan.repo
    $info.RedirectStandardOutput = $true
    $info.RedirectStandardError = $true
    # Bombear ambos os pipes assincronamente no bootstrap, que vive ate o launcher
    # terminar. O host que despachou o par pode sair; nenhum handle de log depende dele.
    $outFile = [IO.File]::Open($plan.stdout, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::Read)
    $errFile = [IO.File]::Open($plan.stderr, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::Read)
    $worker = [Diagnostics.Process]::Start($info)
    $state.launcher_pid = $worker.Id
    $state.status = 'launcher_running'
    Save-State
    $outTask = $worker.StandardOutput.BaseStream.CopyToAsync($outFile)
    $errTask = $worker.StandardError.BaseStream.CopyToAsync($errFile)
    do {
        if ($null -eq $state.runtime_pid) {
            try {
                foreach ($candidate in @(Get-CimInstance Win32_Process -Filter "ParentProcessId = $($worker.Id) AND Name = 'victory.exe'" -ErrorAction Stop)) {
                    if ($candidate.ExecutablePath -ieq $plan.runtime_binary) {
                        $state.runtime_pid = [int]$candidate.ProcessId
                        $state.runtime_observation = 'observed_child_process'
                        Save-State
                        break
                    }
                }
            } catch { $state.runtime_observation = 'process_query_unavailable' }
        }
    } while (-not $worker.WaitForExit(500))
    $worker.WaitForExit()
    $outTask.GetAwaiter().GetResult()
    $errTask.GetAwaiter().GetResult()
    $code = $worker.ExitCode
    $state.status = if ($code -eq 0) { 'launcher_exited' } else { 'launcher_failed' }
} catch {
    # Nao serializar mensagens arbitrarias que possam conter valores de More/ambiente.
    $state.status = 'bootstrap_failed'
    $state.error_type = $_.Exception.GetType().FullName
    [Console]::Error.WriteLine('VITA bootstrap failed; consult status.json (error_type).')
} finally {
    if ($null -ne $outFile) { $outFile.Dispose() }
    if ($null -ne $errFile) { $errFile.Dispose() }
    if ($null -ne $worker) { $worker.Dispose() }
    $state.exit_code = $code
    $state.ended_utc = [DateTime]::UtcNow.ToString('o')
    Save-State
}
exit $code
'@
$bootstrapPath = Join-Path $sessionDir 'bootstrap.ps1'
try {
    [IO.File]::WriteAllText($bootstrapPath, $bootstrap, [Text.UTF8Encoding]::new($false))
    # Preparar ambos antes de iniciar qualquer processo, inclusive todas as copias.
    foreach ($client in $clients) {
        foreach ($folder in @('data', 'cache', 'logs', 'temp', 'appdata', 'localappdata')) {
            [void][IO.Directory]::CreateDirectory((Join-Path $client.root $folder))
        }
        foreach ($seed in $dataSeeds) { Copy-NewTree $seed.source (Join-Path $client.data_dir $seed.relative) }
        if ($SeedShaderCacheRoot) { Copy-NewTree $SeedShaderCacheRoot (Join-Path $client.cache_dir 'shaders') }
        if ($SeedPipelineCacheRoot) { Copy-NewTree $SeedPipelineCacheRoot (Join-Path $client.cache_dir 'pipelines') }
        $configPath = Join-Path $client.root 'victory.toml'
        # Paths ficam no ambiente; arquivo minimo evita herdar victory.toml do repo.
        [IO.File]::WriteAllText($configPath, "[paths]`ntest_titles = []`n", [Text.UTF8Encoding]::new($false))
        $plan = [ordered]@{
            client = $client.client; exe = $Exe; launcher = $Launcher; repo = $RuntimeRepo; console = $Console
            powershell = $powershell; runtime_binary = $runtimeBinary
            more = $effectiveMore; stdout = $client.stdout; stderr = $client.stderr; status_file = $client.status_file
            environment = [ordered]@{
                VICTORY_CONFIG = $configPath; VICTORY_GAME_DIR = $gameDir
                VICTORY_DATA_DIR = $client.data_dir; VICTORY_CACHE_DIR = $client.cache_dir
                APPDATA = (Join-Path $client.root 'appdata'); LOCALAPPDATA = (Join-Path $client.root 'localappdata')
                TEMP = (Join-Path $client.root 'temp'); TMP = (Join-Path $client.root 'temp')
            }
        }
        Write-Json $client.plan_file $plan
        $client.status = 'prepared'
    }
    foreach ($client in $clients) {
        # EncodedCommand evita a dupla interpretacao de espacos, aspas, $ e &.
        $command = "& '" + $bootstrapPath.Replace("'", "''") + "' -ClientPlan '" + $client.plan_file.Replace("'", "''") + "'"
        $encoded = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($command))
        $info = [Diagnostics.ProcessStartInfo]::new()
        $info.FileName = $powershell
        $info.Arguments = '-NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -WindowStyle Hidden -EncodedCommand ' + $encoded
        $info.UseShellExecute = $false
        $info.CreateNoWindow = $true
        $info.WindowStyle = [Diagnostics.ProcessWindowStyle]::Hidden
        $info.WorkingDirectory = $client.root
        $process = [Diagnostics.Process]::Start($info)
        $client.pid = $process.Id
        $client.status = 'launcher_dispatched'
        $process.Dispose()
        Write-Json $sessionPath $manifest
    }
    # Observacao limitada, sem iniciar ferramentas externas ou tocar em processos alheios.
    $deadline = [DateTime]::UtcNow.AddSeconds(2)
    do {
        foreach ($client in $clients) {
            if (Test-Path -LiteralPath $client.status_file) {
                try {
                    $observed = Get-Content -Raw -Encoding UTF8 -LiteralPath $client.status_file | ConvertFrom-Json
                    $client.launcher_pid = $observed.launcher_pid
                    $client.runtime_pid = $observed.runtime_pid
                    $client.runtime_observation = $observed.runtime_observation
                } catch { $client.runtime_observation = 'status_temporarily_unavailable' }
            }
        }
        if (@($clients | Where-Object { $null -eq $_.runtime_pid }).Count -eq 0) { break }
        Start-Sleep -Milliseconds 100
    } while ([DateTime]::UtcNow -lt $deadline)
    $manifest.status = 'dispatch_complete'
} catch {
    $manifest.status = 'dispatch_failed'
    # Pode haver um launcher proprio vivo; preserva pid/logs, nunca mata processos.
    throw
} finally { Write-Json $sessionPath $manifest }
[pscustomobject]$manifest
