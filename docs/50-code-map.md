# Code map: what is in the decompiled game code

Date: 2026-11-08. Audience: you and Claude. Related: [Findings from the game code](13-code-findings.md), [Battle system](51-battle-system.md), [Story and presentation](52-story-and-presentation.md), [Native commands](44-native-commands.md), [Boot sequence](42-boot-sequence.md), [Tools](30-tools.md).

**Method:** read-only. The decompiled sources in `work/src` (`Assembly-CSharp.dll`, 4,038 C# files in 273 namespace folders, one folder per namespace, 17 MB) and `work/src-other` (six more assemblies), read through class names, enums, factories and key methods. **Nothing was run, and no server was contacted.** Statements are verified from code unless marked *inferred*.

## Result first

1. **About one third of the code is third party.** `BehaviorDesigner.Runtime` (524 files, the AI behavior tree plugin), `Vuplex.WebView` (92, the web view), `Live2D.Cubism` (129), `DigitalRubyShared` (62, gesture library), `Tayx.Graphy`, `com.adjust`, `Google.Play`, `DMM.Games` and the AWS and Backtrace SDKs. The game's own code is the `Zero.*`, `GameEngine.*`, `Prologue` and a few small namespaces.
2. **`Zero.Battle` is the largest part of the game code** (1,284 files, 3.5 MB). The fights run entirely in the client. See [Battle system](51-battle-system.md).
3. **The story engine is data driven.** Story JSON is a list of commands, and 58 command names are registered. See [Story and presentation](52-story-and-presentation.md).
4. **Everything outside the fights is a thin native shell around the web app.** 224 commands connect the web pages to native screens ([Native commands](44-native-commands.md)).
5. **There are 32 scene types.** Each one is a `<Name>Scene` with a `<Name>SceneInfo`, pushed and popped by the scene manager.
6. **Debug code ships in the build.** `Zero.Debug` (58 files) and `Zero.Debug.CheckScene` (31 files, test scenes for animations, maps and effects) are present, plus the SRDebugger and Graphy libraries. Whether they can be reached in the release build was not checked.

## Architecture

| Layer | Namespaces | What it does |
|---|---|---|
| Entry and boot | `Zero.Common.ApplicationEntryPoint`, `Zero.Boot`, `Zero.Config` | Start-up order, environment, DMM check. See [Boot sequence](42-boot-sequence.md) |
| Framework | `GameEngine.*` (623 files) | Services (`ServiceLocator`, `AbstractSingleton`), scenes, display and input, object pools, a state machine, logging, JSON helpers, preloading, sound, Live2D, the story and general command systems |
| Game layer | `Zero.*` | Everything specific to the game: battle, units, KMF, quests, gacha, home, title, download, web bridge |
| Resources | `Zero.Common.ResourceManagement`, `Zero.StaticAssets`, `Zero.Addresses`, `Unity.ResourceManager` (modified) | File lists, caches, address constants. See [Bundles offline](42-boot-sequence.md) |
| Web bridge | `Zero.Web`, `Zero.Web.Command.*` | Vuplex web view, 224 commands |

Patterns that repeat everywhere (verified):
- **Services:** `ServiceLocator.RegisterService(...)` at boot (`BackTraceService`, `LoadingView`, `GeneratedSpriteCache`). Singletons derive from `AbstractSingleton<T>`.
- **Scenes:** `SceneInfoBase` subclasses describe a scene and carry its parameters. `SceneManager` pushes and pops them with loading screens, and the web page controls them through commands such as `PUSH_BATTLE` and `POP_ADVENTURE`.
- **Async:** UniTask (`UniRx.Async`) throughout. Addressables for assets.
- **Strings:** JSON through Unity's `JsonUtility` for typed data and LitJson for dynamic data.

## Scene types (32)

`Adv` (story), `Battle`, `ArenaBattle`, `ArenaDefenseSetting`, `GuildRaidBattle`, `Boot`, `Logo`, `Title`, `SecondTitle`, `ThirdTitle`, `FourthTitle`, `FifthTitle`, `SixthTitle`, `SecondAnniversaryTitle`, `PrologueTitle`, `Download`, `Home`, `Web`, `Gacha`, `GachaTop`, `General`, `Field`, `CommonField`, `KmfColoring`, `KmfDevelopment`, `KmfDevelopmentField`, `HeroSettings`, `PlayKnightmareSkill`, `PlayUnitsSequence`, `PreSkillCutin`, `RequestTrackingAuthorization`, `DebugLoadSceneTest`.

The six title variants correspond to the six `user.partId` values the title page picks from ([Per-account models](43-account-models.md)).

## Namespaces by purpose (game code)

| Namespace group | Files | Purpose |
|---|---|---|
| `Zero.Battle` and sub-namespaces | 1,284 | Fights. See [Battle system](51-battle-system.md) |
| `Zero.Web` and `Zero.Web.Command.*` | 269 | Web view and the command handlers |
| `Zero.Common` | 203 | Application entry, UI building blocks, backgrounds (`Bg`), effects, fields, movies, cut scene sequences, resource management |
| `GameEngine.Command`, `GameEngine.Adv` | 174, 167 | General and story commands, the story player |
| `Zero.Unit` | 97 | Unit data and stats, AI types, skills and affector codes |
| `Zero.Timeline` | 92 | Unity Timeline tracks (animation, caption, Live2D, movie, sound) |
| `GameEngine.Live2d`, `Zero.Live2d*` | 33+ | Live2D characters and their command system |
| `Zero.Kmf`, `Zero.KmfDevelopment`, `Zero.Constants.Kmf` | 27, 13 | Knightmare frame models, preview, development lines, coloring |
| `Zero.Quest`, `Zero.QuestTop` | 16, 3 | Quest map on the quest screen |
| `Zero.Gacha`, `Zero.GachaTop` | 16, 12 | Gacha animation and the gacha top scene |
| `Zero.Title` | 20 | The title scenes |
| `Zero.Download` | 14 | The download scene and confirmation dialogs |
| `Prologue` | 17 | The prologue and tutorial battle (`PlayBattle`, `PlayAdv`, `HeroSettings`) |
| `GameEngine.Sound`, `Zero.Sound`, `Zero.Se_*` | 20, 9, 12 | Sound categories, cue sheets and cue constants |
| `Zero.Config` | 27 | Environment, user info, settings, saved keys |
| `Zero.Addresses`, `Zero.Constants` | 26, 11 | Addressable address constants, game constants and per-area message ids |
| `Zero.Dmm` | 5 | DMM launcher arguments, window style and aspect ratio handling |
| `Zero.RenderPipeline`, `Zero.PostProcessing`, `Zero.Shaders` | 13, 7, 5 | Custom render features and post effects |
| `Zero.Debug*` | 58 | Debug menu and check scenes |

## Native plugins and external SDKs (verified file names)

`Plugins/x86_64`: `cri_ware_unity.dll` and `cri_mana_vpx.dll` (CRIWARE audio and video), `Live2DCubismCore.dll`, `SPFXUnityPlugin.dll` (SPFX effects, Timeline tracks in the `SPFX` namespace), `VuplexWebViewWindows.dll` plus the Chromium folder, `Cysharp.Net.Http.YetAnotherHttpHandler.Native.dll` (HTTP/2, see [Native commands](44-native-commands.md)), `BacktraceCrashpadWindows.dll`, `sqlite3.dll`, `lib_burst_generated.dll`.
Managed SDKs (`Managed/`): AWS (Cognito, SNS), Adjust (analytics), Apple and Google sign-in, Google Play billing, Backtrace, BehaviorDesigner, Cinemachine, DOTween, SRDebugger, Newtonsoft.Json and its schema package.

## Debug scenes: reachable in the release build? (checked 2026-11-09)

Method: the 58 `Zero.Debug*` classes and every reference to them in `work/src`, the build scene list in `globalgamemanagers` (read with UnityPy), the Addressables catalog table `work/index/bundles.tsv` and the files in the game folder. Read-only.

**Result: not reachable. No code path reaches them, and the SRDebugger panel is switched off in the shipped settings. The data for the scenes is shipped.**

- **The 58 classes:** `Zero.Debug` 18 (helpers, sound and gesture tests, unit time scale and skill progress panels), `Zero.Debug.Boot` 2 (`DebugBoot`, `ChangeEnvironment`), `Zero.Debug.CheckScene` 31 (check scenes for the map, KMF skills, cut-ins, timelines, Live2D, gacha top), `Zero.Debug.Options` 5 (SRDebugger options) and `Zero.Debug.Performance` 2.
- **The build is not a debug build:** `isDebugBuild` is false, and the build has only 8 scenes: `BootScene`, `DownloadScene`, `TitleScene`, `WebScene`, `LogoScene`, `PrologueTitleScene`, `RequestTrackingAuthorizationScene`, `InformationTitleScene`. None is a debug scene.
- **The switch is closed:** `DebugHelper.SwitchProcess(onNativeOnly, onRelease)` only ever runs `onRelease`. `DebugHelper.Initialize` only sets two callbacks (`ReturnBootScene`, `StartDownload`). `AddBattleOptions` and `RemoveBattleOptions` have empty bodies and are marked `[Conditional("FOR_DISABLE_SRDEBUG")]`.
- **Nothing opens them:** no class outside the debug folders loads a debug scene or the debug selector. The only scene address under `DebugScenes` in the code is `Scenes/DebugScenes/PreSkillCutin`, inside the debug check classes themselves.
- **But the data is there:** the catalog lists 13 debug scene bundles (`debugadvscene`, `debugassetbundlecheckscene`, `debugpurchasescene`, `debugselectadvscene`, `debugselectbattlescene`, `debugselectknightmarestoryscene`, `debugselectlive2dcommandviewerscene`, `gesturetest`, `kmfviewerscene`, `live2dcommandviewerscene`, `live2dviewerscene`, `soundtest`, `tooladvscene`), a `debug_assets_debug/debugselector.bundle` and a few `*_test` effect bundles. They are in the local cache like every other bundle.
- **SRDebugger is disabled (verified 2026-11-09).** The library ships (`StompyRobot.SRDebugger.dll`, its UI prefabs in `resources.assets`) and `SROptions.OnStartup` registers the option container at startup, but the shipped `Settings` asset has **`_isEnabled = false`**. SRDebugger's own start code (`AutoInitialize`) calls `SRDebug.Init()` only when that flag is true, and no game code calls `SRDebug.Init()` or `ShowDebugPanel` by itself. Without `Init` there is no panel, no debug trigger and no keyboard shortcut listener, so the Ctrl+Shift+F1 to F4 shortcuts in the settings do nothing. The settings also have the trigger set to `Enabled`, triple tap, shortcuts on, entry code off, bug reporter off and `_enableEventSystemCreation` off, all irrelevant while it is disabled.
  - **How it was checked:** `StompyRobot.SRDebugger.dll` was decompiled with the installed `ilspycmd` into `work/src-other/SRDebugger` (115 files). UnityPy cannot read the `Settings` object (the build strips the type information, and the type tree generator package is not installed, nothing was installed). The object (id 4561 in `resources.assets`, the `Settings` script in `globalgamemanagers.assets`) was decoded by hand from its raw bytes using the field order of the decompiled class, every primitive padded to 4 bytes. The decoded fields end at byte 268 of 268, and the default keyboard shortcuts decode to the expected values, which supports the layout.
- **Web side:** the web app has its own debug switch (`window.isDebug`, false in `system/replacement.js`) and debug endpoints, which are out of scope, see [Our server](60-server-overview.md).

## What was not read

- The 289 battle UI classes were inventoried and the text in the code collected on 2026-11-09 ([Battle UI, Timeline and text in the code](54-battle-ui-timeline-and-code-strings.md)); their layout and behaviour were not read, and the server does not need them. The 336 affector classes were mapped to families and parameters on 2026-11-09 ([Battle system](51-battle-system.md)), the debug scenes were checked for reachability (above) but their contents were not read.
- Native plugins are not decompiled. Ghidra would be needed ([Tools](30-tools.md)).
- Shaders, prefabs and Timeline assets live in bundles, not in this code. UnityPy is the tool for those. The Timeline assets (324, in prefab bundles) were counted by track kind on 2026-11-09, see [Battle UI, Timeline and text in the code](54-battle-ui-timeline-and-code-strings.md).

## Next steps

1. Map the home and quest scenes (how the web page drives `Home`, `QuestMap`). The `Scene` commands that open them are in [Scene commands](53-scene-commands.md).
2. Read the gacha scene data (`GachaData`, `GachaEffectsData`) against the master lists.
3. Done 2026-11-09: debug scene reachability, see above.
