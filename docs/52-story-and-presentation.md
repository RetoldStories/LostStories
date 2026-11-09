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

## JSON fields of the story commands (data scan, 2026-11-09)

Method: `scripts/story_command_fields.py` over all 11,404 JSON files in `work/story/json`. It records every field path, type and count of each command, and how often a value contains Japanese. Output (names and counts only, no text): `work/offline/story_command_fields.tsv` (533 rows). **Verified from the data**, not from the C# classes.

- **4,319 files are story command lists** (a group of one-key objects `{commandName: {fields}}`, groups named `group_N` or `scene_N`). **48 of the 58 registered commands occur.** Never used in the data: `choice`, `title`, `filterCamera`, `gameObject`, `gameUIObject`, `loopMovie`, `screenFitUI`, `seWait`, `spfxTriggerKicker`, `voiceWait`. So the stories contain **no choice branches**. Branching is only `goTo` (9,236 uses, 9 of them with `heroFlag.goToMale` and `goToFemale`).
- **Most used:** `live2d` 296,299, `serif` 126,930, `touch` 93,463, `wait` 70,067, `voice` 68,936, `spriteUI` 62,332, `run` 28,781, `moveCamera` 28,311, `se` 27,991, `zoomCamera` 24,554.
- **1,177 `live2dcommand` files** are a different kind: 519 are entry lists (`command` and `voice` file names), 650 hold the character voice lines as `voice_N` objects with two fields, `serif` (the text, 32,077 strings) and `commandQueue` (a list of Live2D commands, no text found in it).

### Every field that holds visible text

Exactly **ten field patterns** hold all 216,033 story strings ([Story text](21-story-text.md)). Counts are from `lines.tsv`.

| Command or file kind | Field | Strings | What it is |
|---|---|---|---|
| `serif` | `text` | 94,943 | Dialogue |
| `serif` | `speaker.text` | 84,530 | Speaker name shown in the window (2,316 unique) |
| `live2dcommand` | `voice_N.serif` | 32,077 | Character voice line text |
| `place` | `jp` | 4,207 | Place caption (the only field named after a language) |
| `narration` | `text` | 128 | Narration |
| `text` | `text` | 89 | Free text on screen (with `fontSize`, `alignment`, `size`) |
| `chapterTitle` | `text` | 39 | Chapter title (with `chapterNum`) |
| `lostPlusOneChapterTitle` | `text` | 16 | Chapter title of the Lost +1 stories |
| `telop` | `text` | 4 | Telop line |

Nothing else holds Japanese. The `monologue` command (2,365 uses) has only ids, positions, colours and scale **because it has no text at all**: it draws four decorative corner frames (`frame_black`, `frame_white` or `frame_red`) over the screen, verified in `DisplayMonologue` on 2026-11-09 ([details](54-battle-ui-timeline-and-code-strings.md)). Story text that is not in these JSON files lives in Timeline caption clips (396 lines), see the same page.

### Fields that identify a line (useful as translation keys)

- `serif.id` (97,062 uses): a number per line inside a file. `narration.textId` (131), `place.textId` (4,211), `text.textId` (102) and `telop.textId` (5) do the same for the other text commands. A key of file plus id is therefore available for every text command, uniqueness not checked.
- `voiceId` (53,556 on `serif`, 89 on `narration`, 259 on `speaker.voiceId`) names the sound cue. It is not text and must not be translated.

### The `serif` command in full

Fields (verified): `id`, `text`, `size` (a size name such as `m`), `speaker.text`, `speaker.visible` (67), `speaker.voiceId` (259), `voiceId`, `closeSerifWindow` (29,869), `callNext` (5,676), `callClear` (5,787), `isCutsceneType` (3,140), `waitForReading` (1). `shakeSerif` (6,879) adds `duration`, `strength`, `vibrato` and `randomness` for a shaking window and has no text of its own.

The other commands carry only ids, file names, positions, times and colours. The full per-command list is in `work/offline/story_command_fields.tsv`.

## Relevance for text work

- Story dialogue passes through `AdvTextInfo` and the `serif` command, so changing the JSON text before parsing (`AdvStartUpAsset`) keeps markers, typewriter and voice handling ([Story text](21-story-text.md)).
- Which commands carry visible strings is now checked per command: see [JSON fields of the story commands](#json-fields-of-the-story-commands-data-scan-2026-11-09). `title`, `choice` and the other 8 unused commands never occur in the data, and `monologue` holds no text.

## Not read

- Timeline asset contents, the shader code and the SPFX native plugin. The per-command JSON fields were read from the data on 2026-11-09 (see above), not from the C# command classes.

## Next steps

1. Done 2026-11-09: the JSON fields of each command, see above.
2. Map the Live2D command ids and the motion and expression sets against the Live2D bundles.
