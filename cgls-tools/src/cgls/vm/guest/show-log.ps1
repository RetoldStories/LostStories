# Shows the end of the game's Unity log (Player.log) in the VM. The Japanese
# folder name is built from character codes so this file stays plain ASCII.
param([int]$Lines = 60)
$name = -join ([char]0x30ED, [char]0x30B9, [char]0x30B9, [char]0x30C8)
$log = Join-Path $env:USERPROFILE "AppData\LocalLow\dmm\$name\Player.log"
if (-not (Test-Path -LiteralPath $log)) { Write-Host "No Player.log at $log" -ForegroundColor Red; exit 1 }
$item = Get-Item -LiteralPath $log
Write-Host ("{0}  ({1} bytes, last write {2})" -f $log, $item.Length, $item.LastWriteTime)
Get-Content -LiteralPath $log -Tail $Lines -Encoding UTF8