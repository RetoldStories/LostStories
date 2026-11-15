# Our BepInEx plugin

Written 2026-11-14. Audience: you. Related: [How BepInEx and Harmony work](52-bepinex-and-harmony.md) (the mechanism), [Loading into the game](23-loading-into-the-game.md) (BepInEx version and source), [Testing in a Hyper-V VM](42-testing-in-a-vm.md) (where it runs), [Our server](../offline-server/docs/40-our-server.md) (the log route).

## In short

- **`plugins/CglsRedirect/`** ("CGLS server redirect", 0.2.0) does two jobs: it **redirects the game to our server** (no hosts entry needed) and it **forwards the game's log** to our server while the game runs.
- **It works in the test VM** (verified 2026-11-14): without a hosts entry the game reaches the title screen through the plugin alone (web view, API, catalogs), and the log arrives live in `offline-server/data/game.log`.
- **BepInEx only starts with complete core libraries.** The game ships stripped `mscorlib`, `System.Core` and `System`, which lack functions BepInEx and Harmony call. We give BepInEx complete Unity 2021.3 copies found on this PC ([below](#the-games-stripped-core-libraries)).
- Installed only in the VM's game copy. `D:\Games\codegeass` is untouched.

## What it does

### Redirect

A Harmony postfix on `Zero.Config.Environment.GetServerConnectionData` replaces the host in its result with ours (`Host` setting, default `192.168.250.1`). Every host the game uses comes from there: the web app, the API, catalogs and bundles ([Replacing the server](../offline-server/docs/30-replacing-the-server.md#redirect-without-the-hosts-file-bepinex)). This larger method was chosen over the one-line getters (`Domain`, `Scheme`), which Mono's JIT may inline. After patching, the plugin calls `Environment.SetServerConnectionType` once more, in case the game read its connection data before the plugin loaded.

**HTTPS stays** (your decision, 2026-11-13). The server certificate also names `IP:192.168.250.1` (`cgls server certs --host app.lost-stories.net 192.168.250.1`); the CA is the same as for the hosts route, so the VM needs no new import. Verified 2026-11-14: the web view (Chromium) and Unity's requests accept it.

### Log forwarding

The plugin adds a listener to BepInEx's log. That log also receives the game's own Unity log (BepInEx setting `UnityLogListening`, on by default; those lines carry the source `Unity Log`). BepInEx does not write Unity's lines into `LogOutput.log` by default (`WriteUnityLog`), but the listener gets them.

- **Sending:** once a second, the new entries go to `https://<Host>/cgls/log` with `UnityWebRequest`, which trusts the Windows certificate store like the game's own requests.
- **Format:** plain text, one entry per line: the game's time, level, source and message, separated by tabs. Backslash, tab and line breaks inside a field are written as `\\`, `\t` and `\n`. The server reads it back ([Our server](../offline-server/docs/40-our-server.md)).
- **Server down:** entries wait (up to 20,000; when full, the oldest go first and a note says how many) and are sent later, retrying less often (up to every 30 s). Entries from before the server was up still arrive.
- **Runs on a GameObject of its own**, hidden and kept across scene loads. On BepInEx's manager object it never sent anything in this game; on its own object it works (seen 2026-11-14; that the manager object is the cause is inferred, not checked).
- **Status lines in `LogOutput.log`:** started, first batch sent, failing (with Unity's error and HTTP code), working again, stopped. One line per change of state.

## Settings

`BepInEx\config\cgls.redirect.cfg`, written with these defaults on the first start:

| Section | Key | Default | Meaning |
|---|---|---|---|
| `Server` | `Host` | `192.168.250.1` | Our server, optionally with `:port`. The scheme stays `https` |
| `Server` | `Redirect` | `true` | `false`: no redirect, only log forwarding (hosts route with BepInEx) |
| `Logging` | `Forward` | `true` | `false`: no log forwarding |

## Code

`plugins/CglsRedirect/src/`, one class per file:

| File | Job |
|---|---|
| `RedirectPlugin.cs` | Entry point: reads the settings, switches the parts on |
| `Settings.cs` | The settings above |
| `ServerConnectionPatch.cs` | The redirect (applied on its own, not through "patch everything") |
| `Logging/LogListener.cs` | Receives every BepInEx and Unity log entry |
| `Logging/LogQueue.cs` | Holds entries until sent: thread-safe, bounded, puts a failed batch back in order |
| `Logging/LogSender.cs` | Posts batches, retries, writes the status lines |
| `Logging/LogRunner.cs` | The hidden GameObject the sender runs on |
| `Logging/LogLine.cs` | The line format |

## Build

`dotnet build plugins\CglsRedirect -c Release` gives `plugins\CglsRedirect\bin\CglsRedirect.dll` (`bin/` and `obj/` are not in git).

`CglsRedirect.csproj` and `NuGet.Config` follow the **official BepInEx 5 plugin template** (`BepInEx.Templates` 1.4.0, `dotnet new bepinex5plugin`). The template itself crashes on SDK 8 and 10 (`Object reference not set to an instance of an object`), so it was applied by hand. Cause, verified with local copies of the template: the two fixed parts (`<Version>`, `</Version>`) of the `join` symbol `VersionImpl` in `.template.config/template.json`.

Packages (your OK, 2026-11-14), from `nuget.bepinex.dev` and nuget.org:

| Package | Version | Use |
|---|---|---|
| `BepInEx.Core` | 5.4.21, newest on the feed (the VM runs 5.4.23.6) | BepInEx and HarmonyX 2.7.0 to compile against |
| `UnityEngine.Modules` | 2021.3.45, the game's Unity version | Unity to compile against |
| `BepInEx.PluginInfoProps` | 1.1.0 | Generates `PluginInfo` (GUID `cgls.redirect`, name, version) from the csproj |
| `BepInEx.Analyzers` | 1.0.8 | Warnings for common plugin mistakes, build only |
| `Microsoft.NETFramework.ReferenceAssemblies` | 1.0.2 | .NET Framework 4.7.2 to compile against |

Pulled in with them: `BepInEx.BaseLib`, `HarmonyX`, `Mono.Cecil`, `MonoMod.Utils`, `MonoMod.RuntimeDetour`. The game's own code (`Assembly-CSharp.dll`) is no package: it comes from `work/managed` (`-p:GameManaged=...\` for another folder). Older BepInEx and HarmonyX at build time are fine: neither is strong-named, so the game loads the newer ones (works in the VM).

Because it compiles against complete Unity and .NET libraries, the compiler does not catch calls to functions the game's stripped libraries lack. Everything the plugin uses was checked against the game's own libraries (2026-11-14).

## The game's stripped core libraries

Unity removes unused code from the .NET libraries it ships ("managed code stripping"). The game's `mscorlib.dll` has 2,851,328 bytes, the complete 2021.3 one 4,630,528. BepInEx 5 and HarmonyX need functions that were removed, so **with the game's own libraries BepInEx crashes at once** and the game runs on without it. Doorstop writes the reason to `preloader_<time>.log` in the game folder.

| Library | Missing function | Called by |
|---|---|---|
| `mscorlib` | `Module.GetPEKind` | BepInEx preloader, an ARM check on every start (also in older 5.x versions) |
| `System.Core` | `Enumerable.ToLookup` | HarmonyX, when BepInEx applies its own patches |
| `System` | `Trace.Listeners` | BepInEx preloader, always (no setting) |

**Fix (your decision, 2026-11-14):** complete libraries of **Unity 2021.3.5**, copied unchanged from another Unity program on this PC (`D:\Games\Panorama.Build.11579382\TilePlacer\PanOrama_Data\Managed\`) to `tools/corlib-2021.3/` (with `SOURCE.txt`: source and SHA-256). `cgls vm bepinex` puts them in the VM's `BepInEx\corlib\` and sets Doorstop's `dll_search_path_override = BepInEx\corlib`, so they are found before the game's `Managed` folder. **The whole game then runs on them**, not only BepInEx. Unity build output: not to be passed on.

**Why a 2021.3.5 library fits the game's 2021.3.45 runtime** (checked 2026-11-14 with one-off scripts that read the files' metadata):

| Check | `mscorlib` | `System.Core` | `System` |
|---|---|---|---|
| Same assembly version (4.0.0.0) | Yes | Yes | Yes |
| Every type of the game's copy present | Yes | Yes | No: 4 helper types for host and domain names |
| Instance fields: the game's are the complete list minus stripped ones, in order | Yes, also for the types the runtime reads directly (`Exception`, `Thread`, `RuntimeType`, `DynamicMethod`, ...) | Yes | Yes, except `Mono.Unity.X509ChainImplUnityTls` (the game's has an extra field `ownedList`) |
| Methods of the game's copy present | All but 10 that Unity added later (`Buffer.Memcpy` with 4 parameters, `FileSystem.Unity*`); the old library uses its older code | Yes | All but 3 (host-name helpers) |
| Its internal calls known to the game's runtime (`mono-2.0-bdwgc.dll`) | Yes, except 5 that the game's own library also lacks there | Yes (7 of 7) | Yes, except `PerformanceCounterCategory.CategoryHelp_icall` |

The `System` differences are later Unity fixes in .NET's own certificate-chain code and in network host-name info. The table of functions into Unity's native TLS library (`unitytls_interface_struct`) is identical. The game's own HTTPS does not use .NET's TLS: `Assembly-CSharp` has no `HttpWebRequest`, `HttpClient`, `SslStream` or `X509Chain`; traffic goes through `UnityWebRequest`, YetAnotherHttpHandler (native TLS) and Chromium. Only `AWSSDK.Core` mentions `HttpWebRequest` (push notifications, no network in the VM). Our plugin also uses `UnityWebRequest`.

**Looked at and not used:**
- HoneySelect 2 on this PC runs BepInEx 5.4.23.2 with the same `GetPEKind` call and no special setup. It works only because it ships complete libraries (Unity 2018.4); those do not fit our runtime.
- Other Unity games on this PC are IL2CPP builds (no .NET libraries) or other Unity versions.
- **Fallback** if the 2021.3.5 libraries cause trouble: the exact 2021.3.45 libraries from the Unity 2021.3.45f2 editor installer (several GB, needs your OK). The setup stays the same.

## Installing and checking in the VM

- **Push** (host, game closed in the VM, or the loaded files cannot be replaced: `0x800704C8`): `cgls vm bepinex` copies BepInEx, the plugin, the complete libraries and the changed `doorstop_config.ini` ([Our CLI](51-cli.md)). `--no-corlib` leaves the libraries out and clears the setting.
- **Check** (guest, game started once): `check-bepinex.ps1` shows the files, Doorstop's settings, which `winhttp.dll` the game loaded, the hosts lines, the plugin settings, the newest preloader crash log, BepInEx lines from `Player.log` and the end of `LogOutput.log` ([Testing in a Hyper-V VM](42-testing-in-a-vm.md#tooling)).
- **Switch off** in the guest: `enabled = false` in `C:\Games\codegeass\doorstop_config.ini`, or delete `winhttp.dll` there.

## Open

- Whether the game starts through the DMM launcher with BepInEx, and whether DMM or a game update notices or removes it (only relevant outside the VM).
- Long-term effects of the older `System` and `mscorlib` code paths: none seen up to the title screen.
- The story translation plugin will use the same BepInEx setup ([Loading into the game](23-loading-into-the-game.md)).
