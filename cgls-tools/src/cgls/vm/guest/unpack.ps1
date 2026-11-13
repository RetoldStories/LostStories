# Unpacks the Code Geass: Lost Stories copy for testing (run inside the VM,
# as the user who will play). The Japanese name is built from character
# codes so the script works whatever encoding PowerShell reads it with.
# tar.exe cannot open a Japanese -C folder, so each zip is unpacked into an
# ASCII staging folder first and then moved (a rename on the same drive).
$name = -join ([char]0x30ED, [char]0x30B9, [char]0x30B9, [char]0x30C8)
$t = 'C:\cgls-transfer'
$ll = Join-Path $env:USERPROFILE 'AppData\LocalLow'
$jobs = @(
  @{ Zip = 'install.zip';      Dir = 'C:\Games\codegeass';               Files = 257 },
  @{ Zip = 'dmm-locallow.zip'; Dir = Join-Path $ll "dmm\$name";          Files = 8783 },
  @{ Zip = 'unity-cache.zip';  Dir = Join-Path $ll "Unity\dmm_$name";    Files = 68621 }
)
function Count-Files($dir) {
  if (-not (Test-Path -LiteralPath $dir)) { return 0 }
  return (Get-ChildItem -LiteralPath $dir -Recurse -File -Force).Count
}
foreach ($j in $jobs) {
  if ((Count-Files $j.Dir) -eq $j.Files) {
    Write-Host "$($j.Zip): already unpacked, skipped" -ForegroundColor Green
    continue
  }
  $stage = Join-Path $t ('stage-' + [IO.Path]::GetFileNameWithoutExtension($j.Zip))
  if (Test-Path -LiteralPath $stage) { Remove-Item -LiteralPath $stage -Recurse -Force }
  New-Item -ItemType Directory -Force -Path $stage | Out-Null
  Write-Host "Unpacking $($j.Zip) ..."
  tar -xf (Join-Path $t $j.Zip) -C $stage
  if ($LASTEXITCODE -ne 0) { Write-Host "tar failed for $($j.Zip)" -ForegroundColor Red; exit 1 }
  # Replace a target left empty or half-filled by an earlier run.
  if (Test-Path -LiteralPath $j.Dir) { Remove-Item -LiteralPath $j.Dir -Recurse -Force }
  New-Item -ItemType Directory -Force -Path (Split-Path $j.Dir) | Out-Null
  Move-Item -LiteralPath $stage -Destination $j.Dir
  $n = Count-Files $j.Dir
  $color = if ($n -eq $j.Files) { 'Green' } else { 'Red' }
  Write-Host ("  {0}: {1} files (expected {2})" -f $j.Dir, $n, $j.Files) -ForegroundColor $color
}
$exe = Join-Path 'C:\Games\codegeass' "$name.exe"
if (Test-Path -LiteralPath $exe) {
  Write-Host "Game exe found: $exe" -ForegroundColor Green
} else {
  Write-Host "Game exe NOT found, the Japanese names may be garbled" -ForegroundColor Red
}
# Start shortcut with the dummy launcher arguments (always the same viewer_id).
$lnk = Join-Path ([Environment]::GetFolderPath('Desktop')) 'CGLS test.lnk'
$s = (New-Object -ComObject WScript.Shell).CreateShortcut($lnk)
$s.TargetPath = $exe
$s.Arguments = '/access_token=x /viewer_id=1 /onetime_token=y'
$s.WorkingDirectory = 'C:\Games\codegeass'
$s.Save()
Write-Host "Desktop shortcut created: $lnk (do not start it before the server is ready)"
