param([string[]]$Names, [double]$Minutes = 1.7)
. "$PSScriptRoot\..\..\scripts\Vita-Common.ps1"
$analysis = Join-Path (Get-VitaRuntime) 'analysis'
foreach ($e in $Names) {
  Get-Process victory -ErrorAction SilentlyContinue | Stop-Process -Force
  for ($i = 0; $i -lt 90; $i++) { if (-not (Get-Process victory -ErrorAction SilentlyContinue)) { break }; Start-Sleep 1 }
  Start-Sleep 3
  "== $e"
  & "$PSScriptRoot\run_jsav_experiment.ps1" -Patched "$analysis\jsav-$e.bin" -Name $e -Minutes $Minutes |
    ForEach-Object { if ($_ -match '"mission"') { $m = $_ | ConvertFrom-Json; "mission $($m.hash) start=$($m.start)" } else { "$_" } }
}
