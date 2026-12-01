<#
  Compila o VITA Launcher com a ponte embutida (Windows, PowerShell 5.1).

  1. vita_bridge.exe: PyInstaller num venv proprio (out-local\bridge-venv), sem Python no PC do jogador.
  2. VITALauncher.exe e o instalador: pnpm tauri build.

  Requer Python 3.12+, Node.js, Rust e as ferramentas C++ do Windows.
#>
param([switch]$BridgeOnly)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\Vita-Common.ps1"
Assert-VitaCommand 'python'
if (-not $BridgeOnly) { Assert-VitaCommand 'node', 'cargo' }
$V = Split-Path $PSScriptRoot -Parent
$launcher = "$V\clients\launcher"
$venv = "$V\out-local\bridge-venv"
$work = "$V\out-local\bridge-build"
$python = "$venv\Scripts\python.exe"

function Invoke-Checked([string]$Program, [string[]]$Arguments) {
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Program terminou com $LASTEXITCODE" }
}

if (-not (Test-Path $python)) { Invoke-Checked 'python' @('-m', 'venv', $venv) }
Invoke-Checked $python @('-m', 'pip', 'install', '--quiet', '--disable-pip-version-check', 'pyinstaller>=6.10', 'websockets>=13.1')
# Modulos importados dentro de funcoes precisam ser citados.
$hidden = 'player_teleport', 'puppet_vehicle', 'puppet_ctl', 'vehicles', 'vita_engine_api', 'vita_ui', 'vita_overlay', 'vita_interp', 'read_player', 'ped_vtable', 'story_watch', 'world_engine', 'world_sync', 'spawner', 'combat', 'native_call', 'game_hud', 'game_calls', 'game_prompts', 'game_blips' |
    ForEach-Object { '--hidden-import', $_ }
Invoke-Checked $python (@('-m', 'PyInstaller', '--noconfirm', '--clean', '--log-level', 'WARN', '--onedir', '--console', '--name', 'vita_bridge',
    '--paths', "$V\tools", '--add-data', "$V\tools\native_catalog_e95020b2.json;.", '--add-data', "$V\tools\weapons_e95020b2.json;.", '--distpath', "$work\dist", '--workpath', "$work\work", '--specpath', $work) +
    $hidden + @("$V\tools\vita_bridge.py"))
$bridge = "$launcher\src-tauri\bridge"
if (Test-Path $bridge) { Remove-Item -Recurse -Force $bridge }
Copy-Item -Recurse "$work\dist\vita_bridge" $bridge
Invoke-Checked "$bridge\vita_bridge.exe" @('--help') | Out-Null
Write-Host "Ponte: $bridge\vita_bridge.exe"
if ($BridgeOnly) { return }

Push-Location $launcher
try {
    $pnpm = if (Get-Command pnpm -ErrorAction SilentlyContinue) { @('pnpm') } else { @('npx', '-y', 'pnpm@10') }
    $rest = @($pnpm | Select-Object -Skip 1)
    Invoke-Checked $pnpm[0] ($rest + @('install', '--frozen-lockfile'))
    Invoke-Checked $pnpm[0] ($rest + @('tauri', 'build', '--config', 'src-tauri/tauri.bridge.conf.json', '--', '--locked'))
} finally { Pop-Location }
Write-Host "Launcher: $launcher\src-tauri\target\release\VITALauncher.exe"
