# Story engine and presentation

Date: 2026-11-08. Audience: you and Claude. Related: [Code map](50-code-map.md), [Story text](21-story-text.md), [Audio and video](12-audio-and-video.md), [Native commands](44-native-commands.md).

**Method:** read-only, from `work/src` (`GameEngine.Adv`, `GameEngine.Command`, `GameEngine.Live2d*`, `Zero.Kmf*`, `Zero.Timeline*`, `SPFX`, `GameEngine.Sound`, `Zero.Title`). Verified from code (factories, enums, class names) unless marked *inferred*. **Nothing was run.**

## Result first

1. **Story scripts are command lists.** The scene `Adv` plays JSON files made of commands. 58 command names are registered in three factories (below), and `serif` is the dialogue command. The JSON format is therefore fixed by the command classes, which matters for any later text work ([Story text](21-story-text.md)).
2. **The same command machinery drives other scenes.** `GameEngine.Command` (174 files) holds the general commands, and the story, Live2D and KMF command systems each add their own factory, parser and queue.
3. **Presentation is built from four layers:** 2D and 3D backgrounds (`Bg`), Live2D characters, 3D KMF models, and Unity Timeline sequences with SPFX effects and CRI sound and movies.
4. **Sound has 11 categories and 4 kinds**, all played through CRIWARE. The in-game web pages get their own categories (`WEB`, `WEB_VOICE`).
5. **The title screen has six variants plus two special ones**, each its own scene.

## Story commands (verified in the factories)

| Factory | Count | Commands |
|---|---|---|
| `GeneralCommandFactory` (shared by all command systems) | 28 | `bgm`, `se`, `seWait`, `voice`, `voiceWait`, `wait`, `run`, `live2d`, `movie`, `narration`, `telop`, `text`, `still`, `sprite`, `spriteProp`, `spriteUI`, `particleSystem`, `spfx`, `spfxTriggerKicker`, `gameObject`, `gameUIObject`, `screenFitUI`, `touch`, `filterCamera`, `moveCamera`, `shakeCamera`, `shakeLoopCamera`, `zoomCamera` |
| `AdvCommandFactory` (story only) | 29 | `advBg`, `advBgOperator`, `blurSprite`, `graySprite`, `sepiaSprite`, `invertColorSprite`, `mixedFilterSprite`, `distortionSprite`, `bondsEffect`, `captionMovie`, `chapterTitle`, `lostPlusOneChapterTitle`, `choice`, `goTo`, `geassEyeCutIn`, `live2dEyeCutIn`, `kmfMonitor`, `kmfMonitorWorld`, `knightmareCutScene`, `loopMovie`, `monitorSecondScreen`, `monologue`, `place`, `reminiscence`, `shakeSerif`, `systemUI`, `title`, `tvMonitor`, `halfSecondScreen` |
| `AdvBaseCommandFactory` | 1 | `serif` |

- Command classes are named after them (`SerifCommand`, `AdvVoiceCommand`, `ChoiceCommand`, `GoToCommand`, `ChapterTitleCommand`, `BondsEffectCommand`, `AdvNarrationCommand`, `AdvTelopCommand`, `AdvTextUICommand`, ...). Branching exists (`choice`, `goTo`).
- Parsing: `AdvJsonBundleParser` and `AdvCommandJsonParser` read the command JSON, `AdvCommandQueueDictionary` holds the queues, `AdvPlayer` and `AdvController` play them, `AdvCommandExecutor` runs them. A story has an entry file listing its `command`, `voice` and `transform` files ([Story text](21-story-text.md)).
- Text classes: `TextInfo` (`GameEngine.Command`) and `AdvTextInfo` (`GameEngine.Adv`). Names inside text are replaced at runtime (for example `[HERO_NAME]`), and the typewriter effect runs on the text.

## Live2D

- `GameEngine.Live2d` (20 files) holds the character classes (`Live2dCharacter`, mesh and UGUI variants, `Live2dCreator`, expression and art mesh helpers). The commands are in `GameEngine.Live2d.Command` (`Live2dCommandController`, `Live2dCommandFacade`, `Live2dCommandFactory`, JSON parsers) and play the 32,077 voice-line scripts under `Json/Live2dCommand`.
- `Zero.Live2d` and `Zero.Live2dViewer` add game specifics: animation and expression data sets, event receivers, pilot skill cut-in elements. Extensions exist for the strengthening and frame (portrait) views.
- The web commands `EXECUTE_LIVE2D`, `END_AWAKEN`, `END_LIMIT_BREAK` and the pilot strengthening handlers (20 handlers in `Zero.Web.Command.Display.Live2d`) show Live2D on top of the web pages ([Native commands](44-native-commands.md)).
- The Live2D runtime is `Live2D.Cubism` (129 files) with the native `Live2DCubismCore.dll`.

