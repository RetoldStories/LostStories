# Checks BepInEx and our plugin in the VM's game copy (run in the VM after the
# game was started once). Shows whether the loader files are in place, whether
# the hosts file still has a line for the game's server (the plugin does the
# redirect, so there must be none), and the end of BepInEx's own log.
param([int]$Lines = 40)

$game = 'C:\Games\codegeass'
$bep = Join-Path $game 'BepInEx'

Write-Host '--- Files'
foreach ($rel in 'winhttp.dll', 'doorstop_config.ini', 'BepInEx\core\BepInEx.dll', 'BepInEx\plugins\CglsRedirect.dll',
                 'BepInEx\corlib\mscorlib.dll', 'BepInEx\config\BepInEx.cfg', 'BepInEx\config\cgls.redirect.cfg') {
  $path = Join-Path $game $rel
  $item = Get-Item -LiteralPath $path -ErrorAction SilentlyContinue
  if ($item) { Write-Host ('  ok       {0}  ({1} bytes, {2})' -f $rel, $item.Length, $item.LastWriteTime) }
  else { Write-Host "  MISSING  $rel" -ForegroundColor Yellow }
}

Write-Host '--- Doorstop'
Select-String -LiteralPath (Join-Path $game 'doorstop_config.ini') -Pattern '^\s*(enabled|target_assembly|dll_search_path_override)\s*=' -ErrorAction SilentlyContinue |
  ForEach-Object { Write-Host "  $($_.Line.Trim())" }

Write-Host '--- Loader (Doorstop is our winhttp.dll; Windows must take it from the game folder)'
$known = Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\Session Manager\KnownDLLs' -ErrorAction SilentlyContinue
$forced = $known.PSObject.Properties | Where-Object { "$($_.Value)" -match '^winhttp' }
if ($forced) { Write-Host '  winhttp.dll is a KnownDLL here: Windows always loads the system copy' -ForegroundColor Yellow }
else { Write-Host '  winhttp.dll is not a KnownDLL (ok)' }
# Programs started from the game folder; the game is the exe in the folder
# itself that is not Unity's crash handler (the web view runs from Plugins\).
$procs = @(Get-Process | Where-Object { $_.Path -like "$game\*" })
foreach ($p in $procs) { Write-Host "  running: $($p.Path) (pid $($p.Id))" }
$proc = $procs | Where-Object {
  (Split-Path $_.Path) -eq $game -and $_.Path -like '*.exe' -and $_.ProcessName -notlike 'UnityCrashHandler*'
} | Select-Object -First 1
if ($proc) { Write-Host "  game: $($proc.Path)" }
if (-not $proc) {
  Write-Host '  game not running: start it and run this again to see which winhttp.dll it loaded'
} else {
  $mods = $proc.Modules | Where-Object { $_.ModuleName -match '^(winhttp|mono|UnityPlayer)' }
  foreach ($m in $mods) { Write-Host "  loaded: $($m.FileName)" }
  if (-not ($mods | Where-Object { $_.ModuleName -match '^winhttp' })) { Write-Host '  winhttp.dll not loaded at all' -ForegroundColor Yellow }
}

Write-Host '--- Hosts lines for lost-stories'
$hosts = Select-String -LiteralPath 'C:\Windows\System32\drivers\etc\hosts' -Pattern 'lost-stories' -ErrorAction SilentlyContinue
if ($hosts) { $hosts | ForEach-Object { Write-Host "  $($_.Line.Trim())" } } else { Write-Host '  none' }
$active = $hosts | Where-Object { $_.Line -match '^\s*[0-9].*\sapp\.lost-stories\.net' }
if ($active) { Write-Host '  -> the hosts file redirects the game; the plugin does that, run check-net.ps1 to remove the line' -ForegroundColor Yellow }

Write-Host '--- Plugin settings'
Get-Content -LiteralPath (Join-Path $bep 'config\cgls.redirect.cfg') -ErrorAction SilentlyContinue |
  Where-Object { $_ -match '^\s*[A-Za-z]+\s*=' } | ForEach-Object { Write-Host "  $_" }

Write-Host '--- Doorstop traces in the game folder'
$traces = @(Get-ChildItem -LiteralPath $game -Force -File | Where-Object { $_.Name -match 'doorstop|\.log$|preloader' })
if ($traces) { $traces | ForEach-Object { Write-Host ('  {0}  ({1} bytes, {2})' -f $_.Name, $_.Length, $_.LastWriteTime) } }
else { Write-Host '  none' }
# Only the newest preloader crash log; Unity's debug.log is large and not Doorstop's.
$newest = $traces | Where-Object { $_.Name -like 'preloader_*.log' } | Sort-Object LastWriteTime | Select-Object -Last 1
foreach ($t in @($newest) | Where-Object { $_ }) {
  Write-Host "  == $($t.Name)"; Get-Content -LiteralPath $t.FullName -Tail 20 | ForEach-Object { Write-Host "  $_" }
}

Write-Host "--- Unity's Player.log: lines about Doorstop, BepInEx, Mono and exceptions"
$dmm = -join ([char]0x30ED, [char]0x30B9, [char]0x30B9, [char]0x30C8)
$player = Join-Path $env:USERPROFILE "AppData\LocalLow\dmm\$dmm\Player.log"
if (Test-Path -LiteralPath $player) {
  $p = Get-Item -LiteralPath $player
  Write-Host ('  {0} bytes, written {1}' -f $p.Length, $p.LastWriteTime)
  Get-Content -LiteralPath $player -TotalCount 12 -Encoding UTF8 |ForEach-Object { Write-Host "  | $_" }
  Select-String -LiteralPath $player -Pattern 'doorstop|bepinex|preloader|harmony|mono|exception|error' |
    Select-Object -First 25 | ForEach-Object { Write-Host "  $($_.LineNumber): $($_.Line)" }
} else { Write-Host "  missing: $player" }

$log = Join-Path $bep 'LogOutput.log'
$item = Get-Item -LiteralPath $log -ErrorAction SilentlyContinue
if (-not $item) {
  Write-Host '--- LogOutput.log: MISSING (BepInEx did not start)' -ForegroundColor Yellow
  exit 1
}
Write-Host ('--- LogOutput.log ({0} bytes, written {1})' -f $item.Length, $item.LastWriteTime)
Write-Host '  Lines about our plugin, errors and warnings:'
Select-String -LiteralPath $log -Pattern 'CGLS|cgls|Error|Exception|Warning' |
  Select-Object -First 30 | ForEach-Object { Write-Host "  $($_.Line)" }
Write-Host "  Last $Lines lines:"
Get-Content -LiteralPath $log -Tail $Lines | ForEach-Object { Write-Host "  $_" }
