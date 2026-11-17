# Moves the NVIDIA driver files staged by `cgls server vm gpu-driver` into place (run
# in the VM as admin, then restart the VM). Layout of the staging folder:
#   HostDriverStore\FileRepository\<driver folder>  ->  C:\Windows\System32\HostDriverStore\FileRepository
#   System32\nv*                                    ->  C:\Windows\System32
#   SysWOW64\nv*                                    ->  C:\Windows\SysWOW64
$stage = 'C:\cgls-transfer\gpu-driver'

$admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $admin) { Write-Host 'Run this in an ADMIN PowerShell.' -ForegroundColor Red; exit 1 }
if (-not (Test-Path -LiteralPath $stage)) { Write-Host "Nothing staged in $stage. Run cgls server vm gpu-driver on the host first." -ForegroundColor Red; exit 1 }

$targets = @(
  @{ From = "$stage\HostDriverStore"; To = 'C:\Windows\System32\HostDriverStore' },
  @{ From = "$stage\System32";        To = 'C:\Windows\System32' },
  @{ From = "$stage\SysWOW64";        To = 'C:\Windows\SysWOW64' }
)
$failed = 0
foreach ($t in $targets) {
  if (-not (Test-Path -LiteralPath $t.From)) { Write-Host "missing: $($t.From)" -ForegroundColor Red; $failed++; continue }
  # robocopy copies the tree and keeps going on single errors; exit codes below 8 mean success.
  robocopy $t.From $t.To /E /R:1 /W:1 /NP /NFL /NDL /NJH | Out-Host
  if ($LASTEXITCODE -ge 8) { Write-Host "robocopy failed for $($t.From) (code $LASTEXITCODE)" -ForegroundColor Red; $failed++ }
}
$n = (Get-ChildItem -LiteralPath 'C:\Windows\System32\HostDriverStore\FileRepository' -Recurse -File -ErrorAction SilentlyContinue).Count
Write-Host "HostDriverStore now holds $n files."
if ($failed) { Write-Host 'Some parts failed, see above.' -ForegroundColor Red } else { Write-Host 'Done. Restart the VM, then check Device Manager > Display adapters.' -ForegroundColor Green }
