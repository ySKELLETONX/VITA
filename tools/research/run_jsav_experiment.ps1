# Executa um experimento JSAV no perfil isolado: abre o jogo, injeta, observa e captura a tela.
param([Parameter(Mandatory)][string]$Patched, [Parameter(Mandatory)][string]$Name, [double]$Minutes = 5, [switch]$DryRun, [string]$Keys = '15:Enter,25:Enter,35:Enter,45:Enter,55:Enter')
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot\..\..\scripts\Vita-Common.ps1"
$null = Get-VitaPath 'VITA_GAME_EXE' -MustExist; $null = Get-VitaPath 'VITA_VICTORY_REPO' -MustExist
$vita = $VitaRoot; $rt = Get-VitaRuntime; $Patched = Get-VitaPath 'Patched' $Patched -MustExist; $out = "$rt\analysis\$Name"
if (Get-Process victory -ErrorAction SilentlyContinue) { throw 'jogo ja esta aberto' }
New-Item -ItemType Directory -Force $out | Out-Null
Start-Process powershell -WindowStyle Hidden -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File',(ConvertTo-VitaArgument "$vita\scripts\Start-VitaClient.ps1"),'-Root',(ConvertTo-VitaArgument "$rt\prologue-profile"),'-Keys',"`"$Keys`""
$p = $null; for ($i = 0; $i -lt 120; $i++) {
  $p = Get-Process victory -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($p) { python -c "import sys;sys.path.insert(0,r'$vita\tools')`nfrom read_player import Game`nGame($($p.Id))" 2>$null; if ($LASTEXITCODE -eq 0) { break } }
  Start-Sleep -Milliseconds 500 }
if (-not $p) { throw 'jogo nao abriu' }
"PID $($p.Id)"
$args1 = @((ConvertTo-VitaArgument "$vita\tools\research\patch_jsav_live.py"),'--pid',$p.Id,'--original',(ConvertTo-VitaArgument "$rt\analysis\save-jsav-unpacked.bin"),'--patched',(ConvertTo-VitaArgument $Patched),'--out',(ConvertTo-VitaArgument "$out\patch.jsonl"))
if ($DryRun) { $args1 += '--dry-run' }
Start-Process python -WindowStyle Hidden -ArgumentList $args1 -RedirectStandardOutput "$out\patch.out" -RedirectStandardError "$out\patch.err"
python "$vita\tools\story_watch.py" --pid $p.Id --minutes $Minutes --interval 5 | Tee-Object "$out\watch.jsonl"
Get-Content "$out\patch.jsonl"
python "$vita\tools\grab_game.py" --pid $p.Id --out "$out\end.png"
