# Checks the test VM's route to our server (run in the VM as admin).
# The game reaches our server through the BepInEx redirect plugin, so the hosts
# file must have NO line for app.lost-stories.net. This script backs up the hosts
# file once, removes such a line if present (all other lines are kept, the file
# is written as plain ASCII), then checks that the name does NOT resolve and
# tests HTTPS against the IP address.
$server = '192.168.250.1'
$name = 'app.lost-stories.net'
$etc = 'C:\Windows\System32\drivers\etc'
$hosts = Join-Path $etc 'hosts'

$admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $admin) { Write-Host 'Run this in an ADMIN PowerShell (right-click, Run as administrator).' -ForegroundColor Red; exit 1 }

Write-Host '--- Files in etc ---'
Get-ChildItem -LiteralPath $etc -Force | ForEach-Object { '  {0}  {1} bytes' -f $_.Name, $_.Length }

$bytes = [IO.File]::ReadAllBytes($hosts)
$utf16 = $bytes.Length -ge 2 -and $bytes[0] -eq 0xFF -and $bytes[1] -eq 0xFE
Write-Host ('--- hosts encoding: {0}' -f $(if ($utf16) { 'UTF-16 (BROKEN, will be fixed)' } else { 'ANSI/UTF-8 (ok)' }))
$lines = if ($utf16) { [Text.Encoding]::Unicode.GetString($bytes, 2, $bytes.Length - 2) -split "`r?`n" } else { [IO.File]::ReadAllLines($hosts) }
Write-Host '--- Lines mentioning lost-stories before this run ---'
$lines | Where-Object { $_ -match 'lost-stories' } | ForEach-Object { "  [$_]" }

$backup = Join-Path $etc 'hosts.cgls-backup'
if (-not (Test-Path -LiteralPath $backup)) { Copy-Item -LiteralPath $hosts -Destination $backup; Write-Host "Backup: $backup" }
$keep = $lines | Where-Object { $_ -notmatch ('^\s*[^#]*\s' + [regex]::Escape($name) + '(\s|$)') }
[IO.File]::WriteAllLines($hosts, [string[]]@($keep), [Text.Encoding]::ASCII)
Write-Host "hosts has NO line for $name" -ForegroundColor Green
ipconfig /flushdns | Out-Null

Write-Host '--- Network adapter ---'
Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -ne '127.0.0.1' } | ForEach-Object { '  {0}: {1}/{2} ({3})' -f $_.InterfaceAlias, $_.IPAddress, $_.PrefixLength, $_.PrefixOrigin }

Write-Host '--- Name lookup ---'
try {
  [Net.Dns]::GetHostAddresses($name) | ForEach-Object { "  $name -> $_" }
  Write-Host '  the name still resolves, so the test would not prove the plugin redirect' -ForegroundColor Red
} catch {
  Write-Host "  $name does not resolve (expected)" -ForegroundColor Green
}

Write-Host '--- TCP 443 on the host ---'
$c = New-Object Net.Sockets.TcpClient
try { $c.Connect($server, 443); Write-Host "  $server`:443 reachable" -ForegroundColor Green } catch { Write-Host "  $server`:443 NOT reachable: $($_.Exception.InnerException.Message)" -ForegroundColor Red } finally { $c.Close() }

Write-Host '--- HTTPS request ---'
try {
  Write-Host "  https://$server/web/index.html"
  $r = Invoke-WebRequest "https://$server/web/index.html" -UseBasicParsing -TimeoutSec 15
  Write-Host "  HTTP $($r.StatusCode), $($r.Content.Length) chars" -ForegroundColor Green
} catch { Write-Host "  failed: $($_.Exception.Message)" -ForegroundColor Red }
