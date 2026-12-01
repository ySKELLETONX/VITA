<#
  Empacota e atualiza o servidor VITA com conferencia e volta automatica.

  Update-VitaServer.ps1 -Pack [-Out pasta]
      Gera vita-server-<data>.zip e o arquivo .sha256 ao lado, a partir de artifacts\server
      (sem configuracao, banco nem token).

  Update-VitaServer.ps1 -Package vita-server-X.zip -Sha256 <hash> [-Folder pasta] [-Status http://127.0.0.1:7788]
      Confere o hash, recusa caminhos fora da pasta, guarda a versao atual e o banco, troca os
      arquivos, inicia o servidor novo e espera /readyz. Se ele nao subir, tudo volta como estava.
      O servidor precisa estar parado. O hash deve vir de fonte confiavel, nao de dentro do zip.
#>
[CmdletBinding(DefaultParameterSetName = 'Update')]
param(
    [Parameter(Mandatory, ParameterSetName = 'Pack')][switch]$Pack,
    [Parameter(ParameterSetName = 'Pack')][string]$Out = (Get-Location).Path,
    [Parameter(Mandatory, ParameterSetName = 'Update')][string]$Package,
    [Parameter(Mandatory, ParameterSetName = 'Update')][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$Sha256,
    [string]$Folder = (Join-Path (Split-Path $PSScriptRoot -Parent) 'artifacts\server'),
    [Parameter(ParameterSetName = 'Update')][string]$Status = 'http://127.0.0.1:7788',
    [Parameter(ParameterSetName = 'Update')][int]$Seconds = 20
)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression, System.IO.Compression.FileSystem
# O que pertence ao programa; configuracao, banco e backups nunca entram nem saem.
$owned = 'vita-server.exe', 'vita-directory.exe', 'vita-tls.exe', 'gamemodes'
function Test-Owned([string]$Name) {
    $first = ($Name -replace '\\', '/').Split('/')[0]
    return $owned -contains $first
}

if ($Pack) {
    $version = Get-Date -f yyyyMMdd-HHmmss
    New-Item -ItemType Directory -Force $Out | Out-Null
    $zip = Join-Path $Out "vita-server-$version.zip"
    if (-not (Test-Path (Join-Path $Folder 'vita-server.exe'))) { throw "vita-server.exe nao esta em $Folder." }
    $archive = [IO.Compression.ZipFile]::Open($zip, 'Create')
    try {
        # Nomes a partir do proprio item: o caminho pode vir na forma curta (NOME~1) e na longa.
        foreach ($item in Get-ChildItem $Folder | Where-Object { $owned -contains $_.Name }) {
            $files = if ($item.PSIsContainer) { Get-ChildItem $item.FullName -Recurse -File } else { $item }
            foreach ($file in $files) {
                $name = $item.Name + ($file.FullName.Substring($item.FullName.Length) -replace '\\', '/')
                [void][IO.Compression.ZipFileExtensions]::CreateEntryFromFile($archive, $file.FullName, $name, 'Optimal')
            }
        }
    } finally { $archive.Dispose() }
    $hash = (Get-FileHash $zip -Algorithm SHA256).Hash.ToLower()
    [IO.File]::WriteAllText("$zip.sha256", "$hash  $(Split-Path $zip -Leaf)`n")
    [pscustomobject]@{ Package = $zip; Sha256 = $hash }
    return
}

$actual = (Get-FileHash -LiteralPath $Package -Algorithm SHA256).Hash
if ($actual -ne $Sha256) { throw "O pacote nao confere: $actual. Nada foi alterado." }
$folderPath = (Resolve-Path $Folder).Path
$folderPath = (Get-Item $folderPath).FullName
$running = Get-CimInstance Win32_Process -Filter "Name='vita-server.exe'" | Where-Object { $_.ExecutablePath -and (Split-Path $_.ExecutablePath) -eq $folderPath }
if ($running) { throw "Pare o servidor antes (PID $($running[0].ProcessId))." }
$stamp = Get-Date -f yyyyMMdd-HHmmss
$work = [IO.Path]::GetFullPath((Join-Path $folderPath ".update-$stamp"))
$old = Join-Path $folderPath ".antes-$stamp"
New-Item -ItemType Directory $work, $old | Out-Null
$moved = New-Object Collections.Generic.List[string]
$placed = New-Object Collections.Generic.List[string]
try {
    $archive = [IO.Compression.ZipFile]::OpenRead((Resolve-Path $Package).Path)
    try {
        foreach ($entry in $archive.Entries) {
            if ($entry.FullName.EndsWith('/')) { continue }
            $target = [IO.Path]::GetFullPath((Join-Path $work $entry.FullName))
            if (-not (Test-Owned $entry.FullName) -or -not $target.StartsWith($work + '\')) { throw "Arquivo inesperado no pacote: $($entry.FullName)" }
            New-Item -ItemType Directory -Force (Split-Path $target) | Out-Null
            [IO.Compression.ZipFileExtensions]::ExtractToFile($entry, $target)
        }
    } finally { $archive.Dispose() }
    if (-not (Test-Path "$work\vita-server.exe")) { throw 'O pacote nao tem vita-server.exe.' }
    # O banco tambem: a versao nova pode aplicar migrations que a antiga recusa.
    foreach ($db in 'vita.db', 'vita.db-wal', 'vita.db-shm') { if (Test-Path "$folderPath\$db") { Copy-Item "$folderPath\$db" $old } }
    foreach ($name in $owned) {
        if (-not (Test-Path "$work\$name")) { continue }
        if (Test-Path "$folderPath\$name") { Move-Item "$folderPath\$name" "$old\$name"; $moved.Add($name) }
        Move-Item "$work\$name" "$folderPath\$name"; $placed.Add($name)
    }
    $server = Start-Process "$folderPath\vita-server.exe" -WorkingDirectory $folderPath -PassThru -WindowStyle Minimized
    $end = (Get-Date).AddSeconds($Seconds)
    $ready = $false
    while (-not $ready -and (Get-Date) -lt $end -and -not $server.HasExited) {
        Start-Sleep -Milliseconds 300
        try { $ready = (Invoke-WebRequest "$Status/readyz" -UseBasicParsing -TimeoutSec 2).StatusCode -eq 200 } catch { }
    }
    if (-not $ready -or $server.HasExited) {
        if (-not $server.HasExited) { Stop-Process -Id $server.Id -Force; $server.WaitForExit() }
        throw "O servidor novo nao respondeu em $Seconds s."
    }
    Write-Host "Atualizado. Versao anterior e banco em $old"
    [pscustomobject]@{ Updated = $true; ProcessId = $server.Id; Previous = $old }
} catch {
    foreach ($name in $placed) { Remove-Item -Recurse -Force "$folderPath\$name" -ErrorAction SilentlyContinue }
    foreach ($name in $moved) { Move-Item "$old\$name" "$folderPath\$name" }
    if (Test-Path "$old\vita.db") {
        Remove-Item "$folderPath\vita.db*" -Force -ErrorAction SilentlyContinue
        Copy-Item "$old\vita.db*" $folderPath
    }
    Remove-Item -Recurse -Force $old -ErrorAction SilentlyContinue
    throw "Atualizacao desfeita: $($_.Exception.Message)"
} finally {
    Remove-Item -Recurse -Force $work -ErrorAction SilentlyContinue
}
