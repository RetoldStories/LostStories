# Tools for decompiling and analysing Code Geass: Lost Stories

Status as of 2026-11-05. ILSpy (GUI) was installed by the user via winget (verified 2026-11-05). `ilspycmd` 11.2.0.10050, .NET SDK 10.0.403 and uv 0.13.7 were installed or updated later the same day. Everything else in the "To install" section is still missing.

Background: Unity 2021.3.45f2, **Mono** backend. Game logic is managed .NET in `Assembly-CSharp.dll`, so .NET decompilers do most of the work. Ghidra is only for native DLLs. See [02-tooling-reference.md](02-tooling-reference.md).

## Already on this machine

| Tool | Version / path | Use here |
|---|---|---|
| .NET SDK | **10.0.403** (installed 2026-11-05, now the default), plus 8.0.427 and older 5, 6, 7, 8.x | Runs `ilspycmd`, builds BepInEx plugins |
| Git | `C:\Program Files\Git\cmd\git.exe` | Version control for decompiled source |
| Python | 3.12.10 | Scripts, UnityPy |
| uv | `...\WinGet\Links\uv.exe` | Isolated Python tool environments |
| 7-Zip | `C:\Users\<user>\scoop\shims\7z.exe` | Unpack archives |
| winget, Chocolatey, Scoop | installed | Package managers for the installs below |
| Java | **1.8.0_503 (too old for Ghidra)** | Ghidra needs a JDK 21 |
| **ILSpy (GUI)** | 11.2.0.10050, winget id `icsharpcode.ILSpy` (installed 2026-11-05) | Browse and decompile `Assembly-CSharp.dll` interactively, export a project via "Save Code" |
| **vgmstream** | `<repo>\tools\vgmstream-win64\vgmstream-cli.exe`, downloaded by the user 2026-11-05. Decodes `.awb`/`.acb` voices with a `.hcakey` file (key in [Code findings](07-code-findings.md)); USM audio only, no video |
| **WannaCRI 0.3.3** | `<repo>\tools\wannacri\.venv`, installed 2026-11-05 on user approval (option A). Package https://pypi.org/project/wannacri/, source https://github.com/donmai-me/WannaCRI. Run: `tools\wannacri\.venv\Scripts\python.exe -I -m wannacri extractusm <usm> -k 9182735170 -o <dir>`. I read the CLI code and found no network calls, but did not review the whole package. Dependencies: colorama, ffmpeg-python, future, python-json-logger, tqdm |
| ffmpeg / ffprobe | scoop shims (verified 2026-11-05) | Test and convert video |
| ripgrep (`rg`) | winget `BurntSushi.ripgrep.MSVC` (verified 2026-11-05) | Search decompiled source |
| **UnityPy 1.25.4** | `<repo>\tools\unitypy\.venv`, installed 2026-11-06 on your request. Package https://pypi.org/project/UnityPy/, source https://github.com/K0lb3/UnityPy. Run scripts with `tools\unitypy\.venv\Scripts\python.exe -I`. Package code was not reviewed | Read bundles and assets |

## To install

### Managed code (main target)

| Tool | Purpose | Install |
|---|---|---|
| **`ilspycmd`** | Command-line ILSpy, lets Claude decompile `Assembly-CSharp.dll` to a C# project in `work/src` (the GUI cannot be scripted) | **Installed, updated 2026-11-05 to 11.2.0.10050** (`dotnet tool update -g ilspycmd`, verified; shim `%USERPROFILE%\.dotnet\tools\ilspycmd.cmd`). It first failed on SDK 8 ("Format version is higher than supported"), so 8.2.0.7535 was used briefly until .NET SDK 10 was installed. New terminals pick up PATH. |
| **dnSpyEx** | GUI decompiler, debugger and editor for managed dlls (edit and recompile IL) | GitHub release `dnSpyEx/dnSpy` (zip, no installer) |
| dotPeek (optional) | Alternative decompiler, good symbol search | `winget install JetBrains.dotPeek` |

### Assets and asset bundles

| Tool | Purpose | Install |
|---|---|---|
| **AssetRipper** | Rebuilds a Unity project from game files and bundles | GitHub release `AssetRipper/AssetRipper` |
| **AssetStudio** (ex or Mod fork) | Browse and export textures, audio, meshes, text assets | GitHub release |
| UABEA | Edit and repack individual assets | GitHub release `nesrak1/UABEA` |
| CRI tools (`vgmstream`, `CriFsV2Lib`) | Decode CRIWare audio and video (`.acb`, `.awb`, `.usm`, `.hca`) | GitHub release `vgmstream/vgmstream` |

Bundles are not encrypted (verified: all 11,404 JSON bundles load in UnityPy, see [Analysis](05-analysis.md)).

### Native code (plugins, `UnityPlayer.dll`, Burst code)

| Tool | Purpose | Install |
|---|---|---|
| **JDK 21 (64-bit)** | Required to run Ghidra | `winget install EclipseAdoptium.Temurin.21.JDK` |
| **Ghidra** | Reverse engineer native dlls such as `lib_burst_generated.dll` and CRIWare plugins | Zip from `NationalSecurityAgency/ghidra` releases |
| x64dbg (optional) | Debug the native game process | `winget install x64dbg.x64dbg` |

### Runtime analysis, patching and translation

| Tool | Purpose | Install |
|---|---|---|
| **BepInEx 5 (x64)** | Plugin loader for Mono Unity games | Candidate 5.4.23.6 from [BepInEx/BepInEx](https://github.com/BepInEx/BepInEx/releases/tag/v5.4.23.6) (seen 2026-11-06, not downloaded). Unpack next to `ロススト.exe`. Needs your OK |
| **XUnity.AutoTranslator** | Runtime text translation (BepInEx build) | Candidate 5.6.3.1 from [bbepis/XUnity.AutoTranslator](https://github.com/bbepis/XUnity.AutoTranslator/releases/tag/v5.6.3.1) (seen 2026-11-06, not downloaded). Unpack into the game folder per its README, see [Translating the game](09-translation.md). Needs your OK |
| **UnityExplorer** (BepInEx 5 Mono build) | Inspect the live scene, objects and fields | Release zip into `BepInEx\plugins` |
| Fiddler Classic or mitmproxy | Inspect the game's web traffic (check TLS pinning first) | `winget install mitmproxy.mitmproxy` |
| Process Monitor (Sysinternals) | See which files the game reads and writes | `winget install Microsoft.Sysinternals.ProcessMonitor` |

### General helpers

| Tool | Purpose |
|---|---|
| VS Code with the C# extension | Read and search the decompiled source |
| DB Browser for SQLite | Open local `.db` files (the game ships `sqlite3.dll`) |

## Suggested order

1. `dotnet tool install -g ilspycmd`, then decompile `Assembly-CSharp.dll` into `<repo>\work\src`.
2. UnityPy or AssetStudio on one bundle to check for encryption.
3. JDK 21 and Ghidra, only once there is a native question.
4. BepInEx, XUnity.AutoTranslator and UnityExplorer last, because they modify the game folder.

## Rules

- Install tools under `<repo>\tools\`, not into the game folder, except BepInEx and its plugins.
- Copy game files into `<repo>\work\` and analyse the copies.
- Download only from official GitHub release pages or the package managers above.
