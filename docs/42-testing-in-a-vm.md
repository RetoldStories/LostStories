# Testing the game in a Hyper-V VM

Written 2026-11-13. Audience: you. Related: [Replacing the server](30-replacing-the-server.md), [Boot sequence and transport](31-boot-sequence.md), [Our server: design](40-our-server.md), [How BepInEx and Harmony work](52-bepinex-and-harmony.md).

How the live test (next step 2 in [Progress](00-progress.md)) runs without touching this PC's game install, hosts file or certificate store.

**State 2026-11-13: the game runs in the VM against our server.** Boot, login and the prologue work; it then loops back to the title because the tutorial calls are not built ([Tutorial flow](41-tutorial-flow.md#seen-with-the-real-client-2026-11-13)).

| Part | State |
|---|---|
| VM `CGLS Test VM` | Generation 2, tiny11 25H2 guest (reports Windows 10 Pro, build 26200), user `Test`, Guest Service Interface on |
| Network | Internal switch `cgls-internal`, host `192.168.250.1/24`, guest `192.168.250.2/24`, no gateway |
| Game copy | Unpacked in the guest, file counts match |
| Route | A: hosts entry, CA imported in the guest, server on `192.168.250.1:443` |
| Graphics | GPU partitioning of the host's RTX 3080 (about half), host NVIDIA driver 32.0.16.2114 copied into the guest. Without it the screen stayed black |
| Tooling | `cgls vm ...` on the host, guest scripts in `C:\cgls-transfer` ([below](#tooling)) |

## In short

- **The VM gets a copy of the game** and runs it straight from `ロススト.exe` with dummy launcher arguments. No DMM Game Player, no DMM account.
- **The VM sits on a Hyper-V *internal* switch:** it can reach this PC, and nothing else. Even a mistake cannot reach the real server.
- **Our server runs on this PC** and listens on the internal switch's address.
- **Inside the VM** the game is pointed at our server, either with a hosts entry plus a local certificate (route A, the unmodified game) or with a BepInEx plugin (route B).
- **A checkpoint** before the first start gives a clean "new install" any time.

## Layout

```
 this PC (host)                              VM (Windows guest)
 ─────────────                               ──────────────────
 offline-server                              game copy  C:\Games\codegeass
   listens on 192.168.250.1:443 (A)          cache copy %USERPROFILE%\AppData\LocalLow\dmm\ロススト
          or 192.168.250.1:18080 (B)         hosts: app.lost-stories.net -> 192.168.250.1 (A)
        │                                    our CA in Trusted Root (A)
        └──── vEthernet "cgls-internal" ──── NIC, 192.168.250.2, no gateway, no internet
```

The addresses are examples.

## Steps

### 1. Network: an internal switch

On the host, in an admin PowerShell:

```powershell
New-VMSwitch -Name cgls-internal -SwitchType Internal
New-NetIPAddress -InterfaceAlias "vEthernet (cgls-internal)" -IPAddress 192.168.250.1 -PrefixLength 24
```

Give the VM only this one network adapter. In the guest, set a static address `192.168.250.2/24` with no gateway and no DNS server. Allow the server port through the host firewall, for that interface only.

**Why internal:** the real server, the DMM SDK host, crash reports and push notifications are all unreachable from the VM. The game does not need them: the DMM login check fails without effect, and nothing at boot waits for the others ([Replacing the server](30-replacing-the-server.md#hosts)).

### 2. The VM

- Windows 10 or 11 guest (needs its own licence), generation 2, about 100 GB disk (the game cache alone is about 27 GB), 8 GB RAM or more.
- **Graphics (open question):** a Hyper-V VM has no real GPU. Windows then renders with its software driver (WARP), which supports Direct3D 11, so Unity should start, slowly. GPU partitioning (`Add-VMGpuPartitionAdapter`, present on this host) can give the VM part of the real GPU, but on a Windows 10 host it is not officially supported. Try software rendering first.
- Use a plain console or basic session first. Enhanced session (RDP) also works for 3D, but adds one more unknown.

**Result 2026-11-13: without a GPU the game showed a black screen.** Unity itself ran (Direct3D 11), but the web view's Chromium logged `Failed to launch GPU process` over and over and never loaded the web app. **GPU partitioning fixed it** (works on this Windows 10 host with the tiny11 guest):

1. VM off. Admin PowerShell on the host:
   `Set-VM -Name 'CGLS Test VM' -ProcessorCount 4 -AutomaticCheckpointsEnabled $false -GuestControlledCacheTypes $true -LowMemoryMappedIoSpace 1GB -HighMemoryMappedIoSpace 32GB`,
   `Set-VMMemory -VMName 'CGLS Test VM' -DynamicMemoryEnabled $false -StartupBytes 8GB`,
   `Add-VMGpuPartitionAdapter -VMName 'CGLS Test VM'`, then `Set-VMGpuPartitionAdapter` with `Min*` 1 and `Max*`/`Optimal*` 500000000 for VRAM, encode, decode and compute (the scale goes to 1,000,000,000).
2. VM on. Host: `cgls vm gpu-driver` stages the host's driver folder (`DriverStore\FileRepository\nv_dispsi.inf_amd64_*`, 221 files) and the `nv*` files of `System32` and `SysWOW64` in the guest's `C:\cgls-transfer\gpu-driver\`. `Copy-VMFile` cannot write into the guest's `System32` (access denied).
3. Guest, admin: `install-gpu-driver.ps1` moves them to `System32\HostDriverStore\FileRepository`, `System32` and `SysWOW64`. Restart the VM.

**Repeat 2 and 3 after every NVIDIA driver update on the host.** Hyper-V allows no checkpoints while a GPU share is attached: to go back, remove it (`Remove-VMGpuPartitionAdapter`), apply the checkpoint, and add it again.

### 3. Copy the game into the VM

**Copy, never move.** The originals on this PC stay as they are.

Sizes measured 2026-11-13:

| What | From (host) | To (guest) | Size |
|---|---|---|---|
| Install folder, without `debug.log` | `D:\Games\codegeass` | any folder, e.g. `C:\Games\codegeass` | 0.6 GB, 258 files |
| Raw files, catalogs, bundle hash list | `C:\Users\<user>\AppData\LocalLow\dmm\ロススト\` `raw_data`, `com.unity.addressables`, `asset-bundle` | the same path under the guest user's profile | 7.2 GB, 8,783 files |
| **Bundle cache** | `C:\Users\<user>\AppData\LocalLow\Unity\dmm_ロススト` | the same path under the guest user's profile | 20.2 GB, 68,621 files |

**Not copied:** `Vuplex.WebView` (the web view's browser profile with your account's cookies and storage, private), `backtrace` (crash reports), `Unity` (analytics), the `Player*.log` files, and the registry. The VM should start as a new install.

Without the caches the game would download everything again from our server, and bundle downloads use a client that ignores the Windows certificate store ([Boot sequence](31-boot-sequence.md#certificates)). With them only one bundle is missing.

**How (2026-11-13: packed and copied; unpacking is done by you inside the guest):** the three parts are packed as uncompressed zips in `work/vm-transfer/` (`install.zip`, `dmm-locallow.zip`, `unity-cache.zip`), copied into the guest's `C:\cgls-transfer\` with `Copy-VMFile` (needs the VM's Guest Service Interface, now enabled; works as a member of Hyper-V Administrators, no admin rights), and unpacked inside the guest by a script (`unpack.ps1`, copied in the same way). `tar.exe` cannot open a Japanese folder given with `-C` ("could not chdir"), so the script unpacks into an ASCII staging folder and then moves it; the Japanese names inside the zips come out correctly (tested on the host, 2026-11-13). The zips are copies and may be deleted.

### 4. Start command

```
C:\Games\codegeass\ロススト.exe /access_token=x /viewer_id=1 /onetime_token=y
```

Always use the **same `viewer_id`**, or the client forgets its account ([Our server](40-our-server.md#how-the-client-tells-a-new-account-from-an-existing-one)).

In the VM (set up 2026-11-13): `C:\cgls-transfer\start-cgls.ps1` (until 2026-11-14 in `C:\Games\`) starts the game this way, and `Start CGLS test.cmd` on the desktop runs it. A Windows shortcut (`.lnk`) made by script failed on the Japanese exe name, so a script is used instead.

### 5. Checkpoint

Take a Hyper-V checkpoint now, before the first start. Going back to it gives a fresh install with no stored account.

### 6a. Route A: hosts file and local certificate (unmodified game)

The game always uses `https://app.lost-stories.net` ([Replacing the server](30-replacing-the-server.md#redirect-without-the-hosts-file-bepinex)).

1. `cgls server certs` makes the local CA and the server certificate in `work/certs/` (done 2026-11-13, OpenSSL from Git for Windows, nothing new installed).
2. Import the CA into the **VM's** "Trusted Root Certification Authorities" store, in an admin PowerShell in the guest: `Import-Certificate -FilePath C:\cgls-transfer\cgls-ca.crt -CertStoreLocation Cert:\LocalMachine\Root`. This PC's store stays untouched.
3. In the VM's hosts file: `192.168.250.1  app.lost-stories.net`.
4. Our server listens with TLS on `192.168.250.1:443` (see [Our server](40-our-server.md)).
5. Host firewall, see below.
6. Check from the guest without the game: `check-net.ps1` (admin) must end with `HTTP 200`.

#### Host firewall (found 2026-11-13)

Two things are needed on this PC (admin PowerShell):

1. A rule for the port, bound to addresses (a rule with `-InterfaceAlias "vEthernet (cgls-internal)"` alone did not let the VM through):
   `New-NetFirewallRule -DisplayName "CGLS server" -Direction Inbound -Protocol TCP -LocalPort 443 -LocalAddress 192.168.250.1 -RemoteAddress 192.168.250.0/24 -Action Allow`
2. **Python's own Block rules must not apply.** The server runs under the base interpreter `C:\Users\<user>\AppData\Local\Python\pythoncore-3.12-64\python.exe` (the venv's `python.exe` only starts it). Windows created an Allow (Private) and a Block (Public) rule for it when it first asked, and the VM network counts as Public, so the Block won over the port rule. Fix: either mark the VM network Private (`Set-NetConnectionProfile -InterfaceAlias "vEthernet (cgls-internal)" -NetworkCategory Private`, narrowest) or disable that interpreter's Block rules.

**The Private setting does not last** (seen 2026-11-14): the next day the VM network was Public again and TCP 443 timed out, with the server listening. The internal switch has no gateway, so Windows shows it as an unidentified network ("Nicht identifiziertes Netzwerk") and resets its category, probably on a host restart (not verified when exactly). Fix, again in an admin PowerShell: `Set-NetConnectionProfile -InterfaceAlias "vEthernet (cgls-internal)" -NetworkCategory Private`. Check (no admin needed): `Get-NetConnectionProfile -InterfaceAlias "vEthernet (cgls-internal)"` must say `Private`. **Do this check first whenever the VM cannot reach the server.**

Symptom of a blocked port: the guest resolves the name, but TCP 443 times out (not "refused"). A non-admin shell on this PC sees no firewall rules at all, so rule checks need an admin shell.

Two mistakes seen while setting up: a typo in the guest's hosts line (`192.168.205.1`), and `tar.exe` failing on a Japanese `-C` folder (see step 3).

Tests at once whether the unmodified client works and whether the web view (Chromium) trusts the local CA (both open questions).

### 6b. Route B: BepInEx plugin (no hosts file)

Prepared 2026-11-13, **not tested in the game yet**. BepInEx goes into the **VM's copy** of the game only, plus our redirect plugin ([How BepInEx and Harmony work](52-bepinex-and-harmony.md)). The original install on this PC is not touched.

- **Plugin** `plugins/CglsRedirect/src/`, one class per file: `RedirectPlugin.cs` (entry point), `Settings.cs`, `ServerConnectionPatch.cs` (the redirect), and `Logging/` (`LogListener`, `LogQueue`, `LogSender`, `LogLine` for the wire format). The redirect is a Harmony postfix on `Zero.Config.Environment.GetServerConnectionData` replaces the host in its result. Every host the game uses comes from there (web app, API, catalogs, bundles). A larger method was chosen over the one-line getters, which the JIT may inline. After patching, the plugin calls `Environment.SetServerConnectionType` again in case the game set its connection data before the plugin loaded. The host is a BepInEx setting (`BepInEx\config\cgls.redirect.cfg`, `[Server] Host`, default `192.168.250.1`, may carry `:port`). `[Server] Redirect = false` switches the redirect off and keeps only the log forwarding (route A with BepInEx).
- **HTTPS stays** (your decision, 2026-11-13: move to HTTP only if needed). The server certificate also names `IP:192.168.250.1` (`cgls server certs --host app.lost-stories.net 192.168.250.1`); the CA is the same, so no new import in the guest. HTTP would need the one-line `Scheme` getter patched too and would add a second unknown.
- **Build** (since 2026-11-14): `dotnet build plugins\CglsRedirect -c Release`. `CglsRedirect.csproj` follows the official BepInEx 5 plugin template (`BepInEx.Templates` 1.4.0, `bepinex5plugin`), applied by hand: the template itself crashes on SDK 8 and 10 (`Object reference not set to an instance of an object`). Cause, verified 2026-11-14 with local copies: the two `const` parts (`<Version>`, `</Version>`) of the `join` symbol `VersionImpl` in `.template.config/template.json`; without them, or without `VersionImpl`, the template works. Packages (your OK, 2026-11-14), from `nuget.bepinex.dev` through `NuGet.Config` and from nuget.org:

  | Package | Version | Use |
  |---|---|---|
  | `BepInEx.Core` | 5.4.21 (newest on the feed; the VM runs 5.4.23.6) | BepInEx and HarmonyX (2.7.0) to compile against |
  | `UnityEngine.Modules` | 2021.3.45, the game's version | Unity to compile against |
  | `BepInEx.PluginInfoProps` | 1.1.0 | Generates `PluginInfo` (GUID `cgls.redirect`, name, version) from the csproj |
  | `BepInEx.Analyzers` | 1.0.8 | Warnings for common plugin mistakes, build only |
  | `Microsoft.NETFramework.ReferenceAssemblies` | 1.0.2 | .NET Framework 4.7.2 to compile against |

  Pulled in with them: `BepInEx.BaseLib`, `HarmonyX`, `Mono.Cecil`, `MonoMod.Utils`, `MonoMod.RuntimeDetour`. The game's own code (`Assembly-CSharp.dll`) is no package: it comes from `work/managed` (`-p:GameManaged=...\` for another folder). Older BepInEx and HarmonyX versions at build time are fine: neither is strong-named, so the game loads the newer ones (normal for BepInEx plugins, unverified in our VM). Output `plugins/CglsRedirect/bin/CglsRedirect.dll` (not in git). Replaces the earlier `build.ps1`.
- **Log forwarding** (built 2026-11-14, tested only against the server with a sample batch, **not in the game yet**): the plugin adds a listener to BepInEx's log, which includes the game's own Unity log (BepInEx setting `UnityLogListening`, on by default). Once a second it posts the new entries to `https://<Host>/cgls/log`: text, one entry per line with the game's time, level, source and message, tab separated, with backslash, tab and line breaks escaped. It uses `UnityWebRequest`, which trusts the Windows certificate store like the game's own requests, so our CA import is enough. If the server is down the entries wait (up to 20,000, oldest dropped first with a note) and are sent later, retrying less often (up to every 30 s). Off with `[Logging] Forward = false`. It runs as a coroutine on a hidden GameObject of its own (kept across scenes), not on BepInEx's manager object. It writes its state to `LogOutput.log`: started, first batch sent, failing (with Unity's error and HTTP code), working again, stopped. First game run with BepInEx working (2026-11-14, fourth start): plugin loaded, but no `/cgls/log` request reached the server; the coroutine then ran on BepInEx's manager object and logged nothing. **Fifth start (2026-11-14): log forwarding works** with the coroutine on its own GameObject: `Log forwarding: first batch sent (4 entries)`, batches arrive about once a second, `game.log` holds BepInEx, plugin and the game's own Unity log lines (source `Unity Log`). So BepInEx's manager object most likely stops or loses the coroutine in this game (inferred from the before/after, not checked directly). Members it uses all exist in the game's stripped Unity modules (checked); the game sets no certificate handler of its own.
- **First start (2026-11-14): BepInEx crashes at once, the game runs on without it.** Doorstop loads (the game process has `C:\Games\codegeass\WINHTTP.dll` and then the system's), but BepInEx's preloader dies before it writes `LogOutput.log` or `BepInEx.cfg`. Doorstop writes the reason to `preloader_<time>.log` in the game folder: `MissingMethodException: Method not found: System.Reflection.Module.GetPEKind(...)` in `PreloaderRunner.PreloaderPreMain`. Cause (verified): **the game ships a stripped `mscorlib`** (2,851,328 bytes, 2,060 types; Unity's managed code stripping), and `Module.GetPEKind` was removed. BepInEx calls it in `PlatformUtils.SetPlatform` (an ARM check on Windows) on every start. Not new in 5.4.23.6: the latest change there (#1402) does not touch that file, so older 5.x versions very likely fail the same way. Present in the stripped `mscorlib`: `DynamicMethod`, `ILGenerator`, `TypeBuilder` (what Harmony needs). The usual fix: unstripped core libraries of the same Unity version (2021.3.45) in a folder that Doorstop's `dll_search_path_override` puts before `Managed`. **Chosen (your decision, 2026-11-14): the complete `mscorlib` of Unity 2021.3.5 found on this PC** (next point), in `tools/corlib-2021.3/` (with `SOURCE.txt`: source, SHA-256, do not pass on). `cgls vm bepinex` pushes it to `C:\Games\codegeass\BepInEx\corlib\` and writes `dll_search_path_override = BepInEx\corlib` into the VM's `doorstop_config.ini` (`--no-corlib` clears it). Pushed 2026-11-14. **Second start:** `mscorlib` worked (preloader got past `GetPEKind`, wrote `BepInEx.cfg`), then the next stripped library failed: `MissingMethodException: System.Linq.Enumerable.ToLookup` in HarmonyX (`HarmonyInteropFix.Apply`), i.e. `System.Core.dll`. Checked the same way and added TilePlacer's `System.Core.dll` (1,113,088 bytes; clean superset of the game's 429,056-byte one, all 7 internal calls known to the runtime). **Not** taken: its `System.dll` (4 types and 3 methods of the game's copy missing, `Mono.Unity.X509ChainImplUnityTls` with another field layout: Unity changed TLS certificate chain code after 2021.3.5). **Third start:** `System.Core` worked, then `MissingMethodException: System.Diagnostics.Trace.get_Listeners()` in `Preloader.Run` (BepInEx always adds its `Trace` log source, no setting), i.e. `System.dll`. So TilePlacer's `System.dll` (2,637,824 bytes) was added after all. Checked: the native TLS function table `Mono.Unity.UnityTls/unitytls_interface_struct` and all other TLS structs have the same fields; differences are Unity fixes after 2021.3.5 in the managed X509 chain code (`X509ChainImplUnityTls` without `ownedList`) and network host-name info (`Win32_FIXED_INFO_Marshal`), plus the icall `PerformanceCounterCategory.CategoryHelp_icall` missing in the runtime. The game's own HTTPS does not use .NET's TLS: no `HttpWebRequest`, `HttpClient`, `SslStream` or `X509Chain` in `Assembly-CSharp`; traffic goes through `UnityWebRequest`, YetAnotherHttpHandler (native TLS) and Chromium; only `AWSSDK.Core` mentions `HttpWebRequest` (push notifications, no network in the VM). Our plugin also uses `UnityWebRequest`. Fourth start not tested yet. `cgls vm bepinex` fails for files the running game holds open (`0x800704C8`): close the game first. Fallback if it misbehaves: the same from the Unity 2021.3.45f2 editor installer (several GB, needs your OK).
- **Comparison with a working BepInEx game** (HoneySelect 2 on this PC, read only, 2026-11-14): same Doorstop setup (`winhttp.dll`, no `dll_search_path_override`), BepInEx 5.4.23.2 with the same `GetPEKind` call. It works there only because HS2 (Unity 2018.4) ships a complete `mscorlib` (4,069,888 bytes) that has `GetPEKind`. No other trick; its preloader patchers run too late to help. Its `mscorlib` does not fit our runtime (Unity 2018.4).
- **A complete 2021.3 `mscorlib` on this PC** (verified 2026-11-14): `D:\Games\Panorama.Build.11579382\TilePlacer\PanOrama_Data\Managed\mscorlib.dll`, Unity 2021.3.5, 4,630,528 bytes, 3,022 types. Compared with the game's stripped one (2021.3.45): same assembly version 4.0.0.0; every type present; every type's instance fields are the full list minus stripped ones, in order (runtime-mirrored types such as `Exception`, `Thread`, `InternalThread`, `RuntimeType`, `DynamicMethod` have equal field lists); all 476 internal calls of the game's library present. Its 625 internal calls are all named in the game's runtime `mono-2.0-bdwgc.dll` except the same 5 that the game's own library also lacks there (`IErrorInfo` COM methods, `ThreadPool.PostQueuedCompletionStatus`). Differences: 60 `$__Stripped<N>_` placeholder methods (stripping artefacts) and 10 methods Unity added after 2021.3.5 (`Buffer.Memcpy` with 4 parameters, `FileSystem.Unity*` file functions); the old library simply uses its older code paths. Comparison scripts were one-off (session scratchpad).
- **Push** (host, VM running): `cgls vm bepinex` copies BepInEx (22 files) and the plugin into `C:\Games\codegeass`.
- **Guest:** `check-net.ps1 -NoHosts` (admin) removes the hosts line, checks that `app.lost-stories.net` no longer resolves, and tests `https://192.168.250.1/web/index.html`.
- **Undo** in the guest: `enabled = false` in `C:\Games\codegeass\doorstop_config.ini`, or delete `winhttp.dll` there. BepInEx logs to `C:\Games\codegeass\BepInEx\LogOutput.log`.

### 7. Watch

- The server log on the host shows every path the client asks for. Unknown calls answer `200 {}` and are logged.
- Unity's log in the guest: `%USERPROFILE%\AppData\LocalLow\dmm\ロススト\Player.log` (verified 2026-11-13, `show-log.ps1` shows its end).
- **Getting logs out of the guest** (2026-11-14): `Copy-VMFile` only copies into the guest. With BepInEx the plugin forwards the log live (see [route B](#6b-route-b-bepinex-plugin-no-hosts-file)); the server writes it to `offline-server/data/game.log` and shows the game's errors on its console, marked `game:`. Without BepInEx (route A): an upload script for `Player.log` over the same HTTPS route (not built), an SMB share, or mounting the VM disk while it is off.
- **Backtrace is not a good log source** (read from `Zero.BackTrace/BackTraceService.cs`, 2026-11-14): it sends only error reports (exceptions with stack traces, device data) to `https://submit.backtrace.io/f4samurai/<token>/json`, and in release builds only a sample: code default `samplingRateOnRelease = 0.001`, the actual value comes from the bundle `backtraceondemandconfigurerelease` (not read). Unsent reports stay in a local `backtrace` folder (on this PC: `LocalLow\dmm\ロススト\backtrace`, 4 files). Redirecting it would need a hosts entry and certificate name for `submit.backtrace.io` or a plugin patch of `ServerUrl` and `Sampling`, plus an endpoint for its JSON. `Player.log` already holds every error.

## Tooling

Since 2026-11-13 the host side is part of our CLI ([Our CLI and scripts](51-cli.md)): `cgls vm <command>`, run on this PC while the VM is running. All of them copy with `Copy-VMFile` in one PowerShell run (`cgls/vm/host/copy-files.ps1`, a JSON file list with escaped names), need membership in Hyper-V Administrators but no admin rights, and only read the game folders. Defaults: VM `CGLS Test VM`, `--name` for another.

| Command | Copies into the guest |
|---|---|
| `cgls vm scripts [--guest-user Test]` | Every guest script below (all `.ps1` files in `cgls/vm/guest/`, so new ones are included automatically) to `C:\cgls-transfer\`, and `Start CGLS test.cmd` to the guest user's desktop. Run it again after any script change |
| `cgls vm game [--repack]` | Packs the three parts of the game copy as uncompressed zips in `work/vm-transfer/` (reused unless `--repack`, e.g. after a game update), then copies them to `C:\cgls-transfer\` |
| `cgls vm cert` | `work/certs/cgls-ca.crt` to `C:\cgls-transfer\` (import it in the guest as admin) |
| `cgls vm bepinex [--corlib DIR] [--no-corlib]` | `tools/BepInEx/` and `plugins/CglsRedirect/bin/CglsRedirect.dll` into `C:\Games\codegeass`, the complete `mscorlib.dll` from `tools/corlib-2021.3/` into `BepInEx\corlib\`, and `doorstop_config.ini` with `dll_search_path_override = BepInEx\corlib` (the original in `tools/BepInEx` stays unchanged) |
| `cgls vm gpu-driver` | The host's NVIDIA driver, staged in `C:\cgls-transfer\gpu-driver\` |

The guest scripts live in `cgls-tools/src/cgls/vm/guest/`: plain ASCII (the Japanese name is built from character codes), because the guest has no Python and no clipboard. Run them in the guest with `powershell -ExecutionPolicy Bypass -File <script>`.

| Script | Where it runs | What it does |
|---|---|---|
| `unpack.ps1` | Guest, as the playing user | Unpacks the three zips from `C:\cgls-transfer\` through ASCII staging folders, checks file counts, skips parts already complete |
| `start-cgls.ps1` | Guest | Starts the game with `/access_token=x /viewer_id=1 /onetime_token=y`. The desktop `Start CGLS test.cmd` runs it. A `.lnk` made by script failed on the Japanese exe name |
| `check-net.ps1` | Guest, admin | Backs up and rewrites the hosts file with one line for `app.lost-stories.net`, then tests name lookup, TCP 443 and HTTPS. `-NoHosts`: removes the line instead and tests HTTPS against the IP (route B) |
| `show-log.ps1` | Guest | Shows the end of the game's `Player.log` |
| `check-bepinex.ps1 [-Lines 40]` | Guest, after a game start | BepInEx files in place, Doorstop `enabled`, hosts lines (warns if the hosts file still redirects, i.e. route A), plugin settings, and from `BepInEx\LogOutput.log` the lines about our plugin, errors and warnings plus its end (added 2026-11-14) |
| `install-gpu-driver.ps1` | Guest, admin | Moves the staged driver into the system folders |

## What our server needs first

| Need | Route | State |
|---|---|---|
| Listen on an address other than `127.0.0.1` (a `--host` option) | A and B | Built 2026-11-13 |
| TLS: `--cert` and `--key`, port 443 | A | Built 2026-11-13. Certificates from `cgls server certs` in `work/certs/`; `cgls-ca.crt` copied into the guest's `C:\cgls-transfer\` |
| The redirect plugin | B | Built 2026-11-13, log forwarding added 2026-11-14. Runs in the game since 2026-11-14 (with the complete libraries from `tools/corlib-2021.3`); log forwarding works. **Route B works** (2026-11-14, hosts entry removed by you): same flow as route A up to the title screen: web app files and `TopPage` through the web view, catalog hash files and catalogs. So the web view (Chromium) also takes its host from `GetServerConnectionData` and accepts our certificate by IP. Confirmed in the guest by `check-net.ps1 -NoHosts`: no hosts line, `app.lost-stories.net` does not resolve, HTTPS by IP answers 200 |
| Login | A and B | Built 2026-11-13 |
| Tutorial calls | A and B | Not built: a first test ends after `user/create`, at the prologue |

**Recommendation:** route A first. It needs no C# and tests the game as it ships. Route B follows if the web view does not trust the local CA.

## Without a VM (2026-11-13)

Checked on this PC, read-only:

| Fact | Verified |
|---|---|
| The game's PlayerPrefs are in the registry under `HKCU\Software\dmm\ロススト` (company `dmm`, product `ロススト` from `ロススト_Data/app.info`). They hold the encrypted `snsUserId` of **the real account** and the stored `viewer_id` hash | Key exists. Contents not read |
| The web view runs as a second program: `ロススト_Data/Plugins/x86_64/VuplexWebViewChromium/Vuplex WebView.vuplex` (a renamed Chromium helper) | Yes |
| The only other programs are `ロススト.exe` and `UnityCrashHandler64.exe` | Yes |
| The registry key is **not** in the backup ([Backup](91-backup-and-privacy.md)) | Yes |

**Starting the real game on this PC against our server would change real game data.** Dummy launcher arguments give a different `viewer_id`, so at once the client forgets the real account's stored `snsUserId`, and after `user/create` it stores ours instead. The download cache in `LocalLow` is shared too. So any test of the game on this PC needs your OK and a registry export first, or a separate Windows user (own `HKCU` and `LocalLow`) with a copy of the game.

Safe without a VM and without the game:

1. **API only:** the REST Client file `offline-server/requests/login.http`.
2. **The web app in a browser** (unverified whether it runs without Unity): start Edge with its own profile and every host name except `localhost` blocked:
   `msedge --user-data-dir="%TEMP%\cgls-edge" --host-resolver-rules="MAP * ~NOTFOUND, EXCLUDE localhost" http://localhost:18080/web/index.html`.
   This also stops the hardcoded `wss://chat.lost-stories.net`.

If the real game is ever run on this PC: take the PC offline (loopback still works), or block outbound traffic of all three programs to everything but `127.0.0.0/8` in Windows Firewall.

## Open questions

- Does Unity run on the VM's software renderer, and fast enough? If not, does GPU partitioning work on this Windows 10 host?
- Does the web view trust a CA in the VM's Windows store?
- Does the game run without ever reaching the DMM SDK host?
