# Story engine and scenes

Updated 2026-11-10. Audience: you and Claude. Related: [Game code overview](12-game-code.md), [Story text](20-translation.md#story-text), [Boot sequence and transport](../../offline-server/docs/31-boot-sequence.md).

Read from `work/src` and the story JSON. Nothing was run.

## In short

- **Stories are lists of commands** in JSON files. 58 command names exist, 48 occur in the data. `serif` is the dialogue command.
- **The stories have no choices.** `choice` is never used. The only branching is `goTo`, in 9 places split by the hero's sex.
- **Visible text sits in exactly ten fields** (below). Everything else is ids, file names, positions and timing.
- **The web app opens native scenes** (battle, story, gacha, title) with 51 `PUSH_*` and `POP_*` commands. Only a few of them carry data from the server.

## Story commands

| Group | Count | Commands |
|---|---|---|
| General (shared) | 28 | `bgm`, `se`, `voice`, `wait`, `live2d`, `movie`, `narration`, `telop`, `text`, `still`, `sprite`, `spriteUI`, `spfx`, `touch`, camera moves and others |
| Story only | 29 | `advBg`, sprite filters, `captionMovie`, `chapterTitle`, `choice`, `goTo`, cut-ins, `kmfMonitor`, `monologue`, `place`, `reminiscence`, `shakeSerif`, `systemUI`, `title`, `tvMonitor` and others |
| Dialogue | 1 | `serif` |

Most used (2026-11-09 scan of all 11,404 JSON files, `cgls story fields`): `live2d` 296,299, `serif` 126,930, `touch` 93,463, `wait` 70,067, `voice` 68,936.

### Fields that hold text

| Command | Field | Strings |
|---|---|---|
| `serif` | `text` | 94,943 |
| `serif` | `speaker.text` | 84,530 |
| Live2D voice lines (`Json/Live2dCommand`) | `voice_N.serif` | 32,077 |
| `place` | `jp` | 4,207 |
| `narration` | `text` | 128 |
| `text` | `text` | 89 |
| `chapterTitle` | `text` | 39 |
| `lostPlusOneChapterTitle` | `text` | 16 |
| `telop` | `text` | 4 |

- Every text command has a line id (`serif.id`, `textId`), so file plus id can key a translation table (uniqueness not checked).
- `voiceId` names a sound cue and is not text.
- `monologue` (2,365 uses) has **no text**. It only draws decorative corner frames.
- More story text sits in **Timeline caption clips**, outside the JSON ([Translation plan](20-translation.md)).

## Presentation layers

- **Backgrounds:** 2D and 3D (`Bg`).
- **Live2D characters:** `GameEngine.Live2d` with its own command system, which plays the voice line scripts.
- **3D KMF models:** `Zero.Kmf`, drawn into textures inside the 2D UI (*inferred*).
- **Timeline sequences:** 100 own track classes (caption, Live2D, movie, sound, effects). 324 Timeline assets sit in prefab bundles, mostly sound and animation tracks.
- **Effects and rendering:** SPFX, URP with custom render features and post effects.
- **Sound:** 11 categories (`ADVENTURE`, `BATTLE`, `WEB`, `WEB_VOICE` ...), 4 kinds (`SYSTEM_SE`, `BGM`, `SE`, `VOICE`), all through CRIWARE.

## Scene commands (web app to Unity)

The 51 commands are 24 push and pop pairs, `PUSH_ADVENTURE_IN_BULK`, and two switches for the gacha loading image. A push opens a Unity scene over the web view. A callback tells the web page when the scene is ready or done.

| Commands | Opens | Data from the server? |
|---|---|---|
| `PUSH_BATTLE`, `PUSH_ARENA_BATTLE`, `PUSH_GUILD_RAID_BATTLE` | Battle | **Yes**, the start data from `battle/start`. The result goes back to the server through `battle/end` |
| `PUSH_ARENA_UNITS_EDIT`, `PUSH_ARENA_UNITS_VIEW` | Arena defence setup | **Yes**, start data. Returns the placement JSON |
| `PUSH_GACHA` | Gacha animation | **Yes**, the `gachaAnimation` of a draw: cards with `jpName`, `enName`, `title`, KMF names, rarity |
| `PUSH_CARD_GET`, `PUSH_KMF_GET`, `PUSH_KMF_SKILL` | Archive views | Local archive data, ids only |
| `PUSH_ADVENTURE`, `PUSH_ADVENTURE_IN_BULK` | Story | No. `{type, storyId}` of a local story |
| `PUSH_HOME`, `PUSH_GACHA_TOP`, `PUSH_DEVELOPMENT`, `PUSH_KMF_COLORING`, `PUSH_PROLOGUE` | Live2D home, gacha top, KMF screens, prologue | No |
| `PUSH_TITLE` and 7 variants, `PUSH_INFORMATION_TITLE` | Title screens, maintenance and ban screens | No. `user.partId` picks the title (1 to 5, 6 or more for the sixth). A server time between 2024-05-17 and 2024-05-30 picks the anniversary title |

**For our server:** it must return valid battle start data and valid `gachaAnimation` data. It needs no knowledge of the scenes. The tutorial uses the prologue, title, story, gacha and battle commands ([Tutorial flow](../../offline-server/docs/41-tutorial-flow.md)).
