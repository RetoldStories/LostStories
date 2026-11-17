# Copies files from this PC into a running Hyper-V VM (used by `cgls server vm ...`).
# -List is a JSON array of {"src": host path, "dst": guest path}. One process for
# all files, so hundreds of files do not each start PowerShell. Needs membership
# in Hyper-V Administrators and the VM's Guest Service Interface. Copy-VMFile
# cannot write into the guest's system folders (access denied).
param(
  [Parameter(Mandatory = $true)][string]$VMName,
  [Parameter(Mandatory = $true)][string]$List
)
$ErrorActionPreference = 'Stop'

$state = (Get-VM -Name $VMName).State
if ($state -ne 'Running') { Write-Host "VM '$VMName' is $state. Start it first." -ForegroundColor Red; exit 2 }

# Windows PowerShell 5.1 passes a JSON array on as one object; ForEach-Object
# unrolls it (PowerShell 7 already does).
$files = @([IO.File]::ReadAllText($List, [Text.Encoding]::UTF8) | ConvertFrom-Json | ForEach-Object { $_ })
$i = 0; $failed = 0
foreach ($f in $files) {
  $i++
  Write-Progress -Activity "Copying into $VMName" -Status $f.dst -PercentComplete (100 * $i / $files.Count)
  try {
    Copy-VMFile -Name $VMName -SourcePath $f.src -DestinationPath $f.dst -CreateFullPath -FileSource Host -Force
  } catch {
    $failed++
    Write-Host "FAILED: $($f.dst): $($_.Exception.Message)" -ForegroundColor Red
  }
}
Write-Progress -Activity "Copying into $VMName" -Completed
$color = if ($failed) { 'Red' } else { 'Green' }
Write-Host ('{0} of {1} files copied.' -f ($files.Count - $failed), $files.Count) -ForegroundColor $color
if ($failed) { exit 1 }
