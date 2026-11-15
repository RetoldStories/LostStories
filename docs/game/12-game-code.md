# Game code: overview

Updated 2026-11-10. Audience: you and Claude. Related: [Battle system](13-battle-system.md), [Story engine and scenes](14-story-engine.md), [Boot sequence and transport](../../offline-server/docs/31-boot-sequence.md).

## In short

- `Assembly-CSharp.dll` was decompiled with `ilspycmd` into `work/src` (4,038 files). Command: `ilspycmd -p -o work\src -r work\managed work\managed\Assembly-CSharp.dll` (on copies in `work/managed`).
- About a third of the code is third-party libraries. The game's own code is in the `Zero.*` and `GameEngine.*` namespaces and `Prologue`.
- **Battles run entirely in the client** (`Zero.Battle`, 1,284 files). Everything outside battles is a thin native shell around a **web app**, which talks to Unity through 224 commands.
- **No anti-cheat was found.** No integrity checks in the managed code. Native code and the server are unchecked.
- Debug code ships but **cannot be reached** in this build.

## Architecture

| Layer | Namespaces | What it does |
|---|---|---|
| Boot | `Zero.Common.ApplicationEntryPoint`, `Zero.Boot`, `Zero.Config` | Start order, server address, DMM check ([Boot sequence](../../offline-server/docs/31-boot-sequence.md)) |
| Framework | `GameEngine.*` (623 files) | Services, scenes, input, sound, Live2D, the story and command systems |
| Game | `Zero.*` | Battle, units, KMF, quests, gacha, title, download, web bridge |
| Resources | `Zero.Addresses`, `Zero.Common.ResourceManagement`, modified `Unity.ResourceManager` | Asset addresses, file lists, the bundle cache |
| Web bridge | `Zero.Web`, `Zero.Web.Command.*` | The Vuplex web view and the 224 command handlers |

Common patterns: a `ServiceLocator` for services, scenes as `<Name>Scene` with a `<Name>SceneInfo` (32 scene types), UniTask for async code, `JsonUtility` and LitJson for JSON.

## Server address and keys

Verified in `Zero.Config/Environment.cs`:

| Item | Value |
|---|---|
| Server (API, web app, downloads) | `app.lost-stories.net`, one host for everything |
| Bundle URL | `https://app.lost-stories.net/ab/release/latest/StandaloneWindows64` |
| Web app | `https://app.lost-stories.net/web/index.html` |
| Other hosts | DMM SDK `sdk-gameplayer.dmm.com`, crash reports `submit.backtrace.io/f4samurai/`, AWS push notifications |
| `AES256` | Only encrypts the stored user id (`snsUserId`) with a key written into the code. Not used for assets or text |

The developer is F4samurai.

## Anti-cheat and integrity

Searched by name and keyword (2026-10-18, 2026-11-06). Evidence, not proof:

- No anti-cheat product (EasyAntiCheat, BattlEye and others) and no integrity checks (`IsDebuggerPresent`, module listing, hash checks) in the managed code.
- The only signature code is in-app purchase receipt checking.
- Native plugins are all middleware: CRIWARE, Live2D, Vuplex (Chromium), Backtrace, sqlite3, an HTTP/2 client, SPFX effects.
- **Not checked:** native code, the DMM launcher and the server.

## Debug code (checked 2026-11-09)

**Not reachable.** The build has only 8 scenes, none of them a debug scene. `isDebugBuild` is false, no game code opens a debug scene, and the SRDebugger panel is switched off in its shipped settings (`_isEnabled = false`, decoded by hand from `resources.assets`). The debug scene bundles are in the cache all the same. The web app's debug switch (`window.isDebug`) is false too.

## Native plugins

`cri_ware_unity.dll`, `cri_mana_vpx.dll` (audio and video), `Live2DCubismCore.dll`, `SPFXUnityPlugin.dll` (effects), `VuplexWebViewWindows.dll` plus Chromium, `Cysharp.Net.Http.YetAnotherHttpHandler.Native.dll` (HTTP/2, [transport](../../offline-server/docs/31-boot-sequence.md)), `BacktraceCrashpadWindows.dll`, `sqlite3.dll`, `lib_burst_generated.dll`. None were decompiled. Ghidra would be needed.

## Not read

The layout and behaviour of the UI classes, the scene classes themselves (only how they are opened), the native plugins, and shaders.
