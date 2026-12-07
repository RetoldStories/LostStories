<#
.SYNOPSIS
    The one entry point of the Lost Stories contributor package: a menu for everything it can do. It
    installs what is needed, asks before every step, and runs collect_game_data.py.

.DESCRIPTION
    Every step is announced, explained (what, why, where it comes from, what changes on this PC, how to
    undo it) and needs a typed "y" before anything happens. Nothing is sent anywhere.

    Without a mode it shows a menu: collect game data for the maintainer, save what your account
    holds (private), back up the game, back up your own data (private), restore a backup, remove
    mitmproxy's certificate, uninstall.

    Modes (use at most one; each skips the menu):
      -Collect            Guided: install uv, optionally set up recording, run collect_game_data.py.
                          Also what -Yes without a mode does, as before version 0.2.0.
      -Record             Record the game's traffic with mitmproxy, then pack the recording.
      -TrustCertificate   Make this Windows user trust mitmproxy's certificate (needed to record).
      -RemoveCertificate  Remove mitmproxy's certificate from this Windows user's trusted roots.
      -Uninstall          Undo what this script installed (asks for each item).

    Options:
      -Yes                Answer "y" to every question (for unattended use). Without a terminal and
                          without -Yes the script stops, it never assumes yes.
      -WhatIf             Dry run: walk through every step and say what would happen, change nothing.
      -Folder             Where mitmproxy and the recordings live (default C:\lost-stories-capture).
      -Game               The game's install folder, if the collector cannot find it.

    Start it with:  powershell -ExecutionPolicy Bypass -File setup.ps1
    The script is not signed, hence -ExecutionPolicy Bypass for this one run.
#>
[CmdletBinding(SupportsShouldProcess = $true, DefaultParameterSetName = 'Menu')]
param(
    [Parameter(ParameterSetName = 'Guided')][switch]$Collect,
    [Parameter(ParameterSetName = 'Record')][switch]$Record,
    [Parameter(ParameterSetName = 'Trust')][switch]$TrustCertificate,
    [Parameter(ParameterSetName = 'RemoveCert')][switch]$RemoveCertificate,
    [Parameter(ParameterSetName = 'Uninstall')][switch]$Uninstall,
    [string]$Folder = 'C:\lost-stories-capture',
    [string]$Game,
    [switch]$Yes
)

$ErrorActionPreference = 'Stop'
$Mode = $PSCmdlet.ParameterSetName
$SetupVersion = '0.2.0'
$MitmproxyVersion = '12.3.1'
$EnvDir = Join-Path $Folder 'mitmproxy-env'
$CertDir = Join-Path $env:USERPROFILE '.mitmproxy'
$CaFile = Join-Path $CertDir 'mitmproxy-ca-cert.cer'
$ReceiptPath = Join-Path $env:LOCALAPPDATA 'lost-stories-setup\receipt.json'
$script:Reminders = New-Object System.Collections.Generic.List[string]

# ---- Talking to the user ---------------------------------------------------------------------------

function Write-Step([string]$Text) {
    Write-Host ''
    Write-Host "~~> $Text" -ForegroundColor Green
}

function Write-Info([string]$Text) {
    Write-Host "    $Text"
}

function Write-Warn([string]$Text) {
    Write-Host "    $Text" -ForegroundColor Yellow
}

function Write-WhatIf([string]$Text) {
    Write-Host "    [WhatIf] would: $Text" -ForegroundColor Cyan
}

function Add-Reminder([string]$Text) {
    $script:Reminders.Add($Text)
}

# A strict y/n question. No default: Enter is not an answer. With -Yes it answers y and says so.
# With input redirected (no terminal) and no -Yes it stops instead of assuming an answer.
function Confirm-Action([string]$Question) {
    while ($true) {
        if ($Yes) {
            Write-Host "$Question [y/n] y (-Yes)" -ForegroundColor Green
            return $true
        }
        if ([Console]::IsInputRedirected) {
            throw 'There is no terminal to ask you in. Start the script in a normal PowerShell window, or add -Yes to answer y to every question.'
        }
        $answer = Read-Host "$Question [y/n]"
        switch ($answer.Trim().ToLowerInvariant()) {
            'y' { return $true }
            'n' { return $false }
            default { Write-Host 'Sorry, I only understand y or n.' }
        }
    }
}

# A typed answer, such as a folder. Enter takes the default, if there is one. Quotes around a pasted
# path are removed. Without a terminal it stops: there is nobody to answer.
function Read-Text([string]$Question, [string]$Default) {
    if ([Console]::IsInputRedirected) {
        throw 'There is no terminal to ask you in. Start the script in a normal PowerShell window.'
    }
    $prompt = if ($Default) { "$Question [Enter = $Default]" } else { $Question }
    while ($true) {
        $answer = (Read-Host $prompt).Trim().Trim('"')
        if ($answer) {
            return $answer
        }
        if ($Default) {
            return $Default
        }
        Write-Host 'Please type an answer.'
    }
}

function Stop-Here([string]$Message) {
    Write-Host ''
    Write-Host $Message
    exit 1
}

