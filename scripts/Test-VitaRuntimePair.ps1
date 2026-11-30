<#
.SYNOPSIS
Teste sintetico Windows PowerShell 5.1: nunca usa o jogo ou o launcher real.
.DESCRIPTION
Cria fixtures em pasta temporaria exclusiva. Inicia PowerShells ocultos com launcher
fake; verifica DryRun, isolamento, More, seeds, logs apos saida do despachante,
status de sucesso/falha e ambiente do neto. Libera os fakes por arquivo e, se
necessario, encerra somente handles de processos proprios previamente registrados.
Remove somente a raiz temporaria validada do teste. Nao requer Pester.
#>
[CmdletBinding()]
param()
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$scriptPath = Join-Path $PSScriptRoot 'Start-VitaRuntimePair.ps1'
$powershell = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
$tempBase = [IO.Path]::GetFullPath([IO.Path]::GetTempPath()).TrimEnd('\')
$testRoot = Join-Path $tempBase ("VITA pair teste [espaco] a'b & `$ literal-" + [Guid]::NewGuid().ToString('N'))
$owned = [Collections.Generic.List[Diagnostics.Process]]::new()
$ownedLaunchers = [Collections.Generic.List[Diagnostics.Process]]::new()
$savedEnv = @{}
$checks = 0

function Assert([bool]$Condition, [string]$Message) {
    if (-not $Condition) { throw "ASSERT: $Message" }
    $script:checks++
}
function Put([string]$Path, [string]$Content) {
    [void][IO.Directory]::CreateDirectory((Split-Path -Parent $Path))
    [IO.File]::WriteAllText($Path, $Content, [Text.UTF8Encoding]::new($false))
}
function Read-Json([string]$Path) { Get-Content -Raw -Encoding UTF8 -LiteralPath $Path | ConvertFrom-Json }
function Wait-For([scriptblock]$Condition, [string]$Message) {
    $until = [DateTime]::UtcNow.AddSeconds(15)
    while (-not (& $Condition)) {
        if ([DateTime]::UtcNow -gt $until) { throw "Timeout: $Message" }
        Start-Sleep -Milliseconds 100
    }
}
function Start-Owned([string]$Command) {
    $encoded = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($Command))
    $info = [Diagnostics.ProcessStartInfo]::new()
    $info.FileName = $powershell
    $info.Arguments = '-NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -WindowStyle Hidden -EncodedCommand ' + $encoded
    $info.UseShellExecute = $false
    $info.CreateNoWindow = $true
    $info.WindowStyle = [Diagnostics.ProcessWindowStyle]::Hidden
    $process = [Diagnostics.Process]::Start($info)
    # Obter/preservar o handle agora evita confundir um PID reutilizado na limpeza.
    $null = $process.Handle
    $script:owned.Add($process)
    return $process
}
function Register-Launchers($Session) {
    foreach ($client in $Session.clients) {
        try { $process = [Diagnostics.Process]::GetProcessById([int]$client.pid) }
        catch {
            $details = @($client.status_file, $client.stderr) | ForEach-Object {
                if (Test-Path -LiteralPath $_) { Get-Content -Raw -LiteralPath $_ }
            }
            throw ('Bootstrap saiu cedo: ' + ($details -join ' | '))
        }
        $null = $process.Handle
        $script:owned.Add($process)
        $script:ownedLaunchers.Add($process)
        $state = Read-Json $client.status_file
        $worker = [Diagnostics.Process]::GetProcessById([int]$state.launcher_pid)
        $null = $worker.Handle
        $script:owned.Add($worker)
    }
}
function Expect-Rejected([hashtable]$Arguments, [string]$Message) {
    $rejected = $false
    try { $null = & $scriptPath @Arguments -DryRun } catch { $rejected = $true }
    Assert $rejected $Message
}

