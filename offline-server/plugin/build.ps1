# Builds CglsRedirect.dll with the C# compiler of the installed .NET SDK, against
# the game's own Mono assemblies (copies in work/managed) and BepInEx 5. No
# NuGet packages, no project file. Run from anywhere:
#   powershell -ExecutionPolicy Bypass -File offline-server\plugin\build.ps1
param(
  [string]$Managed = (Join-Path $PSScriptRoot '..\..\work\managed'),
  [string]$BepInEx = (Join-Path $PSScriptRoot '..\..\tools\BepInEx'),
  [string]$Out = (Join-Path $PSScriptRoot 'bin\CglsRedirect.dll')
)
$ErrorActionPreference = 'Stop'

$sdk = (& dotnet --list-sdks | Select-Object -Last 1) -replace '^(\S+) \[(.+)\]$', '$2\$1'
$csc = Join-Path $sdk 'Roslyn\bincore\csc.dll'
if (-not (Test-Path -LiteralPath $csc)) { throw "C# compiler not found: $csc" }

$refs = @(
  (Join-Path $Managed 'mscorlib.dll'),
  (Join-Path $Managed 'System.dll'),
  (Join-Path $Managed 'System.Core.dll'),
  (Join-Path $Managed 'UnityEngine.dll'),
  (Join-Path $Managed 'UnityEngine.CoreModule.dll'),
  (Join-Path $Managed 'Assembly-CSharp.dll'),
  (Join-Path $BepInEx 'BepInEx\core\BepInEx.dll'),
  (Join-Path $BepInEx 'BepInEx\core\0Harmony.dll')
)
foreach ($r in $refs) { if (-not (Test-Path -LiteralPath $r)) { throw "Reference missing: $r" } }

New-Item -ItemType Directory -Force -Path (Split-Path $Out) | Out-Null
$cscArgs = @('-nologo', '-nostdlib', '-noconfig', '-target:library', '-optimize', '-langversion:9',
  "-out:$Out") + ($refs | ForEach-Object { "-reference:$_" }) + (Join-Path $PSScriptRoot 'CglsRedirect.cs')
& dotnet $csc @cscArgs
if ($LASTEXITCODE -ne 0) { throw "csc failed ($LASTEXITCODE)" }
Write-Host "Built $Out"
