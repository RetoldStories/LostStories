# Testing the game in a Hyper-V VM

Written 2026-11-13, updated 2026-11-14. Audience: you. Related: [Replacing the server](../../offline-server/docs/30-replacing-the-server.md), [Boot sequence and transport](../../offline-server/docs/31-boot-sequence.md), [Our server: design](../../offline-server/docs/40-our-server.md), [BepInEx and our plugin](../tooling/53-our-bepinex-plugin.md).

How a copy of the game runs against our server without touching this PC's game install, hosts file or certificate store.

**State 2026-11-14: the game runs in the VM against our server, on both routes.** Boot, login and the prologue work; it then loops back to the title because the tutorial calls are not built ([Tutorial flow](../../offline-server/docs/41-tutorial-flow.md#seen-with-the-real-client-2026-11-13)). With BepInEx, the game's log arrives live on this PC.

| Part | State |
|---|---|
| VM `CGLS Test VM` | Generation 2, tiny11 25H2 guest (reports Windows 10 Pro, build 26200), user `Test`, Guest Service Interface on |
| Network | Internal switch `cgls-internal`, host `192.168.250.1/24`, guest `192.168.250.2/24`, no gateway |
| Game copy | `C:\Games\codegeass` plus the caches, unpacked in the guest, file counts match |
| Route A (hosts entry, unmodified game) | Works since 2026-11-13 |
| Route B (our BepInEx plugin, no hosts entry) | Works since 2026-11-14, with complete core libraries for BepInEx ([BepInEx and our plugin](../tooling/53-our-bepinex-plugin.md)) |
| Graphics | GPU partitioning of the host's RTX 3080 (about half), host NVIDIA driver 32.0.16.2114 copied into the guest. Without it the screen stays black |
| Tooling | `cgls vm ...` on the host, guest scripts in `C:\cgls-transfer` ([below](#tooling)) |

## In short

- **The VM gets a copy of the game** and runs it straight from `ロススト.exe` with dummy launcher arguments. No DMM Game Player, no DMM account.
- **The VM sits on a Hyper-V *internal* switch:** it can reach this PC, and nothing else. Even a mistake cannot reach the real server.
- **Our server runs on this PC** and listens with HTTPS on the internal switch's address, `192.168.250.1:443`.
- **Inside the VM** the game is pointed at our server in one of two ways:
  - **Route A:** a hosts entry plus our CA. The game stays unmodified; this is the reference for "the original client works with our server".
  - **Route B:** our BepInEx plugin. No hosts entry, and the game's log is forwarded live. The better choice for daily testing (my recommendation, not decided).
- **When the VM cannot reach the server,** check the network category first ([Host firewall](#host-firewall)).

## Layout

```
 this PC (host)                              VM (Windows guest)
 ─────────────                               ──────────────────
 offline-server                              game copy  C:\Games\codegeass
   listens on 192.168.250.1:443 (HTTPS)        route B: + BepInEx, our plugin, complete core libraries
   writes data/server.log, data/game.log     cache copy %USERPROFILE%\AppData\LocalLow\dmm\ロススト
        │                                    route A: hosts app.lost-stories.net -> 192.168.250.1
        │                                    our CA in Trusted Root (both routes)
        └──── vEthernet "cgls-internal" ──── NIC, 192.168.250.2, no gateway, no internet
```

## Setting it up

### 1. Network: an internal switch

On the host, in an admin PowerShell:

```powershell
New-VMSwitch -Name cgls-internal -SwitchType Internal
New-NetIPAddress -InterfaceAlias "vEthernet (cgls-internal)" -IPAddress 192.168.250.1 -PrefixLength 24
```

Give the VM only this one network adapter. In the guest, set a static address `192.168.250.2/24` with no gateway and no DNS server. Then open the host firewall ([below](#host-firewall)).

**Why internal:** the real server, the DMM SDK host, crash reports and push notifications are all unreachable from the VM. The game does not need them: the DMM login check fails without effect, and nothing at boot waits for the others (verified in the VM; [Replacing the server](../../offline-server/docs/30-replacing-the-server.md#hosts)).

### 2. The VM and its graphics

Windows 10 or 11 guest (needs its own licence), generation 2, about 100 GB disk (the game cache alone is about 27 GB), 8 GB RAM or more.

**A GPU share is needed.** Without one, Unity runs on Windows' software renderer, but the web view's Chromium logs `Failed to launch GPU process` over and over and the screen stays black (seen 2026-11-13). GPU partitioning works on this Windows 10 host with the tiny11 guest:

1. VM off. Admin PowerShell on the host:
   `Set-VM -Name 'CGLS Test VM' -ProcessorCount 4 -AutomaticCheckpointsEnabled $false -GuestControlledCacheTypes $true -LowMemoryMappedIoSpace 1GB -HighMemoryMappedIoSpace 32GB`,
   `Set-VMMemory -VMName 'CGLS Test VM' -DynamicMemoryEnabled $false -StartupBytes 8GB`,
   `Add-VMGpuPartitionAdapter -VMName 'CGLS Test VM'`, then `Set-VMGpuPartitionAdapter` with `Min*` 1 and `Max*`/`Optimal*` 500000000 for VRAM, encode, decode and compute (the scale goes to 1,000,000,000).
2. VM on. Host: `cgls vm gpu-driver` stages the host's driver folder (`DriverStore\FileRepository\nv_dispsi.inf_amd64_*`, 221 files) and the `nv*` files of `System32` and `SysWOW64` in the guest's `C:\cgls-transfer\gpu-driver\`. `Copy-VMFile` cannot write into the guest's `System32` (access denied).
3. Guest, admin: `install-gpu-driver.ps1` moves them to `System32\HostDriverStore\FileRepository`, `System32` and `SysWOW64`. Restart the VM.

**Repeat 2 and 3 after every NVIDIA driver update on the host.** Hyper-V allows no checkpoints while a GPU share is attached: to go back, remove it (`Remove-VMGpuPartitionAdapter`), apply the checkpoint, and add it again.

### 3. Copy the game into the VM

**Copy, never move.** The originals on this PC stay as they are.

| What | From (host) | To (guest) | Size (2026-11-13) |
|---|---|---|---|
| Install folder, without `debug.log` | `D:\Games\codegeass` | `C:\Games\codegeass` | 0.6 GB, 258 files |
| Raw files, catalogs, bundle hash list | `C:\Users\<user>\AppData\LocalLow\dmm\ロススト\` `raw_data`, `com.unity.addressables`, `asset-bundle` | the same path under the guest user's profile | 7.2 GB, 8,783 files |
| **Bundle cache** | `C:\Users\<user>\AppData\LocalLow\Unity\dmm_ロススト` | the same path under the guest user's profile | 20.2 GB, 68,621 files |

**Not copied:** `Vuplex.WebView` (the web view's browser profile with your account's cookies and storage, private), `backtrace` (crash reports), `Unity` (analytics), the `Player*.log` files, and the registry. The VM starts as a new install.

Without the caches the game would download everything again from our server, and bundle downloads use a client with its own certificate list ([Boot sequence](../../offline-server/docs/31-boot-sequence.md#certificates)). With them only one bundle is missing.

**How:** `cgls vm game` packs the three parts as uncompressed zips in `work/vm-transfer/` and copies them into the guest's `C:\cgls-transfer\`; `unpack.ps1` unpacks them there. `tar.exe` cannot open a Japanese folder given with `-C` ("could not chdir"), so the script unpacks into ASCII staging folders and then moves them. The zips are copies and may be deleted.

### 4. Start command

```
C:\Games\codegeass\ロススト.exe /access_token=x /viewer_id=1 /onetime_token=y
```

Always use the **same `viewer_id`**, or the client forgets its account ([Our server](../../offline-server/docs/40-our-server.md#how-the-client-tells-a-new-account-from-an-existing-one)). `C:\cgls-transfer\start-cgls.ps1` starts the game this way, and `Start CGLS test.cmd` on the desktop runs it (a shortcut made by script failed on the Japanese exe name).

### 5. Checkpoint

Take a Hyper-V checkpoint before the first start (without a GPU share attached, see step 2). Going back to it gives a fresh install with no stored account.

### 6. Certificate (both routes)

Our server always speaks HTTPS.

1. `cgls server certs --host app.lost-stories.net 192.168.250.1` makes the local CA and the server certificate in `work/certs/`, valid for the host name (route A) and the IP address (route B). OpenSSL from Git for Windows, nothing new installed.
2. `cgls vm cert` copies the CA into the guest. Import it into the **VM's** "Trusted Root Certification Authorities" store, in an admin PowerShell in the guest: `Import-Certificate -FilePath C:\cgls-transfer\cgls-ca.crt -CertStoreLocation Cert:\LocalMachine\Root`. This PC's store stays untouched.

Verified: the web view (Chromium) and Unity's requests trust the CA, by name and by IP.

### 7a. Route A: hosts entry

Guest, admin: `check-net.ps1` writes `192.168.250.1  app.lost-stories.net` into the hosts file (backup once) and tests name lookup, TCP 443 and HTTPS. It must end with `HTTP 200`.

### 7b. Route B: BepInEx plugin

1. Host, game closed in the VM: `cgls vm bepinex` copies BepInEx, our plugin, the complete core libraries and Doorstop's setting into `C:\Games\codegeass` ([BepInEx and our plugin](../tooling/53-our-bepinex-plugin.md#installing-and-checking-in-the-vm)).
2. Guest, admin: `check-net.ps1 -NoHosts` removes the hosts line, checks that `app.lost-stories.net` no longer resolves, and tests `https://192.168.250.1/web/index.html`.
3. Start the game. Guest: `check-bepinex.ps1` shows whether BepInEx and the plugin run.

Verified 2026-11-14: with no hosts line and the name not resolving, the game reached the title screen with the same requests as on route A (web app, `TopPage`, catalogs).

### Host firewall

Two things are needed on this PC (admin PowerShell):

1. A rule for the port, bound to addresses (a rule with `-InterfaceAlias "vEthernet (cgls-internal)"` alone did not let the VM through):
   `New-NetFirewallRule -DisplayName "CGLS server" -Direction Inbound -Protocol TCP -LocalPort 443 -LocalAddress 192.168.250.1 -RemoteAddress 192.168.250.0/24 -Action Allow`
2. **The VM network must be Private.** The server runs under the base interpreter `C:\Users\<user>\AppData\Local\Python\pythoncore-3.12-64\python.exe` (the venv's `python.exe` only starts it). Windows created an Allow (Private) and a Block (Public) rule for it, and a Block rule wins over the port rule. Fix: `Set-NetConnectionProfile -InterfaceAlias "vEthernet (cgls-internal)" -NetworkCategory Private` (or disable that interpreter's Block rules).

**The Private setting does not last** (seen 2026-11-14): the internal switch has no gateway, so Windows sees an unidentified network ("Nicht identifiziertes Netzwerk") and resets it to Public, probably on a host restart (not checked when exactly). **Check it first whenever the VM cannot reach the server** (no admin needed): `Get-NetConnectionProfile -InterfaceAlias "vEthernet (cgls-internal)"` must say `Private`.

**Before each VM session, set it by hand** (your decision, 2026-11-15; admin PowerShell):

```powershell
Set-NetConnectionProfile -InterfaceAlias 'vEthernet (cgls-internal)' -NetworkCategory Private
```

Not used, for reference (both unverified): a scheduled task running as SYSTEM could run that command on every `Microsoft-Windows-NetworkProfile/Operational` event 10000 (network connected) and at startup. The local security policy (`secpol.msc`, Network List Manager Policies, Unidentified Networks, Location type Private) would also work, but it makes every unidentified network Private, not only this switch.

Symptom of a blocked port: TCP 443 times out (not "refused") while the server is listening. A non-admin shell on this PC sees no firewall rules at all, so rule checks need an admin shell.

## Watching a run

- **Server console and `offline-server/data/server.log`:** every path the client asks for. Unknown calls answer `200 {}` and are logged.
- **`offline-server/data/game.log` (route B):** the game's log, live: BepInEx, our plugin and Unity's own messages ([BepInEx and our plugin](../tooling/53-our-bepinex-plugin.md#log-forwarding)). The game's errors also show on the server console, marked `game:`.
- **In the guest:** Unity's log `%USERPROFILE%\AppData\LocalLow\dmm\ロススト\Player.log` (`show-log.ps1` shows its end) and BepInEx's `C:\Games\codegeass\BepInEx\LogOutput.log` (`check-bepinex.ps1`). `Copy-VMFile` only copies into the guest, so on route A these stay there; ways out would be an upload script over the HTTPS route (not built), an SMB share, or mounting the VM disk while it is off.
- **Backtrace is no log source** (read from `Zero.BackTrace/BackTraceService.cs`, 2026-11-14): it sends only error reports (exceptions with stack traces, device data) to `https://submit.backtrace.io/f4samurai/<token>/json`, and in release builds only a sample (code default `samplingRateOnRelease = 0.001`; the actual value comes from the bundle `backtraceondemandconfigurerelease`, not read). Unsent reports stay in a local `backtrace` folder. `Player.log` already holds every error.

## Tooling

The host side is part of our CLI ([Our CLI and scripts](../tooling/51-cli.md)): `cgls vm <command>`, run from the project root while the VM is running. All of them copy with `Copy-VMFile` in one PowerShell run (`cgls/vm/host/copy-files.ps1`), need membership in Hyper-V Administrators but no admin rights, and only read the game folders. Defaults: VM `CGLS Test VM`, `--name` for another. A file the running game holds open cannot be replaced (`0x800704C8`): close the game first.

| Command | Copies into the guest |
|---|---|
| `cgls vm scripts [--guest-user Test]` | Every guest script below (all `.ps1` files in `cgls/vm/guest/`) to `C:\cgls-transfer\`, and `Start CGLS test.cmd` to the guest user's desktop. Run it again after any script change |
| `cgls vm game [--repack]` | Packs the three parts of the game copy as uncompressed zips in `work/vm-transfer/` (reused unless `--repack`, e.g. after a game update), then copies them to `C:\cgls-transfer\` |
| `cgls vm cert` | `work/certs/cgls-ca.crt` to `C:\cgls-transfer\` |
| `cgls vm bepinex [--corlib DIR] [--no-corlib]` | `tools/BepInEx/`, `plugins/CglsRedirect/bin/CglsRedirect.dll`, the complete core libraries from `tools/corlib-2021.3/` (to `BepInEx\corlib\`), and `doorstop_config.ini` with `dll_search_path_override = BepInEx\corlib`, all into `C:\Games\codegeass`. The original in `tools/BepInEx` stays unchanged |
| `cgls vm gpu-driver` | The host's NVIDIA driver, staged in `C:\cgls-transfer\gpu-driver\` |

The guest scripts live in `cgls-tools/src/cgls/vm/guest/`. They are plain ASCII (the Japanese name is built from character codes), because the guest has no Python and pasting into it does not work reliably. Run them in the guest with `powershell -ExecutionPolicy Bypass -File C:\cgls-transfer\<script>`.

| Script | Where it runs | What it does |
|---|---|---|
| `unpack.ps1` | Guest, as the playing user | Unpacks the three zips through ASCII staging folders, checks file counts, skips parts already complete |
| `start-cgls.ps1` | Guest | Starts the game with `/access_token=x /viewer_id=1 /onetime_token=y`. The desktop `Start CGLS test.cmd` runs it |
| `check-net.ps1 [-NoHosts]` | Guest, admin | Backs up and rewrites the hosts file with one line for `app.lost-stories.net`, then tests name lookup, TCP 443 and HTTPS. `-NoHosts`: removes the line instead and tests HTTPS against the IP (route B) |
| `check-bepinex.ps1 [-Lines 40]` | Guest, after a game start | BepInEx files, Doorstop settings, which `winhttp.dll` the game loaded, hosts lines (warns on route A), plugin settings, the newest preloader crash log, BepInEx lines from `Player.log`, and the plugin's lines and the end of `LogOutput.log` |
| `show-log.ps1` | Guest | Shows the end of the game's `Player.log` |
| `install-gpu-driver.ps1` | Guest, admin | Moves the staged driver into the system folders |

## Without a VM (2026-11-13)

Checked on this PC, read-only:

| Fact | Verified |
|---|---|
| The game's PlayerPrefs are in the registry under `HKCU\Software\dmm\ロススト` (company `dmm`, product `ロススト` from `ロススト_Data/app.info`). They hold the encrypted `snsUserId` of **the real account** and the stored `viewer_id` hash | Key exists. Contents not read |
| The web view runs as a second program: `ロススト_Data/Plugins/x86_64/VuplexWebViewChromium/Vuplex WebView.vuplex` (a renamed Chromium helper) | Yes |
| The only other programs are `ロススト.exe` and `UnityCrashHandler64.exe` | Yes |
| The registry key is **not** in the backup ([Backup](../project/91-backup-and-privacy.md)) | Yes |

**Starting the real game on this PC against our server would change real game data.** Dummy launcher arguments give a different `viewer_id`, so at once the client forgets the real account's stored `snsUserId`, and after `user/create` it stores ours instead. The download cache in `LocalLow` is shared too. So any test of the game on this PC needs your OK and a registry export first, or a separate Windows user (own `HKCU` and `LocalLow`) with a copy of the game.

Safe without a VM and without the game:

1. **API only:** the REST Client files in `offline-server/requests/`.
2. **The web app in a browser** (unverified whether it runs without Unity): start Edge with its own profile and every host name except `localhost` blocked:
   `msedge --user-data-dir="%TEMP%\cgls-edge" --host-resolver-rules="MAP * ~NOTFOUND, EXCLUDE localhost" http://localhost:18080/web/index.html`.
   This also stops the hardcoded `wss://chat.lost-stories.net`.

If the real game is ever run on this PC: take the PC offline (loopback still works), or block outbound traffic of all three programs to everything but `127.0.0.0/8` in Windows Firewall.

## Answered questions

| Question | Answer |
|---|---|
| Does Unity run on the VM's software renderer? | Unity yes, but the web view stays black. GPU partitioning works (2026-11-13) |
| Does the web view trust a CA in the VM's Windows store? | Yes, by name and by IP (2026-11-13/14) |
| Does the game run without the DMM SDK host? | Yes, the failed login check changes nothing (2026-11-13) |
| Does BepInEx run in this game? | Only with complete core libraries ([BepInEx and our plugin](../tooling/53-our-bepinex-plugin.md#the-games-stripped-core-libraries)), then yes (2026-11-14) |

Still open: the tutorial calls on our server ([Tutorial flow](../../offline-server/docs/41-tutorial-flow.md)).