## Knightmare frames (KMF)

- `Zero.Kmf` (27 files): `KmfCharacter` with mesh and UGUI variants, `KmfCreator`, `KmfDrawing` and a drawing camera, input handling. `Zero.Kmf.Command` is a small command system (`DisplayKmf`, `KmfCommandController`, factory, parser).
- `Zero.KmfDevelopment` (13): the development lines and the coloring scene (`Coloring`, `Development`, `ColoringLine`). `Zero.Kmf.KmfViewer`: the color panel (channel sliders).
- The web screens KMF development, coloring and preview each have a group of handlers (11, 7 and 4) in `Zero.Web.Command.Display.*`.
- KMF models are 3D, drawn into textures (`GrabAndReplaceTargetForProjectionFeature` in `Zero.RenderPipeline`, projection classes in `GameEngine.Framework.Projection`) and shown inside the 2D UI (*inferred*).

## Timeline, effects, camera

- `Zero.Timeline` (92 files incl. sub-namespaces) adds Timeline tracks: animation (`Animatable*`), captions (`Caption*`), alpha changes, Live2D (`Live2d*`), movies (`PlayMovie*`), sound (`PlaySe*`, `MoveSe*`). `GameEngine.Timeline` adds color and material control tracks.
- `SPFX` (and the native `SPFXUnityPlugin.dll`) provides a particle and effect system with its own Timeline clips and markers. The effects are played by `Command_PlaySPFX` and by Timeline.
- Cut scenes: `Zero.Common.CutSceneSequence` plays knightmare and pilot skill sequences (`PlayKnightmareSkillScene`, `PlayUnitsSequence`, `PreSkillCutin` are scenes).
- Cameras: `GameEngine.Camera` plus camera commands (`moveCamera`, `zoomCamera`, `shakeCamera`, `filterCamera`). Rendering uses URP with custom features (`Zero.RenderPipeline`, 13 files: depth transparency, both-faces transparency, after-SPFX transparency) and post effects (`Zero.PostProcessing`: depth outline, gauss, zoom blur).

## Sound and movies

- **Sound categories** (`GameEngine.Sound.Category`): `ADVENTURE`, `BATTLE`, `TIMELINE_DEFAULT`, `LIVE2D_COMMAND`, `LIVE2D_VIEWER`, `KNIGHTMARE_SKILL`, `WEB`, `GACHA`, `WEB_VOICE`, `RETIRE`, `NONE`. **Kinds:** `SYSTEM_SE`, `BGM`, `SE`, `VOICE`. `Zero.Se_*` classes (battle, common, gacha, skill) hold the cue constants for each cue sheet. Cue sheets and BGM come from CRIWARE ADX/HCA, keys in [Audio and video](12-audio-and-video.md).
- **Movies** use CRI Mana (`CriManaMovieMaterial`, `Zero.Common.Movie`, 13 files, with a quest movie panel). The opening movie is shown on the title scene. `.usm` files are masked with the same key ([Audio and video](12-audio-and-video.md)).

## Title scenes and other scenes

- `Zero.Title`: `TitleScene`, `SecondTitleScene` to `SixthTitleScene`, `SecondAnniversaryTitleScene`, `InformationTitleScene`, `PrologueTitleScene`. The web title page chooses the variant from `user.partId` and calls the matching push-title command (`PUSH_TITLE`, `PUSH_SECOND_TITLE`, ...). Each title scene updates the catalog first (`UpdateCatalogAsync`).
- `Zero.Gacha` and `Zero.GachaTop`: gacha intro sequences with Live2D, effect data (`GachaEffectsData`, `GachaPieceData`) and a top scene with a card timeline.
- `Zero.Quest`: the quest map on the quest screen (map controller, location points and lines, design themes). Driven by the `SHOW_QUEST_MAP`, `SELECT_QUEST` and related commands.
- `Prologue`: the prologue and tutorial (`PlayAdv`, `PlayBattle`, `HeroSettings` for name and sex selection, `Download`, `Exit`).
- `Zero.Home` is a minimal scene for the home screen (the real home is a web page).

## Relevance for text work

- Story dialogue passes through `AdvTextInfo` and the `serif` command, so changing the JSON text before parsing (`AdvStartUpAsset`) keeps markers, typewriter and voice handling ([Story text](21-story-text.md)).
- `narration`, `telop`, `text`, `title`, `chapterTitle`, `choice` and `monologue` carry other visible strings. Which of them hold text in their JSON was not checked per command.

## Not read

- The per-command JSON fields (only `serif` and `narration` are documented elsewhere), Timeline asset contents, the shader code, and the SPFX native plugin.

## Next steps

1. List the JSON fields of each command from the command classes, to know every field that can hold visible text.
2. Map the Live2D command ids and the motion and expression sets against the Live2D bundles.
