# BepInEx and our plugins

**BepInEx** is a loader: it gets our own C# code (a *plugin*) to run inside the game process without changing any game file. **Harmony**, a library that ships with BepInEx, changes what the game's methods do **in memory, while the game runs**, for example "whenever the game asks for its server host, answer `192.168.250.1`". Together they change the game's behaviour while every file in `D:\Games\codegeass` except the added BepInEx files stays original; removing BepInEx restores the original game. This works well here because the game uses Unity's **Mono** backend: its code is ordinary .NET, compiled to machine code only while the game runs (verified: `ロススト_Data/Managed`, no `GameAssembly.dll`).

Our plugins:

- **The server redirect and log forwarding, `plugins/CglsRedirect/`** ("CGLS server redirect", 0.3.0), is built and **works in the test VM** (verified 2026-11-14). The plugin is the only way the game reaches our server (your decision, 2026-11-22; no hosts entry). It reaches it through the plugin alone (web view, API, catalogs), and its log arrives live in `server/data/game.log`.
- **What to keep in mind for further plugins** (one project per feature, when a preloader patcher is needed, the layout for the planned Plugins repository) is on [Plugin development notes](55-plugin-development.md).
- **The story translation plugin** is planned and on hold, like the translation ([Translation](../game/20-translation.md#how-a-translation-should-get-in)).

There is one catch: **BepInEx only starts with complete core libraries.** The game ships stripped versions of `mscorlib`, `System.Core` and `System` that lack functions BepInEx and Harmony call, so we give BepInEx complete Unity 2021.3 copies found on this PC ([below](#the-games-stripped-core-libraries)).

BepInEx is installed only in the test VM's game copy. `D:\Games\codegeass` is untouched; installing it there needs your OK.

## Our BepInEx

- **Version:** 5.4.23.6, x64, the newest 5.x. BepInEx 6 is a pre-release and does not load 5.x plugins.
- **Source:** <https://github.com/BepInEx/BepInEx/releases/tag/v5.4.23.6>, the file `BepInEx_win_x64_5.4.23.6.zip` with SHA-256 `6c57a714a892efb4e9e1fef63d608a3391f30ec984031c465404e4ee381a0755` (matches the digest GitHub lists). Downloaded on 2026-11-13 with your OK to `data/downloads/bepinex-download/`, unpacked to `data/downloads/BepInEx/`.
- **Why it fits this game:** a Mono build (`mono-2.0-bdwgc.dll`, no `GameAssembly.dll`); no `winhttp.dll` or `version.dll` of its own in the game folder, so the loader file does not clash; no integrity checks in the managed code ([Game code](../game/12-game-code.md)).
- **Install:** unpack next to `ロススト.exe` (in the VM, `cgls server vm bepinex` does it, [below](#installing-and-checking-in-the-vm)). Remove the files to undo.
- **Untested:** whether game updates overwrite the loader; whether the server notices a modded client.

## How BepInEx and Harmony work

The general mechanism, from how BepInEx 5 and Harmony 2 are documented and built.

### How the game's code runs

The game's logic sits in .NET DLLs in `ロススト_Data/Managed`, mainly `Assembly-CSharp.dll`. These DLLs hold no machine code but *IL* (intermediate language), a portable bytecode. When the game calls a method for the first time, Mono's **JIT compiler** ("just in time") translates that method's IL into machine code, stores it in memory and jumps there; later calls go straight to the stored machine code. Two consequences matter below: code can be **loaded into the running process later**, just as the game loads its own DLLs, and a method's machine code lives in ordinary memory, so it **can be redirected** after it was compiled.

### BepInEx: getting our code into the game

BepInEx starts in three stages:

1. **Doorstop (`winhttp.dll`).** Windows looks for DLLs in the program's own folder first. BepInEx ships a small `winhttp.dll` that Windows loads in place of the system one when `ロススト.exe` starts. It passes every real `winhttp` call on to the system DLL, and before the game's own code runs, it tells Mono to load BepInEx first. Its settings are in `doorstop_config.ini`.
2. **The preloader** sets up logging (`BepInEx/LogOutput.log`) and the configuration. It could also patch game DLLs as they load, which we do not use.
3. **The chainloader**, once Unity is running, loads every plugin DLL in `BepInEx/plugins/` and calls its start method (`Awake`). From then on, the plugin runs like part of the game.

**Nothing on disk changes except the BepInEx files** (`winhttp.dll`, `doorstop_config.ini`, `.doorstop_version` and the `BepInEx/` folder); `Assembly-CSharp.dll` stays the original. To switch it off, set `enabled = false` in `doorstop_config.ini` or remove `winhttp.dll`; to remove it, delete the BepInEx files (files we added, not game data). The game folder has no `winhttp.dll` of its own, so there is no clash (verified 2026-11-06).

A plugin is ordinary C# with **full access to the process**: files, network, everything the game can do. So only run plugins whose source you have seen. Ours is our own code.

### Harmony: changing a method in memory

Harmony patches a method at runtime. A patch is a small static method in our plugin that Harmony attaches to a game method. There are four kinds:

- A **prefix** runs before the original. It can change the arguments, or skip the original and supply a result itself.
- A **postfix** runs after the original. It can read or replace the result.
- A **transpiler** runs once, when patching, and rewrites the original's IL instructions. It is powerful but breaks easily when the game updates.
- A **finalizer** runs after the original even if it threw an error, to catch or change errors.

Patch methods get special parameters by name: `__result` is the return value, `__instance` the object the method was called on, and a parameter named like one of the original's parameters gets that argument.

What Harmony does: it reads the original method's IL, builds a **new method** in memory (the prefixes, then the original's IL after any transpilers, then the postfixes, wrapped in the finalizers), lets the JIT compile it, and finally **overwrites the first bytes of the original's machine code with a jump** to the new method. From then on, every call to the original, from anywhere in the game, ends up in the patched version. The original IL and the DLL file on disk are untouched. When the game exits, the patch is gone; it is applied again on the next start.

A minimal redirect looks like this. It is a sketch to show the idea; [the real plugin](#redirect) patches `GetServerConnectionData` instead and reads the address from its settings.

```csharp
using BepInEx;
using HarmonyLib;

[BepInPlugin("cgls.redirect", "CGLS server redirect", "0.1.0")]
public class RedirectPlugin : BaseUnityPlugin
{
    // Called by the BepInEx chainloader once the game has started.
    private void Awake() => new Harmony("cgls.redirect").PatchAll();
}

// "Environment" also exists in System, so the game's class is named in full.
[HarmonyPatch(typeof(Zero.Config.Environment), nameof(Zero.Config.Environment.Domain), MethodType.Getter)]
static class DomainPatch
{
    // Runs after the original getter and replaces its result.
    static void Postfix(ref string __result) => __result = "127.0.0.1:18080";
}
```

### Limits and pitfalls

- **Inlining.** The JIT may copy a very small method (such as a getter that only returns `"https://"`) directly into its callers, and calls copied that way never reach the patched method. The fix is to patch a caller or a larger method instead; our redirect patches `GetServerConnectionData` for this reason.
- **Timing.** A patch only affects calls made after it is applied; values the game computed and stored earlier stay as they were. Our redirect re-sets the connection data after patching, and that works.
- **Stripped libraries.** Unity may remove unused .NET code from the game's libraries. BepInEx and Harmony then crash on missing functions, and plugin code compiled against complete libraries can too. This game needs complete core libraries ([below](#the-games-stripped-core-libraries)).
- **Game updates.** If an update renames or changes a patched method, Harmony cannot find it and the plugin logs an error. Prefixes and postfixes on stable methods survive updates better than transpilers.
- **Native code.** Harmony only reaches .NET code. The native plugins (CRIWARE, Vuplex/Chromium, the HTTP/2 client) cannot be patched this way, only the C# code that calls them.
- **The web app.** The menus are JavaScript in the Chromium web view, not .NET, so Harmony cannot change them. Our server can, by serving changed files ([The web app](../server/36-web-app.md)).

## Our plugins in the project

Our BepInEx plugins live in `plugins/<Name>/` at the project root, separate from the server, one folder each. A plugin has a `<Name>.csproj` from the official BepInEx 5 template, a `NuGet.Config` for the BepInEx package feed, and its sources in `src/`, one class per file. It is built with `dotnet build plugins\<Name> -c Release`; the output lands in `bin/` (`bin/` and `obj/` are not in git).

## What the redirect plugin does

### Redirect

A Harmony postfix on `Zero.Config.Environment.GetServerConnectionData` replaces the host in its result with ours (the `Host` setting, default `127.0.0.1` since 0.3.1; 192.168.250.1 before). Every host the game uses comes from there: the web app, the API, the catalogs and the bundles ([Replacing the server](../../server/docs/30-replacing-the-server.md#redirect-with-bepinex)). This larger method was chosen over the one-line getters (`Domain`, `Scheme`), which Mono's JIT may inline. After patching, the plugin calls `Environment.SetServerConnectionType` once more, in case the game read its connection data before the plugin loaded.

**HTTPS stays** (your decision, 2026-11-13). The server certificate also names `IP:192.168.250.1` (`offline-server certs`), and the VM trusts our local certificate authority (`cgls-ca.crt`). Verified 2026-11-14: the web view (Chromium) and Unity's requests accept it.

### Log forwarding

The plugin adds a listener to BepInEx's log. That log also receives the game's own Unity log (the BepInEx setting `UnityLogListening`, on by default; those lines carry the source `Unity Log`). BepInEx does not write Unity's lines into `LogOutput.log` by default (`WriteUnityLog`), but the listener gets them.

- **Sending:** once a second, the new entries go to `https://<Host>/cgls/log` through `UnityWebRequest`, which trusts the Windows certificate store like the game's own requests.
- **Format:** plain text, one entry per line: the game's time, level, source and message, separated by tabs. Backslash, tab and line breaks inside a field are written as `\\`, `\t` and `\n`. The server reads it back ([Our server](../../server/docs/40-our-server.md)).
- **When the server is down,** entries wait (up to 20,000; when full, the oldest go first and a note says how many) and are sent later, retrying less often (up to every 30 s). Entries from before the server was up still arrive.
- **It runs on a GameObject of its own**, hidden and kept across scene loads. On BepInEx's manager object it never sent anything in this game; on its own object it works (seen 2026-11-14; that the manager object is the cause is inferred, not checked).
- **Status lines in `LogOutput.log`:** started, first batch sent, failing (with Unity's error and HTTP code), working again, stopped. One line per change of state.

### Settings

The settings are in `BepInEx\config\cgls.redirect.cfg`, written with their defaults on the first start:

- `[Server] Host` (default `127.0.0.1` since 0.3.1, `192.168.250.1` before; the test VM sets the old value): our server, optionally with `:port`. The scheme stays `https`.
- The redirect is always on. The `[Server] Redirect` switch of 0.2.0 was removed in 0.3.0 (a leftover entry in an old config file is ignored).
- `[Logging] Forward` (default `true`): `false` turns the log forwarding off.

### Code

`plugins/CglsRedirect/src/`, one class per file:

- `RedirectPlugin.cs`: the entry point; reads the settings and switches the parts on.
- `Settings.cs`: the settings above.
- `ServerConnectionPatch.cs`: the redirect (applied on its own, not through "patch everything").
- `Logging/LogListener.cs`: receives every BepInEx and Unity log entry.
- `Logging/LogQueue.cs`: holds entries until they are sent; thread-safe, bounded, and puts a failed batch back in order.
- `Logging/LogSender.cs`: posts the batches, retries, and writes the status lines.
- `Logging/LogRunner.cs`: the hidden GameObject the sender runs on.
- `Logging/LogLine.cs`: the line format.

### Build

`dotnet build plugins\CglsRedirect -c Release` gives `plugins\CglsRedirect\bin\CglsRedirect.dll`.

`CglsRedirect.csproj` and `NuGet.Config` follow the **official BepInEx 5 plugin template** (`BepInEx.Templates` 1.4.0, `dotnet new bepinex5plugin`). The template itself crashes on .NET SDK 8 and 10 (`Object reference not set to an instance of an object`), so it was applied by hand. The cause, verified with local copies of the template: the two fixed parts (`<Version>`, `</Version>`) of the `join` symbol `VersionImpl` in `.template.config/template.json`.

The packages (your OK, 2026-11-14), from `nuget.bepinex.dev` and nuget.org:

- `BepInEx.Core` 5.4.21, the newest on the feed (the VM runs 5.4.23.6): BepInEx and HarmonyX 2.7.0 to compile against.
- `UnityEngine.Modules` 2021.3.45, the game's Unity version: Unity to compile against.
- `BepInEx.PluginInfoProps` 1.1.0: generates `PluginInfo` (GUID `cgls.redirect`, name, version) from the csproj.
- `BepInEx.Analyzers` 1.0.8: warnings for common plugin mistakes, at build time only.
- `Microsoft.NETFramework.ReferenceAssemblies` 1.0.2: .NET Framework 4.7.2 to compile against.

They pull in `BepInEx.BaseLib`, `HarmonyX`, `Mono.Cecil`, `MonoMod.Utils` and `MonoMod.RuntimeDetour`. The game's own code (`Assembly-CSharp.dll`) is no package: it comes from `data/research/game/managed` (`-p:GameManaged=...\` for another folder). That BepInEx and HarmonyX are older at build time is fine: neither is strong-named, so the game loads the newer ones (works in the VM).

Because the plugin compiles against complete Unity and .NET libraries, the compiler does not catch calls to functions the game's stripped libraries lack. Everything the plugin uses was checked against the game's own libraries (2026-11-14).

## The game's stripped core libraries

Unity removes unused code from the .NET libraries it ships ("managed code stripping"). The game's `mscorlib.dll` has 2,851,328 bytes, the complete 2021.3 one 4,630,528. BepInEx 5 and HarmonyX need functions that were removed, so **with the game's own libraries BepInEx crashes at once** and the game runs on without it. Doorstop writes the reason to `preloader_<time>.log` in the game folder. Three functions are missing:

- `Module.GetPEKind` in `mscorlib`, called by the BepInEx preloader for an ARM check on every start (also in older 5.x versions);
- `Enumerable.ToLookup` in `System.Core`, called by HarmonyX when BepInEx applies its own patches;
- `Trace.Listeners` in `System`, called by the BepInEx preloader, always (there is no setting to avoid it).

**The fix (your decision, 2026-11-14):** complete libraries of **Unity 2021.3.5**, copied unchanged from another Unity program on this PC (`D:\Games\Panorama.Build.11579382\TilePlacer\PanOrama_Data\Managed\`) to `data/downloads/corlib-2021.3/`, with `SOURCE.txt` recording the source and SHA-256. `cgls server vm bepinex` puts them into the VM's `BepInEx\corlib\` and sets Doorstop's `dll_search_path_override = BepInEx\corlib`, so they are found before the game's `Managed` folder. **The whole game then runs on them**, not only BepInEx. They are Unity build output and must not be passed on.

**Why a 2021.3.5 library fits the game's 2021.3.45 runtime** was checked on 2026-11-14 with one-off scripts that read the files' metadata:

| Check | `mscorlib` | `System.Core` | `System` |
|---|---|---|---|
| Same assembly version (4.0.0.0) | Yes | Yes | Yes |
| Every type of the game's copy present | Yes | Yes | No: 4 helper types for host and domain names |
| Instance fields: the game's are the complete list minus stripped ones, in order | Yes, also for the types the runtime reads directly (`Exception`, `Thread`, `RuntimeType`, `DynamicMethod`, ...) | Yes | Yes, except `Mono.Unity.X509ChainImplUnityTls` (the game's has an extra field `ownedList`) |
| Methods of the game's copy present | All but 10 that Unity added later (`Buffer.Memcpy` with 4 parameters, `FileSystem.Unity*`); the old library uses its older code | Yes | All but 3 (host-name helpers) |
| Its internal calls known to the game's runtime (`mono-2.0-bdwgc.dll`) | Yes, except 5 that the game's own library also lacks there | Yes (7 of 7) | Yes, except `PerformanceCounterCategory.CategoryHelp_icall` |

The `System` differences are later Unity fixes in .NET's own certificate-chain code and in network host-name info. The table of functions into Unity's native TLS library (`unitytls_interface_struct`) is identical. The game's own HTTPS does not use .NET's TLS at all: `Assembly-CSharp` has no `HttpWebRequest`, `HttpClient`, `SslStream` or `X509Chain`; its traffic goes through `UnityWebRequest`, YetAnotherHttpHandler (native TLS) and Chromium. Only `AWSSDK.Core` mentions `HttpWebRequest` (push notifications, no network in the VM). Our plugin also uses `UnityWebRequest`.

Looked at and not used:

- HoneySelect 2 on this PC runs BepInEx 5.4.23.2 with the same `GetPEKind` call and no special setup. It works only because it ships complete libraries (Unity 2018.4), which do not fit our runtime.
- The other Unity games on this PC are IL2CPP builds (no .NET libraries) or other Unity versions.
- **The fallback** if the 2021.3.5 libraries ever cause trouble: the exact 2021.3.45 libraries from the Unity 2021.3.45f2 editor installer (several GB, needs your OK). The setup stays the same.

**Replaced on 2026-12-17 by the exact 2021.3.45 libraries (verified in the game on the main PC):**

- **The BepInEx corlib archive does not work.** `https://unity.bepinex.dev/corlibs/2021.3.45.zip` holds the **macOS** variant: 14 of its 15 DLLs carry the build path `.../lib/unityjit-macos/`, and its `mscorlib` does file access through Unix calls (`Interop+Sys`, `LChflagsCanSetHiddenFlag`) that need the native `System.Native`, which a Windows player lacks. With it, `System.Console` fails (`DllNotFoundException: System.Native` in `Player.log`), the BepInEx preloader never runs (no `LogOutput.log`) and the game hangs on a black screen. Known upstream since 2024-09-30: [BepInEx/UnityDataMiner#3](https://github.com/BepInEx/UnityDataMiner/issues/3) (for 2021.2+ the archive has one platform variant only).
- **The Windows variant** comes from the Unity Editor 2021.3.45f2 for Windows, `Editor\Data\MonoBleedingEdge\lib\mono\unityjit-win32\` (14 DLLs, `netstandard.dll` from `Facades\`). Copied to `data/downloads/bepinex/corlibs/2021.3.45-win32/` with `SOURCE.txt`; no file references `System.Native`, `mscorlib` (4,631,552 bytes) uses the Windows file API. The installer and the 2021.3.5 set were deleted afterwards (user's decision).
- **Folder name `corelib`** in the game folder, `dll_search_path_override = corelib` (user's decision). Tested with all 15 DLLs: BepInEx 5.4.23.6 reports `Running under Unity v2021.3.45`, CglsRedirect 0.4.0 and moruma's storage relocator both load, the game reaches the main menu on our server.
- Testers get the libraries as a separate zip, `data/outbox/plugins/RetoldStories-corelib-2021.3.45-win32.zip`, next to the plugin package; the public Plugins README sends players to the Unity Editor instead.

## Installing and checking in the VM

- **Push** from the host, with the game closed in the VM (loaded files cannot be replaced: `0x800704C8`): `cgls server vm bepinex` copies BepInEx, the plugin, the complete libraries and the changed `doorstop_config.ini` ([Our CLI](51-cli.md)). `--no-corlib` leaves the libraries out and clears the setting.
- **Check** in the guest, after the game started once: `check-bepinex.ps1` shows the files, Doorstop's settings, which `winhttp.dll` the game loaded, the hosts lines (a line for the game's server must not exist), the plugin settings, the newest preloader crash log, BepInEx lines from `Player.log` and the end of `LogOutput.log` ([Testing in a Hyper-V VM](../server/42-testing-in-a-vm.md#tooling)).
- **Switch off** in the guest: `enabled = false` in `C:\Games\codegeass\doorstop_config.ini`, or delete `winhttp.dll` there.

## XUnity.AutoTranslator (optional)

XUnity.AutoTranslator is an **optional** extra, not needed for the story. It could cover the roughly 150 to 180 Unity UI strings and about 120 textures with text, but neither the story JSON nor the web menus. It is not installed.

- **Version:** 5.6.3.1, `XUnity.AutoTranslator-BepInEx-5.6.3.1.zip`, SHA-256 `6c3ff03aafe9708f25c2115c0c04c255b6a9d88e716896ae7bacb590a8777609`.
- **Source:** <https://github.com/bbepis/XUnity.AutoTranslator/releases/tag/v5.6.3.1>.

**If it is ever installed, configure it before the first start.** Its default is `Endpoint=GoogleTranslate`, which would send game text to Google. Create `BepInEx\config\AutoTranslatorConfig.ini` first:

```ini
[General]
Language=en
FromLanguage=ja

[Service]
Endpoint=
```

- Translations go as `日本語=English` lines into a file of your own in `BepInEx\Translation\en\Text\`, with a name that does not start with `_`. Regex lines (`r:"^...$"=...`) go there too; regexes do not work in `_Substitutions.txt`.
- `EnableTextureDumping` and `EnableTextureTranslation` (both off by default) swap textures by name.
- The font key `OverrideFontTextMesh` does not exist; use `FallbackFontTextMeshPro` if a fallback font is needed.

## Open

- Whether the game starts with BepInEx, and whether a game update notices or removes it (only relevant outside the VM).
- Long-term effects of the older `System` and `mscorlib` code paths: none seen up to the title screen.
