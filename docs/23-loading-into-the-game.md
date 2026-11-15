# Loading into the game

Updated 2026-11-14. Audience: you and Claude. Related: [Translation plan](20-translation-plan.md), [Story text](21-story-text.md), [Tools](50-tools.md).

## In short

- **Decided 2026-11-12:** story and event translation goes into the game through **BepInEx with a plugin of our own** ([Story text](21-story-text.md#two-routes-into-the-game-2026-11-12)).
- **Downloaded 2026-11-13 (your OK), installed only in the test VM's game copy, where it runs since 2026-11-14** with our server redirect plugin ([Our BepInEx plugin](53-our-bepinex-plugin.md)). It needs complete core libraries, because the game ships stripped ones. `D:\Games\codegeass` is untouched; installing it there still needs your OK. Open: does the game start through DMM with BepInEx?
- XUnity.AutoTranslator is an **optional** extra for the Unity UI strings and textures. It is not needed for the story.

## BepInEx (the loader)

| | |
|---|---|
| Version | 5.4.23.6, x64 (newest 5.x; BepInEx 6 is a pre-release and does not load 5.x plugins) |
| Source | <https://github.com/BepInEx/BepInEx/releases/tag/v5.4.23.6>, `BepInEx_win_x64_5.4.23.6.zip`, SHA-256 `6c57a714a892efb4e9e1fef63d608a3391f30ec984031c465404e4ee381a0755` (matches the digest GitHub lists). Downloaded 2026-11-13 to `tools/bepinex-download/`, unpacked to `tools/BepInEx/` |
| Why it fits | Mono build (`mono-2.0-bdwgc.dll`, no `GameAssembly.dll`). No `winhttp.dll` or `version.dll` in the game folder, so the loader file does not clash. No integrity checks in the managed code ([Game code](12-game-code.md)) |
| Catch | The game's `mscorlib`, `System.Core` and `System` are stripped; BepInEx crashes on them. Complete Unity 2021.3 copies next to BepInEx fix it ([Our BepInEx plugin](53-our-bepinex-plugin.md#the-games-stripped-core-libraries)) |
| Install | Unpack next to `ロススト.exe`. Remove the files to undo |
| Untested | Start through the DMM launcher; whether game updates overwrite the loader; whether DMM or the server notice a modded client |

## Our plugins

Our BepInEx plugins live in `plugins/<Name>/` at the project root, separate from the server (one folder each with a `<Name>.csproj` from the official BepInEx 5 template, a `NuGet.Config` for the BepInEx feed, and the sources in `src/`, one class per file; built with `dotnet build plugins\<Name> -c Release`, output in `bin/`, `bin/` and `obj/` not in git). The first one is the server redirect with log forwarding, `plugins/CglsRedirect/` ([Our BepInEx plugin](53-our-bepinex-plugin.md)). The story translation plugin (planned):

- C#, built like the first one (template csproj, NuGet packages for BepInEx and Unity, the game's `Assembly-CSharp.dll` from `work/managed`), using Harmony (ships with BepInEx). How the loader and Harmony work: [How BepInEx and Harmony work](52-bepinex-and-harmony.md).
- Hooks (candidates, untested): `GameEngine.Adv/AdvStartUpAsset.cs` and `Zero.Live2d/Live2dCommandJsonProvider.cs` for story JSON, the battle start JSON for navigation lines ([Battle start format](../offline-server/docs/35-battle-start-format.md)), the Timeline `CaptionClip` for movie captions.
- Reads a local translation file keyed by story id and line id, with a reload while the game runs.

## XUnity.AutoTranslator (optional)

| | |
|---|---|
| Version | 5.6.3.1, `XUnity.AutoTranslator-BepInEx-5.6.3.1.zip`, SHA-256 `6c3ff03aafe9708f25c2115c0c04c255b6a9d88e716896ae7bacb590a8777609` |
| Source | <https://github.com/bbepis/XUnity.AutoTranslator/releases/tag/v5.6.3.1> |
| Covers | The roughly 150 to 180 Unity UI strings and about 120 textures with text. Not the story JSON, not the web menus |

**If it is ever installed, configure it before the first start.** The default is `Endpoint=GoogleTranslate`, which would send game text to Google. Create `BepInEx\config\AutoTranslatorConfig.ini` first:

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