function Test-Admin {
    $id = [Security.Principal.WindowsIdentity]::GetCurrent()
    return (New-Object Security.Principal.WindowsPrincipal($id)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

# ---- The plan shown up front (like the Nix installer: outline first, details on request) -----------

function Get-Plan([string]$Mode) {
    switch ($Mode) {
        'Guided' {
            return @{
                Outline = @(
                    'Install uv, the program that runs the collector (skipped if you have it).',
                    'Optionally set up recording: install mitmproxy and create its certificate.',
                    'Run the collector: it looks for game data you have and we lack and packs it into send-me.zip.'
                )
                Detail  = @(
                    'uv: installed with winget (package astral-sh.uv, from the winget community repository), or with uv''s official installer if you choose that. It is free and open source (https://github.com/astral-sh/uv). Undo: -Uninstall.',
                    'mitmproxy (only if you say yes): version 12.3.1 into its own folder (mitmproxy-env) with uv. Nothing else on this PC changes. Free and open source (https://github.com/mitmproxy/mitmproxy).',
                    'mitmproxy certificate (only if you say yes to recording): a short run of mitmdump creates it in %USERPROFILE%\.mitmproxy. That folder holds the certificate''s secret key and must never be shared. Trusting the certificate is a separate command (-TrustCertificate).',
                    'The collector: uv run collect_game_data.py. It reads your game folders and the game''s web cache, changes nothing there, sends nothing anywhere, and writes a report and send-me.zip into lost-stories-data next to this script.',
                    'A receipt of what this script did is kept in %LOCALAPPDATA%\lost-stories-setup\receipt.json, so -Uninstall can undo exactly that.'
                )
            }
        }
        'Record' {
            return @{
                Outline = @(
                    'Make sure uv, mitmproxy and its certificate are there (installs what is missing).',
                    'Check that this Windows user trusts the certificate (done with -TrustCertificate).',
                    'Start mitmproxy as administrator (I can open the administrator window for you) and record while you play.',
                    'Pack the recording with the collector into send-me.zip.'
                )
                Detail  = @(
                    'Recording needs administrator rights because mitmproxy''s local mode watches one program''s network traffic ("local:Vuplex WebView", the game''s built-in browser). Nothing else on your PC is touched and no proxy settings change.',
                    'Only the game server''s traffic is looked at (app.lost-stories.net). Everything else passes through untouched.',
                    'The raw recording (.flows) holds private data: your login id, tokens, player name and chat. It never leaves this PC. The collector makes a cleaned copy in send-me.zip.',
                    'The certificate must be removed afterwards (-RemoveCertificate). I will remind you and offer to do it.'
                )
            }
        }
        'Trust' {
            return @{
                Outline = @('Add mitmproxy''s certificate to the trusted roots of this Windows user.')
                Detail  = @(
                    'Only for your Windows user, not the whole PC. Windows shows a security warning: click Yes.',
                    'While it is trusted, mitmproxy can read this PC''s secure connections when it is running. Remove it after recording with -RemoveCertificate.'
                )
            }
        }
        'RemoveCert' {
            return @{
                Outline = @('Remove mitmproxy''s certificate from the trusted roots of this Windows user.')
                Detail  = @('I list every matching certificate and ask before removing it. Windows may ask you to confirm: click Yes.')
            }
        }
        'SaveAccount' {
            return @{
                Outline = @(
                    'Install uv, the program that runs the collector (skipped if you have it).',
                    'Save what your account holds into a folder of your choice: a list in words, the same as data, and a private zip.'
                )
                Detail  = @(
                    'The collector reads the copy of the server''s answers that the game keeps on this PC (its web cache). It only has the screens you opened, as they were the last time.',
                    'It writes account-contents-<date>.md (pilots, frames, items, music, scout history ...), account-snapshot-<date>.json, my-private-data-<date>.zip (your login session and the game''s registry key) and SHA256.txt.',
                    'All of it is PRIVATE: your player name, ids and login. Never send it to anyone. It is refused in a folder that holds a send-me.zip.',
                    'It changes nothing in the game and contacts no server.'
                )
            }
        }
        'Backup' {
            return @{
                Outline = @(
                    'Install uv, the program that runs the collector (skipped if you have it).',
                    'Pack the game (the program and everything it downloaded) into 4 GB parts with 7-Zip, test them and list their checksums.'
                )
                Detail  = @(
                    'Needs 7-Zip (https://www.7-zip.org/) and about 26 GB of free space. It takes 15 to 60 minutes.',
                    'Left out: your login, the web view''s data, logs and analytics. The backup is meant to be shared.',
                    'Nothing in the game folders is changed: the collector reaches them through temporary links and removes only those.'
                )
            }
        }
        'BackupPersonal' {
            return @{
                Outline = @(
                    'Install uv, the program that runs the collector (skipped if you have it).',
                    'Pack your own data (the game''s browser profile with your login, and its registry key) into a private zip.'
                )
                Detail  = @(
                    'It writes my-private-data-<date>.zip into a folder of your choice. Never send it to anyone.',
                    'It is refused in a folder that holds a send-me.zip. Put it back later with the menu''s Restore.'
                )
            }
        }
        'Restore' {
            return @{
                Outline = @(
                    'Install uv, the program that runs the collector (skipped if you have it).',
                    'Put a complete game backup, or your private zip, back in place. Nothing that exists is replaced.'
                )
                Detail  = @(
                    'A game backup: its parts are checked against their .sha256 list, unpacked (about 29 GB, needs 7-Zip) and moved into a new install folder and the two LocalLow folders. It stops if one of them exists.',
                    'A private zip: its files go back into LocalLow\dmm and its registry key is imported. It stops if they exist.',
                    'Never start a restored game from the DMM Game Player: it may update it.'
                )
            }
        }
        'Uninstall' {
            return @{
                Outline = @(
                    'Remove mitmproxy''s certificate, if it is trusted.',
                    'Remove the mitmproxy folder this script made.',
                    'Offer to remove uv, only if this script installed it.'
                )
                Detail  = @(
                    'Your recordings (.flows), lost-stories-data and your game folders are never deleted by this script.',
                    '%USERPROFILE%\.mitmproxy (the certificate''s secret key) is only offered for removal if this script created it.'
                )
            }
        }
    }
}

function Show-Welcome([string]$Mode) {
    $plan = Get-Plan $Mode
    Write-Host ''
    Write-Host "Welcome to the Lost Stories contributor setup (version $SetupVersion)." -ForegroundColor Cyan
    if ($WhatIfPreference) {
        Write-Host 'Dry run (-WhatIf): I will walk through the steps and say what would happen. Nothing is changed.' -ForegroundColor Cyan
    }
    Write-Host ''
    Write-Host 'This tool will:'
    $i = 1
    foreach ($line in $plan.Outline) {
        Write-Host "  $i. $line"
        $i++
    }
    Write-Host ''
    Write-Host 'Before each step I explain it and ask you. Nothing is sent anywhere.'
    if (Confirm-Action 'Would you like to see a more detailed list of what I will do?') {
        Write-Host ''
        foreach ($line in $plan.Detail) {
            Write-Host "  - $line"
        }
    }
    Write-Host ''
    if (-not (Confirm-Action 'Ready to continue?')) {
        Stop-Here 'Alright, no changes have been made.'
    }
}

# ---- Receipt: what this script did, so -Uninstall can undo exactly that ----------------------------

function Read-Receipt {
    $receipt = [ordered]@{}
    if (Test-Path -LiteralPath $ReceiptPath) {
        $data = Get-Content -LiteralPath $ReceiptPath -Raw | ConvertFrom-Json
        foreach ($property in $data.PSObject.Properties) {
            $receipt[$property.Name] = $property.Value
        }
    }
    return $receipt
}

function Update-Receipt([hashtable]$Changes) {
    if ($WhatIfPreference) {
        return
    }
    $receipt = Read-Receipt
    foreach ($key in $Changes.Keys) {
        $receipt[$key] = $Changes[$key]
    }
    $receipt['setupVersion'] = $SetupVersion
    $receipt['updated'] = (Get-Date).ToString('s')
    New-Item -ItemType Directory -Force -Path (Split-Path $ReceiptPath) | Out-Null
    $receipt | ConvertTo-Json | Set-Content -LiteralPath $ReceiptPath -Encoding UTF8
}

# ---- Helpers ----------------------------------------------------------------------------------------

function Invoke-Tool([string]$Exe, [string[]]$Arguments) {
    & $Exe @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "$Exe failed with exit code $LASTEXITCODE (command: $Exe $($Arguments -join ' '))."
    }
}

# A program installed during this run is not on this window's PATH yet: read PATH again.
function Update-SessionPath {
    $machine = [Environment]::GetEnvironmentVariable('Path', 'Machine')
    $user = [Environment]::GetEnvironmentVariable('Path', 'User')
    $env:Path = "$machine;$user"
}

function Find-Uv {
    $command = Get-Command uv.exe -ErrorAction SilentlyContinue
    if ($command) {
        return $command.Source
    }
    foreach ($candidate in @(
            (Join-Path $env:LOCALAPPDATA 'Microsoft\WinGet\Links\uv.exe'),
            (Join-Path $env:USERPROFILE '.local\bin\uv.exe'))) {
        if (Test-Path -LiteralPath $candidate) {
            return $candidate
        }
    }
    return $null
}

# 7-Zip's installer does not put 7z.exe on the PATH; the collector needs it there, so for this window
# its usual folder is added.
function Find-SevenZip {
    if (Get-Command 7z.exe -ErrorAction SilentlyContinue) {
        return $true
    }
    $folder = Join-Path $env:ProgramFiles '7-Zip'
    if (Test-Path -LiteralPath (Join-Path $folder '7z.exe')) {
        $env:Path = "$env:Path;$folder"
        return $true
    }
    return $false
}

function Get-MitmTool([string]$Name) {
    return Join-Path $EnvDir "Scripts\$Name.exe"
}

function Get-InstalledMitmproxyVersion {
    $dump = Get-MitmTool 'mitmdump'
    if (-not (Test-Path -LiteralPath $dump)) {
        return $null
    }
    $text = (& $dump --version 2>&1 | Out-String)
    if ($text -match 'Mitmproxy:\s*([0-9][0-9.]*)') {
        return $Matches[1]
    }
    return $null
}

function Open-RootStore([bool]$Write) {
    $store = New-Object System.Security.Cryptography.X509Certificates.X509Store('Root', 'CurrentUser')
    if ($Write) {
        $store.Open([System.Security.Cryptography.X509Certificates.OpenFlags]::ReadWrite)
    }
    else {
        $store.Open([System.Security.Cryptography.X509Certificates.OpenFlags]::ReadOnly)
    }
    return $store
}

function Get-CaThumbprint {
    if (-not (Test-Path -LiteralPath $CaFile)) {
        return $null
    }
    return (New-Object System.Security.Cryptography.X509Certificates.X509Certificate2($CaFile)).Thumbprint
}

function Test-CaTrusted {
    $thumbprint = Get-CaThumbprint
    if (-not $thumbprint) {
        return $false
    }
    $store = Open-RootStore $false
    try {
        return $store.Certificates.Find('FindByThumbprint', $thumbprint, $false).Count -gt 0
    }
    finally {
        $store.Close()
    }
}

# ---- Steps ------------------------------------------------------------------------------------------

function Install-Uv {
    Write-Step 'Step: uv'
    $uv = Find-Uv
    if ($uv) {
        Write-Info "uv is already installed ($uv), nothing to do."
        return $uv
    }
    Write-Info 'uv runs the collector with the right Python and the one package it needs, in its own folder.'
    Write-Info 'It is free and open source, made by Astral: https://docs.astral.sh/uv/  Source: https://github.com/astral-sh/uv'
    $winget = Get-Command winget.exe -ErrorAction SilentlyContinue
    $installedBy = $null
    if ($winget) {
        Write-Info 'I will run:  winget install --id=astral-sh.uv -e'
        Write-Info 'Undo: winget uninstall --id astral-sh.uv -e   (or -Uninstall of this script).'
        if (Confirm-Action 'Install uv with winget?') {
            if ($WhatIfPreference) {
                Write-WhatIf 'run winget install --id=astral-sh.uv -e'
                return 'uv'
            }
            & winget.exe install --id=astral-sh.uv -e --accept-source-agreements --accept-package-agreements
            Update-SessionPath
            $uv = Find-Uv
            if ($uv) {
                $installedBy = 'winget'
            }
            else {
                Write-Warn 'winget finished but uv was not found.'
            }
        }
    }
    else {
        Write-Info 'winget was not found on this PC.'
    }
    if (-not $uv) {
        Write-Info 'Alternative: uv''s official installer, downloaded from https://astral.sh/uv/install.ps1 and run right away.'
        Write-Info 'It puts uv in %USERPROFILE%\.local\bin and adds that folder to your user PATH.'
        if (-not (Confirm-Action 'Install uv with the official installer?')) {
            Stop-Here 'uv is needed for everything else. Install it yourself (https://docs.astral.sh/uv/getting-started/installation/) and run this script again. No changes were made by this step.'
        }
        if ($WhatIfPreference) {
            Write-WhatIf 'download and run https://astral.sh/uv/install.ps1'
            return 'uv'
        }
        Invoke-RestMethod https://astral.sh/uv/install.ps1 | Invoke-Expression
        Update-SessionPath
        $uv = Find-Uv
        if ($uv) {
            $installedBy = 'installer'
        }
    }
    if (-not $uv) {
        throw 'uv was installed but I cannot find it. Close this window, open a new PowerShell and run the script again.'
    }
    Update-Receipt @{ uvInstalledBy = $installedBy; uvPath = $uv }
    Write-Info "uv installed: $uv ($(& $uv --version))"
    Add-Reminder 'uv was added to your PATH: programs that were open before (other PowerShell windows) do not see it until you restart them.'
    return $uv
}

function Install-Mitmproxy([string]$Uv) {
    Write-Step "Step: mitmproxy $MitmproxyVersion"
    $have = Get-InstalledMitmproxyVersion
    if ($have -eq $MitmproxyVersion) {
        Write-Info "mitmproxy $have is already installed in $EnvDir, nothing to do."
        return
    }
    Write-Info 'mitmproxy listens to the game''s traffic so it can be recorded. Free and open source: https://mitmproxy.org'
    Write-Info 'Source: https://github.com/mitmproxy/mitmproxy'
    Write-Info "It is installed into its own folder, $EnvDir, with uv. Nothing else on this PC changes."
    Write-Info "Undo: delete that folder (or -Uninstall of this script)."
    if ($have) {
        Write-Warn "Found mitmproxy $have in that folder; this project uses $MitmproxyVersion."
    }
    if (-not (Confirm-Action "Install mitmproxy $MitmproxyVersion into $EnvDir ?")) {
        Stop-Here 'Alright, mitmproxy was not installed. Recording needs it. Run the script again when you are ready.'
    }
    if ($WhatIfPreference) {
        Write-WhatIf "create the folder $Folder"
        if (-not (Test-Path -LiteralPath $EnvDir)) {
            Write-WhatIf "run uv venv `"$EnvDir`""
        }
        Write-WhatIf "run uv pip install --python `"$EnvDir`" mitmproxy==$MitmproxyVersion"
        return
    }
    New-Item -ItemType Directory -Force -Path $Folder | Out-Null
    if (-not (Test-Path -LiteralPath $EnvDir)) {
        Invoke-Tool $Uv @('venv', $EnvDir)
    }
    Invoke-Tool $Uv @('pip', 'install', '--python', $EnvDir, "mitmproxy==$MitmproxyVersion")
    $have = Get-InstalledMitmproxyVersion
    if ($have -ne $MitmproxyVersion) {
        throw "mitmproxy was installed but reports version '$have' instead of $MitmproxyVersion."
    }
    Update-Receipt @{ folder = $Folder; mitmproxyEnv = $EnvDir; mitmproxyVersion = $have }
    Write-Info "mitmproxy $have installed."
}

function New-Certificate {
    Write-Step 'Step: mitmproxy''s certificate'
    if (Test-Path -LiteralPath $CaFile) {
        Write-Info "The certificate already exists ($CaFile), nothing to do."
        return
    }
    Write-Info 'mitmproxy makes its own certificate the first time it runs. I will start mitmdump for a few seconds, wait until'
    Write-Info "the file appears in $CertDir, and stop it again. It listens on this PC only (127.0.0.1)."
    Write-Warn 'That folder also holds the certificate''s SECRET KEY. Never share it. Making the certificate does not trust it yet.'
    if (-not (Confirm-Action 'Create the certificate now?')) {
        Stop-Here 'Alright, no certificate was made. Recording needs it. Run the script again when you are ready.'
    }
    if ($WhatIfPreference) {
        Write-WhatIf "start mitmdump briefly so it creates $CaFile, then stop it"
        return
    }
    $existed = Test-Path -LiteralPath $CertDir
    $process = Start-Process -FilePath (Get-MitmTool 'mitmdump') -ArgumentList '--listen-host', '127.0.0.1', '--listen-port', '0' -WindowStyle Hidden -PassThru
    try {
        $deadline = (Get-Date).AddSeconds(30)
        while (-not (Test-Path -LiteralPath $CaFile) -and (Get-Date) -lt $deadline) {
            Start-Sleep -Milliseconds 500
        }
        Start-Sleep -Seconds 1
    }
    finally {
        & taskkill.exe /PID $process.Id /T /F 2>&1 | Out-Null
    }
    if (-not (Test-Path -LiteralPath $CaFile)) {
        throw "mitmdump did not create $CaFile within 30 seconds."
    }
    Update-Receipt @{ caCreatedByScript = (-not $existed) }
    Write-Info "Certificate created: $CaFile"
}

function Invoke-TrustCertificate {
    Write-Step 'Step: trust the certificate (this Windows user only)'
    if (-not (Test-Path -LiteralPath $CaFile)) {
        Stop-Here "There is no mitmproxy certificate yet ($CaFile). Run the script without options and say yes to recording, or run it with -Record."
    }
    if (Test-CaTrusted) {
        Write-Info 'The certificate is already trusted, nothing to do.'
        return
    }
    $thumbprint = Get-CaThumbprint
    Write-Info 'The game only talks to servers it trusts. For recording, this Windows user has to trust mitmproxy''s certificate.'
    Write-Info "I will add $CaFile to the 'Trusted Root Certification Authorities' of YOUR Windows user (not the whole PC)."
    Write-Info "Its thumbprint is $thumbprint. Windows shows a security warning: click Yes."
    Write-Warn 'While it is trusted and mitmproxy is running, mitmproxy can read this PC''s secure connections.'
    Write-Warn 'Remove it right after recording:  powershell -ExecutionPolicy Bypass -File .\setup.ps1 -RemoveCertificate'
    if (-not (Confirm-Action 'Trust the certificate now?')) {
        Stop-Here 'Alright, the certificate is not trusted. No changes have been made.'
    }
    if ($WhatIfPreference) {
        Write-WhatIf "add the certificate $thumbprint to Cert:\CurrentUser\Root"
        return
    }
    $cert = New-Object System.Security.Cryptography.X509Certificates.X509Certificate2($CaFile)
    $store = Open-RootStore $true
    try {
        $store.Add($cert)
    }
    finally {
        $store.Close()
    }
    if (-not (Test-CaTrusted)) {
        throw 'The certificate was not added (did you click No in the Windows warning?).'
    }
    Update-Receipt @{ certThumbprint = $thumbprint }
    Write-Info 'The certificate is trusted now.'
    Add-Reminder 'The mitmproxy certificate is TRUSTED on this PC. Remove it after recording:  powershell -ExecutionPolicy Bypass -File .\setup.ps1 -RemoveCertificate'
}

function Invoke-RemoveCertificate {
    Write-Step 'Step: remove mitmproxy''s certificate'
    $store = Open-RootStore $false
    try {
        $found = @($store.Certificates | Where-Object { $_.Subject -match 'mitmproxy' })
    }
    finally {
        $store.Close()
    }
    if ($found.Count -eq 0) {
        Write-Info 'No mitmproxy certificate is trusted by this Windows user, nothing to remove.'
        return
    }
    Write-Info 'These certificates will be removed from the trusted roots of this Windows user:'
    foreach ($cert in $found) {
        Write-Info "  $($cert.Subject)   thumbprint $($cert.Thumbprint)   valid until $($cert.NotAfter.ToString('yyyy-MM-dd'))"
    }
    Write-Info 'Windows may ask you to confirm: click Yes.'
    if (-not (Confirm-Action 'Remove them?')) {
        Write-Warn 'The certificate stays trusted. Please remove it when you are done recording.'
        Add-Reminder 'The mitmproxy certificate is STILL TRUSTED on this PC. Remove it:  powershell -ExecutionPolicy Bypass -File .\setup.ps1 -RemoveCertificate'
        return
    }
    if ($WhatIfPreference) {
        Write-WhatIf "remove $($found.Count) certificate(s) from Cert:\CurrentUser\Root"
        return
    }
    $store = Open-RootStore $true
    try {
        foreach ($cert in $found) {
            $store.Remove($cert)
        }
    }
    finally {
        $store.Close()
    }
    $store = Open-RootStore $false
    try {
        $left = @($store.Certificates | Where-Object { $_.Subject -match 'mitmproxy' })
    }
    finally {
        $store.Close()
    }
    if ($left.Count -gt 0) {
        throw 'A mitmproxy certificate is still there (did you click No in the Windows warning?). Run -RemoveCertificate again.'
    }
    Update-Receipt @{ certThumbprint = $null }
    Write-Info 'Done: no mitmproxy certificate is trusted any more.'
}

function Invoke-Collector([string]$Uv, [string[]]$Extra) {
    $script = Join-Path $PSScriptRoot 'collect_game_data.py'
    if (-not (Test-Path -LiteralPath $script)) {
        throw "collect_game_data.py must be next to this script ($PSScriptRoot). Unpack the whole package into one folder."
    }
    $arguments = @('run', 'collect_game_data.py') + $Extra
    if ($Game -and $Extra -notcontains '--game') {
        $arguments += @('--game', $Game)
    }
    if ($WhatIfPreference) {
        Write-WhatIf "run  uv $($arguments -join ' ')  in $PSScriptRoot"
        return
    }
    Push-Location $PSScriptRoot
    try {
        Invoke-Tool $Uv $arguments
    }
    finally {
        Pop-Location
    }
}

# ---- Modes ------------------------------------------------------------------------------------------

function Invoke-Guided {
    Show-Welcome 'Guided'
    $uv = Install-Uv

    Write-Step 'Optional: set up recording'
    Write-Info 'Recording the game''s traffic with mitmproxy gives us what the game''s files and cache do not hold:'
    Write-Info 'the contents and results of battles and other actions. It is optional and needs more setup'
    Write-Info '(mitmproxy, a certificate, administrator rights while recording). You can do it later with -Record.'
    if (Confirm-Action 'Do you also want to set up recording (install mitmproxy and create its certificate)?') {
        Install-Mitmproxy $uv
        New-Certificate
        Add-Reminder 'To record later: run  powershell -ExecutionPolicy Bypass -File .\setup.ps1 -TrustCertificate  once, then  powershell -ExecutionPolicy Bypass -File .\setup.ps1 -Record  (and afterwards  powershell -ExecutionPolicy Bypass -File .\setup.ps1 -RemoveCertificate ).'
    }

    Write-Step 'Step: look for game data and pack it'
    Write-Info 'The collector reads your game folders and the game''s web cache, compares them with the maintainer''s lists'
    Write-Info 'and packs only what we lack into send-me.zip. It changes nothing in your game folders, sends nothing'
    Write-Info 'and takes no account data. Comparing the game files reads about 27 GB and can take 10 to 30 minutes'
    Write-Info '(the first start also downloads Python and brotli, a minute or two).'
    Write-Info 'Please close the game first. The result goes into the folder lost-stories-data next to this script.'
    if (Confirm-Action 'Run the collector now?') {
        Invoke-Collector $uv @()
        Add-Reminder "Look at report.txt, then upload lost-stories-data\send-me.zip (in $PSScriptRoot), if it was made, to a file hoster such as MEGA or MediaFire and send the link to the maintainer."
    }
    else {
        Add-Reminder 'The collector was not run. Run it later with this script, or:  uv run collect_game_data.py'
    }
}

function Get-DocumentsFolder([string]$Name) {
    return Join-Path ([Environment]::GetFolderPath('MyDocuments')) $Name
}

function Invoke-SaveAccount {
    Show-Welcome 'SaveAccount'
    $uv = Install-Uv

    Write-Step 'Step: save what your account holds'
    Write-Warn 'Everything this step writes is PRIVATE: your player name, ids and login. Never send it to anyone.'
    Write-Info 'Choose a folder of your own, not lost-stories-data (the folder with send-me.zip).'
    $out = Read-Text 'Folder' (Get-DocumentsFolder 'lost-stories-my-account')
    $extra = @('--save-account', $out)
    if (Test-Path -Path (Join-Path $Folder '*.flows')) {
        Write-Info "There are recordings (.flows) in $Folder. They can hold more of your account (for example the item box)."
        if (Confirm-Action 'Read them too?') {
            $extra += @('--captures', $Folder)
        }
    }
    if (Confirm-Action 'Also put the game''s logs and crash reports into the private zip?') {
        $extra += '--with-logs'
    }
    Write-Info 'Please close the game first.'
    if (Confirm-Action 'Save your account now?') {
        Invoke-Collector $uv $extra
        Add-Reminder "Your account is saved in $out. Keep it private and never send it to anyone. account-contents-<date>.md lists, in words, what it holds."
    }
}

function Invoke-BackupGame {
    Show-Welcome 'Backup'
    $uv = Install-Uv

    Write-Step 'Step: back up the game'
    if (-not (Find-SevenZip)) {
        Stop-Here '7-Zip was not found. Install it from https://www.7-zip.org/ (free, open source), then start this again.'
    }
    Write-Info 'Choose a folder on a drive with about 26 GB free. The backup holds no account data, so you may share it:'
    Write-Info 'hand out all its parts (.7z.001, .7z.002 ...) together with the .sha256 file.'
    $out = Read-Text 'Folder' (Get-DocumentsFolder 'lost-stories-backup')
    Write-Info 'Please close the game and the DMM Game Player first. Packing takes 15 to 60 minutes.'
    if (Confirm-Action 'Back up the game now?') {
        Invoke-Collector $uv @('--backup', $out)
        Add-Reminder "The game backup is in $out. Keep all its parts and the .sha256 file together."
    }
}

function Invoke-BackupPersonal {
    Show-Welcome 'BackupPersonal'
    $uv = Install-Uv

    Write-Step 'Step: back up your own data'
    Write-Warn 'The zip holds your login. It is PRIVATE: never send it to anyone.'
    $out = Read-Text 'Folder' (Get-DocumentsFolder 'lost-stories-my-account')
    $extra = @('--backup-personal', $out)
    if (Confirm-Action 'Also put the game''s logs and crash reports into it?') {
        $extra += '--with-logs'
    }
    Write-Info 'Please close the game first.'
    if (Confirm-Action 'Back up your own data now?') {
        Invoke-Collector $uv $extra
        Add-Reminder "Your private zip is in $out. Never send it to anyone."
    }
}

function Invoke-Restore {
    Show-Welcome 'Restore'
    $uv = Install-Uv

    Write-Step 'Step: what to restore'
    Write-Info '  1  A complete game backup (codegeass-complete-<date>.7z.001 and its other parts)'
    Write-Info '  2  Your own data (my-private-data-<date>.zip)'
    $choice = ''
    while ($choice -ne '1' -and $choice -ne '2') {
        $choice = Read-Text 'Type 1 or 2' ''
    }
    Write-Info 'Please close the game and the DMM Game Player first. Nothing that exists is replaced: the restore stops instead.'
    if ($choice -eq '1') {
        if (-not (Find-SevenZip)) {
            Stop-Here '7-Zip was not found. Install it from https://www.7-zip.org/ (free, open source), then start this again.'
        }
        $volume = Read-Text 'The full path of the first part (.7z.001)' ''
        Write-Info 'The game itself goes into a new folder of your choice; it must not exist yet.'
        $target = Read-Text 'New install folder' 'C:\Games\codegeass'
        Write-Warn 'Never start the restored game from the DMM Game Player: it may update it.'
        if (Confirm-Action 'Restore the game backup now (about 29 GB)?') {
            Invoke-Collector $uv @('--restore', $volume, '--game', $target)
            Add-Reminder "The game is restored to $target. Never start it from the DMM Game Player."
        }
    }
    else {
        $zip = Read-Text 'The full path of your my-private-data zip' ''
        Write-Info 'Its files go back into AppData\LocalLow\dmm, and the game''s registry key is imported.'
        if (Confirm-Action 'Restore your own data now?') {
            Invoke-Collector $uv @('--restore-personal', $zip)
        }
    }
}

function Invoke-Record {
    Show-Welcome 'Record'
    $uv = Install-Uv
    Install-Mitmproxy $uv
    New-Certificate

    Write-Step 'Check: is the certificate trusted?'
    if ($WhatIfPreference) {
        Write-WhatIf 'check that the certificate is trusted by this Windows user (stop here if not)'
    }
    elseif (-not (Test-CaTrusted)) {
        Stop-Here 'The mitmproxy certificate is not trusted by this Windows user yet. Run  powershell -ExecutionPolicy Bypass -File .\setup.ps1 -TrustCertificate  first (it explains and asks), then start this again.'
    }
    else {
        Write-Info 'Yes, the certificate is trusted.'
    }

    Write-Step 'Please read before recording'
    Write-Warn 'It is your account and your decision: recording the game''s traffic may go against the game''s terms of service,'
    Write-Warn 'and nobody can promise it is without risk for your account.'
    Write-Warn 'Only play normally. Never use mitmproxy to change or repeat requests against the real server.'
    Write-Warn 'The raw recording holds private data (login id, tokens, player name, chat). NEVER send the .flows file.'
    if (-not (Confirm-Action 'I understand and want to record. Continue?')) {
        Stop-Here 'Alright, nothing was recorded.'
    }

    $stamp = (Get-Date).ToString('yyyyMMdd-HHmm')
    $name = "recording-$stamp"
    if (-not $Yes -and -not [Console]::IsInputRedirected) {
        Write-Info 'Name this recording for what you will do (letters, digits, - and _), for example battle-4-24-3.'
        $typed = Read-Host "Name [Enter = $name]"
        if ($typed.Trim()) {
            $name = ($typed.Trim() -replace '[^A-Za-z0-9_-]', '-')
        }
    }
    $flows = Join-Path $Folder "$name.flows"
    $mitmweb = Get-MitmTool 'mitmweb'
    $mitmArguments = @('--mode', 'local:Vuplex WebView', '--allow-hosts', 'app\.lost-stories\.net', '--save-stream-file', $flows)

    Write-Step 'Step: start the recording (administrator)'
    Write-Info 'mitmweb needs administrator rights for its local mode. I can open an administrator PowerShell window for it:'
    Write-Info '  - Windows asks "Do you want to allow this app to make changes?": click Yes.'
    Write-Info '  - The window runs mitmweb and a browser tab opens with its view. Leave the window open.'
    Write-Info "  - Then start the game, AFTER mitmweb is running, and play what you want to record."
    Write-Info '  - When you are done, close the game, click into the administrator window and press Ctrl+C, then Enter.'
    Write-Info "The recording goes to $flows"
    Write-Info 'It records only the game server (app.lost-stories.net).'
    $elevate = Confirm-Action 'Open the administrator window and start recording?'
    if (-not $elevate) {
        Write-Info 'Then do it yourself. Open PowerShell as administrator (right-click, Run as administrator) and run:'
        Write-Host ''
        Write-Host ('  & "{0}" --mode "local:Vuplex WebView" --allow-hosts "app\.lost-stories\.net" --save-stream-file "{1}"' -f $mitmweb, $flows)
        Write-Host ''
        if (-not $Yes) {
            Read-Host 'Press Enter here when you have stopped the recording (Ctrl+C in that window)'
        }
    }
    elseif ($WhatIfPreference) {
        Write-WhatIf "open an administrator PowerShell that runs mitmweb --mode `"local:Vuplex WebView`" --allow-hosts `"app\.lost-stories\.net`" --save-stream-file `"$flows`", and wait until it closes"
    }
    else {
        New-Item -ItemType Directory -Force -Path $Folder | Out-Null
        $quoted = ($mitmArguments | ForEach-Object { "'" + ($_ -replace "'", "''") + "'" }) -join ' '
        $inner = "try { & '" + ($mitmweb -replace "'", "''") + "' $quoted } finally { Write-Host ''; Read-Host 'Recording stopped. Press Enter to close this window' }"
        $encoded = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($inner))
        $startArguments = @{
            FilePath     = 'powershell.exe'
            ArgumentList = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-EncodedCommand', $encoded)
            Wait         = $true
        }
        if (-not (Test-Admin)) {
            $startArguments['Verb'] = 'RunAs'
        }
        Write-Info 'Opening the window now. This script waits until you close it.'
        Start-Process @startArguments
    }

    Write-Step 'Step: pack the recording'
    if (-not $WhatIfPreference -and -not ((Test-Path -LiteralPath $flows) -and (Get-Item -LiteralPath $flows).Length -gt 0)) {
        Add-Reminder "No recording was found at $flows. Was the game started after mitmweb? Run  powershell -ExecutionPolicy Bypass -File .\setup.ps1 -Record  again."
    }
    else {
        Write-Info 'The collector reads your .flows files on this PC only. It keeps only the game''s requests and answers, never'
        Write-Info 'the headers, leaves out chat, payments, login and device reports, and masks every person (ids, names, comments).'
        Write-Info 'Anything still holding your own name or ids is left out and counted in report.txt.'
        $onlyRecording = Confirm-Action 'Pack only the recording (takes seconds)? n = also compare your game files (10 to 30 minutes)'
        $extra = @('--captures', $Folder)
        if ($onlyRecording) {
            $extra += @('--no-files', '--no-cache')
        }
        if (Confirm-Action 'Run the collector now?') {
            Invoke-Collector $uv $extra
            Add-Reminder "Look through lost-stories-data\send-me.zip (in $PSScriptRoot): open a few files and search for your player name and id. Upload it (MEGA, MediaFire or similar) and send the link to the maintainer only if nothing personal is left. NEVER send the .flows file."
        }
    }

    if (Test-CaTrusted) {
        Write-Step 'Step: remove the certificate'
        Write-Info 'Recording is over, so mitmproxy''s certificate should not stay trusted.'
        Invoke-RemoveCertificate
    }
}

function Invoke-Uninstall {
    Show-Welcome 'Uninstall'
    $receipt = Read-Receipt
    if ($receipt.Count -eq 0) {
        Write-Info "No receipt found ($ReceiptPath): this script installed nothing on this PC, or the receipt was deleted."
        Write-Info 'I can still remove a trusted mitmproxy certificate.'
    }

    Invoke-RemoveCertificate

    Write-Step 'Step: remove the mitmproxy folder'
    $envDir = if ($receipt['mitmproxyEnv']) { [string]$receipt['mitmproxyEnv'] } else { $EnvDir }
    if (-not (Test-Path -LiteralPath $envDir)) {
        Write-Info "There is no mitmproxy folder at $envDir, nothing to do."
    }
    elseif (-not (Test-Path -LiteralPath (Join-Path $envDir 'pyvenv.cfg'))) {
        Write-Warn "$envDir does not look like the folder this script made (no pyvenv.cfg). I leave it alone."
    }
    else {
        Write-Info "I will delete $envDir (mitmproxy and its Python packages). Your recordings in the parent folder stay."
        if (Confirm-Action 'Delete it?') {
            if ($WhatIfPreference) {
                Write-WhatIf "delete the folder $envDir"
            }
            else {
                Remove-Item -LiteralPath $envDir -Recurse -Force
                Update-Receipt @{ mitmproxyEnv = $null; mitmproxyVersion = $null }
                Write-Info 'Deleted.'
            }
        }
    }

    Write-Step 'Step: mitmproxy''s certificate folder'
    if ($receipt['caCreatedByScript'] -eq $true -and (Test-Path -LiteralPath $CertDir)) {
        Write-Info "This script created $CertDir. It holds the certificate's secret key."
        if (Confirm-Action 'Delete that folder?') {
            if ($WhatIfPreference) {
                Write-WhatIf "delete the folder $CertDir"
            }
            else {
                Remove-Item -LiteralPath $CertDir -Recurse -Force
                Update-Receipt @{ caCreatedByScript = $false }
                Write-Info 'Deleted.'
            }
        }
    }
    else {
        Write-Info "Leaving $CertDir alone (this script did not create it, or it is gone)."
    }

    Write-Step 'Step: uv'
    switch ($receipt['uvInstalledBy']) {
        'winget' {
            Write-Info 'This script installed uv with winget. I can remove it with:  winget uninstall --id astral-sh.uv -e'
            Write-Info 'uv''s cache (downloaded Python and packages) stays; "uv cache clean" removes it first.'
            if (Confirm-Action 'Uninstall uv?') {
                if ($WhatIfPreference) {
                    Write-WhatIf 'run winget uninstall --id astral-sh.uv -e'
                }
                else {
                    & winget.exe uninstall --id astral-sh.uv -e
                    Update-Receipt @{ uvInstalledBy = $null; uvPath = $null }
                }
            }
        }
        'installer' {
            Write-Info 'This script installed uv with its official installer. Removing it is manual: run "uv cache clean",'
            Write-Info 'then delete uv.exe, uvx.exe and uvw.exe in %USERPROFILE%\.local\bin. See https://docs.astral.sh/uv/getting-started/installation/'
        }
        default {
            Write-Info 'uv was on this PC before this script, so I leave it.'
        }
    }

    if (-not $WhatIfPreference -and (Test-Path -LiteralPath $ReceiptPath)) {
        $receipt = Read-Receipt
        $leftover = @('mitmproxyEnv', 'certThumbprint', 'uvInstalledBy', 'caCreatedByScript') | Where-Object { $receipt[$_] }
        if (-not $leftover) {
            Remove-Item -LiteralPath $ReceiptPath -Force
        }
    }
    Add-Reminder "Your recordings (.flows in $Folder) and lost-stories-data were not touched. Delete them yourself when you no longer need them."
}

# ---- Main -------------------------------------------------------------------------------------------

function Show-Reminders {
    Write-Host ''
    if ($script:Reminders.Count -gt 0) {
        Write-Host 'Reminders' -ForegroundColor Cyan
        foreach ($reminder in $script:Reminders) {
            Write-Host "  - $reminder"
        }
        Write-Host ''
    }
    Write-Host "Alright! We're done." -ForegroundColor Green
}

# The menu: the package's one entry point. With -Yes there is nobody to choose, so it collects, as
# the script did without a mode before 0.2.0.
function Select-Mode {
    if ($Yes) {
        return 'Guided'
    }
    $items = [ordered]@{
        '1' = @('Guided', 'Collect game data for the maintainer (send-me.zip)')
        '2' = @('SaveAccount', 'Save what my account holds (PRIVATE, stays on this PC)')
        '3' = @('Backup', 'Back up the game (7-Zip parts, about 26 GB)')
        '4' = @('BackupPersonal', 'Back up my own data: login and registry key (PRIVATE zip)')
        '5' = @('Restore', 'Restore a game backup or my own data')
        '6' = @('RemoveCert', 'Remove the mitmproxy certificate (if you ever recorded)')
        '7' = @('Uninstall', 'Uninstall what this script installed')
    }
    Write-Host ''
    Write-Host "Lost Stories contributor package (setup version $SetupVersion)" -ForegroundColor Cyan
    Write-Host 'What would you like to do?'
    foreach ($key in $items.Keys) {
        Write-Host "  $key  $($items[$key][1])"
    }
    Write-Host '  0  Nothing, quit'
    while ($true) {
        $choice = Read-Text 'Type a number' ''
        if ($choice -eq '0') {
            Stop-Here 'Alright, no changes have been made.'
        }
        if ($items.Contains($choice)) {
            return $items[$choice][0]
        }
        Write-Host 'Sorry, please type one of the numbers above.'
    }
}

function Invoke-Main {
    try {
        $chosen = if ($Mode -eq 'Menu') { Select-Mode } else { $Mode }
        switch ($chosen) {
            'Record' { Invoke-Record }
            'Trust' { Show-Welcome 'Trust'; Invoke-TrustCertificate }
            'RemoveCert' { Show-Welcome 'RemoveCert'; Invoke-RemoveCertificate }
            'Uninstall' { Invoke-Uninstall }
            'SaveAccount' { Invoke-SaveAccount }
            'Backup' { Invoke-BackupGame }
            'BackupPersonal' { Invoke-BackupPersonal }
            'Restore' { Invoke-Restore }
            default { Invoke-Guided }
        }
        Show-Reminders
    }
    catch {
        Write-Host ''
        Write-Host 'oh no!' -ForegroundColor Red
        Write-Host $_.Exception.Message -ForegroundColor Red
        Write-Host ''
        Write-Host 'Oh no, something went wrong. Please copy ALL the text in this window (select it with the mouse, then press Enter)'
        Write-Host 'and send it to the maintainer. Nothing was sent anywhere by this script.'
        exit 1
    }
}

# Dot-sourcing (". .\setup.ps1") only loads the functions, for testing.
if ($MyInvocation.InvocationName -ne '.') {
    Invoke-Main
}