try {
    [void][IO.Directory]::CreateDirectory($testRoot)
    $fakeExe = Join-Path $testRoot 'game fixture\synthetic.exe'
    $fakeRepo = Join-Path $testRoot 'runtime repo'
    $fakeLauncher = Join-Path $testRoot 'launcher fake.ps1'
    $runtimeRoot = Join-Path $testRoot 'sessoes'
    $seedRoot = Join-Path $testRoot 'dados origem'
    $shaderRoot = Join-Path $testRoot 'shaders origem'
    $pipelineRoot = Join-Path $testRoot 'pipelines origem'
    Put $fakeExe 'NOT AN EXECUTABLE - never execute'
    Put (Join-Path $fakeRepo 'Cargo.toml') '# synthetic repo'
    Put (Join-Path $fakeRepo 'target\diag\victory.exe') 'NOT AN EXECUTABLE - fake launcher never executes it'
    Put (Join-Path $seedRoot '7952987A\saves\slot 1\save.dat') 'save-original'
    Put (Join-Path $seedRoot '7952987A\storage\settings.bin') 'settings-original'
    Put (Join-Path $seedRoot '7952987A\temp\do-not-copy.dat') 'temporary-original'
    Put (Join-Path $shaderRoot 'ab\shader [1].bin') 'shader-original'
    Put (Join-Path $pipelineRoot 'host-pipelines.bin') 'synthetic-pipeline-original'
    Put $fakeLauncher @'
param([string]$Exe, [string]$Repo, [string]$Build, [string]$Console, [hashtable]$More)
$ErrorActionPreference = 'Stop'
# Imita a remocao de VICTORY_OUTPUT do launcher real, antes de aplicar More.
$paths = @('VICTORY_CONFIG', 'VICTORY_GAME_DIR', 'VICTORY_CACHE_DIR', 'VICTORY_DATA_DIR')
foreach ($entry in @(Get-ChildItem Env:VICTORY_*)) {
    if ($entry.Name -notin $paths) { Remove-Item -LiteralPath ('Env:' + $entry.Name) }
}
foreach ($key in $More.Keys) { [Environment]::SetEnvironmentVariable($key, [string]$More[$key], 'Process') }
$report = [ordered]@{
    pid = $PID; exe = $Exe; repo = $Repo; build = $Build; console = $Console; more = $More
    data = $env:VICTORY_DATA_DIR; cache = $env:VICTORY_CACHE_DIR; config = $env:VICTORY_CONFIG
    game = $env:VICTORY_GAME_DIR; appdata = $env:APPDATA; localappdata = $env:LOCALAPPDATA
    temp = $env:TEMP; tmp = $env:TMP; output = $env:VICTORY_OUTPUT; priority = $env:VICTORY_PROCESS_PRIORITY
    port = $env:VICTORY_PORT_CBV
}
[IO.File]::WriteAllText((Join-Path $env:VICTORY_DATA_DIR 'fake.json'), ($report | ConvertTo-Json -Depth 6))
'stdout-before-release'
[Console]::Error.WriteLine('stderr-before-release')
$grandchild = @"
`$r = @{ data = `$env:VICTORY_DATA_DIR; cache = `$env:VICTORY_CACHE_DIR; output = `$env:VICTORY_OUTPUT; priority = `$env:VICTORY_PROCESS_PRIORITY; pid = `$PID }
[IO.File]::WriteAllText((Join-Path `$env:VICTORY_DATA_DIR 'grandchild.json'), (`$r | ConvertTo-Json))
[Console]::Out.WriteLine('native-stdout')
[Console]::Error.WriteLine('native-stderr')
"@
$encoded = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($grandchild))
& (Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe') -NoLogo -NoProfile -NonInteractive -WindowStyle Hidden -EncodedCommand $encoded
$until = [DateTime]::UtcNow.AddSeconds(20)
while (-not (Test-Path -LiteralPath (Join-Path $env:VICTORY_DATA_DIR 'release')) -and [DateTime]::UtcNow -lt $until) {
    Start-Sleep -Milliseconds 100
}
'stdout-after-release'
[Console]::Error.WriteLine('stderr-after-release')
if ($More.ContainsKey('VICTORY_SYNTHETIC_EXIT')) { exit ([int]$More.VICTORY_SYNTHETIC_EXIT) }
exit 0
'@
    $argsBase = @{ Exe = $fakeExe; Launcher = $fakeLauncher; RuntimeRepo = $fakeRepo; RuntimeRoot = $runtimeRoot }
    $seeded = $argsBase.Clone()
    $seeded.SeedDataRoot = $seedRoot
    $seeded.SeedShaderCacheRoot = $shaderRoot
    $seeded.SeedPipelineCacheRoot = $pipelineRoot
    $seeded.AutoStart = $true
    $seedBefore = @((Get-ChildItem -Recurse -File -LiteralPath $seedRoot), (Get-ChildItem -Recurse -File -LiteralPath $shaderRoot), (Get-ChildItem -Recurse -File -LiteralPath $pipelineRoot)) |
        ForEach-Object { $_ } | ForEach-Object { [pscustomobject]@{ path = $_.FullName; hash = (Get-FileHash -LiteralPath $_.FullName).Hash } }
    $environmentBefore = @{}
    foreach ($name in @('VICTORY_PORT_CBV', 'VICTORY_OUTPUT', 'VICTORY_CONFIG')) {
        $savedEnv[$name] = [Environment]::GetEnvironmentVariable($name, 'Process')
        [Environment]::SetEnvironmentVariable($name, 'parent-sentinel', 'Process')
    }
    foreach ($item in Get-ChildItem Env:) { $environmentBefore[$item.Name] = $item.Value }

    $treeBefore = @(Get-ChildItem -Recurse -Force -LiteralPath $testRoot).Count
    $dry = & $scriptPath @seeded -DryRun
    Assert ($dry.dry_run -and $dry.clients.Count -eq 2) 'DryRun planeja dois clientes'
    Assert (-not (Test-Path -LiteralPath $runtimeRoot)) 'DryRun nao cria RuntimeRoot'
    Assert (@(Get-ChildItem -Recurse -Force -LiteralPath $testRoot).Count -eq $treeBefore) 'DryRun nao grava nem copia arquivos'
    Assert ($dry.console -eq 'series-s' -and $dry.output -eq '1920x1080' -and $dry.process_priority -eq 'normal') 'defaults conservadores'
    Assert (@($dry.more_keys | Where-Object { $_ -like 'VICTORY_PORT_*' }).Count -eq 0) 'nenhum port implicito'
    Assert ($dry.runtime_only -and $dry.game_adapter -eq 'not_implemented') 'identificacao honesta'
    Assert ($dry.auto_start_requested -and $dry.more_keys -contains 'VICTORY_KEYS') 'AutoStart usa API de input do runtime'
    Assert ($dry.runtime.sha256.Length -eq 64 -and $dry.exe.sha256.Length -eq 64) 'hashes registrados'

    foreach ($bad in @(
        @{ RuntimeRoot = (Join-Path $fakeRepo 'bad') },
        @{ RuntimeRoot = (Join-Path (Split-Path -Parent $fakeExe) 'bad') },
        @{ RuntimeRoot = (Join-Path $PSScriptRoot 'bad') },
        @{ RuntimeRoot = (Join-Path $testRoot 'bad. ') },
        @{ RuntimeRoot = 'relative path' },
        @{ Exe = (Join-Path $testRoot 'missing.exe') },
        @{ More = @{ VICTORY_DATA_DIR = 'bad' } },
        @{ More = @{ VICTORY_CONFIG = 'bad' } },
        @{ More = @{ VICTORY_OUTPUT = '123x456' } },
        @{ Output = '1280x720' },
        @{ More = @{ VICTORY_OUTPUT = '1664x936' } },
        @{ More = @{ BAD_KEY = 'bad' } },
        @{ SeedDataRoot = '' }
        @{ SeedPipelineCacheRoot = '' }
        @{ AutoStart = $true; More = @{ VICTORY_KEYS = '1:Enter' } }
    )) {
        $invalid = $argsBase.Clone()
        foreach ($key in $bad.Keys) { $invalid[$key] = $bad[$key] }
        Expect-Rejected $invalid ('argumento/caminho invalido rejeitado: ' + ($bad | ConvertTo-Json -Compress))
    }
    # Junction: rejeicao antes de qualquer copia, sem seguir o destino na limpeza.
    $junctionPath = Join-Path $testRoot 'junction'
    $junction = New-Item -ItemType Junction -Path $junctionPath -Target ([Management.Automation.WildcardPattern]::Escape($seedRoot))
    try {
        $invalid = $argsBase.Clone()
        $invalid.RuntimeRoot = Join-Path $junctionPath 'bad'
        Expect-Rejected $invalid 'junction no RuntimeRoot rejeitada'
        $invalid = $argsBase.Clone()
        $invalid.SeedDataRoot = $junctionPath
        Expect-Rejected $invalid 'junction no seed rejeitada'
    } finally { [IO.Directory]::Delete($junction.FullName) }

    # Um processo externo ao par, criado pelo teste, deve sobreviver intacto.
    $sentinel = Start-Owned 'Start-Sleep -Seconds 45'
    # Despachar em OUTRO host e deixa-lo sair antes de liberar os fakes: valida
    # que o redirecionamento dos logs nao depende da vida do processo pai.
    $resultPath = Join-Path $testRoot 'result.json'
    $requestPath = Join-Path $testRoot 'request.json'
    Put $requestPath ($seeded | ConvertTo-Json -Depth 5)
    $hostCommand = @'
$ErrorActionPreference = 'Stop'
try {
$request = Get-Content -Raw -LiteralPath '__REQUEST__' | ConvertFrom-Json
$arguments = @{}
foreach ($p in $request.PSObject.Properties) { $arguments[$p.Name] = $p.Value }
$result = & '__SCRIPT__' @arguments
[IO.File]::WriteAllText('__RESULT__', ($result | ConvertTo-Json -Depth 12))
} catch {
    [IO.File]::WriteAllText('__RESULT__.error', ($_ | Out-String))
    exit 1
}
'@
    $hostCommand = $hostCommand.Replace('__REQUEST__', $requestPath.Replace("'", "''")).Replace('__SCRIPT__', $scriptPath.Replace("'", "''")).Replace('__RESULT__', $resultPath.Replace("'", "''"))
    $dispatcher = Start-Owned $hostCommand
    Assert ($dispatcher.WaitForExit(15000)) 'host despachante terminou'
    if (Test-Path -LiteralPath ($resultPath + '.error')) { throw (Get-Content -Raw -LiteralPath ($resultPath + '.error')) }
    Assert ($dispatcher.ExitCode -eq 0) 'host despachante saiu normalmente'
    $session = Read-Json $resultPath
    Register-Launchers $session
    Assert ($session.clients[0].pid -ne $session.clients[1].pid) 'dois PIDs distintos'
    Assert ($session.status -eq 'dispatch_complete') 'despacho registrado'
    Assert (-not $sentinel.HasExited) 'processo externo ao par preservado'

    foreach ($client in $session.clients) {
        $fakePath = Join-Path $client.data_dir 'fake.json'
        $grandchildPath = Join-Path $client.data_dir 'grandchild.json'
        Wait-For { Test-Path -LiteralPath $grandchildPath } 'observacao do neto'
        $report = Read-Json $fakePath
        $grandchild = Read-Json $grandchildPath
        Assert ($report.pid -eq $client.launcher_pid) 'manifest identifica PID do launcher'
        Assert ($report.exe -eq $fakeExe -and $report.repo -eq $fakeRepo) 'espacos, colchetes, apostrofo, dolar e & preservados'
        Assert ($report.build -eq 'diag' -and $report.console -eq 'series-s') 'argumentos repassados'
        Assert ($report.data -eq $client.data_dir -and $report.cache -eq $client.cache_dir) 'paths privados aplicados'
        Assert ($report.output -eq '1920x1080' -and $report.priority -eq 'normal') 'More aplicado depois da limpeza do launcher'
        Assert ($report.more.VICTORY_RESIDENCY -eq '1' -and $report.more.VICTORY_RESIDENCY_LIMITED -eq '1') 'admissao de memoria ativada nos dois clientes'
        Assert ($report.more.VICTORY_KEYS -eq '5:Enter,10:Enter,15:Enter,20:Enter') 'sequencia de inicio explicita repassada ao runtime diag'
        Assert ([string]::IsNullOrEmpty($report.port)) 'port do pai nao herdado'
        Assert ($grandchild.data -eq $client.data_dir -and $grandchild.output -eq '1920x1080') 'neto herda ambiente correto'
        Assert ($report.temp -eq (Join-Path $client.root 'temp') -and $report.tmp -eq $report.temp) 'TEMP/TMP privados'
        Assert ($report.appdata -eq (Join-Path $client.root 'appdata') -and $report.localappdata -eq (Join-Path $client.root 'localappdata')) 'AppData privado'
        Assert ($report.config -eq (Join-Path $client.root 'victory.toml')) 'config explicito privado'
        Assert ((Get-Content -Raw -LiteralPath (Join-Path $client.data_dir '7952987A\saves\slot 1\save.dat')) -eq 'save-original') 'save copiado'
        Assert (-not (Test-Path -LiteralPath (Join-Path $client.data_dir '7952987A\temp'))) 'temp da origem nao copiado'
        Assert ((Get-Content -Raw -LiteralPath (Join-Path $client.cache_dir 'shaders\ab\shader [1].bin')) -eq 'shader-original') 'shader copiado'
        Assert ((Get-Content -Raw -LiteralPath (Join-Path $client.cache_dir 'pipelines\host-pipelines.bin')) -eq 'synthetic-pipeline-original') 'pipeline copiado para destino privado'
        Put (Join-Path $client.data_dir '7952987A\storage\settings.bin') 'private-change'
        Put (Join-Path $client.data_dir 'release') 'release'
    }
    foreach ($process in $ownedLaunchers) { Assert ($process.WaitForExit(10000)) 'launcher proprio saiu' }
    foreach ($client in $session.clients) {
        $state = Read-Json $client.status_file
        Assert ($state.status -eq 'launcher_exited' -and $state.exit_code -eq 0 -and $state.ended_utc) 'status final de sucesso'
        $stdout = Get-Content -Raw -LiteralPath $client.stdout
        $stderr = Get-Content -Raw -LiteralPath $client.stderr
        Assert ($stdout -match 'stdout-before-release' -and $stdout -match 'stdout-after-release' -and $stdout -match 'native-stdout') 'stdout sobrevive ao despachante'
        Assert ($stderr -match 'stderr-before-release' -and $stderr -match 'stderr-after-release' -and $stderr -match 'native-stderr') 'stderr separado e persistente'
        Assert ($client.runtime_pid -eq $null -and $client.pid_kind -eq 'powershell_bootstrap') 'fake nao e apresentado como runtime'
    }

    $explicit = $argsBase.Clone()
    $explicit.Console = 'series-x'
    $explicit.More = @{ VICTORY_PORT_CBV = '1'; VICTORY_OUTPUT = '1664x936'; VICTORY_SYNTHETIC_EXIT = '7'; VICTORY_SYNTHETIC_TEXT = "literal ' `$ & ; [valor]" }
    $failed = & $scriptPath @explicit
    Register-Launchers $failed
    foreach ($client in $failed.clients) {
        $fakePath = Join-Path $client.data_dir 'fake.json'
        Wait-For { Test-Path -LiteralPath $fakePath } 'fake com More explicito'
        $report = Read-Json $fakePath
        Assert ($report.port -eq '1' -and $report.output -eq '1664x936') 'ports/resolucao somente por opcao explicita'
        Assert ($report.more.VICTORY_SYNTHETIC_TEXT -eq $explicit.More.VICTORY_SYNTHETIC_TEXT) 'More preserva texto literal'
        Assert (-not ((Get-Content -Raw -LiteralPath $failed.manifest_path).Contains($explicit.More.VICTORY_SYNTHETIC_TEXT))) 'manifest nao grava valores customizados'
        Assert (-not (Test-Path -LiteralPath (Join-Path $client.data_dir '7952987A'))) 'sem seed implicito'
        Put (Join-Path $client.data_dir 'release') 'release'
    }
    foreach ($process in $ownedLaunchers) { Assert ($process.WaitForExit(10000)) 'todos os launchers proprios sairam' }
    foreach ($client in $failed.clients) {
        $state = Read-Json $client.status_file
        Assert ($state.status -eq 'launcher_failed' -and $state.exit_code -eq 7) 'codigo nao zero preservado'
    }
    foreach ($entry in $seedBefore) {
        Assert ((Get-FileHash -LiteralPath $entry.path).Hash -eq $entry.hash) 'origem do seed intacta'
    }
    $currentEnv = @(Get-ChildItem Env:)
    Assert ($currentEnv.Count -eq $environmentBefore.Count) 'quantidade de variaveis do pai preservada'
    foreach ($entry in $currentEnv) {
        if ($entry.Value -cne $environmentBefore[$entry.Name]) { throw "Ambiente pai alterado: $($entry.Name)" }
    }
    Assert (-not $sentinel.HasExited) 'sentinela externa continua viva ao final'
    Write-Output "PASS: $checks verificacoes sinteticas; nenhum jogo executado."
} finally {
    # Primeiro solicitar saida normal aos fakes; nunca pesquisar/matar por nome.
    if (Test-Path -LiteralPath $testRoot) {
        foreach ($file in @(Get-ChildItem -Recurse -File -Filter 'fake.json' -LiteralPath $testRoot)) {
            Put (Join-Path $file.DirectoryName 'release') 'release'
        }
    }
    foreach ($process in $owned) {
        try {
            if (-not $process.HasExited -and -not $process.WaitForExit(1000)) {
                $process.Kill()
                [void]$process.WaitForExit(5000)
            }
        } finally { $process.Dispose() }
    }
    foreach ($name in $savedEnv.Keys) { [Environment]::SetEnvironmentVariable($name, $savedEnv[$name], 'Process') }
    $resolvedCleanup = [IO.Path]::GetFullPath($testRoot)
    if (-not $resolvedCleanup.StartsWith($tempBase + '\', [StringComparison]::OrdinalIgnoreCase) -or
        (Split-Path -Leaf $resolvedCleanup) -notlike 'VITA pair teste *') { throw 'Limpeza fora da raiz temporaria recusada.' }
    if (Test-Path -LiteralPath $resolvedCleanup) { Remove-Item -Recurse -Force -LiteralPath $resolvedCleanup }
}
